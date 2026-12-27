import json
import urllib.request

BASE = "https://ggendb.up.railway.app"
authors = ["CropChk04A", "WebkitCrop27", "OrigPostChk", "WkPostE09", "Banana"]
body = json.dumps({"authors": [{"author": a, "author_token": ""} for a in authors]}).encode()
req = urllib.request.Request(
    BASE + "/api/domination/author/owned",
    data=body,
    headers={"User-Agent": "Mozilla/5.0", "Content-Type": "application/json"},
    method="POST",
)
print(urllib.request.urlopen(req, timeout=30).read().decode())

for stage in ["93010304", "93010309", "93010311"]:
    req = urllib.request.Request(
        BASE + "/api/domination/stage/" + stage + "?lang=EN",
        headers={"User-Agent": "Mozilla/5.0"},
    )
    data = json.loads(urllib.request.urlopen(req, timeout=30).read().decode())
    print("STAGE", stage)
    for t in data.get("teams") or []:
        print(" ", t.get("created_at"), t.get("author"), t.get("id"))
