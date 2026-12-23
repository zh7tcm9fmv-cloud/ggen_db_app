# -*- coding: utf-8 -*-
import json
import urllib.request

def get(url):
    with urllib.request.urlopen(url) as r:
        return json.load(r)

u = get("http://127.0.0.1:5000/api/unit/1031000350?lang=EN")
c = get("http://127.0.0.1:5000/api/character/1009000100?lang=EN")
s = get("http://127.0.0.1:5000/api/supporter/1001000150?lang=EN")
print("unit keys", sorted(k for k in u.keys() if any(x in k for x in ("thum", "thumb", "portrait", "rarity", "role", "lb"))))
print("unit", {k: u.get(k) for k in ("id", "name", "rarity", "role_icon", "thum", "thumb", "portrait", "list_thumb")})
print("char", {k: c.get(k) for k in ("id", "name", "rarity", "role_icon", "thum", "thumb", "portrait")})
print("supp", {k: s.get(k) for k in ("id", "name", "rarity", "portrait", "thum", "thumb")})
print("supp active", [(a.get("required_level"), a.get("icon")) for a in (s.get("active_skills") or [])])
