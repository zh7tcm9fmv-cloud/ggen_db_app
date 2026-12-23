from PIL import Image
from pathlib import Path
src = Path(r'C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-4ddd53ae-f400-4665-b0f8-63f894c8722d.jpg')
im = Image.open(src)
print('shot', im.size)
out = Path(r'C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\notice_1223')
out.mkdir(parents=True, exist_ok=True)
w, h = im.size
# cards sit in the middle band
# save full middle strip and four slices
im.crop((0, int(h*0.18), w, int(h*0.72))).save(out / 'dom_cards_strip.jpg', quality=90)
# approximate card columns from the screenshot
slices = [
    ('normal', 0.02, 0.28),
    ('hard', 0.27, 0.52),
    ('expert', 0.50, 0.76),
    ('hell', 0.74, 0.99),
]
for name, a, b in slices:
    im.crop((int(w*a), int(h*0.20), int(w*b), int(h*0.62))).save(out / f'dom_card_{name}.jpg', quality=92)
print('wrote crops')
