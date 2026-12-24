import json
import urllib.request
from pathlib import Path

base = "http://127.0.0.1:5000"
catalog = json.load(urllib.request.urlopen(base + "/api/domination?lang=EN", timeout=30))
ids = []
for season in catalog.get("seasons") or []:
    for diff in season.get("difficulties") or []:
        for st in diff.get("stages") or []:
            if st.get("id"):
                ids.append(str(st["id"]))
            for wave in st.get("waves") or []:
                wid = wave.get("stage_id") or wave.get("id")
                if wid:
                    ids.append(str(wid))
# fallback: known domination ids from master if catalog shape differs
if len(ids) < 10:
    stages = json.loads(Path("data/EN/master/m_stage.json").read_text(encoding="utf-8"))
    ids = [str(r["Id"]) for r in stages if r.get("StageTypeIndex") in (21, 22)]

seen = []
for sid in ids:
    if sid not in seen:
        seen.append(sid)

cdn_root = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_images\images\Stages")
missing_bg = []
bad = []
offset_mismatch = []

place = {
    str(r["MapStageId"]): r
    for r in json.loads(Path("data/EN/master/m_map_stage_group_initial_placement.json").read_text(encoding="utf-8"))
}
map_stages = {}
for r in json.loads(Path("data/EN/master/m_map_stage.json").read_text(encoding="utf-8")):
    map_stages.setdefault(str(r["StageId"]), []).append(r)
offsets = {}
for r in json.loads(Path("data/EN/master/m_map_stage_formation_offset_set_content.json").read_text(encoding="utf-8")):
    offsets.setdefault(str(r["MapStageFormationOffsetSetId"]), []).append(r)

print("stages", len(seen))
for sid in seen:
    try:
        d = json.load(urllib.request.urlopen(base + "/api/stage/" + sid + "?lang=EN", timeout=30))
    except Exception as e:
        bad.append((sid, "api", str(e)))
        continue
    md = d.get("map_data") or {}
    bg = md.get("background_asset") or ""
    bg_url = md.get("background") or ""
    units = md.get("units") or []
    allies = [u for u in units if u.get("side") == "ally"]
    npcs = d.get("npc_details") or []
    w, h = md.get("width") or 0, md.get("height") or 0
    if not w or not h or not units or not bg:
        bad.append((sid, "incomplete", {"w": w, "h": h, "units": len(units), "bg": bg, "npc": len(npcs)}))
    asset = str(bg).replace(".webp", "")
    local = cdn_root / (asset + ".webp")
    if asset and not local.exists():
        missing_bg.append((sid, asset, bg_url))
    # expected ally cells
    expected = []
    for ms in map_stages.get(sid) or []:
        pl = place.get(str(ms["Id"]))
        if not pl:
            continue
        set_id = str(pl.get("MapStageFormationOffsetSetId") or 0)
        ox, oy = int(pl["X"]), int(pl["Y"])
        rows = offsets.get(set_id) or []
        if rows:
            for row in sorted(rows, key=lambda r: r["PositionNumber"]):
                expected.append((ox + int(row["OffsetX"]), oy + int(row["OffsetY"])))
        else:
            expected.append((ox, oy))
    got = [(u.get("x"), u.get("y")) for u in allies]
    if expected and set(expected) - set(got) and any(
        str((place.get(str(ms["Id"])) or {}).get("MapStageFormationOffsetSetId") or 0) != "0"
        for ms in map_stages.get(sid) or []
    ):
        # custom offset stages: every offset cell must appear
        missing = [p for p in expected if p not in got]
        if missing:
            offset_mismatch.append((sid, "missing", missing, "got", got))
    for u in allies:
        if not (0 <= int(u.get("x") or -1) < w and 0 <= int(u.get("y") or -1) < h):
            bad.append((sid, "ally_oob", (u.get("name"), u.get("x"), u.get("y"), w, h)))

print("bad", len(bad))
for row in bad[:30]:
    print(" BAD", row)
print("missing_bg", len(missing_bg))
for row in missing_bg:
    print(" BG", row)
print("offset_mismatch", len(offset_mismatch))
for row in offset_mismatch:
    print(" OFF", row)
