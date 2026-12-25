from pathlib import Path

p = Path("templates/index.html")
html = p.read_text(encoding="utf-8")

old_top = (
    '<div class="rarity-filter-wrap" id="charTopStatWrap">'
    '<button type="button" class="rarity-filter-btn role-filter-dd-btn" id="charTopStatFilterBtn" onclick="toggleCharTopStatPanel(event)" aria-expanded="false" aria-haspopup="true">'
    '<span id="charTopStatFilterLabel" class="filter-btn-label-inner"></span><span class="rarity-filter-caret">▾</span></button>'
    '<div class="rarity-filter-panel filter-dropdown-panel" id="charTopStatFilterPanel" role="menu" hidden onclick="event.stopPropagation()">'
    '<div class="role-filter-row" role="menuitem" tabindex="0" onclick="setCharTopStat(\'\',event)" onkeydown="onCharTopStatKey(event,\'\')"><span id="charTopStatLblAll" class="role-filter-type-label"></span></div>'
    '<div class="role-filter-row" role="menuitem" tabindex="0" onclick="setCharTopStat(\'Ranged\',event)" onkeydown="onCharTopStatKey(event,\'Ranged\')"><span id="charTopStatLblRanged" class="role-filter-type-label"></span></div>'
    '<div class="role-filter-row" role="menuitem" tabindex="0" onclick="setCharTopStat(\'Melee\',event)" onkeydown="onCharTopStatKey(event,\'Melee\')"><span id="charTopStatLblMelee" class="role-filter-type-label"></span></div>'
    '<div class="role-filter-row" role="menuitem" tabindex="0" onclick="setCharTopStat(\'Awaken\',event)" onkeydown="onCharTopStatKey(event,\'Awaken\')"><span id="charTopStatLblAwaken" class="role-filter-type-label"></span></div>'
    "</div></div>"
)
new_top = (
    '<div class="rarity-filter-wrap" id="charTopStatWrap">'
    '<button type="button" class="rarity-filter-btn role-filter-dd-btn" id="charTopStatFilterBtn" onclick="toggleCharTopStatPanel(event)" aria-expanded="false" aria-haspopup="true">'
    '<span id="charTopStatFilterLabel" class="filter-btn-label-inner"></span><span class="rarity-filter-caret">▾</span></button>'
    '<div class="rarity-filter-panel role-filter-panel filter-dropdown-panel" id="charTopStatFilterPanel" role="menu" hidden onclick="event.stopPropagation()">'
    '<div class="role-filter-row" role="menuitem" tabindex="0" onclick="setCharTopStat(\'\',event)" onkeydown="onCharTopStatKey(event,\'\')"><span class="role-filter-row-label"><span class="rarity-row-one-icon" id="charTopStatRowAll"></span><span id="charTopStatLblAll" class="role-filter-type-label"></span></span></div>'
    '<div class="role-filter-row" role="menuitem" tabindex="0" onclick="setCharTopStat(\'Ranged\',event)" onkeydown="onCharTopStatKey(event,\'Ranged\')"><span class="role-filter-row-label"><span class="rarity-row-one-icon" id="charTopStatRowRanged"></span><span id="charTopStatLblRanged" class="role-filter-type-label"></span></span></div>'
    '<div class="role-filter-row" role="menuitem" tabindex="0" onclick="setCharTopStat(\'Melee\',event)" onkeydown="onCharTopStatKey(event,\'Melee\')"><span class="role-filter-row-label"><span class="rarity-row-one-icon" id="charTopStatRowMelee"></span><span id="charTopStatLblMelee" class="role-filter-type-label"></span></span></div>'
    '<div class="role-filter-row" role="menuitem" tabindex="0" onclick="setCharTopStat(\'Awaken\',event)" onkeydown="onCharTopStatKey(event,\'Awaken\')"><span class="role-filter-row-label"><span class="rarity-row-one-icon" id="charTopStatRowAwaken"></span><span id="charTopStatLblAwaken" class="role-filter-type-label"></span></span></div>'
    "</div></div>"
)

def sort_wrap(prefix, tab):
    return (
        f'<div class="rarity-filter-wrap browse-sort-wrap" id="{prefix}BrowseSortWrap">'
        f'<button type="button" class="rarity-filter-btn role-filter-dd-btn" id="{prefix}BrowseSortBtn" onclick="toggleBrowseSortPanel(\'{tab}\',event)" aria-expanded="false" aria-haspopup="true">'
        f'<span id="{prefix}BrowseSortLabel" class="filter-btn-label-inner"></span><span class="rarity-filter-caret">▾</span></button>'
        f'<div class="rarity-filter-panel role-filter-panel filter-dropdown-panel browse-sort-panel" id="{prefix}BrowseSortPanel" role="menu" hidden onclick="event.stopPropagation()"></div>'
        "</div>"
    )

replacements = [
    ("top", old_top, new_top),
    (
        "char_sort",
        '<select class="filter-select browse-sort-select" id="charBrowseSort" onchange="onBrowseSortSelect(\'characters\',this.value)"></select>',
        sort_wrap("char", "characters"),
    ),
    (
        "unit_sort",
        '<select class="filter-select browse-sort-select" id="unitBrowseSort" onchange="onBrowseSortSelect(\'units\',this.value)"></select>',
        sort_wrap("unit", "units"),
    ),
]

for name, old, new in replacements:
    n = html.count(old)
    print(name, n)
    if n != 1:
        raise SystemExit(f"pattern count {name}")
    html = html.replace(old, new, 1)

p.write_text(html, encoding="utf-8")
print("patched")
