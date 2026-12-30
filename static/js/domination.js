/* Domination browse + Used Formation panel posts (upload or paste). */
(function (global) {
  'use strict';

  var state = {
    data: null,
    lang: null,
    diffId: null,
    stageId: null,
    detail: null,
    mapStageId: null,
    mapPayloads: null,
    mapFetchToken: 0,
    mapExpanded: false,
    form: null,
    pick: null,
    pickerUnit: null,
    pickRun: null,
    holdPick: false,
    pending: [],
    share: null,
    shareEdit: null,
    panelBlob: null,
    panelUrl: null,
    panelConfirm: null,
    panelSlots: [],
    panelSlot: 0,
    panelAuthor: '',
    panelNote: '',
    panelStatus: '',
    panelBusy: '',
    authorName: '',
    authorPosts: null,
    ownedIds: null,
    noteEditId: '',
    noteDraft: '',
    noteBusy: false,
    adminUnlocked: false,
    _pasteBound: false,
    rewards: null,
    rewardLang: null,
    rewardView: null,
  };

  function t(k) {
    return (typeof global.t === 'function' ? global.t(k) : '') || '';
  }
  function esc(s) {
    return typeof global.esc === 'function' ? global.esc(s) : String(s == null ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }
  function imgUrl(path) {
    if (typeof global.imgUrlPreferCdn === 'function') return global.imgUrlPreferCdn(path);
    if (typeof global.imgUrl === 'function') return global.imgUrl(path);
    return path || '';
  }
  function lang() {
    return (global.S && global.S.lang) || 'EN';
  }

  function ensureDom() {
    var panel = document.getElementById('panel-stages');
    if (!panel) return null;
    var wrap = document.getElementById('dominationWrap');
    if (wrap) {
      ensureStageMapChrome(wrap);
      bindStageMapPanelOnce();
      return wrap;
    }
    wrap = document.createElement('div');
    wrap.id = 'dominationWrap';
    wrap.innerHTML = '<div id="dominationRoot" class="dom-root"></div>';
    ensureStageMapChrome(wrap);
    var list = document.getElementById('stageListViewArea');
    if (list && list.parentNode) list.parentNode.insertBefore(wrap, list);
    else panel.appendChild(wrap);
    bindStageMapPanelOnce();
    return wrap;
  }

  function setActive(on) {
    var panel = document.getElementById('panel-stages');
    var wrap = ensureDom();
    if (!on) clearToolbarBack();
    if (panel) panel.classList.toggle('domination-active', !!on);
    if (wrap) wrap.style.display = on ? 'block' : 'none';
  }

  function currentSeason() {
    var seasons = (state.data && state.data.seasons) || [];
    return seasons[0] || null;
  }

  function currentDiff() {
    var season = currentSeason();
    if (!season || !state.diffId) return null;
    var diffs = season.difficulties || [];
    var want = String(state.diffId || '');
    for (var i = 0; i < diffs.length; i++) {
      if (String(diffs[i].id) === want) return diffs[i];
    }
    return null;
  }

  function backLabel() {
    return t('ml_calc_back') || t('gs_back') || 'Back';
  }

  function backBtnHtml() {
    var icon = imgUrl('/static/images/UI/UI_Common_BtnIcon_Back.webp');
    return '<button type="button" class="dom-back" id="domBackBtn">' +
      (icon ? '<img class="dom-back-icon" src="' + esc(icon) + '" alt="" decoding="async">' : '') +
      '<span>' + esc(backLabel()) + '</span></button>';
  }

  function rewardOpenHtml() {
    var icon = imgUrl('/static/images/UI/UI_Home_Menu_Icon_Present.webp');
    var label = (state.data && state.data.labels && state.data.labels.reward_title) || 'Domination Reward Details';
    return '<button type="button" class="dom-reward-open" id="domRewardOpen" aria-label="' + esc(label) + '">' +
      (icon ? '<img class="dom-reward-open-icon" src="' + esc(icon) + '" alt="" decoding="async">' : '') +
      '<span class="dom-reward-open-tip">' + esc(label) + '</span></button>';
  }

  function stagesShareCluster() {
    return document.querySelector('#panel-stages .list-toolbar-right--stages');
  }

  function restoreStagesShare() {
    var cluster = stagesShareCluster();
    var share = document.querySelector('#dominationWrap .browse-share-btn, #dominationRoot .browse-share-btn');
    if (cluster && share && !cluster.contains(share)) cluster.appendChild(share);
  }

  function clearToolbarBack() {
    restoreStagesShare();
    var cluster = stagesShareCluster();
    var stuck = cluster && cluster.querySelector('#domBackBtn');
    if (stuck) stuck.remove();
  }

  function placeBackBesideShare() {
    var back = document.getElementById('domBackBtn');
    var cluster = stagesShareCluster();
    var share = cluster && cluster.querySelector('.browse-share-btn');
    if (!back || !cluster || !share) return;
    cluster.insertBefore(back, share);
  }

  function applySceneBg(path) {
    var main = document.querySelector('main.main-content');
    if (!main) return;
    var url = path ? imgUrl(path) : '';
    if (!url) {
      main.classList.remove('domination-bg-on');
      main.style.removeProperty('--dom-scene-bg');
      return;
    }
    main.style.setProperty('--dom-scene-bg', 'url("' + String(url).replace(/"/g, '') + '")');
    main.classList.add('domination-bg-on');
  }

  function clearSceneBg() {
    applySceneBg('');
  }

  function stageById(id) {
    var season = currentSeason();
    if (!season) return null;
    id = String(id || '');
    var diffs = season.difficulties || [];
    for (var i = 0; i < diffs.length; i++) {
      var stages = diffs[i].stages || [];
      for (var j = 0; j < stages.length; j++) {
        if (String(stages[j].id) === id) return { diff: diffs[i], stage: stages[j] };
        var waves = stages[j].waves || [];
        for (var w = 0; w < waves.length; w++) {
          if (String(waves[w].stage_id) === id) return { diff: diffs[i], stage: stages[j] };
        }
      }
    }
    return null;
  }

  var DOM_CP_ICON = '/static/images/Stages/Domination/UI_Common_Icon_DominationCP_S.webp';

  function cpLabel() {
    return 'CP';
  }

  function requiredLabel() {
    return 'Required';
  }

  function cpHtml(n, stacked) {
    var icon = imgUrl(DOM_CP_ICON);
    var mark = icon
      ? '<img class="dom-cp-icon" src="' + esc(icon) + '" alt="" width="13" height="18" decoding="async">'
      : '';
    var num = String(Number(n || 0));
    if (stacked) {
      return '<span class="dom-cp"><span class="dom-cp-label">' + esc(requiredLabel()) + '</span>' + mark + '<span class="dom-cp-num">' + esc(num) + '</span></span>';
    }
    return '<span class="dom-cp">' + mark + '<span class="dom-cp-text">' + esc(num + ' ' + cpLabel()) + '</span></span>';
  }

  function recCpLabel() {
    return (state.data && state.data.labels && state.data.labels.recommended_cp) || 'Recommended CP';
  }

  function recCpHtml(n) {
    return esc(recCpLabel()) + ' ' + esc(Number(n || 0).toLocaleString());
  }

  function pathFor(stageId) {
    return stageId ? ('/domination/' + encodeURIComponent(stageId)) : '/domination';
  }

  function authorPath(name) {
    return '/domination?author=' + encodeURIComponent(String(name || ''));
  }

  function dropAuthorQuery() {
    try {
      var u = new URL(location.href);
      if (!u.searchParams.has('author')) return;
      u.searchParams.delete('author');
      var qs = u.searchParams.toString();
      history.replaceState(history.state, '', u.pathname + (qs ? '?' + qs : '') + u.hash);
    } catch (_) {}
  }

  function authorFromLocation() {
    try {
      return String(new URLSearchParams(location.search || '').get('author') || '').trim();
    } catch (_) {
      return '';
    }
  }

  function syncPath(stageId, push) {
    try {
      dropAuthorQuery();
      state.authorName = '';
      var p = pathFor(stageId);
      if (typeof global._historyPathNorm === 'function' && global._historyPathNorm(location.pathname || '/') === p && !authorFromLocation()) return;
      if (push && typeof global.pushHistoryToBrowsePath === 'function') global.pushHistoryToBrowsePath(p);
      else if (typeof global.replaceHistoryToBrowsePath === 'function') global.replaceHistoryToBrowsePath(p);
    } catch (_) {}
  }

  function syncAuthorPath(name, push) {
    try {
      dropAuthorQuery();
      var p = authorPath(name);
      if (push && typeof global.pushHistoryToBrowsePath === 'function') global.pushHistoryToBrowsePath(p);
      else if (typeof global.replaceHistoryToBrowsePath === 'function') global.replaceHistoryToBrowsePath(p);
    } catch (_) {}
  }

  var DELETE_STORE = 'ggen_dom_delete_v1';

  function readDeleteTokens() {
    try {
      var raw = localStorage.getItem(DELETE_STORE);
      var data = raw ? JSON.parse(raw) : {};
      return data && typeof data === 'object' ? data : {};
    } catch (_) {
      return {};
    }
  }

  function rememberDeleteToken(id, token) {
    id = String(id || '');
    token = String(token || '');
    if (!id || !token) return;
    var data = readDeleteTokens();
    data[id] = token;
    try { localStorage.setItem(DELETE_STORE, JSON.stringify(data)); } catch (_) {}
  }

  function forgetDeleteToken(id) {
    var data = readDeleteTokens();
    if (!data[id]) return;
    delete data[id];
    try { localStorage.setItem(DELETE_STORE, JSON.stringify(data)); } catch (_) {}
  }

  function deleteTokenFor(id) {
    return String(readDeleteTokens()[String(id || '')] || '');
  }

  function canDeletePost(team) {
    if (!team || !team.id) return false;
    if (deleteTokenFor(team.id)) return true;
    if (team.author && authorTokenFor(team.author)) return true;
    return !!(state.ownedIds && state.ownedIds[String(team.id)]);
  }

  function rememberOwnedIds(list, replace) {
    var ids = replace ? {} : (state.ownedIds && typeof state.ownedIds === 'object' ? state.ownedIds : {});
    (list || []).forEach(function (id) {
      if (id) ids[String(id)] = true;
    });
    state.ownedIds = ids;
  }

  function refreshOwnedPosts(author) {
    author = String(author || '').trim();
    if (!author) return Promise.resolve();
    return fetch('/api/domination/author/owned', {
      method: 'POST',
      credentials: 'same-origin',
      cache: 'no-store',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ author: author, author_token: authorTokenFor(author) }),
    }).then(function (r) { return r.json().then(function (d) { return { ok: r.ok, d: d }; }); })
      .then(function (res) {
        rememberOwnedIds((res.ok && res.d && res.d.ids) || [], true);
      })
      .catch(function () {});
  }

  function refreshOwnedForTeams(teams) {
    var authors = [];
    var seen = {};
    (teams || []).forEach(function (team) {
      var name = team && team.author ? String(team.author).trim() : '';
      var key = authorTokenKey(name);
      if (!name || seen[key]) return;
      seen[key] = true;
      authors.push({ author: name, author_token: authorTokenFor(name) });
    });
    if (!authors.length) {
      state.ownedIds = {};
      return Promise.resolve();
    }
    return fetch('/api/domination/author/owned', {
      method: 'POST',
      credentials: 'same-origin',
      cache: 'no-store',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ authors: authors }),
    }).then(function (r) { return r.json().then(function (d) { return { ok: r.ok, d: d }; }); })
      .then(function (res) {
        rememberOwnedIds((res.ok && res.d && res.d.ids) || [], true);
      })
      .catch(function () {});
  }

  var AUTHOR_STORE = 'ggen_dom_author_v1';

  function readAuthorTokens() {
    try {
      var raw = localStorage.getItem(AUTHOR_STORE);
      var data = raw ? JSON.parse(raw) : {};
      return data && typeof data === 'object' ? data : {};
    } catch (_) {
      return {};
    }
  }

  function authorTokenKey(name) {
    return String(name || '').trim().toLowerCase();
  }

  function rememberAuthorToken(name, token) {
    var key = authorTokenKey(name);
    token = String(token || '');
    if (!key || !token) return;
    var data = readAuthorTokens();
    data[key] = token;
    try { localStorage.setItem(AUTHOR_STORE, JSON.stringify(data)); } catch (_) {}
  }

  function authorTokenFor(name) {
    return String(readAuthorTokens()[authorTokenKey(name)] || '');
  }

  function query() {
    var el = document.getElementById('stageFilter');
    return el ? String(el.value || '').trim().toLowerCase() : '';
  }

  function matches(stage, q) {
    if (!q) return true;
    var blob = [stage.id, stage.name, stage.label, stage.terrain, stage.recommended_cp, stage.consume_cp].join(' ').toLowerCase();
    return blob.indexOf(q) >= 0;
  }

  function thumbHtml(src, alt) {
    var url = imgUrl(src);
    if (!url) return '';
    return '<img src="' + esc(url) + '" alt="' + esc(alt || '') + '" loading="lazy" decoding="async">';
  }

  function diffCardHtml(d) {
    var code = String(d.code || '');
    var html = '<button type="button" class="dom-diff-card dom-diff-card--' + esc(code) + '" data-diff="' + esc(d.id) + '">';
    html += '<span class="dom-diff-orb">';
    if (d.monument) html += thumbHtml(d.monument, '').replace('<img ', '<img class="dom-diff-monument" ');
    if (d.portrait) html += thumbHtml(d.portrait, d.name).replace('<img ', '<img class="dom-diff-unit" ');
    html += '</span><span class="dom-diff-plate">' + esc(d.name) + '</span></button>';
    return html;
  }

  var MEDAL_SRC = '/static/images/UI/UI_Stage_Icon_BattleValuation_Normal_Enable.webp';

  function medalsHtml() {
    var src = imgUrl(MEDAL_SRC);
    var html = '<span class="dom-medals" aria-label="3">';
    for (var i = 0; i < 3; i++) {
      html += '<img src="' + esc(src) + '" alt="" width="18" height="18" decoding="async">';
    }
    return html + '</span>';
  }

  function evalListHtml(stage) {
    var evals = (stage && stage.evaluations) || [];
    if (!evals.length) return '';
    var src = imgUrl(MEDAL_SRC);
    var html = '<ul class="dom-eval">';
    evals.forEach(function (ev) {
      html += '<li><img class="dom-eval-medal" src="' + esc(src) + '" alt="" width="18" height="18" decoding="async"><span>' + esc((ev && ev.text) || '') + '</span></li>';
    });
    return html + '</ul>';
  }

  var cpCache = {};

  function cpNum(n) {
    var v = Number(n) || 0;
    return v > 0 ? v.toLocaleString() : '—';
  }

  function glanceSideHtml(cp, cpAttr) {
    var label = t('panel_v_total_cp') || 'Total CP';
    return '<div class="dom-glance-side">' + medalsHtml() +
      '<div class="dom-glance-cp"><span class="dom-glance-cp-label">' + esc(label) + '</span>' +
      '<span class="dom-glance-cp-num"' + (cpAttr ? ' ' + cpAttr : '') + '>' + esc(cpNum(cp)) + '</span></div></div>';
  }

  function fusedKey(uid, cid, lb, sid, slb) {
    return [uid || '', cid || '', lb || 0, sid || '', slb || 0].join('|');
  }

  function fetchFusedCp(uid, cid, lb, sid, slb) {
    uid = String(uid || '');
    cid = String(cid || '');
    if (!uid || !cid) return Promise.resolve(0);
    lb = Math.max(0, Math.min(3, Number(lb) || 0));
    var key = fusedKey(uid, cid, lb, sid, slb);
    if (cpCache[key] != null) return Promise.resolve(cpCache[key]);
    var q = 'c=' + encodeURIComponent(cid) + '&lb=' + encodeURIComponent(lb);
    if (sid) {
      q += '&sid=' + encodeURIComponent(sid) + '&slb=' + encodeURIComponent(Math.max(0, Math.min(3, Number(slb) || 0))) + '&slv=100';
    }
    return fetch('/api/panel/f/' + encodeURIComponent(uid) + '?' + q, { credentials: 'same-origin' }).then(function (r) {
      if (!r.ok) return 0;
      return r.json().then(function (d) {
        var n = Number(d && d.f) || 0;
        cpCache[key] = n;
        return n;
      });
    }).catch(function () { return 0; });
  }

  function firstSupp(list) {
    var row = list && list[0];
    if (!row) return { id: '', lb: 3 };
    if (row.id) return { id: String(row.id), lb: row.lb != null ? row.lb : 3 };
    return { id: '', lb: 3 };
  }

  function addSlotJobs(jobs, slots, supp) {
    (slots || []).forEach(function (slot) {
      var uid = slot && (slot.unit_id || (slot.unit && slot.unit.id));
      var cid = slot && (slot.character_id || (slot.character && slot.character.id));
      if (!uid || !cid) return;
      var lb = slot.unit_lb != null ? slot.unit_lb : (slot.unit && slot.unit.lb);
      jobs.push(fetchFusedCp(uid, cid, lb, supp.id, supp.lb));
    });
  }

  function formationCpJobs(source, hq) {
    var jobs = [];
    if (hq) {
      addSlotJobs(jobs, source.squad1, firstSupp(source.main_supporters));
      addSlotJobs(jobs, source.squad2, firstSupp(source.sub_supporters));
    } else {
      addSlotJobs(jobs, source.squad1, firstSupp(source.supporters));
    }
    return jobs;
  }

  function sumJobs(jobs) {
    if (!jobs.length) return Promise.resolve(0);
    return Promise.all(jobs).then(function (nums) {
      var total = 0;
      for (var i = 0; i < nums.length; i++) total += Number(nums[i]) || 0;
      return total;
    });
  }

  function paintCp(sel, total) {
    document.querySelectorAll(sel).forEach(function (el) {
      el.textContent = cpNum(total);
    });
  }

  function formationLabel() {
    var labels = (state.data && state.data.labels) || {};
    return labels.formation_list || 'Formation List';
  }

  function formationStageLabel() {
    var labels = (state.data && state.data.labels) || {};
    return labels.formation_list_by_stage || 'Per Stage';
  }

  function stageNumberOf(stage) {
    var m = String((stage && stage.name) || '').match(/(\d{1,2})\s*$/);
    return m ? Number(m[1]) : 0;
  }

  function outpostByNumber(diff, n) {
    var stages = ((diff && diff.stages) || []).filter(function (st) { return st.kind !== 'hq'; });
    for (var i = 0; i < stages.length; i++) {
      if (stageNumberOf(stages[i]) === Number(n)) return stages[i];
    }
    return null;
  }

  function ensurePanelReader() {
    if (global.GgenDominationPanel) return Promise.resolve(global.GgenDominationPanel);
    if (state._panelP) return state._panelP;
    state._panelP = new Promise(function (resolve, reject) {
      var s = document.createElement('script');
      var cur = document.querySelector('script[src*="domination.js"]');
      var v = '';
      if (cur && cur.src && cur.src.indexOf('v=') >= 0) v = cur.src.slice(cur.src.indexOf('v='));
      s.src = '/static/js/domination_panel.js' + (v ? ('?' + v) : '');
      s.async = true;
      s.onload = function () {
        if (global.GgenDominationPanel) resolve(global.GgenDominationPanel);
        else reject(new Error('panel_script'));
      };
      s.onerror = function () {
        state._panelP = null;
        reject(new Error('panel_script'));
      };
      document.body.appendChild(s);
    });
    return state._panelP;
  }

  function ensureFormationReader() {
    if (global.GgenDominationFormation) return Promise.resolve(global.GgenDominationFormation);
    if (state._formationP) return state._formationP;
    state._formationP = new Promise(function (resolve, reject) {
      var s = document.createElement('script');
      var cur = document.querySelector('script[src*="domination.js"]');
      var v = '';
      if (cur && cur.src && cur.src.indexOf('v=') >= 0) v = cur.src.slice(cur.src.indexOf('v='));
      s.src = '/static/js/domination_formation.js' + (v ? ('?' + v) : '');
      s.async = true;
      s.onload = function () {
        if (global.GgenDominationFormation) resolve(global.GgenDominationFormation);
        else reject(new Error('formation_missing'));
      };
      s.onerror = function () {
        state._formationP = null;
        reject(new Error('formation_script'));
      };
      document.body.appendChild(s);
    });
    return state._formationP;
  }

  function shareRowComplete(row) {
    if (!row || !row.form) return false;
    var slots = row.form.squad1 || [];
    if (!slots.length) return false;
    for (var i = 0; i < slots.length; i++) {
      if (!slots[i].unit_id || !slots[i].character_id) return false;
    }
    var supp = row.form.supporters && row.form.supporters[0];
    return !!(supp && supp.id);
  }

  function applyShareCard(card, diff) {
    var stage = outpostByNumber(diff, card.stageNo);
    if (!stage) return;
    var form = emptyForm(stage);
    form.medals = 3;
    var i;
    for (i = 0; i < form.squad1.length; i++) {
      var unit = card.units && card.units[i];
      var ch = card.chars && card.chars[i];
      if (unit && unit.row) {
        form.squad1[i].unit_id = String(unit.id);
        form.squad1[i].unitData = unit.row;
        form.squad1[i].unit_lb = clampLb(card.unitLbs && card.unitLbs[i], unitLbMax(unit.row));
      }
      if (ch && ch.row) {
        form.squad1[i].character_id = String(ch.id);
        form.squad1[i].charData = ch.row;
      }
    }
    if (card.supporter) {
      form.supporters[0] = { id: String(card.supporter.id), lb: clampLb(card.supporterLb, 3), data: card.supporter };
    }
    var share = state.share;
    var prev = share.rows[stage.id];
    if (prev && prev.form) {
      for (i = 0; i < form.squad1.length; i++) {
        if (!form.squad1[i].unit_id && prev.form.squad1[i] && prev.form.squad1[i].unit_id) {
          form.squad1[i].unit_id = prev.form.squad1[i].unit_id;
          form.squad1[i].unitData = prev.form.squad1[i].unitData;
          form.squad1[i].unit_lb = prev.form.squad1[i].unit_lb;
        }
        if (!form.squad1[i].character_id && prev.form.squad1[i] && prev.form.squad1[i].character_id) {
          form.squad1[i].character_id = prev.form.squad1[i].character_id;
          form.squad1[i].charData = prev.form.squad1[i].charData;
        }
      }
      if (!(form.supporters[0] && form.supporters[0].id) && prev.form.supporters[0] && prev.form.supporters[0].id) {
        form.supporters[0] = prev.form.supporters[0];
      }
    }
    share.rows[stage.id] = { stage: stage, form: form, medals: 3 };
  }

  function renderShare() {
    clearToolbarBack();
    var root = document.getElementById('dominationRoot');
    var diff = currentDiff();
    var season = currentSeason();
    if (!root || !diff || !state.share) {
      renderBrowse();
      return;
    }
    applySceneBg(diff.bg || (season && season.bg));
    var html = backBtnHtml();
    html += '<div class="dom-share">';
    html += '<div class="dom-section-title">' + esc(formationLabel()) + ' · ' + esc(formationStageLabel()) + '</div>';
    html += '<label class="dom-share-file"><input type="file" id="domShareFiles" accept="image/*" multiple></label>';
    html += '<div class="dom-status" id="domShareStatus">' + esc(state.share.status || '') + '</div>';
    html += '<label>Name</label><input type="text" id="domShareAuthor" maxlength="24" value="' + esc(state.share.author || '') + '" autocomplete="nickname">';
    var ids = Object.keys(state.share.rows);
    ids.sort(function (a, b) { return stageNumberOf(state.share.rows[a].stage) - stageNumberOf(state.share.rows[b].stage); });
    ids.forEach(function (id) {
      var row = state.share.rows[id];
      html += '<button type="button" class="dom-share-row" data-share-stage="' + esc(id) + '">';
      html += '<div class="dom-team-author">' + esc(row.stage.name) + '</div>';
      html += glanceLineFromForm(row.form, 'data-dom-share-cp="' + esc(id) + '"');
      html += '</button>';
    });
    html += '<button type="button" class="dom-submit" id="domSharePost">Post team</button>';
    html += '</div>';
    root.innerHTML = html;
    placeBackBesideShare();
    var back = document.getElementById('domBackBtn');
    if (back) back.addEventListener('click', function () {
      state.share = null;
      state.shareEdit = null;
      renderBrowse();
    });
    var input = document.getElementById('domShareFiles');
    if (input) input.addEventListener('change', function () {
      readShareFiles(input.files);
    });
    var author = document.getElementById('domShareAuthor');
    if (author) author.addEventListener('input', function () {
      if (state.share) state.share.author = author.value;
    });
    root.querySelectorAll('[data-share-stage]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        openShareStage(btn.getAttribute('data-share-stage'));
      });
    });
    var post = document.getElementById('domSharePost');
    if (post) post.addEventListener('click', submitShare);
    refreshShareCp();
  }

  function glanceLineFromForm(form, cpAttr) {
    var pairs = (form.squad1 || []).map(function (slot) {
      return {
        unit: slot.unitData,
        character: slot.charData,
        unit_id: slot.unit_id,
        character_id: slot.character_id,
        unit_lb: slot.unit_lb,
      };
    });
    return glanceLineHtml(pairs, form.supporters || [], { side: true, cp: 0, cpAttr: cpAttr || '' });
  }

  function refreshShareCp() {
    var share = state.share;
    if (!share) return;
    Object.keys(share.rows).forEach(function (id) {
      var row = share.rows[id];
      if (!row || !row.form) return;
      sumJobs(formationCpJobs(row.form, false)).then(function (total) {
        if (state.share !== share) return;
        paintCp('[data-dom-share-cp="' + id + '"]', total);
      });
    });
  }

  function readShareFiles(files) {
    if (!state.share || !files || !files.length) return;
    var diff = currentDiff();
    state.share.status = '…';
    renderShare();
    ensureFormationReader().then(function (api) {
      return api.readFiles(files, {
        lang: lang(),
        onProgress: function (done, total) {
          if (!state.share) return;
          state.share.status = String(done) + '/' + String(total);
          var el = document.getElementById('domShareStatus');
          if (el) el.textContent = state.share.status;
        },
      });
    }).then(function (cards) {
      if (!state.share) return;
      (cards || []).forEach(function (card) { applyShareCard(card, diff); });
      state.share.status = String(Object.keys(state.share.rows).length);
      renderShare();
    }).catch(function (e) {
      if (!state.share) return;
      state.share.status = String(e && e.message || e);
      renderShare();
    });
  }

  function openShareStage(stageId) {
    var row = state.share && state.share.rows[stageId];
    if (!row) return;
    state.shareEdit = String(stageId);
    state.stageId = String(stageId);
    state.form = row.form;
    state.form.author = state.share.author || '';
    state.detail = { stage: row.stage, teams: [] };
    renderDetail();
  }

  function submitShare() {
    var share = state.share;
    var status = document.getElementById('domShareStatus');
    var authorEl = document.getElementById('domShareAuthor');
    if (!share) return;
    share.author = authorEl ? authorEl.value : share.author;
    var teams = [];
    Object.keys(share.rows).forEach(function (id) {
      var row = share.rows[id];
      if (!shareRowComplete(row)) return;
      teams.push({
        stage_id: row.stage.id,
        medals: 3,
        squad1: (row.form.squad1 || []).map(function (s) {
          return { unit_id: s.unit_id, character_id: s.character_id || '', unit_lb: clampLb(s.unit_lb, unitLbMax(s.unitData)) };
        }),
        supporters: (row.form.supporters || []).filter(function (s) { return s && s.id; }).map(function (s) {
          return { id: s.id, lb: clampLb(s.lb, 3) };
        }),
      });
    });
    if (!teams.length) {
      if (status) status.textContent = 'squad_required';
      return;
    }
    if (status) status.textContent = '…';
    fetch('/api/domination/teams?lang=' + encodeURIComponent(lang()), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ author: share.author, note: '', teams: teams }),
    }).then(function (r) { return r.json().then(function (d) { return { ok: r.ok, d: d }; }); })
      .then(function (res) {
        if (!res.ok) {
          if (status) status.textContent = (res.d && res.d.error) || 'error';
          return;
        }
        state.share = null;
        state.shareEdit = null;
        renderBrowse();
      })
      .catch(function (e) {
        if (status) status.textContent = String(e && e.message || e);
      });
  }

  function rewardLabels() {
    return (state.rewards && state.rewards.labels) || {};
  }

  function medalIconHtml() {
    return '<img class="dom-reward-medal" src="' + esc(imgUrl(MEDAL_SRC)) + '" alt="" width="18" height="18" decoding="async">';
  }

  function catalogDiff(diffId) {
    var season = currentSeason();
    var diffs = (season && season.difficulties) || [];
    for (var i = 0; i < diffs.length; i++) {
      if (String(diffs[i].id) === String(diffId)) return diffs[i];
    }
    return null;
  }

  function rewardDiffCardHtml(d, active) {
    var full = catalogDiff(d.id) || d;
    var html = diffCardHtml(full).replace('data-diff="', 'data-reward-diff="');
    if (active) html = html.replace('dom-diff-card ', 'dom-diff-card active ');
    return html;
  }

  function rewardItemHtml(rows) {
    if (!rows || !rows.length) return '<div class="dom-empty">' + esc(t('none') || '') + '</div>';
    return '<div class="dom-reward-items">' + rows.map(function (r) {
      var icon = r && (r.thumb || r.icon) ? imgUrl(r.thumb || r.icon) : '';
      var qty = Number(r && r.count) || 0;
      return '<div class="dom-reward-item">' +
        (icon ? '<img src="' + esc(icon) + '" alt="" width="36" height="36" decoding="async">' : '') +
        '<span class="dom-reward-name">' + esc((r && r.name) || '') + '</span>' +
        (qty > 1 ? '<span class="dom-reward-qty">×' + esc(String(qty)) + '</span>' : '') +
        '</div>';
    }).join('') + '</div>';
  }

  function openRewards() {
    var want = lang();
    var ready = state.rewards && state.rewardLang === want
      ? Promise.resolve(state.rewards)
      : fetch('/api/domination/rewards?lang=' + encodeURIComponent(want)).then(function (r) { return r.json(); }).then(function (d) {
        state.rewards = d;
        state.rewardLang = want;
        return d;
      });
    state.rewardView = { diffId: state.diffId || '', tab: 'area' };
    return ready.then(function () { renderRewards(); }).catch(function (e) {
      var root = document.getElementById('dominationRoot');
      if (root) root.innerHTML = '<div class="dom-empty">' + esc(String(e && e.message || e)) + '</div>';
    });
  }

  function renderRewards() {
    clearToolbarBack();
    var root = document.getElementById('dominationRoot');
    var season = currentSeason();
    var data = state.rewards;
    if (!root || !season || !data || !state.rewardView) {
      state.rewardView = null;
      renderBrowse();
      return;
    }
    var labels = rewardLabels();
    var diffs = data.difficulties || [];
    var diffId = state.rewardView.diffId || (diffs[0] && diffs[0].id) || '';
    var diff = null;
    for (var i = 0; i < diffs.length; i++) {
      if (String(diffs[i].id) === String(diffId)) diff = diffs[i];
    }
    if (!diff && diffs.length) {
      diff = diffs[0];
      diffId = diff.id;
    }
    state.rewardView.diffId = diffId;
    var tab = state.rewardView.tab === 'season' ? 'season' : 'area';
    var scene = catalogDiff(diffId) || currentDiff();
    applySceneBg((scene && scene.bg) || season.bg);
    var html = backBtnHtml();
    html += '<div class="dom-rewards">';
    html += '<div class="dom-section-title">' + esc(labels.reward_title || '') + '</div>';
    html += '<div class="dom-diff-cards dom-diff-cards--compact dom-reward-diffs">';
    diffs.forEach(function (d) {
      html += rewardDiffCardHtml(d, String(d.id) === String(diffId));
    });
    html += '</div>';
    html += '<div class="dom-reward-tabs">';
    html += '<button type="button" class="dom-diff-btn' + (tab === 'area' ? ' active' : '') + '" data-reward-tab="area">' + esc(labels.reward_tab_area || '') + '</button>';
    html += '<button type="button" class="dom-diff-btn' + (tab === 'season' ? ' active' : '') + '" data-reward-tab="season">' + esc(labels.reward_tab_season || '') + '</button>';
    html += '</div>';
    if (tab === 'season') {
      html += '<div class="dom-reward-max"><p class="dom-reward-msg">' + esc(labels.reward_season_message || '') + '</p><div class="dom-reward-tools" id="domRewardTools"></div></div>';
      html += '<div class="dom-reward-list">';
      (data.season || []).forEach(function (row) {
        var clear = String(labels.reward_season_clear || '{0}').replace('{0}', row.name || '');
        html += '<div class="dom-reward-block"><div class="dom-reward-head">' + esc(clear) + '</div>';
        html += rewardItemHtml(row.rewards);
        html += '</div>';
      });
      html += '</div>';
      if (!(data.season || []).length) html += '<div class="dom-empty">' + esc(t('none') || '') + '</div>';
    } else {
      html += '<p class="dom-reward-msg">' + esc(labels.reward_area_message || '') + '</p>';
      html += '<div class="dom-reward-max"><span>' + esc(labels.reward_area_label || '') + '</span>' + medalIconHtml() + '<strong>' + esc(String((diff && diff.max_score) || 0)) + '</strong><div class="dom-reward-tools" id="domRewardTools"></div></div>';
      html += '<div class="dom-reward-list">';
      ((diff && diff.area) || []).forEach(function (row) {
        html += '<div class="dom-reward-block"><div class="dom-reward-head"><span>' + esc(labels.reward_score || '') + '</span>' + medalIconHtml() + '<strong>' + esc(String(row.score)) + '</strong></div>';
        html += rewardItemHtml(row.rewards);
        html += '</div>';
      });
      html += '</div>';
      html += '<p class="dom-reward-note">' + esc(labels.reward_area_desc || '') + '</p>';
    }
    html += '<button type="button" class="dom-submit" id="domRewardClose">' + esc(t('gacha_close') || 'Close') + '</button>';
    html += '</div>';
    root.innerHTML = html;
    var tools = document.getElementById('domRewardTools');
    var backBtn = document.getElementById('domBackBtn');
    var shareBtn = stagesShareCluster() && stagesShareCluster().querySelector('.browse-share-btn');
    if (tools && backBtn) tools.appendChild(backBtn);
    if (tools && shareBtn) tools.appendChild(shareBtn);
    function closeRewards() {
      state.rewardView = null;
      renderBrowse();
    }
    var back = document.getElementById('domBackBtn');
    if (back) back.addEventListener('click', closeRewards);
    var closeBtn = document.getElementById('domRewardClose');
    if (closeBtn) closeBtn.addEventListener('click', closeRewards);
    root.querySelectorAll('[data-reward-diff]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        state.rewardView.diffId = btn.getAttribute('data-reward-diff');
        renderRewards();
      });
    });
    root.querySelectorAll('[data-reward-tab]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        state.rewardView.tab = btn.getAttribute('data-reward-tab');
        renderRewards();
      });
    });
  }

  function renderBrowse() {
    clearToolbarBack();
    parkStageMapPanel();
    clearStageMapSurface();
    if (state.rewardView) {
      renderRewards();
      return;
    }
    var root = document.getElementById('dominationRoot');
    var season = currentSeason();
    if (!root || !season) {
      if (root) root.innerHTML = '<div class="dom-empty">' + esc(t('empty_stage') || 'No stages found') + '</div>';
      applySceneBg(season && season.bg);
      return;
    }
    var diff = currentDiff();
    var html = '<div class="dom-hero">';
    if (season.banner) {
      html += thumbHtml(season.banner, season.title).replace('<img ', '<img class="dom-hero-banner" width="630" height="240" ');
    }
    html += '<div class="dom-hero-body">';
    html += '<div><h2 class="dom-hero-title dom-hero-title--season">' + esc(season.title || state.data.mode_name) + '</h2>';
    html += '<p class="dom-hero-sub dom-hero-sub--season">' + esc(state.data.base_name) + ' · ' + esc(state.data.hq_name) + '</p></div>';
    html += rewardOpenHtml();
    html += '</div></div>';
    if (!diff) {
      applySceneBg(season.bg);
      html += '<div class="dom-diff-cards">';
      (season.difficulties || []).forEach(function (d) { html += diffCardHtml(d); });
      html += '</div>';
      root.innerHTML = html;
      var rewardOpenTop = document.getElementById('domRewardOpen');
      if (rewardOpenTop) rewardOpenTop.addEventListener('click', function () { openRewards(); });
      root.querySelectorAll('[data-diff]').forEach(function (btn) {
        btn.addEventListener('click', function () {
          state.diffId = btn.getAttribute('data-diff');
          state.stageId = null;
          syncPath('', false);
          renderBrowse();
        });
      });
      var topCount = document.getElementById('stageToolbarCount');
      if (topCount) topCount.innerHTML = '<span class="result-count-num">' + ((season.difficulties || []).length) + '</span> ' + esc(t('col_stage_diff') || '');
      return;
    }
    if (state.share) {
      renderShare();
      return;
    }
    applySceneBg(diff.bg || season.bg);
    var q = query();
    var stages = ((diff && diff.stages) || []).filter(function (st) { return matches(st, q); });
    html += backBtnHtml();
    html += '<div class="dom-diff-cards dom-diff-cards--compact">';
    (season.difficulties || []).forEach(function (d) {
      html += diffCardHtml(d).replace('dom-diff-card ', 'dom-diff-card ' + (d.id === diff.id ? 'active ' : ''));
    });
    html += '</div>';
    var outposts = stages.filter(function (s) { return s.kind !== 'hq'; });
    var hqs = stages.filter(function (s) { return s.kind === 'hq'; });
    html += '<div class="dom-section-title">' + esc(state.data.base_name) + '</div><div class="dom-grid">';
    outposts.forEach(function (st) { html += cardHtml(st); });
    html += '</div>';
    if (hqs.length) {
      html += '<div class="dom-section-title">' + esc(state.data.hq_name) + '</div><div class="dom-grid">';
      hqs.forEach(function (st) { html += cardHtml(st); });
      html += '</div>';
    }
    refreshShotCounts();
    if (!stages.length) html += '<div class="dom-empty">' + esc(t('empty_stage') || 'No stages found') + '</div>';
    root.innerHTML = html;
    placeBackBesideShare();
    var back = document.getElementById('domBackBtn');
    if (back) back.addEventListener('click', function () {
      state.diffId = null;
      state.stageId = null;
      syncPath('', false);
      renderBrowse();
    });
    root.querySelectorAll('[data-diff]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        state.diffId = btn.getAttribute('data-diff');
        state.stageId = null;
        syncPath('', false);
        renderBrowse();
      });
    });
    root.querySelectorAll('[data-stage]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        openStage(btn.getAttribute('data-stage'), true);
      });
    });
    var rewardOpen = document.getElementById('domRewardOpen');
    if (rewardOpen) rewardOpen.addEventListener('click', function () { openRewards(); });
    var count = document.getElementById('stageToolbarCount');
    if (count) count.innerHTML = '<span class="result-count-num">' + stages.length + '</span> ' + esc(t('count_stage') || '');
  }

  function shotCount(st) {
    var map = (state.data && state.data.screenshot_counts) || {};
    var n = Number(map[st && st.id] || 0);
    return isFinite(n) && n > 0 ? Math.floor(n) : 0;
  }

  function shotBadgeHtml(n) {
    if (!n) return '';
    return '<span class="dom-card-shots"><img class="dom-shot-icon" src="' + esc(likeIconUrl()) + '" alt="">' +
      '<span class="dom-card-shots-n">' + esc(String(n)) + '</span></span>';
  }

  function cardHtml(st) {
    var n = shotCount(st);
    return '<button type="button" class="dom-card" data-stage="' + esc(st.id) + '">' +
      thumbHtml(st.thumb, st.name) +
      '<div class="dom-card-body' + (n ? ' has-shots' : '') + '">' +
      '<div class="dom-card-head"><div class="dom-card-name">' + esc(st.name) + '</div>' + shotBadgeHtml(n) + '</div>' +
      '<div class="dom-card-meta">' + esc(st.label || '') + '</div>' +
      '<div class="dom-card-meta dom-card-rec">' + recCpHtml(st.recommended_cp) + '</div>' +
      '<div class="dom-card-meta dom-card-cp">' + cpHtml(st.consume_cp, true) + '</div></div></button>';
  }

  function paintShotBadges() {
    var root = document.getElementById('dominationRoot');
    if (!root) return;
    root.querySelectorAll('.dom-card[data-stage]').forEach(function (card) {
      var body = card.querySelector('.dom-card-body');
      var head = card.querySelector('.dom-card-head');
      if (!body || !head) return;
      var n = shotCount({ id: card.getAttribute('data-stage') });
      var badge = head.querySelector('.dom-card-shots');
      body.classList.toggle('has-shots', !!n);
      if (!n) {
        if (badge) badge.remove();
        return;
      }
      if (!badge) {
        head.insertAdjacentHTML('beforeend', shotBadgeHtml(n));
        return;
      }
      var num = badge.querySelector('.dom-card-shots-n');
      if (num) num.textContent = String(n);
    });
  }

  var shotCountsInflight = false;

  function refreshShotCounts() {
    var wantLang = lang();
    if (shotCountsInflight) return;
    shotCountsInflight = true;
    fetch('/api/domination?lang=' + encodeURIComponent(wantLang), { cache: 'no-store' })
      .then(function (r) { return r.json(); })
      .then(function (d) {
        shotCountsInflight = false;
        if (!d || !state.data || state.lang !== wantLang) return;
        state.data.screenshot_counts = d.screenshot_counts || {};
        if (!state.stageId) paintShotBadges();
      })
      .catch(function () { shotCountsInflight = false; });
  }

  var LONG_BASE = {
    UR: '/static/images/UI/UI_Common_Tmb_Long_UR_Base.webp',
    SSR: '/static/images/UI/UI_Common_Tmb_Long_SSR_Base.webp',
    SR: '/static/images/UI/UI_Common_Tmb_Long_SR_Base.webp',
    R: '/static/images/UI/UI_Common_Tmb_Long_R_Base.webp',
    N: '/static/images/UI/UI_Common_Tmb_Long_N_Base.webp',
  };

  function emptySlot() {
    return { unit_id: '', character_id: '', unit_lb: 3, character_lb: 3, unitData: null, charData: null };
  }

  function clampLb(val, maxT) {
    var n = val == null || val === '' ? 3 : (val | 0);
    if (n < 0) n = 0;
    var cap = maxT == null ? 3 : (maxT | 0);
    if (cap < 0) cap = 0;
    if (n > cap) n = cap;
    return n;
  }

  function unitLbMax(data) {
    if (data && Array.isArray(data.lb_data) && data.lb_data.length > 1) return data.lb_data.length - 1;
    return 3;
  }

  function lbLabel() {
    return t('mls_limit_break') || t('supp_lb_tier') || 'LB';
  }

  function lbPips(tier) {
    if (typeof global.cmpLbPipsAtTier === 'function' && typeof global.cmpLbPipsRow === 'function') {
      var pip = global.cmpLbPipsAtTier(tier);
      return global.cmpLbPipsRow(pip[0], pip[1], pip[2]);
    }
    return esc(String(tier));
  }

  function lbCtrlHtml(kindLabel, tier, maxT, attrs, interactive) {
    var cap = maxT == null ? 3 : (maxT | 0);
    var cur = clampLb(tier, cap);
    var label = lbLabel();
    if (!interactive) {
      return '<div class="dom-lb" title="' + esc(label) + '"><span class="dom-lb-kind">' + esc(kindLabel) + '</span>' +
        '<div class="cmp-lb-summary tb-slot-lb-summary">' + lbPips(cur) + '</div></div>';
    }
    var menu = '';
    for (var ti = 0; ti <= cap; ti++) {
      menu += '<button type="button" class="cmp-lb-opt' + (ti === cur ? ' is-active' : '') + '" data-dom-lb="' + esc(attrs) +
        '" data-lb="' + ti + '" role="option" aria-selected="' + (ti === cur ? 'true' : 'false') + '" aria-label="' +
        esc(label + ' ' + ti) + '">' + lbPips(ti) + '</button>';
    }
    return '<div class="dom-lb tb-slot-lb-outside"><span class="dom-lb-kind">' + esc(kindLabel) + '</span>' +
      '<details class="cmp-lb-details tb-slot-lb-details"><summary class="cmp-lb-summary tb-slot-lb-summary" title="' +
      esc(label) + '" aria-label="' + esc(label) + '">' + lbPips(cur) + '</summary><div class="cmp-lb-menu" role="listbox" aria-label="' +
      esc(label) + '">' + menu + '</div></details></div>';
  }

  function emptyForm(stage) {
    var n = Number(stage.sortie_count || 5) || 5;
    var n2 = Number(stage.squad2_count || 0) || 0;
    function slots(c) {
      var arr = [];
      for (var i = 0; i < c; i++) arr.push(emptySlot());
      return arr;
    }
    function supps(c) {
      var arr = [];
      for (var i = 0; i < c; i++) arr.push({ id: '', lb: 3, data: null });
      return arr;
    }
    return {
      author: '',
      note: '',
      squad1: slots(n),
      squad2: stage.kind === 'hq' ? slots(n2 || n) : [],
      supporters: stage.kind === 'hq' ? [] : supps(1),
      main_supporters: stage.kind === 'hq' ? supps(2) : [],
      sub_supporters: stage.kind === 'hq' ? supps(2) : [],
      reserves: stage.kind === 'hq' ? slots(5) : [],
      medals: 3,
    };
  }

  function raster(src, cls) {
    if (!src) return '';
    if (typeof global.pictureRasterHtml === 'function') {
      return global.pictureRasterHtml(src, { cls: cls || '', webp: true, alt: '', loading: 'lazy', decoding: 'async' });
    }
    return '<img class="' + esc(cls || '') + '" src="' + esc(imgUrl(src)) + '" alt="" loading="lazy" decoding="async">';
  }

  function longCardHtml(slot, squad, idx, interactive) {
    var ud = slot && slot.unitData;
    var cd = slot && slot.charData;
    if (!ud) {
      return '<div class="tb-long-card tb-long-card--empty"><div class="tb-slot-add-ms"' +
        (interactive ? ' data-dom-pick="unit" data-squad="' + esc(squad) + '" data-idx="' + idx + '"' : '') +
        '><span class="dom-slot-plus">+</span></div></div>';
    }
    var rarity = String(ud.rarity || 'N');
    var base = LONG_BASE[rarity] || LONG_BASE.N;
    var portraitSrc = ud.portrait || ud.thum || ud.thumb || '';
    var pilotInner = '';
    if (cd && (cd.portrait || cd.thum || cd.thumb)) {
      var psrc = cd.portrait || cd.thum || cd.thumb;
      pilotInner = '<div class="tb-long-pilot-corner"><div class="tb-long-pilot' + (interactive ? ' tb-long-pilot--click' : '') + '"' +
        (interactive ? ' data-dom-pick="character" data-squad="' + esc(squad) + '" data-idx="' + idx + '" role="button" tabindex="0" title="' + esc(t('tb_pick_pilot_unit') || t('tab_char')) + '"' : '') +
        '>' + raster(psrc, '') + '</div></div>';
    } else if (interactive) {
      pilotInner = '<div class="tb-long-pilot-corner"><div class="tb-slot-add-pilot tb-slot-add-pilot--corner" data-dom-pick="character" data-squad="' + esc(squad) + '" data-idx="' + idx + '" role="button" tabindex="0" title="' + esc(t('tb_pick_pilot_unit') || t('tab_char')) + '">+</div></div>';
    }
    var role = ud.role_icon ? '<div class="tb-long-role">' + raster(ud.role_icon, '') + '</div>' : '';
    return '<div class="tb-long-card"><img class="tb-long-base" src="' + esc(imgUrl(base)) + '" alt="" loading="lazy">' +
      '<div class="tb-long-portrait-wrap">' + raster(portraitSrc, 'tb-long-portrait') + pilotInner + '</div>' + role + '</div>';
  }

  function boardSlotsHtml(slots, squad, interactive) {
    var html = '<div class="tb-slot-row dom-tb-row">';
    (slots || []).forEach(function (slot, idx) {
      html += '<div class="tb-slot-col"><div class="tb-slot"' +
        (interactive ? ' data-dom-pick="unit" data-squad="' + esc(squad) + '" data-idx="' + idx + '"' : '') +
        '>' + longCardHtml(slot, squad, idx, interactive) + '</div>';
      if (slot && slot.unit_id) {
        html += lbCtrlHtml(t('tab_unit') || 'Unit', slot.unit_lb, unitLbMax(slot.unitData), 'unit|' + squad + '|' + idx, interactive);
      }
      html += '</div>';
    });
    return html + '</div>';
  }

  function suppCardHtml(entry, bag, idx, interactive) {
    var data = entry && (entry.data || entry);
    var filled = data && (data.id || data.portrait || data.thumb || data.name);
    var html = '<div class="dom-supp-slot"><div class="tb-supp-card dom-supp-card"' +
      (interactive ? ' data-dom-pick="supporter" data-supp="' + esc(bag) + '" data-idx="' + idx + '" role="button" tabindex="0"' : '') + '>';
    if (!filled) {
      html += '<div class="tb-supp-placeholder">' + esc(t('tb_pick_supp') || t('tab_supporter') || '') + '</div>';
    } else {
      var src = data.portrait || data.thum || data.thumb || '';
      html += '<div class="tb-supp-card-stack tb-supp-card-stack--full"><div class="tb-supp-frames tb-supp-frames--left">';
      if (typeof global.renderTbSupporterPortraitOnly === 'function') html += global.renderTbSupporterPortraitOnly(data, 96);
      else html += '<div class="tb-supp-portrait-only" style="width:96px;height:96px">' + raster(src, 'tb-supp-portrait-only-img') + '</div>';
      html += '</div><div class="tb-supp-card-meta-in"><strong class="tb-supp-card-name">' + esc(data.name || '') + '</strong></div></div>';
    }
    html += '</div>';
    if (filled) {
      var lb = entry && entry.lb != null ? entry.lb : (data && data.lb);
      html += lbCtrlHtml(t('tab_supporter') || 'Supporter', lb, 3, 'supporter|' + bag + '|' + idx, interactive);
    }
    return html + '</div>';
  }

  function pairToSlot(pair) {
    var unit = pair && pair.unit || null;
    var character = pair && pair.character || null;
    return {
      unit_id: unit && unit.id || '',
      character_id: character && character.id || '',
      unit_lb: clampLb(unit && unit.lb, 3),
      character_lb: clampLb(character && character.lb, 3),
      unitData: unit,
      charData: character,
    };
  }

  var GLANCE_RARITY = {
    UR: '/static/images/UI/UI_Common_RarityIcon_UR.webp',
    SSR: '/static/images/UI/UI_Common_RarityIcon_SSR.webp',
    SR: '/static/images/UI/UI_Common_RarityIcon_SR.webp',
    R: '/static/images/UI/UI_Common_RarityIcon_R.webp',
    N: '/static/images/UI/UI_Common_RarityIcon_N.webp',
  };
  var GS_SUPP_FRAME = {
    ssr: { l: 'psd_SSR_Frame_L.webp', r: 'psd_SSR_Frame_R.webp', t: 'psd_SSR_Frame_T.webp', b: 'psd_SSR_Frame_B.webp' },
    ur: { l: 'psd_UR_Frame_L.webp', r: 'psd_UR_Frame_R.webp', t: 'psd_UR_Frame_T.webp', b: 'psd_UR_Frame_B.webp' },
  };

  function glanceStars(tier) {
    return '<div class="dom-glance-stars" title="' + esc(lbLabel()) + '">' + lbPips(clampLb(tier, 3)) + '</div>';
  }

  function glanceThumbHtml(row, type) {
    if (!row || !(row.thum || row.thumb || row.portrait)) {
      return '<div class="dom-glance-empty" aria-hidden="true"></div>';
    }
    var data = {
      thum: row.thum || row.thumb || row.portrait || '',
      rarity: row.rarity || 'N',
      role_icon: row.role_icon || '',
      is_ultimate: !!row.is_ultimate,
    };
    var thumb = typeof global.renderListThumb === 'function'
      ? global.renderListThumb(data, type, 64)
      : raster(data.thum, '');
    var rar = GLANCE_RARITY[String(data.rarity || 'N').toUpperCase()] || '';
    return '<div class="dom-glance-thumb" title="' + esc(row.name || '') + '">' + thumb +
      (rar ? '<img class="dom-glance-rarity" src="' + esc(imgUrl(rar)) + '" alt="" decoding="async">' : '') +
      '</div>';
  }

  function glanceRowHtml(slots, kind) {
    var html = '<div class="dom-glance-row">';
    (slots || []).forEach(function (slot) {
      var row = kind === 'char' ? (slot && slot.charData) : (slot && slot.unitData);
      html += '<div class="dom-glance-cell">' + glanceThumbHtml(row, kind === 'char' ? 'char' : 'unit');
      if (kind !== 'char' && slot && slot.unit_id && row) html += glanceStars(slot.unit_lb);
      html += '</div>';
    });
    return html + '</div>';
  }

  function gsChrome(file) {
    return imgUrl('/static/images/UI/gasha_sim/' + file);
  }

  function glanceSuppHtml(entry, hideStars) {
    var data = entry && (entry.data || entry) || {};
    var rarity = String(data.rarity || 'SSR').toUpperCase();
    var chrome = rarity === 'UR' ? 'ur' : 'ssr';
    var frame = GS_SUPP_FRAME[chrome];
    var art = data.art || '';
    var thum = data.thum || data.thumb || '';
    var artSrc = art || data.portrait || thum;
    var html = '<div class="dom-glance-supp">';
    html += '<div class="gc gc--' + chrome + ' gc--supp">';
    html += '<div class="gc-supp-plate">';
    html += '<img class="gc-base" alt="" src="' + esc(gsChrome(chrome === 'ur' ? 'psd_UR_Base.webp' : 'psd_SSR_Base.webp')) + '" decoding="async">';
    if (artSrc) {
      html += '<div class="gc-por-wrap"><img class="gc-por" alt="" src="' + esc(imgUrl(artSrc)) + '" decoding="async"';
      if (thum && thum !== artSrc) {
        html += ' onerror="this.onerror=null;this.src=\'' + String(imgUrl(thum)).replace(/'/g, '') + '\'"';
      }
      html += '></div>';
    }
    html += '<img class="gc-supp-side gc-supp-side--l" alt="" src="' + esc(gsChrome(frame.l)) + '" decoding="async">';
    html += '<img class="gc-supp-side gc-supp-side--r" alt="" src="' + esc(gsChrome(frame.r)) + '" decoding="async">';
    html += '<img class="gc-supp-end gc-supp-end--t" alt="" src="' + esc(gsChrome(frame.t)) + '" decoding="async">';
    html += '<img class="gc-supp-end gc-supp-end--b" alt="" src="' + esc(gsChrome(frame.b)) + '" decoding="async">';
    html += '</div>';
    html += '<img class="gc-fx" alt="" src="' + esc(gsChrome(chrome === 'ur' ? 'fx_SUPP_UR_Gain.webp' : 'fx_SUPP_SSR_Gain.webp')) + '" decoding="async">';
    html += '<div class="gc-hud"><img class="gc-rarity" alt="" src="' + esc(imgUrl(GLANCE_RARITY[rarity] || GLANCE_RARITY.SSR)) + '" decoding="async"></div>';
    html += '</div>';
    var skill = suppSkillIcon(data);
    if (skill) {
      html += '<img class="dom-glance-skill" alt="" src="' + esc(imgUrl(skill)) + '" decoding="async">';
    }
    if (!hideStars) html += glanceStars(entry && entry.lb != null ? entry.lb : data.lb);
    html += '</div>';
    return html;
  }

  function suppSkillIcon(data) {
    if (!data) return '';
    if (data.active_icon) return data.active_icon;
    var icon = '';
    (data.active_skills || []).forEach(function (sk) {
      if (sk && sk.icon) icon = sk.icon;
    });
    return icon;
  }

  function glanceLineHtml(pairs, supps, side) {
    var slots = (pairs || []).map(pairToSlot);
    var html = '<div class="dom-glance"><div class="dom-glance-board">';
    html += glanceRowHtml(slots, 'unit');
    html += glanceRowHtml(slots, 'char');
    html += '</div>';
    if (supps && supps.length) {
      html += '<div class="dom-glance-supps">';
      supps.forEach(function (s) { html += glanceSuppHtml(s); });
      html += '</div>';
    }
    if (side && side.side) html += glanceSideHtml(side.cp, side.cpAttr);
    html += '</div>';
    return html;
  }

  function teamBoardHtml(team, labels) {
    var html = '';
    var squadSupps = (team.supporters && team.supporters.length) ? team.supporters : (team.main_supporters || []);
    var cp = Number(team && team.total_cp) || 0;
    html += glanceLineHtml(team.squad1 || [], squadSupps, { side: true, cp: cp });
    if ((team.squad2 || []).length) {
      html += '<div class="dom-section-title">' + esc(labels.squad2 || '') + '</div>';
      html += glanceLineHtml(team.squad2 || [], team.sub_supporters || []);
    } else if ((team.sub_supporters || []).length) {
      html += '<div class="dom-section-title">' + esc(labels.sub_supporters || '') + '</div>';
      html += '<div class="dom-glance-supps">';
      team.sub_supporters.forEach(function (s) { html += glanceSuppHtml(s); });
      html += '</div>';
    }
    if ((team.reserves || []).length) {
      html += '<div class="dom-section-title">' + esc(labels.reserves || '') + '</div>';
      html += glanceLineHtml(team.reserves || [], []);
    }
    return html;
  }

  function bossPanelCaptions(labels) {
    labels = labels || {};
    var reserve = labels.boss_reserve || 'Reserve';
    return [
      labels.squad1 || 'Squad 1',
      labels.squad2 || 'Squad 2',
      labels.supporter || 'Supporters',
      reserve,
    ];
  }

  function referenceShotsHtml(labels, st) {
    if (!labels) return '';
    var stamp = labels.reference_screenshots || 'Reference Screenshot';
    function shot(url, caption) {
      var html = '<figure class="dom-panel-ref">';
      html += '<span class="dom-panel-ref-frame">';
      html += '<img src="' + esc(imgUrl(url)) + '" alt="' + esc(caption) + '" loading="lazy" decoding="async">';
      html += '<span class="dom-ref-stamp" aria-hidden="true">' + esc(stamp) + '</span>';
      html += '</span>';
      html += '<figcaption>' + esc(caption) + '</figcaption>';
      html += '</figure>';
      return html;
    }
    var html = '<div class="dom-panel-refs">';
    if (st && st.kind === 'hq') {
      var refs = labels.boss_panel_refs || [];
      var caps = bossPanelCaptions(labels);
      var i;
      var confirmRef = expertBoss(st) ? (labels.boss_confirm_reference || '') : '';
      if (confirmRef) {
        html += '<figure class="dom-panel-ref is-wide">';
        html += '<span class="dom-panel-ref-frame">';
        html += '<img src="' + esc(imgUrl(confirmRef)) + '" alt="' + esc((state.data && state.data.hq_name) || '') + '" loading="lazy" decoding="async">';
        html += '<span class="dom-ref-stamp" aria-hidden="true">' + esc(stamp) + '</span>';
        html += '</span>';
        html += '<figcaption>' + esc((state.data && state.data.hq_name) || '') + '</figcaption>';
        html += '</figure>';
        html += '<span class="dom-panel-ref-break" aria-hidden="true"></span>';
      }
      for (i = 0; i < refs.length; i++) {
        if (refs[i]) html += shot(refs[i], caps[i] || '');
      }
      html += '</div>';
      return (refs.length || confirmRef) ? html : '';
    }
    if (!labels.panel_reference && !labels.panel_sortie_reference) return '';
    if (labels.panel_sortie_reference) html += shot(labels.panel_sortie_reference, labels.sortie_screen || 'Sortie screen');
    if (labels.panel_reference) html += shot(labels.panel_reference, 'Upload');
    html += '</div>';
    return html;
  }

  function teamPanelUrls(team) {
    var urls = [];
    ((team && team.panel_urls) || []).forEach(function (url) {
      if (url) urls.push(url);
    });
    if (!urls.length && team && team.panel_url) urls.push(team.panel_url);
    return urls;
  }

  function teamPanelsHtml(team, labels) {
    var urls = teamPanelUrls(team);
    var html = '';
    var i;
    if (urls.length > 1) {
      var caps = bossPanelCaptions(labels);
      if (urls.length > caps.length) caps = caps.concat([labels.boss_reserve || 'Reserve']);
      html += '<div class="dom-boss-panels">';
      for (i = 0; i < urls.length; i++) {
        html += '<figure class="dom-boss-panel">';
        html += '<figcaption>' + esc(caps[i] || '') + '</figcaption>';
        html += '<div class="dom-panel-frame is-loading"><div class="spinner" aria-hidden="true"></div>';
        html += '<img class="dom-panel-pin" alt="' + esc(caps[i] || labels.used_formation || 'Used Formation') + '" src="' + esc(urls[i]) + '" loading="lazy" decoding="async">';
        html += '</div></figure>';
      }
      html += '</div>';
      return html;
    }
    if (!urls.length) return '';
    html += '<div class="dom-panel-frame is-loading"><div class="spinner" aria-hidden="true"></div>';
    html += '<img class="dom-panel-pin" alt="' + esc(labels.used_formation || 'Used Formation') + '" src="' + esc(urls[0]) + '" loading="lazy" decoding="async">';
    html += '</div>';
    return html;
  }

  function stageMapCellXY(cell) {
    var x = Number(cell && cell.x);
    var y = Number(cell && cell.y);
    if (!isFinite(x) || !isFinite(y)) return null;
    return { x: x + 1, y: y + 1 };
  }

  function stageMapUnitAnchor(u) {
    if (u && u.map_origin && u.map_origin.x != null && u.map_origin.y != null) return stageMapCellXY(u.map_origin);
    return stageMapCellXY(u);
  }

  function stageMapMinimapIconRot(u) {
    var dir = String((u && u.direction) || '0');
    if (dir === '0') return 0;
    if (dir === '3') return 90;
    if (dir === '2') return 180;
    if (dir === '1') return 270;
    return 0;
  }

  function stageMapIsAllyLoc(u) {
    if (!u) return false;
    var side = String(u.side || '');
    var por = String(u.portrait || '');
    var nid = String(u.npc_id || '');
    if (side === 'ally' && ((!u.is_guest_ally && (por.indexOf('UI_GTower_Minimap_Icon_OwnArmy.webp') >= 0 || nid.indexOf('ally_g') === 0)) || (u.is_guest_ally && por.indexOf('UI_GTower_Minimap_Icon_GuestArmy.webp') >= 0))) return true;
    if (side === 'guest' && u.is_guest_ally && por.indexOf('UI_GTower_Minimap_Icon_GuestArmy.webp') >= 0) return true;
    if (side === 'friendly' && u.is_friendly_force && por.indexOf('UI_GTower_Minimap_Icon_FriendlyArmy.webp') >= 0) return true;
    return false;
  }

  function stageMapUnitOnMap(u, w, h) {
    if (!u || u.is_initially_placed === false) return null;
    var anchor = stageMapUnitAnchor(u);
    if (!anchor || anchor.x < 1 || anchor.y < 1 || anchor.x > w || anchor.y > h) return null;
    var cells = [];
    var raw = u.cells && u.cells.length ? u.cells : null;
    if (raw) {
      raw.forEach(function (cell) {
        var p = stageMapCellXY(cell);
        if (p && p.x >= 1 && p.y >= 1 && p.x <= w && p.y <= h) cells.push(p);
      });
    }
    if (!cells.length) cells.push(anchor);
    return { anchor: anchor, cells: cells };
  }

  function stageMapHtml(md) {
    var w = Number(md && md.width) || 0;
    var h = Number(md && md.height) || 0;
    if (!md || !md.background || w <= 0 || h <= 0) return '';
    var html = '<div class="dom-map" style="--map-w:' + w + ';--map-h:' + h + '">';
    html += '<img class="dom-map-bg" src="' + esc(imgUrl(md.background)) + '" alt="" loading="lazy" decoding="async">';
    (md.units || []).forEach(function (u) {
      var placed = stageMapUnitOnMap(u, w, h);
      if (!placed) return;
      var x = placed.anchor.x;
      var y = placed.anchor.y;
      var left = ((x - 0.5) / w) * 100;
      var top = ((h - y + 0.5) / h) * 100;
      var side = String(u.side || '').toLowerCase();
      if (side !== 'ally' && side !== 'guest' && side !== 'friendly') side = 'enemy';
      var allyLoc = stageMapIsAllyLoc(u);
      var thumb = allyLoc ? (u.portrait || u.thum || u.thumb || '') : (u.thum || u.portrait || u.thumb || '');
      var rot = allyLoc ? stageMapMinimapIconRot(u) : 0;
      html += '<span class="dom-map-unit dom-map-unit--' + side + (allyLoc ? ' dom-map-unit--ally-loc' : '') + '" style="left:' + left.toFixed(2) + '%;top:' + top.toFixed(2) + '%" data-map-x="' + esc(String(x)) + '" data-map-y="' + esc(String(y)) + '" data-map-dir="' + esc(String(u.direction || '0')) + '">';
      if (thumb) html += '<img src="' + esc(imgUrl(thumb)) + '" alt="" loading="lazy" decoding="async"' + (rot ? ' style="transform:rotate(' + rot + 'deg)"' : '') + '>';
      html += '</span>';
    });
    html += '</div>';
    return html;
  }

  function stageMapPreviewCrop(md) {
    var w = Number(md && md.width) || 0;
    var h = Number(md && md.height) || 0;
    var minX = w;
    var maxX = 1;
    var minY = h;
    var maxY = 1;
    var found = false;
    (md && md.units || []).forEach(function (u) {
      var placed = stageMapUnitOnMap(u, w, h);
      if (!placed) return;
      placed.cells.forEach(function (cell) {
        found = true;
        if (cell.x < minX) minX = cell.x;
        if (cell.x > maxX) maxX = cell.x;
        if (cell.y < minY) minY = cell.y;
        if (cell.y > maxY) maxY = cell.y;
      });
    });
    if (!found || w <= 0 || h <= 0) return { x: 0, y: 0, w: 1, h: 1, mapW: w || 1, mapH: h || 1 };
    var pad = 2.85;
    var edge = 1.35;
    var left = Math.max(-edge, minX - 0.5 - pad);
    var right = Math.min(w + edge, maxX - 0.5 + pad);
    var top = Math.max(-edge, h - maxY - 0.5 - pad);
    var bottom = Math.min(h + edge, h - minY + 0.5 + pad);
    var cropW = Math.max(1, right - left);
    var cropH = Math.max(1, bottom - top);
    return {
      x: left / w,
      y: top / h,
      w: cropW / w,
      h: cropH / h,
      mapW: w,
      mapH: h,
    };
  }

  function stageMapPreviewHtml(pay) {
    var md = pay && pay.map_data;
    var map = stageMapHtml(md);
    if (!map) return '';
    var crop = stageMapPreviewCrop(md);
    var openLbl = t('view_stage_map') || 'View Stage Map';
    var html = '<div class="detail-section dom-map-preview-section" style="--crop-w:' + crop.w.toFixed(4) + ';--crop-h:' + crop.h.toFixed(4) + ';--map-w:' + crop.mapW + ';--map-h:' + crop.mapH + '">';
    html += '<div class="section-title">' + esc(t('sec_stage_map') || 'Stage Map') + '</div>';
    html += '<button type="button" class="dom-map-preview" id="domMapPreview" aria-label="' + esc(openLbl) + '" style="--crop-x:' + crop.x.toFixed(4) + ';--crop-y:' + crop.y.toFixed(4) + ';--crop-w:' + crop.w.toFixed(4) + ';--crop-h:' + crop.h.toFixed(4) + ';--map-w:' + crop.mapW + ';--map-h:' + crop.mapH + '">';
    html += '<span class="dom-map-preview-crop">' + map + '</span>';
    html += '<span class="dom-map-preview-hint">' + esc(openLbl) + '</span>';
    html += '</button></div>';
    return html;
  }

  function stageMapsHtml(st, labels) {
    var rows = (st && st.maps) || [];
    if (!rows.length) return '';
    var html = '<div class="dom-detail-maps"><div class="dom-section-title">' + esc(t('sec_stage_map') || 'Stage Map') + '</div>';
    rows.forEach(function (row) {
      if (row && row.wave) html += '<div class="dom-map-wave">' + esc((labels && labels.wave) || 'Wave') + ' ' + esc(row.wave) + '</div>';
      html += stageMapHtml(row && row.map);
    });
    html += '</div>';
    return html;
  }

  function diffPlateHtml(diff) {
    var code = String((diff && diff.code) || '');
    var name = String((diff && diff.name) || '');
    return '<span class="dom-diff-card dom-diff-card--' + esc(code) + '"><span class="dom-diff-plate">' + esc(name) + '</span></span>';
  }

  function closeStageJump() {
    var btn = document.getElementById('domStageJump');
    var menu = document.getElementById('domStageJumpMenu');
    if (menu) menu.hidden = true;
    if (btn) btn.setAttribute('aria-expanded', 'false');
  }

  function stageJumpHtml(found) {
    var season = currentSeason();
    if (!season || !found || !found.stage) return '';
    var label = t('tab_stage') || 'Stages';
    var currentId = String(found.stage.id || '');
    var currentName = String(found.stage.name || currentId);
    var html = '<div class="dom-stage-jump"><span class="dom-stage-jump-label" id="domStageJumpLabel">' + esc(label) + '</span>';
    html += '<div class="dom-stage-jump-box">';
    html += '<button type="button" id="domStageJump" class="dom-stage-jump-btn" aria-haspopup="listbox" aria-expanded="false" aria-controls="domStageJumpMenu" aria-label="' + esc(label + ', ' + ((found.diff && found.diff.name) || '') + ' ' + currentName) + '">';
    html += diffPlateHtml(found.diff);
    html += '<span class="dom-stage-jump-name">' + esc(currentName) + '</span>';
    html += '<span class="dom-stage-jump-caret" aria-hidden="true"></span>';
    html += '</button>';
    html += '<div class="dom-stage-jump-menu" id="domStageJumpMenu" role="listbox" hidden>';
    html += '<div class="dom-stage-jump-group">';
    html += diffPlateHtml(found.diff);
    ((found.diff && found.diff.stages) || []).forEach(function (st) {
      var id = String(st.id || '');
      if (!id) return;
      var selected = id === currentId;
      html += '<button type="button" class="dom-stage-jump-opt" role="option" data-stage="' + esc(id) + '" aria-selected="' + (selected ? 'true' : 'false') + '">' +
        esc(st.name || id) + '</button>';
    });
    html += '</div>';
    html += '</div></div></div>';
    return html;
  }

  function bindStageJump() {
    var btn = document.getElementById('domStageJump');
    var menu = document.getElementById('domStageJumpMenu');
    if (!btn || !menu) return;
    btn.addEventListener('click', function (e) {
      e.stopPropagation();
      var open = menu.hidden;
      menu.hidden = !open;
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
      if (open) {
        var current = menu.querySelector('[aria-selected="true"]');
        if (current && current.scrollIntoView) current.scrollIntoView({ block: 'nearest' });
      }
    });
    menu.addEventListener('click', function (e) {
      var opt = e.target && e.target.closest ? e.target.closest('[data-stage]') : null;
      if (!opt) return;
      var id = String(opt.getAttribute('data-stage') || '');
      closeStageJump();
      if (!id || id === String(state.stageId || '')) return;
      openStage(id, true);
    });
    if (!bindStageJump._doc) {
      bindStageJump._doc = true;
      document.addEventListener('click', function (e) {
        var box = document.querySelector('.dom-stage-jump-box');
        if (!box || box.contains(e.target)) return;
        closeStageJump();
      });
      document.addEventListener('keydown', function (e) {
        if (e.key === 'Escape') closeStageJump();
      });
    }
  }

  function renderDetail() {
    parkStageMapPanel();
    rememberFields();
    rememberPanelFields();
    clearToolbarBack();
    var root = document.getElementById('dominationRoot');
    var found = stageById(state.stageId);
    if (!root || !found) {
      renderBrowse();
      return;
    }
    var st = (state.detail && state.detail.stage) || found.stage;
    if (!state.form) state.form = emptyForm(st);
    try {
      var modeName = (state.data && state.data.mode_name) || 'Domination';
      document.title = (st.name || '') + ' (' + (found.diff.name || '') + ') — ' + modeName + ' | GGen Eternal Database';
    } catch (_) {}
    var labels = (state.data && state.data.labels) || {};
    var teams = ((state.detail && state.detail.teams) || []).filter(function (team) { return teamPanelUrls(team).length > 0; });
    applySceneBg(found.diff.bg || (currentSeason() && currentSeason().bg));
    var html = backBtnHtml();
    html += stageJumpHtml(found);
    html += '<div class="dom-detail"><div class="dom-detail-copy"><div class="dom-detail-head">';
    if (st.thumb) html += thumbHtml(st.thumb, st.name).replace('<img ', '<img class="dom-detail-thumb" width="221" height="128" ');
    html += '<div><h2 class="dom-hero-title">' + esc(st.name) + '</h2>';
    html += '<p class="dom-hero-sub">' + esc(st.kind === 'hq' ? state.data.hq_name : state.data.base_name) + ' · ' + esc(found.diff.name) + '</p>';
    if (st.label) html += '<p class="dom-hero-sub">' + esc(st.label) + '</p>';
    html += '<div class="dom-facts"><span class="dom-chip">' + recCpHtml(st.recommended_cp) + '</span><span class="dom-chip dom-chip--cp">' + cpHtml(st.consume_cp) + '</span>';
    if (st.terrain) html += '<span class="dom-chip">' + esc(st.terrain) + '</span>';
    html += '</div></div></div>';
    var restr = st.restrictions || [];
    if (restr.length) {
      html += '<div class="dom-section-title">' + esc(t('sec_sortie_restrictions') || labels.applies_unit || '') + '</div>';
      restr.forEach(function (r) {
        var items = (r.restriction_items && r.restriction_items.length)
          ? r.restriction_items
          : (r.restriction_names || []).map(function (n) { return { name: n, restriction_type_index: '2' }; });
        html += '<div class="dom-restrict-row">';
        items.forEach(function (it) {
          if (typeof global.renderStageRestrictionItem === 'function') html += global.renderStageRestrictionItem(it);
          else if (typeof global.createTagHtml === 'function') html += global.createTagHtml({ name: it.name || '', type: 'group' });
          else html += '<span>' + esc(it.name || '') + '</span>';
        });
        if (r.applies_to) html += '<span class="dom-restrict-applies">' + esc(r.applies_to) + '</span>';
        html += '</div>';
      });
    }
    html += evalListHtml(st);
    if ((st.waves || []).length) {
      html += '<div class="dom-facts">';
      st.waves.forEach(function (w) {
        html += '<span class="dom-chip">' + esc(labels.wave || 'Wave') + ' ' + esc(w.wave) + ' · ' + recCpHtml(w.recommended_cp) + '</span>';
      });
      html += '</div>';
    }
    html += '<div class="dom-facts">';
    html += '<span class="dom-chip">' + esc(labels.squad1 || 'Squad 1') + ' · ' + esc(String(Number(st.sortie_count || 0) || 0)) + '</span>';
    if (Number(st.squad2_count || 0) > 0) {
      html += '<span class="dom-chip">' + esc(labels.squad2 || 'Squad 2') + ' · ' + esc(String(Number(st.squad2_count || 0))) + '</span>';
    }
    html += '</div>';
    html += '<div id="domStageForces" class="dom-forces"></div>';
    html += '</div>';
    html += '<div class="dom-detail-map" id="domStageMapAnchor"></div>';
    html += '</div>';
    html += '<div class="dom-section-title">' + esc(labels.used_formation || t('tb_formation') || 'Formation') + '</div><div class="dom-teams">';
    if (!teams.length) html += '<div class="dom-empty">—</div>';
    teams.forEach(function (team) {
      if (!team || !teamPanelUrls(team).length) return;
      var panelPost = true;
      html += '<div class="dom-team dom-team--panel' + (teamPanelUrls(team).length > 1 ? ' dom-team--boss' : '') + '" data-dom-team="' + esc(team.id || '') + '" data-dom-likes="' + esc(String(Number(team.like_count || 0))) + '" data-dom-created="' + esc(team.created_at || '') + '"><div class="dom-team-author"><span>' + esc(team.author) + '</span>';
      var diffCount = Number(team.author_diff_count || 0);
      if (team.author && diffCount > 0) {
        html += '<a class="dom-author-count" href="' + esc(authorPath(team.author)) + '" data-dom-author="' + esc(team.author) + '" title="' + esc(labels.author_diff_uploads || 'Uploads at this difficulty') + '">' + esc(String(diffCount)) + '</a>';
      }
      html += likeButtonHtml(team, labels);
      if (canDeletePost(team)) {
        html += '<button type="button" class="dom-own-note" data-dom-note="' + esc(team.id) + '">' + esc(labels.note || 'Notes') + '</button>';
        html += '<button type="button" class="dom-own-delete" data-dom-delete="' + esc(team.id) + '" data-dom-author-name="' + esc(team.author || '') + '">' + esc(labels.delete_post || 'Delete') + '</button>';
      }
      if (state.adminUnlocked && team.id) {
        html += '<button type="button" class="dom-admin-remove" data-dom-remove="' + esc(team.id) + '">Remove</button>';
      }
      html += '</div>';
      html += teamNoteHtml(team, labels);
      if (panelPost) {
        html += teamPanelsHtml(team, labels);
      } else {
        html += teamBoardHtml(team, labels);
      }
      html += '</div>';
    });
    html += '</div>';
    html += panelFormHtml(st, labels);
    root.innerHTML = html;
    placeStageMapPanel();
    placeBackBesideShare();
    var back = document.getElementById('domBackBtn');
    if (back) back.addEventListener('click', function () {
      if (state.shareEdit && state.share) {
        rememberFields();
        var edited = state.share.rows[state.shareEdit];
        if (edited && state.form) {
          edited.form = state.form;
          edited.medals = 3;
        }
        state.shareEdit = null;
        state.stageId = null;
        state.detail = null;
        renderShare();
        return;
      }
      state.stageId = null;
      state.detail = null;
      if (found && found.diff) state.diffId = found.diff.id;
      syncPath('', true);
      renderBrowse();
    });
    bindStageJump();
    bindPanelForm(st);
    bindPanelFrames();
    bindAuthorLinks();
    bindOwnDelete(function () { return openStage(st.id, false); });
    bindOwnNote(function () { renderDetail(); });
    bindLikes();
    bindAdminRemove(st);
    bindPasteOnce();
    syncStageMapPanel(st, labels);
  }

  function mapStageIds(st) {
    if (st && st.kind === 'hq' && st.waves && st.waves.length) {
      return st.waves.map(function (w) { return String(w.stage_id || ''); }).filter(Boolean);
    }
    return st && st.id ? [String(st.id)] : [];
  }

  function stageMapHost() {
    return document.getElementById('detailStageMapContainer') || document.getElementById('domStageMapHost');
  }

  function stageNpcHost() {
    return document.getElementById('detailNpcContainer') || document.getElementById('domStageNpcHost');
  }

  function armStageMapHostIds(on) {
    var host = document.getElementById(on ? 'domStageMapHost' : 'detailStageMapContainer') || document.getElementById(on ? 'detailStageMapContainer' : 'domStageMapHost');
    var npc = document.getElementById(on ? 'domStageNpcHost' : 'detailNpcContainer') || document.getElementById(on ? 'detailNpcContainer' : 'domStageNpcHost');
    if (host) host.id = on ? 'detailStageMapContainer' : 'domStageMapHost';
    if (npc) npc.id = on ? 'detailNpcContainer' : 'domStageNpcHost';
  }

  function stageMapCloseHtml() {
    return '<button type="button" class="modal-close modal-close--chrome dom-map-popup-close" data-dom-map-close="1" aria-label="Close">' +
      '<span class="ui-close-icon" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" focusable="false"><path d="M6.25 6.25l11.5 11.5M17.75 6.25L6.25 17.75" stroke="currentColor" stroke-width="2.25" stroke-linecap="round"/></svg></span>' +
      '</button>';
  }

  function stageMapPopupHtml() {
    return '<div id="domStageMapPopup" class="dom-map-popup" hidden>' +
      '<div class="dom-map-popup-backdrop" data-dom-map-close="1"></div>' +
      '<div class="dom-map-popup-dialog" role="dialog" aria-modal="true">' +
      stageMapCloseHtml() +
      '<div id="domStageMapPopupWaves" class="dom-map-waves"></div>' +
      '<div id="domStageMapHost"></div><div id="domStageNpcHost"></div>' +
      '</div></div>';
  }

  function ensureStageMapChrome(wrap) {
    if (!wrap) return;
    var panel = document.getElementById('domStageMapPanel');
    if (!panel) {
      wrap.insertAdjacentHTML('beforeend', '<div id="domStageMapPanel" class="dom-stage-map-panel" hidden><div id="domStageMapWaves" class="dom-map-waves"></div><div id="domStageMapPreviewHost"></div></div>');
    } else if (!document.getElementById('domStageMapPreviewHost')) {
      panel.innerHTML = '<div id="domStageMapWaves" class="dom-map-waves"></div><div id="domStageMapPreviewHost"></div>';
      panel.removeAttribute('data-dom-map-bound');
    }
    var popup = document.getElementById('domStageMapPopup');
    if (!popup) {
      document.body.insertAdjacentHTML('beforeend', stageMapPopupHtml());
      popup = document.getElementById('domStageMapPopup');
    } else if (popup.parentNode !== document.body) {
      document.body.appendChild(popup);
    }
    var dialog = popup && popup.querySelector('.dom-map-popup-dialog');
    var closeBtn = dialog && dialog.querySelector('.dom-map-popup-close');
    if (dialog && (!closeBtn || !closeBtn.classList.contains('modal-close--chrome') || !closeBtn.querySelector('.ui-close-icon'))) {
      if (closeBtn) closeBtn.remove();
      dialog.insertAdjacentHTML('afterbegin', stageMapCloseHtml());
    }
  }

  function parkStageMapPanel() {
    var wrap = document.getElementById('dominationWrap');
    var panel = document.getElementById('domStageMapPanel');
    if (wrap && panel && panel.parentNode !== wrap) wrap.appendChild(panel);
  }

  function stageMapPreviewHost() {
    return document.getElementById('domStageMapPreviewHost');
  }

  function paintStageMapPreview() {
    var host = stageMapPreviewHost();
    var pay = state.mapPayloads && state.mapStageId ? state.mapPayloads[state.mapStageId] : null;
    if (!host) return;
    host.innerHTML = pay && pay.map_data ? stageMapPreviewHtml(pay) : '';
  }

  function setStageMapPopupOpen(on) {
    var popup = document.getElementById('domStageMapPopup');
    if (popup) {
      var dialog = popup.querySelector('.dom-map-popup-dialog');
      if (dialog) dialog.setAttribute('aria-label', t('sec_stage_map') || 'Stage Map');
      popup.hidden = !on;
    }
    document.body.classList.toggle('dom-map-popup-open', !!on);
    state.mapExpanded = !!on;
  }

  function closeStageMapPopup() {
    setStageMapPopupOpen(false);
    armStageMapHostIds(false);
    var host = document.getElementById('domStageMapHost');
    var npc = document.getElementById('domStageNpcHost');
    if (host) host.innerHTML = '';
    if (npc) npc.innerHTML = '';
    if (global.S) global.S.stageMapExpanded = false;
    paintStageMapPreview();
  }

  function placeStageMapPanel() {
    var anchor = document.getElementById('domStageMapAnchor');
    var panel = document.getElementById('domStageMapPanel');
    if (anchor && panel) anchor.appendChild(panel);
  }

  function bindStageMapPanelOnce() {
    var panel = document.getElementById('domStageMapPanel');
    var popup = document.getElementById('domStageMapPopup');
    if (panel && panel.getAttribute('data-dom-map-bound') !== '1') {
      panel.setAttribute('data-dom-map-bound', '1');
      panel.addEventListener('click', function (ev) {
        var preview = ev.target && ev.target.closest ? ev.target.closest('.dom-map-preview') : null;
        if (!preview) return;
        if (global.S) {
          global.S.stageMapExpanded = true;
          global.S.stageMapAutoFit = true;
          global.S.stageMapZoom = 1;
        }
        setStageMapPopupOpen(true);
        remountStageMap();
      });
    }
    if (popup && popup.getAttribute('data-dom-map-bound') !== '1') {
      popup.setAttribute('data-dom-map-bound', '1');
      popup.addEventListener('click', function (ev) {
        var closer = ev.target && ev.target.closest ? ev.target.closest('[data-dom-map-close]') : null;
        if (closer) {
          closeStageMapPopup();
          return;
        }
        var toggle = ev.target && ev.target.closest ? ev.target.closest('.toggle-map-btn') : null;
        if (!toggle || toggle.classList.contains('stage-map-viewport-cmd') || !state.mapExpanded) return;
        ev.preventDefault();
        ev.stopPropagation();
        closeStageMapPopup();
      }, true);
    }
    if (!document.documentElement.getAttribute('data-dom-map-esc')) {
      document.documentElement.setAttribute('data-dom-map-esc', '1');
      document.addEventListener('keydown', function (ev) {
        if (ev.key !== 'Escape' || !state.mapExpanded) return;
        var modal = document.getElementById('detailModal');
        if (modal && modal.classList.contains('active')) return;
        closeStageMapPopup();
      });
    }
  }

  function clearStageMapSurface() {
    parkStageMapPanel();
    closeStageMapPopup();
    var panel = document.getElementById('domStageMapPanel');
    if (panel) panel.hidden = true;
    var preview = stageMapPreviewHost();
    var waves = document.getElementById('domStageMapWaves');
    var popupWaves = document.getElementById('domStageMapPopupWaves');
    if (preview) preview.innerHTML = '';
    if (waves) waves.innerHTML = '';
    if (popupWaves) popupWaves.innerHTML = '';
    if (global.S && global.S.currentDetailData && global.S.currentDetailData._dominationMapReturn) {
      global.S.currentDetailData = null;
      global.S.currentDetailType = null;
      global.S.stageMapExpanded = false;
    }
  }

  function remountStageMap() {
    var panel = document.getElementById('domStageMapPanel');
    if (!panel) return;
    panel.hidden = false;
    var pay = state.mapPayloads && state.mapStageId ? state.mapPayloads[state.mapStageId] : null;
    if (!pay || !pay.map_data) return;
    paintStageMapPreview();
    if (global.S && global.S.stageMapExpanded && global.S.currentDetailData && global.S.currentDetailData._dominationMapReturn) {
      state.mapExpanded = true;
    }
    armStageNpcHoverData(pay);
    paintStageForcesFromMap(pay);
    bindStageForceHover();
    if (!state.mapExpanded) {
      setStageMapPopupOpen(false);
      armStageMapHostIds(false);
      if (global.S) global.S.stageMapExpanded = false;
      return;
    }
    setStageMapPopupOpen(true);
    armStageMapHostIds(true);
    var host = document.getElementById('detailStageMapContainer');
    var npc = document.getElementById('detailNpcContainer');
    if (!host) return;
    pay._dominationMapReturn = true;
    if (global.S) {
      global.S.currentDetailData = pay;
      global.S.currentDetailType = 'stage';
      global.S.stageMapExpanded = true;
    }
    if (typeof global.renderStageMapSection === 'function') host.innerHTML = global.renderStageMapSection(pay);
    if (npc && typeof global.renderNpcDetails === 'function') {
      npc.innerHTML = global.renderNpcDetails(pay.npc_details || [], pay.id, global.S && global.S._stageDetailUiRestore);
    }
    try { if (typeof global.wireStageMapNpcClicks === 'function') global.wireStageMapNpcClicks(); } catch (_) {}
    try { if (typeof global.ensureStageMapNpcHoverBound === 'function') global.ensureStageMapNpcHoverBound(); } catch (_) {}
    try { if (typeof global.ensureStageNpcCompactHoverBound === 'function') global.ensureStageNpcCompactHoverBound(); } catch (_) {}
    try { if (typeof global.hideStageNpcHoverPop === 'function') global.hideStageNpcHoverPop(); } catch (_) {}
    try { if (typeof global.syncNpcUnitConditionHighlights === 'function') global.syncNpcUnitConditionHighlights(); } catch (_) {}
    if (global.S && global.S.stageMapExpanded && typeof global.fitStageMapToUnits === 'function') {
      setTimeout(function () { global.fitStageMapToUnits(true); }, 80);
    }
  }

  function forceLabel(side, labels) {
    if (side === 'guest') return (labels && labels.guest_forces) || 'Guest Forces';
    if (side === 'friendly') return (labels && labels.friendly_forces) || 'Friendly Forces';
    return (labels && labels.enemy_forces) || 'Enemy Forces';
  }

  function armStageNpcHoverData(pay) {
    if (!pay || !global.S) return;
    pay._dominationMapReturn = true;
    global.S.currentDetailData = pay;
    global.S.currentDetailType = 'stage';
  }

  function bindStageForceHover() {
    try { if (typeof global.wireStageMapNpcClicks === 'function') global.wireStageMapNpcClicks(); } catch (_) {}
    try { if (typeof global.ensureStageMapNpcHoverBound === 'function') global.ensureStageMapNpcHoverBound(); } catch (_) {}
    if (state._forceHoverScroll) return;
    state._forceHoverScroll = true;
    window.addEventListener('scroll', function () {
      var pop = document.getElementById('stageNpcHoverPop');
      if (pop && pop.classList.contains('is-sticky')) return;
      try { if (typeof global.hideStageNpcHoverPop === 'function') global.hideStageNpcHoverPop(); } catch (_) {}
    }, { passive: true });
  }

  function forceGroupsFromPayload(pay) {
    var list = (pay && pay.npc_details) || [];
    var order = ['enemy', 'guest', 'friendly'];
    var grouped = { enemy: {}, guest: {}, friendly: {} };
    var seen = { enemy: [], guest: [], friendly: [] };
    list.forEach(function (n, idx) {
      if (!n || n.is_initially_placed === false) return;
      var side = String(n.side || '');
      if (!grouped[side]) return;
      var unit = n.unit || {};
      var character = n.character || {};
      var uid = String(unit.id || '');
      if (!uid || uid === '0') return;
      var cid = String(character.id || '');
      var key = uid + ':' + cid;
      if (!grouped[side][key]) {
        grouped[side][key] = {
          id: uid,
          name: unit.name || '',
          character_name: character.name || '',
          thumb: unit.thum || unit.portrait || '',
          count: 0,
          npc_id: n.npc_id,
          detail_idx: idx
        };
        seen[side].push(key);
      }
      grouped[side][key].count += 1;
    });
    var groups = [];
    order.forEach(function (side) {
      var units = seen[side].map(function (key) { return grouped[side][key]; });
      if (units.length) groups.push({ side: side, units: units });
    });
    return groups;
  }

  function paintStageForcesFromMap(pay) {
    var host = document.getElementById('domStageForces');
    if (!host || !pay) return;
    var groups = forceGroupsFromPayload(pay);
    if (!groups.length) return;
    var st = (state.detail && state.detail.stage) || null;
    var labels = (state.data && state.data.labels) || {};
    var wave = 0;
    if (st && st.kind === 'hq') {
      (st.waves || []).forEach(function (w) {
        if (String(w.stage_id || '') === String(pay.id || state.mapStageId || '')) wave = Number(w.wave || 0);
      });
    }
    paintStageForceGroups(st, labels, groups, wave);
  }

  function stageForceRow(st) {
    var rows = (st && st.forces) || [];
    if (!rows.length) return null;
    var id = String(state.mapStageId || '');
    for (var i = 0; i < rows.length; i++) {
      if (String((rows[i] && rows[i].stage_id) || '') === id) return rows[i];
    }
    return rows[0];
  }

  function paintStageForces(st, labels) {
    var host = document.getElementById('domStageForces');
    if (!host) return;
    var row = stageForceRow(st);
    if (!row || !(row.groups || []).length) {
      host.innerHTML = '';
      return;
    }
    paintStageForceGroups(st, labels, row.groups || [], row.wave);
  }

  function paintStageForceGroups(st, labels, groups, wave) {
    var host = document.getElementById('domStageForces');
    if (!host) return;
    if (!groups || !groups.length) {
      host.innerHTML = '';
      return;
    }
    var html = '';
    if (st && st.kind === 'hq' && wave) {
      html += '<div class="dom-force-wave">' + esc((labels && labels.wave) || 'Wave') + ' ' + esc(wave) + '</div>';
    }
    (groups || []).forEach(function (group) {
      var units = (group && group.units) || [];
      if (!units.length) return;
      var side = String((group && group.side) || 'enemy');
      html += '<div class="dom-force-block"><div class="dom-force-label">' + esc(forceLabel(side, labels)) + '</div><div class="dom-force-list">';
      units.forEach(function (unit) {
        var name = (unit && unit.name) || '';
        var pilot = (unit && unit.character_name) || '';
        var count = Number((unit && unit.count) || 0);
        var npcId = unit && unit.npc_id != null ? String(unit.npc_id) : '';
        var title = pilot ? (name + ' · ' + pilot) : name;
        html += '<div class="dom-force-unit dom-force-unit--' + esc(side) + (npcId ? ' npc-clickable' : '') + '" title="' + esc(title) + '"';
        if (npcId) {
          html += ' data-npc-id="' + esc(npcId) + '" data-npc-map-npc-id="' + esc(npcId) + '" data-npc-map-unit-id="' + esc(String(unit.id || '')) + '"';
          if (unit.detail_idx != null) html += ' data-npc-map-detail="' + esc(String(unit.detail_idx)) + '" data-npc-idx="' + esc(String(unit.detail_idx)) + '"';
        }
        html += '>';
        if (unit && unit.thumb) html += thumbHtml(unit.thumb, name);
        html += '<span class="dom-force-name">' + esc(name) + '</span>';
        if (pilot) html += '<span class="dom-force-pilot">' + esc(pilot) + '</span>';
        if (count > 1) html += '<span class="dom-force-count">×' + esc(String(count)) + '</span>';
        html += '</div>';
      });
      html += '</div></div>';
    });
    host.innerHTML = html;
  }

  function paintStageMapWaves(st, labels) {
    var waveHosts = [document.getElementById('domStageMapWaves'), document.getElementById('domStageMapPopupWaves')].filter(Boolean);
    if (!waveHosts.length) return;
    var ids = mapStageIds(st);
    if (!st || st.kind !== 'hq' || ids.length < 2) {
      waveHosts.forEach(function (el) { el.innerHTML = ''; });
      return;
    }
    var html = '';
    (st.waves || []).forEach(function (w) {
      var id = String(w.stage_id || '');
      var on = id === String(state.mapStageId || '');
      html += '<button type="button" class="dom-map-wave-btn' + (on ? ' active' : '') + '" data-dom-map-wave="' + esc(id) + '">' + esc((labels && labels.wave) || 'Wave') + ' ' + esc(w.wave) + '</button>';
    });
    waveHosts.forEach(function (wavesEl) {
      wavesEl.innerHTML = html;
      var buttons = wavesEl.querySelectorAll('[data-dom-map-wave]');
      for (var i = 0; i < buttons.length; i++) {
        buttons[i].addEventListener('click', function (ev) {
          var id = ev.currentTarget.getAttribute('data-dom-map-wave');
          if (!id || id === state.mapStageId) return;
          state.mapStageId = id;
          if (global.S) {
            global.S.stageMapExpanded = !!state.mapExpanded;
            global.S.stageMapAutoFit = true;
            global.S.stageMapZoom = 1;
            global.S.stageMapReinforcementOnly = false;
            global.S.stageMapEscapeLayerVisible = false;
          }
          paintStageMapWaves(st, labels);
          paintStageForces(st, labels);
          loadStageMapPayload(id);
        });
      }
    });
  }

  function loadStageMapPayload(stageId) {
    var id = String(stageId || '');
    var panel = document.getElementById('domStageMapPanel');
    if (!id || !panel) return;
    panel.hidden = false;
    var host = stageMapPreviewHost();
    if (!host) return;
    if (state.mapPayloads && state.mapPayloads[id]) {
      remountStageMap();
      return;
    }
    host.innerHTML = '<div class="dom-map-loading"><div class="spinner" aria-hidden="true"></div></div>';
    if (state.mapExpanded) {
      setStageMapPopupOpen(true);
      armStageMapHostIds(true);
      var popupHost = document.getElementById('detailStageMapContainer');
      if (popupHost) popupHost.innerHTML = '<div class="dom-map-loading"><div class="spinner" aria-hidden="true"></div></div>';
    }
    var token = ++state.mapFetchToken;
    fetch('/api/stage/' + encodeURIComponent(id) + '?lang=' + encodeURIComponent(lang()), { credentials: 'same-origin' })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (pay) {
        if (token !== state.mapFetchToken || String(state.mapStageId || '') !== id) return;
        if (!pay || !pay.map_data || !(pay.map_data.width > 0)) {
          host.innerHTML = '';
          return;
        }
        pay._dominationMapReturn = true;
        if (!state.mapPayloads) state.mapPayloads = {};
        state.mapPayloads[id] = pay;
        remountStageMap();
      })
      .catch(function () {
        if (token !== state.mapFetchToken) return;
        host.innerHTML = '';
      });
  }

  function syncStageMapPanel(st, labels) {
    var panel = document.getElementById('domStageMapPanel');
    if (!panel || !st) {
      clearStageMapSurface();
      return;
    }
    var ids = mapStageIds(st);
    if (!ids.length) {
      clearStageMapSurface();
      return;
    }
    if (!state.mapStageId || ids.indexOf(String(state.mapStageId)) < 0) state.mapStageId = ids[0];
    panel.hidden = false;
    paintStageMapWaves(st, labels || {});
    paintStageForces(st, labels || {});
    var cached = state.mapPayloads && state.mapPayloads[state.mapStageId];
    if (cached) {
      remountStageMap();
      return;
    }
    loadStageMapPayload(state.mapStageId);
  }

  var ADMIN_STORE = 'ggen_dom_admin_v1';

  function adminHinted() {
    try { return localStorage.getItem(ADMIN_STORE) === '1'; } catch (_) { return false; }
  }

  function refreshAdminStatus() {
    if (!adminHinted()) {
      state.adminUnlocked = false;
      return Promise.resolve();
    }
    return fetch('/api/domination/admin/status', { credentials: 'same-origin', cache: 'no-store' })
      .then(function (r) { return r.json(); })
      .then(function (d) {
        state.adminUnlocked = !!(d && d.unlocked);
        try {
          if (state.adminUnlocked) localStorage.setItem(ADMIN_STORE, '1');
          else localStorage.removeItem(ADMIN_STORE);
        } catch (_) {}
      })
      .catch(function () {
        state.adminUnlocked = false;
      });
  }

  function bindPanelFrames() {
    var frames = document.querySelectorAll('.dom-panel-frame');
    for (var i = 0; i < frames.length; i++) {
      (function (frame) {
        var img = frame.querySelector('img');
        if (!img) return;
        function done() { frame.classList.remove('is-loading'); }
        if (img.complete && img.naturalWidth) done();
        else {
          img.addEventListener('load', done);
          img.addEventListener('error', done);
        }
      })(frames[i]);
    }
  }

  function bindAuthorLinks() {
    var links = document.querySelectorAll('[data-dom-author]');
    for (var i = 0; i < links.length; i++) {
      links[i].addEventListener('click', function (ev) {
        ev.preventDefault();
        var name = ev.currentTarget.getAttribute('data-dom-author');
        if (name) openAuthor(name, true);
      });
    }
  }

  function teamNoteHtml(team, labels) {
    var id = String((team && team.id) || '');
    var html = '';
    if (id && state.noteEditId === id && canDeletePost(team)) {
      html += '<div class="dom-note-edit" data-dom-note-edit="' + esc(id) + '">';
      html += '<textarea maxlength="240" rows="3" data-dom-note-text="' + esc(id) + '">' + esc(state.noteDraft || '') + '</textarea>';
      html += '<div class="dom-note-actions">';
      html += '<button type="button" class="dom-note-save" data-dom-note-save="' + esc(id) + '" data-dom-author-name="' + esc(team.author || '') + '"' + (state.noteBusy ? ' disabled' : '') + '>' + esc(labels.note_save || 'Save') + '</button>';
      html += '<button type="button" class="dom-note-cancel" data-dom-note-cancel="' + esc(id) + '"' + (state.noteBusy ? ' disabled' : '') + '>' + esc(labels.note_cancel || 'Cancel') + '</button>';
      html += '</div></div>';
      return html;
    }
    if (team && team.note) html += '<div class="dom-team-note">' + esc(team.note) + '</div>';
    return html;
  }

  function findPostedTeam(id) {
    id = String(id || '');
    var pools = [state.detail && state.detail.teams, state.authorPosts];
    var p;
    var i;
    for (p = 0; p < pools.length; p++) {
      var rows = pools[p] || [];
      for (i = 0; i < rows.length; i++) {
        if (rows[i] && String(rows[i].id || '') === id) return rows[i];
      }
    }
    return null;
  }

  function bindOwnNote(after) {
    var buttons = document.querySelectorAll('[data-dom-note]');
    var i;
    for (i = 0; i < buttons.length; i++) {
      buttons[i].addEventListener('click', function (ev) {
        ev.preventDefault();
        ev.stopPropagation();
        var id = ev.currentTarget.getAttribute('data-dom-note');
        var team = findPostedTeam(id);
        if (!id || !team || !canDeletePost(team)) return;
        state.noteEditId = id;
        state.noteDraft = String(team.note || '');
        if (typeof after === 'function') after();
        var box = document.querySelector('[data-dom-note-text="' + id + '"]');
        if (box) box.focus();
      });
    }
    var texts = document.querySelectorAll('[data-dom-note-text]');
    for (i = 0; i < texts.length; i++) {
      texts[i].addEventListener('input', function (ev) {
        state.noteDraft = ev.currentTarget.value;
      });
      texts[i].addEventListener('click', function (ev) { ev.stopPropagation(); });
    }
    var cancels = document.querySelectorAll('[data-dom-note-cancel]');
    for (i = 0; i < cancels.length; i++) {
      cancels[i].addEventListener('click', function (ev) {
        ev.preventDefault();
        ev.stopPropagation();
        state.noteEditId = '';
        state.noteDraft = '';
        if (typeof after === 'function') after();
      });
    }
    var saves = document.querySelectorAll('[data-dom-note-save]');
    for (i = 0; i < saves.length; i++) {
      saves[i].addEventListener('click', function (ev) {
        ev.preventDefault();
        ev.stopPropagation();
        var id = ev.currentTarget.getAttribute('data-dom-note-save');
        var authorName = ev.currentTarget.getAttribute('data-dom-author-name') || state.authorName || '';
        var box = document.querySelector('[data-dom-note-text="' + id + '"]');
        var note = box ? box.value : state.noteDraft;
        if (!id || state.noteBusy) return;
        state.noteBusy = true;
        state.noteDraft = note;
        fetch('/api/domination/teams/note?lang=' + encodeURIComponent(lang()), {
          method: 'POST',
          credentials: 'same-origin',
          cache: 'no-store',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            id: id,
            note: note,
            token: deleteTokenFor(id),
            author_token: authorTokenFor(authorName),
          }),
        }).then(function (r) { return r.json().then(function (d) { return { ok: r.ok, d: d }; }); })
          .then(function (res) {
            state.noteBusy = false;
            if (!res.ok) {
              window.alert((res.d && res.d.error) || 'Save failed');
              if (typeof after === 'function') after();
              return;
            }
            var team = findPostedTeam(id);
            if (team) team.note = (res.d && res.d.team && res.d.team.note) || '';
            state.noteEditId = '';
            state.noteDraft = '';
            if (typeof after === 'function') after();
          })
          .catch(function () {
            state.noteBusy = false;
            window.alert('Save failed');
            if (typeof after === 'function') after();
          });
      });
    }
  }

  function rememberLike(team) {
    var pools = [state.detail && state.detail.teams, state.authorPosts];
    pools.forEach(function (rows) {
      if (!rows) return;
      for (var i = 0; i < rows.length; i++) {
        if (rows[i] && rows[i].id === team.id) {
          rows[i].like_count = team.like_count;
          rows[i].liked = team.liked;
        }
      }
    });
  }

  function reorderLikedPosts() {
    var wrap = document.querySelector('#dominationRoot .dom-teams');
    if (!wrap) return;
    var cards = [];
    for (var i = 0; i < wrap.children.length; i++) {
      if (wrap.children[i].classList && wrap.children[i].classList.contains('dom-team--panel')) {
        cards.push(wrap.children[i]);
      }
    }
    var authorPage = cards.length && cards[0].hasAttribute('data-dom-diff');
    var before = cards.slice();
    cards.sort(function (a, b) {
      var likes = Number(b.getAttribute('data-dom-likes') || 0) - Number(a.getAttribute('data-dom-likes') || 0);
      if (likes) return likes;
      if (authorPage) {
        var diff = Number(a.getAttribute('data-dom-diff') || 0) - Number(b.getAttribute('data-dom-diff') || 0);
        if (diff) return diff;
        var stage = Number(a.getAttribute('data-dom-stage') || 0) - Number(b.getAttribute('data-dom-stage') || 0);
        if (stage) return stage;
        return String(a.getAttribute('data-dom-created') || '').localeCompare(String(b.getAttribute('data-dom-created') || ''));
      }
      return String(b.getAttribute('data-dom-created') || '').localeCompare(String(a.getAttribute('data-dom-created') || ''));
    });
    var same = true;
    for (var n = 0; n < cards.length; n++) {
      if (cards[n] !== before[n]) { same = false; break; }
    }
    if (same) return;
    cards.forEach(function (card) { wrap.appendChild(card); });
  }

  function likeIconUrl() {
    return imgUrl('/static/images/UI/Profile/UI_Profile_Achievements_Icon.webp');
  }

  function likeButtonHtml(team, labels) {
    if (!team || !team.id) return '';
    var liked = !!team.liked;
    var count = Number(team.like_count || 0);
    var label = labels.like_post || 'Like';
    return '<button type="button" class="dom-like' + (liked ? ' is-liked' : '') + '" data-dom-like="' + esc(team.id) + '" aria-pressed="' + (liked ? 'true' : 'false') + '" aria-label="' + esc(label) + '" title="' + esc(label) + '">' +
      '<span class="dom-like-burst" aria-hidden="true"></span>' +
      '<img src="' + esc(likeIconUrl()) + '" alt="">' +
      '<span class="dom-like-count">' + esc(String(count)) + '</span>' +
      '</button>';
  }

  function paintLikeButton(btn, team, pop) {
    if (!btn || !team) return;
    var liked = !!team.liked;
    btn.classList.toggle('is-liked', liked);
    btn.setAttribute('aria-pressed', liked ? 'true' : 'false');
    var count = btn.querySelector('.dom-like-count');
    if (count) count.textContent = String(Number(team.like_count || 0));
    if (pop && liked) playLikeMotion(btn);
  }

  function playLikeMotion(btn) {
    if (!btn) return;
    var reduce = false;
    try { reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (_) {}
    btn.classList.remove('is-pop');
    void btn.offsetWidth;
    if (reduce) return;
    btn.classList.add('is-pop');
    var burst = btn.querySelector('.dom-like-burst');
    if (burst) {
      burst.innerHTML = '';
      for (var i = 0; i < 8; i++) {
        var bit = document.createElement('i');
        bit.style.setProperty('--dx', String(((i % 2) ? 1 : -1) * (8 + (i * 3) % 16)) + 'px');
        bit.style.setProperty('--dy', String(-18 - (i * 5) % 22) + 'px');
        bit.style.setProperty('--delay', String((i % 4) * 18) + 'ms');
        burst.appendChild(bit);
      }
    }
    window.setTimeout(function () {
      btn.classList.remove('is-pop');
      if (burst) burst.innerHTML = '';
    }, 700);
  }

  var likeFlight = {};
  var likeQueued = {};
  var likeConfirmed = {};

  function applyLikeState(btn, liked, count, pop) {
    var team = { id: btn.getAttribute('data-dom-like'), liked: !!liked, like_count: Number(count || 0) };
    paintLikeButton(btn, team, !!pop && !!liked);
    rememberLike(team);
    var card = btn.closest ? btn.closest('.dom-team') : null;
    if (card) card.setAttribute('data-dom-likes', String(team.like_count));
    reorderLikedPosts();
  }

  function sendLike(id, liked) {
    if (likeFlight[id]) {
      likeQueued[id] = liked;
      return;
    }
    likeFlight[id] = true;
    fetch('/api/domination/teams/like?lang=' + encodeURIComponent(lang()), {
      method: 'POST',
      credentials: 'same-origin',
      cache: 'no-store',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ id: id, liked: liked }),
    }).then(function (r) { return r.json().then(function (d) { return { ok: r.ok, d: d }; }); })
      .then(function (res) {
        var btn = document.querySelector('[data-dom-like="' + id + '"]');
        var queued = Object.prototype.hasOwnProperty.call(likeQueued, id) ? likeQueued[id] : null;
        delete likeQueued[id];
        if (queued !== null && queued !== liked) {
          likeFlight[id] = false;
          sendLike(id, queued);
          return;
        }
        likeFlight[id] = false;
        if (!btn) return;
        if (!res.ok || !res.d || !res.d.team) {
          var back = likeConfirmed[id];
          if (back) applyLikeState(btn, back.liked, back.like_count, false);
          return;
        }
        likeConfirmed[id] = { liked: !!res.d.team.liked, like_count: Number(res.d.team.like_count || 0) };
        if ((btn.getAttribute('aria-pressed') === 'true') === !!res.d.team.liked) {
          applyLikeState(btn, res.d.team.liked, res.d.team.like_count, false);
        }
      })
      .catch(function () {
        likeFlight[id] = false;
        delete likeQueued[id];
        var btn = document.querySelector('[data-dom-like="' + id + '"]');
        var back = likeConfirmed[id];
        if (btn && back) applyLikeState(btn, back.liked, back.like_count, false);
      });
  }

  function bindLikes() {
    var buttons = document.querySelectorAll('[data-dom-like]');
    for (var i = 0; i < buttons.length; i++) {
      buttons[i].addEventListener('click', function (ev) {
        ev.preventDefault();
        ev.stopPropagation();
        var btn = ev.currentTarget;
        var id = btn.getAttribute('data-dom-like');
        if (!id) return;
        var next = btn.getAttribute('aria-pressed') !== 'true';
        var count = Number((btn.querySelector('.dom-like-count') || {}).textContent || 0);
        if (!likeConfirmed[id]) {
          likeConfirmed[id] = { liked: !next, like_count: count };
        }
        applyLikeState(btn, next, Math.max(0, count + (next ? 1 : -1)), true);
        sendLike(id, next);
      });
    }
  }

  function bindOwnDelete(after) {
    var labels = panelLabels();
    var buttons = document.querySelectorAll('[data-dom-delete]');
    for (var i = 0; i < buttons.length; i++) {
      buttons[i].addEventListener('click', function (ev) {
        ev.preventDefault();
        ev.stopPropagation();
        var btn = ev.currentTarget;
        var id = btn.getAttribute('data-dom-delete');
        var authorName = btn.getAttribute('data-dom-author-name') || state.authorName || '';
        if (!id || btn.disabled) return;
        if (!window.confirm(labels.delete_confirm || 'Delete this screenshot?')) return;
        btn.disabled = true;
        btn.textContent = labels.delete_busy || 'Deleting…';
        var card = btn.closest ? btn.closest('.dom-team') : null;
        if (card) card.setAttribute('data-dom-deleting', '1');
        fetch('/api/domination/teams/delete', {
          method: 'POST',
          credentials: 'same-origin',
          cache: 'no-store',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            id: id,
            token: deleteTokenFor(id),
            author_token: authorTokenFor(authorName),
          }),
        }).then(function (r) { return r.json().then(function (d) { return { ok: r.ok, d: d }; }); })
          .then(function (res) {
            if (!res.ok) {
              if (card) card.removeAttribute('data-dom-deleting');
              btn.disabled = false;
              btn.textContent = labels.delete_post || 'Delete';
              window.alert((res.d && res.d.error) || 'Delete failed');
              return;
            }
            forgetDeleteToken(id);
            if (card && card.parentNode) card.parentNode.removeChild(card);
            if (typeof after === 'function') return after();
          })
          .catch(function () {
            if (card) card.removeAttribute('data-dom-deleting');
            btn.disabled = false;
            btn.textContent = labels.delete_post || 'Delete';
            window.alert('Delete failed');
          });
      });
    }
  }

  function openAuthor(name, push) {
    name = String(name || '').trim();
    if (!name) {
      state.authorName = '';
      state.authorPosts = null;
      syncPath('', !!push);
      renderBrowse();
      return Promise.resolve();
    }
    state.stageId = null;
    state.detail = null;
    state.authorName = name;
    syncAuthorPath(name, !!push);
    renderAuthor();
    var boot = global.__GGEN_DOM_BOOT__;
    var authorReq = (boot && boot.author && boot.authorName === name && boot.lang === lang())
      ? boot.author
      : fetch('/api/domination/author?name=' + encodeURIComponent(name) + '&lang=' + encodeURIComponent(lang()), { cache: 'no-store' })
        .then(function (r) { return r.json().then(function (d) { return { ok: r.ok, d: d }; }); });
    var ownedReq = (boot && boot.owned && boot.authorName === name)
      ? boot.owned.then(function (res) {
        rememberOwnedIds((res && res.ok && res.d && res.d.ids) || [], true);
      })
      : refreshOwnedPosts(name);
    if (boot && boot.authorName === name) {
      boot.author = null;
      boot.owned = null;
    }
    var adminReq = refreshAdminStatus();
    return Promise.all([authorReq, ownedReq])
      .then(function (pair) {
        var res = pair[0];
        if (state.authorName !== name) return;
        state.authorPosts = (res.ok && res.d && res.d.posts) ? res.d.posts : [];
        if (res.ok && res.d && res.d.author) state.authorName = res.d.author;
        renderAuthor();
        return adminReq.then(function () {
          if (state.authorName !== name || !state.adminUnlocked) return;
          renderAuthor();
        });
      })
      .catch(function () {
        if (state.authorName !== name) return;
        state.authorPosts = [];
        renderAuthor();
      });
  }

  function renderAuthor() {
    clearToolbarBack();
    parkStageMapPanel();
    clearStageMapSurface();
    var root = document.getElementById('dominationRoot');
    if (!root) return;
    var season = currentSeason();
    applySceneBg(season && season.bg);
    var labels = panelLabels();
    var posts = state.authorPosts;
    var html = backBtnHtml();
    html += '<div class="dom-section-title">' + esc(state.authorName || '') + '</div>';
    html += '<p class="dom-hero-sub">' + esc(t('tab_stage') || 'Stages') + '</p>';
    html += '<div class="dom-teams">';
    if (!posts) html += '<div class="dom-empty">…</div>';
    else if (!posts.length) html += '<div class="dom-empty">—</div>';
    (posts || []).forEach(function (team) {
      if (!team || !teamPanelUrls(team).length) return;
      html += '<div class="dom-team dom-team--panel' + (teamPanelUrls(team).length > 1 ? ' dom-team--boss' : '') + ' dom-author-post" data-dom-open-stage="' + esc(team.stage_id || '') + '" data-dom-team="' + esc(team.id || '') + '" data-dom-likes="' + esc(String(Number(team.like_count || 0))) + '" data-dom-created="' + esc(team.created_at || '') + '" data-dom-diff="' + esc(String(Number(team.diff_sort || 0))) + '" data-dom-stage="' + esc(String(Number(team.stage_order || 0))) + '">';
      html += '<div class="dom-team-author"><span>' + esc(team.diff_name || '') + '</span><span>' + esc(team.stage_name || team.stage_id || '') + '</span>';
      html += likeButtonHtml(team, labels);
      if (canDeletePost(team)) {
        html += '<button type="button" class="dom-own-note" data-dom-note="' + esc(team.id) + '">' + esc(labels.note || 'Notes') + '</button>';
        html += '<button type="button" class="dom-own-delete" data-dom-delete="' + esc(team.id) + '" data-dom-author-name="' + esc(team.author || '') + '">' + esc(labels.delete_post || 'Delete') + '</button>';
      }
      if (state.adminUnlocked && team.id) {
        html += '<button type="button" class="dom-admin-remove" data-dom-remove="' + esc(team.id) + '">Remove</button>';
      }
      html += '</div>';
      html += teamNoteHtml(team, labels);
      html += teamPanelsHtml(team, labels);
      html += '</div>';
    });
    html += '</div>';
    root.innerHTML = html;
    placeBackBesideShare();
    var back = document.getElementById('domBackBtn');
    if (back) back.addEventListener('click', function () {
      state.authorName = '';
      state.authorPosts = null;
      syncPath('', true);
      renderBrowse();
    });
    bindPanelFrames();
    bindOwnDelete(function () { return openAuthor(state.authorName, false); });
    bindOwnNote(function () { renderAuthor(); });
    bindLikes();
    bindAdminRemove(null, function () { return openAuthor(state.authorName, false); });
    root.querySelectorAll('[data-dom-open-stage]').forEach(function (btn) {
      btn.addEventListener('click', function (ev) {
        if (ev.target && ev.target.closest && ev.target.closest('[data-dom-delete], [data-dom-remove], [data-dom-note], [data-dom-note-edit], [data-dom-like]')) return;
        var id = btn.getAttribute('data-dom-open-stage');
        if (id) openStage(id, true);
      });
    });
  }

  function bindAdminRemove(st, after) {
    var buttons = document.querySelectorAll('[data-dom-remove]');
    for (var i = 0; i < buttons.length; i++) {
      buttons[i].addEventListener('click', function (ev) {
        ev.preventDefault();
        ev.stopPropagation();
        var id = ev.currentTarget.getAttribute('data-dom-remove');
        if (!id || !window.confirm('Remove this post?')) return;
        fetch('/api/domination/admin/remove', {
          method: 'POST',
          credentials: 'same-origin',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ id: id }),
        }).then(function (r) { return r.json().then(function (d) { return { ok: r.ok, d: d }; }); })
          .then(function (res) {
            if (!res.ok) {
              window.alert((res.d && res.d.error) || 'Remove failed');
              return;
            }
            if (typeof after === 'function') return after();
            if (st && st.id) return openStage(st.id, false);
          });
      });
    }
  }

  function refreshPostedCp(teams, st) {
    var hq = !!(st && st.kind === 'hq');
    (teams || []).forEach(function (team) {
      if (Number(team && team.total_cp) > 0) return;
      sumJobs(formationCpJobs(team, hq)).then(function (total) {
        if (!state.detail || state.stageId !== st.id) return;
        team.total_cp = total;
        var card = team.id ? document.querySelector('.dom-team[data-dom-team="' + String(team.id).replace(/"/g, '') + '"]') : null;
        var num = card && card.querySelector('.dom-glance-cp-num');
        if (num) num.textContent = cpNum(total);
      });
    });
  }

  function refreshFormCp(st) {
    var form = state.form;
    if (!form) return;
    sumJobs(formationCpJobs(form, !!(st && st.kind === 'hq'))).then(function (total) {
      if (state.form !== form) return;
      paintCp('[data-dom-form-cp]', total);
    });
  }

  function pickTargetClass(kind, squad, idx, bag) {
    var p = state.pick;
    if (!p || p.kind !== kind) return '';
    if (kind === 'supporter') return p.bag === bag && Number(p.idx) === Number(idx) ? ' is-pick-target' : '';
    return p.squad === squad && Number(p.idx) === Number(idx) ? ' is-pick-target' : '';
  }

  function editThumbHtml(row, type, squad, idx, kind) {
    var pick = ' data-dom-pick="' + esc(kind) + '" data-squad="' + esc(squad) + '" data-idx="' + idx + '" role="button" tabindex="0"';
    var target = pickTargetClass(kind, squad, idx, '');
    if (!row || !(row.thum || row.thumb || row.portrait)) {
      return '<div class="dom-glance-add' + target + '"' + pick + '>+</div>';
    }
    return glanceThumbHtml(row, type).replace('<div class="dom-glance-thumb"', '<div class="dom-glance-thumb' + target + '"' + pick);
  }

  function editRowHtml(slots, kind, squad) {
    var html = '<div class="dom-glance-row">';
    (slots || []).forEach(function (slot, idx) {
      var row = kind === 'char' ? (slot && slot.charData) : (slot && slot.unitData);
      html += '<div class="dom-glance-cell">' + editThumbHtml(row, kind === 'char' ? 'char' : 'unit', squad, idx, kind === 'char' ? 'character' : 'unit');
      if (kind !== 'char' && slot && slot.unit_id) {
        html += lbCtrlHtml(t('tab_unit') || '', slot.unit_lb, unitLbMax(slot.unitData), 'unit|' + squad + '|' + idx, true);
      }
      html += '</div>';
    });
    return html + '</div>';
  }

  function editSuppHtml(entry, bag, idx) {
    var data = entry && (entry.data || entry);
    var filled = !!(entry && entry.id);
    var pick = ' data-dom-pick="supporter" data-supp="' + esc(bag) + '" data-idx="' + idx + '" role="button" tabindex="0"';
    var target = pickTargetClass('supporter', '', idx, bag);
    if (!filled || !data || !(data.portrait || data.art || data.thum || data.thumb)) {
      return '<div class="dom-glance-supp-add' + target + '"' + pick + '>' + esc(t('tb_pick_supp') || t('tab_supporter') || '') + '</div>';
    }
    var card = glanceSuppHtml(entry, true).replace('<div class="dom-glance-supp"', '<div class="dom-glance-supp' + target + '"' + pick);
    return '<div class="dom-glance-supp-edit">' + card +
      lbCtrlHtml(t('tab_supporter') || '', entry.lb, 3, 'supporter|' + bag + '|' + idx, true) + '</div>';
  }

  function editLineHtml(slots, squad, supps, bag, side) {
    var html = '<div class="dom-glance dom-glance--edit"><div class="dom-glance-board">';
    html += editRowHtml(slots, 'unit', squad);
    html += editRowHtml(slots, 'char', squad);
    html += '</div>';
    if (supps && supps.length) {
      html += '<div class="dom-glance-supps">';
      supps.forEach(function (s, i) { html += editSuppHtml(s, bag, i); });
      html += '</div>';
    }
    if (side) html += glanceSideHtml(0, 'data-dom-form-cp');
    html += '</div>';
    return html;
  }

  function panelLabels() {
    return (state.data && state.data.labels) || {};
  }

  function clearPanelPreview() {
    if (state.panelUrl) {
      try { URL.revokeObjectURL(state.panelUrl); } catch (e) {}
    }
    (state.panelSlots || []).forEach(function (slot) {
      if (slot && slot.url) {
        try { URL.revokeObjectURL(slot.url); } catch (e) {}
      }
    });
    if (state.panelConfirm && state.panelConfirm.url) {
      try { URL.revokeObjectURL(state.panelConfirm.url); } catch (e3) {}
    }
    state.panelBlob = null;
    state.panelUrl = null;
    state.panelConfirm = null;
    state.panelSlots = [];
    state.panelSlot = 0;
  }

  function expertBoss(st) {
    var diff = (state.detail && state.detail.difficulty) || null;
    return !!(st && st.kind === 'hq' && diff && String(diff.code || '') === 'expert');
  }

  function panelSlotCount(st) {
    return st && st.kind === 'hq' ? 4 : 1;
  }

  function ensurePanelSlots(st) {
    var n = panelSlotCount(st);
    if (!state.panelSlots) state.panelSlots = [];
    while (state.panelSlots.length < n) state.panelSlots.push(null);
    if (state.panelSlots.length > n) state.panelSlots.length = n;
  }

  function panelSlotsReady(st) {
    if (expertBoss(st) && state.panelConfirm && state.panelConfirm.blob) return true;
    ensurePanelSlots(st);
    var i;
    for (i = 0; i < panelSlotCount(st); i++) {
      if (!state.panelSlots[i] || !state.panelSlots[i].blob) return false;
    }
    return true;
  }

  function nextPanelSlot(st) {
    ensurePanelSlots(st);
    var n = panelSlotCount(st);
    var i;
    for (i = 0; i < n; i++) {
      if (!state.panelSlots[i] || !state.panelSlots[i].blob) return i;
    }
    var cur = Number(state.panelSlot);
    if (!isFinite(cur) || cur < 0 || cur >= n) cur = 0;
    return cur;
  }

  function panelDropHtml(slot, labels, multi) {
    var id = multi ? ('domPanelDrop' + slot) : 'domPanelDrop';
    var fileId = multi ? ('domPanelFile' + slot) : 'domPanelFile';
    var html = '<label class="dom-share-file dom-panel-drop" id="' + id + '" data-dom-slot="' + slot + '" tabindex="0">';
    html += '<input type="file" id="' + fileId + '" accept="image/*"' + (multi ? ' multiple' : '') + '>';
    var pick = multi
      ? 'Choose a screenshot or paste a copied image'
      : (labels.panel_pick || 'Choose a Sortie screen or paste a copied image');
    html += '<span>' + esc(pick) + '</span>';
    html += '</label>';
    return html;
  }

  function panelFormHtml(st, labels) {
    var html = '<form class="dom-form" id="domPanelForm">';
    html += '<div class="dom-section-title">' + esc(labels.reference_screenshots || 'Reference Screenshot') + '</div>';
    html += referenceShotsHtml(labels, st);
    ensurePanelSlots(st);
    if (expertBoss(st)) {
      html += '<div class="dom-boss-slot">';
      html += '<div class="dom-section-title">' + esc((state.data && state.data.hq_name) || '') + '</div>';
      html += panelDropHtml('confirm', labels, true);
      if (state.panelConfirm && state.panelConfirm.url) {
        html += '<img class="dom-panel-preview is-wide" alt="' + esc((state.data && state.data.hq_name) || '') + '" src="' + esc(state.panelConfirm.url) + '">';
      }
      html += '</div>';
    }
    if (st && st.kind === 'hq') {
      var caps = bossPanelCaptions(labels);
      var i;
      html += '<div class="dom-boss-slots">';
      for (i = 0; i < panelSlotCount(st); i++) {
        html += '<div class="dom-boss-slot">';
        html += '<div class="dom-section-title">' + esc(caps[i] || '') + '</div>';
        html += panelDropHtml(i, labels, true);
        if (state.panelSlots[i] && state.panelSlots[i].url) {
          html += '<img class="dom-panel-preview" alt="' + esc(caps[i] || '') + '" src="' + esc(state.panelSlots[i].url) + '">';
        }
        html += '</div>';
      }
      html += '</div>';
    } else {
      html += panelDropHtml(0, labels, false);
      if (state.panelUrl) html += '<img class="dom-panel-preview" alt="" src="' + esc(state.panelUrl) + '">';
    }
    html += panelProgressHtml();
    html += '<div class="dom-status" id="domPanelStatus">' + esc(state.panelBusy ? '' : (state.panelStatus || '')) + '</div>';
    html += '<label>' + esc(labels.credit_name || 'Name') + '</label>';
    html += '<input type="text" id="domPanelAuthor" maxlength="24" value="' + esc(state.panelAuthor || '') + '" autocomplete="nickname">';
    html += '<div class="dom-section-title dom-form-heading">' + esc(labels.note || 'Notes') + '</div>';
    html += '<textarea id="domPanelNote" maxlength="240" rows="3">' + esc(state.panelNote || '') + '</textarea>';
    html += '<button type="submit" class="dom-submit"' + (state.panelBusy ? ' disabled' : '') + '>Post team</button>';
    html += '</form>';
    return html;
  }

  function panelProgressHtml() {
    if (!state.panelBusy) return '';
    return '<div class="dom-panel-progress" id="domPanelProgress" role="status" aria-live="polite" aria-busy="true">' +
      '<div class="spinner" aria-hidden="true"></div>' +
      '<div class="dom-panel-progress-track" aria-hidden="true"><i></i></div>' +
      '</div>';
  }

  function setPanelBusy(kind) {
    state.panelBusy = kind || '';
    var form = document.getElementById('domPanelForm');
    var drops = form ? form.querySelectorAll('.dom-panel-drop') : [];
    var existing = document.getElementById('domPanelProgress');
    var d;
    if (state.panelBusy) {
      if (!existing && form) {
        var status = document.getElementById('domPanelStatus');
        var wrap = document.createElement('div');
        wrap.innerHTML = panelProgressHtml();
        var node = wrap.firstChild;
        if (status && status.parentNode) status.parentNode.insertBefore(node, status);
        else form.appendChild(node);
      }
      for (d = 0; d < drops.length; d++) drops[d].classList.add('is-busy');
      var btn = form && form.querySelector('.dom-submit');
      if (btn) btn.disabled = true;
      var statusEl = document.getElementById('domPanelStatus');
      if (statusEl) statusEl.textContent = '';
    } else {
      if (existing && existing.parentNode) existing.parentNode.removeChild(existing);
      for (d = 0; d < drops.length; d++) drops[d].classList.remove('is-busy');
      var submit = form && form.querySelector('.dom-submit');
      if (submit) submit.disabled = false;
    }
  }

  function panelStatusText(code) {
    var labels = panelLabels();
    var key = String(code || '');
    if (labels[key]) return labels[key];
    if (key === 'image' || key === 'encode' || key === 'panel_script') {
      return labels.panel_invalid || 'That image could not be used';
    }
    return key;
  }

  function takePanelFile(file, slot) {
    if (!file || !state.stageId || state.panelBusy) return;
    var found = stageById(state.stageId);
    var st = (state.detail && state.detail.stage) || (found && found.stage) || null;
    var index = Number(slot);
    if (!isFinite(index) || index < 0) index = nextPanelSlot(st);
    state.panelSlot = index;
    state.panelStatus = '';
    setPanelBusy('crop');
    ensurePanelReader().then(function (api) {
      if (expertBoss(st) && api.readConfirm) {
        return api.readConfirm(file).then(function (out) {
          out.confirm = true;
          return out;
        }).catch(function (err) {
          if (!err || err.message !== 'panel_missing') throw err;
          return api.readPanel(file);
        });
      }
      return api.readPanel(file);
    }).then(function (out) {
      rememberPanelFields();
      ensurePanelSlots(st);
      var url = URL.createObjectURL(out.blob);
      if (out.confirm) {
        if (state.panelConfirm && state.panelConfirm.url && state.panelConfirm.url !== url) {
          try { URL.revokeObjectURL(state.panelConfirm.url); } catch (e4) {}
        }
        state.panelConfirm = { blob: out.blob, url: url };
      } else {
        if (state.panelConfirm && state.panelConfirm.url) {
          try { URL.revokeObjectURL(state.panelConfirm.url); } catch (e5) {}
        }
        state.panelConfirm = null;
        var prev = state.panelSlots[index];
        if (prev && prev.url) {
          try { URL.revokeObjectURL(prev.url); } catch (e) {}
        }
        state.panelSlots[index] = { blob: out.blob, url: url };
        if (panelSlotCount(st) === 1) {
          if (state.panelUrl && state.panelUrl !== url) {
            try { URL.revokeObjectURL(state.panelUrl); } catch (e2) {}
          }
          state.panelBlob = out.blob;
          state.panelUrl = url;
        }
      }
      state.panelSlot = nextPanelSlot(st);
      state.panelStatus = '';
      state.panelBusy = '';
      if (state.stageId) renderDetail();
    }).catch(function (e) {
      state.panelBusy = '';
      state.panelStatus = panelStatusText(e && e.message || e);
      setPanelBusy('');
      var el = document.getElementById('domPanelStatus');
      if (el) el.textContent = state.panelStatus;
    });
  }

  function takePanelFiles(files, slot) {
    var list = [];
    var i;
    if (!files) return;
    for (i = 0; i < files.length; i++) {
      if (files[i]) list.push(files[i]);
    }
    if (!list.length) return;
    var found = stageById(state.stageId);
    var st = (state.detail && state.detail.stage) || (found && found.stage) || null;
    if (panelSlotCount(st) === 1 || list.length === 1) {
      takePanelFile(list[0], slot);
      return;
    }
    var start = Number(slot);
    if (!isFinite(start) || start < 0) start = 0;
    function step(n) {
      if (n >= list.length || start + n >= panelSlotCount(st)) return;
      if (state.panelBusy) {
        setTimeout(function () { step(n); }, 40);
        return;
      }
      takePanelFile(list[n], start + n);
      var wait = setInterval(function () {
        if (state.panelBusy) return;
        clearInterval(wait);
        if (state.panelStatus) return;
        step(n + 1);
      }, 40);
    }
    step(0);
  }

  function bindPanelForm(st) {
    var drops = document.querySelectorAll('#domPanelForm .dom-panel-drop');
    var i;
    for (i = 0; i < drops.length; i++) {
      (function (drop) {
        var slot = Number(drop.getAttribute('data-dom-slot') || '0');
        var input = drop.querySelector('input[type=file]');
        if (input) input.addEventListener('change', function () {
          if (input.files && input.files.length) takePanelFiles(input.files, slot);
        });
        drop.addEventListener('focus', function () { state.panelSlot = slot; });
        drop.addEventListener('dragover', function (ev) {
          ev.preventDefault();
          drop.classList.add('is-drag');
        });
        drop.addEventListener('dragleave', function () {
          drop.classList.remove('is-drag');
        });
        drop.addEventListener('drop', function (ev) {
          ev.preventDefault();
          drop.classList.remove('is-drag');
          var files = ev.dataTransfer && ev.dataTransfer.files;
          if (files && files.length) takePanelFiles(files, slot);
        });
      })(drops[i]);
    }
    var author = document.getElementById('domPanelAuthor');
    if (author) author.addEventListener('input', function () {
      state.panelAuthor = author.value;
    });
    var note = document.getElementById('domPanelNote');
    if (note) note.addEventListener('input', function () {
      state.panelNote = note.value;
    });
    var form = document.getElementById('domPanelForm');
    if (!form) return;
    form.addEventListener('submit', function (ev) {
      ev.preventDefault();
      var status = document.getElementById('domPanelStatus');
      var authorEl = document.getElementById('domPanelAuthor');
      state.panelAuthor = authorEl ? authorEl.value : state.panelAuthor;
      var noteEl = document.getElementById('domPanelNote');
      state.panelNote = noteEl ? noteEl.value : state.panelNote;
      if (!panelSlotsReady(st)) {
        state.panelStatus = panelStatusText(st && st.kind === 'hq' ? 'boss_panels_required' : 'panel_missing');
        if (status) status.textContent = state.panelStatus;
        return;
      }
      var body = new FormData();
      body.append('stage_id', st.id);
      body.append('author', state.panelAuthor || '');
      body.append('note', state.panelNote || '');
      body.append('author_token', authorTokenFor(state.panelAuthor || ''));
      if (expertBoss(st) && state.panelConfirm && state.panelConfirm.blob) {
        var confirmBlob = state.panelConfirm.blob;
        var confirmExt = (confirmBlob.type || '').indexOf('jpeg') >= 0 ? 'jpg' : 'webp';
        body.append('panel', confirmBlob, 'panel.' + confirmExt);
      } else if (st && st.kind === 'hq') {
        var s;
        for (s = 0; s < panelSlotCount(st); s++) {
          var blob = state.panelSlots[s].blob;
          var bossExt = (blob.type || '').indexOf('jpeg') >= 0 ? 'jpg' : 'webp';
          body.append('panel_' + (s + 1), blob, 'panel_' + (s + 1) + '.' + bossExt);
        }
      } else {
        var ext = (state.panelBlob.type || '').indexOf('jpeg') >= 0 ? 'jpg' : 'webp';
        body.append('panel', state.panelBlob, 'panel.' + ext);
      }
      setPanelBusy('post');
      fetch('/api/domination/teams?lang=' + encodeURIComponent(lang()), {
        method: 'POST',
        body: body,
      }).then(function (r) { return r.json().then(function (d) { return { ok: r.ok, d: d }; }); })
        .then(function (res) {
          if (!res.ok) {
            state.panelBusy = '';
            state.panelStatus = panelStatusText((res.d && res.d.error) || 'error');
            setPanelBusy('');
            if (status) status.textContent = state.panelStatus;
            return;
          }
          clearPanelPreview();
          state.panelBusy = '';
          state.panelStatus = '';
          state.panelNote = '';
          if (res.d && res.d.team && res.d.delete_token) rememberDeleteToken(res.d.team.id, res.d.delete_token);
          if (res.d && res.d.author_token) rememberAuthorToken(state.panelAuthor || (res.d.team && res.d.team.author) || '', res.d.author_token);
          return openStage(st.id, false);
        })
        .catch(function (e) {
          state.panelBusy = '';
          state.panelStatus = String(e && e.message || e);
          setPanelBusy('');
          if (status) status.textContent = state.panelStatus;
        });
    });
  }

  function bindPasteOnce() {
    if (state._pasteBound) return;
    state._pasteBound = true;
    document.addEventListener('paste', function (ev) {
      if (!state.stageId || !document.getElementById('domPanelForm')) return;
      var items = ev.clipboardData && ev.clipboardData.items;
      if (!items) return;
      var i;
      for (i = 0; i < items.length; i++) {
        if (items[i] && items[i].type && items[i].type.indexOf('image/') === 0) {
          var file = items[i].getAsFile();
          if (file) {
            ev.preventDefault();
            var found = stageById(state.stageId);
            var st = (state.detail && state.detail.stage) || (found && found.stage) || null;
            takePanelFile(file, nextPanelSlot(st));
          }
          return;
        }
      }
    });
  }

  function formHtml(st, labels) {
    if (!state.form) state.form = emptyForm(st);
    var f = state.form;
    var html = '<form class="dom-form" id="domTeamForm">';
    html += '<label>Name</label><input type="text" id="domAuthor" maxlength="24" value="' + esc(f.author) + '" autocomplete="nickname">';
    html += '<label>Note</label><textarea id="domNote" maxlength="240" rows="2">' + esc(f.note) + '</textarea>';
    html += '<div class="dom-tb-board">';
    if (st.kind === 'hq') html += '<div class="dom-section-title">' + esc(labels.squad1 || t('tb_squad1') || '') + '</div>';
    html += editLineHtml(f.squad1, 'squad1', st.kind === 'hq' ? [] : f.supporters, 'supporters', st.kind !== 'hq');
    if (st.kind === 'hq') {
      html += '<div class="dom-section-title">' + esc(labels.squad2 || t('tb_squad2') || '') + '</div>';
      html += editLineHtml(f.squad2, 'squad2', [], '');
      html += '<div class="dom-section-title">' + esc(labels.main_supporters || '') + '</div>';
      html += '<div class="dom-glance dom-glance--edit"><div class="dom-glance-supps">';
      f.main_supporters.forEach(function (s, i) { html += editSuppHtml(s, 'main_supporters', i); });
      html += '</div>' + glanceSideHtml(0, 'data-dom-form-cp') + '</div>';
      html += '<div class="dom-section-title">' + esc(labels.sub_supporters || '') + '</div>';
      html += '<div class="dom-glance dom-glance--edit"><div class="dom-glance-supps">';
      f.sub_supporters.forEach(function (s, i) { html += editSuppHtml(s, 'sub_supporters', i); });
      html += '</div></div>';
      html += '<div class="dom-section-title">' + esc(labels.reserves || '') + '</div>';
      html += editLineHtml(f.reserves, 'reserves', [], '');
    }
    html += '</div>';
    html += '<button type="submit" class="dom-submit">Post team</button><div class="dom-status" id="domFormStatus"></div></form>';
    return html;
  }

  function rememberPanelFields() {
    var author = document.getElementById('domPanelAuthor');
    var note = document.getElementById('domPanelNote');
    if (author) state.panelAuthor = author.value;
    if (note) state.panelNote = note.value;
  }

  function rememberFields() {
    var f = state.form;
    if (!f) return;
    var author = document.getElementById('domAuthor');
    var note = document.getElementById('domNote');
    if (author) f.author = author.value;
    if (note) f.note = note.value;
    f.medals = 3;
  }

  function slotFilled(kind, meta) {
    var f = state.form;
    if (!f || !meta) return false;
    if (kind === 'supporter') {
      var bag = f[meta.bag];
      return !!(bag && bag[meta.idx] && bag[meta.idx].id);
    }
    var slot = f[meta.squad] && f[meta.squad][meta.idx];
    if (!slot) return false;
    return kind === 'character' ? !!slot.character_id : !!slot.unit_id;
  }

  function squadSlots(squad) {
    var f = state.form;
    return (f && f[squad]) || [];
  }

  function nextEmptyUnit(squad, fromIdx) {
    var slots = squadSlots(squad);
    var n = slots.length;
    if (!n) return null;
    for (var step = 1; step <= n; step++) {
      var idx = (fromIdx + step) % n;
      if (!slots[idx].unit_id) return { kind: 'unit', squad: squad, idx: idx, run: true };
    }
    return null;
  }

  function nextEmptyCharacter(squad, fromIdx) {
    var slots = squadSlots(squad);
    var n = slots.length;
    if (!n) return null;
    for (var step = 0; step < n; step++) {
      var idx = (fromIdx + step) % n;
      if (slots[idx].unit_id && !slots[idx].character_id) {
        return { kind: 'character', squad: squad, idx: idx, run: true };
      }
    }
    return null;
  }

  function nextEmptySupporter(bag, fromIdx) {
    var rows = (state.form && state.form[bag]) || [];
    var n = rows.length;
    if (!n) return null;
    for (var step = 1; step <= n; step++) {
      var idx = (fromIdx + step) % n;
      if (!rows[idx].id) return { kind: 'supporter', bag: bag, idx: idx, run: true };
    }
    return null;
  }

  function outpostSupporterStart() {
    var rows = (state.form && state.form.supporters) || [];
    for (var i = 0; i < rows.length; i++) {
      if (!rows[i].id) return { kind: 'supporter', bag: 'supporters', idx: i, run: true };
    }
    return null;
  }

  function nextInRun(pending) {
    if (!pending || !pending.run) return null;
    if (pending.kind === 'unit') {
      return nextEmptyUnit(pending.squad, pending.idx)
        || nextEmptyCharacter(pending.squad, 0)
        || ((pending.squad === 'squad1') ? outpostSupporterStart() : null);
    }
    if (pending.kind === 'character') {
      return nextEmptyCharacter(pending.squad, pending.idx + 1)
        || ((pending.squad === 'squad1') ? outpostSupporterStart() : null);
    }
    if (pending.kind === 'supporter') return nextEmptySupporter(pending.bag, pending.idx);
    return null;
  }

  function currentPickId() {
    var p = state.pick;
    var f = state.form;
    if (!p || !f) return '';
    if (p.kind === 'supporter') {
      var row = f[p.bag] && f[p.bag][p.idx];
      return row && row.id ? String(row.id) : '';
    }
    var slot = f[p.squad] && f[p.squad][p.idx];
    if (!slot) return '';
    return String(p.kind === 'character' ? (slot.character_id || '') : (slot.unit_id || ''));
  }

  function isTaken(kind, id) {
    var sid = String(id == null ? '' : id);
    if (!sid || !state.form) return false;
    if (sid === currentPickId()) return false;
    var f = state.form;
    var hit = false;
    function slots(arr, field) {
      (arr || []).forEach(function (s) {
        if (s && String(s[field] || '') === sid) hit = true;
      });
    }
    function supps(arr) {
      (arr || []).forEach(function (s) {
        if (s && String(s.id || '') === sid) hit = true;
      });
    }
    if (kind === 'unit') {
      slots(f.squad1, 'unit_id');
      slots(f.squad2, 'unit_id');
      slots(f.reserves, 'unit_id');
    } else if (kind === 'character') {
      slots(f.squad1, 'character_id');
      slots(f.squad2, 'character_id');
      slots(f.reserves, 'character_id');
    } else if (kind === 'supporter') {
      supps(f.supporters);
      supps(f.main_supporters);
      supps(f.sub_supporters);
    }
    return hit;
  }

  function syncPickerChrome() {
    var ov = document.getElementById('tbPickerOverlay');
    var open = !!(ov && ov.classList.contains('active') && state.pick);
    document.body.classList.toggle('dom-picker-open', open);
    var head = document.querySelector('#tbPickerOverlay .tb-picker-head');
    var hint = document.getElementById('domPickerHint');
    if (!open || !head) {
      if (hint) hint.remove();
      return;
    }
    if (!hint) {
      hint = document.createElement('div');
      hint.id = 'domPickerHint';
      hint.className = 'dom-pick-hint';
      head.insertBefore(hint, head.firstChild);
    }
    var kind = state.pick.kind;
    var label = kind === 'character' ? (t('tab_char') || t('dc_pick_char') || '')
      : kind === 'supporter' ? (t('tab_supporter') || t('tb_pick_supp') || '')
      : (t('tab_unit') || t('dc_pick_unit') || '');
    hint.textContent = label + ' · ' + String((state.pick.idx | 0) + 1);
  }

  function openDomPicker(kind, meta) {
    rememberFields();
    state.pick = meta || null;
    state.pickerUnit = null;
    if (kind === 'character' && meta && meta.squad) {
      var slot = state.form && state.form[meta.squad] && state.form[meta.squad][meta.idx];
      state.pickerUnit = slot && slot.unitData || null;
      if (!slot || !slot.unit_id) {
        kind = 'unit';
        state.pick = { kind: 'unit', squad: meta.squad, idx: meta.idx, run: !!(meta && meta.run), replaceOnly: !!(meta && meta.replaceOnly) };
      }
    }
    if (typeof global.openTbPicker !== 'function') return;
    state.holdPick = true;
    global.openTbPicker(kind === 'character' ? 'character' : kind, null);
    state.holdPick = false;
    syncPickerChrome();
    if (state.form) renderDetail();
  }

  function continuePick() {
    var next = state.pick;
    if (!next) return;
    function go() {
      if (!state.pick || state.pick.kind !== next.kind || Number(state.pick.idx) !== Number(next.idx)) return;
      if (next.kind === 'character') {
        var slot = state.form && state.form[next.squad] && state.form[next.squad][next.idx];
        state.pickerUnit = slot && slot.unitData || null;
      }
      var ov = document.getElementById('tbPickerOverlay');
      var curType = global.S && global.S.tb && global.S.tb.picker && global.S.tb.picker.type;
      var want = next.kind === 'character' ? 'character' : next.kind;
      if (ov && ov.classList.contains('active') && curType === want) {
        var inp = document.getElementById('tbPickerSearch');
        var hadQuery = !!(inp && String(inp.value || '').trim());
        if (inp) inp.value = '';
        syncPickerChrome();
        if (hadQuery && want === 'supporter' && typeof global._tbDoSupporterPickerSearch === 'function') global._tbDoSupporterPickerSearch();
        else if (hadQuery && typeof global._tbDoPickerSearch === 'function') global._tbDoPickerSearch();
        else if (typeof global.filterTbPickerList === 'function') global.filterTbPickerList();
        if (inp) setTimeout(function () { inp.focus(); }, 30);
        if (state.form) renderDetail();
        return;
      }
      openDomPicker(next.kind, next);
    }
    if (next.kind === 'character') {
      var slot = state.form && state.form[next.squad] && state.form[next.squad][next.idx];
      if (slot && slot.unit_id && !slot.unitData) {
        Promise.all(state.pending.slice()).then(go).catch(go);
        return;
      }
    }
    go();
  }

  function bindForm(st) {
    var form = document.getElementById('domTeamForm');
    if (!form) return;
    form.addEventListener('submit', function (ev) {
      ev.preventDefault();
      submitForm(st);
    });
    form.addEventListener('click', function (ev) {
      var lbHit = ev.target.closest('[data-dom-lb]');
      if (lbHit && form.contains(lbHit)) {
        ev.preventDefault();
        ev.stopPropagation();
        applyLbChoice(lbHit.getAttribute('data-dom-lb'), Number(lbHit.getAttribute('data-lb') || 0));
        return;
      }
      var hit = ev.target.closest('[data-dom-pick]');
      if (!hit || !form.contains(hit)) return;
      ev.preventDefault();
      ev.stopPropagation();
      var kind = hit.getAttribute('data-dom-pick');
      if (kind === 'supporter') {
        var suppMeta = { kind: 'supporter', bag: hit.getAttribute('data-supp'), idx: Number(hit.getAttribute('data-idx') || 0) };
        suppMeta.replaceOnly = slotFilled('supporter', suppMeta);
        suppMeta.run = !suppMeta.replaceOnly;
        openDomPicker('supporter', suppMeta);
        return;
      }
      var slotMeta = { kind: kind, squad: hit.getAttribute('data-squad'), idx: Number(hit.getAttribute('data-idx') || 0) };
      slotMeta.replaceOnly = slotFilled(kind, slotMeta);
      slotMeta.run = !slotMeta.replaceOnly;
      openDomPicker(kind, slotMeta);
    });
  }

  function applyLbChoice(spec, tier) {
    var parts = String(spec || '').split('|');
    var kind = parts[0];
    var f = state.form;
    if (!f) return;
    rememberFields();
    if (kind === 'supporter') {
      var bag = f[parts[1]];
      var entry = bag && bag[Number(parts[2] || 0)];
      if (!entry || !entry.id) return;
      entry.lb = clampLb(tier, 3);
    } else {
      var slot = f[parts[1]] && f[parts[1]][Number(parts[2] || 0)];
      if (!slot || kind === 'character') return;
      slot.unit_lb = clampLb(tier, unitLbMax(slot.unitData));
    }
    renderDetail();
  }

  function fetchEntity(kind, id) {
    var path = kind === 'character' ? 'character' : kind === 'supporter' ? 'supporter' : 'unit';
    var url = '/api/' + path + '/' + encodeURIComponent(id) + '?lang=' + encodeURIComponent(lang());
    if (typeof global.fetchDetailPayload === 'function' && kind !== 'supporter') {
      return global.fetchDetailPayload(kind === 'character' ? 'character' : 'unit', id, {});
    }
    return fetch(url, { cache: 'no-store' }).then(function (r) { return r.json(); });
  }

  function takePick(id) {
    if (!state.pick) return false;
    var pending = state.pick;
    var sid = String(id == null ? '' : id).trim();
    if (!sid || !state.form) {
      state.pick = null;
      return true;
    }
    var kind = pending.kind;
    if (kind === 'supporter') {
      var bag = state.form[pending.bag];
      if (bag && bag[pending.idx]) bag[pending.idx] = { id: sid, lb: 3, data: bag[pending.idx].data || null };
    } else {
      var squad = state.form[pending.squad];
      var slot = squad && squad[pending.idx];
      if (slot) {
        if (kind === 'character') {
          slot.character_id = sid;
          slot.character_lb = 3;
        } else {
          slot.unit_id = sid;
          slot.unit_lb = 3;
        }
      }
    }
    var req = fetchEntity(kind, sid).then(function (d) {
      if (!d || d.error || !state.form) return;
      if (kind === 'supporter') {
        var bagNow = state.form[pending.bag];
        if (bagNow && bagNow[pending.idx] && String(bagNow[pending.idx].id) === sid) {
          bagNow[pending.idx] = { id: sid, lb: 3, data: d };
        }
      } else {
        var squadNow = state.form[pending.squad];
        var slotNow = squadNow && squadNow[pending.idx];
        if (!slotNow) return;
        if (kind === 'character') {
          if (String(slotNow.character_id) !== sid) return;
          slotNow.charData = d;
        } else {
          if (String(slotNow.unit_id) !== sid) return;
          slotNow.unitData = d;
          slotNow.unit_lb = clampLb(3, unitLbMax(d));
          if (slotNow.charData && typeof global._tbCharAllowedOnUnit === 'function' && !global._tbCharAllowedOnUnit(slotNow.charData, d)) {
            slotNow.character_id = '';
            slotNow.character_lb = 3;
            slotNow.charData = null;
          }
        }
      }
      renderDetail();
    }).catch(function () {});
    state.pending.push(req);
    req.then(function () {
      state.pending = state.pending.filter(function (p) { return p !== req; });
    });
    var next = pending.replaceOnly ? null : nextInRun(pending);
    if (next) {
      state.pick = next;
      return 'continue';
    }
    state.pick = null;
    state.pickRun = null;
    return true;
  }

  function submitForm(st) {
    var f = state.form || emptyForm(st);
    var authorEl = document.getElementById('domAuthor');
    var noteEl = document.getElementById('domNote');
    var status = document.getElementById('domFormStatus');
    rememberFields();
    f.author = authorEl ? authorEl.value : f.author;
    f.note = noteEl ? noteEl.value : f.note;
    f.medals = 3;
    function filled(slots) {
      return (slots || []).filter(function (s) { return s.unit_id; }).map(function (s) {
        return {
          unit_id: s.unit_id,
          character_id: s.character_id || '',
          unit_lb: clampLb(s.unit_lb, unitLbMax(s.unitData)),
        };
      });
    }
    function suppIds(rows) {
      return (rows || []).filter(function (s) { return s && s.id; }).map(function (s) {
        return { id: s.id, lb: clampLb(s.lb, 3) };
      });
    }
    var body = {
      stage_id: st.id,
      author: f.author,
      note: f.note,
      squad1: filled(f.squad1),
      squad2: filled(f.squad2),
      supporters: suppIds(f.supporters),
      main_supporters: suppIds(f.main_supporters),
      sub_supporters: suppIds(f.sub_supporters),
      reserves: filled(f.reserves),
      medals: 3,
    };
    if (status) status.textContent = '…';
    fetch('/api/domination/teams?lang=' + encodeURIComponent(lang()), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    }).then(function (r) { return r.json().then(function (d) { return { ok: r.ok, d: d }; }); })
      .then(function (res) {
        if (!res.ok) {
          if (status) status.textContent = (res.d && res.d.error) || 'error';
          return;
        }
        if (state.shareEdit && state.share) {
          state.shareEdit = null;
          state.stageId = null;
          state.detail = null;
          renderShare();
          return;
        }
        state.form = emptyForm(st);
        return openStage(st.id, false);
      })
      .catch(function (e) {
        if (status) status.textContent = String(e && e.message || e);
      });
  }

  function openStage(stageId, push) {
    var nextStageId = String(stageId || '');
    if (String(state.stageId || '') !== nextStageId) {
      state.mapStageId = null;
      state.mapPayloads = {};
      state.mapFetchToken += 1;
      state.mapExpanded = false;
    }
    state.authorName = '';
    state.authorPosts = null;
    state.stageId = nextStageId;
    var found = stageById(state.stageId);
    if (found) {
      state.diffId = found.diff.id;
      state.stageId = found.stage.id;
    }
    if (!state.detail || String((state.detail.stage && state.detail.stage.id) || '') !== String(state.stageId || '')) {
      state.detail = null;
    }
    if (!state.form || !found || (state.form && found && state.stageId !== (state.detail && state.detail.stage && state.detail.stage.id))) {
      if (found) state.form = emptyForm(found.stage);
      clearPanelPreview();
      state.panelStatus = '';
    }
    syncPath(state.stageId, !!push);
    renderDetail();
    var boot = global.__GGEN_DOM_BOOT__;
    var bootMatch = !!(boot && String(boot.stageId || '') === String(state.stageId) && boot.lang === lang());
    var stageReq = (bootMatch && boot.stage)
      ? boot.stage
      : fetch('/api/domination/stage/' + encodeURIComponent(state.stageId) + '?lang=' + encodeURIComponent(lang()), { cache: 'no-store' })
        .then(function (r) { return r.json(); });
    var bootOwned = (bootMatch && boot.owned) ? boot.owned : null;
    if (boot && boot.stage) boot.stage = null;
    if (boot && boot.owned && bootMatch) boot.owned = null;
    var adminReq = refreshAdminStatus();
    return stageReq
      .then(function (d) {
        if (d && d.stage) {
          state.detail = d;
          var ownedReq = bootOwned
            ? Promise.resolve(bootOwned).then(function (res) {
              if (res && res.ok) {
                rememberOwnedIds((res.d && res.d.ids) || [], true);
                return;
              }
              return refreshOwnedForTeams(d.teams || []);
            })
            : refreshOwnedForTeams(d.teams || []);
          return ownedReq.then(function () {
            if (String(state.stageId || '') !== String(d.stage.id || state.stageId || '')) return;
            renderDetail();
            return adminReq.then(function () {
              if (String(state.stageId || '') !== String(d.stage.id || state.stageId || '')) return;
              if (state.adminUnlocked) renderDetail();
            });
          });
        }
      });
  }

  var catalogInflight = null;
  var catalogInflightLang = '';

  function catalogPromise(wantLang) {
    if (catalogInflight && catalogInflightLang === wantLang) return catalogInflight;
    var boot = global.__GGEN_DOM_BOOT__;
    var req = (boot && boot.catalog && boot.lang === wantLang)
      ? boot.catalog
      : fetch('/api/domination?lang=' + encodeURIComponent(wantLang)).then(function (r) { return r.json(); });
    if (boot && boot.catalog && boot.lang === wantLang) boot.catalog = null;
    catalogInflightLang = wantLang;
    catalogInflight = Promise.resolve(req).then(function (d) {
      if (!d) throw new Error('domination catalog');
      state.data = d;
      state.lang = wantLang;
      return d;
    }).then(function (d) {
      catalogInflight = null;
      return d;
    }, function (err) {
      catalogInflight = null;
      throw err;
    });
    return catalogInflight;
  }

  var loadInflight = null;
  var loadInflightKey = '';

  function load(opts) {
    opts = opts || {};
    setActive(true);
    if (window.ESimulator && typeof window.ESimulator.hide === 'function') window.ESimulator.hide();
    var wantLang = lang();
    if (state.rewardLang && state.rewardLang !== wantLang) {
      state.rewards = null;
      state.rewardLang = null;
      state.rewardView = null;
    }
    var stageFromPath = opts.stageId || '';
    if (!stageFromPath) {
      var m = String(location.pathname || '').match(/^\/domination\/(\d{6,20})\/?$/);
      if (m) stageFromPath = m[1];
    }
    var authorFromPath = stageFromPath ? '' : (opts.author || authorFromLocation());
    var loadKey = wantLang + '|' + (stageFromPath || '') + '|' + (authorFromPath || '');
    if (loadInflight && loadInflightKey === loadKey) return loadInflight;
    var ready = state.data && state.lang === wantLang
      ? Promise.resolve(state.data)
      : catalogPromise(wantLang);
    loadInflightKey = loadKey;
    loadInflight = ready.then(function () {
      if (stageFromPath) return openStage(stageFromPath, false);
      if (authorFromPath) return openAuthor(authorFromPath, false);
      state.stageId = null;
      state.detail = null;
      state.authorName = '';
      state.authorPosts = null;
      renderBrowse();
    }).catch(function (e) {
      var root = document.getElementById('dominationRoot');
      if (root) root.innerHTML = '<div class="dom-empty">' + esc(String(e && e.message || e)) + '</div>';
    }).then(function (v) {
      if (loadInflightKey === loadKey) {
        loadInflight = null;
        loadInflightKey = '';
      }
      return v;
    });
    return loadInflight;
  }

  function cancelPick() {
    var had = !!state.pick;
    state.pick = null;
    state.pickerUnit = null;
    state.pickRun = null;
    state.holdPick = false;
    document.body.classList.remove('dom-picker-open');
    if (had && state.stageId && state.form && document.getElementById('domTeamForm')) renderDetail();
  }

  function hide() {
    cancelPick();
    state.share = null;
    state.shareEdit = null;
    state.rewardView = null;
    state.authorName = '';
    state.authorPosts = null;
    state.diffId = null;
    state.mapStageId = null;
    state.mapPayloads = null;
    state.mapExpanded = false;
    clearStageMapSurface();
    if (typeof global.closeTbPicker === 'function') global.closeTbPicker();
    clearSceneBg();
    setActive(false);
  }

  global.GgenDomination = {
    load: load,
    hide: hide,
    openStage: openStage,
    remountStageMap: remountStageMap,
    takePick: takePick,
    cancelPick: cancelPick,
    continuePick: continuePick,
    isTaken: isTaken,
    get pickerUnit() { return state.pickerUnit; },
    get picking() { return !!state.pick; },
    get holdPick() { return !!state.holdPick; },
  };
})(window);
