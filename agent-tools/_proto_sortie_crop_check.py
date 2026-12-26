"""Prototype a Sortie-crop check that does not need yellow or amber card borders."""
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import domination_mode as dm


def portrait_band(im, x0, x1, y0, y1):
    px = im.load()
    bright = 0
    sat = 0
    total = 0
    edge = 0
    for y in range(y0, y1, 2):
        for x in range(x0, x1, 2):
            r, g, b = px[x, y][:3]
            lum = dm._lum_rgb((r, g, b))
            if lum > 60:
                bright += 1
            sat += max(r, g, b) - min(r, g, b)
            if x + 2 < x1:
                edge += abs(lum - dm._lum_rgb(px[x + 2, y][:3]))
            total += 1
    if not total:
        return False, 0, 0, 0
    return (
        (bright / total) > 0.35 and (sat / total) > 18 and (edge / total) > 4,
        bright / total,
        sat / total,
        edge / total,
    )


def looks_sortie_crop(im):
    rgb = im.convert("RGB")
    w, h = rgb.size
    ratio = w / float(h or 1)
    if w < 160 or h < 180 or ratio < 0.7 or ratio > 1.45:
        return False, "ratio"
    ok_cols = 0
    details = []
    for i in range(5):
        x0 = int(w * (0.03 + i * 0.19))
        x1 = int(w * (0.03 + i * 0.19 + 0.16))
        ok, b, s, e = portrait_band(rgb, x0, min(w - 1, x1), int(h * 0.16), int(h * 0.46))
        details.append((round(b, 2), round(s, 1), round(e, 1), ok))
        if ok:
            ok_cols += 1
    supp_ok, sb, ss, se = portrait_band(rgb, int(w * 0.04), int(w * 0.28), int(h * 0.62), int(h * 0.90))
    return ok_cols >= 5 and supp_ok, {"cols": details, "supp": (round(sb, 2), round(ss, 1), round(se, 1), supp_ok)}


paths = [
    Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check\image-a37625f0-907a-402a-95b4-5bff8fdd7445_noyellow_crop.webp"),
    Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check\expert9_no_yellow_client_crop.webp"),
    Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check\expert11_yellow_guide_client_crop.webp"),
    Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check\used_no_yellow_client_crop.webp"),
    Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check\all_crops\image-37ded8f9-38c8-455a-aac4-82957bdee38f.webp"),
    Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check\all_crops\image-f9711d2f-8b48-47cc-9747-6249ac1edbfc.webp"),
    Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check\all_crops\image-a75af14b-fb19-4d7a-be1e-4af79299dd9b.webp"),
]
for path in paths:
    im = Image.open(path)
    ok, info = looks_sortie_crop(im)
    print(("YES" if ok else "NO"), path.name, im.size, info)

for color, name in [((40, 80, 140), "flat_blue"), ((180, 90, 40), "flat_warm"), ((20, 24, 36), "flat_dark")]:
    im = Image.new("RGB", (419, 327), color)
    ok, info = looks_sortie_crop(im)
    print(("YES" if ok else "NO"), name, info)
