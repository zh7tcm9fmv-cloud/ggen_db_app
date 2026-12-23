# -*- coding: utf-8 -*-
from PIL import Image
SHOT = r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-be822252-f3e1-4771-98cc-eda81cd12c9e.jpg"
im = Image.open(SHOT).convert("RGB")
px = im.load()
w, h = im.size
gold = []
gray = []
for y in range(h):
    for x in range(w):
        r, g, b = px[x, y]
        if r > 180 and 110 < g < 200 and b < 90 and r > g + 20:
            gold.append((x, y))
        elif 90 < r < 160 and abs(r - g) < 18 and abs(g - b) < 18 and r < 170:
            gray.append((x, y))
print("gold", len(gold), "gray", len(gray))

def clusters(pts, rad=8):
    used = [False] * len(pts)
    out = []
    for i, (x, y) in enumerate(pts):
        if used[i]:
            continue
        stack = [i]
        used[i] = True
        xs, ys = [x], [y]
        while stack:
            j = stack.pop()
            xj, yj = pts[j]
            for k, (xk, yk) in enumerate(pts):
                if used[k]:
                    continue
                if abs(xk - xj) <= rad and abs(yk - yj) <= rad:
                    used[k] = True
                    stack.append(k)
                    xs.append(xk)
                    ys.append(yk)
        if len(xs) >= 8:
            out.append((sum(xs)//len(xs), sum(ys)//len(ys), len(xs)))
    out.sort(key=lambda t: (t[1], t[0]))
    return out

print("gold clusters", clusters(gold))
print("gray clusters", clusters(gray, 10)[:20], "n", len(clusters(gray, 10)))
