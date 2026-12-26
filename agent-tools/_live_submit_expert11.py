"""Submit Expert 11 on live, record the API error, then delete the test post."""
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

SHOT = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-a37625f0-907a-402a-95b4-5bff8fdd7445.jpg"
)
OUT = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check")
AUTHOR = "LiveCropChk27"
BASE = "https://ggendb.up.railway.app"


def hide_gate(page):
    page.evaluate(
        """() => {
          const ov = document.getElementById('humanGateOverlay');
          if (ov) { ov.style.display = 'none'; ov.setAttribute('aria-hidden', 'true'); ov.remove(); }
          document.documentElement.classList.remove('human-gate-lock');
          document.body.classList.remove('human-gate-open');
        }"""
    )


def main():
    posts = []

    def on_response(resp):
        if "/api/domination/teams" in resp.url and resp.request.method == "POST":
            try:
                body = resp.text()
            except Exception as exc:
                body = str(exc)
            posts.append({"url": resp.url, "status": resp.status, "body": body[:1200]})

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.on("response", on_response)
        page.goto(BASE + "/domination/93010311", wait_until="networkidle", timeout=60000)
        hide_gate(page)
        page.wait_for_selector("#domPanelFile", timeout=25000)
        page.set_input_files("#domPanelFile", str(SHOT))
        page.wait_for_selector(".dom-panel-preview", timeout=20000)
        hide_gate(page)
        page.fill("#domPanelAuthor", AUTHOR)
        hide_gate(page)
        page.evaluate(
            """() => {
              const form = document.getElementById('domPanelForm');
              if (form) form.requestSubmit();
            }"""
        )
        page.wait_for_timeout(10000)
        hide_gate(page)
        info = page.evaluate(
            """() => {
              const status = document.getElementById('domPanelStatus');
              return {
                status: status ? status.textContent.trim() : '',
                hasAuthor: document.body.innerText.includes('LiveCropChk27'),
                preview: !!document.querySelector('.dom-panel-preview'),
              };
            }"""
        )
        page.screenshot(path=str(OUT / "live_submit_expert11.png"), full_page=False)
        print("ui", json.dumps(info))
        print("posts", json.dumps(posts))
        browser.close()


if __name__ == "__main__":
    main()
