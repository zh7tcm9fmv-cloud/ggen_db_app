# -*- coding: utf-8 -*-
import re, pathlib
js = pathlib.Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\static\js\app.js").read_text(encoding="utf-8")
for key in ["col_rarity", "col_defense", "col_reaction", "panel_v_cp"]:
    ms = list(re.finditer(re.escape(key) + r":'([^']*)'", js))
    print(key, [m.group(1) for m in ms[:6]])
