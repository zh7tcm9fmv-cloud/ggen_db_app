#!/usr/bin/env python3
"""Estimate retained RSS of published Top 10 API payload cache."""
import gc
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

import app  # noqa: E402
import meta_synergy_rank as msr  # noqa: E402

try:
    import psutil
    proc = psutil.Process()
except Exception:
    proc = None


def rss():
    if proc is None:
        return None
    return round(proc.memory_info().rss / (1024 * 1024), 1)


def main():
    uids = []
    shard_root = os.path.join(ROOT, "data", "published", "bsp_shards")
    for name in os.listdir(shard_root):
        d = os.path.join(shard_root, name)
        if not os.path.isdir(d):
            continue
        for fn in os.listdir(d):
            if fn.endswith(".json.gz") and fn != "manifest.json.gz":
                uids.append(fn[:-8])
        break
    uids = uids[:12]
    kwargs = {
        "lc": "EN",
        "lb_tier": 3,
        "def_tier": 3,
        "rank_mode": "super_crit",
        "top_pilots": 10,
        "all_modes": "1",
    }
    gc.collect()
    before = rss()
    t0 = time.perf_counter()
    sizes = []
    for uid in uids:
        payload = msr.unit_best_synergy_pilots_payload(uid, kwargs)
        raw = json.dumps(payload, separators=(",", ":"), ensure_ascii=False)
        sizes.append(len(raw))
    build_ms = int((time.perf_counter() - t0) * 1000)
    gc.collect()
    after = rss()
    # Second pass should hit the dict cache.
    t1 = time.perf_counter()
    for uid in uids:
        msr.unit_best_synergy_pilots_payload(uid, kwargs)
    hit_ms = int((time.perf_counter() - t1) * 1000)
    out = {
        "units": len(uids),
        "cache_len": len(msr._unit_best_pilot_api_cache),
        "json_bytes_avg": int(sum(sizes) / max(1, len(sizes))),
        "json_bytes_max": max(sizes) if sizes else 0,
        "rss_before_mb": before,
        "rss_after_mb": after,
        "rss_delta_mb": None if before is None or after is None else round(after - before, 1),
        "rss_per_unit_mb": None if before is None or after is None else round((after - before) / max(1, len(uids)), 2),
        "build_ms": build_ms,
        "cache_hit_ms": hit_ms,
        "source": None,
    }
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
