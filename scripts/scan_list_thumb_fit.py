#!/usr/bin/env python3
"""Per-thum fit metadata for list portraits (kiss plate, keep ink top).

Writes/embeds a map used by renderListThumb:
  { "thum_….webp": { "t": top%, "r": right%, "b": bottom%, "l": left%, "x": posX% } }

object-view-box: inset(t% r% b% l%) crops empty pad from the source, then
object-fit:cover + object-position:x% top fills the plate without chopping the head.

  python scripts/scan_list_thumb_fit.py
  python scripts/scan_list_thumb_fit.py --embed
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import numpy as np
from PIL import Image

APP = Path(__file__).resolve().parents[1]
CDN_THUM = APP.parent / "ggen_db_images" / "images" / "Trait" / "thum"
APP_THUM = APP / "static" / "images" / "Trait" / "thum"
OUT_JSON = APP / "data" / "published" / "list_thumb_fit_v1.json"
APP_JS = APP / "static" / "js" / "app.js"
MARKER_START = "/* <LIST_THUMB_FIT> */"
MARKER_END = "/* </LIST_THUMB_FIT> */"


def ink_mask(arr: np.ndarray) -> np.ndarray:
    a = arr[:, :, 3].astype(np.float32)
    rgb = arr[:, :, :3].astype(np.float32)
    lum = rgb.mean(axis=2)
    return (a > 40) & (lum > 55)


def measure(path: Path) -> dict | None:
    im = Image.open(path).convert("RGBA")
    arr = np.asarray(im)
    h, w = arr.shape[:2]
    m = ink_mask(arr)
    if not m.any():
        return None
    ys, xs = np.where(m)
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    # small pad so soft edges aren't hard-clipped
    pad = max(1, int(round(0.01 * max(w, h))))
    y0 = max(0, y0 - pad)
    x0 = max(0, x0 - pad)
    y1 = min(h, y1 + pad)
    x1 = min(w, x1 + pad)
    # mass x within ink for optical center
    ink = m[y0:y1, x0:x1]
    a = arr[y0:y1, x0:x1, 3].astype(np.float64) * ink
    mass = float(a.sum()) or 1.0
    cx = float((np.indices(a.shape)[1] * a).sum() / mass)
    x_pct = round(100.0 * (x0 + cx) / w, 1)
    # object-view-box inset — NEVER crop the source top (owner: no top chop on chars).
    # Only trim empty pad on left/right/bottom.
    t = 0.0
    b = round(100.0 * (h - y1) / h, 2)
    l = round(100.0 * x0 / w, 2)
    r = round(100.0 * (w - x1) / w, 2)
    # skip near-full-canvas entries (defaults are fine)
    if b < 0.5 and l < 0.5 and r < 0.5 and 48.0 <= x_pct <= 52.0:
        return None
    return {"t": t, "r": r, "b": b, "l": l, "x": x_pct}


def embed_js(data: dict) -> None:
    text = APP_JS.read_text(encoding="utf-8")
    payload = json.dumps(data, separators=(",", ":"), ensure_ascii=False)
    block = (
        f"{MARKER_START}\n"
        f"const LIST_THUMB_FIT={payload};\n"
        f"{MARKER_END}"
    )
    if MARKER_START in text and MARKER_END in text:
        text = re.sub(
            re.escape(MARKER_START) + r".*?" + re.escape(MARKER_END),
            block,
            text,
            count=1,
            flags=re.S,
        )
    else:
        # insert before renderListThumb
        needle = "function renderListThumb("
        if needle not in text:
            raise SystemExit("renderListThumb not found for embed")
        text = text.replace(needle, block + "\n" + needle, 1)
    APP_JS.write_text(text, encoding="utf-8")
    print("embedded", len(data), "into app.js")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--embed", action="store_true")
    ap.add_argument("--dir", type=Path, default=None)
    args = ap.parse_args()
    roots = [args.dir] if args.dir else [CDN_THUM, APP_THUM]
    data: dict[str, dict] = {}
    for root in roots:
        if not root or not root.is_dir():
            continue
        for p in sorted(root.glob("thum_*.webp")):
            if p.name in data:
                continue
            try:
                meta = measure(p)
            except Exception:
                continue
            if meta:
                data[p.name] = meta
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("wrote", OUT_JSON, "entries", len(data))
    if args.embed:
        embed_js(data)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
