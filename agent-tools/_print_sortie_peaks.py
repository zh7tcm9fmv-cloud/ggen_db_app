from PIL import Image

def lum(p):
    r, g, b = p[:3]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b

im = Image.open(r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-b7c41686-cc49-4d4d-9c8d-ad8468e82bd2.jpg").convert("RGB")
w, h = im.size
px = im.load()
y0, y1 = int(h * 0.16), int(h * 0.46)
scores = [0.0] * w
for x in range(2, w - 2):
    s = 0.0
    for y in range(y0, y1):
        s += abs(lum(px[x + 1, y]) - lum(px[x - 1, y]))
    scores[x] = s
peaks = []
for x in range(int(w * 0.42), w - 4):
    if scores[x] < 4500:
        continue
    if scores[x] >= scores[x - 1] and scores[x] >= scores[x + 1]:
        if not peaks or x - peaks[-1] > 8:
            peaks.append(x)
        elif scores[x] > scores[peaks[-1]]:
            peaks[-1] = x
print(peaks)
print([(p, int(scores[p])) for p in peaks])
