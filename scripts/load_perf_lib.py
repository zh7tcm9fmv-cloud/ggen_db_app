"""Shared live/local load-performance probes for the dashboard app."""
from __future__ import annotations

import gzip
import json
import os
import statistics
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

LIVE_BASE = "https://ggendb.up.railway.app"
LOCAL_BASE = "http://127.0.0.1:5000"
UA = "ggen-load-perf-dashboard/1.2"
DEFAULT_FETCH_TIMEOUT = 12.0
HEALTH_FETCH_TIMEOUT = 20.0
MATRIX_FETCH_TIMEOUT = 15.0
LIVE_HEALTH_ABORT_MS = 5000
# Per-worker RSS abort (workers=2). Align with adaptive pressure (~1900) — 3GB spikes
# must abort audits, not wait for 2200 while /health is already multi‑second.
LIVE_RSS_ABORT_MB = 1900.0
LIVE_RSS_CONTAINER_ABORT_MB = 4000.0
APP_ROOT = Path(__file__).resolve().parent.parent
# Canary: EX type-2 Range 5 must match without list SSP (Build Strike Full Package EX + SEED).
LOCAL_RANGE_EX_CANARY_UID = "1604000150"
LOCAL_RANGE_EX_CANARY_SERIES = "3000"

# Snappy bar (2026-11 live baseline) — warn / critical thresholds for live track + watchdog.
SNAPPY_HEALTH_WARN_MS = 500
SNAPPY_HEALTH_BAD_MS = 1000
SNAPPY_WARM_WARN_MS = 500
SNAPPY_WARM_BAD_MS = 800
# Tiny endpoints: multi‑second = gthread queue death (Dec 2026 Max CP / GIL class).
SNAPPY_PROBE_WARN_MS = 800
SNAPPY_PROBE_BAD_MS = 2000
SNAPPY_RSS_WORKER_WARN_MB = 1400.0
SNAPPY_RSS_WORKER_BAD_MB = 1900.0
SNAPPY_RSS_CONTAINER_WARN_MB = 2800.0
SNAPPY_RSS_CONTAINER_BAD_MB = 3800.0
# Adaptive mid/pressure defaults (meta_synergy_rank). Higher = GIL death while "calm".
SNAPPY_ADAPTIVE_MID_MAX_MB = 1600.0
SNAPPY_ADAPTIVE_PRESSURE_MAX_MB = 2100.0
# workers=1 historical quiet floor ~0.95GB; workers=2 expected ~1.5–2.5GB container when warm.
WORKERS1_BASELINE_RSS_MB = 950.0
WORKERS2_EXPECTED_CONTAINER_MB = 1900.0

CRITICAL_PATHS = (
    "/",
    "/api/characters?lang=EN",
    "/api/units?lang=EN",
    "/api/banner_timeline?lang=EN&sv=23",
    "/api/unit/1001000150?lang=EN",
    "/api/character/1001000100?lang=EN",
    "/api/unit/1001000150/best_synergy_pilots?lang=EN",
)

MATRIX_PATHS = (
    "/api/tag_matrix?lang=EN",
    "/api/debuff_matrix?lang=EN",
    "/api/tag_matrix?lang=JA",
    "/api/debuff_matrix?lang=JA",
)

DEFAULT_STORE = Path(__file__).with_name("load_perf_dashboard_last.json")
HISTORY_STORE = Path(__file__).with_name("load_perf_dashboard_history.json")
PULSE_HISTORY_STORE = Path(__file__).with_name("load_perf_pulse_history.json")
ALERTS_STORE = Path(__file__).with_name("load_perf_alerts.json")
AGENT_WAKEUP_STORE = Path(__file__).with_name("load_perf_agent_wakeup.json")
PULSE_HISTORY_MAX = 240  # ~4h at 60s; ~20h at 5min


def _is_health_path(path: str) -> bool:
    return (path or "").split("?", 1)[0].rstrip("/") == "/health"


def _is_matrix_path(path: str) -> bool:
    p = (path or "").split("?", 1)[0]
    return p in ("/api/tag_matrix", "/api/debuff_matrix")


def fetch(
    base: str,
    path: str,
    timeout: float | None = None,
    *,
    keep_body: bool = False,
) -> dict[str, Any]:
    url = base.rstrip("/") + path
    # Same-origin Referer/Origin so live API guard treats probes as site traffic
    # (bare curl / dashboard UA without Referer gets 403 on /api/*).
    if timeout is None:
        if _is_health_path(path):
            timeout = HEALTH_FETCH_TIMEOUT
        elif _is_matrix_path(path):
            timeout = MATRIX_FETCH_TIMEOUT
        else:
            timeout = DEFAULT_FETCH_TIMEOUT
    origin = base.rstrip("/")
    req = urllib.request.Request(
        url,
        headers={
            "Accept-Encoding": "gzip",
            "User-Agent": UA,
            "Accept": "application/json,text/html,*/*",
            "Referer": origin + "/",
            "Origin": origin,
            "Sec-Fetch-Site": "same-origin",
            "Sec-Fetch-Mode": "cors",
            "Sec-Fetch-Dest": "empty",
        },
    )
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            status = r.status
            enc = r.headers.get("Content-Encoding", "") or ""
    except urllib.error.HTTPError as e:
        raw = e.read()
        status = e.code
        enc = (e.headers.get("Content-Encoding") if e.headers else "") or ""
    except Exception as e:
        return {
            "path": path,
            "ms": int((time.perf_counter() - t0) * 1000),
            "err": str(e)[:240],
            "ok": False,
        }
    ms = int((time.perf_counter() - t0) * 1000)
    body = gzip.decompress(raw) if (enc == "gzip" or raw[:2] == b"\x1f\x8b") else raw
    # Keep decoded bodies only when needed (/health JSON). Huge boards must not sit in RAM.
    keep = keep_body or _is_health_path(path)
    return {
        "path": path,
        "ms": ms,
        "status": status,
        "gzip": len(raw),
        "body": body if keep else b"",
        "ok": 200 <= status < 300,
    }


def parse_health(row: dict[str, Any]) -> dict[str, Any]:
    j: dict[str, Any] = {}
    if row.get("body"):
        try:
            j = json.loads(row["body"])
        except Exception:
            pass
    m = j.get("memory") or {}
    a = m.get("msy_adaptive") or {}
    return {
        "ms": row.get("ms"),
        "ok": j.get("ok"),
        "reachable": bool(row.get("ok")),
        "err": row.get("err"),
        "booting": j.get("booting"),
        "browse_ready": j.get("browse_ready"),
        "rss_mb": m.get("rss_mb"),
        "band": a.get("band"),
        "pair_len": a.get("pair_len"),
        "pair_max": a.get("pair_max"),
        "pair_ceiling": a.get("pair_ceiling"),
        "weapon_len": a.get("weapon_len"),
        "weapon_max": a.get("weapon_max"),
        "rpm": a.get("requests_per_min"),
        "api_cache_keys": m.get("api_cache_keys"),
        "body_keys": m.get("http_json_body_cache_keys"),
        "detail_keys": m.get("http_json_detail_body_cache_keys"),
        "body_mb": m.get("http_json_body_cache_mb"),
        "detail_mb": m.get("http_json_detail_body_cache_mb"),
        "body_budget_mb": m.get("http_json_body_cache_budget_mb"),
        "bsp_lru": m.get("bsp_group_lru"),
        "bsp_lru_max": m.get("bsp_group_lru_max"),
        "bsp_sharded": m.get("bsp_sharded"),
        "traffic_alert": m.get("traffic_alert"),
        "detail_hits": m.get("http_json_detail_body_hits"),
        "detail_misses": m.get("http_json_detail_body_misses"),
        "detail_hit_rate": m.get("http_json_detail_body_hit_rate"),
        "gunicorn_workers": m.get("gunicorn_workers"),
        "rss_container_est_mb": m.get("rss_container_est_mb"),
        "rss_mid_mb": a.get("rss_mid_mb"),
        "rss_pressure_mb": a.get("rss_pressure_mb"),
        "boot_rss_baseline_mb": a.get("boot_rss_baseline_mb"),
        "maxcp": m.get("maxcp"),
    }


def _summ(ms_list: list[int]) -> dict[str, Any] | None:
    if not ms_list:
        return None
    return {
        "n": len(ms_list),
        "p50": int(statistics.median(ms_list)),
        "mean": int(statistics.mean(ms_list)),
        "min": min(ms_list),
        "max": max(ms_list),
    }


def _live_abort_reasons(health: dict[str, Any]) -> list[str]:
    """Stop a live audit early when the site is already overloaded."""
    reasons: list[str] = []
    if not health.get("reachable") and not health.get("ok"):
        err = health.get("err") or "no response"
        reasons.append(f"live /health failed ({err})")
        return reasons
    ms = health.get("ms")
    try:
        if ms is not None and int(ms) >= LIVE_HEALTH_ABORT_MS:
            reasons.append(f"live /health took {ms} ms (stop at {LIVE_HEALTH_ABORT_MS}+ ms)")
    except (TypeError, ValueError):
        pass
    try:
        rss = health.get("rss_mb")
        if rss is not None and float(rss) >= LIVE_RSS_ABORT_MB:
            reasons.append(
                f"live per-worker RSS {rss} MB is in the overload zone (≥{int(LIVE_RSS_ABORT_MB)})"
            )
    except (TypeError, ValueError):
        pass
    try:
        c_rss = health.get("rss_container_est_mb")
        if c_rss is not None and float(c_rss) >= LIVE_RSS_CONTAINER_ABORT_MB:
            reasons.append(
                f"live container RSS est {c_rss} MB (≥{int(LIVE_RSS_CONTAINER_ABORT_MB)})"
            )
    except (TypeError, ValueError):
        pass
    alert = health.get("traffic_alert") or {}
    if isinstance(alert, dict) and alert.get("level") == "overload":
        reasons.append(f"live traffic_alert=overload (rss={alert.get('rss_mb')} rpm={alert.get('rpm')})")
    return reasons


def probe_target(
    base: str,
    *,
    label: str,
    include_matrix: bool = False,
    on_progress=None,
    abort_if_unhealthy: bool = False,
    steady_rounds: int = 4,
) -> dict[str, Any]:
    """One full audit of a base URL (live or local)."""

    def prog(msg: str) -> None:
        if on_progress:
            try:
                on_progress(msg)
            except Exception:
                pass

    t0 = time.perf_counter()
    prog(f"{label}: /health…")
    health0 = parse_health(fetch(base, "/health"))
    if abort_if_unhealthy:
        reasons = _live_abort_reasons(health0)
        if reasons:
            wall = int((time.perf_counter() - t0) * 1000)
            reason = "; ".join(reasons)
            prog(f"{label}: stopped early — {reason}")
            return {
                "label": label,
                "base": base,
                "wall_ms": wall,
                "health": health0,
                "health_after": health0,
                "cold": {},
                "warm": {},
                "steady": {},
                "aborted": True,
                "abort_reason": reason,
            }

    paths = list(CRITICAL_PATHS)
    if include_matrix:
        paths.extend(MATRIX_PATHS)

    cold: dict[str, Any] = {}
    warm: dict[str, Any] = {}
    for path in paths:
        prog(f"{label}: {path}")
        a = fetch(base, path)
        b = fetch(base, path)
        cold[path] = {
            "ms": a.get("ms"),
            "ok": a.get("ok"),
            "status": a.get("status"),
            "gzip": a.get("gzip"),
            "err": a.get("err"),
        }
        warm[path] = {
            "ms": b.get("ms"),
            "ok": b.get("ok"),
            "status": b.get("status"),
            "gzip": b.get("gzip"),
            "err": b.get("err"),
        }
        time.sleep(0.03)

    # Steady warm for detail/BSP (more samples)
    unit_ms = []
    char_ms = []
    bsp_ms = []
    rounds = max(1, min(4, int(steady_rounds or 4)))
    for i in range(rounds):
        prog(f"{label}: steady {i + 1}/{rounds}")
        u = fetch(base, "/api/unit/1001000150?lang=EN")
        if u.get("ok"):
            unit_ms.append(int(u["ms"]))
        c = fetch(base, "/api/character/1001000100?lang=EN")
        if c.get("ok"):
            char_ms.append(int(c["ms"]))
        bp = fetch(base, "/api/unit/1001000150/best_synergy_pilots?lang=EN")
        if bp.get("ok"):
            bsp_ms.append(int(bp["ms"]))

    prog(f"{label}: /health after…")
    health1 = parse_health(fetch(base, "/health"))
    wall = int((time.perf_counter() - t0) * 1000)
    return {
        "label": label,
        "base": base,
        "wall_ms": wall,
        "health": health0,
        "health_after": health1,
        "cold": cold,
        "warm": warm,
        "steady": {
            "unit": _summ(unit_ms),
            "char": _summ(char_ms),
            "bsp": _summ(bsp_ms),
        },
    }


def _ms(row: dict[str, Any] | None) -> int | None:
    if not row:
        return None
    if row.get("err") or not row.get("ok", True):
        return None
    try:
        return int(row["ms"])
    except (TypeError, ValueError, KeyError):
        return None


def build_insights(live: dict[str, Any], local: dict[str, Any] | None) -> list[str]:
    tips: list[str] = []
    lh = live.get("health_after") or live.get("health") or {}
    if live.get("skipped"):
        tips.append("Live probe was skipped. Check “Probe live site” only when the site is healthy, or use local first.")
        return tips
    if live.get("aborted"):
        tips.append(
            "Live audit stopped after /health — " + str(live.get("abort_reason") or "site looks overloaded")
            + ". Do not re-run a full live audit until after a Railway restart (or RSS drops below 1400 MB)."
        )
        return tips
    if not lh.get("reachable") and not lh.get("ok"):
        tips.append("Live /health unreachable — check Railway deploy or network.")
        return tips

    rss = lh.get("rss_mb")
    body_mb = lh.get("body_mb")
    band = lh.get("band")
    rpm = lh.get("rpm")

    if rss is not None:
        if float(rss) >= 1250:
            tips.append(
                f"Live RSS {rss} MB is in the pressure zone (≥1250). "
                "Adaptive pair cache should already be floored — normal under load. "
                "Act only if browse/detail feel laggy or RSS keeps climbing past ~1.4 GB with no relief."
            )
        elif float(rss) >= 1100:
            tips.append(f"Live RSS {rss} MB is elevated (mid band). Watch if it keeps climbing.")
        else:
            tips.append(f"Live RSS {rss} MB looks calm relative to the ~1.1–1.25 GB pressure bands.")

    if body_mb is not None:
        if float(body_mb) > 8:
            tips.append(f"Live body cache {body_mb} MB is over the 8 MB budget — unexpected retention.")
        else:
            tips.append(f"Live body cache {body_mb} MB is within budget (gzip-first boards OK).")
    else:
        tips.append("Live /health missing body_mb — older deploy without the RSS retention fields.")

    if band == "pressure" and rss is not None and float(rss) < 1250 and (rpm or 0) >= 80:
        tips.append(
            f"Band is pressure from traffic (rpm≈{rpm}), not only RSS. Pair cache stays floored — expected under load."
        )

    unit = (live.get("steady") or {}).get("unit") or {}
    bsp = (live.get("steady") or {}).get("bsp") or {}
    if unit.get("p50") is not None:
        if unit["p50"] > 600:
            tips.append(f"Live unit warm p50 {unit['p50']} ms is heavy (RTT + worker).")
        else:
            tips.append(f"Live unit warm p50 {unit['p50']} ms is in the normal TW→Railway range.")
    if bsp.get("max") is not None and bsp.get("p50") is not None and bsp["max"] > 2000 and bsp["p50"] < 500:
        tips.append(
            f"Live BSP had a cold-shard spike (max {bsp['max']} ms) while warm p50 stayed {bsp['p50']} ms — normal."
        )

    home = _ms((live.get("warm") or {}).get("/"))
    if home is not None and home > 1500:
        tips.append(f"Live homepage warm {home} ms — above snappy bar; check RSS / worker.")

    if local:
        loc_h = local.get("health_after") or local.get("health") or {}
        if not loc_h.get("reachable") and not loc_h.get("ok"):
            tips.append("Local :5000 not reachable — start `python wsgi.py` to compare.")
        else:
            lu = ((local.get("steady") or {}).get("unit") or {}).get("p50")
            if lu is not None and unit.get("p50") is not None:
                tips.append(
                    f"Local unit warm p50 {lu} ms vs live {unit['p50']} ms "
                    "(local should be near 1–20 ms if the process is warm)."
                )
            if loc_h.get("body_mb") is not None and body_mb is not None:
                tips.append(
                    f"Body cache MB — local {loc_h.get('body_mb')} · live {body_mb}."
                )
            # Gate: new fields on live match local capability
            if loc_h.get("body_budget_mb") is not None and lh.get("body_budget_mb") is None:
                tips.append("Local has body_budget_mb but live does not — live may be behind this tree.")
            elif loc_h.get("body_budget_mb") is not None and lh.get("body_budget_mb") is not None:
                tips.append("Live and local both expose body cache budget fields (deploy fingerprint OK).")

    if not tips:
        tips.append("No strong signals — see the tables for raw timings.")
    return tips


def build_verdict(live: dict[str, Any], insights: list[str]) -> dict[str, str]:
    """Short Callout-style headline for the dashboard UI."""
    if live.get("skipped"):
        return {
            "tone": "ok",
            "title": "Verdict: live probe skipped (local only)",
            "body": insights[0] if insights else "Check “Probe live site” to measure production. Default is local so the audit cannot slow the live site.",
        }
    if live.get("aborted"):
        return {
            "tone": "bad",
            "title": "Verdict: live probe stopped early — site looks overloaded",
            "body": (live.get("abort_reason") or "Live /health was already slow.")
            + " Restart the Railway service to drop RSS, then retry a light probe.",
        }
    lh = live.get("health_after") or live.get("health") or {}
    if not lh.get("reachable") and not lh.get("ok"):
        return {
            "tone": "bad",
            "title": "Verdict: live unreachable",
            "body": insights[0] if insights else "Could not reach live /health.",
        }

    rss = lh.get("rss_mb")
    body_mb = lh.get("body_mb")
    unit = ((live.get("steady") or {}).get("unit") or {}).get("p50")
    bsp = ((live.get("steady") or {}).get("bsp") or {}).get("p50")
    band = lh.get("band")
    rpm = lh.get("rpm")

    body = " ".join(insights[:3]) if insights else ""
    warm_ok = (unit is None or unit <= SNAPPY_WARM_WARN_MS) and (bsp is None or bsp <= SNAPPY_WARM_WARN_MS)

    workers = lh.get("gunicorn_workers") or 1
    c_rss = lh.get("rss_container_est_mb")
    try:
        c_rss_f = float(c_rss) if c_rss is not None else (float(rss) * int(workers) if rss is not None else None)
    except (TypeError, ValueError):
        c_rss_f = None
    if rss is not None and float(rss) >= SNAPPY_RSS_WORKER_BAD_MB:
        return {
            "tone": "bad",
            "title": f"Verdict: per-worker RSS {rss} MB very high (workers={workers})",
            "body": body,
        }
    if c_rss_f is not None and c_rss_f >= SNAPPY_RSS_CONTAINER_BAD_MB:
        return {
            "tone": "bad",
            "title": f"Verdict: container RSS est {c_rss_f} MB — dual-worker OOM risk",
            "body": body,
        }
    if rss is not None and float(rss) >= SNAPPY_RSS_WORKER_WARN_MB:
        # Pressure band with healthy warm paths = adaptive doing its job, not an emergency.
        if warm_ok:
            return {
                "tone": "warn",
                "title": "Verdict: per-worker RSS pressure — adaptive holding; no action needed",
                "body": body,
            }
        return {
            "tone": "bad",
            "title": "Verdict: live under RSS pressure — warm paths heavy",
            "body": body,
        }
    if body_mb is not None and float(body_mb) > 8:
        return {
            "tone": "warn",
            "title": "Verdict: body cache over budget — check matrix retention",
            "body": body,
        }
    if unit is not None and unit > 600:
        return {
            "tone": "warn",
            "title": "Verdict: warm detail paths are heavy",
            "body": body,
        }

    title = "Verdict: live warm paths look under control"
    if rss is not None and body_mb is not None and unit is not None and bsp is not None:
        wnote = f"workers={workers}"
        cnote = f" · container ~{c_rss_f} MB" if c_rss_f is not None else ""
        title = (
            f"Verdict: warm OK — {wnote} · worker RSS {rss} MB{cnote} · body {body_mb} MB · "
            f"unit p50 {unit} ms · BSP p50 {bsp} ms"
        )
        if band == "pressure" and (rpm or 0) >= 80 and float(rss) < SNAPPY_RSS_WORKER_WARN_MB:
            title = "Verdict: snappy warm paths — band=pressure is traffic, not a stuck heap"
    return {"tone": "ok", "title": title, "body": body}


def chart_bars(live: dict[str, Any]) -> list[dict[str, Any]]:
    """Bars for the dashboard warm-TTFB chart (label + ms) — same set as the canvas."""
    bars: list[dict[str, Any]] = []
    steady = live.get("steady") or {}
    for key, label in (("unit", "unit warm p50"), ("char", "char warm p50"), ("bsp", "BSP warm p50")):
        p50 = (steady.get(key) or {}).get("p50")
        if p50 is not None:
            bars.append({"label": label, "ms": int(p50)})
    ha = live.get("health_after") or {}
    if ha.get("ms") is not None:
        bars.append({"label": "/health after", "ms": int(ha["ms"])})
    warm = live.get("warm") or {}
    for path, label in (
        ("/api/characters?lang=EN", "/api/characters"),
        ("/api/banner_timeline?lang=EN&sv=23", "/api/banner_timeline"),
        ("/api/tag_matrix?lang=EN", "tag_matrix EN"),
        ("/api/debuff_matrix?lang=EN", "debuff_matrix EN"),
    ):
        ms = _ms(warm.get(path))
        if ms is not None:
            bars.append({"label": label, "ms": ms})
    return bars


def _gzip_kb(row: dict[str, Any] | None) -> str:
    if not row or row.get("gzip") is None:
        return "—"
    try:
        n = int(row["gzip"])
    except (TypeError, ValueError):
        return "—"
    if n >= 1024:
        return f"{n / 1024:.1f} KB"
    return f"{n} B"


def load_history(path: Path | None = None) -> list[dict[str, Any]]:
    path = path or HISTORY_STORE
    if not path.is_file():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return list(data) if isinstance(data, list) else []
    except Exception:
        return []


def append_history(live: dict[str, Any], at: str, path: Path | None = None) -> list[dict[str, Any]]:
    """Keep last 12 health snaps so RSS-over-day table can grow across Updates."""
    path = path or HISTORY_STORE
    if live.get("skipped"):
        return load_history(path)
    lh = live.get("health_after") or live.get("health") or {}
    if lh.get("rss_mb") is None and not (lh.get("reachable") or lh.get("ok")):
        return load_history(path)
    entry = {
        "at": at,
        "rss_mb": lh.get("rss_mb"),
        "rss_container_est_mb": lh.get("rss_container_est_mb"),
        "gunicorn_workers": lh.get("gunicorn_workers"),
        "body_mb": lh.get("body_mb"),
        "detail_mb": lh.get("detail_mb"),
        "detail_hit_rate": lh.get("detail_hit_rate"),
        "band": lh.get("band"),
        "rpm": lh.get("rpm"),
        "pair_len": lh.get("pair_len"),
        "pair_max": lh.get("pair_max"),
        "body_budget_mb": lh.get("body_budget_mb"),
        "bsp_lru": lh.get("bsp_lru"),
        "bsp_lru_max": lh.get("bsp_lru_max"),
        "api_cache_keys": lh.get("api_cache_keys"),
        "bsp_sharded": lh.get("bsp_sharded"),
        "weapon_len": lh.get("weapon_len"),
        "weapon_max": lh.get("weapon_max"),
        "health_ms": lh.get("ms"),
    }
    hist = load_history(path)
    hist.append(entry)
    hist = hist[-12:]
    path.write_text(json.dumps(hist, indent=2, default=str), encoding="utf-8")
    return hist


def load_pulse_history(path: Path | None = None) -> list[dict[str, Any]]:
    path = path or PULSE_HISTORY_STORE
    if not path.is_file():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return list(data) if isinstance(data, list) else []
    except Exception:
        return []


def append_pulse_history(pulse: dict[str, Any], path: Path | None = None) -> list[dict[str, Any]]:
    path = path or PULSE_HISTORY_STORE
    hist = load_pulse_history(path)
    snap = {
        "at": pulse.get("at"),
        "kind": pulse.get("kind") or "pulse",
        "health_ms": pulse.get("health_ms"),
        "rss_mb": pulse.get("rss_mb"),
        "rss_container_est_mb": pulse.get("rss_container_est_mb"),
        "gunicorn_workers": pulse.get("gunicorn_workers"),
        "band": pulse.get("band"),
        "rpm": pulse.get("rpm"),
        "detail_hit_rate": pulse.get("detail_hit_rate"),
        "unit_warm_ms": pulse.get("unit_warm_ms"),
        "char_warm_ms": pulse.get("char_warm_ms"),
        "chars_list_ms": pulse.get("chars_list_ms"),
        "timeline_ms": pulse.get("timeline_ms"),
        "reachable": pulse.get("reachable"),
    }
    hist.append(snap)
    hist = hist[-PULSE_HISTORY_MAX:]
    path.write_text(json.dumps(hist, indent=2, default=str), encoding="utf-8")
    return hist


def probe_live_pulse(
    base: str = LIVE_BASE,
    *,
    on_progress=None,
    include_warm_sample: bool = True,
) -> dict[str, Any]:
    """Light live sample: /health + a few warm paths. Safe for continuous track."""

    def prog(msg: str) -> None:
        if on_progress:
            try:
                on_progress(msg)
            except Exception:
                pass

    t0 = time.perf_counter()
    at = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
    prog("pulse: /health…")
    hrow = fetch(base, "/health")
    health = parse_health(hrow)
    unit_ms = char_ms = chars_ms = tl_ms = probe_ms = None
    if include_warm_sample and health.get("reachable") and health.get("ok") and not health.get("booting"):
        prog("pulse: warm samples…")
        # One warm hit each — cheap vs full audit; still needs Referer (fetch sets it).
        # client_version is the queue canary: multi‑second on ~67B = worker saturated.
        for path, key in (
            ("/api/client_version", "probe"),
            ("/api/characters?lang=EN", "chars"),
            ("/api/banner_timeline?lang=EN&sv=23", "tl"),
            ("/api/unit/1001000150?lang=EN", "unit"),
            ("/api/character/1001000100?lang=EN", "char"),
        ):
            row = fetch(base, path)
            if row.get("ok"):
                try:
                    ms = int(row["ms"])
                except (TypeError, ValueError, KeyError):
                    ms = None
                if key == "probe":
                    probe_ms = ms
                elif key == "chars":
                    chars_ms = ms
                elif key == "tl":
                    tl_ms = ms
                elif key == "unit":
                    unit_ms = ms
                elif key == "char":
                    char_ms = ms
            time.sleep(0.02)

    workers = health.get("gunicorn_workers")
    try:
        workers = int(workers) if workers is not None else 0
    except (TypeError, ValueError):
        workers = 0
    if workers <= 0:
        # Interim: live Procfile is workers=2; /health field ships on next deploy.
        host = (base or "").lower()
        workers = 2 if ("railway.app" in host or "ggendb" in host) else 1
    workers = max(1, workers)
    rss = health.get("rss_mb")
    c_rss = health.get("rss_container_est_mb")
    if c_rss is None and rss is not None:
        try:
            c_rss = round(float(rss) * workers, 1)
        except (TypeError, ValueError):
            c_rss = None

    pulse = {
        "kind": "pulse",
        "at": at,
        "base": base.rstrip("/"),
        "wall_ms": int((time.perf_counter() - t0) * 1000),
        "reachable": bool(health.get("reachable")),
        "ok": health.get("ok"),
        "booting": health.get("booting"),
        "browse_ready": health.get("browse_ready"),
        "health_ms": health.get("ms"),
        "rss_mb": rss,
        "rss_container_est_mb": c_rss,
        "gunicorn_workers": workers,
        "band": health.get("band"),
        "rpm": health.get("rpm"),
        "pair_len": health.get("pair_len"),
        "pair_max": health.get("pair_max"),
        "body_mb": health.get("body_mb"),
        "detail_mb": health.get("detail_mb"),
        "detail_hit_rate": health.get("detail_hit_rate"),
        "detail_hits": health.get("detail_hits"),
        "detail_misses": health.get("detail_misses"),
        "traffic_alert": health.get("traffic_alert"),
        "unit_warm_ms": unit_ms,
        "char_warm_ms": char_ms,
        "chars_list_ms": chars_ms,
        "timeline_ms": tl_ms,
        "client_version_ms": probe_ms,
        "rss_mid_mb": health.get("rss_mid_mb"),
        "rss_pressure_mb": health.get("rss_pressure_mb"),
        "health": health,
        "err": health.get("err"),
    }
    pulse["alerts"] = evaluate_alerts(pulse)
    pulse["workers_cost"] = workers2_cost_benefit(pulse, load_pulse_history())
    return pulse


def evaluate_alerts(pulse: dict[str, Any]) -> list[dict[str, Any]]:
    """Severity: info | warn | critical. Ordered worst-first."""
    alerts: list[dict[str, Any]] = []

    def add(level: str, code: str, title: str, detail: str, action: str) -> None:
        alerts.append(
            {
                "level": level,
                "code": code,
                "title": title,
                "detail": detail,
                "action": action,
            }
        )

    if not pulse.get("reachable"):
        add(
            "critical",
            "unreachable",
            "Live site unreachable",
            str(pulse.get("err") or "no /health response"),
            "Check Railway status / redeploy. Do not run a full live audit until /health returns.",
        )
        return alerts

    if pulse.get("booting"):
        add(
            "warn",
            "booting",
            "Site still booting",
            "browse_ready may be false; lists can 503 warming_up briefly.",
            "Wait for /health booting:false. Avoid heavy probes during boot.",
        )

    hms = pulse.get("health_ms")
    try:
        if hms is not None and int(hms) >= SNAPPY_HEALTH_BAD_MS:
            add(
                "critical",
                "health_slow",
                f"/health {hms} ms (snappy bar ~300 ms)",
                "Worker likely GIL-stuck or thrashing under RSS/traffic.",
                "Restart Railway web service. Skip full audits. Check adaptive band + pair cache.",
            )
        elif hms is not None and int(hms) >= SNAPPY_HEALTH_WARN_MS:
            add(
                "warn",
                "health_elevated",
                f"/health {hms} ms — above snappy floor",
                "Incoming pressure; warm paths may climb next.",
                "Watch next pulses. If it stays >500 ms, prepare a restart.",
            )
    except (TypeError, ValueError):
        pass

    rss = pulse.get("rss_mb")
    c_rss = pulse.get("rss_container_est_mb")
    workers = pulse.get("gunicorn_workers") or 1
    try:
        if rss is not None and float(rss) >= SNAPPY_RSS_WORKER_BAD_MB:
            add(
                "critical",
                "rss_worker",
                f"Per-worker RSS {rss} MB (×{workers} ≈ {c_rss} MB container)",
                "Single worker heap past safe zone even on 24GB plan.",
                "Restart Railway. Then check for leak (OCR/matrix decode/boot prewarm).",
            )
        elif c_rss is not None and float(c_rss) >= SNAPPY_RSS_CONTAINER_BAD_MB:
            add(
                "critical",
                "rss_container",
                f"Container RSS est {c_rss} MB (workers={workers})",
                "Dual-worker RAM bill + OOM risk.",
                "Restart Railway. Consider temporary workers=1 only if container keeps climbing after restart.",
            )
        elif rss is not None and float(rss) >= SNAPPY_RSS_WORKER_WARN_MB:
            add(
                "warn",
                "rss_worker_elevated",
                f"Per-worker RSS {rss} MB — pressure zone",
                f"Container est ~{c_rss} MB. Adaptive should shrink caches.",
                "Confirm band shrinks pair cache. No action if warm paths stay <500 ms.",
            )
        elif c_rss is not None and float(c_rss) >= SNAPPY_RSS_CONTAINER_WARN_MB:
            add(
                "warn",
                "rss_container_elevated",
                f"Container RSS est {c_rss} MB (workers={workers})",
                "Expected dual-worker cost is ~1.5–2.5 GB warm; this is high.",
                "Track for 15–30 min. Restart if climbing with slow /health.",
            )
    except (TypeError, ValueError):
        pass

    for key, label in (
        ("unit_warm_ms", "Unit detail warm"),
        ("char_warm_ms", "Char detail warm"),
        ("chars_list_ms", "Characters list"),
        ("timeline_ms", "Banner timeline"),
    ):
        ms = pulse.get(key)
        try:
            if ms is None:
                continue
            ms_i = int(ms)
            if ms_i >= SNAPPY_WARM_BAD_MS:
                add(
                    "critical",
                    f"slow_{key}",
                    f"{label} {ms_i} ms",
                    "Below snappy bar — users feel lag on browse/detail/tl.",
                    "Check Railway restart + detail shards hit rate. Do not slim /tl.",
                )
            elif ms_i >= SNAPPY_WARM_WARN_MS:
                add(
                    "warn",
                    f"elevated_{key}",
                    f"{label} {ms_i} ms — climbing vs ~300 ms bar",
                    "Early warning before a visible outage.",
                    "Keep Live Track on. If two more pulses stay elevated, restart.",
                )
        except (TypeError, ValueError):
            pass

    ta = pulse.get("traffic_alert") or {}
    if isinstance(ta, dict) and ta.get("level") == "overload":
        add(
            "critical",
            "traffic_overload",
            "Server traffic_alert=overload",
            f"rss={ta.get('rss_mb')} rpm={ta.get('rpm')}",
            "Restart Railway. Pause live audits and matrix probes.",
        )

    band = pulse.get("band")
    rpm = pulse.get("rpm") or 0
    try:
        if band == "pressure" and float(rss or 0) < 1100 and float(rpm) < 80:
            add(
                "warn",
                "pressure_at_idle",
                "Band stuck on pressure while idle",
                f"rss={rss} rpm={rpm} — snappy-bar says this is a bug class.",
                "Inspect adaptive thresholds / stuck trim. Prefer restart if /health also elevated.",
            )
    except (TypeError, ValueError):
        pass

    # Observability: /health must always expose workers + body cache (Dec 2026 indent bug).
    raw_health = pulse.get("health") if isinstance(pulse.get("health"), dict) else {}
    if pulse.get("reachable") and raw_health:
        if raw_health.get("gunicorn_workers") is None:
            add(
                "critical",
                "health_missing_workers",
                "/health missing gunicorn_workers",
                "Body-cache/worker fields likely indented under an except again.",
                "Fix /health payload; do not ship until gunicorn_workers is always present.",
            )
        if raw_health.get("body_keys") is None and raw_health.get("body_mb") is None:
            add(
                "warn",
                "health_missing_body_cache",
                "/health missing http_json body cache stats",
                "Cannot diagnose GIL rebuild storms without body cache keys/MB.",
                "Confirm /health always reports http_json_body_cache_* fields.",
            )

    # Adaptive mid/pressure too high → calm while browse is dead (Dec 2026 2600/3200).
    try:
        mid = pulse.get("rss_mid_mb")
        press = pulse.get("rss_pressure_mb")
        if mid is not None and float(mid) > SNAPPY_ADAPTIVE_MID_MAX_MB:
            add(
                "critical",
                "adaptive_mid_too_high",
                f"Adaptive mid {mid} MB (cap {int(SNAPPY_ADAPTIVE_MID_MAX_MB)})",
                "Thresholds raised for RAM headroom — GIL death stays 'calm'.",
                "Clear Railway MSY_ADAPTIVE_RSS_MID/PRESSURE overrides; keep defaults ≤1450/1900.",
            )
        elif press is not None and float(press) > SNAPPY_ADAPTIVE_PRESSURE_MAX_MB:
            add(
                "critical",
                "adaptive_pressure_too_high",
                f"Adaptive pressure {press} MB (cap {int(SNAPPY_ADAPTIVE_PRESSURE_MAX_MB)})",
                "Worker will not trim until near-OOM.",
                "Clear MSY_ADAPTIVE_RSS_PRESSURE env override on Railway.",
            )
    except (TypeError, ValueError):
        pass

    # Queue canary — tiny JSON delayed = Max CP / rebuild monopoly.
    try:
        pms = pulse.get("client_version_ms")
        if pms is not None and int(pms) >= SNAPPY_PROBE_BAD_MS:
            add(
                "critical",
                "queue_saturated",
                f"/api/client_version {pms} ms (queue canary)",
                "Tiny endpoint delayed — gthread worker saturated (often Max CP / cold rebuild).",
                "Restart Railway. Confirm Max CP slots=1 under mid RSS; do not add workers.",
            )
        elif pms is not None and int(pms) >= SNAPPY_PROBE_WARN_MS:
            add(
                "warn",
                "queue_elevated",
                f"/api/client_version {pms} ms — queue climbing",
                "Early signal before browse looks dead.",
                "Watch Max CP in_flight + RSS. Restart if next pulse stays elevated.",
            )
    except (TypeError, ValueError):
        pass

    hit = pulse.get("detail_hit_rate")
    try:
        total = (pulse.get("detail_hits") or 0) + (pulse.get("detail_misses") or 0)
        hit_f = float(hit) if hit is not None else None
        ums = pulse.get("unit_warm_ms")
        cms = pulse.get("char_warm_ms")
        warm_slow = False
        for ms in (ums, cms):
            if ms is not None and int(ms) >= SNAPPY_WARM_WARN_MS:
                warm_slow = True
                break
        # Low hit rate alone is normal on quiet probes; warn when latency is bad or hit is very low.
        if (
            hit_f is not None
            and hit_f < 0.35
            and total >= 40
            and (warm_slow or hit_f < 0.08)
        ):
            add(
                "warn",
                "detail_hit_low",
                f"Detail body hit rate {hit_f:.0%}",
                "Cold rebuilds may be queueing cheap endpoints again.",
                "Confirm detail shards serving; check hover/prefetch caps; restart if warm detail stays slow.",
            )
    except (TypeError, ValueError):
        pass

    level_rank = {"critical": 0, "warn": 1, "info": 2}
    alerts.sort(key=lambda a: level_rank.get(a.get("level") or "info", 9))
    return alerts


def workers2_cost_benefit(pulse: dict[str, Any], pulse_hist: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Explain workers=2 RAM cost vs latency/queue help using current pulse + history."""
    workers = pulse.get("gunicorn_workers") or 1
    try:
        workers = max(1, int(workers))
    except (TypeError, ValueError):
        workers = 1
    rss = pulse.get("rss_mb")
    c_rss = pulse.get("rss_container_est_mb")
    try:
        rss_f = float(rss) if rss is not None else None
    except (TypeError, ValueError):
        rss_f = None
    try:
        c_rss_f = float(c_rss) if c_rss is not None else (rss_f * workers if rss_f is not None else None)
    except (TypeError, ValueError):
        c_rss_f = None

    # Cost vs 1-worker quiet baseline (~0.95GB).
    extra_mb = None
    if c_rss_f is not None:
        extra_mb = round(c_rss_f - WORKERS1_BASELINE_RSS_MB, 1)
    cost_note = (
        f"workers={workers} · per-worker RSS {rss if rss is not None else '—'} MB · "
        f"container est {c_rss_f if c_rss_f is not None else '—'} MB"
    )
    if extra_mb is not None:
        cost_note += f" · ~{extra_mb:+.0f} MB vs 1-worker quiet floor (~{int(WORKERS1_BASELINE_RSS_MB)} MB)"

    hist = list(pulse_hist or [])
    recent = hist[-30:] if hist else []
    health_samples = [int(x["health_ms"]) for x in recent if x.get("health_ms") is not None]
    unit_samples = [int(x["unit_warm_ms"]) for x in recent if x.get("unit_warm_ms") is not None]
    rpm_samples = [float(x["rpm"]) for x in recent if x.get("rpm") is not None]

    help_bits: list[str] = []
    if health_samples:
        help_bits.append(f"recent /health p50 {int(statistics.median(health_samples))} ms (n={len(health_samples)})")
    if unit_samples:
        help_bits.append(f"unit warm p50 {int(statistics.median(unit_samples))} ms")
    if rpm_samples:
        help_bits.append(f"rpm p50 {int(statistics.median(rpm_samples))}")

    # Help thesis: 2 workers absorb parallel detail storms; cost is ~2× worker RSS.
    benefit = (
        "Second gthread worker absorbs parallel detail/browse so /health and lists stay near the "
        "~300 ms snappy floor while one worker rebuilds a cold dossier."
    )
    cost = (
        "RAM cost is roughly 2× per-worker RSS (each process holds its own caches). "
        f"Expected warm container ~{int(WORKERS2_EXPECTED_CONTAINER_MB)} MB on this plan; "
        "abort/alert if container est climbs past ~4 GB or per-worker past ~2 GB."
    )

    verdict = "tracking"
    try:
        hms = int(pulse.get("health_ms") or 0)
        ums = pulse.get("unit_warm_ms")
        ums_i = int(ums) if ums is not None else None
        if workers >= 2 and hms and hms <= SNAPPY_HEALTH_WARN_MS and (ums_i is None or ums_i <= SNAPPY_WARM_WARN_MS):
            if c_rss_f is not None and c_rss_f <= SNAPPY_RSS_CONTAINER_WARN_MB:
                verdict = "helping — latency OK; RAM within dual-worker budget"
            else:
                verdict = "helping latency, but RAM cost is high — watch container RSS"
        elif workers >= 2 and (hms >= SNAPPY_HEALTH_BAD_MS or (ums_i is not None and ums_i >= SNAPPY_WARM_BAD_MS)):
            verdict = "paying RAM but not getting snappy latency — investigate / restart"
        elif workers < 2:
            verdict = "workers=1 — lower RAM, higher queue risk under parallel detail"
    except (TypeError, ValueError):
        pass

    return {
        "workers": workers,
        "rss_worker_mb": rss_f,
        "rss_container_est_mb": c_rss_f,
        "extra_vs_1worker_mb": extra_mb,
        "cost_note": cost_note,
        "cost": cost,
        "benefit": benefit,
        "help_bits": help_bits,
        "verdict": verdict,
        "samples": len(recent),
    }


def save_alerts(alerts: list[dict[str, Any]], pulse: dict[str, Any] | None = None) -> Path:
    payload = {
        "at": (pulse or {}).get("at") or datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "base": (pulse or {}).get("base") or LIVE_BASE,
        "alerts": alerts,
        "pulse_summary": {
            "health_ms": (pulse or {}).get("health_ms"),
            "rss_mb": (pulse or {}).get("rss_mb"),
            "rss_container_est_mb": (pulse or {}).get("rss_container_est_mb"),
            "gunicorn_workers": (pulse or {}).get("gunicorn_workers"),
            "band": (pulse or {}).get("band"),
            "rpm": (pulse or {}).get("rpm"),
            "unit_warm_ms": (pulse or {}).get("unit_warm_ms"),
            "detail_hit_rate": (pulse or {}).get("detail_hit_rate"),
        },
    }
    ALERTS_STORE.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
    return ALERTS_STORE


def write_agent_wakeup(alerts: list[dict[str, Any]], pulse: dict[str, Any]) -> Path | None:
    """Leave a work order for Cursor/agent when owner is away and severity is critical."""
    critical = [a for a in alerts if a.get("level") == "critical"]
    if not critical:
        if AGENT_WAKEUP_STORE.is_file():
            try:
                # Keep last critical until cleared; do not wipe on calm pulse
                # unless explicitly resolved — leave file; watchdog can --clear-wakeup.
                pass
            except Exception:
                pass
        return None
    payload = {
        "priority": "critical",
        "created_at": pulse.get("at"),
        "base": pulse.get("base") or LIVE_BASE,
        "status": "needs_agent",
        "summary": critical[0].get("title"),
        "alerts": critical,
        "pulse": {
            "health_ms": pulse.get("health_ms"),
            "rss_mb": pulse.get("rss_mb"),
            "rss_container_est_mb": pulse.get("rss_container_est_mb"),
            "gunicorn_workers": pulse.get("gunicorn_workers"),
            "band": pulse.get("band"),
            "rpm": pulse.get("rpm"),
            "unit_warm_ms": pulse.get("unit_warm_ms"),
            "chars_list_ms": pulse.get("chars_list_ms"),
            "timeline_ms": pulse.get("timeline_ms"),
            "detail_hit_rate": pulse.get("detail_hit_rate"),
        },
        "instructions_for_agent": [
            "Read scripts/load_perf_agent_wakeup.json and scripts/load_perf_alerts.json.",
            "Fetch live https://ggendb.up.railway.app/health and confirm severity.",
            "If /health is slow or RSS critical: tell owner to restart Railway web (agent cannot restart Railway without credentials).",
            "Do not slim /tl, do not idle-prefetch megabyte boards, do not re-enable OCR.",
            "Re-pulse after owner restart; clear wakeup with: py -3 scripts/load_perf_watchdog.py --clear-wakeup",
            "Honor verify-live-before-fixed and snappy bar rules.",
        ],
    }
    AGENT_WAKEUP_STORE.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
    return AGENT_WAKEUP_STORE


def clear_agent_wakeup() -> bool:
    if AGENT_WAKEUP_STORE.is_file():
        AGENT_WAKEUP_STORE.unlink()
        return True
    return False


def notify_windows(title: str, body: str) -> None:
    """Best-effort Windows toast (no extra deps)."""
    if not sys.platform.startswith("win"):
        return
    # Escape for PowerShell single-quoted string
    t = (title or "GGen perf").replace("'", "''")[:80]
    b = (body or "").replace("'", "''")[:220]
    ps = (
        "[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] > $null; "
        "$template = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent("
        "[Windows.UI.Notifications.ToastTemplateType]::ToastText02); "
        "$text = $template.GetElementsByTagName('text'); "
        f"$text.Item(0).AppendChild($template.CreateTextNode('{t}')) | Out-Null; "
        f"$text.Item(1).AppendChild($template.CreateTextNode('{b}')) | Out-Null; "
        "$toast = [Windows.UI.Notifications.ToastNotification]::new($template); "
        "[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('GGen Load Perf').Show($toast);"
    )
    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps],
            capture_output=True,
            text=True,
            timeout=8,
            check=False,
        )
    except Exception:
        pass


def run_pulse_cycle(
    *,
    live_base: str = LIVE_BASE,
    notify: bool = True,
    wake_agent: bool = True,
    on_progress=None,
) -> dict[str, Any]:
    """One live pulse → history → alerts → optional toast + agent wakeup."""
    pulse = probe_live_pulse(live_base, on_progress=on_progress, include_warm_sample=True)
    append_pulse_history(pulse)
    alerts = pulse.get("alerts") or []
    save_alerts(alerts, pulse)
    if wake_agent:
        write_agent_wakeup(alerts, pulse)
    worst = None
    for a in alerts:
        if a.get("level") == "critical":
            worst = a
            break
        if a.get("level") == "warn" and worst is None:
            worst = a
    if notify and worst is not None:
        notify_windows(
            f"GGen perf · {worst.get('level')}",
            str(worst.get("title") or "")[:200],
        )
    return pulse


def build_dashboard(live: dict[str, Any], local: dict[str, Any] | None, history: list[dict[str, Any]]) -> dict[str, Any]:
    """Canvas-parity sections for the desktop UI."""
    lh = live.get("health_after") or live.get("health") or {}
    h0 = live.get("health") or {}
    steady = live.get("steady") or {}
    cold = live.get("cold") or {}
    warm = live.get("warm") or {}
    prior = history[-2] if len(history) >= 2 else None
    current = history[-1] if history else None

    pills: list[dict[str, Any]] = []
    if lh.get("body_budget_mb") is not None and lh.get("body_mb") is not None:
        pills.append({"text": "Live: deploy fields OK", "active": True})
    rss = lh.get("rss_mb")
    if prior and prior.get("rss_mb") is not None and rss is not None:
        try:
            pills.append(
                {
                    "text": f"RSS {prior['rss_mb']} → {rss} MB",
                    "active": float(rss) < float(prior["rss_mb"]),
                }
            )
        except (TypeError, ValueError):
            pass
    if lh.get("body_mb") is not None:
        bud = lh.get("body_budget_mb") if lh.get("body_budget_mb") is not None else 8
        pills.append({"text": f"Body cache ~{lh['body_mb']} MB (budget {bud})", "active": False})
    if prior and prior.get("rss_mb") is not None and rss is not None:
        try:
            if float(rss) >= 1100:
                pills.append({"text": f"RSS elevated ~{rss} MB", "active": False})
        except (TypeError, ValueError):
            pass
    if lh.get("band"):
        pills.append({"text": f"Band: {lh.get('band')}", "active": False})
    workers = lh.get("gunicorn_workers")
    if workers is not None:
        pills.append({"text": f"Workers: {workers}", "active": int(workers or 0) >= 2})
    c_rss = lh.get("rss_container_est_mb")
    if c_rss is not None:
        pills.append({"text": f"Container est ~{c_rss} MB", "active": False})
    hit = lh.get("detail_hit_rate")
    if hit is not None:
        try:
            pills.append({"text": f"Detail hit {float(hit):.0%}", "active": float(hit) >= 0.5})
        except (TypeError, ValueError):
            pass

    stats_primary = [
        {
            "key": "rss",
            "label": "Worker RSS",
            "value": f"{rss} MB" if rss is not None else "—",
            "tone": _rss_tone(rss, container=False),
        },
        {
            "key": "body",
            "label": "Body cache",
            "value": f"{lh.get('body_mb')} MB" if lh.get("body_mb") is not None else "—",
            "tone": "bad" if (lh.get("body_mb") is not None and float(lh["body_mb"]) > 8) else "ok",
        },
        {
            "key": "unit",
            "label": "Unit warm p50",
            "value": f"{(steady.get('unit') or {}).get('p50')}ms" if (steady.get("unit") or {}).get("p50") is not None else "—",
            "tone": _warm_ms_tone((steady.get("unit") or {}).get("p50")),
        },
        {
            "key": "bsp",
            "label": "BSP warm p50",
            "value": f"{(steady.get('bsp') or {}).get('p50')}ms" if (steady.get("bsp") or {}).get("p50") is not None else "—",
            "tone": _warm_ms_tone((steady.get("bsp") or {}).get("p50")),
        },
    ]
    prior_rss = prior.get("rss_mb") if prior else None
    prior_body = prior.get("body_mb") if prior else None
    stats_secondary = [
        {
            "key": "prior_rss",
            "label": "Container RSS est",
            "value": f"{c_rss} MB" if c_rss is not None else "—",
            "tone": _rss_tone(c_rss, container=True),
        },
        {
            "key": "prior_body",
            "label": "Prior worker RSS",
            "value": f"{prior_rss} MB" if prior_rss is not None else "—",
            "tone": _rss_tone(prior_rss, container=False),
        },
        {
            "key": "char",
            "label": "Char warm p50",
            "value": f"{(steady.get('char') or {}).get('p50')}ms" if (steady.get("char") or {}).get("p50") is not None else "—",
            "tone": _warm_ms_tone((steady.get("char") or {}).get("p50")),
        },
        {
            "key": "health",
            "label": "/health after",
            "value": f"{lh.get('ms')}ms" if lh.get("ms") is not None else "—",
            "tone": _warm_ms_tone(lh.get("ms"), health=True),
        },
    ]

    steady_rows = []
    for key, name in (("unit", "Unit warm"), ("char", "Char warm"), ("bsp", "BSP warm")):
        s = steady.get(key) or {}
        if not s:
            continue
        steady_rows.append(
            {
                "metric": name,
                "n": s.get("n"),
                "p50": s.get("p50"),
                "mean": s.get("mean"),
                "min": s.get("min"),
                "max": s.get("max"),
            }
        )

    critical_spec = [
        ("/", "/"),
        ("/api/characters?lang=EN", "/api/characters"),
        ("/api/units?lang=EN", "/api/units"),
        ("/api/banner_timeline?lang=EN&sv=23", "/api/banner_timeline"),
        ("/api/unit/1001000150?lang=EN", "/api/unit/… (detail)"),
        ("/api/character/1001000100?lang=EN", "/api/character/…"),
        ("/api/unit/1001000150/best_synergy_pilots?lang=EN", "/api/…/best_synergy_pilots"),
    ]
    critical_rows = []
    for path, label in critical_spec:
        c = cold.get(path) or {}
        w = warm.get(path) or {}
        critical_rows.append(
            {
                "path": label,
                "cold": _ms(c),
                "warm": _ms(w),
                "gzip": _gzip_kb(w if w.get("gzip") is not None else c),
                "local_warm": _ms(((local or {}).get("warm") or {}).get(path)) if local else None,
            }
        )

    matrix_spec = [
        ("/api/tag_matrix?lang=EN", "tag_matrix EN"),
        ("/api/debuff_matrix?lang=EN", "debuff_matrix EN"),
        ("/api/tag_matrix?lang=JA", "tag_matrix JA"),
        ("/api/debuff_matrix?lang=JA", "debuff_matrix JA"),
    ]
    matrix_rows = []
    for path, label in matrix_spec:
        c = cold.get(path) or {}
        w = warm.get(path) or {}
        vals = [v for v in (_ms(c), _ms(w)) if v is not None]
        if not vals:
            continue
        matrix_rows.append(
            {
                "path": label,
                "p50": _ms(w) if _ms(w) is not None else vals[0],
                "min": min(vals),
                "max": max(vals),
                "gzip": _gzip_kb(w if w.get("gzip") is not None else c),
            }
        )

    rss_rows: list[dict[str, str]] = []
    for i, e in enumerate(history[-6:]):
        note = ""
        if i == 0 and len(history) <= 6:
            note = "earliest kept snap"
        if e is current:
            note = "this Update"
        elif e is prior:
            note = "previous Update"
        try:
            if e.get("rss_mb") is not None and float(e["rss_mb"]) >= SNAPPY_RSS_WORKER_WARN_MB:
                note = (note + " · worker pressure").strip(" ·")
        except (TypeError, ValueError):
            pass
        w = e.get("gunicorn_workers")
        c_est = e.get("rss_container_est_mb")
        rss_label = f"{e.get('rss_mb')} MB" if e.get("rss_mb") is not None else "—"
        if w is not None or c_est is not None:
            rss_label += f" · ×{w or '?'}≈{c_est if c_est is not None else '—'} MB"
        rss_rows.append(
            {
                "when": str(e.get("at") or "—"),
                "rss": rss_label,
                "body": (
                    f"{e.get('body_mb')} MB"
                    + (f" · detail {e.get('detail_mb')}" if e.get("detail_mb") is not None else "")
                    if e.get("body_mb") is not None
                    else "—"
                ),
                "note": note or "—",
            }
        )

    def _fp_cell(h: dict[str, Any] | None) -> dict[str, str]:
        if not h:
            return {}
        band = h.get("band") or "—"
        rpm = h.get("rpm")
        band_s = f"{band}" + (f" (rpm ~{rpm})" if rpm is not None else "")
        pair = "—"
        if h.get("pair_len") is not None:
            pair = f"{h.get('pair_len')} / {h.get('pair_max')}"
        weapon = "—"
        if h.get("weapon_len") is not None:
            weapon = f"{h.get('weapon_len')} / {h.get('weapon_max')}"
        body = "—"
        if h.get("body_mb") is not None:
            bud = h.get("body_budget_mb") if h.get("body_budget_mb") is not None else 8
            body = f"{h.get('body_mb')} / {bud}"
        bsp = "—"
        if h.get("bsp_lru") is not None:
            bsp = f"{h.get('bsp_lru')} / {h.get('bsp_lru_max')}"
        return {
            "band": band_s,
            "pair cache": pair,
            "weapon cache": weapon,
            "body cache MB": body,
            "detail body MB": str(h.get("detail_mb") if h.get("detail_mb") is not None else "—"),
            "BSP group LRU": bsp,
            "api_cache keys": str(h.get("api_cache_keys") if h.get("api_cache_keys") is not None else "—"),
            "bsp_sharded": "yes" if h.get("bsp_sharded") else ("no" if h.get("bsp_sharded") is False else "—"),
        }

    start_fp = _fp_cell(h0)
    end_fp = _fp_cell(lh)
    prior_fp = _fp_cell(prior)
    fields = [
        "band",
        "pair cache",
        "weapon cache",
        "body cache MB",
        "detail body MB",
        "BSP group LRU",
        "api_cache keys",
        "bsp_sharded",
    ]
    adaptive_rows = [
        {
            "field": f,
            "start": start_fp.get(f, "—"),
            "after": end_fp.get(f, "—"),
            "prior": prior_fp.get(f, "—") if prior else "—",
        }
        for f in fields
    ]

    gate_rows = []
    def _gate(check: str, value: str, ok: bool) -> None:
        gate_rows.append({"check": check, "value": value, "pass": ok})

    _gate(
        "http_json_body_cache_mb on /health",
        str(lh.get("body_mb")) if lh.get("body_mb") is not None else "missing",
        lh.get("body_mb") is not None,
    )
    _gate(
        "body_budget_mb present",
        str(lh.get("body_budget_mb")) if lh.get("body_budget_mb") is not None else "missing",
        lh.get("body_budget_mb") is not None,
    )
    _gate(
        "browse_ready / not booting",
        f"ready={lh.get('browse_ready')} boot={lh.get('booting')}",
        bool(lh.get("browse_ready")) and not lh.get("booting"),
    )
    _gate("BSP sharded", "yes" if lh.get("bsp_sharded") else "no", bool(lh.get("bsp_sharded")))
    body_ok = lh.get("body_mb") is not None and float(lh["body_mb"]) <= float(lh.get("body_budget_mb") or 8)
    _gate(
        "Body cache within budget after warm",
        f"{lh.get('body_mb')} / {lh.get('body_budget_mb') or 8}",
        body_ok if lh.get("body_mb") is not None else False,
    )
    unit_p50 = (steady.get("unit") or {}).get("p50")
    _gate(
        "Unit warm p50 under 500 ms (snappy bar)",
        f"{unit_p50} ms" if unit_p50 is not None else "n/a",
        unit_p50 is not None and unit_p50 <= SNAPPY_WARM_WARN_MS,
    )
    _gate(
        "gunicorn_workers on /health",
        str(lh.get("gunicorn_workers") if lh.get("gunicorn_workers") is not None else "missing"),
        lh.get("gunicorn_workers") is not None,
    )
    if lh.get("rss_container_est_mb") is not None:
        _gate(
            "Container RSS est under 4 GB",
            f"{lh.get('rss_container_est_mb')} MB",
            float(lh["rss_container_est_mb"]) < SNAPPY_RSS_CONTAINER_BAD_MB,
        )

    wc = workers2_cost_benefit(
        {
            "gunicorn_workers": lh.get("gunicorn_workers") or 1,
            "rss_mb": lh.get("rss_mb"),
            "rss_container_est_mb": lh.get("rss_container_est_mb"),
            "health_ms": lh.get("ms"),
            "unit_warm_ms": unit_p50,
            "band": lh.get("band"),
            "rpm": lh.get("rpm"),
        },
        load_pulse_history(),
    )

    caveats = [
        "Homepage warm still includes TW→Railway RTT under high rpm.",
        "First BSP hit after recycle can cold-load a shard (~seconds); warm p50 is the steady path.",
        "Worker RSS is per gunicorn process; container est ≈ workers × worker RSS.",
        "Use Live Track (pulse) for continuous monitoring — full Update still hits more paths.",
        "Critical alerts write scripts/load_perf_agent_wakeup.json for an away-agent handoff.",
    ]

    return {
        "pills": pills,
        "stats_primary": stats_primary,
        "stats_secondary": stats_secondary,
        "steady_rows": steady_rows,
        "critical_rows": critical_rows,
        "matrix_rows": matrix_rows,
        "rss_rows": rss_rows,
        "adaptive_rows": adaptive_rows,
        "gate_rows": gate_rows,
        "caveats": caveats,
        "workers_cost": wc,
        "chart_caption": (
            "Source: this Update run · Y-axis = response time (ms). "
            "First BSP after recycle can cold-shard once; warm p50 is the settled path."
        ),
    }


def _rss_tone(rss: Any, *, container: bool = False) -> str:
    if rss is None:
        return "muted"
    try:
        v = float(rss)
    except (TypeError, ValueError):
        return "muted"
    if container:
        if v >= SNAPPY_RSS_CONTAINER_BAD_MB:
            return "bad"
        if v >= SNAPPY_RSS_CONTAINER_WARN_MB:
            return "warn"
        return "ok"
    if v >= SNAPPY_RSS_WORKER_BAD_MB:
        return "bad"
    if v >= SNAPPY_RSS_WORKER_WARN_MB:
        return "warn"
    if v >= 1100:
        return "warn"
    return "ok"


def _warm_ms_tone(ms: Any, *, health: bool = False) -> str:
    if ms is None:
        return "muted"
    try:
        v = int(ms)
    except (TypeError, ValueError):
        return "muted"
    warn = SNAPPY_HEALTH_WARN_MS if health else SNAPPY_WARM_WARN_MS
    bad = SNAPPY_HEALTH_BAD_MS if health else SNAPPY_WARM_BAD_MS
    if v >= bad:
        return "bad"
    if v >= warn:
        return "warn"
    return "ok"


def run_audit(
    *,
    live_base: str = LIVE_BASE,
    local_base: str = LOCAL_BASE,
    include_local: bool = True,
    include_matrix: bool = False,
    include_live: bool = False,
    on_progress=None,
) -> dict[str, Any]:
    def prog(msg: str) -> None:
        if on_progress:
            try:
                on_progress(msg)
            except Exception:
                pass

    if include_live:
        # Live: /health first, then stop if the site is already sick. Never pile
        # matrix / steady traffic onto an overloaded 1-worker process.
        live = probe_target(
            live_base,
            label="live",
            include_matrix=include_matrix,
            on_progress=prog,
            abort_if_unhealthy=True,
            steady_rounds=2,
        )
    else:
        live = {
            "label": "live",
            "base": live_base,
            "skipped": True,
            "wall_ms": 0,
            "health": {},
            "health_after": {},
            "cold": {},
            "warm": {},
            "steady": {},
        }
    local = None
    if include_local:
        # Quick reachability — skip full probe if down
        prog("Local: /health…")
        ping = fetch(local_base, "/health", timeout=3.0)
        if ping.get("ok"):
            local = probe_target(
                local_base,
                label="local",
                include_matrix=include_matrix,
                on_progress=prog,
                abort_if_unhealthy=False,
                steady_rounds=4,
            )
        else:
            local = {
                "label": "local",
                "base": local_base,
                "reachable": False,
                "err": ping.get("err") or "not reachable",
                "health": parse_health(ping),
            }

    local_for_insights = local if local and local.get("steady") else local
    insights = build_insights(live, local_for_insights)
    at = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
    history = append_history(live, at)
    report = {
        "at": at,
        "live": live,
        "local": local,
        "insights": insights,
        "verdict": build_verdict(live, insights),
        "chart_bars": chart_bars(live),
        "compare_rows": _compare_rows(live, local if local and local.get("steady") else None),
        "dashboard": build_dashboard(live, local_for_insights, history),
        "history": history,
    }
    return report


def _compare_rows(live: dict[str, Any], local: dict[str, Any] | None) -> list[dict[str, Any]]:
    keys = [
        ("/", "Homepage"),
        ("/api/characters?lang=EN", "Characters list"),
        ("/api/units?lang=EN", "Units list"),
        ("/api/banner_timeline?lang=EN&sv=23", "Banner timeline"),
        ("/api/unit/1001000150?lang=EN", "Unit detail"),
        ("/api/character/1001000100?lang=EN", "Character detail"),
        ("/api/unit/1001000150/best_synergy_pilots?lang=EN", "BSP Top 10"),
        ("/api/tag_matrix?lang=EN", "Tag matrix EN"),
        ("/api/debuff_matrix?lang=EN", "Debuff matrix EN"),
        ("/api/tag_matrix?lang=JA", "Tag matrix JA"),
        ("/api/debuff_matrix?lang=JA", "Debuff matrix JA"),
    ]
    rows = []
    lw = live.get("warm") or {}
    locw = (local or {}).get("warm") or {}
    for path, name in keys:
        lv = _ms(lw.get(path))
        lc = _ms(locw.get(path)) if local and local.get("warm") else None
        rows.append({"name": name, "path": path, "live_ms": lv, "local_ms": lc})
    # Steady
    for key, name in (("unit", "Unit steady p50"), ("char", "Char steady p50"), ("bsp", "BSP steady p50")):
        lv = ((live.get("steady") or {}).get(key) or {}).get("p50")
        lc = ((local or {}).get("steady") or {}).get(key) or {}
        lc = lc.get("p50") if isinstance(lc, dict) else None
        rows.append({"name": name, "path": key, "live_ms": lv, "local_ms": lc})
    return rows


def _kill_local_port_listeners(port: int = 5000) -> list[int]:
    """Stop whatever is listening on ``port`` (Windows NetTCPConnection / POSIX fuser)."""
    killed: list[int] = []
    if sys.platform.startswith("win"):
        ps = (
            f"$pids = (Get-NetTCPConnection -LocalPort {int(port)} -State Listen "
            f"-ErrorAction SilentlyContinue).OwningProcess | Select-Object -Unique; "
            f"foreach ($p in $pids) {{ if ($p -and $p -ne 0) {{ "
            f"Stop-Process -Id $p -Force -ErrorAction SilentlyContinue; Write-Output $p }} }}"
        )
        try:
            r = subprocess.run(
                ["powershell", "-NoProfile", "-Command", ps],
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            for line in (r.stdout or "").splitlines():
                line = line.strip()
                if line.isdigit():
                    killed.append(int(line))
        except Exception:
            pass
        return killed
    try:
        r = subprocess.run(
            ["fuser", "-k", f"{int(port)}/tcp"],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        if r.returncode == 0:
            killed.append(0)
    except Exception:
        pass
    return killed


def wait_local_flask_ready(
    base: str = LOCAL_BASE,
    *,
    timeout_s: float = 120.0,
) -> dict[str, Any]:
    """Poll /health until ok and not booting."""
    base = base.rstrip("/")
    t0 = time.perf_counter()
    last: dict[str, Any] = {"ok": False, "err": "not started"}
    while (time.perf_counter() - t0) < timeout_s:
        row = fetch(base, "/health", timeout=4.0)
        h = parse_health(row)
        last = h
        if h.get("reachable") and h.get("ok") and not h.get("booting"):
            last["ready"] = True
            last["wait_ms"] = int((time.perf_counter() - t0) * 1000)
            return last
        time.sleep(1.0)
    last["ready"] = False
    last["wait_ms"] = int((time.perf_counter() - t0) * 1000)
    last["err"] = last.get("err") or "timeout waiting for Database ready"
    return last


def verify_local_weapon_range_ex_canary(base: str = LOCAL_BASE) -> dict[str, Any]:
    """Range 5 + SEED must include Build Strike Full Package EX without stat_mode=ssp."""
    base = base.rstrip("/")
    uid = LOCAL_RANGE_EX_CANARY_UID
    path = (
        f"/api/units?lang=EN&page=1&per_page=100&weapon_range_non_map=5"
        f"&series_id={LOCAL_RANGE_EX_CANARY_SERIES}"
    )
    # keep_body=True: default fetch() drops non-/health bodies to save RAM, which
    # made this canary always report total=None / present=False after a good restart.
    row = fetch(base, path, timeout=60.0, keep_body=True)
    out: dict[str, Any] = {
        "path": path,
        "ms": row.get("ms"),
        "ok": bool(row.get("ok")),
        "uid": uid,
        "present": False,
        "total": None,
    }
    if not row.get("ok") or not row.get("body"):
        out["err"] = row.get("err") or f"status {row.get('status')} empty_body"
        return out
    try:
        data = json.loads(row["body"])
    except Exception as e:
        out["err"] = f"json: {e}"
        return out
    ids = [str(r.get("id")) for r in (data.get("rows") or [])]
    out["total"] = data.get("total")
    out["present"] = uid in ids
    out["cache_key_hint"] = "ul66"  # units list cache after EX-in-all-weapon fix
    if not out["present"]:
        out["err"] = f"uid {uid} not in page (total={out['total']}, page_n={len(ids)})"
    return out


def restart_local_flask(
    *,
    port: int = 5000,
    base: str = LOCAL_BASE,
    app_root: Path | None = None,
) -> dict[str, Any]:
    """Kill :5000, start ``python wsgi.py`` from the app root, wait until ready, run EX canary."""
    root = Path(app_root or APP_ROOT)
    wsgi = root / "wsgi.py"
    out: dict[str, Any] = {
        "app_root": str(root),
        "wsgi": str(wsgi),
        "port": port,
        "base": base.rstrip("/"),
    }
    if not wsgi.is_file():
        out["ok"] = False
        out["err"] = f"missing {wsgi}"
        return out

    out["killed_pids"] = _kill_local_port_listeners(port)
    time.sleep(2.0)

    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    try:
        proc = subprocess.Popen(
            [sys.executable, str(wsgi)],
            cwd=str(root),
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
            if sys.platform.startswith("win")
            else 0,
        )
        out["pid"] = proc.pid
    except Exception as e:
        out["ok"] = False
        out["err"] = f"start failed: {e}"
        return out

    health = wait_local_flask_ready(base, timeout_s=150.0)
    out["health"] = health
    if not health.get("ready"):
        out["ok"] = False
        out["err"] = health.get("err") or "Flask did not become ready"
        return out

    canary = verify_local_weapon_range_ex_canary(base)
    out["canary"] = canary
    out["ok"] = bool(canary.get("present"))
    if not out["ok"]:
        out["err"] = (
            f"Flask ready but Range-5 EX canary missing uid {LOCAL_RANGE_EX_CANARY_UID} "
            f"(total={canary.get('total')}). Hard-refresh the browser after restart."
        )
    else:
        out["err"] = None
        out["message"] = (
            f"Local Flask ready (pid {out.get('pid')}, rss={health.get('rss_mb')} MB). "
            f"Canary ok: {LOCAL_RANGE_EX_CANARY_UID} in Seed+Range5 without SSP "
            f"(total {canary.get('total')}). Hard-refresh http://127.0.0.1:5000"
        )
    return out


def save_report(report: dict[str, Any], path: Path | None = None) -> Path:
    path = path or DEFAULT_STORE
    # Drop raw bodies if any slipped in
    path.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    return path


def load_report(path: Path | None = None) -> dict[str, Any] | None:
    path = path or DEFAULT_STORE
    if not path.is_file():
        return None
    try:
        report = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None
    if not isinstance(report, dict):
        return None
    # Rebuild canvas sections for older JSON that lacked dashboard
    if not report.get("dashboard") and report.get("live"):
        hist = report.get("history") or load_history()
        report["dashboard"] = build_dashboard(
            report["live"],
            report.get("local") if (report.get("local") or {}).get("steady") else report.get("local"),
            hist,
        )
        report["chart_bars"] = report.get("chart_bars") or chart_bars(report["live"])
        if not report.get("verdict"):
            tips = report.get("insights") or build_insights(report["live"], report.get("local"))
            report["verdict"] = build_verdict(report["live"], tips)
    return report
