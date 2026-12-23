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
    if raw[:2] == b"\x1f\x8b" or "gzip" in enc.lower():
        try:
            body = gzip.decompress(raw)
        except Exception:
            body = raw
    return {"path": path.split("?")[0], "ms": ms, "status": status, "wire": len(raw), "body": len(body), "etag": etag, "raw": body}


def main():
    out = {"health": [], "probes": []}
    h = fetch("/health")
    hj = json.loads(h["raw"])
    mem = hj.get("memory") or {}
    msy = mem.get("msy_adaptive") or {}
    out["health"].append({
        "ms": h["ms"],
        "rss_mb": mem.get("rss_mb"),
        "band": msy.get("band"),
        "rpm": msy.get("requests_per_min"),
        "top": mem.get("traffic_top"),
    })
    paths = [
        "/api/debuff_matrix?lang=EN",
        "/api/debuff_matrix?lang=EN",
        "/api/tag_matrix?lang=EN",
        "/api/develop/series",
        "/api/develop/series",
        "/api/character/1001000100?lang=EN",
        "/api/sp_investment?lang=EN",
        "/api/unit/1001000300/best_synergy_pilots?lang=EN&lb_tier=3&def_tier=3&rank_mode=super_crit&top_pilots=10&all_modes=1",
    ]
    etags = {}
    for p in paths:
        extra = {"If-None-Match": etags[p]} if p in etags else None
        r = fetch(p, extra=extra)
        if r["etag"]:
            etags[p] = r["etag"]
        row = {k: r[k] for k in ("path", "ms", "status", "wire", "body")}
        if "best_synergy" in p:
            j = json.loads(r["raw"])
            pilots = j.get("pilots") or []
            row["source"] = j.get("source")
            row["pilot_keys"] = list(pilots[0].keys())[:24] if pilots else []
            row["top"] = []
            for pilot in pilots[:3]:
                row["top"].append({
                    "id": pilot.get("char_id") or pilot.get("id"),
                    "name": pilot.get("name") or pilot.get("char_name") or pilot.get("pilot_name"),
                    "super": pilot.get("super_crit_dmg"),
                    "normal": pilot.get("normal_dmg"),
                    "crit_rate": pilot.get("crit_rate"),
                })
        out["probes"].append(row)
        time.sleep(0.3)

    samples = []
    stop = threading.Event()

    def sampler():
        while not stop.is_set():
            try:
                samples.append(fetch("/health", timeout=15)["ms"])
            except Exception:
                samples.append(-1)
            time.sleep(0.12)

    th = threading.Thread(target=sampler, daemon=True)
    th.start()
    first = fetch(
        "/api/unit/1001000150/best_synergy_pilots?lang=EN&lb_tier=3&def_tier=3&rank_mode=super_crit&top_pilots=10&all_modes=1",
        timeout=45,
    )
    stop.set()
    th.join(timeout=3)
    j = json.loads(first["raw"])
    pilots = j.get("pilots") or []
    out["second_first_top10"] = {
        "ms": first["ms"],
        "status": first["status"],
        "source": j.get("source"),
        "wire": first["wire"],
        "health_during": samples,
        "health_max": max(samples) if samples else None,
        "top": [
            {
                "id": p.get("char_id") or p.get("id"),
                "super": p.get("super_crit_dmg"),
                "normal": p.get("normal_dmg"),
            }
            for p in pilots[:2]
        ],
    }
    time.sleep(0.25)
    rep = fetch(
        "/api/unit/1001000150/best_synergy_pilots?lang=EN&lb_tier=3&def_tier=3&rank_mode=super_crit&top_pilots=10&all_modes=1"
    )
    out["second_repeat_ms"] = rep["ms"]
    h2 = fetch("/health")
    hj2 = json.loads(h2["raw"])
    mem2 = hj2.get("memory") or {}
    msy2 = mem2.get("msy_adaptive") or {}
    out["health_after"] = {
        "ms": h2["ms"],
        "rss_mb": mem2.get("rss_mb"),
        "band": msy2.get("band"),
        "rpm": msy2.get("requests_per_min"),
    }
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
