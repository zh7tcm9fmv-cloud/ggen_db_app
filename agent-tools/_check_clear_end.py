from pathlib import Path
t = Path("static/js/app.js").read_text(encoding="utf-8")
i = t.find("function clearBrowseFilters")
# find end of function - next function
j = t.find("\nfunction ", i + 10)
print(t[j - 800 : j + 80])
