import gzip
import json
import time
import urllib.request

BASE = "https://ggendb.up.railway.app"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json,text/html,*/*",
    "Accept-Encoding": "gzip",
    "Referer": BASE + "/",
}


def fetch(path):
    req = urllib.request.Request(BASE + path, headers=HEADERS)
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=60) as resp:
        body = resp.read()
        return {
            "status": resp.status,
            "ms": round((time.perf_counter() - t0) * 1000),
            "bytes": len(body),
            "enc": resp.headers.get("Content-Encoding"),
            "cache": resp.headers.get("Cache-Control"),
        }


def health():
    req = urllib.request.Request(BASE + "/health", headers=HEADERS)
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=30) as resp:
        raw = resp.read()
        ms = round((time.perf_counter() - t0) * 1000)
        if resp.headers.get("Content-Encoding") == "gzip":
            raw = gzip.decompress(raw)
        data = json.loads(raw.decode())
    mem = data.get("memory") or {}
    adapt = mem.get("msy_adaptive") or {}
    return {
        "ms": ms,
        "rss_mb": mem.get("rss_mb"),
        "band": adapt.get("band"),
        "rpm": adapt.get("requests_per_min"),
        "workers": mem.get("gunicorn_workers"),
        "browse": data.get("browse_ready"),
        "booting": data.get("booting"),
        "alert": mem.get("traffic_alert"),
    }


print("health", json.dumps(health()))
for path in [
    "/",
    "/newyear2027",
    "/health",
    "/api/character/1850001501",
    "/api/unit/1339000150",
    "/static/js/app.min.js",
    "/static/css/app_shell_bundle.min.css",
    "/static/css/ny2027_countdown.css",
    "/static/js/ny2027_countdown.js",
]:
    cold = fetch(path)
    warm = fetch(path)
    print(path, "cold", cold, "warm", warm)
