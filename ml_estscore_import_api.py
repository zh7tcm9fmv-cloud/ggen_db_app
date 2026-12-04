# -*- coding: utf-8 -*-
"""POST /api/ml_calc_import_ocr — Choose Opponent screenshot via RapidOCR.

Uses, in order: GGEN_PADDLE_PYTHON, .venv-paddle, or the app interpreter
if rapidocr (or rapidocr_onnxruntime) is installed (Railway: requirements.txt).
501 only when none of those can run the worker; the client then falls back
to Tesseract. Images are not stored; the temp file is deleted after the read.

Hard rules (Dec 2026 live overload):
- Never ``__import__`` RapidOCR / onnxruntime into the gunicorn web worker
  (availability = find_spec / dedicated venv only). Importing once permanently
  balloons RSS and starves browse/detail under 1×gthread.
- Under RSS pressure / traffic overload, return 501 so the client uses
  Tesseract and we do not spawn a second ONNX process on the same box.
- Kill switch: GGEN_ML_ESTSCORE_RAPIDOCR=0|false|off → always 501.
"""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import tempfile

from flask import jsonify, request

_MAX_BYTES = 12 * 1024 * 1024
_TIMEOUT = 120


def _rapidocr_enabled() -> bool:
    """Server RapidOCR is opt-in. Default OFF on Railway — ONNX subprocess fights
    the single gthread worker (RSS spikes / queueing). Local/.venv-paddle still
    works when GGEN_ML_ESTSCORE_RAPIDOCR=1. Client falls back to Tesseract on 501.
    """
    explicit = (os.environ.get("GGEN_ML_ESTSCORE_RAPIDOCR") or "").strip()
    if explicit:
        return explicit.lower() not in ("0", "false", "no", "off")
    # Railway / production: off unless explicitly enabled.
    if (os.environ.get("RAILWAY_ENVIRONMENT") or "").strip():
        return False
    return False


def _rapidocr_mod_present() -> bool:
    """True if RapidOCR is installable in *this* interpreter — without loading it."""
    for name in ("rapidocr", "rapidocr_onnxruntime"):
        try:
            if importlib.util.find_spec(name) is not None:
                return True
        except (ImportError, ModuleNotFoundError, ValueError):
            continue
    return False


def _paddle_python(app_dir: str) -> str | None:
    py = (os.environ.get("GGEN_PADDLE_PYTHON") or "").strip()
    if py and os.path.isfile(py):
        return py
    cand = os.path.join(app_dir, ".venv-paddle", "Scripts", "python.exe")
    if os.path.isfile(cand):
        return cand
    cand2 = os.path.join(app_dir, ".venv-paddle", "bin", "python")
    if os.path.isfile(cand2):
        return cand2
    # App venv (Railway installs rapidocr from requirements.txt).
    # find_spec only — never import into the web worker.
    if _rapidocr_mod_present():
        return sys.executable
    return None


def _site_under_memory_pressure() -> bool:
    """Shed OCR when live /health would report overload / hard RSS pressure."""
    try:
        import meta_synergy_rank as msy

        rss = msy.read_process_rss_mb()
        rpm = msy._adaptive_requests_per_min()
        band = msy.adaptive_band_for(rss, rpm)
        _mid, press = msy.effective_adaptive_rss_thresholds()
        if band == "pressure" and rss is not None and float(rss) >= float(press):
            return True
        if rss is not None and float(rss) >= float(press) + 50.0:
            return True
    except Exception:
        pass
    return False


def register_ml_estscore_import_ocr(app):
    app_dir = os.path.dirname(os.path.abspath(__file__))

    @app.route("/api/ml_calc_import_ocr", methods=["POST"])
    def api_ml_calc_import_ocr():
        if not _rapidocr_enabled():
            return jsonify({"ok": False, "error": "rapidocr_disabled"}), 501
        if _site_under_memory_pressure():
            # Keep browse/detail snappy; client falls back to Tesseract.
            return jsonify({"ok": False, "error": "rapidocr_shed_pressure"}), 501

        py = _paddle_python(app_dir)
        worker = os.path.join(app_dir, "scripts", "ml_estscore_rapidocr.py")
        if not py or not os.path.isfile(worker):
            return jsonify({"ok": False, "error": "rapidocr_unavailable"}), 501

        upload = request.files.get("image") or request.files.get("file")
        if upload is None or not upload.filename:
            return jsonify({"ok": False, "error": "no_image"}), 400

        upload.stream.seek(0, os.SEEK_END)
        size = upload.stream.tell()
        upload.stream.seek(0)
        if size > _MAX_BYTES:
            return jsonify({"ok": False, "error": "too_large"}), 413

        suffix = os.path.splitext(upload.filename or "")[1] or ".png"
        if suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif"}:
            suffix = ".png"
        tmp_path = None
        try:
            fd, tmp_path = tempfile.mkstemp(prefix="ml_estscore_", suffix=suffix)
            os.close(fd)
            upload.save(tmp_path)
            proc = subprocess.run(
                [py, worker, tmp_path],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=_TIMEOUT,
                cwd=app_dir,
            )
        except subprocess.TimeoutExpired:
            return jsonify({"ok": False, "error": "ocr_timeout"}), 504
        except Exception as e:
            return jsonify({"ok": False, "error": str(e)[:200]}), 500
        finally:
            if tmp_path:
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass

        if proc.returncode != 0:
            err = (proc.stderr or proc.stdout or "rapidocr_fail")[:400]
            return jsonify({"ok": False, "error": err}), 500
        try:
            data = json.loads(proc.stdout or "{}")
        except json.JSONDecodeError:
            return jsonify({"ok": False, "error": "bad_worker_json"}), 500
        if not data.get("ok"):
            return jsonify(data), 422
        return jsonify(data)
