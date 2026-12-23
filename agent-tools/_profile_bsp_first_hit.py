"""One-off local profile: first Top 10 build vs published shard."""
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

t1 = time.perf_counter()
g = msr._lookup_bsp_published_group(uid, "EN", kwargs)
print("lookup_group_ms", round((time.perf_counter() - t1) * 1000), "has", bool(g))

row = g
if g and g.get("rankings_by_tier"):
    row = msr._group_for_def_tier(g, 3) or g


def n(block, mode="super_crit"):
    if not isinstance(block, dict):
        return 0
    inner = block.get(mode) if isinstance(block.get(mode), dict) else block
    if isinstance(inner, dict):
        return len(inner.get("pilots") or [])
    return 0


print("rows_main", n(row.get("rankings")))
print("rows_no_ur", n(row.get("rankings_no_ur")))
print("rows_off", n(row.get("rankings_no_active_skills")))
print("rows_sac", n(row.get("rankings_support_counter")))
print("build_engine", (g or {}).get("build_engine"), "skills_off", (row or {}).get("skills_off_build_engine"))

calls = {"n": 0, "ms": 0.0}
orig = msr._bsp_live_pair_damage


def wrapped(*a, **k):
    t = time.perf_counter()
    out = orig(*a, **k)
    calls["n"] += 1
    calls["ms"] += (time.perf_counter() - t) * 1000
    return out


msr._bsp_live_pair_damage = wrapped

t2 = time.perf_counter()
payload = msr.unit_best_synergy_pilots_payload(uid, kwargs)
print(
    "payload_ms",
    round((time.perf_counter() - t2) * 1000),
    "source",
    payload.get("source"),
    "modes",
    list(payload.get("modes") or []),
    "pilots",
    len(payload.get("pilots") or []),
)
print("pair_damage_calls", calls["n"], "pair_damage_ms", round(calls["ms"]))

top = []
for p in (payload.get("pilots") or [])[:5]:
    top.append(
        (
            (p.get("char") or {}).get("id"),
            p.get("super_crit_dmg") or p.get("peak_dmg"),
            p.get("score"),
        )
    )
print("served_top5", top)

# Published shard top, before resync, for the same unit.
pub = []
rankings = (row.get("rankings") or {}).get("super_crit") or {}
for p in (rankings.get("pilots") or [])[:5]:
    pub.append(
        (
            (p.get("char") or {}).get("id"),
            p.get("super_crit_dmg") or p.get("peak_dmg"),
            p.get("score"),
        )
    )
print("published_top5", pub)
