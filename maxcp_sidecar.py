# -*- coding: utf-8 -*-
"""Local Max CP worker.

Loads only ms_panel + the rank-then-deep solver. The web process stays on
browse/detail; this process owns the GIL-heavy squad search.

Binds 127.0.0.1 only. Not a public Railway port.
"""
from __future__ import annotations

import json
import os
import sys
import threading
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, Optional, Tuple
from urllib.parse import urlparse

_APP_DIR = os.path.dirname(os.path.abspath(__file__))
if _APP_DIR not in sys.path:
    sys.path.insert(0, _APP_DIR)

_BUILD_LOCK = threading.Lock()
_STATE = {
    "ready": False,
    "error": None,
    "source": None,
    "master_dir": None,
    "started_at": time.time(),
}
_MS = None


def _rss_mb() -> Optional[float]:
    try:
        if sys.platform.startswith("linux"):
            with open("/proc/self/status", "r", encoding="utf-8", errors="ignore") as sf:
                for line in sf:
                    if line.startswith("VmRSS:"):
                        return round(int(line.split()[1]) / 1024.0, 1)
        if sys.platform == "win32":
            import ctypes
            from ctypes import wintypes

            class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
                _fields_ = [
                    ("cb", wintypes.DWORD),
                    ("PageFaultCount", wintypes.DWORD),
                    ("PeakWorkingSetSize", ctypes.c_size_t),
                    ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t),
                    ("PeakPagefileUsage", ctypes.c_size_t),
                ]

            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            psapi = ctypes.WinDLL("psapi", use_last_error=True)
            kernel32.GetCurrentProcess.restype = wintypes.HANDLE
            psapi.GetProcessMemoryInfo.argtypes = [
                wintypes.HANDLE,
                ctypes.POINTER(PROCESS_MEMORY_COUNTERS),
                wintypes.DWORD,
            ]
            psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
            pmc = PROCESS_MEMORY_COUNTERS()
            pmc.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS)
            ok = psapi.GetProcessMemoryInfo(
                kernel32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb
            )
            if ok:
                return round(pmc.WorkingSetSize / (1024.0 * 1024.0), 1)
    except Exception:
        return None
    return None


def _latest_folder(base_path: str, prefix: str) -> Optional[str]:
    if not base_path or not os.path.isdir(base_path):
        return None
    candidates = [
        name
        for name in os.listdir(base_path)
        if name.startswith(prefix) and os.path.isdir(os.path.join(base_path, name))
    ]
    if not candidates:
        return None

    def _date_and_suffix(name: str) -> Tuple[str, str]:
        rest = name[len(prefix) :] if name.startswith(prefix) else name
        if len(rest) >= 10 and rest[4] == "-" and rest[7] == "-":
            return rest[:10], rest[10:]
        return rest, ""

    by_date: Dict[str, list] = {}
    for name in candidates:
        date_key, suffix = _date_and_suffix(name)
        by_date.setdefault(date_key, []).append((name, suffix))
    filtered = []
    for _date_key, rows in by_date.items():
        has_bare = any(suf == "" for _name, suf in rows)
        for name, suf in rows:
            if has_bare and suf and suf[0].isalpha():
                continue
            filtered.append(name)
    if not filtered:
        filtered = candidates

    def _rank(name: str):
        date_key, suffix = _date_and_suffix(name)
        return (date_key, 1 if suffix == "" else 0, name)

    filtered.sort(key=_rank, reverse=True)
    return os.path.join(base_path, filtered[0])


def resolve_en_master_dir() -> str:
    override = (os.environ.get("GGEN_MAXCP_MASTER_DIR") or "").strip()
    if override:
        return override
    local_root = r"C:\Users\Mikew0911\Desktop\GGen_Database"
    if os.path.isdir(local_root):
        found = _latest_folder(local_root, "MasterData_")
        if found:
            return found
    return os.path.join(_APP_DIR, "data", "EN", "master")


def _boot_panel() -> None:
    global _MS
    from ms_panel_loader import load_ms_panel, load_source

    master_dir = resolve_en_master_dir()
    _STATE["master_dir"] = master_dir
    if not os.path.isdir(master_dir):
        raise RuntimeError("EN master dir missing")
    ms = load_ms_panel()
    src = load_source()
    _STATE["source"] = src
    if src == "stub":
        raise RuntimeError("ms_panel unavailable")
    ms.bind(master_dir)
    if not getattr(ms, "_ready", False):
        raise RuntimeError("ms_panel bind failed")
    _MS = ms
    _STATE["ready"] = True
    _STATE["error"] = None
    print(
        f"maxcp_sidecar: ready source={src} rss_mb={_rss_mb()} master={master_dir}",
        flush=True,
    )


def _parse_job(body: Dict[str, Any]) -> Dict[str, Any]:
    units = body.get("units") or []
    supporters = body.get("supporters") or []
    if not isinstance(units, list) or not units:
        raise ValueError("units required")
    if not isinstance(supporters, list):
        supporters = []
    try:
        squads = int(body.get("squads") or 2)
    except (TypeError, ValueError):
        squads = 2
    squads = max(1, min(2, squads))
    catalog_ssp = bool(body.get("catalog_ssp") or body.get("boost") or False)
    exclude_durability = bool(
        body.get("exclude_durability")
        or body.get("exclude_durab")
        or body.get("no_durability")
    )
    return {
        "units": units,
        "supporters": supporters,
        "squads": squads,
        "catalog_ssp": catalog_ssp,
        "exclude_durability": exclude_durability,
    }


class _Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt: str, *args: Any) -> None:
        msg = fmt % args
        if "GET /health" in msg:
            return
        sys.stderr.write("maxcp_sidecar: " + msg + "\n")

    def _loopback(self) -> bool:
        host = (self.client_address[0] or "").strip()
        return host in ("127.0.0.1", "::1", "localhost")

    def _send(self, code: int, body: bytes, content_type: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, code: int, payload: Dict[str, Any]) -> None:
        raw = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        self._send(code, raw, "application/json; charset=utf-8")

    def do_GET(self) -> None:  # noqa: N802
        if not self._loopback():
            self._send_json(403, {"ok": False, "error": "loopback_only"})
            return
        path = urlparse(self.path).path
        if path != "/health":
            self._send_json(404, {"ok": False, "error": "not_found"})
            return
        self._send_json(
            200,
            {
                "ok": bool(_STATE["ready"]),
                "ready": bool(_STATE["ready"]),
                "rss_mb": _rss_mb(),
                "source": _STATE.get("source"),
                "error": _STATE.get("error"),
                "uptime_s": round(time.time() - float(_STATE["started_at"]), 1),
            },
        )

    def do_POST(self) -> None:  # noqa: N802
        if not self._loopback():
            self._send_json(403, {"ok": False, "error": "loopback_only"})
            return
        path = urlparse(self.path).path
        if path != "/build":
            self._send_json(404, {"ok": False, "error": "not_found"})
            return
        if not _STATE["ready"] or _MS is None:
            self._send_json(503, {"error": "sidecar_not_ready"})
            return
        try:
            length = int(self.headers.get("Content-Length") or "0")
        except (TypeError, ValueError):
            length = 0
        if length <= 0 or length > 2_000_000:
            self._send_json(400, {"error": "bad_body"})
            return
        try:
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            if not isinstance(body, dict):
                raise ValueError("bad_body")
            job = _parse_job(body)
        except Exception:
            self._send_json(400, {"error": "bad_body"})
            return

        accept = (self.headers.get("Accept") or "").lower()
        want_stream = "ndjson" in accept or bool(body.get("progress"))
        from maxcp_progress import build_with_progress, iter_ndjson

        # Speedups wrap ms_panel for one build; keep searches serial.
        with _BUILD_LOCK:
            if want_stream:
                self.send_response(200)
                self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Connection", "close")
                self.end_headers()
                try:
                    for chunk in iter_ndjson(
                        _MS,
                        job["units"],
                        job["supporters"],
                        squads=job["squads"],
                        catalog_ssp=job["catalog_ssp"],
                        exclude_durability=job["exclude_durability"],
                    ):
                        self.wfile.write(chunk)
                        self.wfile.flush()
                except Exception as exc:
                    err = (
                        json.dumps(
                            {"type": "error", "error": str(exc)[:300]},
                            separators=(",", ":"),
                        )
                        + "\n"
                    ).encode("utf-8")
                    try:
                        self.wfile.write(err)
                        self.wfile.flush()
                    except Exception:
                        pass
                return
            try:
                result = build_with_progress(
                    _MS,
                    job["units"],
                    job["supporters"],
                    squads=job["squads"],
                    catalog_ssp=job["catalog_ssp"],
                    exclude_durability=job["exclude_durability"],
                )
                self._send_json(200, result if isinstance(result, dict) else {"error": "bad_result"})
            except Exception as exc:
                self._send_json(500, {"error": str(exc)[:300]})


def main() -> int:
    host = "127.0.0.1"
    try:
        port = int(os.environ.get("GGEN_MAXCP_SIDECAR_PORT") or "18765")
    except (TypeError, ValueError):
        port = 18765
    try:
        _boot_panel()
    except Exception as exc:
        _STATE["ready"] = False
        _STATE["error"] = str(exc)[:240]
        print(f"maxcp_sidecar: boot failed: {exc}", flush=True)
        traceback.print_exc()
        return 1
    class _Server(ThreadingHTTPServer):
        def handle_error(self, request, client_address):
            err = sys.exc_info()[1]
            if isinstance(err, (ConnectionAbortedError, ConnectionResetError, BrokenPipeError)):
                return
            super().handle_error(request, client_address)

    httpd = _Server((host, port), _Handler)
    print(f"maxcp_sidecar: listening on {host}:{port}", flush=True)
    try:
        httpd.serve_forever(poll_interval=0.5)
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
