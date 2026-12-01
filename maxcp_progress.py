# -*- coding: utf-8 -*-
"""Observational Max CP progress + optional NDJSON stream. Does not change squad math."""
from __future__ import annotations

import json
import queue
import threading
import time
from typing import Any, Callable, Dict, Iterator, Optional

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
    progress: Optional[Callable] = None,
):
    """Call ms_panel.maxcp_build unchanged, reporting phase/pct via wrappers."""
    n_sq = max(1, min(2, int(squads or 2)))
    n_sup = 0
    for item in supporters or []:
        if item is None or item is False:
            continue
        n_sup += 1
    if n_sup <= 0:
        n_sup = 1
    est = max(1, n_sup * n_sq)
    counters = {'i': 0}

    def report(phase: str, pct: float, **info: Any) -> None:
        pct_i = int(round(min(90, max(0, pct))))
        ev = {'phase': phase, 'pct': pct_i}
        ev.update(info)
        _emit(progress, ev)

    orig = {}
    names = ('_maxcp_one_squad', '_maxcp_repair', '_maxcp_repack_ops', '_maxcp_close_gap')

    def one(*args, **kwargs):
        counters['i'] += 1
        out = orig['_maxcp_one_squad'](*args, **kwargs)
        frac = min(1.0, counters['i'] / float(est))
        squad_n = min(n_sq, 1 + (counters['i'] - 1) // max(1, n_sup))
        report('search', 24.0 + 58.0 * frac, squad=squad_n, step=counters['i'], steps=est)
        # Yield the GIL so browse /health can run during a long search.
        time.sleep(0)
        return out

    def repair(*args, **kwargs):
        report('repair', 84)
        return orig['_maxcp_repair'](*args, **kwargs)

    def repack(*args, **kwargs):
        report('repack', 87)
        return orig['_maxcp_repack_ops'](*args, **kwargs)

    def close_gap(*args, **kwargs):
        report('close', 89)
        return orig['_maxcp_close_gap'](*args, **kwargs)

    wrappers = {
        '_maxcp_one_squad': one,
        '_maxcp_repair': repair,
        '_maxcp_repack_ops': repack,
        '_maxcp_close_gap': close_gap,
    }

    report('prep', 22)
    hooked = []
    restore_speed = None
    try:
        restore_speed = install_maxcp_speedups(ms_panel)
        for name in names:
            fn = getattr(ms_panel, name, None)
            if not callable(fn):
                continue
            orig[name] = fn
            setattr(ms_panel, name, wrappers[name])
            hooked.append(name)
        result = ms_panel.maxcp_build(
            units, supporters, squads=n_sq, catalog_ssp=bool(catalog_ssp)
        )
        report('done', 90)
        return result
    finally:
        for name in hooked:
            try:
                setattr(ms_panel, name, orig[name])
            except Exception:
                pass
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
) -> Iterator[bytes]:
    q: queue.Queue = queue.Queue()

    def on_progress(ev: Dict[str, Any]) -> None:
        q.put(('progress', ev))

    def run() -> None:
        try:
            result = build_with_progress(
                ms_panel,
                units,
                supporters,
                squads=squads,
                catalog_ssp=catalog_ssp,
                progress=on_progress,
            )
            q.put(('result', result))
        except Exception as exc:
            q.put(('error', str(exc)[:300]))

    th = threading.Thread(target=run, name='maxcp-build', daemon=True)
    th.start()
    first = {'type': 'progress', 'phase': 'prep', 'pct': 22}
    yield (json.dumps(first, separators=(',', ':')) + '\n').encode('utf-8')
    finished = False
    while not finished:
        try:
            kind, payload = q.get(timeout=0.5)
        except queue.Empty:
            if not th.is_alive() and q.empty():
                yield (json.dumps({'type': 'error', 'error': 'maxcp_aborted'}) + '\n').encode('utf-8')
                finished = True
            continue
        if kind == 'progress':
            row = {'type': 'progress'}
            row.update(payload)
            yield (json.dumps(row, separators=(',', ':')) + '\n').encode('utf-8')
        elif kind == 'result':
            yield (json.dumps({'type': 'result', 'data': payload}, separators=(',', ':')) + '\n').encode('utf-8')
            finished = True
        else:
            yield (json.dumps({'type': 'error', 'error': payload}) + '\n').encode('utf-8')
            finished = True
    th.join(timeout=2)


STREAM_HEADERS = {
    'Content-Type': 'application/x-ndjson; charset=utf-8',
    'Cache-Control': 'no-cache, no-store',
    'X-Accel-Buffering': 'no',
}
