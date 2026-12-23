# -*- coding: utf-8 -*-
from PIL import Image
import numpy as np

im = Image.open(r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\design-annotation.png").convert("RGB")
arr = np.asarray(im)
print("size", im.size)
# bright bluish pixels
r, g, b = arr[:,:,0].astype(int), arr[:,:,1].astype(int), arr[:,:,2].astype(int)
mask = (b > 140) & (b > r + 20) & (g > 80)
ys, xs = np.where(mask)
print("bright px", len(xs), "y range", ys.min() if len(ys) else None, ys.max() if len(ys) else None)
# row bands
for y in range(arr.shape[0]):
    n = int(mask[y].sum())
    if n:
        print("y", y, "n", n, "x", int(xs[ys==y].min()), int(xs[ys==y].max()))
