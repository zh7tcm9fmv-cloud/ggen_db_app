from playwright.sync_api import sync_playwright
import json

JS = """async () => {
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
  gaps.sort((a,b) => a-b);
  const avg = gaps.reduce((s,n) => s+n, 0) / gaps.length;
  return {
    frames: gaps.length,
    avg: Math.round(avg * 10) / 10,
    p95: Math.round(gaps[Math.floor(gaps.length * 0.95)] * 10) / 10,
    worst: Math.round(gaps[gaps.length - 1] * 10) / 10,
    over33: gaps.filter(g => g > 33).length
  };
}"""

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1280, "height": 800})
    page.goto("http://127.0.0.1:5000/newyear2027", wait_until="domcontentloaded")
    page.wait_for_timeout(3000)
    print("warm baseline", json.dumps(page.evaluate(JS)))
    page.add_style_tag(content=".ny27-hero-unit{filter:none!important}")
    page.wait_for_timeout(300)
    print("warm no filter", json.dumps(page.evaluate(JS)))
    browser.close()
