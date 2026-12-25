from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

YELLOW = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-de53f1c4-8e48-4152-8447-0c530c7ff5ab.jpg"
)
PLAIN = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-b7c41686-cc49-4d4d-9c8d-ad8468e82bd2.jpg"
)
OUT = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check")
CROP = {"x": 527, "y": 62, "w": 420, "h": 325}

yellow = np.array(Image.open(YELLOW).convert("RGB"))
plain = np.array(Image.open(PLAIN).convert("RGB"))
print("shapes", yellow.shape, plain.shape)

r = yellow[:, :, 0].astype(int)
g = yellow[:, :, 1].astype(int)
b = yellow[:, :, 2].astype(int)
mask = (r > 180) & (g > 160) & (b < 90) & ((r + g) > 2 * b + 180)
print("yellow px", int(mask.sum()))
ys, xs = np.where(mask)
print("bbox", int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))

col_counts = mask.sum(axis=0)
row_counts = mask.sum(axis=1)
print("strong cols", [(int(x), int(col_counts[x])) for x in np.argsort(col_counts)[-12:][::-1]])
print("strong rows", [(int(y), int(row_counts[y])) for y in np.argsort(row_counts)[-12:][::-1]])

cols = np.where(col_counts >= 8)[0]
rows = np.where(row_counts >= 8)[0]
print("outer from dense", int(cols.min()), int(rows.min()), int(cols.max()), int(rows.max()))

h, w = mask.shape
lefts, rights, tops, bots = [], [], [], []
for y in range(h):
    xs_y = np.where(mask[y])[0]
    if len(xs_y) >= 4 and xs_y.min() > w // 2:
        lefts.append(int(xs_y.min()))
        rights.append(int(xs_y.max()))
for x in range(w):
    ys_x = np.where(mask[:, x])[0]
    if len(ys_x) >= 4 and x > w // 2:
        tops.append(int(ys_x.min()))
        bots.append(int(ys_x.max()))
print("left med/min/max", int(np.median(lefts)), min(lefts), max(lefts), "n", len(lefts))
print("right med/min/max", int(np.median(rights)), min(rights), max(rights))
print("top med/min/max", int(np.median(tops)), min(tops), max(tops), "n", len(tops))
print("bot med/min/max", int(np.median(bots)), min(bots), max(bots))

# Inner content edge of the yellow stroke: last yellow on the inside of each side.
inner_left = int(cols.min())
while inner_left < w - 1 and col_counts[inner_left] >= 8:
    inner_left += 1
inner_right = int(cols.max())
while inner_right > 0 and col_counts[inner_right] >= 8:
    inner_right -= 1
inner_top = int(rows.min())
while inner_top < h - 1 and row_counts[inner_top] >= 8:
    inner_top += 1
inner_bot = int(rows.max())
while inner_bot > 0 and row_counts[inner_bot] >= 8:
    inner_bot -= 1
print("inner content", inner_left, inner_top, inner_right, inner_bot)
print(
    "crop inclusive",
    CROP["x"],
    CROP["y"],
    CROP["x"] + CROP["w"] - 1,
    CROP["y"] + CROP["h"] - 1,
)

overlay = Image.fromarray(plain.copy())
draw = ImageDraw.Draw(overlay)
draw.rectangle(
    [int(cols.min()), int(rows.min()), int(cols.max()), int(rows.max())],
    outline=(255, 220, 0),
    width=2,
)
draw.rectangle(
    [CROP["x"], CROP["y"], CROP["x"] + CROP["w"] - 1, CROP["y"] + CROP["h"] - 1],
    outline=(0, 255, 80),
    width=2,
)
overlay.save(OUT / "owner_yellow_vs_crop_now.jpg", quality=92)

# edge zooms
plain_im = Image.fromarray(plain)
right = plain_im.crop((CROP["x"] + CROP["w"] - 40, CROP["y"], CROP["x"] + CROP["w"] + 20, CROP["y"] + CROP["h"]))
right.resize((right.width * 3, right.height * 3), Image.NEAREST).save(OUT / "owner_plain_crop_right_now.jpg", quality=92)
bot = plain_im.crop((CROP["x"], CROP["y"] + CROP["h"] - 28, CROP["x"] + CROP["w"], min(plain_im.height, CROP["y"] + CROP["h"] + 18)))
bot.resize((bot.width * 2, bot.height * 2), Image.NEAREST).save(OUT / "owner_plain_crop_bottom_now.jpg", quality=92)
top = plain_im.crop((CROP["x"], max(0, CROP["y"] - 16), CROP["x"] + CROP["w"], CROP["y"] + 24))
top.resize((top.width * 2, top.height * 2), Image.NEAREST).save(OUT / "owner_plain_crop_top_now.jpg", quality=92)
left = plain_im.crop((max(0, CROP["x"] - 20), CROP["y"], CROP["x"] + 36, CROP["y"] + CROP["h"]))
left.resize((left.width * 3, left.height * 3), Image.NEAREST).save(OUT / "owner_plain_crop_left_now.jpg", quality=92)
print("wrote overlays")
