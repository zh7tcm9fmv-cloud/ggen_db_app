import gzip
import json
import urllib.request
from pathlib import Path

BASE = "https://ggendb.up.railway.app"
headers = {
    "User-Agent": "ggen-load-perf-dashboard/1.2",
    "Accept": "application/json",
    "Accept-Encoding": "gzip",
    "Referer": BASE + "/",
    "Origin": BASE,
    "Sec-Fetch-Site": "same-origin",
    "Sec-Fetch-Mode": "cors",
    "Sec-Fetch-Dest": "empty",
}
req = urllib.request.Request(BASE + "/api/stage/90200004?category=fea&lang=EN&special_ops=1", headers=headers)
with urllib.request.urlopen(req, timeout=25) as resp:
    raw = resp.read()
    if raw[:2] == b"\x1f\x8b":
        raw = gzip.decompress(raw)
    data = json.loads(raw.decode())

sp = data.get("special_ops") or {}
print("RESTRICTIONS")
for r in sp.get("restrictions") or []:
    levels = r.get("levels") or []
    texts = [lv.get("text") for lv in levels]
    print(f"  {r.get('sort')} {r.get('name')} | {r.get('description')}")
    for t in texts:
        print(f"     L: {t}")

blob = json.dumps(data)
for needle in ("Absolute Hit", "Rey Za Burrel", "Support Defense", "Support Attack", "6103401", "ability swap", "Formation"):
    idx = blob.find(needle)
    print("FIND", needle, idx)
    if idx >= 0:
        print("  ctx", blob[max(0, idx - 80): idx + 120])

# stage list sources
req = urllib.request.Request(BASE + "/api/stages?lang=EN&page=1&per_page=1&dir=asc", headers=headers)
with urllib.request.urlopen(req, timeout=25) as resp:
    raw = resp.read()
    if raw[:2] == b"\x1f\x8b":
        raw = gzip.decompress(raw)
    stages = json.loads(raw.decode())
print("STAGES keys", list(stages)[:15])
print("category sample", (stages.get("rows") or stages.get("stages") or [None])[0])
print("total", stages.get("total"), "cats", stages.get("categories") or stages.get("sources"))

# whats new campaigns?
for path in ("/api/whats_new?lang=EN", "/api/banner_timeline?lang=EN"):
    try:
        req = urllib.request.Request(BASE + path, headers=headers)
        with urllib.request.urlopen(req, timeout=25) as resp:
            raw = resp.read()
            if raw[:2] == b"\x1f\x8b":
                raw = gzip.decompress(raw)
            d = json.loads(raw.decode())
        s = json.dumps(d)
        print(path, "campaign" in s.lower(), "Missing Link" in s, "ten times" in s.lower() or "10x" in s.lower() or "EXP" in s)
        if isinstance(d, dict):
            print("  keys", list(d)[:20])
    except Exception as e:
        print(path, e)
