import json
import urllib.request

req = urllib.request.Request(
    "http://127.0.0.1:5000/api/domination/teams/delete",
    data=json.dumps(
        {
            "id": "3cf61bf399f55129",
            "token": "kv9AxjO7XA4QRE4D4Py3Bo6pfDl-0D7a",
            "author_token": "w1V66tbZqgg479OF2CeNxZFluRvgL0-L",
        }
    ).encode(),
    headers={"Content-Type": "application/json"},
    method="POST",
)
with urllib.request.urlopen(req, timeout=20) as resp:
    print(resp.status, resp.read().decode())
