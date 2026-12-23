import json
import os
from collections import defaultdict

APP = r"C:\Users\Mikew0911\Desktop\ggen_db_app"
MD_NEW = r"C:\Users\Mikew0911\Desktop\GGen_Database\MasterData_2026-12-23"
MD_OLD = r"C:\Users\Mikew0911\Desktop\GGen_Database\MasterData_2026-12-21"
LANG_JA = os.path.join(APP, "data", "JA", "lang")
LANG_EN = os.path.join(APP, "data", "EN", "lang")
LANG_KR = os.path.join(APP, "data", "HR", "lang")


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
    rows = load(path)
    out = {}
    for r in rows:
        if not isinstance(r, dict):
            continue
        lid = str(r.get("Id") or r.get("id") or "")
        text = r.get("Text") or r.get("text") or r.get("Value") or ""
        if lid:
            out[lid] = str(text)
    return out


def nid(v):
    return str(v or "").strip()


ja_unit = lang_map(os.path.join(LANG_JA, "m_unit.json"))
en_unit = lang_map(os.path.join(LANG_EN, "m_unit.json"))
ja_char = lang_map(os.path.join(LANG_JA, "m_character.json"))
en_char = lang_map(os.path.join(LANG_EN, "m_character.json"))

units = load(os.path.join(MD_NEW, "m_unit.json"))
chars = load(os.path.join(MD_NEW, "m_character.json"))
ust_new = {nid(r.get("UnitId") or r.get("Id")): r for r in load(os.path.join(MD_NEW, "m_unit_status.json"))}
ust_old = {nid(r.get("UnitId") or r.get("Id")): r for r in load(os.path.join(MD_OLD, "m_unit_status.json"))}
cst_new = {nid(r.get("CharacterId") or r.get("Id")): r for r in load(os.path.join(MD_NEW, "m_character_status.json"))}
cst_old = {nid(r.get("CharacterId") or r.get("Id")): r for r in load(os.path.join(MD_OLD, "m_character_status.json"))}

print("unit rows", len(units), "status", len(ust_new), "char", len(chars), len(cst_new))
print("sample unit keys", sorted(units[0].keys())[:25] if units else None)
print("sample status keys", sorted(next(iter(ust_new.values())).keys())[:20] if ust_new else None)
print("sample char keys", sorted(chars[0].keys())[:25] if chars else None)
print("sample char status", sorted(next(iter(cst_new.values())).keys())[:20] if cst_new else None)

# print name language id fields
u0 = units[0]
print("unit name fields", {k: u0.get(k) for k in u0 if "Name" in k or "Language" in k or "Rarity" in k})
c0 = chars[0]
print("char name fields", {k: c0.get(k) for k in c0 if "Name" in k or "Language" in k or "Rarity" in k})
