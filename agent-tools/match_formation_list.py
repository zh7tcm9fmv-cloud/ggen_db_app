# -*- coding: utf-8 -*-
"""Match Formation List thumbs against catalog. Client-feasibility only."""
from PIL import Image
import json, os, urllib.request

SHOT = r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-be822252-f3e1-4771-98cc-eda81cd12c9e.jpg"
IMG_ROOT = r"C:\Users\Mikew0911\Desktop\ggen_db_images\images"
OUT = r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\notice_1223\formation_list"
im = Image.open(SHOT).convert("RGB")

def boxes(xs, y0, y1, w=34):
    return [(x, y0, x + w, y1) for x in xs]

STAGES = {
    "s1": {
        "units": boxes([181, 220, 260, 299, 338], 152, 187),
        "chars": boxes([181, 220, 260, 299, 338], 190, 226),
        "supp": (376, 186, 428, 224),
    },
    "s2": {
        "units": boxes([540, 580, 619, 658, 696], 152, 187),
        "chars": boxes([540, 580, 619, 658, 696], 190, 226),
        "supp": (744, 186, 816, 224),
    },
    "s3": {
        "units": boxes([181, 220, 260, 299, 338], 342, 377),
        "chars": boxes([181, 220, 260, 299, 338], 380, 416),
        "supp": (376, 376, 428, 414),
    },
}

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

def color_vec(img, size=32):
    img = img.convert("RGB").resize((size, size), Image.Resampling.BILINEAR)
    px = img.load()
    out = []
    for y in range(size):
        for x in range(size):
            # ignore corner badges
            if (x < 6 and y < 6) or (x >= size - 7 and y < 6) or (y >= size - 6 and x < 8):
                out.extend((0, 0, 0))
            else:
                out.extend(px[x, y])
    mean = sum(out) / float(len(out))
    return [v - mean for v in out]

def corr(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    na = sum(x * x for x in a) ** 0.5
    nb = sum(y * y for y in b) ** 0.5
    if na < 1e-6 or nb < 1e-6:
        return -1.0
    return dot / (na * nb)

def rank(probe, catalog, n=3):
    scored = [(corr(probe, item[2]), item[0], item[1]) for item in catalog]
    scored.sort(reverse=True)
    return scored[:n]

def load_cat(rows, face=False):
    cat = []
    for row in rows:
        path = local_path(row.get("thum") or row.get("thumb") or row.get("portrait") or "")
        if not path or not os.path.isfile(path):
            continue
        img = Image.open(path).convert("RGB")
        if face:
            w, h = img.size
            side = min(w, int(h * 0.72), w)
            img = img.crop((0, 0, w, min(h, int(w * 0.85))))
            cw, ch = img.size
            side = min(cw, ch)
            img = img.crop(((cw - side) // 2, 0, (cw - side) // 2 + side, side))
        cat.append((str(row["id"]), row.get("name") or "", color_vec(img)))
    return cat

units = fetch_all("units")
chars = fetch_all("characters")
supps = fetch_all("supporters")
unit_cat = load_cat(units)
char_face = load_cat(chars, face=True)
char_full = load_cat(chars, face=False)
supp_cat = load_cat(supps)
print("catalog", len(unit_cat), len(char_face), len(supp_cat))

for sid, spec in STAGES.items():
    print("==", sid)
    for i, box in enumerate(spec["units"]):
        crop = im.crop(box)
        crop.resize((68, 68)).save(os.path.join(OUT, f"{sid}_u{i}.png"))
        hits = rank(color_vec(crop), unit_cat)
        print(" U", i, [(round(s, 3), n) for s, _, n in hits])
    for i, box in enumerate(spec["chars"]):
        crop = im.crop(box)
        crop.resize((68, 68)).save(os.path.join(OUT, f"{sid}_c{i}.png"))
        a = rank(color_vec(crop), char_face)
        b = rank(color_vec(crop), char_full)
        print(" C", i, "face", [(round(s, 3), n) for s, _, n in a])
        print("    full", [(round(s, 3), n) for s, _, n in b])
    crop = im.crop(spec["supp"])
    crop.save(os.path.join(OUT, f"{sid}_supp.png"))
    print(" S", [(round(s, 3), n) for s, _, n in rank(color_vec(crop), supp_cat)])
