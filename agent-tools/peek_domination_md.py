import json
import os
from collections import Counter

ROOT = r"C:\Users\Mikew0911\Desktop\ggen_db_app"
master = os.path.join(ROOT, "data", "EN", "master")
lang = os.path.join(ROOT, "data", "EN", "lang")


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def lang_map(name):
    rows = load(os.path.join(lang, name))
    return {str(r.get("id")): r.get("value") for r in rows}


diffs = load(os.path.join(master, "m_domination_difficulty.json"))
outposts = load(os.path.join(master, "m_domination_outpost_battle_stage.json"))
citadels = load(os.path.join(master, "m_domination_citadel_battle.json"))
print("difficulties", len(diffs))
for d in diffs:
    print(" ", d)
print("outposts", len(outposts), "by difficulty", Counter(r["DominationDifficultyId"] for r in outposts))
print("citadels", len(citadels))
print("outpost keys", sorted(outposts[0].keys()))
print("citadel keys", sorted(citadels[0].keys()))

# stage master if present
for fname in ("m_stage.json", "m_map_stage.json"):
    p = os.path.join(master, fname)
    print(fname, os.path.exists(p))

names = lang_map("m_domination_outpost_battle_stage.json")
print("sample outpost names")
for row in outposts[:3]:
    print(row["Id"], names.get(str(row["StageNameLanguageId"])), names.get(str(row["LabelLanguageId"])))

cnames = lang_map("m_domination_citadel_battle.json")
print("citadel names")
for row in citadels:
    print(row["Id"], cnames.get(str(row["StageNameLanguageId"])), cnames.get(str(row["LabelLanguageId"])))

# help / ui strings
help_rows = load(os.path.join(lang, "m_help.json")) if os.path.exists(os.path.join(lang, "m_help.json")) else []
hits = [r for r in help_rows if "ominat" in str(r.get("value", ""))]
print("help hits", len(hits))
for r in hits[:8]:
    print(r.get("id"), str(r.get("value"))[:120])
