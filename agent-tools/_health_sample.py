#!/usr/bin/env python3
import gzip
import json
import time
import urllib.request

BASE = "https://ggendb.up.railway.app"
UA = {"User-Agent": "Mozilla/5.0", "Accept": "application/json", "Accept-Encoding": "gzip", "Cache-Control": "no-cache"}


def main():
    req = urllib.request.Request(BASE + "/health", headers=UA)
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=45) as r:
        raw = r.read()
        status = r.status
        enc = r.headers.get("Content-Encoding") or ""
    ms = int((time.perf_counter() - t0) * 1000)
    body = gzip.decompress(raw) if (raw[:2] == b"\x1f\x8b" or "gzip" in enc.lower()) else raw
    j = json.loads(body.decode("utf-8", "replace"))
    mem = j.get("memory") or {}
    msy = mem.get("msy_adaptive") or {}
    print(json.dumps({
        "ms": ms,
        "status": status,
        "booting": j.get("booting"),
        "browse_ready": j.get("browse_ready"),
        "rss_mb": mem.get("rss_mb"),
        "band": msy.get("band"),
        "rpm": msy.get("requests_per_min"),
        "pair_len": msy.get("pair_len"),
        "workers": mem.get("gunicorn_workers"),
        "bsp_units": mem.get("bsp_unit_count"),
        "bsp_sharded": mem.get("bsp_sharded"),
        "uptime_s": j.get("uptime_s"),
    }, indent=2))


if __name__ == "__main__":
    main()
