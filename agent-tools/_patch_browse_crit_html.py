# -*- coding: utf-8 -*-
from pathlib import Path

p = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\templates\index.html")
html = p.read_text(encoding="utf-8")

char_ctrl = (
    '<div class="rarity-filter-wrap" id="charTopStatWrap">'
    '<button type="button" class="rarity-filter-btn role-filter-dd-btn" id="charTopStatFilterBtn" '
    'onclick="toggleCharTopStatPanel(event)" aria-expanded="false" aria-haspopup="true">'
    '<span id="charTopStatFilterLabel" class="filter-btn-label-inner"></span>'
    '<span class="rarity-filter-caret">▾</span></button>'
    '<div class="rarity-filter-panel filter-dropdown-panel" id="charTopStatFilterPanel" role="menu" hidden onclick="event.stopPropagation()">'
    '<div class="role-filter-row" role="menuitem" tabindex="0" onclick="setCharTopStat(\'\',event)" onkeydown="onCharTopStatKey(event,\'\')"><span id="charTopStatLblAll" class="role-filter-type-label"></span></div>'
    '<div class="role-filter-row" role="menuitem" tabindex="0" onclick="setCharTopStat(\'Ranged\',event)" onkeydown="onCharTopStatKey(event,\'Ranged\')"><span id="charTopStatLblRanged" class="role-filter-type-label"></span></div>'
    '<div class="role-filter-row" role="menuitem" tabindex="0" onclick="setCharTopStat(\'Melee\',event)" onkeydown="onCharTopStatKey(event,\'Melee\')"><span id="charTopStatLblMelee" class="role-filter-type-label"></span></div>'
    '<div class="role-filter-row" role="menuitem" tabindex="0" onclick="setCharTopStat(\'Awaken\',event)" onkeydown="onCharTopStatKey(event,\'Awaken\')"><span id="charTopStatLblAwaken" class="role-filter-type-label"></span></div>'
    '</div></div>'
    '<select class="filter-select browse-sort-select" id="charBrowseSort" onchange="onBrowseSortSelect(\'characters\',this.value)"></select>'
)
unit_ctrl = (
    '<select class="filter-select browse-sort-select" id="unitBrowseSort" onchange="onBrowseSortSelect(\'units\',this.value)"></select>'
)

char_anchor = '</div></div><div class="rarity-filter-wrap release-filter-wrap" id="charReleaseWrap">'
# role panel ends, then release. Insert before charReleaseWrap, after role wrap close.
# The anchor above includes the close of role wrap. Verify uniqueness.
if html.count('id="charReleaseWrap"') != 1:
    raise SystemExit('charReleaseWrap count')
if 'id="charTopStatWrap"' not in html:
    old = '<div class="rarity-filter-wrap release-filter-wrap" id="charReleaseWrap">'
    if html.count(old) != 1:
        raise SystemExit('char release anchor')
    html = html.replace(old, char_ctrl + old, 1)

if 'id="unitBrowseSort"' not in html:
    # Insert after unit role wrap, before the next filter. Find unitRoleWrap block end by next sibling id.
    marker = 'id="unitRoleWrap"'
    i = html.find(marker)
    if i < 0:
        raise SystemExit('unitRoleWrap missing')
    # next filter wrap after role: search forward for rarity-filter-wrap after role panel closes.
    # Role panel ends at first '</div></div>' after the third role row. Safer: insert before unitRelease if release is after role.
    # From earlier scan, unitReleaseWrap is BEFORE unitRoleWrap. Insert before unitSourceWrap if that follows role.
    src = '<div class="rarity-filter-wrap source-filter-wrap" id="unitSourceWrap">'
    # unitSourceWrap may appear once
    if html.count(src) != 1:
        raise SystemExit('unitSourceWrap count %s' % html.count(src))
    html = html.replace(src, unit_ctrl + src, 1)

p.write_text(html, encoding="utf-8")
print("patched", "charTopStatWrap" in html, "unitBrowseSort" in html)
