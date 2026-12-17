from pathlib import Path
html = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\templates\index.html").read_text(encoding="utf-8")

def around(needle, before=120, after=700):
    i = html.find(needle)
    print("===", needle, i, "===")
    if i < 0:
        return
    print(html[max(0, i - before): i + after])
    print()

around('id="unitReleaseWrap"')
around('id="suppReleaseWrap"')
around('id="charRarityWrap"')
around('id="charSourceWrap"')
around('id="modRarityWrap"')
around('id="modLineageWrap"')

# find insertion points near unit release for pattern
for needle in ['unitReleaseWrap', 'charMovWrap', 'charTerrain', 'id="charRoleWrap"', 'modEffectWrap']:
    print(needle, html.find(needle))
