from playwright.sync_api import sync_playwright

out = r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\ny27_unit_preview\official-mobile-clear.png"
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    page.goto("https://gget.ggame.jp/en/newyear2027/", wait_until="domcontentloaded", timeout=45000)
    page.wait_for_timeout(2500)
    for label in ("Reject All", "Accept All Cookies"):
        btn = page.get_by_role("button", name=label)
        if btn.count():
            btn.first.click()
            break
    page.wait_for_timeout(1500)
    page.screenshot(path=out)
    info = page.evaluate(
        """() => {
          const logo = document.querySelector('.l-visual-count-down img, .emblem img');
          const units = [...document.querySelectorAll('.l-visual-count-down .unit .item')].map(el => {
            const r = el.getBoundingClientRect();
            const cs = getComputedStyle(el);
            return {cls: el.className, x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height), z: cs.zIndex, op: cs.opacity};
          });
          const emblem = document.querySelector('.l-visual-count-down .emblem');
          const er = emblem && emblem.getBoundingClientRect();
          return {units, emblem: er && {x: Math.round(er.x), y: Math.round(er.y), w: Math.round(er.width), h: Math.round(er.height), z: getComputedStyle(emblem).zIndex}};
        }"""
    )
    print(info)
    browser.close()
