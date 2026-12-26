from pathlib import Path

from playwright.sync_api import sync_playwright

ASSETS = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets"
)
SHOTS = [
    "image-0b77b043-b6c6-40c0-bb83-c8be1274e0cc.jpg",
    "image-77e985e3-b7c5-4af9-863a-831121351c91.jpg",
    "image-4ddaad3b-5fe7-4fe4-ab87-610213b38303.jpg",
    "image-6eb59009-b0b0-4f3b-a353-6a983d31744d.jpg",
    "image-191b219b-0679-43d3-9d17-1d45dc42c770.jpg",
    "image-bd240d1d-1b0f-433a-aa8f-ef4bc6771195.jpg",
    "image-a37625f0-907a-402a-95b4-5bff8fdd7445.jpg",
]


def hide_gate(page):
    page.evaluate(
        """() => {
          const ov = document.getElementById('humanGateOverlay');
          if (ov) { ov.style.display = 'none'; ov.setAttribute('aria-hidden', 'true'); }
          document.documentElement.classList.remove('human-gate-lock');
        }"""
    )


def run(base, stage):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.goto(f"{base}/domination/{stage}", wait_until="networkidle", timeout=60000)
        hide_gate(page)
        page.wait_for_selector("#domPanelFile", timeout=25000)
        for name in SHOTS:
            page.evaluate(
                """() => {
                  const status = document.getElementById('domPanelStatus');
                  if (status) status.textContent = '';
                  const preview = document.querySelector('.dom-panel-preview');
                  if (preview) preview.remove();
                }"""
            )
            page.set_input_files("#domPanelFile", str(ASSETS / name))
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
            print(base, name, info)
        browser.close()


if __name__ == "__main__":
    run("http://127.0.0.1:5000", "93010311")
    run("https://ggendb.up.railway.app", "93010311")
