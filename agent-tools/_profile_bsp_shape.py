"""Break down Top 10 serve cost with and without live resync."""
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

g = msr._lookup_bsp_published_group(uid, "EN", kwargs)
row = msr._group_for_def_tier(g, 3) if g.get("rankings_by_tier") else g
pub = ((row.get("rankings") or {}).get("super_crit") or {}).get("pilots") or []
print("published_count", len(pub))
print(
    "published_top8",
    [
        ((p.get("char") or {}).get("id"), p.get("super_crit_dmg"), p.get("peak_dmg"), p.get("score"))
        for p in pub[:8]
    ],
)

# Time cheap helpers on published rows.
rows = [dict(p) for p in pub]
t0 = time.perf_counter()
msr._bsp_relocalize_pilot_chars(rows, "EN")
print("relocalize_ms", round((time.perf_counter() - t0) * 1000))

t0 = time.perf_counter()
msr._bsp_patch_guaranteed_crit_flags(rows, "EN", rank_mode="super_crit")
print("crit_flags_ms", round((time.perf_counter() - t0) * 1000))

# Full payload, resync off, with helper timers.
orig_reloc = msr._bsp_relocalize_pilot_chars
orig_crit = msr._bsp_patch_guaranteed_crit_flags
orig_sync = msr._bsp_resync_pilot_rows
stats = {"reloc": 0.0, "crit": 0.0, "sync": 0.0, "reloc_n": 0, "crit_n": 0}


def reloc(pilots, lc):
    t = time.perf_counter()
    out = orig_reloc(pilots, lc)
    stats["reloc"] += (time.perf_counter() - t) * 1000
    stats["reloc_n"] += 1
    return out


def crit(pilots, lc, rank_mode=None, allow_skill_crit=True):
    t = time.perf_counter()
    out = orig_crit(pilots, lc, rank_mode=rank_mode, allow_skill_crit=allow_skill_crit)
    stats["crit"] += (time.perf_counter() - t) * 1000
    stats["crit_n"] += 1
    return out


def sync(uid, rows, lc, def_tier, rank_mode, *, active_skills=True, cache=None):
    t = time.perf_counter()
    out = rows
    stats["sync"] += (time.perf_counter() - t) * 1000
    return out


msr._bsp_relocalize_pilot_chars = reloc
msr._bsp_patch_guaranteed_crit_flags = crit
msr._bsp_resync_pilot_rows = sync
msr._unit_best_pilot_api_cache.clear()
t0 = time.perf_counter()
payload = msr.unit_best_synergy_pilots_payload(uid, kwargs)
print("no_resync_payload_ms", round((time.perf_counter() - t0) * 1000))
print("reloc_ms", round(stats["reloc"]), "calls", stats["reloc_n"])
print("crit_ms", round(stats["crit"]), "calls", stats["crit_n"])
print(
    "served_top8",
    [
        (
            (p.get("char") or {}).get("id"),
            p.get("super_crit_dmg"),
            p.get("peak_dmg"),
            p.get("score"),
        )
        for p in (payload.get("pilots") or [])[:8]
    ],
)

# Single mode only.
msr._unit_best_pilot_api_cache.clear()
one = dict(kwargs)
one["all_modes"] = "0"
t0 = time.perf_counter()
payload = msr.unit_best_synergy_pilots_payload(uid, one)
print("no_resync_one_mode_ms", round((time.perf_counter() - t0) * 1000), "modes", bool(payload.get("modes")))
