from pathlib import Path

from playwright.sync_api import sync_playwright

SHOT = Path(r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-8e672cb3-a5f2-4720-8e88-81c37c923a9d.jpg")
OUT = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check")


def upload(page, url, shot_name):
    page.goto(url, wait_until="networkidle")
    page.wait_for_selector("#domPanelFile", timeout=25000)
    page.set_input_files("#domPanelFile", str(SHOT))
    page.wait_for_function(
        """() => {
          const preview = document.querySelector('.dom-panel-preview');
          const status = document.getElementById('domPanelStatus');
          const text = status ? status.textContent.trim() : '';
          return !!preview || !!text;
        }""",
        timeout=20000,
    )
    info = page.evaluate(
        """() => {
          const preview = document.querySelector('.dom-panel-preview');
          const status = document.getElementById('domPanelStatus');
          const scripts = [...document.scripts].map(s => s.src).filter(s => s.includes('domination'));
          return {
            preview: !!preview,
            natural: preview ? [preview.naturalWidth, preview.naturalHeight] : null,
            status: status ? status.textContent.trim() : '',
            scripts,
          };
        }"""
    )
    page.screenshot(path=str(OUT / shot_name), full_page=False)
    return info


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        desktop = browser.new_page(viewport={"width": 1280, "height": 900})
        print("live desktop", upload(desktop, "https://ggendb.up.railway.app/domination/93010309", "live_expert9_upload.png"))
        mobile = browser.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=3, is_mobile=True)
        mobile.goto("https://ggendb.up.railway.app/domination/93010309", wait_until="networkidle")
        mobile.wait_for_timeout(1500)
        art = mobile.evaluate(
            """() => {
              const imgs = [...document.querySelectorAll('img')].slice(0, 12).map(img => ({
                cls: img.className,
                src: img.currentSrc || img.src,
                nw: img.naturalWidth,
                nh: img.naturalHeight,
                cw: Math.round(img.getBoundingClientRect().width),
                ch: Math.round(img.getBoundingClientRect().height),
              }));
              const map = document.querySelector('.dom-map-bg, .dom-map-preview img, .dom-hero-banner');
              return { imgs, dpr: window.devicePixelRatio };
            }"""
        )
        print("mobile art", art)
        mobile.screenshot(path=str(OUT / "live_expert9_mobile.png"), full_page=False)
        browser.close()


if __name__ == "__main__":
    main()
