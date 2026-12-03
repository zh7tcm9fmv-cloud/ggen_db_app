#!/usr/bin/env python3
"""Precompute browse/ranking Combat Power for /c /u list columns.

Writes data/published/browse_cp_v1.json so list APIs can dict-lookup instead of
live ms_panel.vu/vc on every row (Phase 3).

Prefer a running local Flask (:5000) — uses list APIs (already include CP).
Fallback: import app + ms_panel.

  python scripts/build_browse_cp_catalog.py
  python scripts/build_browse_cp_catalog.py --base http://127.0.0.1:5000
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'data' / 'published' / 'browse_cp_v1.json'


def _get_json(url, timeout=180):
    req = urllib.request.Request(url, headers={'User-Agent': 'ggen-browse-cp-build'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode('utf-8'))


def _via_http(base: str) -> dict:
    base = base.rstrip('/')
    print(f'using live API {base}', flush=True)
    chars_list = _get_json(
        f'{base}/api/characters?lang=EN&page=1&per_page=50000&sort=rarity&dir=desc&ranking_bulk=1'
    )
    chars = {}
    for row in chars_list.get('rows') or []:
        cid = row.get('id')
        if cid is None:
            continue
        try:
            v = int(row.get('CP') or 0)
        except Exception:
            v = 0
        if v > 0:
            chars[str(cid)] = v
    print(f'  chars={len(chars)}', flush=True)

    units = {}
    mode_map = (('normal', 'n'), ('sp', 'sp'), ('ssp', 'ssp'))
    for stat_mode, key in mode_map:
        j = _get_json(
            f'{base}/api/units?lang=EN&page=1&per_page=50000&sort=rarity&dir=desc'
            f'&ranking_bulk=1&stat_mode={stat_mode}'
        )
        n = 0
        for row in j.get('rows') or []:
            uid = row.get('id')
            if uid is None:
                continue
            try:
                v = int(row.get('CP') or 0)
            except Exception:
                v = 0
            if v > 0:
                units.setdefault(str(uid), {})[key] = v
                n += 1
        print(f'  units mode={stat_mode} with_cp={n}', flush=True)
    return {'chars': chars, 'units': units}


def _via_import() -> dict:
    sys.path.insert(0, str(ROOT))
    print('importing app (DB boot)…', flush=True)
    import app  # noqa: E402

    ms = app.ms_panel
    if not getattr(ms, '_ready', False):
        raise RuntimeError('ms_panel not ready')
    chars = {}
    for cid in sorted(app.char_list_playable_ids or [], key=lambda x: str(x)):
        try:
            v = int(ms.vc(int(cid)) or 0)
        except Exception:
            v = 0
        if v > 0:
            chars[str(cid)] = v
    units = {}
    uids = sorted(app.unit_list_playable_ids or [], key=lambda x: str(x))
    for i, uid in enumerate(uids):
        bag = {}
        for key, mode in (('n', 'n'), ('sp', 'sp'), ('ssp', 'ssp')):
            try:
                v = int(app._panel_vu(int(uid), lb=3, mode=mode) or 0)
            except Exception:
                v = 0
            if v > 0:
                bag[key] = v
        if bag:
            units[str(uid)] = bag
        if (i + 1) % 200 == 0 or i + 1 == len(uids):
            print(f'  units {i + 1}/{len(uids)}', flush=True)
    return {'chars': chars, 'units': units}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default='http://127.0.0.1:5000')
    ap.add_argument('--import-app', action='store_true', help='Force in-process app import')
    args = ap.parse_args()
    t0 = time.time()
    data = None
    if not args.import_app:
        try:
            _get_json(args.base.rstrip('/') + '/health', timeout=10)
            data = _via_http(args.base)
        except Exception as e:
            print(f'live API unavailable ({e}); falling back to import', flush=True)
    if data is None:
        data = _via_import()

    payload = {
        'v': 1,
        'generated_at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
        'chars': data['chars'],
        'units': data['units'],
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, separators=(',', ':'), ensure_ascii=False), encoding='utf-8')
    print(
        f'wrote {OUT} chars={len(payload["chars"])} units={len(payload["units"])} '
        f'in {time.time() - t0:.1f}s size={OUT.stat().st_size}',
        flush=True,
    )
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
