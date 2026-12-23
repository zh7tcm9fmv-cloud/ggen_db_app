# -*- coding: utf-8 -*-
from PIL import Image
import os
SHOT = r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-be822252-f3e1-4771-98cc-eda81cd12c9e.jpg"
OUT = r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\notice_1223\formation_list"
im = Image.open(SHOT).convert("RGB")
# stage 1 guesses
xs = [108, 146, 184, 222, 260]
for i, x in enumerate(xs):
    im.crop((x, 160, x + 34, 196)).resize((68, 72)).save(os.path.join(OUT, f"g_u{i}.png"))
    im.crop((x, 200, x + 34, 236)).resize((68, 72)).save(os.path.join(OUT, f"g_c{i}.png"))
im.crop((300, 158, 400, 210)).save(os.path.join(OUT, "g_supp.png"))
im.crop((100, 150, 410, 245)).resize((620, 190), Image.Resampling.NEAREST).save(os.path.join(OUT, "g_row.png"))
print("ok")
