# -*- coding: utf-8 -*-
from PIL import Image
import json, os, urllib.request
import numpy as np

SHOT = r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-be822252-f3e1-4771-98cc-eda81cd12c9e.jpg"
IMG_ROOT = r"C:\Users\Mikew0911\Desktop\ggen_db_images\images"
im = Image.open(SHOT).convert("RGB")
crop = im.crop((299, 192, 333, 224))
print("crop", crop.size, "mean", np.asarray(crop).mean(axis=(0, 1)))

def local_path(url):
    p = str(url or "").split("?")[0]
    return os.path.join(IMG_ROOT, p.split("/images/", 1)[1].replace("/", os.sep))

def fetch_all(kind):
    rows, page = [], 1
    while True:
        url = f"http://127.0.0.1:5000/api/{kind}?lang=EN&page={page}&per_page=200"
        data = json.load(urllib.request.urlopen(url, timeout=60))
        batch = next((v for v in data.values() if isinstance(v, list) and v and isinstance(v[0], dict) and "id" in v[0]), None)
        if not batch:
            break
        rows.extend(batch)
        if len(rows) >= int(data.get("total") or 0) or len(batch) < 50:
            break
        page += 1
    return rows

def prep(img, size=32, inset=0.14):
    img = img.convert("RGB")
    w, h = img.size
    dx, dy = int(round(w * inset)), int(round(h * inset))
    img = img.crop((dx, dy, max(dx + 1, w - dx), max(dy + 1, h - dy))).resize((size, size), Image.Resampling.BICUBIC)
    arr = np.asarray(img).astype(np.float32)
    arr = arr - arr.mean()
    n = np.linalg.norm(arr)
    return arr / n if n > 1e-6 else arr

probe = prep(crop)
rows = fetch_all("characters")
scored = []
for row in rows:
    path = local_path(row.get("thum") or "")
    if not path or not os.path.isfile(path):
        continue
    scored.append((float(np.sum(probe * prep(Image.open(path)))), row.get("name"), path))
scored.sort(reverse=True)
print("TOP")
for item in scored[:8]:
    print(round(item[0], 3), item[1])
for item in scored:
    if item[1] in ("Juca Meilasch", "Vincent Gleissner"):
        print("named", round(item[0], 3), item[1], item[2])

# helmet-looking: save top3
out = r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\notice_1223\formation_list"
crop.resize((128, 128), Image.Resampling.NEAREST).save(os.path.join(out, "dbg_c3.png"))
for i, item in enumerate(scored[:3]):
    Image.open(item[2]).save(os.path.join(out, f"dbg_c3_top{i}.png"))
    print("saved", item[1], item[2])
