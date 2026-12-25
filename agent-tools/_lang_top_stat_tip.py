# -*- coding: utf-8 -*-
import json
import pathlib

root = pathlib.Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app")

# Pull official Character Stats help lines and short filter words.
for loc in ("EN", "JA", "TW", "HK", "KR"):
    lang = root / "data" / loc / "lang"
    print("====", loc, "exists", lang.exists(), "====")
    if not lang.exists():
        continue
    help_fp = lang / "m_help.json"
    if help_fp.exists():
        data = json.loads(help_fp.read_text(encoding="utf-8"))
        rows = data if isinstance(data, list) else data.get("data") or []
        for row in rows:
            if isinstance(row, dict) and row.get("id") in (170300000001021021, 170200000001021021):
                print("HELP", row.get("id"), str(row.get("value") or "").replace("\n", " | ")[:400])
    needles = {
        "EN": ["Filter", "filter"],
        "JA": ["フィルター", "絞り込み", "絞込"],
        "TW": ["篩選", "過濾"],
        "HK": ["篩選", "過濾"],
        "KR": ["필터", "선별"],
    }[loc]
    shown = 0
    for fp in sorted(lang.glob("*.json")):
        try:
            data = json.loads(fp.read_text(encoding="utf-8"))
        except Exception:
            continue
        rows = data if isinstance(data, list) else (data.get("data") if isinstance(data, dict) else []) or []
        if not isinstance(rows, list):
            continue
        for row in rows:
            if not isinstance(row, dict):
                continue
            val = str(row.get("value") or "")
            if any(n in val for n in needles) and len(val) <= 28:
                print(fp.name, row.get("id"), val.replace("\n", " | "))
                shown += 1
                if shown >= 12:
                    break
        if shown >= 12:
            break
    print("short filter hits", shown)
