#!/usr/bin/env python3
import base64
import json
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:5000"
SHOT = r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-0b77b043-b6c6-40c0-bb83-c8be1274e0cc.jpg"
OUT = r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\dom_crop_now.png"


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(BASE + "/domination/93010304", wait_until="networkidle")
        page.wait_for_selector("#domPanelFile", timeout=20000)
        page.set_input_files("#domPanelFile", SHOT)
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
        with open(OUT, "wb") as f:
            f.write(raw)
        print(json.dumps({"w": info["w"], "h": info["h"], "ratio": round(info["w"] / info["h"], 3)}))
        browser.close()


if __name__ == "__main__":
    main()
