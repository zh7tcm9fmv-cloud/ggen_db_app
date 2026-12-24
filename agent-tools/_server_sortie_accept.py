from pathlib import Path
import domination_mode

files = [
    Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check\owner_jpg_now.webp"),
    Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check\owner_full_webp_now.webp"),
    Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check\owner_panel_webp_now.webp"),
    Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check\used_full_now.webp"),
    Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check\sortie_old_crop.webp"),
]
for path in files:
    if not path.exists():
        print(path.name, "missing")
        continue
    data, err = domination_mode._normalize_panel_bytes(path.read_bytes())
    print(path.name, "ok" if data and not err else err, "bytes", len(data or b""))
