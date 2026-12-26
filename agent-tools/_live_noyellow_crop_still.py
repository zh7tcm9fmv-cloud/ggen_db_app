import json
import uuid
import urllib.request
from pathlib import Path

CROP = Path(
    r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check\image-a37625f0-907a-402a-95b4-5bff8fdd7445_noyellow_crop.webp"
)
BASE = "https://ggendb.up.railway.app"
boundary = uuid.uuid4().hex
raw = CROP.read_bytes()
parts = []


def add(name, value, fname=None, ct=None):
    head = f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\""
    if fname:
        head += f"; filename=\"{fname}\""
    head += "\r\n"
    if ct:
        head += f"Content-Type: {ct}\r\n"
    head += "\r\n"
    payload = value if isinstance(value, bytes) else str(value).encode()
    parts.append(head.encode() + payload + b"\r\n")


add("stage_id", "93010311")
add("author", "LiveNoYel")
add("note", "")
add("author_token", "")
add("panel", raw, fname="panel.webp", ct="image/webp")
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
        print("live crop post", resp.status, payload.get("ok"), (payload.get("team") or {}).get("id"))
        if payload.get("ok"):
            dreq = urllib.request.Request(
                BASE + "/api/domination/teams/delete",
                data=json.dumps(
                    {
                        "id": payload["team"]["id"],
                        "token": payload.get("delete_token"),
                        "author_token": payload.get("author_token") or "",
                    }
                ).encode(),
                headers={"User-Agent": "Mozilla/5.0", "Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(dreq, timeout=30) as dresp:
                print("deleted", dresp.status)
except Exception as exc:
    if hasattr(exc, "read"):
        print("live crop post err", getattr(exc, "code", None), exc.read().decode()[:300])
    else:
        raise
