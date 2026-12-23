import re
from pathlib import Path
src = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\static\js\app.js").read_text(encoding="utf-8")
keys = ["tb_load", "tb_saved_formations", "tb_formation", "tb_copy_link", "tb_formation_name_placeholder", "tb_code_fail", "tb_pick_supp"]
for loc in ("EN", "TW", "HK", "JA", "KR"):
    start = "Object.assign(T.%s,{" % loc
    idx = src.find(start)
    print("---", loc, idx)
    if idx < 0:
        continue
    chunk = src[idx:idx + 200000]
    end = chunk.find("});", 20)
    # Object.assign can contain }); inside strings rarely; take first 80k anyway
    chunk = src[idx:idx + 80000]
    for k in keys:
        m = re.search(r"%s:'((?:\\'|[^'])*)'" % k, chunk)
        print(loc, k, m.group(1) if m else "-")
