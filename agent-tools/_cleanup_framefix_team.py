import json
import urllib.request

url = "http://127.0.0.1:5000/api/domination/stage/93010311?lang=EN"
data = json.loads(urllib.request.urlopen(url).read().decode())
teams = data.get("teams") or []
hits = [t for t in teams if str(t.get("author") or "") == "FrameFixCheck"]
print("hits", len(hits))
for t in hits:
    print({k: t.get(k) for k in ("id", "author", "panel", "stage_id")})
