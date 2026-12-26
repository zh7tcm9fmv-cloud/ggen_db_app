from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    page.goto("http://127.0.0.1:5000/newyear2027", wait_until="domcontentloaded")
    page.wait_for_timeout(1200)
    page.locator("[data-ny27-enter]").click()
    page.wait_for_timeout(400)
    hidden = page.evaluate("() => document.documentElement.classList.contains('ny2027-dismissed') || getComputedStyle(document.getElementById('ny2027Landing')).display === 'none'")
    print("dismissed", hidden)
    browser.close()
