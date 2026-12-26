import base64
import json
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


def client_crop(page):
    return page.evaluate(
        """async (b64) => {
          const bin = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
          const file = new File([bin], 'shot.jpg', { type: 'image/jpeg' });
          try {
            const out = await window.GgenDominationPanel.readPanel(file);
            return { ok: true, w: out.width, h: out.height, box: out.box, type: out.type, size: out.blob.size };
          } catch (err) {
            return { ok: false, error: String(err && err.message || err) };
          }
        }""",
        base64.b64encode(SHOT.read_bytes()).decode("ascii"),
    )


def open_stage(page, url):
    page.goto(url, wait_until="networkidle", timeout=60000)
    hide_gate(page)
    page.wait_for_selector("#domPanelFile", timeout=25000)
    page.evaluate(
        """() => new Promise((resolve, reject) => {
          if (window.GgenDominationPanel) return resolve();
          const s = document.createElement('script');
          s.src = '/static/js/domination_panel.js?v=trace';
          s.onload = () => resolve();
          s.onerror = reject;
          document.body.appendChild(s);
        })"""
    )
    page.wait_for_function("() => !!window.GgenDominationPanel", timeout=10000)


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        live = browser.new_page(viewport={"width": 1280, "height": 900})
        open_stage(live, "https://ggendb.up.railway.app/domination/93010311")
        print("live client", json.dumps(client_crop(live)))
        local = browser.new_page(viewport={"width": 1280, "height": 900})
        open_stage(local, "http://127.0.0.1:5000/domination/93010311")
        print("local client", json.dumps(client_crop(local)))
        browser.close()


if __name__ == "__main__":
    main()
