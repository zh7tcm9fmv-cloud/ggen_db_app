from playwright.sync_api import sync_playwright

out = r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\ny27_unit_preview\local-desktop.png"
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    page.goto("http://127.0.0.1:5000/newyear2027", wait_until="domcontentloaded")
    page.wait_for_function(
        """() => [...document.querySelectorAll('.ny27-hero-unit')].every(img => img.complete && img.naturalWidth > 0)""",
        timeout=15000,
    )
    page.wait_for_timeout(800)
    boxes = page.evaluate(
        """() => [...document.querySelectorAll('.ny27-hero-unit')].map(img => {
          const r = img.getBoundingClientRect();
          return {cls: img.className, w: Math.round(r.width), h: Math.round(r.height), x: Math.round(r.x), y: Math.round(r.y)};
        })"""
    )
    print(boxes)
    page.screenshot(path=out)
    browser.close()
