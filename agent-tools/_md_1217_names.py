import gzip
import json
import urllib.request
from pathlib import Path

MD = Path(r"C:\Users\Mikew0911\Desktop\GGen_Database\MasterData_2026-12-17")
LANG = Path(r"C:\Users\Mikew0911\Desktop\GGen_Database\Lang_MasterData_2026-12-17")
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


def get(path):
    req = urllib.request.Request(BASE + path, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=25) as resp:
        raw = resp.read()
        if raw[:2] == b"\x1f\x8b":
            raw = gzip.decompress(raw)
        return json.loads(raw.decode())


ul = {}
for r in json.loads((LANG / "m_unit.json").read_text(encoding="utf-8")):
    ul[str(r.get("id"))] = r.get("value") or ""
units = {r["Id"]: r for r in json.loads((MD / "m_unit.json").read_text(encoding="utf-8"))}
print("unit keys", list(next(iter(units.values())).keys())[:15])
bonus = [r for r in json.loads((MD / "m_event_bonus_unit.json").read_text(encoding="utf-8")) if str(r["Id"]).startswith("200020")]
for r in bonus:
    u = units.get(r["UnitId"]) or {}
    lid = u.get("NameLanguageId") or u.get("SortNameLanguageId")
    print(r["Id"], r["UnitId"], "lid", lid, "lang", ul.get(str(lid), "")[:50], "unitkeys", [k for k in u if "Name" in k or "Lang" in k][:6])

# live names
for r in bonus:
    try:
        d = get(f"/api/unit/{r['UnitId']}?lang=EN")
        print("LIVE", r["UnitId"], d.get("name"), "methods", d.get("acquisition_methods"))
    except Exception as e:
        print("LIVE", r["UnitId"], e)

wn = get("/api/whats_new?lang=EN")
print("WN dates")
for e in wn.get("entries") or []:
    added = e.get("added") or []
    names = [a.get("name") for a in added[:6]]
    print(e.get("date"), "added", len(added), names, "changes", len(e.get("changes") or []))

# unit detail acquisition for gundam
g = get("/api/unit/1001000100?lang=EN")
print("gundam methods", g.get("acquisition_methods"))
print("gundam keys", [k for k in g if "acq" in k or "method" in k or "source" in k])
