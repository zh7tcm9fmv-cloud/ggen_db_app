# -*- coding: utf-8 -*-
"""Content-crop matcher: catalog thumbs have black padding; Formation List icons are tight."""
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

def content_crop(img, head=0.72):
    img = img.convert("RGB")
    arr = np.asarray(img)
    mask = arr.max(axis=2) > 18
    if not mask.any():
        return img
    ys, xs = np.where(mask)
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    img = img.crop((x0, y0, x1, y1))
    w, h = img.size
    return img.crop((0, 0, w, max(1, int(h * head))))

def vec(img, size=28):
    img = img.convert("RGB").resize((size, size), Image.Resampling.BILINEAR)
    arr = np.asarray(img).astype(np.float32)
    arr = arr - arr.mean()
    n = np.linalg.norm(arr)
    return arr / n if n > 1e-6 else arr

def probe_vec(crop):
    # drop gold frame
    w, h = crop.size
    inner = crop.crop((int(w * 0.12), int(h * 0.12), int(w * 0.88), int(h * 0.90)))
    return vec(content_crop(inner, head=0.92))

chars = []
for row in fetch_all("characters"):
    path = local_path(row.get("thum") or "")
    if path and os.path.isfile(path):
        img = Image.open(path)
        chars.append((row.get("name") or "", vec(content_crop(img)), img))

units = []
for row in fetch_all("units"):
    path = local_path(row.get("thum") or "")
    if path and os.path.isfile(path):
        img = Image.open(path)
        units.append((row.get("name") or "", vec(content_crop(img, head=1.0)), img))

def rank(crop, cat):
    pv = probe_vec(crop)
    scored = [(float(np.sum(pv * v)), name) for name, v, _ in cat]
    scored.sort(reverse=True)
    return scored[:4]

print("CHARS")
for sid, xs, cy in (("s1", [181, 220, 260, 299, 338], 192), ("s2", [540, 579, 618, 657, 696], 192)):
    for i, x in enumerate(xs):
        crop = im.crop((x, cy, x + 34, cy + 32))
        top = rank(crop, chars)
        gap = top[0][0] - top[1][0]
        print(f"{sid} c{i} {top[0][0]:.3f} gap {gap:.3f} | {top[0][1]} || {top[1][1]}")

print("UNITS qubeley slot")
crop = im.crop((338, 154, 372, 186))
top = rank(crop, units)
print(top)
# rank of Qubeley
pv = probe_vec(crop)
scored = sorted(((float(np.sum(pv * v)), name) for name, v, _ in units), reverse=True)
for i, (s, name) in enumerate(scored):
    if name == "Qubeley":
        print("Qubeley rank", i + 1, s)
        break
print("top8", scored[:8])
