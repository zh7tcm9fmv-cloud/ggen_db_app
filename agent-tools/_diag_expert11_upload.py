"""Diagnose why this Expert 11 Sortie screenshot is rejected."""
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import domination_mode as dm
from PIL import Image

SHOT = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-a37625f0-907a-402a-95b4-5bff8fdd7445.jpg"
)
ASSETS = Path(r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets")


def diagnose(path: Path):
    raw = path.read_bytes()
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    w, h = im.size
    cols = dm._sortie_card_columns(im)
    recover = dm._recover_sortie_card_columns(im)
    peaks = dm._edge_peaks(im)
    frame = dm._yellow_frame(im)
    crop = dm._standard_sortie_crop(im)
    out, err = dm._normalize_panel_bytes(raw)
    print("===", path.name, im.size, "===")
    print("aspect", round(w / float(h), 4), "target", round(1024 / 471, 4))
    print("peaks", peaks)
    print("cols", cols)
    print("recover", recover)
    print("yellow_frame", frame)
    print("standard_crop", None if crop is None else crop.size)
    if crop is not None:
        print("framed", dm._panel_looks_framed_sortie(crop))
        print("card", dm._panel_looks_card_sortie(crop))
        print("complete", dm._panel_looks_complete_sortie(crop))
        print("used", dm._panel_looks_used_formation(crop))
        print("dark", round(dm._panel_dark_fraction(crop, 0, crop.size[1]), 3))
    print("normalize", "ok" if out else err, "bytes", 0 if not out else len(out))
    if cols:
        gap = (cols[4] - cols[0]) / 4.0
        print("gap", round(gap, 2), "portraits", [dm._card_portrait(im, x, gap) for x in cols])
    elif peaks:
        print("peak portraits sample")
        for x in peaks:
            print(" ", x, dm._card_portrait(im, x, 70))


def main():
    diagnose(SHOT)
    extras = sorted(ASSETS.glob("image-*.jpg"))
    print("asset jpgs", len(extras))
    for p in extras:
        try:
            im = Image.open(p)
        except Exception:
            continue
        if im.size[0] < 640 or im.size[1] < 280:
            continue
        aspect = im.size[0] / float(im.size[1])
        if abs(aspect - (1024 / 471)) > 0.08 and im.size != (1024, 471):
            continue
        if p == SHOT:
            continue
        diagnose(p)


if __name__ == "__main__":
    main()
