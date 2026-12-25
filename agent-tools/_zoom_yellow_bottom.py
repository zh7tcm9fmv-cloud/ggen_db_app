from pathlib import Path
from PIL import Image

OUT = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check")
for name in ("owner_yellow_exact_crop.jpg", "owner_current_exact_crop.jpg", "owner_head_crop.jpg"):
    im = Image.open(OUT / name).convert("RGB")
    z = im.crop((0, im.height - 36, im.width, im.height)).resize((im.width * 2, 72), Image.NEAREST)
    z.save(OUT / f"bottomzoom_{name}", quality=95)
    r = im.crop((im.width - 28, 0, im.width, im.height)).resize((84, im.height * 2), Image.NEAREST)
    r.save(OUT / f"rightzoom_{name}", quality=95)
    print(name, im.size)
