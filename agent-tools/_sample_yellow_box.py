from PIL import Image

im = Image.open(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-a37625f0-907a-402a-95b4-5bff8fdd7445.jpg"
).convert("RGB")
px = im.load()
w, h = im.size
print("size", w, h)

# sample likely yellow box edges from the screenshot
samples = [
    (528, 62), (528, 200), (528, 380),
    (946, 62), (946, 200), (946, 380),
    (700, 62), (700, 388),
    (540, 70), (930, 70),
]
for x, y in samples:
    print(x, y, px[x, y])

# find brightest yellow-ish pixels
hits = []
for y in range(h):
    for x in range(500, w):
        r, g, b = px[x, y]
        if r > 180 and g > 160 and b < 140 and r + g > 380:
            hits.append((x, y, r, g, b))
print("yellowish count", len(hits))
if hits:
    xs = [p[0] for p in hits]
    ys = [p[1] for p in hits]
    print("bbox", min(xs), min(ys), max(xs), max(ys))
    print("sample", hits[0], hits[len(hits)//2], hits[-1])

# amber counts on crop region
def amber(p):
    r, g, b = p
    return r > 130 and g > 80 and b < 120 and r >= g - 10 and r > b + 35

crop = im.crop((528, 62, 528+419, 62+327))
cpx = crop.load()
cw, ch = crop.size
col = [0]*cw
for y in range(ch):
    for x in range(cw):
        if amber(cpx[x, y]):
            col[x] += 1
need = max(36, int(round(ch * 0.42)))
print("amber col need", need, "max col", max(col), "cols over need", sum(1 for n in col if n >= need))
print("left edge amber", col[0], col[1], col[2], "right", col[-3], col[-2], col[-1])
row_need = max(24, int(round(cw * 0.45)))
print("row need", row_need)
for y in (0, 1, 2, ch-3, ch-2, ch-1):
    n = sum(1 for x in range(cw) if amber(cpx[x, y]))
    print("row", y, n)
