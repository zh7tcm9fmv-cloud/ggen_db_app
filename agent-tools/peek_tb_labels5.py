import re
from pathlib import Path
lines = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\static\js\app.js").read_text(encoding="utf-8").splitlines()
keys = ["tb_load", "tb_saved_formations", "tb_formation", "tb_copy_link", "tb_formation_name_placeholder", "tb_code_fail", "tb_pick_supp", "tab_team_builder"]
for n in (474, 475, 476, 477, 493, 497, 714, 778, 780, 782, 784):
    if n > len(lines):
        continue
    line = lines[n - 1]
    print("LINE", n, "len", len(line), "head", line[:40])
    for k in keys:
        m = re.search(r"%s:'((?:\\'|[^'])*)'" % k, line)
        if m:
            print(" ", k, m.group(1))
