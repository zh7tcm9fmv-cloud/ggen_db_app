# -*- coding: utf-8 -*-
"""Max CP progress + NDJSON stream via rank-then-deep engine."""
from __future__ import annotations

import json
import queue
import threading
from typing import Any, Callable, Dict, Iterator, Optional

from maxcp_fast import (
    bag_fingerprint,
    cache_get,
    cache_put,
    rank_then_deep_build,
)
from maxcp_speed import install_maxcp_speedups


def _emit(cb: Optional[Callable], payload: Dict[str, Any]) -> None:
    if not cb:
        return
    try:
        cb(payload)
    except Exception:
        pass


def build_with_progress(
    ms_panel: Any,
    units: list,
    supporters: list,
    *,
    squads: int = 2,
    catalog_ssp: bool = False,
    exclude_durability: bool = False,
    progress: Optional[Callable] = None,
    fingerprint: Optional[str] = None,
):
    """Rank-then-deep Max CP with phase/pct progress + result cache."""
    n_sq = max(1, min(2, int(squads or 2)))
    xd = bool(exclude_durability)
    fp = fingerprint or bag_fingerprint(
        units,
        supporters,
        squads=n_sq,
        catalog_ssp=bool(catalog_ssp),
        exclude_durability=xd,
    )
    cached = cache_get(fp)
    if cached is not None:
        out = dict(cached)
        out["cached"] = True
        _emit(progress, {"phase": "done", "pct": 94, "cached": True})
        return out

    def report(ev: Dict[str, Any]) -> None:
        pct = ev.get("pct")
        if pct is not None:
            try:
                ev = dict(ev)
                ev["pct"] = int(round(min(94, max(0, float(pct)))))
            except Exception:
                pass
        _emit(progress, ev)

    restore_speed = None
    try:
        restore_speed = install_maxcp_speedups(ms_panel)
        result = rank_then_deep_build(
            ms_panel,
            units,
            supporters,
            squads=n_sq,
            catalog_ssp=bool(catalog_ssp),
            exclude_durability=xd,
            progress=report,
        )
        if isinstance(result, dict) and result.get("squads") is not None:
            cache_put(fp, result)
        return result
    finally:
        if restore_speed is not None:
            try:
                restore_speed()
            except Exception:
                pass


def iter_ndjson(
    ms_panel: Any,
    units: list,
    supporters: list,
    *,
    squads: int = 2,
    catalog_ssp: bool = False,
    exclude_durability: bool = False,
) -> Iterator[bytes]:
    n_sq = max(1, min(2, int(squads or 2)))
    xd = bool(exclude_durability)
    fp = bag_fingerprint(
        units,
        supporters,
        squads=n_sq,
        catalog_ssp=bool(catalog_ssp),
        exclude_durability=xd,
    )
    cached = cache_get(fp)
    if cached is not None:
        out = dict(cached)
        out["cached"] = True
        yield (json.dumps({"type": "progress", "phase": "done", "pct": 94, "cached": True}, separators=(",", ":")) + "\n").encode("utf-8")
        yield (json.dumps({"type": "result", "data": out}, separators=(",", ":")) + "\n").encode("utf-8")
        return

    q: queue.Queue = queue.Queue()

    def on_progress(ev: Dict[str, Any]) -> None:
        q.put(("progress", ev))

    def run() -> None:
        try:
            result = build_with_progress(
                ms_panel,
                units,
                supporters,
                squads=n_sq,
                catalog_ssp=bool(catalog_ssp),
                exclude_durability=xd,
                progress=on_progress,
                fingerprint=fp,
            )
            q.put(("result", result))
        except Exception as exc:
            q.put(("error", str(exc)[:300]))

    th = threading.Thread(target=run, name="maxcp-build", daemon=True)
    th.start()
    first = {"type": "progress", "phase": "prep", "pct": 8}
    yield (json.dumps(first, separators=(",", ":")) + "\n").encode("utf-8")
    finished = False
    while not finished:
        try:
            kind, payload = q.get(timeout=0.5)
        except queue.Empty:
            if not th.is_alive() and q.empty():
                yield (json.dumps({"type": "error", "error": "maxcp_aborted"}) + "\n").encode("utf-8")
                finished = True
            continue
        if kind == "progress":
            row = {"type": "progress"}
            row.update(payload)
            yield (json.dumps(row, separators=(",", ":")) + "\n").encode("utf-8")
        elif kind == "result":
            yield (json.dumps({"type": "result", "data": payload}, separators=(",", ":")) + "\n").encode("utf-8")
            finished = True
        else:
            yield (json.dumps({"type": "error", "error": payload}) + "\n").encode("utf-8")
            finished = True
    th.join(timeout=2)


STREAM_HEADERS = {
    "Content-Type": "application/x-ndjson; charset=utf-8",
    "Cache-Control": "no-cache, no-store",
    "X-Accel-Buffering": "no",
}
