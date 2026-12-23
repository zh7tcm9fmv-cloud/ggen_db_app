# -*- coding: utf-8 -*-
from PIL import Image
SHOT = r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-be822252-f3e1-4771-98cc-eda81cd12c9e.jpg"
im = Image.open(SHOT).convert("RGB")
px = im.load()

def ink(x, y):
    r, g, b = px[x, y]
    # card fill is pale blue-gray; thumbs are more saturated or darker
    return (max(r, g, b) - min(r, g, b) > 28) or (r + g + b < 420)

def spans(y, x0, x1, minw=18):
    out = []
    run = None
    for x in range(x0, x1):
        if ink(x, y):
            if run is None:
                run = x
        elif run is not None:
            if x - run >= minw:
                out.append((run, x - 1))
            run = None
    if run is not None and x1 - run >= minw:
        out.append((run, x1 - 1))
    return out

for y in range(150, 245, 2):
    s = spans(y, 90, 430)
    if s:
        print(y, s)
print("RIGHT")
for y in range(150, 245, 2):
    s = spans(y, 530, 900)
    if s:
        print(y, s)
print("LOWER")
for y in range(300, 400, 2):
    s = spans(y, 90, 430)
    if s:
        print("L", y, s)
    s = spans(y, 530, 900)
    if s:
        print("R", y, s)
