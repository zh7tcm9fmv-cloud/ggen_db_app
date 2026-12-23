#!/usr/bin/env python3
"""Refresh stored BSP shard damages to the current formula.

Published Top 10 used to recompute every stored pair on the first request.
That kept rankings current and stalled the only worker. This rewrites the
shipped shard damages offline so the request path can serve them directly.

Support Attack/Counter boards are left unchanged: those rows already carry
calculator SAC scores, and a plain pair recompute would drop that bonus.

  python scripts/refresh_bsp_shard_damages.py
  python scripts/refresh_bsp_shard_damages.py --unit 1001000300
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import app  # noqa: E402,F401
import meta_synergy_rank as msr  # noqa: E402


def _mode_rows(block, mode):
    if not isinstance(block, dict):
        return None
    inner = block.get(mode)
    if isinstance(inner, dict) and isinstance(inner.get("pilots"), list):
        return inner
    return None


def _refresh_rows(uid, rows, mode, *, active_skills, cache):
    changed = 0
    out = []
    for pilot in rows or []:
        if not isinstance(pilot, dict):
            out.append(pilot)
            continue
        row = dict(pilot)
        char = row.get("char")
        if isinstance(char, dict):
            row["char"] = dict(char)
        if row.get("support_counter_atk"):
            out.append(row)
            continue
        cid = msr._app().normalize_id((row.get("char") or {}).get("id"))
        if not cid:
            out.append(row)
            continue
        before = int(row.get("super_crit_dmg") or row.get("peak_dmg") or 0)
        dmg = msr._bsp_live_pair_damage(
            uid,
            cid,
            "EN",
            3,
            mode,
            active_skills=active_skills,
            cache=cache,
        )
        msr._bsp_merge_live_damage(row, dmg, mode)
        after = int(row.get("super_crit_dmg") or row.get("peak_dmg") or 0)
        if after != before:
            changed += 1
        out.append(row)
    out.sort(
        key=lambda p: (
            -msr._bsp_pilot_sort_damage(p, mode) if isinstance(p, dict) else 0,
            str(((p.get("char") or {}).get("id") if isinstance(p, dict) else "") or ""),
        )
    )
    for i, pilot in enumerate(out):
        if isinstance(pilot, dict):
            pilot["rank"] = i + 1
    return out, changed


def refresh_group(group):
    uid = msr._app().normalize_id((group.get("unit") or {}).get("id"))
    cache = {}
    changed = 0
    for key, block in list(group.items()):
        if not str(key).startswith("rankings"):
            continue
        if "support_counter" in str(key):
            continue
        if not isinstance(block, dict):
            continue
        skills_on = "no_active_skills" not in str(key)
        for mode in ("super_crit", "crit", "normal"):
            inner = _mode_rows(block, mode)
            if inner is None:
                continue
            rows, n = _refresh_rows(
                uid, inner.get("pilots") or [], mode, active_skills=skills_on, cache=cache
            )
            inner["pilots"] = rows
            if rows:
                inner["max_damage"] = msr._bsp_pilot_sort_damage(rows[0], mode)
            changed += n
    main = ((group.get("rankings") or {}).get("super_crit") or {}).get("pilots") or []
    if main:
        group["pilots"] = list(main)
        group["max_damage"] = msr._bsp_pilot_sort_damage(main[0], "super_crit")
    return changed


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--unit", action="append", default=[])
    parser.add_argument(
        "--sync-monolith-only",
        action="store_true",
        help="Rewrite the published monolith and shard manifest from the current shards.",
    )
    args = parser.parse_args()
    cache_key = msr._bsp_published_cache_key("EN", {"lb_tier": 3, "top_pilots": 20})
    shard_dir = msr._bsp_shard_dir_candidates(cache_key)[0]
    if not os.path.isdir(shard_dir):
        print("missing shard dir", shard_dir)
        return 1
    if args.sync_monolith_only:
        return sync_monolith_from_shards(cache_key, shard_dir)
    only = {msr._app().normalize_id(u) for u in args.unit}
    names = sorted(
        name[:-8]
        for name in os.listdir(shard_dir)
        if name.endswith(".json.gz") and name != "manifest.json"
    )
    if only:
        names = [uid for uid in names if uid in only]
    t0 = time.perf_counter()
    changed_units = 0
    changed_rows = 0
    for i, uid in enumerate(names, 1):
        path = msr._bsp_unit_shard_path(shard_dir, uid)
        with gzip.open(path, "rt", encoding="utf-8") as fh:
            group = json.load(fh)
        n = refresh_group(group)
        if n:
            changed_units += 1
            changed_rows += n
            tmp = path + ".tmp"
            with gzip.open(tmp, "wt", encoding="utf-8") as fh:
                json.dump(group, fh, ensure_ascii=False, separators=(",", ":"))
            os.replace(tmp, path)
        if i % 25 == 0 or i == len(names):
            print(
                f"{i}/{len(names)} units, changed_units={changed_units}, "
                f"changed_rows={changed_rows}, {time.perf_counter() - t0:.0f}s",
                flush=True,
            )
    print("done", changed_units, "units", changed_rows, "rows")
    if not only:
        return sync_monolith_from_shards(cache_key, shard_dir)
    return 0


def sync_monolith_from_shards(cache_key, shard_dir):
    """Keep the fallback monolith and shard size check aligned with refreshed shards.

    Runtime serves shards only while manifest source_size matches the monolith.
    A later `build_bsp_shards.py` also extracts shards from this monolith, so a
    stale catalog would put the old damages back.
    """
    path = msr._msy_published_path(cache_key)
    if not os.path.isfile(path):
        print("missing monolith", path)
        return 1
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        payload = json.load(fh)
    groups = payload.get("groups") or []
    replaced = 0
    missing = 0
    for i, group in enumerate(groups):
        uid = msr._app().normalize_id((group.get("unit") or {}).get("id"))
        shard_path = msr._bsp_unit_shard_path(shard_dir, uid)
        if not uid or not os.path.isfile(shard_path):
            missing += 1
            continue
        with gzip.open(shard_path, "rt", encoding="utf-8") as fh:
            groups[i] = json.load(fh)
        replaced += 1
    payload["groups"] = groups
    msr._msy_gzip_json_atomic_write(path, payload)
    st = os.stat(path)
    man_path = msr._bsp_shard_manifest_path(shard_dir)
    with open(man_path, "r", encoding="utf-8") as fh:
        manifest = json.load(fh)
    manifest["source_size"] = int(st.st_size)
    manifest["source_mtime_ns"] = int(getattr(st, "st_mtime_ns", int(st.st_mtime * 1e9)))
    manifest["source_basename"] = os.path.basename(path)
    tmp = man_path + f".{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, man_path)
    print(
        "monolith synced",
        replaced,
        "units, missing_shards",
        missing,
        "size",
        st.st_size,
    )
    _sync_local_persistent_copy(cache_key, path, shard_dir)
    return 0 if missing == 0 else 1


def _sync_local_persistent_copy(cache_key, published_path, published_shard_dir):
    """Local Flask prefers a persistent BSP extract when one already exists."""
    pers_path = msr._msy_disk_path(cache_key)
    if not os.path.isfile(pers_path):
        return
    import shutil

    shutil.copy2(published_path, pers_path)
    pers_shards = msr._bsp_runtime_shard_dir(cache_key)
    if os.path.isdir(pers_shards):
        for name in os.listdir(published_shard_dir):
            src = os.path.join(published_shard_dir, name)
            if os.path.isfile(src):
                shutil.copy2(src, os.path.join(pers_shards, name))
    st = os.stat(pers_path)
    man_path = msr._bsp_shard_manifest_path(pers_shards)
    if os.path.isfile(man_path):
        with open(man_path, "r", encoding="utf-8") as fh:
            manifest = json.load(fh)
        manifest["source_size"] = int(st.st_size)
        manifest["source_mtime_ns"] = int(getattr(st, "st_mtime_ns", int(st.st_mtime * 1e9)))
        tmp = man_path + f".{os.getpid()}.tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, ensure_ascii=False, separators=(",", ":"))
        os.replace(tmp, man_path)
    print("persistent copy synced", pers_path, "size", st.st_size)


if __name__ == "__main__":
    raise SystemExit(main())
