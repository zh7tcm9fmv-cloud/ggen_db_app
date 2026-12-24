import gzip
import json
import time
import urllib.request

BASE = "https://ggendb.up.railway.app"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
PATHS = [
    "/health",
    "/",
    "/api/characters?lang=EN",
    "/api/units?lang=EN",
    "/api/banner_timeline?lang=EN",
    "/api/sp_investment?lang=EN",
    "/api/tag_matrix?lang=EN",
    "/api/debuff_matrix?lang=EN",
    "/api/domination?lang=EN",
    "/api/languages",
]


def fetch(path, timeout=45):
    req = urllib.request.Request(
        BASE + path,
        headers={
            "Accept-Encoding": "gzip",
            "User-Agent": UA,
            "Accept": "application/json,text/html,*/*",
            "Referer": BASE + "/",
        },
    )
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read()
        elapsed = time.perf_counter() - t0
        enc = resp.headers.get("Content-Encoding", "")
        body = gzip.decompress(raw) if enc == "gzip" else raw
        return {
            "path": path,
            "status": resp.status,
            "ms": round(elapsed * 1000),
            "wire": len(raw),
            "decoded": len(body),
            "cache": resp.headers.get("Cache-Control", ""),
        }, body


def main():
    meta, body = fetch("/health")
    payload = json.loads(body)
    mem = payload.get("memory") or {}
    adapt = payload.get("msy_adaptive") or {}
    print("META", json.dumps({
        "ms": meta["ms"],
        "rss_mb": mem.get("rss_mb"),
        "band": adapt.get("band") or payload.get("band"),
        "workers": payload.get("gunicorn_workers"),
        "booting": payload.get("booting"),
        "keys": sorted(payload.keys())[:30],
    }))
    time.sleep(1.2)
    print("PASS1")
    for path in PATHS:
        try:
            row, _ = fetch(path)
            print(json.dumps(row))
        except Exception as e:
            print(json.dumps({"path": path, "error": str(e)}))
        time.sleep(0.35)
    time.sleep(1.0)
    print("PASS2")
    for path in PATHS:
        try:
            row, _ = fetch(path)
            print(json.dumps(row))
        except Exception as e:
            print(json.dumps({"path": path, "error": str(e)}))
        time.sleep(0.35)


if __name__ == "__main__":
    main()
