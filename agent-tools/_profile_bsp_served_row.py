import gzip
import json
import time

import app  # noqa: F401
import meta_synergy_rank as msr

uid = "1001000300"
path = msr._bsp_unit_shard_path(
    msr._bsp_shard_dir_candidates(msr._bsp_published_cache_key("EN", {"lb_tier": 3}))[0],
    uid,
)
with gzip.open(path, "rt", encoding="utf-8") as fh:
    group = json.load(fh)
rows = ((group.get("rankings") or {}).get("super_crit") or {}).get("pilots") or []
print("disk_top3", [((p.get("char") or {}).get("id"), p.get("super_crit_dmg"), p.get("crit_rate"), p.get("normal_dmg")) for p in rows[:3]])

kwargs = {"lc": "EN", "lb_tier": 3, "def_tier": 3, "rank_mode": "super_crit", "top_pilots": 10, "all_modes": "1"}
msr._unit_best_pilot_api_cache.clear()
t0 = time.perf_counter()
payload = msr.unit_best_synergy_pilots_payload(uid, kwargs)
print("payload_ms", round((time.perf_counter() - t0) * 1000))
for p in (payload.get("pilots") or [])[:6]:
    print(
        "served",
        (p.get("char") or {}).get("id"),
        p.get("super_crit_dmg"),
        p.get("crit_dmg"),
        p.get("normal_dmg"),
        p.get("crit_rate"),
        p.get("peak_dmg"),
    )
