from PIL import Image

def lum(p):
    r, g, b = p[:3]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b

im = Image.open(r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-b7c41686-cc49-4d4d-9c8d-ad8468e82bd2.jpg").convert("RGB")
px = im.load()
left, right = 527, 948
for y in range(20, 90):
    bright = sum(1 for x in range(left, right) if lum(px[x, y]) > 130)
    print(y, bright, round(bright / (right - left), 3))
