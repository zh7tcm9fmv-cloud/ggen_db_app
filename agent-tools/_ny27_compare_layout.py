from playwright.sync_api import sync_playwright
import os

OUT = r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\ny27_unit_preview"
shots = [
    ("local-desktop", 1440, 900, False),
    ("local-desktop-1034", 1034, 739, False),
    ("local-mobile", 390, 844, True),
]
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    for name, w, h, mobile in shots:
        page = browser.new_page(viewport={"width": w, "height": h}, is_mobile=mobile, has_touch=mobile)
        page.goto("http://127.0.0.1:5000/newyear2027", wait_until="domcontentloaded")
        page.wait_for_timeout(2200)
        page.screenshot(path=os.path.join(OUT, name + ".png"))
        if not mobile and name == "local-desktop":
            page.hover("#ny27RoadmapImg")
            page.screenshot(path=os.path.join(OUT, "local-desktop-hover.png"))
        page.close()
    browser.close()
print("ok")
