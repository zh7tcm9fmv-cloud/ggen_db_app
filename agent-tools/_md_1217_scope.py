import hashlib
import json
from pathlib import Path

NEW = Path(r"C:\Users\Mikew0911\Desktop\GGen_Database\MasterData_2026-12-17")
OLD = Path(r"C:\Users\Mikew0911\Desktop\GGen_Database\MasterData_2026-12-12")
SITE = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\data\EN\master")


def names(p):
    return {f.name for f in p.glob("*.json")}


def digest(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def rows(p):
    d = json.loads(p.read_text(encoding="utf-8"))
    if isinstance(d, dict):
        for k in ("data", "Data"):
            if isinstance(d.get(k), list):
                return d[k]
        vals = list(d.values())
        if vals and isinstance(vals[0], list):
            return vals[0]
    return d if isinstance(d, list) else []


nn, no, ns = names(NEW), names(OLD), names(SITE)
print("counts new/old/site", len(nn), len(no), len(ns))
print("only new vs old", sorted(nn - no))
print("only old vs new", sorted(no - nn))
print("only site vs new", sorted(ns - nn)[:40], "n", len(ns - nn))
print("only new vs site", sorted(nn - ns)[:40], "n", len(nn - ns))

same = diff = missing = 0
changed = []
for name in sorted(nn & ns):
    if digest(NEW / name) == digest(SITE / name):
        same += 1
    else:
        diff += 1
        changed.append(name)
print("site vs 12-17 same", same, "diff", diff)
print("changed site files", changed[:30], "n", len(changed))

# row deltas vs 12-12 for changed files
print("\n== 12-12 -> 12-17 row deltas ==")
for name in sorted(nn | no):
    a = OLD / name
    b = NEW / name
    if not a.exists():
        print(f"NEW TABLE {name} rows={len(rows(b))}")
        continue
    if not b.exists():
        print(f"REMOVED TABLE {name}")
        continue
    if digest(a) == digest(b):
        continue
    ra, rb = rows(a), rows(b)
    ka = set()
    kb = set()
    if ra and isinstance(ra[0], dict):
        ka = set(ra[0].keys())
    if rb and isinstance(rb[0], dict):
        kb = set(rb[0].keys())
    print(f"{name}: {len(ra)} -> {len(rb)}  keys+{sorted(kb-ka)} keys-{sorted(ka-kb)}")
