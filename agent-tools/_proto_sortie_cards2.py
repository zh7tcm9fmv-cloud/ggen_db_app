from pathlib import Path
from PIL import Image

OUT = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check")


def lum(p):
    r, g, b = p[:3]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def peaks_of(im):
    w, h = im.size
    px = im.load()
    y0, y1 = int(h * 0.16), int(h * 0.46)
    scores = [0.0] * w
    for x in range(2, w - 2):
        s = 0.0
        for y in range(y0, y1):
            s += abs(lum(px[x + 1, y]) - lum(px[x - 1, y]))
        scores[x] = s
    thresh = (y1 - y0) * 36
    peaks = []
    for x in range(2, w - 3):
        if scores[x] < thresh:
            continue
        if scores[x] >= scores[x - 1] and scores[x] >= scores[x + 1]:
            if not peaks or x - peaks[-1] > 8:
                peaks.append(x)
            elif scores[x] > scores[peaks[-1]]:
                peaks[-1] = x
    return peaks, scores


def best_run(peaks, scores, w):
    best = None
    best_score = -1
    for i, start in enumerate(peaks):
        run = [start]
        expect_gap = None
        for nxt in peaks[i + 1:]:
            if len(run) == 1:
                gap = nxt - run[0]
                if gap < w * 0.068 or gap > w * 0.092:
                    continue
                run.append(nxt)
                expect_gap = gap
                continue
            expect = run[-1] + expect_gap
            if abs(nxt - expect) <= expect_gap * 0.16:
                run.append(nxt)
            elif nxt > expect + expect_gap * 0.16:
                break
            if len(run) == 5:
                break
        if len(run) < 5:
            continue
        score = sum(scores[x] for x in run)
        if score > best_score:
            best_score = score
            best = run
    return best


def crop_box(im):
    w, h = im.size
    px = im.load()
    peaks, scores = peaks_of(im)
    cols = best_run(peaks, scores, w)
    if not cols:
        return None, peaks, cols
    gap = (cols[-1] - cols[0]) / 4.0
    left = max(0, int(round(cols[0] - gap * 0.18)))
    right = min(w - 1, int(round(cols[-1] + gap * 1.02)))
    top = int(h * 0.10)
    for y in range(int(h * 0.06), int(h * 0.24)):
        bright = sum(1 for x in range(left, right) if lum(px[x, y]) > 130)
        if bright > (right - left) * 0.10:
            top = max(0, y - 10)
            break
    bot = min(h - 1, int(h * 0.84))
    for y in range(int(h * 0.70), h - 2):
        blue = 0
        x0 = int(left + (right - left) * 0.62)
        for x in range(x0, right):
            r, g, b = px[x, y]
            if b > 160 and b > r + 40 and b > g + 20:
                blue += 1
        if blue > (right - left) * 0.16:
            bot = max(top + 160, y - 8)
            break
    return (left, top, right + 1, min(h, bot + 1)), peaks, cols


def main():
    samples = [
        ("unframed", r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-b7c41686-cc49-4d4d-9c8d-ad8468e82bd2.jpg"),
        ("framed", r"C:\Users\Mikew0911\Desktop\ggen_db_images\images\Stages\Domination\domination_sortie_ref_full.webp"),
        ("used", r"C:\Users\Mikew0911\Desktop\ggen_db_images\images\Stages\Domination\domination_used_formation_ref_full.webp"),
        ("panel", r"C:\Users\Mikew0911\Desktop\ggen_db_images\images\Stages\Domination\domination_sortie_ref.webp"),
    ]
    for name, path in samples:
        im = Image.open(path).convert("RGB")
        box, peaks, cols = crop_box(im)
        print(name, im.size, "cols", cols, "box", box)
        if box:
            im.crop(box).save(OUT / (name + "_cardcrop2.jpg"), quality=92)


if __name__ == "__main__":
    main()
