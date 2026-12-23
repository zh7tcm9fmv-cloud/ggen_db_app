#!/usr/bin/env python3
"""Prototype: find the right-hand Domination stage panel."""
from PIL import Image

SRC = r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-0b77b043-b6c6-40c0-bb83-c8be1274e0cc.jpg"
OUT = r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\dom_stage_panel_auto.jpg"


def lum(px):
    r, g, b = px
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def main():
    im = Image.open(SRC).convert("RGB")
    w, h = im.size
    pix = im.load()
    # Vertical edge strength per column.
    edge = []
    for x in range(1, w - 1):
        s = 0
        for y in range(int(h * 0.08), int(h * 0.92)):
            s += abs(lum(pix[x + 1, y]) - lum(pix[x - 1, y]))
        edge.append(s)
    # Right-half peaks.
    start = int(w * 0.45)
    ranked = sorted(range(start, w - 2), key=lambda x: edge[x - 1], reverse=True)[:12]
    print("size", w, h)
    print("edge peaks", [(x, edge[x - 1]) for x in ranked])

    # Horizontal edge strength
    hedge = []
    for y in range(1, h - 1):
        s = 0
        for x in range(int(w * 0.58), int(w * 0.96)):
            s += abs(lum(pix[x, y + 1]) - lum(pix[x, y - 1]))
        hedge.append(s)
    hrank = sorted(range(1, h - 1), key=lambda y: hedge[y - 1], reverse=True)[:10]
    print("h peaks", [(y, hedge[y - 1]) for y in hrank])


if __name__ == "__main__":
    main()
