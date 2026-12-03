# -*- coding: utf-8 -*-
"""POST /api/ml_calc_import_ocr — Choose Opponent screenshot via RapidOCR.

Uses, in order: GGEN_PADDLE_PYTHON, .venv-paddle, or the app interpreter
if rapidocr (or rapidocr_onnxruntime) is installed (Railway: requirements.txt).
501 only when none of those can run the worker; the client then falls back
to Tesseract. Images are not stored; the temp file is deleted after the read.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile

from flask import jsonify, request

_MAX_BYTES = 12 * 1024 * 1024
_TIMEOUT = 120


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
    # App venv (Railway installs rapidocr from requirements.txt)
    for _mod in ("rapidocr", "rapidocr_onnxruntime"):
        try:
            __import__(_mod)
            return sys.executable
        except Exception:
            continue
    return None


def register_ml_estscore_import_ocr(app):
    app_dir = os.path.dirname(os.path.abspath(__file__))

    @app.route("/api/ml_calc_import_ocr", methods=["POST"])
    def api_ml_calc_import_ocr():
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
