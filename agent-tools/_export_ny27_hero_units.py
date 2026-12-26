"""Trim NY2027 hero unit cutouts and write WebP into the CDN checkout + local static."""
import json
import os
import shutil

from PIL import Image

SRC = {
    "g-ex.webp": r"C:\Users\Mikew0911\Desktop\2026 → 2027\gget2\p2.bahamut.com.tw\PRJ\2026\gget2\draw-result\g-ex.png",
    "spec-2-ex.webp": r"C:\Users\Mikew0911\Desktop\2026 → 2027\gget2\p2.bahamut.com.tw\PRJ\2026\gget2\draw-result\spec-2-ex.png",
    "ub-ex.webp": r"C:\Users\Mikew0911\Desktop\2026 → 2027\gget2\p2.bahamut.com.tw\PRJ\2026\gget2\draw-result\ub-ex.png",
}
CDN_DIR = r"C:\Users\Mikew0911\Desktop\ggen_db_images\images\newyear2027"
STATIC_DIR = r"C:\Users\Mikew0911\Desktop\ggen_db_app\static\images\newyear2027"
INDEX = r"C:\Users\Mikew0911\Desktop\ggen_db_images\image_index.json"
PAD = 6

os.makedirs(CDN_DIR, exist_ok=True)
os.makedirs(STATIC_DIR, exist_ok=True)

for name, src in SRC.items():
    im = Image.open(src).convert("RGBA")
    bbox = im.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox()
    if not bbox:
        raise SystemExit("empty alpha: " + src)
    l, t, r, b = bbox
    l = max(0, l - PAD)
    t = max(0, t - PAD)
    r = min(im.width, r + PAD)
    b = min(im.height, b + PAD)
    cropped = im.crop((l, t, r, b))
    dest = os.path.join(CDN_DIR, name)
    cropped.save(dest, "WEBP", quality=90, method=6)
    shutil.copy2(dest, os.path.join(STATIC_DIR, name))
    print(name, cropped.size, os.path.getsize(dest))

with open(INDEX, encoding="utf-8") as f:
    text = f.read()
needle = '    "f19033cb406f.webp"\n  ],\n  "images/ogk"'
insert = (
    '    "f19033cb406f.webp",\n'
    '    "g-ex.webp",\n'
    '    "spec-2-ex.webp",\n'
    '    "ub-ex.webp"\n'
    '  ],\n  "images/ogk"'
)
if '"g-ex.webp"' not in text:
    if needle not in text:
        raise SystemExit("image_index needle missing")
    text = text.replace(needle, insert, 1)
    with open(INDEX, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print("image_index updated")
else:
    print("image_index already lists g-ex.webp")

# sanity
data = json.loads(open(INDEX, encoding="utf-8").read())
print("index", [n for n in data["images/newyear2027"] if n.endswith("-ex.webp")])
