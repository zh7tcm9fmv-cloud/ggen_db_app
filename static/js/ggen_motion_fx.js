/**
 * GGen Motion FX — lazy Motion helpers for rare UI (toast / CP / TB / detail wash).
 * Never imported on cold browse paint. No-ops until first use; prefers-reduced-motion → instant.
 * Do not use on browse list rows.
 */
(function (global) {
  'use strict';

  var MOTION_ESM = 'https://cdn.jsdelivr.net/npm/motion@12.23.12/+esm';
  var EASE_ENTER = [0.05, 0.7, 0.1, 1];
  var EASE_EXIT = [0.3, 0, 1, 1];
  var EASE_STD = [0.2, 0, 0, 1];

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

  var motionMod = null;
  var loadPromise = null;
  var toastHost = null;

  function enabled() {
    try {
      if (global.GGEN_MOTION_FX === false) return false;
    } catch (_) {}
    return true;
  }

  function loadMotion() {
    if (!enabled()) return Promise.resolve(null);
    if (motionMod) return Promise.resolve(motionMod);
    if (loadPromise) return loadPromise;
    loadPromise = import(MOTION_ESM)
      .then(function (m) {
        motionMod = m;
        return m;
      })
      .catch(function () {
        loadPromise = null;
        return null;
      });
    return loadPromise;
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

  function fmtN(n) {
    try {
      if (typeof global.fmtN === 'function') return global.fmtN(n);
    } catch (_) {}
    return Math.round(n).toLocaleString('en-US');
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

    loadMotion().then(function (m) {
      if (!m || !m.animate) {
        t.classList.add('is-on');
        setTimeout(function () {
          if (t.parentNode) t.parentNode.removeChild(t);
        }, hold);
        return;
      }
      t.classList.add('is-on');
      m.animate(
        t,
        { opacity: [0, 1], y: [14, 0], scale: [0.96, 1] },
        { type: 'spring', stiffness: 480, damping: 28 }
      );
      setTimeout(function () {
        m.animate(t, { opacity: 0, y: 8 }, { duration: 0.18, ease: EASE_EXIT }).finished.then(
          function () {
            if (t.parentNode) t.parentNode.removeChild(t);
          },
          function () {
            if (t.parentNode) t.parentNode.removeChild(t);
          }
        );
      }, hold);
    });
  }

  /** Integer CP tween — rAF only (no Motion/scale). Cancels prior run on same node. */
  function countUp(el, from, to) {
    if (!el) return;
    var a = Math.round(Number(from) || 0);
    var b = Math.round(Number(to) || 0);
    if (!(b > 0)) {
      el.textContent = '';
      return;
    }
    if (!enabled() || reduced || a <= 0 || a === b) {
      el.textContent = fmtN(b);
      return;
    }
    /* Huge jumps (entity switch / squad wipe) — snap; don't odometer the HUD. */
    var delta = Math.abs(b - a);
    if (delta > 80000 || delta / Math.max(a, 1) > 0.85) {
      el.textContent = fmtN(b);
      return;
    }
    try {
      if (el._ggenCountRaf) cancelAnimationFrame(el._ggenCountRaf);
    } catch (_) {}
    var dur = 320;
    var t0 = 0;
    function easeOutCubic(t) {
      return 1 - Math.pow(1 - t, 3);
    }
    function frame(now) {
      if (!el.isConnected) return;
      if (!t0) t0 = now;
      var p = Math.min(1, (now - t0) / dur);
      var v = Math.round(a + (b - a) * easeOutCubic(p));
      el.textContent = fmtN(v);
      if (p < 1) {
        el._ggenCountRaf = requestAnimationFrame(frame);
      } else {
        el._ggenCountRaf = 0;
        el.textContent = fmtN(b);
      }
    }
    el.textContent = fmtN(a);
    el._ggenCountRaf = requestAnimationFrame(frame);
  }

  function slotEnter(el) {
    if (!el || !enabled()) return;
    if (reduced) return;
    loadMotion().then(function (m) {
      if (!m || !m.animate || !el.isConnected) return;
      m.animate(
        el,
        { opacity: [0, 1], scale: [0.92, 1], y: [8, 0] },
        { type: 'spring', stiffness: 460, damping: 30 }
      );
    });
  }

  /**
   * Detail open: CSS owns the wash (ui_motion.css). Never set overlay opacity
   * from JS — async CDN load would flash invisible or fight exit wash classes.
   * Hook only warms Motion for toast / CP / TB after first detail open.
   */
  function detailOpen(_overlay) {
    warm();
  }

  /** Idle prefetch after first intentional interaction path. */
  function warm() {
    if (!enabled() || reduced) return;
    try {
      if (typeof requestIdleCallback === 'function') {
        requestIdleCallback(
          function () {
            loadMotion();
          },
          { timeout: 8000 }
        );
      } else {
        setTimeout(function () {
          loadMotion();
        }, 4000);
      }
    } catch (_) {}
  }

  global.GgenMotionFx = {
    toast: toast,
    countUp: countUp,
    slotEnter: slotEnter,
    detailOpen: detailOpen,
    warm: warm,
    load: loadMotion,
  };
})(typeof window !== 'undefined' ? window : globalThis);
