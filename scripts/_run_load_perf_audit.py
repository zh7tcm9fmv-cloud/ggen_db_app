#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.load_perf_lib import DEFAULT_STORE, run_audit  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description="GGen load-perf audit (CLI)")
    ap.add_argument("--live", action="store_true", help="Also probe production (stops early if overloaded)")
    ap.add_argument("--matrix", action="store_true", help="Include tag/debuff matrix boards")
    ap.add_argument("--no-local", action="store_true", help="Skip local :5000")
    args = ap.parse_args()
    include_local = not args.no_local
    if not include_local and not args.live:
        print("Nothing to probe. Pass --live and/or omit --no-local.", file=sys.stderr)
        sys.exit(2)
    print(
        "running audit…",
        "live=" + ("yes" if args.live else "no"),
        "local=" + ("yes" if include_local else "no"),
        "matrix=" + ("yes" if args.matrix else "no"),
        flush=True,
    )
    report = run_audit(
        include_local=include_local,
        include_live=bool(args.live),
        include_matrix=bool(args.matrix),
        on_progress=lambda m: print(m, flush=True),
    )
    DEFAULT_STORE.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("saved", DEFAULT_STORE)
    print("at", report.get("at"))
    print("verdict", json.dumps(report.get("verdict"), indent=2)[:2500])
    print("insights", json.dumps(report.get("insights"), indent=2)[:3500])
    live = report.get("live") or {}
    if live.get("skipped"):
        print("live skipped")
    if live.get("aborted"):
        print("live aborted:", live.get("abort_reason"))
    h = live.get("health") or {}
    print(
        "health_ms",
        h.get("ms"),
        "rss",
        h.get("rss_mb"),
        "band",
        h.get("band"),
        "rpm",
        h.get("rpm"),
    )
    def _print_warm(label, blob):
        warm = (blob or {}).get("warm") or {}
        for pth, v in sorted(warm.items(), key=lambda x: x[0]):
            if isinstance(v, dict):
                print(f"{label} {pth}: {v.get('ms')}ms gzip={v.get('gzip')} ok={v.get('ok')}")

    _print_warm("LIVE WARM", live)
    _print_warm("LOCAL WARM", report.get("local"))


if __name__ == "__main__":
    main()
