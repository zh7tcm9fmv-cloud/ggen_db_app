import json
import os

MD_NEW = r"C:\Users\Mikew0911\Desktop\GGen_Database\MasterData_2026-12-23"
MD_OLD = r"C:\Users\Mikew0911\Desktop\GGen_Database\MasterData_2026-12-21"
APP = r"C:\Users\Mikew0911\Desktop\ggen_db_app"


def load(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for k in ("data", "Data", "list"):
            if isinstance(data.get(k), list):
                return data[k]
    return []


def nid(v):
    return str(v or "").strip()


def lang_map(path):
    out = {}
    if not os.path.isfile(path):
        return out
    for r in load(path):
        out[str(r.get("id"))] = str(r.get("value") or "").replace("\n", " | ")
    return out


def index(rows):
    out = {}
    for r in rows:
        key = nid(r.get("Id") or r.get("WeaponTraitId") or "")
        out.setdefault(key, []).append(r)
    return out


for fname in ("m_weapon_trait.json", "m_weapon_trait_change_pattern.json", "m_weapon_status_change_pattern.json"):
    old = load(os.path.join(MD_OLD, fname))
    new = load(os.path.join(MD_NEW, fname))
    print("\n====", fname, "old", len(old), "new", len(new))
    if old and isinstance(old[0], dict):
        print(" keys", sorted(old[0].keys()))
    oi, ni = index(old), index(new)
    changed = 0
    for k in sorted(set(oi) | set(ni)):
        if oi.get(k) != ni.get(k):
            changed += 1
            if changed <= 25:
                print("DIFF", k)
                print("  old", oi.get(k))
                print("  new", ni.get(k))
    print("changed ids", changed)

# Red Frame weapons in weapon_trait
print("\n=== weapon traits for 1339000150 weapons ===")
for folder, label in ((MD_OLD, "old"), (MD_NEW, "new")):
    print("--", label)
    for r in load(os.path.join(folder, "m_weapon_trait.json")):
        blob = json.dumps(r)
        if "1339000150" in blob:
            print(r)

# also search trait descriptions mentioning low HP weapon power
ja = lang_map(os.path.join(APP, "data", "JA", "lang", "m_weapon_trait.json"))
en = lang_map(os.path.join(APP, "data", "EN", "lang", "m_weapon_trait.json"))
print("weapon trait lang counts", len(en), len(ja))

# old vs new LANG for Athrun trait if old lang folder exists
for label, folder in (
    ("JA old", r"C:\Users\Mikew0911\Desktop\GGen_JA\Lang_MasterData_2026-12-21"),
    ("JA new", r"C:\Users\Mikew0911\Desktop\GGen_JA\Lang_MasterData_2026-12-23"),
):
    p = os.path.join(folder, "m_trait.json")
    print(label, "exists", os.path.isfile(p))
    if os.path.isfile(p):
        m = lang_map(p)
        for lid in ("141200000201250102", "141200000202230101", "141200000202230104"):
            print(" ", lid, m.get(lid, "")[:220])
