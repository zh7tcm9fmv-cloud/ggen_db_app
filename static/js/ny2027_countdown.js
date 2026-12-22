/*! NY2027 Roadmap Live countdown landing — CSS-only motion, no GSAP. */
(function () {
  'use strict';

  var TARGET_ISO = '2026-12-22T20:00:00+09:00';
  var SKIP_KEY = 'ggen_ny2027_skip';
  var ROOT_ID = 'ny2027Landing';

  function uiLang() {
    try {
      if (window.S && S.lang) return String(S.lang).toUpperCase();
    } catch (_e) {}
    try {
      return String(document.documentElement.getAttribute('data-ui-lang') || 'EN').toUpperCase();
    } catch (_e2) {
      return 'EN';
    }
  }

  function officialNy2027Url() {
    var map = {
      EN: 'en',
      JA: 'jp',
      JP: 'jp',
      TW: 'tw',
      HK: 'hk',
      KR: 'kr',
      HR: 'kr',
      SC: 'sc'
    };
    var slug = map[uiLang()] || 'en';
    return 'https://gget.ggame.jp/' + slug + '/newyear2027/';
  }

  function syncOfficialLinks() {
    var url = officialNy2027Url();
    var a = document.getElementById('ny27OfficialLink');
    if (a) {
      a.href = url;
      a.textContent = url.replace(/^https:\/\//, '').replace(/\/$/, '');
    }
    var btn = document.getElementById('ny2027HeaderBtn');
    if (btn) btn.setAttribute('href', url);
  }

  function shouldSkipBoot() {
    try {
      if (localStorage.getItem(SKIP_KEY) === '1') return true;
    } catch (_e) {}
    var path = (location.pathname || '/').replace(/\/+$/, '') || '/';
    var q = location.search || '';
    var force =
      path === '/newyear2027' ||
      /(?:\?|&)ny2027=1(?:&|$)/.test(q) ||
      (location.hash || '') === '#ny2027';
    if (force) return false;
    return path !== '/';
  }

  function markSkipClass(on) {
    try {
      document.documentElement.classList.toggle('ny2027-skip', !!on);
    } catch (_e) {}
  }

  function markDismissed() {
    try {
      document.documentElement.classList.add('ny2027-dismissed');
      document.documentElement.classList.add('ny2027-skip');
      document.documentElement.classList.remove('ny2027-gate');
    } catch (_e) {}
  }

  function pad2(n) {
    n = Math.max(0, Math.floor(n));
    return n < 10 ? '0' + n : String(n);
  }

  function setDigits(el, value) {
    if (!el) return;
    var s = pad2(value);
    var digits = el.querySelectorAll('.digit');
    if (digits.length >= 2) {
      digits[0].textContent = s.charAt(0);
      digits[1].textContent = s.charAt(1);
      return;
    }
    el.textContent = s;
  }

  function partsLeft(targetMs) {
    var left = targetMs - Date.now();
    if (left < 0) left = 0;
    return {
      left: left,
      days: Math.floor(left / 86400000),
      hours: Math.floor((left / 3600000) % 24),
      mins: Math.floor((left / 60000) % 60),
      secs: Math.floor((left / 1000) % 60)
    };
  }

  function liveVideoId() {
    var lang = uiLang();
    if (lang === 'JA' || lang === 'JP') return '1vZxysaNo98';
    if (lang === 'HK') return 'fdGp5SYJfTc';
    if (lang === 'TW') return 'ui1HoLTHspU';
    if (lang === 'KR' || lang === 'HR') return '7xc79SCW2uU';
    return '36eEuEp3FQ4';
  }

  function stopLive(root) {
    if (!root) return;
    root.classList.remove('is-live');
    var stage = root.querySelector('#ny27LiveStage');
    var frame = root.querySelector('#ny27LiveFrame');
    if (stage) stage.hidden = true;
    if (frame && frame.getAttribute('src') && frame.getAttribute('src') !== 'about:blank') {
      frame.removeAttribute('data-live-id');
      frame.src = 'about:blank';
    } else if (frame) {
      frame.removeAttribute('data-live-id');
    }
  }

  function landingIsOpen(root) {
    if (!root) return false;
    var html = document.documentElement;
    if (html.classList.contains('ny2027-dismissed') || html.classList.contains('ny2027-skip')) return false;
    return root.getAttribute('aria-hidden') !== 'true';
  }

  function syncLive(root, ended) {
    if (!root) return;
    if (!ended || !landingIsOpen(root)) {
      stopLive(root);
      return;
    }
    var stage = root.querySelector('#ny27LiveStage');
    var frame = root.querySelector('#ny27LiveFrame');
    if (!stage || !frame) return;
    root.classList.add('is-live');
    stage.hidden = false;
    var id = liveVideoId();
    if (frame.getAttribute('data-live-id') === id) return;
    frame.setAttribute('data-live-id', id);
    frame.src =
      'https://www.youtube.com/embed/' +
      id +
      '?autoplay=1&rel=0&playsinline=1';
  }

  function tickLanding(root, targetMs) {
    var p = partsLeft(targetMs);
    setDigits(root.querySelector('[data-countdown="day"]'), p.days);
    setDigits(root.querySelector('[data-countdown="hour"]'), p.hours);
    setDigits(root.querySelector('[data-countdown="minute"]'), p.mins);
    setDigits(root.querySelector('[data-countdown="second"]'), p.secs);
    return p.left <= 0;
  }

  function tickHeader(targetMs) {
    var btn = document.getElementById('ny2027HeaderBtn');
    if (!btn) return;
    var p = partsLeft(targetMs);
    var d = btn.querySelector('[data-ny27-h="d"]');
    var h = btn.querySelector('[data-ny27-h="h"]');
    var m = btn.querySelector('[data-ny27-h="m"]');
    var s = btn.querySelector('[data-ny27-h="s"]');
    if (d) d.textContent = pad2(p.days);
    if (h) h.textContent = pad2(p.hours);
    if (m) m.textContent = pad2(p.mins);
    if (s) s.textContent = pad2(p.secs);
  }

  function dismiss(persistSkip) {
    var root = document.getElementById(ROOT_ID);
    if (persistSkip) {
      try {
        localStorage.setItem(SKIP_KEY, '1');
      } catch (_e) {}
    }
    markDismissed();
    if (root) {
      var v = root.querySelector('video.ny27-video');
      if (v) {
        try {
          v.pause();
        } catch (_e2) {}
      }
      stopLive(root);
      root.setAttribute('aria-hidden', 'true');
    }
    try {
      if ((location.hash || '') === '#ny2027') {
        history.replaceState(null, '', location.pathname + location.search);
      }
    } catch (_e3) {}
  }

  function showLanding() {
    markSkipClass(false);
    try {
      document.documentElement.classList.remove('ny2027-dismissed');
      document.documentElement.classList.remove('ny2027-skip');
      document.documentElement.classList.add('ny2027-gate');
    } catch (_e) {}
    var root = document.getElementById(ROOT_ID);
    if (!root) return;
    root.setAttribute('aria-hidden', 'false');
    armVideo(root);
    var targetMs = Date.parse(TARGET_ISO);
    syncLive(root, !Number.isNaN(targetMs) && Date.now() >= targetMs);
  }

  function armVideo(root) {
    var v = root && root.querySelector('video.ny27-video');
    if (!v) return;
    var marked = false;
    var mark = function () {
      if (marked) return;
      marked = true;
      v.classList.add('is-ready');
    };
    var kick = function () {
      try {
        v.muted = true;
        v.defaultMuted = true;
        v.setAttribute('muted', '');
        var p = v.play();
        if (p && typeof p.catch === 'function') p.catch(function () {});
      } catch (_e) {}
    };
    try {
      v.setAttribute('playsinline', '');
      v.setAttribute('webkit-playsinline', '');
      v.muted = true;
      v.defaultMuted = true;
      v.setAttribute('muted', '');
    } catch (_a) {}
    v.addEventListener('loadeddata', mark, { once: true });
    v.addEventListener('canplay', mark, { once: true });
    v.addEventListener('playing', mark, { once: true });
    v.addEventListener(
      'error',
      function () {
        /* All <source> failed — pin official mp4 (iOS may not fall through mirrors). */
        try {
          if (v.dataset.ny27OffTried === '1') return;
          v.dataset.ny27OffTried = '1';
          while (v.firstChild) v.removeChild(v.firstChild);
          v.removeAttribute('src');
          v.src = 'https://gget.ggame.jp/assets/newyear2027/video/f77be9a9e0d5.mp4';
          v.load();
          kick();
        } catch (_e2) {}
      },
      { once: true }
    );
    if (v.readyState >= 2) mark();
    kick();
    /* Retry play after iOS Low Power / first-gesture quirks — never swap to a static collage. */
    setTimeout(function () {
      if (!marked) {
        if (v.readyState >= 2) mark();
        kick();
      }
    }, 1500);
    setTimeout(function () {
      if (!marked && v.readyState >= 2) mark();
      else if (!marked) kick();
    }, 4000);
  }

  function bind() {
    var root = document.getElementById(ROOT_ID);
    syncOfficialLinks();

    if (root) {
      if (shouldSkipBoot()) {
        markSkipClass(true);
        root.setAttribute('aria-hidden', 'true');
        stopLive(root);
      } else {
        showLanding();
      }
    }

    var targetMs = Date.parse(TARGET_ISO);
    if (!Number.isNaN(targetMs)) {
      var ended = false;
      if (root) {
        ended = tickLanding(root, targetMs);
        syncLive(root, ended);
      }
      tickHeader(targetMs);
      setInterval(function () {
        if (root) {
          ended = tickLanding(root, targetMs);
          syncLive(root, ended && landingIsOpen(root));
        }
        tickHeader(targetMs);
      }, 1000);
    }

    if (root) {
      var enterBtn = root.querySelector('[data-ny27-enter]');
      var pref = root.querySelector('#ny27SkipPref');

      if (enterBtn) {
        enterBtn.addEventListener('click', function () {
          dismiss(!!(pref && pref.checked));
        });
      }
    }

    window.ggenOpenNy2027Landing = function () {
      showLanding();
    };
    window.ggenNy2027OfficialUrl = officialNy2027Url;
    window.ggenSyncNy2027OfficialLinks = syncOfficialLinks;

    /* Keep header link in sync when UI lang changes */
    try {
      var obs = new MutationObserver(function () {
        syncOfficialLinks();
        var liveRoot = document.getElementById(ROOT_ID);
        if (liveRoot && landingIsOpen(liveRoot) && liveRoot.classList.contains('is-live')) syncLive(liveRoot, true);
      });
      obs.observe(document.documentElement, {
        attributes: true,
        attributeFilter: ['data-ui-lang']
      });
    } catch (_eObs) {}
  }

  /* Support header: icon-only until hover (desktop) or tap (touch). */
  function bindSupportIconExpand() {
    var btns = document.querySelectorAll(
      '#alipayhkHeaderBtn, #kofiHeaderLink'
    );
    if (!btns.length) return;
    var hoverFine = false;
    try {
      hoverFine = window.matchMedia('(hover: hover) and (pointer: fine)').matches;
    } catch (_e) {}

    function closeAll(except) {
      btns.forEach(function (el) {
        if (el !== except) el.classList.remove('is-label-open');
      });
    }

    btns.forEach(function (el) {
      el.addEventListener('click', function (ev) {
        if (hoverFine) return;
        if (!el.classList.contains('is-label-open')) {
          if (el.id === 'alipayhkHeaderBtn') {
            ev.preventDefault();
            ev.stopPropagation();
            closeAll(el);
            el.classList.add('is-label-open');
            return;
          }
          el.classList.add('is-label-open');
        }
      });
    });

    document.addEventListener('pointerdown', function (ev) {
      var t = ev.target;
      if (!t || !t.closest) return;
      if (t.closest('#alipayhkHeaderBtn, #kofiHeaderLink')) return;
      closeAll(null);
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function () {
      bind();
      bindSupportIconExpand();
    });
  } else {
    bind();
    bindSupportIconExpand();
  }
})();
