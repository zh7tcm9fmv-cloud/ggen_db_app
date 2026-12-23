#!/usr/bin/env python3
import gzip
import json
import threading
import time
import urllib.error
import urllib.request

BASE = "https://ggendb.up.railway.app"
H = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json,*/*",
    "Accept-Encoding": "gzip",
    "Referer": BASE + "/",
    "Origin": BASE,
}


def fetch(path, timeout=40, extra=None):
    headers = dict(H)
    if extra:
        headers.update(extra)
    req = urllib.request.Request(BASE + path, headers=headers)
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            status = r.status
            enc = r.headers.get("Content-Encoding") or ""
            etag = r.headers.get("ETag") or ""
    except urllib.error.HTTPError as e:
        raw = e.read() or b""
        status = e.code
        enc = (e.headers.get("Content-Encoding") if e.headers else "") or ""
        etag = (e.headers.get("ETag") if e.headers else "") or ""
    ms = int((time.perf_counter() - t0) * 1000)
    body = raw
    if raw[:2] == b"\x1f\x8b" or "gzip" in (enc or "").lower():
        try:
            body = gzip.decompress(raw)
        except Exception:
            body = raw
    return ms, status, len(raw), etag, body


def health():
    ms, status, wire, etag, body = fetch("/health")
    j = json.loads(body)
    mem = j.get("memory") or {}
    msy = mem.get("msy_adaptive") or {}
    return {
        "ms": ms,
        "rss_mb": mem.get("rss_mb"),
        "band": msy.get("band"),
        "rpm": msy.get("requests_per_min"),
        "bsp_lru": mem.get("bsp_group_lru"),
    }


def top(uid):
    return (
        f"/api/unit/{uid}/best_synergy_pilots"
        "?lang=EN&lb_tier=3&def_tier=3&rank_mode=super_crit&top_pilots=10&all_modes=1"
    )


def main():
    out = {"before": health()}
    ms, status, wire, etag, body = fetch(top("1001000300"))
    j = json.loads(body)
    out["guntank_repeat"] = {"ms": ms, "status": status, "wire": wire, "source": j.get("source")}
    time.sleep(0.3)
    ms304, status304, wire304, _, _ = fetch(top("1001000300"), extra={"If-None-Match": etag})
    out["guntank_304"] = {"ms": ms304, "status": status304, "wire": wire304}

    samples = []
    stop = threading.Event()

    def sampler():
        while not stop.is_set():
            try:
                samples.append(fetch("/health", timeout=20)[0])
            except Exception:
                samples.append(-1)
            time.sleep(0.12)

    th = threading.Thread(target=sampler, daemon=True)
    th.start()
    time.sleep(0.05)
    # Unit from the published shard set; first open if this worker has not served it yet.
    ms, status, wire, etag, body = fetch(top("1013001400"), timeout=45)
    stop.set()
    th.join(timeout=3)
    j = json.loads(body)
    pilots = j.get("pilots") or []
    ch = (pilots[0].get("char") or {}) if pilots else {}
    out["first_1013001400"] = {
        "ms": ms,
        "status": status,
        "wire": wire,
        "source": j.get("source"),
        "top_name": ch.get("name") if isinstance(ch, dict) else None,
        "top_super": pilots[0].get("super_crit_dmg") if pilots else None,
        "health_during": samples,
        "health_max": max([s for s in samples if s >= 0], default=None),
    }
    time.sleep(0.25)
    ms, status, wire, etag, body = fetch(top("1013001400"))
    out["repeat_1013001400"] = {"ms": ms, "status": status, "wire": wire}
    time.sleep(0.2)
    out["after"] = health()
    for path in ("/api/characters?lang=EN", "/api/domination?lang=EN", "/domination"):
        ms, status, wire, etag, body = fetch(path)
        out.setdefault("pages", []).append({"path": path, "ms": ms, "status": status, "wire": wire})
        time.sleep(0.2)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
