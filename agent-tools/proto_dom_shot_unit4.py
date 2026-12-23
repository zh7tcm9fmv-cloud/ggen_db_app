# -*- coding: utf-8 -*-
from PIL import Image
import json, os, urllib.request

SHOT = r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-dc274e54-fa4d-45ad-aa55-7ee00b3dc382.png"
IMG = r"C:\Users\Mikew0911\Desktop\ggen_db_images\images\Trait\thum\thum_g3300u06900.webp"
im = Image.open(SHOT).convert("RGB")
crop = im.crop((344, 14, 415, 72))
thumb = Image.open(IMG).convert("RGB")
crop.resize((64, 64)).save(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\notice_1223\dom_shot_crops\unit4_cmp.png")
thumb.resize((64, 64)).save(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\notice_1223\dom_shot_crops\unit4_thumb.png")

def vec(img):
    img = img.convert("RGB").resize((32, 32), Image.Resampling.BILINEAR)
    px = list(img.getdata())
    flat = [c for p in px for c in p]
    mean = sum(flat) / len(flat)
    return [v - mean for v in flat]

def corr(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    na = sum(x * x for x in a) ** 0.5
    nb = sum(y * y for y in b) ** 0.5
    return dot / (na * nb)

print("unit4 vs infinite justice", round(corr(vec(crop), vec(thumb)), 3))

# score infinite justice rank already known; print its score via browse
url = "http://127.0.0.1:5000/api/unit/1330006900?lang=EN"
with urllib.request.urlopen(url) as r:
    d = json.load(r)
print(d.get("name"), d.get("thum"))
