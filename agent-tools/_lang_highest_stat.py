# -*- coding: utf-8 -*-
"""Search official LANG for short labels that could name the highest-stat filter."""
import json
import pathlib
import re

root = pathlib.Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app")

needles = {
    "EN": [
        "highest", "Highest", "Ranged", "Melee", "Awaken",
        "Ranged Value", "Melee Value", "Awaken Value",
    ],
    "JA": ["最高", "射撃", "格闘", "覚醒", "射撃値", "格闘値", "覚醒値"],
    "TW": ["最高", "射擊", "格鬥", "覺醒", "射擊值", "格鬥值", "覺醒值"],
    "HK": ["最高", "射擊", "格鬥", "覺醒", "射擊值", "格鬥值", "覺醒值"],
}

short_re = re.compile(r"^.{1,24}$")


def rows_of(data):
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ("data", "Data", "rows", "Rows"):
            if isinstance(data.get(key), list):
                return data[key]
        if data and all(isinstance(v, str) for v in list(data.values())[:5]):
            return [{"id": k, "value": v} for k, v in data.items()]
    return []


for loc, words in needles.items():
    lang = root / "data" / loc / "lang"
    print("====", loc, "====")
    if not lang.exists():
        print(" missing")
        continue
    hits = []
    exact = []
    for fp in sorted(lang.glob("*.json")):
        try:
            data = json.loads(fp.read_text(encoding="utf-8"))
        except Exception as exc:
            print(" fail", fp.name, exc)
            continue
        for row in rows_of(data):
            if not isinstance(row, dict):
                continue
            val = str(row.get("value") or row.get("Value") or "")
            rid = row.get("id") or row.get("Id") or ""
            if val in words:
                exact.append((fp.name, rid, val))
            low = val.lower()
            if any(w.lower() in low for w in words) and short_re.match(val.replace("\n", " ")):
                if val not in words:
                    hits.append((fp.name, rid, val.replace("\n", " | ")))
    print("EXACT", len(exact))
    for item in exact[:40]:
        print(" ", item)
    print("SHORT CONTAINS", len(hits))
    for item in hits[:50]:
        print(" ", item)

# column labels already used by the site
js = (root / "static/js/app.js").read_text(encoding="utf-8")
for key in ("col_ranged", "col_melee", "col_awaken", "char_grid_stat_ranged", "char_grid_stat_melee", "char_grid_stat_awaken"):
    ms = re.findall(re.escape(key) + r":'([^']*)'", js)
    print(key, ms[:8])
