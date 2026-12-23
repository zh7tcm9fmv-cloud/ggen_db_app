# -*- coding: utf-8 -*-
from PIL import Image

SHOT = r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-dc274e54-fa4d-45ad-aa55-7ee00b3dc382.png"
im = Image.open(SHOT).convert("RGB")
w, h = im.size
px = im.load()

def col_var(x):
    vals = [sum(px[x, y]) for y in range(h)]
    mean = sum(vals) / len(vals)
    return sum((v - mean) ** 2 for v in vals) / len(vals)

print("cols with low variance (gaps)")
for x in range(w):
    v = col_var(x)
    if v < 80:
        print(x, round(v, 1))

print("--- row variance ---")
def row_var(y):
    vals = [sum(px[x, y]) for x in range(w)]
    mean = sum(vals) / len(vals)
    return sum((v - mean) ** 2 for v in vals) / len(vals)

for y in range(h):
    v = row_var(y)
    if v < 200:
        print(y, round(v, 1))
