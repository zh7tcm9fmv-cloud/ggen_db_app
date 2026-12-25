# -*- coding: utf-8 -*-
import time
import urllib.request

BASE = "http://127.0.0.1:5000"

def hit(path):
    t0 = time.perf_counter()
    req = urllib.request.Request(BASE + path, headers={"Accept-Encoding": "gzip"})
    with urllib.request.urlopen(req, timeout=60) as r:
        body = r.read()
        return (time.perf_counter() - t0) * 1000, r.status, len(body), r.headers.get("X-Cache") or r.headers.get("Age")

paths = [
    "/api/characters?lang=EN&page=1",
    "/api/characters?lang=EN&page=1&sort=Crit",
    "/api/characters?lang=EN&page=1&top_stat=Awaken",
    "/api/units?lang=EN&page=1",
    "/api/units?lang=EN&page=1&sort=CritPhysical",
]
for path in paths:
    cold = hit(path + "&q=zzznomatchperf1")
    warm = hit(path + "&q=zzznomatchperf1")
    print(f"{path}\n  miss {cold[0]:.0f}ms status {cold[1]} bytes {cold[2]}\n  warm {warm[0]:.0f}ms status {warm[1]} bytes {warm[2]}")
