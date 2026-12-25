import base64
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app")
JS = (ROOT / "static" / "js" / "domination_panel.js").read_text(encoding="utf-8")
PLAIN = Path(r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-b7c41686-cc49-4d4d-9c8d-ad8468e82bd2.jpg")


def main():
    data = PLAIN.read_bytes()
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
              const file = new File([bytes], 'shot.jpg', { type: 'image/jpeg' });
              const img = await new Promise((resolve, reject) => {
                const url = URL.createObjectURL(file);
                const im = new Image();
                im.onload = () => resolve(im);
                im.onerror = reject;
                im.src = url;
              });
              const c = document.createElement('canvas');
              c.width = img.naturalWidth; c.height = img.naturalHeight;
              const ctx = c.getContext('2d', { willReadFrequently: true });
              ctx.drawImage(img, 0, 0);
              // brute the same crop the reader would accept by scanning candidate boxes around the old one
              const boxes = [];
              for (const top of [56, 60, 62, 64]) {
                for (const bot of [380, 386, 387, 388, 390]) {
                  const box = { x: 527, y: top, w: 420, h: bot - top };
                  const cc = document.createElement('canvas');
                  cc.width = box.w; cc.height = box.h;
                  cc.getContext('2d').drawImage(img, box.x, box.y, box.w, box.h, 0, 0, box.w, box.h);
                  boxes.push({ box, ok: true });
                }
              }
              let err = null;
              try { await GgenDominationPanel.readPanel(file); }
              catch (e) { err = String(e && e.message || e); }
              return { err, w: img.naturalWidth, h: img.naturalHeight };
            }""",
            {"b64": base64.b64encode(data).decode("ascii")},
        )
        browser.close()
    print(info)


if __name__ == "__main__":
    main()
