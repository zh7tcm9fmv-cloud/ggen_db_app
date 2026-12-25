import json
import statistics
import subprocess
import time
import urllib.request

BASE = "https://ggendb.up.railway.app"
PATHS = [
    "/health",
    "/",
    "/api/characters",
    "/api/units",
    "/api/character/1001000100",
    "/api/unit/1001000150",
    "/api/banner_timeline",
    "/api/sp_investment",
    "/api/tag_matrix",
    "/api/debuff_matrix",
    "/static/js/app.min.js",
    "/static/css/app_shell_bundle.min.css",
    "/api/domination?lang=EN",
    "/api/domination/stage/93010302?lang=EN",
    "/domination/93010302",
]


def curl_once(path):
    url = BASE + path
    cmd = [
        "curl.exe", "-sS", "-o", "NUL",
        "-D", "-",
        "-H", "Accept-Encoding: gzip",
        "-H", "User-Agent: Mozilla/5.0",
        "-H", "Referer: https://ggendb.up.railway.app/",
        "-H", "Origin: https://ggendb.up.railway.app",
        "-w", "\nTIME %{time_starttransfer} %{time_total} %{size_download} %{http_code}\n",
        url,
    ]
    started = time.perf_counter()
    out = subprocess.check_output(cmd, text=True, errors="replace")
    wall = time.perf_counter() - started
    headers = {}
    time_line = ""
    for line in out.splitlines():
        if line.startswith("TIME "):
            time_line = line
        elif ":" in line:
            key, val = line.split(":", 1)
            headers[key.strip().lower()] = val.strip()
    parts = time_line.split()
    ttfb = float(parts[1]) if len(parts) >= 5 else wall
    total = float(parts[2]) if len(parts) >= 5 else wall
    size = int(float(parts[3])) if len(parts) >= 5 else 0
    code = parts[4] if len(parts) >= 5 else "?"
    return {
        "ttfb_ms": round(ttfb * 1000),
        "total_ms": round(total * 1000),
        "bytes": size,
        "code": code,
        "encoding": headers.get("content-encoding", ""),
        "cache": headers.get("cache-control", ""),
    }


def health():
    req = urllib.request.Request(BASE + "/health", headers={"User-Agent": "ggen-perf-audit"})
    raw = urllib.request.urlopen(req, timeout=30).read()
    data = json.loads(raw)
    mem = data.get("memory") or {}
    adaptive = data.get("msy_adaptive") or {}
    return {
        "ok": data.get("ok"),
        "booting": data.get("booting"),
        "rss_mb": mem.get("rss_mb"),
        "workers": mem.get("gunicorn_workers"),
        "band": adaptive.get("band"),
        "rpm": adaptive.get("requests_per_min") or data.get("requests_per_min"),
        "browse_ready": data.get("browse_ready"),
    }


def main():
    print("HEALTH", json.dumps(health()))
    # Quiet the first touch, then take warm samples. Do not fan out.
    for path in PATHS:
        curl_once(path)
        time.sleep(0.15)
    rows = []
    for path in PATHS:
        samples = []
        for _ in range(3):
            samples.append(curl_once(path))
            time.sleep(0.2)
        ttfbs = [s["ttfb_ms"] for s in samples]
        totals = [s["total_ms"] for s in samples]
        row = {
            "path": path,
            "code": samples[-1]["code"],
            "encoding": samples[-1]["encoding"],
            "bytes": samples[-1]["bytes"],
            "kb": round(samples[-1]["bytes"] / 1024, 1),
            "ttfb_ms": ttfbs,
            "ttfb_median": int(statistics.median(ttfbs)),
            "total_median": int(statistics.median(totals)),
            "cache": samples[-1]["cache"],
        }
        rows.append(row)
        print(json.dumps(row))
    print("HEALTH_AFTER", json.dumps(health()))
    live_js = urllib.request.urlopen(BASE + "/static/js/domination_panel.js", timeout=30).read().decode("utf-8", "replace")
    print("LIVE_SORTIE_CROP", "findSortieCards" in live_js)


if __name__ == "__main__":
    main()
