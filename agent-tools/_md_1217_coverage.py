import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app")
MD = Path(r"C:\Users\Mikew0911\Desktop\GGen_Database\MasterData_2026-12-17")
LANG = Path(r"C:\Users\Mikew0911\Desktop\GGen_Database\Lang_MasterData_2026-12-17")

SKIP_DIRS = {
    ".git",
    "node_modules",
    "__pycache__",
    "data",
    "static",
    "agent-tools",
    ".cursor",
}


def row_count(path: Path) -> int:
    # Count top-level objects cheaply for large files.
    text = path.read_text(encoding="utf-8")
    if text.lstrip().startswith("["):
        return text.count("\n    \"Id\"") or text.count("\n  {") or text.count("{")
    return -1


def load_rows(path: Path):
    d = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(d, dict):
        for k in ("data", "Data"):
            if isinstance(d.get(k), list):
                return d[k]
    return d if isinstance(d, list) else []


# Index source mentions of each table stem.
corpus_parts = []
for p in ROOT.rglob("*"):
    if not p.is_file():
        continue
    if any(part in SKIP_DIRS for part in p.parts):
        continue
    if p.suffix.lower() not in {".py", ".js", ".html", ".mjs"}:
        continue
    try:
        corpus_parts.append(p.read_text(encoding="utf-8", errors="ignore"))
    except OSError:
        pass
corpus = "\n".join(corpus_parts)

tables = sorted(MD.glob("m_*.json"))
unused = []
used = []
for p in tables:
    stem = p.stem  # m_foo
    hit = stem in corpus or p.name in corpus
    n = len(load_rows(p)) if p.stat().st_size < 8_000_000 else row_count(p)
    rec = (stem, n, p.stat().st_size)
    (used if hit else unused).append(rec)

print("TABLES", len(tables), "USED", len(used), "UNUSED", len(unused))
print("\n== UNUSED TABLES ==")
groups = defaultdict(list)
for stem, n, sz in unused:
    # prefix bucket
    parts = stem.split("_")
    key = "_".join(parts[:3]) if len(parts) > 3 else stem
    groups[key].append((stem, n, sz))
for key in sorted(groups):
    items = groups[key]
    print(f"\n[{key}] {len(items)}")
    for stem, n, sz in items:
        print(f"  {stem} rows={n} bytes={sz}")

print("\n== LANG TABLES UNUSED BY SITE ==")
lang_unused = []
for p in sorted(LANG.glob("m_*.json")):
    if p.stem not in corpus and p.name not in corpus:
        lang_unused.append(p.stem)
print("lang files", len(list(LANG.glob('m_*.json'))), "unused", len(lang_unused))
print(", ".join(lang_unused[:80]))
