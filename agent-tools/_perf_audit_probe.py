"""Live + local timing probe for the standing load audit."""
import json
import time
import urllib.request

LIVE = "https://ggendb.up.railway.app"
LOCAL = "http://127.0.0.1:5000"

PATHS = [
    "/health",
    "/",
    "/api/characters",
    "/api/units",
    "/api/banner_timeline",
    "/api/sp_investment",
    "/api/tag_matrix",
    "/api/debuff_matrix",
    "/static/js/app.min.js",
    "/static/css/app_shell_bundle.min.css",
    "/newyear2027",
    "/static/css/ny2027_countdown.css",
    "/static/js/ny2027_countdown.js",
    "/static/images/newyear2027/g-ex.webp",
    "/static/images/newyear2027/spec-2-ex.webp",
    "/static/images/newyear2027/ub-ex.webp",
]


def fetch(url, timeout=60):
    req = urllib.request.Request(url, headers={"Accept-Encoding": "gzip", "User-Agent": "ggen-perf-audit"})
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read()
            dt = (time.perf_counter() - t0) * 1000
            return {
                "ok": True,
                "status": resp.status,
                "ms": round(dt),
                "bytes": len(body),
                "enc": resp.headers.get("Content-Encoding") or "",
                "cache": resp.headers.get("Cache-Control") or "",
            }
    except Exception as exc:
        dt = (time.perf_counter() - t0) * 1000
        return {"ok": False, "ms": round(dt), "error": str(exc)[:180]}


def probe(base, paths, label):
    print("===", label, "cold-ish then warm ===")
    for path in paths:
        url = base + path
        cold = fetch(url)
        warm = fetch(url)
        print(path, "cold", cold, "warm", warm)


if __name__ == "__main__":
    # health detail
    for base, label in ((LIVE, "live"), (LOCAL, "local")):
        h = fetch(base + "/health")
        print(label, "health", h)
        try:
            req = urllib.request.Request(base + "/health", headers={"User-Agent": "ggen-perf-audit"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8", "replace"))
            mem = data.get("memory") or {}
            adapt = data.get("msy_adaptive") or {}
            print(label, "rss", mem.get("rss_mb"), "band", adapt.get("band"), "browse", data.get("browse_ready"), "booting", data.get("booting"))
        except Exception as exc:
            print(label, "health json fail", exc)
    probe(LIVE, PATHS[:10], "live")
    probe(LOCAL, PATHS, "local")
