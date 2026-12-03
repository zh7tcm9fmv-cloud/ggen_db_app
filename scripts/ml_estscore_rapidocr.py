# -*- coding: utf-8 -*-
"""Choose Opponent screenshot -> 5 Combat Power + 5 Battle Score (RapidOCR).

CLI:  python scripts/ml_estscore_rapidocr.py <image>   # JSON on stdout
Used by /api/ml_calc_import_ocr. Prefers the rapidocr 3.x package (Python 3.13),
with a fallback to rapidocr_onnxruntime when that is what the env has.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

IS_CP = lambda n: 120000 <= n <= 450000
IS_PT = lambda n: 20000 <= n <= 90000


def _center(box):
    xs = [p[0] for p in box]
    ys = [p[1] for p in box]
    return (sum(xs) / len(xs), sum(ys) / len(ys))


def _extract_nums(text: str) -> list[int]:
    s = str(text or "")
    s = s.replace("，", ",").replace(".", ",")
    s = re.sub(r"[Pp][Tt]", " ", s)
    s = re.sub(r"[^\d,]", " ", s)
    # Split glued 12,34567,890 patterns repeatedly
    prev = None
    while prev != s:
        prev = s
        s = re.sub(r"(\d{1,3},\d{3})(\d{1,3},\d{3})", r"\1 \2", s)
        s = re.sub(r"(\d{1,3},\d{3})(\d{4,7})", r"\1 \2", s)
        s = re.sub(r"(\d{4,7})(\d{1,3},\d{3})", r"\1 \2", s)
    out = []
    for m in re.finditer(r"\d{1,3}(?:,\d{3})+|\d{4,7}", s):
        n = int(m.group(0).replace(",", ""))
        if n:
            out.append(n)
    return out


def _tokens_from_result(result, x0=0, y0=0, scale_x=1.0, scale_y=1.0):
    rows = []
    for item in result or []:
        if not item or len(item) < 2:
            continue
        box, text = item[0], str(item[1] or "")
        conf = float(item[2]) if len(item) > 2 else 0.0
        if not text:
            continue
        cx, cy = _center(box)
        cx = cx * scale_x + x0
        cy = cy * scale_y + y0
        nums = _extract_nums(text)
        if not nums:
            continue
        rows.append({"text": text, "nums": nums, "cx": cx, "cy": cy, "conf": conf})
    return rows


def _uniq(seq):
    out = []
    for n in seq:
        if not out or out[-1] != n:
            out.append(n)
    return out


def _expand_pool(cands, pred, img_w, img_h, x_max_frac, y_min_frac):
    """One token -> one or more row items. Multi-number (glued) tokens are
    spread across their box width so 40,078 and 38,795 are not both at the
    blob center — which would drop the second number as an x-collision."""
    pool = []
    for t in cands:
        if t["cx"] >= img_w * x_max_frac:
            continue
        if t["cy"] < img_h * y_min_frac:
            continue
        good = [n for n in t["nums"] if pred(n)]
        if not good:
            continue
        if len(good) == 1:
            pool.append({**t, "n": good[0], "single": True})
            continue
        # Approximate each glued value's x by splitting the box around cx
        span = img_w * 0.04 * (len(good) - 1)
        for i, n in enumerate(good):
            frac = i / (len(good) - 1) if len(good) > 1 else 0.0
            pool.append({
                **t,
                "n": n,
                "cx": t["cx"] - span / 2 + span * frac,
                "single": False,
            })
    return pool


def _pick_row(cands, pred, img_w, img_h, x_max_frac=0.75, y_min_frac=0.50):
    """Pick a left-to-right row of 5 values (same y-band) matching pred."""
    pool = _expand_pool(cands, pred, img_w, img_h, x_max_frac, y_min_frac)
    if not pool:
        return []
    best = []
    best_score = (-1, -1, 0)
    band = img_h * 0.06
    for seed in pool:
        group = [p for p in pool if abs(p["cy"] - seed["cy"]) <= band]
        # Singles first, unique by value (highest confidence). Glued copies of
        # an already-read number are ignored so they cannot steal the next slot.
        by_n = {}
        for p in group:
            if not p.get("single"):
                continue
            old = by_n.get(p["n"])
            if old is None or p["conf"] > old["conf"]:
                by_n[p["n"]] = p
        picked = list(by_n.values())
        have = set(by_n)
        glued = [p for p in group if (not p.get("single")) and p["n"] not in have]
        glued.sort(key=lambda p: -p["conf"])
        for p in glued:
            if p["n"] in have:
                continue
            picked.append(p)
            have.add(p["n"])
        picked.sort(key=lambda p: p["cx"])
        uniq = len({p["n"] for p in picked})
        singles = sum(1 for p in picked if p.get("single"))
        score = (uniq, singles, sum(p["cy"] for p in picked) / 1000.0)
        if score > best_score:
            best_score = score
            best = picked
    best.sort(key=lambda p: p["cx"])
    return [p["n"] for p in best[:5]]


def _make_engine():
    try:
        from rapidocr import RapidOCR
    except ImportError:
        from rapidocr_onnxruntime import RapidOCR
    return RapidOCR()


def _ocr_image(engine, im):
    import numpy as np
    out = engine(np.array(im))
    # rapidocr 3.x returns RapidOCROutput; 1.x returns (result, elapse)
    if hasattr(out, "boxes") and hasattr(out, "txts"):
        rows = []
        boxes, txts, scores = out.boxes, out.txts, out.scores
        if boxes is None or txts is None:
            return []
        for i, text in enumerate(txts):
            conf = float(scores[i]) if scores is not None else 0.0
            rows.append([boxes[i], str(text or ""), conf])
        return rows
    if isinstance(out, tuple):
        return out[0]
    return out


def recognize_path(path: str | Path) -> dict:
    from PIL import Image

    path = Path(path)
    im = Image.open(path).convert("RGB")
    w, h = im.size
    engine = _make_engine()
    tokens = _tokens_from_result(_ocr_image(engine, im))

    # Second pass: left board lower half — unglues 1024px Battle Score rows
    x1 = max(1, int(w * 0.78))
    y0 = max(0, int(h * 0.50))
    y1 = min(h, int(h * 0.95))
    crop = im.crop((0, y0, x1, y1))
    crop_tokens = _tokens_from_result(
        _ocr_image(engine, crop), x0=0, y0=y0, scale_x=1.0, scale_y=1.0
    )
    tokens.extend(crop_tokens)

    cps = _pick_row(tokens, IS_CP, w, h)
    pts = _pick_row(tokens, IS_PT, w, h)
    while len(cps) < 5:
        cps.append(0)
    while len(pts) < 5:
        pts.append(0)
    slots = [{"cp": int(cps[i] or 0), "pt": int(pts[i] or 0)} for i in range(5)]
    return {
        "ok": sum(1 for s in slots if s["cp"] >= 120000) >= 1,
        "engine": "rapidocr",
        "width": w,
        "height": h,
        "slots": slots,
    }


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: ml_estscore_rapidocr.py <image>", file=sys.stderr)
        return 2
    if not Path(sys.argv[1]).is_file():
        print(json.dumps({"ok": False, "error": "missing"}))
        return 2
    try:
        out = recognize_path(sys.argv[1])
    except Exception as e:
        print(json.dumps({"ok": False, "error": str(e)[:400]}))
        return 1
    print(json.dumps(out, ensure_ascii=False))
    return 0 if out.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
