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
    return peaks


def portrait(im, x, gap):
    w, h = im.size
    px = im.load()
    x0 = min(w - 2, x + 6)
    x1 = min(w - 1, x + int(gap * 0.72))
    if x1 <= x0 + 4:
        return False
    y0, y1 = int(h * 0.20), int(h * 0.42)
    bright = total = sat = 0
    for y in range(y0, y1, 2):
        for xx in range(x0, x1, 2):
            r, g, b = px[xx, y]
            if lum((r, g, b)) > 60:
                bright += 1
            sat += max(r, g, b) - min(r, g, b)
            total += 1
    return total > 0 and bright / total > 0.35 and sat / total > 18


def card_run(im):
    w, h = im.size
    peaks = peaks_of(im)
    wide = (w / float(h)) > 1.55
    gap_lo, gap_hi = (w * 0.072, w * 0.092) if wide else (w * 0.16, w * 0.22)
    best = None
    for i, start in enumerate(peaks):
        if wide and start < w * 0.42:
            continue
        run = [start]
        expect_gap = None
        for nxt in peaks[i + 1:]:
            if len(run) == 1:
                gap = nxt - start
                if gap < gap_lo or gap > gap_hi:
                    continue
                run.append(nxt)
                expect_gap = gap
                continue
            expect = run[-1] + expect_gap
            if abs(nxt - expect) <= expect_gap * 0.08:
                run.append(nxt)
            elif nxt > expect + expect_gap * 0.08:
                break
            if len(run) == 5:
                break
        if len(run) < 5:
            continue
        gap = (run[-1] - run[0]) / 4.0
        if not all(portrait(im, x, gap) for x in run):
            continue
        extra_right = any(abs(p - (run[-1] + gap)) <= gap * 0.08 and portrait(im, p, gap) for p in peaks)
        extra_left = any(abs(p - (run[0] - gap)) <= gap * 0.08 and portrait(im, p, gap) for p in peaks)
        if extra_right or extra_left:
            continue
        if best is None or run[0] < best[0]:
            best = run
    return best


def bright_frac(im, y, left, right):
    px = im.load()
    bright = sum(1 for x in range(left, right) if lum(px[x, y]) > 130)
    return bright / float(max(1, right - left))


def crop_box(im):
    w, h = im.size
    cols = card_run(im)
    if not cols:
        return None, cols
    gap = (cols[-1] - cols[0]) / 4.0
    left = max(0, int(round(cols[0] - gap * 0.18)))
    right = min(w, int(round(cols[-1] + gap * 1.02)))
    top = int(h * 0.12)
    seen_header = False
    dark_run = 0
    for y in range(int(h * 0.04), int(h * 0.28)):
        frac = bright_frac(im, y, left, right)
        if frac > 0.12:
            seen_header = True
        if seen_header and frac < 0.03:
            dark_run += 1
        elif seen_header and dark_run >= 8 and frac > 0.08:
            top = max(0, y - 8)
            break
        elif frac >= 0.03:
            dark_run = 0
    bot = int(h * 0.84)
    px = im.load()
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
    return (left, top, right, min(h, bot)), cols


def main():
    samples = [
        ("unframed", r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-b7c41686-cc49-4d4d-9c8d-ad8468e82bd2.jpg"),
        ("framed", r"C:\Users\Mikew0911\Desktop\ggen_db_images\images\Stages\Domination\domination_sortie_ref_full.webp"),
        ("used", r"C:\Users\Mikew0911\Desktop\ggen_db_images\images\Stages\Domination\domination_used_formation_ref_full.webp"),
        ("usedpanel", r"C:\Users\Mikew0911\Desktop\ggen_db_images\images\Stages\Domination\domination_used_formation_ref.webp"),
        ("panel", r"C:\Users\Mikew0911\Desktop\ggen_db_images\images\Stages\Domination\domination_sortie_ref.webp"),
    ]
    for name, path in samples:
        im = Image.open(path).convert("RGB")
        box, cols = crop_box(im)
        print(name, im.size, "cols", cols, "box", box, "run", card_run(im))
        if box and name in ("unframed", "framed"):
            im.crop(box).save(OUT / (name + "_cardcrop3.jpg"), quality=92)


if __name__ == "__main__":
    main()
