from pathlib import Path
from PIL import Image

OUT = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check")
for name in ("owner_yellow_exact_crop.jpg", "owner_current_exact_crop.jpg", "owner_head_crop.jpg"):
    im = Image.open(OUT / name).convert("RGB")
    z = im.crop((0, 0, 180, 40)).resize((540, 120), Image.NEAREST)
    z.save(OUT / f"zoom_{name}", quality=95)
    print(name, im.size)
