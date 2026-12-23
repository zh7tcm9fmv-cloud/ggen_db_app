#!/usr/bin/env python3
import base64
import json
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:5000"
CASES = [
    (
        r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-0b77b043-b6c6-40c0-bb83-c8be1274e0cc.jpg",
        r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\dom_crop_title_sample.png",
    ),
    (
        r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\dom_sample_2x.jpg",
        r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\dom_crop_title_2x.png",
    ),
    (
        r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\dom_sample_soft_top.jpg",
        r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\dom_crop_title_soft.png",
    ),
    (
        r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\dom_sample_miss_title.jpg",
        r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\dom_crop_title_miss.png",
    ),
]


def main():
    rows = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        for shot, out in CASES:
            page.goto(BASE + "/domination/93010304", wait_until="networkidle")
            page.wait_for_selector("#domPanelFile", timeout=20000)
            page.set_input_files("#domPanelFile", shot)
            page.wait_for_selector("img.dom-panel-preview", timeout=15000)
            info = page.evaluate(
                """() => {
                  const img = document.querySelector('img.dom-panel-preview');
                  const c = document.createElement('canvas');
                  c.width = img.naturalWidth; c.height = img.naturalHeight;
                  c.getContext('2d').drawImage(img, 0, 0);
                  return { w: img.naturalWidth, h: img.naturalHeight, data: c.toDataURL('image/png') };
                }"""
            )
            raw = base64.b64decode(info["data"].split(",", 1)[1])
            with open(out, "wb") as f:
                f.write(raw)
            rows.append({"out": out, "w": info["w"], "h": info["h"], "bytes": len(raw)})
        browser.close()
    print(json.dumps(rows, indent=2))


if __name__ == "__main__":
    main()
