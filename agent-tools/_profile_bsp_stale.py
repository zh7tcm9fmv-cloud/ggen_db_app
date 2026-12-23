"""How far published BSP damages sit from the current Python formula."""
import app  # noqa: F401
import meta_synergy_rank as msr

units = ["1001000300", "1001000150", "1604000150", "1370005900"]
kwargs = {"lc": "EN", "lb_tier": 3, "def_tier": 3}
for uid in units:
    g = msr._lookup_bsp_published_group(uid, "EN", kwargs)
    row = msr._group_for_def_tier(g, 3) if g and g.get("rankings_by_tier") else g
    pilots = ((row.get("rankings") or {}).get("super_crit") or {}).get("pilots") or []
    diffs = []
    for p in pilots[:8]:
        cid = str((p.get("char") or {}).get("id") or "")
        pub = int(p.get("super_crit_dmg") or 0)
        dmg = msr.compute_pair_damage(
            uid, cid, "EN", lb_tier=3, vigor="super", def_tier=3, active_skills=True
        )
        now = int((dmg or {}).get("super_crit_dmg") or 0)
        diffs.append((cid, pub, now, now - pub))
    changed = sum(1 for _c, pub, now, _d in diffs if pub != now)
    print(uid, "checked", len(diffs), "changed", changed)
    for item in diffs:
        print(" ", item)
