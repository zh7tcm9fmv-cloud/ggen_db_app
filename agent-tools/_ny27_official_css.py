import re
import urllib.request

html = urllib.request.urlopen("https://gget.ggame.jp/en/newyear2027/", timeout=30).read().decode("utf-8", "replace")
css_hrefs = re.findall(r'href="([^"]+\.css[^"]*)"', html)
print("css", css_hrefs)
# cover block around unit images
for key in ("266a0a44c7d2", "2f50934daf8f", "c0541332dc40", "l-cover", "visual"):
    i = html.find(key)
    print("---", key, i)
    if i >= 0:
        print(html[max(0, i - 400): i + 200].replace("\n", " ")[:700])
