import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import domination_mode as dm

crop = Image.open(
    r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check\image-a37625f0-907a-402a-95b4-5bff8fdd7445_noyellow_crop.webp"
)
full = Image.open(
    r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check\image-a37625f0-907a-402a-95b4-5bff8fdd7445_noyellow.jpg"
)
print("crop", crop.size)
print("used", dm._panel_looks_used_formation(crop))
print("complete", dm._panel_looks_complete_sortie(crop))
print("framed", dm._panel_looks_framed_sortie(crop))
print("card", dm._panel_looks_card_sortie(crop))
print("bright", dm._panel_looks_bright_formation(crop))
print("cols", dm._sortie_card_columns(crop.convert("RGB")))
print("card_columns", dm._card_columns(crop.convert("RGB")))
print("yellow", dm._yellow_frame(crop.convert("RGB")))
print("full standard", None if dm._standard_sortie_crop(full) is None else dm._standard_sortie_crop(full).size)
print("full yellow crop", dm._yellow_sortie_crop(full))
print("full cols", dm._sortie_card_columns(full.convert("RGB")))
print("norm crop", dm._normalize_panel_bytes(Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check\image-a37625f0-907a-402a-95b4-5bff8fdd7445_noyellow_crop.webp").read_bytes())[1])
print("norm full", dm._normalize_panel_bytes(Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check\image-a37625f0-907a-402a-95b4-5bff8fdd7445_noyellow.jpg").read_bytes())[1])

e9 = Image.open(
    r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check\expert9_no_yellow_client_crop.webp"
)
print("e9 complete", dm._panel_looks_complete_sortie(e9), "card", dm._panel_looks_card_sortie(e9), "bright", dm._panel_looks_bright_formation(e9), "cols", dm._sortie_card_columns(e9.convert("RGB")))
