import urllib.request

HEADERS = {"User-Agent": "Mozilla/5.0"}
for url in [
    "https://ggendb.up.railway.app/static/js/domination.js?v=687ab24f63e2092d",
    "https://ggendb.up.railway.app/static/js/domination_panel.js?v=687ab24f63e2092d",
    "https://ggendb.up.railway.app/static/js/domination_panel.js",
]:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = resp.read()
        print(url.split("/")[-1], resp.status, resp.headers.get("Cache-Control"), resp.headers.get("ETag"), len(body), b"amberColumnClusters" in body)
