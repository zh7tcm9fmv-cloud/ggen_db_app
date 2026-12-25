from pathlib import Path

from PIL import Image

import domination_mode

paths = {
    "panel_now": Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check\unframed_accepted.webp"),
    "framed": Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check\framed_accepted.webp"),
}
plain = Image.open(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-b7c41686-cc49-4d4d-9c8d-ad8468e82bd2.jpg"
).convert("RGB")
raw = plain.crop((527, 62, 947, 387))
print("raw current", raw.size, domination_mode._sortie_card_columns(raw), domination_mode._panel_looks_card_sortie(raw))
for name, path in paths.items():
    im = Image.open(path).convert("RGB")
    print(name, im.size, domination_mode._sortie_card_columns(im), "card", domination_mode._panel_looks_card_sortie(im))

# portrait check on false run for raw crop
im = raw
run = [15, 93, 175, 256, 338]
gap = (run[4] - run[0]) / 4
print("false portraits raw", [domination_mode._card_portrait(im, x, gap) for x in run])
im = Image.open(paths["panel_now"]).convert("RGB")
print("false portraits webp", [domination_mode._card_portrait(im, x, gap) for x in run])
print("peaks webp", domination_mode._edge_peaks(im))
print("peaks raw", domination_mode._edge_peaks(raw))
