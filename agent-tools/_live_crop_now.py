import base64
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

JS = urllib.request.urlopen(
    "https://ggendb.up.railway.app/static/js/domination_panel.js", timeout=25
).read().decode("utf-8", "replace")
SHOTS = {
    "expert9": Path(r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-8e672cb3-a5f2-4720-8e88-81c37c923a9d.jpg"),
    "yellow": Path(r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-de53f1c4-8e48-4152-8447-0c530c7ff5ab.jpg"),
    "prev": Path(r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-b7c41686-cc49-4d4d-9c8d-ad8468e82bd2.jpg"),
}


def main():
    print("live recover", "recoverSortieColumns" in JS)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.set_content("<html><body></body></html>")
        page.add_script_tag(content=JS)
        for name, path in SHOTS.items():
            if not path.exists():
                print(name, "missing")
                continue
            info = page.evaluate(
                """async ({b64}) => {
                  const bin = atob(b64);
                  const bytes = new Uint8Array(bin.length);
                  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
                  const file = new File([bytes], 'shot.jpg', { type: 'image/jpeg' });
                  try {
                    const out = await GgenDominationPanel.readPanel(file);
                    return { ok: true, box: out.box, w: out.width, h: out.height };
                  } catch (e) {
                    return { ok: false, error: String(e && e.message || e) };
                  }
                }""",
                {"b64": base64.b64encode(path.read_bytes()).decode("ascii")},
            )
            print(name, info)
        browser.close()


if __name__ == "__main__":
    main()
