from pathlib import Path

from PIL import Image, ImageDraw

PLAIN = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-b7c41686-cc49-4d4d-9c8d-ad8468e82bd2.jpg"
)
YELLOW = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-de53f1c4-8e48-4152-8447-0c530c7ff5ab.jpg"
)
CROP = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check\unframed_accepted.webp")
OUT = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check")

yellow = Image.open(YELLOW).convert("RGB")
draw = ImageDraw.Draw(yellow)
draw.rectangle((528, 62, 946, 388), outline=(0, 255, 80), width=2)
yellow.crop((500, 40, 980, 420)).save(OUT / "owner_yellow_exact_overlay_now.jpg", quality=95)

crop = Image.open(CROP).convert("RGB")
print("crop", crop.size)
crop.crop((0, 0, 160, 36)).resize((480, 108), Image.NEAREST).save(OUT / "unframed_accepted_strategy.jpg", quality=95)
crop.crop((0, crop.height - 28, crop.width, crop.height)).resize((crop.width * 2, 56), Image.NEAREST).save(
    OUT / "unframed_accepted_bottom.jpg", quality=95
)
crop.crop((crop.width - 24, 40, crop.width, 220)).resize((72, 540), Image.NEAREST).save(
    OUT / "unframed_accepted_right.jpg", quality=95
)

plain = Image.open(PLAIN).convert("RGB")
exact = plain.crop((528, 62, 947, 389))
print("pixel match", list(exact.getdata()) == list(crop.resize(exact.size).getdata()) or exact.size == crop.size)
# webp is lossy; compare size and a downscaled diff
diff = 0
px_a = exact.load()
px_b = crop.load()
for y in range(exact.height):
    for x in range(exact.width):
        a = px_a[x, y]
        b = px_b[x, y]
        diff += abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2])
print("mean abs diff", diff / float(exact.width * exact.height * 3))
