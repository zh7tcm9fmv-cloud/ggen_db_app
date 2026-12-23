import time

import app  # noqa: F401
import meta_synergy_rank as msr

uid = "1001000300"
kwargs = {"lc": "EN", "lb_tier": 3, "def_tier": 3, "rank_mode": "super_crit", "top_pilots": 10, "all_modes": "1"}
g = msr._lookup_bsp_published_group(uid, "EN", kwargs)
rows = ((g.get("rankings") or {}).get("super_crit") or {}).get("pilots") or []
print("loaded_top3", [((p.get("char") or {}).get("id"), p.get("super_crit_dmg"), p.get("normal_dmg"), p.get("crit_rate")) for p in rows[:3]])
uso = next(p for p in rows if str((p.get("char") or {}).get("id")) == "1175000101")
print("loaded_uso", uso.get("super_crit_dmg"), uso.get("normal_dmg"), uso.get("crit_rate"), uso.get("vigor"))

# time pieces
t0 = time.perf_counter()
msr._bsp_relocalize_pilot_chars([dict(p, char=dict(p.get("char") or {})) for p in rows], "TW")
print("reloc_tw_ms", round((time.perf_counter() - t0) * 1000))
t0 = time.perf_counter()
msr._bsp_patch_guaranteed_crit_flags([dict(p) for p in rows], "EN", rank_mode="super_crit")
print("crit_ms", round((time.perf_counter() - t0) * 1000))
