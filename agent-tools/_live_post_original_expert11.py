"""POST the original Expert 11 screenshot to live, then delete if accepted."""
import json
import uuid
import urllib.request
from pathlib import Path

SHOT = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-a37625f0-907a-402a-95b4-5bff8fdd7445.jpg"
)
BASE = "https://ggendb.up.railway.app"
boundary = uuid.uuid4().hex
raw = SHOT.read_bytes()
parts = []


def add(name, value, filename=None, ctype=None):
    head = f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\""
    if filename:
        head += f"; filename=\"{filename}\""
    head += "\r\n"
    if ctype:
        head += f"Content-Type: {ctype}\r\n"
    head += "\r\n"
    parts.append(head.encode() + (value if isinstance(value, bytes) else value.encode()) + b"\r\n")


add("stage_id", "93010311")
add("author", "LiveOrigChk27")
add("note", "")
add("author_token", "")
add("panel", raw, filename="panel.jpg", ctype="image/jpeg")
body = b"".join(parts) + f"--{boundary}--\r\n".encode()
req = urllib.request.Request(
    BASE + "/api/domination/teams?lang=EN",
    data=body,
    headers={
        "User-Agent": "Mozilla/5.0",
        "Content-Type": f"multipart/form-data; boundary={boundary}",
    },
    method="POST",
)
try:
    with urllib.request.urlopen(req, timeout=40) as resp:
        payload = json.loads(resp.read().decode())
        print("status", resp.status, "ok", payload.get("ok"), "id", (payload.get("team") or {}).get("id"))
        team = payload.get("team") or {}
        tid = team.get("id")
        token = payload.get("delete_token")
        author_token = payload.get("author_token")
except Exception as exc:
    if hasattr(exc, "read"):
        print("err", getattr(exc, "code", None), exc.read().decode()[:400])
        raise SystemExit(0)
    raise

if tid and token:
    dreq = urllib.request.Request(
        BASE + "/api/domination/teams/delete",
        data=json.dumps({"id": tid, "token": token, "author_token": author_token or ""}).encode(),
        headers={"User-Agent": "Mozilla/5.0", "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(dreq, timeout=30) as resp:
        print("delete", resp.status, resp.read().decode()[:200])
