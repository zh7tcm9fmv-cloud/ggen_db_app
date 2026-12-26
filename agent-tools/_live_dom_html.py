import re
import urllib.request

req = urllib.request.Request(
    "https://ggendb.up.railway.app/domination/93010311",
    headers={"User-Agent": "Mozilla/5.0"},
)
html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
print("html", len(html))
for m in re.findall(r"domination[^\"']+", html):
    print(m)
