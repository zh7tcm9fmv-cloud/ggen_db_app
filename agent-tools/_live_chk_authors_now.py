import json
import urllib.request

BASE = "https://ggendb.up.railway.app"
for stage in ("93010304", "93010309", "93010311"):
    req = urllib.request.Request(
        BASE + "/api/domination/stage/" + stage + "?lang=EN",
        headers={"User-Agent": "Mozilla/5.0"},
    )
    data = json.loads(urllib.request.urlopen(req, timeout=30).read().decode())
    print("STAGE", stage)
    for t in data.get("teams") or []:
        print(" ", t.get("created_at"), t.get("author"), t.get("id"))

for name in ("CropChk04A", "WebkitCrop27", "OrigPostChk", "WkPostE09"):
    req = urllib.request.Request(
        BASE + "/api/domination/author?name=" + name + "&lang=EN",
        headers={"User-Agent": "Mozilla/5.0"},
    )
    data = json.loads(urllib.request.urlopen(req, timeout=30).read().decode())
    posts = data.get("posts") or []
    print("author", name, "posts", len(posts) if isinstance(posts, list) else posts)
