import json
from pathlib import Path
from PIL import Image

try:
    import UnityPy
    from UnityPy.exceptions import UnityVersionFallbackWarning
    import warnings
    warnings.filterwarnings('ignore', category=UnityVersionFallbackWarning)
    UnityPy.config.FALLBACK_UNITY_VERSION = '2022.3.61f1'
except ImportError:
    UnityPy = None

CDN = Path(r'C:\Users\Mikew0911\Desktop\ggen_db_images\images\Stages\Domination')
bundles = [
    Path(r'C:\Users\Mikew0911\Desktop\Texture2D\12.22\SD Gundam G Generation ETERNAL_GL\assetbundle'),
]
names = [
    'domination_season_stagetop_banner_130001_en',
    'de_banner_130001_en',
    'domination_season_logo_130001_en',
    'UI_Domination_Bg_Top',
    'UI_Domination_Bg_Normal',
    'domination_difficulty_obj_1000101',
    'domination_difficulty_obj_1000103',
]

print('=== webp ===')
for n in names:
    p = CDN / (n + '.webp')
    if p.exists():
        im = Image.open(p)
        print(n, im.size, im.mode, p.stat().st_size)
    else:
        print(n, 'MISSING')

print('=== bundles ===')
ab = bundles[0]
if not ab.is_dir():
    print('missing', ab)
elif UnityPy is None:
    print('UnityPy missing')
else:
    for n in names[:3]:
        bp = ab / n
        if not bp.exists():
            # sometimes extensionless
            cands = list(ab.glob(n + '*'))
            print(n, 'cands', [c.name for c in cands[:5]])
            bp = cands[0] if cands else None
        if not bp:
            print(n, 'no bundle')
            continue
        env = UnityPy.load(str(bp))
        for obj in env.objects:
            if obj.type.name == 'Texture2D':
                data = obj.read()
                img = data.image
                print(n, 'tex', img.size, getattr(data, 'm_Width', None), getattr(data, 'm_Height', None), data.m_Name)

# index
idx = json.loads(Path(r'C:\Users\Mikew0911\Desktop\ggen_db_images\image_index.json').read_text(encoding='utf-8'))
keys = [k for k in idx if 'Domination' in k or k.endswith('Stages')]
print('index keys', keys[:20])
for k, v in idx.items():
    if isinstance(v, list) and any('UI_Domination_Bg' in str(x) or 'de_banner_130001' in str(x) for x in v):
        print('found in', k, 'count', len(v))
        bgs = [x for x in v if 'UI_Domination' in str(x) or 'de_banner' in str(x)]
        print(bgs[:20])
