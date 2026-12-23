"""Compare published Top 10 vs Python resync, and time serve without resync."""
import time

import app  # noqa: F401
import meta_synergy_rank as msr

UNITS = ["1001000300", "1001000150", "1604000150"]
kwargs = {
    "lc": "EN",
    "lb_tier": 3,
    "def_tier": 3,
    "rank_mode": "super_crit",
    "top_pilots": 10,
    "all_modes": "1",
}


def top_ids(rows, n=5):
    out = []
    for p in (rows or [])[:n]:
        out.append(
            (
                (p.get("char") or {}).get("id"),
                p.get("super_crit_dmg") or p.get("peak_dmg"),
            )
        )
    return out


# Baseline with current resync.
for uid in UNITS:
    msr._unit_best_pilot_api_cache.clear()
    t0 = time.perf_counter()
    payload = msr.unit_best_synergy_pilots_payload(uid, kwargs)
    ms = round((time.perf_counter() - t0) * 1000)
    g = msr._lookup_bsp_published_group(uid, "EN", kwargs)
    row = g
    if g and g.get("rankings_by_tier"):
        row = msr._group_for_def_tier(g, 3) or g
    pub = ((row.get("rankings") or {}).get("super_crit") or {}).get("pilots") or []
    print("RESYNC", uid, "ms", ms, "served", top_ids(payload.get("pilots")))
    print("  published", top_ids(pub))

# Same serve path, published numbers kept.
orig = msr._bsp_resync_pilot_rows


def passthrough(uid, rows, lc, def_tier, rank_mode, *, active_skills=True, cache=None):
    return rows


msr._bsp_resync_pilot_rows = passthrough
for uid in UNITS:
    msr._unit_best_pilot_api_cache.clear()
    t0 = time.perf_counter()
    payload = msr.unit_best_synergy_pilots_payload(uid, kwargs)
    ms = round((time.perf_counter() - t0) * 1000)
    print("NO_RESYNC", uid, "ms", ms, "served", top_ids(payload.get("pilots")))

msr._bsp_resync_pilot_rows = orig
