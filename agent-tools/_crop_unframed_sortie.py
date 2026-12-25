import base64
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app")
SRC = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-b7c41686-cc49-4d4d-9c8d-ad8468e82bd2.jpg"
)
JS = (ROOT / "static" / "js" / "domination_panel.js").read_text(encoding="utf-8")


def main():
    data = SRC.read_bytes()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.set_content("<html><body></body></html>")
        page.add_script_tag(content=JS)
        info = page.evaluate(
            """async ({b64}) => {
              const bin = atob(b64);
              const bytes = new Uint8Array(bin.length);
              for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
              const file = new File([bytes], 'sortie.jpg', { type: 'image/jpeg' });
              const img = await new Promise((resolve, reject) => {
                const url = URL.createObjectURL(file);
                const el = new Image();
                el.onload = () => { URL.revokeObjectURL(url); resolve(el); };
                el.onerror = () => { URL.revokeObjectURL(url); reject(new Error('image')); };
                el.src = url;
              });
              const w = img.naturalWidth, h = img.naturalHeight;
              const c = document.createElement('canvas');
              c.width = w; c.height = h;
              const ctx = c.getContext('2d', { willReadFrequently: true });
              ctx.drawImage(img, 0, 0);
              const shot = { canvas: c, ctx, scale: 1, srcW: w, srcH: h };
              let cropError = '';
              let box = null;
              try {
                const out = await GgenDominationPanel.readPanel(file);
                box = out.box;
              } catch (e) {
                cropError = String(e && e.message || e);
              }
              return {
                w, h,
                frame: null,
                panel: GgenDominationPanel.findPanel(shot),
                cropError,
                box,
              };
            }""",
            {"b64": base64.b64encode(data).decode("ascii")},
        )
        browser.close()
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()
