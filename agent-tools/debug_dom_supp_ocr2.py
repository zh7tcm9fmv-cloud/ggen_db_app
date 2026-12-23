# -*- coding: utf-8 -*-
import base64
from playwright.sync_api import sync_playwright

SHOT = r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-be822252-f3e1-4771-98cc-eda81cd12c9e.jpg"

JS = r"""
async (b64) => {
  const bin = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
  const url = URL.createObjectURL(new Blob([bin], { type: 'image/jpeg' }));
  const img = await new Promise((res, rej) => { const i = new Image(); i.onload = () => res(i); i.onerror = rej; i.src = url; });
  const canvas = document.createElement('canvas');
  canvas.width = img.naturalWidth; canvas.height = img.naturalHeight;
  const ctx = canvas.getContext('2d');
  ctx.drawImage(img, 0, 0);
  function prep(x, y, w, h) {
    const scale = 4;
    const c = document.createElement('canvas');
    c.width = w * scale; c.height = h * scale;
    const cctx = c.getContext('2d');
    cctx.imageSmoothingEnabled = false;
    cctx.drawImage(canvas, x, y, w, h, 0, 0, c.width, c.height);
    const im = cctx.getImageData(0, 0, c.width, c.height);
    for (let i = 0; i < im.data.length; i += 4) {
      const g = (im.data[i] + im.data[i+1] + im.data[i+2]) / 3;
      const v = g > 150 ? 0 : 255;
      im.data[i] = im.data[i+1] = im.data[i+2] = v;
    }
    cctx.putImageData(im, 0, 0);
    return c;
  }
  if (!window.Tesseract) {
    await new Promise((res, rej) => { const s = document.createElement('script'); s.src = 'https://cdn.jsdelivr.net/npm/tesseract.js@5/dist/tesseract.min.js'; s.onload = res; s.onerror = rej; document.head.appendChild(s); });
  }
  const worker = await Tesseract.createWorker('eng');
  await worker.setParameters({ tessedit_char_whitelist: 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 ' });
  const bands = [[430, 216, 62, 18], [418, 214, 78, 22], [788, 216, 62, 18]];
  const out = [];
  for (const b of bands) {
    const res = await worker.recognize(prep(b[0], b[1], b[2], b[3]));
    out.push(res.data.text);
  }
  await worker.terminate();
  return out;
}
"""

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()
    page.goto("http://127.0.0.1:5000/domination", wait_until="domcontentloaded", timeout=60000)
    print(page.evaluate(JS, base64.b64encode(open(SHOT, "rb").read()).decode("ascii")))
    browser.close()
