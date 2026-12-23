import urllib.request

html = urllib.request.urlopen("http://127.0.0.1:5000/newyear2027", timeout=30).read().decode("utf-8", "replace")
for name in (
    "294c49f665c4.webm",
    "aabfe5e10dfa.mp4",
    "b85bc5add139.webm",
    "f77be9a9e0d5.mp4",
):
    print(name, html.count(name))
js = urllib.request.urlopen("http://127.0.0.1:5000/static/js/ny2027_countdown.js", timeout=20).read().decode("utf-8", "replace")
print("js fallback", "aabfe5e10dfa.mp4" in js, "f77be9a9e0d5.mp4" in js)
