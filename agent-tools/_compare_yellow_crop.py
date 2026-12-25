from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageOps

PLAIN = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-b7c41686-cc49-4d4d-9c8d-ad8468e82bd2.jpg"
)
OUT = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check")
plain = Image.open(PLAIN).convert("RGB")

yellow = plain.crop((528, 62, 947, 389))  # inclusive 528..946, 62..388
current = plain.crop((527, 62, 947, 387))  # inclusive 527..946, 62..386
yellow.save(OUT / "owner_yellow_exact_crop.jpg", quality=95)
current.save(OUT / "owner_current_exact_crop.jpg", quality=95)

# pad current to yellow canvas for a visual diff
canvas_y = Image.new("RGB", yellow.size, (0, 0, 0))
canvas_c = Image.new("RGB", yellow.size, (0, 0, 0))
canvas_y.paste(yellow, (0, 0))
# current starts 1px left and ends 2px higher
canvas_c.paste(current, (0, 0))
diff = ImageChops.difference(canvas_y, canvas_c)
diff = ImageOps.autocontrast(diff)
diff.save(OUT / "owner_yellow_vs_current_diff.jpg", quality=95)
print("yellow", yellow.size, "current", current.size)

# side by side
side = Image.new("RGB", (yellow.width + current.width + 12, max(yellow.height, current.height) + 24), (12, 16, 24))
side.paste(yellow, (0, 20))
side.paste(current, (yellow.width + 12, 20))
draw = ImageDraw.Draw(side)
draw.text((4, 2), "yellow", fill=(255, 220, 0))
draw.text((yellow.width + 16, 2), "current", fill=(0, 255, 80))
side.save(OUT / "owner_yellow_vs_current_side.jpg", quality=95)
print("wrote comparisons")
