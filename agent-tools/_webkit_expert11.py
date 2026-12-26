from pathlib import Path

from playwright.sync_api import sync_playwright

SHOT = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-a37625f0-907a-402a-95b4-5bff8fdd7445.jpg"
)
USED = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-77e985e3-b7c5-4af9-863a-831121351c91.jpg"
)


def hide_gate(page):
    page.evaluate(
        """() => {
          const ov = document.getElementById('humanGateOverlay');
          if (ov) { ov.remove(); }
          document.documentElement.classList.remove('human-gate-lock');
          document.body.classList.remove('human-gate-open');
        }"""
    )


def upload(page, shot):
    hide_gate(page)
    page.evaluate(
        """() => {
          const status = document.getElementById('domPanelStatus');
          if (status) status.textContent = '';
          document.querySelectorAll('.dom-panel-preview').forEach((n) => n.remove());
        }"""
    )
    page.set_input_files("#domPanelFile", str(shot))
    page.wait_for_function(
        """() => {
          const preview = document.querySelector('.dom-panel-preview');
          const status = document.getElementById('domPanelStatus');
          return !!preview || !!(status && status.textContent.trim());
        }""",
        timeout=20000,
    )
    return page.evaluate(
        """() => {
          const preview = document.querySelector('.dom-panel-preview');
          const status = document.getElementById('domPanelStatus');
          return {
            preview: !!preview,
            natural: preview ? [preview.naturalWidth, preview.naturalHeight] : null,
            status: status ? status.textContent.trim() : '',
          };
        }"""
    )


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
        page.goto(
            "https://ggendb.up.railway.app/domination/93010311",
            wait_until="networkidle",
            timeout=60000,
        )
        hide_gate(page)
        page.wait_for_selector("#domPanelFile", timeout=25000)
        print("webkit expert11", upload(page, SHOT))
        print("webkit used", upload(page, USED))
        browser.close()


if __name__ == "__main__":
    main()
