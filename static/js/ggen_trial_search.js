/* search-keyword-write trial. Remove this file, its script tags, and the html token to drop it. */
(function () {
  var TOKEN = 'search-keyword-write';
  var SELECTOR = [
    'input.filter-input',
    'input.filter-dd-search',
    '#colSearch',
    '#tmSearch',
    '#dmSearch',
    '#devSeriesSearch',
    '#mlsPickerSearch',
    '#dcStageSearch',
    '#tbPickerSearch',
    '#cmpPickerSearch',
    '#dcPickerSearch',
    '#searchSpotlightInput',
    '#spiSearch'
  ].join(',');
  var HOSTS = [
    '.filter-input-wrap',
    '.browse-search-field',
    '.search-spotlight-field-wrap',
    '.dev-series-search-wrap',
    '.spi-dd-search-wrap',
    '.ds-search-wrap'
  ].join(',');

  function trialOn() {
    var tokens = document.documentElement.getAttribute('data-ggen-trial') || '';
    return (' ' + tokens + ' ').indexOf(' ' + TOKEN + ' ') !== -1;
  }

  function writeSrc() {
    var cdn = window.__GGEN_IMAGE_CDN__ || window.__TM_CDN__ || window.__DM_CDN__ || '';
    if (cdn) return cdn.replace(/\/$/, '') + '/images/UI/UI_Common_Icon_Write.webp';
    return '/static/images/UI/UI_Common_Icon_Write.webp';
  }

  function iconHtml() {
    var src = writeSrc();
    var img = '<img src="' + src + '" alt="" width="18" height="18" decoding="async">';
    return '<span class="browse-search-write" data-ggen-trial="' + TOKEN + '" aria-hidden="true">' + img + img + img + '</span>';
  }

  function hostFor(input) {
    var host = input.closest(HOSTS);
    if (host) return host;
    var wrap = document.createElement('span');
    wrap.className = 'browse-search-field';
    wrap.setAttribute('data-ggen-trial', TOKEN);
    input.parentNode.insertBefore(wrap, input);
    wrap.appendChild(input);
    return wrap;
  }

  function syncHost(host, input) {
    if (!host || !input) return;
    host.classList.toggle('has-value', !!String(input.value || '').length);
  }

  function bindInput(input, host) {
    if (input._ggenTrialSearchBound) return;
    input._ggenTrialSearchBound = 1;
    var sync = function () { syncHost(host, input); };
    input.addEventListener('input', sync);
    input.addEventListener('change', sync);
    sync();
  }

  function decorate(input) {
    if (!input || input.disabled || input.type === 'hidden') return;
    var host = hostFor(input);
    if (!host) return;
    if (!host.querySelector(':scope > .browse-search-write')) {
      host.insertAdjacentHTML('beforeend', iconHtml());
    }
    bindInput(input, host);
    syncHost(host, input);
    input._ggenTrialSearchDone = 1;
  }

  function scan(root) {
    if (!trialOn()) return;
    var scope = root && root.querySelectorAll ? root : document;
    if (scope.matches && scope.matches(SELECTOR)) decorate(scope);
    scope.querySelectorAll(SELECTOR).forEach(decorate);
  }

  function boot() {
    if (!trialOn()) return;
    scan(document);
    if (!window.MutationObserver || !document.body) return;
    var pending = 0;
    var obs = new MutationObserver(function (records) {
      if (pending) return;
      pending = 1;
      requestAnimationFrame(function () {
        pending = 0;
        for (var i = 0; i < records.length; i++) {
          var nodes = records[i].addedNodes;
          for (var j = 0; j < nodes.length; j++) {
            var node = nodes[j];
            if (node.nodeType === 1) scan(node);
          }
        }
      });
    });
    obs.observe(document.body, { childList: true, subtree: true });
    document.addEventListener('focusin', function (ev) {
      var t = ev.target;
      if (t && t.matches && t.matches(SELECTOR)) decorate(t);
    });
    document.addEventListener('click', function () {
      scan(document);
      requestAnimationFrame(function () { scan(document); });
    }, true);
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
