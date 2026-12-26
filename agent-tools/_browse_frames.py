import json
from playwright.sync_api import sync_playwright

FRAME_JS = """async () => {
  const gaps = [];
  let last = performance.now();
  await new Promise((resolve) => {
    const end = last + 2000;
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
  return {
    frames: gaps.length,
    avg: Math.round(avg * 10) / 10,
    p95: Math.round(sorted[Math.floor(sorted.length * 0.95)] * 10) / 10,
    worst: Math.round(sorted[sorted.length - 1] * 10) / 10,
    over33: gaps.filter(g => g > 33).length,
    rows: document.querySelectorAll('#charList .card, #charList [data-id], .browse-card, .char-card').length
  };
}"""

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1280, "height": 800})
    page.add_init_script("localStorage.setItem('ggen_ny2027_skip', '1')")
    page.goto("http://127.0.0.1:5000/", wait_until="domcontentloaded")
    page.wait_for_timeout(2500)
    print("local browse", json.dumps(page.evaluate(FRAME_JS)))
    page.goto("https://ggendb.up.railway.app/", wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(3500)
    print("live browse", json.dumps(page.evaluate(FRAME_JS)))
    browser.close()
