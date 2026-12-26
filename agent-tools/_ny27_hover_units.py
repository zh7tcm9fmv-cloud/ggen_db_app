from playwright.sync_api import sync_playwright

out = r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\ny27_unit_preview\landing-units-mobile.png"
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    page.goto("http://127.0.0.1:5000/newyear2027", wait_until="domcontentloaded")
    page.wait_for_timeout(2000)
    spec = page.evaluate(
        """() => Math.round(document.querySelector('.ny27-hero-unit--spec').getBoundingClientRect().width)"""
    )
    print("mobile spec", spec)
    page.screenshot(path=out)
    browser.close()
