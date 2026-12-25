# -*- coding: utf-8 -*-
"""Spaced live performance sample. Prints TTFB and gzip body size."""
import json
import time
import urllib.error
import urllib.request

BASE = "https://ggendb.up.railway.app"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
PATHS = [
    "/health",
    "/",
    "/api/characters?lang=EN",
    "/api/units?lang=EN",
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
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            ttfb = (time.perf_counter() - t0) * 1000
            body = r.read()
            total = (time.perf_counter() - t0) * 1000
            return {
                "path": path,
                "status": r.status,
                "ttfb_ms": round(ttfb),
                "total_ms": round(total),
                "bytes": len(body),
                "encoding": r.headers.get("Content-Encoding"),
                "cache": r.headers.get("Cache-Control"),
            }
    except urllib.error.HTTPError as e:
        body = e.read()
        return {
            "path": path,
            "status": e.code,
            "ttfb_ms": round((time.perf_counter() - t0) * 1000),
            "bytes": len(body),
            "error": body[:180].decode("utf-8", "replace"),
        }


def main():
    req = urllib.request.Request(BASE + "/health", headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        payload = json.loads(r.read().decode("utf-8"))
    print("HEALTH", json.dumps(payload)[:4000])
    for path in PATHS:
        first = fetch(path)
        time.sleep(0.4)
        second = fetch(path)
        print("SAMPLE", json.dumps({"first": first, "second": second}))
        time.sleep(0.5)


if __name__ == "__main__":
    main()
