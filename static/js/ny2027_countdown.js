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
    var path = (location.pathname || '/').replace(/\/+$/, '') || '/';
    var q = location.search || '';
    var force =
      path === '/newyear2027' ||
      /(?:\?|&)ny2027=1(?:&|$)/.test(q) ||
      (location.hash || '') === '#ny2027';
    /* Force paths must win over a saved skip. The head script already paints the gate. */
    if (force) return false;
    try {
      if (localStorage.getItem(SKIP_KEY) === '1') return true;
    } catch (_e) {}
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

  function landingIsOpen(root) {
    if (!root) return false;
    var html = document.documentElement;
    if (html.classList.contains('ny2027-dismissed') || html.classList.contains('ny2027-skip')) return false;
    return root.getAttribute('aria-hidden') !== 'true';
  }

  function roadLocaleKey() {
    var lang = uiLang();
    if (lang === 'JA' || lang === 'JP') return 'jp';
    if (lang === 'TW') return 'tw';
    if (lang === 'HK') return 'hk';
    return 'en';
  }

  function roadTitle(key) {
    if (key === 'tw' || key === 'hk') return '今日預告的更新藍圖';
    if (key === 'jp') return '本日の予告ロードマップ';
    return 'Event Preview Roadmap';
  }

  function calendarTitle() {
    try {
      if (typeof t === 'function') {
        var labeled = t('roadmap_calendar_title');
        if (labeled && labeled !== 'roadmap_calendar_title') return labeled;
      }
    } catch (_e) {}
    var lang = uiLang();
    if (lang === 'TW' || lang === 'HK') return '年末年初期間日曆表';
    if (lang === 'JA' || lang === 'JP') return '年末年始期間カレンダー';
    return 'Happy Holidays Period Calendar';
  }

  function localHolidayHost() {
    try {
      var h = String(location.hostname || '');
      return h === '127.0.0.1' || h === 'localhost' || h === '::1';
    } catch (_e) {
      return false;
    }
  }

  function syncRoadmapArt() {
    var img = document.getElementById('ny27RoadmapImg');
    if (!img) return;
    var key = roadLocaleKey();
    var file = img.getAttribute('data-road-' + key) || img.getAttribute('data-road-en') || '';
    if (!file) return;
    var useLocal = localHolidayHost() || img.dataset.fb === '1';
    var base = useLocal ? '/roadmap/assets' : String(img.getAttribute('data-road-cdn') || '/roadmap/assets').replace(/\/$/, '');
    var next = base + '/' + file;
    img.alt = roadTitle(key);
    if ((img.getAttribute('src') || '') !== next) {
      if (!useLocal) img.dataset.fb = '';
      img.src = next;
    }
    var cal = document.querySelector('[data-ny27-calendar]');
    if (cal) {
      var title = calendarTitle();
      cal.setAttribute('title', title);
      cal.setAttribute('aria-label', title);
    }
  }

  function setCalendarOpen(on) {
    try {
      document.documentElement.classList.toggle('ny27-cal-open', !!on);
    } catch (_e) {}
  }

  function openLandingCalendar() {
    setCalendarOpen(true);
    try {
      if (typeof openRoadmapCalendar === 'function') {
        openRoadmapCalendar();
        return;
      }
    } catch (_e) {}
    location.href = '/roadmap';
  }

  function syncCalendarOpenClass() {
    var modal = document.getElementById('detailModal');
    var root = document.getElementById(ROOT_ID);
    var open = !!(
      modal &&
      modal.classList.contains('active') &&
      landingIsOpen(root)
    );
    try {
      if (open && window.S && S.currentDetailType && S.currentDetailType !== 'roadmap_calendar') open = false;
    } catch (_e) {}
    setCalendarOpen(open);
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
    setCalendarOpen(false);
    if (root) {
      var v = root.querySelector('video.ny27-video');
      if (v) {
        try {
          v.pause();
        } catch (_e2) {}
      }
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
    syncRoadmapArt();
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
          v.src = 'https://gget.ggame.jp/assets/newyear2027/video/aabfe5e10dfa.mp4';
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
        try {
          document.documentElement.classList.remove('ny2027-gate');
        } catch (_eGate) {}
        root.setAttribute('aria-hidden', 'true');
        var skipVid = root.querySelector('video.ny27-video');
        if (skipVid) {
          try {
            skipVid.pause();
          } catch (_eSkip) {}
        }
      } else {
        showLanding();
      }
      syncRoadmapArt();
    }

    var targetMs = Date.parse(TARGET_ISO);
    if (!Number.isNaN(targetMs)) {
      if (root) tickLanding(root, targetMs);
      tickHeader(targetMs);
      setInterval(function () {
        if (root) tickLanding(root, targetMs);
        tickHeader(targetMs);
      }, 1000);
    }

    if (root) {
      var enterBtn = root.querySelector('[data-ny27-enter]');
      var calBtn = root.querySelector('[data-ny27-calendar]');
      var pref = root.querySelector('#ny27SkipPref');

      if (enterBtn) {
        enterBtn.addEventListener('click', function () {
          dismiss(!!(pref && pref.checked));
        });
      }
      if (calBtn) {
        calBtn.addEventListener('click', function () {
          openLandingCalendar();
        });
        calBtn.addEventListener('pointerenter', function () {
          try {
            if (typeof prefetchRoadmapCalendar === 'function') prefetchRoadmapCalendar();
          } catch (_e) {}
        }, { passive: true });
      }
      var modal = document.getElementById('detailModal');
      if (modal) {
        try {
          var modalObs = new MutationObserver(syncCalendarOpenClass);
          modalObs.observe(modal, { attributes: true, attributeFilter: ['class'] });
        } catch (_eModal) {}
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
        syncRoadmapArt();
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
