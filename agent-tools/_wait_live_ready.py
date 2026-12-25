# -*- coding: utf-8 -*-
import json
import time
import urllib.request

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"

for i in range(20):
    try:
        req = urllib.request.Request(
            "https://ggendb.up.railway.app/health",
            headers={"User-Agent": UA, "Accept": "application/json"},
        )
        t0 = time.perf_counter()
        with urllib.request.urlopen(req, timeout=30) as r:
            payload = json.loads(r.read().decode("utf-8"))
        ms = round((time.perf_counter() - t0) * 1000)
        mem = payload.get("memory") or {}
        adaptive = mem.get("msy_adaptive") or {}
        print(
            json.dumps(
                {
                    "i": i,
                    "ms": ms,
                    "ok": payload.get("ok"),
                    "booting": payload.get("booting"),
                    "phase": payload.get("phase"),
                    "browse_ready": payload.get("browse_ready"),
                    "rss_mb": mem.get("rss_mb"),
                    "band": adaptive.get("band"),
                    "rpm": adaptive.get("requests_per_min"),
                    "workers": mem.get("gunicorn_workers"),
                }
            ),
            flush=True,
        )
        if payload.get("ok") and not payload.get("booting") and payload.get("browse_ready"):
            break
    except Exception as e:
        print(json.dumps({"i": i, "error": str(e)}), flush=True)
    time.sleep(8)
