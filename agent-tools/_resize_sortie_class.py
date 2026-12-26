"""Real in-game shots at non-1024 sizes, with no yellow guide."""
import io
import sys
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import domination_mode as dm

ASSETS = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets"
)
OUT = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check\resized")
OUT.mkdir(parents=True, exist_ok=True)
BASE = "http://127.0.0.1:5000"

SHOTS = {
    "expert9": ASSETS / "image-8e672cb3-a5f2-4720-8e88-81c37c923a9d.jpg",
    "used3": ASSETS / "image-77e985e3-b7c5-4af9-863a-831121351c91.jpg",
}
SIZES = [(1024, 471), (1280, 589), (1170, 538), (1920, 883), (800, 368), (1366, 768)]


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
    files = []
    for label, src in SHOTS.items():
        im = Image.open(src).convert("RGB")
        for w, h in SIZES:
            path = OUT / f"{label}_{w}x{h}.jpg"
            im.resize((w, h), Image.Resampling.LANCZOS).save(path, quality=90)
            files.append((label, w, h, path))
        png = OUT / f"{label}_1024x471.png"
        im.save(png)
        files.append((label, 1024, 471, png))

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.goto(BASE + "/domination/93010309", wait_until="networkidle", timeout=60000)
        hide_gate(page)
        page.wait_for_selector("#domPanelFile", timeout=25000)
        for label, w, h, path in files:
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
            orig_err = dm._normalize_panel_bytes(path.read_bytes())[1]
            if not info.get("preview"):
                print("CLIENT_REJECT", path.name, "orig", orig_err, info.get("status"))
                continue
            crop = bytes(info["bytes"])
            crop_err = dm._normalize_panel_bytes(crop)[1]
            print(
                "OK" if not crop_err else "SERVER_REJECT",
                path.name,
                info["natural"],
                "crop",
                crop_err or "OK",
                "orig",
                orig_err or "OK",
            )
        browser.close()


if __name__ == "__main__":
    main()
