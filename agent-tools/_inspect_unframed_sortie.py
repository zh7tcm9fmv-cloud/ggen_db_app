from pathlib import Path
from PIL import Image, ImageDraw

src = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-b7c41686-cc49-4d4d-9c8d-ad8468e82bd2.jpg"
)
out = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check")
out.mkdir(parents=True, exist_ok=True)
im = Image.open(src).convert("RGB")
w, h = im.size
px = im.load()

def amber(p):
    r, g, b = p[:3]
    return r > 130 and g > 80 and b < 120 and r >= g - 10 and r > b + 35

# findPanel box from the page cropper
box = (537, 29, 537 + 336, 29 + 414)
im.crop(box).save(out / "unframed_findpanel.jpg", quality=92)

# column brightness / edge scan on the right half
print("size", w, h)
print("amber columns with count>40")
for x in range(500, w):
    n = sum(1 for y in range(h) if amber(px[x, y]))
    if n > 40:
        print(x, n)

print("sample rows")
for y in (40, 70, 90, 160, 230, 300, 340, 370, 400, 430, 450):
    print(y, px[560, y], px[700, y], px[900, y], px[520, y])
