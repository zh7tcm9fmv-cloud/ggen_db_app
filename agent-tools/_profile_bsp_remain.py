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
stats = {"crit": 0.0, "crit_n": 0, "reloc": 0.0, "reloc_n": 0, "weapon": 0.0, "weapon_n": 0}
orig_crit = msr._bsp_patch_guaranteed_crit_flags
orig_reloc = msr._bsp_relocalize_pilot_chars
orig_weapon = msr._weapon_info_for_msy


def crit(*a, **k):
    t = time.perf_counter()
    out = orig_crit(*a, **k)
    stats["crit"] += (time.perf_counter() - t) * 1000
    stats["crit_n"] += 1
    return out


def reloc(*a, **k):
    t = time.perf_counter()
    out = orig_reloc(*a, **k)
    stats["reloc"] += (time.perf_counter() - t) * 1000
    stats["reloc_n"] += 1
    return out


def weapon(*a, **k):
    t = time.perf_counter()
    out = orig_weapon(*a, **k)
    stats["weapon"] += (time.perf_counter() - t) * 1000
    stats["weapon_n"] += 1
    return out


msr._bsp_patch_guaranteed_crit_flags = crit
msr._bsp_relocalize_pilot_chars = reloc
msr._weapon_info_for_msy = weapon
msr._unit_best_pilot_api_cache.clear()
t0 = time.perf_counter()
msr.unit_best_synergy_pilots_payload(uid, kwargs)
print("payload_ms", round((time.perf_counter() - t0) * 1000))
print("crit_ms", round(stats["crit"]), "calls", stats["crit_n"])
print("reloc_ms", round(stats["reloc"]), "calls", stats["reloc_n"])
print("weapon_ms", round(stats["weapon"]), "calls", stats["weapon_n"])
