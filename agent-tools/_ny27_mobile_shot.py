from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2)
    page.goto("http://127.0.0.1:5000/newyear2027", wait_until="domcontentloaded")
    page.wait_for_timeout(2500)
    page.screenshot(path="agent-tools/_ny27_mobile_after.png", full_page=False)
    page.set_viewport_size({"width": 1280, "height": 800})
    page.goto("http://127.0.0.1:5000/newyear2027", wait_until="domcontentloaded")
    page.wait_for_timeout(1500)
    page.hover(".ny27-roadmap")
    z = page.evaluate("() => getComputedStyle(document.querySelector('.ny27-roadmap')).zIndex")
    print("roadmap hover z", z)
    page.click("[data-ny27-enter]")
    page.wait_for_timeout(1800)
    state = page.evaluate(
        """() => ({
          gate: document.documentElement.classList.contains('ny2027-gate'),
          dismissed: document.documentElement.classList.contains('ny2027-dismissed'),
          landingDisplay: getComputedStyle(document.getElementById('ny2027Landing')).display,
          cards: document.querySelectorAll('.card, .browse-item, [data-char-id], .char-card').length,
          bodyText: (document.body.innerText || '').slice(0, 180)
        })"""
    )
    print(state)
    browser.close()
