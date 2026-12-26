import json
import urllib.request

req = urllib.request.Request(
    "http://127.0.0.1:5000/api/domination/teams/delete",
    data=json.dumps({"id": "ba9324e581bf8542"}).encode(),
    headers={"Content-Type": "application/json"},
    method="POST",
)
try:
    with urllib.request.urlopen(req, timeout=20) as resp:
        print(resp.status, resp.read().decode())
except Exception as exc:
    if hasattr(exc, "read"):
        print("err", getattr(exc, "code", None), exc.read().decode())
    else:
        print(type(exc).__name__, exc)

stage = json.loads(urllib.request.urlopen("http://127.0.0.1:5000/api/domination/stage/93010311?lang=EN").read().decode())
hits = [t for t in (stage.get("teams") or []) if t.get("author") == "FrameFixCheck"]
print("remaining", len(hits))
