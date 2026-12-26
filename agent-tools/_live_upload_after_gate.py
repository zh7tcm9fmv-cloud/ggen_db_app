from pathlib import Path

from playwright.sync_api import sync_playwright

SHOT = Path(r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-8e672cb3-a5f2-4720-8e88-81c37c923a9d.jpg")
OUT = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check")


def pass_gate(page):
    page.wait_for_timeout(400)
    page.evaluate(
        """() => {
          const ov = document.getElementById('humanGateOverlay');
          if (ov) {
            ov.style.display = 'none';
            ov.setAttribute('aria-hidden', 'true');
          }
          document.documentElement.classList.remove('human-gate-lock');
          document.body.classList.remove('human-gate-lock');
        }"""
    )


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.goto("https://ggendb.up.railway.app/domination/93010309", wait_until="networkidle")
        pass_gate(page)
        page.wait_for_selector("#domPanelFile", timeout=20000)
        page.set_input_files("#domPanelFile", str(SHOT))
        page.wait_for_function(
            """() => {
              const preview = document.querySelector('.dom-panel-preview');
              const status = document.getElementById('domPanelStatus');
              return !!preview || !!(status && status.textContent.trim());
            }""",
            timeout=20000,
        )
        info = page.evaluate(
            """() => {
              const preview = document.querySelector('.dom-panel-preview');
              const status = document.getElementById('domPanelStatus');
              return {
                preview: !!preview,
                natural: preview ? [preview.naturalWidth, preview.naturalHeight] : null,
                status: status ? status.textContent.trim() : '',
              };
            }"""
        )
        print("live upload", info)
        page.locator("#domPanelForm").screenshot(path=str(OUT / "live_expert9_form.png"))

        mobile = browser.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=3, is_mobile=True)
        mobile.goto("https://ggendb.up.railway.app/domination/93010309", wait_until="networkidle")
        pass_gate(mobile)
        mobile.wait_for_timeout(1200)
        art = mobile.evaluate(
            """() => {
              const pick = (sel) => [...document.querySelectorAll(sel)].map(img => ({
                sel, src: img.currentSrc || img.src,
                nw: img.naturalWidth, nh: img.naturalHeight,
                cw: Math.round(img.getBoundingClientRect().width),
                ch: Math.round(img.getBoundingClientRect().height),
              }));
              return {
                hero: pick('.dom-hero-banner'),
                map: pick('.dom-map-bg'),
                stage: pick('img[alt=\"STAGE 9\"], .dom-stage-icon, .dom-hero img'),
              };
            }"""
        )
        print("mobile art", art)
        map_el = mobile.locator(".dom-map-preview, .dom-map").first
        if map_el.count():
            map_el.scroll_into_view_if_needed()
            map_el.screenshot(path=str(OUT / "live_expert9_mobile_map.png"))
        mobile.screenshot(path=str(OUT / "live_expert9_mobile_full.png"), full_page=False)
        browser.close()


if __name__ == "__main__":
    main()
