import json
import urllib.request

req = urllib.request.Request(
    "https://ggendb.up.railway.app/api/domination/stage/93010311?lang=EN",
    headers={"User-Agent": "Mozilla/5.0"},
)
data = json.loads(urllib.request.urlopen(req, timeout=30).read().decode())
print("stage", (data.get("stage") or {}).get("id"), (data.get("stage") or {}).get("name"))
for t in data.get("teams") or []:
    print(t.get("created_at"), t.get("author"), t.get("id"))
