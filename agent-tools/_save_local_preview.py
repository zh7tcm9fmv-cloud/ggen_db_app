import base64
from pathlib import Path

from playwright.sync_api import sync_playwright

SHOT = Path(r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-8e672cb3-a5f2-4720-8e88-81c37c923a9d.jpg")
OUT = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check\local_exact_expert9_crop.webp")

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    page.goto("http://127.0.0.1:5000/domination/93010309", wait_until="networkidle")
    page.evaluate(
        """() => {
          const ov = document.getElementById('humanGateOverlay');
          if (ov) { ov.style.display = 'none'; ov.setAttribute('aria-hidden', 'true'); }
        }"""
    )
    page.add_script_tag(url="/static/js/domination_panel.js?v=exact3")
    page.wait_for_function("() => !!window.GgenDominationPanel")
    data = page.evaluate(
        """async (b64) => {
          const bin = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
          const file = new File([bin], 'shot.jpg', { type: 'image/jpeg' });
          const out = await window.GgenDominationPanel.readPanel(file);
          const buf = await out.blob.arrayBuffer();
          const bytes = new Uint8Array(buf);
          let s = '';
          for (let i = 0; i < bytes.length; i++) s += String.fromCharCode(bytes[i]);
          return { b64: btoa(s), box: out.box, w: out.width, h: out.height };
        }""",
        base64.b64encode(SHOT.read_bytes()).decode("ascii"),
    )
    OUT.write_bytes(base64.b64decode(data["b64"]))
    print(data["box"], data["w"], data["h"], OUT.stat().st_size)
    browser.close()
