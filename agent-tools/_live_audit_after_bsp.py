#!/usr/bin/env python3
"""Quiet live audit after the Top 10 serve deploy. Not a sequential storm."""
from __future__ import annotations

import gzip
import json
import threading
import time
import urllib.error
import urllib.request

BASE = "https://ggendb.up.railway.app"
BROWSER = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json,text/html,*/*",
    "Accept-Encoding": "gzip",
    "Sec-Fetch-Site": "same-origin",
    "Sec-Fetch-Mode": "cors",
    "Origin": BASE,
    "Referer": BASE + "/",
}

PATHS = [
    "/health",
    "/",
    "/static/js/app.min.js",
    "/static/css/app_shell_bundle.min.css",
    "/api/characters?lang=EN",
    "/api/units?lang=EN",
    "/api/banner_timeline?lang=EN&sv=23",
    "/api/banner_timeline/votes",
    "/api/whats_new?lang=EN",
    "/api/sp_investment?lang=EN",
    "/api/unit/1001000150?lang=EN",
    "/api/character/1001000100?lang=EN",
    "/api/tag_matrix?lang=EN",
    "/api/debuff_matrix?lang=EN",
    "/api/develop/series",
    "/develop",
    "/api/domination?lang=EN",
    "/domination",
]

TOP10 = (
    "/api/unit/1001000300/best_synergy_pilots"
    "?lang=EN&lb_tier=3&def_tier=3&rank_mode=super_crit&top_pilots=10&all_modes=1"
)


def fetch(path: str, timeout: float = 45.0, extra: dict | None = None) -> dict:
    headers = dict(BROWSER)
    if extra:
        headers.update(extra)
    req = urllib.request.Request(BASE + path, headers=headers)
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            status = r.status
            enc = r.headers.get("Content-Encoding", "") or ""
            etag = r.headers.get("ETag", "") or ""
            cache = r.headers.get("Cache-Control", "") or ""
    except urllib.error.HTTPError as e:
        raw = e.read() or b""
        status = e.code
        enc = (e.headers.get("Content-Encoding") if e.headers else "") or ""
        etag = (e.headers.get("ETag") if e.headers else "") or ""
        cache = (e.headers.get("Cache-Control") if e.headers else "") or ""
    except Exception as e:
        return {"path": path, "ms": int((time.perf_counter() - t0) * 1000), "ok": False, "err": str(e)[:180]}
    ms = int((time.perf_counter() - t0) * 1000)
    body = raw
    if "gzip" in enc.lower() or raw[:2] == b"\x1f\x8b":
        try:
            body = gzip.decompress(raw)
        except Exception:
            body = raw
    out = {
        "path": path.split("?")[0],
        "ms": ms,
        "ok": 200 <= status < 400,
        "status": status,
        "wire": len(raw),
        "body": len(body),
        "etag": etag[:80],
        "cache": cache[:80],
    }
    if path.startswith("/health"):
        try:
            j = json.loads(body.decode("utf-8", "replace"))
            mem = j.get("memory") or {}
            msy = mem.get("msy_adaptive") or {}
            out["health"] = {
                "booting": j.get("booting"),
                "rss_mb": mem.get("rss_mb"),
                "band": msy.get("band"),
                "rpm": msy.get("requests_per_min"),
                "workers": mem.get("gunicorn_workers"),
                "bsp_units": mem.get("bsp_unit_count"),
                "top": (mem.get("traffic_alert") or {}).get("top") or mem.get("traffic_top"),
            }
        except Exception:
            pass
    if "best_synergy_pilots" in path:
        try:
            j = json.loads(body.decode("utf-8", "replace"))
            pilots = j.get("pilots") or j.get("best_synergy_pilots") or []
            if isinstance(pilots, dict):
                pilots = pilots.get("pilots") or []
            top = []
            for p in (pilots or [])[:3]:
                if not isinstance(p, dict):
                    continue
                top.append({
                    "name": p.get("name") or p.get("char_name"),
                    "super": p.get("super_crit_dmg"),
                    "normal": p.get("normal_dmg"),
                    "crit_rate": p.get("crit_rate"),
                })
            out["bsp"] = {
                "source": j.get("source"),
                "build_engine": j.get("build_engine"),
                "top": top,
                "keys": list(j.keys())[:12],
            }
            if not top:
                out["bsp"]["sample"] = {k: j.get(k) for k in list(j)[:8]}
        except Exception as e:
            out["bsp_err"] = str(e)[:120]
    return out


def warm(path: str) -> dict:
    first = fetch(path)
    time.sleep(0.25)
    second = fetch(path, extra={"If-None-Match": first.get("etag") or ""} if first.get("etag") else None)
    time.sleep(0.2)
    third = fetch(path)
    pick = min((second, third), key=lambda r: r.get("ms", 10**9))
    return {"first_ms": first.get("ms"), "warm_ms": pick.get("ms"), "status": pick.get("status"), "wire": pick.get("wire"), "body": pick.get("body"), "cache": pick.get("cache"), "etag_status": second.get("status"), "health": pick.get("health") or first.get("health"), "ok": pick.get("ok")}


def top10_with_health() -> dict:
    samples = []
    stop = threading.Event()

    def sampler():
        while not stop.is_set():
            samples.append(fetch("/health", timeout=20))
            time.sleep(0.15)

    th = threading.Thread(target=sampler, daemon=True)
    th.start()
    time.sleep(0.05)
    first = fetch(TOP10, timeout=60)
    stop.set()
    th.join(timeout=5)
    health_ms = [s.get("ms") for s in samples if s.get("ok")]
    time.sleep(0.3)
    repeat = fetch(TOP10)
    time.sleep(0.25)
    again = fetch(TOP10)
    return {
        "first": first,
        "repeat_ms": [repeat.get("ms"), again.get("ms")],
        "repeat_status": [repeat.get("status"), again.get("status")],
        "health_during_ms": health_ms,
        "health_during_max": max(health_ms) if health_ms else None,
        "health_during_n": len(health_ms),
    }


def main() -> None:
    quiet = fetch("/health")
    rows = []
    for path in PATHS:
        rows.append(warm(path))
        time.sleep(0.15)
    bsp = top10_with_health()
    after = fetch("/health")
    report = {
        "at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "quiet_health": quiet,
        "paths": rows,
        "top10": bsp,
        "health_after": after,
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
