"""Check refreshed BSP shards against the current pair formula and serve path."""
import gzip
import json
import os
import time

import app  # noqa: F401
import meta_synergy_rank as msr

SHARD_DIR = os.path.join(
    "data", "published", "bsp_shards", "msy__v20_bsp_dc_EN_lb3_tp20_du0_dc0"
)
UNITS = ("1001000300", "1001000150", "1510000100", "1850001500", "1370005900")


def load_shard(uid):
    path = os.path.join(SHARD_DIR, uid + ".json.gz")
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        return json.load(fh)


def mode_rows(group, key, mode="super_crit"):
    block = group.get(key) or {}
    inner = block.get(mode) if isinstance(block.get(mode), dict) else block
    if isinstance(inner, dict):
        return inner.get("pilots") or []
    return []


def check_unit(uid):
    group = load_shard(uid)
    cache = {}
    mismatches = 0
    checked = 0
    rows = mode_rows(group, "rankings")
    for pilot in rows[:8]:
        cid = msr._app().normalize_id((pilot.get("char") or {}).get("id"))
        stored = int(pilot.get("super_crit_dmg") or pilot.get("peak_dmg") or 0)
        dmg = msr._bsp_live_pair_damage(
            uid, cid, "EN", 3, "super_crit", active_skills=True, cache=cache
        )
        live = int((dmg or {}).get("super_crit_dmg") or (dmg or {}).get("peak_dmg") or 0)
        checked += 1
        if live and stored != live:
            mismatches += 1
            print(
                "  mismatch",
                uid,
                cid,
                (pilot.get("char") or {}).get("name"),
                "stored",
                stored,
                "live",
                live,
            )
    sac = mode_rows(group, "rankings_support_counter")
    sac_note = "none"
    if sac:
        row = sac[0]
        cid = msr._app().normalize_id((row.get("char") or {}).get("id"))
        stored = int(row.get("super_crit_dmg") or row.get("peak_dmg") or 0)
        dmg = msr._bsp_live_pair_damage(
            uid, cid, "EN", 3, "super_crit", active_skills=True, cache=cache
        )
        plain = int((dmg or {}).get("super_crit_dmg") or (dmg or {}).get("peak_dmg") or 0)
        sac_note = f"top={stored} plain={plain} flag={bool(row.get('support_counter_atk'))}"
    top = [
        (
            (p.get("char") or {}).get("name"),
            (p.get("char") or {}).get("id"),
            p.get("super_crit_dmg"),
        )
        for p in rows[:3]
    ]
    print(uid, "checked", checked, "mismatches", mismatches, "top", top, "sac", sac_note)
    return mismatches


def main():
    bad = 0
    for uid in UNITS:
        bad += check_unit(uid)
    kwargs = {
        "lc": "EN",
        "lb_tier": 3,
        "def_tier": 3,
        "rank_mode": "super_crit",
        "top_pilots": 10,
        "all_modes": "1",
    }
    for uid in ("1001000300", "1001000150", "1510000100"):
        msr._unit_best_pilot_api_cache.clear()
        t0 = time.perf_counter()
        payload = msr.unit_best_synergy_pilots_payload(uid, kwargs)
        ms = round((time.perf_counter() - t0) * 1000)
        top = [
            ((p.get("char") or {}).get("name"), p.get("super_crit_dmg"))
            for p in (payload.get("pilots") or [])[:3]
        ]
        print("serve", uid, "ms", ms, "source", payload.get("source"), "top", top)
        t0 = time.perf_counter()
        msr.unit_best_synergy_pilots_payload(uid, kwargs)
        print("  repeat_ms", round((time.perf_counter() - t0) * 1000))
    print("formula_mismatches", bad)
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
