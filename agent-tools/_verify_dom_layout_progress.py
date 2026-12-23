#!/usr/bin/env python3
import json
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:5000"
STAGE = "93010304"
SHOT = r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\dom_sample_2x.jpg"


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.goto(BASE + "/domination/" + STAGE, wait_until="networkidle")
        page.wait_for_selector(".dom-team--panel", timeout=20000)
        public = page.evaluate(
            """() => ({
              adminForm: !!document.getElementById('domAdminForm'),
              removes: document.querySelectorAll('[data-dom-remove]').length,
              authors: [...document.querySelectorAll('.dom-team-author')].map(el => el.childNodes[0].textContent.trim()),
              cards: [...document.querySelectorAll('.dom-team--panel')].map(el => {
                const r = el.getBoundingClientRect();
                return {x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width)};
              })
            })"""
        )
        page.set_input_files("#domPanelFile", SHOT)
        page.wait_for_selector("#domPanelProgress", timeout=5000)
        progress = page.evaluate(
            """() => {
              const bar = document.getElementById('domPanelProgress');
              const track = bar && bar.querySelector('.dom-panel-progress-track');
              const spin = bar && bar.querySelector('.spinner');
              const br = bar.getBoundingClientRect();
              const tr = track.getBoundingClientRect();
              return {
                visible: !!(bar && br.height >= 20 && tr.width >= 80),
                barH: Math.round(br.height),
                trackW: Math.round(tr.width),
                trackH: Math.round(tr.height),
                spin: !!(spin && spin.getBoundingClientRect().width >= 18)
              };
            }"""
        )
        page.screenshot(path=r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\dom_progress_crop.png", full_page=False)
        page.wait_for_selector("img.dom-panel-preview", timeout=15000)
        page.set_viewport_size({"width": 390, "height": 844})
        page.wait_for_timeout(300)
        mobile = page.evaluate(
            """() => [...document.querySelectorAll('.dom-team--panel')].map(el => {
              const r = el.getBoundingClientRect();
              return {x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width)};
            })"""
        )
        browser.close()
    print(json.dumps({"public": public, "progress": progress, "mobile": mobile}, indent=2))


if __name__ == "__main__":
    main()
