import json
from pathlib import Path

from playwright.sync_api import sync_playwright

SHOT = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-77e985e3-b7c5-4af9-863a-831121351c91.jpg"
)
BASE = "http://127.0.0.1:5000"


def hide_gate(page):
    page.evaluate(
        """() => {
          const ov = document.getElementById('humanGateOverlay');
          if (ov) ov.remove();
          document.documentElement.classList.remove('human-gate-lock');
          document.body.classList.remove('human-gate-open');
        }"""
    )


def main():
    posts = []

    def on_response(resp):
        if "/api/domination/teams" in resp.url and resp.request.method == "POST":
            posts.append({"status": resp.status, "body": resp.text()[:400]})

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.on("response", on_response)
        page.goto(BASE + "/domination/93010303", wait_until="networkidle", timeout=60000)
        hide_gate(page)
        page.wait_for_selector("#domPanelFile", timeout=25000)
        page.set_input_files("#domPanelFile", str(SHOT))
        page.wait_for_selector(".dom-panel-preview", timeout=20000)
        hide_gate(page)
        page.fill("#domPanelAuthor", "LocalUsed03")
        hide_gate(page)
        page.evaluate("() => document.getElementById('domPanelForm').requestSubmit()")
        page.wait_for_timeout(5000)
        ui = page.evaluate(
            """() => {
              const status = document.getElementById('domPanelStatus');
              return {
                status: status ? status.textContent.trim() : '',
                hasAuthor: document.body.innerText.includes('LocalUsed03'),
              };
            }"""
        )
        print("ui", json.dumps(ui), "posts", json.dumps(posts))
        browser.close()


if __name__ == "__main__":
    main()
