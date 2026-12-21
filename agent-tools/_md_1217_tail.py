import gzip
import json
import urllib.request
from pathlib import Path

MD = Path(r"C:\Users\Mikew0911\Desktop\GGen_Database\MasterData_2026-12-17")
LANG = Path(r"C:\Users\Mikew0911\Desktop\GGen_Database\Lang_MasterData_2026-12-17")
JA = Path(r"C:\Users\Mikew0911\Desktop\GGen_JA\Lang_MasterData_2026-12-17")
BASE = "https://ggendb.up.railway.app"
HEADERS = {
    "User-Agent": "ggen-load-perf-dashboard/1.2",
    "Accept": "application/json",
    "Accept-Encoding": "gzip",
    "Referer": BASE + "/",
    "Origin": BASE,
    "Sec-Fetch-Site": "same-origin",
    "Sec-Fetch-Mode": "cors",
    "Sec-Fetch-Dest": "empty",
}


def load(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def lmap(folder, name):
    out = {}
    for r in load(folder / name):
        k = r.get("id", r.get("Id"))
        if k is not None:
            out[str(k)] = r.get("value") or r.get("Value") or ""
    return out


def get(path):
    req = urllib.request.Request(BASE + path, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=25) as resp:
        raw = resp.read()
        if raw[:2] == b"\x1f\x8b":
            raw = gzip.decompress(raw)
        return json.loads(raw.decode())


print("JA collection lang", (JA / "m_unit_collection_book.json").exists(), len(lmap(JA, "m_unit_collection_book.json")) if JA.exists() else "no ja folder")
print("boss name", lmap(LANG, "m_story_event_boss_stage.json").get("130100000002905001") or list(lmap(LANG, "m_story_event_boss_stage.json").items())[:2])
bl = lmap(LANG, "m_story_event_boss_stage.json")
print("boss lang rows", len(bl))
for r in load(MD / "m_story_event_boss_stage.json"):
    if r.get("StoryEventId") in (200020, 200021):
        print(r["StageId"], r["StoryEventId"], "diff", r["StoryEventBossDifficultyTypeIndex"], "rare", r["IsRareBoss"], (bl.get(str(r.get("StageNameLanguageId"))) or "")[:60], "turns", r.get("TurnCountLimit"), "gauges", r.get("HpGaugeCount"))

print("\nseries bonus 200020")
series_lang = lmap(LANG, "m_series.json")
# series name may be m_series or lineage
print("series lang files", [p.name for p in LANG.glob("*series*")][:8])
for r in load(MD / "m_event_bonus_series.json"):
    if str(r.get("EventBonusSeriesSetId", "")).startswith("200020") or str(r.get("EventBonusSeriesSetId", "")).startswith("200021"):
        print(r)

print("\ntower highlight")
tw = load(MD / "m_tower_event_stage_strategy_info.json")[0]
hl = lmap(LANG, "m_tower_event_stage_strategy_info.json")
print("highlight", (hl.get(str(tw.get("HighlightDescriptionLanguageId"))) or "")[:160])
print("tower stages with strategy", len({r["StageId"] for r in load(MD / "m_tower_event_stage_strategy_info.json")}))

print("\nchar collection Amuro")
cb = load(MD / "m_character_collection_book.json")
cl = lmap(LANG, "m_character_collection_book.json")
row = next(r for r in cb if r.get("DefaultCharacterId") == 1001000101)
print((cl.get(str(row.get("DescriptionLanguageId"))) or "")[:200])

print("\nformation filter sample destiny tag level")
# restriction 9020000404 is Test Type formation
levels = [r for r in load(MD / "m_invasion_restriction_event_restriction_level.json") if str(r.get("Id", "")).startswith("9020000404")]
print("test type levels", levels[:3])
ff = load(MD / "m_invasion_restriction_event_formation_filter_generate.json")
if levels:
    lid = levels[0]["Id"]
    hits = [r for r in ff if r.get("InvasionRestrictionEventRestrictionLevelId") == lid]
    print("level", lid, "unit count", len(hits), "sample", [h["Value"] for h in hits[:5]])

print("\nlive challenge list")
for path in (
    "/api/stages?lang=EN&page=1&per_page=5&dir=asc&category=challenge_stage",
    "/api/stages?lang=EN&page=1&per_page=3&dir=desc&category=challenge_stage&sort=stage_number",
):
    try:
        d = get(path)
        print(path, "total", d.get("total"), "cats", [(r.get("id"), r.get("name"), r.get("stage_category")) for r in (d.get("rows") or [])[:5]])
    except Exception as e:
        print(path, e)

for sid in ("2905005", "2906005", "21706004"):
    try:
        d = get(f"/api/stage/{sid}?category=challenge_stage&lang=EN")
        print("chal", sid, d.get("name"), d.get("stage_category"), d.get("event_name"))
    except Exception as e:
        print("chal", sid, getattr(e, "code", e))

wn = get("/api/whats_new?lang=EN")
print("\nwhats new")
for e in wn.get("entries") or []:
    print("-", e.get("kind") or e.get("type"), str(e.get("title") or e.get("name") or e.get("label") or "")[:90])

ml = get("/api/master_league?lang=EN")
print("\nML active", ml.get("active_event_id"))
for s in ml.get("seasons") or []:
    eid = s.get("event_id") or s.get("id")
    if str(eid) in ("300022", "300023") or "20" in str(s.get("name") or s.get("title") or ""):
        print(" season", {k: s.get(k) for k in list(s)[:8]})

# unit acquisition for Todesritter
try:
    u = get("/api/unit/1031000350?lang=EN")
    print("\nTodesritter acq methods", u.get("acquisition_methods") or u.get("acq_methods"))
    print("keys acq", [k for k in u if "acq" in k.lower() or "obtain" in k.lower() or "source" in k.lower()])
except Exception as e:
    print("todes", e)
