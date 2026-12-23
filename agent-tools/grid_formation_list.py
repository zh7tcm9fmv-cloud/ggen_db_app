# -*- coding: utf-8 -*-
from PIL import Image, ImageDraw
SHOT = r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-be822252-f3e1-4771-98cc-eda81cd12c9e.jpg"
OUT = r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\notice_1223\formation_list\grid.png"
im = Image.open(SHOT).convert("RGB")
dr = ImageDraw.Draw(im)
w, h = im.size
for x in range(0, w, 20):
    dr.line((x, 0, x, h), fill=(255, 0, 0) if x % 100 == 0 else (80, 80, 80))
for y in range(0, h, 20):
    dr.line((0, y, w, y), fill=(0, 255, 255) if y % 100 == 0 else (80, 80, 80))
im.crop((40, 70, 520, 250)).resize((960, 360), Image.Resampling.NEAREST).save(OUT)
print("ok")
