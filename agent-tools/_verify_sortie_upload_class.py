"""Class check: previous Sortie uploads plus this Expert 11 shot."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import domination_mode as dm
from PIL import Image

ASSETS = Path(r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets")
EXPERT11 = ASSETS / "image-a37625f0-907a-402a-95b4-5bff8fdd7445.jpg"
KNOWN_OK = [
    "image-8e672cb3-a5f2-4720-8e88-81c37c923a9d.jpg",
    "image-de53f1c4-8e48-4152-8447-0c530c7ff5ab.jpg",
    "image-a5c4168b-44b9-48d5-b004-c9a1ea53f98b.jpg",
    "image-b7c41686-cc49-4d4d-9c8d-ad8468e82bd2.jpg",
    "image-b45cc5ed-79f0-4b34-8a0e-9905aa182915.jpg",
]


def main():
    raw = EXPERT11.read_bytes()
    im = Image.open(EXPERT11).convert("RGB")
    print("expert11 frame", dm._yellow_frame(im))
    print("expert11 yellow crop", None if dm._yellow_sortie_crop(im) is None else dm._yellow_sortie_crop(im).size)
    out, err = dm._normalize_panel_bytes(raw)
    print("expert11 normalize", "ok" if out else err, 0 if not out else len(out))
    if out:
        crop = Image.open(__import__("io").BytesIO(out))
        print("expert11 saved", crop.size, crop.format)

    print("--- known previous sortie shots ---")
    fail = 0
    for name in KNOWN_OK:
        path = ASSETS / name
        data, e = dm._normalize_panel_bytes(path.read_bytes())
        print(name, "ok" if data else e)
        if not data:
            fail += 1

    print("--- other 1024-wide assets that look like sortie ---")
    for path in sorted(ASSETS.glob("image-*.jpg")):
        try:
            shot = Image.open(path).convert("RGB")
        except Exception:
            continue
        w, h = shot.size
        if w < 640 or h < 280:
            continue
        if abs((w / float(h)) - (1024 / 471)) > 0.03:
            continue
        cols = dm._sortie_card_columns(shot)
        if not cols:
            continue
        data, e = dm._normalize_panel_bytes(path.read_bytes())
        print(path.name, "cols", cols, "ok" if data else e)
        if not data:
            fail += 1
    print("fail", fail)
    if not out or fail:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
