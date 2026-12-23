# -*- coding: utf-8 -*-
"""Prototype: match the known Domination glance crop to catalog thumbs."""
from PIL import Image
import os

SHOT = r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-dc274e54-fa4d-45ad-aa55-7ee00b3dc382.png"
IMG_ROOT = r"C:\Users\Mikew0911\Desktop\ggen_db_images\images"

im = Image.open(SHOT).convert("RGB")
print("shot", im.size)
im.save(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\notice_1223\_shot_preview.png")

# print a coarse grid of brightness to locate slots
w, h = im.size
px = im.load()
print("sample rows")
for y in range(0, h, 8):
    ink = sum(1 for x in range(w) if sum(px[x, y]) > 40)
    print(f"y{y:03d} ink={ink}")
