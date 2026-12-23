#!/usr/bin/env python3
import json
import time
import urllib.request

BASE = "http://127.0.0.1:5000"
H = {"User-Agent": "Mozilla/5.0", "Accept": "application/json", "Accept-Encoding": "gzip"}


def fetch(path):
    req = urllib.request.Request(BASE + path, headers=H)
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=40) as r:
        raw = r.read()
        status = r.status
    return int((time.perf_counter() - t0) * 1000), status, len(raw)


def main():
    rows = []
    for uid in ("1001000150", "1001000300", "1013001400"):
        path = (
            f"/api/unit/{uid}/best_synergy_pilots"
            "?lang=EN&lb_tier=3&def_tier=3&rank_mode=super_crit&top_pilots=10&all_modes=1"
        )
        ms, status, wire = fetch(path)
        rows.append({"uid": uid, "ms": ms, "status": status, "wire": wire})
        print(json.dumps(rows[-1]), flush=True)
    req = urllib.request.Request(BASE + "/health", headers=H)
    with urllib.request.urlopen(req, timeout=20) as r:
        raw = r.read()
    if raw[:2] == b"\x1f\x8b":
        import gzip
        raw = gzip.decompress(raw)
    mem = (json.loads(raw).get("memory") or {})
    print(json.dumps({
        "ubp_keys": mem.get("http_json_ubp_body_cache_keys"),
        "ubp_mb": mem.get("http_json_ubp_body_cache_mb"),
        "detail_keys": mem.get("http_json_detail_body_cache_keys"),
        "detail_mb": mem.get("http_json_detail_body_cache_mb"),
    }), flush=True)


if __name__ == "__main__":
    main()
