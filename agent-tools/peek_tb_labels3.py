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
    "tb_pick_supp",
]
markers = [
    ("T.EN", "TW:{"),
]
# find Object.assign blocks by unique start
starts = {
    "EN": "Object.assign(T.EN,{",
    "TW": "Object.assign(T.TW,{",
    "HK": "Object.assign(T.HK,{",
    "JA": "Object.assign(T.JA,{",
}
base = src.split("const T={EN:{", 1)[1]
locales = {
    "EN": base.split("TW:{", 1)[0],
    "TW": base.split("TW:{", 1)[1].split("HK:{", 1)[0],
    "HK": base.split("HK:{", 1)[1].split("JA:{", 1)[0] if "JA:{" in base.split("HK:{", 1)[1][:5000] else base.split("HK:{", 1)[1][:200000],
}
for loc, chunk in locales.items():
    for k in keys:
        m = re.search(rf"(?:^|,){k}:'((?:\\'|[^'])*)'", chunk)
        print(loc, "base", k, m.group(1) if m else "-")
for loc, start in starts.items():
    idx = src.find(start)
    print("assign", loc, "idx", idx)
    if idx < 0:
        continue
    chunk = src[idx:idx + 120000]
    # stop at next Object.assign if present
    nxt = chunk.find("Object.assign(", 20)
    if nxt > 0:
        chunk = chunk[:nxt]
    for k in keys:
        m = re.search(rf"(?:^|,){k}:'((?:\\'|[^'])*)'", chunk)
        if m:
            print(loc, "assign", k, m.group(1))
