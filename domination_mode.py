# -*- coding: utf-8 -*-
"""Domination catalog + named community teams.

Catalog comes from MasterData / LANG. Base Domination posts store one cropped
Used Formation panel plus a credit name. HQ Battle posts store four cropped
pages: Squad 1, Squad 2, Supporters, and one Reserve page. EXPERT HQ Battle
also accepts one uncropped pre-sortie confirm screenshot. Durable store is GitHub branch ``banner-votes-data`` via
``GGEN_BANNER_VOTES_GITHUB_TOKEN``. Local ``data/persistent`` is an ephemeral cache.
Never probe a bare Railway ``/data`` volume path. Production panel bytes are served
from jsDelivr, not Railway.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

_APP_DIR = os.path.dirname(os.path.abspath(__file__))
_CATALOG_LOCK = threading.Lock()
_CATALOG_CACHE: Dict[str, Dict[str, Any]] = {}
_REWARDS_LOCK = threading.Lock()
_REWARDS_CACHE: Dict[str, Dict[str, Any]] = {}
_TEAMS_LOCK = threading.Lock()
_TEAMS_CACHE = {'data': None, 'mtime': None}
_GITHUB_SHA = None
_GITHUB_PUSH_LOCK = threading.Lock()
_DEBOUNCE_LOCK = threading.Lock()
_DEBOUNCE_TIMER = None
_HYDRATED = False
_HYDRATE_LOCK = threading.Lock()
_PANEL_ACCEPT_CACHE: Dict[str, bool] = {}
_PANEL_ACCEPT_LOCK = threading.Lock()

_MAX_TEAMS_PER_STAGE = 40
_MAX_POSTS_PER_IP_DAY = 24
# Off until name impersonation needs the lock. Claims and owner tokens are still recorded.
_NAME_LOCK_DEFAULT = False
_MAX_PANEL_BYTES = 280_000
# Browser crops are ~30–90KB. 1MB still accepts a large PNG crop or one EXPERT HQ confirm screenshot.
_MAX_PANEL_UPLOAD_BYTES = 1_000_000
_BOSS_PANEL_COUNT = 4
_MAX_BOSS_UPLOAD_BYTES = (_MAX_PANEL_UPLOAD_BYTES * _BOSS_PANEL_COUNT) + 128_000
_MAX_PANEL_PIXELS = 2_400_000
_PANEL_DIR_NAME = 'domination_panels'
_PANEL_WORK_LOCK = threading.Lock()
_AUTHOR_RE = re.compile(r"^[\w .'\-\u00C0-\u024F\u3040-\u30FF\u3400-\u9FFF\uAC00-\uD7AF]{2,24}$", re.UNICODE)
_NOTE_MAX = 240
_ID_RE = re.compile(r'^\d{6,20}$')

_HELP_MODE = 170200000001113011
_HELP_DIFF = 170300000001113011
_HELP_RULES = 170300000001113021
_HELP_REC_CP = 170200000001071051
_TIP_BASE = 170700000000600201
_TIP_HQ = 170700000000600301

_LOCALE_ASSET = {
    'EN': 'en', 'JA': 'ja', 'JP': 'ja', 'TW': 'tw', 'HK': 'hk', 'HR': 'hr', 'KR': 'hr', 'SC': 'sc',
}

# HQ help wording (m_help 170300000001113021). Not site free-translation.
_FORM_LABELS = {
    'EN': {
        'squad1': 'Squad 1', 'squad2': 'Squad 2',
        'main_supporters': 'Main Supporters', 'sub_supporters': 'Sub Supporters',
        'reserves': 'Reserves', 'wave': 'Wave',
    },
    'JA': {
        'squad1': '部隊1', 'squad2': '部隊2',
        'main_supporters': 'メインサポーター', 'sub_supporters': 'サブサポーター',
        'reserves': '控え', 'wave': 'WAVE',
    },
    'TW': {
        'squad1': '部隊1', 'squad2': '部隊2',
        'main_supporters': '主要支援人員', 'sub_supporters': '次要支援人員',
        'reserves': '替補陣容', 'wave': 'WAVE',
    },
    'HK': {
        'squad1': '部隊1', 'squad2': '部隊2',
        'main_supporters': '主要支援人員', 'sub_supporters': '次要支援人員',
        'reserves': '替補陣容', 'wave': 'WAVE',
    },
    'HR': {
        'squad1': '부대 1', 'squad2': '부대 2',
        'main_supporters': '메인 서포터', 'sub_supporters': '서브 서포터',
        'reserves': '대기', 'wave': 'WAVE',
    },
}


def _app():
    import sys
    mod = sys.modules.get('app')
    if mod is not None and hasattr(mod, 'normalize_id'):
        return mod
    main = sys.modules.get('__main__')
    if main is not None and hasattr(main, 'normalize_id'):
        return main
    import app as ggen
    return ggen


def _extract_list(data):
    ggen = _app()
    if data is None:
        return []
    return ggen.extract_data_list(data) or []


def _nid(val) -> str:
    return _app().normalize_id(val)


def _lang_dirs(lc: str) -> Tuple[Optional[str], Optional[str]]:
    ggen = _app()
    lc_norm = ggen.validate_lang_code(lc)
    base, lang = ggen.get_lang_paths(lc_norm)
    if (not base or not lang) and lc_norm != 'EN':
        return ggen.get_lang_paths('EN')
    return base, lang


def _load_json(path):
    if not path or not os.path.isfile(path):
        return None
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return None


def _lang_map(lang_dir, filename) -> Dict[str, str]:
    rows = _extract_list(_load_json(os.path.join(lang_dir or '', filename)))
    out = {}
    for row in rows:
        if not isinstance(row, dict):
            continue
        lid = str(row.get('id') or row.get('Id') or '').strip()
        val = row.get('value') if 'value' in row else row.get('Value')
        if lid and val is not None:
            out[lid] = str(val)
    return out


def _lang_get(mp: Dict[str, str], lid) -> str:
    key = str(lid or '').strip()
    if not key or key == '0':
        return ''
    if key in mp:
        return mp[key]
    for k, v in mp.items():
        if k.endswith(key):
            return v
    return ''


def _img(filename: str) -> str:
    rel = '/static/images/Stages/Domination/' + filename
    ggen = _app()
    return ggen.game_image_public_url(rel) or rel


def _panel_reference_url() -> str:
    return _public_img('/static/images/Stages/Domination/domination_used_formation_ref_full.webp')


def _sortie_reference_url() -> str:
    return _public_img('/static/images/Stages/Domination/domination_sortie_ref_full.webp')


def _boss_reference_urls() -> List[str]:
    names = (
        'domination_boss_squad1_ref.webp',
        'domination_boss_squad2_ref.webp',
        'domination_boss_supporters_ref.webp',
        'domination_boss_reserve1_ref.webp',
    )
    return [_public_img('/static/images/Stages/Domination/' + name) for name in names]


def _boss_confirm_reference_url() -> str:
    return _public_img('/static/images/Stages/Domination/domination_boss_confirm_ref.webp')


def _boss_reserve_label(lc: str) -> str:
    # TextAsset domination.common.reserve. JA/HK/HR page titles were not in the extract.
    key = str(lc or 'EN').strip().upper()
    if key == 'TW':
        return '替補'
    return 'Reserve'


def _domination_map_view(stage_id: str) -> Dict[str, Any]:
    """Compact stage map for the domination stage card: background + starting units."""
    ggen = _app()
    sid = _nid(stage_id)
    mse = (getattr(ggen, 'map_stage_lookup', None) or {}).get(sid) or {}
    mid = _nid(mse.get('map_id'))
    msid = _nid(mse.get('map_stage_id'))
    if mid == '0' or msid == '0':
        return {}
    mi = (getattr(ggen, 'map_master_lookup', None) or {}).get(mid) or {}
    width = ggen_safe_int(mi.get('width'), 0)
    height = ggen_safe_int(mi.get('height'), 0)
    bg_asset = str(mi.get('background_asset') or '').strip()
    background = ''
    if bg_asset and hasattr(ggen, 'stage_map_background_url'):
        background = ggen.stage_map_background_url(bg_asset) or ''
    if width <= 0 or height <= 0 or not background:
        return {}
    units = []
    for npc in (getattr(ggen, 'map_npc_by_map_stage', None) or {}).get(msid, []) or []:
        if not isinstance(npc, dict) or not npc.get('is_initially_placed', True):
            continue
        side_ty = _nid(npc.get('battle_side_type') or '2')
        if side_ty == '1':
            side = 'guest'
        elif side_ty == '4':
            side = 'friendly'
        else:
            side = 'enemy'
        thumb = ''
        try:
            rows = ggen._resolve_map_npc_unit_rows(npc.get('id')) or []
        except Exception:
            rows = []
        if rows:
            uid = _nid(rows[0].get('unit_id'))
            info = (getattr(ggen, 'unit_info_map', None) or {}).get(uid) or {}
            thumb = ggen.find_list_thumb(info.get('resource_ids') or [], uid, 'images/unit_portraits') or ''
            if thumb:
                thumb = _public_img(thumb) or thumb
        units.append({
            'x': ggen_safe_int(npc.get('x'), 0),
            'y': ggen_safe_int(npc.get('y'), 0),
            'side': side,
            'thumb': thumb,
        })
    return {
        'width': width,
        'height': height,
        'background': background,
        'units': units,
    }


# Force names from m_help 170300000001061021.
_FORCE_LABELS = {
    'EN': {'enemy_forces': 'Enemy Forces', 'guest_forces': 'Guest Forces', 'friendly_forces': 'Friendly Forces'},
    'JA': {'enemy_forces': '敵軍', 'guest_forces': 'ゲスト軍', 'friendly_forces': '友軍'},
    'TW': {'enemy_forces': '敵軍', 'guest_forces': '客座軍', 'friendly_forces': '友軍'},
    'HK': {'enemy_forces': '敵軍', 'guest_forces': '客座軍', 'friendly_forces': '友軍'},
    'HR': {'enemy_forces': '적군', 'guest_forces': '게스트군', 'friendly_forces': '우군'},
}


def _force_labels(lc: str) -> Dict[str, str]:
    key = str(lc or 'EN').strip().upper()
    if key == 'JP':
        key = 'JA'
    if key == 'KR':
        key = 'HR'
    return dict(_FORCE_LABELS.get(key) or _FORCE_LABELS['EN'])


def _stage_force_groups(stage_id: str, lc: str) -> List[Dict[str, Any]]:
    """Unique initially placed enemy / guest / friendly units on one battle map."""
    ggen = _app()
    sid = _nid(stage_id)
    mse = (getattr(ggen, 'map_stage_lookup', None) or {}).get(sid) or {}
    msid = _nid(mse.get('map_stage_id'))
    if msid == '0':
        return []
    ld = {}
    try:
        ld = ggen.get_lang_data(lc) or {}
    except Exception:
        ld = {}
    order = ('enemy', 'guest', 'friendly')
    grouped: Dict[str, Dict[str, Dict[str, Any]]] = {side: {} for side in order}
    seen: Dict[str, List[str]] = {side: [] for side in order}
    for npc in (getattr(ggen, 'map_npc_by_map_stage', None) or {}).get(msid, []) or []:
        if not isinstance(npc, dict) or not npc.get('is_initially_placed', True):
            continue
        side_ty = _nid(npc.get('battle_side_type') or '2')
        if side_ty == '1':
            side = 'guest'
        elif side_ty == '4':
            side = 'friendly'
        else:
            side = 'enemy'
        try:
            rows = ggen._resolve_map_npc_unit_rows(npc.get('id')) or []
        except Exception:
            rows = []
        if not rows:
            continue
        uid = _nid(rows[0].get('unit_id'))
        if not uid or uid == '0':
            continue
        bucket = grouped[side]
        if uid not in bucket:
            info = (getattr(ggen, 'unit_info_map', None) or {}).get(uid) or {}
            thumb = ''
            try:
                thumb = ggen.find_list_thumb(info.get('resource_ids') or [], uid, 'images/unit_portraits') or ''
            except Exception:
                thumb = ''
            bucket[uid] = {
                'id': uid,
                'name': ggen._wn_unit_name(uid, ld),
                'thumb': _public_img(thumb) if thumb else '',
                'count': 0,
            }
            seen[side].append(uid)
        bucket[uid]['count'] += 1
    out = []
    for side in order:
        units = [grouped[side][uid] for uid in seen[side]]
        if units:
            out.append({'side': side, 'units': units})
    return out


def _attach_stage_forces(stage: Dict[str, Any], lc: str) -> Dict[str, Any]:
    out = dict(stage or {})
    rows = []
    if out.get('kind') == 'hq':
        for wave in out.get('waves') or []:
            wid = _nid(wave.get('stage_id'))
            groups = _stage_force_groups(wid, lc)
            if groups:
                rows.append({
                    'stage_id': wid,
                    'wave': ggen_safe_int(wave.get('wave'), 0),
                    'groups': groups,
                })
    else:
        groups = _stage_force_groups(out.get('id'), lc)
        if groups:
            rows.append({'stage_id': _nid(out.get('id')), 'wave': 0, 'groups': groups})
    out['forces'] = rows
    return out


def _attach_stage_maps(stage: Dict[str, Any]) -> Dict[str, Any]:
    out = dict(stage or {})
    maps = []
    if out.get('kind') == 'hq':
        for wave in out.get('waves') or []:
            view = _domination_map_view(wave.get('stage_id'))
            if view:
                maps.append({'wave': ggen_safe_int(wave.get('wave'), 0), 'map': view})
    else:
        view = _domination_map_view(out.get('id'))
        if view:
            maps.append({'wave': 0, 'map': view})
    out['maps'] = maps
    return out


def _public_img(path: str) -> str:
    rel = str(path or '').strip()
    if not rel:
        return ''
    if rel.startswith('/static/'):
        ggen = _app()
        return ggen.game_image_public_url(rel) or rel
    return rel


def _unit_portrait(unit_id) -> str:
    uid = _nid(unit_id)
    if not uid or uid == '0':
        return ''
    ggen = _app()
    info = {}
    try:
        info = (getattr(ggen, 'unit_info_map', None) or {}).get(uid) or {}
    except Exception:
        info = {}
    portrait = ''
    try:
        portrait = ggen.find_portrait(info.get('resource_ids') or [], uid, 'images/unit_portraits') or ''
    except Exception:
        portrait = ''
    return _public_img(portrait)


_DIFF_BG = {
    'normal': 'UI_Domination_Bg_Normal.webp',
    'hard': 'UI_Domination_Bg_Hard.webp',
    'expert': 'UI_Domination_Bg_Expert.webp',
    'hell': 'UI_Domination_Bg_Hell.webp',
}


def _locale_asset(lc: str) -> str:
    return _LOCALE_ASSET.get(str(lc or 'EN').strip().upper(), 'en')


def _difficulty_names(help_text: str, lc: str) -> List[str]:
    text = str(help_text or '')
    quoted = re.findall(r'[「『\'"]([A-Za-z]+)[」』\'"]', text)
    latin = [q for q in quoted if q.upper() in ('NORMAL', 'HARD', 'EXPERT', 'HELL')]
    if len(latin) >= 4:
        return latin[:4]
    m = re.search(
        r'Normal,\s*Hard,\s*Expert,\s*and\s*Hell',
        text,
        flags=re.I,
    )
    if m:
        return ['Normal', 'Hard', 'Expert', 'Hell']
    # Last resort: official EN help wording.
    if str(lc or '').upper() == 'EN':
        return ['Normal', 'Hard', 'Expert', 'Hell']
    return ['NORMAL', 'HARD', 'EXPERT', 'HELL']


def _form_labels(lc: str) -> Dict[str, str]:
    key = str(lc or 'EN').strip().upper()
    if key == 'JP':
        key = 'JA'
    if key == 'KR':
        key = 'HR'
    return dict(_FORM_LABELS.get(key) or _FORM_LABELS['EN'])


# TextAsset dialog.domination_all_group_formation_status. JA/HK/HR strings were not in the extract — keep EN.
_FORMATION_LIST_LABELS = {
    'EN': {'formation_list': 'Formation List', 'formation_list_by_stage': 'Per Stage'},
    'TW': {'formation_list': '編制一覽', 'formation_list_by_stage': '依關卡'},
}

def _panel_labels(lc: str) -> Dict[str, str]:
    key = str(lc or 'EN').strip().upper()
    out = dict(_PANEL_LABELS['EN'])
    out.update(_PANEL_LABELS.get(key) or {})
    return out


# TextAsset domination.stage_select.title_used_group_formation. JA/HK/HR were not in the extract.
# Name: TextAsset common.filter_name (EN/TW). JA help uses 名前.
_PANEL_LABELS = {
    'EN': {
        'used_formation': 'Used Formation',
        'credit_name': 'Name',
        'panel_pick': 'Choose a Sortie screen or paste a copied image',
        'panel_missing': 'Could not find the Sortie screen or the Used Formation panel in that image',
        'sortie_screen': 'Sortie screen',
        'panel_invalid': 'That image could not be used',
        'panel_too_large': 'That image is too large',
        'boss_panels_required': 'Upload Squad 1, Squad 2, Supporters, and a Reserve screenshot',
        'author_required': 'Name is required',
        'note': 'Notes',
        'reference_screenshots': 'Reference Screenshot',
        'author_diff_uploads': 'Uploads at this difficulty',
        'delete_post': 'Delete',
        'delete_confirm': 'Delete this screenshot?',
        'delete_busy': 'Deleting…',
        'name_taken': 'That name is already used',
        'note_save': 'Save',
        'note_cancel': 'Cancel',
        'like_post': 'Like',
    },
    'TW': {'used_formation': '使用的編制', 'credit_name': '玩家名稱', 'sortie_screen': '出擊畫面', 'reference_screenshots': 'Reference Screenshot'},
    'HK': {'used_formation': '使用的編制', 'credit_name': '玩家名稱', 'sortie_screen': '出擊畫面', 'reference_screenshots': 'Reference Screenshot'},
    'JA': {'used_formation': 'Used Formation', 'credit_name': '名前', 'sortie_screen': '出撃画面', 'reference_screenshots': 'Reference Screenshot'},
    'JP': {'used_formation': 'Used Formation', 'credit_name': '名前', 'sortie_screen': '出撃画面', 'reference_screenshots': 'Reference Screenshot'},
}

# TextAsset dialog.domination_area_evaluation_reward + stage.reward.label.area_evaluation.
# JA/HK/HR dialog lines were not in the extract. Tip id 170700000000600303 is the official
# Area-Score Reward label in those LANG packs; other keys stay EN.
_REWARD_LABELS = {
    'EN': {
        'reward_title': 'Domination Reward Details',
        'reward_tab_area': 'Area-Score Reward',
        'reward_tab_season': 'Season Rewards',
        'reward_area_label': 'Area Score at This Difficulty',
        'reward_area_message': 'You can earn rewards based on your Area Score at the time of clearing an HQ Battle.',
        'reward_area_desc': 'Area Score is the total battle score within an area.',
        'reward_season_message': 'Can be obtained based on your cleared difficulty level at the end of the season.',
        'reward_season_clear': '{0} Clear',
        'reward_score': 'Area Score',
        'reward_hq_clear': 'Obtainable when clearing HQ Battle',
    },
    'TW': {
        'reward_title': '壓制戰報酬詳情',
        'reward_tab_area': '區域評價報酬',
        'reward_tab_season': '賽季報酬',
        'reward_area_label': '此難度的區域評價',
        'reward_area_message': '可根據完成總部戰時的區域評價獲得報酬。',
        'reward_area_desc': '區域內的戰鬥評價總計值即為「區域評價」。',
        'reward_season_message': '於賽季結束時，可根據已完成的難度獲得報酬。',
        'reward_season_clear': '完成{0}',
        'reward_score': '區域評價',
        'reward_hq_clear': '完成總部戰時即可獲得',
    },
    'JA': {'reward_tab_area': 'エリア評価報酬'},
    'HK': {'reward_tab_area': '區域評價報酬'},
    'HR': {'reward_tab_area': '지역 평가 보상'},
}


def _reward_labels(lc: str) -> Dict[str, str]:
    key = str(lc or 'EN').strip().upper()
    if key == 'JP':
        key = 'JA'
    if key == 'KR':
        key = 'HR'
    out = dict(_REWARD_LABELS['EN'])
    extra = _REWARD_LABELS.get(key) or {}
    out.update(extra)
    return out


def _stage_row(stage_map, stage_id: str) -> Dict[str, Any]:
    row = (stage_map or {}).get(stage_id) or {}
    return row if isinstance(row, dict) else {}


def build_catalog(lc: str) -> Dict[str, Any]:
    ggen = _app()
    lc = ggen.validate_lang_code(lc)
    with _CATALOG_LOCK:
        cached = _CATALOG_CACHE.get(lc)
        if cached:
            return cached

    master_dir, lang_dir = _lang_dirs(lc)
    en_master, en_lang = ggen_paths_en()
    master_dir = master_dir or en_master
    lang_dir = lang_dir or en_lang

    def master(name):
        data = _load_json(os.path.join(master_dir or '', name))
        if data is None and master_dir != en_master:
            data = _load_json(os.path.join(en_master or '', name))
        return data

    seasons = _extract_list(master('m_domination_season.json'))
    difficulties = _extract_list(master('m_domination_difficulty.json'))
    outposts = _extract_list(master('m_domination_outpost_battle_stage.json'))
    citadels = _extract_list(master('m_domination_citadel_battle.json'))
    waves = _extract_list(master('m_domination_citadel_battle_wave.json'))
    evals = _extract_list(master('m_domination_outpost_battle_evaluation_condition.json'))
    stages = {_nid(r.get('Id') or r.get('id')): r for r in _extract_list(master('m_stage.json')) if isinstance(r, dict)}

    help_map = _lang_map(lang_dir, 'm_help.json')
    tips = _lang_map(lang_dir, 'm_function_tips_detail_set_content.json')
    season_lang = _lang_map(lang_dir, 'm_domination_season.json')
    outpost_lang = _lang_map(lang_dir, 'm_domination_outpost_battle_stage.json')
    citadel_lang = _lang_map(lang_dir, 'm_domination_citadel_battle.json')
    eval_lang = _lang_map(lang_dir, 'm_domination_outpost_battle_evaluation_condition.json')

    mode_name = _lang_get(help_map, _HELP_MODE) or 'Domination'
    base_name = _lang_get(tips, _TIP_BASE) or 'Base Domination'
    hq_name = _lang_get(tips, _TIP_HQ) or 'HQ Battle'
    diff_names = _difficulty_names(_lang_get(help_map, _HELP_DIFF), lc)
    form = _form_labels(lc)
    loc = _locale_asset(lc)

    eval_by_set: Dict[str, List[Dict[str, Any]]] = {}
    for row in evals:
        if not isinstance(row, dict):
            continue
        sid = _nid(row.get('DominationOutpostBattleEvaluationConditionSetId'))
        eval_by_set.setdefault(sid, []).append({
            'n': ggen_safe_int(row.get('EvaluationNumber'), 0),
            'text': _lang_get(eval_lang, row.get('ConditionLanguageId')),
        })
    for arr in eval_by_set.values():
        arr.sort(key=lambda x: x['n'])

    waves_by_citadel: Dict[str, List[Dict[str, Any]]] = {}
    for row in waves:
        if not isinstance(row, dict):
            continue
        cid = _nid(row.get('DominationCitadelBattleId'))
        waves_by_citadel.setdefault(cid, []).append(row)
    for arr in waves_by_citadel.values():
        arr.sort(key=lambda r: ggen_safe_int(r.get('WaveNumber'), 0))

    outposts_by_diff: Dict[str, List[Dict[str, Any]]] = {}
    for row in outposts:
        if isinstance(row, dict):
            outposts_by_diff.setdefault(_nid(row.get('DominationDifficultyId')), []).append(row)
    for arr in outposts_by_diff.values():
        arr.sort(key=lambda r: ggen_safe_int(r.get('RecommendOrder'), 0))

    citadel_by_diff = {
        _nid(r.get('DominationDifficultyId')): r
        for r in citadels if isinstance(r, dict)
    }

    season_out = []
    for season in sorted(seasons, key=lambda r: ggen_safe_int(r.get('SeasonNumber'), 0)):
        if not isinstance(season, dict):
            continue
        season_id = _nid(season.get('Id'))
        season_name = _lang_get(season_lang, season.get('SeasonNameLanguageId'))
        banner = str(season.get('BannerImageResourceId') or '').strip()
        logo = str(season.get('LogoImageResourceId') or '').strip()
        diffs_out = []
        season_diffs = [
            d for d in difficulties
            if isinstance(d, dict) and _nid(d.get('DominationSeasonId')) == season_id
        ]
        season_diffs.sort(key=lambda d: ggen_safe_int(d.get('SortOrder'), 0))
        for idx, diff in enumerate(season_diffs):
            diff_id = _nid(diff.get('Id'))
            sort_order = ggen_safe_int(diff.get('SortOrder'), idx + 1)
            diff_name = diff_names[sort_order - 1] if 1 <= sort_order <= len(diff_names) else str(sort_order)
            stages_out = []
            for op in outposts_by_diff.get(diff_id, []):
                stage_id = _nid(op.get('StageId') or op.get('Id'))
                sm = stages.get(stage_id) or {}
                thumb_id = str(op.get('ThumbnailImageResourceId') or stage_id).strip()
                restrict_id = _nid(sm.get('Group1SortieRestrictionSetId'))
                stages_out.append(_stage_payload(
                    stage_id=stage_id,
                    kind='outpost',
                    name=_lang_get(outpost_lang, op.get('StageNameLanguageId')) or stage_id,
                    label=_lang_get(outpost_lang, op.get('LabelLanguageId')),
                    thumb=_img(f'domination_outpost_thumb_{thumb_id}.webp'),
                    sm=sm,
                    consume=ggen_safe_int(op.get('ConsumeChallengePointCount'), 0),
                    restrictions=ggen_resolve_restrictions(restrict_id, lc),
                    evaluations=eval_by_set.get(_nid(op.get('DominationOutpostBattleEvaluationConditionSetId')), []),
                    waves=[],
                    lc=lc,
                ))
            cit = citadel_by_diff.get(diff_id)
            if cit:
                cit_id = _nid(cit.get('Id'))
                wave_rows = []
                hq_stage_id = ''
                hq_sm = {}
                for w in waves_by_citadel.get(cit_id, []):
                    wid = _nid(w.get('StageId'))
                    wsm = stages.get(wid) or {}
                    if not hq_stage_id:
                        hq_stage_id = wid
                        hq_sm = wsm
                    wave_rows.append({
                        'wave': ggen_safe_int(w.get('WaveNumber'), 0),
                        'stage_id': wid,
                        'recommended_cp': ggen_safe_int(wsm.get('RecommendedCombatPower'), 0),
                        'display_unit_id': _nid(w.get('DisplayUnitId')),
                    })
                thumb_id = str(cit.get('ThumbnailImageResourceId') or '').strip()
                restrict_id = _nid(hq_sm.get('Group1SortieRestrictionSetId'))
                stages_out.append(_stage_payload(
                    stage_id=hq_stage_id or cit_id,
                    kind='hq',
                    name=_lang_get(citadel_lang, cit.get('StageNameLanguageId')) or hq_name,
                    label=_lang_get(citadel_lang, cit.get('LabelLanguageId')),
                    thumb=_img(f'domination_citadel_thumb_{thumb_id}.webp') if thumb_id else '',
                    sm=hq_sm,
                    consume=ggen_safe_int(cit.get('ConsumeChallengePointCount'), 0),
                    restrictions=ggen_resolve_restrictions(restrict_id, lc),
                    evaluations=[],
                    waves=wave_rows,
                    lc=lc,
                    citadel_id=cit_id,
                ))
            code = ['normal', 'hard', 'expert', 'hell'][sort_order - 1] if 1 <= sort_order <= 4 else str(sort_order)
            diffs_out.append({
                'id': diff_id,
                'sort_order': sort_order,
                'name': diff_name,
                'code': code,
                'monument': _img(f"domination_difficulty_obj_{str(diff.get('MonumentImageResourceId') or '').strip()}.webp")
                if str(diff.get('MonumentImageResourceId') or '').strip() else '',
                'portrait': _unit_portrait(diff.get('BromideUnitId')),
                'bg': _img(_DIFF_BG[code]) if code in _DIFF_BG else '',
                'stages': stages_out,
            })
        # de_banner is the same season art as the stagetop banner, at 630×240 instead of 440×166.
        banner_file = f'de_banner_{season_id}_{loc}.webp' if season_id else ''
        if not banner_file and banner:
            banner_file = f'{banner}_{loc}.webp'
        season_out.append({
            'id': season_id,
            'season_number': ggen_safe_int(season.get('SeasonNumber'), 0),
            'name': season_name,
            'title': _season_title(mode_name, season_name, lc),
            'banner': _img(banner_file) if banner_file else '',
            'logo': _img(f'{logo}_{loc}.webp') if logo else '',
            'bg': _img('UI_Domination_Bg_Top.webp'),
            'difficulties': diffs_out,
        })

    payload = {
        'mode_name': mode_name,
        'base_name': base_name,
        'hq_name': hq_name,
        'labels': {
            'recommended_cp': _lang_get(help_map, _HELP_REC_CP) or 'Recommended CP',
            'applies_unit': ggen.get_ui_label(lc, 'restriction_applies_unit'),
            'unit': _browse_label(lc, 'unit'),
            'character': _browse_label(lc, 'character'),
            'supporter': _browse_label(lc, 'supporter'),
            **form,
            **(_FORMATION_LIST_LABELS.get(str(lc or 'EN').upper()) or _FORMATION_LIST_LABELS['EN']),
            **_panel_labels(lc),
            **_force_labels(lc),
            'panel_reference': _panel_reference_url(),
            'panel_sortie_reference': _sortie_reference_url(),
            'boss_panel_refs': _boss_reference_urls(),
            'boss_confirm_reference': _boss_confirm_reference_url(),
            'boss_reserve': _boss_reserve_label(lc),
            'reward_title': _reward_labels(lc).get('reward_title') or 'Domination Reward Details',
        },
        'seasons': season_out,
    }
    with _CATALOG_LOCK:
        _CATALOG_CACHE[lc] = payload
    return payload


def ggen_paths_en():
    return _app().get_lang_paths('EN')


def ggen_safe_int(val, default=0):
    return _app().safe_int(val, default)


def ggen_resolve_restrictions(set_id, lc):
    if not set_id or set_id == '0':
        return []
    try:
        return _app().resolve_sortie_restriction_set(set_id, lc) or []
    except Exception:
        return []


def _ui_or(lc, key):
    try:
        return _app().get_ui_label(lc, key)
    except Exception:
        return key


def _browse_label(lc, kind):
    # Official browse tab labels already used site-wide.
    table = {
        'EN': {'unit': 'Units', 'character': 'Characters', 'supporter': 'Supporters'},
        'JA': {'unit': 'ユニット', 'character': 'キャラクター', 'supporter': 'サポーター'},
        'TW': {'unit': '單位', 'character': '角色', 'supporter': '支援人員'},
        'HK': {'unit': '單位', 'character': '角色', 'supporter': '支援人員'},
        'HR': {'unit': '유닛', 'character': '캐릭터', 'supporter': '서포터'},
    }
    key = str(lc or 'EN').upper()
    if key == 'JP':
        key = 'JA'
    if key == 'KR':
        key = 'HR'
    return (table.get(key) or table['EN']).get(kind, kind)


def _season_title(mode, season, lc):
    try:
        return _app()._dev_domination_season_title(mode, season, lc)
    except Exception:
        mode = str(mode or '').strip()
        season = str(season or '').strip()
        return (mode + ' ' + season).strip()


def _stage_payload(*, stage_id, kind, name, label, thumb, sm, consume, restrictions, evaluations, waves, lc, citadel_id=''):
    ggen = _app()
    terrain_i = ggen_safe_int(sm.get('StageTerrainTypeIndex'), 0)
    g1 = ggen_safe_int(sm.get('Group1SortieCount'), 5) or 5
    g2 = ggen_safe_int(sm.get('Group2SortieCount'), 0)
    return {
        'id': stage_id,
        'citadel_id': citadel_id,
        'kind': kind,
        'name': name,
        'label': label,
        'thumb': thumb,
        'recommended_cp': ggen_safe_int(sm.get('RecommendedCombatPower'), 0),
        'terrain_index': terrain_i,
        'terrain': ggen.resolve_stage_terrain_name(terrain_i, lc),
        'terrain_icon': ggen.game_image_public_url(ggen.resolve_stage_terrain_icon(terrain_i)) or ggen.resolve_stage_terrain_icon(terrain_i),
        'sortie_count': g1,
        'squad2_count': g2,
        'consume_cp': consume,
        'restrictions': restrictions,
        'evaluations': evaluations,
        'waves': waves,
        'has_guest': bool(sm.get('HasGuest')),
    }


def _decorated_rewards(set_id, lc: str) -> List[Dict[str, Any]]:
    ggen = _app()
    rows = ggen._decorate_reward_rows(ggen._resolve_reward_rows_from_set_id(set_id), lc)
    return ggen.convert_image_urls(rows) or []


def build_rewards(lc: str) -> Dict[str, Any]:
    ggen = _app()
    lc = ggen.validate_lang_code(lc)
    with _REWARDS_LOCK:
        cached = _REWARDS_CACHE.get(lc)
        if cached:
            return cached

    master_dir, _lang_dir = _lang_dirs(lc)
    en_master, _en_lang = ggen_paths_en()
    master_dir = master_dir or en_master

    def master(name):
        data = _load_json(os.path.join(master_dir or '', name))
        if data is None and master_dir != en_master:
            data = _load_json(os.path.join(en_master or '', name))
        return data

    catalog = build_catalog(lc)
    season = (catalog.get('seasons') or [None])[0] or {}
    diffs = list(season.get('difficulties') or [])
    area_rows = _extract_list(master('m_domination_area_evaluation_reward.json'))
    season_rows = _extract_list(master('m_domination_season_reward.json'))

    area_by_diff: Dict[str, List[Dict[str, Any]]] = {}
    for row in area_rows:
        if not isinstance(row, dict):
            continue
        diff_id = _nid(row.get('DominationDifficultyId'))
        score = ggen_safe_int(row.get('RequiredAreaEvaluationCount'), 0)
        area_by_diff.setdefault(diff_id, []).append({
            'score': score,
            'rewards': _decorated_rewards(row.get('RewardSetId'), lc),
        })
    for arr in area_by_diff.values():
        arr.sort(key=lambda x: x['score'])

    season_by_diff = {}
    for row in season_rows:
        if isinstance(row, dict):
            season_by_diff[_nid(row.get('DominationDifficultyId'))] = row.get('RewardSetId')

    diffs_out = []
    season_out = []
    for diff in diffs:
        diff_id = _nid(diff.get('id'))
        area = area_by_diff.get(diff_id) or []
        diffs_out.append({
            'id': diff_id,
            'name': diff.get('name') or '',
            'code': diff.get('code') or '',
            'sort_order': diff.get('sort_order') or 0,
            'max_score': area[-1]['score'] if area else 0,
            'area': area,
        })
        if diff_id in season_by_diff:
            season_out.append({
                'id': diff_id,
                'name': diff.get('name') or '',
                'code': diff.get('code') or '',
                'rewards': _decorated_rewards(season_by_diff.get(diff_id), lc),
            })

    payload = {
        'labels': _reward_labels(lc),
        'difficulties': diffs_out,
        'season': season_out,
    }
    with _REWARDS_LOCK:
        _REWARDS_CACHE[lc] = payload
    return payload


def find_stage(lc: str, stage_id: str) -> Optional[Dict[str, Any]]:
    stage_id = _nid(stage_id)
    catalog = build_catalog(lc)
    for season in catalog.get('seasons') or []:
        for diff in season.get('difficulties') or []:
            for st in diff.get('stages') or []:
                if st.get('id') == stage_id:
                    return {
                        'season': {k: season[k] for k in ('id', 'name', 'title', 'banner', 'logo')},
                        'difficulty': {k: diff[k] for k in ('id', 'name', 'code', 'sort_order')},
                        'stage': st,
                        'mode_name': catalog.get('mode_name'),
                        'base_name': catalog.get('base_name'),
                        'hq_name': catalog.get('hq_name'),
                        'labels': catalog.get('labels'),
                    }
                for wave in st.get('waves') or []:
                    if wave.get('stage_id') == stage_id:
                        return {
                            'season': {k: season[k] for k in ('id', 'name', 'title', 'banner', 'logo')},
                            'difficulty': {k: diff[k] for k in ('id', 'name', 'code', 'sort_order')},
                            'stage': st,
                            'mode_name': catalog.get('mode_name'),
                            'base_name': catalog.get('base_name'),
                            'hq_name': catalog.get('hq_name'),
                            'labels': catalog.get('labels'),
                            'wave': wave,
                        }
    return None


# --- team persistence -------------------------------------------------------

def _persistent_dir() -> str:
    custom = (os.environ.get('GGEN_DOMINATION_TEAMS_PATH') or '').strip()
    if custom:
        return os.path.dirname(os.path.abspath(custom))
    for env_key in ('GGEN_PERSISTENT_DIR', 'RAILWAY_VOLUME_MOUNT_PATH'):
        raw = (os.environ.get(env_key) or '').strip()
        if raw:
            return os.path.abspath(raw)
    return os.path.join(_APP_DIR, 'data', 'persistent')


def _teams_file_path() -> str:
    custom = (os.environ.get('GGEN_DOMINATION_TEAMS_PATH') or '').strip()
    if custom:
        return os.path.abspath(custom)
    return os.path.join(_persistent_dir(), 'domination_teams_v1.json')


def _on_railway() -> bool:
    return bool((os.environ.get('RAILWAY_ENVIRONMENT') or os.environ.get('RAILWAY_PROJECT_ID') or '').strip())


def _panel_dir() -> str:
    return os.path.join(_persistent_dir(), _PANEL_DIR_NAME)


def _panel_path(panel_id: str) -> str:
    safe = re.sub(r'[^a-zA-Z0-9]', '', str(panel_id or ''))
    return os.path.join(_panel_dir(), safe + '.webp')


def _panel_github_path(panel_id: str) -> str:
    safe = re.sub(r'[^a-zA-Z0-9]', '', str(panel_id or ''))
    return 'data/published/domination_panels/' + safe + '.webp'


def _panel_cdn_url(panel_id: str) -> str:
    cfg = _github_config()
    repo = cfg[1] if cfg else 'zh7tcm9fmv-cloud/ggen_db_app'
    branch = cfg[3] if cfg else 'banner-votes-data'
    return (
        'https://cdn.jsdelivr.net/gh/' + repo + '@' + branch + '/'
        + _panel_github_path(panel_id)
    )


def _panel_public_url(panel_id: str) -> str:
    safe = re.sub(r'[^a-zA-Z0-9]', '', str(panel_id or ''))
    if not safe:
        return ''
    if _on_railway():
        return _panel_cdn_url(safe)
    return '/api/domination/panel/' + safe


def _published_seed_path() -> str:
    return os.path.join(_APP_DIR, 'data', 'published', 'domination_teams_v1.json')


def _empty_teams() -> Dict[str, Any]:
    return {'v': 1, 'teams': {}, 'by_ip': {}, 'removed': {}, 'name_claims': {}}


def _normalize_removed(raw) -> Dict[str, str]:
    if not isinstance(raw, dict):
        return {}
    clean = {}
    for tid, stamp in raw.items():
        safe = re.sub(r'[^a-zA-Z0-9]', '', str(tid or ''))
        if safe:
            clean[safe] = str(stamp or '')
    if len(clean) > 2000:
        keep = sorted(clean.items(), key=lambda item: item[1])[-2000:]
        clean = dict(keep)
    return clean


def _normalize_teams(raw) -> Dict[str, Any]:
    data = _empty_teams()
    if not isinstance(raw, dict):
        return data
    teams = raw.get('teams') if isinstance(raw.get('teams'), dict) else {}
    by_ip = raw.get('by_ip') if isinstance(raw.get('by_ip'), dict) else {}
    removed = _normalize_removed(raw.get('removed'))
    clean = {}
    for tid, row in teams.items():
        if not isinstance(row, dict):
            continue
        safe = str(tid)
        if safe in removed:
            continue
        kept = dict(row)
        kept.pop('_author_token', None)
        kept.pop('author_token', None)
        kept['likes'] = _normalize_likes(kept.get('likes'))
        if not kept['likes']:
            kept.pop('likes', None)
        clean[safe] = kept
    data['teams'] = clean
    data['by_ip'] = by_ip
    data['removed'] = removed
    claims = raw.get('name_claims') if isinstance(raw.get('name_claims'), dict) else {}
    clean_claims = {}
    for key, digest in claims.items():
        name_key = _author_key(key)
        text = str(digest or '')
        if name_key and len(text) == 64:
            clean_claims[name_key] = text
    data['name_claims'] = clean_claims
    return data


def _read_json_file(path) -> Optional[Dict[str, Any]]:
    try:
        with open(path, 'r', encoding='utf-8') as f:
            raw = json.load(f)
        return raw if isinstance(raw, dict) else None
    except FileNotFoundError:
        return None
    except Exception as e:
        print(f'domination_teams: load failed ({path}): {e}')
        return None


def _github_sync_mode() -> str:
    raw = (os.environ.get('GGEN_DOMINATION_TEAMS_SYNC_MODE') or '').strip().lower()
    if raw in ('off', 'none', 'false', '0', 'never'):
        return 'off'
    if raw in ('vote', 'each', 'always', 'every', 'submit'):
        return 'vote'
    if raw in ('shutdown', 'deploy', 'exit', 'stop', 'on', 'true', '1'):
        return 'shutdown'
    if (os.environ.get('GGEN_BANNER_VOTES_GITHUB_TOKEN') or '').strip():
        return 'shutdown'
    return 'off'


def _github_config() -> Optional[Tuple[str, str, str, str]]:
    token = (os.environ.get('GGEN_BANNER_VOTES_GITHUB_TOKEN') or '').strip()
    repo = (
        os.environ.get('GGEN_BANNER_VOTES_GITHUB_REPO')
        or os.environ.get('GITHUB_REPOSITORY')
        or 'zh7tcm9fmv-cloud/ggen_db_app'
    ).strip()
    path = (
        os.environ.get('GGEN_DOMINATION_TEAMS_GITHUB_PATH')
        or 'data/published/domination_teams_v1.json'
    ).strip().lstrip('/')
    branch = (os.environ.get('GGEN_BANNER_VOTES_GITHUB_BRANCH') or 'banner-votes-data').strip() or 'banner-votes-data'
    if not token or not repo or '/' not in repo:
        return None
    return token, repo, path, branch


def _github_headers(token: str) -> Dict[str, str]:
    return {
        'Authorization': f'Bearer {token}',
        'Accept': 'application/vnd.github+json',
        'User-Agent': 'ggen-db-domination-teams',
        'X-GitHub-Api-Version': '2022-11-28',
    }


def _http_json(url, *, headers=None, method='GET', data=None, timeout=25.0):
    req = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read()
    if not raw:
        return None
    return json.loads(raw.decode('utf-8'))


def fetch_github_snapshot() -> Optional[Dict[str, Any]]:
    global _GITHUB_SHA
    cfg = _github_config()
    if not cfg:
        return None
    token, repo, path, branch = cfg
    api = (
        f'https://api.github.com/repos/{repo}/contents/'
        f'{urllib.parse.quote(path)}?ref={urllib.parse.quote(branch)}'
    )
    try:
        meta = _http_json(api, headers=_github_headers(token))
        if isinstance(meta, dict):
            if meta.get('sha'):
                _GITHUB_SHA = str(meta['sha'])
            content = meta.get('content')
            if isinstance(content, str) and content:
                raw = base64.b64decode(content.replace('\n', ''))
                data = json.loads(raw.decode('utf-8'))
                return data if isinstance(data, dict) else None
    except urllib.error.HTTPError as e:
        if e.code != 404:
            print(f'domination_teams: GitHub fetch failed: {e}')
    except Exception as e:
        print(f'domination_teams: GitHub fetch failed: {e}')
    return None


def _github_file_meta(path: str) -> Optional[Dict[str, Any]]:
    cfg = _github_config()
    if not cfg:
        return None
    token, repo, _json_path, branch = cfg
    api = (
        f'https://api.github.com/repos/{repo}/contents/'
        f'{urllib.parse.quote(path)}?ref={urllib.parse.quote(branch)}'
    )
    try:
        meta = _http_json(api, headers=_github_headers(token))
        return meta if isinstance(meta, dict) else None
    except urllib.error.HTTPError as e:
        if e.code != 404:
            print(f'domination_panels: GitHub meta failed: {e}')
    except Exception as e:
        print(f'domination_panels: GitHub meta failed: {e}')
    return None


def _github_delete_file(path: str, message: str) -> bool:
    cfg = _github_config()
    if not cfg or _github_sync_mode() == 'off':
        return False
    token, repo, _json_path, branch = cfg
    meta = _github_file_meta(path)
    if not isinstance(meta, dict) or not meta.get('sha'):
        return True
    url = f'https://api.github.com/repos/{repo}/contents/{urllib.parse.quote(path)}'
    body = {
        'message': message,
        'sha': str(meta['sha']),
        'branch': branch,
    }
    try:
        _http_json(
            url,
            headers={**_github_headers(token), 'Content-Type': 'application/json'},
            method='DELETE',
            data=json.dumps(body).encode('utf-8'),
        )
        print(f'domination_panels: GitHub delete ({path})')
        return True
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return True
        print(f'domination_panels: GitHub delete failed: {e}')
        return False
    except Exception as e:
        print(f'domination_panels: GitHub delete failed: {e}')
        return False


def _github_put_bytes(path: str, raw: bytes, message: str) -> bool:
    cfg = _github_config()
    if not cfg or _github_sync_mode() == 'off':
        return False
    token, repo, _json_path, branch = cfg
    url = f'https://api.github.com/repos/{repo}/contents/{urllib.parse.quote(path)}'
    meta = _github_file_meta(path)
    body = {
        'message': message,
        'content': base64.b64encode(raw).decode('ascii'),
        'branch': branch,
    }
    if isinstance(meta, dict) and meta.get('sha'):
        body['sha'] = str(meta['sha'])
    try:
        _http_json(
            url,
            headers={**_github_headers(token), 'Content-Type': 'application/json'},
            method='PUT',
            data=json.dumps(body).encode('utf-8'),
        )
        print(f'domination_panels: GitHub snapshot ({path})')
        return True
    except Exception as e:
        print(f'domination_panels: GitHub push failed: {e}')
        return False


def _github_get_bytes(path: str) -> Optional[bytes]:
    meta = _github_file_meta(path)
    if not isinstance(meta, dict):
        return None
    content = meta.get('content')
    if isinstance(content, str) and content:
        try:
            return base64.b64decode(content.replace('\n', ''))
        except Exception:
            return None
    return None


def _merge_snaps(*snaps) -> Dict[str, Any]:
    merged = _empty_teams()
    for snap in snaps:
        norm = _normalize_teams(snap)
        merged['removed'].update(norm.get('removed') or {})
        merged['teams'].update(norm.get('teams') or {})
        for tid in list(merged['teams']):
            if tid in merged['removed']:
                merged['teams'].pop(tid, None)
        for ip, rows in (norm.get('by_ip') or {}).items():
            prev = merged['by_ip'].get(ip)
            if not isinstance(prev, list):
                prev = []
            extra = rows if isinstance(rows, list) else []
            seen = set(prev)
            for item in extra:
                if item not in seen:
                    prev.append(item)
                    seen.add(item)
            merged['by_ip'][ip] = prev[-40:]
        for key, digest in (norm.get('name_claims') or {}).items():
            if key and digest:
                merged.setdefault('name_claims', {})[key] = digest
    _release_unused_name_claims(merged)
    return merged


def hydrate_from_remote(*, force=False) -> None:
    global _HYDRATED
    with _HYDRATE_LOCK:
        if _HYDRATED and not force:
            return
        local = _read_json_file(_teams_file_path())
        remote = None
        if _github_sync_mode() != 'off':
            remote = fetch_github_snapshot()
        seed = _read_json_file(_published_seed_path())
        merged = _merge_snaps(seed, remote, local)
        if (merged.get('teams') or {}) or local is None:
            _save_teams(merged, sync_github=False)
        _HYDRATED = True


def _load_teams(*, hydrate=True) -> Dict[str, Any]:
    if hydrate and not _HYDRATED:
        try:
            hydrate_from_remote(force=False)
        except Exception as e:
            print(f'domination_teams: hydrate failed: {e}')
    path = _teams_file_path()
    try:
        mtime = os.path.getmtime(path)
    except OSError:
        mtime = None
    cached = _TEAMS_CACHE
    if cached['data'] is not None and cached['mtime'] == mtime:
        return cached['data']
    data = _normalize_teams(_read_json_file(path) or {})
    cached['data'] = data
    cached['mtime'] = mtime
    return data


def _save_teams(data, *, sync_github=True) -> bool:
    path = _teams_file_path()
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + f'.tmp.{os.getpid()}.{time.time_ns()}'
        payload = _normalize_teams(data)
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(payload, f, ensure_ascii=False, separators=(',', ':'))
        os.replace(tmp, path)
        try:
            _TEAMS_CACHE['mtime'] = os.path.getmtime(path)
        except OSError:
            _TEAMS_CACHE['mtime'] = None
        _TEAMS_CACHE['data'] = payload
        if sync_github:
            _schedule_github_push()
        return True
    except Exception as e:
        print(f'domination_teams: save failed: {e}')
        return False


def push_github_snapshot(*, reason='debounced', force=False) -> bool:
    global _GITHUB_SHA
    if _github_sync_mode() == 'off':
        return False
    cfg = _github_config()
    if not cfg:
        return False
    data = _load_teams(hydrate=False)
    n = len(data.get('teams') or {})
    if n < 1 and not force:
        return False
    token, repo, path, branch = cfg
    payload = json.dumps(data, ensure_ascii=False, indent=2).encode('utf-8') + b'\n'
    url = f'https://api.github.com/repos/{repo}/contents/{urllib.parse.quote(path)}'
    with _GITHUB_PUSH_LOCK:
        for attempt in range(3):
            body = {
                'message': f'chore: snapshot domination teams ({reason}, n={n})',
                'content': base64.b64encode(payload).decode('ascii'),
                'branch': branch,
            }
            if _GITHUB_SHA:
                body['sha'] = _GITHUB_SHA
            try:
                meta = _http_json(
                    url,
                    headers={**_github_headers(token), 'Content-Type': 'application/json'},
                    method='PUT',
                    data=json.dumps(body).encode('utf-8'),
                )
                content = meta.get('content') if isinstance(meta, dict) else None
                if isinstance(content, dict) and content.get('sha'):
                    _GITHUB_SHA = str(content['sha'])
                print(f'domination_teams: GitHub snapshot ({reason}, n={n})')
                return True
            except urllib.error.HTTPError as e:
                if e.code in (404, 409, 422) and attempt < 2:
                    _GITHUB_SHA = None
                    try:
                        fetch_github_snapshot()
                    except Exception:
                        pass
                    time.sleep(0.25 * (attempt + 1))
                    continue
                print(f'domination_teams: GitHub push failed: {e}')
                return False
            except Exception as e:
                print(f'domination_teams: GitHub push failed: {e}')
                if attempt < 2:
                    time.sleep(0.25 * (attempt + 1))
                    continue
                return False
    return False


def _schedule_github_push() -> None:
    global _DEBOUNCE_TIMER
    mode = _github_sync_mode()
    if mode == 'off' or not _github_config():
        return
    if mode == 'vote':
        threading.Thread(
            target=lambda: push_github_snapshot(reason='submit', force=True),
            daemon=True,
            name='domination-teams-gh-push',
        ).start()
        return

    def _run():
        try:
            push_github_snapshot(reason='debounced', force=True)
        except Exception as e:
            print(f'domination_teams: debounced push failed: {e}')

    delay = 45.0
    try:
        delay = float(os.environ.get('GGEN_BANNER_VOTES_PUSH_DEBOUNCE_SEC') or 45)
    except (TypeError, ValueError):
        delay = 45.0
    with _DEBOUNCE_LOCK:
        if _DEBOUNCE_TIMER:
            _DEBOUNCE_TIMER.cancel()
        _DEBOUNCE_TIMER = threading.Timer(delay, _run)
        _DEBOUNCE_TIMER.daemon = True
        _DEBOUNCE_TIMER.start()


def flush_github_sync(reason='shutdown') -> bool:
    global _DEBOUNCE_TIMER
    if _github_sync_mode() == 'off' or not _github_config():
        return False
    with _DEBOUNCE_LOCK:
        if _DEBOUNCE_TIMER:
            _DEBOUNCE_TIMER.cancel()
            _DEBOUNCE_TIMER = None
    try:
        return push_github_snapshot(reason=reason, force=True)
    except Exception as e:
        print(f'domination_teams: flush failed ({reason}): {e}')
        return False


def _ip_hash(ip: Optional[str]) -> str:
    salt = (os.environ.get('GGEN_VOTE_IP_SALT') or 'ggen-domination-teams').strip()
    raw = (ip or 'unknown').strip() or 'unknown'
    return 'ip_' + hashlib.sha256(f'{salt}|{raw}'.encode('utf-8')).hexdigest()[:24]


def _clean_text(val, maxlen) -> str:
    text = re.sub(r'\s+', ' ', str(val or '')).strip()
    text = text.replace('<', '').replace('>', '')
    return text[:maxlen]


def _clean_note(val) -> str:
    text = str(val or '').replace('\r\n', '\n').replace('\r', '\n')
    text = text.replace('<', '').replace('>', '')
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\n{3,}', '\n\n', text).strip()
    return text[:_NOTE_MAX]


def _lb_tier(val, default: int = 3) -> int:
    try:
        n = int(val)
    except (TypeError, ValueError):
        n = default
    if n < 0:
        return 0
    if n > 3:
        return 3
    return n


def _slot_pair(raw) -> Optional[Dict[str, Any]]:
    if not isinstance(raw, dict):
        return None
    uid = _nid(raw.get('unit_id'))
    cid = _nid(raw.get('character_id'))
    if uid == '0' and cid == '0':
        return None
    if uid != '0' and not _ID_RE.match(uid):
        return None
    if cid != '0' and not _ID_RE.match(cid):
        return None
    return {
        'unit_id': uid if uid != '0' else '',
        'character_id': cid if cid != '0' else '',
        'unit_lb': _lb_tier(raw.get('unit_lb')),
        'character_lb': _lb_tier(raw.get('character_lb')),
    }


def _id_list(raw, cap) -> List[str]:
    out = []
    if not isinstance(raw, list):
        return out
    for item in raw:
        nid = _nid(item.get('id') if isinstance(item, dict) else item)
        if nid != '0' and _ID_RE.match(nid) and nid not in out:
            out.append(nid)
        if len(out) >= cap:
            break
    return out


def _supp_list(raw, cap) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    seen = set()
    if not isinstance(raw, list):
        return out
    for item in raw:
        if isinstance(item, dict):
            nid = _nid(item.get('id'))
            lb = _lb_tier(item.get('lb'))
        else:
            nid = _nid(item)
            lb = 3
        if nid != '0' and _ID_RE.match(nid) and nid not in seen:
            seen.add(nid)
            out.append({'id': nid, 'lb': lb})
        if len(out) >= cap:
            break
    return out


def _entity_ok(kind, eid) -> bool:
    if not eid:
        return True
    ggen = _app()
    if kind == 'unit':
        return eid in (ggen.unit_info_map or {})
    if kind == 'character':
        return eid in (ggen.char_info_map or {})
    if kind == 'supporter':
        return eid in (ggen.supporter_info_map or {})
    return False


def _slot_fused_cp(uid, cid, lb, sid=0, slb=3) -> int:
    ggen = _app()
    try:
        uid_i = ggen.safe_int(uid, 0)
        cid_i = ggen.safe_int(cid, 0)
        if not uid_i or not cid_i:
            return 0
        lb_i = max(0, min(3, ggen.safe_int(lb, 3)))
        sid_i = ggen.safe_int(sid, 0)
        slb_i = max(0, min(3, ggen.safe_int(slb, 3)))
        slot = ggen._panel_vslot(uid_i, cid_i, lb=lb_i, sid=sid_i, slb=slb_i, slv=100)
        return int((slot or {}).get('f') or 0)
    except Exception:
        return 0


def _supp_cp_ref(raw) -> Tuple[str, int]:
    if isinstance(raw, dict):
        return _nid(raw.get('id')), max(0, min(3, _lb_tier(raw.get('lb'))))
    if raw:
        return _nid(raw), 3
    return '', 3


def _squad_fused_cp(pairs, supp_raw) -> int:
    sid, slb = _supp_cp_ref(supp_raw)
    total = 0
    for pair in pairs or []:
        if not isinstance(pair, dict):
            continue
        total += _slot_fused_cp(pair.get('unit_id'), pair.get('character_id'), pair.get('unit_lb'), sid, slb)
    return total


def formation_total_cp(row) -> int:
    if not isinstance(row, dict):
        return 0
    if row.get('squad2'):
        main = (row.get('main_supporters') or [None])[0]
        sub = (row.get('sub_supporters') or [None])[0]
        return _squad_fused_cp(row.get('squad1'), main) + _squad_fused_cp(row.get('squad2'), sub)
    supp = (row.get('supporters') or [None])[0]
    return _squad_fused_cp(row.get('squad1'), supp)


def _decorate_pair(pair, lc):
    ggen = _app()
    ld = ggen.get_lang_data(lc)
    uid = pair.get('unit_id') or ''
    cid = pair.get('character_id') or ''
    unit = None
    char = None
    if uid:
        info = (ggen.unit_info_map or {}).get(uid) or {}
        thumb = ggen.find_list_thumb(info.get('resource_ids') or [], uid, 'images/unit_portraits') or ''
        rarity = ggen.RARITY_MAP.get(str(info.get('rarity') or '1'), 'N')
        role_icon = (ggen.ROLE_ICON_MAP or {}).get(str(info.get('role') or '0'), '')
        unit = {
            'id': uid,
            'name': ggen._wn_unit_name(uid, ld),
            'thum': thumb,
            'thumb': thumb,
            'portrait': thumb,
            'rarity': rarity,
            'role_icon': role_icon,
            'is_ultimate': bool(info.get('is_ultimate') or info.get('ultimate')),
            'lb': _lb_tier(pair.get('unit_lb')),
        }
    if cid:
        info = (ggen.char_info_map or {}).get(cid) or {}
        thumb = ggen.find_list_thumb(info.get('resource_ids') or [], cid, 'images/portraits') or ''
        rarity = ggen.RARITY_MAP.get(str(info.get('rarity') or '1'), 'N')
        role_icon = (ggen.ROLE_ICON_MAP or {}).get(str(info.get('role') or '0'), '')
        char = {
            'id': cid,
            'name': ggen._wn_char_name(cid, ld),
            'thum': thumb,
            'thumb': thumb,
            'portrait': thumb,
            'rarity': rarity,
            'role_icon': role_icon,
        }
    return {'unit': unit, 'character': char}


def _decorate_supp(raw, lc):
    if isinstance(raw, dict):
        sid = _nid(raw.get('id'))
        lb = _lb_tier(raw.get('lb'))
    else:
        sid = _nid(raw)
        lb = 3
    if not sid or sid == '0':
        return None
    ggen = _app()
    ld = ggen.get_lang_data(lc)
    info = (ggen.supporter_info_map or {}).get(sid) or {}
    rid = str((info or {}).get('resource_id') or '').strip()
    thumb = ggen.find_supporter_portrait(rid, sid) or ''
    art = ''
    try:
        art = ggen.find_supporter_full_portrait(rid) or ''
    except Exception:
        art = ''
    rarity_id = str((info or {}).get('rarity') or '1')
    rarity = ggen.RARITY_MAP.get(rarity_id, 'N')
    return {
        'id': sid,
        'name': ggen._wn_supporter_name(sid, ld),
        'thum': thumb,
        'thumb': thumb,
        'portrait': thumb,
        'art': _public_img(art) if art else thumb,
        'rarity': rarity,
        'active_icon': _supp_active_icon(sid, rarity_id),
        'lb': lb,
    }


def _supp_active_icon(sid, rarity_id) -> str:
    ggen = _app()
    sid = _nid(sid)
    level = 100
    try:
        level = int(ggen.supporter_max_level_for_rarity(rarity_id) or 100)
    except Exception:
        level = 100
    chosen = None
    try:
        rows = list((ggen.supporter_active_map or {}).get(sid) or [])
    except Exception:
        rows = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        req = ggen_safe_int(row.get('required_level'), 0)
        if req <= level:
            chosen = row
    if chosen:
        try:
            icf = ggen.find_trait_icon(chosen.get('resource_id') or '')
        except Exception:
            icf = None
        if icf:
            return _public_img('/static/images/Trait/' + icf)
    try:
        rec = (ggen.supporter_active_recovery_map or {}).get(sid) or {}
    except Exception:
        rec = {}
    icon = str(rec.get('active_icon') or '')
    return _public_img(icon) if icon else ''


def public_team(row, lc) -> Dict[str, Any]:
    def pairs(key):
        out = []
        for item in row.get(key) or []:
            if isinstance(item, dict):
                out.append(_decorate_pair(item, lc))
        return out

    def supps(key):
        out = []
        for item in row.get(key) or []:
            decorated = _decorate_supp(item, lc)
            if decorated:
                out.append(decorated)
        return out

    return {
        'id': row.get('id'),
        'stage_id': row.get('stage_id'),
        'author': row.get('author'),
        'note': row.get('note') or '',
        'created_at': row.get('created_at'),
        'medals': 3,
        'total_cp': formation_total_cp(row),
        'squad1': pairs('squad1'),
        'squad2': pairs('squad2'),
        'supporters': supps('supporters'),
        'main_supporters': supps('main_supporters'),
        'sub_supporters': supps('sub_supporters'),
        'reserves': pairs('reserves'),
        'panel_url': _panel_public_url((_row_panel_ids(row) or [''])[0]),
        'panel_urls': [_panel_public_url(pid) for pid in _row_panel_ids(row)],
    }


def _normalize_likes(raw) -> Dict[str, str]:
    if not isinstance(raw, dict):
        return {}
    clean = {}
    for ip_key, stamp in raw.items():
        key = str(ip_key or '')
        if not key.startswith('ip_') or len(key) > 40:
            continue
        clean[key] = str(stamp or '')[:32]
    if len(clean) > 4000:
        keep = sorted(clean.items(), key=lambda item: item[1])[-4000:]
        clean = dict(keep)
    return clean


def _like_count(row: Dict[str, Any]) -> int:
    return len(_normalize_likes((row or {}).get('likes')))


def _author_like_totals(data=None) -> Dict[str, int]:
    data = data if isinstance(data, dict) else _load_teams()
    totals: Dict[str, int] = {}
    for row in _panel_rows(data):
        key = _author_key(row.get('author'))
        if not key:
            continue
        totals[key] = totals.get(key, 0) + _like_count(row)
    return totals


def _stamp_likes(item: Dict[str, Any], row: Dict[str, Any], ip: Optional[str], totals: Optional[Dict[str, int]] = None) -> Dict[str, Any]:
    likes = _normalize_likes(row.get('likes'))
    ip_key = _usable_ip_key(ip)
    item['like_count'] = len(likes)
    item['liked'] = bool(ip_key and ip_key in likes)
    if totals is not None:
        item['author_like_total'] = int(totals.get(_author_key(row.get('author')), 0))
    return item


def set_team_like(team_id: str, liked: bool, ip: Optional[str], lc: str = 'EN') -> Tuple[Optional[Dict[str, Any]], Optional[str], int]:
    safe = re.sub(r'[^a-zA-Z0-9]', '', str(team_id or ''))
    ip_key = _usable_ip_key(ip)
    if not safe:
        return None, 'not_found', 404
    if not ip_key:
        return None, 'invalid', 400
    with _TEAMS_LOCK:
        data = _load_teams()
        row = (data.get('teams') or {}).get(safe)
        if not isinstance(row, dict) or not _row_panel_ids(row):
            return None, 'not_found', 404
        if str(row.get('ip_hash') or '') == ip_key:
            return None, 'like_own', 403
        likes = _normalize_likes(row.get('likes'))
        if liked:
            likes[ip_key] = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        else:
            likes.pop(ip_key, None)
        if likes:
            row['likes'] = likes
        else:
            row.pop('likes', None)
        data['teams'][safe] = row
        if not _save_teams(data, sync_github=True):
            return None, 'save_failed', 500
        return {
            'id': safe,
            'liked': bool(liked),
            'like_count': len(likes),
        }, None, 200


def _author_key(author) -> str:
    return _clean_text(author, 24).casefold()


def _delete_token_hash(token: str) -> str:
    return hashlib.sha256(('ggen-dom-del|' + str(token or '')).encode('utf-8')).hexdigest()


def _author_token_hash(token: str) -> str:
    return hashlib.sha256(('ggen-dom-name|' + str(token or '')).encode('utf-8')).hexdigest()


def _author_token_ok(stored: str, token: str) -> bool:
    raw = str(token or '').strip()
    if not stored or not raw or len(raw) > 80:
        return False
    try:
        return secrets.compare_digest(_author_token_hash(raw), stored)
    except Exception:
        return False


def _usable_ip_key(ip: Optional[str]) -> str:
    raw = str(ip or '').strip()
    if not raw or raw.lower() == 'unknown':
        return ''
    return _ip_hash(raw)


def _name_lock_enforced() -> bool:
    raw = (os.environ.get('GGEN_DOMINATION_NAME_LOCK') or '').strip().lower()
    if raw in ('1', 'true', 'yes', 'on'):
        return True
    if raw in ('0', 'false', 'no', 'off'):
        return False
    return _NAME_LOCK_DEFAULT


def _author_ip_keys(data: Dict[str, Any], key: str) -> set:
    found = set()
    if not key:
        return found
    for row in (data.get('teams') or {}).values():
        if not isinstance(row, dict) or _author_key(row.get('author')) != key:
            continue
        # Guest posts made while the name lock is open do not become owner IPs.
        if row.get('name_owner') is False:
            continue
        ip_key = str(row.get('ip_hash') or '')
        if ip_key:
            found.add(ip_key)
    return found


def _release_unused_name_claims(data: Dict[str, Any]) -> None:
    used = set()
    for row in (data.get('teams') or {}).values():
        if isinstance(row, dict):
            key = _author_key(row.get('author'))
            if key:
                used.add(key)
    claims = data.get('name_claims') if isinstance(data.get('name_claims'), dict) else {}
    data['name_claims'] = {key: digest for key, digest in claims.items() if key in used}


def _stage_meta_index(lc: str) -> Dict[str, Dict[str, Any]]:
    out: Dict[str, Dict[str, Any]] = {}
    catalog = build_catalog(lc)
    for season in catalog.get('seasons') or []:
        for diff in season.get('difficulties') or []:
            diff_id = _nid(diff.get('id'))
            for order, st in enumerate(diff.get('stages') or []):
                meta = {
                    'stage_id': _nid(st.get('id')),
                    'stage_name': st.get('name') or '',
                    'stage_thumb': st.get('thumb') or '',
                    'diff_id': diff_id,
                    'diff_name': diff.get('name') or '',
                    'diff_sort': int(diff.get('sort_order') or 0),
                    'stage_order': order,
                }
                if meta['stage_id']:
                    out[meta['stage_id']] = meta
                for wave in st.get('waves') or []:
                    wid = _nid(wave.get('stage_id'))
                    if wid and wid not in out:
                        out[wid] = meta
    return out


def _row_panel_ids(row) -> List[str]:
    if not isinstance(row, dict):
        return []
    raw = row.get('panels')
    ids = []
    if isinstance(raw, list):
        for item in raw:
            safe = re.sub(r'[^a-zA-Z0-9]', '', str(item or ''))
            if safe and safe not in ids:
                ids.append(safe)
    if ids:
        return ids
    safe = re.sub(r'[^a-zA-Z0-9]', '', str(row.get('panel') or ''))
    return [safe] if safe else []


def _row_panels_accepted(row) -> bool:
    ids = _row_panel_ids(row)
    if not ids:
        return False
    return all(_stored_panel_accepted(pid) for pid in ids)


def _panel_rows(data) -> List[Dict[str, Any]]:
    rows = []
    for row in (data.get('teams') or {}).values():
        if not isinstance(row, dict) or not _row_panel_ids(row):
            continue
        if not _row_panels_accepted(row):
            continue
        rows.append(row)
    return rows


_SHOT_COUNTS_CACHE: Dict[str, Any] = {'mtime': None, 'counts': None}


def listed_screenshot_counts() -> Dict[str, int]:
    """Listed screenshot posts per stage, same visibility and cap as the stage page."""
    data = _load_teams()
    mtime = _TEAMS_CACHE.get('mtime')
    if _SHOT_COUNTS_CACHE.get('counts') is not None and _SHOT_COUNTS_CACHE.get('mtime') == mtime:
        return dict(_SHOT_COUNTS_CACHE['counts'])
    counts: Dict[str, int] = {}
    for row in _panel_rows(data):
        sid = _nid(row.get('stage_id'))
        if not sid:
            continue
        counts[sid] = counts.get(sid, 0) + 1
    for sid, n in list(counts.items()):
        if n > _MAX_TEAMS_PER_STAGE:
            counts[sid] = _MAX_TEAMS_PER_STAGE
    _SHOT_COUNTS_CACHE['mtime'] = mtime
    _SHOT_COUNTS_CACHE['counts'] = dict(counts)
    return counts


def _author_diff_counts(lc: str, data=None) -> Dict[Tuple[str, str], int]:
    data = data if isinstance(data, dict) else _load_teams()
    meta = _stage_meta_index(lc)
    counts: Dict[Tuple[str, str], int] = {}
    for row in _panel_rows(data):
        info = meta.get(_nid(row.get('stage_id')))
        if not info:
            continue
        key = (_author_key(row.get('author')), info['diff_id'])
        if not key[0] or not key[1]:
            continue
        counts[key] = counts.get(key, 0) + 1
    return counts


def list_author_posts(author: str, lc: str, ip: Optional[str] = None) -> Optional[Dict[str, Any]]:
    author_s = _clean_text(author, 24)
    if not _AUTHOR_RE.match(author_s):
        return None
    want = _author_key(author_s)
    meta = _stage_meta_index(lc)
    data = _load_teams()
    totals = _author_like_totals(data)
    posts = []
    for row in _panel_rows(data):
        if _author_key(row.get('author')) != want:
            continue
        info = meta.get(_nid(row.get('stage_id'))) or {}
        item = public_team(row, lc)
        item['stage_name'] = info.get('stage_name') or item.get('stage_id') or ''
        item['stage_thumb'] = info.get('stage_thumb') or ''
        item['diff_id'] = info.get('diff_id') or ''
        item['diff_name'] = info.get('diff_name') or ''
        item['diff_sort'] = info.get('diff_sort') or 0
        item['stage_order'] = info.get('stage_order') or 0
        _stamp_likes(item, row, ip, totals)
        posts.append(item)
    posts.sort(key=lambda p: (
        -int(p.get('like_count') or 0),
        int(p.get('diff_sort') or 0),
        int(p.get('stage_order') or 0),
        str(p.get('created_at') or ''),
    ))
    return {'author': author_s, 'posts': posts, 'like_total': int(totals.get(want, 0))}


def _stored_panel_accepted(panel_id: str) -> bool:
    """Hide a stored crop that the current Used Formation / Sortie check would reject."""
    safe = re.sub(r'[^a-zA-Z0-9]', '', str(panel_id or ''))
    if not safe:
        return False
    with _PANEL_ACCEPT_LOCK:
        hit = _PANEL_ACCEPT_CACHE.get(safe)
    if hit is not None:
        return hit
    raw = read_panel_bytes(safe)
    if not raw:
        # Keep the post visible if the bytes are temporarily unavailable.
        return True
    try:
        ok = _normalize_panel_bytes(raw)[0] is not None
    except Exception:
        ok = True
    with _PANEL_ACCEPT_LOCK:
        if len(_PANEL_ACCEPT_CACHE) > 400:
            _PANEL_ACCEPT_CACHE.clear()
        _PANEL_ACCEPT_CACHE[safe] = ok
    return ok


def list_teams(stage_id: str, lc: str, ip: Optional[str] = None) -> List[Dict[str, Any]]:
    stage_id = _nid(stage_id)
    data = _load_teams()
    rows = [
        row for row in (data.get('teams') or {}).values()
        if isinstance(row, dict)
        and _nid(row.get('stage_id')) == stage_id
        and _row_panel_ids(row)
        and _row_panels_accepted(row)
    ]
    rows.sort(key=lambda r: (_like_count(r), str(r.get('created_at') or '')), reverse=True)
    found = find_stage(lc, stage_id)
    diff_id = _nid(((found or {}).get('difficulty') or {}).get('id'))
    counts = _author_diff_counts(lc, data)
    totals = _author_like_totals(data)
    out = []
    for row in rows[:_MAX_TEAMS_PER_STAGE]:
        item = public_team(row, lc)
        item['author_diff_count'] = counts.get((_author_key(row.get('author')), diff_id), 0)
        _stamp_likes(item, row, ip, totals)
        out.append(item)
    return out


def _payload_has_upload(payload) -> bool:
    if isinstance(payload, dict):
        for key, val in payload.items():
            lk = str(key).lower()
            if any(tok in lk for tok in ('image', 'screenshot', 'file', 'upload', 'photo', 'blob')):
                return True
            if _payload_has_upload(val):
                return True
        return False
    if isinstance(payload, list):
        return any(_payload_has_upload(item) for item in payload)
    return False


def _prepare_team(payload, lc: str) -> Tuple[Optional[Dict[str, Any]], Optional[str], int]:
    if not isinstance(payload, dict):
        return None, 'invalid', 400
    stage_id = _nid(payload.get('stage_id'))
    found = find_stage(lc, stage_id)
    if not found:
        return None, 'unknown_stage', 404
    stage = found['stage']
    # HQ wave ids resolve to the HQ card id.
    stage_id = stage.get('id') or stage_id
    author = _clean_text(payload.get('author'), 24)
    if not _AUTHOR_RE.match(author):
        return None, 'author_required', 400
    note = _clean_note(payload.get('note'))
    squad_n = ggen_safe_int(stage.get('sortie_count'), 5) or 5
    squad2_n = ggen_safe_int(stage.get('squad2_count'), 0)

    def read_squad(key, cap):
        raw = payload.get(key) or []
        if not isinstance(raw, list):
            return None
        out = []
        for item in raw[:cap]:
            pair = _slot_pair(item)
            if not pair:
                continue
            if pair['unit_id'] and not _entity_ok('unit', pair['unit_id']):
                return None
            if pair['character_id'] and not _entity_ok('character', pair['character_id']):
                return None
            if not pair['unit_id']:
                return None
            out.append(pair)
        return out

    squad1 = read_squad('squad1', squad_n)
    if squad1 is None or not squad1:
        return None, 'squad_required', 400
    squad2 = []
    outpost_supps: List[Dict[str, Any]] = []
    main_supps: List[Dict[str, Any]] = []
    sub_supps: List[Dict[str, Any]] = []
    reserves = []
    if stage.get('kind') == 'hq':
        squad2 = read_squad('squad2', squad2_n or squad_n)
        if squad2 is None or not squad2:
            return None, 'squad_required', 400
        main_supps = _supp_list(payload.get('main_supporters'), 2)
        sub_supps = _supp_list(payload.get('sub_supporters'), 2)
        for item in main_supps + sub_supps:
            if not _entity_ok('supporter', item.get('id')):
                return None, 'unknown_supporter', 400
        reserves = read_squad('reserves', 5) or []
        if reserves is None:
            return None, 'invalid', 400
    else:
        # Base Domination uses the standard squad supporter (one per squad).
        raw_supps = payload.get('supporters')
        if raw_supps is None:
            raw_supps = payload.get('main_supporters')
        outpost_supps = _supp_list(raw_supps, 1)
        for item in outpost_supps:
            if not _entity_ok('supporter', item.get('id')):
                return None, 'unknown_supporter', 400

    return {
        'stage_id': stage_id,
        'author': author,
        'note': note,
        'medals': 3,
        'squad1': squad1,
        'squad2': squad2,
        'supporters': outpost_supps,
        'main_supporters': main_supps,
        'sub_supporters': sub_supps,
        'reserves': reserves,
    }, None, 200


def _store_prepared(rows: List[Dict[str, Any]], *, ip: Optional[str], author_token: str = '') -> Tuple[Optional[List[Dict[str, Any]]], Optional[str], int]:
    rate_key = _ip_hash(ip)
    today = datetime.now(timezone.utc).strftime('%Y-%m-%d')
    saved: List[Dict[str, Any]] = []
    issued_author_token = ''
    with _TEAMS_LOCK:
        data = _load_teams()
        stamps = data.get('by_ip', {}).get(rate_key) or []
        today_n = sum(1 for s in stamps if str(s).startswith(today))
        if today_n >= _MAX_POSTS_PER_IP_DAY:
            return None, 'rate_limited', 429
        claims = data.setdefault('name_claims', {})
        offered = str(author_token or '').strip()
        ip_key = _usable_ip_key(ip)
        pending_claims = []
        for prepared in rows:
            key = _author_key(prepared.get('author'))
            stored = str(claims.get(key) or '')
            name_used = any(
                isinstance(row, dict) and _author_key(row.get('author')) == key
                for row in (data.get('teams') or {}).values()
            )
            known_ips = _author_ip_keys(data, key)
            same_ip = bool(ip_key and ip_key in known_ips)
            token_ok = bool(stored and _author_token_ok(stored, offered))
            owner = False
            if stored:
                # Same browser token, or the same IP as an earlier owner post.
                # Posts from before IP recording can still be claimed by posting the same name.
                if token_ok:
                    owner = True
                    issued_author_token = offered
                elif same_ip:
                    owner = True
                elif not known_ips:
                    owner = True
                    if not issued_author_token:
                        issued_author_token = secrets.token_urlsafe(24)
                    pending_claims.append(key)
                elif _name_lock_enforced():
                    return None, 'name_taken', 409
            elif name_used:
                # Older posts have no claim. The first matching follow-up claims the name.
                # A different IP can still post while the lock is open, without taking the claim.
                if known_ips and not same_ip:
                    if _name_lock_enforced():
                        return None, 'name_taken', 409
                else:
                    owner = True
                    if not issued_author_token:
                        issued_author_token = secrets.token_urlsafe(24)
                    pending_claims.append(key)
            else:
                owner = True
                if not issued_author_token:
                    issued_author_token = offered if offered and len(offered) <= 80 else secrets.token_urlsafe(24)
                pending_claims.append(key)
            prepared['name_owner'] = owner
        for key in pending_claims:
            claims[key] = _author_token_hash(issued_author_token)
        now = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        evicted = []
        for prepared in rows:
            stage_id = prepared['stage_id']
            stage_rows = [
                row for row in (data.get('teams') or {}).values()
                if isinstance(row, dict) and _nid(row.get('stage_id')) == stage_id
            ]
            if len(stage_rows) >= _MAX_TEAMS_PER_STAGE:
                stage_rows.sort(key=lambda r: str(r.get('created_at') or ''))
                oldest = stage_rows[0]
                old_id = str(oldest.get('id') or '')
                data['teams'].pop(old_id, None)
                if old_id:
                    data.setdefault('removed', {})[old_id] = now
                    evicted.extend(_row_panel_ids(oldest) or [old_id])
                for old_panel in (_row_panel_ids(oldest) or [oldest.get('id')]):
                    _delete_panel_file(old_panel)
            tid = hashlib.sha256(f"{stage_id}|{prepared['author']}|{time.time_ns()}|{len(saved)}".encode('utf-8')).hexdigest()[:16]
            row = dict(prepared)
            row['id'] = tid
            row['created_at'] = now
            row.pop('_author_token', None)
            row.pop('author_token', None)
            if ip_key:
                row['ip_hash'] = ip_key
            row['name_owner'] = bool(prepared.get('name_owner'))
            data['teams'][tid] = row
            saved.append(row)
        _release_unused_name_claims(data)
        if saved and issued_author_token:
            saved[0] = dict(saved[0])
            saved[0]['_author_token'] = issued_author_token
        stamps = list(stamps) + [today + 'T00:00:00Z']
        data.setdefault('by_ip', {})[rate_key] = stamps[-40:]
        if not _save_teams(data, sync_github=True):
            return None, 'save_failed', 500
    for panel_id in evicted:
        if panel_id and _github_config() and _github_sync_mode() != 'off':
            _github_delete_file(_panel_github_path(panel_id), f'chore: drop domination panel {panel_id}')
    return saved, None, 200


def _delete_panel_file(panel_id) -> None:
    path = _panel_path(panel_id)
    try:
        if path and os.path.isfile(path):
            os.remove(path)
    except OSError:
        pass


def _panel_dark_fraction(im, y0: int, y1: int) -> float:
    w, h = im.size
    y0 = max(0, min(h, y0))
    y1 = max(y0 + 1, min(h, y1))
    dark = 0
    total = 0
    px = im.load()
    step_x = max(1, w // 80)
    step_y = max(1, (y1 - y0) // 48)
    y = y0
    while y < y1:
        x = 0
        while x < w:
            r, g, b = px[x, y][:3]
            if (0.2126 * r + 0.7152 * g + 0.0722 * b) < 48:
                dark += 1
            total += 1
            x += step_x
        y += step_y
    return dark / float(total or 1)


def _amber(px) -> bool:
    r, g, b = px[:3]
    return r > 130 and g > 80 and b < 120 and r >= g - 10 and r > b + 35


def _border_xs(im, y: int) -> List[int]:
    w, h = im.size
    px = im.load()
    xs: List[int] = []
    x = 1
    while x < w - 1:
        if _amber(px[x, y]):
            ok = 0
            for yy in range(max(0, y - 6), min(h, y + 7)):
                if _amber(px[x, yy]):
                    ok += 1
            if ok >= 6:
                xs.append(x)
                x += 3
                continue
        x += 1
    clusters: List[List[int]] = []
    for cx in xs:
        if not clusters or cx - clusters[-1][-1] > 8:
            clusters.append([cx])
        else:
            clusters[-1].append(cx)
    return [sum(c) // len(c) for c in clusters]


def _card_columns(im) -> List[float]:
    w, h = im.size
    votes: Dict[int, List[int]] = {}
    for yf in (0.22, 0.26, 0.30, 0.34, 0.38, 0.42):
        y = min(h - 2, max(1, int(h * yf)))
        for x in _border_xs(im, y):
            votes.setdefault(int(round(x / 6.0)), []).append(x)
    xs = sorted(sum(v) / len(v) for v in votes.values() if len(v) >= 2)
    best: List[float] = []
    for i in range(len(xs)):
        for j in range(i + 1, len(xs)):
            gap = xs[j] - xs[i]
            if gap < w * 0.08 or gap > w * 0.28:
                continue
            run = [xs[i], xs[j]]
            expect = xs[j] + gap
            for x in xs[j + 1:]:
                if abs(x - expect) <= gap * 0.22:
                    run.append(x)
                    expect = x + gap
                elif x > expect + gap * 0.22:
                    break
            if len(run) > len(best):
                best = run
    return best


def _amber_column_clusters(col: List[int], need: int, gap: int = 6) -> List[List[int]]:
    clusters: List[List[int]] = []
    for x, n in enumerate(col):
        if n < need:
            continue
        if not clusters or x - clusters[-1][-1] > gap:
            clusters.append([x])
        else:
            clusters[-1].append(x)
    return clusters


def _yellow_frame(im):
    """Find the yellow formation box. Pair tall amber sides instead of using the first and last amber column.

    A red planet or other stage art on the left edge can look amber. Using the outermost
    amber columns then stretches the box across the whole screenshot and the row check fails.
    """
    w, h = im.size
    px = im.load()
    col = [0] * w
    for y in range(h):
        for x in range(w):
            if _amber(px[x, y]):
                col[x] += 1
    need = max(36, int(round(h * 0.42)))
    clusters = _amber_column_clusters(col, need)
    if len(clusters) < 2:
        return None
    wide = (w / float(h or 1)) > 1.55
    min_span = int(round(w * 0.22))
    max_span = int(round(w * 0.58)) if wide else w
    best = None
    best_score = -1.0
    for i, left_c in enumerate(clusters):
        left = left_c[0]
        if wide and left < w * 0.35:
            continue
        for right_c in clusters[i + 1:]:
            right = right_c[-1]
            span = right - left
            if span < min_span or span > max_span:
                continue
            row_need = max(24, int(round(span * 0.45)))
            top = -1
            bot = -1
            for y in range(h):
                n = 0
                for x in range(left, right + 1):
                    if _amber(px[x, y]):
                        n += 1
                if n < row_need:
                    continue
                if top < 0:
                    top = y
                bot = y
            if top < 0 or bot - top < int(round(h * 0.42)):
                continue
            score = float((bot - top) * span)
            if wide:
                score += float(left)
            if score > best_score:
                best_score = score
                best = (left, top, right, bot)
    return best


def _panel_looks_framed_sortie(im) -> bool:
    """A Sortie crop keeps the yellow formation frame, including mixed card borders."""
    try:
        rgb = im.convert('RGB')
    except Exception:
        return False
    w, h = rgb.size
    if w < 160 or h < 180:
        return False
    frame = _yellow_frame(rgb)
    if not frame:
        return False
    left, top, right, bot = frame
    if left > 8 or top > 8 or (w - 1 - right) > 8 or (h - 1 - bot) > 8:
        return False
    return _panel_dark_fraction(rgb, top + 4, max(top + 5, bot - 4)) < 0.28


def _lum_rgb(px) -> float:
    r, g, b = px[:3]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _edge_peaks(im) -> List[int]:
    w, h = im.size
    px = im.load()
    y0, y1 = int(h * 0.16), int(h * 0.46)
    scores = [0.0] * w
    for x in range(2, w - 2):
        s = 0.0
        for y in range(y0, y1):
            s += abs(_lum_rgb(px[x + 1, y]) - _lum_rgb(px[x - 1, y]))
        scores[x] = s
    thresh = (y1 - y0) * 36
    peaks: List[int] = []
    for x in range(2, w - 3):
        if scores[x] < thresh:
            continue
        if scores[x] >= scores[x - 1] and scores[x] >= scores[x + 1]:
            if not peaks or x - peaks[-1] > 8:
                peaks.append(x)
            elif scores[x] > scores[peaks[-1]]:
                peaks[-1] = x
            elif x - peaks[-1] > 4 and scores[x] >= scores[peaks[-1]] * 0.98:
                peaks.append(x)
    return peaks


def _card_portrait(im, x: int, gap: float) -> bool:
    w, h = im.size
    px = im.load()
    x0 = min(w - 2, x + 6)
    x1 = min(w - 1, x + int(round(gap * 0.72)))
    if x1 <= x0 + 4:
        return False
    y0, y1 = int(h * 0.20), int(h * 0.42)
    bright = 0
    total = 0
    sat = 0
    for y in range(y0, y1, 2):
        for xx in range(x0, x1, 2):
            r, g, b = px[xx, y][:3]
            if _lum_rgb((r, g, b)) > 60:
                bright += 1
            sat += max(r, g, b) - min(r, g, b)
            total += 1
    return total > 0 and (bright / float(total)) > 0.35 and (sat / float(total)) > 18


def _region_portrait_detail(im, x0: int, y0: int, x1: int, y1: int) -> bool:
    """Bright, saturated, and not a flat fill. Used for Sortie card and supporter crops."""
    w, h = im.size
    px = im.load()
    x0 = max(0, min(w - 2, x0))
    x1 = max(x0 + 2, min(w, x1))
    y0 = max(0, min(h - 2, y0))
    y1 = max(y0 + 2, min(h, y1))
    bright = 0
    sat = 0
    edge = 0.0
    total = 0
    for y in range(y0, y1, 2):
        for x in range(x0, x1, 2):
            r, g, b = px[x, y][:3]
            lum = _lum_rgb((r, g, b))
            if lum > 60:
                bright += 1
            sat += max(r, g, b) - min(r, g, b)
            if x + 2 < x1:
                edge += abs(lum - _lum_rgb(px[x + 2, y][:3]))
            total += 1
    if total <= 0:
        return False
    return (bright / float(total)) > 0.35 and (sat / float(total)) > 18 and (edge / float(total)) > 4


def _panel_looks_sortie_crop(im) -> bool:
    """Already-cropped Sortie panel: five unit portraits and a supporter, no yellow guide required."""
    try:
        rgb = im.convert('RGB')
    except Exception:
        return False
    w, h = rgb.size
    if w < 160 or h < 180:
        return False
    ratio = w / float(h or 1)
    if ratio < 0.7 or ratio > 1.45:
        return False
    for i in range(5):
        x0 = int(w * (0.03 + i * 0.19))
        x1 = int(w * (0.03 + i * 0.19 + 0.16))
        if not _region_portrait_detail(rgb, x0, int(h * 0.16), x1, int(h * 0.46)):
            return False
    return _region_portrait_detail(rgb, int(w * 0.04), int(h * 0.62), int(w * 0.28), int(h * 0.90))


def _sortie_card_columns(im) -> Optional[List[int]]:
    w, h = im.size
    peaks = _edge_peaks(im)
    wide = (w / float(h or 1)) > 1.55
    gap_lo = w * 0.072 if wide else w * 0.16
    gap_hi = w * 0.092 if wide else w * 0.22
    best: Optional[List[int]] = None
    for i, start in enumerate(peaks):
        if wide and start < w * 0.42:
            continue
        run = [start]
        gap = 0.0
        for nxt in peaks[i + 1:]:
            if len(run) == 1:
                if nxt - start < gap_lo or nxt - start > gap_hi:
                    continue
                run.append(nxt)
                gap = float(nxt - start)
                continue
            expect = run[-1] + gap
            if abs(nxt - expect) <= gap * 0.08:
                run.append(nxt)
            elif nxt > expect + gap * 0.08:
                break
            if len(run) == 5:
                break
        if len(run) < 5:
            continue
        gap = (run[4] - run[0]) / 4.0
        if not all(_card_portrait(im, x, gap) for x in run):
            continue
        extra = any(
            abs(p - (run[4] + gap)) <= gap * 0.08 and _card_portrait(im, p, gap)
            or abs(p - (run[0] - gap)) <= gap * 0.08 and _card_portrait(im, p, gap)
            for p in peaks
        )
        if extra:
            continue
        if best is None or run[0] < best[0]:
            best = run
    if best:
        return best
    return _recover_sortie_card_columns(im)


def _edge_score_pack(im):
    w, h = im.size
    px = im.load()
    y0, y1 = int(h * 0.16), int(h * 0.46)
    scores = [0.0] * w
    for x in range(2, w - 2):
        s = 0.0
        for y in range(y0, y1):
            s += abs(_lum_rgb(px[x + 1, y]) - _lum_rgb(px[x - 1, y]))
        scores[x] = s
    return scores, (y1 - y0) * 36


def _snap_edge(scores, thresh: float, expect: float, tol: float) -> int:
    w = len(scores)
    lo = max(2, int(round(expect - tol)))
    hi = min(w - 3, int(round(expect + tol)))
    best = -1
    best_s = thresh
    for x in range(lo, hi + 1):
        if scores[x] >= scores[x - 1] and scores[x] >= scores[x + 1] and scores[x] > best_s:
            best = x
            best_s = scores[x]
    return best


def _recover_sortie_card_columns(im) -> Optional[List[int]]:
    """When a nearby stronger edge stole a card border, snap back to the expected column."""
    w, h = im.size
    scores, thresh = _edge_score_pack(im)
    peaks = _edge_peaks(im)
    wide = (w / float(h or 1)) > 1.55
    gap_lo = w * 0.072 if wide else w * 0.16
    gap_hi = w * 0.092 if wide else w * 0.22
    best: Optional[List[int]] = None
    for i, start in enumerate(peaks):
        if wide and start < w * 0.42:
            continue
        for nxt in peaks[i + 1:]:
            gap = float(nxt - start)
            if gap < gap_lo or gap > gap_hi:
                continue
            run = [start, nxt]
            tol = max(6.0, gap * 0.10)
            for step in range(2, 5):
                hit = _snap_edge(scores, thresh * 0.72, start + step * gap, tol)
                if hit < 0:
                    break
                run.append(hit)
            if len(run) < 5:
                continue
            gap = (run[4] - run[0]) / 4.0
            if run[4] + gap * 0.86 > w:
                continue
            if w - (run[4] + gap * 0.92) > max(18.0, gap * 0.28):
                continue
            if not all(_card_portrait(im, x, gap) for x in run):
                continue
            extra_r = _snap_edge(scores, thresh * 0.72, run[4] + gap, tol)
            extra_l = _snap_edge(scores, thresh * 0.72, run[0] - gap, tol)
            if extra_r >= 0 and _card_portrait(im, extra_r, gap):
                continue
            if extra_l >= 0 and _card_portrait(im, extra_l, gap):
                continue
            if best is None or run[0] < best[0]:
                best = run
            break
    return best


def _panel_looks_card_sortie(im) -> bool:
    """Unframed Sortie crop: five unit cards, mixed borders, supporter underneath."""
    try:
        rgb = im.convert('RGB')
    except Exception:
        return False
    w, h = rgb.size
    if w < 160 or h < 180:
        return False
    ratio = w / float(h or 1)
    if ratio < 0.45 or ratio > 1.45:
        return False
    cols = _sortie_card_columns(rgb)
    if not cols:
        return False
    gap = (cols[4] - cols[0]) / 4.0
    if cols[0] < 2 or cols[4] + gap * 0.86 > w:
        return False
    if w - (cols[4] + gap * 0.92) > max(18.0, gap * 0.28):
        return False
    px = rgb.load()
    bright = 0
    total = 0
    x0, x1 = int(w * 0.04), int(w * 0.30)
    y0, y1 = int(h * 0.62), int(h * 0.92)
    for y in range(y0, y1, 2):
        for x in range(x0, x1, 2):
            if _lum_rgb(px[x, y]) > 70:
                bright += 1
            total += 1
    return total > 0 and (bright / float(total)) > 0.18


def _panel_looks_bright_formation(im) -> bool:
    """Confirmed Sortie crop: bright unit cards and a supporter, independent of card-border color."""
    try:
        rgb = im.convert('RGB')
    except Exception:
        return False
    w, h = rgb.size
    if w < 160 or h < 180:
        return False
    ratio = w / float(h or 1)
    if ratio < 0.45 or ratio > 1.45:
        return False
    px = rgb.load()
    bright = 0
    sat = 0
    total = 0
    for y in range(int(h * 0.18), int(h * 0.48), 2):
        for x in range(int(w * 0.06), int(w * 0.94), 2):
            r, g, b = px[x, y][:3]
            if _lum_rgb((r, g, b)) > 60:
                bright += 1
            sat += max(r, g, b) - min(r, g, b)
            total += 1
    if total <= 0 or (bright / float(total)) < 0.35 or (sat / float(total)) < 18:
        return False
    bright = 0
    total = 0
    for y in range(int(h * 0.62), int(h * 0.92), 2):
        for x in range(int(w * 0.04), int(w * 0.30), 2):
            if _lum_rgb(px[x, y]) > 70:
                bright += 1
            total += 1
    return total > 0 and (bright / float(total)) > 0.18


def _panel_looks_complete_sortie(im) -> bool:
    """Sortie crop must show five unit cards and the supporter, not a cut-off edge."""
    try:
        rgb = im.convert('RGB')
    except Exception:
        return False
    if _panel_looks_framed_sortie(rgb):
        return True
    if _panel_looks_card_sortie(rgb):
        return True
    w, h = rgb.size
    if w < 160 or h < 180:
        return False
    cols = [c for c in _card_columns(rgb) if 4 <= c <= (w - 5)]
    if len(cols) < 5:
        cols = _card_columns(rgb)
    if len(cols) < 5:
        return False
    gap = (cols[-1] - cols[0]) / float(len(cols) - 1)
    card_w = gap * 0.92
    if cols[0] < 4 or cols[-1] + card_w > w - 2:
        return False
    px = rgb.load()
    sx0 = w
    sy1 = -1
    x0 = 4 if _amber(px[0, min(h - 1, int(h * 0.7))]) else 0
    y1 = h - 3 if _amber(px[min(w - 1, int(w * 0.5)), h - 1]) else h - 1
    for y in range(int(h * 0.58), y1, 2):
        for x in range(x0, int(w * 0.62), 2):
            if not _amber(px[x, y]):
                continue
            if x < sx0:
                sx0 = x
            if y > sy1:
                sy1 = y
    return sx0 > 1 and sy1 >= 0 and sy1 < h - 2


def _panel_looks_used_formation(im) -> bool:
    """Used Formation panels are dark UI. Sortie setup screens are bright unit cards."""
    try:
        rgb = im.convert('RGB')
    except Exception:
        return False
    w, h = rgb.size
    if w < 8 or h < 8:
        return False
    dark = _panel_dark_fraction(rgb, 0, h)
    low = _panel_dark_fraction(rgb, h // 2, h)
    mid = _panel_dark_fraction(rgb, int(h * 0.22), int(h * 0.54))
    return dark >= 0.28 and low >= 0.32 and mid >= 0.22


_SORTIE_FRAME_W = 1024
_SORTIE_FRAME_H = 471
_SORTIE_CROP = (528, 62, 419, 327)


def _standard_sortie_crop(im):
    """Full Sortie screens share one frame. Crop the formation box; yellow markup is not required."""
    try:
        rgb = im.convert('RGB')
    except Exception:
        return None
    w, h = rgb.size
    if w < 640 or h < 280:
        return None
    aspect = w / float(h or 1)
    target = _SORTIE_FRAME_W / float(_SORTIE_FRAME_H)
    if abs(aspect - target) > 0.02:
        return None
    if not _sortie_card_columns(rgb):
        return None
    if w == _SORTIE_FRAME_W and h == _SORTIE_FRAME_H:
        x, y, cw, ch = _SORTIE_CROP
    else:
        sx = w / float(_SORTIE_FRAME_W)
        sy = h / float(_SORTIE_FRAME_H)
        x = int(round(_SORTIE_CROP[0] * sx))
        y = int(round(_SORTIE_CROP[1] * sy))
        cw = int(round(_SORTIE_CROP[2] * sx))
        ch = int(round(_SORTIE_CROP[3] * sy))
    if x < 0 or y < 0 or x + cw > w or y + ch > h:
        return None
    return rgb.crop((x, y, x + cw, y + ch))


def _yellow_sortie_crop(im):
    """Crop the drawn yellow formation box on a full Sortie screen."""
    try:
        rgb = im.convert('RGB')
    except Exception:
        return None
    w, h = rgb.size
    if w < 640 or h < 280:
        return None
    if (w / float(h or 1)) <= 1.55:
        return None
    frame = _yellow_frame(rgb)
    if not frame:
        return None
    left, top, right, bot = frame
    if left < w * 0.35:
        return None
    pad = 2
    x = max(0, left - pad)
    y = max(0, top - pad)
    cw = min(w, right + pad + 1) - x
    ch = min(h, bot + pad + 1) - y
    if cw < 160 or ch < 180:
        return None
    ratio = cw / float(ch or 1)
    if ratio < 0.45 or ratio > 1.45:
        return None
    return rgb.crop((x, y, x + cw, y + ch))


def _vertical_edge_scores(im) -> List[float]:
    w, h = im.size
    px = im.load()
    y0, y1 = int(h * 0.08), int(h * 0.92)
    scores = [0.0] * w
    for x in range(1, w - 1):
        s = 0.0
        for y in range(y0, y1):
            s += abs(_lum_rgb(px[x + 1, y][:3]) - _lum_rgb(px[x - 1, y][:3]))
        scores[x] = s
    return scores


def _horizontal_edge_scores(im, x0: int, x1: int) -> List[float]:
    w, h = im.size
    px = im.load()
    scores = [0.0] * h
    x0 = max(0, x0)
    x1 = min(w, max(x0 + 1, x1))
    for y in range(1, h - 1):
        s = 0.0
        for x in range(x0, x1):
            s += abs(_lum_rgb(px[x, y + 1][:3]) - _lum_rgb(px[x, y - 1][:3]))
        scores[y] = s
    return scores


def _best_score_index(scores: List[float], start: int, end: int) -> int:
    best = start
    for i in range(start, end + 1):
        if scores[i] > scores[best]:
            best = i
    return best


def _first_strong_index(scores: List[float], start: int, end: int, frac: float) -> int:
    best = _best_score_index(scores, start, end)
    need = scores[best] * frac
    for i in range(start, end + 1):
        if scores[i] >= need:
            return i
    return best


def _last_strong_index(scores: List[float], start: int, end: int, frac: float) -> int:
    best = _best_score_index(scores, start, end)
    need = scores[best] * frac
    for i in range(end, start - 1, -1):
        if scores[i] >= need:
            return i
    return best


def _used_formation_crop(im):
    """Crop the dark Used Formation panel from a full stage screenshot."""
    try:
        rgb = im.convert('RGB')
    except Exception:
        return None
    w, h = rgb.size
    if w < 640 or h < 280:
        return None
    if (w / float(h or 1)) <= 1.55:
        return None
    vedges = _vertical_edge_scores(rgb)
    left = _best_score_index(vedges, int(w * 0.46), int(w * 0.74))
    right = _best_score_index(vedges, min(w - 3, left + int(w * 0.18)), w - 3)
    if right - left < w * 0.18:
        return None
    hedges = _horizontal_edge_scores(rgb, left + 4, max(left + 5, right - 4))
    top = _first_strong_index(hedges, int(h * 0.075), int(h * 0.28), 0.5)
    bot = _last_strong_index(hedges, int(h * 0.62), h - 3, 0.5)
    if bot - top < h * 0.42:
        return None
    hud_floor = int(h * 0.085)
    recovered_title = False
    if top > h * 0.13:
        top = max(hud_floor, top - int(round((right - left) * 0.13)))
        recovered_title = True
    grow_x = min(10, max(4, int(round((right - left) * 0.016))))
    grow_top = 2 if recovered_title else min(8, max(5, int(round((bot - top) * 0.016))))
    grow_bot = min(8, max(4, int(round((bot - top) * 0.012))))
    x = max(0, left - grow_x)
    y = max(0, top - grow_top)
    cw = min(w - x, (right - left) + grow_x * 2)
    ch = min(h - y, (bot - top) + grow_top + grow_bot)
    if cw < 160 or ch < 180:
        return None
    ratio = cw / float(ch or 1)
    if ratio < 0.45 or ratio > 1.45:
        return None
    crop = rgb.crop((x, y, x + cw, y + ch))
    if not _panel_looks_used_formation(crop):
        return None
    return crop


def _portrait_runs(im, y0f: float, y1f: float) -> List[Tuple[int, int]]:
    w, h = im.size
    px = im.load()
    y0 = int(h * y0f)
    y1 = int(h * y1f)
    min_w = max(18, int(w * 0.03))
    runs: List[Tuple[int, int]] = []
    start: Optional[int] = None
    for x in range(w):
        bright = 0
        sat = 0
        n = 0
        for y in range(y0, y1, 2):
            r, g, b = px[x, y][:3]
            if _lum_rgb((r, g, b)) > 60:
                bright += 1
            sat += max(r, g, b) - min(r, g, b)
            n += 1
        on = n > 0 and (bright / float(n)) > 0.35 and (sat / float(n)) > 18
        if on and start is None:
            start = x
        elif (not on) and start is not None:
            if x - start >= min_w:
                runs.append((start, x - 1))
            start = None
    if start is not None and (w - start) >= min_w:
        runs.append((start, w - 1))
    return runs


def _hq_card_runs(im) -> List[Tuple[int, int]]:
    w, _h = im.size
    cards = []
    for start, end in _portrait_runs(im, 0.36, 0.58):
        span = end - start + 1
        if w * 0.045 <= span <= w * 0.10:
            cards.append((start, end))
    return cards


def _bright_frac_box(im, x0: int, y0: int, x1: int, y1: int) -> float:
    px = im.load()
    bright = 0
    total = 0
    for y in range(y0, y1, 2):
        for x in range(x0, x1, 2):
            if _lum_rgb(px[x, y]) > 60:
                bright += 1
            total += 1
    return (bright / float(total)) if total else 0.0


def _panel_looks_hq_supporter(im) -> bool:
    """HQ Supporters tab: two main supporter cards, sub supporters, no five-unit row."""
    try:
        rgb = im.convert('RGB')
    except Exception:
        return False
    w, h = rgb.size
    if w < 160 or h < 180:
        return False
    ratio = w / float(h or 1)
    if ratio < 0.85 or ratio > 1.45:
        return False
    if not _region_portrait_detail(rgb, int(w * 0.04), int(h * 0.18), int(w * 0.28), int(h * 0.42)):
        return False
    if not _region_portrait_detail(rgb, int(w * 0.04), int(h * 0.42), int(w * 0.28), int(h * 0.66)):
        return False
    if not _region_portrait_detail(rgb, int(w * 0.04), int(h * 0.62), int(w * 0.30), int(h * 0.86)):
        return False
    return _bright_frac_box(rgb, int(w * 0.55), int(h * 0.20), int(w * 0.95), int(h * 0.50)) < 0.52


def _panel_looks_hq_reserve(im) -> bool:
    """HQ Reserve tab shows the full reserve row on one wide panel."""
    try:
        rgb = im.convert('RGB')
    except Exception:
        return False
    w, h = rgb.size
    if w < 280 or h < 160:
        return False
    ratio = w / float(h or 1)
    if ratio < 1.7 or ratio > 2.65:
        return False
    cards = _hq_card_runs(rgb)
    if not (len(cards) >= 8 and cards[0][0] < w * 0.12 and cards[-1][1] > w * 0.85):
        return False
    return _region_portrait_detail(rgb, int(w * 0.18), int(h * 0.38), int(w * 0.32), int(h * 0.62))


def _orange_frac_box(im, x0: int, y0: int, x1: int, y1: int) -> float:
    px = im.load()
    orange = 0
    total = 0
    for y in range(y0, y1, 2):
        for x in range(x0, x1, 2):
            r, g, b = px[x, y][:3]
            total += 1
            if r > 150 and 70 < g < 190 and b < 120 and r > g + 20 and r > b + 40:
                orange += 1
    return (orange / float(total)) if total else 0.0


def _panel_looks_hq_confirm(im) -> bool:
    """Full HQ pre-sortie confirm screen: both squads, supporters, reserves, no crop."""
    try:
        rgb = im.convert('RGB')
    except Exception:
        return False
    w, h = rgb.size
    if w < 560 or h < 300:
        return False
    ratio = w / float(h or 1)
    if ratio < 1.62 or ratio > 1.95:
        return False
    if _orange_frac_box(rgb, int(w * 0.74), int(h * 0.82), int(w * 0.98), int(h * 0.99)) < 0.18:
        return False
    if not _region_portrait_detail(rgb, int(w * 0.04), int(h * 0.20), int(w * 0.18), int(h * 0.42)):
        return False
    if not _region_portrait_detail(rgb, int(w * 0.22), int(h * 0.20), int(w * 0.38), int(h * 0.42)):
        return False
    if not _region_portrait_detail(rgb, int(w * 0.46), int(h * 0.22), int(w * 0.62), int(h * 0.38)):
        return False
    return _region_portrait_detail(rgb, int(w * 0.52), int(h * 0.42), int(w * 0.70), int(h * 0.62))


def _bytes_look_hq_confirm(raw: bytes) -> bool:
    if not raw:
        return False
    try:
        from PIL import Image
        import io
        im = Image.open(io.BytesIO(raw))
    except Exception:
        return False
    return _panel_looks_hq_confirm(im)


def _found_expert_hq(found: Optional[Dict[str, Any]]) -> bool:
    if not found:
        return False
    if str((found.get('stage') or {}).get('kind') or '') != 'hq':
        return False
    return str(((found.get('difficulty') or {}).get('code') or '')) == 'expert'


def _hq_reserve_crop(im):
    """Crop the HQ formation Reserve tab. One screen holds the whole reserve row."""
    try:
        rgb = im.convert('RGB')
    except Exception:
        return None
    w, h = rgb.size
    if w < 640 or h < 280 or (w / float(h or 1)) <= 1.55:
        return None
    cards = [run for run in _hq_card_runs(rgb) if run[0] >= w * 0.10]
    if len(cards) < 8 or cards[0][0] >= w * 0.32 or cards[-1][1] <= w * 0.82:
        return None
    left = max(0, cards[0][0] - max(6, int(round(w * 0.008))))
    right = min(w, max(cards[-1][1] + max(12, int(round(w * 0.016))), int(round(w * 0.98))))
    top = int(round(h * 0.09))
    bot = int(round(h * 0.89))
    if right - left < 280 or bot - top < 160:
        return None
    crop = rgb.crop((left, top, right, bot))
    if not _panel_looks_hq_reserve(crop):
        return None
    return crop


def _hq_supporter_crop(im):
    """Crop the HQ formation Supporters tab from a full boss formation screen."""
    try:
        rgb = im.convert('RGB')
    except Exception:
        return None
    w, h = rgb.size
    if w < 640 or h < 280 or (w / float(h or 1)) <= 1.55:
        return None
    x0 = int(round(w * 0.496))
    y0 = int(round(h * 0.091))
    x1 = int(round(w * 0.984))
    y1 = int(round(h * 0.868))
    if x1 - x0 < 160 or y1 - y0 < 180:
        return None
    crop = rgb.crop((x0, y0, x1, y1))
    if not _panel_looks_hq_supporter(crop):
        return None
    return crop


def _normalize_panel_bytes(raw: bytes) -> Tuple[Optional[bytes], Optional[str]]:
    if not raw or len(raw) > _MAX_PANEL_UPLOAD_BYTES:
        return None, 'panel_too_large'
    try:
        from PIL import Image
        import io
        im = Image.open(io.BytesIO(raw))
    except Exception:
        return None, 'panel_invalid'
    confirm = _panel_looks_hq_confirm(im)
    if confirm:
        try:
            if im.mode != 'RGB':
                im = im.convert('RGB')
        except Exception:
            return None, 'panel_invalid'
        if im.size[0] > 1024:
            nh = max(1, int(round(im.size[1] * 1024 / float(im.size[0]))))
            im = im.resize((1024, nh), Image.Resampling.LANCZOS)
    cropped = None if confirm else _standard_sortie_crop(im)
    from_sortie = cropped is not None
    if cropped is None and not confirm:
        cropped = _used_formation_crop(im)
    if cropped is None and not confirm:
        cropped = _yellow_sortie_crop(im)
        from_sortie = cropped is not None
    if cropped is None and not confirm:
        cropped = _hq_reserve_crop(im)
    if cropped is None and not confirm:
        cropped = _hq_supporter_crop(im)
    if cropped is not None:
        im = cropped
    w, h = im.size
    if w < 160 or h < 180 or w > 1400 or h > 1800 or (w * h) > _MAX_PANEL_PIXELS:
        return None, 'panel_invalid'
    ratio = w / float(h or 1)
    hq_reserve = _panel_looks_hq_reserve(im)
    if ratio < 0.45 or ratio > 2.65 or (ratio > 1.45 and not hq_reserve and not confirm):
        return None, 'panel_missing'
    try:
        im.load()
    except Exception:
        return None, 'panel_invalid'
    if (
        not confirm
        and not _panel_looks_used_formation(im)
        and not _panel_looks_complete_sortie(im)
        and not _panel_looks_sortie_crop(im)
        and not hq_reserve
        and not _panel_looks_hq_supporter(im)
    ):
        if not (from_sortie and _panel_looks_bright_formation(im)):
            return None, 'panel_missing'
    if im.mode not in ('RGB', 'RGBA'):
        im = im.convert('RGB')
    elif im.mode == 'RGBA':
        bg = Image.new('RGB', im.size, (8, 14, 28))
        bg.paste(im, mask=im.split()[-1])
        im = bg
    max_w = 1024 if confirm else 640
    if im.size[0] > max_w:
        nh = max(1, int(round(im.size[1] * max_w / float(im.size[0]))))
        im = im.resize((max_w, nh), Image.Resampling.LANCZOS)
    data = b''
    for quality in (74, 66, 58):
        out = io.BytesIO()
        im.save(out, format='WEBP', quality=quality, method=4)
        data = out.getvalue()
        if data and len(data) <= _MAX_PANEL_BYTES:
            return data, None
    return None, 'panel_too_large'


def _save_panel_file(panel_id: str, raw: bytes) -> bool:
    path = _panel_path(panel_id)
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + f'.tmp.{os.getpid()}.{time.time_ns()}'
        with open(tmp, 'wb') as f:
            f.write(raw)
        os.replace(tmp, path)
        return True
    except Exception as e:
        print(f'domination_panels: save failed: {e}')
        return False


def submit_panel(stage_id, author, raw: bytes, *, ip: Optional[str], lc: str, note: str = '', author_token: str = '') -> Tuple[Optional[Dict[str, Any]], Optional[str], int]:
    found = find_stage(lc, _nid(stage_id))
    if not found:
        return None, 'unknown_stage', 404
    kind = str((found.get('stage') or {}).get('kind') or '')
    expert_hq = _found_expert_hq(found)
    if kind == 'hq' and not expert_hq:
        return None, 'boss_panels_required', 400
    author_s = _clean_text(author, 24)
    if not _AUTHOR_RE.match(author_s):
        return None, 'author_required', 400
    if expert_hq and not _bytes_look_hq_confirm(raw or b''):
        return None, 'boss_panels_required', 400
    if kind != 'hq' and _bytes_look_hq_confirm(raw or b''):
        return None, 'panel_missing', 400
    with _PANEL_WORK_LOCK:
        panel, err = _normalize_panel_bytes(raw or b'')
    if err or not panel:
        return None, err or 'panel_invalid', 400
    if expert_hq and not _bytes_look_hq_confirm(panel):
        return None, 'panel_missing', 400
    delete_token = secrets.token_urlsafe(24)
    prepared = {
        'stage_id': found['stage'].get('id') or _nid(stage_id),
        'author': author_s,
        'note': _clean_note(note),
        'medals': 3,
        'squad1': [],
        'squad2': [],
        'supporters': [],
        'main_supporters': [],
        'sub_supporters': [],
        'reserves': [],
        'panel': '',
        'delete_hash': _delete_token_hash(delete_token),
    }
    saved, err, code = _store_prepared([prepared], ip=ip, author_token=author_token)
    if err or not saved:
        return None, err or 'save_failed', code
    row = saved[0]
    tid = str(row.get('id') or '')
    row['panel'] = tid
    if not _save_panel_file(tid, panel):
        return None, 'save_failed', 500
    with _TEAMS_LOCK:
        data = _load_teams(hydrate=False)
        if tid in (data.get('teams') or {}):
            data['teams'][tid]['panel'] = tid
            if not _save_teams(data, sync_github=True):
                return None, 'save_failed', 500
    if _github_config() and _github_sync_mode() != 'off':
        if not _github_put_bytes(_panel_github_path(tid), panel, f'chore: domination panel {tid}'):
            # Local file is saved. Production CDN needs the GitHub copy.
            if _on_railway():
                return None, 'save_failed', 500
    pub = public_team(row, lc)
    pub['delete_token'] = delete_token
    pub['author_token'] = str((saved[0] or {}).get('_author_token') or '')
    return pub, None, 200


def submit_boss_panels(stage_id, author, raws, *, ip: Optional[str], lc: str, note: str = '', author_token: str = '') -> Tuple[Optional[Dict[str, Any]], Optional[str], int]:
    found = find_stage(lc, _nid(stage_id))
    if not found:
        return None, 'unknown_stage', 404
    if str((found.get('stage') or {}).get('kind') or '') != 'hq':
        return None, 'panel_required', 400
    author_s = _clean_text(author, 24)
    if not _AUTHOR_RE.match(author_s):
        return None, 'author_required', 400
    if not isinstance(raws, (list, tuple)) or len(raws) != _BOSS_PANEL_COUNT:
        return None, 'boss_panels_required', 400
    panels = []
    with _PANEL_WORK_LOCK:
        for raw in raws:
            if _bytes_look_hq_confirm(raw or b''):
                return None, 'panel_missing', 400
            panel, err = _normalize_panel_bytes(raw or b'')
            if err or not panel:
                return None, err or 'panel_invalid', 400
            panels.append(panel)
    delete_token = secrets.token_urlsafe(24)
    prepared = {
        'stage_id': found['stage'].get('id') or _nid(stage_id),
        'author': author_s,
        'note': _clean_note(note),
        'medals': 3,
        'squad1': [],
        'squad2': [],
        'supporters': [],
        'main_supporters': [],
        'sub_supporters': [],
        'reserves': [],
        'panel': '',
        'panels': [],
        'delete_hash': _delete_token_hash(delete_token),
    }
    saved, err, code = _store_prepared([prepared], ip=ip, author_token=author_token)
    if err or not saved:
        return None, err or 'save_failed', code
    row = saved[0]
    tid = str(row.get('id') or '')
    panel_ids = [tid + str(i) for i in range(1, _BOSS_PANEL_COUNT + 1)]
    written = []
    for panel_id, panel in zip(panel_ids, panels):
        if not _save_panel_file(panel_id, panel):
            for done in written:
                _delete_panel_file(done)
            return None, 'save_failed', 500
        written.append(panel_id)
    with _TEAMS_LOCK:
        data = _load_teams(hydrate=False)
        if tid in (data.get('teams') or {}):
            data['teams'][tid]['panel'] = panel_ids[0]
            data['teams'][tid]['panels'] = list(panel_ids)
            if not _save_teams(data, sync_github=True):
                return None, 'save_failed', 500
    if _github_config() and _github_sync_mode() != 'off':
        for panel_id, panel in zip(panel_ids, panels):
            if not _github_put_bytes(_panel_github_path(panel_id), panel, f'chore: domination panel {panel_id}'):
                if _on_railway():
                    return None, 'save_failed', 500
    row['panel'] = panel_ids[0]
    row['panels'] = list(panel_ids)
    pub = public_team(row, lc)
    pub['delete_token'] = delete_token
    pub['author_token'] = str((saved[0] or {}).get('_author_token') or '')
    return pub, None, 200


def read_panel_bytes(panel_id: str) -> Optional[bytes]:
    path = _panel_path(panel_id)
    if os.path.isfile(path):
        try:
            with open(path, 'rb') as f:
                return f.read()
        except OSError:
            return None
    raw = _github_get_bytes(_panel_github_path(panel_id))
    if raw:
        _save_panel_file(panel_id, raw)
    return raw


def _admin_secret() -> str:
    return (
        os.environ.get('GGEN_DOMINATION_ADMIN_SECRET')
        or os.environ.get('GGEN_KOFI_NOTICE_SECRET')
        or os.environ.get('KOFI_PUBLISH_SECRET')
        or ''
    ).strip()


def admin_configured() -> bool:
    return bool(_admin_secret())


def admin_session_ok() -> bool:
    try:
        from flask import session
        return session.get('domination_admin_unlocked') is True
    except Exception:
        return False


def admin_unlock(password: str) -> bool:
    secret = _admin_secret()
    raw = str(password or '').strip()
    if not secret or not raw:
        return False
    try:
        import secrets
        ok = secrets.compare_digest(raw, secret)
    except Exception:
        ok = raw == secret
    if not ok:
        return False
    from flask import session
    session['domination_admin_unlocked'] = True
    return True


def remove_team(team_id: str) -> Tuple[bool, Optional[str], int]:
    safe = re.sub(r'[^a-zA-Z0-9]', '', str(team_id or ''))
    if not safe:
        return False, 'not_found', 404
    now = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    panel_ids = []
    with _TEAMS_LOCK:
        data = _load_teams()
        row = (data.get('teams') or {}).get(safe)
        if not isinstance(row, dict):
            return False, 'not_found', 404
        panel_ids = _row_panel_ids(row) or [str(row.get('panel') or safe)]
        previous = json.loads(json.dumps(data))
        data['teams'].pop(safe, None)
        data.setdefault('removed', {})[safe] = now
        _release_unused_name_claims(data)
        if not _save_teams(data, sync_github=False):
            return False, 'save_failed', 500
    for panel_id in panel_ids:
        _delete_panel_file(panel_id)
    if _github_config() and _github_sync_mode() != 'off':
        if not push_github_snapshot(reason='admin-remove', force=True):
            with _TEAMS_LOCK:
                _save_teams(previous, sync_github=False)
            for panel_id in panel_ids:
                if not panel_id:
                    continue
                raw = _github_get_bytes(_panel_github_path(panel_id))
                if raw:
                    _save_panel_file(panel_id, raw)
            return False, 'save_failed', 500
        pending = [panel_id for panel_id in panel_ids if panel_id]
        if pending:
            threading.Thread(
                target=_delete_github_panels,
                args=(pending,),
                daemon=True,
                name='domination-panel-gh-delete',
            ).start()
    return True, None, 200


def _delete_github_panels(panel_ids: List[str]) -> None:
    for panel_id in panel_ids:
        if panel_id:
            _github_delete_file(_panel_github_path(panel_id), f'chore: remove domination panel {panel_id}')


def _author_may_manage(data: Dict[str, Any], author: str, author_token: str, ip: Optional[str]) -> bool:
    key = _author_key(author)
    if not key:
        return False
    claims = data.get('name_claims') if isinstance(data.get('name_claims'), dict) else {}
    stored = str(claims.get(key) or '')
    if stored and _author_token_ok(stored, author_token):
        return True
    ip_key = _usable_ip_key(ip)
    return bool(ip_key and ip_key in _author_ip_keys(data, key))


def owned_team_ids(author: str, author_token: str, ip: Optional[str]) -> List[str]:
    key = _author_key(author)
    if not key:
        return []
    data = _load_teams()
    if not _author_may_manage(data, author, author_token, ip):
        return []
    ids = []
    for tid, row in (data.get('teams') or {}).items():
        if isinstance(row, dict) and _author_key(row.get('author')) == key:
            ids.append(str(row.get('id') or tid))
    return ids


def _team_edit_allowed(data: Dict[str, Any], row: Dict[str, Any], token: str, author_token: str, ip: Optional[str]) -> bool:
    raw_token = str(token or '').strip()
    stored = str(row.get('delete_hash') or '')
    if raw_token and stored and len(raw_token) <= 80:
        try:
            if secrets.compare_digest(_delete_token_hash(raw_token), stored):
                return True
        except Exception:
            pass
    if _author_may_manage(data, str(row.get('author') or ''), author_token, ip):
        return True
    ip_key = _usable_ip_key(ip)
    return bool(ip_key and ip_key == str(row.get('ip_hash') or ''))


def delete_own_team(team_id: str, token: str, ip: Optional[str], author_token: str = '') -> Tuple[bool, Optional[str], int]:
    safe = re.sub(r'[^a-zA-Z0-9]', '', str(team_id or ''))
    if not safe:
        return False, 'not_found', 404
    data = _load_teams()
    row = (data.get('teams') or {}).get(safe)
    if not isinstance(row, dict):
        return False, 'not_found', 404
    if not _team_edit_allowed(data, row, token, author_token, ip):
        return False, 'unauthorized', 403
    return remove_team(safe)


def update_own_note(team_id: str, note: str, token: str, ip: Optional[str], author_token: str = '', lc: str = 'EN') -> Tuple[Optional[Dict[str, Any]], Optional[str], int]:
    safe = re.sub(r'[^a-zA-Z0-9]', '', str(team_id or ''))
    if not safe:
        return None, 'not_found', 404
    cleaned = _clean_note(note)
    with _TEAMS_LOCK:
        data = _load_teams()
        row = (data.get('teams') or {}).get(safe)
        if not isinstance(row, dict):
            return None, 'not_found', 404
        if not _team_edit_allowed(data, row, token, author_token, ip):
            return None, 'unauthorized', 403
        row['note'] = cleaned
        if not _save_teams(data, sync_github=True):
            return None, 'save_failed', 500
        saved = dict(row)
    return public_team(saved, lc), None, 200


def owned_ids_for_payload(payload: Dict[str, Any], ip: Optional[str]) -> List[str]:
    authors = payload.get('authors') if isinstance(payload, dict) else None
    if isinstance(authors, list) and authors:
        ids: List[str] = []
        seen = set()
        for item in authors[:40]:
            if isinstance(item, dict):
                name = item.get('author') or ''
                token = item.get('author_token') or ''
            else:
                name = item
                token = ''
            for tid in owned_team_ids(str(name or ''), str(token or ''), ip):
                if tid and tid not in seen:
                    seen.add(tid)
                    ids.append(tid)
        return ids
    if not isinstance(payload, dict):
        return []
    return owned_team_ids(payload.get('author') or '', payload.get('author_token') or '', ip)


def submit_team(payload, *, ip: Optional[str], lc: str) -> Tuple[Optional[Dict[str, Any]], Optional[str], int]:
    return None, 'panel_required', 400


def submit_teams(payload, *, ip: Optional[str], lc: str) -> Tuple[Optional[List[Dict[str, Any]]], Optional[str], int]:
    return None, 'panel_required', 400


def seo_stage_share(stage_id, lc='EN'):
    """Public stage name and difficulty for a shared /domination/<id> URL."""
    sid = _nid(stage_id)
    if not sid or sid == '0':
        return None
    try:
        cat = build_catalog(lc)
    except Exception:
        return None
    for season in cat.get('seasons') or []:
        if not isinstance(season, dict):
            continue
        for diff in season.get('difficulties') or []:
            if not isinstance(diff, dict):
                continue
            diff_name = str(diff.get('name') or '').strip()
            for st in diff.get('stages') or []:
                if not isinstance(st, dict):
                    continue
                ids = {str(st.get('id') or '')}
                for wave in st.get('waves') or []:
                    if isinstance(wave, dict):
                        ids.add(str(wave.get('stage_id') or ''))
                if sid not in ids:
                    continue
                return {
                    'name': str(st.get('name') or '').strip(),
                    'difficulty': diff_name,
                    'mode': str(cat.get('mode_name') or '').strip(),
                    'season': str(season.get('name') or '').strip(),
                }
    return None


def register_domination(flask_app):
    from flask import jsonify, request

    @flask_app.route('/domination')
    @flask_app.route('/domination/<stage_id>')
    def domination_page(stage_id=None):
        return _app()._serve_index()

    @flask_app.route('/admin/domination')
    def domination_admin_page():
        from flask import make_response, render_template
        ggen = _app()
        resp = make_response(render_template(
            'admin_domination.html',
            image_cdn=getattr(ggen, 'IMAGE_CDN', '') or '',
            game_images_use_cdn=bool(getattr(ggen, 'GAME_IMAGES_USE_CDN', False)),
        ))
        resp.headers['Cache-Control'] = 'no-store'
        resp.headers['X-Robots-Tag'] = 'noindex, nofollow'
        return resp

    @flask_app.route('/api/domination')
    def api_domination_catalog():
        ggen = _app()
        try:
            lc = ggen.validate_lang_code(request.args.get('lang', ggen.DEFAULT_LANG))
            payload = dict(build_catalog(lc))
            payload['screenshot_counts'] = listed_screenshot_counts()
            payload = ggen.convert_image_urls(payload)
            resp = jsonify(payload)
            resp.headers['Cache-Control'] = 'private, max-age=15'
            return resp
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    @flask_app.route('/api/domination/rewards')
    def api_domination_rewards():
        ggen = _app()
        try:
            lc = ggen.validate_lang_code(request.args.get('lang', ggen.DEFAULT_LANG))
            payload = build_rewards(lc)
            resp = jsonify(payload)
            resp.headers['Cache-Control'] = 'private, max-age=120'
            return resp
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    @flask_app.route('/api/domination/stage/<stage_id>')
    def api_domination_stage(stage_id):
        ggen = _app()
        try:
            lc = ggen.validate_lang_code(request.args.get('lang', ggen.DEFAULT_LANG))
            found = find_stage(lc, stage_id)
            if not found:
                return jsonify({'error': 'not_found'}), 404
            found = dict(found)
            found['stage'] = _attach_stage_forces(dict(found.get('stage') or {}), lc)
            ip = None
            try:
                ip = ggen._bt_vote_request_ip()
            except Exception:
                ip = request.remote_addr
            found['teams'] = list_teams(found['stage']['id'], lc, ip=ip)
            found = ggen.convert_image_urls(found)
            resp = jsonify(found)
            resp.headers['Cache-Control'] = 'private, no-store'
            return resp
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    @flask_app.route('/api/domination/author')
    def api_domination_author():
        ggen = _app()
        try:
            lc = ggen.validate_lang_code(request.args.get('lang', ggen.DEFAULT_LANG))
            ip = None
            try:
                ip = ggen._bt_vote_request_ip()
            except Exception:
                ip = request.remote_addr
            payload = list_author_posts(request.args.get('name') or request.args.get('author') or '', lc, ip=ip)
            if payload is None:
                return jsonify({'error': 'author_required'}), 400
            payload = ggen.convert_image_urls(payload)
            resp = jsonify(payload)
            resp.headers['Cache-Control'] = 'private, no-store'
            return resp
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    @flask_app.route('/api/domination/panel/<panel_id>')
    def api_domination_panel(panel_id):
        from flask import redirect, send_file
        import io
        safe = re.sub(r'[^a-zA-Z0-9]', '', str(panel_id or ''))
        if not safe:
            return jsonify({'error': 'not_found'}), 404
        if _on_railway():
            return redirect(_panel_cdn_url(safe), code=302)
        raw = read_panel_bytes(safe)
        if not raw:
            return jsonify({'error': 'not_found'}), 404
        resp = send_file(io.BytesIO(raw), mimetype='image/webp', download_name=safe + '.webp')
        resp.headers['Cache-Control'] = 'private, max-age=120'
        return resp

    @flask_app.route('/api/domination/teams', methods=['POST'])
    def api_domination_teams_post():
        ggen = _app()
        try:
            lc = ggen.validate_lang_code(request.args.get('lang', ggen.DEFAULT_LANG))
            ip = None
            try:
                ip = ggen._bt_vote_request_ip()
            except Exception:
                ip = request.remote_addr
            boss_uploads = [request.files.get('panel_' + str(i)) for i in range(1, _BOSS_PANEL_COUNT + 1)]
            if any(boss_uploads):
                try:
                    declared = int(request.content_length or 0)
                except (TypeError, ValueError):
                    declared = 0
                if declared > _MAX_BOSS_UPLOAD_BYTES:
                    return jsonify({'error': 'panel_too_large'}), 413
                if not all(boss_uploads):
                    return jsonify({'error': 'boss_panels_required'}), 400
                raws = [upload.read(_MAX_PANEL_UPLOAD_BYTES + 1) for upload in boss_uploads]
                row, err, code = submit_boss_panels(
                    request.form.get('stage_id'),
                    request.form.get('author'),
                    raws,
                    note=request.form.get('note') or '',
                    ip=ip,
                    lc=lc,
                    author_token=request.form.get('author_token') or '',
                )
                if err:
                    return jsonify({'error': err}), code
                token = ''
                author_tok = ''
                if isinstance(row, dict):
                    token = str(row.pop('delete_token', '') or '')
                    author_tok = str(row.pop('author_token', '') or '')
                    row = ggen.convert_image_urls(row)
                return jsonify({'ok': True, 'team': row, 'delete_token': token, 'author_token': author_tok})
            upload = request.files.get('panel') or request.files.get('image')
            if upload is not None:
                try:
                    declared = int(request.content_length or 0)
                except (TypeError, ValueError):
                    declared = 0
                if declared > (_MAX_PANEL_UPLOAD_BYTES + 64_000):
                    return jsonify({'error': 'panel_too_large'}), 413
                raw = upload.read(_MAX_PANEL_UPLOAD_BYTES + 1)
                row, err, code = submit_panel(
                    request.form.get('stage_id'),
                    request.form.get('author'),
                    raw,
                    note=request.form.get('note') or '',
                    ip=ip,
                    lc=lc,
                    author_token=request.form.get('author_token') or '',
                )
                if err:
                    return jsonify({'error': err}), code
                token = ''
                author_tok = ''
                if isinstance(row, dict):
                    token = str(row.pop('delete_token', '') or '')
                    author_tok = str(row.pop('author_token', '') or '')
                    row = ggen.convert_image_urls(row)
                return jsonify({'ok': True, 'team': row, 'delete_token': token, 'author_token': author_tok})
            payload = request.get_json(silent=True) or {}
            if isinstance(payload, dict) and isinstance(payload.get('teams'), list):
                rows, err, code = submit_teams(payload, ip=ip, lc=lc)
                if err:
                    return jsonify({'error': err}), code
                rows = [ggen.convert_image_urls(row) for row in (rows or [])]
                return jsonify({'ok': True, 'teams': rows})
            row, err, code = submit_team(payload, ip=ip, lc=lc)
            if err:
                return jsonify({'error': err}), code
            row = ggen.convert_image_urls(row)
            return jsonify({'ok': True, 'team': row})
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    @flask_app.route('/api/domination/admin/status')
    def api_domination_admin_status():
        resp = jsonify({
            'configured': admin_configured(),
            'unlocked': admin_session_ok(),
        })
        resp.headers['Cache-Control'] = 'no-store'
        return resp

    @flask_app.route('/api/domination/admin/unlock', methods=['POST'])
    def api_domination_admin_unlock():
        if not admin_configured():
            return jsonify({'ok': False, 'error': 'not_configured'}), 503
        payload = request.get_json(silent=True) or {}
        if not admin_unlock(payload.get('password') or payload.get('secret') or ''):
            return jsonify({'ok': False, 'error': 'invalid_password'}), 403
        return jsonify({'ok': True})

    @flask_app.route('/api/domination/admin/remove', methods=['POST'])
    def api_domination_admin_remove():
        if not admin_session_ok():
            return jsonify({'error': 'unauthorized'}), 401
        payload = request.get_json(silent=True) or {}
        ok, err, code = remove_team(payload.get('id') or '')
        if not ok:
            return jsonify({'error': err or 'save_failed'}), code
        return jsonify({'ok': True})

    @flask_app.route('/api/domination/teams/like', methods=['POST'])
    def api_domination_teams_like():
        ggen = _app()
        try:
            lc = ggen.validate_lang_code(request.args.get('lang', ggen.DEFAULT_LANG))
            ip = None
            try:
                ip = ggen._bt_vote_request_ip()
            except Exception:
                ip = request.remote_addr
            payload = request.get_json(silent=True) or {}
            row, err, code = set_team_like(
                payload.get('id') or '',
                bool(payload.get('liked')),
                ip,
                lc=lc,
            )
            if err:
                return jsonify({'error': err}), code
            resp = jsonify({'ok': True, 'team': row})
            resp.headers['Cache-Control'] = 'private, no-store'
            return resp
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    @flask_app.route('/api/domination/teams/delete', methods=['POST'])
    def api_domination_teams_delete():
        ggen = _app()
        ip = None
        try:
            ip = ggen._bt_vote_request_ip()
        except Exception:
            ip = request.remote_addr
        payload = request.get_json(silent=True) or {}
        ok, err, code = delete_own_team(
            payload.get('id') or '',
            payload.get('token') or '',
            ip,
            author_token=payload.get('author_token') or '',
        )
        if not ok:
            return jsonify({'error': err or 'save_failed'}), code
        return jsonify({'ok': True})

    @flask_app.route('/api/domination/teams/note', methods=['POST'])
    def api_domination_teams_note():
        ggen = _app()
        try:
            lc = ggen.validate_lang_code(request.args.get('lang', ggen.DEFAULT_LANG))
            ip = None
            try:
                ip = ggen._bt_vote_request_ip()
            except Exception:
                ip = request.remote_addr
            payload = request.get_json(silent=True) or {}
            row, err, code = update_own_note(
                payload.get('id') or '',
                payload.get('note') or '',
                payload.get('token') or '',
                ip,
                author_token=payload.get('author_token') or '',
                lc=lc,
            )
            if err:
                return jsonify({'error': err}), code
            row = ggen.convert_image_urls(row)
            resp = jsonify({'ok': True, 'team': row})
            resp.headers['Cache-Control'] = 'private, no-store'
            return resp
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    @flask_app.route('/api/domination/author/owned', methods=['POST'])
    def api_domination_author_owned():
        ggen = _app()
        ip = None
        try:
            ip = ggen._bt_vote_request_ip()
        except Exception:
            ip = request.remote_addr
        payload = request.get_json(silent=True) or {}
        ids = owned_ids_for_payload(payload, ip)
        resp = jsonify({'ok': True, 'ids': ids})
        resp.headers['Cache-Control'] = 'private, no-store'
        return resp
