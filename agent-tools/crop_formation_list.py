# -*- coding: utf-8 -*-
from PIL import Image
import os

SHOT = r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-be822252-f3e1-4771-98cc-eda81cd12c9e.jpg"
OUT = r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\notice_1223\formation_list"
os.makedirs(OUT, exist_ok=True)
im = Image.open(SHOT).convert("RGB")
im.save(os.path.join(OUT, "full.png"))
# coarse cards from the 1024x471 capture
cards = {
    "s1": (48, 78, 500, 250),
    "s2": (512, 78, 980, 250),
    "s3": (48, 248, 500, 420),
    "s4": (512, 248, 980, 420),
}
for name, box in cards.items():
    im.crop(box).save(os.path.join(OUT, name + ".png"))
print("saved", OUT, im.size)
