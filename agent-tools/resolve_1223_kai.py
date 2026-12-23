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


def lang_map(path):
    out = {}
    if not os.path.isfile(path):
        return out
    for r in load(path):
        out[str(r.get("id"))] = str(r.get("value") or "").replace("\n", " | ")
    return out


def nid(v):
    return str(v or "").strip()


# weapon row keys for Tactical Arms EX
for folder, label in ((MD_OLD, "old"), (MD_NEW, "new")):
    print("==", label)
    for r in load(os.path.join(folder, "m_weapon.json")):
        if nid(r.get("Id")) in {"133900015004", "133900015005", "133900015001"}:
            interesting = {k: r.get(k) for k in r if any(s in k for s in ("Trait", "Pattern", "Name", "Id", "Level"))}
            print(interesting)

# trait pattern sets used by those weapons
print("\npattern rows")
w_new = {nid(r.get("Id")): r for r in load(os.path.join(MD_NEW, "m_weapon.json"))}
w_old = {nid(r.get("Id")): r for r in load(os.path.join(MD_OLD, "m_weapon.json"))}
for wid in ("133900015004", "133900015005"):
    print(wid, "old keys trait", {k: w_old[wid].get(k) for k in w_old[wid] if "Trait" in k or "Pattern" in k})
    print(wid, "new keys trait", {k: w_new[wid].get(k) for k in w_new[wid] if "Trait" in k or "Pattern" in k})

# LANG diffs for weapon trait descriptions mentioning HP / POWER
for loc, oldp, newp in (
    ("JA", r"C:\Users\Mikew0911\Desktop\GGen_JA\Lang_MasterData_2026-12-21\m_weapon_trait.json",
     r"C:\Users\Mikew0911\Desktop\GGen_JA\Lang_MasterData_2026-12-23\m_weapon_trait.json"),
    ("EN-repo", os.path.join(APP, "data", "EN", "lang", "m_weapon_trait.json"),
     os.path.join(APP, "data", "EN", "lang", "m_weapon_trait.json")),
):
    pass

ja_old = lang_map(r"C:\Users\Mikew0911\Desktop\GGen_JA\Lang_MasterData_2026-12-21\m_weapon_trait.json")
ja_new = lang_map(r"C:\Users\Mikew0911\Desktop\GGen_JA\Lang_MasterData_2026-12-23\m_weapon_trait.json")
print("\nJA weapon_trait lang diffs", len(ja_old), len(ja_new))
n = 0
for lid in sorted(set(ja_old) | set(ja_new)):
    if ja_old.get(lid) != ja_new.get(lid):
        n += 1
        if n <= 30:
            print(lid)
            print("  old", ja_old.get(lid, "")[:220])
            print("  new", ja_new.get(lid, "")[:220])
print("changed lang ids", n)

# also m_trait lang? weapon effects might live there
for fname in ("m_weapon_trait.json", "m_trait.json"):
    a = lang_map(os.path.join(r"C:\Users\Mikew0911\Desktop\GGen_JA\Lang_MasterData_2026-12-21", fname))
    b = lang_map(os.path.join(r"C:\Users\Mikew0911\Desktop\GGen_JA\Lang_MasterData_2026-12-23", fname))
    diffs = [lid for lid in set(a) | set(b) if a.get(lid) != b.get(lid)]
    print(fname, "lang diffs", len(diffs))

# find current trait text for tactical arms
en = lang_map(os.path.join(APP, "data", "EN", "lang", "m_weapon_trait.json"))
ja = lang_map(os.path.join(APP, "data", "JA", "lang", "m_weapon_trait.json"))
print("\nsearch remaining HP")
for lid, text in ja.items():
    if "残" in text and "HP" in text and "POWER" in text:
        print(lid, text[:200])
        print("  EN", en.get(lid, "")[:200])
