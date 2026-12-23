import re
from pathlib import Path
lines = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\static\js\app.js").read_text(encoding="utf-8").splitlines()
keys = [
    "ml_calc_import",
    "ml_calc_import_browse",
    "ml_calc_import_drop",
    "ml_calc_import_working",
    "ml_calc_import_fail",
    "ml_calc_import_reject_type",
]
for n in (474, 475, 476, 493, 518, 778, 780, 782, 784, 871):
    if n > len(lines):
        continue
    line = lines[n - 1]
    print("LINE", n)
    for k in keys:
        m = re.search(r"%s:'((?:\\'|[^'])*)'" % k, line)
        if m:
            print(" ", k, m.group(1)[:120])
