import json
import urllib.request

html = urllib.request.urlopen("http://127.0.0.1:5000/", timeout=20).read().decode("utf-8", "replace")
print("supporter button hidden", 'data-bh-kind="supporter" hidden' in html)
d = json.load(urllib.request.urlopen("http://127.0.0.1:5000/api/balance_history?lang=EN", timeout=30))
print("entity_counts", d.get("entity_counts"))
print("newest", d["dates"][0]["date"], d["dates"][0]["counts"])
print("supporter items", sum(1 for day in d["dates"] for it in day["items"] if it.get("kind") == "supporter"))
day = next(x for x in d["dates"] if x["date"] == "2026-11-30")
print("11-30 globals", [(g.get("title"), g.get("from"), g.get("to")) for g in day.get("globals") or []])
print("12-23 units", d["dates"][0]["counts"].get("units"), "chars", d["dates"][0]["counts"].get("characters"))
