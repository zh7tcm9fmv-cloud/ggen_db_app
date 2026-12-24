import json
import urllib.request
from pathlib import Path

base = "http://127.0.0.1:5000"
stages = json.loads(Path("data/EN/master/m_stage.json").read_text(encoding="utf-8"))
ids = [str(r["Id"]) for r in stages if r.get("StageTypeIndex") in (21, 22)]
root = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_images\images\Stages")
missing = []
seen = set()
for sid in ids:
    d = json.load(urllib.request.urlopen(base + "/api/stage/" + sid + "?lang=EN", timeout=30))
    md = d.get("map_data") or {}
    url = md.get("background") or ""
    name = url.rsplit("/", 1)[-1]
    if name and name not in seen:
        seen.add(name)
        if not (root / name).exists():
            missing.append(name)
    if not md.get("width") or not (md.get("units") or []):
        print("incomplete", sid)
print("unique bg", len(seen), "missing local", missing)
