# -*- coding: utf-8 -*-
from pathlib import Path

p = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\templates\index.html")
s = p.read_text(encoding="utf-8")
start = s.find('<div class="rarity-filter-wrap" id="charTopStatWrap">')
end = s.find('<div class="rarity-filter-wrap browse-sort-wrap" id="charBrowseSortWrap">')
if start < 0 or end < 0 or end <= start:
    raise SystemExit(f"markup bounds missing start={start} end={end}")
new = (
    '<div class="rarity-filter-wrap char-top-stat-wrap" id="charTopStatWrap">'
    '<div class="char-top-stat-seg" id="charTopStatSeg" role="group">'
    '<span class="char-top-stat-tip" id="charTopStatTip" role="tooltip"></span>'
    '</div></div>'
)
s = s[:start] + new + s[end:]
p.write_text(s, encoding="utf-8")
print("patched", "charTopStatSeg" in s, "charTopStatFilterBtn" in s, "Highest stat" in s)
