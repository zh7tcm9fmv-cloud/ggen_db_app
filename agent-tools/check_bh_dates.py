import json
import urllib.request

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return json.loads(urllib.request.urlopen(req, timeout=40).read())

for label, base in (("live", "https://ggendb.up.railway.app"), ("local", "http://127.0.0.1:5000")):
    d = get(base + "/api/balance_history?lang=EN")
    dates = d.get("dates") or []
    print(label, "built", d.get("built_at"), "n", len(dates))
    for row in dates[:4]:
        print(" ", row.get("date"), row.get("counts"), "official", row.get("official"))
