from pathlib import Path

from playwright.sync_api import sync_playwright

SHOT = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-a37625f0-907a-402a-95b4-5bff8fdd7445.jpg"
)
OUT = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check")


def hide_gate(page):
    page.evaluate(
        """() => {
          const ov = document.getElementById('humanGateOverlay');
          if (ov) { ov.style.display = 'none'; ov.setAttribute('aria-hidden', 'true'); }
          document.documentElement.classList.remove('human-gate-lock');
        }"""
    )


def upload(page, url, shot):
    page.goto(url, wait_until="networkidle", timeout=60000)
    hide_gate(page)
    page.wait_for_selector("#domPanelFile", timeout=25000)
    scripts = page.evaluate(
        """() => [...document.scripts].map(s => s.src).filter(s => s.includes('domination'))"""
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
            natural: preview ? [preview.naturalWidth, preview.naturalHeight] : null,
            status: status ? status.textContent.trim() : '',
          };
        }"""
    )
    info["scripts"] = scripts
    page.screenshot(path=str(OUT / "live_repro_upload.png"), full_page=False)
    return info


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        print("live expert11", upload(page, "https://ggendb.up.railway.app/domination/93010311", SHOT))
        browser.close()


if __name__ == "__main__":
    main()
