# -*- coding: utf-8 -*-
from PIL import Image, ImageOps, ImageFilter, ImageEnhance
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

def vec(img, inset, size=24, gray=False):
    img = img.convert("L" if gray else "RGB")
    w, h = img.size
    dx, dy = int(w * inset), int(h * inset)
    img = img.crop((dx, dy, max(dx + 1, w - dx), max(dy + 1, h - dy)))
    img = img.resize((size, size), Image.Resampling.BILINEAR)
    arr = np.asarray(img).astype(np.float32)
    if gray:
        arr = arr.reshape(-1)
    arr = arr - arr.mean()
    n = np.linalg.norm(arr)
    return arr / n if n > 1e-6 else arr

chars = []
for row in fetch_all("characters"):
    path = local_path(row.get("thum") or "")
    if path and os.path.isfile(path):
        chars.append((row.get("name") or "", Image.open(path).convert("RGB"), path))
units = []
for row in fetch_all("units"):
    path = local_path(row.get("thum") or "")
    if path and os.path.isfile(path):
        units.append((row.get("name") or "", Image.open(path).convert("RGB")))

# save a few catalog thumbs
want = {
    "Vincent Gleissner", "Albert Bell", "Oliver Inoe", "Norris Packard",
    "Master Pierce Rayer", "Metchet Rubence", "Juca Meilasch", "Silver Crown",
    "Lockon Stratos", "Yuu Kajima", "Quattro Bajeena", "Hathaway Noa", "Akahana",
    "Chara Soon", "Amuro Ray", "Qubeley", "Haro",
}
for name, img, path in chars:
    if name in want:
        img.save(os.path.join(OUT, "chk_" + name.replace(" ", "_") + ".png"))
for name, img in units:
    if name in want:
        img.save(os.path.join(OUT, "chk_" + name.replace(" ", "_") + ".png"))

crops = {
    "s1c0": im.crop((181, 192, 215, 224)),
    "s1c1": im.crop((220, 192, 254, 224)),
    "s1c2": im.crop((260, 192, 294, 224)),
    "s1c3": im.crop((299, 192, 333, 224)),
    "s1c4": im.crop((338, 192, 372, 224)),
    "s2c0": im.crop((540, 192, 574, 224)),
    "s2c1": im.crop((579, 192, 613, 224)),
    "s2c4": im.crop((696, 192, 730, 224)),
    "qubeley": im.crop((338, 154, 372, 186)),
}

def rank(probe_img, cat, inset, gray=False):
    pv = vec(probe_img, inset, gray=gray)
    scored = []
    for name, img in cat:
        scored.append((float(np.dot(pv, vec(img, inset, gray=gray))), name))
    scored.sort(reverse=True)
    return scored[:4]

print("CHAR inset 0.18 gray")
for key in ["s1c0", "s1c1", "s1c2", "s1c3", "s1c4", "s2c0", "s2c1", "s2c4"]:
    top = rank(crops[key], [(n, im_) for n, im_, _ in chars], 0.18, gray=True)
    print(key, " | ".join(f"{s:.3f}:{n}" for s, n in top))

print("CHAR inset 0.22 color")
for key in ["s1c0", "s1c1", "s1c2", "s1c3", "s1c4", "s2c0", "s2c1", "s2c4"]:
    top = rank(crops[key], [(n, im_) for n, im_, _ in chars], 0.22, gray=False)
    print(key, " | ".join(f"{s:.3f}:{n}" for s, n in top))

print("QUBELEY")
for inset in (0.08, 0.16, 0.22, 0.28):
    top = rank(crops["qubeley"], units, inset, gray=False)
    print(inset, " | ".join(f"{s:.3f}:{n}" for s, n in top))
