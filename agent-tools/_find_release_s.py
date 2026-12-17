from pathlib import Path
t = Path(r"static/js/app.js").read_text(encoding="utf-8")
for needle in [
    "listUnitReleaseFrom",
    "listSuppReleaseFrom",
    "browseReleaseFilterLinked",
    "listCharReleaseFrom",
]:
    i = 0
    n = 0
    while True:
        j = t.find(needle, i)
        if j < 0:
            break
        n += 1
        if n <= 3:
            print(f"--- {needle} @{j} ---")
            print(t[max(0, j - 60) : j + len(needle) + 80])
            print()
        i = j + 1
    print(f"total {needle}: {n}\n")

# clearBrowseFilters char branch
i = t.find("function clearBrowseFilters")
print("=== clearBrowseFilters ===")
print(t[i : i + 3200])
print()
# clearModBrowseFilters
i = t.find("function clearModBrowseFilters")
print("=== clearModBrowseFilters ===")
print(t[i : i + 900])
print()
# buildCharactersListUrl end
i = t.find("function buildCharactersListUrl")
print("=== buildCharactersListUrl ===")
print(t[i : i + 900])
