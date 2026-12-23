# -*- coding: utf-8 -*-
"""Domination catalog + named community teams.

Catalog comes from MasterData / LANG. Team posts store ids and a credit name only
(no screenshots). Durable store is GitHub branch ``banner-votes-data`` via
``GGEN_BANNER_VOTES_GITHUB_TOKEN``. Local ``data/persistent`` is an ephemeral cache.
Never probe a bare Railway ``/data`` volume path.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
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

_MAX_TEAMS_PER_STAGE = 40
_MAX_POSTS_PER_IP_DAY = 6
_AUTHOR_RE = re.compile(r"^[\w .'\-\u00C0-\u024F\u3040-\u30FF\u3400-\u9FFF\uAC00-\uD7AF]{2,24}$", re.UNICODE)
_NOTE_MAX = 240
_ID_RE = re.compile(r'^\d{6,20}$')

_HELP_MODE = 170200000001113011
_HELP_DIFF = 170300000001113011
_HELP_RULES = 170300000001113021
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
            'recommended_cp': ggen.get_ui_label(lc, 'stage_recommended_cp'),
            'applies_unit': ggen.get_ui_label(lc, 'restriction_applies_unit'),
            'unit': _browse_label(lc, 'unit'),
            'character': _browse_label(lc, 'character'),
            'supporter': _browse_label(lc, 'supporter'),
            **form,
            **(_FORMATION_LIST_LABELS.get(str(lc or 'EN').upper()) or _FORMATION_LIST_LABELS['EN']),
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


def _published_seed_path() -> str:
    return os.path.join(_APP_DIR, 'data', 'published', 'domination_teams_v1.json')


def _empty_teams() -> Dict[str, Any]:
    return {'v': 1, 'teams': {}, 'by_ip': {}}


def _normalize_teams(raw) -> Dict[str, Any]:
    data = _empty_teams()
    if not isinstance(raw, dict):
        return data
    teams = raw.get('teams') if isinstance(raw.get('teams'), dict) else {}
    by_ip = raw.get('by_ip') if isinstance(raw.get('by_ip'), dict) else {}
    clean = {}
    for tid, row in teams.items():
        if not isinstance(row, dict):
            continue
        clean[str(tid)] = row
    data['teams'] = clean
    data['by_ip'] = by_ip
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


def _merge_snaps(*snaps) -> Dict[str, Any]:
    merged = _empty_teams()
    for snap in snaps:
        norm = _normalize_teams(snap)
        merged['teams'].update(norm.get('teams') or {})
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
    }


def list_teams(stage_id: str, lc: str) -> List[Dict[str, Any]]:
    stage_id = _nid(stage_id)
    data = _load_teams()
    rows = [
        row for row in (data.get('teams') or {}).values()
        if isinstance(row, dict) and _nid(row.get('stage_id')) == stage_id
    ]
    rows.sort(key=lambda r: str(r.get('created_at') or ''), reverse=True)
    return [public_team(r, lc) for r in rows[:_MAX_TEAMS_PER_STAGE]]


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
    note = _clean_text(payload.get('note'), _NOTE_MAX)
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


def _store_prepared(rows: List[Dict[str, Any]], *, ip: Optional[str]) -> Tuple[Optional[List[Dict[str, Any]]], Optional[str], int]:
    ip_key = _ip_hash(ip)
    today = datetime.now(timezone.utc).strftime('%Y-%m-%d')
    saved: List[Dict[str, Any]] = []
    with _TEAMS_LOCK:
        data = _load_teams()
        stamps = data.get('by_ip', {}).get(ip_key) or []
        today_n = sum(1 for s in stamps if str(s).startswith(today))
        if today_n >= _MAX_POSTS_PER_IP_DAY:
            return None, 'rate_limited', 429
        now = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        for prepared in rows:
            stage_id = prepared['stage_id']
            stage_rows = [
                row for row in (data.get('teams') or {}).values()
                if isinstance(row, dict) and _nid(row.get('stage_id')) == stage_id
            ]
            if len(stage_rows) >= _MAX_TEAMS_PER_STAGE:
                stage_rows.sort(key=lambda r: str(r.get('created_at') or ''))
                oldest = stage_rows[0]
                data['teams'].pop(str(oldest.get('id')), None)
            tid = hashlib.sha256(f"{stage_id}|{prepared['author']}|{time.time_ns()}|{len(saved)}".encode('utf-8')).hexdigest()[:16]
            row = dict(prepared)
            row['id'] = tid
            row['created_at'] = now
            data['teams'][tid] = row
            saved.append(row)
        stamps = list(stamps) + [today + 'T00:00:00Z']
        data.setdefault('by_ip', {})[ip_key] = stamps[-40:]
        if not _save_teams(data, sync_github=True):
            return None, 'save_failed', 500
    return saved, None, 200


def submit_team(payload, *, ip: Optional[str], lc: str) -> Tuple[Optional[Dict[str, Any]], Optional[str], int]:
    if not isinstance(payload, dict):
        return None, 'invalid', 400
    if _payload_has_upload(payload):
        return None, 'uploads_not_allowed', 400
    prepared, err, code = _prepare_team(payload, lc)
    if err or not prepared:
        return None, err or 'invalid', code
    saved, err, code = _store_prepared([prepared], ip=ip)
    if err or not saved:
        return None, err or 'save_failed', code
    return public_team(saved[0], lc), None, 200


def submit_teams(payload, *, ip: Optional[str], lc: str) -> Tuple[Optional[List[Dict[str, Any]]], Optional[str], int]:
    if not isinstance(payload, dict):
        return None, 'invalid', 400
    if _payload_has_upload(payload):
        return None, 'uploads_not_allowed', 400
    raw_teams = payload.get('teams')
    if not isinstance(raw_teams, list) or not raw_teams or len(raw_teams) > 24:
        return None, 'invalid', 400
    author = _clean_text(payload.get('author'), 24)
    note = _clean_text(payload.get('note'), _NOTE_MAX)
    prepared_rows: List[Dict[str, Any]] = []
    seen = set()
    for item in raw_teams:
        if not isinstance(item, dict):
            return None, 'invalid', 400
        body = dict(item)
        body['author'] = author or body.get('author')
        if note and not body.get('note'):
            body['note'] = note
        prepared, err, code = _prepare_team(body, lc)
        if err or not prepared:
            return None, err or 'invalid', code
        if prepared['stage_id'] in seen:
            return None, 'invalid', 400
        seen.add(prepared['stage_id'])
        prepared_rows.append(prepared)
    saved, err, code = _store_prepared(prepared_rows, ip=ip)
    if err or not saved:
        return None, err or 'save_failed', code
    return [public_team(row, lc) for row in saved], None, 200


def register_domination(flask_app):
    from flask import jsonify, request

    @flask_app.route('/domination')
    @flask_app.route('/domination/<stage_id>')
    def domination_page(stage_id=None):
        return _app()._serve_index()

    @flask_app.route('/api/domination')
    def api_domination_catalog():
        ggen = _app()
        try:
            lc = ggen.validate_lang_code(request.args.get('lang', ggen.DEFAULT_LANG))
            payload = build_catalog(lc)
            payload = ggen.convert_image_urls(payload)
            resp = jsonify(payload)
            resp.headers['Cache-Control'] = 'private, max-age=120'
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
            found['teams'] = list_teams(found['stage']['id'], lc)
            found = ggen.convert_image_urls(found)
            resp = jsonify(found)
            resp.headers['Cache-Control'] = 'private, max-age=15'
            return resp
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    @flask_app.route('/api/domination/teams', methods=['POST'])
    def api_domination_teams_post():
        ggen = _app()
        try:
            lc = ggen.validate_lang_code(request.args.get('lang', ggen.DEFAULT_LANG))
            payload = request.get_json(silent=True) or {}
            ip = None
            try:
                ip = ggen._bt_vote_request_ip()
            except Exception:
                ip = request.remote_addr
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
