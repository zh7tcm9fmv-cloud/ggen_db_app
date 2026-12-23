# -*- coding: utf-8 -*-
import json
import os
from PIL import Image

plates = [
    r"C:\Users\Mikew0911\Desktop\ggen_db_images\images\Stages\Domination\UI_Event_Title_Normal_Base.webp",
    r"C:\Users\Mikew0911\Desktop\ggen_db_images\images\Stages\Domination\UI_Event_Title_Hard_Base.webp",
    r"C:\Users\Mikew0911\Desktop\ggen_db_images\images\Stages\Domination\UI_Event_Title_Expert_Base.webp",
    r"C:\Users\Mikew0911\Desktop\ggen_db_images\images\Stages\Domination\UI_Event_Title_Hell_Base.webp",
]
for path in plates:
    im = Image.open(path).convert("RGBA")
    w, h = im.size
    px = im.load()
    print("===", os.path.basename(path), w, "x", h)
    # column average luminance
    for x in range(w):
        rs = gs = bs = a = n = 0
        for y in range(h):
            r, g, b, al = px[x, y]
            if al < 8:
                continue
            rs += r
            gs += g
            bs += b
            a += al
            n += 1
        if not n:
            print(f"  x{x:02d} empty")
            continue
        print(f"  x{x:02d} n={n:2d} rgb=({rs//n:3d},{gs//n:3d},{bs//n:3d}) a={a//n:3d}")

att = r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-dc274e54-fa4d-45ad-aa55-7ee00b3dc382.png"
im = Image.open(att)
print("ATTACH", im.size, im.mode)

import urllib.request
url = "http://127.0.0.1:5000/api/domination/stage/93010301?lang=EN"
with urllib.request.urlopen(url) as r:
    data = json.load(r)
teams = data.get("teams") or []
print("teams", len(teams))
if teams:
    t = teams[0]
    print("author", t.get("author"))
    p = (t.get("squad1") or [{}])[0]
    print("pair keys", json.dumps({
        "unit": p.get("unit"),
        "character": p.get("character"),
    }, ensure_ascii=False)[:800])
    print("supp", json.dumps((t.get("supporters") or [None])[0], ensure_ascii=False)[:500])
