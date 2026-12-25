import urllib.request

html = urllib.request.urlopen("https://ggendb.up.railway.app/domination/93010314", timeout=25).read().decode("utf-8", "replace")
# domination.js is loaded with a version; fetch that script and the panel script it requests
import re
m = re.search(r"domination\.js\?v=([^\"']+)", html)
print("html has domination", "domination.js" in html)
# The page shell may inject domination.js from index. Fetch the script directly with a cache buster.
js = urllib.request.urlopen("https://ggendb.up.railway.app/static/js/domination.js", timeout=25).read().decode("utf-8", "replace")
panel = urllib.request.urlopen("https://ggendb.up.railway.app/static/js/domination_panel.js", timeout=25).read().decode("utf-8", "replace")
print("live js findSortieFrame", "findSortieFrame" in panel)
print("live js findSortie", "function findSortie" in panel)
print("live panel_missing fallback", "Used Formation panel or the full Sortie" in js)
print("live sortie first", js.find("panel_sortie_reference") < js.find("panel_reference") or "panel_sortie_reference" in js)
