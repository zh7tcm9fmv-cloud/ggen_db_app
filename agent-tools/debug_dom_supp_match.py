# -*- coding: utf-8 -*-
import base64
from playwright.sync_api import sync_playwright

SHOT = r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-be822252-f3e1-4771-98cc-eda81cd12c9e.jpg"

JS = r"""
async (b64) => {
  const bin = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
  const file = new File([bin], 'formation.jpg', { type: 'image/jpeg' });
  const index = await window.GgenDominationFormation.ensureIndex('EN');
  const url = URL.createObjectURL(file);
  const img = await new Promise((res, rej) => { const i = new Image(); i.onload = () => res(i); i.onerror = rej; i.src = url; });
  const canvas = document.createElement('canvas');
  canvas.width = img.naturalWidth; canvas.height = img.naturalHeight;
  canvas.getContext('2d').drawImage(img, 0, 0);
  // stage1 supporter card approx
  const boxes = [[392, 188, 78, 46], [400, 190, 70, 40], [748, 188, 78, 46]];
  function prep(sx, sy, sw, sh) {
    const size = 32;
    const c = document.createElement('canvas');
    c.width = size; c.height = size;
    const ctx = c.getContext('2d', { willReadFrequently: true });
    ctx.drawImage(canvas, sx, sy, sw, sh, 0, 0, size, size);
    const data = ctx.getImageData(0, 0, size, size).data;
    const vec = new Float32Array(size * size * 3);
    let sum = 0;
    for (let i = 0; i < size * size; i++) {
      vec[i*3] = data[i*4]; vec[i*3+1] = data[i*4+1]; vec[i*3+2] = data[i*4+2];
      sum += vec[i*3]+vec[i*3+1]+vec[i*3+2];
    }
    const mean = sum / vec.length;
    let norm = 0;
    for (let i = 0; i < vec.length; i++) { vec[i] -= mean; norm += vec[i]*vec[i]; }
    norm = Math.sqrt(norm) || 1;
    for (let i = 0; i < vec.length; i++) vec[i] /= norm;
    return vec;
  }
  function dot(a,b){ let s=0; for (let i=0;i<a.length;i++) s+=a[i]*b[i]; return s; }
  return boxes.map(box => {
    const vec = prep(box[0], box[1], box[2], box[3]);
    const ranked = index.supporters.map(row => ({ name: row.name, score: dot(vec, row.vec) })).sort((a,b) => b.score - a.score).slice(0, 3);
    return { box, ranked: ranked.map(r => ({ name: r.name, score: Math.round(r.score*1000)/1000 })) };
  });
}
"""

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()
    page.goto("http://127.0.0.1:5000/domination", wait_until="networkidle", timeout=60000)
    page.add_script_tag(url="http://127.0.0.1:5000/static/js/domination_formation.js")
    page.wait_for_function("() => window.GgenDominationFormation")
    print(page.evaluate(JS, base64.b64encode(open(SHOT, "rb").read()).decode("ascii")))
    browser.close()
