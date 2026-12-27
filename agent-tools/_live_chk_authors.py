import json
import urllib.request

BASE = "https://ggendb.up.railway.app"
STAGES = [
    "93010301", "93010302", "93010303", "93010304", "93010305",
    "93010306", "93010307", "93010308", "93010309", "93010310",
    "93010311", "93010312", "93010313", "93010314", "93010315",
    "93010401",
]
WANT = ("CropChk", "WebkitCrop", "UiPost", "LiveCrop", "LiveOrig", "WkPost", "CropPost", "OrigPost", "LiveNoYel")


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return json.loads(urllib.request.urlopen(req, timeout=30).read().decode())


for stage in STAGES:
    data = get(BASE + "/api/domination/stage/" + stage + "?lang=EN")
    for t in data.get("teams") or []:
        author = str(t.get("author") or "")
        if any(author.startswith(p) or p in author for p in WANT):
            print(stage, t.get("created_at"), author, t.get("id"), "can_delete", t.get("can_delete"), "keys", sorted(t.keys()))

for name in ["CropChk04A", "WebkitCrop27", "CropChk02A", "CropChk06A", "CropChk08A"]:
    data = get(BASE + "/api/domination/author?name=" + name + "&lang=EN")
    posts = data.get("posts") or data.get("teams") or []
    print("author", name, "posts", len(posts) if isinstance(posts, list) else type(posts), "top_keys", list(data.keys())[:12])
    if isinstance(posts, list):
        for p in posts:
            print(" ", p.get("stage_id"), p.get("id"), p.get("created_at"), "can_delete", p.get("can_delete"))
