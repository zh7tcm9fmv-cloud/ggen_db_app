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

traits = {str(r["Id"]): r for r in rows(root / "data/EN/master/m_trait.json")}
lang = {str(r.get("id") or r.get("Id")): (r.get("value") or "") for r in rows(root / "data/EN/lang/m_trait.json")}
twc = {str(r["Id"]): r for r in rows(root / "data/EN/master/m_target_weapon_condition.json")} if (root / "data/EN/master/m_target_weapon_condition.json").exists() else {}
print("twc file", bool(twc), "n", len(twc))
if not twc:
    for p in (root / "data/EN/master").glob("*weapon_condition*"):
        print("cand", p.name)

# character ability linkage
for p in sorted((root / "data/EN/master").glob("*.json")):
    n = p.name.lower()
    if "character" in n and ("abil" in n or "skill" in n):
        print("file", p.name)

skill_traits = rows(root / "data/EN/master/m_character_skill_trait.json")
print("skill trait sample", skill_traits[0] if skill_traits else None)
skill_sets = rows(root / "data/EN/master/m_character_skill_trait_set.json")
print("skill set sample", skill_sets[0] if skill_sets else None)

# count type 62 traits and their weapon conditions
c = collections.Counter()
examples = []
for tid, t in traits.items():
    if int(t.get("TraitTypeIndex") or 0) != 62:
        continue
    tw = str(t.get("TargetWeaponConditionId") or 0)
    cond = twc.get(tw) or {}
    key = (tw, cond.get("WeaponAttributeTypes"), cond.get("AttackAttributeTypes"), cond.get("WeaponTypes"))
    c[key] += 1
    if len(examples) < 15:
        examples.append((tid, t.get("TraitValue"), tw, lang.get(str(t.get("DescriptionLanguageId")), "")[:100].replace("\n"," "), cond))
print("type62 conditions", c)
for e in examples:
    print(e)
