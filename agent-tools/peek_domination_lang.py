import json
import os

root = r"C:\Users\Mikew0911\Desktop\ggen_db_app\data"
needles = (
    "Domination",
    "DOMINATION",
    "Hell",
    "HELL",
    "Base Domination",
    "HQ Battle",
    "Used Formation",
    "SEASON 1",
)
for loc in ("EN", "JA", "TW", "HK"):
    lang = os.path.join(root, loc, "lang")
    print("====", loc)
    for fname in (
        "m_help.json",
        "m_function_tips_detail_set_content.json",
        "m_domination_season.json",
        "m_profile_title.json",
    ):
        path = os.path.join(lang, fname)
        if not os.path.exists(path):
            continue
        rows = json.load(open(path, encoding="utf-8"))
        for r in rows:
            val = str(r.get("value") or "")
            if any(n in val for n in needles) and len(val) < 80:
                print(fname, r.get("id"), val.replace("\n", " | "))
