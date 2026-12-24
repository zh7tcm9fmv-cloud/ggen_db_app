from pathlib import Path
from PIL import Image

src = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-a5c4168b-44b9-48d5-b004-c9a1ea53f98b.jpg"
)
out_dir = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_images\images\Stages\Domination")
im = Image.open(src).convert("RGB")
print("source", im.size)
full = out_dir / "domination_sortie_ref_full.webp"
crop = out_dir / "domination_sortie_ref.webp"
im.save(full, "WEBP", quality=90, method=6)
# Yellow formation frame on the owner screenshot, with the same 2px pad the cropper keeps.
panel = im.crop((526, 60, 949, 391))
panel.save(crop, "WEBP", quality=90, method=6)
print("full", full.stat().st_size, Image.open(full).size)
print("crop", crop.stat().st_size, Image.open(crop).size)
preview = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check")
preview.mkdir(parents=True, exist_ok=True)
im.save(preview / "owner_full_ref.jpg", quality=90)
panel.save(preview / "owner_panel_ref.jpg", quality=92)
