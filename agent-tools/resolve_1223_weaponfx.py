import json
import os

MD_NEW = r"C:\Users\Mikew0911\Desktop\GGen_Database\MasterData_2026-12-23"
MD_OLD = r"C:\Users\Mikew0911\Desktop\GGen_Database\MasterData_2026-12-21"
APP = r"C:\Users\Mikew0911\Desktop\ggen_db_app"


def load(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for k in ("data", "Data", "list"):
            if isinstance(data.get(k), list):
                return data[k]
    return []


def lang_map(path):
    out = {}
    if not os.path.isfile(path):
        return out
    for r in load(path):
        out[str(r.get("id"))] = str(r.get("value") or "").replace("\n", " | ")
    return out


print("master files with weapon/trait:")
for name in sorted(os.listdir(MD_NEW)):
    low = name.lower()
    if "weapon" in low or "trait" in low:
        print(" ", name)

# find files that mention Red Frame weapon ids
needles = ["1339000150", "133900015004", "133900015005"]
print("\n=== files containing Red Frame Kai weapon ids ===")
for name in sorted(os.listdir(MD_NEW)):
    if not name.endswith(".json"):
        continue
    path = os.path.join(MD_NEW, name)
    # skip huge unrelated? just scan
    try:
        text = open(path, encoding="utf-8").read()
    except Exception:
        continue
    if any(n in text for n in needles):
        print(name, "size", len(text))

ja_trait = lang_map(os.path.join(APP, "data", "JA", "lang", "m_trait.json"))
en_trait = lang_map(os.path.join(APP, "data", "EN", "lang", "m_trait.json"))
print("\n=== Athrun / Mina trait text ===")
for lid in (
    "141200000201250102",
    "141200000201250103",
    "141200000202230101",
    "141200000202230102",
    "141200000202230103",
    "141200000202230104",
    "141200000202230107",
):
    print(lid)
    print("  EN", en_trait.get(lid, "")[:240])
    print("  JA", ja_trait.get(lid, "")[:240])

# condition sets
print("\n=== condition set diffs ===")
for fname in ("m_trait_condition_set.json", "m_trait_condition.json", "m_condition_set.json"):
    p_old = os.path.join(MD_OLD, fname)
    p_new = os.path.join(MD_NEW, fname)
    if not os.path.isfile(p_new):
        print("missing", fname)
        continue
    old = load(p_old)
    new = load(p_new)
    print(fname, "old", len(old), "new", len(new))
