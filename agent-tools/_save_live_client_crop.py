import base64
from pathlib import Path

from playwright.sync_api import sync_playwright

SHOT = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-a37625f0-907a-402a-95b4-5bff8fdd7445.jpg"
)
OUT = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check\live_expert11_client.webp")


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
        page.goto("https://ggendb.up.railway.app/domination/93010311", wait_until="networkidle", timeout=60000)
        hide_gate(page)
        page.wait_for_selector("#domPanelFile", timeout=25000)
        page.evaluate(
            """() => new Promise((resolve, reject) => {
              if (window.GgenDominationPanel) return resolve();
              const s = document.createElement('script');
              s.src = '/static/js/domination_panel.js?v=live';
              s.onload = () => resolve();
              s.onerror = reject;
              document.body.appendChild(s);
            })"""
        )
        page.wait_for_function("() => !!window.GgenDominationPanel", timeout=10000)
        b64 = page.evaluate(
            """async (src) => {
              const bin = Uint8Array.from(atob(src), c => c.charCodeAt(0));
              const file = new File([bin], 'shot.jpg', { type: 'image/jpeg' });
              const out = await window.GgenDominationPanel.readPanel(file);
              const buf = await out.blob.arrayBuffer();
              const bytes = new Uint8Array(buf);
              let s = '';
              for (let i = 0; i < bytes.length; i++) s += String.fromCharCode(bytes[i]);
              return btoa(s);
            }""",
            base64.b64encode(SHOT.read_bytes()).decode("ascii"),
        )
        OUT.write_bytes(base64.b64decode(b64))
        print("wrote", OUT, OUT.stat().st_size)
        browser.close()


if __name__ == "__main__":
    main()
