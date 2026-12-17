#!/usr/bin/env python3
"""Smoke Special Ops (特務) readiness for /fea — especially multi-event (e.g. 90200004).

Checks MasterData wiring without hardcoding event 120001 as the only Special Ops catalog.
Optional: --base http://127.0.0.1:5000 to hit live/local API.

Exit 0 = OK (or expected pre-land state for a target group with no SO row yet).
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EN_MASTER = ROOT / 'data' / 'EN' / 'master'
SPECIAL_OPS_EVENT_TYPE = 11
# Destiny Impulse FEA — next Special Ops variant expected here.
TARGET_GROUP = '90200004'
# Existing Special Ops FEA (control).
CONTROL_GROUP = '90200001'


def _load(name: str):
    p = EN_MASTER / name
    raw = json.loads(p.read_text(encoding='utf-8'))
    if isinstance(raw, dict):
        for k in ('data', 'Data'):
            if isinstance(raw.get(k), list):
                return raw[k]
        vals = list(raw.values())
        if vals and isinstance(vals[0], list):
            return vals[0]
    return raw if isinstance(raw, list) else []


def _nid(v) -> str:
    if v is None:
        return '0'
    s = str(v).strip()
    return s if s else '0'


def check_master() -> list[str]:
    errs: list[str] = []
    stages = _load('m_invasion_restriction_event_stage.json')
    by_gid = {_nid(r.get('InvasionEventStageGroupId')): r for r in stages if isinstance(r, dict)}
    events = [
        r for r in _load('m_event.json')
        if isinstance(r, dict) and int(r.get('EventTypeIndex') or 0) == SPECIAL_OPS_EVENT_TYPE
    ]
    event_ids = {int(r.get('Id') or 0) for r in events}

    if CONTROL_GROUP not in by_gid:
        errs.append(f'control FEA {CONTROL_GROUP} missing from m_invasion_restriction_event_stage')
    if not events:
        errs.append('no m_event rows with EventTypeIndex=11 (InvasionRestrictionEvent)')

    # Resolve event for control via mission GEC TargetValue1 == group id
    mgs = {
        _nid(g.get('Id')): g
        for g in _load('m_mission_group.json')
        if isinstance(g, dict) and int(g.get('EventId') or 0) in event_ids
    }
    gec = {_nid(r.get('Id')): r for r in _load('m_game_event_condition.json') if isinstance(r, dict)}
    resolved = None
    for m in _load('m_mission.json'):
        if not isinstance(m, dict):
            continue
        mg = mgs.get(_nid(m.get('MissionGroupId')))
        if not mg:
            continue
        cond = gec.get(_nid(m.get('GameEventConditionId')))
        if not cond:
            continue
        if _nid(cond.get('TargetValue1')) == CONTROL_GROUP:
            resolved = int(mg.get('EventId') or 0)
            break
    if CONTROL_GROUP in by_gid and resolved not in event_ids:
        errs.append(
            f'could not resolve Special Ops event for {CONTROL_GROUP} via mission GEC '
            f'(got {resolved!r}; events={sorted(event_ids)})'
        )

    rest = _load('m_invasion_restriction_event_restriction.json')
    rest_gids = {
        _nid(r.get('InvasionEventStageGroupId'))
        for r in rest if isinstance(r, dict)
    }
    if CONTROL_GROUP not in rest_gids:
        errs.append(f'no restriction rows for control group {CONTROL_GROUP}')

    # Target group readiness report (not an error until MD lands)
    target_has_stage = TARGET_GROUP in by_gid
    target_has_rest = TARGET_GROUP in rest_gids
    print(
        f'TARGET {TARGET_GROUP}: restriction_stage={"yes" if target_has_stage else "no"} '
        f'restrictions={"yes" if target_has_rest else "no"} '
        f'(SO UI lights up when both land)'
    )
    print(
        f'CONTROL {CONTROL_GROUP}: event_id={resolved} '
        f'restriction_stage=yes restrictions={"yes" if CONTROL_GROUP in rest_gids else "no"}'
    )
    print(f'Special Ops events in MD: {sorted(event_ids)}')
    return errs


def check_api(base: str) -> list[str]:
    errs: list[str] = []
    base = base.rstrip('/')

    def fetch(gid: str) -> dict:
        url = f'{base}/api/stage/{gid}?lang=EN&category=fea'
        req = urllib.request.Request(url, headers={'User-Agent': 'smoke_fea_special_ops/1'})
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode('utf-8'))

    try:
        ctrl = fetch(CONTROL_GROUP)
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
        return [f'API control fetch failed: {e}']

    so = ctrl.get('special_ops') or {}
    if not ctrl.get('special_ops_available'):
        errs.append(f'API {CONTROL_GROUP}: special_ops_available false')
    elif not so.get('event_id'):
        errs.append(f'API {CONTROL_GROUP}: special_ops.event_id missing (resolver broken)')
    elif not (so.get('restrictions') or []):
        errs.append(f'API {CONTROL_GROUP}: no restrictions in payload')
    else:
        print(
            f'API {CONTROL_GROUP}: event_id={so.get("event_id")} '
            f'restrictions={len(so.get("restrictions") or [])} '
            f'missions={len(so.get("missions") or [])}'
        )

    try:
        tgt = fetch(TARGET_GROUP)
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
        errs.append(f'API target fetch failed: {e}')
        return errs

    avail = bool(tgt.get('special_ops_available'))
    tso = tgt.get('special_ops') or {}
    print(
        f'API {TARGET_GROUP}: special_ops_available={avail} '
        f'event_id={tso.get("event_id")!r} name={tgt.get("name")!r}'
    )
    if avail:
        # When landed: must not silently reuse another group's event without matching missions
        if not tso.get('event_id'):
            errs.append(f'API {TARGET_GROUP}: SO available but event_id empty')
        ctrl_eid = (ctrl.get('special_ops') or {}).get('event_id')
        if tso.get('event_id') == ctrl_eid and ctrl_eid and len(_load('m_event.json')):
            # Same event id is OK only if MD truly shares one event; warn via print only
            # if mission GEC targets this group.
            print(
                f'NOTE: {TARGET_GROUP} shares event_id={ctrl_eid} with {CONTROL_GROUP} '
                '(OK if MD uses one event; missions should be group-filtered)'
            )
        if not (tso.get('restrictions') or []):
            errs.append(f'API {TARGET_GROUP}: SO available but restrictions empty')
    return errs


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--base', default='', help='Optional API base (local or live)')
    args = ap.parse_args()
    errs = check_master()
    if args.base:
        errs.extend(check_api(args.base))
    if errs:
        print('FAIL')
        for e in errs:
            print(' -', e)
        return 1
    print('OK')
    return 0


if __name__ == '__main__':
    sys.exit(main())
