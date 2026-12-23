#!/usr/bin/env python3
import gzip
import json
import urllib.request

req = urllib.request.Request(
    "https://ggendb.up.railway.app/api/unit/1001000300/best_synergy_pilots?lang=EN&lb_tier=3&def_tier=3&rank_mode=super_crit&top_pilots=10&all_modes=1",
    headers={
        "User-Agent": "Mozilla/5.0",
        "Accept": "application/json",
        "Accept-Encoding": "gzip",
        "Referer": "https://ggendb.up.railway.app/",
    },
)
import time
t0 = time.perf_counter()
with urllib.request.urlopen(req, timeout=40) as r:
    raw = r.read()
ms = int((time.perf_counter() - t0) * 1000)
body = gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw
j = json.loads(body)
print("ms", ms, "source", j.get("source"))
for p in (j.get("pilots") or [])[:3]:
    ch = p.get("char") or {}
    print(p.get("rank"), ch.get("name") if isinstance(ch, dict) else ch, p.get("super_crit_dmg"), p.get("normal_dmg"), p.get("crit_rate"))
