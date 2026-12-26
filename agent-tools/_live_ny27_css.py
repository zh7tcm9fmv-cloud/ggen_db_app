import urllib.request

BASE = "https://ggendb.up.railway.app"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Referer": BASE + "/",
}
req = urllib.request.Request(BASE + "/static/css/ny2027_countdown.css", headers=HEADERS)
with urllib.request.urlopen(req, timeout=30) as resp:
    css = resp.read().decode("utf-8", "replace")
print("css bytes", len(css))
for needle in ["ny27-unit-float", "drop-shadow", "ny27-hero-unit--ub", "will-change:transform"]:
    print(needle, needle in css)

html_req = urllib.request.Request(BASE + "/newyear2027", headers=HEADERS)
with urllib.request.urlopen(html_req, timeout=30) as resp:
    html = resp.read().decode("utf-8", "replace")
for needle in ["g-ex.webp", "spec-2-ex.webp", "ub-ex.webp", "ny27-hero-unit", "Live 12.22"]:
    print("html", needle, needle in html)

for url in [
    "https://cdn.jsdelivr.net/gh/Mikew0911/ggen_db_images@main/images/newyear2027/g-ex.webp",
    "https://cdn.jsdelivr.net/gh/Mikew0911/ggen_db_images@main/images/newyear2027/spec-2-ex.webp",
    "https://cdn.jsdelivr.net/gh/Mikew0911/ggen_db_images@main/images/newyear2027/ub-ex.webp",
]:
    try:
        r = urllib.request.Request(url, headers={"User-Agent": HEADERS["User-Agent"]}, method="HEAD")
        with urllib.request.urlopen(r, timeout=20) as resp:
            print(url.split("/")[-1], resp.status, resp.headers.get("Content-Length"), resp.headers.get("Content-Type"))
    except Exception as exc:
        print(url.split("/")[-1], type(exc).__name__, exc)
