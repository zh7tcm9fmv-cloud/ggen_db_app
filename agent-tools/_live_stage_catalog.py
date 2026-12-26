import json
import urllib.request

req = urllib.request.Request(
    "https://ggendb.up.railway.app/api/domination?lang=EN",
    headers={"User-Agent": "Mozilla/5.0"},
)
data = json.loads(urllib.request.urlopen(req, timeout=30).read().decode())
print("keys", sorted(data.keys())[:30])
stages = data.get("stages") or data.get("items") or []
if isinstance(stages, dict):
    stages = list(stages.values())
print("stage_count", len(stages) if isinstance(stages, list) else type(stages))
if isinstance(stages, list):
    for st in stages:
        if not isinstance(st, dict):
            continue
        kind = st.get("kind")
        name = st.get("name") or st.get("title")
        sid = st.get("id")
        if kind == "hq" or (name and ("HQ" in str(name) or "Boss" in str(name) or "Expert" in str(name))):
            print(sid, kind, name)
