from pathlib import Path
from PIL import Image

OUT = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check")


def lum(p):
    r, g, b = p[:3]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def edge_peaks(im):
    w, h = im.size
    px = im.load()
    y0 = int(h * 0.16)
    y1 = int(h * 0.46)
    scores = [0.0] * w
    for x in range(2, w - 2):
        s = 0.0
        for y in range(y0, y1):
            s += abs(lum(px[x + 1, y]) - lum(px[x - 1, y]))
        scores[x] = s
    # local peaks
    peaks = []
    for x in range(int(w * 0.42), w - 4):
        if scores[x] < 4500:
            continue
        if scores[x] >= scores[x - 1] and scores[x] >= scores[x + 1] and scores[x] >= scores[x - 2]:
            if not peaks or x - peaks[-1] > 10:
                peaks.append(x)
            elif scores[x] > scores[peaks[-1]]:
                peaks[-1] = x
    return peaks, scores


def five_columns(peaks, w):
    best = None
    for i in range(len(peaks)):
        for j in range(i + 1, len(peaks)):
            gap = peaks[j] - peaks[i]
            if gap < w * 0.055 or gap > w * 0.12:
                continue
            run = [peaks[i], peaks[j]]
            expect = peaks[j] + gap
            for x in peaks[j + 1:]:
                if abs(x - expect) <= gap * 0.18:
                    run.append(x)
                    expect = x + gap
                elif x > expect + gap * 0.18:
                    break
            if len(run) >= 5 and (best is None or run[0] > best[0]):
                best = run[:5]
    return best


def crop_box(im):
    w, h = im.size
    px = im.load()
    peaks, _ = edge_peaks(im)
    cols = five_columns(peaks, w)
    if not cols:
        return None, peaks
    gap = (cols[-1] - cols[0]) / 4.0
    left = max(0, int(round(cols[0] - gap * 0.16)))
    right = min(w - 1, int(round(cols[-1] + gap * 0.98)))
    # top: first row above the cards with a bright strategy label, else card band
    top = int(h * 0.12)
    for y in range(int(h * 0.08), int(h * 0.22)):
        bright = sum(1 for x in range(left, right) if lum(px[x, y]) > 130)
        if bright > (right - left) * 0.08:
            top = max(0, y - 8)
            break
    # bottom: above the blue OK button, keeping Recommended CP
    bot = int(h * 0.82)
    for y in range(int(h * 0.72), h - 2):
        blue = 0
        for x in range(int(left + (right - left) * 0.62), right):
            r, g, b = px[x, y]
            if b > 160 and b > r + 40 and b > g + 20:
                blue += 1
        if blue > (right - left) * 0.18:
            bot = max(top + 180, y - 6)
            break
    return (left, top, right + 1, bot), cols


def main():
    samples = [
        ("unframed", r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-b7c41686-cc49-4d4d-9c8d-ad8468e82bd2.jpg"),
        ("framed", r"C:\Users\Mikew0911\Desktop\ggen_db_images\images\Stages\Domination\domination_sortie_ref_full.webp"),
        ("used", r"C:\Users\Mikew0911\Desktop\ggen_db_images\images\Stages\Domination\domination_used_formation_ref_full.webp"),
    ]
    for name, path in samples:
        im = Image.open(path).convert("RGB")
        box, cols = crop_box(im)
        print(name, "cols", cols, "box", box)
        if box:
            im.crop(box).save(OUT / (name + "_cardcrop.jpg"), quality=92)


if __name__ == "__main__":
    main()
