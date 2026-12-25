# -*- coding: utf-8 -*-
import json, urllib.request

def get(path):
    with urllib.request.urlopen("http://127.0.0.1:5000" + path, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))

units = get("/api/units?lang=EN&page=1&per_page=10&sort=CritAwaken&dir=desc")
row = (units.get("rows") or [None])[0]
detail = get("/api/unit/%s?lang=EN" % row["id"])
aw = ph = rg = 0
for w in detail.get("weapons") or []:
    if str(w.get("weapon_type")) == "3" or w.get("is_map"):
        continue
    crit = int(w.get("critical") or 0)
    types = w.get("attack_types") or []
    keys = []
    for t in types:
        if isinstance(t, dict):
            keys.append(str(t.get("key") or "").lower())
        else:
            keys.append(str(t).lower())
    attr = str(w.get("attribute") or "")
    print(w.get("name"), "wt", w.get("weapon_type"), "crit", crit, "atk", keys, "attr", attr, "aa", w.get("attack_attribute"), "aid", w.get("attribute_id"))
    if any("awaken" in k or k == "覚醒" for k in keys) or str(w.get("attack_attribute")) in ("3", "5", "6", "7"):
        aw = max(aw, crit)
    if any("ranged" in k for k in keys) or str(w.get("attack_attribute")) in ("1", "4", "5", "7"):
        rg = max(rg, crit)
    aid = str(w.get("attribute_id") or "")
    if "Physical" in attr or aid in ("1", "4", "5", "7", "8"):
        ph = max(ph, crit)
print("detail max", aw, ph, rg)
print("list", row.get("CritAwaken"), row.get("CritPhysical"), row.get("CritRanged"))
