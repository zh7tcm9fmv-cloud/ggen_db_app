from PIL import Image

im = Image.open(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-b7c41686-cc49-4d4d-9c8d-ad8468e82bd2.jpg"
).convert("RGB")
w, h = im.size
px = im.load()

def lum(p):
    r, g, b = p[:3]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b

# vertical edge energy in the unit-card band
print("vertical edges y=80..210, x=500..1020")
scores = []
for x in range(500, w - 2):
    s = 0
    for y in range(80, 210):
        s += abs(lum(px[x + 1, y]) - lum(px[x - 1, y]))
    scores.append((s, x))
scores.sort(reverse=True)
print(scores[:25])

print("\nrow energy x=540..1000")
for y in range(30, 460, 4):
    s = 0
    for x in range(540, 1000):
        s += abs(lum(px[x, y + 1]) - lum(px[x, max(0, y - 1)]))
    if s > 8000:
        print(y, int(s))

print("\nright edge candidates")
for x in range(960, w):
    s = 0
    for y in range(70, 360):
        s += abs(lum(px[min(w - 1, x + 1), y]) - lum(px[max(0, x - 1), y]))
    print(x, int(s), px[x, 120])
