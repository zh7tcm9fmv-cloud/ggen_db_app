import re
import urllib.request

css = urllib.request.urlopen(
    "https://gget.ggame.jp/assets/newyear2027/css/index.css", timeout=30
).read().decode("utf-8", "replace")

for pat in (
    r"[^{}]*__newyear[^{}]*__02[^{]*\{[^{}]*\}",
    r"[^{}]*__thanks[^{}]*__02[^{]*\{[^{}]*\}",
    r"[^{}]*unit>.item[^{]*\{[^{}]*\}",
    r"@keyframes[^{]*unit[^{]*\{",
):
    print("PAT", pat)
    for m in re.finditer(pat, css):
        print(m.group(0)[:300])

# nearby animation names
idx = css.find("l-visual-count-down.__newyear>.area>.unit")
print("idx", idx)
print(css[idx:idx+1800])
