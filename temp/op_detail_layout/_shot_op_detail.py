import asyncio
from pathlib import Path
from playwright.async_api import async_playwright

OUT = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\temp\op_detail_layout")
OUT.mkdir(parents=True, exist_ok=True)
URL = "http://127.0.0.1:5000/op/400105"
URL2 = "http://127.0.0.1:5000/op/400104"

VIEWPORTS = [
    ("wide_1440x900", 1440, 900),
    ("short_1280x720", 1280, 720),
    ("shortwide_1366x640", 1366, 640),
    ("tall_900x1400", 900, 1400),
    ("phone_390x844", 390, 844),
    ("phone_land_844x390", 844, 390),
]

async def shot(page, url, path):
    await page.goto(url, wait_until="domcontentloaded", timeout=30000)
    try:
        await page.wait_for_selector("#detailModal.active .option-part-detail, .modal-content.option-part-detail", timeout=15000)
        await page.wait_for_timeout(600)
    except Exception as e:
        print("wait failed", path.name, e)
        body = await page.evaluate("() => document.body && document.body.innerText.slice(0,800)")
        print("BODYTEXT", body)
        html = await page.evaluate("() => document.getElementById('detailModal') && document.getElementById('detailModal').className")
        print("detailModal class", html)
    await page.screenshot(path=str(path), full_page=False)
    metrics = await page.evaluate("""() => {
      const m = document.querySelector('#detailModal .modal-content.option-part-detail');
      if(!m) return {missing:true, bodyClass: document.body && document.body.className, modalClass: (document.getElementById('detailModal')||{}).className};
      const r = m.getBoundingClientRect();
      const cs = getComputedStyle(m);
      const hdr = document.querySelector('.option-part-detail-header');
      const body = document.querySelector('.option-part-detail .detail-body');
      return {
        vw: innerWidth, vh: innerHeight,
        modal: {w: Math.round(r.width), h: Math.round(r.height), top: Math.round(r.top), left: Math.round(r.left)},
        cssHeight: cs.height, cssMaxHeight: cs.maxHeight, aspect: (innerWidth/innerHeight).toFixed(3),
        headerH: hdr ? Math.round(hdr.getBoundingClientRect().height) : 0,
        bodyH: body ? Math.round(body.getBoundingClientRect().height) : 0,
        innerTextLen: (m.innerText||'').length
      };
    }""")
    print(path.name, metrics)

async def main(prefix):
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        for name, w, h in VIEWPORTS:
            context = await browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1)
            page = await context.new_page()
            await shot(page, URL, OUT / f"{prefix}_{name}.png")
            await context.close()
        context = await browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
        page = await context.new_page()
        await shot(page, URL2, OUT / f"{prefix}_wide_1440x900_400104.png")
        await context.close()
        await browser.close()

if __name__ == "__main__":
    import sys
    prefix = sys.argv[1] if len(sys.argv) > 1 else "before"
    asyncio.run(main(prefix))
    print("done", prefix)
