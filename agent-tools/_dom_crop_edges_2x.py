#!/usr/bin/env python3
from PIL import Image

SRC = r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\dom_sample_2x.jpg"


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


def main():
    im = Image.open(SRC).convert("RGB")
    # canvasOf scales width > 1280 down to 1280
    scale = 1280 / im.size[0]
    im = im.resize((1280, int(round(im.size[1] * scale))), Image.Resampling.LANCZOS)
    w, h = im.size
    pix = im.load()
    vedges = [0.0] * w
    for x in range(1, w - 1):
        s = 0.0
        for y in range(int(h * 0.08), int(h * 0.92)):
            s += abs(lum(pix[x + 1, y]) - lum(pix[x - 1, y]))
        vedges[x] = s
    left = best_in(vedges, int(w * 0.46), int(w * 0.74))
    right = best_in(vedges, min(w - 3, left + int(w * 0.18)), w - 3)
    hedges = [0.0] * h
    for y in range(1, h - 1):
        s = 0.0
        for x in range(left + 4, max(left + 5, right - 4)):
            s += abs(lum(pix[x, y + 1]) - lum(pix[x, y - 1]))
        hedges[y] = s
    top = first_strong(hedges, int(h * 0.01), int(h * 0.28), 0.5)
    header = max(16, int(round((right - left) * 0.16)))
    header_from = max(1, top - header)
    higher = best_in(hedges, header_from, max(header_from, top - 4))
    peaks = sorted(range(1, int(h * 0.32)), key=lambda y: hedges[y], reverse=True)[:12]
    print({
        "size": (w, h),
        "left": left,
        "right": right,
        "top": top,
        "top_score": round(hedges[top]),
        "header": header,
        "higher": higher,
        "higher_score": round(hedges[higher]),
        "peaks": [(y, round(hedges[y])) for y in peaks],
    })


if __name__ == "__main__":
    main()
