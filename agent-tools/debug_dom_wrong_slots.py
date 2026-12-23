# -*- coding: utf-8 -*-
import base64
from playwright.sync_api import sync_playwright

SHOT = r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets\image-be822252-f3e1-4771-98cc-eda81cd12c9e.jpg"

JS = r"""
async (b64) => {
  const bin = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
  const file = new File([bin], 'formation.jpg', { type: 'image/jpeg' });
  const info = await window.GgenDominationFormation.inspectFile(file, 'EN');
  // inspect is coarse only; also score named thumbs at hand boxes
  function prepFrom(img, sx, sy, sw, sh) {
    const size = 32, inset = 0.08;
    const c = document.createElement('canvas');
    c.width = size; c.height = size;
    const ctx = c.getContext('2d', { willReadFrequently: true });
    const dx = sw * inset, dy = sh * inset;
    ctx.drawImage(img, sx + dx, sy + dy, Math.max(1, sw - dx * 2), Math.max(1, sh - dy * 2), 0, 0, size, size);
    const data = ctx.getImageData(0, 0, size, size).data;
    const vec = new Float32Array(size * size * 3);
    let sum = 0;
    for (let i = 0; i < size * size; i++) {
      vec[i*3] = data[i*4]; vec[i*3+1] = data[i*4+1]; vec[i*3+2] = data[i*4+2];
      sum += vec[i*3] + vec[i*3+1] + vec[i*3+2];
    }
    const mean = sum / vec.length;
    let norm = 0;
    for (let i = 0; i < vec.length; i++) { vec[i] -= mean; norm += vec[i]*vec[i]; }
    norm = Math.sqrt(norm) || 1;
    for (let i = 0; i < vec.length; i++) vec[i] /= norm;
    return vec;
  }
  function dot(a,b){ let s=0; for (let i=0;i<a.length;i++) s+=a[i]*b[i]; return s; }
  async function load(src) {
    const url = (window.imgUrlPreferCdn || window.imgUrl)(src);
    return await new Promise((res, rej) => { const i = new Image(); i.crossOrigin = 'anonymous'; i.onload = () => res(i); i.onerror = rej; i.src = url; });
  }
  const shotUrl = URL.createObjectURL(file);
  const shot = await new Promise((res, rej) => { const i = new Image(); i.onload = () => res(i); i.onerror = rej; i.src = shotUrl; });
  const canvas = document.createElement('canvas');
  canvas.width = shot.naturalWidth; canvas.height = shot.naturalHeight;
  canvas.getContext('2d').drawImage(shot, 0, 0);
  const pairs = [
    ['chloe', '/static/images/Trait/thum/thum_g0290c00600.webp', 220, 192],
    ['oliver?', '/static/images/Trait/thum/thum_g0290c00601.webp', 220, 192],
    ['flit', '/static/images/Trait/thum/thum_g4000c02101.webp', 540, 192],
    ['silver', '/static/images/Trait/thum/thum_g2170c00500.webp', 338, 192],
    ['legend', '/static/images/Trait/thum/thum_g0130u01200.webp', 260, 343]
  ];
  const scored = [];
  for (const [name, src, x, y] of pairs) {
    try {
      const th = await load(src);
      let best = -2, bdx = 0, bdy = 0;
      for (let dy = -4; dy <= 4; dy++) for (let dx = -4; dx <= 4; dx++) {
        const sc = dot(prepFrom(canvas, x+dx, y+dy, 34, 34), prepFrom(th, 0, 0, th.naturalWidth, th.naturalHeight));
        if (sc > best) { best = sc; bdx = dx; bdy = dy; }
      }
      scored.push({ name, best: Math.round(best*1000)/1000, bdx, bdy });
    } catch (e) {
      scored.push({ name, err: String(e) });
    }
  }
  return { coarse: info.trips.map(t => t.slots.map(s => s.character && s.character.name)), scored };
}
"""

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()
    page.goto("http://127.0.0.1:5000/domination", wait_until="networkidle", timeout=60000)
    page.add_script_tag(url="http://127.0.0.1:5000/static/js/domination_formation.js")
    page.wait_for_function("() => window.GgenDominationFormation && window.GgenDominationFormation.inspectFile")
    print(page.evaluate(JS, base64.b64encode(open(SHOT, "rb").read()).decode("ascii")))
    browser.close()
