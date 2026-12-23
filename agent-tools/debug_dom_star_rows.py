# -*- coding: utf-8 -*-
from playwright.sync_api import sync_playwright

SHOT = r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-be822252-f3e1-4771-98cc-eda81cd12c9e.jpg"

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1280, "height": 900})
    page.goto("http://127.0.0.1:5000/domination", wait_until="networkidle", timeout=60000)
    page.get_by_role("button", name="Expert").click()
    page.get_by_role("button", name="Formation List").click()
    page.set_input_files("#domShareFiles", SHOT)
    page.wait_for_selector(".dom-share-row", timeout=180000)
    info = page.eval_on_selector_all(
        ".dom-share-row",
        """rows => rows.map(row => ({
          title: (row.querySelector('.dom-team-author')||{}).innerText||'',
          stars: [...row.querySelectorAll('.dom-glance-stars')].map(el => ({
            n: el.querySelectorAll('img').length,
            w: Math.round(el.getBoundingClientRect().width),
            h: Math.round(el.getBoundingClientRect().height)
          }))
        }))""",
    )
    print(info)
    page.locator(".dom-share-row").first.screenshot(
        path=r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\notice_1223\formation_list\share_row_stars.png"
    )
    browser.close()
