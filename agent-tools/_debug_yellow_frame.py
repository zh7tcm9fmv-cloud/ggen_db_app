import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import domination_mode as dm
from PIL import Image

im = Image.open(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-a37625f0-907a-402a-95b4-5bff8fdd7445.jpg"
).convert("RGB")
w, h = im.size
px = im.load()
col = [0] * w
for y in range(h):
    for x in range(w):
        if dm._amber(px[x, y]):
            col[x] += 1
need = max(36, int(round(h * 0.42)))
print("need", need)
strong = [(x, col[x]) for x in range(w) if col[x] >= need]
print("strong cols", strong[:20], "...", strong[-10:], "count", len(strong))
if strong:
    left = strong[0][0]
    right = strong[-1][0]
    print("left right", left, right, "span", right - left, "min span", int(round(w * 0.22)))
    row_need = max(24, int(round((right - left) * 0.45)))
    print("row_need", row_need)
    rows = []
    for y in range(h):
        n = sum(1 for x in range(left, right + 1) if dm._amber(px[x, y]))
        if n >= row_need:
            rows.append((y, n))
    print("strong rows", rows[:8], "...", rows[-8:], "count", len(rows))
    if rows:
        print("top bot", rows[0][0], rows[-1][0], "height", rows[-1][0] - rows[0][0], "min", int(round(h * 0.42)))

print("frame", dm._yellow_frame(im))

# crop frame internals
crop = im.crop((528, 62, 947, 389))
print("manual crop", crop.size, "frame", dm._yellow_frame(crop), "framed", dm._panel_looks_framed_sortie(crop), "complete", dm._panel_looks_complete_sortie(crop), "card", dm._panel_looks_card_sortie(crop))
