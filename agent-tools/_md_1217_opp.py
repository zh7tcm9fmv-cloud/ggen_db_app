import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app")
MD = Path(r"C:\Users\Mikew0911\Desktop\GGen_Database\MasterData_2026-12-17")
LANG = Path(r"C:\Users\Mikew0911\Desktop\GGen_Database\Lang_MasterData_2026-12-17")
TW = Path(r"C:\Users\Mikew0911\Desktop\GGen_TW\Lang_MasterData_2026-12-17")
JST = timezone(timedelta(hours=9))
NOW = datetime(2026, 12, 20, 1, 50, tzinfo=JST)


def load(path):
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def lmap(folder, name):
    out = {}
    for r in load(folder / name):
        if isinstance(r, dict):
            k = r.get("id", r.get("Id"))
            if k is not None:
                out[str(k)] = r.get("value") or r.get("Value") or ""
    return out


def sched_window(s):
    st = int(s.get("StartDatetime") or 0)
    en = int(s.get("EndDatetime") or 0)
    if st > 10**12:
        st //= 1000
        en //= 1000
    return st, en


# coverage: filenames mentioned in code (include static)
parts = []
for folder in (ROOT / "app.py", ROOT / "wsgi.py"):
    if folder.exists():
        parts.append(folder.read_text(encoding="utf-8", errors="ignore"))
for base in (ROOT / "scripts", ROOT / "templates", ROOT / "static" / "js"):
    if not base.exists():
        continue
    for p in base.rglob("*"):
        if p.is_file() and p.suffix.lower() in {".py", ".js", ".html", ".mjs"}:
            parts.append(p.read_text(encoding="utf-8", errors="ignore"))
corpus = "\n".join(parts)
unused = []
used = []
for p in sorted(MD.glob("m_*.json")):
    if p.stem in corpus or p.name in corpus:
        used.append(p.stem)
    else:
        unused.append(p.stem)
print("tables", len(used) + len(unused), "mentioned", len(used), "not mentioned", len(unused))

# story event names
ev_lang = lmap(LANG, "m_event.json")
events = {str(r["Id"]): r for r in load(MD / "m_event.json")}
print("\n== story events ==")
story_stage_ids = set()
for r in load(MD / "m_story_event_boss_stage.json"):
    story_stage_ids.add(str(r.get("StageId")))
chal = load(MD / "m_story_event_challenge_stage.json")
print("challenge stages", len(chal), "boss stages", len(load(MD / "m_story_event_boss_stage.json")))
if chal:
    print("challenge keys", list(chal[0].keys()))
for r in load(MD / "m_story_event.json"):
    eid = str(r.get("EventId") or r.get("Id"))
    e = events.get(eid) or events.get(str(r.get("Id"))) or {}
    name = ""
    for k in ("TitleLanguageId", "EventNameLanguageId", "NameLanguageId"):
        name = ev_lang.get(str(e.get(k)), "") or name
    sched = {str(s["Id"]): s for s in load(MD / "m_schedule.json")}.get(str(e.get("ScheduleId")))
    window = ""
    active = False
    if sched:
        st, en = sched_window(sched)
        window = f"{datetime.fromtimestamp(st, JST):%Y-%m-%d}..{datetime.fromtimestamp(en, JST):%Y-%m-%d}"
        active = st <= NOW.timestamp() <= en
    print(r.get("Id"), "event", eid, ("ACTIVE" if active else ""), window, name[:70], "bonus", e.get("EventBonusSetId"))

# event bonus sample for Missing Link 200020 / 200021
print("\n== event bonus rows ==")
eb = load(MD / "m_event_bonus.json")
print("m_event_bonus", len(eb), "keys", list(eb[0].keys()) if eb else None)
print("sample", eb[:2])
for name in ("m_event_bonus_unit.json", "m_event_bonus_series.json", "m_event_bonus_tag.json", "m_event_bonus_item_drop_rate.json", "m_event_bonus_drop_up.json"):
    p = MD / name
    if p.exists():
        rows = load(p)
        print(name, len(rows), "keys", list(rows[0].keys()) if rows else None, "sample", rows[0] if rows else None)

print("event bonus files", [p.name for p in MD.glob("m_event_bonus*.json")])

# ability display via trait_set_detail lang
tsd = lmap(LANG, "m_trait_set_detail.json")
print("\ntrait_set_detail lang", len(tsd))
abil_lang_candidates = list(LANG.glob("*abil*"))
print("abil lang", [p.name for p in abil_lang_candidates])
# search language files for ability name id pattern 14...
# print trait set detail rows for new sets
for r in load(MD / "m_trait_set_detail.json"):
    if r.get("TraitSetId") in (610340101, 610360100, 613340101, 407540100, 407550100):
        print("TSD", r, "lang", (tsd.get(str(r.get("NameLanguageId") or r.get("DescriptionLanguageId") or "")) or "")[:80])

# ability names often in m_language or char skill. Search all lang for DescriptionLanguageId of trait
# already have trait desc.

# SO ability swaps with resolved ability trait text
print("\n== SO ability swaps Destiny ==")
trait_by_set = {}
for r in load(MD / "m_trait.json"):
    pass
abil = {r["Id"]: r for r in load(MD / "m_ability.json")}
tl = lmap(LANG, "m_trait.json")
traits = {r["Id"]: r for r in load(MD / "m_trait.json")}
tsd_rows = load(MD / "m_trait_set_detail.json")


def ability_text(aid):
    if not aid:
        return "(none)"
    a = abil.get(aid)
    if not a:
        return f"ability {aid} missing"
    tsid = a.get("TraitSetId")
    lines = []
    for d in tsd_rows:
        if d.get("TraitSetId") == tsid:
            tr = traits.get(d.get("TraitId")) or {}
            lines.append((tl.get(str(tr.get("DescriptionLanguageId"))) or "")[:90])
    return " | ".join(x for x in lines if x) or f"set {tsid}"


for r in load(MD / "m_invasion_restriction_event_ability.json"):
    if str(r.get("Id", "")).startswith("90200004") or str(r.get("Id", "")).startswith("90200001"):
        print(r["Id"], "npc", r.get("MapNpcId"), r.get("BeforeAbilityId"), "->", r.get("AfterAbilityId"))
        print("   before", ability_text(r.get("BeforeAbilityId")))
        print("   after ", ability_text(r.get("AfterAbilityId")))

print("\nformation filter generate", len(load(MD / "m_invasion_restriction_event_formation_filter_generate.json")))
ff = load(MD / "m_invasion_restriction_event_formation_filter_generate.json")
print("ff keys", list(ff[0].keys()) if ff else None, "sample", ff[0] if ff else None)
print("ff 90200004", sum(1 for r in ff if str(r.get("Id", "")).startswith("90200004") or str(r.get("InvasionRestrictionEventRestrictionId", "")).startswith("90200004")))

# battle condition rows
print("\nbattle conditions")
for r in load(MD / "m_invasion_restriction_event_battle_condition.json"):
    if str(r.get("Id", "")).startswith("90200004"):
        print(r)

# unit profile vs collection book
print("\n== profile vs collection ==")
units = load(MD / "m_unit.json")
print("units", len(units), "with ProfileLanguageId", sum(1 for u in units if u.get("ProfileLanguageId")))
unit_lang = lmap(LANG, "m_unit.json")
ub = {str(r["Id"]): r for r in load(MD / "m_unit_collection_book.json")}
ul = lmap(LANG, "m_unit_collection_book.json")
# collection book id vs unit id
print("collection sample", load(MD / "m_unit_collection_book.json")[0])
gundam = next(u for u in units if u.get("Id") == 1001000100)
print("gundam ProfileLanguageId", gundam.get("ProfileLanguageId"))
print(" profile unit lang", (unit_lang.get(str(gundam.get("ProfileLanguageId"))) or "")[:120])
# find collection book row for gundam
for r in load(MD / "m_unit_collection_book.json"):
    if r.get("UnitId") == 1001000100 or r.get("Id") == 1001000100 or r.get("DefaultUnitId") == 1001000100:
        print("book", r)
        print(" book text", (ul.get(str(r.get("DescriptionLanguageId"))) or "")[:160])
        break
else:
    print("no direct book row; book keys", list(load(MD / "m_unit_collection_book.json")[0].keys()))

# ER strategy vs ER stages
er_stages = [r for r in load(MD / "m_stage.json") if str(r.get("Id", "")).startswith("9052")]
print("\nER 9052 stages", len(er_stages), "strategy rows", len(load(MD / "m_eternal_road_stage_strategy_info.json")))
print("strategy file mentioned", "m_eternal_road_stage_strategy_info" in corpus)
print("tower strategy mentioned", "m_tower_event_stage_strategy_info" in corpus)
print("collection book mentioned", "m_unit_collection_book" in corpus, "m_character_collection_book" in corpus)
print("campaign mentioned", "m_campaign" in corpus)
print("event bonus mentioned", "m_event_bonus" in corpus)
print("warship cruise mentioned", "m_warship_cruise" in corpus)
print("tactical training mentioned", "m_tactical_training" in corpus)
print("character offer mentioned", "m_character_offer" in corpus)
print("login bonus mentioned", "m_login_bonus" in corpus)
print("map event mentioned", "m_map_event" in corpus)
print("field story mentioned", "m_field_story" in corpus)
print("ms dock mentioned", any(x in corpus for x in ("m_ms_dock", "m_dock", "collection_book")))
print("league rank appeal mentioned", "m_league_event_rank_appeal_reward" in corpus)
print("SO ability mentioned", "m_invasion_restriction_event_ability" in corpus)
print("SO battle condition mentioned", "m_invasion_restriction_event_battle_condition" in corpus)
print("SO weapon trait mentioned", "m_invasion_restriction_event_weapon_trait" in corpus)
print("SO formation filter mentioned", "m_invasion_restriction_event_formation_filter" in corpus)

# scenario / training / warship / offers counts
print("\nscenario stages", len(load(MD / "m_scenario_stage.json")))
print("tactical training", len(load(MD / "m_tactical_training_stage.json")))
print("warships", len(load(MD / "m_warship_cruise_warship.json")))
print("character offers", len(load(MD / "m_character_offer.json")) if (MD / "m_character_offer.json").exists() else "missing")
print("offer files", [p.name for p in MD.glob("*offer*")])
print("dock files", [p.name for p in MD.glob("*dock*")])
print("login bonus", len(load(MD / "m_login_bonus.json")))
print("map event files", [p.name for p in MD.glob("m_map_event*.json")])
print("field story files", [p.name for p in MD.glob("*field_story*")])
print("campaigns", len(load(MD / "m_campaign.json")))

# active campaigns
print("\n== active campaigns ==")
sched = {str(r["Id"]): r for r in load(MD / "m_schedule.json")}
clang = lmap(LANG, "m_campaign.json")
active_n = 0
for r in load(MD / "m_campaign.json"):
    s = sched.get(str(r.get("ScheduleId"))) or {}
    if not s:
        continue
    st, en = sched_window(s)
    if st <= NOW.timestamp() <= en:
        active_n += 1
        desc = (clang.get(str(r.get("DescriptionLanguageId"))) or "").replace("<color=#4C81F8>", "").replace("</color>", "")
        print(r["Id"], desc[:110])
print("active", active_n)

# unused player-facing groups
print("\n== unused mentioned? groups ==")
groups = {}
for stem in unused:
    key = stem.split("_")[1] if stem.startswith("m_") else stem
    # better prefix
    parts_s = stem[2:].split("_")
    key = "_".join(parts_s[:2]) if len(parts_s) > 1 else parts_s[0]
    groups.setdefault(key, []).append(stem)
for k in sorted(groups):
    if any(w in k for w in (
        "collection", "campaign", "event_bonus", "warship", "strategy", "tactical",
        "offer", "login", "map_event", "field", "dock", "story", "invasion",
        "character_scout", "ms_", "upgrade", "enhance", "shop", "gasha",
    )):
        print(k, len(groups[k]), groups[k][:8])
