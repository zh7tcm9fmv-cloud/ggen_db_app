"""Client-accepted crops that the server would reject on post."""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import domination_mode as dm

ASSETS = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets"
)
OUT = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check\all_crops")
OUT.mkdir(parents=True, exist_ok=True)
BASE = "https://ggendb.up.railway.app"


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
    shots = sorted(ASSETS.glob("image-*.jpg"))
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.goto(BASE + "/domination/93010311", wait_until="networkidle", timeout=60000)
        hide_gate(page)
        page.wait_for_selector("#domPanelFile", timeout=25000)
        for shot in shots:
            hide_gate(page)
            page.evaluate(
                """() => {
                  const status = document.getElementById('domPanelStatus');
                  if (status) status.textContent = '';
                  document.querySelectorAll('.dom-panel-preview').forEach((n) => n.remove());
                }"""
            )
            page.set_input_files("#domPanelFile", str(shot))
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
                    type: blob.type,
                    size: blob.size,
                    natural: [preview.naturalWidth, preview.naturalHeight],
                    bytes: Array.from(new Uint8Array(buf)),
                  };
                }"""
            )
            if not info.get("preview"):
                print("CLIENT_REJECT", shot.name)
                continue
            raw = bytes(info["bytes"])
            (OUT / (shot.stem + ".webp")).write_bytes(raw)
            out, err = dm._normalize_panel_bytes(raw)
            orig_out, orig_err = dm._normalize_panel_bytes(shot.read_bytes())
            flag = "OK" if out else "SERVER_REJECT"
            print(
                flag,
                shot.name,
                info["natural"],
                info["type"],
                "crop_norm",
                "OK" if out else err,
                "orig_norm",
                "OK" if orig_out else orig_err,
            )
        browser.close()


if __name__ == "__main__":
    main()
