#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Regenerate committed data/published/default_browse_list_firstpage_v1.json.

Run after MasterData is updated and before deploy, from the app root:

  python scripts/regenerate_default_browse_list_firstpage.py

This imports the app (starts browse warmup), waits for default first-page
caches, then writes the published seed with a content-based fingerprint.
Commit only that JSON (plus any intentional MasterData-related published
files) — do not commit unrelated dirty published data.

If the fingerprint no longer matches (new MasterData or schedule frontier),
startup ignores the old seed until this script is run again.
"""
from __future__ import annotations

import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

os.environ.setdefault("FLASK_DEBUG", "0")
os.environ.setdefault("GGEN_SALES_RANK_TRACKING", "0")

print("regenerate_default_browse_list_firstpage: importing app…", flush=True)
t0 = time.time()
import app as ggen_app  # noqa: E402
print(f"import done in {time.time()-t0:.1f}s", flush=True)

ready = getattr(ggen_app, "_BROWSE_LIST_CACHE_READY", None)
if ready is not None:
    print("waiting for browse list cache ready (up to 300s)…", flush=True)
    ok_ready = ready.wait(timeout=300.0)
    print(f"browse ready={ok_ready} after {time.time()-t0:.1f}s", flush=True)

try:
    print("prewarming default first-page API caches…", flush=True)
    ggen_app._prewarm_default_browse_list_api_caches(include_stages=False)
except Exception as e:
    print(f"prewarm warning: {e}", flush=True)

pub = ggen_app._default_browse_list_published_snapshot_path()
runtime = ggen_app._default_browse_list_runtime_snapshot_path()
ok_pub = ggen_app._persist_default_browse_list_snapshots(pub)
ok_rt = False
if os.path.normcase(os.path.abspath(pub)) != os.path.normcase(os.path.abspath(runtime)):
    ok_rt = ggen_app._persist_default_browse_list_snapshots(runtime)

if not ok_pub:
    print(f"ERROR: persist to published failed; runtime={runtime} ok_rt={ok_rt}", flush=True)
    sys.exit(1)

fp = ggen_app._default_browse_list_data_fingerprint()
print(f"wrote published: {pub}", flush=True)
print(f"fingerprint: {fp}", flush=True)
print(f"also runtime: {runtime} ok={ok_rt}", flush=True)
print(f"total {time.time()-t0:.1f}s", flush=True)
print(
    "Next: git add data/published/default_browse_list_firstpage_v1.json "
    "&& commit before deploy.",
    flush=True,
)
