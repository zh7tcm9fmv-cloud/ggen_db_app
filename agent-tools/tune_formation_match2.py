# -*- coding: utf-8 -*-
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

def prep_color(img, inset=0.16, size=28):
    img = img.convert("RGB")
    w, h = img.size
    dx, dy = int(round(w * inset)), int(round(h * inset))
    img = img.crop((dx, dy, max(dx + 1, w - dx), max(dy + 1, h - dy)))
    img = img.resize((size, size), Image.Resampling.BILINEAR)
    arr = np.asarray(img).astype(np.float32)
    arr = arr - arr.mean()
    n = np.linalg.norm(arr)
    return arr / n if n > 1e-6 else arr

def prep_gray(img, inset=0.16, size=28):
    img = img.convert("L")
    w, h = img.size
    dx, dy = int(round(w * inset)), int(round(h * inset))
    img = img.crop((dx, dy, max(dx + 1, w - dx), max(dy + 1, h - dy)))
    img = img.resize((size, size), Image.Resampling.BILINEAR)
    arr = np.asarray(img).astype(np.float32).reshape(-1)
    arr = arr - arr.mean()
    n = np.linalg.norm(arr)
    return arr / n if n > 1e-6 else arr

def hist(img, inset=0.16):
    img = img.convert("RGB")
    w, h = img.size
    dx, dy = int(round(w * inset)), int(round(h * inset))
    img = img.crop((dx, dy, max(dx + 1, w - dx), max(dy + 1, h - dy))).resize((24, 24))
    arr = np.asarray(img).astype(np.int16)
    # 4x4x4 color hist
    q = (arr // 64).clip(0, 3)
    idx = q[:, :, 0] * 16 + q[:, :, 1] * 4 + q[:, :, 2]
    hst = np.bincount(idx.reshape(-1), minlength=64).astype(np.float32)
    hst /= max(1.0, hst.sum())
    return hst

def load(kind, extra_keys=()):
    cat = []
    for row in fetch_all(kind):
        path = ""
        for key in ("thum", "thumb", "portrait", "art") + tuple(extra_keys):
            path = local_path(row.get(key) or "")
            if path and os.path.isfile(path):
                break
            path = ""
        if not path:
            continue
        img = Image.open(path).convert("RGB")
        cat.append({
            "id": str(row["id"]),
            "name": row.get("name") or "",
            "img": img,
            "c": prep_color(img),
            "g": prep_gray(img),
            "h": hist(img),
        })
    return cat

units = load("units")
chars = load("characters")
supps = load("supporters")
print("loaded", len(units), len(chars), len(supps))
print("supp keys sample")
rows = fetch_all("supporters")
print(sorted(rows[0].keys()))
print({k: rows[0].get(k) for k in rows[0] if any(t in k for t in ("thum", "thumb", "art", "portrait", "icon"))})

def rank(crop, cat, n=5):
    pc, pg, ph = prep_color(crop), prep_gray(crop), hist(crop)
    scored = []
    for row in cat:
        color = float(np.sum(pc * row["c"]))
        gray = float(np.sum(pg * row["g"]))
        # histogram intersection
        hi = float(np.minimum(ph, row["h"]).sum())
        score = 0.55 * color + 0.30 * gray + 0.15 * hi
        scored.append((score, color, gray, hi, row["name"], row["id"], row["img"]))
    scored.sort(reverse=True)
    return scored[:n]

SLOTS = []
for sid, xs, uy, cy in (
    ("s1", [181, 220, 260, 299, 338], 154, 192),
    ("s2", [540, 579, 618, 657, 696], 154, 192),
    ("s3", [181, 220, 260, 299, 338], 344, None),
    ("s4", [540, 579, 618, 657, 696], 344, None),
):
    for i, x in enumerate(xs):
        SLOTS.append((sid, "unit", i, im.crop((x, uy, x + 34, uy + 32)), units))
        if cy:
            SLOTS.append((sid, "char", i, im.crop((x, cy, x + 34, cy + 32)), chars))

for sid, kind, i, crop, cat in SLOTS:
    top = rank(crop, cat)
    gap = top[0][0] - top[1][0]
    print(f"{sid} {kind}{i} {top[0][0]:.3f} gap {gap:.3f} | {top[0][4]} || {top[1][4]} {top[1][0]:.3f}")
    if kind == "char" and (gap < 0.03 or top[0][0] < 0.62):
        crop.save(os.path.join(OUT, f"weak_{sid}_{kind}{i}.png"))
        top[0][6].save(os.path.join(OUT, f"weak_{sid}_{kind}{i}_best.png"))
        top[1][6].save(os.path.join(OUT, f"weak_{sid}_{kind}{i}_2.png"))

# supporters: tighter face crop from card
for sid, box in (("s1", (392, 188, 428, 220)), ("s2", (752, 188, 788, 220))):
    crop = im.crop(box)
    crop.save(os.path.join(OUT, f"face_{sid}.png"))
    top = rank(crop, supps)
    print(sid, "supp", " | ".join(f"{s[0]:.3f}:{s[4]}" for s in top))
