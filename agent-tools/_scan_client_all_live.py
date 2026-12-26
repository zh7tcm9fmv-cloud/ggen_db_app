from pathlib import Path

from playwright.sync_api import sync_playwright

ASSETS = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets"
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
    shots = sorted(ASSETS.glob("image-*.jpg"))
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.goto(
            "https://ggendb.up.railway.app/domination/93010311",
            wait_until="networkidle",
            timeout=60000,
        )
        hide_gate(page)
        page.wait_for_selector("#domPanelFile", timeout=25000)
        for shot in shots:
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
            info = page.evaluate(
                """() => {
                  const preview = document.querySelector('.dom-panel-preview');
                  const status = document.getElementById('domPanelStatus');
                  return {
                    preview: !!preview,
                    status: status ? status.textContent.trim() : '',
                  };
                }"""
            )
            print(("OK" if info["preview"] else "FAIL"), shot.name, info["status"])
        browser.close()


if __name__ == "__main__":
    main()
