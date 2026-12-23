import urllib.request
js = urllib.request.urlopen("http://127.0.0.1:5000/static/js/domination.js").read().decode("utf-8", "replace")
css = urllib.request.urlopen("http://127.0.0.1:5000/static/css/domination.css").read().decode("utf-8", "replace")
print("js_tag", "renderStageRestrictionItem" in js)
print("js_import", "applyTbSnapshot" in js)
print("css_hero", "width:min(100%,630px)" in css)
print("css_center", "justify-content:center" in css)
