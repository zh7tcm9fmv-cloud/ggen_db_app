import urllib.request

req = urllib.request.Request(
    "https://ggendb.up.railway.app/static/js/domination.js?v=687ab24f63e2092d",
    headers={"User-Agent": "Mozilla/5.0"},
)
text = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
print("len", len(text))
for needle in ["panelBlob", "readPanel", "panel_missing", "append('panel'", 'append("panel"']:
    print(needle, text.find(needle))
idx = text.find("panelSlotsReady")
print("--- submit ---")
print(text[idx:idx + 1800] if idx >= 0 else "missing panelSlotsReady")
