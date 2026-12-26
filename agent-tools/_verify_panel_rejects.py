import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import domination_mode as dm
from PIL import Image
import io

# Random non-panel image must still be rejected.
im = Image.new("RGB", (800, 600), (40, 80, 140))
buf = io.BytesIO()
im.save(buf, format="JPEG")
rand_out, rand_err = dm._normalize_panel_bytes(buf.getvalue())
print("random", "ACCEPTED" if rand_out else rand_err)
if rand_out:
    raise SystemExit("random image must be rejected")

# Used Formation map shot should still be recognized if it was before.
used = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-0b77b043-b6c6-40c0-bb83-c8be1274e0cc.jpg"
)
print("used formation shot", dm._normalize_panel_bytes(used.read_bytes())[1], "frame", dm._yellow_frame(Image.open(used).convert("RGB")))

# Expert 11 original still accepted after the class fix.
e11 = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-a37625f0-907a-402a-95b4-5bff8fdd7445.jpg"
)
print("expert11", dm._normalize_panel_bytes(e11.read_bytes())[1])
