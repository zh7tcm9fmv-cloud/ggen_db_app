import json
import os

MD_NEW = r"C:\Users\Mikew0911\Desktop\GGen_Database\MasterData_2026-12-23"
MD_OLD = r"C:\Users\Mikew0911\Desktop\GGen_Database\MasterData_2026-12-21"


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


old = {nid(r.get("Id")): r for r in load(os.path.join(MD_OLD, "m_weapon_status.json"))}
new = {nid(r.get("Id")): r for r in load(os.path.join(MD_NEW, "m_weapon_status.json"))}
print("override diffs")
for wid, nrow in new.items():
    orow = old.get(wid)
    if not orow:
        continue
    for k in (
        "OverrideWeaponTraitChangePatternSetId",
        "OverrideWeaponStatusChangePatternSetId",
        "WeaponLevelGrowthPatternSetId",
    ):
        if orow.get(k) != nrow.get(k):
            print(wid, k, orow.get(k), "->", nrow.get(k))

# growth pattern trait set
print("\ngrowth 13007803")
for folder, label in ((MD_OLD, "old"), (MD_NEW, "new")):
    for r in load(os.path.join(folder, "m_weapon_level_growth_pattern_set.json")):
        if nid(r.get("Id")) == "13007803":
            print(label, r)

# old trait pattern for that set, max level
print("\nlookup trait sets")

def traits_for(folder, set_id, level=5):
    out = []
    for r in load(os.path.join(folder, "m_weapon_trait_change_pattern.json")):
        if nid(r.get("WeaponTraitChangePatternSetId")) == str(set_id) and int(r.get("CurrentWeaponLevel") or 0) == level:
            out.append((int(r.get("SlotNumber") or 0), nid(r.get("WeaponTraitId"))))
    out.sort()
    return out

# find growth trait set
for r in load(os.path.join(MD_OLD, "m_weapon_level_growth_pattern_set.json")):
    if nid(r.get("Id")) == "13007803":
        sid = nid(r.get("WeaponTraitChangePatternSetId"))
        print("old growth trait set", sid, "lv5", traits_for(MD_OLD, sid, 5))
        print("new growth trait set same?", )
for r in load(os.path.join(MD_NEW, "m_weapon_level_growth_pattern_set.json")):
    if nid(r.get("Id")) == "13007803":
        sid = nid(r.get("WeaponTraitChangePatternSetId"))
        print("new growth", r, "lv5", traits_for(MD_NEW, sid, 5))

print("override 3013103 lv5", traits_for(MD_NEW, "3013103", 5))
print("override 3013103 lv1", traits_for(MD_NEW, "3013103", 1))
