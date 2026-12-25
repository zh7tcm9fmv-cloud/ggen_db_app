# -*- coding: utf-8 -*-
import json
import pathlib

root = pathlib.Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app")
needles = ["Character Stats", "角色能力", "キャラクターステータス", "射擊值", "射撃値", "Ranged", "Melee", "Awaken"]

for loc in ("EN", "JA", "TW", "HK"):
    fp = root / "data" / loc / "lang" / "m_help.json"
    data = json.loads(fp.read_text(encoding="utf-8"))
    rows = data if isinstance(data, list) else data.get("data") or []
    print("====", loc, "rows", len(rows), "====")
    shown = 0
    for row in rows:
        if not isinstance(row, dict):
            continue
        val = str(row.get("value") or "")
        if any(n in val for n in needles):
            print(row.get("id"), val.replace("\n", " | ")[:240])
            shown += 1
            if shown >= 30:
                break
    print("shown", shown)
