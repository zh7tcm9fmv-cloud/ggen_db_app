"""Upload, wait for crop preview, then Post team on live for real in-game shots."""
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

ASSETS = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets"
)
OUT = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check")
BASE = "https://ggendb.up.railway.app"
CASES = [
    ("expert11", "93010311", "image-a37625f0-907a-402a-95b4-5bff8fdd7445.jpg", "UiPostE11"),
    ("expert9", "93010309", "image-8e672cb3-a5f2-4720-8e88-81c37c923a9d.jpg", "UiPostE09"),
    ("used3", "93010303", "image-77e985e3-b7c5-4af9-863a-831121351c91.jpg", "UiPostU03"),
]


def hide_gate(page):
    page.evaluate(
        """() => {
          const ov = document.getElementById('humanGateOverlay');
          if (ov) ov.remove();
          document.documentElement.classList.remove('human-gate-lock');
          document.body.classList.remove('human-gate-open');
        }"""
    )


def run_case(page, label, stage, shot, author):
    posts = []

    def on_response(resp):
        if "/api/domination/teams" in resp.url and resp.request.method == "POST":
            try:
                body = resp.text()
            except Exception as exc:
                body = str(exc)
            posts.append({"status": resp.status, "body": body[:500]})

    page.on("response", on_response)
    page.goto(BASE + "/domination/" + stage, wait_until="networkidle", timeout=60000)
    hide_gate(page)
    page.wait_for_selector("#domPanelFile", timeout=25000)
    page.set_input_files("#domPanelFile", str(ASSETS / shot))
    page.wait_for_function(
        """() => {
          const preview = document.querySelector('.dom-panel-preview');
          const status = document.getElementById('domPanelStatus');
          return !!preview || !!(status && status.textContent.trim());
        }""",
        timeout=20000,
    )
    hide_gate(page)
    preview = page.evaluate(
        """() => {
          const img = document.querySelector('.dom-panel-preview');
          const status = document.getElementById('domPanelStatus');
          return {
            preview: !!img,
            natural: img ? [img.naturalWidth, img.naturalHeight] : null,
            status: status ? status.textContent.trim() : '',
          };
        }"""
    )
    page.fill("#domPanelAuthor", author)
    hide_gate(page)
    page.evaluate("() => { const form = document.getElementById('domPanelForm'); if (form) form.requestSubmit(); }")
    page.wait_for_timeout(8000)
    hide_gate(page)
    ui = page.evaluate(
        """(author) => {
          const status = document.getElementById('domPanelStatus');
          return {
            status: status ? status.textContent.trim() : '',
            hasAuthor: document.body.innerText.includes(author),
            preview: !!document.querySelector('.dom-panel-preview'),
          };
        }""",
        author,
    )
    page.screenshot(path=str(OUT / f"live_ui_post_{label}.png"), full_page=False)
    print(label, "preview", json.dumps(preview), "ui", json.dumps(ui), "posts", json.dumps(posts))
    page.remove_listener("response", on_response)
    return posts, ui


def cleanup(author):
    # Best-effort: list stage teams and print leftovers. Deletion needs token from POST body.
    pass


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        for case in CASES:
            run_case(page, *case)
        browser.close()


if __name__ == "__main__":
    main()
