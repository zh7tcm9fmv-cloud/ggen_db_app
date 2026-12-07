#!/usr/bin/env python3
"""Rebuild published caches after a MasterData import.

Runs (in order):
  1. Official gacha drop-rate JSON → data/published/official_gasha/
  2. Ko-fi promo Popup avatars → static/js/kofi_donate_promo.js
  3. Investment Priority (/ip) board → data/published/sp_investment_v1.json
  4. Coverage gate (eligible catalog vs published /ip)
  5. Character CP dossier parse gate (DEF/ATK abbreviations etc.)
  6. Develop ogk board scales → data/published/ogk_board_scales.json
     (first-paint hint; /develop also remeasures in the browser so misses self-heal)

Usage (from ggen_db_app):
  python scripts/refresh_published_after_master.py
  python scripts/refresh_published_after_master.py --skip-gasha
  python scripts/refresh_published_after_master.py --skip-popup
  python scripts/refresh_published_after_master.py --skip-spi
  python scripts/refresh_published_after_master.py --skip-cp-parse
  python scripts/refresh_published_after_master.py --skip-ogk-scales

Typical full post-import workflow (What's New baseline + published caches):
  python scripts/refresh_whats_new_snapshot.py --publish
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys

_APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _run_step(label: str, script_name: str, extra_args=None) -> int:
    path = os.path.join(_APP_DIR, 'scripts', script_name)
    cmd = [sys.executable, path] + list(extra_args or [])
    print(f'\n=== {label} ===', flush=True)
    print(' '.join(cmd), flush=True)
    return subprocess.call(cmd, cwd=_APP_DIR)


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

    ap = argparse.ArgumentParser(description='Rebuild /ip + gacha drop % + Ko-fi Popup promo list.')
    ap.add_argument('--skip-gasha', action='store_true', help='Skip official gasha proportion sync.')
    ap.add_argument(
        '--skip-popup',
        action='store_true',
        help='Skip Ko-fi promo Popup avatar sync (kofi_donate_promo.js).',
    )
    ap.add_argument('--skip-spi', action='store_true', help='Skip Investment Priority (/ip) rebuild.')
    ap.add_argument('--skip-coverage', action='store_true', help='Skip SPI coverage check.')
    ap.add_argument(
        '--skip-cp-parse',
        action='store_true',
        help='Skip character CP dossier parse coverage (DEF abbreviations etc.).',
    )
    ap.add_argument(
        '--skip-ogk-scales',
        action='store_true',
        help='Skip develop ogk board scale rebuild (ogk_board_scales.json).',
    )
    ap.add_argument(
        '--with-matrix',
        action='store_true',
        help='Also rebuild /tm+/dm published boards (requires local Flask on :5000).',
    )
    args = ap.parse_args()

    os.environ.setdefault('GGEN_TIER_USE_BUNDLED_EN', '1')

    if not args.skip_gasha:
        rc = _run_step(
            'Sync official gacha drop rates',
            'sync_official_gasha_proportions.py',
        )
        if rc != 0:
            print('Gasha sync failed.', file=sys.stderr)
            return rc

    if not args.skip_popup:
        rc = _run_step(
            'Sync Ko-fi promo Popup avatars',
            'sync_kofi_promo_popup_avatars.py',
        )
        if rc != 0:
            print('Popup avatar sync failed.', file=sys.stderr)
            return rc

    if not args.skip_spi:
        rc = _run_step(
            'Rebuild Investment Priority (/ip)',
            'build_sp_investment_rankings.py',
        )
        if rc != 0:
            print('SPI rebuild failed.', file=sys.stderr)
            return rc

    if not args.skip_spi and not args.skip_coverage:
        rc = _run_step(
            'Verify /ip coverage',
            'check_sp_investment_coverage.py',
        )
        if rc != 0:
            return rc

    if not args.skip_cp_parse:
        rc = _run_step(
            'Verify character CP dossier parse (DEF etc.)',
            'check_char_cp_stat_parse.py',
        )
        if rc != 0:
            print(
                'CP parse coverage failed — discrepancy: dossier wording may not match '
                'extract_stat_percent_char (silent missing DEF/ATK etc.). Fix parser before ship.',
                file=sys.stderr,
            )
            return rc

    if not args.skip_ogk_scales:
        rc = _run_step(
            'Rebuild /develop ogk board scales',
            'build_ogk_board_scales.py',
        )
        if rc != 0:
            print(
                'ogk board scale rebuild failed — /develop client still remeasures, '
                'but commit published scales when local ogk checkout is available.',
                file=sys.stderr,
            )
            return rc

    if args.with_matrix:
        rc = _run_step(
            'Publish /tm+/dm matrix boards (needs Flask :5000)',
            'build_matrix_boards.py',
        )
        if rc != 0:
            print('Matrix board publish failed (is local Flask running?).', file=sys.stderr)
            return rc

    print('\nPublished cache refresh complete.', flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
