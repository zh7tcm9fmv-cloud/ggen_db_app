# -*- coding: utf-8 -*-
"""Score glance crops against local catalog thumbs."""
from PIL import Image
import json
import os
import urllib.request

SHOT = r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-dc274e54-fa4d-45ad-aa55-7ee00b3dc382.png"
IMG_ROOT = r"C:\Users\Mikew0911\Desktop\ggen_db_images\images"
CROP_DIR = r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\notice_1223\dom_shot_crops"
os.makedirs(CROP_DIR, exist_ok=True)

im = Image.open(SHOT).convert("RGB")
xs = [(14, 92), (96, 173), (178, 255), (259, 337), (341, 418)]
unit_y = (12, 74)
char_y = (90, 152)

def crop_box(x0, x1, y0, y1):
    return im.crop((x0, y0, x1, y1))

units = [crop_box(a, b, *unit_y) for a, b in xs]
chars = [crop_box(a, b, *char_y) for a, b in xs]
for i, c in enumerate(units):
    c.save(os.path.join(CROP_DIR, f"unit{i}.png"))
for i, c in enumerate(chars):
    c.save(os.path.join(CROP_DIR, f"char{i}.png"))
supp = im.crop((470, 36, 650, 140))
supp.save(os.path.join(CROP_DIR, "supp.png"))

def fetch_all(kind):
    rows = []
    page = 1
    while True:
        url = f"http://127.0.0.1:5000/api/{kind}?lang=EN&page={page}&per_page=200"
        with urllib.request.urlopen(url, timeout=60) as r:
            data = json.load(r)
        batch = data.get(kind) or data.get("items") or data.get("rows") or []
        if isinstance(data, list):
            batch = data
        if not batch:
            # try common keys
            for k, v in data.items():
                if isinstance(v, list) and v and isinstance(v[0], dict) and "id" in v[0]:
                    batch = v
                    break
        if not batch:
            print("empty", kind, "page", page, "keys", list(data)[:12] if isinstance(data, dict) else type(data))
            break
        rows.extend(batch)
        total = data.get("total") or data.get("count") if isinstance(data, dict) else None
        print(kind, "page", page, "got", len(batch), "acc", len(rows), "total", total)
        if total and len(rows) >= int(total):
            break
        if len(batch) < 50:
            break
        page += 1
        if page > 40:
            break
    return rows

def local_path(url):
    if not url:
        return ""
    p = str(url).split("?")[0]
    if "/static/images/" in p:
        rel = p.split("/static/images/", 1)[1]
    elif "/images/" in p:
        rel = p.split("/images/", 1)[1]
    else:
        return ""
    return os.path.join(IMG_ROOT, rel.replace("/", os.sep))

def prep(img, inset):
    img = img.convert("RGB")
    w, h = img.size
    img = img.crop((inset, inset, max(inset + 1, w - inset), max(inset + 1, h - inset)))
    return img.resize((28, 28), Image.Resampling.BILINEAR)

def score(a, b):
    pa, pb = a.load(), b.load()
    s = 0
    n = 0
    for y in range(28):
        for x in range(28):
            # ignore top-left role and top-right rarity corners
            if x < 8 and y < 8:
                continue
            if x > 19 and y < 8:
                continue
            ra, ga, ba = pa[x, y]
            rb, gb, bb = pb[x, y]
            s += abs(ra - rb) + abs(ga - gb) + abs(ba - bb)
            n += 1
    return s / max(1, n)

def load_thumb(path):
    if not path or not os.path.isfile(path):
        return None
    try:
        return prep(Image.open(path), 2)
    except Exception:
        return None

units_api = fetch_all("units")
chars_api = fetch_all("characters")
print("units", len(units_api), "chars", len(chars_api))
if units_api:
    print("unit keys", sorted(units_api[0].keys())[:30])
if chars_api:
    print("char keys", sorted(chars_api[0].keys())[:30])

unit_thumbs = []
for row in units_api:
    path = local_path(row.get("thum") or row.get("thumb") or "")
    thumb = load_thumb(path)
    if thumb:
        unit_thumbs.append((row.get("id"), row.get("name"), thumb))
char_thumbs = []
for row in chars_api:
    path = local_path(row.get("thum") or row.get("thumb") or "")
    thumb = load_thumb(path)
    if thumb:
        char_thumbs.append((row.get("id"), row.get("name"), thumb))
print("loaded unit thumbs", len(unit_thumbs), "char thumbs", len(char_thumbs))

def rank(crop, catalog, inset):
    probe = prep(crop, inset)
    scored = []
    for cid, name, thumb in catalog:
        scored.append((score(probe, thumb), cid, name))
    scored.sort()
    return scored[:3]

for i, crop in enumerate(units):
    print("UNIT", i, rank(crop, unit_thumbs, 4))
for i, crop in enumerate(chars):
    print("CHAR", i, rank(crop, char_thumbs, 4))
