import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

MD = Path(r"C:\Users\Mikew0911\Desktop\GGen_Database\MasterData_2026-12-17")
OLD = Path(r"C:\Users\Mikew0911\Desktop\GGen_Database\MasterData_2026-12-12")
LANG = Path(r"C:\Users\Mikew0911\Desktop\GGen_Database\Lang_MasterData_2026-12-17")
TW = Path(r"C:\Users\Mikew0911\Desktop\GGen_TW\Lang_MasterData_2026-12-17")
JST = timezone(timedelta(hours=9))
NOW = datetime(2026, 12, 20, 1, 44, tzinfo=JST)


def load(path):
    if not path.exists():
        return []
    d = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(d, dict):
        for k in ("data", "Data"):
            if isinstance(d.get(k), list):
                return d[k]
    return d if isinstance(d, list) else []


def lang_map(folder, name):
    out = {}
    for r in load(folder / name):
        if isinstance(r, dict) and r.get("Id") is not None:
            out[str(r["Id"])] = r.get("Text") or r.get("Name") or r.get("Description") or ""
    return out


def ms_to_jst(v):
    try:
        n = int(v)
    except (TypeError, ValueError):
        return ""
    if n > 10_000_000_000:
        n = n / 1000
    return datetime.fromtimestamp(n, JST).strftime("%Y-%m-%d %H:%M JST")


print("== collection book unit sample ==")
ub = load(MD / "m_unit_collection_book.json")
print("rows", len(ub), "keys", list(ub[0].keys()) if ub else None)
print("sample", ub[0] if ub else None)
ul = lang_map(LANG, "m_unit_collection_book.json")
print("lang rows", len(ul), "sample text", next(iter(ul.values()), "")[:240])

print("\n== character collection book ==")
cb = load(MD / "m_character_collection_book.json")
print("rows", len(cb), "keys", list(cb[0].keys()) if cb else None)
cl = lang_map(LANG, "m_character_collection_book.json")
print("lang", len(cl), "sample", next(iter(cl.values()), "")[:200])

print("\n== event bonus ==")
eb = load(MD / "m_event_bonus.json")
print("bonus rows", len(eb), "keys", list(eb[0].keys()) if eb else None)
print("sample", eb[0] if eb else None)
print("unit rows", len(load(MD / "m_event_bonus_unit.json")), "sample", load(MD / "m_event_bonus_unit.json")[:1])
print("series", load(MD / "m_event_bonus_series.json")[:1])
print("tag", load(MD / "m_event_bonus_tag.json")[:1])

print("\n== campaigns overlapping 2026-12-20 ==")
sched = {str(r.get("Id")): r for r in load(MD / "m_schedule.json")}
camps = load(MD / "m_campaign.json")
print("campaign rows", len(camps), "keys", list(camps[0].keys()) if camps else None)
active = []
for c in camps:
    sid = str(c.get("ScheduleId") or "")
    s = sched.get(sid) or {}
    start = s.get("StartDatetime") or s.get("StartDateTime")
    end = s.get("EndDatetime") or s.get("EndDateTime")
    try:
        st = int(start)
        en = int(end)
        if st > 10_000_000_000:
            st //= 1000
            en //= 1000
        if st <= NOW.timestamp() <= en:
            active.append((c, s))
    except (TypeError, ValueError):
        pass
print("active campaigns", len(active))
clang = lang_map(LANG, "m_campaign.json")
for c, s in active[:12]:
    name = clang.get(str(c.get("NameLanguageId") or c.get("Id")), "")
    print(c.get("Id"), name[:80], ms_to_jst(s.get("StartDatetime")), "->", ms_to_jst(s.get("EndDatetime")), "effect", c.get("CampaignEffectId") or c.get("EffectId"))

print("\n== story event ==")
for name in (
    "m_story_event.json",
    "m_story_event_group.json",
    "m_story_event_boss_stage.json",
    "m_story_event_buff.json",
    "m_story_event_assessment.json",
):
    rows = load(MD / name)
    print(name, len(rows), list(rows[0].keys()) if rows else None)

print("\n== warship cruise ==")
for name in ("m_warship_cruise_warship.json", "m_warship_cruise_general_reward.json", "m_warship_cruise_jackpot_reward.json"):
    rows = load(MD / name)
    print(name, len(rows), rows[0] if rows else None)
wl = lang_map(LANG, "m_warship_cruise_warship.json")
print("warship lang", len(wl), list(wl.items())[:3])

print("\n== eternal / tower strategy ==")
er = load(MD / "m_eternal_road_stage_strategy_info.json")
print("ER strategy", len(er), list(er[0].keys()) if er else None, er[0] if er else None)
print("ER lang", len(lang_map(LANG, "m_eternal_road_stage_strategy_info.json")))
twr = load(MD / "m_tower_event_stage_strategy_info.json")
print("tower strategy", len(twr), list(twr[0].keys()) if twr else None)
print("tower lang", len(lang_map(LANG, "m_tower_event_stage_strategy_info.json")))

print("\n== group formation ==")
gf = load(MD / "m_group_formation_idx.json")
print("formation idx", len(gf), gf[0] if gf else None)
print("unit idx", len(load(MD / "m_group_formation_unit_idx.json")))

print("\n== special ops deeper ==")
for name in (
    "m_invasion_restriction_event_battle_condition.json",
    "m_invasion_restriction_event_ability.json",
    "m_invasion_restriction_event_weapon_trait.json",
    "m_invasion_restriction_event_trait_set.json",
    "m_invasion_restriction_event_formation_filter_generate.json",
):
    rows = load(MD / name)
    print(name, len(rows), rows[0] if rows else None)
bl = lang_map(LANG, "m_invasion_restriction_event_battle_condition.json")
print("battle condition lang", list(bl.items())[:4])

print("\n== new abilities/traits 12-17 ==")
old_ab = {r["Id"] for r in load(OLD / "m_ability.json")}
new_ab = [r for r in load(MD / "m_ability.json") if r["Id"] not in old_ab]
an = lang_map(LANG, "m_ability.json")
for r in new_ab:
    print("ability", r.get("Id"), an.get(str(r.get("NameLanguageId") or r.get("Id")), "")[:80], "traitset", r.get("TraitSetId"))

print("\n== profile titles new ==")
old_t = {r["Id"] for r in load(OLD / "m_profile_title.json")}
tl = lang_map(LANG, "m_profile_title.json")
for r in load(MD / "m_profile_title.json"):
    if r["Id"] not in old_t:
        print(r["Id"], tl.get(str(r.get("TitleNameLanguageId") or r.get("NameLanguageId") or r["Id"]), "")[:80])

print("\n== login bonus active ==")
lb = load(MD / "m_login_bonus.json")
print("login", len(lb), list(lb[0].keys()) if lb else None)
ll = lang_map(LANG, "m_login_bonus.json")
print("login lang", len(ll))

print("\n== ms dock ==")
dock = load(MD / "m_ms_dock_unit.json")
print("dock", len(dock), dock[0] if dock else None)
print("dock lang", len(lang_map(LANG, "m_ms_dock_unit.json")))

print("\n== tactical training ==")
tt = load(MD / "m_tactical_training_stage.json")
print("tt", len(tt), tt[0] if tt else None)
print("tt lang", list(lang_map(LANG, "m_tactical_training_stage.json").items())[:3])

print("\n== character offer ==")
co = load(MD / "m_character_offer.json")
print("offers", len(co), list(co[0].keys()) if co else None)
print("scout", len(load(MD / "m_character_scout_list.json")))

print("\n== map event ==")
print("areas", len(load(MD / "m_map_event_area.json")), "panels buff", len(load(MD / "m_map_event_panel_buff.json")))
print("area lang", list(lang_map(LANG, "m_map_event_area.json").items())[:3])

print("\n== field story ==")
print(load(MD / "m_field_story_event.json"))
print("stages", len(load(MD / "m_field_story_event_stage.json")))
