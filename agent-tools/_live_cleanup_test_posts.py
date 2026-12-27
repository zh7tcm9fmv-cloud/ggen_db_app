import json
import urllib.request

BASE = "https://ggendb.up.railway.app"
POSTS = [
    ("93010311", "WebkitCrop27", "5ef658357789d27c"),
    ("93010304", "OrigPostChk", "10955f5b7787225f"),
    ("93010309", "OrigPostChk", "adeb8aab54aa1926"),
    ("93010309", "WkPostE09", "9ccef021dccf9b77"),
]


def stage_authors(stage):
    req = urllib.request.Request(
        BASE + "/api/domination/stage/" + stage + "?lang=EN",
        headers={"User-Agent": "Mozilla/5.0"},
    )
    data = json.loads(urllib.request.urlopen(req, timeout=30).read().decode())
    return [(t.get("author"), t.get("id")) for t in (data.get("teams") or [])]


for stage, author, tid in POSTS:
    req = urllib.request.Request(
        BASE + "/api/domination/teams/delete",
        data=json.dumps({"id": tid, "token": "", "author_token": ""}).encode(),
        headers={"User-Agent": "Mozilla/5.0", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            print("delete", author, tid, resp.status, resp.read().decode()[:80])
    except Exception as exc:
        if hasattr(exc, "read"):
            print("delete_err", author, tid, getattr(exc, "code", None), exc.read().decode()[:160])
        else:
            print(type(exc).__name__, author, tid, exc)

for stage in ("93010311", "93010304", "93010309"):
    print("stage", stage, stage_authors(stage))
