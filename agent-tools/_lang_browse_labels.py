# -*- coding: utf-8 -*-
import json, os, re, pathlib
root = pathlib.Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app")
js = (root / "static/js/app.js").read_text(encoding="utf-8")
for key in [
    "list_filter_all", "col_ranged", "col_melee", "col_awaken",
    "char_grid_stat_ranged", "char_grid_stat_melee", "char_grid_stat_awaken",
    "bh_weapon_attack_type", "bh_weapon_attr",
]:
    ms = list(re.finditer(re.escape(key) + r":'([^']*)'", js))
    print(key, [m.group(1) for m in ms[:8]])

# LANG files that mention Critical / 爆擊 / 射擊 as short labels
needles = {
    "EN": ["Critical", "Physical", "Ranged", "Awaken"],
    "TW": ["爆擊", "物理", "射擊", "覺醒", "格鬥"],
    "JA": ["クリティカル", "物理", "射撃", "覚醒", "格闘"],
    "HK": ["爆擊", "物理", "射擊", "覺醒"],
}
for loc, words in needles.items():
    lang = root / "data" / loc / "lang"
    if not lang.exists():
        print("no lang", loc)
        continue
    print("===", loc, "short hits ===")
    for fp in sorted(lang.glob("*.json")):
        try:
            data = json.loads(fp.read_text(encoding="utf-8"))
        except Exception:
            continue
        rows = data if isinstance(data, list) else data.get("data") or data.get("Data") or []
        if isinstance(data, dict) and not rows:
            # common shape {id: value} or list under another key
            if all(isinstance(v, str) for v in list(data.values())[:3]):
                rows = [{"id": k, "value": v} for k, v in data.items()]
        if not isinstance(rows, list):
            continue
        for row in rows:
            if not isinstance(row, dict):
                continue
            val = str(row.get("value") or row.get("Value") or "")
            if val in words or (len(val) <= 12 and any(val == w for w in words)):
                print(fp.name, row.get("id") or row.get("Id"), val)
