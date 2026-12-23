#!/usr/bin/env python3
import gzip
import json
import time
import urllib.error
import urllib.request

BASE = "https://ggendb.up.railway.app"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json,text/html,*/*",
    "Accept-Encoding": "gzip",
    "Referer": BASE + "/",
}
PATHS = [
    "/health",
    "/",
    "/api/characters?lang=EN",
    "/api/units?lang=EN",
    "/api/banner_timeline?lang=EN",
    "/api/whats_new?lang=EN",
    "/api/unit/1001000150?lang=EN",
    "/api/character/1001000100?lang=EN",
    "/api/unit/1001000150/best_synergy_pilots?lang=EN",
    "/api/sp_investment?lang=EN",
    "/domination",
    "/api/domination?lang=EN",
    "/domination/93010304",
    "/api/domination/stage/93010304?lang=EN",
    "/static/js/app.min.js",
    "/static/css/app_shell_bundle.min.css",
]


def fetch(path):
    req = urllib.request.Request(BASE + path, headers=HEADERS)
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=45) as r:
            raw = r.read()
            status = r.status
            enc = r.headers.get("Content-Encoding", "") or ""
            etag = r.headers.get("ETag", "") or ""
            cache = r.headers.get("Cache-Control", "") or ""
    except urllib.error.HTTPError as e:
        raw = e.read()
        status = e.code
        enc = (e.headers.get("Content-Encoding") if e.headers else "") or ""
        etag = ""
        cache = ""
    ms = int((time.perf_counter() - t0) * 1000)
    body = raw
    if "gzip" in enc.lower() or (len(raw) >= 2 and raw[0] == 0x1F and raw[1] == 0x8B):
        try:
            body = gzip.decompress(raw)
        except Exception:
            body = raw
    extra = {}
    if "best_synergy_pilots" in path:
        try:
            payload = json.loads(body.decode("utf-8", "replace"))
            extra["source"] = payload.get("source")
            pilots = payload.get("pilots") or payload.get("rankings") or []
            extra["n"] = len(pilots) if isinstance(pilots, list) else None
        except Exception:
            pass
    if path == "/health":
        try:
            payload = json.loads(body.decode("utf-8", "replace"))
            mem = payload.get("memory") or {}
            msy = mem.get("msy_adaptive") or {}
            extra["rss"] = mem.get("rss_mb")
            extra["band"] = msy.get("band")
            extra["rpm"] = msy.get("requests_per_min")
        except Exception:
            pass
    return {
        "path": path,
        "ms": ms,
        "status": status,
        "wire": len(raw),
        "body": len(body),
        "enc": enc,
        "etag": bool(etag),
        "cache": cache[:80],
        **extra,
    }


def main():
    rows = []
    for path in PATHS:
        row = fetch(path)
        rows.append(row)
        print(json.dumps(row), flush=True)
        time.sleep(0.45)
    print("--- warm ---", flush=True)
    warm = []
    for path in PATHS:
        row = fetch(path)
        warm.append(row)
        print(json.dumps(row), flush=True)
        time.sleep(0.35)
    out = {"first": rows, "warm": warm, "at": time.strftime("%Y-%m-%d %H:%M:%S")}
    with open("agent-tools/_live_perf_now_quiet.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)


if __name__ == "__main__":
    main()
