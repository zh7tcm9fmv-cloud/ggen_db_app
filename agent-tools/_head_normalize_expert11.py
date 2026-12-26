import importlib.util
from pathlib import Path

HEAD = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\_head_domination_mode.py")
spec = importlib.util.spec_from_file_location("head_dom", HEAD)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

orig = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-a37625f0-907a-402a-95b4-5bff8fdd7445.jpg"
).read_bytes()
crop = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check\live_expert11_client.webp").read_bytes()
print("head orig", mod._normalize_panel_bytes(orig)[1])
print("head live crop", mod._normalize_panel_bytes(crop)[1])
print("head crop complete", mod._panel_looks_complete_sortie(__import__("PIL").Image.open(__import__("io").BytesIO(crop))))
print("head crop framed", mod._panel_looks_framed_sortie(__import__("PIL").Image.open(__import__("io").BytesIO(crop))))
print("head crop card", mod._panel_looks_card_sortie(__import__("PIL").Image.open(__import__("io").BytesIO(crop))))
print("head crop frame", mod._yellow_frame(__import__("PIL").Image.open(__import__("io").BytesIO(crop)).convert("RGB")))
