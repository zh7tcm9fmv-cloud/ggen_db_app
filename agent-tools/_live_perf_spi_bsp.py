import json
import time
import urllib.request

BASE = "https://ggendb.up.railway.app"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36"


def fetch(path):
    req = urllib.request.Request(
        BASE + path,
        headers={"Accept-Encoding": "gzip", "User-Agent": UA, "Referer": BASE + "/"},
    )
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=45) as resp:
        raw = resp.read()
        return round((time.perf_counter() - t0) * 1000), len(raw), resp.headers.get("Cache-Control", "")


def main():
    paths = [
        "/api/sp_investment?lang=EN",
        "/api/unit/1001000100/best_synergy_pilots?lang=EN",
        "/api/stage/90520001?lang=EN",
        "/api/stage/93010301?lang=EN",
    ]
    for path in paths:
        samples = []
        wire = None
        for _ in range(3):
            try:
                ms, wire, cache = fetch(path)
                samples.append(ms)
            except Exception as e:
                samples.append(str(e))
            time.sleep(0.35)
        print(path, samples, "wire", wire)


if __name__ == "__main__":
    main()
