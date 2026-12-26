import json
import urllib.request

BASE = "https://ggendb.up.railway.app"
POSTS = [
    ("93010311", "19b2098434465da3", "kKpwzJmLOfGoBtbbaqhRm-n-32hy941y", "-K9l-bRiUalr62g1A6awswvmK-e_xf1v"),
    ("93010309", "e1ca856b5c1c873f", "jsAYirAvtLku4Nhfzq0Z-xq-SLSuTTDI", "Cg3Ht1QGrHThIbGXgxm0N0aXcMJsKR70"),
    ("93010303", "0bf2de1930643003", "DhmJWmnV3fFqC7k4DXmGaDcqRpYPvvEw", "SjK6icLkDk2CW4xjv3oUSpWNQ26cNdvT"),
]


def delete(tid, token, author_token):
    req = urllib.request.Request(
        BASE + "/api/domination/teams/delete",
        data=json.dumps({"id": tid, "token": token, "author_token": author_token}).encode(),
        headers={"User-Agent": "Mozilla/5.0", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            print("delete", tid, resp.status, resp.read().decode()[:120])
    except Exception as exc:
        if hasattr(exc, "read"):
            print("delete_err", tid, getattr(exc, "code", None), exc.read().decode()[:200])
        else:
            print(type(exc).__name__, tid, exc)


for stage, tid, token, author_token in POSTS:
    delete(tid, token, author_token)
    req = urllib.request.Request(
        BASE + "/api/domination/stage/" + stage + "?lang=EN",
        headers={"User-Agent": "Mozilla/5.0"},
    )
    data = json.loads(urllib.request.urlopen(req, timeout=30).read().decode())
    hits = [t.get("author") for t in (data.get("teams") or []) if str(t.get("author") or "").startswith("UiPost")]
    print(" remaining", stage, hits)
