import gzip
import json
import urllib.request

BASE = "https://ggendb.up.railway.app"
headers = {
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
    req = urllib.request.Request(BASE + path, headers=headers)
    with urllib.request.urlopen(req, timeout=25) as resp:
        raw = resp.read()
        if raw[:2] == b"\x1f\x8b":
            raw = gzip.decompress(raw)
        return json.loads(raw.decode())


so = get("/api/stage/90200004?category=fea&lang=EN&special_ops=1")
payload = so.get("special_ops") or so
print("SO top", sorted(so.keys())[:30])
print("special", sorted((so.get("special_ops") or {}).keys()))
sp = so.get("special_ops") or {}
rest = sp.get("restrictions") or []
print("restriction0", rest[0] if rest else None)
print("has battle", any("battle" in str(k).lower() or "victory" in str(k).lower() for k in (rest[0] or {})))
blob = json.dumps(sp)
for needle in ("Defeat all enemy", "Absolute Hit", "Support Defense +4", "Rey Za Burrel"):
    print(needle, needle in blob)

# OP search
for path in (
    "/api/option_part/400110?lang=EN",
    "/api/modification/400110?lang=EN",
    "/api/modifications?lang=EN&q=Haro",
    "/api/option_parts?lang=EN&q=Holiday",
):
    try:
        data = get(path)
        if isinstance(data, dict):
            print(path, "keys", list(data)[:8], "name", data.get("name"), "total", data.get("total"), "err", data.get("error"))
            rows = data.get("rows") or []
            if rows:
                print("  hits", [(r.get("id"), r.get("name")) for r in rows[:6]])
        else:
            print(path, type(data), str(data)[:80])
    except Exception as e:
        print(path, type(e).__name__, getattr(e, "code", e))

unit = get("/api/unit/1001000100?lang=EN")
print("gundam keys with text", [k for k in unit if any(s in k.lower() for s in ("profile", "desc", "book", "lore", "acq", "obtain"))])
print("gundam name", unit.get("name"), "acq", unit.get("acquisition") or unit.get("acquisition_route") or unit.get("how_to_get"))
