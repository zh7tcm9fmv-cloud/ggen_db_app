import base64
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app")
OUT = ROOT / "agent-tools" / "crop_check"
JS = (ROOT / "static" / "js" / "domination_panel.js").read_text(encoding="utf-8")

SAMPLES = [
    ("owner_jpg", Path(r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-a5c4168b-44b9-48d5-b004-c9a1ea53f98b.jpg")),
    ("owner_full_webp", Path(r"C:\Users\Mikew0911\Desktop\ggen_db_images\images\Stages\Domination\domination_sortie_ref_full.webp")),
    ("owner_panel_webp", Path(r"C:\Users\Mikew0911\Desktop\ggen_db_images\images\Stages\Domination\domination_sortie_ref.webp")),
    ("used_full", Path(r"C:\Users\Mikew0911\Desktop\ggen_db_images\images\Stages\Domination\domination_used_formation_ref_full.webp")),
]


def main():
    results = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.set_content("<html><body></body></html>")
        page.add_script_tag(content=JS)
        for name, path in SAMPLES:
            data = path.read_bytes()
            mime = "image/jpeg" if path.suffix.lower() in (".jpg", ".jpeg") else "image/webp"
            try:
                info = page.evaluate(
                    """async ({b64, mime, name}) => {
                      const bin = atob(b64);
                      const bytes = new Uint8Array(bin.length);
                      for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
                      const file = new File([bytes], name, { type: mime });
                      const out = await GgenDominationPanel.readPanel(file);
                      const buf = await out.blob.arrayBuffer();
                      const u8 = new Uint8Array(buf);
                      let s = '';
                      for (let i = 0; i < u8.length; i++) s += String.fromCharCode(u8[i]);
                      return { w: out.width, h: out.height, type: out.type, size: out.blob.size, box: out.box, b64: btoa(s) };
                    }""",
                    {"b64": base64.b64encode(data).decode("ascii"), "mime": mime, "name": path.name},
                )
                dest = OUT / (name + "_now.webp")
                dest.write_bytes(base64.b64decode(info["b64"]))
                results.append({
                    "name": name,
                    "w": info["w"],
                    "h": info["h"],
                    "size": info["size"],
                    "box": info["box"],
                    "out": str(dest),
                })
            except Exception as e:
                results.append({"name": name, "error": str(e)})
        browser.close()
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
