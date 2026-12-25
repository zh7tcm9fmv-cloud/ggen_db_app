import base64
import json
import subprocess
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app")
PLAIN = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-b7c41686-cc49-4d4d-9c8d-ad8468e82bd2.jpg"
)
JS = subprocess.check_output(["git", "show", "HEAD:static/js/domination_panel.js"], cwd=ROOT).decode("utf-8")
data = PLAIN.read_bytes()

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    page.set_content("<html><body></body></html>")
    page.add_script_tag(content=JS)
    result = page.evaluate(
        """async ({b64}) => {
          const bin = atob(b64);
          const bytes = new Uint8Array(bin.length);
          for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
          const file = new File([bytes], 'shot', { type: 'image/jpeg' });
          try {
            const out = await GgenDominationPanel.readPanel(file);
            return { ok: true, box: out.box, width: out.width, height: out.height };
          } catch (e) {
            return { ok: false, error: String(e && e.message || e) };
          }
        }""",
        {"b64": base64.b64encode(data).decode("ascii")},
    )
    browser.close()
print(json.dumps(result, indent=2))
