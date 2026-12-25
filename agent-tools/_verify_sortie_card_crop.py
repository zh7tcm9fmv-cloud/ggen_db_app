import base64
import io
import json
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

import domination_mode

ROOT = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app")
OUT = ROOT / "agent-tools" / "crop_check"
JS = (ROOT / "static" / "js" / "domination_panel.js").read_text(encoding="utf-8")

SAMPLES = {
    "unframed": Path(r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-b7c41686-cc49-4d4d-9c8d-ad8468e82bd2.jpg"),
    "framed": Path(r"C:\Users\Mikew0911\Desktop\ggen_db_images\images\Stages\Domination\domination_sortie_ref_full.webp"),
    "used": Path(r"C:\Users\Mikew0911\Desktop\ggen_db_images\images\Stages\Domination\domination_used_formation_ref_full.webp"),
    "usedpanel": Path(r"C:\Users\Mikew0911\Desktop\ggen_db_images\images\Stages\Domination\domination_used_formation_ref.webp"),
    "panel": Path(r"C:\Users\Mikew0911\Desktop\ggen_db_images\images\Stages\Domination\domination_sortie_ref.webp"),
}


def crop_one(page, path: Path):
    data = path.read_bytes()
    mime = "image/jpeg" if path.suffix.lower() in {".jpg", ".jpeg"} else "image/webp"
    return page.evaluate(
        """async ({b64, mime}) => {
          const bin = atob(b64);
          const bytes = new Uint8Array(bin.length);
          for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
          const file = new File([bytes], 'shot', { type: mime });
          try {
            const out = await GgenDominationPanel.readPanel(file);
            const buf = await out.blob.arrayBuffer();
            const arr = Array.from(new Uint8Array(buf));
            return { ok: true, box: out.box, width: out.width, height: out.height, type: out.type, bytes: arr };
          } catch (e) {
            return { ok: false, error: String(e && e.message || e) };
          }
        }""",
        {"b64": base64.b64encode(data).decode("ascii"), "mime": mime},
    )


def main():
    report = {}
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.set_content("<html><body></body></html>")
        page.add_script_tag(content=JS)
        for name, path in SAMPLES.items():
            result = crop_one(page, path)
            entry = {k: result.get(k) for k in ("ok", "error", "box", "width", "height", "type")}
            if result.get("ok"):
                raw = bytes(result["bytes"])
                crop_path = OUT / f"{name}_accepted.webp"
                crop_path.write_bytes(raw)
                im = Image.open(io.BytesIO(raw))
                entry["crop_size"] = list(im.size)
                norm, err = domination_mode._normalize_panel_bytes(raw)
                entry["server"] = "ok" if norm else err
                entry["card"] = domination_mode._panel_looks_card_sortie(im)
                entry["framed"] = domination_mode._panel_looks_framed_sortie(im)
                entry["used"] = domination_mode._panel_looks_used_formation(im)
            report[name] = entry
        browser.close()
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
