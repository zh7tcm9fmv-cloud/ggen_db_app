"""Print live pair damage for Guntank x Uso at each BSP vigor."""
import app  # noqa: F401
import meta_synergy_rank as msr

uid = "1001000300"
cid = "1175000101"
for vigor in ("super", "max", "high", "normal"):
    dmg = msr.compute_pair_damage(
        uid, cid, "EN", lb_tier=3, vigor=vigor, def_tier=3, active_skills=True
    )
    print(
        vigor,
        {
            k: dmg.get(k)
            for k in (
                "normal_dmg",
                "crit_dmg",
                "super_crit_dmg",
                "peak_dmg",
                "crit_rate",
                "guaranteed_crit",
                "expected_dmg",
            )
        },
    )
