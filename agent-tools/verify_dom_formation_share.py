# -*- coding: utf-8 -*-
"""Local Formation List read check. Does not post teams."""
from playwright.sync_api import sync_playwright

SHOT = r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-be822252-f3e1-4771-98cc-eda81cd12c9e.jpg"
OUT = r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\notice_1223\formation_list\verify_share.png"

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1280, "height": 900})
    page.goto("http://127.0.0.1:5000/domination", wait_until="networkidle", timeout=60000)
    page.get_by_role("button", name="Expert").click()
    page.get_by_role("button", name="Formation List").click()
    page.set_input_files("#domShareFiles", SHOT)
    page.wait_for_function(
        """() => {
          const rows = document.querySelectorAll('.dom-share-row');
          const status = (document.getElementById('domShareStatus') || {}).textContent || '';
          return rows.length > 0 || (status && status !== '…' && status.indexOf('/') < 0 && status !== '');
        }""",
        timeout=180000,
    )
    page.wait_for_timeout(1500)
    rows = page.eval_on_selector_all(
        ".dom-share-row",
        """els => els.map(el => ({
          title: (el.querySelector('.dom-team-author') || {}).innerText || '',
          units: Array.from(el.querySelectorAll('.dom-glance-row')[0]?.children || []).map(cell => (cell.querySelector('.dom-glance-thumb') || {}).title || ''),
          chars: Array.from(el.querySelectorAll('.dom-glance-row')[1]?.children || []).map(cell => (cell.querySelector('.dom-glance-thumb') || {}).title || ''),
          suppTitle: (el.querySelector('.dom-glance-supp') && (el.querySelector('.gc-por') || {}).alt) || '',
          suppHtml: !!el.querySelector('.dom-glance-supp'),
          emptyUnits: el.querySelectorAll('.dom-glance-row')[0]?.querySelectorAll('.dom-glance-empty').length || 0,
          emptyChars: el.querySelectorAll('.dom-glance-row')[1]?.querySelectorAll('.dom-glance-empty').length || 0,
          supp: (el.querySelector('.dom-glance-supp') || {}).innerText || '',
          medals: el.querySelectorAll('.dom-medals img').length
        }))""",
    )
    status = page.locator("#domShareStatus").inner_text()
    print("status", status)
    print("rows", len(rows))
    for row in rows:
        print(row)
    page.screenshot(path=OUT, full_page=True)
    # Stage form medal toggle, no post.
    page.goto("http://127.0.0.1:5000/domination/93010401", wait_until="networkidle", timeout=60000)
    page.wait_for_selector("#domMedals", timeout=30000)
    print("medal_toggle", page.locator("#domMedals").count(), page.locator(".dom-medal-toggle .dom-medals img").count())
    browser.close()
