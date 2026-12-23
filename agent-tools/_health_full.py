#!/usr/bin/env python3
import gzip
import json
import time
import urllib.request

req = urllib.request.Request(
    "https://ggendb.up.railway.app/health",
    headers={
        "User-Agent": "Mozilla/5.0",
        "Accept": "application/json",
        "Accept-Encoding": "gzip",
        "Cache-Control": "no-cache",
    },
)
t0 = time.perf_counter()
with urllib.request.urlopen(req, timeout=45) as r:
    raw = r.read()
    enc = r.headers.get("Content-Encoding") or ""
ms = int((time.perf_counter() - t0) * 1000)
body = gzip.decompress(raw) if (raw[:2] == b"\x1f\x8b" or "gzip" in enc.lower()) else raw
j = json.loads(body.decode("utf-8", "replace"))
print("ms", ms)
print(json.dumps(j, indent=2)[:8000])
