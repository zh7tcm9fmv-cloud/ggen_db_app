from pathlib import Path
t = Path("static/js/app.js").read_text(encoding="utf-8")
i = t.find("function clearBrowseFilters")
print(t[i : i + 1800])
