#!/usr/bin/env python3
import json
import os
import urllib.request
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:5000"
STAGE = "93010304"
SHOT = r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\dom_sample_2x.jpg"


def teams():
    with urllib.request.urlopen(BASE + "/api/domination/stage/" + STAGE + "?lang=EN", timeout=20) as r:
        return json.loads(r.read().decode()).get("teams") or []


def main():
    before = {t.get("id") for t in teams()}
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.goto(BASE + "/domination/" + STAGE, wait_until="networkidle")
        page.wait_for_selector("#domPanelFile", timeout=20000)
        page.set_input_files("#domPanelFile", SHOT)
        page.wait_for_selector("img.dom-panel-preview", timeout=15000)
        preview = page.locator("img.dom-panel-preview").evaluate(
            "img => ({w: img.naturalWidth, h: img.naturalHeight})"
        )
        page.fill("#domPanelAuthor", "TitleFix")
        page.click("#domPanelForm button[type=submit]")
        page.wait_for_function(
            "() => [...document.querySelectorAll('.dom-team-author')].some(el => el.textContent === 'TitleFix')",
            timeout=20000,
        )
        browser.close()
    new = [t for t in teams() if t.get("id") not in before]
    sizes = []
    for t in new:
        path = os.path.join("data", "persistent", "domination_panels", t["id"] + ".webp")
        sizes.append({"id": t["id"], "bytes": os.path.getsize(path) if os.path.isfile(path) else None})
    print(json.dumps({"preview": preview, "new": new, "sizes": sizes}, indent=2))


if __name__ == "__main__":
    main()
