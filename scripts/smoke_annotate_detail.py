#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Smoke: Annotate clicks must reach a picker host on browse and detail.

Dec 2026: the detail click shield stopped every pointerdown outside #detailModal.
Grok Build mounts Annotate on <html>, outside <body>, so unit/character detail
swallowed those clicks. Browse still worked.

Usage:
  python scripts/smoke_annotate_detail.py
  python scripts/smoke_annotate_detail.py --base http://127.0.0.1:5000
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP_JS = ROOT / "static" / "js" / "app.js"
APP_MIN = ROOT / "static" / "js" / "app.min.js"

# Exemption kept by the detail shield. Minify drops the comment, not this check.
SHIELD_EXEMPT = "!document.body.contains("
SHIELD_FLAG = "__ggenDetailClickShield"

INJECT = """
() => {
  window.__annGot = 0;
  const old = document.getElementById('fake-annotate-host');
  if (old) old.remove();
  const host = document.createElement('div');
  host.id = 'fake-annotate-host';
  host.style.cssText = 'all:initial;position:fixed;inset:0;z-index:2147483647;pointer-events:none;';
  const root = host.attachShadow({mode:'closed'});
  const layer = document.createElement('div');
  layer.style.cssText = 'position:fixed;inset:0;pointer-events:auto;';
  layer.addEventListener('pointerdown', () => { window.__annGot += 1; });
  root.appendChild(layer);
  document.documentElement.appendChild(host);
}
"""


def fail(msg: str) -> int:
    print(f"smoke_annotate_detail: {msg}", file=sys.stderr)
    return 1


def static_check() -> str | None:
    for path in (APP_JS, APP_MIN):
        if not path.is_file():
            return f"missing {path.name}"
        src = path.read_text(encoding="utf-8")
        if SHIELD_FLAG not in src:
            return f"{path.name} missing detail click shield"
        if SHIELD_EXEMPT not in src:
            return (
                f"{path.name} detail shield no longer lets Annotate hosts "
                "outside <body> receive clicks"
            )
    return None


def fetch_json(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def first_id(base: str, kind: str) -> str:
    data = fetch_json(
        f"{base}/api/{kind}?lang=EN&page=1&per_page=1&sort=rarity&dir=desc&q="
    )
    rows = data.get("rows") or []
    if not rows or rows[0].get("id") is None:
        raise RuntimeError(f"{kind} list empty")
    return str(rows[0]["id"])


def layer_hits(page) -> int:
    page.evaluate(INJECT)
    page.mouse.click(640, 360)
    page.wait_for_timeout(150)
    return int(page.evaluate("() => window.__annGot") or 0)


def header_blocked(page) -> bool:
    return bool(
        page.evaluate(
            """() => {
              const h = document.querySelector('.app-header');
              if (!h) return false;
              const ev = new PointerEvent('pointerdown', {bubbles:true, cancelable:true});
              h.dispatchEvent(ev);
              return ev.defaultPrevented;
            }"""
        )
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:5000")
    ap.add_argument("--timeout-ms", type=int, default=60000)
    ap.add_argument("--static-only", action="store_true")
    args = ap.parse_args()

    bad = static_check()
    if bad:
        return fail(bad)
    print("static shield exemption OK")
    if args.static_only:
        return 0

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return fail("playwright required")

    base = args.base.rstrip("/")
    try:
        urllib.request.urlopen(base + "/health", timeout=8).read()
    except Exception as exc:
        return fail(f"local server not reachable at {base}: {exc}")

    try:
        unit_id = first_id(base, "units")
        char_id = first_id(base, "characters")
    except Exception as exc:
        return fail(f"could not resolve detail ids: {exc}")

    paths = [
        ("browse", "/", False),
        ("unit", f"/u/{unit_id}", True),
        ("character", f"/c/{char_id}", True),
    ]
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        for label, path, want_detail in paths:
            page.goto(base + path, wait_until="domcontentloaded", timeout=args.timeout_ms)
            if want_detail:
                page.wait_for_selector("#detailModal.active", timeout=args.timeout_ms)
            page.wait_for_timeout(1200)
            hits = layer_hits(page)
            detail_open = page.evaluate(
                "() => !!document.getElementById('detailModal')?.classList.contains('active')"
            )
            if hits < 1:
                browser.close()
                return fail(f"{label} {path}: Annotate-style click never reached the picker")
            if want_detail and not detail_open:
                browser.close()
                return fail(f"{label} {path}: detail closed during the Annotate click")
            if want_detail and not header_blocked(page):
                browser.close()
                return fail(f"{label} {path}: browse/header clicks are no longer blocked")
            print(f"{label} {path}: picker hits={hits} detail_open={detail_open}")
        browser.close()
    print("smoke_annotate_detail: OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
