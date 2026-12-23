#!/usr/bin/env python3
import gc
import os
import sys
import tracemalloc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

import app  # noqa: F401,E402
import meta_synergy_rank as msr  # noqa: E402


def main():
    shard_dir = None
    root = os.path.join(ROOT, "data", "published", "bsp_shards")
    for name in os.listdir(root):
        d = os.path.join(root, name)
        if os.path.isdir(d):
            shard_dir = d
            break
    uids = [fn[:-8] for fn in os.listdir(shard_dir) if fn.endswith(".json.gz")][:16]
    kwargs = {
        "lc": "EN",
        "lb_tier": 3,
        "def_tier": 3,
        "rank_mode": "super_crit",
        "top_pilots": 10,
        "all_modes": "1",
    }
    gc.collect()
    tracemalloc.start()
    before = tracemalloc.take_snapshot()
    for uid in uids:
        msr.unit_best_synergy_pilots_payload(uid, kwargs)
    gc.collect()
    after = tracemalloc.take_snapshot()
    stats = after.compare_to(before, "lineno")
    grown = sum(s.size_diff for s in stats if s.size_diff > 0)
    current, peak = tracemalloc.get_traced_memory()
    print(
        {
            "units": len(uids),
            "cache_len": len(msr._unit_best_pilot_api_cache),
            "traced_growth_mb": round(grown / (1024 * 1024), 2),
            "per_unit_mb": round((grown / max(1, len(uids))) / (1024 * 1024), 2),
            "traced_current_mb": round(current / (1024 * 1024), 2),
            "peak_mb": round(peak / (1024 * 1024), 2),
        }
    )


if __name__ == "__main__":
    main()
