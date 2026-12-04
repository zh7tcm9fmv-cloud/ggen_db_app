#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build published unit/char dossier *.json.gz for serve-bytes path.

Requires local Flask (wsgi/app) on BASE (default http://127.0.0.1:5000).
Writes: data/published/detail_shards/d1/{unit|character}/{LANG}/{id}.json.gz

Usage:
  python scripts/build_detail_shards.py --langs EN,TW,JA --units 48 --chars 32
  python scripts/build_detail_shards.py --all-playable --langs EN
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import sys
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAG = "d1"
OUT = os.path.join(ROOT, "data", "published", "detail_shards", TAG)


def fetch_gzip(url: str, timeout: float = 120.0) -> bytes:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "ggen-detail-shard-builder/1",
            "Accept": "application/json",
            "Accept-Encoding": "gzip",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read()
        enc = (r.headers.get("Content-Encoding") or "").lower()
        if "gzip" in enc:
            return raw
        return gzip.compress(raw, compresslevel=5)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=os.environ.get("GGEN_BASE", "http://127.0.0.1:5000"))
    ap.add_argument("--langs", default="EN,TW,JA")
    ap.add_argument("--units", type=int, default=48, help="Top rarity units per lang (0=skip)")
    ap.add_argument("--chars", type=int, default=32, help="Top rarity chars per lang (0=skip)")
    ap.add_argument("--all-playable", action="store_true", help="All playable ids (slow)")
    ap.add_argument("--sleep", type=float, default=0.03)
    args = ap.parse_args()
    langs = [x.strip().upper() for x in args.langs.split(",") if x.strip()]
    langs = [("JA" if x == "JP" else x) for x in langs]

    # Resolve ids via live browse lists (rarity desc first page / bulk).
    def top_ids(kind: str, n: int, lang: str) -> list[str]:
        if n <= 0:
            return []
        if kind == "unit":
            path = f"/api/units?lang={lang}&page=1&per_page={max(n, 50)}&sort=rarity&dir=desc"
        else:
            path = f"/api/characters?lang={lang}&page=1&per_page={max(n, 50)}&sort=rarity&dir=desc"
        req = urllib.request.Request(
            args.base.rstrip("/") + path,
            headers={"User-Agent": "ggen-detail-shard-builder/1", "Accept": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=120) as r:
            data = json.loads(r.read().decode("utf-8"))
        rows = data.get("rows") or data.get("items") or []
        out = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            i = str(row.get("id") or "").strip()
            if i and i not in out:
                out.append(i)
            if len(out) >= n:
                break
        return out

    built = 0
    failed = 0
    for lang in langs:
        u_n = 99999 if args.all_playable else args.units
        c_n = 99999 if args.all_playable else args.chars
        try:
            unit_ids = top_ids("unit", u_n, lang)
            char_ids = top_ids("character", c_n, lang)
        except Exception as e:
            print(f"list fetch failed ({lang}): {e}", flush=True)
            return 1
        if args.all_playable:
            # Walk pages until short page.
            unit_ids = []
            char_ids = []
            for kind, bucket in (("unit", unit_ids), ("character", char_ids)):
                page = 1
                while True:
                    if kind == "unit":
                        path = f"/api/units?lang={lang}&page={page}&per_page=100&sort=rarity&dir=desc"
                    else:
                        path = f"/api/characters?lang={lang}&page={page}&per_page=100&sort=rarity&dir=desc"
                    req = urllib.request.Request(
                        args.base.rstrip("/") + path,
                        headers={"User-Agent": "ggen-detail-shard-builder/1"},
                    )
                    with urllib.request.urlopen(req, timeout=120) as r:
                        data = json.loads(r.read().decode("utf-8"))
                    rows = data.get("rows") or []
                    if not rows:
                        break
                    for row in rows:
                        i = str((row or {}).get("id") or "").strip()
                        if i and i not in bucket:
                            bucket.append(i)
                    if len(rows) < 100:
                        break
                    page += 1
                    time.sleep(args.sleep)

        jobs = [("unit", uid) for uid in unit_ids] + [("character", cid) for cid in char_ids]
        print(f"{lang}: {len(unit_ids)} units, {len(char_ids)} chars", flush=True)
        for kind, eid in jobs:
            dest_dir = os.path.join(OUT, kind, lang)
            os.makedirs(dest_dir, exist_ok=True)
            dest = os.path.join(dest_dir, f"{eid}.json.gz")
            if os.path.isfile(dest) and os.path.getsize(dest) > 64:
                continue
            if kind == "unit":
                url = f"{args.base.rstrip('/')}/api/unit/{eid}?lang={lang}"
            else:
                url = f"{args.base.rstrip('/')}/api/character/{eid}?lang={lang}"
            try:
                gz = fetch_gzip(url)
                tmp = dest + ".tmp"
                with open(tmp, "wb") as f:
                    f.write(gz)
                os.replace(tmp, dest)
                built += 1
                if built % 25 == 0:
                    print(f"  built {built}…", flush=True)
            except Exception as e:
                failed += 1
                print(f"  fail {kind}/{lang}/{eid}: {e}", flush=True)
            time.sleep(args.sleep)

    print(f"done: built={built} failed={failed} out={OUT}", flush=True)
    return 0 if failed == 0 else 2


if __name__ == "__main__":
    sys.exit(main())
