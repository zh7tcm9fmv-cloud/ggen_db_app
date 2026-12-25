# -*- coding: utf-8 -*-
import json
import pathlib
import re

root = pathlib.Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app")
js = (root / "static/js/app.js").read_text(encoding="utf-8")
for key in ("col_ranged", "col_melee", "col_awaken"):
    print(key, re.findall(re.escape(key) + r":'([^']*)'", js)[:16])

needles = {
    "EN": ["Filter", "Highest"],
    "JA": ["フィルター", "絞り込み", "最高"],
    "TW": ["篩選", "最高"],
    "HK": ["篩選", "最高"],
    "HR": ["필터", "최고"],
}
for loc, words in needles.items():
    lang = root / "data" / loc / "lang"
    print("====", loc, lang.exists())
    if not lang.exists():
        continue
    help_fp = lang / "m_help.json"
    if help_fp.exists():
        data = json.loads(help_fp.read_text(encoding="utf-8"))
        rows = data if isinstance(data, list) else []
        for row in rows:
            if isinstance(row, dict) and row.get("id") == 170300000001021021:
                print("HELP", str(row.get("value") or "").replace("\n", " | ")[:280])
    shown = 0
    for fp in sorted(lang.glob("*.json")):
        try:
            data = json.loads(fp.read_text(encoding="utf-8"))
        except Exception:
            continue
        rows = data if isinstance(data, list) else []
        for row in rows:
            if not isinstance(row, dict):
                continue
            val = str(row.get("value") or "")
            if any(w in val for w in words) and 1 <= len(val) <= 18:
                print(" ", fp.name, val.replace("\n", " | "))
                shown += 1
                if shown >= 15:
                    break
        if shown >= 15:
            break
