"""Remove the owner-drawn yellow guide and retest crop/normalize."""
import sys
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import domination_mode as dm

ASSETS = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets"
)
OUT = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check")
SHOTS = [
    ASSETS / "image-a37625f0-907a-402a-95b4-5bff8fdd7445.jpg",
    ASSETS / "image-0b77b043-b6c6-40c0-bb83-c8be1274e0cc.jpg",
    ASSETS / "image-a5c4168b-44b9-48d5-b004-c9a1ea53f98b.jpg",
    ASSETS / "image-de53f1c4-8e48-4152-8447-0c530c7ff5ab.jpg",
]


def strip_yellow(im: Image.Image) -> Image.Image:
    rgb = im.convert("RGB")
    px = rgb.load()
    w, h = rgb.size
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            if r > 130 and g > 80 and b < 120 and r >= g - 10 and r > b + 35:
                # Sample a nearby inward pixel that is not amber.
                sx = min(w - 1, x + 6) if x < w * 0.7 else max(0, x - 6)
                sy = min(h - 1, y + 6) if y < h * 0.7 else max(0, y - 6)
                px[x, y] = px[sx, sy]
    return rgb


def hide_gate(page):
    page.evaluate(
        """() => {
          const ov = document.getElementById('humanGateOverlay');
          if (ov) ov.remove();
          document.documentElement.classList.remove('human-gate-lock');
          document.body.classList.remove('human-gate-open');
        }"""
    )


def main():
    paths = []
    for src in SHOTS:
        stripped = strip_yellow(Image.open(src))
        path = OUT / (src.stem + "_noyellow.jpg")
        stripped.save(path, quality=92)
        print(
            src.name,
            "orig_norm",
            dm._normalize_panel_bytes(src.read_bytes())[1] or "OK",
            "stripped_norm",
            dm._normalize_panel_bytes(path.read_bytes())[1] or "OK",
            "stripped_frame",
            dm._yellow_frame(stripped),
        )
        paths.append(path)

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.goto("https://ggendb.up.railway.app/domination/93010311", wait_until="networkidle", timeout=60000)
        hide_gate(page)
        page.wait_for_selector("#domPanelFile", timeout=25000)
        for path in paths:
            hide_gate(page)
            page.evaluate(
                """() => {
                  const status = document.getElementById('domPanelStatus');
                  if (status) status.textContent = '';
                  document.querySelectorAll('.dom-panel-preview').forEach((n) => n.remove());
                }"""
            )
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
                """async () => {
                  const preview = document.querySelector('.dom-panel-preview');
                  const status = document.getElementById('domPanelStatus');
                  if (!preview) return { preview: false, status: status ? status.textContent.trim() : '' };
                  const blob = await fetch(preview.src).then((r) => r.blob());
                  const buf = await blob.arrayBuffer();
                  return {
                    preview: true,
                    natural: [preview.naturalWidth, preview.naturalHeight],
                    bytes: Array.from(new Uint8Array(buf)),
                  };
                }"""
            )
            if not info.get("preview"):
                print("CLIENT_REJECT", path.name, info.get("status"))
                continue
            crop = bytes(info["bytes"])
            crop_path = OUT / (path.stem + "_crop.webp")
            crop_path.write_bytes(crop)
            print(
                "CLIENT_OK",
                path.name,
                info["natural"],
                "crop_norm",
                dm._normalize_panel_bytes(crop)[1] or "OK",
            )
        browser.close()


if __name__ == "__main__":
    main()
