# -*- coding: utf-8 -*-
import time
import urllib.request

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
URL = "https://ggendb.up.railway.app/c"

def live():
    req = urllib.request.Request(URL, headers={"User-Agent": UA, "Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=30) as r:
        html = r.read().decode("utf-8", "replace")
    return "charBrowseSortWrap" in html, "charTopStatWrap" in html, len(html)

for i in range(24):
    try:
        sort, top, n = live()
        print(f"poll {i} sort={sort} top={top} html={n}", flush=True)
        if sort and top:
            break
    except Exception as e:
        print(f"poll {i} error {e}", flush=True)
    time.sleep(15)
