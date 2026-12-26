from pathlib import Path

from playwright.sync_api import sync_playwright

SHOT = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-a37625f0-907a-402a-95b4-5bff8fdd7445.jpg"
)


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
        page.goto("http://127.0.0.1:5000/domination/93010309", wait_until="networkidle")
        hide_gate(page)
        page.wait_for_selector("#domPanelFile", timeout=25000)
        page.set_input_files("#domPanelFile", str(SHOT))
        page.wait_for_function(
            """() => {
              const preview = document.querySelector('.dom-panel-preview');
              const status = document.getElementById('domPanelStatus');
              return !!preview || !!(status && status.textContent.trim());
            }""",
            timeout=20000,
        )
        print(page.evaluate(
            """() => {
              const preview = document.querySelector('.dom-panel-preview');
              const status = document.getElementById('domPanelStatus');
              return {
                preview: !!preview,
                natural: preview ? [preview.naturalWidth, preview.naturalHeight] : null,
                status: status ? status.textContent.trim() : '',
              };
            }"""
        ))
        browser.close()


if __name__ == "__main__":
    main()
