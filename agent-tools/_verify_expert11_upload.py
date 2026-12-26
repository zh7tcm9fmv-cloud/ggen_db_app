from pathlib import Path

from playwright.sync_api import sync_playwright

SHOT = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-a37625f0-907a-402a-95b4-5bff8fdd7445.jpg"
)
PREV = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-8e672cb3-a5f2-4720-8e88-81c37c923a9d.jpg"
)
OUT = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check")
OUT.mkdir(parents=True, exist_ok=True)


def hide_gate(page):
    page.evaluate(
        """() => {
          const ov = document.getElementById('humanGateOverlay');
          if (ov) { ov.style.display = 'none'; ov.setAttribute('aria-hidden', 'true'); }
          document.documentElement.classList.remove('human-gate-lock');
        }"""
    )


def crop_file(page, path):
    return page.evaluate(
        """async (b64) => {
          const bin = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
          const file = new File([bin], 'shot.jpg', { type: 'image/jpeg' });
          const out = await window.GgenDominationPanel.readPanel(file);
          return { w: out.width, h: out.height, box: out.box, type: out.type, size: out.blob.size };
        }""",
        __import__("base64").b64encode(path.read_bytes()).decode("ascii"),
    )


def upload_ui(page, path, shot_name):
    page.set_input_files("#domPanelFile", str(path))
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
    if page.locator(".dom-panel-preview").count():
        page.locator(".dom-panel-preview").screenshot(path=str(OUT / shot_name))
    return info


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.goto("http://127.0.0.1:5000/domination/93010311", wait_until="networkidle")
        hide_gate(page)
        page.wait_for_selector("#domPanelFile", timeout=25000)
        page.evaluate(
            """() => new Promise((resolve, reject) => {
              if (window.GgenDominationPanel) return resolve();
              const s = document.createElement('script');
              s.src = '/static/js/domination_panel.js?v=framefix';
              s.onload = () => resolve();
              s.onerror = reject;
              document.body.appendChild(s);
            })"""
        )
        page.wait_for_function("() => !!window.GgenDominationPanel", timeout=10000)
        print("client expert11", crop_file(page, SHOT))
        print("client expert9", crop_file(page, PREV))
        print("ui expert11", upload_ui(page, SHOT, "local_expert11_preview.png"))
        browser.close()


if __name__ == "__main__":
    main()
