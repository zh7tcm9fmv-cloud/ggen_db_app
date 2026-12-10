/**
 * GGen Motion FX — CSS-only helpers (toast / TB slot). No CDN, no detail-open work.
 * Never block browse/detail paint. prefers-reduced-motion → instant.
 */
(function (global) {
  'use strict';

  var reduced = false;
  try {
    reduced = global.matchMedia('(prefers-reduced-motion: reduce)').matches;
  } catch (_) {}
  try {
    var mq = global.matchMedia('(prefers-reduced-motion: reduce)');
    if (mq && mq.addEventListener) {
      mq.addEventListener('change', function (ev) {
        reduced = !!ev.matches;
      });
    }
  } catch (_) {}

  var toastHost = null;

  function enabled() {
    try {
      if (global.GGEN_MOTION_FX === false) return false;
    } catch (_) {}
    return true;
  }

  function ensureToastHost() {
    if (toastHost && toastHost.isConnected) return toastHost;
    var el = document.getElementById('ggenFxToastHost');
    if (!el) {
      el = document.createElement('div');
      el.id = 'ggenFxToastHost';
      el.className = 'ggen-fx-toast-host';
      el.setAttribute('aria-live', 'polite');
      document.body.appendChild(el);
    }
    toastHost = el;
    return el;
  }

  function toast(message, opts) {
    opts = opts || {};
    if (!enabled() || !message) return;
    var host = ensureToastHost();
    var t = document.createElement('div');
    t.className = 'ggen-fx-toast';
    t.textContent = String(message);
    host.appendChild(t);
    var hold = typeof opts.holdMs === 'number' ? opts.holdMs : 2000;

    if (reduced) {
      t.classList.add('is-on');
      setTimeout(function () {
        if (t.parentNode) t.parentNode.removeChild(t);
      }, hold);
      return;
    }

    /* Double-rAF so enter transition runs from resting opacity/transform. */
    requestAnimationFrame(function () {
      requestAnimationFrame(function () {
        t.classList.add('is-on');
      });
    });
    setTimeout(function () {
      t.classList.remove('is-on');
      t.classList.add('is-out');
      setTimeout(function () {
        if (t.parentNode) t.parentNode.removeChild(t);
      }, 200);
    }, hold);
  }

  /** CP / totals — always snap. No tween (final value must not be delayed). */
  function countUp(el, _from, to) {
    if (!el) return;
    var b = Math.round(Number(to) || 0);
    if (!(b > 0)) {
      el.textContent = '';
      return;
    }
    try {
      if (typeof global.fmtN === 'function') el.textContent = global.fmtN(b);
      else el.textContent = b.toLocaleString('en-US');
    } catch (_) {
      el.textContent = String(b);
    }
  }

  function slotEnter(el) {
    if (!el || !enabled() || reduced) return;
    try {
      el.classList.remove('ggen-fx-slot-enter');
      void el.offsetWidth;
      el.classList.add('ggen-fx-slot-enter');
      var done = function () {
        el.classList.remove('ggen-fx-slot-enter');
        el.removeEventListener('animationend', done);
      };
      el.addEventListener('animationend', done);
      setTimeout(done, 400);
    } catch (_) {}
  }

  /** Intentionally empty — detail open must never pull FX / CDN work. */
  function detailOpen() {}
  function warm() {}

  global.GgenMotionFx = {
    toast: toast,
    countUp: countUp,
    slotEnter: slotEnter,
    detailOpen: detailOpen,
    warm: warm,
  };
})(typeof window !== 'undefined' ? window : globalThis);
