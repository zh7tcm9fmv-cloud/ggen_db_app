(function () {
  'use strict';

  var root = document.getElementById('domAdminRoot');
  if (!root) return;

  function setMsg(text, kind) {
    var el = root.querySelector('.dom-admin-msg');
    if (!el) return;
    el.textContent = text || '';
    el.classList.toggle('is-error', kind === 'error');
    el.classList.toggle('is-ok', kind === 'ok');
  }

  function render(state) {
    if (!state || !state.configured) {
      root.innerHTML = '<p class="muted">Admin control is not configured on this server. Add <code>GGEN_DOMINATION_ADMIN_SECRET</code> and reload this page.</p>';
      return;
    }
    if (state.unlocked) {
      root.innerHTML = '<p>This browser is unlocked. Open a Domination stage and use <strong>Remove</strong> on a post.</p>' +
        '<p><a href="/domination">Open Domination</a></p>' +
        '<div class="dom-admin-msg is-ok">Unlocked</div>';
      return;
    }
    root.innerHTML = '<form class="dom-admin-login" id="domAdminLogin">' +
      '<input type="password" id="domAdminPass" autocomplete="current-password" aria-label="Admin password">' +
      '<button type="submit" class="dom-admin-btn">Unlock</button>' +
      '</form><div class="dom-admin-msg"></div>';
    var form = document.getElementById('domAdminLogin');
    form.addEventListener('submit', function (ev) {
      ev.preventDefault();
      var pass = document.getElementById('domAdminPass');
      fetch('/api/domination/admin/unlock', {
        method: 'POST',
        credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ password: pass ? pass.value : '' }),
      }).then(function (r) { return r.json().then(function (d) { return { ok: r.ok, d: d }; }); })
        .then(function (res) {
          if (!res.ok) {
            setMsg('Unlock failed', 'error');
            return;
          }
          try { localStorage.setItem('ggen_dom_admin_v1', '1'); } catch (_) {}
          render({ configured: true, unlocked: true });
        })
        .catch(function () { setMsg('Unlock failed', 'error'); });
    });
  }

  fetch('/api/domination/admin/status', { credentials: 'same-origin', cache: 'no-store' })
    .then(function (r) { return r.json(); })
    .then(function (state) {
      try {
        if (state && state.unlocked) localStorage.setItem('ggen_dom_admin_v1', '1');
        else localStorage.removeItem('ggen_dom_admin_v1');
      } catch (_) {}
      render(state);
    })
    .catch(function () {
      root.innerHTML = '<p class="muted">Could not load admin status.</p>';
    });
})();
