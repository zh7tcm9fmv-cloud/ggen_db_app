import json
import urllib.request

req = urllib.request.Request(
    "https://ggendb.up.railway.app/api/domination?lang=EN",
    headers={"User-Agent": "Mozilla/5.0"},
)
data = json.loads(urllib.request.urlopen(req, timeout=30).read().decode())
season = (data.get("seasons") or [None])[0]
for diff in season.get("difficulties") or []:
    print("DIFF", diff.get("id"), diff.get("name"), "keys", list(diff.keys()))
    stages = diff.get("stages") or []
    print("  stages", len(stages))
    for st in stages:
        print(" ", st.get("id"), st.get("kind"), st.get("name"))
