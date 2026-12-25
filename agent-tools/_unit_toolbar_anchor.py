# -*- coding: utf-8 -*-
from pathlib import Path
html = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\templates\index.html").read_text(encoding="utf-8")
i = html.find('id="panel-units"')
chunk = html[i:i+25000]
for needle in ['id="unitRoleWrap"', 'id="unitReleaseWrap"', 'id="unitSourceWrap"', 'id="unitBrowseFiltersClearBtn"', 'unitListStatToggles']:
    j = chunk.find(needle)
    print(needle, j)
    if j >= 0:
        print(chunk[max(0, j-80):j+120].replace("\n", " "))
        print("---")
