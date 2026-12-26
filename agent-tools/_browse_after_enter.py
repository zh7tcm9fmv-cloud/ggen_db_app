import json
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1280, "height": 800})
    page.goto("http://127.0.0.1:5000/newyear2027", wait_until="domcontentloaded")
    page.wait_for_timeout(1200)
    page.click("[data-ny27-enter]")
    page.wait_for_timeout(2200)
    info = page.evaluate(
        """() => {
          const imgs = [...document.querySelectorAll('img')].filter(i => i.offsetParent && i.naturalWidth > 20).length;
          const names = [...document.querySelectorAll('.char-name, .card-name, .browse-name, h3, .name')].slice(0, 4).map(n => n.textContent.trim());
          return {
            path: location.pathname,
            gate: document.documentElement.className,
            visibleImgs: imgs,
            sample: names,
            listKids: document.querySelector('#charList, #characterList, .char-grid, .browse-grid, main') ? 1 : 0,
            textHasChar: /Amuro|Char|Gundam|RX-/.test(document.body.innerText || '')
          };
        }"""
    )
    print(json.dumps(info))
    browser.close()
