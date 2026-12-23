# -*- coding: utf-8 -*-
"""Prototype Formation List read on the owner capture. Not product code."""
from PIL import Image
import json, os, urllib.request
import numpy as np

SHOT = r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-be822252-f3e1-4771-98cc-eda81cd12c9e.jpg"
IMG_ROOT = r"C:\Users\Mikew0911\Desktop\ggen_db_images\images"
OUT = r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\notice_1223\formation_list"
os.makedirs(OUT, exist_ok=True)

im = Image.open(SHOT).convert("RGB")
arr = np.asarray(im).astype(np.int16)
h, w = arr.shape[:2]
print("size", w, h)

# Gold medal pixels
r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
gold = (r > 180) & (g > 120) & (g < 210) & (b < 90) & (r > g + 20)
ys, xs = np.where(gold)
print("gold px", len(xs))

# cluster gold blobs
used = np.zeros(len(xs), dtype=bool)
blobs = []
pts = list(zip(xs.tolist(), ys.tolist()))
# grid hash
from collections import defaultdict
cells = defaultdict(list)
for i, (x, y) in enumerate(pts):
    cells[(x // 8, y // 8)].append(i)

seen = set()
for i, (x, y) in enumerate(pts):
    if i in seen:
        continue
    stack = [i]
    seen.add(i)
    members = []
    while stack:
        j = stack.pop()
        members.append(j)
        cx, cy = pts[j]
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for k in cells.get((cx // 8 + dx, cy // 8 + dy), []):
                    if k in seen:
                        continue
                    kx, ky = pts[k]
                    if abs(kx - cx) <= 6 and abs(ky - cy) <= 6:
                        seen.add(k)
                        stack.append(k)
    if len(members) < 8:
        continue
    mx = sum(pts[j][0] for j in members) / len(members)
    my = sum(pts[j][1] for j in members) / len(members)
    blobs.append((mx, my, len(members)))

blobs.sort(key=lambda t: (round(t[1] / 8), t[0]))
print("blobs", len(blobs))
for b in blobs:
    print("  medal", round(b[0], 1), round(b[1], 1), b[2])

# triplets
trips = []
blobs_sorted = sorted(blobs, key=lambda t: (t[1], t[0]))
usedb = set()
for i, a in enumerate(blobs_sorted):
    if i in usedb:
        continue
    row = [a]
    for j in range(i + 1, len(blobs_sorted)):
        if abs(blobs_sorted[j][1] - a[1]) <= 6:
            row.append(blobs_sorted[j])
    row.sort(key=lambda t: t[0])
    # find consecutive pitch ~18-26
    k = 0
    while k + 2 < len(row):
        p1 = row[k + 1][0] - row[k][0]
        p2 = row[k + 2][0] - row[k + 1][0]
        if 14 <= p1 <= 28 and 14 <= p2 <= 28 and abs(p1 - p2) <= 5:
            trips.append(row[k:k + 3])
            usedb.update(range(i, i + 3))
            k += 3
        else:
            k += 1
print("triplets", len(trips))
for t in trips:
    print("  trip", [(round(m[0], 1), round(m[1], 1)) for m in t])


def local_path(url):
    p = str(url or "").split("?")[0]
    if "/images/" not in p:
        return ""
    return os.path.join(IMG_ROOT, p.split("/images/", 1)[1].replace("/", os.sep))


def fetch_all(kind):
    rows, page = [], 1
    while page <= 40:
        url = f"http://127.0.0.1:5000/api/{kind}?lang=EN&page={page}&per_page=200"
        data = json.load(urllib.request.urlopen(url, timeout=60))
        batch = None
        for key in (kind, "items", "results", "data"):
            if isinstance(data.get(key), list):
                batch = data[key]
                break
        if batch is None:
            batch = next((v for v in data.values() if isinstance(v, list) and v and isinstance(v[0], dict) and "id" in v[0]), None)
        if not batch:
            break
        rows.extend(batch)
        total = int(data.get("total") or 0)
        if (total and len(rows) >= total) or len(batch) < 40:
            break
        page += 1
    return rows


def prep(img, size=28, inset=0.12):
    img = img.convert("RGB")
    ww, hh = img.size
    dx, dy = int(round(ww * inset)), int(round(hh * inset))
    img = img.crop((dx, dy, max(dx + 1, ww - dx), max(dy + 1, hh - dy))).resize((size, size), Image.Resampling.BICUBIC)
    a = np.asarray(img).astype(np.float32)
    a = a - a.mean()
    n = np.linalg.norm(a)
    return a / n if n > 1e-6 else a


def build_index(rows):
    idx = []
    for row in rows:
        path = local_path(row.get("thum") or row.get("thumb") or "")
        if not path or not os.path.isfile(path):
            continue
        try:
            feat = prep(Image.open(path))
        except Exception:
            continue
        idx.append((feat, str(row.get("id")), row.get("name"), path))
    return idx


def best_match(crop, index):
    feat = prep(crop)
    best = (-2, None)
    second = -2
    for item in index:
        sc = float(np.sum(feat * item[0]))
        if sc > best[0]:
            second = best[0]
            best = (sc, item)
        elif sc > second:
            second = sc
    return best[0], best[1], best[0] - second


print("loading catalog")
units = fetch_all("units")
chars = fetch_all("characters")
print("units", len(units), "chars", len(chars), "sample keys", list(units[0].keys())[:12] if units else None)
uindex = build_index(units)
cindex = build_index(chars)
print("indexed", len(uindex), len(cindex))

# geometry from first triplet if present, else measured
# Use medal pitch as scale. Reference pitch ~21, unit size ~34, unit pitch ~39
for ti, trip in enumerate(trips):
    pitch = ((trip[1][0] - trip[0][0]) + (trip[2][0] - trip[1][0])) / 2.0
    scale = pitch / 21.0
    mx0, my = trip[0][0], trip[0][1]
    # measured on this capture: first unit x is ~268 left of first medal, unit top ~31 below medal y
    unit0 = mx0 - 268 * scale
    unit_y = my + 31 * scale
    char_y = my + 69 * scale
    usize = 34 * scale
    upitch = 39 * scale
    print(f"\nTRIP {ti} pitch {pitch:.1f} scale {scale:.3f} medal0 {mx0:.1f},{my:.1f}")
    for slot in range(5):
        x = unit0 + slot * upitch
        box = (int(round(x)), int(round(unit_y)), int(round(x + usize)), int(round(unit_y + usize)))
        crop = im.crop(box)
        sc, hit, gap = best_match(crop, uindex)
        print(f"  U{slot}", box, round(sc, 3), "gap", round(gap, 3), hit[2] if hit else None)
        crop.resize((68, 68), Image.Resampling.NEAREST).save(os.path.join(OUT, f"proto_t{ti}_u{slot}.png"))
    for slot in range(5):
        x = unit0 + slot * upitch
        box = (int(round(x)), int(round(char_y)), int(round(x + usize)), int(round(char_y + usize * 0.95)))
        # char icons slightly shorter in earlier measure; keep square-ish
        box = (int(round(x)), int(round(char_y)), int(round(x + usize)), int(round(char_y + usize)))
        crop = im.crop(box)
        sc, hit, gap = best_match(crop, cindex)
        print(f"  C{slot}", box, round(sc, 3), "gap", round(gap, 3), hit[2] if hit else None)
        crop.resize((68, 68), Image.Resampling.NEAREST).save(os.path.join(OUT, f"proto_t{ti}_c{slot}.png"))
