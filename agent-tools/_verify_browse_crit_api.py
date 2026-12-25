# -*- coding: utf-8 -*-
import json, urllib.request

BASE = "http://127.0.0.1:5000"

def get(path):
    with urllib.request.urlopen(BASE + path, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))

health = get("/health")
print("health", health.get("ok"), health.get("booting"), health.get("phase"))

base = get("/api/characters?lang=TW&page=1&per_page=10&sort=rarity&dir=desc")
print("base total", base.get("total"), "crit0", (base.get("rows") or [{}])[0].get("Crit"), "name", (base.get("rows") or [{}])[0].get("name"))

for stat in ("Awaken", "Ranged", "Melee"):
    d = get(f"/api/characters?lang=TW&page=1&per_page=50&sort=rarity&dir=desc&top_stat={stat}")
    bad = []
    for row in d.get("rows") or []:
        vals = {"Ranged": int(row.get("Ranged") or 0), "Melee": int(row.get("Melee") or 0), "Awaken": int(row.get("Awaken") or 0)}
        peak = max(vals.values())
        if vals[stat] != peak:
            bad.append((row.get("name"), vals))
    print(stat, "total", d.get("total"), "page", len(d.get("rows") or []), "bad", len(bad), "sample", [(r.get("name"), r.get("Ranged"), r.get("Melee"), r.get("Awaken")) for r in (d.get("rows") or [])[:3]])
    if bad:
        print("  BAD", bad[:3])

crit = get("/api/characters?lang=TW&page=1&per_page=8&sort=Crit&dir=desc")
vals = [int(r.get("Crit") or 0) for r in crit.get("rows") or []]
print("char Crit desc", vals, "sorted", vals == sorted(vals, reverse=True), "names", [r.get("name") for r in crit.get("rows") or []])

units = get("/api/units?lang=TW&page=1&per_page=8&sort=CritAwaken&dir=desc")
uv = [int(r.get("CritAwaken") or 0) for r in units.get("rows") or []]
print("unit CritAwaken", uv, "sorted", uv == sorted(uv, reverse=True))
print(" unit sample", [(r.get("name"), r.get("CritAwaken"), r.get("CritPhysical"), r.get("CritRanged")) for r in (units.get("rows") or [])[:4]])

for key in ("CritPhysical", "CritRanged"):
    d = get(f"/api/units?lang=TW&page=1&per_page=8&sort={key}&dir=desc")
    vals = [int(r.get(key) or 0) for r in d.get("rows") or []]
    print(key, vals, "sorted", vals == sorted(vals, reverse=True), "top", (d.get("rows") or [{}])[0].get("name"))

# SP toggle should be able to change top-stat membership; just confirm API accepts sp=1
sp = get("/api/characters?lang=TW&page=1&per_page=5&sort=Awaken&dir=desc&top_stat=Awaken&sp=1")
print("sp awaken filter total", sp.get("total"), "first", (sp.get("rows") or [{}])[0].get("name"), (sp.get("rows") or [{}])[0].get("Awaken"))
