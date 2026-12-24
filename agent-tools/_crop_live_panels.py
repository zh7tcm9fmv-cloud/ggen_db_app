"""Re-run the page cropper on live posts and the known cut-off shot."""
import base64
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app")
JS = (ROOT / "static" / "js" / "domination_panel.js").read_text(encoding="utf-8")
SAMPLES = [
    ROOT / "agent-tools" / "crop_check" / "live_panel_a.webp",
    ROOT / "agent-tools" / "crop_check" / "live_panel_b.webp",
    ROOT / "agent-tools" / "dom_wrong_2.webp",
    ROOT / "agent-tools" / "crop_check" / "sortie_probe.webp",
    ROOT / "agent-tools" / "crop_check" / "used_full.webp",
]


def main():
    results = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.set_content("<html><body></body></html>")
        page.add_script_tag(content=JS)
        for path in SAMPLES:
            data = path.read_bytes()
            try:
                info = page.evaluate(
                    """async ({b64, name}) => {
                      const bin = atob(b64);
                      const bytes = new Uint8Array(bin.length);
                      for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
                      const file = new File([bytes], name, { type: 'image/webp' });
                      const out = await GgenDominationPanel.readPanel(file);
                      return { w: out.width, h: out.height, type: out.type, size: out.blob.size, box: out.box };
                    }""",
                    {"b64": base64.b64encode(data).decode("ascii"), "name": path.name},
                )
                results.append({"name": path.name, **info})
            except Exception as e:
                results.append({"name": path.name, "error": str(e).split("\n", 1)[0]})
        browser.close()
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
