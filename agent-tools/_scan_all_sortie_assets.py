import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import domination_mode as dm

ASSETS = Path(r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets")

for path in sorted(ASSETS.glob("image-*.jpg")):
    try:
        im = Image.open(path)
    except Exception as exc:
        print(path.name, "unreadable", exc)
        continue
    out, err = dm._normalize_panel_bytes(path.read_bytes())
    print(f"{path.name} {im.size[0]}x{im.size[1]} {'OK' if out else err}")
