# -*- coding: utf-8 -*-
"""Rematch Formation List slots with measured boxes."""
from PIL import Image
import json, os, urllib.request
import numpy as np

SHOT = r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-be822252-f3e1-4771-98cc-eda81cd12c9e.jpg"
IMG_ROOT = r"C:\Users\Mikew0911\Desktop\ggen_db_images\images"
OUT = r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\notice_1223\formation_list"
im = Image.open(SHOT).convert("RGB")

def local_path(url):
    p = str(url or "").split("?")[0]
    if "/images/" not in p:
        return ""
    return os.path.join(IMG_ROOT, p.split("/images/", 1)[1].replace("/", os.sep))

def fetch_all(kind):
    rows, page = [], 1
    while True:
        url = f"http://127.0.0.1:5000/api/{kind}?lang=EN&page={page}&per_page=200"
        with urllib.request.urlopen(url, timeout=60) as r:
            data = json.load(r)
        batch = next((v for v in data.values() if isinstance(v, list) and v and isinstance(v[0], dict) and "id" in v[0]), None)
        if not batch:
            break
        rows.extend(batch)
        if len(rows) >= int(data.get("total") or 0) or len(batch) < 50:
            break
        page += 1
    return rows

def prep(img, size=32, inset=0.08):
    img = img.convert("RGB")
    w, h = img.size
    dx, dy = int(w * inset), int(h * inset)
    img = img.crop((dx, dy, max(dx + 1, w - dx), max(dy + 1, h - dy)))
    img = img.resize((size, size), Image.Resampling.BILINEAR)
    arr = np.asarray(img).astype(np.float32)
    arr = arr - arr.mean()
    n = np.linalg.norm(arr)
    return arr / n if n > 1e-6 else arr

def load_cat(rows):
    cat = []
    for row in rows:
        path = local_path(row.get("thum") or row.get("thumb") or row.get("portrait") or "")
        if path and os.path.isfile(path):
            cat.append((str(row["id"]), row.get("name") or "", prep(Image.open(path)), row))
    return cat

units = load_cat(fetch_all("units"))
chars = load_cat(fetch_all("characters"))
supps = load_cat(fetch_all("supporters"))
print("catalog", len(units), len(chars), len(supps))

def rank(probe, cat, n=3):
    best = []
    for cid, name, vec, row in cat:
        best.append((float(np.sum(probe * vec)), name, cid))
    best.sort(reverse=True)
    return best[:n]

CARDS = [
    ("s1", [181, 220, 260, 299, 338], 154, 192, (378, 186, 430, 226)),
    ("s2", [540, 579, 618, 657, 696], 154, 192, (736, 186, 790, 226)),
    ("s3", [181, 220, 260, 299, 338], 344, 382, (378, 376, 430, 416)),
    ("s4", [540, 579, 618, 657, 696], 344, 382, (736, 376, 790, 416)),
]
W = 34
for sid, xs, uy, cy, sbox in CARDS:
    print("==", sid)
    for i, x in enumerate(xs):
        box = (x, uy, x + W, uy + 32)
        crop = im.crop(box)
        crop.save(os.path.join(OUT, f"r_{sid}_u{i}.png"))
        top = rank(prep(crop), units)
        print(" unit", i, " ".join(f"{s:.3f}:{n}" for s, n, _ in top))
    for i, x in enumerate(xs):
        box = (x, cy, x + W, cy + 32)
        if box[3] > im.size[1] - 2:
            print(" char", i, "CUT")
            continue
        crop = im.crop(box)
        crop.save(os.path.join(OUT, f"r_{sid}_c{i}.png"))
        top = rank(prep(crop), chars)
        print(" char", i, " ".join(f"{s:.3f}:{n}" for s, n, _ in top))
    if sbox[3] <= im.size[1]:
        crop = im.crop(sbox)
        crop.save(os.path.join(OUT, f"r_{sid}_supp.png"))
        # inner portrait
        inner = crop.crop((4, 2, crop.size[0] - 6, crop.size[1] - 8))
        top = rank(prep(inner, inset=0.04), supps)
        print(" supp", " ".join(f"{s:.3f}:{n}" for s, n, _ in top))
    else:
        print(" supp CUT")
