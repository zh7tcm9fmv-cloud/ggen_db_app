"""
Fast-bind WSGI entry for Railway / gunicorn.

`import app` loads the full master DB and can take tens of seconds. During that
window gunicorn cannot accept connections if the entrypoint is `app:app`, so
browsers sit on a blank screen after deploys or container restarts.

This module binds immediately, serves a tiny boot shell + /health, then swaps
to the real Flask app once `import app` finishes in a background thread.
"""
from __future__ import annotations

import os
import sys
import threading
import time
import traceback

from flask import Flask, jsonify, make_response

_BOOT_STARTED = time.time()
_STATE = {
    'phase': 'starting',  # starting | loading | ready | error
    'error': None,
    'error_detail': None,
    'ready_at': None,
}

_BOOT_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>GGen DB — Starting</title>
<style>
  :root { color-scheme: dark; }
  html, body { margin: 0; min-height: 100%; background: #0e1218; color: #e8eef7;
    font-family: "Segoe UI", "Helvetica Neue", Arial, sans-serif; }
  body { display: flex; align-items: center; justify-content: center; padding: 2rem; }
  main { max-width: 28rem; text-align: center; }
  h1 { font-size: 1.35rem; font-weight: 650; letter-spacing: 0.02em; margin: 0 0 0.5rem; }
  p { margin: 0.35rem 0; line-height: 1.45; color: #a8b3c4; font-size: 0.95rem; }
  .spin { width: 2.25rem; height: 2.25rem; margin: 0 auto 1.25rem; border-radius: 50%;
    border: 3px solid #2a3545; border-top-color: #7eb6ff; animation: r 0.85s linear infinite; }
  @keyframes r { to { transform: rotate(360deg); } }
  .err { color: #ffb4b4; white-space: pre-wrap; text-align: left; font-size: 0.85rem;
    background: #1a1214; border: 1px solid #5a3030; border-radius: 8px; padding: 0.75rem; margin-top: 1rem; }
</style>
</head>
<body>
<main>
  <div class="spin" aria-hidden="true"></div>
  <h1>GGen DB is starting</h1>
  <p id="msg">Loading game data after a server restart. This usually takes under a minute — the page will open automatically.</p>
  <p id="age"></p>
  <div id="err" class="err" hidden></div>
</main>
<script>
(function () {
  var msg = document.getElementById('msg');
  var age = document.getElementById('age');
  var err = document.getElementById('err');
  var t0 = Date.now();
  function tickAge() {
    var s = Math.round((Date.now() - t0) / 1000);
    age.textContent = 'Waiting… ' + s + 's';
  }
  tickAge();
  setInterval(tickAge, 1000);
  function poll() {
    fetch('/health', { cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (d) {
      if (d && d.phase === 'error') {
        msg.textContent = 'Startup failed. Please try again in a moment.';
        err.hidden = false;
        err.textContent = d.error || 'Unknown error';
        return;
      }
      // Open once default first-page lists are usable (versioned snapshot or
      // full browse_ready). Avoids waiting for the full row-cache build when
      // cached default pages are already warm.
      var appUp = d && d.booting === false && d.ok !== false;
      var browseOk = !d || d.browse_ready === undefined || d.browse_ready === true;
      var defaultsOk = d && d.default_lists_ready === true;
      if (appUp && (browseOk || defaultsOk)) {
        msg.textContent = 'Ready — opening…';
        location.reload();
        return;
      }
      if (appUp && !browseOk && !defaultsOk) {
        msg.textContent = 'Almost ready — warming browse lists…';
      }
      setTimeout(poll, 1500);
    }).catch(function () { setTimeout(poll, 2000); });
  }
  setTimeout(poll, 800);
})();
</script>
</body>
</html>
"""


_PUBLIC_ORIGIN = (os.environ.get('PUBLIC_SITE_URL') or 'https://ggendb.up.railway.app').strip().rstrip('/')


def _make_boot_app() -> Flask:
    boot = Flask('ggen_boot')

    @boot.route('/health')
    def health():
        payload = {
            'ok': True,
            'booting': True,
            'phase': _STATE['phase'],
            'uptime_s': round(time.time() - _BOOT_STARTED, 1),
        }
        if _STATE['error']:
            payload['ok'] = False
            payload['error'] = _STATE['error']
        return jsonify(payload), 200

    @boot.route('/api/client_version')
    def client_version_boot():
        # Ultra-cheap during DB import. v=null → open tabs keep polling without hardReload.
        r = make_response(jsonify({'v': None, 'git': '', 'booting': True}))
        r.headers['Cache-Control'] = 'private, max-age=5'
        return r

    @boot.route('/robots.txt')
    def robots():
        body = (
            'User-agent: *\n'
            'Allow: /\n'
            'Disallow: /api/\n'
            'Disallow: /admin/\n'
            'Disallow: /static/font/\n'
            'Disallow: /font/\n'
            'Disallow: /sp-list-preview\n'
            'Disallow: /sp-list-demo\n'
            'Disallow: /theme-demo\n'
            'Disallow: /sakuga-demo\n'
            'Disallow: /motion-demo\n'
            f'Sitemap: {_PUBLIC_ORIGIN}/sitemap.xml\n'
        )
        resp = make_response(body)
        resp.headers['Content-Type'] = 'text/plain; charset=utf-8'
        resp.headers['Cache-Control'] = 'public, max-age=300'
        return resp

    @boot.route('/sitemap.xml')
    def sitemap():
        paths = (
            '/', '/ip', '/game-news', '/about', '/contact', '/privacy-policy', '/roadmap',
            '/c', '/u', '/s', '/st', '/cal', '/tb', '/tl', '/ml', '/rk', '/op', '/new', '/esim',
        )
        urls = ''.join(
            f'<url><loc>{_PUBLIC_ORIGIN}{p}</loc><changefreq>daily</changefreq></url>'
            for p in paths
        )
        body = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            f'{urls}</urlset>'
        )
        resp = make_response(body)
        resp.headers['Content-Type'] = 'application/xml; charset=utf-8'
        resp.headers['Cache-Control'] = 'public, max-age=300'
        return resp

    @boot.route('/', defaults={'path': ''})
    @boot.route('/<path:path>')
    def shell(path: str):
        # Prefer real static files if present (favicon etc.) without waiting for DB.
        if path.startswith('static/'):
            try:
                from flask import send_from_directory
                root = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static')
                rel = path[len('static/') :].replace('\\', '/')
                if rel and not any(seg == '..' for seg in rel.split('/')):
                    return send_from_directory(root, rel)
            except Exception:
                pass
        if path.startswith('api/'):
            return jsonify({
                'error': 'warming_up',
                'retry_after': 2,
                'phase': _STATE['phase'],
            }), 503
        # 503 (not 200+noindex): Google retries later instead of excluding "/" forever.
        resp = make_response(_BOOT_HTML, 503)
        resp.headers['Content-Type'] = 'text/html; charset=utf-8'
        resp.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate'
        resp.headers['Retry-After'] = '30'
        return resp

    return boot


class BootDispatcher:
    """WSGI app that switches from boot shell → real Flask app when DB import finishes."""

    def __init__(self):
        self.boot_app = _make_boot_app()
        self.real_app = None
        self._load_started = False

    def __call__(self, environ, start_response):
        app = self.real_app
        if app is not None:
            return app(environ, start_response)
        return self.boot_app(environ, start_response)

    def start_background_load(self):
        if self._load_started:
            return
        self._load_started = True

        def _run():
            _STATE['phase'] = 'loading'
            print('wsgi: background import of app starting…', flush=True)
            t0 = time.perf_counter()
            try:
                import app as real_mod  # noqa: WPS433 — intentional late import
                self.real_app = real_mod.app
                _STATE['phase'] = 'ready'
                _STATE['ready_at'] = time.time()
                print(f'wsgi: app ready in {time.perf_counter() - t0:.1f}s', flush=True)
            except Exception as e:
                _STATE['phase'] = 'error'
                _STATE['error'] = str(e)
                _STATE['error_detail'] = traceback.format_exc()
                print('wsgi: app import FAILED', file=sys.stderr, flush=True)
                traceback.print_exc()

        threading.Thread(target=_run, name='ggen-db-load', daemon=True).start()


application = BootDispatcher()
application.start_background_load()
# Max CP solver lives in a panel-only sidecar so browse keeps its own GIL.
# Spawn is non-blocking; /api/panel/maxcp falls back in-process until ready.
try:
    from maxcp_sidecar_ctl import ensure_started as _maxcp_sidecar_start
    _maxcp_sidecar_start()
except Exception as _maxcp_sidecar_boot_err:
    print(f'wsgi: maxcp sidecar start skipped: {_maxcp_sidecar_boot_err}', flush=True)


# Local only: `python wsgi.py` loads MasterData once, at startup, and the
# reloader is off. When a newer MasterData_* folder lands in GGen_Database while
# localhost keeps running, /new and the lists keep serving the previous pack
# until someone restarts the server by hand. Watch the folders the app actually
# loaded and restart this local server once a newer, fully copied pack appears.
# gunicorn imports this module (production), so this never runs on live.
def _folder_settled(path, marker=None, quiet_s=60.0):
    """True when the folder is non-empty and nothing in it changed recently."""
    try:
        names = os.listdir(path)
        if marker is not None and marker not in names:
            return False
        if not names:
            return False
        newest = os.path.getmtime(path)
        for name in names:
            try:
                newest = max(newest, os.path.getmtime(os.path.join(path, name)))
            except OSError:
                return False
        return (time.time() - newest) >= quiet_s
    except OSError:
        return False


def _local_master_changed(app_mod):
    """Describe a newer settled EN MasterData/Lang folder than the one the app loaded.

    Only EN is compared: other languages can be remapped to bundled folders
    (HK uses data/HK/master), which would look different on every check.
    """
    root = r'C:\Users\Mikew0911\Desktop\GGen_Database'
    paths = getattr(app_mod, 'LANG_PATHS', None) or {}
    pick = getattr(app_mod, 'get_latest_folder', None)
    if not callable(pick) or not os.path.isdir(root):
        return None
    en = paths.get('EN') or {}
    for key, prefix, marker in (('base', 'MasterData_', 'm_unit.json'), ('lang', 'Lang_MasterData_', None)):
        loaded = en.get(key)
        newest = pick(root, prefix)
        if not loaded or not newest:
            continue
        if os.path.normcase(os.path.abspath(newest)) == os.path.normcase(os.path.abspath(loaded)):
            continue
        if not _folder_settled(newest, marker):
            continue
        return f'EN {key}: loaded {os.path.basename(loaded)}, newest {os.path.basename(newest)}'
    return None


def _relaunch_local_server(port):
    """Start a detached helper that waits for this port to close, then runs wsgi.py again."""
    import subprocess
    helper = (
        'import os, socket, subprocess, sys, time\n'
        'port = int(sys.argv[1]); cwd = sys.argv[2]\n'
        'deadline = time.time() + 120\n'
        'while time.time() < deadline:\n'
        '    s = socket.socket(); s.settimeout(0.5)\n'
        '    try:\n'
        '        s.connect(("127.0.0.1", port)); s.close(); time.sleep(0.5)\n'
        '    except OSError:\n'
        '        break\n'
        'flags = 0\n'
        'if os.name == "nt":\n'
        '    flags = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS\n'
        'import tempfile\n'
        'log = open(os.path.join(tempfile.gettempdir(), "ggen_local_wsgi_restart.log"), "a", encoding="utf-8")\n'
        'subprocess.Popen([sys.executable, "wsgi.py"], cwd=cwd, env=os.environ.copy(), '
        'stdout=log, stderr=log, creationflags=flags, close_fds=True)\n'
    )
    env = os.environ.copy()
    env['PORT'] = str(port)
    flags = 0
    if os.name == 'nt':
        flags = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS
    subprocess.Popen(
        [sys.executable, '-c', helper, str(port), os.getcwd()],
        cwd=os.getcwd(), env=env, creationflags=flags, close_fds=True,
    )


def _start_local_master_watch(port, interval_s=20.0):
    if (os.environ.get('GGEN_LOCAL_MASTER_WATCH') or '1').strip() == '0':
        return
    if not os.path.isdir(r'C:\Users\Mikew0911\Desktop\GGen_Database'):
        return

    def _run():
        while True:
            time.sleep(interval_s)
            try:
                if _STATE.get('phase') != 'ready':
                    continue
                app_mod = sys.modules.get('app')
                if app_mod is None or not getattr(app_mod, 'IS_LOCAL', False):
                    continue
                why = _local_master_changed(app_mod)
                if not why:
                    continue
                print(f'wsgi: newer MasterData detected ({why}); restarting local server to load it', flush=True)
                _relaunch_local_server(port)
                time.sleep(0.5)
                os._exit(0)
            except Exception as e:
                print(f'wsgi: MasterData watch error: {e}', flush=True)

    threading.Thread(target=_run, name='ggen-local-master-watch', daemon=True).start()
    print('wsgi: watching GGen_Database for newer MasterData (local only)', flush=True)


# Local convenience: `python wsgi.py` (production uses gunicorn wsgi:application)
if __name__ == '__main__':
    port = int(os.environ.get('PORT') or os.environ.get('FLASK_PORT') or '5000')
    # werkzeug server can host the dispatcher directly
    from werkzeug.serving import run_simple
    _start_local_master_watch(port)
    run_simple('0.0.0.0', port, application, use_reloader=False, threaded=True)
