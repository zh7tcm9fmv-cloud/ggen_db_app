import io
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import domination_mode as dm

ASSETS = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets"
)
CROP = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check")


def check(label, raw, expect_ok):
    out, err = dm._normalize_panel_bytes(raw)
    ok = out is not None
    print(("OK" if ok else err), label)
    if ok != expect_ok:
        raise SystemExit(f"mismatch {label}: expected {'OK' if expect_ok else 'reject'}")


check(
    "expert11 noyellow crop",
    (CROP / "image-a37625f0-907a-402a-95b4-5bff8fdd7445_noyellow_crop.webp").read_bytes(),
    True,
)
check(
    "expert11 noyellow full",
    (CROP / "image-a37625f0-907a-402a-95b4-5bff8fdd7445_noyellow.jpg").read_bytes(),
    True,
)
check("expert11 yellow full", (ASSETS / "image-a37625f0-907a-402a-95b4-5bff8fdd7445.jpg").read_bytes(), True)
check("expert9 full", (ASSETS / "image-8e672cb3-a5f2-4720-8e88-81c37c923a9d.jpg").read_bytes(), True)
check("sortie no yellow b7c41686", (ASSETS / "image-b7c41686-cc49-4d4d-9c8d-ad8468e82bd2.jpg").read_bytes(), True)
check("used3 full", (ASSETS / "image-77e985e3-b7c5-4af9-863a-831121351c91.jpg").read_bytes(), True)
check("used4 yellow full", (ASSETS / "image-0b77b043-b6c6-40c0-bb83-c8be1274e0cc.jpg").read_bytes(), True)
check("boss squad full", (ASSETS / "image-6eb59009-b0b0-4f3b-a353-6a983d31744d.jpg").read_bytes(), True)
check("boss supporters full", (ASSETS / "image-4ddaad3b-5fe7-4fe4-ab87-610213b38303.jpg").read_bytes(), True)
check("expert9 crop", (CROP / "expert9_no_yellow_client_crop.webp").read_bytes(), True)
check("used3 crop", (CROP / "used_no_yellow_client_crop.webp").read_bytes(), True)

im = Image.new("RGB", (800, 600), (40, 80, 140))
buf = io.BytesIO()
im.save(buf, format="JPEG")
check("random wide", buf.getvalue(), False)

im = Image.new("RGB", (420, 340), (40, 80, 140))
buf = io.BytesIO()
im.save(buf, format="JPEG")
check("flat blue panel", buf.getvalue(), False)

im = Image.new("RGB", (420, 340), (180, 90, 40))
buf = io.BytesIO()
im.save(buf, format="JPEG")
check("flat warm panel", buf.getvalue(), False)

print("class checks passed")
