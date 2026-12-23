#!/usr/bin/env python3
import json
import time
import urllib.request

BASE = "https://ggendb.up.railway.app/health"
H = {"User-Agent": "Mozilla/5.0", "Accept": "application/json", "Accept-Encoding": "gzip"}


def one():
    req = urllib.request.Request(BASE, headers=H)
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=30) as r:
        raw = r.read()
    ms = int((time.perf_counter() - t0) * 1000)
    if raw[:2] == b"\x1f\x8b":
        import gzip
        raw = gzip.decompress(raw)
    j = json.loads(raw)
    mem = j.get("memory") or {}
    msy = mem.get("msy_adaptive") or {}
    return {
        "ms": ms,
        "rss": mem.get("rss_mb"),
        "band": msy.get("band"),
        "rpm": msy.get("requests_per_min"),
        "lru": mem.get("bsp_group_lru"),
        "body_mb": mem.get("http_json_body_cache_mb"),
        "detail_mb": mem.get("http_json_detail_body_cache_mb"),
        "top": (mem.get("traffic_top") or [])[:6],
    }


def main():
    rows = []
    for i in range(6):
        row = one()
        rows.append(row)
        print(json.dumps(row), flush=True)
        time.sleep(1.0)
    with open("agent-tools/_health_sample_now.json", "w", encoding="utf-8") as f:
        json.dump(rows, f, indent=2)


if __name__ == "__main__":
    main()
