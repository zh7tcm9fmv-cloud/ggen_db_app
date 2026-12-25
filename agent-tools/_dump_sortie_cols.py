import base64
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app")
PLAIN = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-b7c41686-cc49-4d4d-9c8d-ad8468e82bd2.jpg"
)
JS = (ROOT / "static" / "js" / "domination_panel.js").read_text(encoding="utf-8")
# expose internals for measurement only
JS = JS.replace(
    "global.GgenDominationPanel = {",
    "global.__sortieProbe = { canvasOf: canvasOf, sortieCardColumns: sortieCardColumns };\n  global.GgenDominationPanel = {",
)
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
          const blob = new Blob([bytes], { type: 'image/jpeg' });
          const url = URL.createObjectURL(blob);
          const img = await new Promise((resolve, reject) => {
            const el = new Image();
            el.onload = () => resolve(el);
            el.onerror = reject;
            el.src = url;
          });
          const shot = globalThis.__sortieProbe.canvasOf(img);
          const data = shot.ctx.getImageData(0, 0, shot.canvas.width, shot.canvas.height).data;
          const cols = globalThis.__sortieProbe.sortieCardColumns(data, shot.canvas.width, shot.canvas.height);
          return {
            scale: shot.scale,
            w: shot.canvas.width,
            h: shot.canvas.height,
            cols,
            gap: cols ? (cols[4] - cols[0]) / 4 : null,
          };
        }""",
        {"b64": base64.b64encode(data).decode("ascii")},
    )
    browser.close()
print(json.dumps(result, indent=2))
if result.get("cols"):
    cols = result["cols"]
    gap = (cols[4] - cols[0]) / 4
    left = round(cols[0] - gap * 0.18)
    right = round(cols[4] + gap * 1.02)
    print("computed", left, right, "gap", gap)
