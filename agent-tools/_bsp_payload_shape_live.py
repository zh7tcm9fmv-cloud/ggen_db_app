#!/usr/bin/env python3
import gzip
import json
import time
import urllib.request

BASE = "https://ggendb.up.railway.app"
H = {
    "User-Agent": "Mozilla/5.0",
    "Accept": "application/json",
    "Accept-Encoding": "gzip",
    "Referer": BASE + "/",
}


def fetch(path):
    req = urllib.request.Request(BASE + path, headers=H)
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=40) as r:
        raw = r.read()
        enc = r.headers.get("Content-Encoding") or ""
    ms = int((time.perf_counter() - t0) * 1000)
    body = gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" or "gzip" in enc.lower() else raw
    return ms, len(raw), body


def size(v):
    return len(json.dumps(v, separators=(",", ":"), ensure_ascii=False))


def field_sizes(rows, limit=8):
    if not rows or not isinstance(rows, list) or not isinstance(rows[0], dict):
        return []
    acc = {}
    for row in rows[:10]:
        for k, v in row.items():
            acc[k] = acc.get(k, 0) + size(v)
        ch = row.get("char")
        if isinstance(ch, dict):
            for k, v in ch.items():
                acc["char." + k] = acc.get("char." + k, 0) + size(v)
    return sorted(acc.items(), key=lambda kv: kv[1], reverse=True)[:limit]


def main():
    uid = "1013001400"
    base = (
        f"/api/unit/{uid}/best_synergy_pilots?lang=EN&lb_tier=3&def_tier=3"
        "&rank_mode=super_crit&top_pilots=10"
    )
    out = {}
    for label, q in (("all_modes", "&all_modes=1&bsp=1"), ("one_mode", "&all_modes=0&bsp=1")):
        ms, wire, body = fetch(base + q)
        j = json.loads(body)
        modes = j.get("modes") or {}
        mode_sizes = {k: size(v) for k, v in modes.items()} if isinstance(modes, dict) else {}
        top_lists = {
            k: size(j.get(k))
            for k in j
            if k.startswith("pilots") or k in ("modes", "weapon_info")
        }
        out[label] = {
            "ms": ms,
            "wire": wire,
            "body": len(body),
            "source": j.get("source"),
            "n_pilots": len(j.get("pilots") or []),
            "mode_sizes": mode_sizes,
            "top_list_bytes": dict(sorted(top_lists.items(), key=lambda kv: kv[1], reverse=True)[:12]),
            "pilot0_keys": sorted((j.get("pilots") or [{}])[0].keys()) if j.get("pilots") else [],
            "pilot_field_bytes": field_sizes(j.get("pilots") or []),
            "modes_equals_top": bool(
                isinstance(modes, dict)
                and modes.get("super_crit")
                and size(modes.get("super_crit").get("pilots")) == size(j.get("pilots"))
            ),
        }
        print(json.dumps(out[label]), flush=True)
        time.sleep(0.6)
    with open("agent-tools/_bsp_payload_shape_live.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)


if __name__ == "__main__":
    main()
