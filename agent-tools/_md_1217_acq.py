import json
from pathlib import Path

MD = Path(r"C:\Users\Mikew0911\Desktop\GGen_Database\MasterData_2026-12-17")
LANG = Path(r"C:\Users\Mikew0911\Desktop\GGen_Database\Lang_MasterData_2026-12-17")

def load(p):
    return json.loads(p.read_text(encoding="utf-8"))

ua = load(MD / "m_unit_acquisition_method.json")
ca = load(MD / "m_character_acquisition_method.json")
print("unit acq rows", len(ua), "units", len({r.get("UnitId") for r in ua}))
print("char acq rows", len(ca), "chars", len({r.get("CharacterId") for r in ca}))
print("unit acq keys", list(ua[0].keys()) if ua else None)
print("sample unit", [r for r in ua if r.get("UnitId") == 1029000750][:8])
print("gundam", [r for r in ua if r.get("UnitId") == 1001000100][:8])
print("destiny", [r for r in ua if r.get("UnitId") == 1333000100][:8])

# series database descriptions
print("collection-like", [p.name for p in MD.glob("*collection*")])
print("series desc files", [p.name for p in MD.glob("*series_description*")] + [p.name for p in MD.glob("*gallery*")])
for name in ("m_series_collection_book.json", "m_series_description.json", "m_gallery_series.json"):
    p = MD / name
    print(name, p.exists(), len(load(p)) if p.exists() else 0)

# character profile lang
chars = load(MD / "m_character.json")
print("chars", len(chars), "profile", sum(1 for c in chars if c.get("ProfileLanguageId")))
print("char keys profile", [k for k in chars[0] if "Profile" in k or "Desc" in k])

# dock acquisition sample
acq = load(MD / "m_ms_dock_unit_acquisition_method.json")
print("dock acq keys", list(acq[0].keys()), acq[0])

# story event buff / assessment counts
for name in (
    "m_story_event_buff.json",
    "m_story_event_assessment.json",
    "m_story_event_bonus_enemy_unit.json",
    "m_story_event_assessment_task.json",
):
    rows = load(MD / name)
    print(name, len(rows), "keys", list(rows[0].keys()) if rows else None)

# league rank appeal rewards resolve
rewards = {r["Id"]: r for r in load(MD / "m_reward.json")}
print("appeal", load(MD / "m_league_event_rank_appeal_reward.json"))
