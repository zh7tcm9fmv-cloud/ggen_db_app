#!/usr/bin/env python3
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:5000"
SHOT = r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\dom_sample_2x.jpg"


def main():
    held = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 900})

        def hold_panel(route):
            held.append(route)

        page.route("**/domination_panel.js*", hold_panel)
        page.goto(BASE + "/domination/93010304", wait_until="domcontentloaded")
        page.wait_for_selector("#domPanelFile", timeout=20000)
        page.set_input_files("#domPanelFile", SHOT)
        page.wait_for_selector("#domPanelProgress", timeout=5000)
        page.locator("#domPanelProgress").scroll_into_view_if_needed()
        page.screenshot(path=r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\dom_progress_form.png")
        if held:
            held[0].continue_()
        page.wait_for_selector("img.dom-panel-preview", timeout=15000)
        browser.close()
    print("ok")


if __name__ == "__main__":
    main()
