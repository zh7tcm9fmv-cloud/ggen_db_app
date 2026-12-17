from pathlib import Path
t = Path("static/js/app.js").read_text(encoding="utf-8")
i = t.find("async function refreshSpotlightResults")
chunk = t[i : i + 2500]
print(chunk)
# also check filter-dropdown-panel overflow base
css = Path("static/css/app_shell.css").read_text(encoding="utf-8")
j = css.find(".filter-dropdown-panel,")
print("---CSS---")
print(css[j : j + 400])
