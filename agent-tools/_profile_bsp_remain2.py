import time

import app  # noqa: F401
import meta_synergy_rank as msr

uid = "1001000300"
kwargs = {
    "lc": "EN",
    "lb_tier": 3,
    "def_tier": 3,
    "rank_mode": "super_crit",
    "top_pilots": 10,
    "all_modes": "1",
}
names = [
    "_lookup_bsp_published_group",
    "_normalize_group_for_mode",
    "_bsp_dc_variant_pilots",
    "_annotate_support_counter_atk_pct",
    "_bsp_cross_fill_dmg_from_store",
    "_bsp_pilots_response",
]
stats = {n: [0.0, 0] for n in names}
for name in names:
    orig = getattr(msr, name)

    def wrap(orig=orig, name=name):
        def inner(*a, **k):
            t = time.perf_counter()
            out = orig(*a, **k)
            stats[name][0] += (time.perf_counter() - t) * 1000
            stats[name][1] += 1
            return out
        return inner

    setattr(msr, name, wrap())

msr._unit_best_pilot_api_cache.clear()
t0 = time.perf_counter()
msr.unit_best_synergy_pilots_payload(uid, kwargs)
print("payload_ms", round((time.perf_counter() - t0) * 1000))
for name, (ms, n) in stats.items():
    print(name, round(ms), "calls", n)
