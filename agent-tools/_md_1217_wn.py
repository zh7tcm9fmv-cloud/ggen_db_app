import gzip
import json
import urllib.request
from pathlib import Path

LANG = Path(r"C:\Users\Mikew0911\Desktop\GGen_Database\Lang_MasterData_2026-12-17")
MD = Path(r"C:\Users\Mikew0911\Desktop\GGen_Database\MasterData_2026-12-17")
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


def lmap(name):
    out = {}
    p = LANG / name
    if not p.exists():
        return out
    for r in json.loads(p.read_text(encoding="utf-8")):
        k = r.get("id", r.get("Id"))
        if k is not None:
            out[str(k)] = r.get("value") or ""
    return out


series = {r["Id"]: r for r in json.loads((MD / "m_series.json").read_text(encoding="utf-8"))}
sl = lmap("m_series.json")
for sid in (10, 290, 1100):
    row = series.get(sid) or {}
    name = ""
    for k, v in row.items():
        if "Language" in k or "Name" in k:
            name = sl.get(str(v), "") or name
    print("series", sid, name or list(row)[:6])

wn = get("/api/whats_new?lang=EN")
print("tabs", wn.get("tabs"))
e0 = (wn.get("entries") or [None])[0]
print("entry0 keys", list(e0) if isinstance(e0, dict) else e0)
for e in wn.get("entries") or []:
    label = e.get("title") or e.get("name") or e.get("headline") or e.get("series") or e.get("event_name") or ""
    extra = e.get("subtitle") or e.get("kind") or e.get("type") or e.get("tab") or ""
    print("-", extra, str(label)[:70], "id", e.get("id"), "keys", [k for k in e if k in ("title", "name", "label", "series_name", "event_title", "heading")])

u = get("/api/unit/1031000350?lang=EN")
print("todes name", u.get("name"), "route", u.get("acquisition_route"))
for k in u:
    if "method" in k.lower() or "obtain" in k.lower() or "where" in k.lower():
        print(k, str(u.get(k))[:200])

# help EN collection
for r in json.loads((LANG / "m_help.json").read_text(encoding="utf-8")):
    val = r.get("value") or ""
    if "Encyclopedia" in val or "Collection" in val and "Unit" in val:
        if len(val) < 220:
            print("HELP", val.replace("\n", " | "))
