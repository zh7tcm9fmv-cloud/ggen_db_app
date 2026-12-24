import gzip
import json
import time
import urllib.request

BASE = "https://ggendb.up.railway.app"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
PATHS = [
    "/health",
    "/api/characters?lang=EN",
    "/api/units?lang=EN",
    "/api/character/1001000100?lang=EN",
    "/api/unit/1001000100?lang=EN",
    "/api/banner_timeline?lang=EN",
    "/",
]


def fetch(path):
    req = urllib.request.Request(
        BASE + path,
        headers={"Accept-Encoding": "gzip", "User-Agent": UA, "Referer": BASE + "/", "Accept": "*/*"},
    )
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=40) as resp:
        raw = resp.read()
        ms = round((time.perf_counter() - t0) * 1000)
        return ms, resp.status, len(raw)


def main():
    # discover a real unit/char id from browse if the guessed id 404s
    for path in PATHS:
        samples = []
        for i in range(4):
            try:
                ms, status, wire = fetch(path)
                samples.append(ms)
            except Exception as e:
                samples.append(str(e))
            time.sleep(0.4)
        print(path, samples)


if __name__ == "__main__":
    main()
