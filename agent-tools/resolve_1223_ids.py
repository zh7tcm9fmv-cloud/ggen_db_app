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
        if not isinstance(r, dict):
            continue
        lid = str(r.get("Id") or "")
        text = r.get("Text") or r.get("text") or ""
        if lid:
            out[lid] = str(text).replace("\n", " ")
    return out


def nid(v):
    return str(v or "").strip()


def lb3(v):
    v = int(v or 0)
    return (v * 14) // 10


ja_u = lang_map(os.path.join(APP, "data", "JA", "lang", "m_unit.json"))
en_u = lang_map(os.path.join(APP, "data", "EN", "lang", "m_unit.json"))
ja_c = lang_map(os.path.join(APP, "data", "JA", "lang", "m_character.json"))
en_c = lang_map(os.path.join(APP, "data", "EN", "lang", "m_character.json"))

units = {nid(r.get("Id")): r for r in load(os.path.join(MD_NEW, "m_unit.json"))}
chars = {nid(r.get("Id")): r for r in load(os.path.join(MD_NEW, "m_character.json"))}
ust_new = {nid(r.get("Id")): r for r in load(os.path.join(MD_NEW, "m_unit_status.json"))}
ust_old = {nid(r.get("Id")): r for r in load(os.path.join(MD_OLD, "m_unit_status.json"))}
cst_new = {nid(r.get("Id")): r for r in load(os.path.join(MD_NEW, "m_character_status.json"))}
cst_old = {nid(r.get("Id")): r for r in load(os.path.join(MD_OLD, "m_character_status.json"))}

RARITY = {1: "N", 2: "R", 3: "SR", 4: "SSR", 5: "UR"}

notice_atk = [
    ("Justice (EX)", 8619, 10333),
    ("Gold Frame Amatsu Mina (EX)", 9151, 10966),
    ("Amaterasu ult", 7399, 8868),
    ("Providence", 8122, 9738),
    ("Red Frame Flight", 7625, 9151),
    ("Destiny", 8535, 10666),
    ("Akatsuki Shiranui", 8086, 9702),
    ("Gaia", 7592, 9118),
    ("Gaia MA", 7211, 8736),
    ("Stargazer", 7645, 9171),
    ("Aile Strike", 7581, 9105),
    ("Duel AS", 8506, 9784),
    ("Forbidden", 8506, 9359),
    ("Force Impulse", 7625, 9151),
    ("Abyss", 8075, 9689),
    ("Abyss MA", 7670, 9286),
    ("Dom Trooper", 8569, 9422),
    ("Zamza-Zah", 8506, 9784),
    ("M1 Astray", 8540, 9818),
    ("BuCUE", 7610, 8754),
    ("Moebius nuke", 8506, 10210),
    ("Red Frame R", 8523, 9801),
]

print("=== unit ATK changes 12-21 -> 12-23 ===")
changed = []
for uid, nrow in ust_new.items():
    orow = ust_old.get(uid)
    if not orow:
        continue
    keys = ("Attack", "MaxAttack", "SpAttack", "SpMaxAttack", "Defense", "Hp", "En", "Mobility", "Movement")
    diffs = []
    for k in keys:
        if orow.get(k) != nrow.get(k):
            diffs.append((k, orow.get(k), nrow.get(k)))
    if not diffs:
        continue
    u = units.get(uid) or {}
    rarity = RARITY.get(int(u.get("RarityTypeIndex") or 0), str(u.get("RarityTypeIndex")))
    name_lid = str(u.get("NameLanguageId") or "")
    en = en_u.get(name_lid, "")
    ja = ja_u.get(name_lid, "")
    sp_from = lb3(orow.get("SpMaxAttack"))
    sp_to = lb3(nrow.get("SpMaxAttack"))
    max_from = int(orow.get("MaxAttack") or 0)
    max_to = int(nrow.get("MaxAttack") or 0)
    ult = bool(u.get("IsUltimateDevelopment"))
    changed.append(uid)
    print(f"{uid} {rarity}{' ULT' if ult else ''} {en} | {ja}")
    print(f"  diffs {diffs}")
    print(f"  notice-scale SpMax*1.4 {sp_from}->{sp_to}  Max {max_from}->{max_to}")

print("changed units", len(changed))

print("\n=== notice ATK match ===")
for label, a, b in notice_atk:
    hits = []
    for uid, nrow in ust_new.items():
        orow = ust_old.get(uid)
        if not orow:
            continue
        pairs = [
            ("sp14", lb3(orow.get("SpMaxAttack")), lb3(nrow.get("SpMaxAttack"))),
            ("max", int(orow.get("MaxAttack") or 0), int(nrow.get("MaxAttack") or 0)),
            ("sp", int(orow.get("SpMaxAttack") or 0), int(nrow.get("SpMaxAttack") or 0)),
        ]
        for kind, fr, to in pairs:
            if fr == a and to == b:
                u = units.get(uid) or {}
                name_lid = str(u.get("NameLanguageId") or "")
                hits.append(f"{uid} {kind} {en_u.get(name_lid,'')} / {ja_u.get(name_lid,'')}")
    print(label, a, "->", b, "HITS", len(hits))
    for h in hits:
        print("   ", h)

print("\n=== character stat changes ===")
for cid, nrow in cst_new.items():
    orow = cst_old.get(cid)
    if not orow:
        continue
    diffs = []
    for k in ("Ranged", "Melee", "Defense", "Reaction", "Awaken", "MaxRanged", "SpMaxRanged", "SpRanged"):
        if orow.get(k) != nrow.get(k):
            diffs.append((k, orow.get(k), nrow.get(k)))
    if not diffs:
        continue
    c = chars.get(cid) or {}
    name_lid = str(c.get("NameLanguageId") or "")
    print(cid, en_c.get(name_lid, ""), "|", ja_c.get(name_lid, ""), diffs)

print("\n=== name search ===")
needles = [
    "Justice", "Amatsu", "Amaterasu", "Red Frame", "Providence", "Destiny",
    "Akatsuki", "Gaia", "Stargazer", "Aile", "Duel", "Forbidden", "Impulse",
    "Abyss", "Dom Trooper", "Zamza", "M1 Astray", "BuCUE", "Moebius", "Blitz",
    "Buster", "Athrun", "Mina",
]
for uid, u in units.items():
    name_lid = str(u.get("NameLanguageId") or "")
    en = en_u.get(name_lid, "")
    if any(n.lower() in en.lower() for n in needles):
        if int(u.get("RarityTypeIndex") or 0) == 0:
            continue
        print(uid, RARITY.get(int(u.get("RarityTypeIndex") or 0)), en, "|", ja_u.get(name_lid, ""))
