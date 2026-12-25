from PIL import Image

def lum(p):
    r, g, b = p[:3]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b

def peaks_for(path, y0f, y1f):
    im = Image.open(path).convert("RGB")
    w, h = im.size
    px = im.load()
    y0, y1 = int(h * y0f), int(h * y1f)
    scores = [0.0] * w
    for x in range(2, w - 2):
        s = 0.0
        for y in range(y0, y1):
            s += abs(lum(px[x + 1, y]) - lum(px[x - 1, y]))
        scores[x] = s
    peaks = []
    thresh = (y1 - y0) * 28
    for x in range(int(w * 0.40), w - 4):
        if scores[x] < thresh:
            continue
        if scores[x] >= scores[x - 1] and scores[x] >= scores[x + 1]:
            if not peaks or x - peaks[-1] > 8:
                peaks.append(x)
            elif scores[x] > scores[peaks[-1]]:
                peaks[-1] = x
    print(path.split("\\")[-1], w, h, "thresh", int(thresh))
    print([(p, int(scores[p])) for p in peaks])

peaks_for(r"C:\Users\Mikew0911\Desktop\ggen_db_images\images\Stages\Domination\domination_used_formation_ref_full.webp", 0.16, 0.46)
peaks_for(r"C:\Users\Mikew0911\Desktop\ggen_db_images\images\Stages\Domination\domination_sortie_ref_full.webp", 0.16, 0.46)
