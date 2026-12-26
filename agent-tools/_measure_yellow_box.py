from pathlib import Path

import numpy as np
from PIL import Image

SRC = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-de53f1c4-8e48-4152-8447-0c530c7ff5ab.jpg"
)
im = Image.open(SRC).convert("RGB")
arr = np.array(im)
print("size", im.size)
r = arr[:, :, 0].astype(int)
g = arr[:, :, 1].astype(int)
b = arr[:, :, 2].astype(int)
# bright yellow stroke
mask = (r > 200) & (g > 180) & (b < 80) & ((r + g) > 400)
print("yellow px", int(mask.sum()))
ys, xs = np.where(mask)
print("bbox", int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))
col = mask.sum(axis=0)
row = mask.sum(axis=1)
cols = np.where(col >= 20)[0]
rows = np.where(row >= 20)[0]
print("dense outer", int(cols.min()), int(rows.min()), int(cols.max()), int(rows.max()))
print("dense w/h", int(cols.max() - cols.min() + 1), int(rows.max() - rows.min() + 1))
print("top strong rows", [(int(y), int(row[y])) for y in rows[:8]])
print("bot strong rows", [(int(y), int(row[y])) for y in rows[-8:]])
print("left strong cols", [(int(x), int(col[x])) for x in cols[:8]])
print("right strong cols", [(int(x), int(col[x])) for x in cols[-8:]])
