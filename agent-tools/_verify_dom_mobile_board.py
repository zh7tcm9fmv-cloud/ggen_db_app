#!/usr/bin/env python3
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 390, "height": 844})
    page.goto("http://127.0.0.1:5000/domination/93010304", wait_until="networkidle")
    page.wait_for_selector(".dom-team--panel", timeout=20000)
    page.locator(".dom-teams").scroll_into_view_if_needed()
    page.wait_for_function(
        """() => [...document.querySelectorAll('img.dom-panel-pin')].every(img => img.complete && img.naturalWidth > 0)""",
        timeout=15000,
    )
    page.screenshot(path=r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\dom_board_mobile.png")
    browser.close()
print("ok")
