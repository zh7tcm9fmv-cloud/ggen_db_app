/* Rubber-band overshoot + Corporate micro-motion (snap/ripple/seg/xfade). Design-only; no browse-list work. */
(function () {
  'use strict';

  var RUBBER = 0.32;
  var SNAP_MS = 520;
  var RIPPLE_MS = 420;
  /* Hide scrollbar thumb as soon as scrolling stops (owner: not always-on). */
  var SCROLLBAR_HIDE_MS = 140;
  var reduced = false;
  try {
    reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  } catch (e) {}
  try {
    var mq = window.matchMedia('(prefers-reduced-motion: reduce)');
    if (mq && typeof mq.addEventListener === 'function') {
      mq.addEventListener('change', function (ev) { reduced = !!ev.matches; });
    }
  } catch (e2) {}

  var RIPPLE_SEL =
    '.ggen-ripple, .bt-vote-submit, .support-feedback-btn, .kofi-header-link, .alipayhk-header-btn, .wn-added-btn, #panel-banner_timeline .bt-gacha-preview-btn';

  function initOverlayScrollbars() {
    var root = document.documentElement;
    if (!root || root.dataset.ggenScrollbar === '1') return;
    root.dataset.ggenScrollbar = '1';
    root.classList.add('ggen-scrollbar-ready');

    /* Custom page thumb: native bar stays transparent. Show/hide via opacity only —
       never toggle html scrollbar-color (that restyled the whole MAP list). */
    var track = document.createElement('div');
    track.id = 'ggen-page-sb';
    track.setAttribute('aria-hidden', 'true');
    var thumb = document.createElement('div');
    thumb.id = 'ggen-page-sb-thumb';
    track.appendChild(thumb);
    function mountTrack() {
      if (document.body && track.parentNode !== document.body) document.body.appendChild(track);
    }
    mountTrack();
    if (!document.body) document.addEventListener('DOMContentLoaded', mountTrack);

    var hideTimer = 0;
    var rafPending = 0;
    var lastThumbH = -1;
    var lastThumbY = -1;
    var metricsDirty = 1;
    var cachedSH = 1;
    var cachedCH = 1;
    var cachedMax = 1;

    function pageLocked() {
      return (
        root.classList.contains('page-scroll-lock') ||
        root.classList.contains('detail-close-scroll-hold') ||
        root.classList.contains('ggen-scroll-pin')
      );
    }

    function refreshMetrics() {
      var se = document.scrollingElement || root;
      cachedSH = se.scrollHeight || 1;
      cachedCH = se.clientHeight || 1;
      cachedMax = Math.max(1, cachedSH - cachedCH);
      metricsDirty = 0;
    }

    function updatePageThumb() {
      rafPending = 0;
      if (pageLocked()) {
        track.classList.remove('is-visible');
        return;
      }
      if (metricsDirty) refreshMetrics();
      if (cachedSH <= cachedCH + 1) {
        track.classList.remove('is-visible');
        return;
      }
      var st = window.pageYOffset || window.scrollY || 0;
      if (st < 0) st = 0;
      if (st > cachedMax) {
        metricsDirty = 1;
        refreshMetrics();
        if (st > cachedMax) st = cachedMax;
      }
      var thumbH = Math.max(32, Math.round((cachedCH / cachedSH) * cachedCH));
      var maxY = Math.max(0, cachedCH - thumbH);
      var thumbY = Math.round((st / cachedMax) * maxY);
      if (thumbH !== lastThumbH) {
        thumb.style.height = thumbH + 'px';
        lastThumbH = thumbH;
      }
      if (thumbY !== lastThumbY) {
        thumb.style.transform = 'translate3d(0,' + thumbY + 'px,0)';
        lastThumbY = thumbY;
      }
      track.classList.add('is-visible');
    }

    function onScroll(ev) {
      if (pageLocked()) {
        track.classList.remove('is-visible');
        return;
      }
      var t = ev && ev.target;
      if (t && t.nodeType === 1 && t !== root && t !== document.body && t !== document) {
        t.classList.add('is-scrolling');
        if (t._ggenSbTimer) window.clearTimeout(t._ggenSbTimer);
        t._ggenSbTimer = window.setTimeout(function () {
          t._ggenSbTimer = 0;
          t.classList.remove('is-scrolling');
        }, SCROLLBAR_HIDE_MS);
        return;
      }
      if (!rafPending) rafPending = window.requestAnimationFrame(updatePageThumb);
      if (hideTimer) window.clearTimeout(hideTimer);
      hideTimer = window.setTimeout(function () {
        hideTimer = 0;
        track.classList.remove('is-visible');
      }, SCROLLBAR_HIDE_MS);
    }

    document.addEventListener('scroll', onScroll, { passive: true, capture: true });
    window.addEventListener(
      'resize',
      function () {
        metricsDirty = 1;
        lastThumbH = -1;
        if (!rafPending) rafPending = window.requestAnimationFrame(updatePageThumb);
      },
      { passive: true }
    );
    try {
      if (typeof ResizeObserver === 'function') {
        var ro = new ResizeObserver(function () { metricsDirty = 1; });
        ro.observe(root);
        if (document.body) ro.observe(document.body);
      }
    } catch (eRO) {}
  }
  initOverlayScrollbars();

  function clamp01(n) {
    return n < 0 ? 0 : n > 1 ? 1 : n;
  }

  function setOx(el, px) {
    el.style.setProperty('--ui-toggle-ox', (px || 0) + 'px');
  }

  function clearOx(el) {
    setOx(el, 0);
  }

  function enhanceRange(input) {
    if (!input || input.nodeName !== 'INPUT' || input.type !== 'range') return;
    if (input.dataset.uiRubber === '1') return;
    /* Invisible firefly overlay thumbs — rubber/ox would fight soft-drag feel */
    if (input.classList && input.classList.contains('pep-ms-input')) return;
    input.dataset.uiRubber = '1';
    input.classList.add('ui-range');
    if (reduced || input.disabled) return;

    var dragging = false;
    var pointerId = null;

    function overshootFromEvent(e) {
      var rect = input.getBoundingClientRect();
      var w = Math.max(1, rect.width);
      var raw = (e.clientX - rect.left) / w;
      var clamped = clamp01(raw);
      var rubber = clamped + (raw - clamped) * RUBBER;
      return (rubber - clamped) * w;
    }

    function setRangeOx(px) {
      input.style.setProperty('--ui-range-ox', (px || 0) + 'px');
    }

    function onPointerDown(e) {
      if (input.disabled) return;
      dragging = true;
      pointerId = e.pointerId;
      input.classList.remove('ui-range-snap');
      setRangeOx(overshootFromEvent(e));
      try {
        input.setPointerCapture(e.pointerId);
      } catch (err) {}
    }

    function onPointerMove(e) {
      if (!dragging) return;
      if (pointerId != null && e.pointerId !== pointerId) return;
      setRangeOx(overshootFromEvent(e));
    }

    function onPointerUp(e) {
      if (!dragging) return;
      if (pointerId != null && e.pointerId !== pointerId) return;
      dragging = false;
      pointerId = null;
      input.classList.add('ui-range-snap');
      setRangeOx(0);
      window.setTimeout(function () {
        input.classList.remove('ui-range-snap');
      }, SNAP_MS);
    }

    input.addEventListener('pointerdown', onPointerDown);
    input.addEventListener('pointermove', onPointerMove);
    input.addEventListener('pointerup', onPointerUp);
    input.addEventListener('pointercancel', onPointerUp);
    input.addEventListener('lostpointercapture', onPointerUp);
  }

  function enhancePillSlider(slider) {
    if (!slider || !slider.classList || !slider.classList.contains('stage-map-reinf-slider')) return;
    if (slider.dataset.uiToggleRubber === '1') return;
    slider.dataset.uiToggleRubber = '1';
    if (reduced) return;

    var label = slider.closest('label');
    var input = label && label.querySelector('.stage-map-reinf-toggle-input');
    if (!input) return;

    var TRAVEL = 20;
    var dragging = false;
    var pointerId = null;
    var startChecked = false;
    var moved = false;
    var startX = 0;

    function syncBase() {
      slider.style.setProperty('--ui-toggle-base', (input.checked ? TRAVEL : 0) + 'px');
    }

    function pctFromEvent(e) {
      var rect = slider.getBoundingClientRect();
      var w = Math.max(1, rect.width);
      var raw = (e.clientX - rect.left) / w;
      var clamped = clamp01(raw);
      var rubber = clamped + (raw - clamped) * RUBBER;
      return rubber;
    }

    function oxFromEvent(e) {
      var rubber = pctFromEvent(e);
      var basePct = startChecked ? 1 : 0;
      return (rubber - basePct) * TRAVEL;
    }

    function onPointerDown(e) {
      if (input.disabled) return;
      dragging = true;
      moved = false;
      startX = e.clientX;
      pointerId = e.pointerId;
      startChecked = !!input.checked;
      syncBase();
      slider.classList.remove('ui-toggle-snap');
      setOx(slider, 0);
      try {
        slider.setPointerCapture(e.pointerId);
      } catch (err) {}
    }

    function onPointerMove(e) {
      if (!dragging) return;
      if (pointerId != null && e.pointerId !== pointerId) return;
      if (Math.abs(e.clientX - startX) > 3) {
        moved = true;
        e.preventDefault();
      }
      if (moved) setOx(slider, oxFromEvent(e));
    }

    function finishDrag(e) {
      if (!dragging) return;
      if (pointerId != null && e && e.pointerId !== pointerId) return;
      dragging = false;
      pointerId = null;
      if (moved) {
        if (e) e.preventDefault();
        var pct = pctFromEvent(e);
        var next = pct >= 0.5;
        if (input.checked !== next) {
          input.checked = next;
          input.dispatchEvent(new Event('change', { bubbles: true }));
        }
      }
      syncBase();
      slider.classList.add('ui-toggle-snap');
      clearOx(slider);
      window.setTimeout(function () {
        slider.classList.remove('ui-toggle-snap');
      }, SNAP_MS);
    }

    input.addEventListener('change', function () {
      if (!dragging) syncBase();
      clearOx(slider);
    });
    syncBase();

    slider.addEventListener('pointerdown', onPointerDown);
    slider.addEventListener('pointermove', onPointerMove);
    slider.addEventListener('pointerup', finishDrag);
    slider.addEventListener('pointercancel', finishDrag);
    slider.addEventListener('lostpointercapture', finishDrag);
  }

  function enhanceToggleSwitch(sw) {
    if (!sw || !sw.classList || !sw.classList.contains('toggle-switch')) return;
    if (sw.dataset.uiToggleRubber === '1') return;
    sw.dataset.uiToggleRubber = '1';
    if (reduced) return;

    var clicker = sw.closest('.toggle-clickable');
    if (!clicker) return;

    var leftOff = 2;
    var leftOn = sw.classList.contains('toggle-switch') && sw.closest('.dc-dc-cond-toggle') ? 18 : 22;
    var TRAVEL = leftOn - leftOff;
    var dragging = false;
    var pointerId = null;
    var startActive = false;
    var moved = false;
    var startX = 0;
    var suppressClick = false;

    function syncBase() {
      sw.style.setProperty('--ui-toggle-thumb-left', (clicker.classList.contains('active') ? leftOn : leftOff) + 'px');
    }

    function pctFromEvent(e) {
      var rect = sw.getBoundingClientRect();
      var w = Math.max(1, rect.width);
      var raw = (e.clientX - rect.left) / w;
      var clamped = clamp01(raw);
      return clamped + (raw - clamped) * RUBBER;
    }

    function oxFromEvent(e) {
      var rubber = pctFromEvent(e);
      var basePct = startActive ? 1 : 0;
      return (rubber - basePct) * TRAVEL;
    }

    clicker.addEventListener('click', function (e) {
      if (suppressClick) {
        e.preventDefault();
        e.stopImmediatePropagation();
        suppressClick = false;
      }
    }, true);

    function onPointerDown(e) {
      dragging = true;
      moved = false;
      startX = e.clientX;
      pointerId = e.pointerId;
      startActive = clicker.classList.contains('active');
      syncBase();
      sw.classList.remove('ui-toggle-snap');
      setOx(sw, 0);
      try {
        clicker.setPointerCapture(e.pointerId);
      } catch (err) {}
    }

    function onPointerMove(e) {
      if (!dragging) return;
      if (pointerId != null && e.pointerId !== pointerId) return;
      if (Math.abs(e.clientX - startX) > 3) {
        moved = true;
        e.preventDefault();
      }
      if (moved) setOx(sw, oxFromEvent(e));
    }

    function finishDrag(e) {
      if (!dragging) return;
      if (pointerId != null && e && e.pointerId !== pointerId) return;
      dragging = false;
      pointerId = null;
      if (moved) {
        if (e) e.preventDefault();
        var pct = pctFromEvent(e);
        var wantActive = pct >= 0.5;
        if (clicker.classList.contains('active') !== wantActive) {
          suppressClick = true;
          clicker.click();
        }
      }
      syncBase();
      sw.classList.add('ui-toggle-snap');
      clearOx(sw);
      window.setTimeout(function () {
        sw.classList.remove('ui-toggle-snap');
      }, SNAP_MS);
    }

    var mo = typeof MutationObserver !== 'undefined' ? new MutationObserver(function () {
      if (!dragging) syncBase();
    }) : null;
    if (mo) mo.observe(clicker, { attributes: true, attributeFilter: ['class'] });
    syncBase();

    clicker.addEventListener('pointerdown', onPointerDown);
    clicker.addEventListener('pointermove', onPointerMove);
    clicker.addEventListener('pointerup', finishDrag);
    clicker.addEventListener('pointercancel', finishDrag);
    clicker.addEventListener('lostpointercapture', finishDrag);
  }

  function scan(root) {
    var scope = root && root.querySelectorAll ? root : document;
    if (scope.nodeName === 'INPUT' && scope.type === 'range') {
      enhanceRange(scope);
      return;
    }
    var ranges = scope.querySelectorAll ? scope.querySelectorAll('input[type="range"]') : [];
    for (var i = 0; i < ranges.length; i++) enhanceRange(ranges[i]);
    var pills = scope.querySelectorAll ? scope.querySelectorAll('.stage-map-reinf-slider') : [];
    for (var j = 0; j < pills.length; j++) enhancePillSlider(pills[j]);
    var toggles = scope.querySelectorAll ? scope.querySelectorAll('.toggle-switch') : [];
    for (var k = 0; k < toggles.length; k++) enhanceToggleSwitch(toggles[k]);
  }

  /* —— Click ripple (pointerdown; primary CTAs only; no browse cells) —— */
  function spawnRipple(host, clientX, clientY) {
    if (!host || reduced) return;
    if (host.disabled || host.getAttribute('aria-disabled') === 'true') return;
    var rect = host.getBoundingClientRect();
    var x = clientX - rect.left;
    var y = clientY - rect.top;
    var size = Math.ceil(Math.max(rect.width, rect.height) * 2.2);
    var wave = document.createElement('span');
    wave.className = 'ggen-ripple-wave';
    wave.setAttribute('aria-hidden', 'true');
    wave.style.width = size + 'px';
    wave.style.height = size + 'px';
    wave.style.left = x - size / 2 + 'px';
    wave.style.top = y - size / 2 + 'px';
    host.appendChild(wave);
    window.setTimeout(function () {
      if (wave.parentNode) wave.parentNode.removeChild(wave);
    }, RIPPLE_MS + 40);
  }

  function initRipple() {
    if (document.documentElement.dataset.ggenRipple === '1') return;
    document.documentElement.dataset.ggenRipple = '1';
    document.addEventListener(
      'pointerdown',
      function (e) {
        if (reduced) return;
        if (e.button != null && e.button !== 0) return;
        var t = e.target;
        if (!t || !t.closest) return;
        var host = t.closest(RIPPLE_SEL);
        if (!host) return;
        spawnRipple(host, e.clientX, e.clientY);
      },
      { passive: true }
    );
  }

  /**
   * Brand title hover: takayu tx-center-out-reveal (replaces brand-frame nudge).
   * Wrap chars once; replay centre→out on pointerenter (opacity + scale .86→1).
   */
  function initBrandCenterOutReveal() {
    var brand = document.querySelector('header.app-header .header-brand');
    var h1 = brand && brand.querySelector('h1.brand-text');
    if (!h1 || h1.dataset.ggenTxCenterOut === '1') return;
    h1.dataset.ggenTxCenterOut = '1';

    var words = h1.querySelectorAll('.brand-word');
    if (!words.length) return;

    var letters = [];
    for (var w = 0; w < words.length; w++) {
      var word = words[w];
      var text = word.textContent || '';
      var frag = document.createDocumentFragment();
      for (var i = 0; i < text.length; i++) {
        var ch = text.charAt(i);
        var span = document.createElement('span');
        span.className = 'brand-char';
        span.textContent = ch;
        if (ch === ' ') span.classList.add('brand-char--space');
        frag.appendChild(span);
        if (ch !== ' ') letters.push(span);
      }
      word.textContent = '';
      word.appendChild(frag);
    }

    var n = letters.length;
    if (!n) return;

    /* Reference ~30ms stagger / 450ms fade; slowed for elegant hover. */
    var staggerMs = 32;
    var durMs = 520;
    var center = (n - 1) / 2;
    var maxDist = 0;
    for (var li = 0; li < n; li++) {
      var dist = Math.abs(li - center);
      if (dist > maxDist) maxDist = dist;
      letters[li].style.setProperty('--d', String(dist));
    }

    if (reduced) return;

    var clearTimer = 0;
    var totalMs = Math.ceil(maxDist * staggerMs + durMs + 60);

    function play() {
      if (reduced) return;
      if (clearTimer) {
        window.clearTimeout(clearTimer);
        clearTimer = 0;
      }
      h1.classList.remove('ggen-tx-center-out');
      /* Restart CSS animation */
      void h1.offsetWidth;
      h1.classList.add('ggen-tx-center-out');
      clearTimer = window.setTimeout(function () {
        clearTimer = 0;
        if (!h1.isConnected) return;
        h1.classList.remove('ggen-tx-center-out');
      }, totalMs);
    }

    brand.addEventListener('pointerenter', play, { passive: true });
  }

  function boot() {
    scan(document);
    initRipple();
    initBrandCenterOutReveal();
    if (typeof MutationObserver === 'undefined') return;
    var mo = new MutationObserver(function (mutations) {
      for (var i = 0; i < mutations.length; i++) {
        var m = mutations[i];
        if (m.type === 'childList') {
          for (var j = 0; j < m.addedNodes.length; j++) {
            var n = m.addedNodes[j];
            if (n.nodeType !== 1) continue;
            if (n.matches && (n.matches('input[type="range"]') || n.matches('.stage-map-reinf-slider') || n.matches('.toggle-switch'))) {
              if (n.matches('input[type="range"]')) enhanceRange(n);
              else if (n.matches('.stage-map-reinf-slider')) enhancePillSlider(n);
              else enhanceToggleSwitch(n);
            } else if (n.querySelectorAll) scan(n);
          }
        } else if (m.type === 'attributes' && m.target) {
          if (m.target.matches && m.target.matches('input[type="range"]')) enhanceRange(m.target);
        }
      }
    });
    mo.observe(document.documentElement, {
      childList: true,
      subtree: true,
      attributes: true,
      attributeFilter: ['type']
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }

  window.GgenUiMotion = {
    enhanceRange: enhanceRange,
    enhancePillSlider: enhancePillSlider,
    enhanceToggleSwitch: enhanceToggleSwitch,
    scan: scan
  };
})();
