/** Shared unread-content notices (Game News, Latest Release, What's New, banner votes). */
(function (global) {
  const GAME_NEWS_SEEN_KEY = 'ggen_game_news_seen';
  const WHATS_NEW_SEEN_KEY = 'ggen_whats_new_seen';
  const LATEST_RELEASE_SEEN_KEY = 'ggen_latest_release_seen';
  const STAGES_CATALOG_SEEN_KEY = 'ggen_stages_catalog_seen';
  const DEVELOP_SEEN_KEY = 'ggen_develop_seen';
  const KOFI_NOTICE_SEEN_KEY = 'ggen_kofi_notice_seen';
  const PAGE_VISITS_KEY = 'ggen_page_visits';
  const COLLECTIONS_OWNED_KEY = 'ggen_collections_v1';
  const COLLECTIONS_CENSUS_SUBMITTED_KEY = 'ggen_collections_census_submitted';
  /**
   * Page-visit notices: flare until the user opens the page once.
   * Bump `version` to re-notify everyone.
   * `tabId` = primary nav target; `extraIds` = extra flare hosts (e.g. Stages source tabs).
   */
  const PAGE_VISIT_NOTICES = [
    { pageId: 'master_league', tabId: 'navMasterLeagueTab', version: '1' },
    { pageId: 'e_simulator', tabId: 'navStageTab', extraIds: ['stageSourceEsimBtn'], version: '1' },
    /* FEA browse tab — new feature; bump version to re-flare everyone. */
    { pageId: 'fierce_enemy_assault', tabId: 'navStageTab', extraIds: ['stageSourceFeaBtn'], version: '1' },
    /* Special Ops Mode (特務) on FEA — bump version to re-flare everyone. */
    { pageId: 'fea_special_ops', tabId: 'navStageTab', extraIds: ['stageSourceFeaBtn'], version: '1' },
  ];
  /** Stage source buttons that flare for today's openings (by browse category). */
  const STAGES_CATEGORY_BTN_IDS = {
    eternal: 'stageSourceEternalBtn',
    collaboration_stage: 'stageSourceCollabBtn',
    challenge_stage: 'stageSourceChallengeBtn',
    special_stage: 'stageSourceSpecialBtn',
    fierce_enemy_assault: 'stageSourceFeaBtn',
    tower_stage: 'stageSourceTowerBtn',
  };
  /** GTower E/W/S side buttons — flared when that side's tower opens today. */
  const STAGES_TOWER_SIDE_BTN_IDS = {
    E: 'stageTowerEastBtn',
    W: 'stageTowerWestBtn',
    S: 'stageTowerSouthBtn',
  };
  const LANG_STORAGE_KEY = 'ggen_lang';
  const UI_NOTICE_FLARE_PATH = '/static/images/UI/UI_MapEventEffect_FlareCircleRed.webp';
  const BT_VOTE_DISABLED_GASHA_IDS = new Set(['2504100101', '2604300101']);

  const state = {
    lang: 'EN',
    gameNews: null,
    latestRelease: null,
    whatsNew: null,
    stagesCatalog: null,
    develop: null,
    btVoteLoaded: false,
    btBanners: null,
    btVotePools: null,
    btVoteMine: {},
    btVoteTotals: {},
    kofiNotice: null,
  };

  function readPersistedLang() {
    try {
      const s = localStorage.getItem(LANG_STORAGE_KEY);
      return s && String(s).trim() ? String(s).trim() : '';
    } catch (_) {
      return '';
    }
  }

  function currentLang() {
    if (state.lang) return state.lang;
    const saved = readPersistedLang();
    return saved || 'EN';
  }

  function normalizeGameNewsLangKey(lang) {
    const k = String(lang || 'EN').trim().toUpperCase() || 'EN';
    return k === 'JA' ? 'JP' : k;
  }

  function isBlockedMediaUrl(u) {
    if (!u) return true;
    const s = String(u).trim();
    if (!s) return true;
    const low = s.toLowerCase();
    if (low.startsWith('file:') || low.startsWith('filesystem:') || low.startsWith('chrome-extension:') || low.startsWith('moz-extension:')) return true;
    if (/^[a-zA-Z]:[\\/]/.test(s) || s.startsWith('\\\\')) return true;
    return false;
  }

  function imgUrlPreferCdn(path) {
    if (!path || isBlockedMediaUrl(path)) return '';
    if (typeof global.imgUrl === 'function') {
      const viaApp = global.imgUrl(path);
      return viaApp && !isBlockedMediaUrl(viaApp) ? viaApp : '';
    }
    const cdn = global.__GGEN_IMAGE_CDN__;
    const useCdn = global.__GGEN_GAME_IMAGES_USE_CDN__;
    let out = path;
    if (cdn && useCdn !== false && !isBlockedMediaUrl(cdn) && path.indexOf('/static/') === 0) {
      out = String(cdn) + path.slice('/static'.length);
    }
    return out && !isBlockedMediaUrl(out) ? out : '';
  }

  function escAttr(s) {
    return String(s || '')
      .replace(/&/g, '&amp;')
      .replace(/"/g, '&quot;')
      .replace(/</g, '&lt;');
  }

  function uiNoticeFlareHtml() {
    const src = imgUrlPreferCdn(UI_NOTICE_FLARE_PATH);
    if (!src) return '<span class="ui-notice-flare" aria-hidden="true"></span>';
    return (
      '<span class="ui-notice-flare" aria-hidden="true"><img class="ui-notice-flare-img" src="' +
      escAttr(src) +
      '" alt="" decoding="async" onerror="this.parentElement.style.display=\'none\'"></span>'
    );
  }

  function ensureNoticeFlare(el) {
    if (!el || el.querySelector('.ui-notice-flare')) return;
    el.insertAdjacentHTML('beforeend', uiNoticeFlareHtml());
  }

  function setNotice(el, show) {
    if (!el) return;
    ensureNoticeFlare(el);
    el.classList.toggle('has-ui-notice', !!show);
    el.classList.remove('has-ui-notice--page-visit');
  }

  function setPageVisitNotice(el, show) {
    if (!el) return;
    ensureNoticeFlare(el);
    el.classList.toggle('has-ui-notice', !!show);
    el.classList.toggle('has-ui-notice--page-visit', !!show);
  }

  function readPageVisits() {
    try {
      const row = JSON.parse(localStorage.getItem(PAGE_VISITS_KEY) || '{}');
      return row && typeof row === 'object' ? row : {};
    } catch (_) {
      return {};
    }
  }

  function writePageVisit(pageId, version) {
    try {
      const visits = readPageVisits();
      visits[pageId] = String(version || '1');
      localStorage.setItem(PAGE_VISITS_KEY, JSON.stringify(visits));
    } catch (_) {}
  }

  function pageVisitEntry(pageId) {
    return PAGE_VISIT_NOTICES.find((p) => p.pageId === pageId) || null;
  }

  function pageNeedsVisitNotice(entry) {
    if (!entry) return false;
    return String(readPageVisits()[entry.pageId] || '') !== String(entry.version || '1');
  }

  function pageVisitTargetIds(entry) {
    if (!entry) return [];
    const ids = [];
    if (entry.tabId) ids.push(entry.tabId);
    (entry.extraIds || []).forEach((id) => {
      if (id && ids.indexOf(id) < 0) ids.push(id);
    });
    return ids;
  }

  function bootstrapPageVisitNotices() {
    PAGE_VISIT_NOTICES.forEach((entry) => {
      const show = pageNeedsVisitNotice(entry);
      pageVisitTargetIds(entry).forEach((id) => {
        const el = document.getElementById(id);
        if (!el) return;
        el.classList.add('ui-notice-anchor');
        setPageVisitNotice(el, show);
      });
    });
    // Re-apply stages catalog pulse so e_sim page-visit clear does not wipe it.
    refreshStagesNavNotice();
    syncOverflowHints();
  }

  function refreshSpecialOpsButtonNotices() {
    const needs = pageNeedsVisitNotice(pageVisitEntry('fea_special_ops'));
    /* Flare on card body bottom-right — thumb art blends red into purple SO BG. */
    document.querySelectorAll('.list-grid-card--fea-so .list-grid-card-body').forEach((el) => {
      el.classList.add('ui-notice-anchor');
      setPageVisitNotice(el, needs);
    });
    /* Clear legacy thumb flares if any remain from older markup. */
    document.querySelectorAll('.stage-browse-thumb[data-special-ops="1"]').forEach((el) => {
      setPageVisitNotice(el, false);
    });
    document.querySelectorAll('.fea-special-ops-toggle').forEach((el) => {
      el.classList.add('ui-notice-anchor');
      setPageVisitNotice(el, needs);
    });
  }

  function markPageVisitSeen(pageId) {
    const entry = pageVisitEntry(pageId);
    if (!entry) return;
    writePageVisit(entry.pageId, entry.version);
    pageVisitTargetIds(entry).forEach((id) => {
      setPageVisitNotice(document.getElementById(id), false);
    });
    if (pageId === 'fea_special_ops') {
      document.querySelectorAll(
        '.list-grid-card--fea-so .list-grid-card-body, .stage-browse-thumb[data-special-ops="1"], .fea-special-ops-toggle'
      ).forEach((el) => {
        setPageVisitNotice(el, false);
      });
    }
    refreshStagesNavNotice();
    syncOverflowHints();
    refreshHomeAggregate();
  }

  function hasUnreadPageVisitNotices() {
    return PAGE_VISIT_NOTICES.some(pageNeedsVisitNotice);
  }

  function hasLocalCollectionsOwned() {
    try {
      const raw = localStorage.getItem(COLLECTIONS_OWNED_KEY);
      if (!raw) return false;
      const o = JSON.parse(raw);
      if (!o || typeof o !== 'object') return false;
      const bags = [o.units, o.supporters];
      for (let b = 0; b < bags.length; b++) {
        const bag = bags[b];
        if (!bag || typeof bag !== 'object') continue;
        for (const id in bag) {
          if (!Object.prototype.hasOwnProperty.call(bag, id)) continue;
          const v = parseInt(bag[id], 10);
          if (!Number.isNaN(v) && v >= 0) return true;
        }
      }
      return false;
    } catch (_) {
      return false;
    }
  }

  function collectionsCensusSubmitted() {
    try {
      return localStorage.getItem(COLLECTIONS_CENSUS_SUBMITTED_KEY) === '1';
    } catch (_) {
      return false;
    }
  }

  function collectionsCensusNeedsNotice() {
    return hasLocalCollectionsOwned() && !collectionsCensusSubmitted();
  }

  function updateCollectionsCensusNotice() {
    const show = collectionsCensusNeedsNotice();
    const tab = document.getElementById('navCollectionsTab');
    if (tab) {
      tab.classList.add('ui-notice-anchor');
      setNotice(tab, show);
    }
    const submit = document.getElementById('colCensusSubmit');
    if (submit) {
      submit.classList.add('ui-notice-anchor');
      setNotice(submit, show);
    }
    syncOverflowHints();
  }

  function markCollectionsCensusSubmitted() {
    try {
      localStorage.setItem(COLLECTIONS_CENSUS_SUBMITTED_KEY, '1');
    } catch (_) {}
    updateCollectionsCensusNotice();
    refreshHomeAggregate();
  }

  function syncOverflowHints() {
    if (typeof global.syncNavTabsOverflowHints === 'function') global.syncNavTabsOverflowHints();
  }

  function readSeen(key, lang) {
    const k = normalizeGameNewsLangKey(lang);
    try {
      const all = JSON.parse(localStorage.getItem(key) || '{}');
      const row = all[k] || all[k === 'JP' ? 'JA' : ''];
      return row && typeof row === 'object'
        ? { at: Number(row.at) || 0, fp: String(row.fp || '') }
        : { at: 0, fp: '' };
    } catch (_) {
      return { at: 0, fp: '' };
    }
  }

  function readGlobalSeen(key) {
    try {
      const row = JSON.parse(localStorage.getItem(key) || '{}');
      if (!row || typeof row !== 'object') return { at: 0, fp: '', cats: {} };
      return {
        at: Number(row.at) || 0,
        fp: String(row.fp || ''),
        cats: row.cats && typeof row.cats === 'object' ? row.cats : {},
      };
    } catch (_) {
      return { at: 0, fp: '', cats: {} };
    }
  }

  function writeSeen(key, lang, patch) {
    const k = normalizeGameNewsLangKey(lang);
    try {
      const all = JSON.parse(localStorage.getItem(key) || '{}');
      const prev = all[k] && typeof all[k] === 'object' ? all[k] : {};
      all[k] = {
        at: Number(patch && patch.at != null ? patch.at : prev.at) || 0,
        fp: String(patch && patch.fp != null ? patch.fp : prev.fp || ''),
      };
      localStorage.setItem(key, JSON.stringify(all));
    } catch (_) {}
  }

  function writeGlobalSeen(key, patch) {
    try {
      const prev = JSON.parse(localStorage.getItem(key) || '{}');
      const row = prev && typeof prev === 'object' ? prev : {};
      const next = {
        at: Number(patch && patch.at != null ? patch.at : row.at) || 0,
        fp: String(patch && patch.fp != null ? patch.fp : row.fp || ''),
      };
      if (patch && patch.cats && typeof patch.cats === 'object') next.cats = patch.cats;
      else if (row.cats && typeof row.cats === 'object') next.cats = row.cats;
      localStorage.setItem(key, JSON.stringify(next));
    } catch (_) {}
  }

  function readKofiNoticeSeenVersion() {
    const row = readGlobalSeen(KOFI_NOTICE_SEEN_KEY);
    const v = Number(row.fp);
    return Number.isFinite(v) && v >= 0 ? v : 0;
  }

  function updateKofiNotice(show) {
    const link = document.getElementById('kofiHeaderLink');
    if (!link) return;
    link.classList.add('ui-notice-anchor');
    setNotice(link, show);
  }

  function isKofiNoticeEnabled() {
    return !!(state.kofiNotice && state.kofiNotice.notice_enabled && state.kofiNotice.has_new);
  }

  function notifyKofiPromoNoticeLine() {
    try {
      if (global.KofiDonatePromo && typeof global.KofiDonatePromo.refreshNoticeLine === 'function') {
        global.KofiDonatePromo.refreshNoticeLine();
      }
    } catch (_) {}
  }

  async function bootstrapKofiNotice() {
    const link = document.getElementById('kofiHeaderLink');
    ensureNoticeFlare(link);
    if (link && !link.dataset.kofiNoticeBound) {
      link.dataset.kofiNoticeBound = '1';
      link.addEventListener('click', () => markKofiNoticeSeen());
    }
    const seenVersion = readKofiNoticeSeenVersion();
    try {
      const r = await fetch(
        '/api/kofi/status?last_seen_version=' + encodeURIComponent(String(seenVersion)),
        { credentials: 'same-origin', cache: 'no-store' }
      );
      if (!r.ok) {
        updateKofiNotice(false);
        return;
      }
      const d = await r.json();
      state.kofiNotice = d;
      updateKofiNotice(!!d.has_new);
      notifyKofiPromoNoticeLine();
    } catch (_) {
      updateKofiNotice(false);
    }
  }

  function markKofiNoticeSeen() {
    const version =
      state.kofiNotice && state.kofiNotice.notice_version != null
        ? Math.max(0, Number(state.kofiNotice.notice_version) || 0)
        : readKofiNoticeSeenVersion();
    writeGlobalSeen(KOFI_NOTICE_SEEN_KEY, { fp: String(version), at: Date.now() });
    if (state.kofiNotice) {
      state.kofiNotice = Object.assign({}, state.kofiNotice, { has_new: false });
    }
    updateKofiNotice(false);
    notifyKofiPromoNoticeLine();
  }

  /** @deprecated use markKofiNoticeSeen */
  function markKofiPostSeen() {
    markKofiNoticeSeen();
  }

  /** @deprecated use bootstrapKofiNotice */
  async function bootstrapKofiPost() {
    return bootstrapKofiNotice();
  }

  function updateGameNewsNotice(show) {
    setNotice(document.getElementById('navGameNewsTab'), show);
    const footer = document.querySelector('.site-footer-links a[href="/game-news"]');
    if (footer && !document.getElementById('gameNewsNavCurrent')) {
      setNotice(footer, show);
    }
    syncOverflowHints();
  }

  function updateLatestReleaseNotice(show) {
    setNotice(document.getElementById('navLatestTab'), show);
    syncOverflowHints();
  }

  function updateDevelopNotice(show) {
    const tab = document.getElementById('navDevelopTab');
    if (tab) tab.classList.add('ui-notice-anchor');
    setNotice(tab, show);
    syncOverflowHints();
  }

  function updateWhatsNewNotice(show) {
    document.querySelectorAll('.btn-whats-new').forEach((btn) => setNotice(btn, show));
    syncOverflowHints();
  }

  function stagesCatalogHasNew() {
    return !!(state.stagesCatalog && state.stagesCatalog.has_new);
  }

  function stagesCategoryHasNew(cat) {
    if (!stagesCatalogHasNew()) return false;
    const seen = readGlobalSeen(STAGES_CATALOG_SEEN_KEY);
    const seenCats = seen.cats && typeof seen.cats === 'object' ? seen.cats : {};
    const fps = (state.stagesCatalog && state.stagesCatalog.category_fps) || {};
    const fp = String(fps[cat] || '');
    if (!fp) return false;
    // First visit (no global fp): treat all present categories as new.
    if (!seen.fp) return true;
    return fp !== String(seenCats[cat] || '');
  }

  function refreshStagesNavNotice() {
    const tab = document.getElementById('navStageTab');
    const esimNeeds = pageNeedsVisitNotice(pageVisitEntry('e_simulator'));
    const feaNeeds = pageNeedsVisitNotice(pageVisitEntry('fierce_enemy_assault'));
    const soNeeds = pageNeedsVisitNotice(pageVisitEntry('fea_special_ops'));
    const stagesNew = stagesCatalogHasNew();
    if (tab) {
      tab.classList.add('ui-notice-anchor');
      if (esimNeeds || feaNeeds || soNeeds) setPageVisitNotice(tab, true);
      else setNotice(tab, stagesNew);
    }
    Object.keys(STAGES_CATEGORY_BTN_IDS).forEach((cat) => {
      const el = document.getElementById(STAGES_CATEGORY_BTN_IDS[cat]);
      if (!el) return;
      el.classList.add('ui-notice-anchor');
      ensureNoticeFlare(el);
      setNotice(el, stagesCategoryHasNew(cat));
    });
    const towerNew = stagesCategoryHasNew('tower_stage');
    const towerSides = (state.stagesCatalog && Array.isArray(state.stagesCatalog.tower_sides)
      ? state.stagesCatalog.tower_sides
      : []
    ).map((s) => String(s || '').toUpperCase());
    Object.keys(STAGES_TOWER_SIDE_BTN_IDS).forEach((side) => {
      const el = document.getElementById(STAGES_TOWER_SIDE_BTN_IDS[side]);
      if (!el) return;
      el.classList.add('ui-notice-anchor');
      ensureNoticeFlare(el);
      setNotice(el, towerNew && towerSides.indexOf(side) >= 0);
    });
    // Keep e_sim / FEA / Special Ops page-visit flares on their buttons if still unread.
    const esimBtn = document.getElementById('stageSourceEsimBtn');
    if (esimBtn && pageNeedsVisitNotice(pageVisitEntry('e_simulator'))) {
      setPageVisitNotice(esimBtn, true);
    }
    const feaBtn = document.getElementById('stageSourceFeaBtn');
    if (feaBtn && (feaNeeds || soNeeds)) {
      setPageVisitNotice(feaBtn, true);
    }
    refreshSpecialOpsButtonNotices();
    syncOverflowHints();
  }

  function updateStagesCatalogNotice(show) {
    if (state.stagesCatalog) state.stagesCatalog.has_new = !!show;
    refreshStagesNavNotice();
  }

  function isGameNewsPage() {
    if (document.getElementById('gameNewsNavCurrent')) return true;
    try {
      const p = (location.pathname || '').replace(/\/+$/, '') || '/';
      if (p === '/game-news') return true;
    } catch (_) {}
    const panel = document.getElementById('panel-game_news');
    return !!(panel && panel.classList.contains('active'));
  }

  function updateHomeAggregateNotice(show) {
    const home = document.getElementById('gameNewsNavHome');
    if (home) setNotice(home, show);
    const back = document.querySelector('.back a[href="/"], .wrap a[href="/"]');
    if (back && !home) setNotice(back, show);
  }

  /** Back/home link badge only when main-app nav would also show something unread. */
  function mainAppHasUnreadNotices() {
    return (
      !!(state.gameNews && state.gameNews.has_new) ||
      !!(state.latestRelease && state.latestRelease.has_new) ||
      !!(state.whatsNew && state.whatsNew.has_new) ||
      !!(state.develop && state.develop.has_new) ||
      stagesCatalogHasNew() ||
      btUserNeedsVoteNotice() ||
      hasUnreadPageVisitNotices() ||
      collectionsCensusNeedsNotice()
    );
  }

  function btVoteEnabledForBanner(b) {
    if (!b) return false;
    if (b.vote_enabled === false) return false;
    const gid = String(b.gasha_id || '');
    return gid && gid !== '0' && !BT_VOTE_DISABLED_GASHA_IDS.has(gid);
  }

  function btVoteEnabledBanners() {
    const full = state.btBanners;
    if (full && full.length) return full.filter(btVoteEnabledForBanner);
    return (state.btVotePools || []).filter(btVoteEnabledForBanner);
  }

  function btVoteNoticeBannerIdsKey() {
    return btVoteEnabledBanners()
      .map((b) => String(b.gasha_id || ''))
      .filter(Boolean)
      .sort()
      .join(',');
  }

  function btVoteNoticeClearDismissIfBannersChanged() {
    const ids = btVoteNoticeBannerIdsKey();
    if (!ids) return;
    let prev = '';
    try {
      prev = localStorage.getItem('ggen_bt_vote_notice_off') || '';
    } catch (_) {}
    try {
      const prevIds = localStorage.getItem('ggen_bt_vote_notice_banner_ids') || '';
      if (prevIds && prevIds !== ids) {
        localStorage.removeItem('ggen_bt_vote_notice_off');
      }
      localStorage.setItem('ggen_bt_vote_notice_banner_ids', ids);
    } catch (_) {}
  }

  function btVoteNoticeDismissed() {
    try {
      return localStorage.getItem('ggen_bt_vote_notice_off') === '1';
    } catch (_) {
      return false;
    }
  }

  function btVoteMineList(gid) {
    return state.btVoteMine[gid] || [];
  }

  function btUserHasUnvotedPool() {
    return btVoteEnabledBanners().some((b) => {
      const gid = String(b.gasha_id || '');
      return gid && !btVoteMineList(gid).length;
    });
  }

  function btUserNeedsVoteNotice() {
    btVoteNoticeClearDismissIfBannersChanged();
    if (btVoteNoticeDismissed()) return false;
    if (!state.btVoteLoaded) return false;
    return btUserHasUnvotedPool();
  }

  function updateBtVoteNotices() {
    const show = btUserNeedsVoteNotice();
    setNotice(document.getElementById('navBannerTimelineTab'), show);
    document.querySelectorAll('.bt-vote-mode-btn').forEach((btn) => {
      const anchor = btn.closest('.ui-notice-anchor') || btn;
      setNotice(anchor, show && !(global.S && global.S.btVoteMode));
    });
    syncOverflowHints();
  }

  function refreshHomeAggregate() {
    if (isGameNewsPage()) {
      updateHomeAggregateNotice(false);
      return;
    }
    updateHomeAggregateNotice(mainAppHasUnreadNotices());
  }

  async function bootstrapGameNews() {
    ensureNoticeFlare(document.getElementById('navGameNewsTab'));
    const lang = normalizeGameNewsLangKey(currentLang());
    const seen = readSeen(GAME_NEWS_SEEN_KEY, lang);
    try {
      const r = await fetch(
        '/api/game_news/status?lang=' +
          encodeURIComponent(lang) +
          '&last_seen_at=' +
          encodeURIComponent(String(seen.at || 0)) +
          '&last_seen_fp=' +
          encodeURIComponent(seen.fp || ''),
        { credentials: 'same-origin', cache: 'no-store' }
      );
      if (!r.ok) {
        updateGameNewsNotice(false);
        return;
      }
      const d = await r.json();
      if (isGameNewsPage()) d.has_new = false;
      state.gameNews = d;
      updateGameNewsNotice(!!d.has_new);
      refreshHomeAggregate();
    } catch (_) {
      updateGameNewsNotice(false);
    }
  }

  async function bootstrapLatestRelease() {
    ensureNoticeFlare(document.getElementById('navLatestTab'));
    const seen = readGlobalSeen(LATEST_RELEASE_SEEN_KEY);
    try {
      const r = await fetch(
        '/api/latest_release/status?last_seen_at=' +
          encodeURIComponent(String(seen.at || 0)) +
          '&last_seen_fp=' +
          encodeURIComponent(seen.fp || ''),
        { credentials: 'same-origin', cache: 'no-store' }
      );
      if (!r.ok) {
        updateLatestReleaseNotice(false);
        return;
      }
      const d = await r.json();
      state.latestRelease = d;
      updateLatestReleaseNotice(!!d.has_new);
      refreshHomeAggregate();
    } catch (_) {
      updateLatestReleaseNotice(false);
    }
  }

  async function bootstrapStagesCatalog() {
    ensureNoticeFlare(document.getElementById('navStageTab'));
    const seen = readGlobalSeen(STAGES_CATALOG_SEEN_KEY);
    try {
      const r = await fetch(
        '/api/stages/status?last_seen_fp=' + encodeURIComponent(seen.fp || ''),
        { credentials: 'same-origin', cache: 'no-store' }
      );
      if (!r.ok) {
        state.stagesCatalog = null;
        refreshStagesNavNotice();
        return;
      }
      const d = await r.json();
      state.stagesCatalog = d;
      refreshStagesNavNotice();
      refreshHomeAggregate();
    } catch (_) {
      state.stagesCatalog = null;
      refreshStagesNavNotice();
    }
  }

  async function bootstrapDevelop() {
    const tab = document.getElementById('navDevelopTab');
    if (tab) tab.classList.add('ui-notice-anchor');
    ensureNoticeFlare(tab);
    const seen = readGlobalSeen(DEVELOP_SEEN_KEY);
    try {
      const r = await fetch(
        '/api/develop/status?last_seen_fp=' + encodeURIComponent(seen.fp || ''),
        { credentials: 'same-origin', cache: 'no-store' }
      );
      if (!r.ok) {
        updateDevelopNotice(false);
        return;
      }
      const d = await r.json();
      state.develop = d;
      updateDevelopNotice(!!d.has_new);
      refreshHomeAggregate();
    } catch (_) {
      updateDevelopNotice(false);
    }
  }

  async function markDevelopSeen() {
    try {
      const r = await fetch('/api/develop/status', {
        credentials: 'same-origin',
        cache: 'no-store',
      });
      if (!r.ok) return;
      const d = await r.json();
      writeGlobalSeen(DEVELOP_SEEN_KEY, {
        at: Date.now(),
        fp: String(d.content_fp || ''),
      });
      state.develop = Object.assign({}, d, { has_new: false });
      updateDevelopNotice(false);
      refreshHomeAggregate();
    } catch (_) {}
  }

  async function markStagesCatalogSeen() {
    try {
      const r = await fetch('/api/stages/status', { credentials: 'same-origin', cache: 'no-store' });
      if (!r.ok) return;
      const d = await r.json();
      writeGlobalSeen(STAGES_CATALOG_SEEN_KEY, {
        at: Date.now(),
        fp: String(d.content_fp || ''),
        cats: d.category_fps && typeof d.category_fps === 'object' ? d.category_fps : {},
      });
      state.stagesCatalog = Object.assign({}, d, { has_new: false });
      refreshStagesNavNotice();
      refreshHomeAggregate();
    } catch (_) {}
  }

  async function bootstrapWhatsNew() {
    document.querySelectorAll('.btn-whats-new').forEach(ensureNoticeFlare);
    const seen = readGlobalSeen(WHATS_NEW_SEEN_KEY);
    try {
      const r = await fetch(
        '/api/whats_new/status?last_seen_fp=' + encodeURIComponent(seen.fp || ''),
        { credentials: 'same-origin', cache: 'no-store' }
      );
      if (!r.ok) {
        updateWhatsNewNotice(false);
        return;
      }
      const d = await r.json();
      state.whatsNew = d;
      updateWhatsNewNotice(!!d.has_new);
      refreshHomeAggregate();
    } catch (_) {
      updateWhatsNewNotice(false);
    }
  }

  async function bootstrapBtVotes(lang) {
    ensureNoticeFlare(document.getElementById('navBannerTimelineTab'));
    const lc = lang || currentLang();
    try {
      // Votes + tiny vote_pools meta only — never pull full /api/banner_timeline site-wide.
      const vr = await fetch(
        '/api/banner_timeline/votes?lang=' + encodeURIComponent(lc),
        {
          credentials: 'same-origin',
          cache: 'no-store',
        }
      );
      if (vr && vr.ok) {
        const d = await vr.json();
        state.btVoteTotals = d.totals || {};
        state.btVoteMine = d.mine || {};
        if (Array.isArray(d.vote_pools)) state.btVotePools = d.vote_pools;
      }
      state.btVoteLoaded = true;
    } catch (_) {}
    updateBtVoteNotices();
    refreshHomeAggregate();
  }

  async function markGameNewsSeenForLang(lang) {
    const lc = normalizeGameNewsLangKey(lang);
    try {
      const r = await fetch('/api/game_news/status?lang=' + encodeURIComponent(lc), {
        credentials: 'same-origin',
        cache: 'no-store',
      });
      if (!r.ok) return;
      const d = await r.json();
      writeSeen(GAME_NEWS_SEEN_KEY, lc, {
        at: Number(d.latest_at) || 0,
        fp: String(d.content_fp || d.fingerprint || ''),
      });
      state.gameNews = Object.assign({}, d, { has_new: false });
      updateGameNewsNotice(false);
      refreshHomeAggregate();
    } catch (_) {}
  }

  async function markLatestReleaseSeen() {
    try {
      const r = await fetch('/api/latest_release/status', { credentials: 'same-origin', cache: 'no-store' });
      if (!r.ok) return;
      const d = await r.json();
      writeGlobalSeen(LATEST_RELEASE_SEEN_KEY, {
        at: Number(d.latest_at) || 0,
        fp: String(d.content_fp || ''),
      });
      state.latestRelease = d;
      updateLatestReleaseNotice(false);
      refreshHomeAggregate();
    } catch (_) {}
  }

  async function markWhatsNewSeen() {
    try {
      const r = await fetch('/api/whats_new/status', { credentials: 'same-origin', cache: 'no-store' });
      if (!r.ok) return;
      const d = await r.json();
      writeGlobalSeen(WHATS_NEW_SEEN_KEY, {
        at: Date.now(),
        fp: String(d.content_fp || ''),
      });
      state.whatsNew = d;
      updateWhatsNewNotice(false);
      refreshHomeAggregate();
    } catch (_) {}
  }

  function initRefreshListeners() {
    if (state.refreshInit) return;
    state.refreshInit = true;
    window.addEventListener('pageshow', (ev) => {
      if (ev.persisted) void bootstrapAll();
    });
    window.addEventListener('storage', (ev) => {
      if (
        ev.key === GAME_NEWS_SEEN_KEY ||
        ev.key === WHATS_NEW_SEEN_KEY ||
        ev.key === LATEST_RELEASE_SEEN_KEY ||
        ev.key === STAGES_CATALOG_SEEN_KEY ||
        ev.key === DEVELOP_SEEN_KEY ||
        ev.key === KOFI_NOTICE_SEEN_KEY ||
        ev.key === PAGE_VISITS_KEY ||
        ev.key === COLLECTIONS_OWNED_KEY ||
        ev.key === COLLECTIONS_CENSUS_SUBMITTED_KEY ||
        ev.key === 'ggen_bt_vote_notice_off'
      ) {
        void bootstrapAll();
      }
    });
  }

  async function bootstrapAll(opts) {
    if (opts && opts.lang) state.lang = opts.lang;
    else if (!state.lang || state.lang === 'EN') {
      const saved = readPersistedLang();
      if (saved) state.lang = saved;
    }
    initRefreshListeners();
    if (isGameNewsPage()) {
      await markGameNewsSeenForLang(normalizeGameNewsLangKey(currentLang()));
    }
    await Promise.all([
      bootstrapGameNews(),
      bootstrapLatestRelease(),
      bootstrapWhatsNew(),
      bootstrapStagesCatalog(),
      bootstrapDevelop(),
      bootstrapBtVotes(state.lang),
      bootstrapKofiNotice(),
    ]);
    bootstrapPageVisitNotices();
    updateCollectionsCensusNotice();
    refreshHomeAggregate();
  }

  const api = {
    bootstrapAll,
    bootstrapGameNews,
    bootstrapLatestRelease,
    bootstrapWhatsNew,
    bootstrapStagesCatalog,
    bootstrapDevelop,
    bootstrapBtVotes,
    markGameNewsSeenForLang,
    markLatestReleaseSeen,
    markWhatsNewSeen,
    markStagesCatalogSeen,
    markDevelopSeen,
    markKofiNoticeSeen,
    markKofiPostSeen,
    bootstrapKofiNotice,
    bootstrapKofiPost,
    isKofiNoticeEnabled,
    markPageVisitSeen,
    bootstrapPageVisitNotices,
    refreshStagesNavNotice,
    refreshSpecialOpsButtonNotices,
    updateStagesCatalogNotice,
    updateDevelopNotice,
    updateBtVoteNotices,
    updateCollectionsCensusNotice,
    markCollectionsCensusSubmitted,
    collectionsCensusNeedsNotice,
    uiNoticeFlareHtml,
    ensureNoticeFlare,
    setNotice,
    normalizeGameNewsLangKey,
    readGameNewsSeen: (lang) => readSeen(GAME_NEWS_SEEN_KEY, lang),
    writeGameNewsSeen: (lang, patch) => writeSeen(GAME_NEWS_SEEN_KEY, lang, patch),
    GAME_NEWS_SEEN_KEY,
    WHATS_NEW_SEEN_KEY,
    LATEST_RELEASE_SEEN_KEY,
    STAGES_CATALOG_SEEN_KEY,
    DEVELOP_SEEN_KEY,
    KOFI_NOTICE_SEEN_KEY,
    KOFI_POST_SEEN_KEY: KOFI_NOTICE_SEEN_KEY,
    PAGE_VISITS_KEY,
    PAGE_VISIT_NOTICES,
    setLang(lang) {
      state.lang = lang;
    },
    setBtState(patch) {
      if (!patch) return;
      if (patch.banners) state.btBanners = patch.banners;
      if (patch.votePools) state.btVotePools = patch.votePools;
      if (patch.mine) state.btVoteMine = patch.mine;
      if (patch.totals) state.btVoteTotals = patch.totals;
      if (patch.loaded) state.btVoteLoaded = true;
    },
  };

  global.GgenContentNotices = api;

  // Re-export for game_news_notify.js compatibility
  global.GAME_NEWS_SEEN_KEY = GAME_NEWS_SEEN_KEY;
  global.normalizeGameNewsLangKey = normalizeGameNewsLangKey;
  global.readGameNewsSeenState = (lang) => readSeen(GAME_NEWS_SEEN_KEY, lang);
  global.writeGameNewsSeenState = (lang, patch) => writeSeen(GAME_NEWS_SEEN_KEY, lang, patch);
  global.markGameNewsSeenForLang = markGameNewsSeenForLang;

  if (document.documentElement.dataset.ggenContentNotices !== 'manual') {
    document.addEventListener('DOMContentLoaded', () => {
      void bootstrapAll();
    });
  }
})(window);
