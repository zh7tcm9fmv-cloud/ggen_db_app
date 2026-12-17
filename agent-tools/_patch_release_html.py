from pathlib import Path

html_path = Path(r"templates/index.html")
html = html_path.read_text(encoding="utf-8")

char_wrap = (
    '<div class="rarity-filter-wrap release-filter-wrap" id="charReleaseWrap">'
    '<button type="button" class="rarity-filter-btn role-filter-dd-btn" id="charReleaseFilterBtn" '
    'onclick="toggleReleasePanel(\'char\',event)" aria-expanded="false" aria-haspopup="true">'
    '<span id="charReleaseFilterLabel" class="filter-btn-label-inner"></span>'
    '<span class="rarity-filter-caret">▾</span></button>'
    '<div class="rarity-filter-panel release-filter-panel filter-dropdown-panel" id="charReleaseFilterPanel" '
    'role="menu" hidden onclick="event.stopPropagation()">'
    '<div class="filter-panel-scroll" id="charReleaseFilterBody"></div></div></div>'
)

mod_wrap = (
    '<div class="rarity-filter-wrap release-filter-wrap" id="modReleaseWrap">'
    '<button type="button" class="rarity-filter-btn role-filter-dd-btn" id="modReleaseFilterBtn" '
    'onclick="toggleReleasePanel(\'mod\',event)" aria-expanded="false" aria-haspopup="true">'
    '<span id="modReleaseFilterLabel" class="filter-btn-label-inner"></span>'
    '<span class="rarity-filter-caret">▾</span></button>'
    '<div class="rarity-filter-panel release-filter-panel filter-dropdown-panel" id="modReleaseFilterPanel" '
    'role="menu" hidden onclick="event.stopPropagation()">'
    '<div class="filter-panel-scroll" id="modReleaseFilterBody"></div></div></div>'
)

if 'id="charReleaseWrap"' not in html:
    needle = '<div class="rarity-filter-wrap source-filter-wrap" id="charSourceWrap">'
    if needle not in html:
        raise SystemExit("charSourceWrap not found")
    html = html.replace(needle, char_wrap + needle, 1)
    print("inserted charReleaseWrap")
else:
    print("charReleaseWrap already present")

if 'id="modReleaseWrap"' not in html:
    needle = '<div class="rarity-filter-wrap" id="modRarityWrap">'
    if needle not in html:
        raise SystemExit("modRarityWrap not found")
    html = html.replace(needle, mod_wrap + needle, 1)
    print("inserted modReleaseWrap")
else:
    print("modReleaseWrap already present")

html_path.write_text(html, encoding="utf-8")
print("ok")
