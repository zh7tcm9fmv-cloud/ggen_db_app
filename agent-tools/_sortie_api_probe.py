import json
import urllib.request

url = "http://127.0.0.1:5000/api/domination/stage/93010305?lang=EN"
try:
    raw = urllib.request.urlopen(url, timeout=20).read()
except Exception as e:
    print("api", type(e).__name__, e)
    raise SystemExit(1)
data = json.loads(raw)
labels = data.get("labels") or {}
print("sortie", labels.get("sortie_screen"))
print("pick", labels.get("panel_pick"))
print("sortie_ref", labels.get("panel_sortie_reference"))
print("used_ref", labels.get("panel_reference"))

ref = labels.get("panel_sortie_reference") or ""
if ref.startswith("/"):
    ref = "http://127.0.0.1:5000" + ref
req = urllib.request.Request(ref, method="GET")
with urllib.request.urlopen(req, timeout=20) as resp:
    print("ref_status", resp.status, resp.geturl())
    blob = resp.read()
    print("ref_bytes", len(blob))
