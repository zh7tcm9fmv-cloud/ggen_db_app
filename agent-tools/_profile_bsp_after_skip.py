"""Time published Top 10 serve after request-path resync is skipped."""
import time

import app  # noqa: F401
import meta_synergy_rank as msr

kwargs = {
    "lc": "EN",
    "lb_tier": 3,
    "def_tier": 3,
    "rank_mode": "super_crit",
    "top_pilots": 10,
    "all_modes": "1",
}
for uid in ("1001000300", "1001000150"):
    msr._unit_best_pilot_api_cache.clear()
    t0 = time.perf_counter()
    payload = msr.unit_best_synergy_pilots_payload(uid, kwargs)
    ms = round((time.perf_counter() - t0) * 1000)
    top = [
        ((p.get("char") or {}).get("id"), p.get("super_crit_dmg"))
        for p in (payload.get("pilots") or [])[:5]
    ]
    print(uid, "ms", ms, "source", payload.get("source"), "top", top)
    t0 = time.perf_counter()
    msr.unit_best_synergy_pilots_payload(uid, kwargs)
    print("  repeat_ms", round((time.perf_counter() - t0) * 1000))
