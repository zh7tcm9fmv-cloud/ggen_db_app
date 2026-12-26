import json
import urllib.request

BASE = "https://ggendb.up.railway.app"
TEAM = "dc5c2b85d5d95bc8"
TOKEN = "RK52V0dV1gH8R2iuLcAyxXjbUCWFzRTD"
AUTHOR_TOKEN = "K_O1bfK9Edb5H4CZnsLG-cij9XHSYv3X"
UA = {"User-Agent": "Mozilla/5.0", "Content-Type": "application/json"}


def stage_hits():
    req = urllib.request.Request(
        BASE + "/api/domination/stage/93010311?lang=EN",
        headers={"User-Agent": "Mozilla/5.0"},
    )
    data = json.loads(urllib.request.urlopen(req, timeout=30).read().decode())
    teams = data.get("teams") or []
    hits = [t for t in teams if t.get("id") == TEAM or t.get("author") == "LiveCropChk27"]
    print("hits", [(t.get("id"), t.get("author")) for t in hits], "total", len(teams))
    return hits


stage_hits()
req = urllib.request.Request(
    BASE + "/api/domination/teams/delete",
    data=json.dumps({"id": TEAM, "token": TOKEN, "author_token": AUTHOR_TOKEN}).encode(),
    headers=UA,
    method="POST",
)
try:
    with urllib.request.urlopen(req, timeout=30) as resp:
        print("delete", resp.status, resp.read().decode()[:300])
except Exception as exc:
    if hasattr(exc, "read"):
        print("delete_err", getattr(exc, "code", None), exc.read().decode()[:300])
    else:
        print(type(exc).__name__, exc)
stage_hits()
