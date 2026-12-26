import io
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import domination_mode as dm

OUT = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check")
for name in [
    "expert11_yellow_guide_client_crop.webp",
    "expert9_no_yellow_client_crop.webp",
    "used_yellow_guide_client_crop.webp",
    "used_no_yellow_client_crop.webp",
]:
    path = OUT / name
    im = Image.open(path).convert("RGB")
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=86)
    raw = buf.getvalue()
    out, err = dm._normalize_panel_bytes(raw)
    print(name, im.size, "jpeg", len(raw), "norm", "OK" if out else err)
    print(
        "  used", dm._panel_looks_used_formation(im),
        "complete", dm._panel_looks_complete_sortie(im),
        "framed", dm._panel_looks_framed_sortie(im),
        "card", dm._panel_looks_card_sortie(im),
        "bright", dm._panel_looks_bright_formation(im),
    )
