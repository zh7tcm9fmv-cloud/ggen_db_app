# -*- coding: utf-8 -*-
"""Rough local RSS baseline contributors (proxy for live shape)."""
from __future__ import annotations

import os
import sys
import tracemalloc

os.environ.setdefault("PYTHONIOENCODING", "utf-8")


def _mb(n: int) -> float:
    return n / (1024.0 * 1024.0)


def main() -> None:
    tracemalloc.start()
    import app as A  # noqa: WPS433
    import meta_synergy_rank as msy  # noqa: WPS433

    cur, peak = tracemalloc.get_traced_memory()
    print(f"tracemalloc after import: current={_mb(cur):.1f} MB peak={_mb(peak):.1f} MB")

    try:
        import psutil  # type: ignore

        p = psutil.Process()
        print(f"psutil RSS: {_mb(p.memory_info().rss):.1f} MB")
    except Exception as e:
        print(f"psutil skip: {e}")

    def rough(obj, label: str) -> None:
        try:
            import pickle

            b = len(pickle.dumps(obj, protocol=pickle.HIGHEST_PROTOCOL))
            n = len(obj) if hasattr(obj, "__len__") else "?"
            print(f"{label}: n={n} pickle~{_mb(b):.1f} MB")
        except Exception as e:
            print(f"{label}: fail {type(e).__name__}: {e}")

    for name in (
        "unit_info_map",
        "char_info_map",
        "unit_stat_map",
        "char_stat_map",
        "supporter_info_map",
        "abil_link_map",
        "trait_data_map",
        "weapon_data_map",
        "CHAR_BROWSE_LIST_ROW_CACHE",
    ):
        obj = getattr(A, name, None)
        if obj is None:
            print(f"{name}: MISSING")
        else:
            rough(obj, name)

    for lc in ("EN", "JA", "TW", "HK"):
        try:
            ld = A.get_lang_data(lc)
            rough(ld, f"lang_data[{lc}]")
        except Exception as e:
            print(f"lang_data[{lc}]: {e}")

    # BSP published memory
    try:
        ck = msy._bsp_published_cache_key("EN", {"lb_tier": 3, "top_pilots": 10})
        disk = msy._load_bsp_published_cache(ck, use_memory=True)
        if isinstance(disk, dict):
            rough(disk, "bsp_published_EN_lb3")
            print(f"  groups/units hint: keys={list(disk)[:12]}")
    except Exception as e:
        print(f"bsp published: {e}")

    print(
        "msy pair",
        len(msy._char_pair_cache),
        "wpn",
        len(msy._unit_weapon_cache),
        "bsp_lru",
        len(msy._BSP_GROUP_LRU),
    )
    print(
        "thresholds: pressure RSS>=1250 mid>=1100 | MaxCP shed~1650 | rpm mid>=80 pressure>=180"
    )


if __name__ == "__main__":
    main()
