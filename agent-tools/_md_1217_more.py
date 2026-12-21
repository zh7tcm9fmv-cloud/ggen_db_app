import gzip
import json
import urllib.request
from pathlib import Path

MD = Path(r"C:\Users\Mikew0911\Desktop\GGen_Database\MasterData_2026-12-17")
OLD = Path(r"C:\Users\Mikew0911\Desktop\GGen_Database\MasterData_2026-12-12")
LANG = Path(r"C:\Users\Mikew0911\Desktop\GGen_Database\Lang_MasterData_2026-12-17")
TW = Path(r"C:\Users\Mikew0911\Desktop\GGen_TW\Lang_MasterData_2026-12-17")


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def lmap(folder, name):
    out = {}
    p = folder / name
    if not p.exists():
        return out
    for r in load(p):
        k = r.get("id", r.get("Id"))
        if k is not None:
            out[str(k)] = r.get("value") or r.get("Value") or ""
    return out


tl = lmap(LANG, "m_trait.json")
tt = lmap(TW, "m_trait.json")
old_tr = {r["Id"] for r in load(OLD / "m_trait.json")}
print("== new traits ==")
for r in load(MD / "m_trait.json"):
    if r["Id"] in old_tr:
        continue
    print(r["Id"], "type", r.get("TraitTypeIndex"), "val", r.get("TraitValue"))
    print(" EN", (tl.get(str(r.get("DescriptionLanguageId"))) or "")[:180])
    print(" TW", (tt.get(str(r.get("DescriptionLanguageId"))) or "")[:120])

# which units/ops use new trait sets
new_sets = {610340101, 610360100, 613340101, 407540100, 407550100}
print("\n== ability trait sets on units ==")
# ability sets
for r in load(MD / "m_unit_ability_set.json"):
    if r.get("AbilityId") in (6103401, 6103601, 6133401):
        print(r)

print("\n== story event names ==")
ev = lmap(LANG, "m_event.json")
events = {str(r["Id"]): r for r in load(MD / "m_event.json")}
# print event keys
print("event keys", list(next(iter(events.values())).keys())[:12])
for sid in (200018, 200020, 200021):
    e = events.get(str(sid)) or {}
    # try common name fields
    for k in e:
        if "Language" in k or "Name" in k:
            val = ev.get(str(e.get(k)), "")
            if val:
                print(sid, k, val[:80])

print("\n== event bonus link to events ==")
# m_event may have EventBonusSetId
sample_e = next(iter(events.values()))
print([k for k in sample_e if "Bonus" in k or "bonus" in k])
bonus_events = []
for e in events.values():
    for k, v in e.items():
        if "Bonus" in k and v:
            bonus_events.append((e.get("Id"), k, v))
print("events with bonus fields", len(bonus_events))
print(bonus_events[:8])

print("\n== warship names ==")
wl = lmap(LANG, "m_warship_cruise_warship.json")
wtw = lmap(TW, "m_warship_cruise_warship.json")
for r in load(MD / "m_warship_cruise_warship.json")[:5]:
    print(r["Id"], wl.get(str(r.get("NameLanguageId")), "")[:40], "|", wtw.get(str(r.get("NameLanguageId")), "")[:30])

print("\n== character profile sample ==")
ch = load(MD / "m_character_collection_book.json")[0]
cl = lmap(LANG, "m_character_collection_book.json")
print(ch)
print((cl.get(str(ch.get("DescriptionLanguageId"))) or "")[:220])

print("\n== SO destiny ability swap ==")
abil_trait = {}
# print ability rows for 6102303 / 6103603 names via trait set detail? skip
for r in load(MD / "m_invasion_restriction_event_ability.json"):
    if str(r.get("Id", "")).startswith("90200004"):
        print(r)

print("weapon trait row", load(MD / "m_invasion_restriction_event_weapon_trait.json"))
wtl = lmap(LANG, "m_weapon_trait.json")
wt = next(r for r in load(MD / "m_weapon_trait.json") if r.get("Id") == 310400901)
print("weapon trait", wt)
print(" EN", (wtl.get(str(wt.get("DescriptionLanguageId") or wt.get("NameLanguageId") or "")) or "")[:160])

# live special ops
BASE = "https://ggendb.up.railway.app"
headers = {
    "User-Agent": "ggen-load-perf-dashboard/1.2",
    "Accept": "application/json",
    "Accept-Encoding": "gzip",
    "Referer": BASE + "/",
    "Origin": BASE,
    "Sec-Fetch-Site": "same-origin",
    "Sec-Fetch-Mode": "cors",
    "Sec-Fetch-Dest": "empty",
}
for path in (
    "/api/stage/90200004?category=fea&lang=EN",
    "/api/unit/1333000100?lang=EN",
    "/api/option_parts/400110?lang=EN",
):
    req = urllib.request.Request(BASE + path, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            raw = resp.read()
            if raw[:2] == b"\x1f\x8b":
                raw = gzip.decompress(raw)
            data = json.loads(raw.decode())
        if "90200004" in path:
            print("\nLIVE SO", {k: data.get(k) for k in ("id", "name", "special_ops_available", "event_id", "stage_category")})
            so = data.get("special_ops") or {}
            print(" special_ops keys", list(so)[:12] if isinstance(so, dict) else type(so))
            if isinstance(so, dict):
                print(" restrictions", len(so.get("restrictions") or []), "missions", len(so.get("missions") or []), "event", so.get("event_id"))
        elif "1333000100" in path:
            print("\nLIVE UNIT", data.get("name"), "abilities", len(data.get("abilities") or data.get("ability") or []))
            print(" keys", [k for k in data.keys() if "profile" in k or "desc" in k or "book" in k or "lore" in k])
        else:
            print("\nLIVE OP", data.get("name") or data.get("error"), "keys", list(data)[:8])
    except Exception as e:
        print("LIVE ERR", path, type(e).__name__, e)
