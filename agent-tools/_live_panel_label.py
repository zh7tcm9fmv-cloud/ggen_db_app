import json
import urllib.request

url = "https://ggendb.up.railway.app/api/domination/stage/93010314?lang=EN"
try:
    raw = urllib.request.urlopen(url, timeout=25).read()
    data = json.loads(raw)
    labels = data.get("labels") or {}
    print("live_missing", labels.get("panel_missing"))
    print("live_pick", labels.get("panel_pick"))
except Exception as e:
    print("live", type(e).__name__, e)

url = "http://127.0.0.1:5000/api/domination/stage/93010314?lang=EN"
try:
    raw = urllib.request.urlopen(url, timeout=20).read()
    data = json.loads(raw)
    labels = data.get("labels") or {}
    print("local_missing", labels.get("panel_missing"))
    print("local_pick", labels.get("panel_pick"))
except Exception as e:
    print("local", type(e).__name__, e)
