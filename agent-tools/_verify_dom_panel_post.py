#!/usr/bin/env python3
import json
import urllib.request
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:5000"
STAGE = "93010701"
SHOT = r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-0b77b043-b6c6-40c0-bb83-c8be1274e0cc.jpg"
OUT = r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\dom_panel_preview.png"


def stage_teams():
    with urllib.request.urlopen(BASE + "/api/domination/stage/" + STAGE + "?lang=EN", timeout=20) as r:
        return json.loads(r.read().decode())


def main():
    before = {t.get("id") for t in (stage_teams().get("teams") or [])}
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.goto(BASE + "/domination/" + STAGE, wait_until="networkidle")
        page.wait_for_selector("#domPanelFile", timeout=20000)
        page.set_input_files("#domPanelFile", SHOT)
        page.wait_for_selector("img.dom-panel-preview", timeout=15000)
        preview = page.locator("img.dom-panel-preview")
        box = preview.evaluate("img => ({w: img.naturalWidth, h: img.naturalHeight, src: img.src})")
        page.screenshot(path=OUT, full_page=True)
        page.fill("#domPanelAuthor", "PanelTest")
        page.click("#domPanelForm button[type=submit]")
        page.wait_for_selector("img.dom-panel-pin", timeout=20000)
        pin = page.locator("img.dom-panel-pin").first
        pin_box = pin.evaluate("img => ({w: img.naturalWidth, h: img.naturalHeight, src: img.currentSrc || img.src})")
        author = page.locator(".dom-team-author").first.inner_text()
        browser.close()
    after = stage_teams().get("teams") or []
    new = [t for t in after if t.get("id") not in before]
    print(json.dumps({
        "preview": box,
        "pin": pin_box,
        "author": author,
        "new_posts": [{"id": t.get("id"), "author": t.get("author"), "panel_url": t.get("panel_url")} for t in new],
    }, indent=2))


if __name__ == "__main__":
    main()
