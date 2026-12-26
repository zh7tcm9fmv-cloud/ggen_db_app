from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1280, "height": 800})
    hits = []

    def on_response(resp):
        url = resp.url
        if "697331eda4db" in url or "roadmap/assets" in url:
            hits.append((resp.status, url, resp.headers.get("content-length")))

    page.on("response", on_response)
    page.goto("http://127.0.0.1:5000/newyear2027", wait_until="networkidle")
    page.wait_for_timeout(800)
    src = page.evaluate(
        """() => {
          const img = document.getElementById('ny27RoadmapImg');
          return img ? {src: img.currentSrc, fb: img.dataset.fb || '', complete: img.complete, w: img.naturalWidth} : null;
        }"""
    )
    print("img", src)
    for row in hits:
        print(row)
    browser.close()
