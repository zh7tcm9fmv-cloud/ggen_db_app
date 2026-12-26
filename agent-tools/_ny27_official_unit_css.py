import re
import urllib.request

css = urllib.request.urlopen(
    "https://gget.ggame.jp/assets/newyear2027/css/index.css", timeout=30
).read().decode("utf-8", "replace")
print("css len", len(css))
for key in ("data-splash-unit", ".unit", "__01", "__02", "__03", "splash-unit"):
    print(key, css.count(key))

# print rules containing splash unit or item.__ 
for m in re.finditer(r"[^{}]*splash-unit[^{]*\{[^{}]*\}", css):
    print("RULE", m.group(0)[:400])
for m in re.finditer(r"[^{}]*\.unit[^{]*\{[^{}]*\}", css):
    s = m.group(0)
    if "unit" in s:
        print("UNIT", s[:350])
