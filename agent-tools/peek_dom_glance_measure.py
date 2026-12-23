# -*- coding: utf-8 -*-
from PIL import Image
import urllib.request
import json

im = Image.open(r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-dc274e54-fa4d-45ad-aa55-7ee00b3dc382.png").convert("RGBA")
w, h = im.size
px = im.load()
print("size", w, h)

# row occupancy: non-near-black
def row_ink(y, thresh=28):
    n = 0
    for x in range(w):
        r, g, b, a = px[x, y]
        if a > 20 and (r + g + b) > thresh:
            n += 1
    return n

print("rows:")
for y in range(h):
    n = row_ink(y)
    if n > 8:
        print(f"  y{y:03d} ink={n}")

print("cols:")
def col_ink(x, thresh=28):
    n = 0
    for y in range(h):
        r, g, b, a = px[x, y]
        if a > 20 and (r + g + b) > thresh:
            n += 1
    return n

for x in range(w):
    n = col_ink(x)
    if n > 8:
        print(f"  x{x:03d} ink={n}")

# Bright skill
url = "http://127.0.0.1:5000/api/supporter/1001000150?lang=EN"
with urllib.request.urlopen(url) as r:
    d = json.load(r)
print("bright rarity", d.get("rarity"), "portrait", d.get("portrait"))
for s in d.get("active_skills") or []:
    print(" skill", s.get("required_level"), s.get("level_to"), s.get("icon"), s.get("name"))

url = "http://127.0.0.1:5000/api/supporters?lang=EN&page=1&per_page=1&search=Bright"
with urllib.request.urlopen(url) as r:
    d = json.load(r)
row = (d.get("rows") or [{}])[0]
print("list", row.get("id"), row.get("name"), row.get("rarity"), row.get("active_icon"), row.get("thum"))
