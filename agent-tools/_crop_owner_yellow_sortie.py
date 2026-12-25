import base64
import io
import json
from pathlib import Path

from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

ROOT = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app")
OUT = ROOT / "agent-tools" / "crop_check"
JS = (ROOT / "static" / "js" / "domination_panel.js").read_text(encoding="utf-8")
SRC = Path(r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-de53f1c4-8e48-4152-8447-0c530c7ff5ab.jpg")


def yellow_edges(im):
    w, h = im.size
    px = im.load()
    mask = [[False] * w for _ in range(h)]
    for y in range(h):
        for x in range(int(w * 0.45), w):
            r, g, b = px[x, y]
            if r > 210 and g > 190 and b < 90 and (r + g) > 420:
                mask[y][x] = True
    # outer line: first/last yellow on rows and columns inside the right panel
    rows = []
    for y in range(h):
        xs = [x for x in range(w) if mask[y][x]]
        if len(xs) >= 8:
            rows.append((y, min(xs), max(xs), len(xs)))
    cols = []
    for x in range(w):
        ys = [y for y in range(h) if mask[y][x]]
        if len(ys) >= 8:
            cols.append((x, min(ys), max(ys), len(ys)))
    return rows, cols


def main():
    im = Image.open(SRC).convert("RGB")
    rows, cols = yellow_edges(im)
    print("yellow rows", len(rows), "cols", len(cols))
    if rows:
        print("top row", rows[0], "bot row", rows[-1])
        # right edge x by row near top/mid/bot
        for y, left, right, n in rows[:: max(1, len(rows)//8)]:
            print(" row", y, "L", left, "R", right, "n", n)
    if cols:
        print("left col", cols[0], "right col", cols[-1])
        for x, top, bot, n in cols[:: max(1, len(cols)//6)]:
            print(" col", x, "T", top, "B", bot, "n", n)

    data = SRC.read_bytes()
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
              const file = new File([bytes], 'shot.jpg', { type: 'image/jpeg' });
              try {
                const out = await GgenDominationPanel.readPanel(file);
                const buf = await out.blob.arrayBuffer();
                return { ok: true, box: out.box, width: out.width, height: out.height, bytes: Array.from(new Uint8Array(buf)) };
              } catch (e) {
                return { ok: false, error: String(e && e.message || e) };
              }
            }""",
            {"b64": base64.b64encode(data).decode("ascii")},
        )
        browser.close()
    print("crop", {k: result.get(k) for k in ("ok", "error", "box", "width", "height")})
    if result.get("ok"):
        raw = bytes(result["bytes"])
        crop = Image.open(io.BytesIO(raw)).convert("RGB")
        crop.save(OUT / "owner_yellow_current_crop.jpg", quality=90)
        overlay = im.copy()
        draw = ImageDraw.Draw(overlay)
        box = result["box"]
        draw.rectangle([box["x"], box["y"], box["x"] + box["w"] - 1, box["y"] + box["h"] - 1], outline=(0, 255, 255), width=2)
        overlay.save(OUT / "owner_yellow_current_overlay.jpg", quality=90)
        print("saved crop", crop.size)


if __name__ == "__main__":
    main()
