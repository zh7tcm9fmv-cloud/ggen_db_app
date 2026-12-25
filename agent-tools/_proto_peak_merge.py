from pathlib import Path

from PIL import Image

import domination_mode

PLAIN = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-b7c41686-cc49-4d4d-9c8d-ad8468e82bd2.jpg"
)
SAMPLES = {
    "framed_full": Path(r"C:\Users\Mikew0911\Desktop\ggen_db_images\images\Stages\Domination\domination_sortie_ref_full.webp"),
    "framed_crop": Path(r"C:\Users\Mikew0911\Desktop\ggen_db_images\images\Stages\Domination\domination_sortie_ref.webp"),
    "used_full": Path(r"C:\Users\Mikew0911\Desktop\ggen_db_images\images\Stages\Domination\domination_used_formation_ref_full.webp"),
    "used_crop": Path(r"C:\Users\Mikew0911\Desktop\ggen_db_images\images\Stages\Domination\domination_used_formation_ref.webp"),
}


def peaks_with_merge(im, merge):
    w, h = im.size
    px = im.load()
    y0, y1 = int(h * 0.16), int(h * 0.46)
    scores = [0.0] * w
    for x in range(2, w - 2):
        s = 0.0
        for y in range(y0, y1):
            s += abs(domination_mode._lum_rgb(px[x + 1, y]) - domination_mode._lum_rgb(px[x - 1, y]))
        scores[x] = s
    thresh = (y1 - y0) * 36
    peaks = []
    for x in range(2, w - 3):
        if scores[x] < thresh:
            continue
        if scores[x] >= scores[x - 1] and scores[x] >= scores[x + 1]:
            if not peaks or x - peaks[-1] > merge:
                peaks.append(x)
            elif scores[x] > scores[peaks[-1]]:
                peaks[-1] = x
    return peaks


def columns_from_peaks(im, peaks, tol):
    w, h = im.size
    wide = (w / float(h or 1)) > 1.55
    gap_lo = w * 0.072 if wide else w * 0.16
    gap_hi = w * 0.092 if wide else w * 0.22
    best = None
    for i, start in enumerate(peaks):
        if wide and start < w * 0.42:
            continue
        run = [start]
        gap = 0.0
        for nxt in peaks[i + 1 :]:
            if len(run) == 1:
                if nxt - start < gap_lo or nxt - start > gap_hi:
                    continue
                run.append(nxt)
                gap = float(nxt - start)
                continue
            expect = run[-1] + gap
            if abs(nxt - expect) <= gap * tol:
                run.append(nxt)
            elif nxt > expect + gap * tol:
                break
            if len(run) == 5:
                break
        if len(run) < 5:
            continue
        gap = (run[4] - run[0]) / 4.0
        if not all(domination_mode._card_portrait(im, x, gap) for x in run):
            continue
        extra = any(
            abs(p - (run[4] + gap)) <= gap * 0.08 and domination_mode._card_portrait(im, p, gap)
            or abs(p - (run[0] - gap)) <= gap * 0.08 and domination_mode._card_portrait(im, p, gap)
            for p in peaks
        )
        if extra:
            continue
        if best is None or run[0] < best[0]:
            best = run
    return best


plain = Image.open(PLAIN).convert("RGB")
yellow = plain.crop((528, 62, 947, 389))
current = plain.crop((527, 62, 947, 387))

for merge, tol in ((8, 0.08), (4, 0.08), (5, 0.08), (8, 0.11), (4, 0.10)):
    print(f"\n=== merge {merge} tol {tol}")
    for name, im in (("yellow", yellow), ("current", current), ("plain", plain)):
        peaks = peaks_with_merge(im, merge)
        cols = columns_from_peaks(im, peaks, tol)
        print(name, im.size, "cols", cols)
    for name, path in SAMPLES.items():
        im = Image.open(path).convert("RGB")
        # stored crops are already small; full shots are wide
        peaks = peaks_with_merge(im, merge)
        cols = columns_from_peaks(im, peaks, tol)
        print(name, im.size, "cols", cols)
