from pathlib import Path

from PIL import Image, ImageDraw

BOX = (528, 62, 528 + 419, 62 + 327)
SHOTS = {
    "yellow": Path(r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-de53f1c4-8e48-4152-8447-0c530c7ff5ab.jpg"),
    "expert9": Path(r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-8e672cb3-a5f2-4720-8e88-81c37c923a9d.jpg"),
    "prev": Path(r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-b7c41686-cc49-4d4d-9c8d-ad8468e82bd2.jpg"),
    "ref": Path(r"C:\Users\Mikew0911\Desktop\ggen_db_images\images\Stages\Domination\domination_sortie_ref_full.webp"),
}
OUT = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check")
for name, path in SHOTS.items():
    im = Image.open(path).convert("RGB")
    print(name, im.size)
    crop = im.crop(BOX)
    crop.save(OUT / f"yellowbox_{name}.jpg", quality=90)
    overlay = im.copy()
    ImageDraw.Draw(overlay).rectangle(BOX, outline=(255, 220, 0), width=2)
    overlay.save(OUT / f"yellowbox_{name}_overlay.jpg", quality=85)
