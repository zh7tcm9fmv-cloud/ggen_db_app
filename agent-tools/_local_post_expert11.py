import json
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

SHOT = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-a37625f0-907a-402a-95b4-5bff8fdd7445.jpg"
)
CROP = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check\local_expert11_post.webp")


def hide_gate(page):
    page.evaluate(
        """() => {
          const ov = document.getElementById('humanGateOverlay');
          if (ov) { ov.style.display = 'none'; ov.setAttribute('aria-hidden', 'true'); }
          document.documentElement.classList.remove('human-gate-lock');
        }"""
    )


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.goto("http://127.0.0.1:5000/domination/93010311", wait_until="networkidle")
        hide_gate(page)
        page.wait_for_selector("#domPanelFile", timeout=25000)
        page.set_input_files("#domPanelFile", str(SHOT))
        page.wait_for_selector(".dom-panel-preview", timeout=20000)
        page.fill("#domPanelAuthor", "FrameFixCheck")
        page.click("button.dom-submit, .dom-submit")
        page.wait_for_timeout(3000)
        info = page.evaluate(
            """() => {
              const status = document.getElementById('domPanelStatus');
              return {
                status: status ? status.textContent.trim() : '',
                hasAuthor: document.body.innerText.includes('FrameFixCheck'),
                preview: !!document.querySelector('.dom-panel-preview'),
              };
            }"""
        )
        print("ui post", json.dumps(info))
        browser.close()


if __name__ == "__main__":
    main()
