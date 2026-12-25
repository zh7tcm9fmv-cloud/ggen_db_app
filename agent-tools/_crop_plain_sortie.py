import base64
import io
from pathlib import Path

from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

ROOT = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app")
OUT = ROOT / "agent-tools" / "crop_check"
JS = (ROOT / "static" / "js" / "domination_panel.js").read_text(encoding="utf-8")
PLAIN = Path(r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-b7c41686-cc49-4d4d-9c8d-ad8468e82bd2.jpg")
ANN = Path(r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-de53f1c4-8e48-4152-8447-0c530c7ff5ab.jpg")


def crop(page, path):
    data = path.read_bytes()
    result = page.evaluate(
        """async ({b64}) => {
          const bin = atob(b64);
          const bytes = new Uint8Array(bin.length);
          for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
          const file = new File([bytes], 'shot.jpg', { type: 'image/jpeg' });
          const out = await GgenDominationPanel.readPanel(file);
          const buf = await out.blob.arrayBuffer();
          return { box: out.box, bytes: Array.from(new Uint8Array(buf)) };
        }""",
        {"b64": base64.b64encode(data).decode("ascii")},
    )
    return result


def main():
    plain = Image.open(PLAIN).convert("RGB")
    ann = Image.open(ANN).convert("RGB")
    # intended yellow interior, just inside the marker
    intended = ann.crop((530, 64, 944, 386))
    intended.save(OUT / "owner_yellow_intended.jpg", quality=92)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.set_content("<html><body></body></html>")
        page.add_script_tag(content=JS)
        result = crop(page, PLAIN)
        browser.close()
    raw = bytes(result["bytes"])
    cur = Image.open(io.BytesIO(raw)).convert("RGB")
    cur.save(OUT / "owner_plain_current_crop.jpg", quality=92)
    overlay = plain.copy()
    draw = ImageDraw.Draw(overlay)
    box = result["box"]
    draw.rectangle([box["x"], box["y"], box["x"] + box["w"] - 1, box["y"] + box["h"] - 1], outline=(0, 255, 255), width=2)
    # yellow target from annotated shot, same framing
    draw.rectangle([528, 62, 946, 388], outline=(255, 220, 0), width=1)
    overlay.save(OUT / "owner_plain_current_overlay.jpg", quality=92)
    print("box", box, "crop", cur.size, "intended", intended.size)


if __name__ == "__main__":
    main()
