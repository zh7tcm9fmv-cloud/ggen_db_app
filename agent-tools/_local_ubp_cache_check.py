#!/usr/bin/env python3
import gzip
import json
import time
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:5000"
H = {
    "User-Agent": "Mozilla/5.0",
    "Accept": "application/json",
    "Accept-Encoding": "gzip",
}
BSP = (
    "/api/unit/1013001400/best_synergy_pilots"
    "?lang=EN&lb_tier=3&def_tier=3&rank_mode=super_crit&top_pilots=10&all_modes=1"
)
UNIT = "/api/unit/1013001400?lang=EN"


def fetch(path, extra=None):
    headers = dict(H)
    if extra:
        headers.update(extra)
    req = urllib.request.Request(BASE + path, headers=headers)
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            raw = r.read()
            status = r.status
            etag = r.headers.get("ETag") or ""
            enc = r.headers.get("Content-Encoding") or ""
    except urllib.error.HTTPError as e:
        raw = e.read() or b""
        status = e.code
        etag = (e.headers.get("ETag") if e.headers else "") or ""
        enc = (e.headers.get("Content-Encoding") if e.headers else "") or ""
    ms = int((time.perf_counter() - t0) * 1000)
    body = raw
    if raw[:2] == b"\x1f\x8b" or "gzip" in enc.lower():
        body = gzip.decompress(raw)
    return ms, status, etag, body


def health():
    ms, status, etag, body = fetch("/health")
    j = json.loads(body)
    mem = j.get("memory") or {}
    return {
        "ms": ms,
        "ok": j.get("ok"),
        "booting": j.get("booting"),
        "rss": mem.get("rss_mb"),
        "detail_keys": mem.get("http_json_detail_body_cache_keys"),
        "detail_mb": mem.get("http_json_detail_body_cache_mb"),
        "ubp_keys": mem.get("http_json_ubp_body_cache_keys"),
        "ubp_mb": mem.get("http_json_ubp_body_cache_mb"),
        "hit_rate": mem.get("http_json_detail_body_hit_rate"),
    }


def main():
    for _ in range(30):
        try:
            h = health()
            if h.get("ok") and not h.get("booting"):
                break
        except Exception:
            time.sleep(1)
    else:
        raise SystemExit("health not ready")
    print(json.dumps({"health_before": h}), flush=True)

    ms, status, etag, body = fetch(BSP)
    j = json.loads(body)
    pilots = j.get("pilots") or []
    top = ((pilots[0].get("char") or {}).get("name") if pilots else None)
    print(json.dumps({
        "bsp_first_ms": ms,
        "status": status,
        "source": j.get("source"),
        "top": top,
        "super": pilots[0].get("super_crit_dmg") if pilots else None,
        "body": len(body),
    }), flush=True)

    ms2, status2, etag2, body2 = fetch(BSP)
    print(json.dumps({"bsp_warm_ms": ms2, "status": status2, "same_etag": etag2 == etag}), flush=True)
    ms304, status304, _, _ = fetch(BSP, extra={"If-None-Match": etag})
    print(json.dumps({"bsp_304_ms": ms304, "status": status304}), flush=True)

    ums, ustatus, uetag, ubody = fetch(UNIT)
    print(json.dumps({"unit_first_ms": ums, "status": ustatus, "body": len(ubody)}), flush=True)
    ums2, ustatus2, _, _ = fetch(UNIT)
    print(json.dumps({"unit_warm_ms": ums2, "status": ustatus2}), flush=True)
    ums304, ustatus304, _, _ = fetch(UNIT, extra={"If-None-Match": uetag})
    print(json.dumps({"unit_304_ms": ums304, "status": ustatus304}), flush=True)

    print(json.dumps({"health_after": health()}), flush=True)


if __name__ == "__main__":
    main()
