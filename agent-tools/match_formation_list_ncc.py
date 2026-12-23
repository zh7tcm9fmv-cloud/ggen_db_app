# -*- coding: utf-8 -*-
"""Inner-crop NCC match for Formation List feasibility."""
from PIL import Image
import json, os, urllib.request
import numpy as np

SHOT = r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-be822252-f3e1-4771-98cc-eda81cd12c9e.jpg"
IMG_ROOT = r"C:\Users\Mikew0911\Desktop\ggen_db_images\images"
im = Image.open(SHOT).convert("RGB")

def boxes(xs, y0, y1, w=34):
    return [(x, y0, x + w, y1) for x in xs]

SLOTS = []
for sid, xs, uy, cy in (
    ("s1", [181, 220, 260, 299, 338], (154, 186), (192, 224)),
    ("s2", [540, 580, 619, 658, 696], (154, 186), (192, 224)),
    ("s3", [181, 220, 260, 299, 338], (344, 376), (382, 414)),
):
    for i, box in enumerate(boxes(xs, uy[0], uy[1])):
        SLOTS.append((sid, "unit", i, box))
    for i, box in enumerate(boxes(xs, cy[0], cy[1])):
        SLOTS.append((sid, "char", i, box))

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

def prep(img, size=28, inset=0.12):
    img = img.convert("RGB")
    w, h = img.size
    dx, dy = int(w * inset), int(h * inset)
    img = img.crop((dx, dy, max(dx + 1, w - dx), max(dy + 1, h - dy)))
    img = img.resize((size, size), Image.Resampling.BILINEAR)
    arr = np.asarray(img).astype(np.float32)
    arr = arr - arr.mean()
    n = np.linalg.norm(arr)
    if n < 1e-6:
        return arr
    return arr / n

def load_cat(rows):
    cat = []
    for row in rows:
        path = local_path(row.get("thum") or row.get("thumb") or "")
        if path and os.path.isfile(path):
            cat.append((str(row["id"]), row.get("name") or "", prep(Image.open(path))))
    return cat

units = load_cat(fetch_all("units"))
chars = load_cat(fetch_all("characters"))
print("catalog", len(units), len(chars))

def rank(probe, cat):
    best = []
    for cid, name, vec in cat:
        best.append((float(np.sum(probe * vec)), name))
    best.sort(reverse=True)
    return best[:3]

for sid, kind, i, box in SLOTS:
    crop = im.crop(box)
    cat = units if kind == "unit" else chars
    hits = rank(prep(crop), cat)
    gap = hits[0][0] - hits[1][0]
    print(f"{sid} {kind}{i} {hits[0][0]:.3f} gap {gap:.3f} | {hits[0][1]} || {hits[1][1]}")
