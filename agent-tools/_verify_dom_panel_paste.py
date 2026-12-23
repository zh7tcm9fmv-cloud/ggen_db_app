#!/usr/bin/env python3
import json
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:5000"
STAGE = "93010701"
SHOT = r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-0b77b043-b6c6-40c0-bb83-c8be1274e0cc.jpg"
OUT = r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\dom_panel_paste.png"


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.goto(BASE + "/domination/" + STAGE, wait_until="networkidle")
        page.wait_for_selector("#domPanelForm", timeout=20000)
        pin = page.locator("img.dom-panel-pin")
        pin_info = None
        if pin.count():
            pin_info = pin.first.evaluate(
                "img => ({w: img.naturalWidth, h: img.naturalHeight, src: img.currentSrc || img.src, complete: img.complete})"
            )
        drop = page.locator("#domPanelDrop").inner_text()
        file_visible = page.locator("#domPanelFile").evaluate(
            """el => {
              const s = getComputedStyle(el);
              return {opacity: s.opacity, w: el.getBoundingClientRect().width, h: el.getBoundingClientRect().height};
            }"""
        )
        with open(SHOT, "rb") as f:
            raw = f.read()
        import base64
        b64 = base64.b64encode(raw).decode("ascii")
        page.evaluate(
            """(b64) => {
              const bin = atob(b64);
              const bytes = new Uint8Array(bin.length);
              for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
              const file = new File([bytes], 'paste.jpg', { type: 'image/jpeg' });
              const ev = new Event('paste', { bubbles: true, cancelable: true });
              Object.defineProperty(ev, 'clipboardData', {
                value: {
                  items: [{ type: 'image/jpeg', getAsFile: () => file }],
                },
              });
              document.dispatchEvent(ev);
            }""",
            b64,
        )
        page.wait_for_selector("img.dom-panel-preview", timeout=15000)
        preview = page.locator("img.dom-panel-preview").evaluate(
            "img => ({w: img.naturalWidth, h: img.naturalHeight})"
        )
        page.screenshot(path=OUT, full_page=True)
        browser.close()
    print(json.dumps({
        "drop": drop,
        "file_visible": file_visible,
        "pin": pin_info,
        "paste_preview": preview,
    }, indent=2))


if __name__ == "__main__":
    main()
