from playwright.sync_api import sync_playwright
import urllib.request

css = urllib.request.urlopen("http://127.0.0.1:5000/static/css/ny2027_countdown.css", timeout=15).read().decode("utf-8", "replace")
print("served", "ny27-unit-float" in css)

JS = """() => [...document.querySelectorAll('.ny27-hero-unit')].map(el => {
  const cs = getComputedStyle(el);
  return {cls: el.className, name: cs.animationName, dur: cs.animationDuration, delay: cs.animationDelay, transform: cs.transform};
})"""

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1280, "height": 800})
    page.goto("http://127.0.0.1:5000/newyear2027", wait_until="domcontentloaded")
    page.wait_for_timeout(600)
    first = page.evaluate(JS)
    page.wait_for_timeout(1800)
    second = page.evaluate(JS)
    print("t0", first)
    print("t1", second)
    moved = any(a["transform"] != b["transform"] for a, b in zip(first, second))
    print("moved", moved)
    page.emulate_media(reduced_motion="reduce")
    page.wait_for_timeout(200)
    reduced = page.evaluate(JS)
    print("reduced", reduced)
    browser.close()
