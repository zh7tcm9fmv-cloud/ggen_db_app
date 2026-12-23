# -*- coding: utf-8 -*-
from PIL import Image
import json, os, urllib.request
import numpy as np

SHOT = r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-be822252-f3e1-4771-98cc-eda81cd12c9e.jpg"
IMG_ROOT = r"C:\Users\Mikew0911\Desktop\ggen_db_images\images"
im = Image.open(SHOT).convert("RGB")

def local_path(url):
    p = str(url or "").split("?")[0]
    if "/images/" not in p:
        return ""
    return os.path.join(IMG_ROOT, p.split("/images/", 1)[1].replace("/", os.sep))

def fetch_all(kind):
    rows, page = [], 1
    while page <= 40:
        data = json.load(urllib.request.urlopen(f"http://127.0.0.1:5000/api/{kind}?lang=EN&page={page}&per_page=200", timeout=60))
        batch = data.get(kind) or next((v for v in data.values() if isinstance(v, list) and v and isinstance(v[0], dict) and "id" in v[0]), None)
        if not batch:
            break
        rows.extend(batch)
        if len(batch) < 40 or (data.get("total") and len(rows) >= int(data["total"])):
            break
        page += 1
    return rows

def prep(img, size=32, inset=0.08):
    img = img.convert("RGB")
    ww, hh = img.size
    dx, dy = int(round(ww * inset)), int(round(hh * inset))
    img = img.crop((dx, dy, max(dx + 1, ww - dx), max(dy + 1, hh - dy))).resize((size, size), Image.Resampling.BICUBIC)
    a = np.asarray(img).astype(np.float32)
    a -= a.mean()
    n = np.linalg.norm(a)
    return a / n if n > 1e-6 else a

def build(rows):
    out = []
    for row in rows:
        path = local_path(row.get("thum") or "")
        if path and os.path.isfile(path):
            out.append((prep(Image.open(path)), str(row["id"]), row.get("name")))
    return out

def match(crop, index):
    feat = prep(crop)
    best = (-2.0, None, None)
    second = -2.0
    for feat2, iid, name in index:
        sc = float(np.sum(feat * feat2))
        if sc > best[0]:
            second = best[0]
            best = (sc, iid, name)
        elif sc > second:
            second = sc
    return best[0], best[2], best[0] - second

print("index")
uindex = build(fetch_all("units"))
cindex = build(fetch_all("characters"))

stages = {
    1: {"ux": [181, 220, 260, 299, 338], "uy": 154, "cy": 192, "size": 34},
    2: {"ux": [540, 579, 618, 657, 696], "uy": 154, "cy": 192, "size": 34},
    3: {"ux": [181, 220, 260, 299, 338], "uy": 343, "cy": 381, "size": 34},
}

def search(x, y, size, index):
    best = None
    for dy in range(-3, 4):
        for dx in range(-3, 4):
            crop = im.crop((x + dx, y + dy, x + dx + size, y + dy + size))
            sc, name, gap = match(crop, index)
            if best is None or sc > best[0]:
                best = (sc, name, gap, dx, dy)
    return best

for sn, g in stages.items():
    print("STAGE", sn)
    for i, x in enumerate(g["ux"]):
        sc, name, gap, dx, dy = search(x, g["uy"], g["size"], uindex)
        print(f"  U{i} {round(sc,3)} gap {round(gap,3)} off {dx,dy} {name}")
    for i, x in enumerate(g["ux"]):
        sc, name, gap, dx, dy = search(x, g["cy"], g["size"], cindex)
        print(f"  C{i} {round(sc,3)} gap {round(gap,3)} off {dx,dy} {name}")
