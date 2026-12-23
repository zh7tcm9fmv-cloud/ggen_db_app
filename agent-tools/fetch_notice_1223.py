import os
import re
import urllib.request

OUT = os.path.join(os.path.dirname(__file__), "notice_1223")
os.makedirs(OUT, exist_ok=True)

pages = [
    "https://m.ruliweb.com/news/board/320108/read/2298865",
    "https://m.ruliweb.com/community/board/300143/read/77833323",
    "https://m.ruliweb.com/news/board/1004/read/2298865",
]
headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
urls = []
for page in pages:
    req = urllib.request.Request(page, headers=headers)
    html = urllib.request.urlopen(req, timeout=40).read().decode("utf-8", "replace")
    found = re.findall(r"https?://[^\s\"'<>]+\.(?:webp|png|jpe?g)", html, re.I)
    print(page, "imgs", len(found))
    for u in found:
        if u not in urls and ("ruliweb" in u or "img" in u):
            urls.append(u)

# also try sequential hash variants around the known captures
for u in urls:
    print(u)

for i, u in enumerate(urls):
    dest = os.path.join(OUT, f"{i:02d}.webp")
    try:
        req = urllib.request.Request(u, headers=headers)
        data = urllib.request.urlopen(req, timeout=40).read()
        with open(dest, "wb") as f:
            f.write(data)
        print("saved", dest, len(data))
    except Exception as e:
        print("fail", u, e)
