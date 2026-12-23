import json
import os

master = r"C:\Users\Mikew0911\Desktop\ggen_db_app\data\EN\master"
lang_dir = r"C:\Users\Mikew0911\Desktop\ggen_db_app\data\EN\lang"
sets = json.load(open(os.path.join(master, "m_stage_sortie_restriction_set.json"), encoding="utf-8"))
rows = json.load(open(os.path.join(master, "m_stage_sortie_restriction.json"), encoding="utf-8"))
print("set 130033", [s for s in sets if s.get("StageSortieRestrictionSetId") == 130033])
print("rows 130033", [r for r in rows if r.get("StageSortieRestrictionSetId") == 130033])

# search lang for Rival
for fname in os.listdir(lang_dir):
    if not fname.endswith(".json"):
        continue
    try:
        data = json.load(open(os.path.join(lang_dir, fname), encoding="utf-8"))
    except Exception:
        continue
    if not isinstance(data, list):
        continue
    for r in data:
        val = str(r.get("value") or "")
        if "Rival" in val and ("Sortie" in val or "sortie" in val or "TAG" in val or "Tag" in val):
            print(fname, r.get("id"), val[:160])
