import gzip
import json
import urllib.request

url = "https://ggendb.up.railway.app/api/sp_investment?lang=EN"
req = urllib.request.Request(
    url,
    headers={
        "Accept-Encoding": "gzip",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36",
        "Referer": "https://ggendb.up.railway.app/ip",
    },
)
raw = urllib.request.urlopen(req, timeout=40).read()
body = gzip.decompress(raw)
data = json.loads(body)
print("decoded", len(body), "gzip", len(raw))
rows = []
for k, v in data.items():
    blob = json.dumps(v, separators=(",", ":")).encode()
    rows.append((len(blob), k))
for size, k in sorted(rows, reverse=True)[:15]:
    print(size, k)
