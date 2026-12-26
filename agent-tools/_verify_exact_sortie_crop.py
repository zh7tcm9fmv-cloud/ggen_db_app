from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app")
ASSETS = Path(r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets")
OUT = ROOT / "agent-tools" / "crop_check"
FILES = {
    "expert9": ASSETS / "image-8e672cb3-a5f2-4720-8e88-81c37c923a9d.jpg",
    "yellow": ASSETS / "image-de53f1c4-8e48-4152-8447-0c530c7ff5ab.jpg",
    "prev": ASSETS / "image-b7c41686-cc49-4d4d-9c8d-ad8468e82bd2.jpg",
    "used": ASSETS / "image-0b77b043-b6c6-40c0-bb83-c8be1274e0cc.jpg",
}


def hide_gate(page):
    page.evaluate(
        """() => {
          const ov = document.getElementById('humanGateOverlay');
          if (ov) { ov.style.display = 'none'; ov.setAttribute('aria-hidden', 'true'); }
          document.documentElement.classList.remove('human-gate-lock');
        }"""
    )


def crop_file(page, path):
    return page.evaluate(
        """async (b64) => {
          const bin = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
          const file = new File([bin], 'shot.jpg', { type: 'image/jpeg' });
          const out = await window.GgenDominationPanel.readPanel(file);
          return { w: out.width, h: out.height, box: out.box, type: out.type, size: out.blob.size };
        }""",
        __import__("base64").b64encode(path.read_bytes()).decode("ascii"),
    )


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.goto("http://127.0.0.1:5000/domination/93010309", wait_until="networkidle")
        hide_gate(page)
        page.wait_for_function("() => window.GgenDominationPanel || document.getElementById('domPanelFile')", timeout=20000)
        page.evaluate(
            """() => new Promise((resolve, reject) => {
              if (window.GgenDominationPanel) return resolve();
              const s = document.createElement('script');
              s.src = '/static/js/domination_panel.js?v=exact';
              s.onload = () => resolve();
              s.onerror = reject;
              document.body.appendChild(s);
            })"""
        )
        page.wait_for_function("() => !!window.GgenDominationPanel", timeout=10000)
        for name, path in FILES.items():
            try:
                info = crop_file(page, path)
                print(name, info)
            except Exception as exc:
                print(name, "FAIL", exc)

        page.set_input_files("#domPanelFile", str(FILES["expert9"]))
        page.wait_for_function(
            """() => {
              const preview = document.querySelector('.dom-panel-preview');
              const status = document.getElementById('domPanelStatus');
              return !!preview || !!(status && status.textContent.trim());
            }""",
            timeout=20000,
        )
        ui = page.evaluate(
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
        print("ui expert9", ui)
        if page.locator(".dom-panel-preview").count():
            page.locator(".dom-panel-preview").screenshot(path=str(OUT / "local_exact_expert9_preview.png"))

        mobile = browser.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=3, is_mobile=True)
        mobile.goto("http://127.0.0.1:5000/domination/93010309", wait_until="networkidle")
        hide_gate(mobile)
        mobile.wait_for_selector(".dom-detail-thumb", timeout=20000)
        thumb = mobile.evaluate(
            """() => {
              const img = document.querySelector('.dom-detail-thumb');
              const r = img.getBoundingClientRect();
              return {
                nw: img.naturalWidth, nh: img.naturalHeight,
                cw: Math.round(r.width), ch: Math.round(r.height),
                cssW: getComputedStyle(img).width,
              };
            }"""
        )
        print("mobile thumb", thumb)
        mobile.locator(".dom-detail-thumb").screenshot(path=str(OUT / "local_mobile_stage_thumb.png"))
        mobile.screenshot(path=str(OUT / "local_mobile_stage_top.png"))
        browser.close()


if __name__ == "__main__":
    main()
