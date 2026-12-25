# -*- coding: utf-8 -*-
import json, collections, pathlib
root = pathlib.Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app")

def rows(p):
    d = json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
    if isinstance(d, list):
        return d
    for k in ("data", "Data"):
        if isinstance(d.get(k), list):
            return d[k]
    return []

traits = {str(r["Id"]): r for r in rows(root / "data/EN/master/m_trait.json")}
lang = {str(r.get("id") or r.get("Id")): r.get("value") or "" for r in rows(root / "data/EN/lang/m_trait.json")}

# character abilities
abil = rows(root / "data/EN/master/m_character_ability.json")
print("char abil keys", abil[0].keys() if abil else None, "n", len(abil))

# ability -> trait set?
# find files
for p in sorted((root / "data/EN/master").glob("m_*ability*.json")):
    print("master", p.name)
for p in sorted((root / "data/EN/master").glob("m_*trait_set*.json")):
    print("set", p.name)

# skill traits
for name in ["m_character_skill_trait.json", "m_character_skill.json", "m_ability.json", "m_trait_set.json"]:
    p = root / "data/EN/master" / name
    print(name, p.exists())
