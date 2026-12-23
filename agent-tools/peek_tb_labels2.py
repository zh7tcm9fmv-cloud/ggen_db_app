import re
from pathlib import Path
src = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\static\js\app.js").read_text(encoding="utf-8")
keys = [
    "tb_load",
    "tb_saved_formations",
    "tb_formation",
    "tb_copy_link",
    "tb_formation_name_placeholder",
    "tb_code_fail",
    "tb_squad1",
    "tb_squad2",
]
# T.EN starts at const T={EN:{
en = src.split("TW:{", 1)[0]
for k in keys:
    m = re.search(rf"{k}:'([^']*)'", en)
    print("EN", k, m.group(1) if m else "MISSING in T.EN head")
for assign, label in (("Object.assign(T.EN,", "EN assign"), ("Object.assign(T.TW,", "TW"), ("Object.assign(T.HK,", "HK"), ("Object.assign(T.JA,", "JA")):
    idx = src.find(assign)
    chunk = src[idx:idx + 80000] if idx >= 0 else ""
    for k in keys:
        m = re.search(rf"{k}:'([^']*)'", chunk)
        if m:
            print(label, k, m.group(1))
