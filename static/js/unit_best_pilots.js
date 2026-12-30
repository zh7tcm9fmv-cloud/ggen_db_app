(function (global) {
  'use strict';

  var SHINN_EX_CHAR_ID = '1330000103';
  var shinnPortraitUrl = '';

  var RANK_MODES = ['super_crit', 'crit', 'normal'];
  var RANK_MODE_DMG = {
    super_crit: 'super_crit_dmg',
    crit: 'crit_dmg',
    normal: 'normal_dmg'
  };
  /* Rank metric → sim vigor (same as /msy RANK_MODES). */
  var RANK_MODE_VIGOR = {
    super_crit: { key: 'super', labelKey: 'dc_vigor_super', icon: '/static/images/UI/ui_tention_up_03.webp' },
    crit: { key: 'max', labelKey: 'dc_vigor_max', icon: '/static/images/UI/ui_tention_up_01.webp' },
    normal: { key: 'high', labelKey: 'dc_vigor_high', icon: '/static/images/UI/ui_tention_up_02.webp' }
  };
  var RANK_MODE_LABEL = {
    super_crit: 'msy_metric_super_crit',
    crit: 'msy_metric_crit',
    normal: 'msy_metric_normal'
  };
  var RANK_MODE_ICON = {
    super_crit: '/static/images/UI/UI_Battle_MapUI_Label_SuperCritical.webp',
    crit: '/static/images/UI/UI_Battle_MapUI_Label_Critical.webp',
    normal: '/static/images/UI/UI_Battle_MapUI_Label_Normal.webp'
  };
  var ATTACK_ROLE_ID = '1';
  var DEFENSE_ROLE_ID = '2';
  var SUPPORT_ROLE_ID = '3';
  var ROLE_FILTER_ICONS = {
    '1': '/static/images/UI/UI_Common_TypeIcon_Attack_M.webp',
    '2': '/static/images/UI/UI_Common_TypeIcon_Defense_M.webp',
    '3': '/static/images/UI/UI_Common_TypeIcon_Support_M.webp'
  };

  var state = {
    open: false,
    unitId: null,
    loading: false,
    loaded: false,
    loadGen: 0,
    // all | no_ur | ur_only (cycle on the UR rarity filter button)
    urMode: 'all',
    excludeShinn: false,
    // all | same | support (support only offered on Attack units)
    roleMode: 'all',
    rankMode: 'super_crit',
    // Active skills in damage ranking (false = fair skills-off Top 10)
    skillsOn: true,
    // Support Attack/Counter MS ATK % board (any unit role; skills on; per-ability MS gates)
    supportCounterOn: false,
    // damage | defender (defender only on Defense-role units)
    boardKind: 'damage',
    isDefenseUnit: false,
    // lang:unitId -> { modes: { super_crit, crit, normal }, ... }
    cache: {},
    // lang:unitId -> in-flight Promise<entry|null> (shared by prefetch + panel open)
    inflight: {},
    // AbortController for the latest Top‑10 fetch (cancel on unit switch / close)
    fetchAbort: null,
    defenderTiers: null,
    defenderTiersPromise: null,
    // { name, power, ... } from published BSP weapon_info
    weaponInfo: null
  };

  function currentLang() {
    return (global.S && global.S.lang) || 'EN';
  }

  function appVersion() {
    return String(global.__GGEN_APP_VERSION__ || '');
  }

  function cacheKey(unitId) {
    // Include deploy + this script's ?v= so Support×UR field wiring isn't stuck on an old entry.
    // sac6: Attack MS S.Attack toggle on ungated SAC cards only (not filter bar).
    return appVersion() + ':' + scriptVersion() + ':sac6:' + currentLang() + ':' + String(unitId || '');
  }

  function getCachedEntry(unitId) {
    return state.cache[cacheKey(unitId)] || null;
  }

  function setCachedEntry(unitId, entry) {
    if (!unitId || !entry) return;
    state.cache[cacheKey(unitId)] = entry;
  }

  function abortActiveFetch() {
    try {
      if (state.fetchAbort) state.fetchAbort.abort();
    } catch (_) {}
    state.fetchAbort = null;
  }

  function clearLocaleCaches() {
    abortActiveFetch();
    state.cache = {};
    state.inflight = {};
    state.defenderTiers = null;
    state.defenderTiersPromise = null;
  }

  function t(key) {
    return typeof global.t === 'function' ? global.t(key) : key;
  }

  function esc(s) {
    return typeof global.esc === 'function' ? global.esc(s) : String(s || '');
  }

  function escAttr(s) {
    return typeof global.escAttr === 'function' ? global.escAttr(s) : String(s || '');
  }

  function escJs(s) {
    return typeof global.escJs === 'function' ? global.escJs(s) : String(s || '').replace(/\\/g, '\\\\').replace(/'/g, "\\'");
  }

  function fmtN(n) {
    return typeof global.fmtN === 'function' ? global.fmtN(n) : String(n);
  }

  function imgUrl(path) {
    return typeof global.imgUrl === 'function' ? global.imgUrl(path) : path;
  }

  function isEligible(d) {
    // SD / Linked Character units cannot switch pilots — no Top 10 boards.
    return !!(d && d.best_synergy_pilot_eligible && !d.is_sd && !d.detail_npc_context);
  }

  function hasRecPilot(d) {
    if (!d || d.detail_npc_context) return false;
    var rc = d.recommend_character;
    return !!(rc && rc.id);
  }


  function renderTriggerBtn() {
    var icon = imgUrl('/static/images/UI/UI_Common_Tmb_PriorPilot_Icon.webp');
    var title = t('unit_best_pilot_btn') || 'Top 10 Damage Pilot';
    return '<button type="button" class="unit-best-pilot-btn' + (state.open ? ' is-active' : '')
      + '" data-unit-best-pilot-toggle title="' + escAttr(title)
      + '" aria-label="' + escAttr(title) + '" aria-expanded="' + (state.open ? 'true' : 'false') + '">'
      + '<img class="unit-best-pilot-btn-icon" src="' + icon + '" alt="" loading="lazy" decoding="async" onerror="this.style.display=\'none\'">'
      + '</button>';
  }

  function bindClickDelegation() {
    if (global.document._unitBestPilotBound) return;
    global.document._unitBestPilotBound = 1;
    global.document.addEventListener('click', function (ev) {
      var metricItem = ev.target.closest('#ubpMetricDdMenu [data-ubp-metric]');
      if (metricItem) {
        ev.preventDefault();
        ev.stopPropagation();
        setRankMode(metricItem.getAttribute('data-ubp-metric'));
        return;
      }
      var metricToggle = ev.target.closest('#ubpMetricDdToggle, #ubpMetricCycleBtn');
      if (metricToggle) {
        ev.preventDefault();
        ev.stopPropagation();
        closeRoleDropdown();
        toggleMetricDropdown();
        return;
      }
      var roleItem = ev.target.closest('#ubpRoleDdMenu [data-ubp-role-mode]');
      if (roleItem) {
        ev.preventDefault();
        ev.stopPropagation();
        setRoleMode(roleItem.getAttribute('data-ubp-role-mode'));
        return;
      }
      var roleToggle = ev.target.closest('#ubpRoleDdToggle');
      if (roleToggle) {
        ev.preventDefault();
        ev.stopPropagation();
        closeMetricDropdown();
        toggleRoleDropdown();
        return;
      }
      // Click outside closes dropdowns.
      if (!ev.target.closest('#ubpMetricDropdown')) closeMetricDropdown();
      if (!ev.target.closest('#ubpRoleDropdown')) closeRoleDropdown();
      var filterBtn = ev.target.closest('[data-ubp-filter]');
      if (filterBtn) {
        ev.preventDefault();
        ev.stopPropagation();
        toggleFilter(filterBtn.getAttribute('data-ubp-filter'));
        return;
      }
      var boardBtn = ev.target.closest('[data-ubp-board]');
      if (boardBtn) {
        ev.preventDefault();
        ev.stopPropagation();
        setBoardKind(boardBtn.getAttribute('data-ubp-board'));
        return;
      }
      var btn = ev.target.closest('[data-unit-best-pilot-toggle], .unit-best-pilot-btn');
      if (!btn) return;
      ev.preventDefault();
      ev.stopPropagation();
      ev.stopImmediatePropagation();
      toggle();
    }, true);
  }

  function updateShinnFilterIcon() {
    var shBtn = global.document.getElementById('ubpExcludeShinnBtn');
    if (!shBtn || !shinnPortraitUrl) return;
    var icon = shBtn.querySelector('.msy-exclude-shinn-icon');
    if (!icon) return;
    var imgHtml = typeof global.pictureRasterHtml === 'function'
      ? global.pictureRasterHtml(shinnPortraitUrl, {
          cls: 'msy-exclude-shinn-portrait',
          loading: 'lazy',
          alt: 'Shinn',
          lazy: false
        })
      : '<img class="msy-exclude-shinn-portrait" src="' + escAttr(imgUrl(shinnPortraitUrl))
        + '" alt="Shinn" width="18" height="18" loading="lazy" decoding="async">';
    icon.innerHTML = imgHtml + '<span class="msy-exclude-shinn-x" aria-hidden="true"></span>';
  }

  function ensureShinnFilterIcon() {
    if (shinnPortraitUrl) {
      updateShinnFilterIcon();
      return Promise.resolve(shinnPortraitUrl);
    }
    var lang = (global.S && global.S.lang) || 'EN';
    return fetch('/api/character/' + encodeURIComponent(SHINN_EX_CHAR_ID)
      + '?lang=' + encodeURIComponent(lang) + '&view=ranking', { credentials: 'same-origin' })
      .then(function (r) { return r.json(); })
      .then(function (d) {
        shinnPortraitUrl = (d && (d.thum || d.portrait)) || '';
        updateShinnFilterIcon();
        return shinnPortraitUrl;
      })
      .catch(function () { return ''; });
  }

  function unitRoleId() {
    var d = global.S && global.S.currentDetailData;
    if (!d) return null;
    if (d.role_id != null && d.role_id !== '') return String(d.role_id);
    if (d.role != null && d.role !== '' && !isNaN(parseInt(d.role, 10))) return String(d.role);
    return null;
  }

  function isAttackUnit() {
    return unitRoleId() === ATTACK_ROLE_ID;
  }

  function isDefenseUnit() {
    if (state.isDefenseUnit) return true;
    return unitRoleId() === DEFENSE_ROLE_ID;
  }

  function isDefenderBoard() {
    return state.boardKind === 'defender' && isDefenseUnit();
  }

  function isSameRoleMode() {
    return state.roleMode === 'same';
  }

  function isSupportRoleMode() {
    return state.roleMode === 'support' && isAttackUnit();
  }

  function isSupportUnit() {
    return unitRoleId() === SUPPORT_ROLE_ID;
  }

  /** Attack-MS Supporters / S.Attack toggle — rank by expected (crit-weighted) damage. */
  function usesExpectedDmgRank() {
    if (isDefenderBoard()) return false;
    if (isSupportRoleMode()) return true;
    return !!state.supportCounterOn;
  }

  /** SAC ATK% and active skills are independent axes — do not force Skills on for Support/SAC. */
  function ensureSupportAttackSkillsOn() {
    /* no-op: kept for call-site compat */
  }

  /**
   * Attack MS S.Attack toggle: only ungated SAC ATK% kits (e.g. Argi +10%) change numbers.
   * Support-gated SAC lines do not apply on Attack MS — leave those pilots unchanged.
   * Scale damage fields by (100+pct)/100 (same ATK% lever as /cal).
   */
  function applyAttackMsUngatedSacOverlay(pilots) {
    if (!isAttackUnit() || !state.supportCounterOn) return pilots || [];
    return (pilots || []).map(function (p) {
      if (!p) return p;
      var pct = p.support_counter_atk_pct | 0;
      if (pct <= 0) return p;
      if (p._sacAtkOverlayApplied) return p;
      var mult = (100 + pct) / 100;
      var row = Object.assign({}, p);
      if (p.char && typeof p.char === 'object') row.char = Object.assign({}, p.char);
      ['expected_dmg', 'super_crit_dmg', 'crit_dmg', 'normal_dmg', 'peak_dmg', 'score', 'max_damage', 'damage'].forEach(function (k) {
        if (row[k] == null || row[k] === '') return;
        var v = parseFloat(row[k]);
        if (!isFinite(v) || v <= 0) return;
        row[k] = Math.round(v * mult);
      });
      row._sacAtkOverlayApplied = true;
      return row;
    });
  }

  function sortDamageTop10(rows, mode) {
    var list = applyAttackMsUngatedSacOverlay(rows || []);
    return sortPilotsByCalcDamage(list, mode).slice(0, 10);
  }

  function roleIconsHtml(ids) {
    return (ids || []).map(function (id) {
      var src = ROLE_FILTER_ICONS[String(id)];
      if (!src) return '';
      return '<img class="ubp-role-icon" src="' + imgUrl(src) + '" alt="" width="16" height="16"'
        + ' loading="lazy" decoding="async" role="presentation">';
    }).join('');
  }

  function sameRoleIconsHtml() {
    var rid = unitRoleId();
    if (rid && ROLE_FILTER_ICONS[rid]) return roleIconsHtml([rid]);
    return roleIconsHtml([ATTACK_ROLE_ID]);
  }

  function roleModeIconsHtml(mode) {
    var m = mode || state.roleMode;
    if (m === 'support') return roleIconsHtml([SUPPORT_ROLE_ID]);
    if (m === 'same') return sameRoleIconsHtml();
    // Default: no role limit — all three role icons
    return roleIconsHtml([ATTACK_ROLE_ID, DEFENSE_ROLE_ID, SUPPORT_ROLE_ID]);
  }

  function roleModeTitle(mode) {
    if (mode === 'support') {
      if (isAttackUnit()) {
        return t('msy_support_role_attack_on')
          || 'Supporters only — Support Attack ranking (matching affinity + SAC ATK %)';
      }
      return t('msy_support_role_on') || 'Showing Support-role pilots only';
    }
    if (mode === 'same') return t('msy_same_role_on') || 'Showing same-role pilots only';
    return t('msy_role_all') || 'All roles';
  }

  function roleModeAria(mode) {
    if (mode === 'support') return t('msy_support_role') || 'Supporters only';
    if (mode === 'same') return t('msy_same_role') || 'Same Role Characters Only';
    return t('msy_role_all') || 'All roles';
  }

  function isNoUrMode() { return state.urMode === 'no_ur'; }
  function isUrOnlyMode() { return state.urMode === 'ur_only'; }

  function shinnFilterRelevant() {
    // Shinn is Attack-role; same-role on Defense/Support and Supporters-only already exclude him.
    // No-UR already drops all UR (incl. Shinn). UR-only keeps Shinn unless the No-Shinn chip is on.
    if (isNoUrMode()) return false;
    if (isSupportRoleMode()) return false;
    if (isSameRoleMode() && !isAttackUnit()) return false;
    return true;
  }

  function syncFilterButtons() {
    var urBtn = global.document.getElementById('ubpExcludeUrBtn');
    var shBtn = global.document.getElementById('ubpExcludeShinnBtn');
    var roleDd = global.document.getElementById('ubpRoleDropdown');
    var filters = global.document.querySelector('.unit-best-pilot-filters');
    var metrics = global.document.querySelector('.unit-best-pilot-metrics');
    var defender = isDefenderBoard();
    // DEF board: keep the filter strip so Skills on/off stays reachable; hide DMG-only controls.
    if (filters) filters.style.display = '';
    if (metrics) metrics.style.display = defender ? 'none' : '';
    if (roleDd) {
      roleDd.style.display = defender ? 'none' : '';
      roleDd.setAttribute('aria-hidden', defender ? 'true' : 'false');
    }
    if (urBtn) {
      urBtn.style.display = defender ? 'none' : '';
      urBtn.setAttribute('aria-hidden', defender ? 'true' : 'false');
      var urActive = isNoUrMode() || isUrOnlyMode();
      urBtn.classList.toggle('is-active', urActive);
      urBtn.classList.toggle('active', urActive);
      urBtn.classList.toggle('is-ur-only', isUrOnlyMode());
      urBtn.classList.toggle('is-no-ur', isNoUrMode());
      urBtn.classList.toggle('has-ur-chip', false);
      urBtn.setAttribute('aria-pressed', urActive ? 'true' : 'false');
      var urLabel = urBtn.querySelector('.msy-exclude-ur-label');
      var urIcon = urBtn.querySelector('.msy-exclude-ur-icon');
      var urImg = urBtn.querySelector('.msy-exclude-ur-rarity');
      var urDown = urBtn.querySelector('.msy-exclude-ur-down');
      var chipTitle = '';
      var chipAria = '';
      var iconPath = '/static/images/Rarity/UI_Common_RarityIcon_UR.webp';
      if (isUrOnlyMode()) {
        chipTitle = t('unit_best_pilot_ur_only_on') || t('msy_ur_only_on') || 'Showing UR pilots only';
        chipAria = t('unit_best_pilot_ur_chip_only') || 'UR only';
        iconPath = '/static/images/Rarity/UI_Common_RarityIcon_UR.webp';
      } else if (isNoUrMode()) {
        chipTitle = t('msy_exclude_ur_on') || 'Showing non-UR pilots only';
        chipAria = t('unit_best_pilot_ur_chip_ssr') || 'SSR↓';
        iconPath = '/static/images/Rarity/UI_Common_RarityIcon_SSR.webp';
      } else {
        chipTitle = t('unit_best_pilot_ur_filter_cycle')
          || t('msy_exclude_ur')
          || 'UR filter: All → UR only → SSR↓';
        chipAria = chipTitle;
        iconPath = '/static/images/Rarity/UI_Common_RarityIcon_UR.webp';
      }
      urBtn.title = chipTitle;
      urBtn.setAttribute('aria-label', chipAria);
      if (urLabel) {
        urLabel.textContent = '';
        urLabel.hidden = true;
      }
      if (urIcon) urIcon.hidden = false;
      if (!urDown && urIcon && urIcon.parentNode === urBtn) {
        urDown = global.document.createElement('span');
        urDown.className = 'msy-exclude-ur-down';
        urDown.setAttribute('aria-hidden', 'true');
        urBtn.insertBefore(urDown, urLabel || null);
      }
      if (urDown) {
        urDown.textContent = '\u2193';
        urDown.hidden = !isNoUrMode();
      }
      if (urImg) {
        var nextSrc = (typeof global.imgUrl === 'function') ? global.imgUrl(iconPath) : iconPath;
        if (urImg.getAttribute('src') !== nextSrc) {
          urImg.style.display = '';
          urImg.setAttribute('src', nextSrc);
        }
      }
    }
    if (shBtn) {
      if (!shinnFilterRelevant()) state.excludeShinn = false;
      var showShinn = shinnFilterRelevant() && !defender;
      shBtn.style.display = showShinn ? '' : 'none';
      shBtn.setAttribute('aria-hidden', showShinn ? 'false' : 'true');
      if (showShinn) {
        shBtn.classList.toggle('is-active', !!state.excludeShinn);
        shBtn.classList.toggle('active', !!state.excludeShinn);
        shBtn.setAttribute('aria-pressed', state.excludeShinn ? 'true' : 'false');
        shBtn.title = state.excludeShinn
          ? (t('msy_exclude_shinn_on') || 'Hiding Shinn Asuka (EX)')
          : (t('msy_exclude_shinn') || 'Exclude Shinn Asuka (EX)');
        ensureShinnFilterIcon();
      }
    }
    syncRoleDropdown();
    syncMetricButtons();
    syncBoardModeButtons();
    syncSkillsToggle();
    syncSupportCounterToggle();
    syncPanelTitle();
  }

  function syncBoardModeButtons() {
    var wrap = global.document.getElementById('ubpBoardMode');
    var defense = isDefenseUnit();
    if (wrap) {
      wrap.hidden = !defense;
      wrap.style.display = defense ? '' : 'none';
      wrap.setAttribute('aria-hidden', defense ? 'false' : 'true');
    }
    if (!defense && state.boardKind === 'defender') state.boardKind = 'damage';
    global.document.querySelectorAll('[data-ubp-board]').forEach(function (el) {
      var kind = el.getAttribute('data-ubp-board');
      var on = kind === state.boardKind;
      el.classList.toggle('is-active', on);
      el.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
  }

  function skillsOffLocked() {
    /* Skills on/off is independent of Support filter and SAC ATK%. Always allow both. */
    return false;
  }

  function syncSkillsToggle() {
    var btn = global.document.getElementById('ubpSkillsBtn');
    if (!btn) return;
    // Skills on/off applies to both Damage and Defender boards.
    btn.style.display = '';
    btn.setAttribute('aria-hidden', 'false');
    btn.disabled = false;
    btn.classList.remove('is-locked');
    btn.setAttribute('aria-disabled', 'false');
    // Active = skills OFF (same pattern as No Shinn / No UR slash buttons).
    var off = !state.skillsOn;
    btn.classList.toggle('is-active', off);
    btn.classList.toggle('active', off);
    btn.setAttribute('aria-pressed', off ? 'true' : 'false');
    btn.title = off
      ? (t('unit_best_pilot_skills_off_on') || 'Showing rankings without active skills')
      : (t('unit_best_pilot_skills_off') || 'Rank without active skills');
  }

  function syncSupportCounterToggle() {
    var btn = global.document.getElementById('ubpSupportCounterBtn');
    if (!btn) return;
    /* Header toggle: Support MS only. Attack MS uses per-card toggle on ungated SAC kits. */
    var show = !isDefenderBoard() && isSupportUnit();
    if (isDefenderBoard()) state.supportCounterOn = false;
    if (show) btn.removeAttribute('hidden');
    else btn.setAttribute('hidden', '');
    btn.style.display = show ? '' : 'none';
    btn.setAttribute('aria-hidden', show ? 'false' : 'true');
    var on = !!state.supportCounterOn;
    btn.classList.toggle('is-active', on);
    btn.classList.toggle('active', on);
    btn.setAttribute('aria-pressed', on ? 'true' : 'false');
    btn.title = on
      ? (t('unit_best_pilot_support_counter_on') || 'Showing Support Attack/Counter ATK % rankings')
      : (t('unit_best_pilot_support_counter') || 'Support Attack/Counter');
  }

  function supportCounterTraitIconSrc() {
    return imgUrl('/static/images/Trait/trait_10030102.webp');
  }

  /** Attack MS: S.Attack toggle lives on ungated SAC cards (pct > 0), not the filter bar. */
  function attackMsCardSacToggleHtml(pilot) {
    if (!isAttackUnit() || isDefenderBoard()) return '';
    var pct = (pilot && pilot.support_counter_atk_pct) | 0;
    if (pct <= 0) return '';
    var on = !!state.supportCounterOn;
    var tip = on
      ? (t('unit_best_pilot_support_counter_attack_on')
        || 'S.Attack ON — this pilot’s ungated SAC ATK +{n}% is in Expected').replace('{n}', String(pct))
      : (t('unit_best_pilot_support_counter_attack')
        || 'Toggle S.Attack — apply ungated SAC ATK +{n}% to this pilot only').replace('{n}', String(pct));
    var label = t('unit_best_pilot_support_counter') || 'Support Attack/Counter';
    return '<button type="button" class="msy-pilot-sac-toggle ubp-support-counter-btn'
      + (on ? ' is-active active' : '') + '"'
      + ' data-ubp-filter="support_counter"'
      + ' aria-pressed="' + (on ? 'true' : 'false') + '"'
      + ' title="' + escAttr(tip) + '"'
      + ' aria-label="' + escAttr(label) + '">'
      + '<span class="ubp-support-counter-icon" aria-hidden="true">'
      + '<img class="ubp-support-counter-trait" src="' + supportCounterTraitIconSrc() + '" alt="" width="18" height="18"'
      + ' loading="lazy" decoding="async" onerror="this.style.display=\'none\'">'
      + '</span></button>';
  }

  function syncPanelTitle() {
    var el = global.document.querySelector('#unitBestPilotPanelWrap .unit-best-pilot-panel-title');
    if (!el) return;
    var title;
    var tip = '';
    if (isDefenderBoard()) {
      title = state.skillsOn
        ? (t('unit_best_pilot_title_defender') || 'Top 10 Defender Pilots')
        : (t('unit_best_pilot_title_defender_skills_off') || 'Top 10 Defender (Skills Off)');
      tip = t('unit_best_pilot_title_defender_tip') || (
        'Survivability ranking vs Destiny Gundam + Shinn (shield on, Super vigor).\n\n'
        + 'Score = Survival (~72%) + Support Defense + EN sustain + light counter damage (~5%).\n'
        + 'Survival uses hits-to-kill vs EX + next weapon (55%/45%), soft HTK, and damage-taken-down % '
        + '(affinity + Force Guard when Skills On).\n\n'
        + 'Toggle Skills to include/exclude active skills like Force Guard. Not a full PvP sim.'
      );
    } else if (isSupportRoleMode()) {
      title = t('unit_best_pilot_title_support_attack')
        || 'Top 10 Support Attack Pilots';
      tip = t('unit_best_pilot_title_support_attack_tip') || (
        'Supporters only on an Attack MS: Support Attack ranking to find support pilots '
        + '(BSP filters — not only the open-pool Top 10).\n\n'
        + 'Same engine as /cal, fair pool only: LB3, Eternal Expert DEF, best EX weapon, '
        + 'Super vigor, CP+PEP on, no Option Parts / Supporters / manual Damage Dealt or Crit Dmg Up. '
        + 'A personal /cal share (stage NPC, LB2, OPs, supporter, +Crit Dmg) can rank differently.\n\n'
        + 'Matching affinity is critical (often +10–15% Damage Dealt). '
        + 'SAC ATK % applies only when the pilot’s line matches this kit '
        + '(Support-type-only SAC does not apply on Attack MS). '
        + 'Cards show SAC ATK +N% when it applies (e.g. Argi SAC ATK +10%).'
      );
    } else {
      title = state.skillsOn
        ? (t('unit_best_pilot_title') || 'Top 10 Damage Pilot')
        : (t('unit_best_pilot_title_skills_off') || 'Top 10 Damage (Skills Off)');
      tip = t('unit_best_pilot_title_damage_tip') || (
        'Ranks pilots by peak pair damage vs Eternal Expert DEF (same rules as the Damage Simulator).\n\n'
        + 'Defaults: LB3, best EX weapon, Super vigor, Conditional Passive + Pilot Exclusive Passive on.\n'
        + 'Metric buttons switch Super Crit / Crit / Normal. 0% crit pilots use Normal for Crit metrics.\n\n'
        + 'Toggle Skills to include/exclude active skills (ATK buffs, damage dealt, crit rate, etc.).'
      );
    }
    el.textContent = title;
    if (tip) {
      el.setAttribute('title', tip);
      el.classList.add('unit-best-pilot-panel-title--tip');
    } else {
      el.removeAttribute('title');
      el.classList.remove('unit-best-pilot-panel-title--tip');
    }
  }

  function setBoardKind(kind) {
    var next = String(kind || 'damage');
    if (next !== 'damage' && next !== 'defender') return;
    if (next === 'defender' && !isDefenseUnit()) next = 'damage';
    if (state.boardKind === next) return;
    state.boardKind = next;
    syncFilterButtons();
    syncPanelSubtitle();
    renderActivePanel();
  }

  function syncRoleDropdown() {
    // Non-Attack units cannot use Supporters-only — snap back if needed.
    if (!isAttackUnit() && state.roleMode === 'support') state.roleMode = 'all';
    var mode = state.roleMode || 'all';
    var roleBtn = global.document.getElementById('ubpRoleDdToggle')
      || global.document.getElementById('ubpSameRoleBtn');
    if (roleBtn) {
      var roleActive = mode !== 'all';
      roleBtn.classList.toggle('is-active', roleActive);
      roleBtn.classList.toggle('active', roleActive);
      var roleIcons = roleBtn.querySelector('.ubp-same-role-icons');
      if (roleIcons) roleIcons.innerHTML = roleModeIconsHtml(mode);
      roleBtn.title = roleModeTitle(mode);
      roleBtn.setAttribute('aria-label', roleModeAria(mode));
    }
    var attack = isAttackUnit();
    global.document.querySelectorAll('#ubpRoleDdMenu [data-ubp-role-mode]').forEach(function (el) {
      var m = el.getAttribute('data-ubp-role-mode');
      var on = m === mode;
      el.classList.toggle('is-active', on);
      el.setAttribute('aria-selected', on ? 'true' : 'false');
      el.title = roleModeAria(m);
      el.setAttribute('aria-label', roleModeAria(m));
      if (m === 'support') {
        el.hidden = !attack;
        el.style.display = attack ? '' : 'none';
      }
      if (m === 'same') {
        var sameIcons = el.querySelector('[data-ubp-role-same-icons]') || el.querySelector('.ubp-same-role-icons');
        if (sameIcons) sameIcons.innerHTML = sameRoleIconsHtml();
      }
    });
  }

  function metricLabel(mode) {
    var labelKey = RANK_MODE_LABEL[mode] || 'msy_metric_super_crit';
    return t(labelKey) || ({
      super_crit: 'Super Critical',
      crit: 'Critical',
      normal: 'Normal'
    })[mode] || mode;
  }

  function vigorForRankMode(mode) {
    /* Defender board always sims Super vigor (same as tip copy). */
    if (isDefenderBoard()) {
      return RANK_MODE_VIGOR.super_crit;
    }
    return RANK_MODE_VIGOR[mode] || RANK_MODE_VIGOR.normal;
  }

  function vigorLabel(mode) {
    var v = vigorForRankMode(mode);
    return t(v.labelKey) || ({
      super: 'Supercharged',
      max: 'Max',
      high: 'High'
    })[v.key] || v.key;
  }

  function fmtDef(n) {
    var v = Number(n);
    if (!isFinite(v)) return '—';
    try {
      return Math.round(v).toLocaleString();
    } catch (_) {
      return String(Math.round(v));
    }
  }

  function panelSubtitleHtml() {
    var ms = 25072;
    var pilot = 705;
    var tiers = state.defenderTiers;
    if (tiers && (tiers['3'] || tiers[3])) {
      var row = tiers['3'] || tiers[3];
      if (row.unit_def != null) ms = row.unit_def;
      if (row.char_def != null) pilot = row.char_def;
    }
    var tpl = t('unit_best_pilot_note')
      || 'Eternal Expert: MS DEF: {ms} Pilot DEF: {pilot}';
    var html = '<span class="unit-best-pilot-panel-note-def">'
      + esc(tpl.replace('{ms}', fmtDef(ms)).replace('{pilot}', fmtDef(pilot)))
      + '</span>';
    var wi = state.weaponInfo;
    if (wi && wi.name) {
      var pow = wi.power != null ? fmtN(wi.power) : '';
      var wline = pow ? (String(wi.name) + ': ' + pow) : String(wi.name);
      html += '<span class="unit-best-pilot-panel-weapon">' + esc(wline) + '</span>';
    }
    var vigor = vigorForRankMode(state.rankMode || 'normal');
    var vigorTxt = (t('msy_status_vigor') || 'Vigor: {v}').replace('{v}', vigorLabel(state.rankMode || 'normal'));
    var vigorIcon = typeof global.imgUrl === 'function' ? global.imgUrl(vigor.icon) : vigor.icon;
    html += '<span class="unit-best-pilot-panel-vigor" title="' + escAttr(vigorTxt) + '">'
      + '<img class="unit-best-pilot-panel-vigor-ic" src="' + escAttr(vigorIcon) + '" alt="" width="18" height="18" loading="lazy" decoding="async" onerror="this.style.display=\'none\'">'
      + '<span class="unit-best-pilot-panel-vigor-txt">' + esc(vigorTxt) + '</span>'
      + '</span>';
    return html;
  }

  function syncPanelSubtitle() {
    var el = global.document.querySelector('#unitBestPilotPanelWrap .unit-best-pilot-panel-note');
    if (el) el.innerHTML = panelSubtitleHtml();
  }

  async function fetchDcJson(url) {
    var waitMs = 250;
    for (var i = 0; i < 40; i++) {
      var res = await fetch(url, { credentials: 'same-origin' });
      if (res.status === 503) {
        var warm = {};
        try { warm = await res.json(); } catch (_) { warm = {}; }
        if (warm && warm.error === 'warming_up') {
          await new Promise(function (resolve) { setTimeout(resolve, waitMs); });
          waitMs = Math.min(1500, Math.round(waitMs * 1.4));
          continue;
        }
        throw new Error('HTTP 503');
      }
      if (!res.ok) throw new Error('HTTP ' + res.status);
      return await res.json();
    }
    throw new Error('HTTP 503');
  }

  async function ensureDefenderTiers() {
    if (state.defenderTiers) {
      syncPanelSubtitle();
      return state.defenderTiers;
    }
    if (state.defenderTiersPromise) return state.defenderTiersPromise;
    var lang = (global.S && global.S.lang) || 'EN';
    state.defenderTiersPromise = (async function () {
      try {
        var data = await fetchDcJson('/api/meta_synergy_dc/bootstrap?lang=' + encodeURIComponent(lang)
          + '&lb_tier=3&def_tier=3&rank_mode=super_crit&top_pilots=10&bsp=1');
        if (data && data.defender_tiers) {
          state.defenderTiers = data.defender_tiers;
          syncPanelSubtitle();
          return state.defenderTiers;
        }
      } catch (_) {}
      state.defenderTiers = {
        '3': { unit_def: 25072, char_def: 705, label: 'Eternal Expert' }
      };
      syncPanelSubtitle();
      return state.defenderTiers;
    })();
    return state.defenderTiersPromise;
  }

  function closeMetricDropdown() {
    var dd = global.document.getElementById('ubpMetricDropdown');
    if (dd) dd.classList.remove('is-open');
    var btn = global.document.getElementById('ubpMetricDdToggle');
    if (btn) btn.setAttribute('aria-expanded', 'false');
  }

  function toggleMetricDropdown() {
    var dd = global.document.getElementById('ubpMetricDropdown');
    if (!dd) return;
    var open = !dd.classList.contains('is-open');
    dd.classList.toggle('is-open', open);
    var btn = global.document.getElementById('ubpMetricDdToggle');
    if (btn) btn.setAttribute('aria-expanded', open ? 'true' : 'false');
  }

  function closeRoleDropdown() {
    var dd = global.document.getElementById('ubpRoleDropdown');
    if (dd) dd.classList.remove('is-open');
    var btn = global.document.getElementById('ubpRoleDdToggle');
    if (btn) btn.setAttribute('aria-expanded', 'false');
  }

  function toggleRoleDropdown() {
    var dd = global.document.getElementById('ubpRoleDropdown');
    if (!dd) return;
    var open = !dd.classList.contains('is-open');
    dd.classList.toggle('is-open', open);
    var btn = global.document.getElementById('ubpRoleDdToggle');
    if (btn) btn.setAttribute('aria-expanded', open ? 'true' : 'false');
  }

  function metricIconUrl(mode) {
    var path = RANK_MODE_ICON[mode] || RANK_MODE_ICON.normal;
    return typeof global.imgUrl === 'function' ? global.imgUrl(path) : path;
  }

  function syncMetricButtons() {
    var mode = state.rankMode || 'normal';
    var label = metricLabel(mode);
    var btn = global.document.getElementById('ubpMetricDdToggle');
    if (btn) {
      btn.setAttribute('data-ubp-metric', mode);
      btn.setAttribute('aria-label', label);
      btn.title = label;
      var img = btn.querySelector('.ubp-metric-icon');
      if (img) {
        var url = metricIconUrl(mode);
        if (img.getAttribute('src') !== url) img.setAttribute('src', url);
      }
      btn.classList.add('is-active');
      btn.classList.add('active');
    }
    global.document.querySelectorAll('#ubpMetricDdMenu [data-ubp-metric]').forEach(function (el) {
      var m = el.getAttribute('data-ubp-metric');
      var on = m === mode;
      el.classList.toggle('is-active', on);
      el.setAttribute('aria-selected', on ? 'true' : 'false');
      el.title = metricLabel(m);
      el.setAttribute('aria-label', metricLabel(m));
      var img = el.querySelector('.ubp-metric-icon');
      if (img && m) {
        var url = metricIconUrl(m);
        if (img.getAttribute('src') !== url) img.setAttribute('src', url);
      }
    });
  }

  function setRankMode(mode) {
    if (RANK_MODES.indexOf(mode) < 0) return;
    closeMetricDropdown();
    closeRoleDropdown();
    if (state.rankMode === mode) return;
    state.rankMode = mode;
    syncMetricButtons();
    syncPanelSubtitle();
    var uid = state.unitId;
    if (uid) {
      var entry = getCachedEntry(uid);
      if (entry && (!entry.modes || !entry.modes[mode])) {
        void ensureModeBoard(uid, currentLang(), mode).then(function () {
          if (state.rankMode !== mode) return;
          var fresh = getCachedEntry(uid);
          // New mode boards are fresh clones — re-attach affinity before paint.
          void enrichAffinityMatches(fresh, uid, currentLang()).then(function () {
            if (state.rankMode === mode && state.open) renderActivePanel();
          });
        });
      }
    }
    renderActivePanel();
  }

  function setRoleMode(mode) {
    var next = String(mode || 'all');
    if (next !== 'all' && next !== 'same' && next !== 'support') return;
    if (next === 'support' && !isAttackUnit()) next = 'all';
    closeRoleDropdown();
    closeMetricDropdown();
    if (state.roleMode === next) return;
    state.roleMode = next;
    if (next === 'support' && isAttackUnit()) state.skillsOn = true;
    if (!shinnFilterRelevant()) state.excludeShinn = false;
    syncFilterButtons();
    syncPanelTitle();
    renderActivePanel();
  }

  function toggleFilter(kind) {
    if (kind === 'no_ur') {
      // Cycle: all → ur_only → no_ur (SSR↓) → all
      if (state.urMode === 'all') state.urMode = 'ur_only';
      else if (state.urMode === 'ur_only') state.urMode = 'no_ur';
      else state.urMode = 'all';
      if (isNoUrMode()) state.excludeShinn = true;
      else if (isUrOnlyMode()) state.excludeShinn = false;
    } else if (kind === 'no_shinn') {
      if (!shinnFilterRelevant()) return;
      state.excludeShinn = !state.excludeShinn;
    } else if (kind === 'no_skills') {
      /* Independent of SAC ATK% — use dedicated skills-off boards when available. */
      state.skillsOn = !state.skillsOn;
    } else if (kind === 'support_counter') {
      if (isDefenderBoard() || !(isSupportUnit() || isAttackUnit())) return;
      state.supportCounterOn = !state.supportCounterOn;
    } else {
      return;
    }
    syncFilterButtons();
    renderActivePanel();
  }

  function filterPilotsLocal(pilots, noUr, noShinn, sameRole, supportRole, urOnly) {
    if (!pilots || !pilots.length) return [];
    if (noUr) noShinn = true;
    var unitRole = sameRole ? unitRoleId() : null;
    if (!noUr && !urOnly && !noShinn && !sameRole && !supportRole) return pilots.slice();
    return pilots.filter(function (p) {
      var ch = (p && p.char) || {};
      var rarity = String(ch.rarity || '');
      var cid = String(ch.id || '');
      var role = String(ch.role_id || '');
      if (noUr && rarity === 'UR') return false;
      if (urOnly && rarity !== 'UR') return false;
      if (noShinn && cid === SHINN_EX_CHAR_ID) return false;
      if (supportRole && role !== SUPPORT_ROLE_ID) return false;
      if (sameRole && unitRole != null && role !== unitRole) return false;
      return true;
    });
  }

  /** Union pilot rows by char id, keeping the higher calc damage for the active mode. */
  function mergePilotListsByChar(a, b, mode) {
    var map = {};
    function absorb(list) {
      (list || []).forEach(function (p) {
        var cid = String(((p && p.char) || {}).id || '');
        if (!cid) return;
        var prev = map[cid];
        if (!prev) { map[cid] = p; return; }
        var dNew = _pilotSortDamage(p, mode);
        var dOld = _pilotSortDamage(prev, mode);
        if (dNew > dOld) map[cid] = p;
      });
    }
    absorb(a);
    absorb(b);
    return Object.keys(map).map(function (k) { return map[k]; });
  }

  function _pilotSortDamage(p, mode) {
    if (!p) return 0;
    if (usesExpectedDmgRank()) {
      var exp = parseFloat(p.expected_dmg != null ? p.expected_dmg : 0) || 0;
      if (exp > 0) return exp;
    }
    if (mode === 'normal') return parseFloat(p.normal_dmg != null ? p.normal_dmg : p.damage) || 0;
    if (mode === 'crit') return parseFloat(p.crit_dmg != null ? p.crit_dmg : p.damage) || 0;
    return parseFloat(p.super_crit_dmg != null ? p.super_crit_dmg : (p.damage != null ? p.damage : p.crit_dmg)) || 0;
  }

  function pickSupportUrOnlyRows(board, skillsOff) {
    var mode = state.rankMode || 'super_crit';
    var dedicated = skillsOff
      ? (board.pilots_support_role_ur_only_no_active_skills || [])
      : (board.pilots_support_role_ur_only || []);
    if (dedicated && dedicated.length) {
      return {
        rows: dedicated,
        partial: !!(skillsOff ? board.support_role_ur_only_no_active_skills_partial : board.support_role_ur_only_partial)
          || dedicated.length < 10
      };
    }
    var supportBoard = skillsOff
      ? (board.pilots_support_role_no_active_skills || board.pilots_support_role || [])
      : (board.pilots_support_role || []);
    var urBoard = skillsOff
      ? (board.pilots_ur_only_no_active_skills || board.pilots_ur_only || [])
      : (board.pilots_ur_only || []);
    // Prefer Support-store ∩ UR (more Support URs) and merge UR-store ∩ Support.
    var fromSupport = filterPilotsLocal(supportBoard, false, false, false, false, true);
    var fromUr = filterPilotsLocal(urBoard, false, false, false, true, false);
    var merged = mergePilotListsByChar(fromSupport, fromUr, mode);
    return { rows: merged, partial: true };
  }

  function modeEntry(entry) {
    if (!entry) return null;
    var mode = state.rankMode || 'super_crit';
    if (entry.modes && entry.modes[mode]) return entry.modes[mode];
    /* Never paint another metric's board under Max/Super labels (was High Crit 113699 for both). */
    if (entry.modes) {
      var keys = Object.keys(entry.modes);
      if (keys.length) return null;
    }
    return entry;
  }

  function sortPilotsByDefenderScore(pilots) {
    if (!pilots || !pilots.length) return pilots || [];
    return pilots.slice().sort(function (a, b) {
      var ds = (parseFloat(b.score) || 0) - (parseFloat(a.score) || 0);
      if (ds) return ds;
      return (parseFloat(b.ehtk) || 0) - (parseFloat(a.ehtk) || 0);
    }).map(function (p, i) {
      var row = Object.assign({}, p);
      row.rank = i + 1;
      return row;
    });
  }

  function pilotsForView(entry) {
    var board = modeEntry(entry);
    if (!board) return { pilots: [], partial: false };
    var mode = state.rankMode || 'super_crit';
    ensureSupportAttackSkillsOn();

    if (isDefenderBoard()) {
      var defRows = state.skillsOn
        ? (board.pilots_defender || entry.pilots_defender || [])
        : (board.pilots_defender_no_skills || entry.pilots_defender_no_skills || []);
      // Fallback if skills-off board not yet built — show skills-on list empty-handed rather than crash.
      if (!state.skillsOn && !defRows.length) {
        defRows = board.pilots_defender || entry.pilots_defender || [];
      }
      var defPartial = state.skillsOn
        ? !!(board.defender_partial || entry.defender_partial)
        : !!(board.defender_no_skills_partial || entry.defender_no_skills_partial);
      return {
        pilots: sortPilotsByDefenderScore(defRows).slice(0, 10),
        partial: defPartial && defRows.length < 10,
        defender: true,
        skillsOff: !state.skillsOn
      };
    }

    // Support Attack/Counter: dedicated board (skills on + SA/Counter MS ATK %).
    // No UR / UR-only use dedicated SAC variant boards (real SSR-and-under Top 10 from
    // the same /cal pairs) — never client-filter the mixed UR-heavy store.
    // Prefer non-empty lists — mode boards from ensureModeBoard used to ship [] and
    // block fallback ([] is truthy in JS).
    /* Support-type MS only: full SAC /cal board. Attack MS uses ungated overlay below. */
    if (state.supportCounterOn && isSupportUnit()) {
      var noUrSac = isNoUrMode();
      var urOnlySac = isUrOnlyMode();
      var noShinnSac = noUrSac || (!!state.excludeShinn && shinnFilterRelevant());
      var sameSac = isSameRoleMode();
      function pickSacList(boardKey, entryKey, partialKey) {
        var b = board[boardKey];
        var e = entry[entryKey];
        if (b && b.length) {
          return { rows: b, partial: board[partialKey] };
        }
        if (e && e.length) {
          return { rows: e, partial: entry[partialKey] };
        }
        return { rows: [], partial: false };
      }
      var sacPick;
      // Prefer dedicated combo boards (Matching Role × rarity) — never client-filter
      // a mixed top-20 down to 9 Support SSR/under.
      if (noUrSac && sameSac) {
        sacPick = pickSacList(
          'pilots_support_counter_no_ur_same_role',
          'pilots_support_counter_no_ur_same_role',
          'support_counter_no_ur_same_role_partial'
        );
      } else if (urOnlySac && sameSac) {
        sacPick = pickSacList(
          'pilots_support_counter_ur_only_same_role',
          'pilots_support_counter_ur_only_same_role',
          'support_counter_ur_only_same_role_partial'
        );
      } else if (sameSac) {
        sacPick = pickSacList(
          'pilots_support_counter_same_role',
          'pilots_support_counter_same_role',
          'support_counter_same_role_partial'
        );
      } else if (noUrSac) {
        sacPick = pickSacList(
          'pilots_support_counter_no_ur',
          'pilots_support_counter_no_ur',
          'support_counter_no_ur_partial'
        );
      } else if (urOnlySac) {
        sacPick = pickSacList(
          'pilots_support_counter_ur_only',
          'pilots_support_counter_ur_only',
          'support_counter_ur_only_partial'
        );
      } else {
        sacPick = pickSacList(
          'pilots_support_counter',
          'pilots_support_counter',
          'support_counter_partial'
        );
      }
      var sac = sacPick.rows || [];
      var rowsSac = sac;
      var partialSac = !(sac && sac.length >= 10) || !!sacPick.partial;
      // No Shinn only when not already implied by No UR; same-role already on dedicated board.
      if (noShinnSac && !noUrSac) {
        rowsSac = filterPilotsLocal(rowsSac, false, true, false, false, false);
        partialSac = true;
      }
      return {
        pilots: sortDamageTop10(rowsSac, mode),
        partial: partialSac || rowsSac.length < 10,
        supportCounter: true
      };
    }

    // Skills-off: dedicated fair-pool boards (store depth ≥20). Combined filters must
    // use the matching skills-off variant board — not filter the open pool (Support
    // pilots rarely appear in the generic skills-off top 20).
    if (!state.skillsOn) {
      var off = board.pilots_no_active_skills || [];
      var noUrOff = isNoUrMode();
      var urOnlyOff = isUrOnlyMode();
      var noShinnOff = noUrOff || (!!state.excludeShinn && shinnFilterRelevant());
      var sameOff = isSameRoleMode();
      var supportOff = isSupportRoleMode();
      var rows = off;
      var partial = off.length < 10;

      function takeOff(list, markPartial) {
        rows = list || [];
        partial = !!markPartial;
      }

      if (supportOff && urOnlyOff) {
        var suppUrOff = pickSupportUrOnlyRows(board, true);
        if (suppUrOff.rows && suppUrOff.rows.length) {
          takeOff(suppUrOff.rows, !!suppUrOff.partial);
        } else {
          takeOff(filterPilotsLocal(off, false, false, false, true, true), true);
        }
      } else if (supportOff && noUrOff) {
        if (board.pilots_support_role_no_ur_no_active_skills && board.pilots_support_role_no_ur_no_active_skills.length) {
          takeOff(board.pilots_support_role_no_ur_no_active_skills, !!board.support_role_no_ur_partial && board.pilots_support_role_no_ur_no_active_skills.length < 10);
        } else if (board.pilots_support_role_no_ur && board.pilots_support_role_no_ur.length) {
          takeOff(board.pilots_support_role_no_ur, true);
        } else if (board.pilots_no_ur_no_active_skills && board.pilots_no_ur_no_active_skills.length) {
          takeOff(filterPilotsLocal(board.pilots_no_ur_no_active_skills, false, false, false, true), !!board.no_ur_partial);
        } else if (board.pilots_support_role_no_active_skills && board.pilots_support_role_no_active_skills.length) {
          takeOff(filterPilotsLocal(board.pilots_support_role_no_active_skills, true, true, false, false), true);
        } else {
          takeOff(filterPilotsLocal(off, true, true, false, true), true);
        }
      } else if (supportOff) {
        if (board.pilots_support_role_no_active_skills && board.pilots_support_role_no_active_skills.length) {
          takeOff(board.pilots_support_role_no_active_skills, !!board.support_role_partial && board.pilots_support_role_no_active_skills.length < 10);
        } else if (board.pilots_support_role && board.pilots_support_role.length) {
          takeOff(board.pilots_support_role, true);
        } else {
          takeOff(filterPilotsLocal(off, false, false, false, true), true);
        }
      } else if (sameOff && urOnlyOff) {
        if (board.pilots_ur_only_no_active_skills && board.pilots_ur_only_no_active_skills.length) {
          takeOff(filterPilotsLocal(board.pilots_ur_only_no_active_skills, false, noShinnOff, true, false, false), !!board.ur_only_partial);
        } else if (board.pilots_same_role_no_active_skills && board.pilots_same_role_no_active_skills.length) {
          takeOff(filterPilotsLocal(board.pilots_same_role_no_active_skills, false, noShinnOff, false, false, true), !!board.same_role_partial);
        } else {
          takeOff(filterPilotsLocal(off, false, noShinnOff, true, false, true), true);
        }
      } else if (sameOff && noUrOff) {
        if (board.pilots_same_role_no_active_skills && board.pilots_same_role_no_active_skills.length) {
          takeOff(filterPilotsLocal(board.pilots_same_role_no_active_skills, true, true, false, false), !!board.same_role_partial);
        } else if (board.pilots_no_ur_no_active_skills && board.pilots_no_ur_no_active_skills.length) {
          takeOff(filterPilotsLocal(board.pilots_no_ur_no_active_skills, false, false, true, false), !!board.no_ur_partial);
        } else {
          takeOff(filterPilotsLocal(off, true, true, true, false), true);
        }
      } else if (sameOff && noShinnOff) {
        if (board.pilots_same_role_no_active_skills && board.pilots_same_role_no_active_skills.length) {
          takeOff(filterPilotsLocal(board.pilots_same_role_no_active_skills, false, true, false, false), !!board.same_role_partial);
        } else if (board.pilots_no_shinn_no_active_skills && board.pilots_no_shinn_no_active_skills.length) {
          takeOff(filterPilotsLocal(board.pilots_no_shinn_no_active_skills, false, false, true, false), !!board.no_shinn_partial);
        } else {
          takeOff(filterPilotsLocal(off, false, true, true, false), true);
        }
      } else if (sameOff) {
        if (board.pilots_same_role_no_active_skills && board.pilots_same_role_no_active_skills.length) {
          takeOff(board.pilots_same_role_no_active_skills, !!board.same_role_partial && board.pilots_same_role_no_active_skills.length < 10);
        } else {
          takeOff(filterPilotsLocal(off, false, false, true, false), true);
        }
      } else if (urOnlyOff && noShinnOff) {
        if (board.pilots_ur_only_no_active_skills && board.pilots_ur_only_no_active_skills.length) {
          takeOff(filterPilotsLocal(board.pilots_ur_only_no_active_skills, false, true, false, false, false), !!board.ur_only_partial);
        } else if (board.pilots_no_shinn_no_active_skills && board.pilots_no_shinn_no_active_skills.length) {
          takeOff(filterPilotsLocal(board.pilots_no_shinn_no_active_skills, false, false, false, false, true), !!board.no_shinn_partial);
        } else {
          takeOff(filterPilotsLocal(off, false, true, false, false, true), true);
        }
      } else if (urOnlyOff) {
        if (board.pilots_ur_only_no_active_skills && board.pilots_ur_only_no_active_skills.length) {
          takeOff(board.pilots_ur_only_no_active_skills, !!board.ur_only_partial && board.pilots_ur_only_no_active_skills.length < 10);
        } else {
          takeOff(filterPilotsLocal(off, false, false, false, false, true), true);
        }
      } else if (noUrOff) {
        if (board.pilots_no_ur_no_active_skills && board.pilots_no_ur_no_active_skills.length) {
          takeOff(board.pilots_no_ur_no_active_skills, !!board.no_ur_partial && board.pilots_no_ur_no_active_skills.length < 10);
        } else {
          takeOff(filterPilotsLocal(off, true, true, false, false), true);
        }
      } else if (noShinnOff) {
        if (board.pilots_no_shinn_no_active_skills && board.pilots_no_shinn_no_active_skills.length) {
          takeOff(board.pilots_no_shinn_no_active_skills, !!board.no_shinn_partial && board.pilots_no_shinn_no_active_skills.length < 10);
        } else {
          takeOff(filterPilotsLocal(off, false, true, false, false), true);
        }
      }

      return {
        pilots: sortDamageTop10(rows, mode),
        partial: partial || rows.length < 10,
        skillsOff: true,
        /* Skills-off Supporters is not the SAC Support Attack board. */
        supportAttackBoard: false
      };
    }

    var noUr = isNoUrMode();
    var urOnly = isUrOnlyMode();
    // Same-role on non-Attack / Supporters-only already excludes Shinn — don't apply No Shinn on top.
    // No-UR already drops Shinn (UR). UR-only keeps him unless the No-Shinn chip is on.
    var noShinn = noUr || (!!state.excludeShinn && shinnFilterRelevant());
    var sameRole = isSameRoleMode();
    var supportRole = isSupportRoleMode();
    var rows = [];
    var partial = false;

    function take(list, markPartial) {
      rows = list || [];
      partial = !!markPartial;
    }

    // Prefer dedicated calculator boards. Combined filters start from the richest
    // matching board, then apply the remaining constraints (never invent damage).
    // Support + UR-only: never filter the open UR top-20 alone (Support URs rarely
    // fill that board) — use dedicated Support×UR store, else merge both stores.
    if (supportRole && urOnly) {
      var suppUrOn = pickSupportUrOnlyRows(board, false);
      if (suppUrOn.rows && suppUrOn.rows.length) {
        take(suppUrOn.rows, !!suppUrOn.partial);
      } else {
        take(filterPilotsLocal(board.pilots || [], false, false, false, true, true), true);
      }
    } else if (supportRole && noUr) {
      // Dedicated Support×No-UR store — never strip UR from mixed Support top-20 (~6 SSR).
      if (board.pilots_support_role_no_ur && board.pilots_support_role_no_ur.length) {
        take(board.pilots_support_role_no_ur, !!board.support_role_no_ur_partial && board.pilots_support_role_no_ur.length < 10);
      } else if (board.pilots_no_ur && board.pilots_no_ur.length) {
        take(filterPilotsLocal(board.pilots_no_ur, false, false, false, true), !!board.no_ur_partial);
      } else if (board.pilots_support_role && board.pilots_support_role.length) {
        take(filterPilotsLocal(board.pilots_support_role, true, true, false, false), true);
      } else {
        take(filterPilotsLocal(board.pilots || [], true, true, false, true), true);
      }
    } else if (supportRole) {
      /* Mixed Support top-20 is cut by Super Crit at bake — high expected / SAC kits
         (e.g. Argi +10%) can sit only on Support×UR. Merge then re-rank by expected. */
      var suppMain = board.pilots_support_role || [];
      var suppUr = board.pilots_support_role_ur_only || [];
      if (suppMain.length || suppUr.length) {
        var mergedSupp = mergePilotListsByChar(suppMain, suppUr, mode);
        take(
          mergedSupp.length ? mergedSupp : (suppMain.length ? suppMain : suppUr),
          !!(board.support_role_partial || board.support_role_ur_only_partial)
            || (mergedSupp.length || suppMain.length || suppUr.length) < 10
        );
      } else {
        take(filterPilotsLocal(board.pilots || [], false, false, false, true), true);
      }
    } else if (sameRole && urOnly) {
      if (board.pilots_ur_only && board.pilots_ur_only.length) {
        take(filterPilotsLocal(board.pilots_ur_only, false, noShinn, true, false, false), !!board.ur_only_partial);
      } else if (board.pilots_same_role && board.pilots_same_role.length) {
        take(filterPilotsLocal(board.pilots_same_role, false, noShinn, false, false, true), !!board.same_role_partial);
      } else {
        take(filterPilotsLocal(board.pilots || [], false, noShinn, true, false, true), true);
      }
    } else if (sameRole && noUr) {
      // Prefer same-role board (deeper store) then strip UR — fills Support/Defense lists.
      if (board.pilots_same_role && board.pilots_same_role.length) {
        take(filterPilotsLocal(board.pilots_same_role, true, true, false, false), !!board.same_role_partial);
      } else if (board.pilots_no_ur && board.pilots_no_ur.length) {
        take(filterPilotsLocal(board.pilots_no_ur, false, false, true, false), !!board.no_ur_partial);
      } else {
        take(filterPilotsLocal(board.pilots || [], true, true, true, false), true);
      }
      // If intersection is still thin, try the other dedicated board as a second pass.
      if (rows.length < 10 && board.pilots_no_ur && board.pilots_no_ur.length) {
        var alt = filterPilotsLocal(board.pilots_no_ur, false, false, true, false);
        if (alt.length > rows.length) take(alt, !!board.no_ur_partial);
      }
    } else if (sameRole && noShinn) {
      // Attack + same-role + No Shinn: filter Shinn out of the same-role board.
      if (board.pilots_same_role && board.pilots_same_role.length) {
        take(filterPilotsLocal(board.pilots_same_role, false, true, false, false), !!board.same_role_partial);
      } else if (board.pilots_no_shinn && board.pilots_no_shinn.length) {
        take(filterPilotsLocal(board.pilots_no_shinn, false, false, true, false), !!board.no_shinn_partial);
      } else {
        take(filterPilotsLocal(board.pilots || [], false, true, true, false), true);
      }
    } else if (sameRole) {
      if (board.pilots_same_role && board.pilots_same_role.length) {
        take(board.pilots_same_role, !!board.same_role_partial && board.pilots_same_role.length < 10);
      } else {
        take(filterPilotsLocal(board.pilots || [], false, false, true, false), true);
      }
    } else if (urOnly && noShinn) {
      if (board.pilots_ur_only && board.pilots_ur_only.length) {
        take(filterPilotsLocal(board.pilots_ur_only, false, true, false, false, false), !!board.ur_only_partial);
      } else if (board.pilots_no_shinn && board.pilots_no_shinn.length) {
        take(filterPilotsLocal(board.pilots_no_shinn, false, false, false, false, true), !!board.no_shinn_partial);
      } else {
        take(filterPilotsLocal(board.pilots || [], false, true, false, false, true), true);
      }
    } else if (urOnly) {
      if (board.pilots_ur_only && board.pilots_ur_only.length) {
        take(board.pilots_ur_only, !!board.ur_only_partial && board.pilots_ur_only.length < 10);
      } else {
        take(filterPilotsLocal(board.pilots || [], false, false, false, false, true), true);
      }
    } else if (noUr) {
      if (board.pilots_no_ur && board.pilots_no_ur.length) {
        take(board.pilots_no_ur, !!board.no_ur_partial && board.pilots_no_ur.length < 10);
      } else {
        take(filterPilotsLocal(board.pilots || [], true, true, false, false), true);
      }
    } else if (noShinn) {
      if (board.pilots_no_shinn && board.pilots_no_shinn.length) {
        take(board.pilots_no_shinn, !!board.no_shinn_partial && board.pilots_no_shinn.length < 10);
      } else {
        take(filterPilotsLocal(board.pilots || [], false, true, false, false), true);
      }
    } else {
      rows = board.pilots || [];
    }
    return {
      pilots: sortDamageTop10(rows, mode),
      partial: !!partial || rows.length < 10,
      supportAttackBoard: !!(supportRole && isAttackUnit()),
      supportCounter: !!(isAttackUnit() && state.supportCounterOn)
    };
  }

  function forEachBoard(entry, fn) {
    if (!entry || typeof fn !== 'function') return;
    fn(entry);
    if (entry.modes) {
      RANK_MODES.forEach(function (mode) {
        var board = entry.modes[mode];
        if (board && board !== entry) fn(board);
      });
    }
  }

  // Every BSP board list that can appear in the Top 10 UI (incl. Support×UR).
  var BOARD_PILOT_LIST_KEYS = [
    'pilots',
    'pilots_no_ur',
    'pilots_ur_only',
    'pilots_no_shinn',
    'pilots_same_role',
    'pilots_support_role',
    'pilots_support_role_ur_only',
    'pilots_support_role_no_ur',
    'pilots_no_active_skills',
    'pilots_support_role_no_active_skills',
    'pilots_support_role_ur_only_no_active_skills',
    'pilots_support_role_no_ur_no_active_skills',
    'pilots_same_role_no_active_skills',
    'pilots_no_ur_no_active_skills',
    'pilots_ur_only_no_active_skills',
    'pilots_no_shinn_no_active_skills',
    'pilots_support_counter',
    'pilots_support_counter_no_ur',
    'pilots_support_counter_ur_only',
    'pilots_support_counter_same_role',
    'pilots_support_counter_no_ur_same_role',
    'pilots_support_counter_ur_only_same_role',
    'pilots_defender',
    'pilots_defender_no_skills'
  ];

  function forEachBoardPilotList(board, fn) {
    if (!board || typeof fn !== 'function') return;
    BOARD_PILOT_LIST_KEYS.forEach(function (key) {
      fn(board[key], key);
    });
  }

  function applyAffinityToEntry(entry, affinityMap, unitId) {
    if (!entry || !affinityMap) return;
    var uid = String(unitId || state.unitId || '');
    function enrich(list) {
      (list || []).forEach(function (p) {
        var cid = String(((p && p.char) || {}).id || '');
        if (!cid) return;
        var key = uid + ':' + cid;
        if (Object.prototype.hasOwnProperty.call(affinityMap, key)) {
          p.affinity_matches = normalizeAffinityMatches(affinityMap[key] || []);
        }
      });
    }
    forEachBoard(entry, function (board) {
      forEachBoardPilotList(board, function (list) { enrich(list); });
    });
    enrich(entry.pilots_defender);
    enrich(entry.pilots_defender_no_skills);
  }

  async function enrichAffinityMatches(entry, unitId, lang) {
    if (!entry) return entry;
    var seen = {};
    var charIds = [];
    var pairs = [];
    function collect(list) {
      (list || []).forEach(function (p) {
        var cid = String(((p && p.char) || {}).id || '');
        if (!cid || seen[cid]) return;
        seen[cid] = 1;
        charIds.push(cid);
        pairs.push(String(unitId) + ':' + cid);
      });
    }
    forEachBoard(entry, function (board) {
      forEachBoardPilotList(board, function (list) { collect(list); });
    });
    collect(entry.pilots_defender);
    collect(entry.pilots_defender_no_skills);
    if (!charIds.length) return entry;
    try {
      // aff_v=2 busts stale browser caches of dual normal+SP affinity payloads.
      var q = 'lang=' + encodeURIComponent(lang || 'EN')
        + '&char_ids=' + encodeURIComponent(charIds.join(','))
        + '&pairs=' + encodeURIComponent(pairs.join(','))
        + '&aff_v=2';
      var res = await fetch('/api/meta_synergy_pilot_skills?' + q, { credentials: 'same-origin', cache: 'no-store' });
      if (!res.ok) return entry;
      var data = await res.json();
      applyAffinityToEntry(entry, data.affinity_by_pair || {}, unitId);
      var skills = data.skills_by_char || {};
      function attachSkills(list) {
        (list || []).forEach(function (p) {
          var cid = String(((p && p.char) || {}).id || '');
          // Do not overwrite DEF survival skills (or empty skills-off lists) with ATK skills.
          if (cid && skills[cid] && !p.active_skills && !p.survival_skills) {
            p.active_skills = skills[cid];
          }
        });
      }
      forEachBoard(entry, function (board) {
        forEachBoardPilotList(board, function (list, key) {
          // Defender boards ship survival skills from the server — do not attach ATK skills.
          if (key === 'pilots_defender' || key === 'pilots_defender_no_skills') return;
          attachSkills(list);
        });
      });
    } catch (_) {}
    return entry;
  }

  function renderActivePanel() {
    if (!state.open || !state.unitId) return;
    var entry = getCachedEntry(state.unitId);
    if (!entry) return;
    var skillsBefore = state.skillsOn;
    var view = pilotsForView(entry);
    /* pilotsForView may force skills on for SAC boards — keep the Skills button in sync. */
    if (skillsBefore !== state.skillsOn) syncSkillsToggle();
    var pilots = view.pilots || [];
    if (!pilots.length) {
      var emptyMsg = view.supportCounter
        ? (t('unit_best_pilot_support_counter_pending')
          || 'Support Attack/Counter board not cached yet — rebuild Support units or try again shortly.')
        : (t('msy_no_eligible_pilots') || 'No eligible pilots for this filter.');
      setPanelHtml('<div class="unit-best-pilot-empty">' + esc(emptyMsg) + '</div>');
      return;
    }
    var note = '';
    if (view.partial) {
      note = '<div class="unit-best-pilot-filter-note">'
        + esc(t('unit_best_pilot_filter_partial')
          || 'Showing calculator pilots that match this filter from the main top 10. A full non-UR / No-Shinn top 10 needs a dedicated calculator rebuild.')
        + '</div>';
    } else if (view.supportCounter && isAttackUnit()) {
      note = '<div class="unit-best-pilot-filter-note">'
        + esc(t('unit_best_pilot_support_counter_attack_note')
          || 'S.Attack ON (Attack MS): only ungated SAC ATK% changes Expected (e.g. Argi +10%). Other Supporters stay the same — their SAC lines need a Support-type MS.')
        + '</div>';
    } else if (view.supportCounter) {
      note = '<div class="unit-best-pilot-filter-note">'
        + esc(t('unit_best_pilot_support_counter_note')
          || 'Ranked with Support Attack/Counter MS ATK % on (same as Damage Calculator toggle).')
        + '</div>';
    } else if (view.supportAttackBoard) {
      note = '<div class="unit-best-pilot-filter-note">'
        + esc(t('unit_best_pilot_support_attack_note')
          || 'Supporters on Attack MS: ranked by expected damage. Use the S.Attack icon on ungated SAC pilots (e.g. Argi) to apply their ATK% — other Supporters unchanged. Fair /cal: LB3, Eternal Expert, no OP/supporter.')
        + '</div>';
    } else if (view.skillsOff) {
      note = '<div class="unit-best-pilot-filter-note">'
        + esc(t('unit_best_pilot_skills_off_note')
          || 'Ranked without active skills (stats, affinity, and best weapon only).')
        + '</div>';
    }
    setPanelHtml(note + renderPilotGrid(pilots, state.unitId, view.defender));
  }

  function hideTriggers() {
    global.document.querySelectorAll('.unit-best-pilot-btn-slot').forEach(function (slot) {
      slot.innerHTML = '';
    });
  }

  function syncTriggerActive() {
    global.document.querySelectorAll('.unit-best-pilot-btn').forEach(function (btn) {
      btn.classList.toggle('is-active', !!state.open);
      btn.setAttribute('aria-expanded', state.open ? 'true' : 'false');
    });
  }

  function renderSkeletonGrid() {
    var cards = [];
    for (var i = 0; i < 6; i++) {
      cards.push(
        '<div class="msy-pilot-card msy-pilot-card--skeleton" aria-hidden="true">'
        + '<span class="msy-pilot-rank msy-skel-bar"></span>'
        + '<div class="msy-pilot-skel-body">'
        + '<div class="msy-pilot-skel-thumb"></div>'
        + '<div class="msy-pilot-skel-lines">'
        + '<div class="msy-skel-line"></div><div class="msy-skel-line msy-skel-line--short"></div>'
        + '</div></div>'
        + '<div class="msy-skel-dmg"></div>'
        + '</div>'
      );
    }
    var mid = Math.ceil(cards.length / 2);
    return '<div class="msy-pilot-grid msy-pilot-grid--loading" aria-busy="true">'
      + '<div class="msy-pilot-col">' + cards.slice(0, mid).join('') + '</div>'
      + '<div class="msy-pilot-col">' + cards.slice(mid).join('') + '</div>'
      + '</div>';
  }

  function apiQuery() {
    var lang = (global.S && global.S.lang) || 'EN';
    return 'lang=' + encodeURIComponent(lang)
      + '&lb_tier=3&def_tier=3&rank_mode=' + encodeURIComponent(state.rankMode || 'super_crit')
      + '&top_pilots=10&bsp=1&all_modes=1';
  }

  function pilotThumb(c) {
    if (!c) return '';
    var row = {
      thum: c.thum || c.portrait || '',
      rarity: c.rarity || 'N'
    };
    var inner = typeof global.renderTagModalThumb === 'function'
      ? global.renderTagModalThumb(row, 'char')
      : (typeof global.renderListThumb === 'function'
        ? global.renderListThumb(row, 'char', 64, { pickerThumb: true }) : '');
    var rarity = String(c.rarity || '');
    var spBadge = '';
    // Non-UR pilots are ranked on SP stats — badge so users know.
    if (rarity && rarity !== 'UR') {
      var spIcon = imgUrl('/static/images/UI/UI_Common_Icon_Sp.webp');
      spBadge = '<span class="msy-pilot-sp-badge" title="'
        + escAttr(t('unit_best_pilot_sp_stats') || 'Ranked with SP stats')
        + '" aria-label="'
        + escAttr(t('unit_best_pilot_sp_stats') || 'Ranked with SP stats')
        + '"><img src="' + escAttr(spIcon) + '" alt="SP" loading="lazy" decoding="async" onerror="this.parentNode.style.display=\'none\'"></span>';
    }
    return '<div class="tag-unit-icon-wrapper msy-pilot-thumb-wrap">' + inner + spBadge + '</div>';
  }

  function pilotActiveSkillIconsHtml(pilot) {
    var skills = (pilot && pilot.active_skills) || [];
    var active = skills.filter(function (sk) { return sk && sk.active; });
    if (!active.length) return '';
    var html = '<div class="msy-pilot-skills msy-pilot-skills--dmg" title="'
      + escAttr(t('unit_best_pilot_active_skills') || 'Active skills used in ranking')
      + '">';
    active.forEach(function (sk) {
      html += '<span class="msy-pilot-skill msy-pilot-skill--active" title="' + escAttr(sk.name || '') + '">';
      if (sk.icon) {
        html += '<img class="msy-pilot-skill-ic" src="' + escAttr(imgUrl(sk.icon)) + '" alt="" loading="lazy" decoding="async" onerror="this.style.display=\'none\'">';
      } else {
        html += '<span class="msy-pilot-skill-fallback">' + esc((sk.name || '?').charAt(0)) + '</span>';
      }
      html += '</span>';
    });
    html += '</div>';
    return html;
  }

  function normalizeAffinityMatches(aff) {
    // Keep one row per affinity family (strip " LV N"); prefer the highest level
    // so stale dual normal+SP payloads never paint both.
    var rows = Array.isArray(aff) ? aff : [];
    var best = {};
    var order = [];
    rows.forEach(function (row) {
      if (!row || typeof row !== 'object') return;
      var name = String(row.ability || '').trim();
      var base = name.replace(/\s*LV\s*\d+\s*$/i, '').trim().toLowerCase() || name.toLowerCase();
      var lv = 0;
      var m = name.match(/\bLV\s*(\d+)\b/i);
      if (m) lv = parseInt(m[1], 10) || 0;
      var prev = best[base];
      if (!prev) {
        best[base] = { lv: lv, row: row };
        order.push(base);
        return;
      }
      if (lv > prev.lv) best[base] = { lv: lv, row: row };
    });
    return order.map(function (k) { return best[k].row; });
  }

  function roleIconHtml(c) {
    if (!c || !c.role_icon) return '';
    return '<img src="' + escAttr(imgUrl(c.role_icon)) + '" alt="" style="width:14px;height:14px;flex-shrink:0" loading="lazy" onerror="this.style.display=\'none\'">';
  }

  function pilotAffinityHtml(pilot) {
    var aff = normalizeAffinityMatches(pilot.affinity_matches || []);
    if (!aff.length) return '';
    var html = '<div class="msy-pilot-affinity">';
    aff.forEach(function (row) {
      html += '<div class="msy-pilot-affinity-row">';
      if (row.ability) {
        html += '<div class="msy-pilot-affinity-ability">' + esc(row.ability) + '</div>';
      }
      if (row.tags && row.tags.length) {
        html += '<div class="msy-pilot-affinity-tags">' + row.tags.map(function (tag) {
          return '<span class="msy-pilot-affinity-tag">' + esc(tag) + '</span>';
        }).join('') + '</div>';
      }
      if (row.detail) {
        html += '<div class="msy-pilot-affinity-detail">' + esc(row.detail) + '</div>';
      }
      html += '</div>';
    });
    html += '</div>';
    return html;
  }

  function pilotFormulaStatHtml(pilot) {
    if (!pilot) return '';
    var parts = '';
    if (pilot.char_atk != null) {
      var statKey = { Ranged: 'stat_ranged', Melee: 'stat_melee', Awaken: 'stat_awaken' };
      var label = '';
      if (pilot.formula_stat) {
        var fk = statKey[pilot.formula_stat] || '';
        label = fk ? (t(fk) || pilot.formula_stat) : pilot.formula_stat;
      } else {
        label = t('stat_atk') || 'ATK';
      }
      var line = t('msy_formula_stat')
        ? t('msy_formula_stat').replace('{stat}', label).replace('{val}', fmtN(pilot.char_atk))
        : (label + ': ' + fmtN(pilot.char_atk));
      parts += '<div class="msy-pilot-formula-stat">' + esc(line) + '</div>';
    }
    if (pilot.dmg_dealt_pct != null && pilot.dmg_dealt_pct !== '') {
      // Match Damage Simulator "Damage Dealt" input / Passive Bonuses (passive only).
      var passive = pilot.dmg_dealt_passive_pct != null
        ? (pilot.dmg_dealt_passive_pct | 0)
        : (pilot.dmg_dealt_pct | 0);
      var dmgTpl = t('msy_dmg_dealt') || 'Damage Dealt: {n}%';
      var dmgLine = dmgTpl.replace('{n}', String(passive));
      var title = (t('msy_dmg_dealt_title') || 'Damage Dealt Up % (passive bonuses)')
        .replace('{p}', String(passive))
        .replace('{v}', '0');
      parts += '<div class="msy-pilot-dmg-dealt-pct" title="' + escAttr(title) + '">'
        + esc(dmgLine) + '</div>';
    }
    /* Attack MS: badge only while card S.Attack is on. Support MS SAC board: always if stamped. */
    var sacPct = pilot.support_counter_atk_pct | 0;
    var showSacBadge = sacPct > 0 && (!isAttackUnit() || !!state.supportCounterOn);
    if (showSacBadge) {
      var sacTpl = t('unit_best_pilot_sac_atk_pct') || 'SAC ATK +{n}%';
      var sacLine = sacTpl.replace('{n}', String(sacPct));
      var sacTip = t('unit_best_pilot_sac_atk_tip')
        || 'Support Attack/Counter MS ATK % that matches this unit (not Support-type-only lines on Attack MS).';
      parts += '<div class="msy-pilot-sac-atk-pct" title="' + escAttr(sacTip) + '">'
        + esc(sacLine) + '</div>';
    }
    // Affinity match wording is redundant — tag/detail icons already indicate the match.
    return parts;
  }

  function pilotDamage(pilot, modeOverride) {
    if (!pilot) return 0;
    /* Support Attack discoverability: crit-weighted expected damage (Argi 65% crit + SAC).
       Must apply even when sort passes rankMode — otherwise UI shows Expected but ranks by Super Crit. */
    if (usesExpectedDmgRank()) {
      var exp = parseFloat(pilot.expected_dmg != null ? pilot.expected_dmg : 0) || 0;
      if (exp > 0) return exp;
    }
    var mode = modeOverride || state.rankMode || 'super_crit';
    var field = RANK_MODE_DMG[mode] || 'super_crit_dmg';
    var cr = pilot.crit_rate | 0;
    var gc = !!(pilot.guaranteed_crit || cr >= 100);
    var canCrit = gc || cr > 0;
    if ((mode === 'super_crit' || mode === 'crit') && !canCrit) {
      // Published boards store this vigor's non-crit hit in the mode field.
      // Cross-fill then writes the high-vigor board into normal_dmg, so ranking
      // a 0% crit Supercharged row by normal_dmg drops the Supercharged score.
      var modeDmg = parseFloat(pilot[field] != null ? pilot[field] : 0) || 0;
      if (modeDmg > 0) return modeDmg;
      return pilot.normal_dmg || pilot.score || 0;
    }
    return pilot[field] || pilot.peak_dmg || pilot.score || pilot.max_damage || 0;
  }

  function sortPilotsByCalcDamage(pilots, modeOverride) {
    if (!pilots || !pilots.length) return pilots || [];
    var mode = modeOverride || state.rankMode || 'super_crit';
    return pilots.slice().sort(function (a, b) {
      return pilotDamage(b, mode) - pilotDamage(a, mode);
    }).map(function (p, i) {
      var row = Object.assign({}, p);
      row.rank = i + 1;
      return row;
    });
  }

  function pilotDefenderReasonsHtml(pilot) {
    var reasons = (pilot && pilot.reasons) || [];
    // Prefer live survival-skill chips (Force Guard×15%) over stale reason text.
    var skillChips = defenderSurvivalSkills(pilot).map(formatSurvivalSkillChip).filter(Boolean);
    var skillBases = {};
    skillChips.forEach(function (chip) {
      var base = String(chip).replace(/[×x]\s*\d+\s*%\s*$/i, '').trim().toLowerCase();
      if (base) skillBases[base] = 1;
    });
    var out = [];
    reasons.forEach(function (r) {
      var label = String(r);
      // Normalize "Force Guard 15%" → "Force Guard×15%"
      var m = label.match(/^(.+?)\s+(\d+)\s*%$/);
      if (m && !/^(EHTK|DR|Atk|EN|SD|SDx2|Series SD|Revive)/i.test(m[1].trim())) {
        label = m[1].trim() + '×' + m[2] + '%';
      }
      var base = label.replace(/[×x]\s*\d+\s*%\s*$/i, '').trim().toLowerCase();
      if (skillBases[base]) return; // replaced by skillChips below
      out.push(label);
    });
    skillChips.forEach(function (chip) { out.push(chip); });
    if (!out.length) return '';
    return '<div class="msy-pilot-defender-reasons">'
      + out.map(function (label) {
        var cls = 'msy-pilot-defender-chip';
        if (/^Series SD$/i.test(label)) cls += ' msy-pilot-defender-chip--series-sd';
        else if (/^DR\s+\d+%/i.test(label)) cls += ' msy-pilot-defender-chip--dr';
        else if (/^SDx2$/i.test(label)) cls += ' msy-pilot-defender-chip--sdx2';
        else if (/[×x]\s*\d+\s*%\s*$/i.test(label) || (/\d+%\s*$/.test(label) && !/^EHTK|^Atk|^DR|^EN|^SD|^Revive/i.test(label))) {
          cls += ' msy-pilot-defender-chip--skill';
        }
        return '<span class="' + cls + '">' + esc(label) + '</span>';
      }).join('')
      + '</div>';
  }

  function formatSurvivalSkillChip(sk) {
    if (!sk) return '';
    var name = String(sk.name || '').replace(/\s*LV\s*\d+\s*$/i, '').trim() || String(sk.name || '');
    var pct = sk.taken_down_pct | 0;
    if (pct > 0) return name + '×' + pct + '%';
    return name;
  }

  function defenderSurvivalSkills(pilot) {
    if (!pilot) return [];
    if (pilot.survival_skills && pilot.survival_skills.length) return pilot.survival_skills;
    var skills = pilot.active_skills || [];
    return skills.filter(function (sk) { return sk && sk.active; });
  }

  function pilotDefenderSkillIconsHtml(pilot) {
    var active = defenderSurvivalSkills(pilot);
    if (!active.length) return '';
    var html = '<div class="msy-pilot-skills msy-pilot-skills--def" title="'
      + escAttr(t('unit_best_pilot_survival_skills') || 'Active skills used for survivability')
      + '">';
    active.forEach(function (sk) {
      var tip = formatSurvivalSkillChip(sk) || sk.name || '';
      html += '<span class="msy-pilot-skill msy-pilot-skill--active" title="' + escAttr(tip) + '">';
      if (sk.icon) {
        html += '<img class="msy-pilot-skill-ic" src="' + escAttr(imgUrl(sk.icon)) + '" alt="" loading="lazy" decoding="async" onerror="this.style.display=\'none\'">';
      } else {
        html += '<span class="msy-pilot-skill-fallback">' + esc((sk.name || '?').charAt(0)) + '</span>';
      }
      html += '</span>';
    });
    html += '</div>';
    return html;
  }

  function defenderScoreHoverTitle(pilot) {
    var parts = (pilot && pilot.score_parts) || {};
    var lines = [];
    lines.push(t('unit_best_pilot_defender_score') || 'Defender score');
    lines.push('');
    var survW = parts.survival_weight != null ? parts.survival_weight : 0.72;
    var ctrW = parts.counter_weight != null ? parts.counter_weight : 0.05;
    lines.push((t('unit_best_pilot_score_survival') || 'Survival (tankiness × {w}): {n}')
      .replace('{w}', String(survW))
      .replace('{n}', String(parts.survival != null ? parts.survival : '—')));
    lines.push((t('unit_best_pilot_score_htk_ex') || 'HTK vs Weapon A (EX): {n}')
      .replace('{n}', String(pilot.htk_ex != null ? pilot.htk_ex : '—')));
    lines.push((t('unit_best_pilot_score_htk_next') || 'HTK vs Weapon B: {n}')
      .replace('{n}', String(pilot.htk_next != null ? pilot.htk_next : '—')));
    lines.push((t('unit_best_pilot_score_ehtk') || 'Combined EHTK (0.55×A + 0.45×B): {n}')
      .replace('{n}', String(pilot.ehtk != null ? pilot.ehtk : '—')));
    if (parts.ehtk_soft != null) {
      lines.push((t('unit_best_pilot_score_ehtk_soft') || 'Soft EHTK (HP ÷ dmg taken): {n}')
        .replace('{n}', String(parts.ehtk_soft)));
    }
    lines.push((t('unit_best_pilot_score_sd') || 'Support Defense bonus: {n} (SD +{c})')
      .replace('{n}', String(parts.sd != null ? parts.sd : 0))
      .replace('{c}', String(pilot.sd_plus_count != null ? pilot.sd_plus_count : 0)));
    if (parts.series_sd_bonus) {
      lines.push((t('unit_best_pilot_score_series_sd') || 'Series Support Defense bonus: +{n}')
        .replace('{n}', String(parts.series_sd_bonus)));
    }
    var passDr = parts.passive_taken_down_pct != null
      ? parts.passive_taken_down_pct
      : (pilot.passive_taken_down_pct != null ? pilot.passive_taken_down_pct : null);
    var skillDr = parts.skill_taken_down_pct != null
      ? parts.skill_taken_down_pct
      : (pilot.skill_taken_down_pct != null ? pilot.skill_taken_down_pct : null);
    if (parts.taken_down_pct) {
      lines.push((t('unit_best_pilot_score_dr') || 'Damage taken down (total): {n}%')
        .replace('{n}', String(parts.taken_down_pct)));
    }
    if (passDr) {
      lines.push((t('unit_best_pilot_score_dr_passive') || 'Damage taken down (affinity): {n}%')
        .replace('{n}', String(passDr)));
    }
    if (skillDr) {
      lines.push((t('unit_best_pilot_score_dr_skill') || 'Damage taken down (active skills): {n}%')
        .replace('{n}', String(skillDr)));
    }
    var survSkills = defenderSurvivalSkills(pilot);
    if (survSkills.length) {
      lines.push(t('unit_best_pilot_survival_skills') || 'Active skills used for survivability');
      survSkills.forEach(function (sk) {
        lines.push('• ' + (formatSurvivalSkillChip(sk) || sk.name || '?'));
      });
    }
    lines.push((t('unit_best_pilot_score_en') || 'EN sustain: {n}')
      .replace('{n}', String(parts.en != null ? parts.en : 0)));
    lines.push((t('unit_best_pilot_score_counter') || 'Counter damage (tiebreaker × {w}): {n}')
      .replace('{w}', String(ctrW))
      .replace('{n}', String(parts.counter != null ? parts.counter : 0)));
    if (parts.revive) {
      lines.push((t('unit_best_pilot_score_revive') || 'Revive floor: +{n}')
        .replace('{n}', String(parts.revive)));
    }
    lines.push('');
    lines.push((t('unit_best_pilot_score_total') || 'Total: {n}')
      .replace('{n}', String(pilot.score != null ? pilot.score : 0)));
    lines.push(t('unit_best_pilot_defender_bully')
      || 'Inbound hits: Destiny Gundam EX + Shinn (Weapon A EX + Weapon B).');
    return lines.join('\n');
  }

  function renderPilotCard(unitId, pilot, defenderMode) {
    var c = pilot.char || {};
    if (defenderMode) {
      var score = pilot.score != null ? pilot.score : 0;
      var ehtk = pilot.ehtk != null ? pilot.ehtk : '';
      var sub = '';
      if (ehtk !== '') {
        sub += '<div class="msy-pilot-sub">' + esc((t('unit_best_pilot_ehtk') || 'EHTK {n}').replace('{n}', String(ehtk))) + '</div>';
      }
      if (pilot.out_peak_dmg) {
        sub += '<div class="msy-pilot-sub">' + esc((t('unit_best_pilot_counter_dmg') || 'Atk {n}').replace('{n}', fmtN(pilot.out_peak_dmg))) + '</div>';
      }
      var cardCls = 'msy-pilot-card msy-pilot-card--defender';
      if (pilot.series_sd) cardCls += ' msy-pilot-card--series-sd';
      var skillIcons = state.skillsOn ? pilotDefenderSkillIconsHtml(pilot) : '';
      return '<div class="' + cardCls + '">'
        + '<span class="msy-pilot-rank">' + esc(String(pilot.rank || '')) + '</span>'
        + '<button type="button" class="msy-pilot-open" title="' + escAttr(t('msy_open_char') || 'Open pilot') + '" onclick="openDetail(\'character\',\'' + escJs(String(c.id)) + '\')">'
        + '<div class="msy-pilot-thumb">' + pilotThumb(c) + '</div>'
        + '<div class="msy-pilot-body">'
        + '<div class="msy-pilot-name-row">' + roleIconHtml(c)
        + '<span class="msy-pilot-name" title="' + escAttr(c.name || '') + '">' + esc(c.name || '') + '</span>'
        + '</div>'
        + sub
        + pilotAffinityHtml(pilot)
        + pilotDefenderReasonsHtml(pilot)
        + '</div></button>'
        + '<div class="msy-pilot-dmg-col"><div class="msy-pilot-dmg" title="'
        + escAttr(defenderScoreHoverTitle(pilot)) + '">'
        + fmtN(score) + '</div>'
        + skillIcons
        + '</div></div>';
    }
    var mode = state.rankMode || 'normal';
    var rankExpected = usesExpectedDmgRank();
    var dmg = pilotDamage(pilot);
    var subD = '';
    var critPct = pilot.crit_rate | 0;
    var isGc = !!(pilot.guaranteed_crit || critPct >= 100);
    var crTpl = t('msy_crit_rate') || '{n}% crit';
    if (isGc) {
      subD += '<div class="msy-pilot-sub msy-pilot-sub--gc">' + esc(t('msy_guaranteed_crit') || 'Guaranteed Crit') + '</div>';
      subD += '<div class="msy-pilot-sub">' + esc(crTpl.replace('{n}', '100')) + '</div>';
    } else {
      // Always show crit % (including 0) so non-Shinn rates are visible.
      subD += '<div class="msy-pilot-sub">' + esc(crTpl.replace('{n}', String(critPct))) + '</div>';
    }
    /* Non-GC: show both hit outcomes — ranking number stays the selected metric. */
    var normalDmg = parseFloat(pilot.normal_dmg != null ? pilot.normal_dmg : 0) || 0;
    var critDmg = parseFloat(
      mode === 'super_crit'
        ? (pilot.super_crit_dmg != null ? pilot.super_crit_dmg : pilot.crit_dmg)
        : (pilot.crit_dmg != null ? pilot.crit_dmg : pilot.super_crit_dmg)
    ) || 0;
    var altDmgHtml = '';
    var dmgTitle = '';
    var showDual = !isGc && critPct > 0 && normalDmg > 0 && critDmg > 0 && normalDmg !== critDmg;
    if (rankExpected) {
      /* Expected primary; keep Super Crit as secondary so users can still compare. */
      if (critDmg > 0 && critDmg !== dmg) {
        altDmgHtml = '<div class="msy-pilot-dmg-alt" title="'
          + escAttr(t('msy_dmg_if_crit_tip') || 'Damage if this attack crits') + '">'
          + esc(metricLabel('super_crit')) + ' ' + fmtN(critDmg) + '</div>';
      }
      dmgTitle = (t('unit_best_pilot_expected_tip')
        || 'Expected damage (crit rate weighted). Better match for Support Attack feel than forced Super Critical.')
        + (critDmg > 0 ? ' · ' + metricLabel('super_crit') + ': ' + fmtN(critDmg) : '');
    } else if (showDual) {
      if (mode === 'normal') {
        altDmgHtml = '<div class="msy-pilot-dmg-alt" title="'
          + escAttr(t('msy_dmg_if_crit_tip') || 'Damage if this attack crits') + '">'
          + esc(metricLabel('crit')) + ' ' + fmtN(critDmg) + '</div>';
        dmgTitle = (t('msy_dmg_pair_tip') || 'Normal hit: {n} · If crit: {c}')
          .replace('{n}', fmtN(normalDmg)).replace('{c}', fmtN(critDmg));
      } else {
        altDmgHtml = '<div class="msy-pilot-dmg-alt" title="'
          + escAttr(t('msy_dmg_if_normal_tip') || 'Damage if this attack does not crit') + '">'
          + esc(metricLabel('normal')) + ' ' + fmtN(normalDmg) + '</div>';
        dmgTitle = (t('msy_dmg_pair_tip') || 'If crit: {c} · Otherwise: {n}')
          .replace('{c}', fmtN(critDmg)).replace('{n}', fmtN(normalDmg));
      }
    }
    /* Primary number: Expected on Support Attack discoverability; else metric dropdown. */
    var primaryKind = rankExpected
      ? (t('unit_best_pilot_expected') || 'Expected')
      : metricLabel(mode);
    var dmgKindCls = 'msy-pilot-dmg'
      + (rankExpected || mode === 'crit' || mode === 'super_crit' || isGc ? ' msy-pilot-dmg--crit' : '')
      + (!rankExpected && mode === 'normal' ? ' msy-pilot-dmg--normal' : '');
    var dmgInner = '<span class="msy-pilot-dmg-kind">' + esc(primaryKind) + '</span>'
      + '<span class="msy-pilot-dmg-val">' + fmtN(dmg) + '</span>';
    var skillIcons = state.skillsOn ? pilotActiveSkillIconsHtml(pilot) : '';
    var sacCardToggle = attackMsCardSacToggleHtml(pilot);
    return '<div class="msy-pilot-card' + (sacCardToggle ? ' msy-pilot-card--has-sac-toggle' : '') + '" data-ubp-cid="' + escAttr(String(c.id)) + '">'
      + '<span class="msy-pilot-rank">' + esc(String(pilot.rank || '')) + '</span>'
      + '<button type="button" class="msy-pilot-open" title="' + escAttr(t('msy_open_char') || 'Open pilot') + '" onclick="openDetail(\'character\',\'' + escJs(String(c.id)) + '\')">'
      + '<div class="msy-pilot-thumb">' + pilotThumb(c) + '</div>'
      + '<div class="msy-pilot-body">'
      + '<div class="msy-pilot-name-row">' + roleIconHtml(c)
      + '<span class="msy-pilot-name" title="' + escAttr(c.name || '') + '">' + esc(c.name || '') + '</span>'
      + '</div>'
      + subD
      + pilotAffinityHtml(pilot)
      + '</div></button>'
      + '<div class="msy-pilot-dmg-col"><div class="' + dmgKindCls + '"'
      + (dmgTitle ? ' title="' + escAttr(dmgTitle) + '"' : '') + '>' + dmgInner + '</div>'
      + altDmgHtml
      + pilotFormulaStatHtml(pilot)
      + skillIcons
      + sacCardToggle
      + '</div></div>';
  }

  function renderPilotGrid(pilots, unitId, defenderMode) {
    if (!pilots || !pilots.length) {
      return '<div class="unit-best-pilot-empty">' + esc(t('unit_best_pilot_empty') || 'No eligible pilots found.') + '</div>';
    }
    var mid = Math.ceil(pilots.length / 2);
    var left = pilots.slice(0, mid).map(function (p) { return renderPilotCard(unitId, p, defenderMode); }).join('');
    var right = pilots.slice(mid).map(function (p) { return renderPilotCard(unitId, p, defenderMode); }).join('');
    return '<div class="msy-pilot-grid">'
      + '<div class="msy-pilot-col">' + left + '</div>'
      + '<div class="msy-pilot-col">' + right + '</div>'
      + '</div>';
  }

  function setPanelHtml(html) {
    var panel = global.document.getElementById('unitBestPilotPanel');
    if (panel) panel.innerHTML = html;
  }

  function showLoading() {
    setPanelHtml('<div class="unit-best-pilot-loading"><div class="spinner" style="width:18px;height:18px;border-width:2px"></div>'
      + esc(t('unit_best_pilot_loading') || 'Loading top 10 damage pilots…') + '</div>'
      + renderSkeletonGrid());
  }

  function scriptVersion() {
    var el = global.document.querySelector('script[src*="unit_best_pilots.js"]');
    if (!el || !el.src) return '';
    var m = el.src.match(/[?&]v=([^&]+)/);
    return m ? decodeURIComponent(m[1]) : '';
  }

  function loadScriptOnce(src) {
    return new Promise(function (resolve, reject) {
      var base = src.split('?')[0];
      var existing = global.document.querySelector('script[src="' + src + '"]')
        || global.document.querySelector('script[src^="' + base + '"]');
      if (existing) {
        resolve();
        return;
      }
      var s = global.document.createElement('script');
      s.src = src;
      s.defer = true;
      s.onload = function () { resolve(); };
      s.onerror = function () { reject(new Error('script load failed: ' + src)); };
      global.document.head.appendChild(s);
    });
  }

  var dcEnginePromise = null;
  function ensureDcEngine() {
    if (global.MsyDcEngine) {
      return global.MsyDcEngine.ensureReady().then(function () { return global.MsyDcEngine; });
    }
    if (!dcEnginePromise) {
      var ver = scriptVersion();
      var eng = String(global.__GGEN_MSY_DC_ENGINE_JS__ || 'msy_dc_engine.js').replace(/^\/+/, '');
      if (eng.indexOf('js/') === 0) eng = eng.slice(3);
      var src = '/static/js/' + eng + (ver ? '?v=' + encodeURIComponent(ver) : '');
      dcEnginePromise = loadScriptOnce(src).then(function () {
        if (!global.MsyDcEngine) throw new Error('MsyDcEngine not loaded');
        return global.MsyDcEngine.ensureReady().then(function () { return global.MsyDcEngine; });
      });
    }
    return dcEnginePromise;
  }

  function clonePilotRow(p) {
    if (!p || typeof p !== 'object') return p;
    var row = Object.assign({}, p);
    if (p.char && typeof p.char === 'object') row.char = Object.assign({}, p.char);
    return row;
  }

  function clonePilotList(list) {
    return (list || []).map(clonePilotRow);
  }

  function boardFromPayload(payload, modeHint) {
    if (!payload || !payload.pilots || !payload.pilots.length || payload.pending) return null;
    var mode = modeHint || payload.rank_mode || 'super_crit';
    return {
      pilots: sortPilotsByCalcDamage(clonePilotList(payload.pilots), mode),
      pilots_no_ur: sortPilotsByCalcDamage(clonePilotList(payload.pilots_no_ur), mode),
      pilots_ur_only: sortPilotsByCalcDamage(clonePilotList(payload.pilots_ur_only), mode),
      pilots_no_shinn: sortPilotsByCalcDamage(clonePilotList(payload.pilots_no_shinn), mode),
      pilots_same_role: sortPilotsByCalcDamage(clonePilotList(payload.pilots_same_role), mode),
      pilots_support_role: sortPilotsByCalcDamage(clonePilotList(payload.pilots_support_role), mode),
      pilots_support_role_ur_only: sortPilotsByCalcDamage(clonePilotList(payload.pilots_support_role_ur_only), mode),
      pilots_support_role_no_ur: sortPilotsByCalcDamage(clonePilotList(payload.pilots_support_role_no_ur), mode),
      pilots_no_active_skills: sortPilotsByCalcDamage(clonePilotList(payload.pilots_no_active_skills), mode),
      pilots_support_counter: sortPilotsByCalcDamage(clonePilotList(payload.pilots_support_counter), mode),
      pilots_support_counter_no_ur: sortPilotsByCalcDamage(clonePilotList(payload.pilots_support_counter_no_ur), mode),
      pilots_support_counter_ur_only: sortPilotsByCalcDamage(clonePilotList(payload.pilots_support_counter_ur_only), mode),
      pilots_support_counter_same_role: sortPilotsByCalcDamage(clonePilotList(payload.pilots_support_counter_same_role), mode),
      pilots_support_counter_no_ur_same_role: sortPilotsByCalcDamage(clonePilotList(payload.pilots_support_counter_no_ur_same_role), mode),
      pilots_support_counter_ur_only_same_role: sortPilotsByCalcDamage(clonePilotList(payload.pilots_support_counter_ur_only_same_role), mode),
      pilots_support_role_no_active_skills: sortPilotsByCalcDamage(clonePilotList(payload.pilots_support_role_no_active_skills), mode),
      pilots_support_role_ur_only_no_active_skills: sortPilotsByCalcDamage(clonePilotList(payload.pilots_support_role_ur_only_no_active_skills), mode),
      pilots_support_role_no_ur_no_active_skills: sortPilotsByCalcDamage(clonePilotList(payload.pilots_support_role_no_ur_no_active_skills), mode),
      pilots_same_role_no_active_skills: sortPilotsByCalcDamage(clonePilotList(payload.pilots_same_role_no_active_skills), mode),
      pilots_no_ur_no_active_skills: sortPilotsByCalcDamage(clonePilotList(payload.pilots_no_ur_no_active_skills), mode),
      pilots_ur_only_no_active_skills: sortPilotsByCalcDamage(clonePilotList(payload.pilots_ur_only_no_active_skills), mode),
      pilots_no_shinn_no_active_skills: sortPilotsByCalcDamage(clonePilotList(payload.pilots_no_shinn_no_active_skills), mode),
      pilots_defender: sortPilotsByDefenderScore(clonePilotList(payload.pilots_defender)),
      pilots_defender_no_skills: sortPilotsByDefenderScore(clonePilotList(payload.pilots_defender_no_skills)),
      no_ur_partial: !!payload.no_ur_partial,
      ur_only_partial: !!payload.ur_only_partial,
      no_shinn_partial: !!payload.no_shinn_partial,
      same_role_partial: !!payload.same_role_partial,
      support_role_partial: !!payload.support_role_partial,
      support_role_ur_only_partial: !!payload.support_role_ur_only_partial,
      support_role_no_ur_partial: !!payload.support_role_no_ur_partial,
      no_active_skills_partial: !!payload.no_active_skills_partial,
      support_counter_partial: !!payload.support_counter_partial,
      support_counter_no_ur_partial: !!payload.support_counter_no_ur_partial,
      support_counter_ur_only_partial: !!payload.support_counter_ur_only_partial,
      support_counter_same_role_partial: !!payload.support_counter_same_role_partial,
      support_counter_no_ur_same_role_partial: !!payload.support_counter_no_ur_same_role_partial,
      support_counter_ur_only_same_role_partial: !!payload.support_counter_ur_only_same_role_partial,
      defender_partial: !!payload.defender_partial,
      defender_no_skills_partial: !!payload.defender_no_skills_partial,
      is_defense_unit: !!payload.is_defense_unit,
      source: payload.source || 'published_dc',
      rank_mode: mode,
      weapon_info: payload.weapon_info || null
    };
  }

  function entryFromPayload(payload) {
    var primary = boardFromPayload(payload, payload.rank_mode || 'super_crit');
    if (!primary) return null;
    var modes = {};
    if (payload.modes && typeof payload.modes === 'object') {
      RANK_MODES.forEach(function (mode) {
        var board = boardFromPayload(payload.modes[mode], mode);
        if (board) modes[mode] = board;
      });
    }
    var primaryMode = payload.rank_mode || 'super_crit';
    if (!modes[primaryMode]) modes[primaryMode] = primary;
    /* Never alias another metric board onto super_crit — that made Max/Super Crit show identical High-vigor numbers. */
    var wi = payload.weapon_info || primary.weapon_info || null;
    if (!wi && modes.super_crit) wi = modes.super_crit.weapon_info || null;
    var defenders = primary.pilots_defender || [];
    if (!defenders.length && payload.pilots_defender) {
      defenders = sortPilotsByDefenderScore(payload.pilots_defender);
    }
    var defendersOff = primary.pilots_defender_no_skills || [];
    if (!defendersOff.length && payload.pilots_defender_no_skills) {
      defendersOff = sortPilotsByDefenderScore(payload.pilots_defender_no_skills);
    }
    return {
      pilots: primary.pilots,
      pilots_no_ur: primary.pilots_no_ur,
      pilots_ur_only: primary.pilots_ur_only,
      pilots_no_shinn: primary.pilots_no_shinn,
      pilots_same_role: primary.pilots_same_role,
      pilots_support_role: primary.pilots_support_role,
      pilots_support_role_ur_only: primary.pilots_support_role_ur_only,
      pilots_support_role_no_ur: primary.pilots_support_role_no_ur,
      pilots_no_active_skills: primary.pilots_no_active_skills,
      pilots_support_counter: primary.pilots_support_counter,
      pilots_support_counter_no_ur: primary.pilots_support_counter_no_ur,
      pilots_support_counter_ur_only: primary.pilots_support_counter_ur_only,
      pilots_support_counter_same_role: primary.pilots_support_counter_same_role,
      pilots_support_counter_no_ur_same_role: primary.pilots_support_counter_no_ur_same_role,
      pilots_support_counter_ur_only_same_role: primary.pilots_support_counter_ur_only_same_role,
      pilots_support_role_no_active_skills: primary.pilots_support_role_no_active_skills,
      pilots_support_role_ur_only_no_active_skills: primary.pilots_support_role_ur_only_no_active_skills,
      pilots_support_role_no_ur_no_active_skills: primary.pilots_support_role_no_ur_no_active_skills,
      pilots_same_role_no_active_skills: primary.pilots_same_role_no_active_skills,
      pilots_no_ur_no_active_skills: primary.pilots_no_ur_no_active_skills,
      pilots_ur_only_no_active_skills: primary.pilots_ur_only_no_active_skills,
      pilots_no_shinn_no_active_skills: primary.pilots_no_shinn_no_active_skills,
      pilots_defender: defenders,
      pilots_defender_no_skills: defendersOff,
      no_ur_partial: primary.no_ur_partial,
      ur_only_partial: primary.ur_only_partial,
      no_shinn_partial: primary.no_shinn_partial,
      same_role_partial: primary.same_role_partial,
      support_role_partial: primary.support_role_partial,
      support_role_ur_only_partial: primary.support_role_ur_only_partial,
      support_role_no_ur_partial: primary.support_role_no_ur_partial,
      no_active_skills_partial: primary.no_active_skills_partial,
      support_counter_partial: primary.support_counter_partial,
      support_counter_no_ur_partial: primary.support_counter_no_ur_partial,
      support_counter_ur_only_partial: primary.support_counter_ur_only_partial,
      support_counter_same_role_partial: primary.support_counter_same_role_partial,
      support_counter_no_ur_same_role_partial: primary.support_counter_no_ur_same_role_partial,
      support_counter_ur_only_same_role_partial: primary.support_counter_ur_only_same_role_partial,
      defender_partial: primary.defender_partial,
      defender_no_skills_partial: primary.defender_no_skills_partial,
      is_defense_unit: !!(payload.is_defense_unit || primary.is_defense_unit),
      source: primary.source,
      weapon_info: wi,
      modes: modes
    };
  }

  function entryFromUnitDetail(d) {
    if (!d || !d.best_synergy_pilots) return null;
    return entryFromPayload(d.best_synergy_pilots);
  }

  async function fetchPublishedPilots(unitId, lang, opts) {
    opts = opts || {};
    var mode = opts.rankMode || state.rankMode || 'super_crit';
    var allModes = opts.allModes ? '1' : '0';
    var q = 'lang=' + encodeURIComponent(lang)
      + '&lb_tier=3&def_tier=3&rank_mode=' + encodeURIComponent(mode)
      + '&top_pilots=10&all_modes=' + allModes
      + '&_v=' + encodeURIComponent((appVersion() || '0') + '-sac6');
    var fetchOpts = { credentials: 'same-origin', cache: 'no-store' };
    if (opts.priority === 'high') fetchOpts.priority = 'high';
    else if (opts.priority === 'low') fetchOpts.priority = 'low';
    if (opts.signal) fetchOpts.signal = opts.signal;
    var res = await fetch('/api/unit/' + encodeURIComponent(unitId) + '/best_synergy_pilots?' + q, fetchOpts);
    if (!res.ok) throw new Error('HTTP ' + res.status);
    var payload = await res.json();
    if (payload.error) throw new Error(payload.detail || payload.error);
    return entryFromPayload(payload);
  }

  async function ensureModeBoard(unitId, lang, mode) {
    var entry = getCachedEntry(unitId);
    if (!entry) return null;
    if (entry.modes && entry.modes[mode]) return entry.modes[mode];
    var fetched = await fetchPublishedPilots(unitId, lang, { rankMode: mode, allModes: false });
    if (!fetched) return null;
    if (fetched.modes && fetched.modes[mode]) {
      if (!entry.modes) entry.modes = {};
      entry.modes[mode] = fetched.modes[mode];
      return entry.modes[mode];
    }
    var board = boardFromPayload({
      pilots: fetched.pilots,
      pilots_no_ur: fetched.pilots_no_ur,
      pilots_ur_only: fetched.pilots_ur_only,
      pilots_no_shinn: fetched.pilots_no_shinn,
      pilots_same_role: fetched.pilots_same_role,
      pilots_support_role: fetched.pilots_support_role,
      pilots_support_role_ur_only: fetched.pilots_support_role_ur_only,
      pilots_support_role_no_ur: fetched.pilots_support_role_no_ur,
      pilots_no_active_skills: fetched.pilots_no_active_skills,
      pilots_support_counter: fetched.pilots_support_counter,
      pilots_support_counter_no_ur: fetched.pilots_support_counter_no_ur,
      pilots_support_counter_ur_only: fetched.pilots_support_counter_ur_only,
      pilots_support_counter_same_role: fetched.pilots_support_counter_same_role,
      pilots_support_counter_no_ur_same_role: fetched.pilots_support_counter_no_ur_same_role,
      pilots_support_counter_ur_only_same_role: fetched.pilots_support_counter_ur_only_same_role,
      pilots_support_role_no_active_skills: fetched.pilots_support_role_no_active_skills,
      pilots_support_role_ur_only_no_active_skills: fetched.pilots_support_role_ur_only_no_active_skills,
      pilots_support_role_no_ur_no_active_skills: fetched.pilots_support_role_no_ur_no_active_skills,
      pilots_same_role_no_active_skills: fetched.pilots_same_role_no_active_skills,
      pilots_no_ur_no_active_skills: fetched.pilots_no_ur_no_active_skills,
      pilots_ur_only_no_active_skills: fetched.pilots_ur_only_no_active_skills,
      pilots_no_shinn_no_active_skills: fetched.pilots_no_shinn_no_active_skills,
      pilots_defender: fetched.pilots_defender,
      pilots_defender_no_skills: fetched.pilots_defender_no_skills,
      no_ur_partial: fetched.no_ur_partial,
      ur_only_partial: fetched.ur_only_partial,
      no_shinn_partial: fetched.no_shinn_partial,
      same_role_partial: fetched.same_role_partial,
      support_role_partial: fetched.support_role_partial,
      support_role_ur_only_partial: fetched.support_role_ur_only_partial,
      support_role_no_ur_partial: fetched.support_role_no_ur_partial,
      no_active_skills_partial: fetched.no_active_skills_partial,
      support_counter_partial: fetched.support_counter_partial,
      support_counter_no_ur_partial: fetched.support_counter_no_ur_partial,
      support_counter_ur_only_partial: fetched.support_counter_ur_only_partial,
      support_counter_same_role_partial: fetched.support_counter_same_role_partial,
      support_counter_no_ur_same_role_partial: fetched.support_counter_no_ur_same_role_partial,
      support_counter_ur_only_same_role_partial: fetched.support_counter_ur_only_same_role_partial,
      defender_partial: fetched.defender_partial,
      defender_no_skills_partial: fetched.defender_no_skills_partial,
      is_defense_unit: fetched.is_defense_unit,
      source: fetched.source,
      weapon_info: fetched.weapon_info,
      rank_mode: mode
    }, mode);
    if (board) {
      if (!entry.modes) entry.modes = {};
      entry.modes[mode] = board;
    }
    return board;
  }

  async function warmPublishedPilots(unitId, pilots, lang) {
    if (!pilots || !pilots.length) return;
    var q = 'lang=' + encodeURIComponent(lang)
      + '&lb_tier=3&def_tier=3&rank_mode=super_crit&top_pilots=10';
    try {
      await fetch('/api/unit/' + encodeURIComponent(unitId) + '/best_synergy_pilots/warm?' + q, {
        method: 'POST',
        credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ pilots: pilots })
      });
    } catch (_) {}
  }

  function slimDcByTier(byTier) {
    var out = {};
    var vigors = ['super', 'max', 'high'];
    Object.keys(byTier || {}).forEach(function (dt) {
      var rows = byTier[dt] || [];
      var slim = [];
      for (var i = 0; i < rows.length; i++) {
        var item = rows[i];
        var bv = item && item[1];
        if (!bv) continue;
        var next = {};
        for (var vi = 0; vi < vigors.length; vi++) {
          var v = vigors[vi];
          var d = bv[v];
          if (!d) continue;
          next[v] = {
            expected_dmg: d.expected_dmg | 0,
            peak_dmg: d.peak_dmg | 0,
            guaranteed_crit: !!d.guaranteed_crit,
            crit_rate: d.crit_rate | 0,
            pair_ok: !!d.pair_ok,
            normal_dmg: d.normal_dmg | 0,
            crit_dmg: d.crit_dmg | 0,
            super_crit_dmg: d.super_crit_dmg | 0,
            char_atk: d.char_atk | 0,
            formula_stat: d.formula_stat || '',
            dmg_dealt_pct: d.dmg_dealt_pct | 0,
            vigor_dmg_pct: d.vigor_dmg_pct | 0,
            active_skills_on: d.active_skills_on !== false
          };
        }
        if (Object.keys(next).length) slim.push([String(item[0]), next]);
      }
      out[dt] = slim;
    });
    return out;
  }

  async function loadRankingsViaDc(unitId, lang) {
    var engine = await ensureDcEngine();
    var bootstrap = await fetchDcJson('/api/meta_synergy_dc/bootstrap?' + apiQuery());
    if (bootstrap.error) throw new Error(bootstrap.detail || bootstrap.error);
    var defTiers = bootstrap.defender_tiers || {};
    var candData = await fetchDcJson(
      '/api/meta_synergy_dc/candidates?unit_id=' + encodeURIComponent(unitId) + '&' + apiQuery()
    );
    var pilotIds = candData.pilot_ids || [];
    if (!pilotIds.length) return [];
    if (bootstrap.cache_version && engine.ensureCacheVersion) {
      await engine.ensureCacheVersion(bootstrap.cache_version);
    }
    var raw = await engine.evalUnit(unitId, pilotIds, defTiers, {
      lang: lang,
      cpOn: true,
      pepOn: true,
      appJsVersion: bootstrap.cache_version || scriptVersion()
    });
    if (!raw || raw.error || !raw.byTier) throw new Error('eval failed');
    var asmCtrl = typeof AbortController === 'function' ? new AbortController() : null;
    var asmTimer = asmCtrl ? setTimeout(function () { asmCtrl.abort(); }, 20000) : null;
    var asmRes;
    try {
      asmRes = await fetch('/api/meta_synergy_dc/assemble?' + apiQuery(), {
        method: 'POST',
        credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          unit_id: unitId,
          pairs_by_tier: slimDcByTier(raw.byTier),
          lang: lang,
          top_pilots: 10,
          rank_mode: 'super_crit',
          def_tier: 3,
          cp_on: true,
          pep_on: true
        }),
        signal: asmCtrl ? asmCtrl.signal : undefined
      });
    } finally {
      if (asmTimer) clearTimeout(asmTimer);
    }
    if (!asmRes.ok) throw new Error('HTTP ' + asmRes.status);
    var payload = await asmRes.json();
    if (payload.error) throw new Error(payload.detail || payload.error);
    var group = payload.group || {};
    function boardFromMode(mode) {
      var block = ((group.rankings || {})[mode]) || {};
      var pilots = sortPilotsByCalcDamage(block.pilots || (mode === 'super_crit' ? (group.pilots || []) : []), mode);
      if (!pilots.length && mode === 'super_crit') {
        pilots = sortPilotsByCalcDamage(group.pilots || [], mode);
      }
      if (!pilots.length) return null;
      var noUrBlock = ((group.rankings_no_ur || {})[mode]) || {};
      var urOnlyBlock = ((group.rankings_ur_only || {})[mode]) || {};
      var noShinnBlock = ((group.rankings_no_shinn || {})[mode]) || {};
      var sameRoleBlock = ((group.rankings_same_role || {})[mode]) || {};
      var supportRoleBlock = ((group.rankings_support_role || {})[mode]) || {};
      var noSkillsBlock = ((group.rankings_no_active_skills || {})[mode]) || {};
      var defRoot = group.rankings_defender || {};
      var defBlock = defRoot.defender || {};
      var defOffBlock = defRoot.defender_no_skills || {};
      return {
        pilots: pilots,
        pilots_no_ur: sortPilotsByCalcDamage(noUrBlock.pilots || filterPilotsLocal(pilots, true, true), mode),
        pilots_ur_only: sortPilotsByCalcDamage(
          urOnlyBlock.pilots || filterPilotsLocal(pilots, false, false, false, false, true), mode
        ),
        pilots_no_shinn: sortPilotsByCalcDamage(noShinnBlock.pilots || filterPilotsLocal(pilots, false, true), mode),
        pilots_same_role: sortPilotsByCalcDamage(sameRoleBlock.pilots || filterPilotsLocal(pilots, false, false, true), mode),
        pilots_support_role: sortPilotsByCalcDamage(
          supportRoleBlock.pilots || filterPilotsLocal(pilots, false, false, false, true), mode
        ),
        pilots_no_active_skills: sortPilotsByCalcDamage(noSkillsBlock.pilots || [], mode),
        pilots_defender: sortPilotsByDefenderScore(defBlock.pilots || []),
        pilots_defender_no_skills: sortPilotsByDefenderScore(defOffBlock.pilots || []),
        no_ur_partial: !(noUrBlock.pilots && noUrBlock.pilots.length >= 10),
        ur_only_partial: !(urOnlyBlock.pilots && urOnlyBlock.pilots.length >= 10),
        no_shinn_partial: !(noShinnBlock.pilots && noShinnBlock.pilots.length >= 10),
        same_role_partial: !(sameRoleBlock.pilots && sameRoleBlock.pilots.length >= 10),
        support_role_partial: !(supportRoleBlock.pilots && supportRoleBlock.pilots.length >= 10),
        no_active_skills_partial: !(noSkillsBlock.pilots && noSkillsBlock.pilots.length >= 10),
        defender_partial: !(defBlock.pilots && defBlock.pilots.length >= 10),
        defender_no_skills_partial: !(defOffBlock.pilots && defOffBlock.pilots.length >= 10),
        is_defense_unit: unitRoleId() === DEFENSE_ROLE_ID,
        source: 'client_dc',
        rank_mode: mode
      };
    }
    var modes = {};
    RANK_MODES.forEach(function (mode) {
      var board = boardFromMode(mode);
      if (board) modes[mode] = board;
    });
    var primary = modes.super_crit || modes[state.rankMode] || null;
    if (!primary) return null;
    return {
      pilots: primary.pilots,
      pilots_no_ur: primary.pilots_no_ur,
      pilots_ur_only: primary.pilots_ur_only,
      pilots_no_shinn: primary.pilots_no_shinn,
      pilots_same_role: primary.pilots_same_role,
      pilots_support_role: primary.pilots_support_role,
      pilots_no_active_skills: primary.pilots_no_active_skills,
      pilots_support_role_no_active_skills: primary.pilots_support_role_no_active_skills,
      pilots_same_role_no_active_skills: primary.pilots_same_role_no_active_skills,
      pilots_no_ur_no_active_skills: primary.pilots_no_ur_no_active_skills,
      pilots_ur_only_no_active_skills: primary.pilots_ur_only_no_active_skills,
      pilots_no_shinn_no_active_skills: primary.pilots_no_shinn_no_active_skills,
      pilots_defender: primary.pilots_defender,
      pilots_defender_no_skills: primary.pilots_defender_no_skills,
      no_ur_partial: primary.no_ur_partial,
      ur_only_partial: primary.ur_only_partial,
      no_shinn_partial: primary.no_shinn_partial,
      same_role_partial: primary.same_role_partial,
      support_role_partial: primary.support_role_partial,
      no_active_skills_partial: primary.no_active_skills_partial,
      defender_partial: primary.defender_partial,
      defender_no_skills_partial: primary.defender_no_skills_partial,
      is_defense_unit: !!primary.is_defense_unit,
      source: 'client_dc',
      weapon_info: group.weapon_info || null,
      modes: modes
    };
  }

  function withTimeout(promise, ms, label) {
    return new Promise(function (resolve, reject) {
      var timer = setTimeout(function () {
        reject(new Error(label || 'timeout'));
      }, ms);
      promise.then(function (v) { clearTimeout(timer); resolve(v); }, function (e) {
        clearTimeout(timer);
        reject(e);
      });
    });
  }

  function commitEntry(unitId, entry, gen) {
    if (gen !== state.loadGen) return;
    if (!entry || !entry.pilots || !entry.pilots.length) {
      state.loaded = true;
      state.weaponInfo = null;
      syncPanelSubtitle();
      setPanelHtml('<div class="unit-best-pilot-empty">' + esc(t('unit_best_pilot_empty') || 'No eligible pilots found.') + '</div>');
      return;
    }
    setCachedEntry(unitId, entry);
    state.weaponInfo = entry.weapon_info || null;
    state.isDefenseUnit = !!entry.is_defense_unit || unitRoleId() === DEFENSE_ROLE_ID;
    state.loaded = true;
    state.loading = false;
    syncFilterButtons();
    syncPanelSubtitle();
    renderActivePanel();
    if (state.open) scheduleScrollToPanel();
    // Affinity details are secondary — never block the top-10 paint.
    var lang = (global.S && global.S.lang) || 'EN';
    void enrichAffinityMatches(entry, unitId, lang).then(function () {
      if (gen !== state.loadGen) return;
      if (state.open && String(state.unitId) === String(unitId)) renderActivePanel();
    });
  }

  async function loadRankings(unitId) {
    var gen = ++state.loadGen;
    state.loading = true;
    var uid = String(unitId);
    var ck = cacheKey(uid);
    var cached = getCachedEntry(uid);
    var cachedModes = cached && cached.modes ? cached.modes : null;
    var cachedHasAllModes = !!(
      cachedModes && cachedModes.super_crit && cachedModes.crit && cachedModes.normal
    );
    if (cached && cached.pilots && cached.pilots.length && cachedHasAllModes) {
      commitEntry(unitId, cached, gen);
      return;
    }
    showLoading();
    try {
      var lang = currentLang();
      var entry = null;
      // Reuse background prefetch if already in flight for this locale.
      if (state.inflight[ck]) {
        entry = await state.inflight[ck];
      } else {
        abortActiveFetch();
        var ctrl = typeof AbortController === 'function' ? new AbortController() : null;
        if (ctrl) state.fetchAbort = ctrl;
        var p = fetchPublishedPilots(unitId, lang, {
          allModes: true,
          priority: state.open ? 'high' : 'low',
          signal: ctrl ? ctrl.signal : undefined
        }).then(function (e) {
          delete state.inflight[ck];
          if (state.fetchAbort === ctrl) state.fetchAbort = null;
          return e;
        }).catch(function (err) {
          delete state.inflight[ck];
          if (state.fetchAbort === ctrl) state.fetchAbort = null;
          if (err && err.name === 'AbortError') return null;
          throw err;
        });
        state.inflight[ck] = p;
        entry = await p;
      }
      if (gen !== state.loadGen) return;
      if (!entry) {
        // Only fall back to live /cal when published cache truly has no row.
        entry = await withTimeout(
          loadRankingsViaDc(unitId, lang),
          120000,
          'dc_timeout'
        );
        if (gen !== state.loadGen) return;
        if (entry && entry.pilots && entry.pilots.length) {
          warmPublishedPilots(unitId, entry.pilots, lang);
        }
      }
      commitEntry(unitId, entry, gen);
    } catch (err) {
      if (gen !== state.loadGen) return;
      var msg = (err && err.message === 'dc_timeout')
        ? (t('unit_best_pilot_pending') || 'Rankings not cached yet — try again shortly.')
        : (t('unit_best_pilot_error') || 'Could not load rankings.');
      setPanelHtml('<div class="unit-best-pilot-empty">' + esc(msg) + '</div>');
      console.error('GgenUnitBestPilots', err);
    } finally {
      if (gen === state.loadGen) state.loading = false;
    }
  }

  function syncUi(d) {
    if (!isEligible(d)) {
      hideTriggers();
      return;
    }
    if (String(d.id) !== state.unitId) onDetailOpen(d);
    syncPanelSubtitle();
    void ensureDefenderTiers();
    var onRec = hasRecPilot(d);
    global.document.querySelectorAll('#unitBestPilotBtnSlotPortrait').forEach(function (slot) {
      slot.innerHTML = onRec ? '' : renderTriggerBtn();
      slot.querySelectorAll('.unit-best-pilot-btn').forEach(function (btn) {
        btn.addEventListener('pointerdown', function (ev) { ev.stopPropagation(); });
        btn.addEventListener('touchstart', function (ev) { ev.stopPropagation(); }, { passive: true });
      });
    });
    global.document.querySelectorAll('[data-unit-best-pilot-rec]').forEach(function (slot) {
      slot.innerHTML = onRec ? renderTriggerBtn() : '';
    });
  }

  function canScrollY(node) {
    if (!node || typeof node.scrollTop !== 'number') return false;
    try {
      var style = global.getComputedStyle(node);
      var oy = style && style.overflowY;
      if (!(oy === 'auto' || oy === 'scroll' || oy === 'overlay')) return false;
      return node.scrollHeight > node.clientHeight + 1;
    } catch (_) {
      return false;
    }
  }

  function findScrollParent(el) {
    var node = el && el.parentElement;
    while (node && node !== global.document.body && node !== global.document.documentElement) {
      if (canScrollY(node)) return node;
      node = node.parentElement;
    }
    // Unit detail: #modalContent and/or #detailModal may be the scroller.
    var mc = global.document.getElementById('modalContent');
    if (canScrollY(mc)) return mc;
    var m = global.document.getElementById('detailModal');
    if (canScrollY(m)) return m;
    return mc || m || global.document.scrollingElement || global.document.documentElement;
  }

  function collectScrollTargets(wrap) {
    var seen = [];
    function add(node) {
      if (!node || seen.indexOf(node) >= 0) return;
      if (canScrollY(node) || node === global.document.getElementById('modalContent')
        || node === global.document.getElementById('detailModal')) {
        seen.push(node);
      }
    }
    add(findScrollParent(wrap));
    add(global.document.getElementById('modalContent'));
    add(global.document.getElementById('detailModal'));
    return seen;
  }

  function chromeOffsetPx(scroller) {
    var chrome = global.document.getElementById('modalDetailChrome');
    if (!chrome || !scroller || !scroller.contains(chrome)) return 12;
    try {
      return Math.max(12, Math.ceil(chrome.getBoundingClientRect().height) + 8);
    } catch (_) {
      return 56;
    }
  }

  function scrollNodeToWrap(scroller, wrap) {
    if (!scroller || !wrap) return false;
    try {
      var wrapRect = wrap.getBoundingClientRect();
      var scrollerRect = scroller.getBoundingClientRect
        ? scroller.getBoundingClientRect()
        : { top: 0 };
      var pad = chromeOffsetPx(scroller);
      var nextTop = scroller.scrollTop + (wrapRect.top - scrollerRect.top) - pad;
      nextTop = Math.max(0, nextTop);
      // Instant only — smooth + instant fights on Safari/Firefox and can no-op.
      scroller.scrollTop = nextTop;
      if (typeof scroller.scrollTo === 'function') {
        try { scroller.scrollTo(0, nextTop); } catch (_) {}
      }
      return true;
    } catch (_) {
      return false;
    }
  }

  function scrollPanelIntoView() {
    var wrap = global.document.getElementById('unitBestPilotPanelWrap');
    if (!wrap || !wrap.classList.contains('is-open')) return;
    // Force layout so max-height:none expansion is measurable before scroll.
    try { void wrap.offsetHeight; } catch (_) {}
    var targets = collectScrollTargets(wrap);
    var ok = false;
    for (var i = 0; i < targets.length; i++) {
      if (scrollNodeToWrap(targets[i], wrap)) ok = true;
    }
    if (ok) return;
    try {
      wrap.scrollIntoView(true);
    } catch (_) {
      try { wrap.scrollIntoView({ block: 'start', inline: 'nearest' }); } catch (__) {}
    }
  }

  function scheduleScrollToPanel() {
    // Multiple passes: open class, layout expand, font/image paint, slow browsers.
    var run = function () {
      if (typeof global.requestAnimationFrame === 'function') {
        global.requestAnimationFrame(function () {
          scrollPanelIntoView();
        });
      } else {
        scrollPanelIntoView();
      }
    };
    var delays = [0, 40, 120, 280, 480, 800];
    delays.forEach(function (ms) {
      global.setTimeout(run, ms);
    });
  }

  function openPanel() {
    state.open = true;
    var wrap = global.document.getElementById('unitBestPilotPanelWrap');
    if (wrap) {
      wrap.classList.add('is-open');
      wrap.setAttribute('aria-hidden', 'false');
    }
    syncTriggerActive();
    syncFilterButtons();
    syncPanelSubtitle();
    void ensureDefenderTiers();
    scheduleScrollToPanel();
    var d = global.S && global.S.currentDetailData;
    if (!d) return;
    if (state.unitId !== String(d.id)) {
      state.unitId = String(d.id);
      state.loaded = false;
      state.supportCounterOn = false;
      state.skillsOn = true;
    }
    var cachedOpen = getCachedEntry(state.unitId);
    if (cachedOpen) {
      state.loaded = true;
      state.weaponInfo = cachedOpen.weapon_info || null;
      state.isDefenseUnit = !!cachedOpen.is_defense_unit || unitRoleId() === DEFENSE_ROLE_ID;
      syncFilterButtons();
      syncPanelSubtitle();
      renderActivePanel();
      scheduleScrollToPanel();
      // Always refresh affinities — empty/stale rows must not stick after SP/series fixes.
      var lang = currentLang();
      void enrichAffinityMatches(cachedOpen, state.unitId, lang).then(function () {
        if (state.open && String(state.unitId) === String(d.id)) renderActivePanel();
      });
      return;
    }
    if (!state.loading) void loadRankings(d.id);
  }

  function closePanel() {
    state.open = false;
    closeMetricDropdown();
    closeRoleDropdown();
    var wrap = global.document.getElementById('unitBestPilotPanelWrap');
    if (wrap) {
      wrap.classList.remove('is-open');
      wrap.setAttribute('aria-hidden', 'true');
    }
    syncTriggerActive();
  }

  function toggle() {
    if (state.open) closePanel();
    else openPanel();
  }

  function scheduleIdle(fn) {
    // Prefer next frame so detail paint wins, then light follow-up work.
    if (typeof global.requestAnimationFrame === 'function') {
      global.requestAnimationFrame(function () {
        global.setTimeout(fn, 0);
      });
    } else {
      global.setTimeout(fn, 0);
    }
  }

  /** Top-10 JSON — wait ~1.6s so detail JSON + portraits win bandwidth/GIL (snappy bar). */
  function scheduleDetailPrefetch(fn) {
    global.setTimeout(function () {
      if (typeof global.requestIdleCallback === 'function') {
        global.requestIdleCallback(fn, { timeout: 2000 });
      } else {
        fn();
      }
    }, 1600);
  }

  function prefetchRankings(unitId) {
    var uid = String(unitId);
    var ck = cacheKey(uid);
    if (getCachedEntry(uid) && getCachedEntry(uid).pilots && getCachedEntry(uid).pilots.length) return;
    if (state.inflight[ck]) return;
    abortActiveFetch();
    var ctrl = typeof AbortController === 'function' ? new AbortController() : null;
    if (ctrl) state.fetchAbort = ctrl;
    var lang = currentLang();
    var promise = fetchPublishedPilots(unitId, lang, {
      allModes: true,
      priority: 'low',
      signal: ctrl ? ctrl.signal : undefined
    }).then(function (entry) {
      delete state.inflight[ck];
      if (state.fetchAbort === ctrl) state.fetchAbort = null;
      if (!entry || !entry.pilots || !entry.pilots.length) return null;
      // Keep result even if user navigated away — next open of same unit is instant.
      setCachedEntry(uid, entry);
      // Affinity is secondary; warm it in idle time without blocking panel paint.
      scheduleIdle(function () {
        void enrichAffinityMatches(entry, unitId, lang);
      });
      return entry;
    }).catch(function (err) {
      delete state.inflight[ck];
      if (state.fetchAbort === ctrl) state.fetchAbort = null;
      if (err && (err.name === 'AbortError' || err.name === 'TimeoutError')) return null;
      return null;
    });
    state.inflight[ck] = promise;
  }

  function onLangChange() {
    clearLocaleCaches();
    if (!state.unitId) return;
    if (state.open) {
      void loadRankings(state.unitId);
    } else {
      scheduleIdle(function () {
        if (state.unitId) prefetchRankings(state.unitId);
      });
    }
  }

  function onDetailOpen(d) {
    state.open = false;
    closeMetricDropdown();
    closeRoleDropdown();
    abortActiveFetch();
    state.unitId = d ? String(d.id) : null;
    state.loaded = false;
    state.loading = false;
    state.roleMode = 'all';
    state.skillsOn = true;
    state.supportCounterOn = false;
    state.boardKind = 'damage';
    state.isDefenseUnit = !!(d && String(d.role_id || '') === DEFENSE_ROLE_ID);
    state.loadGen++;
    var wrap = global.document.getElementById('unitBestPilotPanelWrap');
    if (wrap) {
      wrap.classList.remove('is-open');
      wrap.setAttribute('aria-hidden', 'true');
    }
    setPanelHtml('');
    syncPanelSubtitle();
    void ensureDefenderTiers();
    if (d && isEligible(d)) {
      // After portraits get a head start: prefetch Top 10 (does not block /api/unit).
      scheduleDetailPrefetch(function () {
        if (String(state.unitId) !== String(d.id)) return;
        prefetchRankings(d.id);
      });
    }
  }

  function onDetailClose() {
    state.open = false;
    state.unitId = null;
    state.loaded = false;
    state.loading = false;
    state.loadGen++;
    abortActiveFetch();
  }

  bindClickDelegation();

  global.GgenUnitBestPilots = {
    syncUi: syncUi,
    toggle: toggle,
    openPanel: openPanel,
    closePanel: closePanel,
    onDetailOpen: onDetailOpen,
    onDetailClose: onDetailClose,
    onLangChange: onLangChange,
    clearLocaleCaches: clearLocaleCaches
  };
})(window);
