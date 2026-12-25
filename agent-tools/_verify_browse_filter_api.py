# -*- coding: utf-8 -*-
import gzip
import json
import urllib.request

def get(path):
    req = urllib.request.Request(
        "http://127.0.0.1:5000" + path,
        headers={"Accept-Encoding": "gzip"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        raw = r.read()
        if r.headers.get("Content-Encoding") == "gzip":
            raw = gzip.decompress(raw)
        return json.loads(raw)

chars = get("/api/characters?lang=EN&top_stat=Awaken")
rows = chars.get("characters") or chars.get("rows") or chars.get("items") or []
if isinstance(chars, list):
    rows = chars
print("awaken keys", list(chars)[:12] if isinstance(chars, dict) else "list", "n", len(rows))
if rows:
    sample = rows[0]
    print("awaken first", sample.get("name") or sample.get("Name"), "ranged", sample.get("Ranged"), "melee", sample.get("Melee"), "awaken", sample.get("Awaken"))
    bad = 0
    for row in rows:
        vals = [row.get("Ranged") or 0, row.get("Melee") or 0, row.get("Awaken") or 0]
        if row.get("Awaken") != max(vals):
            bad += 1
    print("awaken mismatches", bad, "of", len(rows))

crit = get("/api/characters?lang=EN&sort=Crit&limit=3")
crows = crit.get("characters") or crit.get("rows") or []
print("crit first", [(r.get("name"), r.get("Crit")) for r in crows[:3]])

units = get("/api/units?lang=EN&sort=CritPhysical&limit=3")
urows = units.get("units") or units.get("rows") or []
print("phys first", [(r.get("name"), r.get("CritPhysical")) for r in urows[:3]])
