"""Why published Top 10 damage differs from request-time Python resync."""
import time

import app  # noqa: F401
import meta_synergy_rank as msr

uid = "1001000300"
cid = "1175000101"
kwargs = {"lc": "EN", "lb_tier": 3, "def_tier": 3, "rank_mode": "super_crit", "top_pilots": 10}

g = msr._lookup_bsp_published_group(uid, "EN", kwargs)
row = msr._group_for_def_tier(g, 3) if g.get("rankings_by_tier") else g
pub = ((row.get("rankings") or {}).get("super_crit") or {}).get("pilots") or []
hit = None
for p in pub:
    if str((p.get("char") or {}).get("id")) == cid:
        hit = p
        break
print("published_row_found", bool(hit))
if hit:
    keys = [
        "super_crit_dmg",
        "crit_dmg",
        "peak_dmg",
        "normal_dmg",
        "score",
        "crit_rate",
        "guaranteed_crit",
        "vigor",
        "vigor_dmg_pct",
        "active_skills_on",
        "pep_on",
        "cp_on",
    ]
    print("published_fields", {k: hit.get(k) for k in keys})

t0 = time.perf_counter()
dmg = msr.compute_pair_damage(uid, cid, "EN", lb_tier=3, vigor="super", def_tier=3, active_skills=True)
print("python_super_ms", round((time.perf_counter() - t0) * 1000))
if isinstance(dmg, dict):
    print(
        "python_fields",
        {
            k: dmg.get(k)
            for k in (
                "super_crit_dmg",
                "crit_dmg",
                "peak_dmg",
                "normal_dmg",
                "expected_dmg",
                "crit_rate",
            )
        },
    )
else:
    print("python_dmg", dmg)

# brief cost
t0 = time.perf_counter()
for _ in range(20):
    msr._entity_brief_char(cid, "EN")
print("brief_20_ms", round((time.perf_counter() - t0) * 1000))

t0 = time.perf_counter()
for p in pub:
    msr._entity_brief_char((p.get("char") or {}).get("id"), "EN")
print("brief_published_store_ms", round((time.perf_counter() - t0) * 1000), "n", len(pub))
