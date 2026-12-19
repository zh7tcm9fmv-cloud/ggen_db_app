# -*- coding: utf-8 -*-
"""Start, watch, and call the local Max CP sidecar."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from typing import Any, Dict, Iterator, Optional

_APP_DIR = os.path.dirname(os.path.abspath(__file__))
_LOCK = threading.Lock()
_PROC: Optional[subprocess.Popen] = None
_MONITOR_STARTED = False
_LAST_STATUS: Dict[str, Any] = {"ready": False}
_LAST_STATUS_AT = 0.0
_EVER_READY = False


def sidecar_enabled() -> bool:
    raw = (os.environ.get("GGEN_MAXCP_SIDECAR") or "1").strip().lower()
    return raw not in ("0", "false", "off", "no")


def sidecar_port() -> int:
    try:
        return int(os.environ.get("GGEN_MAXCP_SIDECAR_PORT") or "18765")
    except (TypeError, ValueError):
        return 18765


def _base() -> str:
    return f"http://127.0.0.1:{sidecar_port()}"


def _pid_rss_mb(pid: int) -> Optional[float]:
    if not pid:
        return None
    try:
        if sys.platform.startswith("linux"):
            with open(f"/proc/{int(pid)}/status", "r", encoding="utf-8", errors="ignore") as sf:
                for line in sf:
                    if line.startswith("VmRSS:"):
                        return round(int(line.split()[1]) / 1024.0, 1)
        if sys.platform == "win32":
            import ctypes
            from ctypes import wintypes

            PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
            PROCESS_VM_READ = 0x0010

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
            kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
            kernel32.OpenProcess.restype = wintypes.HANDLE
            kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
            psapi.GetProcessMemoryInfo.argtypes = [
                wintypes.HANDLE,
                ctypes.POINTER(PROCESS_MEMORY_COUNTERS),
                wintypes.DWORD,
            ]
            psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
            handle = kernel32.OpenProcess(
                PROCESS_QUERY_LIMITED_INFORMATION | PROCESS_VM_READ, False, int(pid)
            )
            if not handle:
                return None
            try:
                pmc = PROCESS_MEMORY_COUNTERS()
                pmc.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS)
                ok = psapi.GetProcessMemoryInfo(handle, ctypes.byref(pmc), pmc.cb)
                if ok:
                    return round(pmc.WorkingSetSize / (1024.0 * 1024.0), 1)
            finally:
                kernel32.CloseHandle(handle)
    except Exception:
        return None
    return None


def _fetch_health(timeout_s: float = 0.25) -> Optional[Dict[str, Any]]:
    global _EVER_READY
    try:
        req = urllib.request.Request(_base() + "/health", method="GET")
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if isinstance(data, dict):
            if data.get("ready"):
                _EVER_READY = True
            return data
    except Exception:
        return None
    return None


def _alive_proc() -> bool:
    return _PROC is not None and _PROC.poll() is None


def _spawn_locked() -> None:
    global _PROC
    if not sidecar_enabled():
        return
    if _alive_proc():
        return
    # Another process in this container may already own the port.
    existing = _fetch_health(0.3)
    if existing and existing.get("ready"):
        return
    env = os.environ.copy()
    env["GGEN_MAXCP_SIDECAR_CHILD"] = "1"
    kwargs: Dict[str, Any] = {
        "cwd": _APP_DIR,
        "env": env,
        "stdout": None,
        "stderr": None,
    }
    if sys.platform == "win32":
        kwargs["creationflags"] = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    _PROC = subprocess.Popen(
        [sys.executable, os.path.join(_APP_DIR, "maxcp_sidecar.py")],
        **kwargs,
    )
    print(f"maxcp_sidecar: spawned pid={_PROC.pid} port={sidecar_port()}", flush=True)


def _stop_locked() -> None:
    global _PROC
    proc = _PROC
    _PROC = None
    if proc is None:
        return
    if proc.poll() is not None:
        return
    try:
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except Exception:
            proc.kill()
    except Exception:
        pass


def _monitor() -> None:
    delay = 2.0
    while True:
        time.sleep(delay)
        if not sidecar_enabled():
            continue
        with _LOCK:
            if _alive_proc():
                delay = 2.0
                continue
            try:
                _spawn_locked()
                delay = min(20.0, delay * 1.5)
            except Exception as exc:
                delay = min(20.0, delay * 1.5)
                print(f"maxcp_sidecar: respawn failed: {exc}", flush=True)


def ensure_started() -> None:
    """Spawn the sidecar once and keep a restart monitor. Safe to call often."""
    global _MONITOR_STARTED
    if not sidecar_enabled():
        return
    if (os.environ.get("GGEN_MAXCP_SIDECAR_CHILD") or "").strip() == "1":
        return
    with _LOCK:
        _spawn_locked()
        if not _MONITOR_STARTED:
            _MONITOR_STARTED = True
            threading.Thread(target=_monitor, name="maxcp-sidecar-monitor", daemon=True).start()
            try:
                import atexit

                atexit.register(stop_sidecar)
            except Exception:
                pass


def stop_sidecar() -> None:
    with _LOCK:
        _stop_locked()


def sidecar_ready(*, wait_s: float = 0.0) -> bool:
    if not sidecar_enabled():
        return False
    ensure_started()
    deadline = time.monotonic() + max(0.0, float(wait_s or 0.0))
    while True:
        health = _fetch_health(0.8)
        if health and health.get("ready"):
            return True
        # A busy solver can miss a short health probe; keep using a live sidecar.
        if _alive_proc() and _EVER_READY and health is None:
            return True
        if time.monotonic() >= deadline:
            return bool(_alive_proc() and _EVER_READY)
        time.sleep(0.1)


def sidecar_status() -> Dict[str, Any]:
    """Cheap /health snapshot. Cached briefly so probes stay light."""
    global _LAST_STATUS, _LAST_STATUS_AT
    now = time.monotonic()
    if now - _LAST_STATUS_AT < 1.0 and _LAST_STATUS:
        return dict(_LAST_STATUS)
    out: Dict[str, Any] = {
        "enabled": sidecar_enabled(),
        "ready": False,
        "pid": None,
        "rss_mb": None,
        "port": sidecar_port(),
    }
    if not sidecar_enabled():
        _LAST_STATUS = out
        _LAST_STATUS_AT = now
        return dict(out)
    proc = _PROC
    if proc is not None and proc.poll() is None:
        out["pid"] = int(proc.pid)
        out["rss_mb"] = _pid_rss_mb(proc.pid)
    health = _fetch_health(0.15)
    if health:
        out["ready"] = bool(health.get("ready"))
        if health.get("rss_mb") is not None:
            out["rss_mb"] = health.get("rss_mb")
        if health.get("error"):
            out["error"] = health.get("error")
    elif _alive_proc() and _EVER_READY:
        out["ready"] = True
    _LAST_STATUS = out
    _LAST_STATUS_AT = now
    return dict(out)


def build_json(job: Dict[str, Any], *, timeout_s: float = 110.0) -> Dict[str, Any]:
    raw = json.dumps(job, separators=(",", ":")).encode("utf-8")
    req = urllib.request.Request(
        _base() + "/build",
        data=raw,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if not isinstance(data, dict):
        raise RuntimeError("sidecar_bad_result")
    return data


def iter_build_ndjson(job: Dict[str, Any], *, timeout_s: float = 110.0) -> Iterator[bytes]:
    raw = json.dumps(job, separators=(",", ":")).encode("utf-8")
    req = urllib.request.Request(
        _base() + "/build",
        data=raw,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Accept": "application/x-ndjson",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        while True:
            line = resp.readline()
            if not line:
                break
            yield line


def proxy_failed(exc: BaseException) -> bool:
    return isinstance(
        exc,
        (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError, RuntimeError, ValueError),
    )
