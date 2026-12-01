# -*- coding: utf-8 -*-
"""Rank-then-deep Max CP builder.

Same product result class as ms_panel.maxcp_build (2 Free Squads, unique OPs,
leader-matched), but only deep-searches the top-K supporters after a cheap
fused estimate. Also: process LRU cache + GIL yields so browse/health survive
under load / promotion traffic.
"""
from __future__ import annotations

import hashlib
import json
import threading
import time
from collections import OrderedDict
from itertools import combinations
from typing import Any, Callable, Dict, List, Optional, Sequence, Set, Tuple

# Deep-search this many supporters per squad wave (not the full bag).
DEFAULT_TOP_K = 6
# Also deep-search anyone within this fraction of the best estimate.
ESTIMATE_BAND = 0.985
# Tighter windows than stock _maxcp_one_squad (28/12/9) — shortlist already
# picked strong supporters.
FRONT_CHEAP = 14
FRONT_DEEP = 9
ASSEMBLE_N = 7
# Process-local result cache (identical bag re-clicks / double-submit).
_CACHE_LOCK = threading.Lock()
_CACHE: "OrderedDict[str, Tuple[float, dict]]" = OrderedDict()
_CACHE_MAX = 48
_CACHE_TTL_S = 600.0


def bag_fingerprint(
    units: Sequence[Any],
    supporters: Sequence[Any],
    *,
    squads: int = 2,
    catalog_ssp: bool = False,
    exclude_durability: bool = False,
) -> str:
    def urow(e: Any) -> Tuple:
        if isinstance(e, dict):
            return (
                int(e.get("id") or 0),
                int(e.get("lb") if e.get("lb") is not None else 3),
                int(e.get("ult_alt", e.get("alt", e.get("ultAltLv", 0))) or 0),
            )
        return (int(e or 0), 3, 0)

    def srow(e: Any) -> Tuple:
        if isinstance(e, dict):
            return (
                int(e.get("id") or 0),
                int(e.get("lb") if e.get("lb") is not None else 3),
                int(e.get("level") if e.get("level") is not None else 100),
            )
        return (int(e or 0), 3, 100)

    payload = {
        "u": sorted(urow(e) for e in (units or [])),
        "s": sorted(srow(e) for e in (supporters or [])),
        "n": int(squads or 2),
        "c": 1 if catalog_ssp else 0,
        "xd": 1 if exclude_durability else 0,
        "v": 10,  # bump when algorithm changes (v10: SD linked pilots exclusive)
    }
    raw = json.dumps(payload, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:40]


def cache_status() -> dict:
    """Read-only bag-cache snapshot for /health (cheap)."""
    with _CACHE_LOCK:
        return {
            "entries": len(_CACHE),
            "max": int(_CACHE_MAX),
            "ttl_s": float(_CACHE_TTL_S),
        }


def cache_get(fp: str) -> Optional[dict]:
    now = time.time()
    with _CACHE_LOCK:
        hit = _CACHE.get(fp)
        if not hit:
            return None
        ts, data = hit
        if now - ts > _CACHE_TTL_S:
            _CACHE.pop(fp, None)
            return None
        _CACHE.move_to_end(fp)
        try:
            return json.loads(json.dumps(data))
        except Exception:
            return None


def cache_put(fp: str, data: dict) -> None:
    if not fp or not isinstance(data, dict):
        return
    try:
        stored = json.loads(json.dumps(data))
    except Exception:
        return
    with _CACHE_LOCK:
        _CACHE[fp] = (time.time(), stored)
        _CACHE.move_to_end(fp)
        while len(_CACHE) > _CACHE_MAX:
            _CACHE.popitem(last=False)


def _emit(cb: Optional[Callable], payload: Dict[str, Any]) -> None:
    if not cb:
        return
    try:
        cb(payload)
    except Exception:
        pass


def _yield_gil(n: int = 1) -> None:
    # sleep(0) only requeues; a tiny sleep lets other gthreads run /health
    # and lets the NDJSON request thread drain progress events mid-build.
    if n % 3 == 0:
        time.sleep(0.002)
    else:
        time.sleep(0)


# RoleTypeIndex 2 = Durability Type (EN Durability · JA/TW/HK 耐久型).
_ROLE_DURABILITY = 2


def _prep_bag(
    ms: Any,
    unit_entries: Sequence[dict],
    supp_entries: Sequence[dict],
    *,
    exclude_durability: bool = False,
):
    """Mirror maxcp_build prep; returns None if panel not ready."""
    if not getattr(ms, "_ready", False):
        return None
    _i = ms._i
    unit_lb: Dict[int, int] = {}
    ms._unit_alt = {}
    pool: List[Tuple[int, int]] = []
    uinfo = getattr(ms, "_uinfo", {}) or {}
    for e in unit_entries or []:
        uid = _i(e.get("id") if isinstance(e, dict) else e)
        if not uid or uid not in uinfo:
            continue
        info = uinfo[uid]
        main = _i(info.get("MainUnitId"))
        if main and main != uid:
            continue
        if exclude_durability and _i(info.get("RoleTypeIndex")) == _ROLE_DURABILITY:
            continue
        is_ult = ms._is_ult_unit(uid, info)
        lb = _i(e.get("lb"), 3) if isinstance(e, dict) else 3
        if is_ult:
            lb = 0
            raw_alt = 0
            if isinstance(e, dict):
                raw_alt = e.get("ult_alt", e.get("alt", e.get("ultAltLv", 0)))
            ms._unit_alt[uid] = ms._norm_ult_alt(raw_alt)
        else:
            lb = max(0, min(3, lb if lb >= 0 else 3))
        unit_lb[uid] = lb
        kit = int(ms.vu(uid, lb=lb, mode=ms._unit_mode(uid), op=0) or 0)
        if kit > 0:
            pool.append((kit, uid))
    pool.sort(key=lambda x: (-x[0], x[1]))
    if len(pool) < 5:
        return {
            "empty": True,
            "pool": pool,
            "unit_lb": unit_lb,
            "owned_chars": set(),
            "supp_list": [],
        }

    owned_chars = ms._owned_chars_from_units(unit_lb.keys())
    supp = getattr(ms, "_supp", {}) or {}
    supp_list: List[Tuple[int, int, int, int]] = []
    for e in supp_entries or []:
        sid = _i(e.get("id") if isinstance(e, dict) else e)
        if not sid or sid not in supp:
            continue
        slb = _i(e.get("lb"), 3) if isinstance(e, dict) else 3
        slb = max(0, min(3, slb if slb >= 0 else 3))
        slv = _i(e.get("level"), 100) if isinstance(e, dict) else 100
        slv = max(1, min(100, slv if slv > 0 else 100))
        supp_list.append((sid, slb, slv, int(ms.supp_table_cp(sid, slb) or 0)))
    supp_list.sort(key=lambda x: (-x[3], x[0]))
    return {
        "empty": False,
        "pool": pool,
        "unit_lb": unit_lb,
        "owned_chars": owned_chars,
        "supp_list": supp_list,
    }


def _estimate_supporter(
    ms: Any,
    pool: Sequence[Tuple[int, int]],
    unit_lb: Dict[int, int],
    sid: int,
    slb: int,
    slv: int,
    used_units: Set[int],
    owned_chars: Optional[Set[int]],
    *,
    require_leader: bool = True,
    sample_cap: int = 32,
) -> int:
    """Sum of top-5 cheap fused scores (pool order, capped sample)."""
    scores: List[int] = []
    n = 0
    for _kit, uid in pool:
        uid = int(uid)
        if uid in used_units:
            continue
        if require_leader and sid and not ms.leader_matches(sid, uid, slb):
            continue
        rows = ms._unit_options(
            uid, int(unit_lb.get(uid, 3)), sid, slb, slv, False, owned_chars
        )
        n += 1
        if n % 8 == 0:
            _yield_gil(n)
        if rows:
            scores.append(int(rows[0][0]))
        # Pool is kit-sorted; 32 matching kits is enough to rank supporters.
        if n >= max(8, int(sample_cap)):
            break
    if len(scores) < 5:
        return 0
    scores.sort(reverse=True)
    return int(sum(scores[:5]))


def _leader_hit_count(
    ms: Any,
    pool: Sequence[Tuple[int, int]],
    sid: int,
    slb: int,
    used_units: Set[int],
    *,
    scan_cap: int = 48,
) -> int:
    """How many unused pool units match this supporter's leader (kit order)."""
    hits = 0
    scanned = 0
    for _kit, uid in pool:
        uid = int(uid)
        if uid in used_units:
            continue
        scanned += 1
        if sid and ms.leader_matches(sid, uid, slb):
            hits += 1
            if hits >= 5 and scanned >= 12:
                # Early-out once we know this supporter can field a squad.
                return hits
        if scanned >= max(12, int(scan_cap)):
            break
    return hits


def _shortlist(
    ms: Any,
    pool: Sequence[Tuple[int, int]],
    unit_lb: Dict[int, int],
    supp_list: Sequence[Tuple[int, int, int, int]],
    used_units: Set[int],
    used_supps: Set[int],
    owned_chars: Optional[Set[int]],
    *,
    top_k: int = DEFAULT_TOP_K,
) -> List[Tuple[int, int, int, int, int]]:
    """Two-stage shortlist: leader+table gate, then fused estimate on survivors."""
    # Stage A — no fused CP math. Keep supporters that can field 5 kits.
    gated: List[Tuple[int, int, int, int]] = []
    for i, (sid, slb, slv, scp) in enumerate(supp_list):
        if sid in used_supps:
            continue
        hits = _leader_hit_count(ms, pool, sid, slb, used_units)
        if hits >= 5:
            gated.append((sid, slb, slv, scp))
        if (i + 1) % 6 == 0:
            _yield_gil(i + 1)
    if not gated:
        return []
    # Fused-estimate every leader-gated supporter (cheap sample). Do NOT
    # pre-filter by table CP — best Max CP leaders are often not top table CP.
    ranked: List[Tuple[int, int, int, int, int]] = []
    for i, (sid, slb, slv, scp) in enumerate(gated):
        est = _estimate_supporter(
            ms,
            pool,
            unit_lb,
            sid,
            slb,
            slv,
            used_units,
            owned_chars,
            require_leader=True,
            sample_cap=12,
        )
        if est > 0:
            ranked.append((est, sid, slb, slv, scp))
        if (i + 1) % 2 == 0:
            _yield_gil(i + 1)
    if not ranked:
        # Fall back: deep-search top table-CP gated supporters.
        return [(0, sid, slb, slv, scp) for sid, slb, slv, scp in gated[: max(1, int(top_k))]]

    ranked.sort(key=lambda x: (-x[0], -x[4], x[1]))
    best = ranked[0][0]
    floor = int(best * ESTIMATE_BAND) if best > 0 else 0
    k = max(1, int(top_k))
    out: List[Tuple[int, int, int, int, int]] = []
    for row in ranked:
        if len(out) >= k and row[0] < floor:
            break
        out.append(row)
        if len(out) >= k * 2:
            break
    if len(out) < min(len(ranked), k):
        out = ranked[:k]
    return out


def _one_squad_fast(
    ms: Any,
    pool: Sequence[Tuple[int, int]],
    unit_lb: Dict[int, int],
    sid: int,
    slb: int,
    slv: int,
    used_units: Set[int],
    used_chars: Set[int],
    used_ssr: Set[int],
    *,
    require_leader: bool,
    owned_chars: Optional[Set[int]] = None,
) -> Optional[dict]:
    """Tighter-window copy of ms_panel._maxcp_one_squad."""
    cands: List[int] = []
    for _kit, uid in pool:
        uid = int(uid)
        if uid in used_units:
            continue
        if require_leader and sid and not ms.leader_matches(sid, uid, slb):
            continue
        cands.append(uid)
    if len(cands) < 5:
        return None
    cheap: List[Tuple[int, int]] = []
    for i, uid in enumerate(cands):
        rows = ms._unit_options(
            uid, int(unit_lb.get(uid, 3)), sid, slb, slv, False, owned_chars
        )
        if rows:
            cheap.append((int(rows[0][0]), uid))
        if (i + 1) % 8 == 0:
            _yield_gil(i + 1)
    if len(cheap) < 5:
        return None
    cheap.sort(key=lambda x: (-x[0], x[1]))
    front_ids = [uid for _f, uid in cheap[:FRONT_CHEAP]]
    ranked: List[Tuple[int, int]] = []
    for i, uid in enumerate(front_ids):
        rows = ms._unit_options(
            uid, int(unit_lb.get(uid, 3)), sid, slb, slv, True, owned_chars
        )
        if rows:
            ranked.append((int(rows[0][0]), uid))
        _yield_gil(i + 1)
    ranked.sort(key=lambda x: (-x[0], x[1]))
    top = [uid for _f, uid in ranked[:FRONT_DEEP]]
    rest = [uid for _f, uid in ranked[FRONT_DEEP : FRONT_DEEP + 8]]
    if len(top) < 5:
        return None

    best: Optional[dict] = None

    def consider(pick: Sequence[int]) -> None:
        nonlocal best
        scored = ms._assemble_squad(
            pick, unit_lb, sid, slb, slv, used_chars, used_ssr, True, owned_chars
        )
        if scored and (best is None or int(scored["total"]) > int(best["total"])):
            best = scored

    front = top[:ASSEMBLE_N]
    for comb in combinations(front, 5):
        consider(comb)
    if len(top) > ASSEMBLE_N:
        for comb in combinations(front, 4):
            consider(list(comb) + [top[ASSEMBLE_N]])
    if not best:
        return None
    base = [int(s["unit_id"]) for s in best["slots"]]
    alts = [uid for uid in top[5:] + rest if uid not in base]
    for _round in range(2):
        improved = False
        for i in range(len(base)):
            for alt in alts:
                if alt in base:
                    continue
                trial = list(base)
                trial[i] = alt
                prev = int(best["total"])
                consider(trial)
                if int(best["total"]) > prev:
                    base = [int(s["unit_id"]) for s in best["slots"]]
                    improved = True
        if not improved:
            break
        _yield_gil(_round + 1)
    return best


def rank_then_deep_build(
    ms: Any,
    unit_entries: Sequence[dict],
    supp_entries: Sequence[dict],
    *,
    squads: int = 2,
    catalog_ssp: bool = False,
    exclude_durability: bool = False,
    progress: Optional[Callable] = None,
    top_k: int = DEFAULT_TOP_K,
) -> dict:
    """Build N Max CP squads via estimate shortlist + deep search."""
    n_sq = max(1, min(2, int(squads or 2)))
    t_all = time.perf_counter()
    timings: Dict[str, float] = {}
    _emit(progress, {"phase": "prep", "pct": 8})
    t0 = time.perf_counter()
    bag = _prep_bag(
        ms, unit_entries, supp_entries, exclude_durability=bool(exclude_durability)
    )
    timings["prep"] = round(time.perf_counter() - t0, 3)
    if bag is None:
        return {"squads": [], "total": 0, "target": 500_000, "advice": [], "source": "empty"}
    if bag.get("empty"):
        advice = [{"id": "gap", "have": 0, "need": 500_000, "target": 500_000}]
        if not catalog_ssp:
            advice.append({"id": "boost_catalog_ssp"})
        return {
            "squads": [],
            "total": 0,
            "target": 500_000,
            "source": "catalog_ssp" if catalog_ssp else "owned",
            "advice": advice,
        }

    pool = bag["pool"]
    unit_lb = bag["unit_lb"]
    owned_chars = bag["owned_chars"]
    supp_list = bag["supp_list"]

    used_units: Set[int] = set()
    used_chars: Set[int] = set()
    used_ssr: Set[int] = set()
    used_supps: Set[int] = set()
    out_squads: List[dict] = []
    grand = 0

    for wave in range(n_sq):
        squad_n = wave + 1
        _emit(progress, {"phase": "rank", "pct": 12 + wave * 36, "squad": squad_n})
        t_rank = time.perf_counter()
        short = _shortlist(
            ms,
            pool,
            unit_lb,
            supp_list,
            used_units,
            used_supps,
            owned_chars,
            top_k=top_k,
        )
        timings[f"rank{squad_n}"] = round(time.perf_counter() - t_rank, 3)
        _emit(
            progress,
            {
                "phase": "search",
                "pct": 18 + wave * 36,
                "squad": squad_n,
                "shortlist": len(short),
                "step": 0,
                "steps": max(1, len(short)),
            },
        )
        best = None
        best_total = 0
        t_deep = time.perf_counter()
        for i, (est, sid, slb, slv, _scp) in enumerate(short):
            # Branch-and-bound: cheap top-5 sum cannot beat a found squad.
            if best is not None and int(est) < best_total:
                _emit(
                    progress,
                    {
                        "phase": "search",
                        "pct": 18 + wave * 36 + 28 * ((i + 1) / float(max(1, len(short)))),
                        "squad": squad_n,
                        "step": i + 1,
                        "steps": max(1, len(short)),
                        "pruned": True,
                    },
                )
                continue
            scored = _one_squad_fast(
                ms,
                pool,
                unit_lb,
                sid,
                slb,
                slv,
                used_units,
                used_chars,
                used_ssr,
                require_leader=True,
                owned_chars=owned_chars,
            )
            if scored and (best is None or int(scored["total"]) > int(best["total"])):
                best = scored
                best_total = int(scored["total"])
            frac = (i + 1) / float(max(1, len(short)))
            _emit(
                progress,
                {
                    "phase": "search",
                    "pct": 18 + wave * 36 + 28 * frac,
                    "squad": squad_n,
                    "step": i + 1,
                    "steps": max(1, len(short)),
                },
            )
            _yield_gil(i + 1)
        timings[f"deep{squad_n}"] = round(time.perf_counter() - t_deep, 3)
        timings[f"short{squad_n}"] = len(short)

        if not best:
            sid = slb = slv = 0
            for s_id, s_lb, s_lv, _scp in supp_list:
                if s_id not in used_supps:
                    sid, slb, slv = s_id, s_lb, s_lv
                    break
            if not sid:
                break
            best = _one_squad_fast(
                ms,
                pool,
                unit_lb,
                sid,
                slb,
                slv,
                used_units,
                used_chars,
                used_ssr,
                require_leader=False,
                owned_chars=owned_chars,
            )
            if not best:
                break

        used_units |= set(best.get("_units") or [])
        used_chars |= set(best.get("_chars") or [])
        used_ssr |= set(best.get("_ssr") or [])
        used_supps.add(int(best["supporter_id"]))
        grand += int(best["total"])
        out_squads.append(best)
        _emit(progress, {"phase": "search", "pct": 48 + wave * 36, "squad": squad_n})

    _emit(progress, {"phase": "repair", "pct": 84})
    t_pol = time.perf_counter()
    out_squads, used_units = ms._maxcp_repair(
        out_squads, pool, unit_lb, used_units, owned_chars
    )
    _yield_gil(1)
    _emit(progress, {"phase": "repack", "pct": 88})
    out_squads = ms._maxcp_repack_ops(out_squads, unit_lb, owned_chars)
    grand = sum(int(sq.get("total") or 0) for sq in out_squads)
    timings["polish"] = round(time.perf_counter() - t_pol, 3)

    target = 500_000
    if catalog_ssp and grand < target and out_squads:
        _emit(progress, {"phase": "close", "pct": 91})
        grand, out_squads, used_units = ms._maxcp_close_gap(
            out_squads, unit_lb, used_units, target, owned_chars
        )
        out_squads = ms._maxcp_repack_ops(out_squads, unit_lb, owned_chars)
        grand = sum(int(sq.get("total") or 0) for sq in out_squads)

    advice: List[dict] = []
    if grand < target:
        advice.append(
            {
                "id": "gap",
                "have": int(grand),
                "need": int(target - grand),
                "target": int(target),
            }
        )
        if not catalog_ssp:
            advice.append({"id": "boost_catalog_ssp"})

    for sq in out_squads:
        sq.pop("_units", None)
        sq.pop("_chars", None)
        sq.pop("_ssr", None)

    timings["total"] = round(time.perf_counter() - t_all, 3)
    _emit(progress, {"phase": "done", "pct": 94})
    return {
        "squads": out_squads,
        "total": grand,
        "target": target,
        "source": "catalog_ssp" if catalog_ssp else "owned",
        "advice": advice,
        "engine": "rank_then_deep",
        "exclude_durability": bool(exclude_durability),
        "timings": timings,
    }
