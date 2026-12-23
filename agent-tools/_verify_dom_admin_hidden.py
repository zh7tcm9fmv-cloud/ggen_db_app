#!/usr/bin/env python3
import json
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:5000"
STAGE = "93010304"


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.goto(BASE + "/admin/domination", wait_until="networkidle")
        page.wait_for_selector("#domAdminPass", timeout=15000)
        page.fill("#domAdminPass", "local-dom-admin-test")
        page.click("#domAdminLogin button[type=submit]")
        page.wait_for_selector("text=This browser is unlocked", timeout=10000)
        page.goto(BASE + "/domination/" + STAGE, wait_until="networkidle")
        page.wait_for_selector("[data-dom-remove]", timeout=15000)
        page.locator(".dom-teams").scroll_into_view_if_needed()
        page.screenshot(path=r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\dom_board_side.png")
        info = page.evaluate(
            """() => ({
              removes: document.querySelectorAll('[data-dom-remove]').length,
              adminForm: !!document.getElementById('domAdminForm'),
              authors: [...document.querySelectorAll('.dom-team-author')].map(el => el.textContent.trim())
            })"""
        )
        browser.close()
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()
