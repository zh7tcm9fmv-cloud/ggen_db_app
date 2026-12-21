import gzip
import json
import urllib.request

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
req = urllib.request.Request(BASE + "/api/master_league?lang=EN&event_id=300022", headers=HEADERS)
with urllib.request.urlopen(req, timeout=25) as resp:
    raw = resp.read()
    if raw[:2] == b"\x1f\x8b":
        raw = gzip.decompress(raw)
    data = json.loads(raw.decode())
blob = json.dumps(data)
print("keys", list(data)[:12])
print("appeal rewards", "3400000000002103" in blob, "3400000000002102" in blob)
seasons = data.get("seasons") or []
s = next((x for x in seasons if str(x.get("event_id")) == "300022"), None)
if s:
    print("s19 keys", list(s)[:20])
    print("rewards omitted", s.get("rewards_omitted"), "reward keys", [k for k in s if "reward" in k or "appeal" in k or "rank" in k])
