import json
import os

APP = r"C:\Users\Mikew0911\Desktop\ggen_db_app"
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


def lang_map(path):
    if not os.path.isfile(path):
        return {}
    out = {}
    for r in load(path):
        out[str(r.get("id"))] = str(r.get("value") or "").replace("\n", " | ")
    return out


en_trait = {}
ja_trait = {}
for folder, dest in (
    (os.path.join(APP, "data", "EN", "lang"), "en"),
    (os.path.join(APP, "data", "JA", "lang"), "ja"),
):
    print("lang files sample", folder, [n for n in os.listdir(folder) if "trait" in n or "ability" in n or "weapon" in n][:30])

# dump trait diffs
old_t = {nid(r.get("Id")): r for r in load(os.path.join(MD_OLD, "m_trait.json"))}
new_t = {nid(r.get("Id")): r for r in load(os.path.join(MD_NEW, "m_trait.json"))}
print("\n=== trait changed ===")
for tid, nw in new_t.items():
    ow = old_t.get(tid)
    if ow is None:
        print("ADDED", tid)
        for k, v in nw.items():
            if v not in (None, 0, "0", False, ""):
                print("  ", k, v)
        continue
    if ow != nw:
        print("CHANGED", tid)
        for k in sorted(set(ow) | set(nw)):
            if ow.get(k) != nw.get(k):
                print("  ", k, ow.get(k), "->", nw.get(k))

old_ts = load(os.path.join(MD_OLD, "m_trait_set.json"))
new_ts = load(os.path.join(MD_NEW, "m_trait_set.json"))
print("\n=== trait_set changed/added ===")
old_pairs = {(nid(r.get("Id")), nid(r.get("TraitId"))) for r in old_ts}
new_pairs = {(nid(r.get("Id")), nid(r.get("TraitId"))) for r in new_ts}
print("added pairs", sorted(new_pairs - old_pairs))
print("removed pairs", sorted(old_pairs - new_pairs))

# who references changed trait sets
changed_sets = {a for a, b in (new_pairs - old_pairs) | (old_pairs - new_pairs)}
changed_traits = {tid for tid, nw in new_t.items() if tid not in old_t or old_t[tid] != nw}
print("changed trait ids", sorted(changed_traits))
print("changed sets", sorted(changed_sets))

# map trait set -> abilities
abil_new = load(os.path.join(MD_NEW, "m_ability.json"))
print("\nabilities referencing changed traits/sets")
for r in abil_new:
    blob = json.dumps(r)
    if any(t in blob for t in changed_traits | changed_sets):
        print("ability", r.get("Id"), "traitset", r.get("TraitSetId"), "name", r.get("NameLanguageId"))

# character abilities
print("\n=== char ability sets for Athrun/Mina/Rau ===")
for folder, label in ((MD_OLD, "old"), (MD_NEW, "new")):
    print("--", label)
    for r in load(os.path.join(folder, "m_character_ability_set.json")):
        cid = nid(r.get("CharacterId"))
        if cid in {"1300001701", "1305001400", "1300001802", "1300001700"}:
            print(cid, r)

# unit abilities for Red Frame Kai
print("\n=== Red Frame Kai abilities ===")
for folder, label in ((MD_OLD, "old"), (MD_NEW, "new")):
    print("--", label)
    for r in load(os.path.join(folder, "m_unit_ability_set.json")):
        if nid(r.get("UnitId")) == "1339000150":
            print(r)

# weapons of Red Frame Kai
print("\n=== Red Frame Kai weapons ===")
wpn = {nid(r.get("Id")): r for r in load(os.path.join(MD_NEW, "m_weapon.json"))}
for folder, label in ((MD_OLD, "old"), (MD_NEW, "new")):
    print("--", label)
    for r in load(os.path.join(folder, "m_unit_weapon.json")):
        if nid(r.get("UnitId")) == "1339000150":
            wid = nid(r.get("WeaponId"))
            w = wpn.get(wid) or {}
            print(wid, "trait", w.get("WeaponTraitSetId") or w.get("TraitSetId"), "keys", [k for k in w if "Trait" in k or "Ability" in k or "Effect" in k])

# character status SpMax
print("\n=== char status ===")
for folder, label in ((MD_OLD, "old"), (MD_NEW, "new")):
    print("--", label)
    for r in load(os.path.join(folder, "m_character_status.json")):
        if nid(r.get("Id")) in {"1300001701", "1305001400"}:
            print(r.get("Id"), "Melee", r.get("Melee"), "Max", r.get("MaxMelee"), "Sp", r.get("SpMelee"), "SpMax", r.get("SpMaxMelee"), "Ranged SpMax", r.get("SpMaxRanged"))

# weapon status raw vs notice scale
print("\n=== weapon scale check ===")
for folder, label in ((MD_OLD, "old"), (MD_NEW, "new")):
    print("--", label)
    for r in load(os.path.join(folder, "m_weapon_status.json")):
        if nid(r.get("Id")) in {"130000100004", "130000100090", "130000110003", "130000110090"}:
            p = int(r.get("Power") or 0)
            print(r.get("Id"), "Power", p, "x1.2", int(p * 12 / 10), "En", r.get("En"), "MaxPower", r.get("MaxPower"), "keys", [k for k in r if "Power" in k or "En" in k])
