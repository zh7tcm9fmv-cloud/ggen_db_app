# -*- coding: utf-8 -*-
from PIL import Image
import json, os, urllib.request
import numpy as np

SHOT = r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-be822252-f3e1-4771-98cc-eda81cd12c9e.jpg"
IMG_ROOT = r"C:\Users\Mikew0911\Desktop\ggen_db_images\images"
im = Image.open(SHOT).convert("RGB")
crop = im.crop((338, 154, 372, 188))

def local_path(url):
    p = str(url or "").split("?")[0]
    return os.path.join(IMG_ROOT, p.split("/images/", 1)[1].replace("/", os.sep)) if "/images/" in p else ""

def fetch_all(kind):
    rows, page = [], 1
    while page <= 40:
        data = json.load(urllib.request.urlopen(f"http://127.0.0.1:5000/api/{kind}?lang=EN&page={page}&per_page=200", timeout=60))
        batch = data.get(kind) or next(v for v in data.values() if isinstance(v, list) and v and isinstance(v[0], dict))
        rows.extend(batch)
        if len(batch) < 40:
            break
        page += 1
    return rows

def prep(img, size=32, inset=0.08):
    img = img.convert("RGB")
    ww, hh = img.size
    dx, dy = int(round(ww * inset)), int(round(hh * inset))
    img = img.crop((dx, dy, max(dx + 1, ww - dx), max(dy + 1, hh - dy))).resize((size, size), Image.Resampling.BICUBIC)
    a = np.asarray(img).astype(np.float32)
    a -= a.mean()
    n = np.linalg.norm(a)
    return a / n if n > 1e-6 else a

feat = prep(crop)
rows = fetch_all("units")
scored = []
for row in rows:
    path = local_path(row.get("thum"))
    if not path or not os.path.isfile(path):
        continue
    scored.append((float(np.sum(feat * prep(Image.open(path)))), row["name"], row["id"], path))
scored.sort(reverse=True)
for item in scored[:12]:
    print(round(item[0], 3), item[1], item[2])
# also chars stage2 slot2
crop2 = im.crop((618, 192, 652, 226))
feat2 = prep(crop2)
rows = fetch_all("characters")
scored = []
for row in rows:
    path = local_path(row.get("thum"))
    if path and os.path.isfile(path):
        scored.append((float(np.sum(feat2 * prep(Image.open(path)))), row["name"], row["id"]))
scored.sort(reverse=True)
print("CHAR")
for item in scored[:8]:
    print(round(item[0], 3), item[1], item[2])
