import io
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import domination_mode as dm

paths = [
    Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check\image-a37625f0-907a-402a-95b4-5bff8fdd7445_noyellow_crop.webp"),
    Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check\expert9_no_yellow_client_crop.webp"),
    Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check\used_no_yellow_client_crop.webp"),
    Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check\all_crops\image-37ded8f9-38c8-455a-aac4-82957bdee38f.webp"),
    Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check\all_crops\image-a75af14b-fb19-4d7a-be1e-4af79299dd9b.webp"),
    Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check\all_crops\image-f9711d2f-8b48-47cc-9747-6249ac1edbfc.webp"),
    Path(r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-b7c41686-cc49-4d4d-9c8d-ad8468e82bd2.jpg"),
]
for path in paths:
    im = Image.open(path)
    raw = path.read_bytes()
    print(
        path.name,
        im.size,
        "bright", dm._panel_looks_bright_formation(im),
        "complete", dm._panel_looks_complete_sortie(im),
        "used", dm._panel_looks_used_formation(im),
        "card", dm._panel_looks_card_sortie(im),
        "norm", dm._normalize_panel_bytes(raw)[1] or "OK",
    )

im = Image.new("RGB", (420, 340), (40, 80, 140))
buf = io.BytesIO()
im.save(buf, format="JPEG")
print("flat panel", dm._panel_looks_bright_formation(im), dm._normalize_panel_bytes(buf.getvalue())[1])

im = Image.new("RGB", (420, 340), (180, 90, 40))
buf = io.BytesIO()
im.save(buf, format="JPEG")
print("flat warm", dm._panel_looks_bright_formation(im), dm._normalize_panel_bytes(buf.getvalue())[1])
