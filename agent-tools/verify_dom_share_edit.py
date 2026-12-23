# -*- coding: utf-8 -*-
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1280, "height": 900})
    page.goto("http://127.0.0.1:5000/domination", wait_until="networkidle", timeout=60000)
    page.get_by_role("button", name="Hell").click()
    print("hell_share", page.get_by_role("button", name="Formation List").count())
    print("hell_stages", page.locator("[data-stage]").count())
    page.get_by_role("button", name="Expert").click()
    page.get_by_role("button", name="Formation List").click()
    page.set_input_files(
        "#domShareFiles",
        r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-be822252-f3e1-4771-98cc-eda81cd12c9e.jpg",
    )
    page.wait_for_selector(".dom-share-row", timeout=180000)
    page.locator(".dom-share-row").first.click()
    page.wait_for_selector("#domTeamForm", timeout=15000)
    print("edit_form", page.locator("#domTeamForm").count(), "medals", page.locator("#domMedals").is_checked())
    page.locator("#domBackBtn").click()
    page.wait_for_selector(".dom-share-row", timeout=15000)
    print("back_rows", page.locator(".dom-share-row").count())
    browser.close()
