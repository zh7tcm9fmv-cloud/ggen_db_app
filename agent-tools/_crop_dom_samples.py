"""Crop Used Formation and Sortie samples through the page cropper."""
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app")
OUT = ROOT / "agent-tools" / "crop_check"
OUT.mkdir(parents=True, exist_ok=True)

SAMPLES = [
    ("used_full", ROOT / "agent-tools" / "dom_sample_used_only.jpg"),
    ("used_title", ROOT / "agent-tools" / "dom_sample_miss_title.jpg"),
    ("used_soft", ROOT / "agent-tools" / "dom_sample_soft_top.jpg"),
    ("used_sample", ROOT / "agent-tools" / "dom_sample.b64"),
    ("sortie_probe", ROOT / "agent-tools" / "dom_sortie_full_probe.jpg"),
    ("sortie_ref", Path(r"C:\Users\Mikew0911\Desktop\ggen_db_images\images\Stages\Domination\domination_sortie_ref.webp")),
    ("used_ref", Path(r"C:\Users\Mikew0911\Desktop\ggen_db_images\images\Stages\Domination\domination_used_formation_ref.webp")),
    ("wrong_cut", ROOT / "agent-tools" / "dom_wrong_2.webp"),
    ("friend_full", ROOT / "agent-tools" / "dom_wrong_1.webp"),
]

JS = (ROOT / "static" / "js" / "domination_panel.js").read_text(encoding="utf-8")


def main():
    results = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.set_content("<html><body></body></html>")
        page.add_script_tag(content=JS)
        for name, path in SAMPLES:
            if not path.exists():
                results.append({"name": name, "error": "missing " + str(path)})
                continue
            if path.suffix == ".b64":
                results.append({"name": name, "skip": "b64"})
                continue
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
                    {"b64": __import__("base64").b64encode(data).decode("ascii"), "mime": mime, "name": path.name},
                )
                dest = OUT / (name + (".webp" if "webp" in info["type"] else ".jpg"))
                dest.write_bytes(__import__("base64").b64decode(info["b64"]))
                results.append({
                    "name": name,
                    "src": path.name,
                    "w": info["w"],
                    "h": info["h"],
                    "size": info["size"],
                    "box": info["box"],
                    "out": str(dest),
                })
            except Exception as e:
                results.append({"name": name, "src": path.name, "error": str(e)})
        browser.close()
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
