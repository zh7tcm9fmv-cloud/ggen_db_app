from PIL import Image

def lum(p):
    r, g, b = p[:3]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b

def scan(path):
    im = Image.open(path).convert("RGB")
    w, h = im.size
    px = im.load()
    print("FILE", path.split("\\")[-1], w, h)
    print("edges x=840..980 band y=80..210")
    peaks = []
    for x in range(840, min(w - 2, 1000)):
        s = 0
        for y in range(80, 210):
            s += abs(lum(px[x + 1, y]) - lum(px[x - 1, y]))
        peaks.append((s, x))
    peaks.sort(reverse=True)
    print(peaks[:8])
    print("rows 40..70 and 330..420 bright counts x=540..980")
    for y in list(range(42, 78)) + list(range(330, 430, 2)):
        bright = 0
        blue = 0
        for x in range(540, min(w, 990)):
            r, g, b = px[x, y]
            if lum(px[x, y]) > 140:
                bright += 1
            if b > 160 and b > r + 40 and b > g + 20:
                blue += 1
        if bright > 12 or blue > 20:
            print(y, "bright", bright, "blue", blue)

scan(r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-b7c41686-cc49-4d4d-9c8d-ad8468e82bd2.jpg")
scan(r"C:\Users\Mikew0911\Desktop\ggen_db_images\images\Stages\Domination\domination_sortie_ref_full.webp")
