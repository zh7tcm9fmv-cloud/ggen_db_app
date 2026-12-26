import json
from pathlib import Path

from playwright.sync_api import sync_playwright

SHOT = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-8e672cb3-a5f2-4720-8e88-81c37c923a9d.jpg"
)
USED = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-77e985e3-b7c5-4af9-863a-831121351c91.jpg"
)
BASE = "https://ggendb.up.railway.app"


def hide_gate(page):
    page.evaluate(
        """() => {
          const ov = document.getElementById('humanGateOverlay');
          if (ov) ov.remove();
          document.documentElement.classList.remove('human-gate-lock');
          document.body.classList.remove('human-gate-open');
        }"""
    )


def post(page, stage, shot, author):
    posts = []

    def on_response(resp):
        if "/api/domination/teams" in resp.url and resp.request.method == "POST":
            try:
                body = resp.text()
            except Exception as exc:
                body = str(exc)
            posts.append({"status": resp.status, "body": body[:400]})

    page.on("response", on_response)
    page.goto(BASE + "/domination/" + stage, wait_until="networkidle", timeout=60000)
    hide_gate(page)
    page.wait_for_selector("#domPanelFile", timeout=25000)
    page.set_input_files("#domPanelFile", str(shot))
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
          return { preview: !!img, status: status ? status.textContent.trim() : '', natural: img ? [img.naturalWidth, img.naturalHeight] : null };
        }"""
    )
    page.fill("#domPanelAuthor", author)
    hide_gate(page)
    page.evaluate("() => { const form = document.getElementById('domPanelForm'); if (form) form.requestSubmit(); }")
    page.wait_for_timeout(8000)
    ui = page.evaluate(
        """(author) => {
          const status = document.getElementById('domPanelStatus');
          return { status: status ? status.textContent.trim() : '', hasAuthor: document.body.innerText.includes(author) };
        }""",
        author,
    )
    print(author, "preview", json.dumps(preview), "ui", json.dumps(ui), "posts", json.dumps(posts))
    page.remove_listener("response", on_response)
    return posts


def main():
    with sync_playwright() as p:
        browser = p.webkit.launch()
        context = browser.new_context(
            viewport={"width": 390, "height": 844},
            user_agent=(
                "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
                "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
            ),
            is_mobile=True,
            has_touch=True,
        )
        page = context.new_page()
        post(page, "93010309", SHOT, "WkPostE09")
        post(page, "93010303", USED, "WkPostU03")
        browser.close()


if __name__ == "__main__":
    main()
