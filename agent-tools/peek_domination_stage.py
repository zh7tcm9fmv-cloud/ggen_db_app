import json
import os

master = r"C:\Users\Mikew0911\Desktop\ggen_db_app\data\EN\master"
lang = r"C:\Users\Mikew0911\Desktop\ggen_db_app\data\EN\lang"


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


stages = {str(r.get("Id")): r for r in load(os.path.join(master, "m_stage.json"))}
for sid in ("93010101", "93010201", "93010501"):
    row = stages.get(sid)
    print("stage", sid, "found", bool(row))
    if row:
        keys = [
            "Id",
            "StageNameLanguageId",
            "RecommendedCombatPower",
            "StageTerrainTypeIndex",
            "SortieRestrictionSetId",
            "ConsumeActionPoint",
            "StageTypeIndex",
        ]
        print({k: row.get(k) for k in keys if k in row or True})
        print(" all keys sample", list(row.keys())[:40])

# difficulty type names from any lang file
for fname in os.listdir(lang):
    if "difficulty" in fname.lower() or "domination" in fname.lower():
        print("lang", fname)

# search EN lang values for EXPERT / NORMAL domination labels
needles = ("EXPERT", "Domination", "DOMINATION", "Only Can Be Sortied", "BOSS STAGE")
for fname in os.listdir(lang):
    if not fname.endswith(".json"):
        continue
    path = os.path.join(lang, fname)
    try:
        rows = load(path)
    except Exception:
        continue
    if not isinstance(rows, list):
        continue
    for r in rows:
        val = str(r.get("value") or "")
        if any(n in val for n in needles) and ("omin" in val or val in ("EXPERT", "NORMAL", "HARD", "VERY HARD") or "BOSS" in val or "Sortied" in val):
            print(fname, r.get("id"), val[:140])
