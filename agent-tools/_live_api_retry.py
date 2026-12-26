import gzip
import json
import time
import urllib.request


def read_body(resp):
    raw = resp.read()
    if resp.headers.get("Content-Encoding") == "gzip":
        raw = gzip.decompress(raw)
    return raw

BASE = "https://ggendb.up.railway.app"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json,text/html,*/*",
    "Accept-Encoding": "gzip",
    "Referer": BASE + "/",
}

def fetch(path):
    req = urllib.request.Request(BASE + path, headers=HEADERS)
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            body = resp.read()
            return resp.status, round((time.perf_counter() - t0) * 1000), len(body), resp.headers.get("Content-Encoding")
    except Exception as exc:
        return None, round((time.perf_counter() - t0) * 1000), 0, str(exc)[:160]

req = urllib.request.Request(BASE + "/health", headers=HEADERS)
with urllib.request.urlopen(req, timeout=30) as resp:
    health = json.loads(read_body(resp).decode())
print("health keys", sorted(health.keys()))
print("memory", health.get("memory"))
print("msy", health.get("msy_adaptive"))
print("workers", health.get("gunicorn_workers"))

for path in [
    "/api/characters",
    "/api/units",
    "/api/banner_timeline",
    "/api/sp_investment",
    "/api/tag_matrix",
    "/api/debuff_matrix",
]:
    cold = fetch(path)
    warm = fetch(path)
    print(path, "cold", cold, "warm", warm)
