#!/usr/bin/env python3
import gzip
import json
import time
import urllib.request

for i in range(4):
    req = urllib.request.Request(
        "https://ggendb.up.railway.app/health",
        headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json", "Accept-Encoding": "gzip", "Cache-Control": "no-cache"},
    )
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=45) as r:
        raw = r.read()
    ms = int((time.perf_counter() - t0) * 1000)
    body = gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw
    j = json.loads(body)
    mem = j.get("memory") or {}
    msy = mem.get("msy_adaptive") or {}
    print(json.dumps({
        "i": i,
        "ms": ms,
        "rss_mb": mem.get("rss_mb"),
        "band": msy.get("band"),
        "rpm": msy.get("requests_per_min"),
        "pair_len": msy.get("pair_len"),
        "bsp_lru": mem.get("bsp_group_lru"),
        "top": mem.get("traffic_top"),
        "alert": mem.get("traffic_alert"),
    }))
    if i < 3:
        time.sleep(8)
