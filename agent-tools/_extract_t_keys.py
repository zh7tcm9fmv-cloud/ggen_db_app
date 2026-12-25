# -*- coding: utf-8 -*-
import re, pathlib
js = pathlib.Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\static\js\app.js").read_text(encoding="utf-8")
for key in ["list_filter_all_skills", "list_filter_all_abilities", "bh_filter_all", "dc_crit_rate", "col_release"]:
    ms = list(re.finditer(re.escape(key) + r":'([^']*)'", js))
    print(key, [m.group(1) for m in ms[:6]])
# JA help critical
import json
for loc, needle in [("JA", "クリティカル"), ("EN", "Critical"), ("HK", "爆擊")]:
    p = pathlib.Path(rf"C:\Users\Mikew0911\Desktop\ggen_db_app\data\{loc}\lang\m_help.json")
    data = json.loads(p.read_text(encoding="utf-8"))
    rows = data if isinstance(data, list) else data.get("data") or []
    for row in rows:
        val = str(row.get("value") or "")
        if needle in val and ("武器" in val or "Weapon" in val or "武裝" in val or "武装" in val or "‧" in val or "- " in val):
            # print the critical line neighborhood
            for line in val.splitlines():
                if needle in line or "Critical" in line:
                    print(loc, line)
            break
