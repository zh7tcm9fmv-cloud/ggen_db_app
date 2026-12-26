import json
from playwright.sync_api import sync_playwright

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
  const video = document.querySelector('.ny27-video');
  const units = [...document.querySelectorAll('.ny27-hero-unit')].map(img => ({
    w: img.naturalWidth,
    src: (img.currentSrc || '').slice(0, 140)
  }));
  return {
    frames: gaps.length,
    avg: Math.round(avg * 10) / 10,
    p95: Math.round(sorted[Math.floor(sorted.length * 0.95)] * 10) / 10,
    worst: Math.round(sorted[sorted.length - 1] * 10) / 10,
    over33: gaps.filter(g => g > 33).length,
    videoPaused: video ? video.paused : null,
    videoSize: video ? [video.videoWidth, video.videoHeight] : null,
    units
  };
}"""

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1280, "height": 800})
    page.goto("https://ggendb.up.railway.app/newyear2027", wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(4000)
    print("live", json.dumps(page.evaluate(FRAME_JS)))
    browser.close()
