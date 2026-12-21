import json
from pathlib import Path

ROOT = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app")
MD = Path(r"C:\Users\Mikew0911\Desktop\GGen_Database\MasterData_2026-12-17")
SKIP = {".git", "node_modules", "__pycache__", "data", "static", "agent-tools", ".cursor"}
parts = []
for p in ROOT.rglob("*"):
    if not p.is_file() or any(x in SKIP for x in p.parts):
        continue
    if p.suffix.lower() not in {".py", ".js", ".html", ".mjs"}:
        continue
    parts.append(p.read_text(encoding="utf-8", errors="ignore"))
corpus = "\n".join(parts)
unused = []
for p in sorted(MD.glob("m_*.json")):
    if p.stem not in corpus and p.name not in corpus:
        unused.append(p.stem)
out = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\_md_1217_unused.txt")
out.write_text("\n".join(unused), encoding="utf-8")
print(len(unused))
print("\n".join(unused))
