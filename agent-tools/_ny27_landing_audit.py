"""Local landing frame + network audit. Isolates video, shadow, and bounce."""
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
  const long = performance.getEntriesByType('longtask').map(e => Math.round(e.duration));
  const video = document.querySelector('.ny27-video');
  return {
    frames: gaps.length,
    avg: Math.round(avg * 10) / 10,
    p95: Math.round(sorted[Math.floor(sorted.length * 0.95)] * 10) / 10,
    worst: Math.round(sorted[sorted.length - 1] * 10) / 10,
    over33: gaps.filter(g => g > 33).length,
    longTasks: long,
    videoPaused: video ? video.paused : null,
    videoReady: video ? video.readyState : null,
    videoSize: video ? [video.videoWidth, video.videoHeight] : null,
    units: [...document.querySelectorAll('.ny27-hero-unit')].map(img => ({
      cls: img.className,
      w: img.naturalWidth,
      h: img.naturalHeight,
      src: (img.currentSrc || img.src || '').split('/').slice(-2).join('/')
    }))
  };
}"""

NET_JS = """() => {
  const entries = performance.getEntriesByType('resource');
  const rows = entries.map(e => ({
    name: e.name.replace(/^https?:\\/\\/[^/]+/, ''),
    type: e.initiatorType,
    ms: Math.round(e.duration),
    bytes: e.transferSize || e.encodedBodySize || 0
  }));
  rows.sort((a, b) => b.bytes - a.bytes);
  const total = rows.reduce((s, r) => s + r.bytes, 0);
  return { count: rows.length, totalBytes: total, top: rows.slice(0, 18) };
}"""


def run_case(browser, label, css=None, pause_video=False, hide_units=False):
    page = browser.new_page(viewport={"width": 1280, "height": 800})
    page.goto("http://127.0.0.1:5000/newyear2027", wait_until="domcontentloaded")
    page.wait_for_timeout(2800)
    if css:
        page.add_style_tag(content=css)
    if pause_video:
        page.evaluate("() => { const v = document.querySelector('.ny27-video'); if (v) { v.pause(); } }")
    if hide_units:
        page.add_style_tag(content=".ny27-hero-units{display:none!important}")
    page.wait_for_timeout(400)
    frames = page.evaluate(FRAME_JS)
    print(label, json.dumps(frames))
    page.close()


with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1280, "height": 800})
    page.goto("http://127.0.0.1:5000/newyear2027", wait_until="networkidle")
    page.wait_for_timeout(1500)
    print("network", json.dumps(page.evaluate(NET_JS)))
    print("warm baseline", json.dumps(page.evaluate(FRAME_JS)))
    page.close()

    run_case(browser, "no filter", ".ny27-hero-unit{filter:none!important}")
    run_case(browser, "no anim", ".ny27-hero-unit{animation:none!important;will-change:auto!important}")
    run_case(browser, "no anim no filter", ".ny27-hero-unit{animation:none!important;filter:none!important;will-change:auto!important}")
    run_case(browser, "video paused", pause_video=True)
    run_case(browser, "units hidden", hide_units=True)
    run_case(
        browser,
        "units hidden video paused",
        pause_video=True,
        hide_units=True,
    )
    browser.close()
