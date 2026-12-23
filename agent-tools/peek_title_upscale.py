from PIL import Image
from pathlib import Path
root = Path(r'C:\Users\Mikew0911\Desktop\ggen_db_images\images\Stages\Domination')
out = Path(r'C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\notice_1223')
for name in ['Normal', 'Hard', 'Expert', 'Hell', 'Inferno']:
    im = Image.open(root / f'UI_Event_Title_{name}_Base.webp').convert('RGBA')
    im.resize((im.width * 8, im.height * 8), Image.NEAREST).save(out / f'title_{name}.png')
    print(name, 'saved')
