# -*- coding: utf-8 -*-
from PIL import Image
import os
SHOT = r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-be822252-f3e1-4771-98cc-eda81cd12c9e.jpg"
OUT = r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\notice_1223\formation_list"
im = Image.open(SHOT).convert("RGB")
# Qubeley slot + nearby
im.crop((338, 154, 372, 188)).resize((136, 136), Image.Resampling.NEAREST).save(os.path.join(OUT, "qa_qubeley_slot.png"))
# stage1 chars
for i, x in enumerate([181, 220, 260, 299, 338]):
    im.crop((x, 192, x + 34, 226)).resize((102, 102), Image.Resampling.NEAREST).save(os.path.join(OUT, f"qa_s1c{i}.png"))
for i, x in enumerate([540, 579, 618, 657, 696]):
    im.crop((x, 192, x + 34, 226)).resize((102, 102), Image.Resampling.NEAREST).save(os.path.join(OUT, f"qa_s2c{i}.png"))
# stage3 lower band
im.crop((160, 330, 520, 430)).resize((720, 200), Image.Resampling.NEAREST).save(os.path.join(OUT, "qa_s3_band.png"))
# supporter regions guess right of chars
im.crop((370, 185, 500, 250)).resize((390, 195), Image.Resampling.NEAREST).save(os.path.join(OUT, "qa_s1_suppreg.png"))
im.crop((730, 185, 870, 250)).resize((420, 195), Image.Resampling.NEAREST).save(os.path.join(OUT, "qa_s2_suppreg.png"))
# title band
im.crop((150, 100, 450, 150)).resize((600, 100), Image.Resampling.NEAREST).save(os.path.join(OUT, "qa_s1_title.png"))
print("saved", im.size)
