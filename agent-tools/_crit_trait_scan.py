# -*- coding: utf-8 -*-
import json, collections, pathlib, re
root = pathlib.Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app")

def rows(p):
    d = json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
    if isinstance(d, list):
        return d
    for k in ("data", "Data", "list"):
        if isinstance(d.get(k), list):
            return d[k]
    return []

traits = rows(root / "data/EN/master/m_trait.json")
print("trait sample", traits[0])
# map description ids
lang = {}
for row in rows(root / "data/EN/lang/m_trait.json"):
    lang[str(row.get("id") or row.get("Id"))] = row.get("value") or row.get("Value") or ""

# ability desc
abil_lang_files = list((root / "data/EN/lang").glob("*abil*")) + list((root / "data/EN/lang").glob("*trait*"))
print("lang files", [p.name for p in (root / "data/EN/lang").glob("*.json")][:40])

crit_types = collections.Counter()
samples = []
for t in traits:
    lid = str(t.get("DescriptionLanguageId") or "")
    txt = lang.get(lid, "")
    if re.search(r"Critical", txt, re.I):
        tt = str(t.get("TraitTypeIndex"))
        crit_types[tt] += 1
        if len(samples) < 12:
            samples.append((tt, t.get("TraitValue"), t.get("TraitValue2"), t.get("TargetWeaponConditionId"), txt[:120].replace("\n", " ")))
print("crit trait types", crit_types)
for s in samples:
    print(s)

# character skills mentioning critical
skill_lang = {}
sp = root / "data/EN/lang/m_character_skill.json"
print("skill lang exists", sp.exists())
if sp.exists():
    for row in rows(sp):
        skill_lang[str(row.get("id") or row.get("Id"))] = row.get("value") or ""
    n = 0
    for lid, txt in skill_lang.items():
        if re.search(r"Critical", txt, re.I):
            n += 1
            if n <= 8:
                print("skill", lid, txt[:140].replace("\n", " "))
    print("skill crit lines", n)

# ability descriptions
for cand in ["m_ability.json", "m_trait_set.json", "m_character.json"]:
    p = root / "data/EN/lang" / cand
    print(cand, p.exists())
