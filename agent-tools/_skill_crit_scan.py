# -*- coding: utf-8 -*-
import json, collections, pathlib, re
root = pathlib.Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app")

def rows(p):
    d = json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
    if isinstance(d, list):
        return d
    for k in ("data", "Data"):
        if isinstance(d.get(k), list):
            return d[k]
    return []

lang = {str(r.get("id") or r.get("Id")): (r.get("value") or "") for r in rows(root / "data/EN/lang/m_character_skill_trait.json")}
traits = rows(root / "data/EN/master/m_character_skill_trait.json")
print("skill trait keys", traits[0].keys())
c = collections.Counter()
for t in traits:
    txt = lang.get(str(t.get("DescriptionLanguageId")), "")
    if re.search(r"Critical Rate|critical rate", txt):
        c[str(t.get("TraitTypeIndex"))] += 1
        if c[str(t.get("TraitTypeIndex"))] <= 3:
            print("skill", t.get("TraitTypeIndex"), t.get("TraitValue"), txt[:120].replace("\n", " "))
print("skill crit types", c)

# enums for character skill trait
enums = json.loads((root / "data/game_enums.json").read_text(encoding="utf-8"))
# find CharacterSkillTraitType
found = 0
def walk(o, path=""):
    global found
    if found > 8:
        return
    if isinstance(o, dict):
        for k, v in o.items():
            if "SkillTrait" in str(k) or k in ("CharacterSkillTraitType",):
                print("enum", path, k, str(v)[:200])
                found += 1
            else:
                walk(v, path + "/" + str(k))
walk(enums)
