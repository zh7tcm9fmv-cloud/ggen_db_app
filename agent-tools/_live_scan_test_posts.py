import json
import urllib.request

BASE = "https://ggendb.up.railway.app"
req = urllib.request.Request(BASE + "/api/domination?lang=EN", headers={"User-Agent": "Mozilla/5.0"})
catalog = json.loads(urllib.request.urlopen(req, timeout=30).read().decode())
ids = []
for season in catalog.get("seasons") or []:
    for diff in season.get("difficulties") or []:
        for st in diff.get("stages") or []:
            if st.get("id"):
                ids.append(str(st["id"]))
print("stages", len(ids))
MARK = ("CropChk", "WebkitCrop", "OrigPost", "WkPost", "UiPost", "LiveCrop", "LiveOrig", "CropPost", "LiveNoYel", "NoYel")
for sid in ids:
    req = urllib.request.Request(
        BASE + "/api/domination/stage/" + sid + "?lang=EN",
        headers={"User-Agent": "Mozilla/5.0"},
    )
    data = json.loads(urllib.request.urlopen(req, timeout=30).read().decode())
    for t in data.get("teams") or []:
        author = str(t.get("author") or "")
        if any(author.startswith(m) for m in MARK):
            print(sid, t.get("created_at"), author, t.get("id"), "panels", len(t.get("panel_urls") or []))
