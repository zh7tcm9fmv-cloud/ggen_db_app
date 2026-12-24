"""Quiet live timing probe. Prints TTFB-ish total seconds and gzip bytes."""
import gzip
import json
import time
import urllib.request

BASE = "https://ggendb.up.railway.app"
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
    "/api/domination/stage/93010301?lang=EN",
    "/static/js/app.min.js",
]


def fetch(path, timeout=40):
    req = urllib.request.Request(
        BASE + path,
        headers={
            "Accept-Encoding": "gzip",
            "User-Agent": "ggen-perf-audit",
        },
    )
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read()
        elapsed = time.perf_counter() - t0
        enc = resp.headers.get("Content-Encoding", "")
        cache = resp.headers.get("Cache-Control", "")
        status = resp.status
        body = gzip.decompress(raw) if enc == "gzip" else raw
    return {
        "path": path,
        "status": status,
        "ms": round(elapsed * 1000),
        "wire": len(raw),
        "decoded": len(body),
        "enc": enc,
        "cache": cache,
    }


def main():
    health = fetch("/health")
    print("HEALTH", json.dumps(health))
    try:
        payload = json.loads(
            gzip.decompress(
                urllib.request.urlopen(
                    urllib.request.Request(BASE + "/health", headers={"Accept-Encoding": "gzip"}),
                    timeout=20,
                ).read()
            )
            if health["enc"] == "gzip"
            else urllib.request.urlopen(BASE + "/health", timeout=20).read()
        )
    except Exception:
        payload = json.loads(urllib.request.urlopen(BASE + "/health", timeout=20).read())
    mem = payload.get("memory") or {}
    adapt = payload.get("msy_adaptive") or {}
    print(
        "META",
        json.dumps(
            {
                "rss_mb": mem.get("rss_mb"),
                "band": adapt.get("band"),
                "workers": payload.get("gunicorn_workers"),
                "booting": payload.get("booting"),
                "rpm": payload.get("rpm") or adapt.get("rpm"),
            }
        ),
    )
    # warm pass
    rows = []
    for path in PATHS:
        try:
            rows.append(fetch(path))
        except Exception as e:
            rows.append({"path": path, "error": str(e)})
    print("WARM")
    for row in rows:
        print(json.dumps(row))
    # second warm for cacheable APIs
    print("WARM2")
    for path in PATHS:
        if path in ("/", "/static/js/app.min.js"):
            continue
        try:
            print(json.dumps(fetch(path)))
        except Exception as e:
            print(json.dumps({"path": path, "error": str(e)}))


if __name__ == "__main__":
    main()
