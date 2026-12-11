#!/usr/bin/env python3
"""Assert /health always exposes worker + body-cache + adaptive fields.

Dec 2026: gunicorn_workers / body cache were indented under the MaxCP except,
so they vanished whenever MaxCP succeeded — watchdog could not see dual-worker RSS.
"""
from __future__ import annotations

import json
import os
import sys
import urllib.request

REQUIRED_TOP = ("ok", "booting", "phase", "browse_ready", "memory")
REQUIRED_MEMORY = (
    "rss_mb",
    "gunicorn_workers",
    "http_json_body_cache_keys",
    "msy_adaptive",
    "maxcp",
)
REQUIRED_ADAPTIVE = ("band", "rss_mid_mb", "rss_pressure_mb", "pair_len", "pair_max")


def main() -> int:
    base = (sys.argv[1] if len(sys.argv) > 1 else os.environ.get("GGEN_HEALTH_BASE") or "").rstrip("/")
    if not base:
        base = "http://127.0.0.1:5000"
    url = f"{base}/health"
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            body = r.read()
            status = r.status
    except Exception as e:
        print(f"FAIL: cannot fetch {url}: {e}", file=sys.stderr)
        return 2
    if status != 200:
        print(f"FAIL: {url} status {status}", file=sys.stderr)
        return 2
    try:
        data = json.loads(body)
    except Exception as e:
        print(f"FAIL: bad JSON: {e}", file=sys.stderr)
        return 2
    missing = [k for k in REQUIRED_TOP if k not in data]
    mem = data.get("memory") if isinstance(data.get("memory"), dict) else {}
    missing_m = [k for k in REQUIRED_MEMORY if k not in mem]
    ada = mem.get("msy_adaptive") if isinstance(mem.get("msy_adaptive"), dict) else {}
    missing_a = [k for k in REQUIRED_ADAPTIVE if k not in ada]
    if missing or missing_m or missing_a:
        print("FAIL: /health payload missing required fields", file=sys.stderr)
        if missing:
            print(f"  top: {missing}", file=sys.stderr)
        if missing_m:
            print(f"  memory: {missing_m}", file=sys.stderr)
        if missing_a:
            print(f"  msy_adaptive: {missing_a}", file=sys.stderr)
        return 1
    mid = float(ada.get("rss_mid_mb") or 0)
    press = float(ada.get("rss_pressure_mb") or 0)
    # Local / live after deploy should not reintroduce 2600/3200 "calm forever".
    if mid > 1600 or press > 2100:
        print(
            f"FAIL: adaptive thresholds too high mid={mid} press={press} "
            f"(expected ≤1450/1900 defaults; clear Railway env overrides)",
            file=sys.stderr,
        )
        return 1
    print(
        f"OK {url} workers={mem.get('gunicorn_workers')} "
        f"rss={mem.get('rss_mb')} mid={mid} press={press} "
        f"body_keys={mem.get('http_json_body_cache_keys')}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
