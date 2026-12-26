from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    page.goto("http://127.0.0.1:5000/newyear2027", wait_until="domcontentloaded")
    page.wait_for_timeout(1500)
    print(page.evaluate(
        """() => {
          const box = (sel) => {
            const r = document.querySelector(sel).getBoundingClientRect();
            return {x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height), b: Math.round(r.bottom)};
          };
          return {
            g: box('.ny27-hero-unit--g'),
            spec: box('.ny27-hero-unit--spec'),
            ub: box('.ny27-hero-unit--ub'),
            road: box('#ny27RoadmapImg'),
            btn: box('.ny27-btn'),
            year: box('.ny27-year'),
            logo: box('.ny27-logo')
          };
        }"""
    ))
    browser.close()
