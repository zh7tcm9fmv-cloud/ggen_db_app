# -*- coding: utf-8 -*-
"""One spaced live sample after the deploy has had time to settle."""
import json
import time
import urllib.request

BASE = "https://ggendb.up.railway.app"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
PATHS = [
    "/health",
    "/",
    "/api/characters?lang=EN",
    "/api/characters?lang=EN&sort=Crit",
    "/api/characters?lang=EN&top_stat=Awaken",
    "/api/units?lang=EN",
    "/api/units?lang=EN&sort=CritPhysical",
    "/api/character/1001000100?lang=EN",
    "/api/unit/1001000150?lang=EN",
    "/api/banner_timeline?lang=EN",
    "/api/sp_investment?lang=EN",
    "/api/tag_matrix?lang=EN",
    "/api/debuff_matrix?lang=EN",
    "/static/js/app.min.js",
    "/static/css/app_shell_bundle.min.css",
]


def fetch(path):
    req = urllib.request.Request(
        BASE + path,
        headers={
            "Accept": "application/json,text/html,*/*",
            "Accept-Encoding": "gzip",
            "User-Agent": UA,
            "Referer": BASE + "/",
        },
    )
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=60) as r:
        body = r.read()
        return {
            "path": path,
            "status": r.status,
            "ms": round((time.perf_counter() - t0) * 1000),
            "bytes": len(body),
            "encoding": r.headers.get("Content-Encoding"),
        }


def main():
    time.sleep(45)
    req = urllib.request.Request(BASE + "/health", headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        payload = json.loads(r.read().decode("utf-8"))
    mem = payload.get("memory") or {}
    adaptive = mem.get("msy_adaptive") or {}
    print(
        "HEALTH",
        json.dumps(
            {
                "booting": payload.get("booting"),
                "browse_ready": payload.get("browse_ready"),
                "rss_mb": mem.get("rss_mb"),
                "band": adaptive.get("band"),
                "rpm": adaptive.get("requests_per_min"),
                "workers": mem.get("gunicorn_workers"),
            }
        ),
    )
    for path in PATHS:
        print("SAMPLE", json.dumps(fetch(path)))
        time.sleep(0.8)


if __name__ == "__main__":
    main()
