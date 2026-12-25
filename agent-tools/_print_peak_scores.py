from pathlib import Path

from PIL import Image

import domination_mode

PLAIN = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-b7c41686-cc49-4d4d-9c8d-ad8468e82bd2.jpg"
)
plain = Image.open(PLAIN).convert("RGB")


def scores_for(im):
    w, h = im.size
    px = im.load()
    y0, y1 = int(h * 0.16), int(h * 0.46)
    scores = [0.0] * w
    for x in range(2, w - 2):
        s = 0.0
        for y in range(y0, y1):
            r1, g1, b1 = px[x + 1, y]
            r0, g0, b0 = px[x - 1, y]
            lum1 = 0.2126 * r1 + 0.7152 * g1 + 0.0722 * b1
            lum0 = 0.2126 * r0 + 0.7152 * g0 + 0.0722 * b0
            s += abs(lum1 - lum0)
        scores[x] = s
    return y0, y1, scores


for label, box in (("h326", (528, 62, 947, 388)), ("h327", (528, 62, 947, 389))):
    im = plain.crop(box)
    y0, y1, scores = scores_for(im)
    print("\n", label, im.size, "band", y0, y1, "thresh", (y1 - y0) * 36)
    for x in range(198, 216):
        print(f"  x={x} score={scores[x]:.1f}")
    # also card starts
    for x in (64, 66, 68, 137, 139, 141, 279, 281, 283, 347, 349, 351):
        print(f"  x={x} score={scores[x]:.1f}")
