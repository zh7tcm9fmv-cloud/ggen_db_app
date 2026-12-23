# -*- coding: utf-8 -*-
"""Retry glance matching with inner crops and character face squares."""
from PIL import Image, ImageOps, ImageFilter, ImageChops, ImageStat
import json, os, urllib.request

SHOT = r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-dc274e54-fa4d-45ad-aa55-7ee00b3dc382.png"
IMG_ROOT = r"C:\Users\Mikew0911\Desktop\ggen_db_images\images"
OUT = r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\notice_1223\dom_shot_crops"

im = Image.open(SHOT).convert("RGB")
xs = [(14, 92), (96, 173), (178, 255), (259, 337), (341, 418)]

def local_path(url):
    p = str(url or "").split("?")[0]
    if "/images/" not in p:
        return ""
    return os.path.join(IMG_ROOT, p.split("/images/", 1)[1].replace("/", os.sep))

def fetch_all(kind):
    rows = []
    page = 1
    while True:
        url = f"http://127.0.0.1:5000/api/{kind}?lang=EN&page={page}&per_page=200"
        with urllib.request.urlopen(url, timeout=60) as r:
            data = json.load(r)
        batch = None
        for v in data.values():
            if isinstance(v, list) and v and isinstance(v[0], dict) and "id" in v[0]:
                batch = v
                break
        if not batch:
            break
        rows.extend(batch)
        if len(rows) >= int(data.get("total") or 0) or len(batch) < 50:
            break
        page += 1
    return rows

def inner(img, frac):
    w, h = img.size
    dx, dy = int(w * frac), int(h * frac)
    return img.crop((dx, dy, w - dx, h - dy))

def face_square(img):
    img = img.convert("RGB")
    w, h = img.size
    side = min(w, h)
    # face sits in the upper portion of bust thumbs
    top = max(0, int(h * 0.02))
    left = max(0, (w - side) // 2)
    if h > w:
        side = w
        top = 0
    return img.crop((left, top, left + side, top + side))

def vec(img, size=32):
    g = ImageOps.grayscale(img.resize((size, size), Image.Resampling.BILINEAR))
    px = list(g.getdata())
    mean = sum(px) / len(px)
    return [p - mean for p in px]

def corr(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    na = sum(x * x for x in a) ** 0.5
    nb = sum(y * y for y in b) ** 0.5
    if na < 1e-6 or nb < 1e-6:
        return -1
    return dot / (na * nb)

units = fetch_all("units")
chars = fetch_all("characters")
unit_cat = []
for row in units:
    path = local_path(row.get("thum"))
    if path and os.path.isfile(path):
        unit_cat.append((row["id"], row["name"], vec(inner(Image.open(path).convert("RGB"), 0.06))))
char_cat = []
for row in chars:
    path = local_path(row.get("thum"))
    if path and os.path.isfile(path):
        face = face_square(Image.open(path))
        char_cat.append((row["id"], row["name"], vec(inner(face, 0.04)), face))
print("catalog", len(unit_cat), len(char_cat))

def rank(probe, catalog):
    scored = [(corr(probe, item[2]), item[0], item[1]) for item in catalog]
    scored.sort(reverse=True)
    return scored[:4]

for i, (x0, x1) in enumerate(xs):
    crop = im.crop((x0 + 6, 18, x1 - 6, 68))
    crop.save(os.path.join(OUT, f"unit_inner{i}.png"))
    print("UNIT", i, [(round(s, 3), n) for s, _, n in rank(vec(crop), unit_cat)])

for i, (x0, x1) in enumerate(xs):
    crop = im.crop((x0 + 8, 98, x1 - 8, 146))
    crop.save(os.path.join(OUT, f"char_inner{i}.png"))
    hits = rank(vec(crop), char_cat)
    print("CHAR", i, [(round(s, 3), n) for s, _, n in hits])
    # save best face for visual check
    best_id = hits[0][1]
    for cid, name, _v, face in char_cat:
        if cid == best_id:
            face.resize((64, 64)).save(os.path.join(OUT, f"char_best{i}.png"))
            break
