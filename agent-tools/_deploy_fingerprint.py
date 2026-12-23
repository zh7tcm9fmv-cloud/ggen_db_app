#!/usr/bin/env python3
import gzip
import re
import time
import urllib.request

BASE = "https://ggendb.up.railway.app"
UA = {"User-Agent": "Mozilla/5.0", "Cache-Control": "no-cache", "Accept-Encoding": "gzip"}


def get(path, timeout=40):
    req = urllib.request.Request(BASE + path, headers=UA)
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read()
        status = r.status
        enc = r.headers.get("Content-Encoding") or ""
    ms = int((time.perf_counter() - t0) * 1000)
    body = raw
    if "gzip" in enc.lower() or raw[:2] == b"\x1f\x8b":
        body = gzip.decompress(raw)
    return status, ms, body


def main():
    st, ms, html_b = get("/")
    html = html_b.decode("utf-8", "replace")
    m = re.search(r"__GGEN_APP_VERSION__\s*=\s*\"([^\"]*)\"", html)
    ver = m.group(1) if m else "missing"
    st2, ms2, js_b = get("/static/js/unit_best_pilots.js?probe=" + str(int(time.time())))
    js = js_b.decode("utf-8", "replace")
    fp = "Cross-fill then writes the high-vigor board" in js
    st3, ms3, health_b = get("/health")
    print(
        "home", st, ms, "version", ver,
        "js", st2, ms2, "bytes", len(js), "fingerprint", fp,
        "health", st3, ms3, health_b.decode("utf-8", "replace")[:180],
    )


if __name__ == "__main__":
    main()
