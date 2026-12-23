import app  # noqa: F401
import meta_synergy_rank as msr

uid = "1001000300"
cid = "1175000101"
for tier in (1, 2, 3, 4):
    dmg = msr.compute_pair_damage(
        uid, cid, "EN", lb_tier=3, vigor="super", def_tier=tier, active_skills=True
    )
    print("tier", tier, "python", None if not dmg else dmg.get("super_crit_dmg"), "normal", None if not dmg else dmg.get("normal_dmg"))

g = msr._lookup_bsp_published_group(uid, "EN", {"lc": "EN", "lb_tier": 3, "def_tier": 3})
print("rankings_by_tier", bool(g.get("rankings_by_tier")), "keys", [k for k in g.keys() if "tier" in k or k == "rankings"][:12])
