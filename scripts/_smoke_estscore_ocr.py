#!/usr/bin/env python3
"""Local smoke: Choose Opponent screenshot → /estscore OCR import."""
from __future__ import annotations

import base64
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ASSETS = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets"
)

FIXTURES = [
    (
        ASSETS / "image-c1409a3a-26ad-4c71-bcad-e1768506f27f.jpg",
        [181085, 215709, 268499, 198191, 192609],
        "jp",
        "image/jpeg",
    ),
    (
        ASSETS / "fa60c26b-34f1-426d-894f-50ab6dfd93c1.jpg",
        [237623, 229374, 239282, 238618, 293940],
        "en",
        "image/jpeg",
    ),
    (
        Path(r"C:\Users\Mikew0911\Downloads\IMG_8199.webp"),
        [237623, 229374, 239282, 238618, 293940],
        "en2048",
        "image/webp",
    ),
    (
        Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\scripts\_ocr_dbg\ml-choose-opponent-t62u.png"),
        [237623, 229374, 239282, 238618, 293940],
        "en_t62u",
        "image/png",
    ),
    (
        ASSETS / "image-454497bb-3189-4c76-bbf6-790e4571e7d1.jpg",
        [281810, 288277, 288412, 286111, 280863],
        "twhk",
        "image/jpeg",
    ),
]


def main() -> int:
    logs = []
    failures = 0
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.on("console", lambda msg: logs.append(f"{msg.type}: {msg.text}"))
        page.on("pageerror", lambda err: logs.append(f"pageerror: {err}"))
        page.goto("http://127.0.0.1:5000/estscore", wait_until="domcontentloaded", timeout=120000)
        page.wait_for_selector("#mlCalcRoot", timeout=120000)
        mounted = None
        for _ in range(80):
            mounted = page.evaluate(
                "() => document.getElementById('mlCalcRoot') && document.getElementById('mlCalcRoot').dataset.mounted"
            )
            if mounted == "51":
                break
            time.sleep(0.4)
        ui = page.evaluate(
            """() => ({
          mounted: document.getElementById('mlCalcRoot').dataset.mounted,
          hasDrop: !!document.getElementById('mlCalcImportDrop'),
          dropBound: !!document.getElementById('mlCalcRoot')._mlImportDropBound
        })"""
        )
        print("ui", ui)
        if ui.get("mounted") != "51" or not ui.get("hasDrop"):
            print("FAIL mount/drop")
            browser.close()
            return 1

        for path, expect, tag, mime in FIXTURES:
            if not path.exists():
                print("SKIP missing", path)
                continue
            b64 = base64.b64encode(path.read_bytes()).decode("ascii")
            data_url = f"data:{mime};base64,{b64}"
            result = page.evaluate(
                """async ({ dataUrl, mime, name }) => {
              const blob = await (await fetch(dataUrl)).blob();
              const file = new File([blob], name, { type: mime });
              await mlRunCalcImportFile(file);
              const cps = [];
              const pts = [];
              for (let i = 0; i < 5; i++) {
                const cpInp = document.querySelector('#mlCalcImportPanel [data-ml-import-cp="'+i+'"]');
                const ptEl = document.querySelector('#mlCalcImportPanel [data-ml-import-pt="'+i+'"]');
                cps.push(cpInp ? mlParseCpInput(cpInp.value) : 0);
                const raw = ptEl ? String(ptEl.textContent || '').replace(/[^0-9]/g, '') : '';
                pts.push(raw ? parseInt(raw, 10) : 0);
              }
              const status = document.getElementById('mlCalcImportStatus');
              const apply = document.getElementById('mlCalcImportApply');
              return {
                cps,
                pts,
                status: status && !status.hidden ? status.textContent : '',
                applyDisabled: apply ? !!apply.disabled : true
              };
            }""",
                {"dataUrl": data_url, "mime": mime, "name": path.name},
            )
            got = result.get("cps") or []
            exact = sum(1 for a, b in zip(got, expect) if a == b)
            close = sum(1 for a, b in zip(got, expect) if abs((a or 0) - b) <= 40)
            filled = sum(1 for a in got if (a or 0) > 0)
            print(
                tag,
                "cps",
                got,
                "pts",
                result.get("pts"),
                "exact",
                exact,
                "close40",
                close,
                "filled",
                filled,
                "status",
                result.get("status") or "-",
            )
            expect_pt = [40078, 38795, 40338, 40230, 50242]
            got_pt = result.get("pts") or []
            exact_pt = sum(1 for a, b in zip(got_pt, expect_pt) if a == b)
            if tag in ("en2048", "en_t62u"):
                if exact < 5 or exact_pt < 5 or filled < 5 or result.get("applyDisabled"):
                    failures += 1
                    print("FAIL", tag, "exact_pt", exact_pt)
            elif tag == "en":
                if exact < 5 or filled < 5 or result.get("applyDisabled"):
                    failures += 1
                    print("FAIL", tag)
            elif close < 4 or filled < 4 or result.get("applyDisabled"):
                failures += 1
                print("FAIL", tag)

        browser.close()
    if failures:
        print("SMOKE FAIL", failures)
        if logs:
            print("\n".join(logs[-20:]))
        return 1
    print("SMOKE OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
