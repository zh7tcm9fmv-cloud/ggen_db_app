from pathlib import Path

from PIL import Image, ImageDraw

import domination_mode

PLAIN = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-b7c41686-cc49-4d4d-9c8d-ad8468e82bd2.jpg"
)
YELLOW = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-de53f1c4-8e48-4152-8447-0c530c7ff5ab.jpg"
)
OUT = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check")
plain = Image.open(PLAIN).convert("RGB")
yellow = Image.open(YELLOW).convert("RGB")

band = plain.crop((520, 360, 960, 420))
band.resize((band.width * 3, band.height * 3), Image.NEAREST).save(OUT / "owner_plain_ok_band.jpg", quality=95)
yband = yellow.crop((520, 360, 960, 420))
yband.resize((yband.width * 3, yband.height * 3), Image.NEAREST).save(OUT / "owner_yellow_ok_band.jpg", quality=95)

# why card detector fails
for name, box in {
    "h325": (527, 62, 947, 387),
    "h326": (527, 62, 947, 388),
    "h327": (527, 62, 947, 389),
    "yellow": (528, 62, 947, 389),
}.items():
    crop = plain.crop(box)
    cols = domination_mode._sortie_card_columns(crop)
    peaks = domination_mode._edge_peaks(crop)
    print(name, "size", crop.size, "cols", cols, "peaks", peaks[:20], "card", domination_mode._panel_looks_card_sortie(crop))

# HEAD crop visual
head = plain.crop((527, 56, 947, 380))
head.save(OUT / "owner_head_crop.jpg", quality=95)
print("saved bands")
