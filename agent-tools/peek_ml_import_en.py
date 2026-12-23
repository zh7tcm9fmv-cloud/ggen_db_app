import re
from pathlib import Path
src = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\static\js\app.js").read_text(encoding="utf-8")
keys = [
    "ml_calc_import",
    "ml_calc_import_browse",
    "ml_calc_import_drop",
    "ml_calc_import_working",
    "ml_calc_import_fail",
    "ml_calc_import_reject_type",
]
# EN strings may live in Object.assign after T.EN
for k in keys:
    ms = list(re.finditer(r"%s:'((?:\\'|[^'])*)'" % k, src))
    print(k, "count", len(ms))
    for m in ms[:6]:
        print(" ", m.group(1)[:140])
