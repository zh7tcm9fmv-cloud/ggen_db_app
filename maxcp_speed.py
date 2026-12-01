# -*- coding: utf-8 -*-
"""Result-preserving Max CP speedups.

Wraps existing ms_panel helpers with memoization and faster option-row
lookups. Does not change squad selection or CP math. Live ships this with
App_update of committed files; a new packed secret is not required.
"""
from __future__ import annotations

from typing import Any, Callable, Dict, Optional


def _alt_of(ms_panel: Any, uid: Any) -> Any:
    fn = getattr(ms_panel, "_alt_for", None)
    if not callable(fn):
        return None
    try:
        return fn(uid)
    except Exception:
        return None


def install_maxcp_speedups(ms_panel: Any) -> Callable[[], None]:
    """Install temporary wrappers. Returns a restore() callback."""
    orig: Dict[str, Any] = {}
    kit_cache: dict = {}
    st_cache: dict = {}
    ssp_cache: dict = {}
    boost_cache: dict = {}
    ssr_cache: dict = {}
    opt_index: dict = {}

    def restore() -> None:
        for name, fn in orig.items():
            try:
                setattr(ms_panel, name, fn)
            except Exception:
                pass
        kit_cache.clear()
        st_cache.clear()
        ssp_cache.clear()
        boost_cache.clear()
        ssr_cache.clear()
        opt_index.clear()

    kit_fn = getattr(ms_panel, "_kit_letters", None)
    if callable(kit_fn):
        orig["_kit_letters"] = kit_fn

        def kit(uid, op_id, *, repl=None, gains=None):
            key = (
                int(uid),
                int(op_id or 0),
                _alt_of(ms_panel, uid),
                tuple(sorted((repl or {}).items())) if repl else (),
                tuple(gains or ()),
            )
            hit = kit_cache.get(key)
            if hit is None:
                hit = kit_fn(uid, op_id, repl=repl, gains=gains)
                kit_cache[key] = hit
            # Returned objects are treated as read-only for the duration of
            # one Max CP build (wrappers are uninstalled afterward).
            return hit

        ms_panel._kit_letters = kit

    st_fn = getattr(ms_panel, "_unit_st", None)
    if callable(st_fn):
        orig["_unit_st"] = st_fn

        def unit_st(uid, lb, mode, rf=10):
            key = (int(uid), int(lb), str(mode), int(rf or 10), _alt_of(ms_panel, uid))
            hit = st_cache.get(key)
            if hit is None:
                hit = st_fn(uid, lb, mode, rf)
                st_cache[key] = hit
            return hit

        ms_panel._unit_st = unit_st

    ssp_fn = getattr(ms_panel, "_ssp_bits", None)
    if callable(ssp_fn):
        orig["_ssp_bits"] = ssp_fn

        def ssp(uid, rf):
            key = (int(uid), int(rf), _alt_of(ms_panel, uid))
            hit = ssp_cache.get(key)
            if hit is None:
                hit = ssp_fn(uid, rf)
                ssp_cache[key] = hit
            return hit

        ms_panel._ssp_bits = ssp

    boost_fn = getattr(ms_panel, "supp_boost", None)
    if callable(boost_fn):
        orig["supp_boost"] = boost_fn

        def boost(sid, *, level=100, lb=3, uid=0):
            key = (int(sid or 0), int(level), int(lb), int(uid or 0))
            hit = boost_cache.get(key)
            if hit is None:
                hit = boost_fn(sid, level=level, lb=lb, uid=uid)
                boost_cache[key] = hit
            return hit

        ms_panel.supp_boost = boost

    ssr_fn = getattr(ms_panel, "_op_is_ssr", None)
    if callable(ssr_fn):
        orig["_op_is_ssr"] = ssr_fn

        def op_is_ssr(opid):
            k = int(opid or 0)
            hit = ssr_cache.get(k)
            if hit is None:
                hit = ssr_fn(opid)
                ssr_cache[k] = hit
            return hit

        ms_panel._op_is_ssr = op_is_ssr

    def rows_index(rows):
        k = id(rows)
        hit = opt_index.get(k)
        if hit is None:
            hit = {}
            for row in rows or ():
                hit.setdefault(int(row[1]), []).append(row)
            opt_index[k] = hit
        return hit

    opt_fn = getattr(ms_panel, "_opt_row_for_pilot", None)
    if callable(opt_fn) and callable(getattr(ms_panel, "_op_is_ssr", None)):
        orig["_opt_row_for_pilot"] = opt_fn

        def opt_row(rows, cid, forbid_ops):
            want = int(cid)
            is_ssr = ms_panel._op_is_ssr
            for f, c, op, csp in rows_index(rows).get(want, ()):
                if op and is_ssr(op) and int(op) in forbid_ops:
                    continue
                return (int(f), int(c), int(op), bool(csp))
            return None

        ms_panel._opt_row_for_pilot = opt_row

    top_fn = getattr(ms_panel, "_top_op_choice_count", None)
    if callable(top_fn) and callable(getattr(ms_panel, "_op_is_ssr", None)):
        orig["_top_op_choice_count"] = top_fn

        def top_count(rows, cid, forbid_ops):
            want = int(cid)
            is_ssr = ms_panel._op_is_ssr
            best_f = -1
            ops = set()
            for f, c, op, _csp in rows_index(rows).get(want, ()):
                if op and is_ssr(op) and int(op) in forbid_ops:
                    continue
                fi = int(f)
                if best_f < 0 or fi > best_f:
                    best_f = fi
                    ops = {int(op or 0)}
                elif fi == best_f:
                    ops.add(int(op or 0))
                elif best_f >= 0 and fi < best_f - 50:
                    break
            return max(1, len(ops)) if best_f >= 0 else 1

        ms_panel._top_op_choice_count = top_count

    return restore
