# -*- coding: utf-8 -*-
"""Match glance crops to catalog thumbs with a simple inner-pixel score."""
from PIL import Image
import os
import json
import urllib.request

SHOT = r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-dc274e54-fa4d-45ad-aa55-7ee00b3dc382.png"
IMG_ROOT = r"C:\Users\Mikew0911\Desktop\ggen_db_images\images"
OUT = r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\notice_1223"

im = Image.open(SHOT).convert("RGB")
# slot boxes from gap scan
xs = [(14, 92), (96, 173), (178, 255), (259, 337), (341, 418)]

def row_mean(y, x0, x1):
    px = im.load()
    s = 0
    for x in range(x0, x1):
        s += sum(px[x, y])
    return s / max(1, x1 - x0)

print("unit-band rows")
for y in range(im.size[1]):
    print(y, round(row_mean(y, 14, 92), 1), round(row_mean(y, 460, 660), 1))
