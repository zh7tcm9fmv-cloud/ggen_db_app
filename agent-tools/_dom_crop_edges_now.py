#!/usr/bin/env python3
from PIL import Image

SRC = r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-0b77b043-b6c6-40c0-bb83-c8be1274e0cc.jpg"


def lum(px):
    r, g, b = px[:3]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def best_in(scores, frm, to):
    best = frm
    for x in range(frm, to + 1):
        if scores[x] > scores[best]:
            best = x
    return best


def first_strong(scores, frm, to, frac):
    best = best_in(scores, frm, to)
    need = scores[best] * frac
    for x in range(frm, to + 1):
        if scores[x] >= need:
            return x
    return best


def last_strong(scores, frm, to, frac):
    best = best_in(scores, frm, to)
    need = scores[best] * frac
    for x in range(to, frm - 1, -1):
        if scores[x] >= need:
            return x
    return best


def main():
    im = Image.open(SRC).convert("RGB")
    w, h = im.size
    pix = im.load()
    vedges = [0.0] * w
    y0, y1 = int(h * 0.08), int(h * 0.92)
    for x in range(1, w - 1):
        s = 0.0
        for y in range(y0, y1):
            s += abs(lum(pix[x + 1, y]) - lum(pix[x - 1, y]))
        vedges[x] = s
    left = best_in(vedges, int(w * 0.46), int(w * 0.74))
    right = best_in(vedges, min(w - 3, left + int(w * 0.18)), w - 3)
    hedges = [0.0] * h
    x0, x1 = left + 4, max(left + 5, right - 4)
    for y in range(1, h - 1):
        s = 0.0
        for x in range(x0, x1):
            s += abs(lum(pix[x, y + 1]) - lum(pix[x, y - 1]))
        hedges[y] = s
    top_max = best_in(hedges, int(h * 0.01), int(h * 0.28))
    top_first = first_strong(hedges, int(h * 0.01), int(h * 0.28), 0.5)
    bot_max = best_in(hedges, int(h * 0.62), h - 3)
    bot_last = last_strong(hedges, int(h * 0.62), h - 3, 0.5)
    print({
        "left": left, "right": right,
        "top_max": top_max, "top_first": top_first,
        "bot_max": bot_max, "bot_last": bot_last,
        "top_scores": [(y, round(hedges[y])) for y in range(1, int(h * 0.28))],
    })


if __name__ == "__main__":
    main()
