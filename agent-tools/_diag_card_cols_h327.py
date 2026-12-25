from pathlib import Path

from PIL import Image

import domination_mode

PLAIN = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-b7c41686-cc49-4d4d-9c8d-ad8468e82bd2.jpg"
)
plain = Image.open(PLAIN).convert("RGB")

for label, box in (
    ("cur", (527, 62, 947, 387)),
    ("left326", (528, 62, 947, 388)),
    ("yellow", (528, 62, 947, 389)),
    ("cur327", (527, 62, 947, 389)),
):
    im = plain.crop(box)
    w, h = im.size
    wide = (w / float(h)) > 1.55
    peaks = domination_mode._edge_peaks(im)
    print("\n==", label, im.size, "wide", wide, "band", int(h * 0.16), int(h * 0.46))
    print("peaks", peaks)
    gap_lo = w * 0.072 if wide else w * 0.16
    gap_hi = w * 0.092 if wide else w * 0.22
    print("gap range", round(gap_lo, 2), round(gap_hi, 2))
    found = False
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
            if abs(nxt - expect) <= gap * 0.08:
                run.append(nxt)
            elif nxt > expect + gap * 0.08:
                break
            if len(run) == 5:
                break
        if len(run) < 5:
            continue
        gap = (run[4] - run[0]) / 4.0
        portraits = [domination_mode._card_portrait(im, x, gap) for x in run]
        extra = []
        for p in peaks:
            if abs(p - (run[4] + gap)) <= gap * 0.08 and domination_mode._card_portrait(im, p, gap):
                extra.append(("right", p))
            if abs(p - (run[0] - gap)) <= gap * 0.08 and domination_mode._card_portrait(im, p, gap):
                extra.append(("left", p))
        print(" run", run, "gap", round(gap, 2), "portraits", portraits, "extra", extra)
        found = True
    print(" any run", found, "cols", domination_mode._sortie_card_columns(im), "card", domination_mode._panel_looks_card_sortie(im))
