# -*- coding: utf-8 -*-
import gzip
import json
import time
import urllib.request

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
BASE = "https://ggendb.up.railway.app"


def get(path):
    req = urllib.request.Request(
        BASE + path,
        headers={"User-Agent": UA, "Accept": "application/json", "Accept-Encoding": "gzip", "Referer": BASE + "/"},
    )
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=60) as r:
        raw = r.read()
        ms = round((time.perf_counter() - t0) * 1000)
        enc = r.headers.get("Content-Encoding")
        if enc == "gzip":
            raw = gzip.decompress(raw)
        return ms, json.loads(raw), len(raw)


def main():
    html_req = urllib.request.Request(BASE + "/c", headers={"User-Agent": UA})
    html = urllib.request.urlopen(html_req, timeout=30).read().decode("utf-8", "replace")
    css_req = urllib.request.Request(
        BASE + "/static/css/app_shell_bundle.min.css",
        headers={"User-Agent": UA, "Accept-Encoding": "gzip"},
    )
    with urllib.request.urlopen(css_req, timeout=30) as r:
        css = r.read()
        if r.headers.get("Content-Encoding") == "gzip":
            css = gzip.decompress(css)
        css = css.decode("utf-8", "replace")
    print("html sort", "charBrowseSortWrap" in html, "top", "charTopStatWrap" in html)
    print("css half-cell", "browse-sort-cur" in css and "grid-column:span 2" in css.replace(" ", ""))
    print("css hides current", ".browse-sort-cur{display:none}" in css.replace(" ", "") or "browse-sort-cur{display:none}" in css)

    ms, data, _ = get("/api/characters?lang=EN&top_stat=Awaken")
    rows = data.get("rows") or []
    bad = 0
    for row in rows:
        vals = [row.get("Ranged") or 0, row.get("Melee") or 0, row.get("Awaken") or 0]
        if (row.get("Awaken") or 0) != max(vals):
            bad += 1
    print("awaken", ms, "ms", "total", data.get("total"), "page", len(rows), "mismatch", bad, "first", (rows[0] or {}).get("name") if rows else None)

    ms, data, _ = get("/api/characters?lang=EN&sort=Crit")
    rows = data.get("rows") or []
    print("crit", ms, "ms", [(r.get("name"), r.get("Crit")) for r in rows[:3]])

    ms, data, _ = get("/api/units?lang=EN&sort=CritPhysical")
    rows = data.get("rows") or []
    print("phys", ms, "ms", [(r.get("name"), r.get("CritPhysical")) for r in rows[:3]])


if __name__ == "__main__":
    main()
