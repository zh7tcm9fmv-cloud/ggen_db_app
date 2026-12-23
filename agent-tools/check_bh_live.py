import json
import urllib.request

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return json.loads(urllib.request.urlopen(req, timeout=40).read())

for label, base in (("live", "https://ggendb.up.railway.app"), ("local", "http://127.0.0.1:5000")):
    try:
        d = get(base + "/api/balance_history?lang=EN")
    except Exception as e:
        print(label, "ERR", e)
        continue
    dates = d.get("dates") or []
    print(label, "built", d.get("built_at"), "patch_count", d.get("patch_count"))
    print("  last dates", dates[-6:] if isinstance(dates, list) else dates)
