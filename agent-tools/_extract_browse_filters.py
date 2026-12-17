# -*- coding: utf-8 -*-
import re
from pathlib import Path

app = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\static\js\app.js")
html = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\templates\index.html")
out = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\_browse_filter_extract.txt")
lines = app.read_text(encoding="utf-8").splitlines()

chunks = []

def add(title, body):
    chunks.append("\n==== " + title + "\n" + body)

def slice_fn(n, name, length=2200):
    line = lines[n - 1]
    i = line.find("function " + name)
    if i < 0:
        i = line.find(name)
    add(f"{name} L{n} col {i} linelen {len(line)}", line[i:i + length] if i >= 0 else "NOT FOUND")

# S keys
line = lines[989]
keys = re.findall(
    r"(list(?:Unit|Supp|RankUnit)[A-Za-z0-9]*|browseComb(?:Unit|Supp|Terrain|Ae|Wb|Wa|WrNm|Map|Mech)[A-Za-z0-9]*)\s*:",
    line,
)
seen = []
for k in keys:
    if k not in seen:
        seen.append(k)
add("S keys on line 990", "\n".join(seen))

# values of listUnit* and listSupp*
pairs = re.findall(
    r"((?:listUnit|listSupp|listRankUnit|browseCombUnit|browseCombSupp|browseCombTerrain|browseCombAe|browseCombWb|browseCombWa|browseCombWr|browseCombMap|browseCombMech)[A-Za-z0-9]*)\s*:\s*([^,]+)",
    line,
)
add("S init pairs", "\n".join(f"{k} = {v[:80]}" for k, v in pairs))

# tab_latest
found = []
for n, ln in enumerate(lines, 1):
    if "tab_latest" not in ln:
        continue
    ms = list(re.finditer(r"tab_latest\s*:\s*'([^']*)'", ln))
    if ms:
        found.append(f"L{n}: " + " | ".join(m.group(1) for m in ms[:8]) + f"  (count {len(ms)}) prefix={ln[:30]!r}")
    else:
        found.append(f"L{n}: mention but no quoted value prefix={ln[:60]!r}")
add("tab_latest", "\n".join(found))

for n, name, length in [
    (1919, "clearBrowseFilters", 3500),
    (3010, "buildUnitsListApiUrl", 2800),
    (6254, "loadUnits", 2200),
    (6255, "loadSupporters", 1800),
    (2714, "_browseShareHasFilterParams", 900),
    (2720, "_browseShareStripAndClean", 1600),
    (2765, "buildBrowseShareUrl", 3500),
    (2796, "_browseShareApplyFromParams", 400),
    (2921, "shareBrowseFiltersLink", 1600),
    (5571, "instantBrowseFiltersNeedsServer", 2800),
    (5819, "instantBrowseReady", 400),
    (5163, "instantBrowseQueryNeedsServer", 900),
    (5877, "instantBrowseApplyNow", 1600),
    (5921, "instantBrowseApply", 900),
    (6233, "buildTableHeaders", 500),
    (6363, "sortCol", 900),
    (1932, "getUnitMovQuerySuffix", 250),
    (1934, "buildUnitMovFilterHtml", 700),
    (1936, "toggleUnitMovPanel", 800),
    (1941, "updateUnitMovFilterLabel", 700),
    (2057, "getLineageQuerySuffix", 350),
    (2683, "updateLineageFilterButtonLabel", 700),
    (2685, "toggleLineagePanel", 1200),
]:
    slice_fn(n, name, length)

# apply browse share functions around 2800
for name in ("_browseShareApplyUnits", "_browseShareApplySupporters", "applyBrowseShareParams", "_browseShareApplyTab"):
    for n in range(2700, 2950):
        if n - 1 < len(lines) and ("function " + name) in lines[n - 1]:
            slice_fn(n, name, 1800)

# HTML extracts
h = html.read_text(encoding="utf-8")
hlines = h.splitlines()
add("index.html line count", str(len(hlines)))

def html_snip(n, needles, radius=700):
    ln = hlines[n - 1]
    for needle in needles:
        i = ln.find(needle)
        if i < 0:
            continue
        a = max(0, i - 80)
        b = min(len(ln), i + radius)
        add(f"HTML L{n} around {needle}", ln[a:b])
        return
    add(f"HTML L{n} MISS", "none of " + str(needles))

html_snip(372, ["unitLineageFilterBtn", "id=\"unitLineage"])
html_snip(372, ["unitMovFilterBtn", "id=\"unitMov"])
html_snip(373, ["suppLineageFilterBtn", "id=\"suppLineage"])

# also search whole html for those ids with line numbers
for needle in ("unitLineageWrap", "unitMovFilterBtn", "suppLineageWrap", "unitLineageFilterPanel", "unitMovFilterPanel", "suppLineageFilterPanel"):
    for n, ln in enumerate(hlines, 1):
        if needle in ln:
            i = ln.find(needle)
            add(f"HTML hit {needle} L{n}", ln[max(0, i - 120): i + 500])
            break

out.write_text("\n".join(chunks), encoding="utf-8")
print("wrote", out, "chars", out.stat().st_size)
