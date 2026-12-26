import json
import urllib.request

req = urllib.request.Request(
    "https://ggendb.up.railway.app/api/domination/teams/delete",
    data=json.dumps(
        {
            "id": "800cfeaba11d0b4a",
            "token": "Wu-aRUnA0Ppp5Vjg9eRhEwgqfxeV3ag9",
            "author_token": "N12V_XjJoE_wD3TyZWcYDS7Fl_hDizku",
        }
    ).encode(),
    headers={"User-Agent": "Mozilla/5.0", "Content-Type": "application/json"},
    method="POST",
)
with urllib.request.urlopen(req, timeout=30) as resp:
    print(resp.status, resp.read().decode())
