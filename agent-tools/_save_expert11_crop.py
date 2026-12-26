import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import domination_mode as dm
from PIL import Image

raw = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-a37625f0-907a-402a-95b4-5bff8fdd7445.jpg"
).read_bytes()
out, err = dm._normalize_panel_bytes(raw)
print(err, 0 if not out else len(out))
im = Image.open(io.BytesIO(out))
path = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check\expert11_fixed_crop.webp")
im.save(path)
print(path, im.size)
