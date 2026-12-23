import json
import urllib.request
url = "http://127.0.0.1:5000/api/domination/stage/93010301?lang=EN"
with urllib.request.urlopen(url) as r:
    data = json.load(r)
for team in data.get("teams") or []:
    print("TEAM", team.get("author"))
    for i, pair in enumerate(team.get("squad1") or []):
        u = pair.get("unit") or {}
        c = pair.get("character") or {}
        print(" ", i, "unit", u.get("id"), u.get("name"), "lb", u.get("lb"), "char", c.get("id"), c.get("name"))
    for s in team.get("supporters") or []:
        print("  supp", s.get("id"), s.get("name"), "lb", s.get("lb"), "art", s.get("art"), "icon", s.get("active_icon"))
