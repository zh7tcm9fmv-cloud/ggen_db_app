import gzip
import json
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

MD = Path(r"C:\Users\Mikew0911\Desktop\GGen_Database\MasterData_2026-12-17")
LANG = Path(r"C:\Users\Mikew0911\Desktop\GGen_Database\Lang_MasterData_2026-12-17")
TW = Path(r"C:\Users\Mikew0911\Desktop\GGen_TW\Lang_MasterData_2026-12-17")
JST = timezone(timedelta(hours=9))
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


def window(s):
    st = int(s.get("StartDatetime") or 0)
    en = int(s.get("EndDatetime") or 0)
    if st > 10**12:
        st //= 1000
        en //= 1000
    return datetime.fromtimestamp(st, JST), datetime.fromtimestamp(en, JST)


sched = {str(r["Id"]): r for r in load(MD / "m_schedule.json")}
print("== campaign windows ==")
for r in load(MD / "m_campaign.json"):
    if r["Id"] in (126120501, 126120502, 126120503, 425105001, 426064501):
        s = sched.get(str(r.get("ScheduleId"))) or {}
        if s:
            a, b = window(s)
            print(r["Id"], a, "->", b)

print("\n== Missing Link bonus units 200020/200021 ==")
bonus = {r["Id"]: r for r in load(MD / "m_event_bonus.json")}
units = {r["Id"]: r for r in load(MD / "m_event_bonus_unit.json")}
ul = lmap(LANG, "m_unit.json")
unit_master = {r["Id"]: r for r in load(MD / "m_unit.json")}
sets = load(MD / "m_event_bonus_set.json")
print("bonus set keys", list(sets[0].keys()) if sets else None)
print("bonus set sample", [r for r in sets if str(r.get("Id", "")).startswith("200020") or r.get("EventBonusSetId") in (200020, 200021)][:8])
# print set file names and rows for 200020
for name in ("m_event_bonus_set.json", "m_event_bonus_series_set.json", "m_event_bonus_tag_set.json", "m_event_bonus_and_set.json", "m_event_bonus_rarity.json", "m_event_bonus_item.json"):
    rows = load(MD / name)
    hit = [r for r in rows if "200020" in json.dumps(r) or "200021" in json.dumps(r)]
    print(name, "hits", len(hit))
    for r in hit[:6]:
        print(" ", r)

print("\nunit bonus ids around 200020")
for r in load(MD / "m_event_bonus_unit.json"):
    if str(r["Id"]).startswith("200020") or str(r["Id"]).startswith("200021"):
        uid = r["UnitId"]
        um = unit_master.get(uid) or {}
        name = ul.get(str(um.get("NameLanguageId")), str(uid))
        print(r["Id"], name, "drop", r["ItemDropUpRatePercent"], "dmg", r["DamageUpRatePercent"], "LB+", r["LimitBreakBonusItemDropUpRatePercent"], r["LimitBreakBonusDamageUpRatePercent"])

print("\n== story boss stage sample 200020 ==")
boss = [r for r in load(MD / "m_story_event_boss_stage.json") if r.get("StoryEventId") == 200020]
print("boss rows", len(boss), "keys", list(boss[0].keys()) if boss else None)
print(boss[:2])
stage_lang = lmap(LANG, "m_stage.json")
stages = {r["Id"]: r for r in load(MD / "m_stage.json")}
for r in boss[:4]:
    sid = r.get("StageId")
    st = stages.get(sid) or {}
    print(sid, (stage_lang.get(str(st.get("StageNameLanguageId"))) or "")[:60])

print("challenge stages")
cl = lmap(LANG, "m_story_event_challenge_stage.json")
for r in load(MD / "m_story_event_challenge_stage.json"):
    print(r, (cl.get(str(r.get("StageNameLanguageId"))) or "")[:50])

print("\n== MS dock ==")
dock = load(MD / "m_ms_dock_unit.json")
print("dock units", len(dock), "keys", list(dock[0].keys()) if dock else None)
print("acq", len(load(MD / "m_ms_dock_unit_acquisition_method.json")))
print(dock[0] if dock else None)

print("\n== tactical training ==")
ttl = lmap(LANG, "m_tactical_training_stage.json")
for r in load(MD / "m_tactical_training_stage.json"):
    print(r.get("StageId"), (ttl.get(str(r.get("StageNameLanguageId"))) or "")[:50])

print("\n== warship rewards sample ==")
print("general", len(load(MD / "m_warship_cruise_general_reward.json")), "jackpot", len(load(MD / "m_warship_cruise_jackpot_reward.json")))
print("general keys", list(load(MD / "m_warship_cruise_general_reward.json")[0].keys()))
print(load(MD / "m_warship_cruise_general_reward.json")[0])
print(load(MD / "m_warship_cruise_jackpot_reward.json")[0])

print("\n== ER strategy TW ==")
erl = lmap(LANG, "m_eternal_road_stage_strategy_info.json")
ert = lmap(TW, "m_eternal_road_stage_strategy_info.json")
er = load(MD / "m_eternal_road_stage_strategy_info.json")
print("ER strategy rows", len(er), "with EN", sum(1 for r in er if erl.get(str(r.get("DescriptionLanguageId")))))
print("with TW", sum(1 for r in er if ert.get(str(r.get("DescriptionLanguageId")))))
r0 = next(r for r in er if erl.get(str(r.get("DescriptionLanguageId"))))
print("EN", erl.get(str(r0.get("DescriptionLanguageId")))[:180])
print("TW", ert.get(str(r0.get("DescriptionLanguageId")))[:120])

print("\n== tower strategy ==")
twr = load(MD / "m_tower_event_stage_strategy_info.json")
tl = lmap(LANG, "m_tower_event_stage_strategy_info.json")
print("rows", len(twr), "desc", sum(1 for r in twr if tl.get(str(r.get("DescriptionLanguageId")))))
print("keys", list(twr[0].keys()))
r = next(x for x in twr if tl.get(str(x.get("DescriptionLanguageId"))))
print(r)
print(tl.get(str(r.get("DescriptionLanguageId")))[:180])

print("\n== formation filter Destiny ==")
levels = {str(r["Id"]) for r in load(MD / "m_invasion_restriction_event_restriction_level.json") if str(r["Id"]).startswith("90200004")}
ff = [r for r in load(MD / "m_invasion_restriction_event_formation_filter_generate.json") if str(r.get("InvasionRestrictionEventRestrictionLevelId")) in levels]
print("destiny filter rows", len(ff), "levels", len(levels))
print("types", sorted({r.get("FormationFilterTypeIndex") for r in ff}))

print("\n== trait sets for swapped abilities ==")
traits = {r["Id"]: r for r in load(MD / "m_trait.json")}
tlng = lmap(LANG, "m_trait.json")
tsd = load(MD / "m_trait_set_detail.json")
abil = {r["Id"]: r for r in load(MD / "m_ability.json")}


def show_abil(aid):
    a = abil.get(aid) or {}
    ts = a.get("TraitSetId")
    # trait set detail may key by TraitSetId; also try TraitSetId* 
    hits = [d for d in tsd if d.get("TraitSetId") == ts]
    if not hits:
        # trait ids often start with ability trait set
        hits = [d for d in tsd if str(d.get("TraitSetId", "")).startswith(str(ts)[:7])]
    texts = []
    # fallback: traits whose id starts with ability id
    for tr in load(MD / "m_trait.json"):
        if str(tr["Id"]).startswith(str(aid)):
            texts.append((tlng.get(str(tr.get("DescriptionLanguageId"))) or "")[:100])
    print(aid, "set", ts, "texts", texts[:3])


for aid in (6102101, 6103601, 6103401, 6133401, 6101801, 6108201, 6115301, 6102201, 6101901):
    show_abil(aid)

print("\n== field story ==")
print("events", load(MD / "m_field_story_event.json"))
print("stages", len(load(MD / "m_field_story_event_stage.json")))

print("\n== map event ==")
print("events", len(load(MD / "m_map_event.json")), "areas", len(load(MD / "m_map_event_area.json")), "buffs", len(load(MD / "m_map_event_panel_buff.json")))
print(load(MD / "m_map_event.json")[0])

print("\n== live ==")
try:
    ver = get("/api/client_version")
    print("version", ver)
except Exception as e:
    print("ver", e)

for path in (
    "/api/stages?lang=EN&page=1&per_page=1&dir=asc&category=challenge",
    "/api/unit/1001000100?lang=EN",
    "/api/character/1001000101?lang=EN",
):
    try:
        d = get(path)
        if "stages" in path:
            print(path, "total", d.get("total"), "rowcat", (d.get("rows") or [{}])[0].get("stage_category"))
        else:
            keys = [k for k in d if any(s in k.lower() for s in ("profile", "desc", "book", "lore", "flavor", "collection"))]
            print(path, d.get("name"), "text keys", keys)
    except Exception as e:
        print(path, e)

# story boss stage on live?
sid = boss[0].get("StageId") if boss else None
if sid:
    for cat in ("eternal", "challenge", "fea", "story", "story_event"):
        try:
            d = get(f"/api/stage/{sid}?category={cat}&lang=EN")
            print("boss stage", sid, cat, d.get("name"), d.get("stage_category"), d.get("error"))
            break
        except Exception as e:
            print("boss", sid, cat, getattr(e, "code", e))

# whats new missing link
wn = get("/api/whats_new?lang=EN")
blob = json.dumps(wn)
print("whats new Missing Link", "Missing Link" in blob, "entries", len(wn.get("entries") or []))
for e in wn.get("entries") or []:
    title = str(e.get("title") or e.get("name") or "")
    if "Missing" in title or "Destiny" in title or "Haro" in title or "Special Ops" in title or "Holiday" in title:
        print(" WN", e.get("id") or e.get("kind"), title[:80])

# ML seasons
try:
    ml = get("/api/master_league?lang=EN")
    print("ML keys", list(ml)[:12] if isinstance(ml, dict) else type(ml))
    blob = json.dumps(ml)
    print("S20 in ML", "300023" in blob or "SEASON 20" in blob or "Season 20" in blob)
except Exception as e:
    print("ML", e)

# profile title S20
try:
    pt = get("/api/profile_title/10120002000001?lang=EN")
    print("SO title", pt.get("name") or pt.get("title"), list(pt)[:8])
except Exception as e:
    print("title", e)
try:
    pt = get("/api/profile_title/10300023000001?lang=EN")
    print("S20 title", pt.get("name") or pt.get("title") or pt.get("acquisition_route") or list(pt)[:10])
except Exception as e:
    print("s20 title", getattr(e, "code", e))

# ER stage strategy text live?
try:
    erd = get("/api/stage/90520001?category=eternal&lang=EN")
    blob = json.dumps(erd)
    print("ER live has MAP Weapons advice", "MAP Weapons" in blob)
    print("ER keys", [k for k in erd if "strat" in k.lower() or "hint" in k.lower() or "tip" in k.lower()])
except Exception as e:
    print("ER", e)
