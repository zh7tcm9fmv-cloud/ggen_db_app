import json
import urllib.request
from playwright.sync_api import sync_playwright

html = urllib.request.urlopen("http://127.0.0.1:5000/newyear2027", timeout=20).read().decode("utf-8", "replace")
print("wrappers", html.count("ny27-hero-float"))
print("old unit mods", "ny27-hero-unit--" in html)

FRAME_JS = """async () => {
  const gaps = [];
  let last = performance.now();
  await new Promise((resolve) => {
    const end = last + 2500;
    function tick(now) {
      gaps.push(now - last);
      last = now;
      if (now < end) requestAnimationFrame(tick);
      else resolve();
    }
    requestAnimationFrame(tick);
  });
  const sorted = gaps.slice().sort((a, b) => a - b);
  const avg = gaps.reduce((s, n) => s + n, 0) / gaps.length;
  const floats = [...document.querySelectorAll('.ny27-hero-float')].map(el => {
    const cs = getComputedStyle(el);
    const img = el.querySelector('img');
    const r = el.getBoundingClientRect();
    return {
      cls: el.className,
      anim: cs.animationName,
      filter: getComputedStyle(img).filter,
      w: Math.round(r.width),
      h: Math.round(r.height),
      x: Math.round(r.left),
      y: Math.round(r.top),
      imgW: img.naturalWidth
    };
  });
  return {
    frames: gaps.length,
    avg: Math.round(avg * 10) / 10,
    p95: Math.round(sorted[Math.floor(sorted.length * 0.95)] * 10) / 10,
    worst: Math.round(sorted[sorted.length - 1] * 10) / 10,
    over33: gaps.filter(g => g > 33).length,
    floats
  };
}"""

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1280, "height": 800})
    page.goto("http://127.0.0.1:5000/newyear2027", wait_until="domcontentloaded")
    page.wait_for_timeout(3000)
    print("desktop", json.dumps(page.evaluate(FRAME_JS)))
    page.set_viewport_size({"width": 390, "height": 844})
    page.wait_for_timeout(600)
    print("mobile", json.dumps(page.evaluate(FRAME_JS)))
    browser.close()
