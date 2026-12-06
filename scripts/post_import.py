#!/usr/bin/env python3
"""One-shot post-import conductor after MasterData lands.

Default (safe ship path):
  1) What's New baseline + gacha % + Ko-fi Popup + /ip (+ CP parse gate)
  2) BSP for latest/uncached units + shards
  3) Quality gates (CP asc sanity, tag-composite smoke) when Flask :5000 is up

Manual CDN / Desktop GGen_* / JP-first steps stay outside this script on purpose.

Usage (from ggen_db_app, Flask recommended for BSP + gates):
  python scripts/post_import.py
  python scripts/post_import.py --skip-bsp
  python scripts/post_import.py --with-matrix
  python scripts/post_import.py --gates-only
  python scripts/post_import.py --dry-run
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request

_APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_DEFAULT_BASE = os.environ.get("GGEN_POST_IMPORT_BASE", "http://127.0.0.1:5000")


def _run(label: str, argv: list[str], *, dry: bool) -> int:
    print(f"\n=== {label} ===", flush=True)
    print(" ".join(argv), flush=True)
    if dry:
        print("(dry-run)", flush=True)
        return 0
    return subprocess.call(argv, cwd=_APP_DIR)


def _flask_ready(base: str) -> bool:
    try:
        with urllib.request.urlopen(base.rstrip("/") + "/health", timeout=8) as r:
            data = json.load(r)
        return bool(data.get("ok")) and not data.get("booting") and bool(data.get("browse_ready"))
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError, OSError):
        return False


def _gate_cp_asc(base: str) -> int:
    """Ascending CP must start at a true low kit, not rarity-first UR (Beta Azieru class)."""
    url = base.rstrip("/") + "/api/units?lang=EN&page=1&per_page=5&sort=CP&dir=asc&q="
    try:
        with urllib.request.urlopen(url, timeout=60) as r:
            data = json.load(r)
    except Exception as e:
        print(f"CP asc gate: fetch failed ({e})", file=sys.stderr)
        return 1
    rows = data.get("rows") or []
    if not rows:
        print("CP asc gate: empty rows", file=sys.stderr)
        return 1
    first = rows[0]
    name = str(first.get("name") or "")
    try:
        cp = int(first.get("CP") or 0)
    except (TypeError, ValueError):
        cp = 0
    rarity = str(first.get("rarity") or "").upper()
    # True global low CP is N-tier ~5–7k; UR-at-top means old rarity-primary sort.
    ok = rarity == "N" and 4000 <= cp <= 9000
    print(f"CP asc first: {name} CP={cp} rarity={rarity} -> {'OK' if ok else 'FAIL'}", flush=True)
    if not ok:
        print(
            "CP asc gate failed — expected lowest overall CP (N ~5–7k), not rarity-first UR.",
            file=sys.stderr,
        )
        return 1
    return 0


def _gate_tag_composites(base: str, *, dry: bool) -> int:
    script = os.path.join(_APP_DIR, "scripts", "smoke_tag_composites.py")
    return _run(
        "Smoke tag composites (local)",
        [sys.executable, script, "--base", base],
        dry=dry,
    )


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    ap = argparse.ArgumentParser(description="Post-import conductor: caches + BSP + quality gates.")
    ap.add_argument("--skip-whats-new", action="store_true", help="Skip What's New baseline + published refresh.")
    ap.add_argument("--skip-bsp", action="store_true", help="Skip BSP incremental + shards.")
    ap.add_argument("--with-matrix", action="store_true", help="Also rebuild published /tm+/dm boards.")
    ap.add_argument("--gates-only", action="store_true", help="Only run quality gates (needs Flask).")
    ap.add_argument("--skip-gates", action="store_true", help="Skip CP asc + tag-composite gates.")
    ap.add_argument("--base", default=_DEFAULT_BASE, help="Local Flask base (default :5000).")
    ap.add_argument("--dry-run", action="store_true", help="Print steps only.")
    args = ap.parse_args()

    py = sys.executable
    checklist: list[str] = []

    if args.gates_only:
        args.skip_whats_new = True
        args.skip_bsp = True

    if not args.skip_whats_new:
        wn = [py, os.path.join(_APP_DIR, "scripts", "refresh_whats_new_snapshot.py")]
        if args.with_matrix:
            # refresh_whats_new delegates publish; matrix is on refresh_published --with-matrix
            pass
        rc = _run("What's New + gacha + Popup + /ip", wn, dry=args.dry_run)
        if rc != 0:
            return rc
        if args.with_matrix:
            rc = _run(
                "Published caches + matrix boards",
                [
                    py,
                    os.path.join(_APP_DIR, "scripts", "refresh_published_after_master.py"),
                    "--skip-gasha",
                    "--skip-popup",
                    "--skip-spi",
                    "--skip-coverage",
                    "--skip-cp-parse",
                    "--with-matrix",
                ],
                dry=args.dry_run,
            )
            if rc != 0:
                return rc
        checklist.append("Commit data/whats_new_* + data/published/ (gasha, spi, …)")

    if not args.skip_bsp:
        ready = args.dry_run or _flask_ready(args.base)
        if not ready:
            print(
                "\nBSP skipped: Flask not ready at"
                f" {args.base} (start wsgi.py, then re-run with --skip-whats-new).",
                file=sys.stderr,
            )
            checklist.append("BSP PENDING — start Flask, then: python scripts/rebuild_bsp_latest_units.py")
        else:
            rc = _run(
                "BSP latest units + shards",
                [py, os.path.join(_APP_DIR, "scripts", "rebuild_bsp_latest_units.py")],
                dry=args.dry_run,
            )
            if rc != 0:
                return rc
            checklist.append("Commit data/published/msy__*.json.gz + data/published/bsp_shards/")

    if not args.skip_gates:
        ready = args.dry_run or _flask_ready(args.base)
        if not ready:
            print(f"\nGates skipped: Flask not ready at {args.base}", file=sys.stderr)
            checklist.append("Gates PENDING — start Flask, then: python scripts/post_import.py --gates-only")
        else:
            if args.dry_run:
                print("\n=== Gate: CP ascending ===\n(dry-run)", flush=True)
                rc = 0
            else:
                print("\n=== Gate: CP ascending ===", flush=True)
                rc = _gate_cp_asc(args.base)
            if rc != 0:
                return rc
            rc = _gate_tag_composites(args.base, dry=args.dry_run)
            if rc != 0:
                return rc
            checklist.append("Quality gates OK (CP asc + tag composites)")

    print("\n========== Ship checklist ==========", flush=True)
    for i, line in enumerate(checklist, 1):
        print(f"  {i}. {line}", flush=True)
    print(
        "  • Push ggen_db_images if new WebPs were staged\n"
        "  • Deploy Railway after app + published data commit\n"
        "  • Live: hard-refresh; spot-check /u CP ▲ and one detail tag row",
        flush=True,
    )
    print("post_import: done.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
