#!/usr/bin/env python3
"""Quiet live recheck: wait for health, then one pass of real client paths."""
import gzip
import json
import time
import urllib.error
import urllib.request

BASE = "https://ggendb.up.railway.app"
H = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json,text/html,*/*",
    "Accept-Encoding": "gzip",
    "Referer": BASE + "/",
    "Origin": BASE,
}
BSP = (
    "/api/unit/{uid}/best_synergy_pilots"
    "?lang=EN&lb_tier=3&def_tier=3&rank_mode=super_crit&top_pilots=10&all_modes=1"
)


def fetch(path, extra=None, timeout=40):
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
            cache = r.headers.get("Cache-Control") or ""
    except urllib.error.HTTPError as e:
        raw = e.read() or b""
        status = e.code
        enc = (e.headers.get("Content-Encoding") if e.headers else "") or ""
        etag = (e.headers.get("ETag") if e.headers else "") or ""
        cache = (e.headers.get("Cache-Control") if e.headers else "") or ""
    ms = int((time.perf_counter() - t0) * 1000)
    body = raw
    if raw[:2] == b"\x1f\x8b" or "gzip" in enc.lower():
        try:
            body = gzip.decompress(raw)
        except Exception:
            body = raw
    return {
        "path": path,
        "ms": ms,
        "status": status,
        "wire": len(raw),
        "body": len(body),
        "etag": etag,
        "cache": cache[:90],
        "_body": body,
        "_etag": etag,
    }


def health():
    row = fetch("/health")
    j = json.loads(row["_body"].decode("utf-8", "replace"))
    mem = j.get("memory") or {}
    msy = mem.get("msy_adaptive") or {}
    return {
        "ms": row["ms"],
        "rss_mb": mem.get("rss_mb"),
        "band": msy.get("band"),
        "rpm": msy.get("requests_per_min"),
        "workers": mem.get("gunicorn_workers"),
        "pair_len": msy.get("pair_len"),
        "bsp_group_lru": mem.get("bsp_group_lru"),
        "booting": j.get("booting"),
        "ok": j.get("ok"),
        "commit": j.get("commit") or j.get("git") or j.get("version"),
    }


def public(row, extra=None):
    out = {k: row[k] for k in ("path", "ms", "status", "wire", "body", "cache")}
    out["etag"] = bool(row.get("etag"))
    if extra:
        out.update(extra)
    return out


def wait_quiet(limit=18):
    samples = []
    for _ in range(limit):
        h = health()
        samples.append(h)
        if h["ms"] <= 400 and (h.get("rpm") or 0) < 100:
            return samples, True
        time.sleep(1.2)
    return samples, False


def bsp_shape(body):
    try:
        j = json.loads(body.decode("utf-8", "replace"))
    except Exception:
        return {}
    pilots = j.get("pilots") or []
    modes = j.get("modes") or j.get("by_mode") or j.get("rank_modes")
    keys = sorted(j.keys())
    size_by_key = {}
    for k, v in j.items():
        size_by_key[k] = len(json.dumps(v, separators=(",", ":")))
    top_keys = sorted(size_by_key.items(), key=lambda kv: kv[1], reverse=True)[:8]
    return {
        "source": j.get("source"),
        "n": len(pilots) if isinstance(pilots, list) else None,
        "keys": keys,
        "top_bytes": top_keys,
        "mode_type": type(modes).__name__ if modes is not None else None,
    }


def main():
    samples, quiet = wait_quiet()
    out = {
        "at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "quiet": quiet,
        "health_wait": [
            {k: s[k] for k in ("ms", "rss_mb", "band", "rpm", "workers")} for s in samples
        ],
        "health": health(),
    }
    print(json.dumps({"health": out["health"], "quiet": quiet, "wait_n": len(samples)}), flush=True)

    paths = [
        "/",
        "/api/characters?lang=EN",
        "/api/units?lang=EN",
        "/api/banner_timeline?lang=EN",
        "/api/whats_new?lang=EN",
        "/api/unit/1001000150?lang=EN",
        "/api/character/1001000100?lang=EN",
        BSP.format(uid="1013001400"),
        BSP.format(uid="1001000150"),
        "/api/sp_investment?lang=EN",
        "/api/tag_matrix?lang=EN",
        "/api/debuff_matrix?lang=EN",
        "/domination",
        "/api/domination?lang=EN",
        "/domination/93010304",
        "/api/domination/stage/93010304?lang=EN",
        "/static/js/app.min.js",
        "/static/css/app_shell_bundle.min.css",
    ]
    first = []
    etags = {}
    for path in paths:
        row = fetch(path)
        extra = None
        if "best_synergy_pilots" in path:
            extra = bsp_shape(row["_body"])
        item = public(row, extra)
        first.append(item)
        etags[path] = row["_etag"]
        print(json.dumps(item), flush=True)
        time.sleep(0.55)
    out["first"] = first

    time.sleep(0.8)
    warm = []
    for path in paths:
        extra_h = {}
        if etags.get(path):
            extra_h["If-None-Match"] = etags[path]
        row = fetch(path, extra=extra_h or None)
        item = public(row)
        item["conditional"] = bool(extra_h)
        warm.append(item)
        print(json.dumps(item), flush=True)
        time.sleep(0.4)
    out["warm"] = warm
    out["health_after"] = health()
    print(json.dumps({"health_after": out["health_after"]}), flush=True)
    with open("agent-tools/_live_perf_quiet_recheck.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)


if __name__ == "__main__":
    main()
