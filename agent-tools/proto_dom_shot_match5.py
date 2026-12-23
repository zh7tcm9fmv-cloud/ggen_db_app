# -*- coding: utf-8 -*-
"""Color match with character face crops taken from the top of bust thumbs."""
from PIL import Image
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

def color_vec(img, size=36):
    img = img.convert("RGB").resize((size, size), Image.Resampling.BILINEAR)
    px = img.load()
    out = []
    for y in range(size):
        for x in range(size):
            # drop badge corners
            if (x < 7 and y < 7) or (x >= size - 7 and y < 7):
                out.extend((0, 0, 0))
            else:
                out.extend(px[x, y])
    mean = sum(out) / len(out)
    return [v - mean for v in out]

def corr(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    na = sum(x * x for x in a) ** 0.5
    nb = sum(y * y for y in b) ** 0.5
    if na < 1e-6 or nb < 1e-6:
        return -1.0
    return dot / (na * nb)

def face_from_bust(img):
    img = img.convert("RGB")
    w, h = img.size
    # face occupies the upper ~62% of these bust thumbs
    side = w
    top = 0
    bot = min(h, int(w * 0.78))
    crop = img.crop((0, top, w, bot))
    # square from top
    cw, ch = crop.size
    side = min(cw, ch)
    left = (cw - side) // 2
    return crop.crop((left, 0, left + side, side))

units = fetch_all("units")
chars = fetch_all("characters")
unit_cat = []
for row in units:
    path = local_path(row.get("thum"))
    if path and os.path.isfile(path):
        unit_cat.append((row["id"], row["name"], color_vec(Image.open(path))))
char_cat = []
for row in chars:
    path = local_path(row.get("thum"))
    if path and os.path.isfile(path):
        face = face_from_bust(Image.open(path))
        char_cat.append((row["id"], row["name"], color_vec(face), face))
print("catalog", len(unit_cat), len(char_cat))

def rank(probe, catalog):
    scored = [(corr(probe, item[2]), item[0], item[1]) for item in catalog]
    scored.sort(reverse=True)
    return scored[:4]

for i, (x0, x1) in enumerate(xs):
    crop = im.crop((x0 + 3, 14, x1 - 3, 72))
    print("UNIT", i, [(round(s, 3), n) for s, _, n in rank(color_vec(crop), unit_cat)])

for i, (x0, x1) in enumerate(xs):
    crop = im.crop((x0 + 7, 96, x1 - 7, 148))
    hits = rank(color_vec(crop), char_cat)
    print("CHAR", i, [(round(s, 3), n) for s, _, n in hits])
    best = hits[0][1]
    for cid, name, _v, face in char_cat:
        if cid == best:
            face.resize((72, 72)).save(os.path.join(OUT, f"face_best{i}.png"))
            break

# supporter portraits
supp_dir = os.path.join(IMG_ROOT, "Supporters")
print("supp dir", os.path.isdir(supp_dir), "files", len(os.listdir(supp_dir)) if os.path.isdir(supp_dir) else 0)
