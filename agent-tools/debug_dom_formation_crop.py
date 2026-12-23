# -*- coding: utf-8 -*-
import base64
from playwright.sync_api import sync_playwright

SHOT = r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-be822252-f3e1-4771-98cc-eda81cd12c9e.jpg"
OUT = r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\notice_1223\formation_list\browser_u0.png"

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()
    page.goto("http://127.0.0.1:5000/domination", wait_until="domcontentloaded", timeout=60000)
    b64 = base64.b64encode(open(SHOT, "rb").read()).decode("ascii")
    data = page.evaluate(
        """async (b64) => {
          const bin = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
          const url = URL.createObjectURL(new Blob([bin], { type: 'image/jpeg' }));
          const img = await new Promise((res, rej) => { const i = new Image(); i.onload = () => res(i); i.onerror = rej; i.src = url; });
          const c = document.createElement('canvas');
          c.width = img.naturalWidth; c.height = img.naturalHeight;
          const ctx = c.getContext('2d');
          ctx.drawImage(img, 0, 0);
          const crop = document.createElement('canvas');
          crop.width = 34; crop.height = 34;
          crop.getContext('2d').drawImage(c, 181, 154, 34, 34, 0, 0, 34, 34);
          const px = ctx.getImageData(190, 165, 1, 1).data;
          return { png: crop.toDataURL('image/png'), px: [px[0], px[1], px[2]], w: img.naturalWidth };
        }""",
        b64,
    )
    open(OUT, "wb").write(base64.b64decode(data["png"].split(",", 1)[1]))
    print(data["w"], data["px"])
    browser.close()
