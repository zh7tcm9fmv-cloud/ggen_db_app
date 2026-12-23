from PIL import Image
from pathlib import Path
root = Path(r'C:\Users\Mikew0911\Desktop\ggen_db_images\images\Stages\Domination')
for name in [
    'UI_Event_Title_Normal_Base.webp',
    'UI_Event_Title_Hard_Base.webp',
    'UI_Event_Title_Expert_Base.webp',
    'UI_Event_Title_Hell_Base.webp',
    'UI_Event_Title_Inferno_Base.webp',
]:
    p = root / name
    im = Image.open(p)
    print(name, im.size, im.mode, p.stat().st_size)
    rgba = im.convert('RGBA')
    # sample a grid of non-transparent pixels and average color
    px = list(rgba.getdata())
    opaque = [c for c in px if c[3] > 20]
    print('  opaque', len(opaque), 'of', len(px))
    if opaque:
        avg = tuple(sum(c[i] for c in opaque) // len(opaque) for i in range(4))
        print('  avg', avg)
        # brightest
        bright = max(opaque, key=lambda c: c[0] + c[1] + c[2])
        print('  brightest', bright)
    # corners
    w, h = rgba.size
    print('  corners', rgba.getpixel((0, 0)), rgba.getpixel((w - 1, 0)), rgba.getpixel((w // 2, h // 2)))
