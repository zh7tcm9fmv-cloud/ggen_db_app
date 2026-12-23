# -*- coding: utf-8 -*-
"""Offset-search character matcher + supporter card match. Saves top thumbs for visual QA."""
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

def ncc(a, b):
    a = a.astype(np.float32)
    b = b.astype(np.float32)
    a = a - a.mean()
    b = b - b.mean()
    na, nb = np.linalg.norm(a), np.linalg.norm(b)
    if na < 1e-6 or nb < 1e-6:
        return 0.0
    return float(np.sum((a / na) * (b / nb)))

def prep_arr(img, size=32, inset=0.14):
    img = img.convert("RGB")
    w, h = img.size
    dx, dy = int(round(w * inset)), int(round(h * inset))
    img = img.crop((dx, dy, max(dx + 1, w - dx), max(dy + 1, h - dy)))
    img = img.resize((size, size), Image.Resampling.BICUBIC)
    return np.asarray(img)

chars = []
for row in fetch_all("characters"):
    path = local_path(row.get("thum") or "")
    if path and os.path.isfile(path):
        img = Image.open(path).convert("RGB")
        chars.append((row.get("name") or "", prep_arr(img), img))

supps = []
for row in fetch_all("supporters"):
    path = local_path(row.get("thum") or "")
    if path and os.path.isfile(path):
        img = Image.open(path).convert("RGB")
        supps.append((row.get("name") or "", prep_arr(img, inset=0.04), img))

def best_offset(crop, cat_arr):
    # search small shifts of the crop window already extracted; compare resized inners
    best = -1.0
    w, h = crop.size
    for dy in (-2, -1, 0, 1, 2):
        for dx in (-2, -1, 0, 1, 2):
            x0 = max(0, dx)
            y0 = max(0, dy)
            x1 = min(w, w + dx)
            y1 = min(h, h + dy)
            if x1 - x0 < 16 or y1 - y0 < 16:
                continue
            piece = crop.crop((x0, y0, x1, y1))
            score = ncc(prep_arr(piece), cat_arr)
            if score > best:
                best = score
    return best

print("CHAR offset")
for sid, xs, cy in (("s1", [181, 220, 260, 299, 338], 192), ("s2", [540, 579, 618, 657, 696], 192)):
    for i, x in enumerate(xs):
        crop = im.crop((x - 1, cy - 1, x + 35, cy + 33))
        scored = []
        for name, arr, img in chars:
            scored.append((best_offset(crop, arr), name, img))
        scored.sort(key=lambda t: t[0], reverse=True)
        gap = scored[0][0] - scored[1][0]
        print(f"{sid} c{i} {scored[0][0]:.3f} gap {gap:.3f} | {scored[0][1]} || {scored[1][1]} || {scored[2][1]}")
        crop.save(os.path.join(OUT, f"qa_{sid}_c{i}.png"))
        scored[0][2].save(os.path.join(OUT, f"qa_{sid}_c{i}_best.png"))

print("SUPP")
for sid, box in (("s1", (386, 186, 456, 226)), ("s2", (744, 186, 816, 226))):
    crop = im.crop(box)
    crop.save(os.path.join(OUT, f"qa_{sid}_supp.png"))
    scored = []
    carr = prep_arr(crop, inset=0.02)
    for name, arr, img in supps:
        scored.append((ncc(carr, arr), name, img))
    scored.sort(key=lambda t: t[0], reverse=True)
    print(sid, " | ".join(f"{s:.3f}:{n}" for s, n, _ in scored[:4]))
    scored[0][2].save(os.path.join(OUT, f"qa_{sid}_supp_best.png"))
