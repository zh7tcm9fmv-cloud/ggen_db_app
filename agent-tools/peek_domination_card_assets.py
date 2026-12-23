import json
from pathlib import Path
from PIL import Image

cdn = Path(r'C:\Users\Mikew0911\Desktop\ggen_db_images\images\Stages\Domination')
for p in sorted(cdn.glob('domination_difficulty_obj_*.webp')) + sorted(cdn.glob('UI_Domination_Bg_*.webp')):
    im = Image.open(p)
    extra = ''
    if im.mode in ('RGBA', 'LA'):
        a = im.getchannel('A')
        extrema = a.getextrema()
        extra = f' alpha {extrema}'
        # sample corners
        px = im.convert('RGBA')
        corners = [px.getpixel((0, 0)), px.getpixel((im.size[0]-1, 0)), px.getpixel((0, im.size[1]-1))]
        extra += f' corners {corners}'
    print(p.name, im.size, im.mode, extra)

# master difficulty fields
for loc in ('EN',):
    p = Path('data') / loc / 'master' / 'm_domination_difficulty.json'
    if not p.exists():
        # find
        roots = list(Path('data/EN/master').glob('*domination*'))
        print('master files', [r.name for r in Path('data/EN/master').glob('*domination*')])
    else:
        rows = json.loads(p.read_text(encoding='utf-8'))
        if isinstance(rows, dict):
            rows = next(v for v in rows.values() if isinstance(v, list))
        print('diff count', len(rows))
        if rows:
            print('keys', sorted(rows[0].keys()))
            for r in rows[:4]:
                print({k: r.get(k) for k in r.keys() if 'Image' in k or 'Unit' in k or 'Resource' in k or k in ('Id', 'SortOrder', 'DifficultyTypeIndex')})

idx = json.loads(Path(r'C:\Users\Mikew0911\Desktop\ggen_db_images\image_index.json').read_text(encoding='utf-8'))
dom = idx.get('images/Stages/Domination') or []
print('indexed bg', [x for x in dom if 'UI_Domination_Bg' in x])
print('indexed monument', [x for x in dom if 'difficulty_obj' in x])
print('app index exists', Path('image_index.json').exists(), Path('static/images/image_index.json').exists())
