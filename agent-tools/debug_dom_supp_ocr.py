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
  canvas.getContext('2d').drawImage(img, 0, 0);
  function crop(x,y,w,h, scale) {
    const c = document.createElement('canvas');
    c.width = Math.round(w * scale); c.height = Math.round(h * scale);
    const ctx = c.getContext('2d');
    ctx.imageSmoothingEnabled = false;
    ctx.drawImage(canvas, x, y, w, h, 0, 0, c.width, c.height);
    return c;
  }
  if (!window.Tesseract) {
    await new Promise((res, rej) => { const s = document.createElement('script'); s.src = 'https://cdn.jsdelivr.net/npm/tesseract.js@5/dist/tesseract.min.js'; s.onload = res; s.onerror = rej; document.head.appendChild(s); });
  }
  const worker = await Tesseract.createWorker('eng');
  const bands = [
    ['s1', 378, 214, 118, 28],
    ['s1b', 370, 200, 130, 42],
    ['title', 160, 108, 250, 28],
    ['s2', 736, 214, 118, 28]
  ];
  const out = [];
  for (const [name, x, y, w, h] of bands) {
    const c = crop(x, y, w, h, 3);
    const res = await worker.recognize(c);
    out.push({ name, text: res.data.text });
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
