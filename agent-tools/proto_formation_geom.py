# -*- coding: utf-8 -*-
from PIL import Image
import numpy as np
SHOT = r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-be822252-f3e1-4771-98cc-eda81cd12c9e.jpg"
im = Image.open(SHOT).convert("RGB")
arr = np.asarray(im)
# supporter card roughly: find teal frame right of stage1 chars
# print a horizontal band mean to locate card edges
band = arr[188:236, 360:520]
print("band", band.shape)
# save wider supporter search
im.crop((360, 175, 530, 255)).resize((510, 240), Image.Resampling.NEAREST).save(
    r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\notice_1223\formation_list\qa_s1_supp_wide.png")
# LB star row under stage1 units
im.crop((175, 180, 380, 198)).resize((615, 54), Image.Resampling.NEAREST).save(
    r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\notice_1223\formation_list\qa_s1_stars.png")
print("ok")
