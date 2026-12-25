# -*- coding: utf-8 -*-
from pathlib import Path
js = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\static\js\app.js").read_text(encoding="utf-8")
for needle in [
    "browseCritSortBadge(r,'characters')",
    "browseCritSortBadge(r,'units')",
    "S.characters.sort==='Crit'",
    "fmtN(r[S.units.sort])",
    "syncCharTopStatUi();syncBrowseSortSelect",
    "getCharTopStatQuerySuffix",
]:
    print(needle, js.count(needle))
