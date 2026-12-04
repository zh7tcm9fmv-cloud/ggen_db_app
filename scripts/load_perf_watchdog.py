#!/usr/bin/env python3
"""Headless live pulse watchdog for GGen.

Runs without the Tk UI. Polls production lightly, writes alert + pulse history,
toasts on warn/critical, and leaves scripts/load_perf_agent_wakeup.json when
critical so an agent can pick up work when the owner is away.

Usage:
  py -3 scripts/load_perf_watchdog.py
  py -3 scripts/load_perf_watchdog.py --once
  py -3 scripts/load_perf_watchdog.py --interval 60
  py -3 scripts/load_perf_watchdog.py --clear-wakeup
  scripts\\Load_Perf_Watch.bat
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from load_perf_lib import (  # noqa: E402
    AGENT_WAKEUP_STORE,
    ALERTS_STORE,
    LIVE_BASE,
    PULSE_HISTORY_STORE,
    clear_agent_wakeup,
    run_pulse_cycle,
)


def _print_pulse(pulse: dict) -> None:
    alerts = pulse.get("alerts") or []
    wc = pulse.get("workers_cost") or {}
    crit = sum(1 for a in alerts if a.get("level") == "critical")
    warn = sum(1 for a in alerts if a.get("level") == "warn")
    print(
        f"[{pulse.get('at')}] health={pulse.get('health_ms')}ms "
        f"rss={pulse.get('rss_mb')}MB container≈{pulse.get('rss_container_est_mb')}MB "
        f"workers={pulse.get('gunicorn_workers')} band={pulse.get('band')} "
        f"rpm={pulse.get('rpm')} unit={pulse.get('unit_warm_ms')}ms "
        f"alerts={crit}c/{warn}w",
        flush=True,
    )
    if wc.get("verdict"):
        print(f"  workers=2: {wc.get('verdict')}", flush=True)
        if wc.get("cost_note"):
            print(f"  cost: {wc.get('cost_note')}", flush=True)
    for a in alerts[:5]:
        print(f"  · {a.get('level')}: {a.get('title')}", flush=True)
        if a.get("action"):
            print(f"      → {a.get('action')}", flush=True)
    if crit and AGENT_WAKEUP_STORE.is_file():
        print(f"  agent wakeup → {AGENT_WAKEUP_STORE}", flush=True)


def main() -> int:
    ap = argparse.ArgumentParser(description="GGen live performance watchdog")
    ap.add_argument("--live", default=LIVE_BASE, help="Live site base URL")
    ap.add_argument("--interval", type=int, default=60, help="Seconds between pulses (default 60)")
    ap.add_argument("--once", action="store_true", help="Single pulse then exit")
    ap.add_argument("--no-notify", action="store_true", help="Skip Windows toast")
    ap.add_argument("--no-wakeup", action="store_true", help="Do not write agent wakeup file")
    ap.add_argument("--clear-wakeup", action="store_true", help="Clear agent wakeup and exit")
    args = ap.parse_args()

    if args.clear_wakeup:
        ok = clear_agent_wakeup()
        print("cleared" if ok else "no wakeup file")
        return 0

    interval = max(20, int(args.interval or 60))
    print(f"GGen load-perf watchdog → {args.live}", flush=True)
    print(
        f"interval={interval}s  alerts={ALERTS_STORE.name}  pulses={PULSE_HISTORY_STORE.name}",
        flush=True,
    )
    print("Ctrl+C to stop.\n", flush=True)

    while True:
        try:
            pulse = run_pulse_cycle(
                live_base=args.live,
                notify=not args.no_notify,
                wake_agent=not args.no_wakeup,
            )
            _print_pulse(pulse)
        except KeyboardInterrupt:
            print("\nstopped")
            return 0
        except Exception as e:
            print(f"pulse error: {e}", file=sys.stderr)
        if args.once:
            return 0
        try:
            time.sleep(interval)
        except KeyboardInterrupt:
            print("\nstopped")
            return 0


if __name__ == "__main__":
    raise SystemExit(main())
