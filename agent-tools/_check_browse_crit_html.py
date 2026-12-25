# -*- coding: utf-8 -*-
from pathlib import Path
html = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\templates\index.html").read_text(encoding="utf-8")
for needle in ["charTopStatWrap", "charBrowseSort", "unitBrowseSort"]:
    i = html.find(needle)
    print(needle, i)
    print(html[max(0, i-60):i+80].replace("\n", " "))
    print("---")
print("char panel", html.find('id="panel-characters"'), "units", html.find('id="panel-units"'))
