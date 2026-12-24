import urllib.request

css = urllib.request.urlopen("http://127.0.0.1:5000/static/css/domination.css", timeout=15).read().decode("utf-8", "replace")
idx = css.find(".dom-detail{")
print(css[idx:idx + 420])
print("---")
print("has flex", "flex-wrap:wrap" in css)
