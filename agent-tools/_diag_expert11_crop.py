import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import domination_mode as dm
from PIL import Image

SHOT = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-a37625f0-907a-402a-95b4-5bff8fdd7445.jpg"
)
OUT = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check")
OUT.mkdir(parents=True, exist_ok=True)

im = Image.open(SHOT).convert("RGB")
crop = dm._standard_sortie_crop(im)
crop.save(OUT / "expert11_standard_crop.png")
print("crop", crop.size)
print("yellow", dm._yellow_frame(crop))
print("peaks", dm._edge_peaks(crop))
print("cols", dm._sortie_card_columns(crop))
print("recover", dm._recover_sortie_card_columns(crop))
print("amber cols", dm._card_columns(crop))
print("framed", dm._panel_looks_framed_sortie(crop))
print("card", dm._panel_looks_card_sortie(crop))
print("complete", dm._panel_looks_complete_sortie(crop))
print("used", dm._panel_looks_used_formation(crop))

# Why framed fails
rgb = crop
w, h = rgb.size
frame = dm._yellow_frame(rgb)
print("frame detail", frame, "w", w, "h", h)
if frame:
    left, top, right, bot = frame
    print("edge gaps", left, top, w - 1 - right, h - 1 - bot)
    print("dark inner", dm._panel_dark_fraction(rgb, top + 4, max(top + 5, bot - 4)))

# Why card fails
cols = dm._sortie_card_columns(crop)
print("card cols", cols)
if cols:
    gap = (cols[4] - cols[0]) / 4.0
    print("gap", gap, "left", cols[0], "right_need", cols[4] + gap * 0.86, "w", w)
    print("right slack", w - (cols[4] + gap * 0.92), "max", max(18.0, gap * 0.28))
    px = crop.load()
    bright = total = 0
    x0, x1 = int(w * 0.04), int(w * 0.30)
    y0, y1 = int(h * 0.62), int(h * 0.92)
    for y in range(y0, y1, 2):
        for x in range(x0, x1, 2):
            if dm._lum_rgb(px[x, y]) > 70:
                bright += 1
            total += 1
    print("supporter bright", bright / float(total or 1))

# amber supporter scan used by complete fallback
px = crop.load()
sx0 = w
sy1 = -1
amber_n = 0
for y in range(int(h * 0.58), h - 1, 2):
    for x in range(0, int(w * 0.62), 2):
        if dm._amber(px[x, y]):
            amber_n += 1
            if x < sx0:
                sx0 = x
            if y > sy1:
                sy1 = y
print("amber supporter", amber_n, "sx0", sx0, "sy1", sy1, "h-2", h - 2)

# Compare expert9 crop
e9 = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-8e672cb3-a5f2-4720-8e88-81c37c923a9d.jpg"
)
c9 = dm._standard_sortie_crop(Image.open(e9).convert("RGB"))
c9.save(OUT / "expert9_standard_crop.png")
print("e9 complete", dm._panel_looks_complete_sortie(c9), "card", dm._panel_looks_card_sortie(c9), "framed", dm._panel_looks_framed_sortie(c9), "amber cols", dm._card_columns(c9))
