from pathlib import Path
t = Path("static/js/app.js").read_text(encoding="utf-8")
i = t.find("function buildCharactersListUrl")
print(t[i : i + 1200])
print("--- loadMod ---")
i = t.find("async function loadModifications")
print(t[i : i + 700])
