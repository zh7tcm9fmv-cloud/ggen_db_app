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
    for r in load(path):
        out[str(r.get("id"))] = str(r.get("value") or "").replace("\n", " ")
    return out


def nid(v):
    return str(v or "").strip()


en_u = lang_map(os.path.join(APP, "data", "EN", "lang", "m_unit.json"))
ja_u = lang_map(os.path.join(APP, "data", "JA", "lang", "m_unit.json"))
en_c = lang_map(os.path.join(APP, "data", "EN", "lang", "m_character.json"))
ja_c = lang_map(os.path.join(APP, "data", "JA", "lang", "m_character.json"))
en_w = lang_map(os.path.join(APP, "data", "EN", "lang", "m_weapon.json"))
ja_w = lang_map(os.path.join(APP, "data", "JA", "lang", "m_weapon.json"))
en_ab = {}
ja_ab = {}
for loc, dest in (("EN", "en"), ("JA", "ja")):
    p = os.path.join(APP, "data", loc, "lang", "m_ability.json")
    if os.path.isfile(p):
        if loc == "EN":
            en_ab = lang_map(p)
        else:
            ja_ab = lang_map(p)

units = {nid(r.get("Id")): r for r in load(os.path.join(MD_NEW, "m_unit.json"))}
chars = {nid(r.get("Id")): r for r in load(os.path.join(MD_NEW, "m_character.json"))}

ids = [
    "1300000200", "1300000900", "1300001300", "1300001600", "1300002000",
    "1300004000", "1300004450", "1300004600", "1305000100", "1305000350",
    "1307000410", "1330000300", "1330000700", "1330001100", "1330001500",
    "1330002100", "1330002600", "1330004300", "1330006510", "1330006610",
    "1336000200", "1342000100", "1342000101", "1342000102",
]
print("=== changed unit names ===")
for uid in ids:
    u = units.get(uid) or {}
    lid = str(u.get("NameLanguageId") or "")
    print(uid, "rarity", u.get("RarityTypeIndex"), "ult", u.get("IsUltimateDevelopment"), en_u.get(lid), "|", ja_u.get(lid))

print("\n=== name search units ===")
needles = [
    "Justice", "Amatsu", "Amaterasu", "Red Frame", "Kai", "Providence", "Destiny",
    "Akatsuki", "Gaia", "Stargazer", "Aile", "Duel", "Forbidden", "Impulse",
    "Abyss", "Dom Trooper", "Zamza", "M1", "BuCUE", "Moebius", "Blitz",
    "Buster", "Astray",
]
for uid, u in units.items():
    if int(u.get("RarityTypeIndex") or 0) == 0:
        continue
    lid = str(u.get("NameLanguageId") or "")
    en = en_u.get(lid, "")
    ja = ja_u.get(lid, "")
    blob = (en + " " + ja).lower()
    if any(n.lower() in blob for n in needles):
        print(uid, u.get("RarityTypeIndex"), "ult", u.get("IsUltimateDevelopment"), en, "|", ja)

print("\n=== characters Athrun / Mina ===")
for cid, c in chars.items():
    lid = str(c.get("NameLanguageId") or "")
    en = en_c.get(lid, "")
    ja = ja_c.get(lid, "")
    if "Athrun" in en or "Mina" in en or "アスラン" in ja or "ミナ" in ja:
        print(cid, "status", c.get("CharacterStatusId"), "rarity", c.get("RarityTypeIndex"), en, "|", ja)

# weapon status diffs
ws_new = {nid(r.get("Id")): r for r in load(os.path.join(MD_NEW, "m_weapon_status.json"))}
ws_old = {nid(r.get("Id")): r for r in load(os.path.join(MD_OLD, "m_weapon_status.json"))}
print("\n=== weapon status diffs ===")
w_changed = []
for wid, nrow in ws_new.items():
    orow = ws_old.get(wid)
    if not orow:
        continue
    diffs = []
    for k in ("Power", "En", "HitRate", "CriticalRate", "RangeMin", "RangeMax"):
        if orow.get(k) != nrow.get(k):
            diffs.append((k, orow.get(k), nrow.get(k)))
    if diffs:
        w_changed.append(wid)
        print(wid, diffs)
print("weapon status changed", len(w_changed))

# map weapons to units
uw_new = load(os.path.join(MD_NEW, "m_unit_weapon.json"))
wid_to_units = {}
for r in uw_new:
    wid_to_units.setdefault(nid(r.get("WeaponId")), []).append(nid(r.get("UnitId")))

weapons = {nid(r.get("Id")): r for r in load(os.path.join(MD_NEW, "m_weapon.json"))}
print("\n=== changed weapons -> units ===")
for wid in w_changed:
    w = weapons.get(wid) or {}
    lid = str(w.get("NameLanguageId") or "")
    print(wid, en_w.get(lid), "|", ja_w.get(lid), "units", wid_to_units.get(wid))

# weapon row diffs (trait / effect fields)
w_old = {nid(r.get("Id")): r for r in load(os.path.join(MD_OLD, "m_weapon.json"))}
print("\n=== m_weapon field diffs ===")
n = 0
for wid, nw in weapons.items():
    ow = w_old.get(wid)
    if not ow:
        continue
    diffs = []
    for k in sorted(set(ow) | set(nw)):
        if ow.get(k) != nw.get(k):
            diffs.append((k, ow.get(k), nw.get(k)))
    if diffs:
        n += 1
        lid = str(nw.get("NameLanguageId") or "")
        print(wid, en_w.get(lid), "units", wid_to_units.get(wid))
        for d in diffs[:12]:
            print("   ", d)
print("m_weapon changed", n)

# character ability set diffs
def abil_map(folder):
    out = {}
    for r in load(os.path.join(folder, "m_character_ability_set.json")):
        cid = nid(r.get("CharacterId"))
        out.setdefault(cid, []).append(r)
    return out

old_ab = abil_map(MD_OLD)
new_ab = abil_map(MD_NEW)
print("\n=== character ability set row diffs ===")
for cid in sorted(set(old_ab) | set(new_ab)):
    if old_ab.get(cid) != new_ab.get(cid):
        c = chars.get(cid) or {}
        lid = str(c.get("NameLanguageId") or "")
        print(cid, en_c.get(lid), "|", ja_c.get(lid))

# ability trait diffs for characters whose ability ids stayed
print("\n=== m_ability / m_trait diffs count ===")
for fname in ("m_ability.json", "m_trait.json", "m_trait_set.json"):
    old = {nid(r.get("Id")): r for r in load(os.path.join(MD_OLD, fname))}
    new = {nid(r.get("Id")): r for r in load(os.path.join(MD_NEW, fname))}
    changed = [i for i in new if i in old and old[i] != new[i]]
    added = [i for i in new if i not in old]
    print(fname, "changed", len(changed), "added", len(added))
    if fname == "m_ability.json":
        for i in changed[:40]:
            print("  abil", i, en_ab.get(str(new[i].get("NameLanguageId") or ""), ""), "|", ja_ab.get(str(new[i].get("NameLanguageId") or ""), ""))
            for k in sorted(set(old[i]) | set(new[i])):
                if old[i].get(k) != new[i].get(k):
                    print("    ", k, old[i].get(k), "->", new[i].get(k))
