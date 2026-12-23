import os
from PIL import Image

src = os.path.join(os.path.dirname(__file__), "notice_1223")
out = os.path.join(src, "png")
os.makedirs(out, exist_ok=True)
for name in sorted(os.listdir(src)):
    if not name.endswith(".webp"):
        continue
    path = os.path.join(src, name)
    im = Image.open(path).convert("RGB")
    dest = os.path.join(out, name.replace(".webp", ".png"))
    im.save(dest)
    print(name, im.size, os.path.getsize(path))
