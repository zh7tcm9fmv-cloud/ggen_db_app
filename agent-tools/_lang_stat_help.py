# -*- coding: utf-8 -*-
import json
import pathlib

root = pathlib.Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app")
needles = {
    "EN": ["Ranged", "Melee", "Awaken", "pilot stat", "Character Stat"],
    "JA": ["射撃値", "格闘値", "覚醒値"],
    "TW": ["射擊值", "格鬥值", "覺醒值", "射擊", "格鬥", "覺醒"],
    "HK": ["射擊值", "格鬥值", "覺醒值"],
}
files = ["m_help.json", "m_language.json", "m_ui.json", "m_text.json"]

for loc, words in needles.items():
    lang = root / "data" / loc / "lang"
    print("====", loc, "====")
    for name in files:
        fp = lang / name
        if not fp.exists():
            continue
        data = json.loads(fp.read_text(encoding="utf-8"))
        rows = data if isinstance(data, list) else data.get("data") or []
        n = 0
        for row in rows:
            if not isinstance(row, dict):
                continue
            val = str(row.get("value") or "")
            if any(w in val for w in words) and len(val) <= 80:
                print(name, row.get("id"), val.replace("\n", " | "))
                n += 1
                if n >= 25:
                    break
        print(name, "shown", n)

print("help files", [p.name for p in (root / "data/EN/lang").glob("*help*")])
print("lang files sample", sorted(p.name for p in (root / "data/EN/lang").glob("*.json"))[:40])
