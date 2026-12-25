from pathlib import Path

from PIL import Image

import domination_mode

PLAIN = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-b7c41686-cc49-4d4d-9c8d-ad8468e82bd2.jpg"
)
plain = Image.open(PLAIN).convert("RGB")

boxes = {
    "yellow_exact": (528, 62, 947, 389),
    "current": (527, 62, 947, 387),
    "head": (527, 56, 947, 380),
    "yellow_bottom_only": (527, 62, 947, 389),
    "yellow_left_only": (528, 62, 947, 387),
}
for name, box in boxes.items():
    crop = plain.crop(box)
    card = domination_mode._panel_looks_card_sortie(crop)
    framed = domination_mode._panel_looks_framed_sortie(crop)
    complete = domination_mode._panel_looks_complete_sortie(crop)
    print(name, crop.size, "card", card, "framed", framed, "complete", complete)

# OK button / strategy scan on plain
px = plain.load()
w, h = plain.size
print("size", w, h)

def blue_count(y, x0=527, x1=947):
    n = 0
    for x in range(x0, x1):
        r, g, b = px[x, y]
        if b > 160 and b > r + 40 and b > g + 20:
            n += 1
    return n

print("blue rows 370-410")
for y in range(370, 411):
    print(y, blue_count(y))
