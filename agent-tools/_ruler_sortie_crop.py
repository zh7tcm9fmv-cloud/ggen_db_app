from pathlib import Path

from PIL import Image, ImageDraw

PLAIN = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-b7c41686-cc49-4d4d-9c8d-ad8468e82bd2.jpg"
)
YELLOW = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-de53f1c4-8e48-4152-8447-0c530c7ff5ab.jpg"
)
OUT = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check")
plain = Image.open(PLAIN).convert("RGB")
yellow = Image.open(YELLOW).convert("RGB")

def mark(im, path):
    canvas = im.copy()
    draw = ImageDraw.Draw(canvas)
    # yellow outer
    draw.rectangle((528, 62, 946, 388), outline=(255, 220, 0))
    # current crop
    draw.rectangle((527, 62, 946, 386), outline=(0, 255, 80))
    canvas.crop((500, 40, 980, 420)).resize((960, 760), Image.NEAREST).save(path, quality=95)

mark(plain, OUT / "owner_plain_ruler.jpg")
mark(yellow, OUT / "owner_yellow_ruler.jpg")

# bottom strip with row labels
strip = plain.crop((528, 368, 947, 400)).resize((419 * 3, 32 * 3), Image.NEAREST)
draw = ImageDraw.Draw(strip)
for y, color in ((379, (255, 80, 80)), (386, (0, 255, 80)), (387, (80, 180, 255)), (388, (255, 220, 0)), (389, (255, 0, 255))):
    yy = (y - 368) * 3
    draw.line((0, yy, strip.width, yy), fill=color)
strip.save(OUT / "owner_plain_bottom_rows.jpg", quality=95)
print("wrote rulers")
