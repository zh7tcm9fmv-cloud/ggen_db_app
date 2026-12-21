import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

MD = Path(r"C:\Users\Mikew0911\Desktop\GGen_Database\MasterData_2026-12-17")
OLD = Path(r"C:\Users\Mikew0911\Desktop\GGen_Database\MasterData_2026-12-12")
LANG = Path(r"C:\Users\Mikew0911\Desktop\GGen_Database\Lang_MasterData_2026-12-17")
TW = Path(r"C:\Users\Mikew0911\Desktop\GGen_TW\Lang_MasterData_2026-12-17")
HK = Path(r"C:\Users\Mikew0911\Desktop\GGen_HK\Lang_MasterData_2026-12-17")
JST = timezone(timedelta(hours=9))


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
                out[str(k)] = r.get("value") or r.get("Value") or r.get("Text") or ""
    return out


def show(label, text, n=180):
    t = (text or "").replace("\n", " ")
    print(f"{label}: {t[:n]}")


# collection coverage
ub = load(MD / "m_unit_collection_book.json")
ul = lmap(LANG, "m_unit_collection_book.json")
filled = sum(1 for r in ub if (ul.get(str(r.get("DescriptionLanguageId"))) or "").strip())
print("unit collection", len(ub), "with EN text", filled, "lang rows", len(ul))
cb = load(MD / "m_character_collection_book.json")
cl = lmap(LANG, "m_character_collection_book.json")
cfilled = sum(1 for r in cb if (cl.get(str(r.get("DescriptionLanguageId"))) or "").strip())
print("char collection", len(cb), "with EN text", cfilled, "lang rows", len(cl))
print("TW unit collection lang", len(lmap(TW, "m_unit_collection_book.json")), "exists", (TW / "m_unit_collection_book.json").exists())
print("HK unit collection lang", len(lmap(HK, "m_unit_collection_book.json")), "exists", (HK / "m_unit_collection_book.json").exists())

# campaign names
camps = {str(r["Id"]): r for r in load(MD / "m_campaign.json")}
clang = lmap(LANG, "m_campaign.json")
ctw = lmap(TW, "m_campaign.json")
effects = {str(r["Id"]): r for r in load(MD / "m_campaign_effect.json")}
print("\ncampaign effect keys", list(next(iter(effects.values())).keys()) if effects else None)
for cid in ("126120501", "126120502", "126120503", "425105001", "426064501"):
    c = camps.get(cid) or {}
    print("CAMP", cid)
    show(" EN", clang.get(str(c.get("DescriptionLanguageId")), ""))
    show(" TW", ctw.get(str(c.get("DescriptionLanguageId")), ""))
    print(" effect", effects.get(str(c.get("CampaignEffectId"))))

# ability names - find lang file
print("\nability lang files", [p.name for p in LANG.glob("*ability*")])
# m_ability lang may be inside m_language or separate
for cand in ("m_ability.json", "m_trait.json"):
    print(cand, (LANG / cand).exists())

# ability LANG often lives in a combined file; search name ids from master
new_ids = {6103401, 6103601, 6133401}
# search all lang files for these ability name ids from master rows
abil = [r for r in load(MD / "m_ability.json") if r.get("Id") in new_ids]
print("new ability rows", abil)

# trait text for new traits
old_tr = {r["Id"] for r in load(OLD / "m_trait.json")}
new_tr = [r for r in load(MD / "m_trait.json") if r["Id"] not in old_tr]
print("new traits", len(new_tr))
# find lang containing trait descriptions
trait_lang_files = list(LANG.glob("*trait*"))
print("trait lang files", [p.name for p in trait_lang_files])

# profile titles
pt = lmap(LANG, "m_profile_title.json")
ptw = lmap(TW, "m_profile_title.json")
old_t = {r["Id"] for r in load(OLD / "m_profile_title.json")}
print("\nprofile title lang rows", len(pt))
for r in load(MD / "m_profile_title.json"):
    if r["Id"] in old_t:
        continue
    # guess name field
    keys = [k for k in r.keys() if "Language" in k or "Name" in k]
    print("TITLE", r["Id"], "fields", keys)
    for k in keys:
        val = pt.get(str(r.get(k)), "")
        if val:
            show("  EN " + k, val, 100)
            show("  TW " + k, ptw.get(str(r.get(k)), ""), 100)

# battle conditions
bc = lmap(LANG, "m_invasion_restriction_event_battle_condition.json")
print("\nbattle condition lang", len(bc))
for r in load(MD / "m_invasion_restriction_event_battle_condition.json"):
    if str(r.get("Id", "")).startswith("90200004"):
        show(f"SO {r['Id']} victory", bc.get(str(r.get("VictoryLanguageId")), ""), 160)
        show("  short", bc.get(str(r.get("VictoryShortConditionSentenceLanguageId")), ""), 120)

# ER strategy with text
er = load(MD / "m_eternal_road_stage_strategy_info.json")
erl = lmap(LANG, "m_eternal_road_stage_strategy_info.json")
print("\nER strategy lang rows", len(erl), "file", (LANG / "m_eternal_road_stage_strategy_info.json").exists())
shown = 0
for r in er:
    title = erl.get(str(r.get("TitleLanguageId")), "")
    desc = erl.get(str(r.get("DescriptionLanguageId")), "")
    if title or desc:
        print("ER", r.get("StageId"), "unit", r.get("UnitId"), "char", r.get("CharacterId"))
        show("  title", title, 80)
        show("  desc", desc, 140)
        shown += 1
        if shown >= 4:
            break
print("ER rows with any lang", sum(1 for r in er if erl.get(str(r.get("TitleLanguageId"))) or erl.get(str(r.get("DescriptionLanguageId")))))

# tower
twr = load(MD / "m_tower_event_stage_strategy_info.json")
tl = lmap(LANG, "m_tower_event_stage_strategy_info.json")
print("tower strategy lang", len(tl), "rows with desc", sum(1 for r in twr if (tl.get(str(r.get("DescriptionLanguageId"))) or "").strip()))

# warship names via unit lang? warship lang file
print("warship lang file", (LANG / "m_warship_cruise_warship.json").exists(), "rows", len(lmap(LANG, "m_warship_cruise_warship.json")))
# names may be in m_unit lang
unit_lang = lmap(LANG, "m_unit.json")
print("unit lang rows", len(unit_lang))
w = load(MD / "m_warship_cruise_warship.json")[0]
show("warship name via unit lang", unit_lang.get(str(w.get("NameLanguageId")), ""))

# tactical training
ttl = lmap(LANG, "m_tactical_training_stage.json")
print("tt lang", len(ttl))
for r in load(MD / "m_tactical_training_stage.json")[:3]:
    show("TT " + str(r["StageId"]), ttl.get(str(r.get("StageNameLanguageId")), ""), 80)

# login bonus names
ll = lmap(LANG, "m_login_bonus.json")
print("login lang", len(ll))
sched = {str(r["Id"]): r for r in load(MD / "m_schedule.json")}
now = datetime(2026, 12, 20, 1, 44, tzinfo=JST).timestamp()
for r in load(MD / "m_login_bonus.json"):
    s = sched.get(str(r.get("ScheduleId"))) or {}
    try:
        st = int(s.get("StartDatetime") or 0)
        en = int(s.get("EndDatetime") or 0)
        if st > 10**12:
            st //= 1000
            en //= 1000
    except (TypeError, ValueError):
        continue
    if st <= now <= en:
        show(f"LOGIN {r['Id']}", ll.get(str(r.get("NameLanguageId")), ""), 80)

# story event names from m_event lang
ev = lmap(LANG, "m_event.json")
print("\nstory events:")
for r in load(MD / "m_story_event.json"):
    # event name via m_event
    pass
events = {str(r["Id"]): r for r in load(MD / "m_event.json")}
for r in load(MD / "m_story_event.json"):
    e = events.get(str(r.get("EventId") or r.get("Id"))) or {}
    name = ev.get(str(e.get("EventNameLanguageId") or e.get("NameLanguageId") or ""), "")
    print(r.get("Id"), name[:70], "boss stages", sum(1 for b in load(MD / "m_story_event_boss_stage.json") if b.get("StoryEventId") == r.get("Id")))

# new OP names
print("\nOP lang")
opl = lmap(LANG, "m_option_parts.json")
for oid in (400110, 400111):
    row = next(x for x in load(MD / "m_option_parts.json") if x.get("Id") == oid)
    print(oid, row)
    for k, v in row.items():
        if "Language" in k or "Name" in k or "Sort" in k:
            print(" ", k, v, opl.get(str(v), "")[:60])

# new traits text
print("\nnew trait sample")
print(new_tr[0] if new_tr else None)
