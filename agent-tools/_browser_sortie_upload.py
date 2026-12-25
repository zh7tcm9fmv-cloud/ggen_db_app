from pathlib import Path

from playwright.sync_api import sync_playwright

OUT = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check")
UNFRAMED = Path(r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-b7c41686-cc49-4d4d-9c8d-ad8468e82bd2.jpg")
USED = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_images\images\Stages\Domination\domination_used_formation_ref_full.webp")


def upload(page, path):
    page.set_input_files("#domPanelFile", str(path))
    page.wait_for_function(
        """() => {
          const preview = document.querySelector('.dom-panel-preview');
          const status = document.getElementById('domPanelStatus');
          const text = status ? status.textContent.trim() : '';
          return !!preview || !!text;
        }""",
        timeout=15000,
    )
    return page.evaluate(
        """() => {
          const preview = document.querySelector('.dom-panel-preview');
          const status = document.getElementById('domPanelStatus');
          return {
            preview: !!preview,
            src: preview ? preview.getAttribute('src') : '',
            natural: preview ? [preview.naturalWidth, preview.naturalHeight] : null,
            status: status ? status.textContent.trim() : '',
          };
        }"""
    )


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1400, "height": 900})
        page.goto("http://127.0.0.1:5000/domination/93010701", wait_until="networkidle")
        page.wait_for_selector("#domPanelFile", timeout=20000)
        unframed = upload(page, UNFRAMED)
        page.locator("#domPanelForm").screenshot(path=str(OUT / "upload_unframed_preview.png"))
        page.reload(wait_until="networkidle")
        page.wait_for_selector("#domPanelFile", timeout=20000)
        used = upload(page, USED)
        page.locator("#domPanelForm").screenshot(path=str(OUT / "upload_used_preview.png"))
        browser.close()
    print("unframed", unframed)
    print("used", used)


if __name__ == "__main__":
    main()
