# -*- coding: utf-8 -*-
from PIL import Image
import json, os, urllib.request
import numpy as np

SHOT = r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-be822252-f3e1-4771-98cc-eda81cd12c9e.jpg"
IMG_ROOT = r"C:\Users\Mikew0911\Desktop\ggen_db_images\images"
im = Image.open(SHOT).convert("RGB")
crop = im.crop((696, 192, 730, 224))

def local_path(url):
    p = str(url or "").split("?")[0]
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

def prep(img, size=28, inset=0.08, top=0.0, bot=1.0):
    img = img.convert("RGB")
    w, h = img.size
    img = img.crop((int(w*inset), int(h*top), int(w*(1-inset)), int(h*bot)))
    img = img.resize((size, size), Image.Resampling.BILINEAR)
    arr = np.asarray(img).astype(np.float32)
    arr -= arr.mean()
    n = np.linalg.norm(arr)
    return arr / n if n > 1e-6 else arr

probe = prep(crop)
rows = fetch_all("characters")
scored = []
for row in rows:
    path = local_path(row.get("thum") or "")
    if not path or not os.path.isfile(path):
        continue
    img = Image.open(path)
    for label, vec in (
        ("full", prep(img)),
        ("face", prep(img, top=0.0, bot=0.72)),
    ):
        scored.append((float(np.sum(probe * vec)), label, row.get("name")))
scored.sort(reverse=True)
print("TOP")
for item in scored[:8]:
    print(round(item[0], 3), item[1], item[2])
print("NAMED")
for item in scored:
    if item[2] in ("Amuro Ray", "Quattro Bajeena", "Char Aznable"):
        print(round(item[0], 3), item[1], item[2])
