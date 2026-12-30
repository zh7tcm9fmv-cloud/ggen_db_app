"""
Meta Synergistic Rankings — max-damage unit × pilot pairs mirroring the Damage Simulator
(calculateDamage in static/js/app.js): CP on, max Supercharged EX tier, paired traits,
active skills, super vigor, NPC DEF tiers.
"""
from __future__ import annotations

import gc
import gzip
import hashlib
import json
import math
import os
import re
import sys
import tempfile
import threading
import time
from collections import OrderedDict, deque
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from functools import lru_cache

_VIGOR = {
    'medium': {'dmg_bonus_pct': 0, 'crit_mult_pct': 10},
    'high': {'dmg_bonus_pct': 10, 'crit_mult_pct': 20},
    'max': {'dmg_bonus_pct': 20, 'crit_mult_pct': 20},
    'super': {'dmg_bonus_pct': 30, 'crit_mult_pct': 30},
}

_CRIT125_TRIM_MIN = 356500
_CRIT125_TRIM_DIV = 1181
_DEF_DEBUFF_CAP = 40
# Match Damage Simulator: DC_QUB_PLUS_ONE=false in static/js/app.js (disabled pending re-audit).
_MSY_QUB_PLUS_ONE = os.environ.get('MSY_QUB_PLUS_ONE', '').strip().lower() in ('1', 'true', 'yes')

_DMG_DEALT_RE = re.compile(
    r'[Ii]ncrease\s+(?:own\s+)?damage\s+dealt(?:\s+to\s+(?:the\s+)?enem(?:y|ies))?\s+(?:with\s+.+?\s+)?by\s+(\d+)%|'
    r'(\d+)\s*%\s*(?:more|additional).{0,12}damage|'
    r'与(?:え|与)(?:る|与)?.{0,8}?(\d+)\s*[%％].{0,8}?ダメージ|'
    r'造成.{0,8}?(\d+)\s*[%％].{0,8}?傷害',
    re.I,
)
_CRIT_DMG_RE = re.compile(
    # Require "by N%" after Critical Damage — greedy .{0,16}(\d+) mis-captured "0" from "by 20%".
    r'critical\s+damage(?:\s+dealt)?\s+by\s+(\d+)\s*%|'
    r'(\d+)\s*%\s*critical\s+damage|'
    r'クリティカルダメージ.{0,8}?(\d+)\s*[%％]|'
    r'暴擊傷害.{0,8}?(\d+)\s*[%％]|'
    r'[Ii]ncrease\s+(?:own\s+)?(?:MS\s+)?(?:ATK|Attack)\s+and\s+[Cc]ritical\s+[Dd]amage\s+by\s+(\d+)%',
    re.I,
)
_GUARANTEED_CRIT_RE = re.compile(
    r'guaranteed\s+critical|grant\s+guaranteed\s+critical|activate\s+guaranteed\s+critical|'
    r'確定クリティカル|確定.*クリティカル',
    re.I,
)
_SKILL_DMG_RE = re.compile(
    r'[Ii]ncrease(?:s)?\s+(?:own\s+)?damage\s+dealt(?:\s+to\s+(?:the\s+)?enem(?:y|ies))?\s+(?:with\s+.+?\s+)?by\s*(\d+)%|'
    r'對敵方造成的損傷提升(\d+)%',
    re.I,
)
_SKILL_ATK_RE = re.compile(
    r'[Ii]ncreases?\s+(?:own\s+)?(?:Ranged|Melee|Awaken)\s+(?:and\s+(?:Ranged|Melee|Awaken)\s+)?by\s*(\d+)%|'
    r'自身(射擊值|格鬥值|覺醒值).{0,12}提升(\d+)%',
    re.I,
)
_SKILL_CRIT_RE = re.compile(
    r'[Ii]ncreases?\s+(?:own\s+)?critical\s*rate\s+by\s*(\d+)\s*%|'
    r'[Ii]ncrease\s+critical\s*rate\s+by\s*(\d+)\s*%|'
    r'自身(?:的)?(?:暴擊|暴击|爆擊)率提升(\d+)%|'
    r'クリティカル(?:発生)?率.{0,8}?(\d+)\s*[%％]',
    re.I,
)

_POW_LV_MAX_PCT = (5, 7, 10, 12, 15, 17, 20, 22, 25)

_WEAPON_TRAIT_PATTERNS = (
    ('dist_en', re.compile(
        r'(?:the\s+)?(?:closer|farther|further)\s+(?:you\s+are(?:\s+(?:to|from)\s+the\s+enemy)?|the\s+enemy\s+is).*?'
        r'(?:greater|more)\s+weapon\s+power\s+increases?\s*\(\s*up\s+to\s+(\d+)%(?:\s+increase)?\s*\)', re.I)),
    ('dist_zh', re.compile(r'距離敵方越(?:近|遠)，武裝POWER越為提升（最高提升(\d+)%）')),
    ('dist_ja', re.compile(r'敵から(?:近い|遠い)ほど武装POWERが上昇[（(]最大(\d+)%上昇[）)]')),
    ('hp_en', re.compile(
        r'(?:the\s+)?(?:lower|higher)\s+(?:(?:this\s+unit\'?s|your|own)\s+)?remaining\s+HP.*?(?:more|greater)\s+'
        r'weapon\s+power\s+increases?\s*\(\s*up\s+to\s+(\d+)%(?:\s+increase)?\s*\)', re.I)),
    ('hp_zh', re.compile(r'自身剩餘HP越(?:高|低)，武裝POWER越為提升（最高提升(\d+)%）')),
    ('hp_ja', re.compile(r'自身の残HPが(?:多い|少ない)ほど武装POWERが上昇（最大(\d+)%上昇）')),
    ('hp_lv_en', re.compile(r'(?:With\s+More|With\s+Less)\s+Remaining\s+HP,?\s*Higher\s+Weapon\s+Power\s*LV\s*(\d+)', re.I)),
    ('hp_lv_en2', re.compile(r'Scaling\s+Weapon\s+Power\s+\((?:More|Less)\s+Remaining\s+HP\)\s*LV\s*(\d+)', re.I)),
    ('hp_lv_zh', re.compile(r'剩餘HP越(?:高|低)武裝POWER提升\s*LV\s*(\d+)', re.I)),
    ('hp_lv_ja', re.compile(r'残HP(?:多い|少ない)ほど武装POWER上昇\s*LV\s*(\d+)', re.I)),
    ('mp_en', re.compile(
        r'the\s+higher\s+(?:your|own)\s+MP\s+is,?\s*the\s+(?:greater|more)\s+weapon\s+power\s+increases?\s*\('
        r'\s*up\s+to\s+(\d+)%(?:\s+increase)?\s*\)(?:\s+at\s+the\s+start\s+of\s+battle)?\.?', re.I)),
    ('mp_zh', re.compile(r'(?:戰鬥開始時，)?自身MP越高，武裝POWER越為提升（最高提升(\d+)%）')),
    ('mp_ja', re.compile(r'(?:戦闘開始時、)?自身のMPが多いほど武装POWERが上昇（最大(\d+)%上昇）')),
    ('mp_lv_en', re.compile(r'Scaling\s+Weapon\s+Power\s+\(High\s+(?:Max\s+)?MP\)(?:\s*LV\s*(\d+))?', re.I)),
    ('mp_lv_zh', re.compile(r'MP越高武裝POWER提升\s*LV\s*(\d+)', re.I)),
    ('mp_lv_ja', re.compile(r'MP(?:高い|多い)ほど武装POWER上昇\s*LV\s*(\d+)', re.I)),
    ('dist_lv_en', re.compile(r'Increased\s+(?:Close|Long)\s+Range\s+Weapon\s+Power\s*LV\s*(\d+)', re.I)),
    ('dist_lv_zh', re.compile(r'(?:近距離|遠距離)時武裝POWER提升\s*LV\s*(\d+)', re.I)),
    ('dist_lv_ja', re.compile(r'(?:近距離|遠距離)時武装POWER上昇\s*LV\s*(\d+)', re.I)),
    # Match JS _dcExtractCustomCoreMaxUpPct — "(& Maximum Up 3%)" / "Maximum Up 3%"
    # anywhere on a Custom Core / Weapon Effect Value Up line (not only "Custom Core Maximum Up").
    ('core_en', re.compile(r'(?:Maximum|Max(?:imum)?)\s+Up\s+(\d+)\s*%', re.I)),
    ('core_paren', re.compile(r'\(\s*&\s*Maximum\s+Up\s+(\d+)\s*%\s*\)', re.I)),
    ('core_ja', re.compile(r'さらに最大値(\d+)%上昇')),
    ('core_zh', re.compile(r'且最大值提升(\d+)%')),
)

_ATTACK_ATTR_TO_KEYS = {
    '1': ('Ranged',),
    '2': ('Melee',),
    '3': ('Awaken',),
    '4': ('Ranged', 'Melee'),
    '5': ('Ranged', 'Awaken'),
    '6': ('Melee', 'Awaken'),
    '7': ('Ranged', 'Melee', 'Awaken'),
}


def _app():
    import app as A
    return A


def _ldc(lc):
    return _app().get_lang_data(lc)


def _calc_lang_data():
    return _app().get_calc_lang_data()


def _unit_stat_mode(ri, *, wid=None, wm=None, uid=None, info=None, is_ultimate=None):
    """Unit stat column for BSP/MSY.

    SSR and lower use SSP stats (and SSP weapons when present) when the kit
    supports SP/SSP. Ultimate (ULT) units never have SP/SSP — always ``normal``.
    ``wid``/``wm`` kept for call-site compatibility.
    """
    del wid, wm
    if info is None and uid is not None:
        info = _app().unit_info_map.get(_app().normalize_id(str(uid))) or {}
    if is_ultimate is None and info is not None:
        is_ultimate = bool(info.get('is_ultimate'))
    if is_ultimate:
        return 'normal'
    if info is not None and (ri is None or ri == ''):
        ri = info.get('rarity', '1')
    ri = str(ri or '1')
    try:
        rarity = int(ri)
    except (TypeError, ValueError):
        rarity = 1
    if rarity <= 5:
        return 'ssp'
    return 'normal'


def _weapon_is_ssp_weapon(wid, wm=None):
    """Custom Core SSP weapons (ids ending in 80/90) — matches API is_ssp_weapon."""
    del wm
    wid = _app().normalize_id(wid)
    return wid.endswith('90') or wid.endswith('80')


def _sim_def_after_debuff(total_def, bonus_def, pct):
    u = int(total_def or 0)
    bon = max(0, int(bonus_def or 0))
    base = max(0, u - bon)
    p = max(0, min(100, int(pct or 0)))
    if p <= 0 or u <= 0:
        return u
    reduc = (base * p) // 100 if base > 0 else 0
    return max(0, u - reduc)


def _sim_combat_weapon_power(nominal, def_debuff_pct):
    n = int(nominal) or 0
    p = int(def_debuff_pct) or 0
    if not _MSY_QUB_PLUS_ONE or p <= 35:
        return n
    return n + 1


def _calc_damage_core(unit_atk, char_atk, defender_char_def, unit_def_after, weapon_power, *,
                      def_debuff_pct=0, terrain_pct=0, extra_dmg_pct=0):
    F, C, MX, EXP = math.floor, math.ceil, max, math.exp
    wp = _sim_combat_weapon_power(weapon_power, def_debuff_pct)
    terrain_correction = 1 - terrain_pct / 100
    character_stat_ratio = MX(0, char_atk - defender_char_def) / 5000
    unit_stat_ratio = MX(0, C(unit_atk / 10 - unit_def_after / 10)) / 5000
    char_sigmoid = 1 / (EXP(250 * (defender_char_def - char_atk) / 100000) + 1)
    unit_sigmoid = 1 / (EXP(25 * (unit_def_after - unit_atk) / 100000) + 1)
    # Match app.js: TRUNC(ratioSum, 5) before × weaponPower (community / Excel vs real battle).
    _ratio = character_stat_ratio + unit_stat_ratio + char_sigmoid + unit_sigmoid
    _ratio_t = math.trunc(_ratio * 1e5) / 1e5
    base_damage = C(_ratio_t * wp)
    atk_combined = C((unit_atk + 2 * char_atk) / 10)
    def_combined = C((unit_def_after + 2 * defender_char_def) / 10)
    off_exp = ((5000 - atk_combined) * 30) / 100000
    def_exp = ((5000 - def_combined) * 3) / 100000
    offense_component = 100 / (EXP(off_exp) + 1)
    defense_component = -40 / (EXP(def_exp) + 1)
    def _away0(x):
        return C(x) if x >= 0 else F(x)
    damage_correction = _away0(offense_component * base_damage) + _away0(
        defense_component * base_damage
    )
    battle_damage = C((base_damage + damage_correction) * terrain_correction)
    scaled_normal = C(extra_dmg_pct * battle_damage / 100)
    normal_dmg = MX(0, C(battle_damage + scaled_normal))
    return int(normal_dmg), int(battle_damage), int(wp)


def _calc_crit_damage(battle_damage, combat_wp, *, extra_dmg_pct=0, crit_dmg_up_pct=0,
                      vigor='super', dmg_taken_up_pct=0, dmg_taken_down_pct=0):
    """Mirror app.js calculateDamage crit path.

    ``extra_dmg_pct`` matches JS totalNormalMultPct / the non-crit portion of totalCritMultPct
    (damage dealt + vigor dmg % + DTU − taken-down). Crit Damage Up is added on top.
    Scaled % is applied as ``battle + ceil(pct * battle / 100)`` — do not add a base 100 into pct.
    """
    F, C, MX = math.floor, math.ceil, max
    vp = _VIGOR.get(vigor) or _VIGOR['super']
    vigor_crit = vp['crit_mult_pct']
    total_crit_mult_pct = extra_dmg_pct + crit_dmg_up_pct + dmg_taken_up_pct - dmg_taken_down_pct
    scaled_crit = C(total_crit_mult_pct * battle_damage / 100)
    crit125_trim = 0
    if int(total_crit_mult_pct) == 125 and battle_damage >= _CRIT125_TRIM_MIN and combat_wp > 0:
        crit125_trim = F(MX(0, battle_damage - combat_wp) / _CRIT125_TRIM_DIV)
    combined_crit = MX(0, battle_damage + scaled_crit - crit125_trim)
    super_crit = MX(0, C(combined_crit * (vigor_crit + 100) / 100 - 1e-9))
    plain_crit = MX(0, C(combined_crit - 1e-9))
    return int(plain_crit), int(super_crit)


def _stage_npc_max_defs(stage_id):
    """Highest NPC unit/character DEF on a stage (via stage detail API)."""
    A = _app()
    try:
        client = A.app.test_client()
        r = client.get(f'/api/stage/{stage_id}?lang=EN')
        if r.status_code != 200:
            return None, None
        payload = r.get_json() or {}
    except Exception:
        return None, None
    max_u = max_c = 0
    for n in payload.get('npc_details') or []:
        u = n.get('unit') or {}
        c = n.get('character') or {}
        if u:
            ud = u.get('defense') or (u.get('stats_raw') or {}).get('Defense')
            if ud:
                max_u = max(max_u, int(ud))
        if c:
            cd = c.get('defense') or (c.get('stats_raw') or {}).get('Defense')
            if cd:
                max_c = max(max_c, int(cd))
    return (max_u or None), (max_c or None)


def _psycho_gundam_stage_defs(stage_id):
    """Eternal Expert reference: Psycho Gundam unit DEF + paired pilot DEF."""
    A = _app()
    try:
        client = A.app.test_client()
        r = client.get(f'/api/stage/{stage_id}?lang=EN')
        if r.status_code != 200:
            return None, None
        payload = r.get_json() or {}
    except Exception:
        return None, None
    for n in payload.get('npc_details') or []:
        u = n.get('unit') or {}
        if 'psycho' not in str(u.get('name', '')).lower():
            continue
        c = n.get('character') or {}
        ud = u.get('defense') or (u.get('stats_raw') or {}).get('Defense')
        cd = c.get('defense') or (c.get('stats_raw') or {}).get('Defense')
        return (int(ud) if ud else None), (int(cd) if cd else None)
    return _stage_npc_max_defs(stage_id)


@lru_cache(maxsize=1)
def _defender_tiers():
    """Game-accurate DEF presets: Hard 3, Challenge Hard 3, Eternal Expert, Avg NPC."""
    A = _app()
    uall, call = [], []
    for item in A.extract_data_list(A.map_npc_unit_data):
        d = int(item.get('Defense', 0) or 0)
        if d > 0:
            uall.append(d)
    for item in A.extract_data_list(A.map_npc_character_data):
        d = int(item.get('Defense', 0) or 0)
        if d > 0:
            call.append(d)
    avg_u = int(sum(uall) / len(uall)) if uall else 4997
    avg_c = int(sum(call) / len(call)) if call else 298
    ch_u, ch_c = _stage_npc_max_defs('101701')
    et_u, et_c = _psycho_gundam_stage_defs('90520001')
    return {
        1: {'unit_def': 3819, 'char_def': 193, 'label': 'Story Hard'},
        2: {'unit_def': ch_u or 7051, 'char_def': ch_c or 509, 'label': 'Challenge Hard'},
        3: {'unit_def': et_u or 25072, 'char_def': et_c or 705, 'label': 'Eternal Expert'},
        4: {'unit_def': avg_u, 'char_def': avg_c, 'label': 'Avg NPC'},
    }


def _resolve_defender_stats(def_tier, *, def_unit_override=None, def_char_override=None):
    tiers = _defender_tiers()
    if def_unit_override is not None and def_char_override is not None:
        try:
            u = int(def_unit_override)
            c = int(def_char_override)
            if u > 0 and c > 0:
                return u, c, 'Custom'
        except (TypeError, ValueError):
            pass
    tier_key = max(1, min(4, int(def_tier or 1)))
    row = tiers.get(tier_key) or tiers[1]
    return int(row['unit_def']), int(row['char_def']), row['label']


def defender_tiers_public():
    tiers = _defender_tiers()
    return {
        str(k): {'unit_def': v['unit_def'], 'char_def': v['char_def'], 'label': v['label']}
        for k, v in tiers.items()
    }


def _resolve_unit_name(uid, lc):
    A = _app()
    ld = _ldc(lc)
    lid = ld.get('unit_id_map', {}).get(A.normalize_id(uid), '')
    name = ld.get('unit_text_map', {}).get(lid, '') if lid else ''
    return name or f'Unknown ({uid})'


def _resolve_char_name(cid, lc):
    A = _app()
    ld = _ldc(lc)
    lid = ld.get('char_id_map', {}).get(A.normalize_id(cid), '')
    name = ld.get('char_text_map', {}).get(lid, '') if lid else ''
    return name or f'Unknown ({cid})'


def _grown_totals_for_formula(cid):
    """Base grown stats dict for formula-stat display (preview cards)."""
    grown, grown_sp, _, _ = _char_grown_bases(cid)
    A = _app()
    src = grown_sp if _msy_char_stat_mode(cid) == 'sp' else grown
    return {s: float(src.get(s, 0) or 0) for s in A.CHAR_STAT_ORDER}


def _pilot_formula_stat(totals, attack_attr, skill_atk_pct=0):
    """Return (char_atk, stat_label) used in the damage formula for this weapon attr."""
    keys = _ATTACK_ATTR_TO_KEYS.get(str(attack_attr or '1'), ('Ranged',))
    best_val = 0.0
    best_key = keys[0] if keys else 'Ranged'
    for k in keys:
        v = float(totals.get(k, 0) or 0)
        if skill_atk_pct and v > 0:
            v += math.floor(v * skill_atk_pct / 100)
        if v > best_val:
            best_val = v
            best_key = k
    return int(best_val), best_key


def _pilot_atk_for_weapon(totals, attack_attr, skill_atk_pct=0):
    val, _ = _pilot_formula_stat(totals, attack_attr, skill_atk_pct)
    return float(val)


_AWAKEN_FLOOR900_LT_RE = re.compile(r'Awaken\s+of\s+less\s+than\s+900|覺醒值未滿\s*900|覚醒値が\s*900\s*未満', re.I)
_AWAKEN_FLOOR900_TO_RE = re.compile(r'Awaken\s+to\s+900|提升至\s*900|900.*?(?:上昇|向上|する)', re.I)


def _unit_ability_text_is_awaken_floor900(txt):
    s = str(txt or '').replace('\r\n', '\n').replace('\n', ' ')
    return bool(_AWAKEN_FLOOR900_LT_RE.search(s) and _AWAKEN_FLOOR900_TO_RE.search(s))


@lru_cache(maxsize=4096)
def _unit_grants_pilot_awaken_floor900(uid, lc, stat_mode='normal'):
    """Mirror app.js _dcUnitGrantsPilotAwakenFloor900 (e.g. Ex-S ALICE LV 2)."""
    A = _app()
    uid = A.normalize_id(uid)
    ld = _ldc(lc)
    sm = str(stat_mode or 'normal').strip().lower()
    for bab in A._unit_ability_entries_for_weapon_range(uid, ld, lc, sm):
        aid = A.normalize_id(bab.get('id') or '')
        if aid == '1015102':
            return True
        for d2 in bab.get('details') or []:
            txt = str((d2 or {}).get('text') or d2 or '') if isinstance(d2, dict) else str(d2 or '')
            if _unit_ability_text_is_awaken_floor900(txt):
                return True
    return False


def _parse_skill_desc_atk_pct(blob, sid='', name=''):
    """Mirror app.js _dcParseSkillDescAtkPct for active-skill stat %."""
    out = {'Ranged': 0, 'Melee': 0, 'Awaken': 0}
    s = '\n'.join(x for x in (str(blob or ''), str(name or ''), str(sid or '')) if x)
    if not s.strip():
        return out
    pair_re = re.compile(
        r'Increases?\s+(?:own\s+)?(Ranged|Melee|Awaken)\s+and\s+(Ranged|Melee|Awaken)\s+by\s*(\d+)%',
        re.I,
    )
    for m in pair_re.finditer(s):
        p = int(m.group(3) or 0)
        out[m.group(1)] += p
        out[m.group(2)] += p
    m_tri = re.search(
        r'Increases?\s+(?:own\s+)?(Ranged|Melee|Awaken)\s*,\s*(Ranged|Melee|Awaken)\s+and\s+'
        r'(Ranged|Melee|Awaken)\s+by\s*(\d+)%',
        s, re.I,
    )
    if m_tri:
        p = int(m_tri.group(4) or 0)
        out[m_tri.group(1)] += p
        out[m_tri.group(2)] += p
        out[m_tri.group(3)] += p
    m_tri_ox = re.search(
        r'Increases?\s+(?:own\s+)?(Ranged|Melee|Awaken)\s*,\s*(Ranged|Melee|Awaken)\s*,\s*and\s+'
        r'(Ranged|Melee|Awaken)\s+by\s*(\d+)%',
        s, re.I,
    )
    if m_tri_ox:
        p = int(m_tri_ox.group(4) or 0)
        out[m_tri_ox.group(1)] += p
        out[m_tri_ox.group(2)] += p
        out[m_tri_ox.group(3)] += p
    for m in re.finditer(r'Increases?\s+(?:own\s+)?(Ranged|Melee|Awaken)\s+by\s*(\d+)%', s, re.I):
        out[m.group(1)] += int(m.group(2) or 0)
    m_atk = re.search(r'Increases?\s+(?:own\s+)?(?:ATK|Attack)\s+by\s*(\d+)%', s, re.I)
    if m_atk:
        p = int(m_atk.group(1) or 0)
        out['Ranged'] += p
        out['Melee'] += p
        out['Awaken'] += p
    zh_map = {'射擊值': 'Ranged', '格鬥值': 'Melee', '覺醒值': 'Awaken'}
    m_zh = re.search(r'自身(射擊值|格鬥值|覺醒值)((?:及(?:射擊值|格鬥值|覺醒值))*)提升(\d+)%', s)
    if m_zh:
        p = int(m_zh.group(3) or 0)
        k0 = zh_map.get(m_zh.group(1))
        if k0:
            out[k0] += p
        for zm in re.finditer(r'及(射擊值|格鬥值|覺醒值)', m_zh.group(2) or ''):
            kk = zh_map.get(zm.group(1))
            if kk:
                out[kk] += p
    else:
        for pat, key in (
            (r'自身射擊值提升(\d+)%', 'Ranged'),
            (r'自身格鬥值提升(\d+)%', 'Melee'),
            (r'自身[覚覺]醒值提升(\d+)%', 'Awaken'),
        ):
            m = re.search(pat, s)
            if m:
                out[key] += int(m.group(1) or 0)
    ja_map = {'射撃値': 'Ranged', '格闘値': 'Melee', '覚醒値': 'Awaken'}
    for m in re.finditer(r'自身の(射撃値|格闘値|覚醒値)が(\d+)(?:%|％)上昇', s):
        kk = ja_map.get(m.group(1))
        if kk:
            out[kk] += int(m.group(2) or 0)
    if out['Awaken'] == 0:
        for pat in (
            r'覚醒ブースト\s*LV\.?\s*(\d+)',
            r'Awaken\s+Boost\s*LV\.?\s*(\d+)',
            r'覺醒值增幅\s*LV\.?\s*(\d+)',
        ):
            m = re.search(pat, s, re.I)
            if m:
                lv = int(m.group(1) or 0)
                if 1 <= lv <= 5:
                    out['Awaken'] = lv * 5
                    break
        if out['Awaken'] == 0 and sid:
            id_m = re.match(r'^200170([1-5])01$', str(sid))
            if id_m:
                out['Awaken'] = int(id_m.group(1)) * 5
    return out


@lru_cache(maxsize=8192)
def _msy_char_stat_mode(cid):
    """Max-damage MSY uses SP stats/skills for SP-capable pilots (rarity ≤ SSR)."""
    info = _app().char_info_map.get(_app().normalize_id(cid)) or {}
    return 'sp' if int(str(info.get('rarity', '1'))) <= 4 else 'normal'


def _iter_char_ability_active(bab, cid):
    """Yield the active ability form for MSY max-damage mode.

    SP replacements replace the base ability — never count both.
    """
    if not bab:
        return
    if _msy_char_stat_mode(cid) == 'sp' and bab.get('sp_replacement'):
        yield bab['sp_replacement']
    else:
        yield bab


_AFFINITY_PILOTING_SERIES_RE = re.compile(
    r'piloting units from specified series|'
    r'piloting units with (?:the )?specified tags or series|'
    r'指定.*?シリーズ|指定.*?系列|'
    r'上記の「シリーズ」|搭乗ユニットが上記の「シリーズ」|'
    r'「タグ」または「シリーズ」|'
    r'上述「系列」|搭乘單位屬上述「系列」|'
    r'含有上述「標籤／系列」|搭乘單位含有上述「標籤／系列」',
    re.IGNORECASE,
)


def _implies_piloting_series_affinity(text):
    return bool(text and _AFFINITY_PILOTING_SERIES_RE.search(str(text)))


def _collect_detail_series_names(detail):
    if not isinstance(detail, dict):
        return []
    names, seen = [], set()

    def _add(conds):
        for c in conds or []:
            if not isinstance(c, dict):
                continue
            if c.get('type') != 'series' and c.get('source') != 'series':
                continue
            n = (c.get('name') or '').strip()
            if n and n not in seen:
                seen.add(n)
                names.append(n)

    _add(detail.get('conditions'))
    for g in detail.get('condition_groups') or []:
        if isinstance(g, dict):
            _add(g.get('conditions'))
    return names


def _unit_series_name_map(uid, lc):
    """Lowercased series display name → display name for the unit."""
    A = _app()
    uid = A.normalize_id(uid)
    out = {}
    for s in A.resolve_series(A.unit_ser_map.get(uid, ''), lc) or []:
        nm = (s.get('name') or '').strip()
        if nm:
            out[nm.lower()] = nm
    # Also index EN names so localized ability series labels can still match.
    if (lc or '').upper() not in ('EN', 'JP', 'JA', ''):
        for s in A.resolve_series(A.unit_ser_map.get(uid, ''), 'EN') or []:
            nm = (s.get('name') or '').strip()
            if nm and nm.lower() not in out:
                out[nm.lower()] = nm
    return out


def _msy_skill_blob(resolved):
    return '\n'.join(
        str(x.get('text') if isinstance(x, dict) else x or '')
        for x in (resolved.get('details') or [])
    ) + '\n' + str(resolved.get('desc') or '')


@lru_cache(maxsize=8192)
def _msy_char_skill_rows(cid, lc):
    """Character skill rows — same shape as /api/character skills (incl. SP replacements)."""
    A = _app()
    ld = _ldc(lc)
    cid = A.normalize_id(cid)
    rows = []
    seen_ids = set()
    ms = 0
    spa = []
    fs = [x for x in A.extract_data_list(A.char_skill) if A.normalize_id(x.get('CharacterId', '')) == cid]
    for sk in sorted(fs, key=lambda x: int(x.get('SortOrder', 0))):
        sid = A.normalize_id(sk.get('CharacterSkillId') or sk.get('SkillId') or '')
        spsi = A.normalize_id(sk.get('SpCharacterSkillId') or sk.get('spCharacterSkillId'))
        sv = int(sk.get('SortOrder', 0))
        ms = max(ms, sv)
        if sid and sid != '0':
            resolved = A.resolve_char_skill(sid, ld, sv, False)
            if spsi and spsi not in ('0', 'None', sid):
                resolved['replaced_by_sp_id'] = spsi
            rows.append({'id': sid, 'resolved': resolved, 'sort': sv})
            seen_ids.add(sid)
        if spsi and spsi not in ('0', 'None', sid):
            spa.append(spsi)
    for spsi in spa:
        if spsi in seen_ids:
            continue
        ms += 1
        rows.append({
            'id': spsi,
            'resolved': A.resolve_char_skill(spsi, ld, ms, True),
            'sort': ms,
            'is_sp_only': True,
        })
        seen_ids.add(spsi)
    sp_names = {
        str(r['resolved'].get('name') or '').strip().lower()
        for r in rows if r['resolved'].get('is_sp')
    }
    for r in rows:
        res = r['resolved']
        if res.get('is_sp'):
            continue
        if res.get('replaced_by_sp_id'):
            res['replaced_by_sp'] = True
        elif str(res.get('name') or '').strip().lower() in sp_names:
            res['replaced_by_sp'] = True
    return tuple(rows)


def _msy_pilot_skills_visible(stat_mode, rows):
    """Mirror app.js _dcPilotSkillsVisibleForDc."""
    sp_on = stat_mode == 'sp'
    replaced = {
        str(r['resolved'].get('replaced_by_sp_id'))
        for r in rows
        if r['resolved'].get('replaced_by_sp_id')
    }
    out = []
    for r in rows:
        res = r['resolved']
        if res.get('is_sp'):
            if not sp_on:
                continue
            if str(r['id']) in replaced:
                continue
        out.append(r)
    return out


def _msy_resolve_skill_for_mode(row, rows, stat_mode):
    """Mirror app.js _dcResolveSkillForDcMode."""
    res = row['resolved']
    if stat_mode != 'sp':
        return res
    rid = res.get('replaced_by_sp_id')
    if not rid:
        return res
    rid = str(rid)
    for r in rows:
        if str(r['id']) == rid:
            return r['resolved']
    return res


def _msy_skill_base_name(name):
    return re.sub(r'\s*LV\s*\d+\s*$', '', str(name or ''), flags=re.I).strip().lower()


def _msy_skill_lv_from_name(name):
    lv_m = re.search(r'\bLV\s*(\d+)\b', str(name or ''), re.I)
    return int(lv_m.group(1)) if lv_m else 0


@lru_cache(maxsize=8192)
def _active_skill_stat_pct(cid, lc):
    """Sum Ranged/Melee/Awaken % from auto-enabled active skills only."""
    stat_mode = _msy_char_stat_mode(cid)
    rows = _msy_char_skill_rows(cid, lc)
    active_ids = _msy_auto_active_skill_ids(cid, lc)
    out = {'Ranged': 0, 'Melee': 0, 'Awaken': 0}
    for row in _msy_pilot_skills_visible(stat_mode, rows):
        sid = row['id']
        if sid not in active_ids:
            continue
        rsk = _msy_resolve_skill_for_mode(row, rows, stat_mode)
        name = str(rsk.get('name') or '')
        blob = _msy_skill_blob(rsk)
        add = _parse_skill_desc_atk_pct(blob, sid, name)
        for k in out:
            out[k] += add[k]
    return out


def _pilot_active_skill_pct_bonus(base, pct):
    p = max(0, int(pct or 0))
    b = max(0, int(base or 0))
    if b <= 0 or p <= 0:
        return 0
    return math.floor(b * p / 100)


def _pilot_passive_pct_from_grown(grown, passive_total):
    b = max(0, int(grown or 0))
    pt = max(0, int(passive_total or 0))
    if b <= 0:
        return 0
    bon = pt - b
    if bon <= 0:
        return 0
    for p in range(501):
        if math.floor(b * p / 100) == bon:
            return p
    return 0


def _pilot_skill_adjusted_stat(grown, totals, stat_name, pct):
    """Mirror app.js _dcPilotSkillAdjustedStat.

    Ranged/Melee: one floor on base×(trait%+skill%).
    Awaken: passive panel total + floor(base×skill%) — in-game / DC (Mashiro 894+137=1031,
    not combined-floor 1032).
    """
    p = max(0, int(pct or 0))
    passive_total = int(round(float(totals.get(stat_name, 0) or 0)))
    if p <= 0:
        return passive_total
    base = max(0, int(grown.get(stat_name, 0) or 0))
    if str(stat_name) == 'Awaken':
        return passive_total + _pilot_active_skill_pct_bonus(base, p)
    passive_pct = _pilot_passive_pct_from_grown(base, passive_total)
    return math.floor(base * (100 + passive_pct + p) / 100)


def _pilot_awaken_adjusted(grown, totals, uid, lc, stat_mode, pct):
    """Mirror app.js _dcPilotAwakenAdjustedForDc."""
    passive_total = int(round(float(totals.get('Awaken', 0) or 0)))
    if not _unit_grants_pilot_awaken_floor900(uid, lc, stat_mode):
        return _pilot_skill_adjusted_stat(grown, totals, 'Awaken', pct)
    if passive_total >= 900:
        return _pilot_skill_adjusted_stat(grown, totals, 'Awaken', pct)
    base = max(0, int(grown.get('Awaken', 0) or 0))
    p = max(0, int(pct or 0))
    return 900 + (_pilot_active_skill_pct_bonus(base, p) if p > 0 else 0)


def _char_atk_with_skills_for_pair(cid, uid, lc, attack_attr, *, cp_on=True, active_skills=True,
                                     vigor='super'):
    """Char ATK for damage formula — pair CP totals + active skill % + unit awaken floor."""
    totals, _ = _cached_char_pair_totals(cid, uid, lc, cp_on=cp_on, vigor=vigor)
    grown, grown_sp, _, _ = _char_grown_bases(cid)
    base_grown = grown_sp if _msy_char_stat_mode(cid) == 'sp' else grown
    sk = _active_skill_stat_pct(cid, lc) if active_skills else {'Ranged': 0, 'Melee': 0, 'Awaken': 0}
    info = _app().unit_info_map.get(_app().normalize_id(uid)) or {}
    stat_mode = _unit_stat_mode(str(info.get('rarity', '1')), info=info)
    keys = _ATTACK_ATTR_TO_KEYS.get(str(attack_attr or '1'), ('Ranged',))
    best_val = 0
    best_key = keys[0] if keys else 'Ranged'
    for k in keys:
        if k == 'Awaken':
            v = _pilot_awaken_adjusted(base_grown, totals, uid, lc, stat_mode, sk.get('Awaken', 0))
        else:
            v = _pilot_skill_adjusted_stat(base_grown, totals, k, sk.get(k, 0))
        if v > best_val:
            best_val = v
            best_key = k
    return int(best_val), best_key


def _formula_char_atk_for_pair(cid, uid, lc, attack_attr, *, cp_on=True, active_skills=True,
                                 vigor='super'):
    """Char ATK used in the damage formula (pair CP totals — matches calculateDamage charAtk)."""
    return _char_atk_with_skills_for_pair(
        cid, uid, lc, attack_attr, cp_on=cp_on, active_skills=active_skills, vigor=vigor,
    )


_CHAR_AC_LANG_CACHE = {}
_CHAR_AC_LANG_CACHE_MAX = 6000


def _build_char_ac_for_lang(cid, lc, *, skip_icons=False):
    """Build character ability entries in the requested UI language (names/details/tags)."""
    A = _app()
    lc = (lc or A.CALC_LANG or 'EN').upper()
    if lc == 'JP':
        lc = 'JA'
    cid = A.normalize_id(cid)
    cache_key = (cid, lc, bool(skip_icons))
    hit = _CHAR_AC_LANG_CACHE.get(cache_key)
    if hit is not None:
        return hit
    built = _build_char_ac_for_lang_uncached(cid, lc, skip_icons=skip_icons)
    if len(_CHAR_AC_LANG_CACHE) >= _CHAR_AC_LANG_CACHE_MAX:
        _CHAR_AC_LANG_CACHE.clear()
    _CHAR_AC_LANG_CACHE[cache_key] = built
    return built


def _build_char_ac_for_lang_uncached(cid, lc, *, skip_icons=False):
    """Build character ability entries in the requested UI language (names/details/tags)."""
    A = _app()
    lc = (lc or A.CALC_LANG or 'EN').upper()
    if lc == 'JP':
        lc = 'JA'
    ldc = _ldc(lc) or _calc_lang_data()
    en_ldc = _calc_lang_data()
    cid = A.normalize_id(cid)
    fa = [x for x in A.extract_data_list(A.char_abil) if A.normalize_id(x.get('CharacterId', '')) == cid]

    def build_ab(ab):
        bid = A.normalize_id(ab.get('AbilityId', ''))
        spid = A.normalize_id(ab.get('SpAbilityId') or ab.get('spAbilityId'))
        bab = A.build_ability_entry(
            bid, ldc['abil_name_map'], A.abil_link_map, A.trait_set_traits_map, A.trait_data_map,
            ldc['lang_text_map'], en_ldc.get('lang_text_map') or ldc['lang_text_map'],
            A.trait_condition_raw_map, ldc['lineage_lookup'],
            ldc['series_name_map'], A.ability_resource_map, ldc['abil_desc_map'],
            sort_order=int(ab.get('SortOrder', 0)), lang_code=lc, skip_icon=skip_icons,
        )
        if spid and spid not in ('0', 'None', bid):
            bab['sp_replacement'] = A.build_ability_entry(
                spid, ldc['abil_name_map'], A.abil_link_map, A.trait_set_traits_map, A.trait_data_map,
                ldc['lang_text_map'], en_ldc.get('lang_text_map') or ldc['lang_text_map'],
                A.trait_condition_raw_map, ldc['lineage_lookup'],
                ldc['series_name_map'], A.ability_resource_map, ldc['abil_desc_map'],
                sort_order=int(ab.get('SortOrder', 0)), lang_code=lc, skip_icon=skip_icons,
            )
        return bab

    return [build_ab(ab) for ab in sorted(fa, key=lambda x: int(x.get('SortOrder', 0)))]


def _build_char_ac_calc(cid, lc):
    """EN ability text for damage-formula parsing (CALC_LANG). `lc` kept for call-site compat."""
    del lc
    return _build_char_ac_for_lang(cid, _app().CALC_LANG, skip_icons=True)


def _pair_ok_for_unit(uid, cid, trait_pair_unit_ids):
    A = _app()
    uid = A.normalize_id(uid)
    cid = A.normalize_id(cid)
    gate_ok, pu, rec = A._character_trait_pair_gate(cid, trait_pair_unit_ids)
    if not gate_ok:
        return False
    if uid not in pu:
        return False
    rec = A.normalize_id(rec or '0')
    if rec != '0' and uid != rec and uid not in (trait_pair_unit_ids or set()):
        return False
    return True


def _char_grown(cid):
    grown, _, ri, _ = _char_grown_bases(cid)
    return grown, ri


def _char_grown_bases(cid):
    """Normal growth, SP growth column, rarity, and whether pilot has SP stats."""
    A = _app()
    cid = A.normalize_id(cid)
    info = A.char_info_map.get(cid) or {}
    ri = str(info.get('rarity', '1'))
    raw = A.char_stat_map.get(cid, {})
    grown = {}
    grown_sp = {}
    for s in A.CHAR_STAT_ORDER:
        st = raw.get(s, (0, 0, 0))
        if isinstance(st, (list, tuple)) and len(st) >= 2:
            grown[s] = A.calc_growth_char(st[0], st[1], ri)
            if len(st) >= 3:
                grown_sp[s] = st[2]
            else:
                grown_sp[s] = st[1]
        else:
            grown[s] = 0
            grown_sp[s] = 0
    has_sp = int(ri) <= 4
    return grown, grown_sp, ri, has_sp


def _ex_detail_applies_to_pair(uid, cid, lc, detail):
    """Whether an EX ability detail's structured (or text) conditions hold for this unit."""
    A = _app()
    uid = A.normalize_id(uid) if uid else None
    cid = A.normalize_id(cid)
    if not isinstance(detail, dict):
        txt = str(detail or '')
        if not uid:
            return True
        return _pilot_bonus_text_applies(uid, cid, _ldc(lc), lc, txt, None)
    txt = str(detail.get('text') or '')
    cond_groups = detail.get('condition_groups') or []
    if cond_groups:
        if not uid:
            return True
        return _msy_ability_cond_meets(uid, cid, lc, cond_groups)
    if not uid or not txt:
        return True
    # Ungated EX chunks still need piloting/tag text gates when present.
    return _pilot_bonus_text_applies(uid, cid, _ldc(lc), lc, txt, detail)


def _collect_supercharged_ex_stat_tiers_for_pair(cid, uid, lc):
    """Supercharged EX 1/2 stat tiers that actually trigger for this unit×pilot.

    Unlike ``collect_supercharged_ex_stat_tiers`` (character sheet / DC max), this skips
    EX sections whose tag/series/unit conditions are not met on ``uid``.
    """
    A = _app()
    cid = A.normalize_id(cid)
    uid = A.normalize_id(uid) if uid else None
    ac = _build_char_ac_calc(cid, lc)
    merged = {}
    for bab in ac:
        if not bab.get('is_ex'):
            continue
        for d2 in bab.get('details') or []:
            if isinstance(d2, dict):
                txt = str(d2.get('text') or '').strip()
            else:
                txt = str(d2 or '').strip()
                d2 = {'text': txt}
            if not txt:
                continue
            slices = A._slice_supercharged_ex_tier_sections(txt)
            if len(slices) < 2:
                continue
            if not _ex_detail_applies_to_pair(uid, cid, lc, d2):
                continue
            for tier, label, chunk in slices:
                add_pct = A._extract_supercharged_ex_tier_chunk_stat_pct(chunk, cid, bab)
                if tier not in merged:
                    merged[tier] = {'label': label or '', 'ex_pct': {s: 0 for s in A.CHAR_STAT_ORDER}}
                for s in A.CHAR_STAT_ORDER:
                    merged[tier]['ex_pct'][s] += add_pct[s]
                if label and len(label) > len(merged[tier]['label'] or ''):
                    merged[tier]['label'] = label
    if len(merged) < 2:
        return []
    return [
        {
            'tier': t,
            'label': A._clean_supercharged_ex_tier_label(merged[t]['label']),
            'ex_pct': dict(merged[t]['ex_pct']),
        }
        for t in sorted(merged.keys())
    ]


def _char_totals_for_pair_max(cid, uid, lc, *, vigor='super'):
    """CP on: conditional + trait % + pair-gated traits when unit matches.

    Supercharged EX tier bonuses apply only at super vigor, and only when the EX
    ability's unit/tag/series conditions are met for this pair.
    """
    A = _app()
    ldc = _calc_lang_data()
    cid = A.normalize_id(cid)
    uid = A.normalize_id(uid)
    char_mode = _msy_char_stat_mode(cid)
    grown, grown_sp, _, _ = _char_grown_bases(cid)
    base = grown_sp if char_mode == 'sp' else grown
    ac = _build_char_ac_calc(cid, lc)
    buckets = A._accumulate_character_trait_percent_buckets(ac, cid, ldc)
    spbn_u, spbn_c, spbn_pair, spen, spen_pair = buckets[0], buckets[1], buckets[2], buckets[3], buckets[4]
    spbs_u, spbs_c, spbs_pair, spes, spes_pair = buckets[5], buckets[6], buckets[7], buckets[8], buckets[9]
    trait_pair_unit_ids = buckets[10]
    pair_ok = _pair_ok_for_unit(uid, cid, trait_pair_unit_ids)
    use_supercharged = str(vigor or 'super') == 'super'
    totals = {}
    if char_mode == 'sp':
        for s in A.CHAR_STAT_ORDER:
            bv = base.get(s, 0)
            pct = spbs_u[s] + spbs_c[s] + spes[s]
            if pair_ok:
                pct += spbs_pair[s] + spes_pair[s]
            totals[s] = bv + math.floor(bv * pct / 100) if bv > 0 else 0
    else:
        ex_tiers = (
            _collect_supercharged_ex_stat_tiers_for_pair(cid, uid, lc)
            if use_supercharged else []
        )
        if ex_tiers and use_supercharged:
            tier = ex_tiers[-1]
            for s in A.CHAR_STAT_ORDER:
                bv = base.get(s, 0)
                pct = spbn_u[s] + spbn_c[s] + tier['ex_pct'][s]
                if pair_ok:
                    pct += spbn_pair[s] + spen_pair[s]
                totals[s] = bv + math.floor(bv * pct / 100) if bv > 0 else 0
        else:
            for s in A.CHAR_STAT_ORDER:
                bv = base.get(s, 0)
                pct = spbn_u[s] + spbn_c[s] + spen[s]
                if pair_ok:
                    pct += spbn_pair[s] + spen_pair[s]
                totals[s] = bv + math.floor(bv * pct / 100) if bv > 0 else 0
    return totals, pair_ok


def _char_totals_for_pair_no_cp(cid, uid, lc):
    """CP off: growth + unconditional trait % only (matches get_character stats)."""
    A = _app()
    ldc = _calc_lang_data()
    cid = A.normalize_id(cid)
    uid = A.normalize_id(uid)
    char_mode = _msy_char_stat_mode(cid)
    grown, grown_sp, _, _ = _char_grown_bases(cid)
    base = grown_sp if char_mode == 'sp' else grown
    ac = _build_char_ac_calc(cid, lc)
    buckets = A._accumulate_character_trait_percent_buckets(ac, cid, ldc)
    trait_pair_unit_ids = buckets[10]
    pair_ok = _pair_ok_for_unit(uid, cid, trait_pair_unit_ids)
    totals = {}
    if char_mode == 'sp':
        spbs_u = buckets[5]
        for s in A.CHAR_STAT_ORDER:
            bv = base.get(s, 0)
            pct = spbs_u[s]
            totals[s] = bv + math.floor(bv * pct / 100) if bv > 0 else 0
    else:
        spbn_u = buckets[0]
        for s in A.CHAR_STAT_ORDER:
            bv = base.get(s, 0)
            pct = spbn_u[s]
            totals[s] = bv + math.floor(bv * pct / 100) if bv > 0 else 0
    return totals, pair_ok


_CHAR_GC_CACHE = {}
_CHAR_SKILL_CRIT_CACHE = {}
_SAC_ATK_PCT_CACHE = {}


def _char_guaranteed_crit(cid, lc, *, vigor='super', cp_on=True, uid=None):
    """Guaranteed crit: passive ability, or Supercharged EX 2 at super vigor (e.g. Shinn).

    When ``uid`` is set, EX2 GC only counts if that EX detail's conditions match the unit.
    """
    if not cp_on or str(vigor or 'super') != 'super':
        return False
    cache_key = (
        _app().normalize_id(cid),
        lc or 'EN',
        str(vigor or 'super'),
        bool(cp_on),
        _app().normalize_id(uid) if uid else '',
    )
    hit = _CHAR_GC_CACHE.get(cache_key)
    if hit is not None:
        return hit
    out = _char_guaranteed_crit_uncached(cid, lc, vigor=vigor, cp_on=cp_on, uid=uid)
    _CHAR_GC_CACHE[cache_key] = out
    return out


def _char_guaranteed_crit_uncached(cid, lc, *, vigor='super', cp_on=True, uid=None):
    """Guaranteed crit: passive ability, or Supercharged EX 2 at super vigor (e.g. Shinn).

    When ``uid`` is set, EX2 GC only counts if that EX detail's conditions match the unit.
    """
    if not cp_on or str(vigor or 'super') != 'super':
        return False
    A = _app()
    cid = A.normalize_id(cid)
    uid = A.normalize_id(uid) if uid else None
    for bab in _build_char_ac_calc(cid, lc):
        if bab.get('is_ex'):
            continue
        for blob_src in (bab, bab.get('sp_replacement') or {}):
            if not blob_src:
                continue
            parts = [str(blob_src.get('name') or '')]
            for d2 in blob_src.get('details') or []:
                parts.append(str((d2 or {}).get('text') or d2 or ''))
            if _GUARANTEED_CRIT_RE.search('\n'.join(parts)):
                return True
    for bab in _build_char_ac_calc(cid, lc):
        if not bab.get('is_ex'):
            continue
        for d2 in bab.get('details') or []:
            if isinstance(d2, dict):
                txt = str(d2.get('text') or '')
            else:
                txt = str(d2 or '')
                d2 = {'text': txt}
            if not txt:
                continue
            if uid and not _ex_detail_applies_to_pair(uid, cid, lc, d2):
                continue
            for tier, _label, chunk in A._slice_supercharged_ex_tier_sections(txt):
                if tier == 2 and _GUARANTEED_CRIT_RE.search(chunk):
                    return True
    return False


def _ability_blob_lines(bab):
    lines = []
    for d2 in bab.get('details') or []:
        if isinstance(d2, dict):
            lines.append(str(d2.get('text') or ''))
        else:
            lines.append(str(d2 or ''))
    return lines


def _char_role(cid):
    info = _app().char_info_map.get(_app().normalize_id(cid)) or {}
    return str(info.get('role', '0'))


def _unit_role(uid):
    info = _app().unit_info_map.get(_app().normalize_id(uid)) or {}
    return str(info.get('role', '0'))


def _char_is_attack_role(cid):
    return _char_role(cid) == _ATTACK_ROLE_ID


def _char_is_support_role(cid):
    return _char_role(cid) == _SUPPORT_ROLE_ID


def _unit_is_attack_role(uid):
    return _unit_role(uid) == _ATTACK_ROLE_ID


def _pilot_role_matches_unit(uid, cid):
    """Only pair pilots whose role matches the unit role (Attack↔Attack, etc.)."""
    return _char_role(cid) == _unit_role(uid)


def _same_role_only_from_kwargs(kwargs):
    v = (kwargs or {}).get('same_role_only')
    if isinstance(v, str):
        return v.lower() in ('1', 'true', 'yes')
    return bool(v)


def _msy_unit_tag_ids(uid, lc):
    A = _app()
    return {
        A.normalize_id(t.get('id'))
        for t in A.resolve_tags(A.unit_lin_map, A.normalize_id(uid), lc, 'unit')
        if t.get('id')
    }


def _msy_char_tag_ids(cid, lc):
    A = _app()
    return {
        A.normalize_id(t.get('id'))
        for t in A.resolve_tags(A.char_lin_map, A.normalize_id(cid), lc, 'char')
        if t.get('id')
    }


def _unit_series_set_id(uid, info=None):
    """SeriesSetId for a unit (global map — not per-lang LANG_DATA)."""
    A = _app()
    uid = A.normalize_id(uid)
    info = info or A.unit_info_map.get(uid) or {}
    raw = A.unit_ser_map.get(uid) or info.get('series_set') or ''
    raw = str(raw).strip()
    return raw if raw and raw not in ('0', 'None') else ''


def _msy_unit_series_ids(uid, lc):
    A = _app()
    uid = A.normalize_id(uid)
    out = set()
    for s in A.resolve_series(_unit_series_set_id(uid), lc):
        sid = A.normalize_id(s.get('id'))
        if sid and sid not in ('', '0'):
            out.add(sid)
    return out


def _msy_match_one_condition(cond, uid, cid, lc):
    A = _app()
    if not isinstance(cond, dict):
        return False
    cid = A.normalize_id(cid)
    uid = A.normalize_id(uid)
    c_id = A.normalize_id(cond.get('id'))
    src = str(cond.get('source') or '')
    typ = str(cond.get('type') or '')
    ut = _msy_unit_tag_ids(uid, lc)
    usr = _msy_unit_series_ids(uid, lc)
    ct = _msy_char_tag_ids(cid, lc)
    char_info = A.char_info_map.get(cid) or {}
    char_series = set()
    for s in (char_info.get('series') or []):
        if isinstance(s, dict) and s.get('id'):
            char_series.add(A.normalize_id(s['id']))
    if src == 'unit_ids':
        return uid == c_id
    if src == 'character_ids':
        return cid == c_id
    if src == 'character_series':
        return c_id in char_series
    if src in ('char_tags',) or typ == 'character':
        return c_id in ct
    if src in ('unit_tags', 'group_tags') or typ == 'unit':
        return c_id in ut
    if typ == 'series' or src == 'series':
        if src == 'character_series':
            return c_id in char_series
        return c_id in usr
    if typ == 'unit_role' or src == 'types':
        rid = str(c_id or '').replace('role_', '')
        info = A.unit_info_map.get(uid) or {}
        return str(info.get('role', '0')) == rid
    return False


def _msy_condition_group_matches(uid, cid, lc, grp):
    conds = (grp or {}).get('conditions') or []
    if not conds:
        return True
    tag_conds = [c for c in conds if str((c or {}).get('source') or '') in ('unit_tags', 'group_tags')]
    other = [c for c in conds if c not in tag_conds]
    if any(str((c or {}).get('join') or '') in ('and', 'or') for c in conds if isinstance(c, dict)):
        acc = None
        for c in conds:
            if not isinstance(c, dict):
                continue
            ok = _msy_match_one_condition(c, uid, cid, lc)
            j = str(c.get('join') or '')
            if acc is None:
                acc = ok
            elif j == 'or':
                acc = acc or ok
            else:
                acc = acc and ok
        return True if acc is None else acc
    tag_part = (not tag_conds) or any(_msy_match_one_condition(c, uid, cid, lc) for c in tag_conds)
    other_part = (not other) or all(_msy_match_one_condition(c, uid, cid, lc) for c in other)
    return tag_part and other_part


def _msy_ability_cond_meets(uid, cid, lc, cond_groups):
    if not cond_groups:
        return True
    return all(_msy_condition_group_matches(uid, cid, lc, grp) for grp in cond_groups)


def _pilot_tag_affinity_matches_unit(uid, lc, text, detail=None):
    A = _app()
    if not A._trait_detail_implies_piloting_tag_affinity(text):
        return False
    d = detail if isinstance(detail, dict) else {'text': text}
    names = A._collect_detail_lineage_tag_names(d)
    if names:
        return A._unit_has_any_lineage_tag(uid, lc, names)
    return False


def _pilot_bonus_text_applies(uid, cid, ld, lc, text, detail=None):
    """Whether a pilot ability line's dmg/crit bonus applies to this unit (mirrors DC)."""
    A = _app()
    uid = A.normalize_id(uid)
    txt = str(text or '')
    if not txt:
        return False
    # Prefer structured conditions on the detail (tag AND series, unit id, etc.).
    if isinstance(detail, dict):
        cond_groups = detail.get('condition_groups') or []
        if cond_groups:
            return _msy_ability_cond_meets(uid, cid, lc, cond_groups)
    if _pilot_tag_affinity_matches_unit(uid, lc, txt, detail):
        return True
    if re.search(r'when piloting character', txt, re.I):
        if re.search(
            r'grant \+\d+% ATK and DEF|grants \+\d+% ATK and DEF|same squad|in your squad',
            txt, re.I,
        ):
            return True
    # Supercharged EX / "when piloting … specified tag and series" without structured
    # groups must not auto-pass — require a concrete unit/tag match when gated.
    if not re.search(r'when piloting|搭乘|搭乗', txt, re.I):
        return True
    if A._trait_line_is_supercharged_ex_section(txt) or re.search(
        r'specified\s+tag|指定(?:的)?標[籤签]|指定タグ|特定のタグ', txt, re.I,
    ):
        # Text-only gate: need lineage/tag affinity or a named unit match.
        if _pilot_tag_affinity_matches_unit(uid, lc, txt, detail):
            return True
        return A._pilot_text_targets_unit(uid, ld, txt)
    return A._pilot_text_targets_unit(uid, ld, txt)


def _char_pilot_dmg_bonuses(cid, uid, lc, *, cp_on=True):
    """Pilot passive dmg/crit bonuses for a specific unit×pilot pair (DC rules)."""
    A = _app()
    ld = _ldc(lc)
    uid = A.normalize_id(uid)
    cid = A.normalize_id(cid)
    is_attack = _char_is_attack_role(cid)
    unit_is_attack = _unit_role(uid) == '1'
    dmg_dealt = crit_up = 0
    for bab in _build_char_ac_calc(cid, lc):
        for src in _iter_char_ability_active(bab, cid):
            for d2 in src.get('details') or []:
                if isinstance(d2, dict):
                    txt = str(d2.get('text') or '')
                    cond_groups = d2.get('condition_groups') or []
                else:
                    txt = str(d2 or '')
                    cond_groups = []
                if not txt:
                    continue
                has_cond = bool(cond_groups) or (
                    not A._trait_line_is_supercharged_ex_section(txt)
                    and bool(re.search(r'when\s+|if\s+|搭乗|時', txt, re.I))
                )
                if has_cond:
                    if not cp_on:
                        continue
                    if cond_groups:
                        if not _msy_ability_cond_meets(uid, cid, lc, cond_groups):
                            continue
                    elif not _pilot_bonus_text_applies(uid, cid, ld, lc, txt, d2 if isinstance(d2, dict) else None):
                        continue
                elif not is_attack:
                    continue
                elif unit_is_attack and is_attack and re.search(
                    r'support attack|counter attack|ally|squad member|teammate|same squad',
                    txt, re.I,
                ) and not re.search(r'when piloting|搭乘|搭乗', txt, re.I):
                    continue
                for m in _DMG_DEALT_RE.finditer(txt):
                    for g in m.groups():
                        if g:
                            dmg_dealt += int(g)
                            break
                for m in _CRIT_DMG_RE.finditer(txt):
                    for g in m.groups():
                        if g:
                            crit_up = max(crit_up, int(g))
    return dmg_dealt, crit_up


_CHAR_SKILL_BONUS_CACHE = {}
_CHAR_SKILL_BONUS_CACHE_MAX = 4096


def _char_skill_bonuses(cid, lc):
    A = _app()
    ld = _ldc(lc)
    cid = A.normalize_id(cid)
    cache_key = (str(cid), str(lc or 'EN'))
    hit = _CHAR_SKILL_BONUS_CACHE.get(cache_key)
    if hit is not None:
        return hit
    dmg_by_base = {}
    atk_pct = 0
    fs = [x for x in A.extract_data_list(A.char_skill) if A.normalize_id(x.get('CharacterId', '')) == cid]
    seen = set()
    for sk in sorted(fs, key=lambda x: int(x.get('SortOrder', 0))):
        sid = A.normalize_id(sk.get('CharacterSkillId') or sk.get('SkillId') or '')
        if not sid or sid in seen or sid == '0':
            continue
        seen.add(sid)
        resolved = A.resolve_char_skill(sid, ld, int(sk.get('SortOrder', 0)), False)
        name = str(resolved.get('name') or '')
        base = re.sub(r'\s*LV\s*\d+\s*$', '', name, flags=re.I).strip().lower()
        blob = '\n'.join(
            str(x.get('text') if isinstance(x, dict) else x or '')
            for x in (resolved.get('details') or [])
        ) + '\n' + str(resolved.get('desc') or '')
        sk_dmg = 0
        for m in _SKILL_DMG_RE.finditer(blob):
            g = m.group(m.lastindex)
            if g and str(g).isdigit():
                sk_dmg = max(sk_dmg, int(g))
        if sk_dmg > 0:
            dmg_by_base[base] = max(dmg_by_base.get(base, 0), sk_dmg)
        for m in _SKILL_ATK_RE.finditer(blob):
            g = m.group(m.lastindex)
            if g and str(g).isdigit():
                atk_pct = max(atk_pct, int(g))
    return _cache_put_bounded(
        _CHAR_SKILL_BONUS_CACHE,
        cache_key,
        (sum(dmg_by_base.values()), atk_pct),
        _CHAR_SKILL_BONUS_CACHE_MAX,
    )


def _char_active_skill_dmg_bonuses(cid, lc):
    """Damage-dealt % from auto-enabled active skills only (matches _dcGetActiveSkillBonuses)."""
    stat_mode = _msy_char_stat_mode(cid)
    rows = _msy_char_skill_rows(cid, lc)
    active_ids = _msy_auto_active_skill_ids(cid, lc)
    dmg_by_base = {}
    for row in _msy_pilot_skills_visible(stat_mode, rows):
        sid = row['id']
        if sid not in active_ids:
            continue
        rsk = _msy_resolve_skill_for_mode(row, rows, stat_mode)
        name = str(rsk.get('name') or '')
        base = _msy_skill_base_name(name)
        blob = _msy_skill_blob(rsk)
        sk_dmg = 0
        for m in _SKILL_DMG_RE.finditer(blob):
            g = m.group(m.lastindex)
            if g and str(g).isdigit():
                sk_dmg = max(sk_dmg, int(g))
        if sk_dmg > 0:
            dmg_by_base[base] = max(dmg_by_base.get(base, 0), sk_dmg)
    return sum(dmg_by_base.values())


def _weapon_pow_lv_to_max_pct(lv):
    try:
        i = int(lv) - 1
    except (TypeError, ValueError):
        return 0
    return _POW_LV_MAX_PCT[i] if 0 <= i < len(_POW_LV_MAX_PCT) else 0


def _hp_power_direction_higher(txt):
    """True = scales with high/remaining HP; False = scales with low remaining HP."""
    s = str(txt or '')
    low = bool(re.search(
        r'(?:^|[^\w])lower(?:[^\w]|$)|With\s+Less|Less\s+Remaining\s+HP|少ない|越低',
        s, re.I,
    ))
    high = bool(re.search(
        r'(?:^|[^\w])higher(?:[^\w]|$)|With\s+More|More\s+Remaining\s+HP|多い|越高',
        s, re.I,
    ))
    if low and not high:
        return False
    return True


def _parse_weapon_scaling_traits(trait_lines, *, include_ssp=True, ssp_weapon=False):
    """Mirror static/js/app.js _dcParseWeaponTraits power-scaling fields.

    Custom Core "Maximum Up N%" is applied like ``_dcApplySspCorePowBonus``:
    SSP-only weapons add to dist_core (sums with HP/MP/dist in final power);
    otherwise stack onto the active HP/MP bucket when present.
    """
    del include_ssp  # traits list is already filtered by caller for SSP mode
    dist_power = hp_power = mp_power = dist_core = 0
    hp_power_higher = True
    ssp_core_bonus = 0
    for raw in trait_lines or []:
        txt = str(raw or '').replace('\n', ' ')
        if not txt:
            continue
        # Collect Maximum Up even when other patterns also appear on the line.
        for name, pat in _WEAPON_TRAIT_PATTERNS:
            if not name.startswith('core'):
                continue
            m = pat.search(txt)
            if not m:
                continue
            g = next((x for x in m.groups() if x is not None), None)
            if g and str(g).isdigit():
                ssp_core_bonus = max(ssp_core_bonus, int(g))
            break
        matched = False
        for name, pat in _WEAPON_TRAIT_PATTERNS:
            if name.startswith('core'):
                continue
            m = pat.search(txt)
            if not m:
                continue
            g = m.group(1) if m.lastindex else None
            if g is None and name == 'mp_lv_en':
                p = 0
            elif g and str(g).isdigit():
                p = _weapon_pow_lv_to_max_pct(g) if 'lv' in name else int(g)
            elif name == 'mp_lv_en':
                p = 0
            else:
                continue
            matched = True
            if name.startswith('dist'):
                dist_power = max(dist_power, p)
            elif name.startswith('hp'):
                hp_power = max(hp_power, p)
                if not _hp_power_direction_higher(txt):
                    hp_power_higher = False
            elif name.startswith('mp'):
                mp_power = max(mp_power, p)
            break
        if matched:
            continue
    # Mirror JS _dcApplySspCorePowBonus
    if ssp_core_bonus:
        if ssp_weapon:
            dist_core += ssp_core_bonus
        elif mp_power > 0:
            mp_power += ssp_core_bonus
        elif hp_power > 0:
            hp_power += ssp_core_bonus
        else:
            dist_core += ssp_core_bonus
    return {
        'dist_power_max': dist_power,
        'hp_power_max': hp_power,
        'hp_power_higher': hp_power_higher,
        'mp_power_max': mp_power,
        'dist_core_max': dist_core,
    }


def _weapon_trait_lines(ws, wm, uid, ld, lc, stat_mode, level_idx=-1):
    """Collect weapon trait text blobs for a level (DC-style)."""
    A = _app()
    lines = []
    levels = ws.get('levels') or {}
    if isinstance(levels, dict) and levels:
        keys = sorted(int(k) for k in levels.keys() if str(k).isdigit())
        if level_idx >= 0 and keys:
            li = keys[min(max(0, level_idx), len(keys) - 1)]
            lv = levels.get(li) or levels.get(str(li)) or {}
            for tr in (lv.get('traits') or []):
                lines.append(str(tr or ''))
        else:
            for k in keys:
                lv = levels.get(k) or levels.get(str(k)) or {}
                for tr in (lv.get('traits') or []):
                    lines.append(str(tr or ''))
    elif isinstance(levels, list) and levels:
        if level_idx >= 0:
            lv = levels[min(max(0, level_idx), len(levels) - 1)] or {}
            for tr in (lv.get('traits') or []):
                lines.append(str(tr or ''))
        else:
            for lv in levels:
                for tr in ((lv or {}).get('traits') or []):
                    lines.append(str(tr or ''))
    for tr in (ws.get('traits') or []):
        lines.append(str(tr or ''))
    sm = (stat_mode or 'normal').strip().lower()
    if sm == 'ssp':
        wid = A.normalize_id(wm.get('id'))
        mwid = A.normalize_id(wm.get('main_weapon_id') or '0')
        wtdm = ld.get('weapon_trait_detail_map', {}) or {}
        ccl = '[Custom Core Effect] ' if (lc or 'EN').upper() == 'EN' else '[Custom Core效果] '
        for cid2 in (wid, mwid):
            if not cid2 or cid2 == '0':
                continue
            for tid in A.unit_ssp_weapon_effect_map.get(cid2) or []:
                tt = wtdm.get(tid, '')
                if tt:
                    ft = ccl + tt
                    if ft not in lines:
                        lines.append(ft)
            break
    return lines


def _ssp_power_bonus(wid, wm):
    A = _app()
    bonus = 0
    wid = A.normalize_id(wid)
    mwid = A.normalize_id(wm.get('main_weapon_id') or '0')
    for cid2 in (wid, mwid):
        if not cid2 or cid2 == '0':
            continue
        for enh in A.unit_ssp_weapon_enhance_map.get(cid2) or []:
            if str(enh.get('type')) == '1':
                bonus += int(enh.get('value', 0) or 0)
        break
    return bonus


def _weapon_level_row(ws, level_idx):
    levels = ws.get('levels') or {}
    if isinstance(levels, dict) and levels:
        keys = sorted(int(k) for k in levels.keys() if str(k).isdigit())
        if not keys:
            return {'power': int(ws.get('power', 0) or 0), 'critical': int(ws.get('critical', 0) or 0)}
        li = keys[min(max(0, level_idx), len(keys) - 1)]
        lv = levels.get(li) or levels.get(str(li)) or {}
        return {
            'power': int(lv.get('power', 0) or ws.get('power', 0) or 0),
            'critical': int(lv.get('critical', 0) or ws.get('critical', 0) or 0),
        }
    if isinstance(levels, list) and levels:
        lv = levels[min(max(0, int(level_idx or 0)), len(levels) - 1)] or {}
        return {
            'power': int(lv.get('power', 0) or ws.get('power', 0) or 0),
            'critical': int(lv.get('critical', 0) or ws.get('critical', 0) or 0),
        }
    return {'power': int(ws.get('power', 0) or 0), 'critical': int(ws.get('critical', 0) or 0)}


def _computed_weapon_power_at_level(ws, wm, uid, ld, lc, stat_mode, level_idx, *, for_select=False):
    """ceil(basePower * (1 + traitPct/100)) + SSP flat — matches DC.

    for_select=True: battle-start full HP — exclude lower-remaining-HP POW (auto-pick / BSP).
    """
    lv = _weapon_level_row(ws, level_idx)
    base = int(lv.get('power', 0) or 0)
    wid = _app().normalize_id(wm.get('id'))
    traits = _parse_weapon_scaling_traits(
        _weapon_trait_lines(ws, wm, uid, ld, lc, stat_mode, level_idx=level_idx),
        ssp_weapon=_weapon_is_ssp_weapon(wid, wm),
    )
    trait_dist = min(100, traits['dist_power_max'] + traits['dist_core_max'])
    hp_pct = int(traits['hp_power_max'] or 0)
    if for_select and traits.get('hp_power_higher') is False:
        hp_pct = 0
    trait_scale = hp_pct + int(traits['mp_power_max'] or 0)
    # Match DC select/damage integer path (floor) for for_select; keep ceil for legacy peak.
    if for_select:
        scaled = math.floor(base * (100 + trait_dist + trait_scale) / 100)
    else:
        scaled = math.ceil(base * (1 + (trait_dist + trait_scale) / 100))
    ssp_flat = _ssp_power_bonus(wm.get('id'), wm) if stat_mode == 'ssp' else 0
    return scaled + ssp_flat


def _best_weapon_level_index(ws, wm, uid, ld, lc, stat_mode):
    levels = ws.get('levels') or {}
    if isinstance(levels, dict) and levels:
        keys = sorted(int(k) for k in levels.keys() if str(k).isdigit())
        if not keys:
            return 0
        best_pow = -1
        best_j = 0
        best_raw = -1
        for j, k in enumerate(keys):
            p = _computed_weapon_power_at_level(
                ws, wm, uid, ld, lc, stat_mode, j, for_select=True,
            )
            raw = int((levels.get(k) or levels.get(str(k)) or {}).get('power', 0) or 0)
            if p > best_pow or (p == best_pow and (raw > best_raw or (raw == best_raw and j > best_j))):
                best_pow, best_j, best_raw = p, j, raw
        return best_j
    if isinstance(levels, list) and levels:
        best_pow = -1
        best_j = 0
        best_raw = -1
        for j, lv in enumerate(levels):
            p = _computed_weapon_power_at_level(
                ws, wm, uid, ld, lc, stat_mode, j, for_select=True,
            )
            raw = int((lv or {}).get('power', 0) or 0)
            if p > best_pow or (p == best_pow and (raw > best_raw or (raw == best_raw and j > best_j))):
                best_pow, best_j, best_raw = p, j, raw
        return best_j
    return 0


def _weapon_def_debuff_components(ws, wm, uid, ld, lc, stat_mode, pep_def_dn=0):
    """Return (base_pct, supercharged_only_pct) with optional PEP additive on def_dn."""
    A = _app()
    base_m = vig_m = 0

    def _accum(text):
        nonlocal base_m, vig_m
        b, v = A.parse_enemy_def_debuff_pcts_from_trait_text(str(text or ''))
        if pep_def_dn and b:
            b = min(100, b + pep_def_dn)
        if pep_def_dn and v:
            v = min(100, v + pep_def_dn)
        base_m = max(base_m, b)
        vig_m = max(vig_m, v)

    for tr in (ws.get('traits') or []):
        _accum(tr)
    levels = ws.get('levels') or {}
    level_rows = levels.values() if isinstance(levels, dict) else levels
    for lv in level_rows or []:
        if isinstance(lv, dict):
            for tr in (lv.get('traits') or []):
                _accum(tr)
    for line in _weapon_trait_lines(ws, wm, uid, ld, lc, stat_mode):
        _accum(line)
    return base_m, vig_m


def _effective_def_debuff_pct(ws, wm, uid, ld, lc, stat_mode, vigor, pep_def_dn=0):
    base_m, vig_m = _weapon_def_debuff_components(ws, wm, uid, ld, lc, stat_mode, pep_def_dn)
    use_super = (vigor or 'super') == 'super'
    raw = max(base_m, vig_m if use_super else base_m)
    return min(_DEF_DEBUFF_CAP, max(0, int(raw)))


def _collect_pilot_pep_bonuses(cid, uid, lc):
    """Pilot weapon-effect PEP for this unit×pilot (not recommend UR)."""
    A = _app()
    ld = _ldc(lc)
    uid = A.normalize_id(uid)
    cid = A.normalize_id(cid)
    merged = {}
    for bab in _build_char_ac_calc(cid, lc):
        for src in _iter_char_ability_active(bab, cid):
            for d2 in src.get('details') or []:
                if isinstance(d2, dict):
                    txt = str(d2.get('text') or '')
                    detail = d2
                else:
                    txt = str(d2 or '')
                    detail = None
                if not txt:
                    continue
                if not re.search(
                    r'when\s+piloting|搭乘|搭乗|weapon effects by|武装効果値が\d+%加算|武裝效果值增加\d+%|武裝效果.*?增加\d+%',
                    txt, re.I,
                ):
                    continue
                if not _pilot_bonus_text_applies(uid, cid, ld, lc, txt, detail):
                    continue
                for k, v in A._parse_pilot_weapon_effect_additive_from_text(txt, uid, ld).items():
                    merged[k] = max(merged.get(k, 0), v)
    return merged


def _parse_pep_squad_line_stats(txt):
    """Parse squad-style ATK bonus lines for pilot-exclusive passives (mirrors app.js _scParseSquadLineStats)."""
    raw = str(txt or '').replace('\r', '')
    t = re.sub(r'\s+', ' ', raw)
    m = re.search(
        r'increase own ATK by (\d+)%[\s\S]*?\(up to (\d+)%\)', t, re.I,
    )
    if m:
        return {'kind': 'dual_stack_atk', 'max': int(m.group(2) or 0)}
    if re.search(r'(?:\[condition\s*1\]|【條件1】|【条件1】)', raw, re.I):
        m = re.search(r'自身の攻撃力が(\d+)%上昇（最大(\d+)%）', raw)
        if m:
            return {'kind': 'dual_stack_atk', 'max': int(m.group(2) or 0)}
        m = re.search(r'自身攻擊力提升(\d+)%（最高(\d+)%）', raw)
        if m:
            return {'kind': 'dual_stack_atk', 'max': int(m.group(2) or 0)}
    m = re.search(r'Increase ATK by (\d+)% \(up to (\d+)%\)', t, re.I)
    if m:
        return {'kind': 'stack_atk', 'max': int(m.group(2) or 0)}
    m = re.search(r'攻撃力が(\d+)%上昇（最大(\d+)%）', raw)
    if m:
        return {'kind': 'stack_atk', 'max': int(m.group(2) or 0)}
    m = re.search(r'自身攻擊力提升(\d+)%（最高(\d+)%）', raw)
    if m:
        return {'kind': 'stack_atk', 'max': int(m.group(2) or 0)}
    m = re.search(r'increases ATK and DEF by (\d+)%', t, re.I)
    if m:
        return {'kind': 'flat_ad', 'flat': int(m.group(1) or 0)}
    m = re.search(r'(?:also\s+)?(?:grant|grants)\s+\+(\d+)%\s+ATK\s+and\s+DEF', t, re.I)
    if m:
        return {'kind': 'flat_ad', 'flat': int(m.group(1) or 0)}
    m = re.search(r'increases? ATK by (\d+)%', t, re.I)
    if m and not re.search(r'\(up to \d+%\)', t, re.I):
        return {'kind': 'flat_atk', 'flat': int(m.group(1) or 0)}
    m = re.search(r'攻撃力.*?(\d+)%', raw)
    if m and re.search(r'上昇|提升|アップ', raw) and not re.search(r'最大|最高|up to', raw, re.I):
        return {'kind': 'flat_atk', 'flat': int(m.group(1) or 0)}
    return None


def _pilot_pep_unit_stat_bonus_pct(cid, uid, lc, *, cp_on=True, pair_ok=False):
    """Pilot-exclusive MS ATK % for this unit×pilot (max-damage: stack caps at max)."""
    A = _app()
    uid = A.normalize_id(uid)
    cid = A.normalize_id(cid)
    ld = _ldc(lc)
    atk_pct = 0

    if not (cp_on and pair_ok):
        row = (A.CHAR_PAIR_UNIT_STAT_MOD_PCT.get(cid) or {}).get(uid)
        if row:
            atk_pct += int(row.get('atk_pct') or 0) if isinstance(row, dict) else 0

    for bab in _build_char_ac_calc(cid, lc):
        for src in _iter_char_ability_active(bab, cid):
            for d2 in src.get('details') or []:
                if isinstance(d2, dict):
                    txt = str(d2.get('text') or '')
                    detail = d2
                else:
                    txt = str(d2 or '')
                    detail = None
                if not txt:
                    continue
                if not re.search(r'when piloting|搭乘|搭乗', txt, re.I):
                    continue
                if not _pilot_bonus_text_applies(uid, cid, ld, lc, txt, detail):
                    continue
                parsed = _parse_pep_squad_line_stats(txt)
                if parsed:
                    kind = parsed.get('kind')
                    if kind in ('stack_atk', 'dual_stack_atk'):
                        atk_pct += int(parsed.get('max') or 0)
                    elif kind in ('flat_atk', 'flat_ad'):
                        atk_pct += int(parsed.get('flat') or 0)
                    continue
                for m in re.finditer(
                    r'(?:increase|increases|提升|上昇).*?(?:own )?(?:MS )?ATK(?:ack)?(?: and DEF)? by (\d+)\s*%',
                    txt, re.I,
                ):
                    atk_pct += int(m.group(1) or 0)
    return max(0, atk_pct)


def _msy_pilot_unit_affinities(cid, uid, lc):
    """Tag/series-affinity ability lines that match this unit×pilot pair (for MSY UI).

    Uses UI-language ability text (not CALC_LANG/EN) so Top 10 / MSY cards localize.
    Only the active SP (or normal) form is shown — never both.
    """
    A = _app()
    uid = A.normalize_id(uid)
    cid = A.normalize_id(cid)
    lc = (lc or 'EN').upper()
    if lc == 'JP':
        lc = 'JA'
    unit_tag_map = {}
    for t in A.resolve_tags(A.unit_lin_map, uid, lc, 'unit'):
        nm = (t.get('name') or '').strip()
        if nm:
            unit_tag_map[nm.lower()] = nm
    unit_series_map = _unit_series_name_map(uid, lc)
    if not unit_tag_map and not unit_series_map:
        return []
    out = []
    seen = set()
    for bab in _build_char_ac_for_lang(cid, lc):
        for src in _iter_char_ability_active(bab, cid):
            ab_name = str(src.get('name') or bab.get('name') or '').strip()
            for d2 in src.get('details') or []:
                if not isinstance(d2, dict):
                    continue
                txt = str(d2.get('text') or '').strip()
                if not txt:
                    continue
                # Tag-only / series-only / "tags or series" (OR) — collect every
                # matching condition type. Barbatos×Argi is series-only (no Mercenary tag).
                is_tag = A._trait_detail_implies_piloting_tag_affinity(txt)
                is_series = _implies_piloting_series_affinity(txt)
                if not is_tag and not is_series:
                    continue
                matched = []
                seen_m = set()
                if is_tag:
                    for rn in A._collect_detail_lineage_tag_names(d2):
                        disp = unit_tag_map.get(str(rn).strip().lower())
                        if disp and disp not in seen_m:
                            seen_m.add(disp)
                            matched.append(disp)
                if is_series or (is_tag and _collect_detail_series_names(d2)):
                    for rn in _collect_detail_series_names(d2):
                        disp = unit_series_map.get(str(rn).strip().lower())
                        if disp and disp not in seen_m:
                            seen_m.add(disp)
                            matched.append(disp)
                if not matched:
                    continue
                key = (ab_name, tuple(sorted(matched)), txt[:120])
                if key in seen:
                    continue
                seen.add(key)
                out.append({
                    'ability': ab_name,
                    'tags': matched,
                    'detail': txt,
                })
    return out


def _pilot_affinity_weapon_crit(cid, uid, lc):
    """Tag-affinity ACC/Crit bonuses from the ranked pilot (CP on)."""
    A = _app()
    ld = _ldc(lc)
    uid = A.normalize_id(uid)
    cid = A.normalize_id(cid)
    out = 0
    for bab in _build_char_ac_calc(cid, lc):
        for src in _iter_char_ability_active(bab, cid):
            for d2 in src.get('details') or []:
                if not isinstance(d2, dict):
                    continue
                txt = str(d2.get('text') or '')
                if not A._trait_detail_implies_piloting_tag_affinity(txt):
                    continue
                names = A._collect_detail_lineage_tag_names(d2)
                if names and not A._unit_has_any_lineage_tag(uid, lc, names):
                    continue
                row = A._extract_pilot_weapon_stat_pct_from_text(txt)
                out = max(out, int(row.get('crit') or 0))
    return out


@lru_cache(maxsize=8192)
def _char_skill_crit_rate(cid, lc):
    cache_key = (_app().normalize_id(cid), lc or 'EN')
    hit = _CHAR_SKILL_CRIT_CACHE.get(cache_key)
    if hit is not None:
        return hit
    out = _char_skill_crit_rate_uncached(cid, lc)
    _CHAR_SKILL_CRIT_CACHE[cache_key] = out
    return out


def _char_skill_crit_rate_uncached(cid, lc):
    stat_mode = _msy_char_stat_mode(cid)
    rows = _msy_char_skill_rows(cid, lc)
    active_ids = _msy_auto_active_skill_ids(cid, lc)
    crit = 0
    for row in _msy_pilot_skills_visible(stat_mode, rows):
        sid = row['id']
        if sid not in active_ids:
            continue
        rsk = _msy_resolve_skill_for_mode(row, rows, stat_mode)
        blob = _msy_skill_blob(rsk)
        for m in _SKILL_CRIT_RE.finditer(blob):
            for g in m.groups():
                if g and str(g).isdigit():
                    crit = max(crit, int(g))
    return crit


def _weapon_grants_guaranteed_crit(ws, wm, uid, ld, lc, stat_mode):
    for line in _weapon_trait_lines(ws, wm, uid, ld, lc, stat_mode):
        if _GUARANTEED_CRIT_RE.search(str(line or '')):
            return True
    return False


_WEAPON_CRIT_DMG_RE = re.compile(
    r'Increase\s+(?:own\s+)?Critical\s+Damage(?:\s+dealt)?\s+by\s+(\d+)\s*%|'
    r'自身爆擊損傷提升(\d+)%|'
    r'自身のクリティカルダメージが(\d+)%上昇',
    re.I,
)


def _weapon_crit_dmg_up(wpn, uid, lc, stat_mode):
    """Weapon trait Critical Damage Up % (e.g. Infinite Justice EX blade +35%)."""
    if not wpn:
        return 0
    out = 0
    for line in _weapon_trait_lines(
        wpn.get('ws'), wpn.get('wm'), uid, _ldc(lc), lc, stat_mode,
    ):
        for m in _WEAPON_CRIT_DMG_RE.finditer(str(line or '')):
            for g in m.groups():
                if g and str(g).isdigit():
                    out = max(out, int(g))
    return out


def _unit_crit_dmg_up(uid, lc, *, cp_on=True, stat_mode='ssp'):
    """Unit ability Critical Damage Up % (e.g. Destiny Critical Damage Boost +20%)."""
    A = _app()
    uid = A.normalize_id(uid)
    ld = _ldc(lc)
    sm = str(stat_mode or 'normal').strip().lower()
    out = 0
    try:
        entries = A._unit_ability_entries_for_weapon_range(uid, ld, lc, sm) or []
    except Exception:
        entries = []
    for bab in entries:
        for d2 in bab.get('details') or []:
            if isinstance(d2, dict):
                txt = str(d2.get('text') or '')
                cond_groups = d2.get('condition_groups') or []
            else:
                txt = str(d2 or '')
                cond_groups = []
            if not txt:
                continue
            if cond_groups:
                if not cp_on:
                    continue
                if not _msy_ability_cond_meets(uid, None, lc, cond_groups):
                    continue
            for m in _CRIT_DMG_RE.finditer(txt):
                for g in m.groups():
                    if g and str(g).isdigit():
                        out += int(g)
                        break
            for m in _WEAPON_CRIT_DMG_RE.finditer(txt):
                for g in m.groups():
                    if g and str(g).isdigit():
                        # Avoid double-count when both REs hit the same EN line.
                        if not _CRIT_DMG_RE.search(txt):
                            out += int(g)
                        break
    return out


def _pair_guaranteed_crit(uid, cid, lc, wpn, crit_rate, *, vigor='super'):
    if _char_guaranteed_crit(cid, lc, vigor=vigor, cp_on=True, uid=uid):
        return True
    if wpn and _weapon_grants_guaranteed_crit(
        wpn.get('ws'), wpn.get('wm'), uid, _ldc(lc), lc, _unit_stat_mode(
            str((_app().unit_info_map.get(_app().normalize_id(uid)) or {}).get('rarity', '1')),
            uid=uid,
        ),
    ):
        return True
    return int(crit_rate or 0) >= 100


def _weapon_entry_power(ws):
    power = int(ws.get('power', 0) or 0)
    levels = ws.get('levels') or {}
    if isinstance(levels, dict) and levels:
        mx_lv = max(int(k) for k in levels.keys() if str(k).isdigit())
        power = max(power, int((levels.get(mx_lv) or levels.get(str(mx_lv)) or {}).get('power', 0) or 0))
    return power


def _best_ranking_weapon(uid, stat_mode, lc):
    """Highest computed-power non-map weapon (active + normal), matching Damage Simulator."""
    del stat_mode  # per-weapon stat mode (SSP when weapon is SSP)
    A = _app()
    ldc = _ldc(lc)
    uid = A.normalize_id(uid)
    info = A.unit_info_map.get(uid) or {}
    ri = str(info.get('rarity', '1'))
    wtm = ldc.get('weapon_trait_map', {}) or {}
    wcm = ldc.get('weapon_capability_map', {}) or {}
    wtdm = ldc.get('weapon_trait_detail_map', {}) or {}
    best = None
    best_power = -1
    for wp in A.unit_weapon_map.get(uid, []) or []:
        wid = A.normalize_id(wp.get('id'))
        wm = A.weapon_info_map.get(wid, {})
        wt = str(wm.get('weapon_type', '1') or '1')
        if wt == '3':
            continue
        sm = _unit_stat_mode(ri, wid=wid, wm=wm, info=info, uid=uid)
        try:
            ws = A.resolve_weapon_stats(
                wm, A.weapon_status_map, A.weapon_correction_map,
                wtm, wcm, A.growth_pattern_map, A.weapon_trait_change_map, wtdm,
                wid=wid, lang_code=lc, unit_id=uid,
            )
        except Exception:
            continue
        lv_idx = _best_weapon_level_index(ws, wm, uid, ldc, lc, sm)
        # Auto-pick at assumed full HP (exclude lower-remaining-HP POW) — matches /cal.
        power = _computed_weapon_power_at_level(
            ws, wm, uid, ldc, lc, sm, lv_idx, for_select=True,
        )
        if power <= 0:
            continue
        lv_row = _weapon_level_row(ws, lv_idx)
        if power > best_power:
            best_power = power
            best = {
                'wid': wid, 'wm': wm, 'ws': ws, 'power': power,
                'wpn_lv': lv_idx,
                'base_crit': int(lv_row.get('critical', 0) or 0),
                'attr': wm.get('attack_attribute', '1'), 'weapon_type': wt,
                'stat_mode': sm,
            }
    return best


def _best_ex_weapon(uid, stat_mode, lc):
    """Legacy alias — ranking uses best non-map weapon, not EX-only."""
    return _best_ranking_weapon(uid, stat_mode, lc)


_UNIT_ATK_BASE_CACHE = {}
_UNIT_ATK_BASE_CACHE_MAX = 4096


def _unit_atk_base(uid, info, stat_mode, lc, *, cp_on=True):
    """Max-LB unit ATK before pair % — same for every pilot of this unit."""
    A = _app()
    uid = A.normalize_id(uid)
    key = (str(uid), str(stat_mode or ''), str(lc or 'EN'), bool(cp_on))
    hit = _UNIT_ATK_BASE_CACHE.get(key)
    if hit is not None:
        return hit
    ldc = _ldc(lc)
    block = A._unit_max_lb_stat_block(uid, info, A.unit_stat_map.get(uid, {}), ldc)
    if not block:
        unit_atk = 0.0
    else:
        fs = A._unit_lb_row_to_api(block, stat_mode, bool(cp_on))
        unit_atk = float(fs.get('ATK', 0) or 0)
    return _cache_put_bounded(
        _UNIT_ATK_BASE_CACHE, key, unit_atk, _UNIT_ATK_BASE_CACHE_MAX
    )


def _unit_atk_max(uid, info, stat_mode, lc, cid, pair_ok, *, cp_on=True):
    A = _app()
    unit_atk = _unit_atk_base(uid, info, stat_mode, lc, cp_on=cp_on)
    row = (A.CHAR_PAIR_UNIT_STAT_MOD_PCT.get(A.normalize_id(cid)) or {}).get(A.normalize_id(uid))
    if cp_on and pair_ok and row:
        atk_pct = int(row.get('atk_pct') or 0) if isinstance(row, dict) else (int(row) if isinstance(row, int) else 0)
        if atk_pct:
            unit_atk = math.floor(unit_atk * (100 + atk_pct) / 100)
    return unit_atk


_unit_weapon_cache = {}
_char_pair_cache = {}
# Shared by gunicorn worker threads / BSP background refresh. Dict FIFO eviction is not
# atomic: two threads can pop(next(iter(cache))) the same key → KeyError.
_bounded_cache_lock = threading.Lock()
# Cap refillable pair cache. Do NOT enable RSS_TRIM on the /health path — Railway probes
# /health often; sync trim+gc blocked the worker for multi‑seconds and made /c /u detail
# unusable (Oct 2026). Keep trim opt-in only (RSS_TRIM_ENABLED=1) for rare manual ops.
_UNIT_WEAPON_CACHE_MAX = max(256, min(8192, int(os.environ.get('MSY_UNIT_WEAPON_CACHE_MAX', '2048') or '2048')))
# Ceiling when the process is calm. Floor is the warm set kept under RSS/traffic pressure.
# Default 6k: enough warm Top 10 /cal hits without sitting at ~1GB+ and inviting thrash.
_CHAR_PAIR_CACHE_MAX = max(1024, min(200000, int(os.environ.get('MSY_CHAR_PAIR_CACHE_MAX', '6000') or '6000')))
# Under pressure keep a smaller warm pair set (misses recompute; features unchanged).
# Default 1024 — was 1500; baseline RSS growth made "pressure" the steady state.
_CHAR_PAIR_CACHE_FLOOR = max(512, min(_CHAR_PAIR_CACHE_MAX, int(os.environ.get('MSY_CHAR_PAIR_CACHE_FLOOR', '1024') or '1024')))
_UNIT_WEAPON_CACHE_FLOOR = max(256, min(_UNIT_WEAPON_CACHE_MAX, int(os.environ.get('MSY_UNIT_WEAPON_CACHE_FLOOR', '512') or '512')))
# Stuck overload (pressure + hot RSS + real traffic): tighter than normal floor.
# Misses recompute — features unchanged. Dec 2026 live: 1470MB / 130rpm /health 4s+.
_CHAR_PAIR_CACHE_OVERLOAD_FLOOR = max(
    256,
    min(
        _CHAR_PAIR_CACHE_FLOOR,
        int(os.environ.get('MSY_CHAR_PAIR_CACHE_OVERLOAD_FLOOR', '512') or '512'),
    ),
)
_UNIT_WEAPON_CACHE_OVERLOAD_FLOOR = max(
    128,
    min(
        _UNIT_WEAPON_CACHE_FLOOR,
        int(os.environ.get('MSY_UNIT_WEAPON_CACHE_OVERLOAD_FLOOR', '256') or '256'),
    ),
)
_ADAPTIVE_CACHE_ENABLED = os.environ.get('MSY_ADAPTIVE_CACHE', '1').strip().lower() not in ('0', 'false', 'no', 'off')
_rankings_result_cache = {}
_rankings_browse_payload_cache = {}
_MSY_BROWSE_PAYLOAD_CACHE_TTL = max(15, min(300, int(os.environ.get('MSY_BROWSE_CACHE_TTL', '60') or '60')))
_rankings_build_lock = threading.Lock()
_rankings_inflight = set()
_MSY_DISK_VERSION = 'v14'
_BSP_DC_RULES_VERSION = 16  # Support UR + Support mixed reserved early (SR Supports were capped out)
_DEFENDER_BOARD_VERSION = 9  # Stale v0 boards (all SD=18 / no Force Guard) must rebuild
_SKILLS_OFF_BOARD_VERSION = 2
_SUPPORT_COUNTER_BOARD_VERSION = 6  # v6: ungated SAC ATK% (Argi EX +10% on any MS) rebake + badge annotate
_BSP_DC_BUILD_ENGINE = 'calculateDamage'
# From v16 onward: formula/criteria rebuilds only refresh top-N + newly added units.
# Full-catalog rebuilds are intentional opt-in only (users rarely open the long tail).
_BSP_INCREMENTAL_TOP_N = max(50, min(500, int(os.environ.get('BSP_INCREMENTAL_TOP_N', '250') or '250')))
_BSP_PUBLISHED_CACHE_TAG = os.environ.get('BSP_PUBLISHED_CACHE_TAG', '_v20_bsp_dc')
# Fall back to prior full-catalog tags while v20 enrich/rebuild is incomplete.
_BSP_LEGACY_PUBLISHED_TAGS = (
    '_v19_bsp_dc',
    '_v18_bsp_dc',
    '_v17_bsp_dc',
)
# Serve older full-catalog DC caches while a newer rebuild is still incomplete.
# Support-role character id (Attack units: Supporters-only Top 10 board).
_SUPPORT_ROLE_ID = '3'
_ATTACK_ROLE_ID = '1'
_DEFENSE_ROLE_ID = '2'
# Fixed bully for defender HTK (Destiny Gundam EX + Shinn EX).
_DEFENDER_BULLY_UNIT_ID = '1330000750'
_DEFENDER_BULLY_CHAR_ID = '1330000103'
_SETSUNA_DEF_CHAR_ID = '1370003701'
_OO_RAISER_FBT_UNIT_ID = '1370005950'
_BSP_UI_DEFENDER_TOP = 10
_BSP_STORE_DEFENDER_TOP = 10
# Reserve Support-role seats so Supporters-only boards (and damage Supports on any MS) get real /cal.
_BSP_SUPPORT_ROLE_RESERVE = max(16, min(40, int(os.environ.get('BSP_SUPPORT_ROLE_RESERVE', '28') or '28')))
# Support×UR seats — keep the full Support-UR catalog (~31). Cheap-score top-16 drops
# Awaken/Ranged Supports on Melee MS (e.g. Banagher Support on Barbatos Lupus Rex).
_BSP_SUPPORT_UR_RESERVE = max(16, min(40, int(os.environ.get('BSP_SUPPORT_UR_RESERVE', '32') or '32')))
_BSP_PUBLISHED_MEMORY = {}  # cache_key -> payload stub (groups omitted — see shards)
_BSP_PUBLISHED_MEMORY_LOCK = threading.Lock()
# uid presence map only (True). Full groups live on disk shards + LRU below.
_BSP_PUBLISHED_INDEX = {}  # cache_key -> {uid: True}
# Steady-state RAM: avoid holding the ~500MB published catalog. Serve units from
# gzip shards with a small LRU (Top 10 stays snappy; Railway RSS stays low).
_BSP_GROUP_LRU_MAX = max(16, min(256, int(os.environ.get('BSP_GROUP_LRU_MAX', '64') or '64')))
_BSP_GROUP_LRU = OrderedDict()  # (cache_key_tuple, uid) -> group
_BSP_GROUP_LRU_LOCK = threading.Lock()
_BSP_SHARD_ENSURE_LOCKS = {}
_BSP_SHARD_ENSURE_GUARD = threading.Lock()
# Opt-in only. Never default-on for Railway: /health-triggered trim froze live pages (Oct 2026).
_RSS_TRIM_LOCK = threading.Lock()
_RSS_TRIM_LAST_MONO = 0.0
_RSS_TRIM_MIN_INTERVAL_SEC = max(60.0, float(os.environ.get('RSS_TRIM_MIN_INTERVAL_SEC', '300') or '300'))
_RSS_TRIM_MB = max(1200.0, float(os.environ.get('RSS_TRIM_MB', '4500') or '4500'))
_RSS_TRIM_ENABLED = os.environ.get('RSS_TRIM_ENABLED', '').strip().lower() in ('1', 'true', 'yes', 'on')
SHINN_EX_CHAR_ID = '1330000103'
_MSY_BUILD_WORKERS = max(1, min(8, int(os.environ.get('MSY_BUILD_WORKERS', '6') or '6')))
_MSY_USE_PROCESS_BUILD = os.environ.get('MSY_USE_PROCESS_BUILD', '').strip().lower() in ('1', 'true', 'yes')
_MSY_PUBLISH_PILOT_CAP = max(32, min(128, int(os.environ.get('MSY_PUBLISH_PILOT_CAP', '64') or '64')))
_BUILD_POOL_CTX = {}
_MSY_PAGE_BUILD_LIMIT = max(0, min(40, int(os.environ.get('MSY_PAGE_BUILD_LIMIT', '0') or '0')))
_MSY_PAGE_BUILD_BUDGET_SEC = max(5.0, min(60.0, float(os.environ.get('MSY_PAGE_BUILD_BUDGET_SEC', '18') or '18')))
_MSY_BROWSE_BUILD_BUDGET_SEC = max(1.0, min(45.0, float(os.environ.get('MSY_BROWSE_BUILD_BUDGET_SEC', '14') or '14')))
_MSY_BROWSE_PAGE_BUILD_LIMIT = max(0, min(20, int(os.environ.get('MSY_BROWSE_PAGE_BUILD_LIMIT', '12') or '12')))
_MSY_PILOT_BUILD_PER_REQUEST = max(1, min(4, int(os.environ.get('MSY_PILOT_BUILD_PER_REQUEST', '1') or '1')))
_MSY_LITE_PILOT_NEED = max(6, min(16, int(os.environ.get('MSY_LITE_PILOT_NEED', '8') or '8')))
_MSY_LITE_PILOT_CAP = max(6, min(20, int(os.environ.get('MSY_LITE_PILOT_CAP', '8') or '8')))
_MSY_LITE_NON_UR_RESERVE = max(2, min(6, int(os.environ.get('MSY_LITE_NON_UR_RESERVE', '4') or '4')))
# Larger pool so all-role top-10 + No UR / same-role / Supporters boards are real /cal results.
# 160: Support UR (~31) + Support mixed (~28) reserved early without starving No-UR / same-role.
_BSP_PILOT_CAP = max(64, min(200, int(os.environ.get('BSP_PILOT_CAP', '160') or '160')))
# Non-UR seats in the BSP /cal candidate pool — must be large enough that
# rankings_no_ur can be filled from real DC results (not python-lite).
_BSP_NON_UR_RESERVE = max(24, min(80, int(os.environ.get('BSP_NON_UR_RESERVE', '55') or '55')))
# Keep deeper than the UI top-10 so No Shinn can promote #11+.
_BSP_STORE_TOP_PILOTS = max(15, min(40, int(os.environ.get('BSP_STORE_TOP_PILOTS', '20') or '20')))
_BSP_UI_TOP_PILOTS = 10
_MSY_PREVIEW_PILOT_SCAN = max(16, min(80, int(os.environ.get('MSY_PREVIEW_PILOT_SCAN', '32') or '32')))
# Older published caches to load when the current v14 master file is missing (Railway deploy).
_MSY_LEGACY_MASTER_CACHE_KEYS = (
    ('_v13_dc_master', 'EN', 3, 20, None, None),
    ('_v12_dc_master', 'EN', 3, 20, None, None),
    ('_v11_master', 'EN', 3, 20, None, None),
)
_MSY_SORT_DAMAGE_INDEX = {}
_MSY_SORT_DAMAGE_INDEX_LOCK = threading.Lock()
# Rankable ids + cheap peak scores. Live Dec 30 2026: pressure shrinks the weapon
# cache to 512 while bootstrap rescans ~1530 units on every unit-detail open
# (bsp=1) and every uncached /api/meta_synergy_dc/bootstrap. Repeat calls stayed
# 7–32s because the scan refilled and thrashed that bounded cache.
_MSY_RANKABLE_IDS = {}
_MSY_RANKABLE_IDS_LOCK = threading.Lock()
_MSY_CHEAP_PEAK = {}
_MSY_CHEAP_PEAK_LOCK = threading.Lock()
# DC candidate lists. Live Dec 30 2026: /api/meta_synergy_dc/candidates rebuilt
# the BSP cheap-score pool on every hit (local first 10.4s, repeats 2.2s).
# Keep this off the 200-key API LRU so unit×locale rows cannot evict browse lists.
_MSY_DC_CAND = OrderedDict()
_MSY_DC_CAND_LOCK = threading.Lock()
_MSY_DC_CAND_MAX = max(64, min(1024, int(os.environ.get('MSY_DC_CAND_CACHE', '512') or '512')))

_MAX_UNITS_FULL_SIM = 120
_PREFILTER_THRESHOLD = 80
_TOP_PILOTS_PREFILTER = 128
_FULL_SIM_PILOT_CAP = 128
# Each rank tab uses the vigor tier required in-game for that hit type (Damage Simulator rules).
_RANK_MODE_VIGOR = (
    ('super_crit', 'super_crit_dmg', 'super'),
    ('crit', 'crit_dmg', 'max'),
    ('normal', 'normal_dmg', 'high'),
)
_MSY_VIGOR_LEVELS = ('super', 'max', 'high')
_VIGOR_FOR_RANK_MODE = {mode: vigor for mode, _dmg, vigor in _RANK_MODE_VIGOR}


def _msy_app_root():
    return os.path.dirname(os.path.abspath(_app().__file__))


def _msy_persistent_dir():
    vol = (os.environ.get('GGEN_PERSISTENT_DIR') or os.environ.get('RAILWAY_VOLUME_MOUNT_PATH') or '').strip()
    if vol:
        d = os.path.join(vol, 'meta_synergy')
    else:
        d = os.path.join(_msy_app_root(), 'data', 'persistent', 'meta_synergy')
    os.makedirs(d, exist_ok=True)
    return d


def _msy_cache_basename(cache_key):
    tag, lc, lb_tier, top_pilots, du, dc = cache_key
    du_s = str(du) if du is not None else '0'
    dc_s = str(dc) if dc is not None else '0'
    return f'msy_{tag}_{lc}_lb{lb_tier}_tp{top_pilots}_du{du_s}_dc{dc_s}.json.gz'


def _msy_disk_path(cache_key):
    return os.path.join(_msy_persistent_dir(), _msy_cache_basename(cache_key))


def _msy_published_path(cache_key):
    return os.path.join(_msy_app_root(), 'data', 'published', _msy_cache_basename(cache_key))


def _msy_runtime_published_writes_enabled():
    """Published BSP JSON is git-deployed; skip runtime rewrites on Railway."""
    return not bool(
        (os.environ.get('RAILWAY_ENVIRONMENT') or os.environ.get('RAILWAY_PROJECT_ID') or '').strip()
    )


def _msy_python_build_allowed():
    return os.environ.get('MSY_ALLOW_PYTHON_BUILD', '').strip().lower() in ('1', 'true', 'yes')


def _msy_page_build_allowed():
    """On-demand builds for the current results page (bounded by _MSY_PAGE_BUILD_LIMIT)."""
    return _MSY_PAGE_BUILD_LIMIT > 0


def _trim_group_pilots(g, top_n):
    """Trim pilot lists inside a group blob to top_n entries per ranking block."""
    if not g or top_n <= 0:
        return g
    g = dict(g)
    top_n = int(top_n)

    def _trim_block(block):
        if not block or not isinstance(block, dict):
            return block
        block = dict(block)
        pilots = block.get('pilots') or []
        if len(pilots) > top_n:
            block['pilots'] = pilots[:top_n]
        return block

    def _trim_rankings(rk):
        if not rk or not isinstance(rk, dict):
            return rk
        return {k: _trim_block(v) for k, v in rk.items()}

    for key in ('rankings', 'rankings_no_ur', 'rankings_no_shinn', 'rankings_no_gc', 'rankings_no_cp', 'rankings_no_pep'):
        if g.get(key):
            g[key] = _trim_rankings(g[key])
    for key in ('rankings_by_tier', 'rankings_no_ur_by_tier', 'rankings_no_shinn_by_tier',
                'rankings_no_gc_by_tier', 'rankings_no_cp_by_tier', 'rankings_no_pep_by_tier'):
        blob = g.get(key)
        if not blob:
            continue
        g[key] = {dt: _trim_rankings(rk) for dt, rk in blob.items()}
    if g.get('pilots') and len(g['pilots']) > top_n:
        g['pilots'] = g['pilots'][:top_n]
    return g


def _load_master_from_disk(cache_key, *, allow_legacy=False):
    for label, path in (
        ('persistent', _msy_disk_path(cache_key)),
        ('published', _msy_published_path(cache_key)),
    ):
        if not os.path.isfile(path):
            continue
        try:
            with gzip.open(path, 'rt', encoding='utf-8') as f:
                data = json.load(f)
            if data.get('version') != _MSY_DISK_VERSION:
                continue
            if tuple(data.get('cache_key') or ()) != tuple(cache_key):
                continue
            groups = data.get('groups')
            if not groups:
                continue
            print(f'MSY {label} cache hit: {len(groups)} units ({path})')
            return {
                'groups': groups,
                'total_pilot_candidates': int(data.get('total_pilot_candidates') or 0),
            }
        except Exception as e:
            print(f'MSY disk cache load failed ({path}): {e}')

    if not allow_legacy:
        return None

    want_top = int(cache_key[3] or 10)
    best = None
    best_n = 0
    best_label = ''
    for legacy_key in _MSY_LEGACY_MASTER_CACHE_KEYS:
        for label, path in (
            ('published', _msy_published_path(legacy_key)),
            ('persistent', _msy_disk_path(legacy_key)),
        ):
            if not os.path.isfile(path):
                continue
            try:
                with gzip.open(path, 'rt', encoding='utf-8') as f:
                    data = json.load(f)
                groups = data.get('groups')
                if not groups:
                    continue
                n = len(groups)
                if n > best_n or (n == best_n and label == 'published' and best_label != 'published'):
                    trimmed = groups
                    if want_top and want_top < int(legacy_key[3] or 20):
                        trimmed = [_trim_group_pilots(g, want_top) for g in groups]
                    best = {
                        'groups': trimmed,
                        'total_pilot_candidates': int(data.get('total_pilot_candidates') or 0),
                        'legacy': True,
                    }
                    best_n = n
                    best_label = label
            except Exception as e:
                print(f'MSY legacy disk cache load failed ({path}): {e}')
    if best:
        print(
            f'MSY legacy {best_label} cache hit: {best_n} units '
            f'(wanted {cache_key[0]})'
        )
    return best


_msy_path_write_locks = {}
_msy_path_write_locks_guard = threading.Lock()


def _msy_path_write_lock(path):
    """One writer at a time per destination file (avoids shared .tmp races)."""
    key = os.path.abspath(path)
    with _msy_path_write_locks_guard:
        lock = _msy_path_write_locks.get(key)
        if lock is None:
            lock = threading.Lock()
            _msy_path_write_locks[key] = lock
        return lock


def _msy_gzip_json_atomic_write(path, payload, *, compresslevel=9):
    """Write gzip JSON atomically using a unique temp file + per-path lock."""
    dir_name = os.path.dirname(path) or '.'
    os.makedirs(dir_name, exist_ok=True)
    fd, tmp = tempfile.mkstemp(
        suffix='.tmp',
        prefix=f'{os.path.basename(path)}.',
        dir=dir_name,
    )
    os.close(fd)
    try:
        with gzip.open(tmp, 'wt', encoding='utf-8', compresslevel=compresslevel) as f:
            json.dump(payload, f, ensure_ascii=False, separators=(',', ':'))
        with _msy_path_write_lock(path):
            _atomic_replace_with_retry(tmp, path)
    finally:
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except OSError:
            pass


def _save_master_to_disk(cache_key, result):
    path = _msy_disk_path(cache_key)
    try:
        payload = {
            'version': _MSY_DISK_VERSION,
            'cache_key': list(cache_key),
            'groups': result.get('groups') or [],
            'total_pilot_candidates': result.get('total_pilot_candidates', 0),
        }
        if result.get('build_engine'):
            payload['build_engine'] = result['build_engine']
        if result.get('bsp_rules_version'):
            payload['bsp_rules_version'] = result['bsp_rules_version']
        _msy_gzip_json_atomic_write(path, payload)
        print(f'MSY disk cache saved: {len(payload["groups"])} units ({path})')
    except Exception as e:
        print(f'MSY disk cache save failed ({path}): {e}')


def _cache_put_bounded(cache, key, value, max_size):
    """Insert with simple FIFO eviction (dict insertion order). Thread-safe."""
    with _bounded_cache_lock:
        if key in cache:
            cache[key] = value
            return value
        while len(cache) >= max_size:
            try:
                oldest = next(iter(cache))
            except StopIteration:
                break
            cache.pop(oldest, None)
        cache[key] = value
        return value


def _trim_bounded_cache_to(cache, keep):
    """FIFO-trim a dict cache down to ``keep`` entries. Returns dropped count."""
    keep = max(0, int(keep))
    dropped = 0
    with _bounded_cache_lock:
        while len(cache) > keep:
            try:
                oldest = next(iter(cache))
            except StopIteration:
                break
            cache.pop(oldest, None)
            dropped += 1
    return dropped


def trim_runtime_caches_for_rss(*, rss_mb=None, force=False):
    """Drop refillable MSY/BSP caches when process RSS is high.

    Opt-in only (RSS_TRIM_ENABLED=1). Never call from the /health request path —
    Railway probes /health continuously; sync trim+gc blocked the worker for
    multi‑seconds and made /c /u detail unusable (Oct 2026).
    """
    global _RSS_TRIM_LAST_MONO
    if not force and not _RSS_TRIM_ENABLED:
        return None
    now = time.monotonic()
    if not force and (now - _RSS_TRIM_LAST_MONO) < _RSS_TRIM_MIN_INTERVAL_SEC:
        return None
    if rss_mb is None:
        return None
    try:
        rss_mb = float(rss_mb)
    except (TypeError, ValueError):
        return None
    if rss_mb < _RSS_TRIM_MB and not force:
        return None
    if not _RSS_TRIM_LOCK.acquire(blocking=False):
        return None
    try:
        if not force and (time.monotonic() - _RSS_TRIM_LAST_MONO) < _RSS_TRIM_MIN_INTERVAL_SEC:
            return None
        before_pair = len(_char_pair_cache)
        before_wpn = len(_unit_weapon_cache)
        before_lru = len(_BSP_GROUP_LRU)
        # Keep a warm working set; do not empty (Top 10 / /cal would cold-miss hard).
        pair_keep = max(1024, _CHAR_PAIR_CACHE_MAX // 3)
        wpn_keep = max(128, _UNIT_WEAPON_CACHE_MAX // 2)
        lru_keep = max(8, _BSP_GROUP_LRU_MAX // 2)
        dropped_pair = _trim_bounded_cache_to(_char_pair_cache, pair_keep)
        dropped_wpn = _trim_bounded_cache_to(_unit_weapon_cache, wpn_keep)
        dropped_lru = 0
        with _BSP_GROUP_LRU_LOCK:
            while len(_BSP_GROUP_LRU) > lru_keep:
                _BSP_GROUP_LRU.popitem(last=False)
                dropped_lru += 1
        try:
            gc.collect()
        except Exception:
            pass
        _RSS_TRIM_LAST_MONO = time.monotonic()
        info = {
            'rss_mb': round(rss_mb, 1),
            'threshold_mb': _RSS_TRIM_MB,
            'char_pair': {'before': before_pair, 'after': len(_char_pair_cache), 'dropped': dropped_pair},
            'unit_weapon': {'before': before_wpn, 'after': len(_unit_weapon_cache), 'dropped': dropped_wpn},
            'bsp_group_lru': {'before': before_lru, 'after': len(_BSP_GROUP_LRU), 'dropped': dropped_lru},
        }
        print(
            f'RSS trim: {rss_mb:.0f}MB ≥ {_RSS_TRIM_MB:.0f}MB — '
            f'pair {before_pair}→{len(_char_pair_cache)}, '
            f'wpn {before_wpn}→{len(_unit_weapon_cache)}, '
            f'bsp_lru {before_lru}→{len(_BSP_GROUP_LRU)}'
        )
        return info
    finally:
        _RSS_TRIM_LOCK.release()


# Adaptive warm budget: shrink refillable MSY caches when RSS or real traffic is high,
# grow back toward the ceiling when the process is calm. Features stay the same —
# a miss recomputes. Never runs on /health (Railway probes). No gc.collect() here.
_ADAPTIVE_BANDS = ('pressure', 'mid', 'calm')
_adaptive_band = 'calm'
_adaptive_pair_max = _CHAR_PAIR_CACHE_MAX
_adaptive_wpn_max = _UNIT_WEAPON_CACHE_MAX
_adaptive_up_streak = 0
_adaptive_lock = threading.Lock()
_adaptive_started = False
_adaptive_req_times = deque()
# (monotonic_ts, path_bucket) — same 60s window as rpm, for /health traffic.top
_adaptive_req_paths = deque()
_ADAPTIVE_TICK_SEC = max(15.0, float(os.environ.get('MSY_ADAPTIVE_TICK_SEC', '30') or '30'))
# Return already-freed glibc heap to the OS after cache shrinks. CPython otherwise
# keeps RSS high and the 1-worker gthread process looks 'online but dead'.
# Background adaptive tick only — never from /health.
_MALLOC_TRIM_LAST_MONO = 0.0
_MALLOC_TRIM_MIN_INTERVAL_SEC = max(15.0, float(os.environ.get('MSY_MALLOC_TRIM_MIN_INTERVAL_SEC', '90') or '90'))
# 1250 = pressure band. A post-deploy spike (~3GB observed) must return heap
# before the 1-worker process looks dead; 1400 waited until overload.
_MALLOC_TRIM_RSS_MB = max(1000.0, float(os.environ.get('MSY_MALLOC_TRIM_RSS_MB', '1250') or '1250'))
_PROCESS_START_MONO = time.monotonic()
_MALLOC_TRIM_LAST = {
    'before_mb': None,
    'after_mb': None,
    'freed_mb': None,
    'mono': 0.0,
    'ok': False,
}


def _traffic_path_bucket(path):
    """Collapse detail ids so /health top paths stay readable under scrapers."""
    p = str(path or '') or '/'
    if p.startswith('/static/') or p.startswith('/font/'):
        return '/static/*'
    # /api/unit/12345/... → /api/unit/<id>
    parts = p.split('/')
    if len(parts) >= 4 and parts[1] == 'api' and parts[2] in (
        'unit', 'character', 'supporter', 'option_part', 'modification', 'stage'
    ):
        rest = '/'.join(parts[4:]) if len(parts) > 4 else ''
        return f"/api/{parts[2]}/<id>" + (f"/{rest}" if rest else '')
    if len(p) > 96:
        return p[:96] + '…'
    return p


def _is_traffic_chatter(path):
    """Tiny polls that must not floor MSY caches (no UX change — just smarter budgeting)."""
    p = str(path or '')
    if p == '/api/client_version':
        return True
    # /api/stages/status, /api/kofi/status, /api/whats_new/status, …
    if p.startswith('/api/') and p.endswith('/status'):
        return True
    return False


def note_http_request(path):
    """Record traffic. Adaptive rpm ignores chatter; traffic_top still shows everything."""
    if not _ADAPTIVE_CACHE_ENABLED:
        return
    p = str(path or '')
    if p == '/health' or p.startswith('/static/') or p.startswith('/font/'):
        return
    now = time.monotonic()
    bucket = _traffic_path_bucket(p)
    chatter = _is_traffic_chatter(p)
    with _adaptive_lock:
        # Always visible in /health traffic_top (diagnose floods).
        _adaptive_req_paths.append((now, bucket))
        # Only substantive API work drives cache pressure / band.
        if not chatter:
            _adaptive_req_times.append(now)
        if len(_adaptive_req_times) > 8000:
            cutoff = now - 60.0
            while _adaptive_req_times and _adaptive_req_times[0] < cutoff:
                _adaptive_req_times.popleft()
        if len(_adaptive_req_paths) > 8000:
            cutoff = now - 60.0
            while _adaptive_req_paths and _adaptive_req_paths[0][0] < cutoff:
                _adaptive_req_paths.popleft()


def _adaptive_requests_per_min():
    """Substantive API rpm (excludes client_version + /api/*/status chatter)."""
    now = time.monotonic()
    cutoff = now - 60.0
    with _adaptive_lock:
        while _adaptive_req_times and _adaptive_req_times[0] < cutoff:
            _adaptive_req_times.popleft()
        return len(_adaptive_req_times)


def traffic_top_paths(limit=20):
    """Top path buckets in the last 60s (excludes /health + /static)."""
    now = time.monotonic()
    cutoff = now - 60.0
    counts = {}
    with _adaptive_lock:
        while _adaptive_req_paths and _adaptive_req_paths[0][0] < cutoff:
            _adaptive_req_paths.popleft()
        for _ts, bucket in _adaptive_req_paths:
            counts[bucket] = counts.get(bucket, 0) + 1
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    lim = max(1, min(40, int(limit or 20)))
    return [{'path': p, 'n': n} for p, n in ranked[:lim]]


_TRAFFIC_ALERT_LAST = {'sig': '', 'ts': 0.0}


def traffic_alert_status():
    """Early-warning blob for /health when substantive load is high (no UX impact)."""
    rpm = _adaptive_requests_per_min()
    rss = read_process_rss_mb()
    band = adaptive_band_for(rss, rpm)
    _mid_thr, press_thr = effective_adaptive_rss_thresholds()
    top = traffic_top_paths(5)
    alert = None
    # Stuck overload: pressure floor + real traffic — Dec 2026 “online but dead” class.
    if (
        band == 'pressure'
        and rss is not None
        and float(rss) >= press_thr
        and rpm >= 60
    ):
        alert = {
            'level': 'overload',
            'rpm': rpm,
            'band': band,
            'rss_mb': round(float(rss), 1),
            'top': top,
            'hint': (
                'RSS at pressure floor under traffic — entry paths (/health, human_gate) '
                'may time out; shed warm work / redeploy; features unchanged.'
            ),
        }
    elif rpm >= 180:
        alert = {
            'level': 'high_rpm',
            'rpm': rpm,
            'band': band,
            'rss_mb': None if rss is None else round(float(rss), 1),
            'top': top,
            'hint': 'Substantive API rpm high — check traffic_top (details/browse), not status polls.',
        }
    elif band == 'pressure' and rss is not None and float(rss) >= press_thr:
        alert = {
            'level': 'rss_pressure',
            'rpm': rpm,
            'band': band,
            'rss_mb': round(float(rss), 1),
            'top': top,
            'hint': 'RSS in pressure zone — adaptive caches at floor; features unchanged.',
        }
    if alert:
        sig = f"{alert['level']}:{int(rpm // 20)}:{alert.get('rss_mb')}"
        now = time.monotonic()
        prev = _TRAFFIC_ALERT_LAST
        if prev.get('sig') != sig or (now - float(prev.get('ts') or 0)) >= 120.0:
            _TRAFFIC_ALERT_LAST['sig'] = sig
            _TRAFFIC_ALERT_LAST['ts'] = now
            try:
                top_s = ', '.join(f"{r.get('n')}×{r.get('path')}" for r in (top or [])[:5])
                print(
                    f"traffic_alert {alert['level']}: rpm={rpm} band={band} "
                    f"rss={alert.get('rss_mb')} top=[{top_s}]",
                    flush=True,
                )
            except Exception:
                pass
    return alert


def read_process_rss_mb():
    """Current RSS in MB. Linux uses VmRSS (not the ru_maxrss high-water mark)."""
    try:
        if sys.platform.startswith('linux'):
            with open('/proc/self/status', 'r', encoding='utf-8', errors='ignore') as sf:
                for line in sf:
                    if line.startswith('VmRSS:'):
                        return int(line.split()[1]) / 1024.0
        if sys.platform == 'win32':
            # resource module is Unix-only; use WorkingSetSize for local Windows smoke.
            import ctypes
            from ctypes import wintypes

            class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
                _fields_ = [
                    ('cb', wintypes.DWORD),
                    ('PageFaultCount', wintypes.DWORD),
                    ('PeakWorkingSetSize', ctypes.c_size_t),
                    ('WorkingSetSize', ctypes.c_size_t),
                    ('QuotaPeakPagedPoolUsage', ctypes.c_size_t),
                    ('QuotaPagedPoolUsage', ctypes.c_size_t),
                    ('QuotaPeakNonPagedPoolUsage', ctypes.c_size_t),
                    ('QuotaNonPagedPoolUsage', ctypes.c_size_t),
                    ('PagefileUsage', ctypes.c_size_t),
                    ('PeakPagefileUsage', ctypes.c_size_t),
                ]

            GetCurrentProcess = ctypes.windll.kernel32.GetCurrentProcess
            GetProcessMemoryInfo = ctypes.windll.psapi.GetProcessMemoryInfo
            GetProcessMemoryInfo.argtypes = [
                wintypes.HANDLE,
                ctypes.POINTER(PROCESS_MEMORY_COUNTERS),
                wintypes.DWORD,
            ]
            GetProcessMemoryInfo.restype = wintypes.BOOL
            counters = PROCESS_MEMORY_COUNTERS()
            counters.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS)
            if GetProcessMemoryInfo(GetCurrentProcess(), ctypes.byref(counters), counters.cb):
                return float(counters.WorkingSetSize) / (1024.0 * 1024.0)
            return None
        import resource
        rss = int(getattr(resource.getrusage(resource.RUSAGE_SELF), 'ru_maxrss', 0) or 0)
        if sys.platform == 'darwin':
            return rss / (1024 * 1024)
        return rss / 1024.0
    except Exception:
        return None


# Per-worker RSS bands (workers=2 ≈ 2× this in the container). Dec 2026 raised these
# to 2600/3200 for 24GB headroom — that left band=calm at ~1.3–3.1GB while gthreads
# queued for tens of seconds (browse dead, /health multi‑s). Trim for GIL/latency
# before OOM: mid≈1.45GB, pressure≈1.9GB. Env still overrides.
_ADAPTIVE_RSS_PRESSURE_MB = max(900.0, float(os.environ.get('MSY_ADAPTIVE_RSS_PRESSURE', '1900') or '1900'))
_ADAPTIVE_RSS_MID_MB = max(700.0, float(os.environ.get('MSY_ADAPTIVE_RSS_MID', '1450') or '1450'))
# Boot watermark: never treat "just above settled boot RSS" as pressure.
# Do not arm during a post-deploy multi‑GB spike (live Dec 2026: locked 3094 → mid/press ~3.1GB
# while settled RSS was ~830, so band was rpm-only).
_BOOT_RSS_BASELINE_MB = None
_BOOT_RSS_SETTLE_STREAK = 0
_BOOT_RSS_HEADROOM_MID_MB = max(20.0, float(os.environ.get('MSY_BOOT_RSS_HEADROOM_MID', '120') or '120'))
_BOOT_RSS_HEADROOM_PRESSURE_MB = max(40.0, float(os.environ.get('MSY_BOOT_RSS_HEADROOM_PRESSURE', '280') or '280'))
# Cap arm below post-deploy monolith spikes (~3GB). Old default 4500 let a 3094MB
# spike lock mid/press ~3.1GB so adaptive never trimmed (Dec 2026).
_BOOT_RSS_MAX_ARM_MB = max(
    1200.0, float(os.environ.get('MSY_BOOT_RSS_MAX_ARM', '1800') or '1800')
)


def note_boot_rss_baseline(rss_mb=None):
    """Record settled post-boot RSS (skips deploy spikes above MAX_ARM)."""
    global _BOOT_RSS_BASELINE_MB
    if _BOOT_RSS_BASELINE_MB is not None:
        return _BOOT_RSS_BASELINE_MB
    try:
        rss = float(rss_mb) if rss_mb is not None else read_process_rss_mb()
    except (TypeError, ValueError):
        rss = None
    if rss is None:
        return None
    if float(rss) > float(_BOOT_RSS_MAX_ARM_MB):
        # Still spiking — retry later from the adaptive loop.
        return None
    _BOOT_RSS_BASELINE_MB = float(rss)
    print(
        f'MSY boot RSS baseline={_BOOT_RSS_BASELINE_MB:.1f}MB '
        f'(mid≥{effective_adaptive_rss_thresholds()[0]:.0f} '
        f'pressure≥{effective_adaptive_rss_thresholds()[1]:.0f})',
        flush=True,
    )
    return _BOOT_RSS_BASELINE_MB


def revise_boot_rss_baseline_if_settled(rss_mb=None):
    """If baseline was a spike and RSS has settled much lower, revise down.

    Keeps watermark useful after malloc_trim / secondary-prewarm finish.
    """
    global _BOOT_RSS_BASELINE_MB, _BOOT_RSS_SETTLE_STREAK
    boot = _BOOT_RSS_BASELINE_MB
    try:
        rss = float(rss_mb) if rss_mb is not None else read_process_rss_mb()
    except (TypeError, ValueError):
        rss = None
    if rss is None:
        return boot
    if boot is None:
        return note_boot_rss_baseline(rss)
    # Settled at least ~400MB under locked baseline (or under MAX_ARM while baseline was a spike).
    drop = float(boot) - float(rss)
    if drop >= 400.0 and float(rss) <= float(_BOOT_RSS_MAX_ARM_MB):
        _BOOT_RSS_SETTLE_STREAK += 1
    else:
        _BOOT_RSS_SETTLE_STREAK = 0
    if _BOOT_RSS_SETTLE_STREAK < 3:
        return boot
    old = float(boot)
    _BOOT_RSS_BASELINE_MB = float(rss)
    _BOOT_RSS_SETTLE_STREAK = 0
    mid, press = effective_adaptive_rss_thresholds()
    print(
        f'MSY boot RSS baseline revised {old:.1f}→{_BOOT_RSS_BASELINE_MB:.1f}MB '
        f'(mid≥{mid:.0f} pressure≥{press:.0f})',
        flush=True,
    )
    return _BOOT_RSS_BASELINE_MB


def effective_adaptive_rss_thresholds():
    """Configured mid/pressure raised by boot baseline + headroom when known."""
    press = float(_ADAPTIVE_RSS_PRESSURE_MB)
    mid = float(_ADAPTIVE_RSS_MID_MB)
    boot = _BOOT_RSS_BASELINE_MB
    if boot is not None:
        press = max(press, float(boot) + float(_BOOT_RSS_HEADROOM_PRESSURE_MB))
        mid = max(mid, float(boot) + float(_BOOT_RSS_HEADROOM_MID_MB))
    mid = min(mid, press - 1.0)
    return mid, press


def adaptive_band_for(rss_mb, rpm):
    """pressure < mid < calm. High RSS or request rate steps down."""
    rss = None if rss_mb is None else float(rss_mb)
    rpm = int(rpm or 0)
    mid_thr, press_thr = effective_adaptive_rss_thresholds()
    if (rss is not None and rss >= press_thr) or rpm >= 180:
        return 'pressure'
    if (rss is not None and rss >= mid_thr) or rpm >= 80:
        return 'mid'
    return 'calm'


def _adaptive_limits(band, *, rss_mb=None, rpm=None):
    if band == 'pressure':
        # Overload: pressure floor alone still left live at ~1.47GB / 130rpm with
        # multi-second /health. Drop further while the alert condition holds.
        try:
            rss = None if rss_mb is None else float(rss_mb)
            rpm_i = int(rpm or 0)
            _mid, press = effective_adaptive_rss_thresholds()
            if rss is not None and rss >= float(press) and rpm_i >= 60:
                return _CHAR_PAIR_CACHE_OVERLOAD_FLOOR, _UNIT_WEAPON_CACHE_OVERLOAD_FLOOR
        except Exception:
            pass
        return _CHAR_PAIR_CACHE_FLOOR, _UNIT_WEAPON_CACHE_FLOOR
    if band == 'mid':
        return (
            (_CHAR_PAIR_CACHE_FLOOR + _CHAR_PAIR_CACHE_MAX) // 2,
            (_UNIT_WEAPON_CACHE_FLOOR + _UNIT_WEAPON_CACHE_MAX) // 2,
        )
    return _CHAR_PAIR_CACHE_MAX, _UNIT_WEAPON_CACHE_MAX


def effective_char_pair_cache_max():
    return _adaptive_pair_max if _ADAPTIVE_CACHE_ENABLED else _CHAR_PAIR_CACHE_MAX


def effective_unit_weapon_cache_max():
    return _adaptive_wpn_max if _ADAPTIVE_CACHE_ENABLED else _UNIT_WEAPON_CACHE_MAX


def adaptive_cache_status():
    mid_thr, press_thr = effective_adaptive_rss_thresholds()
    return {
        'enabled': bool(_ADAPTIVE_CACHE_ENABLED),
        'band': _adaptive_band,
        'pair_max': effective_char_pair_cache_max(),
        'pair_len': len(_char_pair_cache),
        'pair_ceiling': _CHAR_PAIR_CACHE_MAX,
        'pair_floor': _CHAR_PAIR_CACHE_FLOOR,
        'pair_overload_floor': _CHAR_PAIR_CACHE_OVERLOAD_FLOOR,
        'weapon_max': effective_unit_weapon_cache_max(),
        'weapon_len': len(_unit_weapon_cache),
        'weapon_overload_floor': _UNIT_WEAPON_CACHE_OVERLOAD_FLOOR,
        # Substantive API only (excludes client_version + /api/*/status).
        'requests_per_min': _adaptive_requests_per_min(),
        'bsp_group_lru': len(_BSP_GROUP_LRU),
        'bsp_group_lru_max': _BSP_GROUP_LRU_MAX,
        'rankings_result_keys': len(_rankings_result_cache),
        'rss_mid_mb': round(float(mid_thr), 1),
        'rss_pressure_mb': round(float(press_thr), 1),
        'boot_rss_baseline_mb': (
            None if _BOOT_RSS_BASELINE_MB is None else round(float(_BOOT_RSS_BASELINE_MB), 1)
        ),
    }


def try_release_free_heap():
    """Return already-freed glibc arenas to the OS. Background thread only.

    CPython often keeps RSS high after cache shrinks. This does not change
    features. Never call from /health (Railway probes).
    """
    if not sys.platform.startswith('linux'):
        return False
    try:
        import ctypes
        libc = ctypes.CDLL('libc.so.6')
        return bool(libc.malloc_trim(0))
    except Exception:
        return False


def malloc_trim_status():
    """Last background malloc_trim snapshot for /health (read-only, no trim)."""
    last = _MALLOC_TRIM_LAST or {}
    ago = None
    try:
        mono = float(last.get('mono') or 0)
        if mono:
            ago = round(time.monotonic() - mono, 1)
    except (TypeError, ValueError):
        ago = None
    return {
        'last_before_mb': last.get('before_mb'),
        'last_after_mb': last.get('after_mb'),
        'last_freed_mb': last.get('freed_mb'),
        'last_ago_s': ago,
        'ok': bool(last.get('ok')),
    }


def release_free_heap_if_due(*, force=False, rss=None):
    """Background-only malloc_trim with a short interval during boot.

    The first three minutes after process start use a 15s interval so a
    post-deploy ~3GB spike can return heap quickly. Never call from /health.
    """
    global _MALLOC_TRIM_LAST_MONO
    if rss is None:
        rss = read_process_rss_mb()
    if rss is None:
        return None
    try:
        rss = float(rss)
    except (TypeError, ValueError):
        return None
    now = time.monotonic()
    interval = _MALLOC_TRIM_MIN_INTERVAL_SEC
    threshold = _MALLOC_TRIM_RSS_MB
    try:
        if (now - _PROCESS_START_MONO) < 180.0:
            interval = min(interval, 15.0)
            threshold = min(threshold, 1250.0)
    except Exception:
        pass
    if not force and rss < threshold:
        return None
    if not force and (now - _MALLOC_TRIM_LAST_MONO) < interval:
        return None
    _MALLOC_TRIM_LAST_MONO = now
    before = rss
    ok = False
    try:
        ok = bool(try_release_free_heap())
    except Exception:
        ok = False
    after = read_process_rss_mb()
    info = {
        'ok': ok,
        'before_mb': round(before, 1),
        'after_mb': None if after is None else round(float(after), 1),
        'freed_mb': None,
        'mono': now,
    }
    if after is not None:
        info['freed_mb'] = round(before - float(after), 1)
    _MALLOC_TRIM_LAST.update(info)
    if ok and after is not None:
        print(
            f'MSY malloc_trim: RSS {before:.0f}→{after:.0f} MB '
            f'({info["freed_mb"]:+.0f} MB)',
            flush=True,
        )
    return info


def _adaptive_tick():
    """Apply one budget step. Shrink immediately; grow only after two calm ticks."""
    global _adaptive_band, _adaptive_pair_max, _adaptive_wpn_max, _adaptive_up_streak
    if not _ADAPTIVE_CACHE_ENABLED:
        return None
    prev_band = _adaptive_band
    rss = read_process_rss_mb()
    rpm = _adaptive_requests_per_min()
    want = adaptive_band_for(rss, rpm)
    cur_i = _ADAPTIVE_BANDS.index(_adaptive_band)
    want_i = _ADAPTIVE_BANDS.index(want)
    if want_i < cur_i:
        band = want
        _adaptive_up_streak = 0
    elif want_i > cur_i:
        _adaptive_up_streak += 1
        band = want if _adaptive_up_streak >= 2 else _adaptive_band
        if band == want:
            _adaptive_up_streak = 0
    else:
        band = _adaptive_band
        _adaptive_up_streak = 0
    pair_max, wpn_max = _adaptive_limits(band, rss_mb=rss, rpm=rpm)
    _adaptive_band = band
    _adaptive_pair_max = pair_max
    _adaptive_wpn_max = wpn_max
    dropped_pair = _trim_bounded_cache_to(_char_pair_cache, pair_max) if len(_char_pair_cache) > pair_max else 0
    dropped_wpn = _trim_bounded_cache_to(_unit_weapon_cache, wpn_max) if len(_unit_weapon_cache) > wpn_max else 0
    # Elevated RSS (mid+) — free retainable warm bytes. Features unchanged; misses reload.
    # Hard pressure also shrinks BSP group LRU. Never sync from /health.
    aux = {}
    dropped_lru = 0
    mid_thr, press_thr = effective_adaptive_rss_thresholds()
    rss_mid = rss is not None and float(rss) >= mid_thr
    rss_hot = rss is not None and float(rss) >= press_thr
    overload = (
        band == 'pressure'
        and rss is not None
        and float(rss) >= float(press_thr)
        and int(rpm or 0) >= 60
    )
    if band == 'pressure' or rss_hot:
        # Tighter retain under true pressure (relative to effective thresholds).
        if overload or (rss is not None and float(rss) >= press_thr + 150.0):
            lru_keep = 8
        elif rss is not None and float(rss) >= press_thr + 50.0:
            lru_keep = 16
        else:
            lru_keep = 24
        with _BSP_GROUP_LRU_LOCK:
            while len(_BSP_GROUP_LRU) > lru_keep:
                _BSP_GROUP_LRU.popitem(last=False)
                dropped_lru += 1
        # Drop accidental full-catalog rankings blobs (sharded BSP is the serve path).
        try:
            for rk, rv in list(_rankings_result_cache.items()):
                groups = (rv or {}).get('groups') if isinstance(rv, dict) else None
                if isinstance(groups, list) and len(groups) > 80 and not (rv or {}).get('partial'):
                    _rankings_result_cache.pop(rk, None)
                    aux['rankings_full_dropped'] = int(aux.get('rankings_full_dropped') or 0) + 1
        except Exception:
            pass
    # Always run aux trim (cheap under budget). Detail can sit at ~9MB / max keys while
    # RSS stays ~1030 and band is calm — mid-only gate left that pressure untrimmed.
    try:
        A = _app()
        trim = getattr(A, 'pressure_trim_aux_caches', None)
        if callable(trim):
            aux2 = trim(rss_mb=rss) or {}
            for _k, _v in aux2.items():
                if isinstance(_v, int) and isinstance(aux.get(_k), int):
                    aux[_k] = int(aux.get(_k) or 0) + int(_v)
                elif _k not in aux or aux.get(_k) in (None, 0, ''):
                    aux[_k] = _v
    except Exception as exc:
        aux['err'] = str(exc)[:120]
    # Quiet by default. Oct 2026: mid↔pressure flaps from rpm (while RSS stays ~1.1–1.2GB)
    # logged every tick with huge pair→floor drops — noise, not owner action. Log only when:
    #   • aux trim actually freed retained bodies / API dicts / err, or
    #   • band changes while RSS is in the true pressure zone.
    # Routine rpm floor trim (dropped_pair / dropped_wpn) is silent.
    band_changed = band != prev_band
    stripped = int(aux.get('stripped_raw') or 0) + int(aux.get('detail_raw_stripped') or 0)
    api_evicted = int(aux.get('api_evicted') or 0) + int(aux.get('detail_evicted') or 0)
    rankings_dropped = int(aux.get('rankings_full_dropped') or 0)
    notable_aux = (
        stripped > 0
        or api_evicted > 0
        or rankings_dropped > 0
        or bool(aux.get('err'))
    )
    if notable_aux or (band_changed and rss_hot):
        print(
            f'MSY adaptive cache {prev_band}→{band}: pair→{pair_max} (-{dropped_pair}), '
            f'wpn→{wpn_max} (-{dropped_wpn}), bsp_lru=-{dropped_lru}, '
            f'stripped_raw={stripped}, api_evicted={api_evicted}, '
            f'rankings_full_dropped={rankings_dropped}, rpm={rpm}, rss={rss}',
            flush=True,
        )
    # After shrink, ask glibc to return free arenas (Linux/Railway only).
    # No gc.collect() here — that held the GIL for seconds at ~1.5GB RSS.
    try:
        release_free_heap_if_due(rss=rss)
    except Exception:
        pass
    return band


def _adaptive_loop():
    # Start quickly so a post-deploy RSS spike can be trimmed in the first
    # minute, not after BSP preload's calm-slot wait (up to 2–3 minutes).
    loop_t0 = time.monotonic()
    time.sleep(5)
    while True:
        try:
            rss_now = read_process_rss_mb()
            if _BOOT_RSS_BASELINE_MB is None and (time.monotonic() - loop_t0) >= 40.0:
                note_boot_rss_baseline(rss_now)
            else:
                revise_boot_rss_baseline_if_settled(rss_now)
            _adaptive_tick()
        except Exception as exc:
            print(f'MSY adaptive cache tick failed: {exc}')
        time.sleep(_ADAPTIVE_TICK_SEC)


def start_adaptive_cache_budget():
    global _adaptive_started
    if not _ADAPTIVE_CACHE_ENABLED or _adaptive_started:
        return
    _adaptive_started = True
    threading.Thread(target=_adaptive_loop, name='msy-adaptive-cache', daemon=True).start()

    def _arm_boot_rss_baseline():
        # After secondary prewarm typically settles (~45s), lock the floor watermark.
        time.sleep(45)
        try:
            note_boot_rss_baseline()
        except Exception as exc:
            print(f'MSY boot RSS baseline failed: {exc}', flush=True)

    threading.Thread(
        target=_arm_boot_rss_baseline, name='msy-boot-rss-baseline', daemon=True
    ).start()


def _cached_best_ex_weapon(uid, stat_mode, lc):
    del stat_mode  # weapon pick derives per-weapon stat mode internally
    key = (str(uid), str(lc))
    hit = _unit_weapon_cache.get(key)
    if hit is not None:
        return hit
    return _cache_put_bounded(
        _unit_weapon_cache, key, _best_ex_weapon(uid, None, lc), effective_unit_weapon_cache_max()
    )


def _cached_char_pair_totals(cid, uid, lc, *, cp_on=True, vigor='super'):
    # Bin non-super vigors together — Supercharged EX tiers only apply at super.
    vigor_bin = 'super' if str(vigor or 'super') == 'super' else 'nonsuper'
    key = (str(cid), str(uid), str(lc), bool(cp_on), vigor_bin)
    hit = _char_pair_cache.get(key)
    if hit is not None:
        return hit
    value = (
        _char_totals_for_pair_max(cid, uid, lc, vigor=vigor_bin if vigor_bin == 'super' else 'high')
        if cp_on
        else _char_totals_for_pair_no_cp(cid, uid, lc)
    )
    return _cache_put_bounded(_char_pair_cache, key, value, effective_char_pair_cache_max())


def compute_pair_damage(uid, cid, lc='EN', *, lb_tier=3, vigor='super', def_tier=1,
                        def_unit_override=None, def_char_override=None, wpn=None,
                        cp_on=True, pep_on=True, active_skills=True):
    A = _app()
    uid = A.normalize_id(uid)
    cid = A.normalize_id(cid)
    if cid not in A.char_list_playable_ids:
        return None
    info = A.unit_info_map.get(uid)
    if not info:
        return None
    ri = str(info.get('rarity', '1'))
    ldc = _ldc(lc)
    if wpn is None:
        wpn = _cached_best_ex_weapon(uid, None, lc)
    if not wpn or wpn['power'] <= 0:
        return None
    stat_mode = wpn.get('stat_mode') or _unit_stat_mode(
        ri, wid=wpn.get('wid'), wm=wpn.get('wm'), info=info, uid=uid,
    )

    def_total, defender_char_def, def_label = _resolve_defender_stats(
        def_tier, def_unit_override=def_unit_override, def_char_override=def_char_override,
    )
    tier_key = max(1, min(4, int(def_tier or 1)))

    totals, pair_ok = _cached_char_pair_totals(cid, uid, lc, cp_on=cp_on, vigor=vigor)
    skill_dmg = _char_active_skill_dmg_bonuses(cid, lc) if active_skills else 0
    char_atk, formula_stat = _formula_char_atk_for_pair(
        cid, uid, lc, wpn.get('attr'), cp_on=cp_on, active_skills=active_skills, vigor=vigor,
    )
    unit_atk = _unit_atk_max(uid, info, stat_mode, lc, cid, pair_ok, cp_on=cp_on)
    if pep_on:
        pep_atk_pct = _pilot_pep_unit_stat_bonus_pct(
            cid, uid, lc, cp_on=cp_on, pair_ok=pair_ok,
        )
        if pep_atk_pct:
            unit_atk = math.floor(unit_atk * (100 + pep_atk_pct) / 100)

    passive_dmg_dealt, crit_up = _char_pilot_dmg_bonuses(cid, uid, lc, cp_on=cp_on)
    dmg_dealt = passive_dmg_dealt + skill_dmg
    crit_up += _unit_crit_dmg_up(uid, lc, cp_on=cp_on, stat_mode=stat_mode)
    crit_up += _weapon_crit_dmg_up(wpn, uid, lc, stat_mode)

    pep_def_dn = 0
    if pep_on:
        pep = _collect_pilot_pep_bonuses(cid, uid, lc)
        pep_def_dn = int(pep.get('def_dn') or 0)
    def_debuff = _effective_def_debuff_pct(
        wpn['ws'], wpn['wm'], uid, ldc, lc, stat_mode, vigor, pep_def_dn,
    )

    crit_rate = int(wpn.get('base_crit') or 0)
    if pep_on:
        crit_rate += _pilot_affinity_weapon_crit(cid, uid, lc)
    if active_skills:
        crit_rate += _char_skill_crit_rate(cid, lc)
    crit_rate = min(100, max(0, crit_rate))

    guaranteed_crit = (
        _pair_guaranteed_crit(uid, cid, lc, wpn, crit_rate, vigor=vigor)
        if cp_on else False
    )

    vp = _VIGOR.get(vigor) or _VIGOR['super']
    unit_def_after = _sim_def_after_debuff(def_total, 0, def_debuff)
    dmg_mult = dmg_dealt + vp['dmg_bonus_pct']

    normal, battle, cwp = _calc_damage_core(
        unit_atk, char_atk, defender_char_def, unit_def_after, wpn['power'],
        def_debuff_pct=def_debuff,
        extra_dmg_pct=dmg_mult,
    )
    plain_crit, super_crit = _calc_crit_damage(
        battle, cwp,
        extra_dmg_pct=dmg_mult,
        crit_dmg_up_pct=crit_up,
        vigor=vigor,
    )
    can_crit = guaranteed_crit or crit_rate > 0
    rank_super_crit = super_crit if can_crit else normal
    rank_crit = plain_crit if can_crit else normal
    expected = int(normal * (100 - crit_rate) / 100 + super_crit * crit_rate / 100)
    # 0% crit cannot land a crit — never store theoretical crit as peak.
    peak = normal if not can_crit else (super_crit if guaranteed_crit else max(super_crit, expected))

    return {
        'normal_dmg': normal,
        'crit_dmg': rank_crit,
        'super_crit_dmg': rank_super_crit,
        'expected_dmg': expected,
        'peak_dmg': peak,
        'guaranteed_crit': guaranteed_crit,
        'crit_rate': crit_rate,
        'weapon_power': wpn['power'],
        'def_debuff_pct': def_debuff,
        'def_tier': tier_key,
        'def_unit_def': def_total,
        'def_char_def': int(defender_char_def),
        'def_label': def_label,
        'pair_ok': pair_ok,
        'char_atk': char_atk,
        'formula_stat': formula_stat,
        'dmg_dealt_pct': int(dmg_dealt),
        'dmg_dealt_passive_pct': int(passive_dmg_dealt),
        'vigor_dmg_pct': int(vp['dmg_bonus_pct']),
        'active_skills_on': bool(active_skills),
    }


@lru_cache(maxsize=1)
def _linked_char_by_unit():
    """UnitId → Linked CharacterId from master m_linked_character_unit."""
    A = _app()
    path = os.path.join(_msy_app_root(), 'data', 'EN', 'master', 'm_linked_character_unit.json')
    out = {}
    try:
        with open(path, encoding='utf-8') as fh:
            rows = json.load(fh)
        for row in rows or []:
            uid = A.normalize_id(row.get('UnitId'))
            cid = A.normalize_id(row.get('CharacterId'))
            if uid and cid and cid in A.char_info_map:
                out[uid] = cid
    except (OSError, json.JSONDecodeError, TypeError, ValueError):
        pass
    return out


def _bundled_pilot_id(uid):
    A = _app()
    uid = A.normalize_id(uid)
    linked = _linked_char_by_unit()
    rec = linked.get(uid)
    if not rec:
        info = A.unit_info_map.get(uid) or {}
        rec = A.normalize_id(info.get('recommend_character_id') or '0')
        if rec == '0':
            rec = A.normalize_id(A.MANUAL_UNIT_RECOMMEND_CHARACTER_MAP.get(uid, '0'))
    if rec != '0' and rec in A.char_info_map:
        return rec
    return None


@lru_cache(maxsize=1)
def _linked_character_ids():
    """Characters bound to SD units (Linked Character) — cannot pilot other units."""
    A = _app()
    out = set(_linked_char_by_unit().values())
    for uid in A.unit_list_playable_ids:
        info = A.unit_info_map.get(uid)
        if not info or not A._unit_has_sd_mechanism(info, uid):
            continue
        bp = _bundled_pilot_id(uid)
        if bp:
            out.add(A.normalize_id(bp))
    return frozenset(out)


def _is_sd_unit(uid, info=None):
    A = _app()
    info = info or A.unit_info_map.get(A.normalize_id(uid)) or {}
    return A._unit_has_sd_mechanism(info, uid)


def _eligible_pilots_for_unit(uid, pilot_ids, exclude, same_role_only=False):
    uid = _app().normalize_id(uid)
    if _is_sd_unit(uid):
        bp = _bundled_pilot_id(uid)
        if not bp or (uid, bp) in exclude:
            return []
        return [bp]
    linked = _linked_character_ids()
    out = []
    for i, cid in enumerate(pilot_ids):
        if i and i % 32 == 0:
            time.sleep(0)
        cid_n = _app().normalize_id(cid)
        if cid_n in linked:
            continue
        if (uid, cid_n) in exclude:
            continue
        if same_role_only and not _pilot_role_matches_unit(uid, cid_n):
            continue
        out.append(cid_n)
    return out


def _filter_non_ur(pilot_ids):
    A = _app()
    out = []
    for cid in pilot_ids:
        ri = str((A.char_info_map.get(cid) or {}).get('rarity', '1'))
        if A.RARITY_MAP.get(ri, 'N') != 'UR':
            out.append(cid)
    return out


def _filter_ur_only(pilot_ids):
    A = _app()
    out = []
    for cid in pilot_ids:
        ri = str((A.char_info_map.get(cid) or {}).get('rarity', '1'))
        if A.RARITY_MAP.get(ri, 'N') == 'UR':
            out.append(cid)
    return out


def _filter_non_shinn(pilot_ids):
    A = _app()
    sid = A.normalize_id(SHINN_EX_CHAR_ID)
    return [cid for cid in pilot_ids if A.normalize_id(cid) != sid]


def _filter_pilots_by_role(pilot_ids, role_id):
    want = str(role_id or '')
    if not want:
        return list(pilot_ids)
    return [cid for cid in pilot_ids if _char_role(cid) == want]


def _filter_non_guaranteed_crit(uid, pilot_ids, unit_wpn, lc, exclude):
    """Drop pilots with guaranteed crit (ability, EX weapon trait, or 100% crit rate)."""
    A = _app()
    uid = A.normalize_id(uid)
    info = A.unit_info_map.get(uid) or {}
    stat_mode = _unit_stat_mode(str(info.get('rarity', '1')), info=info)
    ldc = _ldc(lc)
    out = []
    for cid in pilot_ids:
        if (uid, cid) in exclude:
            continue
        if _char_guaranteed_crit(cid, lc, vigor='super', cp_on=True, uid=uid):
            continue
        if unit_wpn and _weapon_grants_guaranteed_crit(
            unit_wpn.get('ws'), unit_wpn.get('wm'), uid, ldc, lc, stat_mode,
        ):
            continue
        crit = int(unit_wpn.get('base_crit') or 0) if unit_wpn else 0
        crit += _pilot_affinity_weapon_crit(cid, uid, lc)
        crit += _char_skill_crit_rate(cid, lc)
        if crit >= 100:
            continue
        out.append(cid)
    return out


def _rankings_from_multi_vigor_pairs(all_pairs, top_pilots, lc, *, attach_skills=True):
    """Build super/crit/normal leaderboards using the correct vigor per mode."""
    rankings = {}
    for mode, dmg_key, vigor_key in _RANK_MODE_VIGOR:
        scored = []
        for cid, by_vigor in all_pairs:
            d = (by_vigor or {}).get(vigor_key)
            if not d:
                continue
            # Rank by mode field (super_crit_dmg / crit_dmg / …), not peak_dmg.
            # peak_dmg on older caches can inflate 0% crit pilots with theoretical crit.
            sc = int(d.get(dmg_key, 0) or 0) or int(d.get('peak_dmg', 0) or 0)
            if sc <= 0:
                continue
            scored.append((sc, cid, d))
        if not scored:
            continue
        scored.sort(key=lambda x: (-x[0], x[1]))
        top = scored[: max(1, int(top_pilots or 10))]
        pilots_out = []
        by_cid = {str(cid0): (bv or {}) for cid0, bv in (all_pairs or [])}
        for i, (sc, cid, d) in enumerate(top):
            by_v = by_cid.get(str(cid)) or {}
            d_high = by_v.get('high') or {}
            d_max = by_v.get('max') or {}
            d_super = by_v.get('super') or {}
            if 'guaranteed_crit' in d:
                gc = bool(d.get('guaranteed_crit'))
            else:
                gc = _char_guaranteed_crit(cid, lc, vigor=vigor_key, cp_on=True)
            crit_rate = 100 if gc else int(d.get('crit_rate') or 0)
            can_crit = gc or crit_rate > 0
            # Cross-vigor fields so metric switch / dual display is Max vs Supercharged, not one vigor copied thrice.
            # published_dc rows set crit_dmg==super_crit_dmg within a single vigor run — take each vigor's hit.
            normal = int(
                d_high.get('normal_dmg')
                or d.get('normal_dmg')
                or 0
            )
            crit_dmg = int(
                d_max.get('super_crit_dmg')
                or d_max.get('crit_dmg')
                or d.get('crit_dmg')
                or 0
            )
            super_crit = int(
                d_super.get('super_crit_dmg')
                or d_super.get('crit_dmg')
                or d.get('super_crit_dmg')
                or 0
            )
            peak = int(d.get('peak_dmg') or 0)
            if not can_crit:
                # Sanitize older DC rows that stored theoretical crit as peak.
                super_crit = normal
                crit_dmg = normal
                peak = normal
            elif gc:
                peak = max(peak, super_crit, crit_dmg)
            pilots_out.append({
                'rank': i + 1,
                'char': _entity_brief_char(cid, lc),
                'normal_dmg': normal,
                'crit_dmg': crit_dmg,
                'super_crit_dmg': super_crit,
                'expected_dmg': d['expected_dmg'],
                'peak_dmg': peak if can_crit else normal,
                'guaranteed_crit': gc,
                'crit_rate': crit_rate,
                'pair_ok': d['pair_ok'],
                'char_atk': d.get('char_atk', 0),
                'formula_stat': d.get('formula_stat', ''),
                'dmg_dealt_pct': d.get('dmg_dealt_pct', 0),
                'dmg_dealt_passive_pct': d.get('dmg_dealt_passive_pct', d.get('dmg_dealt_pct', 0)),
                'vigor_dmg_pct': d.get('vigor_dmg_pct', 0),
                'vigor': vigor_key,
                'active_skills': (
                    _msy_pilot_active_skills(cid, lc)
                    if attach_skills and d.get('active_skills_on', True) else []
                ),
                'active_skills_on': bool(d.get('active_skills_on', True)),
                'score': sc,
            })
        rankings[mode] = {
            'max_damage': top[0][0],
            'vigor': vigor_key,
            'pilots': pilots_out,
        }
    return rankings


def _multi_vigor_pairs_for_candidates(uid, candidates, lc, lb_tier, def_tier, unit_wpn, *,
                                      def_unit_override=None, def_char_override=None, cp_on=True,
                                      pep_on=True, lite=False, rank_mode=None, active_skills=True):
    vigors = _MSY_VIGOR_LEVELS
    if lite:
        vigors = (_VIGOR_FOR_RANK_MODE.get(rank_mode or 'super_crit', 'super'),)
    pairs = []
    for cid in candidates:
        by_vigor = {}
        for v in vigors:
            dmg = compute_pair_damage(
                uid, cid, lc, lb_tier=lb_tier, vigor=v,
                def_tier=def_tier, def_unit_override=def_unit_override,
                def_char_override=def_char_override, wpn=unit_wpn,
                cp_on=cp_on, pep_on=pep_on, active_skills=active_skills,
            )
            if dmg:
                by_vigor[v] = dmg
        if by_vigor:
            pairs.append((cid, by_vigor))
    return pairs


def _rankings_no_cp_for_tier_lite(dt, all_pairs, top_pilots, uid, lc, lb_tier, unit_wpn, *,
                                    def_unit_override=None, def_char_override=None, rank_mode='super_crit'):
    """CP-off rankings for lite page builds — re-sim only pilots in the CP-on top list."""
    rk_on = _rankings_from_multi_vigor_pairs(all_pairs, top_pilots, lc)
    top_cids = []
    for block in (rk_on or {}).values():
        for pilot in block.get('pilots') or []:
            cid = _app().normalize_id((pilot.get('char') or {}).get('id'))
            if cid and cid not in top_cids:
                top_cids.append(cid)
    if not top_cids:
        return rk_on
    pairs_ncp = _multi_vigor_pairs_for_candidates(
        uid, top_cids, lc, lb_tier, dt, unit_wpn,
        def_unit_override=def_unit_override, def_char_override=def_char_override,
        cp_on=False, lite=True, rank_mode=rank_mode,
    )
    return _rankings_from_multi_vigor_pairs(pairs_ncp, top_pilots, lc) if pairs_ncp else {}


def _rankings_no_pep_for_tier_lite(dt, all_pairs, top_pilots, uid, lc, lb_tier, unit_wpn, *,
                                    def_unit_override=None, def_char_override=None, rank_mode='super_crit'):
    """PEP-off rankings for lite page builds — re-sim only pilots in the PEP-on top list."""
    rk_on = _rankings_from_multi_vigor_pairs(all_pairs, top_pilots, lc)
    top_cids = []
    for block in (rk_on or {}).values():
        for pilot in block.get('pilots') or []:
            cid = _app().normalize_id((pilot.get('char') or {}).get('id'))
            if cid and cid not in top_cids:
                top_cids.append(cid)
    if not top_cids:
        return rk_on
    pairs_npep = _multi_vigor_pairs_for_candidates(
        uid, top_cids, lc, lb_tier, dt, unit_wpn,
        def_unit_override=def_unit_override, def_char_override=def_char_override,
        cp_on=True, pep_on=False, lite=True, rank_mode=rank_mode,
    )
    return _rankings_from_multi_vigor_pairs(pairs_npep, top_pilots, lc) if pairs_npep else {}


def _rankings_no_cp_pep_for_tier_lite(dt, all_pairs, top_pilots, uid, lc, lb_tier, unit_wpn, *,
                                      def_unit_override=None, def_char_override=None, rank_mode='super_crit'):
    """CP+PEP off rankings for lite builds — re-sim top pilots with both passives disabled."""
    rk_on = _rankings_from_multi_vigor_pairs(all_pairs, top_pilots, lc)
    top_cids = []
    for block in (rk_on or {}).values():
        for pilot in block.get('pilots') or []:
            cid = _app().normalize_id((pilot.get('char') or {}).get('id'))
            if cid and cid not in top_cids:
                top_cids.append(cid)
    if not top_cids:
        return rk_on
    pairs_off = _multi_vigor_pairs_for_candidates(
        uid, top_cids, lc, lb_tier, dt, unit_wpn,
        def_unit_override=def_unit_override, def_char_override=def_char_override,
        cp_on=False, pep_on=False, lite=True, rank_mode=rank_mode,
    )
    return _rankings_from_multi_vigor_pairs(pairs_off, top_pilots, lc) if pairs_off else {}


def _unit_is_defense_role(uid):
    info = _app().unit_info_map.get(_app().normalize_id(uid)) or {}
    return str(info.get('role', '')) == _DEFENSE_ROLE_ID


def _unit_final_stats(uid, cid, lc, *, cp_on=True, pep_on=True):
    """LB3 unit HP/ATK/DEF (+ pair/PEP ATK%) for defender scoring."""
    A = _app()
    uid = A.normalize_id(uid)
    cid = A.normalize_id(cid)
    info = A.unit_info_map.get(uid) or {}
    ri = str(info.get('rarity', '1'))
    stat_mode = _unit_stat_mode(ri, info=info, uid=uid)
    ldc = _ldc(lc)
    block = A._unit_max_lb_stat_block(uid, info, A.unit_stat_map.get(uid, {}), ldc)
    if not block:
        return {'HP': 0, 'ATK': 0, 'DEF': 0, 'stat_mode': stat_mode, 'pair_ok': False}
    fs = A._unit_lb_row_to_api(block, stat_mode, bool(cp_on))
    totals, pair_ok = _cached_char_pair_totals(cid, uid, lc, cp_on=cp_on)
    unit_atk = float(fs.get('ATK', 0) or 0)
    unit_def = float(fs.get('DEF', 0) or 0)
    unit_hp = float(fs.get('HP', 0) or 0)
    row = (A.CHAR_PAIR_UNIT_STAT_MOD_PCT.get(cid) or {}).get(uid)
    if cp_on and pair_ok and row:
        atk_pct = int(row.get('atk_pct') or 0) if isinstance(row, dict) else 0
        def_pct = int(row.get('def_pct') or 0) if isinstance(row, dict) else 0
        if atk_pct:
            unit_atk = math.floor(unit_atk * (100 + atk_pct) / 100)
        if def_pct:
            unit_def = math.floor(unit_def * (100 + def_pct) / 100)
    if pep_on:
        pep_atk_pct = _pilot_pep_unit_stat_bonus_pct(
            cid, uid, lc, cp_on=cp_on, pair_ok=pair_ok,
        )
        if pep_atk_pct:
            unit_atk = math.floor(unit_atk * (100 + pep_atk_pct) / 100)
    char_def = int(round(float(totals.get('Defense', 0) or 0)))
    return {
        'HP': int(unit_hp),
        'ATK': int(unit_atk),
        'DEF': int(unit_def),
        'char_def': char_def,
        'stat_mode': stat_mode,
        'pair_ok': pair_ok,
    }


_DMG_TAKEN_DOWN_RE = re.compile(
    # EN affinity lines: "reduce damage taken by 15%."
    r'[Rr]educe\s+(?:own\s+)?damage\s+taken\s+by\s+(\d+)\s*%|'
    r'Damage\s+Taken\s*[-\u2212\uFF0D]\s*(\d+)\s*%|'
    r'自身受到的損傷減輕(\d+)%|'
    r'受到傷害\s*[-\u2212\uFF0D]\s*(\d+)\s*%|'
    r'被ダメージ(?:を)?(?:軽減|減少).*?(\d+)\s*[%％]|'
    r'被ダメージ\s*[-\u2212\uFF0D]\s*(\d+)\s*[%％]',
    re.I,
)
_EN_SUSTAIN_RE = re.compile(
    r'(?:recover|restore|regain)\s+(?:own\s+)?EN\b|'
    r'EN\s+(?:cost|consumption)\s*[-\u2212\uFF0D]|'
    r'回復.*?EN|EN.*?回復|EN消費\s*[-\u2212\uFF0D]',
    re.I,
)


def _ability_detail_texts(cid, uid, lc, *, cp_on=True):
    """Yield applicable ability detail texts for a unit×pilot pair."""
    A = _app()
    cid = A.normalize_id(cid)
    uid = A.normalize_id(uid)
    for bab in _build_char_ac_calc(cid, lc):
        for src in _iter_char_ability_active(bab, cid):
            for d2 in src.get('details') or []:
                if isinstance(d2, dict):
                    txt = str(d2.get('text') or '')
                    cond_groups = d2.get('condition_groups') or []
                else:
                    txt = str(d2 or '')
                    cond_groups = []
                if not txt:
                    continue
                has_cond = bool(cond_groups) or bool(re.search(r'when\s+|if\s+|搭乗|時', txt, re.I))
                if has_cond:
                    if not cp_on:
                        continue
                    if cond_groups and not _msy_ability_cond_meets(uid, cid, lc, cond_groups):
                        continue
                    if not cond_groups and not _pilot_bonus_text_applies(
                        uid, cid, _ldc(lc), lc, txt, d2 if isinstance(d2, dict) else None,
                    ):
                        continue
                yield txt


def _pair_dmg_taken_down_pct(cid, uid, lc, *, cp_on=True):
    """Sum Damage Taken -N% from pilot abilities (CP-gated when unmet)."""
    total = 0
    for txt in _ability_detail_texts(cid, uid, lc, cp_on=cp_on):
        for m in _DMG_TAKEN_DOWN_RE.finditer(txt):
            g = next((x for x in m.groups() if x), None)
            if g:
                total += int(g)
    return min(80, max(0, total))


def _pair_en_sustain_score(cid, uid, lc):
    """0–10 heuristic from EN recovery / EN cost reduction text."""
    score = 0
    for txt in _ability_detail_texts(cid, uid, lc, cp_on=True):
        if _EN_SUSTAIN_RE.search(txt):
            score += 4
    return min(10, score)


_SUPPORT_DEF_PLUS_COUNT_RE = re.compile(
    r'(?:support\s*defen[cs]e|支援防[禦御])[\s\S]{0,24}[+＋]\s*(\d+)(?!\d)',
    re.IGNORECASE,
)

# Flat bonus when a series-gated Support Defense +N grant is active for this unit.
_SERIES_SD_BONUS_PTS = 6.0


def _detail_has_series_condition(d2):
    if not isinstance(d2, dict):
        return False
    for g in d2.get('condition_groups') or []:
        for c in (g.get('conditions') or []):
            if not isinstance(c, dict):
                continue
            if c.get('type') == 'series' or c.get('source') == 'series':
                return True
    return False


def _support_def_grants(cid, uid=None, lc='EN'):
    """Count Support Defense +N grants that apply for this unit×pilot.

    Series-/tag-conditional SD lines (e.g. \"When piloting units from specified series,
    Support Defense +1\") are only counted when the unit meets the condition.
    Returns ``{count, series_sd_active}``.
    """
    A = _app()
    cid = A.normalize_id(cid)
    uid = A.normalize_id(uid) if uid else None
    total = 0
    series_sd_active = False
    for bab in _build_char_ac_calc(cid, lc):
        for src in _iter_char_ability_active(bab, cid):
            for d2 in src.get('details') or []:
                if isinstance(d2, dict):
                    txt = str(d2.get('text') or '')
                    cond_groups = d2.get('condition_groups') or []
                else:
                    txt = str(d2 or '')
                    cond_groups = []
                if not txt:
                    continue
                m = _SUPPORT_DEF_PLUS_COUNT_RE.search(txt)
                if not m:
                    continue
                n = max(0, int(m.group(1) or 0))
                if n <= 0:
                    continue
                is_series = _detail_has_series_condition(d2) if isinstance(d2, dict) else False
                if cond_groups:
                    if not uid or not _msy_ability_cond_meets(uid, cid, lc, cond_groups):
                        continue
                elif re.search(r'when\s+piloting|搭乘|搭乗', txt, re.I):
                    # Text gate without structured groups — require unit match helpers.
                    if not uid or not _pilot_bonus_text_applies(
                        uid, cid, _ldc(lc), lc, txt, d2 if isinstance(d2, dict) else None,
                    ):
                        continue
                total += n
                if is_series:
                    series_sd_active = True
    return {'count': total, 'series_sd_active': series_sd_active}


def _support_def_plus_count(cid, uid=None, lc='EN'):
    """Sum of applicable Support Defense +N grants for unit×pilot (or all if uid omitted)."""
    return int(_support_def_grants(cid, uid, lc).get('count') or 0)


def _support_def_score_parts(cid, uid=None, lc='EN'):
    """Return ``{base, series_bonus, total, count, series_sd_active}`` for defender scoring.

    SDx2 only when applicable Support Defense +N grants >= 2 for this unit.
    Series-conditional SD that applies adds ``_SERIES_SD_BONUS_PTS``.
    """
    g = _support_def_grants(cid, uid, lc)
    n = int(g.get('count') or 0)
    base = 18.0 if n >= 2 else (9.0 if n >= 1 else 0.0)
    series_bonus = _SERIES_SD_BONUS_PTS if g.get('series_sd_active') else 0.0
    return {
        'base': base,
        'series_bonus': series_bonus,
        'total': base + series_bonus,
        'count': n,
        'series_sd_active': bool(g.get('series_sd_active')),
    }


def _support_def_score(cid, uid=None, lc='EN'):
    return float(_support_def_score_parts(cid, uid, lc).get('total') or 0)


def _top_two_attack_weapons(uid, lc):
    """Best + next-best attack-power non-MAP weapons for bully baseline."""
    A = _app()
    ldc = _ldc(lc)
    uid = A.normalize_id(uid)
    info = A.unit_info_map.get(uid) or {}
    ri = str(info.get('rarity', '1'))
    wtm = ldc.get('weapon_trait_map', {}) or {}
    wcm = ldc.get('weapon_capability_map', {}) or {}
    wtdm = ldc.get('weapon_trait_detail_map', {}) or {}
    ranked = []
    for wp in A.unit_weapon_map.get(uid, []) or []:
        wid = A.normalize_id(wp.get('id'))
        wm = A.weapon_info_map.get(wid, {})
        wt = str(wm.get('weapon_type', '1') or '1')
        if wt == '3':
            continue
        sm = _unit_stat_mode(ri, wid=wid, wm=wm, info=info, uid=uid)
        try:
            ws = A.resolve_weapon_stats(
                wm, A.weapon_status_map, A.weapon_correction_map,
                wtm, wcm, A.growth_pattern_map, A.weapon_trait_change_map, wtdm,
                wid=wid, lang_code=lc, unit_id=uid,
            )
        except Exception:
            continue
        lv_idx = _best_weapon_level_index(ws, wm, uid, ldc, lc, sm)
        # Same full-HP select score as /cal + BSP (exclude lower-remaining-HP POW).
        power = _computed_weapon_power_at_level(
            ws, wm, uid, ldc, lc, sm, lv_idx, for_select=True,
        )
        if power <= 0:
            continue
        lv_row = _weapon_level_row(ws, lv_idx)
        is_ex = bool(wm.get('is_ex') or ws.get('is_ex') or str(wm.get('ex_type', '0')) not in ('0', '', 'None'))
        ranked.append({
            'wid': wid, 'wm': wm, 'ws': ws, 'power': power,
            'wpn_lv': lv_idx,
            'base_crit': int(lv_row.get('critical', 0) or 0),
            'attr': wm.get('attack_attribute', '1'), 'weapon_type': wt,
            'stat_mode': sm, 'is_ex': is_ex,
        })
    ranked.sort(key=lambda w: (-int(w.get('power') or 0), -int(bool(w.get('is_ex')))))
    return ranked[:2]


def _bully_attack_profile(lc='EN'):
    """Fixed Destiny+Shinn attacker stats/weapons for defender HTK."""
    A = _app()
    uid = A.normalize_id(_DEFENDER_BULLY_UNIT_ID)
    cid = A.normalize_id(_DEFENDER_BULLY_CHAR_ID)
    info = A.unit_info_map.get(uid) or {}
    wpns = _top_two_attack_weapons(uid, lc)
    if not wpns:
        return None
    dmg = compute_pair_damage(uid, cid, lc, vigor='super', def_tier=3, wpn=wpns[0], active_skills=True)
    if not dmg:
        return None
    # Reuse ATK from a dummy resolve — store unit/char atk via compute internals
    totals, pair_ok = _cached_char_pair_totals(cid, uid, lc, cp_on=True)
    unit_atk = _unit_atk_max(uid, info, wpns[0].get('stat_mode') or _unit_stat_mode(str(info.get('rarity', '1')), info=info), lc, cid, pair_ok, cp_on=True)
    pep_atk = _pilot_pep_unit_stat_bonus_pct(cid, uid, lc, cp_on=True, pair_ok=pair_ok)
    if pep_atk:
        unit_atk = math.floor(unit_atk * (100 + pep_atk) / 100)
    char_atk = int(dmg.get('char_atk') or 0)
    dmg_dealt = int(dmg.get('dmg_dealt_pct') or 0)
    return {
        'unit_id': uid,
        'char_id': cid,
        'unit_atk': int(unit_atk),
        'char_atk': char_atk,
        'dmg_dealt': dmg_dealt,
        'weapons': wpns,
    }


def _inbound_normal_damage(bully, defender_unit_atk_unused, defender_unit_def, defender_char_def,
                           wpn, *, taken_down_pct=0, shield=True, vigor='super'):
    """Damage received by defender from fixed bully weapon (normal hit, shield on)."""
    del defender_unit_atk_unused
    vp = _VIGOR.get(vigor) or _VIGOR['super']
    # Attacker side: no DEF debuff assumed for fair HTK baseline
    extra = int(bully.get('dmg_dealt') or 0) + int(vp['dmg_bonus_pct']) - int(taken_down_pct or 0)
    normal, battle, cwp = _calc_damage_core(
        int(bully['unit_atk']), int(bully['char_atk']),
        int(defender_char_def), int(defender_unit_def),
        int(wpn.get('power') or 0),
        def_debuff_pct=0,
        extra_dmg_pct=extra,
    )
    defend_mult = 0.6 if shield else 0.8
    return max(0, int(math.ceil(normal * defend_mult))), int(battle), int(cwp)


def _rankings_no_active_skills_for_unit(uid, pilot_ids, exclude, lc, top_pilots, *,
                                         def_tier=3, lb_tier=3, lite=False, rank_mode='super_crit',
                                         active_filter=None):
    """Fair skills-off Top N from full BSP candidate pool (not skills-on Top 10)."""
    A = _app()
    uid = A.normalize_id(uid)
    info = A.unit_info_map.get(uid) or {}
    unit_wpn = _cached_best_ex_weapon(uid, None, lc)
    if not unit_wpn:
        return {}
    active = _eligible_pilots_for_unit(uid, pilot_ids, exclude)
    if active_filter:
        active = [cid for cid in active if active_filter(cid)]
    if not active:
        return {}
    candidates = _bsp_candidate_pilots_for_unit(
        uid, active, info, unit_wpn,
        unit_wpn.get('stat_mode') or _unit_stat_mode(str(info.get('rarity', '1')), info=info),
        lc,
    )
    if not candidates:
        return {}
    store_top = max(int(top_pilots or 10), _BSP_STORE_TOP_PILOTS)
    pairs = _multi_vigor_pairs_for_candidates(
        uid, candidates, lc, lb_tier, def_tier, unit_wpn,
        cp_on=True, pep_on=True, lite=lite, rank_mode=rank_mode, active_skills=False,
    )
    if not pairs:
        return {}
    rk = _rankings_from_multi_vigor_pairs(pairs, store_top, lc)
    # Mark skills off on rows (hide active skill icons in UI)
    for block in (rk or {}).values():
        for p in block.get('pilots') or []:
            p['active_skills'] = []
            p['active_skills_on'] = False
    return rk


def enrich_group_no_active_skills(g, lc='EN', *, top_pilots=None, def_tier=3, lite=False,
                                    rank_mode='super_crit', pilot_ids=None, exclude=None,
                                    force=False):
    if not g or g.get('pending'):
        return g
    existing = g.get('rankings_no_active_skills') or {}
    ver_ok = int(g.get('skills_off_board_version') or 0) >= int(_SKILLS_OFF_BOARD_VERSION)
    if (
        not force and ver_ok and isinstance(existing, dict)
        and (existing.get(rank_mode) or {}).get('pilots')
    ):
        return g
    A = _app()
    uid = A.normalize_id((g.get('unit') or {}).get('id'))
    if not uid:
        return g
    pilots = pilot_ids or _pilot_pool_ids()
    excl = exclude if exclude is not None else set()
    built = _rankings_no_active_skills_for_unit(
        uid, pilots, excl, lc, top_pilots or _BSP_STORE_TOP_PILOTS,
        def_tier=def_tier, lite=lite, rank_mode=rank_mode,
    )
    if not built:
        return g
    out = dict(g)
    out['rankings_no_active_skills'] = built
    if _unit_is_attack_role(uid):
        support_built = _rankings_no_active_skills_for_unit(
            uid, pilots, excl, lc, top_pilots or _BSP_STORE_TOP_PILOTS,
            def_tier=def_tier, lite=lite, rank_mode=rank_mode,
            active_filter=lambda cid: _char_role(cid) == _SUPPORT_ROLE_ID,
        )
        if support_built:
            out['rankings_no_active_skills_support_role'] = support_built
        support_ur_built = _rankings_no_active_skills_for_unit(
            uid, pilots, excl, lc, top_pilots or _BSP_STORE_TOP_PILOTS,
            def_tier=def_tier, lite=lite, rank_mode=rank_mode,
            active_filter=lambda cid: (
                _char_role(cid) == _SUPPORT_ROLE_ID
                and A.RARITY_MAP.get(str((A.char_info_map.get(cid) or {}).get('rarity', '1')), 'N') == 'UR'
            ),
        )
        if support_ur_built:
            out['rankings_no_active_skills_support_role_ur_only'] = support_ur_built
        support_no_ur_built = _rankings_no_active_skills_for_unit(
            uid, pilots, excl, lc, top_pilots or _BSP_STORE_TOP_PILOTS,
            def_tier=def_tier, lite=lite, rank_mode=rank_mode,
            active_filter=lambda cid: (
                _char_role(cid) == _SUPPORT_ROLE_ID
                and A.RARITY_MAP.get(str((A.char_info_map.get(cid) or {}).get('rarity', '1')), 'N') != 'UR'
            ),
        )
        if support_no_ur_built:
            out['rankings_no_active_skills_support_role_no_ur'] = support_no_ur_built
    same_built = _rankings_no_active_skills_for_unit(
        uid, pilots, excl, lc, top_pilots or _BSP_STORE_TOP_PILOTS,
        def_tier=def_tier, lite=lite, rank_mode=rank_mode,
        active_filter=lambda cid: _pilot_role_matches_unit(uid, cid),
    )
    if same_built:
        out['rankings_no_active_skills_same_role'] = same_built
    out['skills_off_board_version'] = _SKILLS_OFF_BOARD_VERSION
    return out


def _defender_candidates_for_unit(uid, pilot_ids, exclude, lc):
    """Defense-role heavy pool + SD×2 + bundled pilot."""
    A = _app()
    uid = A.normalize_id(uid)
    info = A.unit_info_map.get(uid) or {}
    unit_wpn = _cached_best_ex_weapon(uid, None, lc)
    if not unit_wpn:
        return []
    active = _eligible_pilots_for_unit(uid, pilot_ids, exclude)
    if not active:
        return []
    stat_mode = unit_wpn.get('stat_mode') or _unit_stat_mode(str(info.get('rarity', '1')), info=info)
    # Start from BSP pool, then force-add Defense-role + SD×2
    base = _bsp_candidate_pilots_for_unit(uid, active, info, unit_wpn, stat_mode, lc, cap=_BSP_PILOT_CAP)
    seen = set(base)
    out = list(base)
    sd_x2 = getattr(A, 'SUPPORT_DEF_X2_CHARACTER_IDS', set()) or set()

    def _add(cid):
        cid = A.normalize_id(cid)
        if not cid or cid in seen or cid not in active:
            return
        seen.add(cid)
        out.append(cid)

    for cid in active:
        if _char_role(cid) == _DEFENSE_ROLE_ID:
            _add(cid)
        if cid in sd_x2:
            _add(cid)
    bp = _bundled_pilot_id(uid)
    if bp:
        _add(bp)
    # Prefer Setsuna when unit is 00 Raiser FBT
    if uid == A.normalize_id(_OO_RAISER_FBT_UNIT_ID):
        _add(_SETSUNA_DEF_CHAR_ID)
    return out[: max(_BSP_PILOT_CAP, 140)]


def compute_defender_scores_for_unit(uid, pilot_ids, exclude, lc='EN', *, top_n=10,
                                       active_skills=True):
    """HTK-based defender rankings for one Defense-role unit.

    When ``active_skills`` is True, max-LV survivability skills (e.g. Force Guard)
    reduce inbound damage and are listed on each pilot row.
    """
    A = _app()
    uid = A.normalize_id(uid)
    if not _unit_is_defense_role(uid):
        return None
    bully = _bully_attack_profile(lc)
    if not bully or not bully.get('weapons'):
        return None
    candidates = _defender_candidates_for_unit(uid, pilot_ids, exclude, lc)
    if not candidates:
        return None
    wpns = bully['weapons']
    rows = []
    ehtk_vals = []
    ehtk_soft_vals = []
    taken_vals = []
    out_dmgs = []
    # Survivability-first board: tankiness dominates; counter damage is a light tiebreaker.
    _SURV_WEIGHT = 0.72
    _COUNTER_WEIGHT = 0.05
    use_skills = bool(active_skills)
    for cid in candidates:
        st = _unit_final_stats(uid, cid, lc, cp_on=True, pep_on=True)
        hp = max(1, int(st['HP']))
        passive_taken = _pair_dmg_taken_down_pct(cid, uid, lc, cp_on=True)
        skill_surv = (
            _char_active_skill_survivability(cid, lc)
            if use_skills else {'taken_down_pct': 0, 'skills': ()}
        )
        skill_taken = int(skill_surv.get('taken_down_pct') or 0)
        survival_skills = list(skill_surv.get('skills') or [])
        taken = min(80, max(0, int(passive_taken) + skill_taken))
        htks = []
        htks_soft = []
        dmgs_in = []
        for w in wpns[:2]:
            dmg_in, _, _ = _inbound_normal_damage(
                bully, st['ATK'], st['DEF'], st['char_def'], w,
                taken_down_pct=taken, shield=True, vigor='super',
            )
            dmgs_in.append(dmg_in)
            htks.append(max(1, int(math.ceil(hp / max(dmg_in, 1)))))
            htks_soft.append(hp / max(float(dmg_in), 1.0))
        if len(htks) == 1:
            ehtk = float(htks[0])
            ehtk_soft = float(htks_soft[0])
        else:
            ehtk = 0.55 * htks[0] + 0.45 * htks[1]
            ehtk_soft = 0.55 * htks_soft[0] + 0.45 * htks_soft[1]
        out_dmg = compute_pair_damage(
            uid, cid, lc, vigor='super', def_tier=3, active_skills=use_skills,
        )
        peak = int((out_dmg or {}).get('peak_dmg') or 0)
        sd_parts = _support_def_score_parts(cid, uid, lc)
        sd_plus = int(sd_parts.get('count') or 0)
        series_sd = bool(sd_parts.get('series_sd_active'))
        sd = float(sd_parts.get('total') or 0)
        en = _pair_en_sustain_score(cid, uid, lc)
        revive = (
            uid == A.normalize_id(_OO_RAISER_FBT_UNIT_ID)
            and cid == A.normalize_id(_SETSUNA_DEF_CHAR_ID)
        )
        rows.append({
            'cid': cid,
            'ehtk': ehtk,
            'ehtk_soft': ehtk_soft,
            'htk_ex': htks[0],
            'htk_next': htks[1] if len(htks) > 1 else htks[0],
            'dmg_ex': dmgs_in[0],
            'dmg_next': dmgs_in[1] if len(dmgs_in) > 1 else dmgs_in[0],
            'taken_down': taken,
            'passive_taken_down': int(passive_taken),
            'skill_taken_down': skill_taken,
            'survival_skills': survival_skills,
            'hp': hp,
            'unit_def': st['DEF'],
            'char_def': st['char_def'],
            'sd_score': sd,
            'sd_plus_count': sd_plus,
            'series_sd': series_sd,
            'en_score': en,
            'out_peak': peak,
            'revive': revive,
            'pair_ok': st['pair_ok'],
            'active_skills_on': use_skills,
        })
        ehtk_vals.append(ehtk)
        ehtk_soft_vals.append(ehtk_soft)
        taken_vals.append(taken)
        out_dmgs.append(peak)

    def _pct_rank(val, population, *, higher_better=True):
        pop = [v for v in population if v is not None]
        if not pop:
            return 50.0
        if higher_better:
            better = sum(1 for v in pop if v < val)
        else:
            better = sum(1 for v in pop if v > val)
        return 100.0 * better / max(1, len(pop) - 1) if len(pop) > 1 else 100.0

    scored = []
    for row in rows:
        # When discrete HTK ties (common vs the bully), soft EHTK + DR still separate tanks.
        surv_pct = (
            0.50 * _pct_rank(row['ehtk'], ehtk_vals, higher_better=True)
            + 0.35 * _pct_rank(row['ehtk_soft'], ehtk_soft_vals, higher_better=True)
            + 0.15 * _pct_rank(row['taken_down'], taken_vals, higher_better=True)
        )
        surv = surv_pct * _SURV_WEIGHT
        punch = _pct_rank(row['out_peak'], out_dmgs, higher_better=True) * _COUNTER_WEIGHT
        sd = float(row['sd_score'] or 0)
        en = float(row['en_score'] or 0)
        revive_pts = 12.0 if row['revive'] else 0.0
        total = surv + sd + en + punch + revive_pts
        row['score'] = round(total, 2)
        series_bonus = _SERIES_SD_BONUS_PTS if row.get('series_sd') else 0.0
        row['score_parts'] = {
            'survival': round(surv, 2),
            'survival_weight': _SURV_WEIGHT,
            'survival_pct': round(surv_pct, 2),
            'ehtk_soft': round(float(row.get('ehtk_soft') or 0), 3),
            'sd': round(sd - series_bonus, 2),
            'series_sd_bonus': series_bonus,
            'en': en,
            'counter': round(punch, 2),
            'counter_weight': _COUNTER_WEIGHT,
            'revive': revive_pts,
            'sd_plus_count': int(row.get('sd_plus_count') or 0),
            'taken_down_pct': int(row.get('taken_down') or 0),
            'passive_taken_down_pct': int(row.get('passive_taken_down') or 0),
            'skill_taken_down_pct': int(row.get('skill_taken_down') or 0),
        }
        scored.append(row)
    scored.sort(key=lambda r: (
        -r['score'], -r['ehtk'], -float(r.get('ehtk_soft') or 0),
        -int(r.get('taken_down') or 0), -r['out_peak'], r['cid'],
    ))

    # Setsuna revive floor on 00 Raiser FBT: keep near top unless catastrophic
    if A.normalize_id(uid) == A.normalize_id(_OO_RAISER_FBT_UNIT_ID):
        for i, row in enumerate(scored):
            if row['cid'] == A.normalize_id(_SETSUNA_DEF_CHAR_ID) and i > 1:
                scored.insert(1, scored.pop(i))
                break

    top = scored[: max(1, int(top_n or _BSP_STORE_DEFENDER_TOP))]
    wpn_meta = []
    for wi, w in enumerate(wpns[:2]):
        wid = w.get('wid')
        wname = ''
        try:
            wm = w.get('wm') or {}
            ldc = _ldc(lc)
            nm_map = ldc.get('weapon_name_map') or {}
            wname = str(nm_map.get(wid) or nm_map.get(str(wid)) or wm.get('name') or '')
        except Exception:
            wname = ''
        slot = 'A' if wi == 0 else 'B'
        label = wname or f'Weapon {slot}'
        if wi == 0 and w.get('is_ex') and 'EX' not in label.upper():
            label = f'{label} (EX)'
        wpn_meta.append({
            'wid': wid,
            'name': label,
            'power': int(w.get('power') or 0),
            'is_ex': bool(w.get('is_ex')),
            'slot': 'ex' if wi == 0 else 'next',
        })
    pilots = []
    for i, row in enumerate(top):
        survival_skills = list(row.get('survival_skills') or [])
        # Reuse active_skills for UI icons; DEF board only lists survivability skills.
        active_skills = survival_skills if use_skills else []
        pilots.append({
            'rank': i + 1,
            'char': _entity_brief_char(row['cid'], lc),
            'score': row['score'],
            'score_parts': row.get('score_parts') or {},
            'ehtk': round(row['ehtk'], 2),
            'htk_ex': row['htk_ex'],
            'htk_next': row['htk_next'],
            'dmg_taken_ex': row['dmg_ex'],
            'dmg_taken_next': row['dmg_next'],
            'taken_down_pct': row['taken_down'],
            'passive_taken_down_pct': int(row.get('passive_taken_down') or 0),
            'skill_taken_down_pct': int(row.get('skill_taken_down') or 0),
            'survival_skills': survival_skills,
            'active_skills': active_skills,
            'active_skills_on': use_skills,
            'hp': row['hp'],
            'support_def_score': row['sd_score'],
            'sd_plus_count': row.get('sd_plus_count', 0),
            'series_sd': bool(row.get('series_sd')),
            'en_score': row['en_score'],
            'out_peak_dmg': row['out_peak'],
            'revive_floor': row['revive'],
            'pair_ok': row['pair_ok'],
            'normal_dmg': row['out_peak'],
            'crit_dmg': row['out_peak'],
            'super_crit_dmg': row['out_peak'],
            'peak_dmg': row['out_peak'],
            'expected_dmg': row['out_peak'],
            'reasons': _defender_reason_chips(row),
        })
    board = {
        'max_score': pilots[0]['score'] if pilots else 0,
        'pilots': pilots,
        'bully_unit_id': bully['unit_id'],
        'bully_char_id': bully['char_id'],
        'weapons': wpn_meta,
        'ehtk_weights': {'ex': 0.55, 'next': 0.45},
        'active_skills_on': use_skills,
    }
    return {
        'board_version': _DEFENDER_BOARD_VERSION,
        'defender': board,
    }


def _defender_skill_chip_label(sk):
    """Short skill name for DEF reason chips (e.g. Force Guard x15%)."""
    name = str((sk or {}).get('name') or '').strip()
    if not name:
        return ''
    base = _msy_skill_base_name(name) or name
    pct = int((sk or {}).get('taken_down_pct') or 0)
    if pct > 0:
        return f'{base} x{pct}%'
    return base


def _defender_reason_chips(row):
    chips = []
    chips.append(f"EHTK {row['ehtk']:.1f}")
    sd_n = int(row.get('sd_plus_count') or 0)
    # Base SD score includes optional series bonus — gate SDx2 on grant count only.
    # A single Defense-role "Support Defense +1" line is SD, not SDx2.
    if sd_n >= 2:
        chips.append('SDx2')
    elif sd_n >= 1:
        chips.append('SD')
    if row.get('series_sd'):
        chips.append('Series SD')
    taken = int(row.get('taken_down') or 0)
    if taken > 0:
        chips.append(f'DR {taken}%')
    for sk in (row.get('survival_skills') or []):
        label = _defender_skill_chip_label(sk)
        if label:
            chips.append(label)
    if row['en_score'] >= 4:
        chips.append('EN')
    if row['revive']:
        chips.append('Revive')
    if row['out_peak'] > 0:
        chips.append(f"Atk {row['out_peak']:,}")
    return chips


def _patch_defender_sd_chips(pilots, uid, lc='EN'):
    """Rewrite SD/SDx2 chips from live grant counts (published boards may be stale).

    Older defender boards baked ``support_def_score=18`` for almost every pilot and labeled
    SDx2 via ``sd_score >= 18``. True SDx2 requires applicable Support Defense +N >= 2.
    """
    if not pilots:
        return pilots
    A = _app()
    uid = A.normalize_id(uid) if uid else None
    for p in pilots:
        if not isinstance(p, dict):
            continue
        cid = A.normalize_id((p.get('char') or {}).get('id'))
        if not cid:
            continue
        parts = _support_def_score_parts(cid, uid, lc)
        n = int(parts.get('count') or 0)
        series_sd = bool(parts.get('series_sd_active'))
        p['sd_plus_count'] = n
        p['support_def_score'] = float(parts.get('total') or 0)
        p['series_sd'] = series_sd
        reasons = [
            r for r in (p.get('reasons') or [])
            if r not in ('SD', 'SDx2', 'Series SD')
        ]
        insert_at = 0
        for i, r in enumerate(reasons):
            if str(r).startswith('EHTK'):
                insert_at = i + 1
                break
        extras = []
        if n >= 2:
            extras.append('SDx2')
        elif n >= 1:
            extras.append('SD')
        if series_sd:
            extras.append('Series SD')
        for j, chip in enumerate(extras):
            reasons.insert(insert_at + j, chip)
        p['reasons'] = reasons
    return pilots


def enrich_group_defender_rankings(g, lc='EN', *, pilot_ids=None, exclude=None, top_n=None,
                                     force=False):
    if not g or g.get('pending'):
        return g
    existing = g.get('rankings_defender') or {}
    ver_ok = int(existing.get('board_version') or 0) >= int(_DEFENDER_BOARD_VERSION)
    has_on = bool((existing.get('defender') or {}).get('pilots'))
    has_off = bool((existing.get('defender_no_skills') or {}).get('pilots'))
    if not force and ver_ok and has_on and has_off:
        return g
    A = _app()
    uid = A.normalize_id((g.get('unit') or {}).get('id'))
    if not uid or not _unit_is_defense_role(uid):
        return g
    pool = pilot_ids or _pilot_pool_ids()
    excl = exclude if exclude is not None else set()
    n = top_n or _BSP_STORE_DEFENDER_TOP
    built_on = compute_defender_scores_for_unit(
        uid, pool, excl, lc, top_n=n, active_skills=True,
    )
    built_off = compute_defender_scores_for_unit(
        uid, pool, excl, lc, top_n=n, active_skills=False,
    )
    if not built_on and not built_off:
        return g
    out = dict(g)
    out['rankings_defender'] = {
        'board_version': _DEFENDER_BOARD_VERSION,
        'defender': (built_on or {}).get('defender') or {},
        'defender_no_skills': (built_off or {}).get('defender') or {},
    }
    return out


def enrich_group_skills_off_and_defender(g, lc='EN', *, lite=False, rank_mode='super_crit',
                                           def_tier=3, pilot_ids=None, exclude=None, force=False):
    """Attach skills-off + defender boards (used by API ensure + enrich script)."""
    g = enrich_group_no_active_skills(
        g, lc, def_tier=def_tier, lite=lite, rank_mode=rank_mode,
        pilot_ids=pilot_ids, exclude=exclude, force=force,
    )
    g = enrich_group_defender_rankings(
        g, lc, pilot_ids=pilot_ids, exclude=exclude, force=force,
    )
    return g


def _passive_cp_on_from_kwargs(kwargs):
    v = (kwargs or {}).get('cp_on')
    if v is None:
        return True
    return str(v) not in ('0', 'false', 'no', '')


def _passive_pep_on_from_kwargs(kwargs):
    v = (kwargs or {}).get('pep_on')
    if v is None:
        return True
    return str(v) not in ('0', 'false', 'no', '')


def _backfill_pilot_formula_stats(g, lc, rank_mode='super_crit', kwargs=None):
    """Fill char_atk / formula_stat on pilot rows (disk cache omits these)."""
    if not g:
        return g
    A = _app()
    uid = A.normalize_id((g.get('unit') or {}).get('id'))
    if not uid:
        return g
    info = A.unit_info_map.get(uid) or {}
    stat_mode = _unit_stat_mode(str(info.get('rarity', '1')), info=info)
    unit_wpn = _cached_best_ex_weapon(uid, stat_mode, lc)
    if not unit_wpn:
        return g
    attr = str(unit_wpn.get('attr', '1'))

    def _patch_pilot(pilot, *, active_skills=True):
        if not pilot:
            return
        cid = A.normalize_id((pilot.get('char') or {}).get('id'))
        if not cid:
            return
        cp_on = _passive_cp_on_from_kwargs(kwargs or {})
        char_atk, formula_stat = _formula_char_atk_for_pair(
            cid, uid, lc, attr, cp_on=cp_on, active_skills=active_skills,
        )
        pilot['char_atk'] = char_atk
        pilot['formula_stat'] = formula_stat

    def _patch_block(block, *, active_skills=True):
        if not block:
            return
        for pilot in block.get('pilots') or []:
            _patch_pilot(pilot, active_skills=active_skills)

    rank_mode = rank_mode or 'super_crit'
    for key in (
        'rankings', 'rankings_no_cp', 'rankings_no_pep', 'rankings_no_cp_pep',
        'rankings_no_ur', 'rankings_no_shinn',
        'rankings_same_role', 'rankings_support_role', 'rankings_support_role_ur_only',
        'rankings_support_role_no_ur', 'rankings_no_gc',
    ):
        rk = g.get(key)
        if isinstance(rk, dict):
            _patch_block(rk.get(rank_mode))
    skills_off = g.get('rankings_no_active_skills')
    if isinstance(skills_off, dict):
        _patch_block(skills_off.get(rank_mode), active_skills=False)
    for tier_rk in (g.get('rankings_by_tier') or {}).values():
        if isinstance(tier_rk, dict):
            _patch_block(tier_rk.get(rank_mode))
    for tier_map in (
        g.get('rankings_no_cp_by_tier'), g.get('rankings_no_pep_by_tier'),
        g.get('rankings_no_cp_pep_by_tier'),
        g.get('rankings_same_role_by_tier'), g.get('rankings_support_role_by_tier'),
        g.get('rankings_support_role_ur_only_by_tier'),
    ):
        if isinstance(tier_map, dict):
            for tier_rk in tier_map.values():
                if isinstance(tier_rk, dict):
                    _patch_block(tier_rk.get(rank_mode))
    _patch_block({'pilots': g.get('pilots') or []})
    return g


def _ensure_passive_variant_for_request(g, lc, rank_mode, def_tier, kwargs):
    """Backfill CP/PEP-off rankings only when the client requests that toggle state."""
    if not g or g.get('pending'):
        return g
    cp_on = _passive_cp_on_from_kwargs(kwargs)
    pep_on = _passive_pep_on_from_kwargs(kwargs)
    if cp_on and pep_on:
        return g
    if not cp_on and not pep_on:
        return _ensure_rankings_no_cp_pep(g, lc, rank_mode, def_tier, kwargs)
    if not cp_on:
        return _ensure_rankings_no_cp(g, lc, rank_mode, def_tier, kwargs)
    return _ensure_rankings_no_pep(g, lc, rank_mode, def_tier, kwargs)


def _ensure_rankings_no_cp(g, lc, rank_mode, def_tier, kwargs):
    """Backfill CP-off rankings when missing (legacy cache / fast browse builds)."""
    if not g or g.get('pending') or g.get('pilot_preview'):
        return g
    A = _app()
    rank_mode = rank_mode or 'super_crit'
    rncp = g.get('rankings_no_cp') or {}
    cp_block = (rncp.get(rank_mode) if isinstance(rncp, dict) else None) or {}
    if cp_block.get('pilots'):
        return g
    block = (g.get('rankings') or {}).get(rank_mode)
    if not block or not block.get('pilots'):
        return g
    uid = A.normalize_id((g.get('unit') or {}).get('id'))
    if not uid:
        return g
    info = A.unit_info_map.get(uid) or {}
    stat_mode = _unit_stat_mode(str(info.get('rarity', '1')), info=info)
    unit_wpn = _cached_best_ex_weapon(uid, stat_mode, lc)
    if not unit_wpn:
        return g
    top_p = int((kwargs or {}).get('top_pilots', 10) or 10)
    lb = int((kwargs or {}).get('lb_tier', 3) or 3)
    dt = max(1, min(4, int(def_tier or 3)))
    top_cids = []
    for pilot in block.get('pilots') or []:
        cid = A.normalize_id((pilot.get('char') or {}).get('id'))
        if cid and cid not in top_cids:
            top_cids.append(cid)
    if not top_cids:
        return g
    pairs_on = _multi_vigor_pairs_for_candidates(
        uid, top_cids, lc, lb, dt, unit_wpn,
        cp_on=True, lite=True, rank_mode=rank_mode,
    )
    if not pairs_on:
        return g
    built = _rankings_no_cp_for_tier_lite(
        dt, pairs_on, top_p, uid, lc, lb, unit_wpn,
        rank_mode=rank_mode,
    )
    if not built:
        return g
    out = dict(g)
    out['rankings_no_cp'] = built
    return out


def _ensure_rankings_no_pep(g, lc, rank_mode, def_tier, kwargs):
    """Backfill PEP-off rankings when missing (legacy cache / fast browse builds)."""
    if not g or g.get('pending') or g.get('pilot_preview'):
        return g
    A = _app()
    rank_mode = rank_mode or 'super_crit'
    rnpep = g.get('rankings_no_pep') or {}
    pep_block = (rnpep.get(rank_mode) if isinstance(rnpep, dict) else None) or {}
    if pep_block.get('pilots'):
        return g
    block = (g.get('rankings') or {}).get(rank_mode)
    if not block or not block.get('pilots'):
        return g
    uid = A.normalize_id((g.get('unit') or {}).get('id'))
    if not uid:
        return g
    info = A.unit_info_map.get(uid) or {}
    stat_mode = _unit_stat_mode(str(info.get('rarity', '1')), info=info)
    unit_wpn = _cached_best_ex_weapon(uid, stat_mode, lc)
    if not unit_wpn:
        return g
    top_p = int((kwargs or {}).get('top_pilots', 10) or 10)
    lb = int((kwargs or {}).get('lb_tier', 3) or 3)
    dt = max(1, min(4, int(def_tier or 3)))
    top_cids = []
    for pilot in block.get('pilots') or []:
        cid = A.normalize_id((pilot.get('char') or {}).get('id'))
        if cid and cid not in top_cids:
            top_cids.append(cid)
    if not top_cids:
        return g
    pairs_on = _multi_vigor_pairs_for_candidates(
        uid, top_cids, lc, lb, dt, unit_wpn,
        cp_on=True, pep_on=True, lite=True, rank_mode=rank_mode,
    )
    if not pairs_on:
        return g
    built = _rankings_no_pep_for_tier_lite(
        dt, pairs_on, top_p, uid, lc, lb, unit_wpn,
        rank_mode=rank_mode,
    )
    if not built:
        return g
    out = dict(g)
    out['rankings_no_pep'] = built
    return out


def _ensure_rankings_no_cp_pep(g, lc, rank_mode, def_tier, kwargs):
    """Backfill CP+PEP-off rankings when missing."""
    if not g or g.get('pending') or g.get('pilot_preview'):
        return g
    A = _app()
    rank_mode = rank_mode or 'super_crit'
    rnb = g.get('rankings_no_cp_pep') or {}
    off_block = (rnb.get(rank_mode) if isinstance(rnb, dict) else None) or {}
    if off_block.get('pilots'):
        return g
    block = (g.get('rankings') or {}).get(rank_mode)
    if not block or not block.get('pilots'):
        return g
    uid = A.normalize_id((g.get('unit') or {}).get('id'))
    if not uid:
        return g
    info = A.unit_info_map.get(uid) or {}
    stat_mode = _unit_stat_mode(str(info.get('rarity', '1')), info=info)
    unit_wpn = _cached_best_ex_weapon(uid, stat_mode, lc)
    if not unit_wpn:
        return g
    top_p = int((kwargs or {}).get('top_pilots', 10) or 10)
    lb = int((kwargs or {}).get('lb_tier', 3) or 3)
    dt = max(1, min(4, int(def_tier or 3)))
    top_cids = []
    for pilot in block.get('pilots') or []:
        cid = A.normalize_id((pilot.get('char') or {}).get('id'))
        if cid and cid not in top_cids:
            top_cids.append(cid)
    if not top_cids:
        return g
    pairs_on = _multi_vigor_pairs_for_candidates(
        uid, top_cids, lc, lb, dt, unit_wpn,
        cp_on=True, pep_on=True, lite=True, rank_mode=rank_mode,
    )
    if not pairs_on:
        return g
    built = _rankings_no_cp_pep_for_tier_lite(
        dt, pairs_on, top_p, uid, lc, lb, unit_wpn,
        rank_mode=rank_mode,
    )
    if not built:
        return g
    out = dict(g)
    out['rankings_no_cp_pep'] = built
    return out


def _best_pilot_by_stat(uid, pilot_ids, wpn, lc, exclude, same_role_only=False):
    if not wpn:
        return None
    eligible = _eligible_pilots_for_unit(uid, pilot_ids, exclude, same_role_only=same_role_only)
    if not eligible:
        return None
    info = _app().unit_info_map.get(_app().normalize_id(uid)) or {}
    stat_mode = _unit_stat_mode(str(info.get('rarity', '1')), info=info)
    best_cid = None
    best_score = -1.0
    for cid in eligible:
        sc = _cheap_pilot_score(uid, cid, info, wpn, stat_mode, lc)
        if sc > best_score:
            best_score = sc
            best_cid = cid
    return best_cid


def _prefilter_unit_ids(unit_rows, pilot_ids, lc, lb_tier, vigor, def_tier, exclude, *,
                        def_unit_override=None, def_char_override=None):
    A = _app()
    scored = []
    for uid in unit_rows:
        info = A.unit_info_map.get(uid) or {}
        stat_mode = _unit_stat_mode(str(info.get('rarity', '1')), info=info)
        unit_wpn = _cached_best_ex_weapon(uid, stat_mode, lc)
        if not unit_wpn:
            continue
        if _is_sd_unit(uid, info):
            best_cid = _bundled_pilot_id(uid)
        else:
            best_cid = _best_pilot_by_stat(uid, pilot_ids, unit_wpn, lc, exclude)
        if not best_cid or (uid, best_cid) in exclude:
            continue
        dmg = compute_pair_damage(
            uid, best_cid, lc, lb_tier=lb_tier, vigor=vigor,
            def_tier=def_tier, def_unit_override=def_unit_override,
            def_char_override=def_char_override, wpn=unit_wpn,
        )
        if not dmg:
            continue
        sc = max(
            dmg.get('super_crit_dmg', 0) or 0,
            dmg.get('crit_dmg', 0) or 0,
            dmg.get('normal_dmg', 0) or 0,
        )
        scored.append((sc, uid))
    scored.sort(key=lambda x: (-x[0], x[1]))
    return [uid for _, uid in scored[:_MAX_UNITS_FULL_SIM]]


def _cheap_pilot_score(uid, cid, info, unit_wpn, stat_mode, lc, *, cp_on=True, pep_on=True):
    """Unit×pilot damage proxy for prefilter (skills, affinity, pair ATK)."""
    totals, pair_ok = _cached_char_pair_totals(cid, uid, lc, cp_on=cp_on)
    skill_dmg, _skill_atk_pct = _char_skill_bonuses(cid, lc)
    char_atk = float(_formula_char_atk_for_pair(cid, uid, lc, unit_wpn.get('attr'), cp_on=cp_on)[0])
    unit_atk = _unit_atk_max(uid, info, stat_mode, lc, cid, pair_ok, cp_on=cp_on)
    if pep_on:
        pep_atk_pct = _pilot_pep_unit_stat_bonus_pct(
            cid, uid, lc, cp_on=cp_on, pair_ok=pair_ok,
        )
        if pep_atk_pct:
            unit_atk = math.floor(unit_atk * (100 + pep_atk_pct) / 100)
    dmg_dealt, crit_up = _char_pilot_dmg_bonuses(cid, uid, lc, cp_on=cp_on)
    wp = float(unit_wpn.get('power') or 0)
    score = (unit_atk + 2.0 * char_atk) * wp
    if dmg_dealt or crit_up:
        score *= (1.0 + (dmg_dealt + crit_up) / 100.0)
    if pair_ok:
        score *= 1.12
    score += float(skill_dmg) * 500.0
    if cp_on and _char_guaranteed_crit(cid, lc, vigor='super', cp_on=True, uid=uid):
        score *= 2.25
    return score


def _msy_guaranteed_crit_priority_pilots(active_pilots, lc, *, cp_on=True):
    """Pilots that must stay in bounded sim pools (e.g. Shinn Supercharged EX 2 GC)."""
    if not cp_on:
        return []
    A = _app()
    out = []
    for i, cid in enumerate(active_pilots):
        if i and i % 16 == 0:
            time.sleep(0)
        cid_n = A.normalize_id(cid)
        if _char_guaranteed_crit(cid_n, lc, vigor='super', cp_on=cp_on):
            out.append(cid_n)
    return out


def _cap_pilot_candidates(scored_ids, active_pilots, lc, cap, *, cp_on=True):
    """Trim to cap while always retaining guaranteed-crit pilots."""
    priority = _msy_guaranteed_crit_priority_pilots(active_pilots, lc, cp_on=cp_on)
    out = []
    for cid in priority:
        if cid not in out:
            out.append(cid)
    for cid in scored_ids:
        if cid in out:
            continue
        out.append(cid)
        if len(out) >= cap:
            break
    return out[:cap]


def _lite_candidates_for_unit(uid, active_pilots, need, info, unit_wpn, stat_mode, lc):
    """Bounded pilot pool for page builds — always reserve slots for non-UR pilots."""
    pilot_cap = _MSY_LITE_PILOT_CAP
    if len(active_pilots) <= pilot_cap:
        return list(active_pilots)
    cheap_scored = [
        (_cheap_pilot_score(uid, cid, info, unit_wpn, stat_mode, lc), cid)
        for cid in active_pilots
    ]
    cheap_scored.sort(key=lambda x: (-x[0], x[1]))
    top = [cid for _, cid in cheap_scored[:need]]
    merged = []
    non_ur = _filter_non_ur(active_pilots)
    if non_ur:
        nu_scored = [
            (_cheap_pilot_score(uid, cid, info, unit_wpn, stat_mode, lc), cid)
            for cid in non_ur
        ]
        nu_scored.sort(key=lambda x: (-x[0], x[1]))
        reserve = min(_MSY_LITE_NON_UR_RESERVE, len(nu_scored))
        for _, cid in nu_scored[:reserve]:
            if cid not in merged:
                merged.append(cid)
    for cid in top:
        if cid not in merged:
            merged.append(cid)
        if len(merged) >= pilot_cap:
            break
    for cid in _msy_guaranteed_crit_priority_pilots(active_pilots, lc):
        if cid not in merged:
            merged.insert(0, cid)
    return merged[:pilot_cap]


def _rankings_filtered_pool_lite(uid, active_pilots, filter_fn, top_pilots, lc, lb_tier, def_tier, unit_wpn,
                                 need, info, stat_mode, *, def_unit_override=None, def_char_override=None,
                                 rank_mode='super_crit'):
    """Sim max-damage rankings from a filtered pilot pool (non-UR, non-Shinn, etc.)."""
    filtered = filter_fn(active_pilots)
    if not filtered:
        return {}
    scored = [
        (_cheap_pilot_score(uid, cid, info, unit_wpn, stat_mode, lc), cid)
        for cid in filtered
    ]
    scored.sort(key=lambda x: (-x[0], x[1]))
    cap = max(int(top_pilots or 10) + 2, min(need, _MSY_LITE_PILOT_CAP))
    candidates = [cid for _, cid in scored[:cap]]
    pairs = _multi_vigor_pairs_for_candidates(
        uid, candidates, lc, lb_tier, def_tier, unit_wpn,
        def_unit_override=def_unit_override, def_char_override=def_char_override,
        cp_on=True, lite=True, rank_mode=rank_mode,
    )
    return _rankings_from_multi_vigor_pairs(pairs, top_pilots, lc) if pairs else {}


def _rankings_no_ur_pool_lite(uid, active_pilots, top_pilots, lc, lb_tier, def_tier, unit_wpn,
                               need, info, stat_mode, *, def_unit_override=None, def_char_override=None,
                               rank_mode='super_crit'):
    """Sim max-damage rankings from the non-UR pilot pool only (lite / browse builds)."""
    return _rankings_filtered_pool_lite(
        uid, active_pilots, _filter_non_ur, top_pilots, lc, lb_tier, def_tier, unit_wpn,
        need, info, stat_mode, def_unit_override=def_unit_override,
        def_char_override=def_char_override, rank_mode=rank_mode,
    )


def _rankings_no_shinn_pool_lite(uid, active_pilots, top_pilots, lc, lb_tier, def_tier, unit_wpn,
                                  need, info, stat_mode, *, def_unit_override=None, def_char_override=None,
                                  rank_mode='super_crit'):
    return _rankings_filtered_pool_lite(
        uid, active_pilots, _filter_non_shinn, top_pilots, lc, lb_tier, def_tier, unit_wpn,
        need, info, stat_mode, def_unit_override=def_unit_override,
        def_char_override=def_char_override, rank_mode=rank_mode,
    )


def _rankings_variant_for_tier_lite(filter_fn, active_pilots, all_pairs, top_pilots, uid, lc, lb_tier,
                                    def_tier, unit_wpn, need, info, stat_mode, *, def_unit_override=None,
                                    def_char_override=None, rank_mode='super_crit', browse_fast=False):
    """Lite variant rankings (no-UR / no-Shinn) without a full pilot-pool rescan."""
    filtered = filter_fn(active_pilots)
    if not filtered:
        return {}
    if len(filtered) >= len(active_pilots):
        return _rankings_from_multi_vigor_pairs(all_pairs, top_pilots, lc)
    allowed = set(filtered)
    variant_pairs = [(cid, bv) for cid, bv in all_pairs if cid in allowed]
    simmed = {cid for cid, _ in variant_pairs}
    missing = [cid for cid in filtered if cid not in simmed]
    if missing and not browse_fast:
        scored = [
            (_cheap_pilot_score(uid, cid, info, unit_wpn, stat_mode, lc), cid)
            for cid in missing
        ]
        scored.sort(key=lambda x: (-x[0], x[1]))
        extra_cids = [cid for _, cid in scored[:need]]
        extra_pairs = _multi_vigor_pairs_for_candidates(
            uid, extra_cids, lc, lb_tier, def_tier, unit_wpn,
            def_unit_override=def_unit_override, def_char_override=def_char_override,
            cp_on=True, lite=True, rank_mode=rank_mode,
        )
        variant_pairs.extend(extra_pairs)
    return _rankings_from_multi_vigor_pairs(variant_pairs, top_pilots, lc) if variant_pairs else {}


def _build_single_unit_group(uid, pilot_ids, lc, lb_tier, vigor, def_tier, exclude, top_pilots, metric, *,
                             def_unit_override=None, def_char_override=None, def_tiers=None, lite=False,
                             rank_mode='super_crit', same_role_only=False, browse_fast=False,
                             publish_build=False):
    A = _app()
    info = A.unit_info_map.get(uid) or {}
    unit_wpn = _cached_best_ex_weapon(uid, None, lc)
    if not unit_wpn:
        return None
    stat_mode = unit_wpn.get('stat_mode') or _unit_stat_mode(str(info.get('rarity', '1')), info=info)

    active_pilots = _eligible_pilots_for_unit(uid, pilot_ids, exclude, same_role_only=same_role_only)
    if not active_pilots:
        return None

    need = max(_TOP_PILOTS_PREFILTER, int(top_pilots or 10) + 8)
    if lite:
        need = max(int(top_pilots or 10) + 4, _MSY_LITE_PILOT_NEED)
    if publish_build:
        pilot_cap = _MSY_PUBLISH_PILOT_CAP
    elif lite:
        pilot_cap = _MSY_LITE_PILOT_CAP
    else:
        pilot_cap = _FULL_SIM_PILOT_CAP
    if lite:
        candidates = _lite_candidates_for_unit(
            uid, active_pilots, need, info, unit_wpn, stat_mode, lc,
        )
    elif len(active_pilots) <= pilot_cap:
        candidates = list(active_pilots)
    else:
        cheap_scored = []
        for cid in active_pilots:
            cheap_scored.append((
                _cheap_pilot_score(uid, cid, info, unit_wpn, stat_mode, lc),
                cid,
            ))
        cheap_scored.sort(key=lambda x: (-x[0], x[1]))
        candidates = _cap_pilot_candidates(
            [cid for _, cid in cheap_scored], active_pilots, lc, need,
        )

    tiers = tuple(def_tiers) if def_tiers else (def_tier,)
    use_multi_tier = (
        len(tiers) > 1
        and not def_unit_override
        and not def_char_override
    )

    def _pairs_for_tier(dt, *, cp_on=True, pep_on=True):
        return _multi_vigor_pairs_for_candidates(
            uid, candidates, lc, lb_tier, dt, unit_wpn,
            def_unit_override=def_unit_override, def_char_override=def_char_override,
            cp_on=cp_on, pep_on=pep_on, lite=lite, rank_mode=rank_mode,
        )

    def _rankings_no_cp_for_tier(dt, _all_pairs):
        pairs_ncp = _pairs_for_tier(dt, cp_on=False)
        return _rankings_from_multi_vigor_pairs(pairs_ncp, top_pilots, lc) if pairs_ncp else {}

    def _rankings_no_pep_for_tier(dt, _all_pairs):
        pairs_npep = _pairs_for_tier(dt, pep_on=False)
        return _rankings_from_multi_vigor_pairs(pairs_npep, top_pilots, lc) if pairs_npep else {}

    def _rankings_no_cp_pep_for_tier(dt, _all_pairs):
        pairs_off = _pairs_for_tier(dt, cp_on=False, pep_on=False)
        return _rankings_from_multi_vigor_pairs(pairs_off, top_pilots, lc) if pairs_off else {}

    def _rankings_no_ur_for_tier(dt, all_pairs):
        non_ur = _filter_non_ur(active_pilots)
        if not non_ur:
            return {}
        if len(non_ur) >= len(active_pilots):
            return _rankings_from_multi_vigor_pairs(all_pairs, top_pilots, lc)
        return _rankings_no_ur_pool_lite(
            uid, active_pilots, top_pilots, lc, lb_tier, dt, unit_wpn,
            need, info, stat_mode, def_unit_override=def_unit_override,
            def_char_override=def_char_override, rank_mode=rank_mode,
        )

    def _rankings_no_shinn_for_tier(dt, all_pairs):
        non_shinn = _filter_non_shinn(active_pilots)
        if not non_shinn:
            return {}
        if len(non_shinn) >= len(active_pilots):
            return _rankings_from_multi_vigor_pairs(all_pairs, top_pilots, lc)
        return _rankings_no_shinn_pool_lite(
            uid, active_pilots, top_pilots, lc, lb_tier, dt, unit_wpn,
            need, info, stat_mode, def_unit_override=def_unit_override,
            def_char_override=def_char_override, rank_mode=rank_mode,
        )

    def _rankings_no_gc_for_tier(dt, all_pairs):
        non_gc = _filter_non_guaranteed_crit(uid, active_pilots, unit_wpn, lc, exclude)
        if len(non_gc) >= len(active_pilots):
            return _rankings_from_multi_vigor_pairs(all_pairs, top_pilots, lc)
        ng_cids = set(non_gc)
        all_pairs_ng = [(cid, bv) for cid, bv in all_pairs if cid in ng_cids]
        if not all_pairs_ng and non_gc:
            ng_scored = []
            for cid in non_gc:
                ng_scored.append((
                    _cheap_pilot_score(uid, cid, info, unit_wpn, stat_mode, lc),
                    cid,
                ))
            ng_scored.sort(key=lambda x: (-x[0], x[1]))
            ng_candidates = [cid for _, cid in ng_scored[:need]]
            all_pairs_ng = _multi_vigor_pairs_for_candidates(
                uid, ng_candidates, lc, lb_tier, dt, unit_wpn,
                def_unit_override=def_unit_override, def_char_override=def_char_override,
            )
        return _rankings_from_multi_vigor_pairs(all_pairs_ng, top_pilots, lc)

    if use_multi_tier:
        rankings_by_tier = {}
        rankings_no_ur_by_tier = {}
        rankings_no_shinn_by_tier = {}
        rankings_no_gc_by_tier = {}
        rankings_no_cp_by_tier = {}
        rankings_no_pep_by_tier = {}
        for dt in tiers:
            pairs = _pairs_for_tier(dt, cp_on=True, pep_on=True)
            if not pairs:
                continue
            rk = _rankings_from_multi_vigor_pairs(pairs, top_pilots, lc)
            if rk:
                rankings_by_tier[int(dt)] = rk
                if publish_build:
                    rankings_no_ur_by_tier[int(dt)] = _rankings_no_ur_pool_lite(
                        uid, active_pilots, top_pilots, lc, lb_tier, dt, unit_wpn,
                        need, info, stat_mode, def_unit_override=def_unit_override,
                        def_char_override=def_char_override, rank_mode=rank_mode,
                    )
                    rankings_no_cp_by_tier[int(dt)] = _rankings_no_cp_for_tier_lite(
                        dt, pairs, top_pilots, uid, lc, lb_tier, unit_wpn,
                        def_unit_override=def_unit_override, def_char_override=def_char_override,
                        rank_mode=rank_mode,
                    )
                    rankings_no_pep_by_tier[int(dt)] = _rankings_no_pep_for_tier_lite(
                        dt, pairs, top_pilots, uid, lc, lb_tier, unit_wpn,
                        def_unit_override=def_unit_override, def_char_override=def_char_override,
                        rank_mode=rank_mode,
                    )
                else:
                    rankings_no_ur_by_tier[int(dt)] = _rankings_no_ur_for_tier(dt, pairs)
                    rankings_no_shinn_by_tier[int(dt)] = _rankings_no_shinn_for_tier(dt, pairs)
                    rankings_no_gc_by_tier[int(dt)] = _rankings_no_gc_for_tier(dt, pairs)
                    rankings_no_cp_by_tier[int(dt)] = _rankings_no_cp_for_tier(dt, pairs)
                    rankings_no_pep_by_tier[int(dt)] = _rankings_no_pep_for_tier(dt, pairs)
        if not rankings_by_tier:
            return None
        dt_primary = int(def_tier) if int(def_tier) in rankings_by_tier else next(iter(rankings_by_tier))
        rankings = rankings_by_tier[dt_primary]
        rankings_no_ur = rankings_no_ur_by_tier.get(dt_primary) or rankings
        rankings_no_shinn = rankings_no_shinn_by_tier.get(dt_primary) or rankings
        rankings_no_gc = rankings_no_gc_by_tier.get(dt_primary) or rankings
        rankings_no_cp = rankings_no_cp_by_tier.get(dt_primary) or rankings
        rankings_no_pep = rankings_no_pep_by_tier.get(dt_primary) or rankings
        rankings_no_cp_pep = None
    else:
        dt = int(tiers[0])
        all_pairs = _pairs_for_tier(dt, cp_on=True, pep_on=True)
        if not all_pairs:
            return None
        rankings = _rankings_from_multi_vigor_pairs(all_pairs, top_pilots, lc)
        if not rankings:
            return None
        if lite and browse_fast:
            rankings_no_gc = rankings
            rankings_no_cp = _rankings_no_cp_for_tier_lite(
                dt, all_pairs, top_pilots, uid, lc, lb_tier, unit_wpn,
                def_unit_override=def_unit_override, def_char_override=def_char_override,
                rank_mode=rank_mode,
            )
            rankings_no_pep = _rankings_no_pep_for_tier_lite(
                dt, all_pairs, top_pilots, uid, lc, lb_tier, unit_wpn,
                def_unit_override=def_unit_override, def_char_override=def_char_override,
                rank_mode=rank_mode,
            )
            rankings_no_cp_pep = _rankings_no_cp_pep_for_tier_lite(
                dt, all_pairs, top_pilots, uid, lc, lb_tier, unit_wpn,
                def_unit_override=def_unit_override, def_char_override=def_char_override,
                rank_mode=rank_mode,
            )
            rankings_no_ur = _rankings_no_ur_pool_lite(
                uid, active_pilots, top_pilots, lc, lb_tier, dt, unit_wpn,
                need, info, stat_mode, def_unit_override=def_unit_override,
                def_char_override=def_char_override, rank_mode=rank_mode,
            )
            rankings_no_shinn = None
        elif lite:
            rankings_no_gc = rankings
            rankings_no_cp = _rankings_no_cp_for_tier_lite(
                dt, all_pairs, top_pilots, uid, lc, lb_tier, unit_wpn,
                def_unit_override=def_unit_override, def_char_override=def_char_override,
                rank_mode=rank_mode,
            )
            rankings_no_pep = _rankings_no_pep_for_tier_lite(
                dt, all_pairs, top_pilots, uid, lc, lb_tier, unit_wpn,
                def_unit_override=def_unit_override, def_char_override=def_char_override,
                rank_mode=rank_mode,
            )
            rankings_no_cp_pep = _rankings_no_cp_pep_for_tier_lite(
                dt, all_pairs, top_pilots, uid, lc, lb_tier, unit_wpn,
                def_unit_override=def_unit_override, def_char_override=def_char_override,
                rank_mode=rank_mode,
            )
            rankings_no_ur = _rankings_no_ur_pool_lite(
                uid, active_pilots, top_pilots, lc, lb_tier, dt, unit_wpn,
                need, info, stat_mode, def_unit_override=def_unit_override,
                def_char_override=def_char_override, rank_mode=rank_mode,
            )
            rankings_no_shinn = None
        else:
            rankings_no_ur = _rankings_no_ur_for_tier(dt, all_pairs)
            rankings_no_shinn = _rankings_no_shinn_for_tier(dt, all_pairs)
            rankings_no_gc = _rankings_no_gc_for_tier(dt, all_pairs)
            rankings_no_cp = _rankings_no_cp_for_tier(dt, all_pairs)
            rankings_no_pep = _rankings_no_pep_for_tier(dt, all_pairs)
            rankings_no_cp_pep = _rankings_no_cp_pep_for_tier(dt, all_pairs)
        rankings_by_tier = None
        rankings_no_ur_by_tier = None
        rankings_no_shinn_by_tier = None
        rankings_no_gc_by_tier = None
        rankings_no_cp_by_tier = None
        rankings_no_pep_by_tier = None

    primary = rankings.get('super_crit') or rankings.get('crit') or rankings.get('normal')
    is_sd = _is_sd_unit(uid, info)
    out = {
        'unit': _entity_brief_unit(uid, lc),
        'weapon_elems': _weapon_elem_label(uid, lc),
        'weapon_info': _weapon_info_for_msy(uid, lc),
        'rankings': rankings,
        'max_damage': primary['max_damage'],
        'metric': metric,
        'pilots': primary['pilots'],
        'is_sd': is_sd,
        'bundled_pilot_id': _bundled_pilot_id(uid) if is_sd else None,
    }
    if rankings_no_ur is not None:
        out['rankings_no_ur'] = rankings_no_ur
    if rankings_no_shinn is not None:
        out['rankings_no_shinn'] = rankings_no_shinn
    if rankings_no_gc is not None:
        out['rankings_no_gc'] = rankings_no_gc
    if rankings_no_cp is not None:
        out['rankings_no_cp'] = rankings_no_cp
    if rankings_no_pep is not None:
        out['rankings_no_pep'] = rankings_no_pep
    if rankings_no_cp_pep is not None:
        out['rankings_no_cp_pep'] = rankings_no_cp_pep
    if rankings_by_tier:
        out['rankings_by_tier'] = rankings_by_tier
        out['rankings_no_ur_by_tier'] = rankings_no_ur_by_tier
        out['rankings_no_shinn_by_tier'] = rankings_no_shinn_by_tier
        out['rankings_no_gc_by_tier'] = rankings_no_gc_by_tier
        out['rankings_no_cp_by_tier'] = rankings_no_cp_by_tier
        out['rankings_no_pep_by_tier'] = rankings_no_pep_by_tier
    if not same_role_only:
        out['cross_role_built'] = True
    return out


def attach_dc_skills_off_rankings(g, pairs_by_tier, pilot_ids, exclude, lc, top_pilots):
    """Replace No Skills board with live /cal pairs (skillsOn=false)."""
    if not g or not pairs_by_tier:
        return g
    A = _app()
    uid = A.normalize_id((g.get('unit') or {}).get('id'))
    if not uid:
        return g
    active_pilots = _eligible_pilots_for_unit(uid, pilot_ids, exclude)
    active_set = set(active_pilots)
    store_top = max(int(top_pilots or 10), _BSP_STORE_TOP_PILOTS)
    dt = 3 if 3 in pairs_by_tier or '3' in pairs_by_tier else None
    if dt is None:
        dt = next(iter(pairs_by_tier))
    raw = pairs_by_tier.get(int(dt)) or pairs_by_tier.get(str(dt)) or []
    pairs = [
        (cid, bv) for cid, bv in raw
        if A.normalize_id(cid) in active_set and bv
    ]
    if not pairs:
        return g
    rk = _rankings_from_multi_vigor_pairs(pairs, store_top, lc)
    if not rk:
        return g
    for block in (rk or {}).values():
        for p in block.get('pilots') or []:
            p['active_skills'] = []
            p['active_skills_on'] = False
    out = dict(g)
    out['rankings_no_active_skills'] = rk
    out['skills_off_board_version'] = _SKILLS_OFF_BOARD_VERSION
    out['skills_off_build_engine'] = _BSP_DC_BUILD_ENGINE
    return out


_SAC_ATK_PCT_RE = re.compile(
    r'(?:increase|Increases)\s+(?:own\s+)?(?:MS\s+)?(?:ATK|Attack)\s+by\s+(\d+)\s*%|'
    r'攻撃力が(\d+)\s*[%％]上昇|'
    r'攻擊力提升(\d+)\s*[%％]|'
    r'攻擊力提昇(\d+)\s*[%％]',
    re.I,
)


def _pair_support_counter_atk_pct(uid, cid, lc):
    """Matching Support Attack/Counter MS ATK % for this unit×pilot (Support-type gates apply)."""
    A = _app()
    uid = A.normalize_id(uid)
    cid = A.normalize_id(cid)
    if not uid or not cid:
        return 0
    cache_key = (uid, cid, lc or 'EN')
    hit = _SAC_ATK_PCT_CACHE.get(cache_key)
    if hit is not None:
        return hit
    out = _pair_support_counter_atk_pct_uncached(uid, cid, lc)
    _SAC_ATK_PCT_CACHE[cache_key] = out
    return out


def _pair_support_counter_atk_pct_uncached(uid, cid, lc):
    """Matching Support Attack/Counter MS ATK % for this unit×pilot (Support-type gates apply)."""
    A = _app()
    uid = A.normalize_id(uid)
    cid = A.normalize_id(cid)
    if not uid or not cid:
        return 0
    total = 0
    for bab in _build_char_ac_calc(cid, lc):
        for src in _iter_char_ability_active(bab, cid):
            ab_max = 0
            for d2 in src.get('details') or []:
                if not isinstance(d2, dict):
                    continue
                txt = str(d2.get('text') or '')
                if not txt or not A._char_ability_blob_mentions_support_counter(txt):
                    continue
                groups = d2.get('condition_groups') or []
                bare = d2.get('conditions') or []
                if groups:
                    if not _msy_ability_cond_meets(uid, cid, lc, groups):
                        continue
                elif bare:
                    if not _msy_condition_group_matches(uid, cid, lc, {'conditions': bare}):
                        continue
                m = _SAC_ATK_PCT_RE.search(txt)
                if not m:
                    continue
                for g in m.groups():
                    if g:
                        ab_max = max(ab_max, int(g))
                        break
            if ab_max > 0:
                total += ab_max
    return int(total)


def _annotate_support_counter_atk_pct(pilots, uid, lc):
    """Stamp support_counter_atk + matching SAC ATK % on BSP pilot rows (serve or build)."""
    if not pilots:
        return pilots
    A = _app()
    uid = A.normalize_id(uid)
    for p in pilots:
        if not isinstance(p, dict):
            continue
        p['support_counter_atk'] = True
        p['active_skills_on'] = True
        ch = p.get('char') if isinstance(p.get('char'), dict) else {}
        cid = A.normalize_id(ch.get('id'))
        if not cid:
            p.pop('support_counter_atk_pct', None)
            continue
        pct = _pair_support_counter_atk_pct(uid, cid, lc)
        if pct > 0:
            p['support_counter_atk_pct'] = pct
        else:
            p.pop('support_counter_atk_pct', None)
    return pilots


def attach_dc_support_counter_rankings(g, pairs_by_tier, pilot_ids, exclude, lc, top_pilots):
    """Attach Support Attack/Counter MS ATK % board (skills on, supportCounterAtk=true).

    Meaningful for every unit role. Many SAC ATK% lines still require a Support-type MS
    via ability condition_groups; ungated EX lines (e.g. Argi Mirage +10% ATK) apply on
    Attack/Durability MS too. DC must not hard-zero SAC ATK% when role_id !== 3.

    Also stores dedicated no-UR / UR-only / same-role SAC boards from the same /cal
    pairs so 排除 UR and Matching Role show real Top 10s (SP stats), not leftovers
    from filtering a mixed store.
    """
    if not g or not pairs_by_tier:
        return g
    A = _app()
    uid = A.normalize_id((g.get('unit') or {}).get('id'))
    if not uid:
        return g
    active_pilots = _eligible_pilots_for_unit(uid, pilot_ids, exclude)
    active_set = set(active_pilots)
    store_top = max(int(top_pilots or 10), _BSP_STORE_TOP_PILOTS)
    dt = 3 if 3 in pairs_by_tier or '3' in pairs_by_tier else None
    if dt is None:
        dt = next(iter(pairs_by_tier))
    raw = pairs_by_tier.get(int(dt)) or pairs_by_tier.get(str(dt)) or []
    pairs = [
        (cid, bv) for cid, bv in raw
        if A.normalize_id(cid) in active_set and bv
    ]
    if not pairs:
        return g

    def _mark_sac(rk):
        for block in (rk or {}).values():
            _annotate_support_counter_atk_pct(block.get('pilots') or [], uid, lc)
        return rk

    def _rank_pairs(pair_rows):
        if not pair_rows:
            return {}
        return _mark_sac(_rankings_from_multi_vigor_pairs(pair_rows, store_top, lc))

    rk = _rank_pairs(pairs)
    if not rk:
        return g
    non_ur_ids = set(_filter_non_ur(active_pilots))
    ur_ids = set(_filter_ur_only(active_pilots))
    same_role_ids = {
        A.normalize_id(cid)
        for cid in active_pilots
        if _pilot_role_matches_unit(uid, A.normalize_id(cid))
    }
    pairs_no_ur = [(cid, bv) for cid, bv in pairs if A.normalize_id(cid) in non_ur_ids]
    pairs_ur = [(cid, bv) for cid, bv in pairs if A.normalize_id(cid) in ur_ids]
    pairs_same = [(cid, bv) for cid, bv in pairs if A.normalize_id(cid) in same_role_ids]
    pairs_no_ur_same = [
        (cid, bv) for cid, bv in pairs
        if A.normalize_id(cid) in non_ur_ids and A.normalize_id(cid) in same_role_ids
    ]
    pairs_ur_same = [
        (cid, bv) for cid, bv in pairs
        if A.normalize_id(cid) in ur_ids and A.normalize_id(cid) in same_role_ids
    ]
    # Support-role pilots under SAC — Attack MS "Supporters only" must rank Support Attack,
    # not main EX (Argi +10% SAC ATK on Barbatos EX vs Ribbons gated +15% needing Support MS).
    support_role_ids = {
        A.normalize_id(cid)
        for cid in active_pilots
        if _char_role(A.normalize_id(cid)) == _SUPPORT_ROLE_ID
    }
    pairs_support_role = [
        (cid, bv) for cid, bv in pairs if A.normalize_id(cid) in support_role_ids
    ]
    pairs_support_role_ur = [
        (cid, bv) for cid, bv in pairs_support_role if A.normalize_id(cid) in ur_ids
    ]
    pairs_support_role_no_ur = [
        (cid, bv) for cid, bv in pairs_support_role if A.normalize_id(cid) in non_ur_ids
    ]
    out = dict(g)
    out['rankings_support_counter'] = rk
    out['rankings_support_counter_no_ur'] = _rank_pairs(pairs_no_ur)
    out['rankings_support_counter_ur_only'] = _rank_pairs(pairs_ur)
    out['rankings_support_counter_same_role'] = _rank_pairs(pairs_same)
    out['rankings_support_counter_no_ur_same_role'] = _rank_pairs(pairs_no_ur_same)
    out['rankings_support_counter_ur_only_same_role'] = _rank_pairs(pairs_ur_same)
    out['rankings_support_counter_support_role'] = _rank_pairs(pairs_support_role)
    out['rankings_support_counter_support_role_ur_only'] = _rank_pairs(pairs_support_role_ur)
    out['rankings_support_counter_support_role_no_ur'] = _rank_pairs(pairs_support_role_no_ur)
    out['support_counter_board_version'] = _SUPPORT_COUNTER_BOARD_VERSION
    out['support_counter_build_engine'] = _BSP_DC_BUILD_ENGINE
    return out


def assemble_unit_group_from_dc(uid, pairs_by_tier, pilot_ids, lc, top_pilots, exclude, metric='super_crit',
                                pairs_by_tier_no_cp=None, same_role_only=False, pairs_by_tier_no_skills=None,
                                attach_skills=True):
    """Build one MSY unit group from Damage Simulator pair results."""
    A = _app()
    uid = A.normalize_id(uid)
    info = A.unit_info_map.get(uid) or {}
    stat_mode = _unit_stat_mode(str(info.get('rarity', '1')), info=info)
    unit_wpn = _cached_best_ex_weapon(uid, stat_mode, lc)
    if not unit_wpn or not pairs_by_tier:
        return None

    active_pilots = _eligible_pilots_for_unit(uid, pilot_ids, exclude, same_role_only=same_role_only)
    if not active_pilots:
        return None
    active_set = set(active_pilots)
    # Store deeper than UI top-10 so No Shinn can promote #11+ from real /cal rows.
    store_top = max(int(top_pilots or 10), _BSP_STORE_TOP_PILOTS)

    def _filter_pairs(all_pairs):
        return [(cid, bv) for cid, bv in all_pairs if cid in active_set and bv]

    def _rankings_filtered_from_dc_pairs(all_pairs, keep_cids):
        """Rank only from live /cal pairs — never fall back to python-lite."""
        allowed = {A.normalize_id(c) for c in (keep_cids or [])}
        if not allowed:
            return {}
        filtered = [(cid, bv) for cid, bv in all_pairs if A.normalize_id(cid) in allowed]
        return _rankings_from_multi_vigor_pairs(
            filtered, store_top, lc, attach_skills=attach_skills,
        ) if filtered else {}

    def _filter_same_role(pilot_ids_in):
        return [cid for cid in pilot_ids_in if _pilot_role_matches_unit(uid, cid)]

    def _filter_support_role_pilots(pilot_ids_in):
        # Supporters-only board is only stored for Attack units.
        if not _unit_is_attack_role(uid):
            return []
        return _filter_pilots_by_role(pilot_ids_in, _SUPPORT_ROLE_ID)

    def _rankings_no_ur_for_tier(_dt, all_pairs):
        return _rankings_filtered_from_dc_pairs(all_pairs, _filter_non_ur(active_pilots))

    def _rankings_ur_only_for_tier(_dt, all_pairs):
        return _rankings_filtered_from_dc_pairs(all_pairs, _filter_ur_only(active_pilots))

    def _rankings_no_shinn_for_tier(_dt, all_pairs):
        return _rankings_filtered_from_dc_pairs(all_pairs, _filter_non_shinn(active_pilots))

    def _rankings_same_role_for_tier(_dt, all_pairs):
        return _rankings_filtered_from_dc_pairs(all_pairs, _filter_same_role(active_pilots))

    def _rankings_support_role_for_tier(_dt, all_pairs):
        return _rankings_filtered_from_dc_pairs(all_pairs, _filter_support_role_pilots(active_pilots))

    def _rankings_support_role_ur_only_for_tier(_dt, all_pairs):
        # Dedicated Support×UR store — intersecting mixed top-20 boards underfills Top 10.
        keep = _filter_ur_only(_filter_support_role_pilots(active_pilots))
        return _rankings_filtered_from_dc_pairs(all_pairs, keep)

    def _rankings_support_role_no_ur_for_tier(_dt, all_pairs):
        # Dedicated Support×No-UR store — Support top-20 is UR-dominated (~6 SSR).
        keep = _filter_non_ur(_filter_support_role_pilots(active_pilots))
        return _rankings_filtered_from_dc_pairs(all_pairs, keep)

    def _rankings_no_gc_for_tier(_dt, all_pairs):
        return _rankings_filtered_from_dc_pairs(
            all_pairs,
            _filter_non_guaranteed_crit(uid, active_pilots, unit_wpn, lc, exclude),
        )

    def _rankings_no_cp_for_tier(dt, _all_pairs):
        if not pairs_by_tier_no_cp:
            return {}
        raw = pairs_by_tier_no_cp.get(dt) or pairs_by_tier_no_cp.get(str(dt)) or []
        filtered = _filter_pairs(raw)
        return _rankings_from_multi_vigor_pairs(
            filtered, store_top, lc, attach_skills=attach_skills,
        ) if filtered else {}

    use_multi_tier = len(pairs_by_tier) > 1
    if use_multi_tier:
        rankings_by_tier = {}
        rankings_no_ur_by_tier = {}
        rankings_ur_only_by_tier = {}
        rankings_no_shinn_by_tier = {}
        rankings_same_role_by_tier = {}
        rankings_support_role_by_tier = {}
        rankings_support_role_ur_only_by_tier = {}
        rankings_support_role_no_ur_by_tier = {}
        rankings_no_gc_by_tier = {}
        rankings_no_cp_by_tier = {}
        for dt, raw_pairs in pairs_by_tier.items():
            pairs = _filter_pairs(raw_pairs)
            if not pairs:
                continue
            rk = _rankings_from_multi_vigor_pairs(pairs, store_top, lc, attach_skills=attach_skills)
            if rk:
                rankings_by_tier[int(dt)] = rk
                rankings_no_ur_by_tier[int(dt)] = _rankings_no_ur_for_tier(dt, pairs)
                rankings_ur_only_by_tier[int(dt)] = _rankings_ur_only_for_tier(dt, pairs)
                rankings_no_shinn_by_tier[int(dt)] = _rankings_no_shinn_for_tier(dt, pairs)
                rankings_same_role_by_tier[int(dt)] = _rankings_same_role_for_tier(dt, pairs)
                rankings_support_role_by_tier[int(dt)] = _rankings_support_role_for_tier(dt, pairs)
                rankings_support_role_ur_only_by_tier[int(dt)] = _rankings_support_role_ur_only_for_tier(dt, pairs)
                rankings_support_role_no_ur_by_tier[int(dt)] = _rankings_support_role_no_ur_for_tier(dt, pairs)
                rankings_no_gc_by_tier[int(dt)] = _rankings_no_gc_for_tier(dt, pairs)
                rankings_no_cp_by_tier[int(dt)] = _rankings_no_cp_for_tier(dt, pairs)
        if not rankings_by_tier:
            return None
        dt_primary = next(iter(sorted(rankings_by_tier)))
        rankings = rankings_by_tier[dt_primary]
        rankings_no_ur = rankings_no_ur_by_tier.get(dt_primary) or {}
        rankings_ur_only = rankings_ur_only_by_tier.get(dt_primary) or {}
        rankings_no_shinn = rankings_no_shinn_by_tier.get(dt_primary) or {}
        rankings_same_role = rankings_same_role_by_tier.get(dt_primary) or {}
        rankings_support_role = rankings_support_role_by_tier.get(dt_primary) or {}
        rankings_support_role_ur_only = rankings_support_role_ur_only_by_tier.get(dt_primary) or {}
        rankings_support_role_no_ur = rankings_support_role_no_ur_by_tier.get(dt_primary) or {}
        rankings_no_gc = rankings_no_gc_by_tier.get(dt_primary) or {}
        rankings_no_cp = rankings_no_cp_by_tier.get(dt_primary) or {}
    else:
        dt = int(next(iter(pairs_by_tier)))
        pairs = _filter_pairs(pairs_by_tier[dt])
        if not pairs:
            return None
        rankings = _rankings_from_multi_vigor_pairs(pairs, store_top, lc, attach_skills=attach_skills)
        if not rankings:
            return None
        rankings_no_ur = _rankings_no_ur_for_tier(dt, pairs)
        rankings_ur_only = _rankings_ur_only_for_tier(dt, pairs)
        rankings_no_shinn = _rankings_no_shinn_for_tier(dt, pairs)
        rankings_same_role = _rankings_same_role_for_tier(dt, pairs)
        rankings_support_role = _rankings_support_role_for_tier(dt, pairs)
        rankings_support_role_ur_only = _rankings_support_role_ur_only_for_tier(dt, pairs)
        rankings_support_role_no_ur = _rankings_support_role_no_ur_for_tier(dt, pairs)
        rankings_no_gc = _rankings_no_gc_for_tier(dt, pairs)
        rankings_no_cp = _rankings_no_cp_for_tier(dt, pairs)
        rankings_by_tier = None
        rankings_no_ur_by_tier = None
        rankings_ur_only_by_tier = None
        rankings_no_shinn_by_tier = None
        rankings_same_role_by_tier = None
        rankings_support_role_by_tier = None
        rankings_support_role_ur_only_by_tier = None
        rankings_support_role_no_ur_by_tier = None
        rankings_no_gc_by_tier = None
        rankings_no_cp_by_tier = None

    primary = rankings.get('super_crit') or rankings.get('crit') or rankings.get('normal')
    if not primary:
        return None
    is_sd = _is_sd_unit(uid, info)
    out = {
        'unit': _entity_brief_unit(uid, lc),
        'weapon_elems': _weapon_elem_label(uid, lc),
        'weapon_info': _weapon_info_for_msy(uid, lc),
        'rankings': rankings,
        'rankings_no_ur': rankings_no_ur,
        'rankings_ur_only': rankings_ur_only,
        'rankings_no_shinn': rankings_no_shinn,
        'rankings_same_role': rankings_same_role,
        'rankings_support_role': rankings_support_role,
        'rankings_support_role_ur_only': rankings_support_role_ur_only,
        'rankings_support_role_no_ur': rankings_support_role_no_ur,
        'rankings_no_gc': rankings_no_gc,
        'rankings_no_cp': rankings_no_cp,
        'max_damage': primary['max_damage'],
        'metric': metric,
        'pilots': primary['pilots'],
        'is_sd': is_sd,
        'bundled_pilot_id': _bundled_pilot_id(uid) if is_sd else None,
    }
    if rankings_by_tier:
        out['rankings_by_tier'] = rankings_by_tier
        out['rankings_no_ur_by_tier'] = rankings_no_ur_by_tier
        out['rankings_ur_only_by_tier'] = rankings_ur_only_by_tier
        out['rankings_no_shinn_by_tier'] = rankings_no_shinn_by_tier
        out['rankings_same_role_by_tier'] = rankings_same_role_by_tier
        out['rankings_support_role_by_tier'] = rankings_support_role_by_tier
        out['rankings_support_role_ur_only_by_tier'] = rankings_support_role_ur_only_by_tier
        out['rankings_support_role_no_ur_by_tier'] = rankings_support_role_no_ur_by_tier
        out['rankings_no_gc_by_tier'] = rankings_no_gc_by_tier
        out['rankings_no_cp_by_tier'] = rankings_no_cp_by_tier
    # Skills-off: live /cal when provided; otherwise python fair-pool (not /cal).
    try:
        if pairs_by_tier_no_skills:
            out = attach_dc_skills_off_rankings(
                out, pairs_by_tier_no_skills, pilot_ids, exclude, lc, top_pilots,
            )
            out = enrich_group_defender_rankings(
                out, lc, pilot_ids=pilot_ids, exclude=exclude,
            )
        else:
            out = enrich_group_skills_off_and_defender(
                out, lc, lite=False, def_tier=3,
                pilot_ids=pilot_ids, exclude=exclude,
            )
    except Exception as e:
        print(f'BSP enrich skills-off/defender failed ({uid}): {e}')
    return out


def _atomic_replace_with_retry(tmp, path, *, attempts=8, delay_sec=0.35):
    """Windows-safe replace: antivirus / OneDrive / readers can briefly lock the target."""
    last = None
    for i in range(max(1, int(attempts))):
        try:
            os.replace(tmp, path)
            return
        except PermissionError as e:
            last = e
            time.sleep(delay_sec * (1.0 + 0.4 * i))
        except OSError as e:
            last = e
            # WinError 5 / sharing violation; errno 22 = Invalid argument (locked gzip race)
            winerr = getattr(e, 'winerror', None)
            if winerr not in (5, 32) and e.errno not in (13, 11, 22):
                raise
            time.sleep(delay_sec * (1.0 + 0.4 * i))
    if last:
        raise last


def save_published_master_cache(cache_key, result, *, build_engine=None, write_shards=True,
                                patch_groups=None):
    """Write MSY master cache to data/published/ (for Railway deploy).

    write_shards=False: monolith only (fast mid-build checkpoints).
    patch_groups: when write_shards is False, still atomically refresh these unit shards
    so local Flask can pick up SAC/skills-off boards without rewriting the full catalog.
    """
    path = _msy_published_path(cache_key)
    payload = {
        'version': _MSY_DISK_VERSION,
        'cache_key': list(cache_key),
        'groups': result.get('groups') or [],
        'total_pilot_candidates': result.get('total_pilot_candidates', 0),
    }
    if build_engine:
        payload['build_engine'] = build_engine
    if build_engine == _BSP_DC_BUILD_ENGINE:
        payload['bsp_rules_version'] = _BSP_DC_RULES_VERSION
    _msy_gzip_json_atomic_write(path, payload)
    print(f'MSY published cache saved: {len(payload["groups"])} units ({path})')
    if build_engine == _BSP_DC_BUILD_ENGINE and payload['groups']:
        pub_shards = _bsp_shard_dir_candidates(cache_key)[0]
        try:
            if write_shards:
                # Prefer published tree so deploys can ship shards next to the monolith.
                # candidates[0] = data/published/bsp_shards, [1] = persistent extract.
                _bsp_write_shards_from_groups(
                    cache_key, payload['groups'],
                    source_path=path,
                    total_pilot_candidates=payload['total_pilot_candidates'],
                    bsp_rules_version=payload.get('bsp_rules_version') or _BSP_DC_RULES_VERSION,
                    shard_dir=pub_shards,
                )
            elif patch_groups:
                n = 0
                for g in patch_groups:
                    uid = _app().normalize_id((g.get('unit') or {}).get('id'))
                    if not uid:
                        continue
                    _bsp_write_unit_shard(pub_shards, uid, g, atomic=True)
                    n += 1
                if n:
                    print(f'BSP shards patched: {n} units ({pub_shards})')
        except Exception as e:
            print(f'BSP shard write after publish failed: {e}')
    return path


def _bsp_candidate_pilots_for_unit(uid, active, info, unit_wpn, stat_mode, lc, *, cap=None):
    """Bounded BSP pool for live /cal ranking.

    Main board is all-role top damage. Candidates are selected by a cheap damage
    proxy (any role). Reserved seats keep No-UR / Matching Role / Supporters
    variant boards on real /cal results.

    Support-role seats are reserved for every unit role (not only Attack MS) so
    damage-capable Supports are not dropped before the Damage Calculator runs.
    Support×UR seats are reserved first so Support+UR Top 10 is not starved by SR Supports.
    """
    cap = cap or _BSP_PILOT_CAP
    if len(active) <= cap:
        return list(active)
    A = _app()
    out = []
    seen = set()
    cheap_cache = {}

    def _score(cid):
        cid = A.normalize_id(cid)
        if cid not in cheap_cache:
            cheap_cache[cid] = _cheap_pilot_score(uid, cid, info, unit_wpn, stat_mode, lc)
        return cheap_cache[cid]

    def _add(cid):
        cid = A.normalize_id(cid)
        if not cid or cid in seen:
            return False
        if len(out) >= cap:
            return False
        seen.add(cid)
        out.append(cid)
        return True

    def _add_scored(cids, limit):
        scored = []
        n_score = 0
        for cid in cids:
            cid_n = A.normalize_id(cid)
            if not cid_n or cid_n in seen:
                continue
            n_score += 1
            if n_score % 16 == 0:
                time.sleep(0)
            scored.append((_score(cid_n), cid_n))
        scored.sort(key=lambda x: (-x[0], x[1]))
        n = 0
        for _, cid in scored:
            if n >= limit:
                break
            if _add(cid):
                n += 1

    # 1) Guaranteed-crit priority (small set)
    for cid in _msy_guaranteed_crit_priority_pilots(active, lc):
        _add(cid)

    non_ur = []
    same_role = []
    support_role = []
    support_ur = []
    for i, cid in enumerate(active):
        if i and i % 16 == 0:
            time.sleep(0)
        cid_n = A.normalize_id(cid)
        ri = str((A.char_info_map.get(cid_n) or {}).get('rarity', '1'))
        rar = A.RARITY_MAP.get(ri, 'N')
        if rar != 'UR':
            non_ur.append(cid_n)
        if _pilot_role_matches_unit(uid, cid_n):
            same_role.append(cid_n)
        if _char_is_support_role(cid_n):
            support_role.append(cid_n)
            if rar == 'UR':
                support_ur.append(cid_n)
    non_ur_set = set(non_ur)
    same_role_non_ur = [cid for cid in same_role if cid in non_ur_set]

    # 2) Support seats early (before non-UR/same-role fill eats the cap):
    #    - all Support×UR (~31) so Support+UR Top 10 is real /cal
    #    - mixed Support reserve so SR Supports (e.g. Graham) stay on Supporters-only
    _add_scored(
        support_ur,
        min(len(support_ur), _BSP_SUPPORT_UR_RESERVE, max(0, cap - len(out))),
    )
    _add_scored(support_role, min(_BSP_SUPPORT_ROLE_RESERVE, max(0, cap - len(out))))

    # 3) Reserve non-UR seats so No-UR lists are real /cal rankings
    _add_scored(non_ur, min(_BSP_NON_UR_RESERVE, max(0, cap - len(out))))

    # 3b) Non-UR Matching Role seats — SAC/No-UR×same-role Top 10 must not starve
    # after UR-heavy same-role fill (Support MS + 排除 UR was stuck at 9).
    _add_scored(same_role_non_ur, min(32, max(0, cap - len(out))))

    # 4) Same-role seats for Matching Role top-10
    _add_scored(same_role, min(24, max(0, cap - len(out))))

    # 5) Fill remaining by cheap damage proxy across ALL roles (never by UR id order)
    _add_scored(active, max(0, cap - len(out)))
    return out[:cap]


def dc_candidate_pilots_for_unit(uid, pilot_ids, exclude, lc, *, bsp=False):
    """Pilot IDs to evaluate in the Damage Calculator."""
    uid = _app().normalize_id(uid)
    info = _app().unit_info_map.get(uid) or {}
    stat_mode = _unit_stat_mode(str(info.get('rarity', '1')), info=info)
    unit_wpn = _cached_best_ex_weapon(uid, stat_mode, lc)
    if not unit_wpn:
        return []
    active = _eligible_pilots_for_unit(uid, pilot_ids, exclude)
    if not active:
        return []
    if bsp:
        return _bsp_candidate_pilots_for_unit(uid, active, info, unit_wpn, stat_mode, lc)
    need = max(_TOP_PILOTS_PREFILTER, 128)
    if len(active) <= _FULL_SIM_PILOT_CAP:
        return list(active)
    cheap_scored = []
    for i, cid in enumerate(active):
        if i and i % 16 == 0:
            time.sleep(0)
        cheap_scored.append(
            (_cheap_pilot_score(uid, cid, info, unit_wpn, stat_mode, lc), cid)
        )
    cheap_scored.sort(key=lambda x: (-x[0], x[1]))
    return _cap_pilot_candidates(
        [cid for _, cid in cheap_scored], active, lc, need,
    )


def _msy_pilot_ids_from_kwargs(kwargs):
    """Pilot pool for MSY (same filters as build_meta_synergy_rankings)."""
    A = _app()
    pilot_rarity = kwargs.get('pilot_rarity', 'ALL')
    pilot_rarity_filter = (
        None if not pilot_rarity or str(pilot_rarity).upper() == 'ALL'
        else str(pilot_rarity).upper()
    )
    role_raw = kwargs.get('role') if kwargs.get('role') is not None else kwargs.get('unit_role')
    if role_raw is None or str(role_raw).upper() in ('ALL', ''):
        role_filter = None
    else:
        role_filter = A.parse_list_role_filter(str(role_raw))
    pilot_roles = kwargs.get('pilot_roles')
    if isinstance(pilot_roles, str):
        pilot_roles = tuple(x.strip() for x in pilot_roles.split(',') if x.strip()) or None
    pilot_role_set = _pilot_role_set_for_filters(role_filter, pilot_roles)
    pilot_ids = []
    for cid in _pilot_pool_ids():
        info = A.char_info_map.get(cid) or {}
        ri = str(info.get('rarity', '1'))
        role = str(info.get('role', '0'))
        if role not in pilot_role_set:
            continue
        if pilot_rarity_filter and A.RARITY_MAP.get(ri, 'N') != pilot_rarity_filter:
            continue
        pilot_ids.append(cid)
    return pilot_ids


def _msy_dc_kwargs_from_request(args):
    """Normalize Flask request.args (or similar) into MSY kwargs dict."""
    pilot_roles_raw = (args.get('pilot_roles') or '').strip()
    pilot_roles = (
        tuple(x.strip() for x in pilot_roles_raw.split(',') if x.strip())
        if pilot_roles_raw else None
    )
    exclude_pairs = []
    for part in (args.get('exclude') or '').split(';'):
        part = part.strip()
        if not part or ':' not in part:
            continue
        uid, cid = part.split(':', 1)
        if uid.strip() and cid.strip():
            exclude_pairs.append((uid.strip(), cid.strip()))
    return {
        'lc': args.get('lang', 'EN'),
        'unit_rarity': args.get('unit_rarity', 'ALL'),
        'unit_role': args.get('unit_role', 'ALL'),
        'rarity': (args.get('rarity') or '').strip() or None,
        'role': (args.get('role') or '').strip() or None,
        'series_id': (args.get('series_id') or '').strip() or None,
        'series_op': (args.get('series_op') or '').strip() or None,
        'source': (args.get('source') or '').strip() or None,
        'lineage_id': (args.get('lineage_id') or '').strip() or None,
        'lineage_op': (args.get('lineage_op') or '').strip() or None,
        'pilot_rarity': args.get('pilot_rarity', 'ALL'),
        'pilot_roles': pilot_roles,
        'metric': args.get('metric', 'super_crit'),
        'vigor': args.get('vigor', 'super'),
        'lb_tier': int(args.get('lb_tier', '3') or 3),
        'def_tier': int(args.get('def_tier', '3') or 3),
        'top_pilots': int(args.get('top_pilots', '10') or 10),
        'rank_mode': (args.get('rank_mode') or 'super_crit').strip() or 'super_crit',
        'unit_q': args.get('unit_q', '') or '',
        'exclude_pairs': exclude_pairs or None,
        'same_role_only': args.get('same_role_only', '0') in ('1', 'true', 'yes'),
        'cp_on': args.get('cp_on', '1') not in ('0', 'false', 'no', ''),
        'pep_on': args.get('pep_on', '1') not in ('0', 'false', 'no', ''),
        'bsp': args.get('bsp', '0') in ('1', 'true', 'yes'),
        'all_modes': args.get('all_modes', '1'),
    }


_DC_ASSEMBLE_MAX_PAIRS_PER_TIER = 160


def _dc_pair_rank_score(by_vigor):
    """Cheap sort key so a huge client dump cannot pin a worker."""
    if not isinstance(by_vigor, dict):
        return 0
    best = 0
    for row in by_vigor.values():
        if not isinstance(row, dict):
            continue
        for key in ('super_crit_dmg', 'crit_dmg', 'peak_dmg', 'expected_dmg', 'normal_dmg'):
            try:
                best = max(best, int(row.get(key) or 0))
            except (TypeError, ValueError):
                continue
    return best


def _dc_pairs_from_json(raw):
    """Convert client pairs_by_tier JSON to {int: [(cid, vigor_dict), ...]}.

    Keep only the strongest rows per defender tier. Live /cal fallbacks were
    posting the full candidate matrix; parsing and ranking that on the only
    gunicorn worker ran past the worker timeout and got the process SIGKILLed.
    """
    if not raw or not isinstance(raw, dict):
        return {}
    cap = _DC_ASSEMBLE_MAX_PAIRS_PER_TIER
    out = {}
    for dt, pairs in raw.items():
        py_pairs = []
        for item in pairs or []:
            if not isinstance(item, (list, tuple)) or len(item) < 2:
                continue
            cid, by_vigor = item[0], item[1]
            if by_vigor and isinstance(by_vigor, dict):
                py_pairs.append((str(cid), dict(by_vigor)))
        if len(py_pairs) > cap:
            py_pairs.sort(key=lambda row: (-_dc_pair_rank_score(row[1]), row[0]))
            py_pairs = py_pairs[:cap]
        if py_pairs:
            try:
                out[int(dt)] = py_pairs
            except (TypeError, ValueError):
                continue
    return out


def _msy_dc_cache_version(lc):
    """Version stamp for browser IndexedDB MSY cache invalidation."""
    A = _app()
    root = _msy_app_root()
    parts = [
        str(lc or 'EN'),
        str(len(getattr(A, 'char_info_map', {}) or {})),
        str(len(getattr(A, 'unit_info_map', {}) or {})),
    ]
    for rel in (
        'static/js/app.js',
        'static/js/msy_dc_engine.js',
        'static/js/msy_dc_worker.js',
        'static/js/msy_idb_cache.js',
    ):
        p = os.path.join(root, rel)
        try:
            st = os.stat(p)
            parts.append(f'{rel}:{st.st_mtime_ns}:{st.st_size}')
        except OSError:
            parts.append(f'{rel}:0')
    si = _msy_sort_index_path(lc)
    try:
        if os.path.isfile(si):
            parts.append(str(os.stat(si).st_mtime_ns))
    except OSError:
        pass
    return hashlib.sha256('|'.join(parts).encode('utf-8')).hexdigest()[:16]


def _dc_bootstrap_settings(kwargs, browse, dt, role_raw):
    return {
        'unit_rarity': kwargs.get('rarity') or kwargs.get('unit_rarity') or 'ALL',
        'unit_role': role_raw,
        'series_id': kwargs.get('series_id') or '',
        'source': kwargs.get('source') or '',
        'lineage_id': kwargs.get('lineage_id') or '',
        'lineage_op': kwargs.get('lineage_op') or '',
        'pilot_rarity': kwargs.get('pilot_rarity', 'ALL'),
        'pilot_roles': list(_pilot_role_set_for_filters(
            browse.get('role_filter'),
            kwargs.get('pilot_roles'),
        )),
        'same_role_only': bool(kwargs.get('same_role_only')),
        'lb_tier': int(kwargs.get('lb_tier', 3) or 3),
        'def_tier': dt,
        'defender_note': _settings_note(dt),
    }


def dc_bootstrap_payload(kwargs):
    """Bootstrap data for in-browser MSY DC rankings."""
    lc = kwargs.get('lc', 'EN')
    browse = _parse_browse_filters(kwargs, lc)
    dt = max(1, min(4, int(kwargs.get('def_tier') or 3)))
    role_raw = kwargs.get('role') if kwargs.get('role') is not None else kwargs.get('unit_role')
    # Unit-detail Best Pilots only reads defender_tiers + cache_version.
    # Skip the rankable-unit weapon scan that stalled /health for many seconds.
    if kwargs.get('bsp'):
        return {
            'engine': 'dc',
            'unit_ids': [],
            'total': 0,
            'pilot_ids': [],
            'total_pilot_candidates': 0,
            'cache_version': _msy_dc_cache_version(lc),
            'defender_tiers': defender_tiers_public(),
            'filtered_browse': False,
            'def_tier': dt,
            'metric': kwargs.get('metric', 'super_crit'),
            'settings': _dc_bootstrap_settings(kwargs, browse, dt, role_raw),
        }
    unit_q = kwargs.get('unit_q', '') or ''
    unit_ids = _filtered_rankable_unit_ids(lc, browse, unit_q)
    pilot_ids = _msy_pilot_ids_from_kwargs(kwargs)
    browse_active = _browse_filters_active(browse, unit_q)
    unit_ids.sort(
        key=lambda uid: (
            -_cheap_unit_peak_score(uid, lc, kwargs),
            _app().normalize_id(uid),
        ),
    )
    return {
        'engine': 'dc',
        'unit_ids': unit_ids,
        'total': len(unit_ids),
        'pilot_ids': [str(x) for x in pilot_ids],
        'total_pilot_candidates': len(pilot_ids),
        'cache_version': _msy_dc_cache_version(lc),
        'defender_tiers': defender_tiers_public(),
        'filtered_browse': browse_active,
        'def_tier': dt,
        'metric': kwargs.get('metric', 'super_crit'),
        'settings': _dc_bootstrap_settings(kwargs, browse, dt, role_raw),
    }


def unit_is_rankable(uid, lc='EN'):
    """Whether a single unit has a sim-eligible best weapon.

    SD units lock to a Linked Character and cannot switch pilots — no Top 10
    damage/def pilot boards for them.
    """
    A = _app()
    lc = lc or A.DEFAULT_LANG
    uid = A.normalize_id(uid)
    if uid not in A.unit_list_playable_ids:
        return False
    info = A.unit_info_map.get(uid)
    if not info:
        return False
    if _is_sd_unit(uid, info):
        return False
    stat_mode = _unit_stat_mode(str(info.get('rarity', '1')), info=info)
    return bool(_cached_best_ex_weapon(uid, stat_mode, lc))


def unit_best_synergy_pilots_bootstrap_payload(unit_id, kwargs):
    """Lightweight eligibility probe (no pilot sim)."""
    lc = kwargs.get('lc', 'EN')
    uid = _app().normalize_id(unit_id)
    eligible = unit_is_rankable(uid, lc)
    return {'eligible': eligible, 'unit_id': uid}


_unit_best_pilot_api_cache = {}
_UNIT_BEST_PILOT_API_CACHE_MAX = 256
_bsp_board_refresh_inflight = set()
_bsp_board_refresh_lock = threading.Lock()


def _unit_best_pilot_api_cache_key(uid, lc, kwargs):
    return (
        uid,
        lc or 'EN',
        int(kwargs.get('lb_tier') or 3),
        max(1, min(4, int(kwargs.get('def_tier') or 3))),
        kwargs.get('rank_mode', 'super_crit') or 'super_crit',
        # Bump when published catalog preference / variant boards / locale patch change.
        'bsp_v18_support_no_ur',
    )


def _invalidate_unit_best_pilot_api_cache(uid):
    uid = _app().normalize_id(uid)
    if not uid:
        return
    with _bounded_cache_lock:
        dead = [k for k in _unit_best_pilot_api_cache if k and k[0] == uid]
        for k in dead:
            _unit_best_pilot_api_cache.pop(k, None)


def _schedule_bsp_board_refresh(g, uid, lc, *, rank_mode='super_crit', def_tier=3,
                                  refresh_off=False, refresh_def=False):
    """Refresh stale skills-off / defender boards in the background — never block Top 10 paint."""
    if not g or (not refresh_off and not refresh_def):
        return
    uid = _app().normalize_id(uid)
    key = (uid, bool(refresh_off), bool(refresh_def), str(rank_mode), int(def_tier or 3))
    with _bsp_board_refresh_lock:
        if key in _bsp_board_refresh_inflight:
            return
        _bsp_board_refresh_inflight.add(key)

    def _run():
        try:
            row = g
            if refresh_off:
                row = enrich_group_no_active_skills(
                    row, lc, lite=False, rank_mode=rank_mode, def_tier=def_tier, force=True,
                )
            if refresh_def:
                row = enrich_group_defender_rankings(row, lc, force=True)
            if isinstance(g, dict) and isinstance(row, dict):
                for k in (
                    'rankings_no_active_skills', 'rankings_defender',
                    'rankings_support_counter',
                    'rankings_support_counter_no_ur',
                    'rankings_support_counter_ur_only',
                    'rankings_support_counter_same_role',
                    'rankings_support_counter_no_ur_same_role',
                    'rankings_support_counter_ur_only_same_role',
                    'rankings_support_counter_support_role',
                    'rankings_support_counter_support_role_ur_only',
                    'rankings_support_counter_support_role_no_ur',
                    'skills_off_board_version', 'skills_off_build_engine',
                    'support_counter_board_version', 'support_counter_build_engine',
                ):
                    if k in row:
                        g[k] = row[k]
            _invalidate_unit_best_pilot_api_cache(uid)
            if refresh_def:
                _persist_bsp_published_group(uid, g)
        except Exception as e:
            print(f'BSP background board refresh failed ({uid}): {e}')
        finally:
            with _bsp_board_refresh_lock:
                _bsp_board_refresh_inflight.discard(key)

    threading.Thread(target=_run, daemon=True, name=f'bsp-board-{uid}').start()


_bsp_persist_group_lock = threading.Lock()
_bsp_persist_group_inflight = set()
_bsp_catalog_persist_locks = {}
_bsp_catalog_persist_guard = threading.Lock()


def _bsp_catalog_persist_lock(cache_key):
    key = tuple(cache_key) if isinstance(cache_key, (list, tuple)) else cache_key
    with _bsp_catalog_persist_guard:
        lock = _bsp_catalog_persist_locks.get(key)
        if lock is None:
            lock = threading.Lock()
            _bsp_catalog_persist_locks[key] = lock
        return lock


def _persist_bsp_published_group(uid, g):
    """Write one updated group into the unit shard (+ optional full catalog on non-Railway)."""
    uid = _app().normalize_id(uid)
    if not uid or not isinstance(g, dict):
        return False
    patched = False
    overlay_keys = (
        'rankings_defender', 'rankings_no_active_skills', 'rankings_support_counter',
        'rankings_support_counter_no_ur', 'rankings_support_counter_ur_only',
        'rankings_support_counter_same_role',
        'rankings_support_counter_no_ur_same_role',
        'rankings_support_counter_ur_only_same_role',
        'rankings_support_counter_support_role',
        'rankings_support_counter_support_role_ur_only',
        'rankings_support_counter_support_role_no_ur',
        'skills_off_board_version', 'skills_off_build_engine',
        'support_counter_board_version', 'support_counter_build_engine',
    )
    with _BSP_PUBLISHED_MEMORY_LOCK:
        cache_keys = list(_BSP_PUBLISHED_MEMORY.keys())
    for ck_t in cache_keys:
        with _bsp_catalog_persist_lock(ck_t):
            with _BSP_PUBLISHED_MEMORY_LOCK:
                disk = _BSP_PUBLISHED_MEMORY.get(ck_t)
            if not isinstance(disk, dict):
                continue
            idx = _BSP_PUBLISHED_INDEX.get(ck_t) or {}
            if uid not in idx and not (disk.get('groups') or []):
                continue
            shard_dir = disk.get('shard_dir') or ''
            existing = _bsp_lru_get(ck_t, uid)
            if existing is None and shard_dir:
                existing = _bsp_read_unit_shard(shard_dir, uid)
            if existing is None:
                for row in disk.get('groups') or []:
                    rid = _app().normalize_id((row.get('unit') or {}).get('id'))
                    if rid == uid:
                        existing = row
                        break
            if not isinstance(existing, dict):
                continue
            merged = dict(existing)
            for k in overlay_keys:
                if k in g:
                    merged[k] = g[k]
            if shard_dir:
                try:
                    _bsp_write_unit_shard(shard_dir, uid, merged)
                except Exception as e:
                    print(f'BSP persist shard failed ({uid}): {e}')
            _bsp_lru_put(ck_t, uid, merged)
            # Full-catalog rewrite only when builders keep groups in memory (local).
            groups = list(disk.get('groups') or [])
            if groups:
                for i, row in enumerate(groups):
                    rid = _app().normalize_id((row.get('unit') or {}).get('id'))
                    if rid != uid:
                        continue
                    groups[i] = merged
                    disk = dict(disk)
                    disk['groups'] = groups
                    with _BSP_PUBLISHED_MEMORY_LOCK:
                        _BSP_PUBLISHED_MEMORY[ck_t] = disk
                    try:
                        _save_master_to_disk(ck_t, disk)
                    except Exception as e:
                        print(f'BSP persist disk failed ({uid}): {e}')
                    if _msy_runtime_published_writes_enabled():
                        try:
                            save_published_master_cache(
                                ck_t, disk,
                                build_engine=disk.get('build_engine') or _BSP_DC_BUILD_ENGINE,
                            )
                        except Exception as e:
                            print(f'BSP persist published failed ({uid}): {e}')
                    break
            patched = True
    return patched


def _schedule_persist_bsp_group(uid, g):
    """Persist a rebuilt group without blocking the API response."""
    uid = _app().normalize_id(uid)
    if not uid or not isinstance(g, dict):
        return
    with _bsp_persist_group_lock:
        if uid in _bsp_persist_group_inflight:
            return
        _bsp_persist_group_inflight.add(uid)

    def _run():
        try:
            _persist_bsp_published_group(uid, g)
        except Exception as e:
            print(f'BSP persist group failed ({uid}): {e}')
        finally:
            with _bsp_persist_group_lock:
                _bsp_persist_group_inflight.discard(uid)

    threading.Thread(target=_run, daemon=True, name=f'bsp-persist-{uid}').start()


def _bsp_published_cache_key(lc, kwargs):
    # Always key published BSP by store depth (top 20), not the UI top_pilots=10 query.
    return (
        _BSP_PUBLISHED_CACHE_TAG,
        lc or 'EN',
        int(kwargs.get('lb_tier', 3) or 3),
        int(_BSP_STORE_TOP_PILOTS),
        None,
        None,
    )


def _bsp_shard_dirname(cache_key):
    return _msy_cache_basename(cache_key).replace('.json.gz', '')


def _bsp_shard_dir_candidates(cache_key):
    """Published first (shipped with deploy), then persistent (runtime extract)."""
    name = _bsp_shard_dirname(cache_key)
    return (
        os.path.join(_msy_app_root(), 'data', 'published', 'bsp_shards', name),
        os.path.join(_msy_persistent_dir(), 'bsp_shards', name),
    )


def _bsp_runtime_shard_dir(cache_key):
    """Writable extract target (Railway volume or local persistent)."""
    return os.path.join(_msy_persistent_dir(), 'bsp_shards', _bsp_shard_dirname(cache_key))


def _bsp_unit_shard_path(shard_dir, uid):
    return os.path.join(shard_dir, f'{uid}.json.gz')


def _bsp_shard_manifest_path(shard_dir):
    return os.path.join(shard_dir, 'manifest.json')


def _bsp_shard_ensure_lock(cache_key):
    key = tuple(cache_key)
    with _BSP_SHARD_ENSURE_GUARD:
        lock = _BSP_SHARD_ENSURE_LOCKS.get(key)
        if lock is None:
            lock = threading.Lock()
            _BSP_SHARD_ENSURE_LOCKS[key] = lock
        return lock


def _bsp_index_unit_ids(cache_key, unit_ids):
    """Index unit presence only — do not retain full group blobs."""
    idx = {}
    for uid in unit_ids or []:
        uid = _app().normalize_id(uid)
        if uid:
            idx[uid] = True
    _BSP_PUBLISHED_INDEX[tuple(cache_key)] = idx
    return idx


def _bsp_index_groups(cache_key, groups):
    """Back-compat: index uids from group blobs without storing the blobs in the index."""
    uids = []
    for g in groups or []:
        uid = _app().normalize_id((g.get('unit') or {}).get('id'))
        if uid:
            uids.append(uid)
    return _bsp_index_unit_ids(cache_key, uids)


def _bsp_lru_get(cache_key, uid):
    key = (tuple(cache_key), str(uid))
    with _BSP_GROUP_LRU_LOCK:
        g = _BSP_GROUP_LRU.get(key)
        if g is not None:
            _BSP_GROUP_LRU.move_to_end(key)
        return g


def _bsp_lru_put(cache_key, uid, group):
    if not isinstance(group, dict):
        return
    key = (tuple(cache_key), str(uid))
    with _BSP_GROUP_LRU_LOCK:
        _BSP_GROUP_LRU[key] = group
        _BSP_GROUP_LRU.move_to_end(key)
        while len(_BSP_GROUP_LRU) > _BSP_GROUP_LRU_MAX:
            _BSP_GROUP_LRU.popitem(last=False)


def _bsp_read_unit_shard(shard_dir, uid):
    path = _bsp_unit_shard_path(shard_dir, uid)
    if not os.path.isfile(path):
        return None
    try:
        with gzip.open(path, 'rt', encoding='utf-8') as f:
            data = json.load(f)
        return data if isinstance(data, dict) else None
    except Exception as e:
        print(f'BSP unit shard read failed ({path}): {e}')
        return None


def _bsp_write_unit_shard(shard_dir, uid, group, *, atomic=True):
    os.makedirs(shard_dir, exist_ok=True)
    path = _bsp_unit_shard_path(shard_dir, uid)
    # compresslevel=1: bulk extract of ~1300 units must finish quickly.
    # Always atomic on Windows — non-atomic gzip.open(path,'wt') races Flask readers
    # (Errno 22 Invalid argument) when checkpoints rewrite shards mid-serve.
    if atomic or os.name == 'nt':
        _msy_gzip_json_atomic_write(path, group, compresslevel=1)
        return
    with gzip.open(path, 'wt', encoding='utf-8', compresslevel=1) as f:
        json.dump(group, f, ensure_ascii=False, separators=(',', ':'))


def _bsp_read_shard_manifest(shard_dir):
    path = _bsp_shard_manifest_path(shard_dir)
    if not os.path.isfile(path):
        return None
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return None


def _bsp_find_ready_shard_dir(cache_key, source_path, min_rules):
    for shard_dir in _bsp_shard_dir_candidates(cache_key):
        manifest = _bsp_read_shard_manifest(shard_dir)
        if not isinstance(manifest, dict):
            continue
        if tuple(manifest.get('cache_key') or ()) != tuple(cache_key):
            continue
        if manifest.get('build_engine') != _BSP_DC_BUILD_ENGINE:
            continue
        if int(manifest.get('bsp_rules_version') or 1) < int(min_rules):
            continue
        published = os.path.normcase(shard_dir) == os.path.normcase(
            os.path.join(_msy_app_root(), 'data', 'published', 'bsp_shards', _bsp_shard_dirname(cache_key))
        )
        # Published shards belong to the published monolith. A local persistent
        # catalog can be a different size; matching that file used to skip the
        # shipped shards and serve a stale extract instead.
        check_path = _msy_published_path(cache_key) if published else source_path
        try:
            st = os.stat(check_path)
        except OSError:
            # Published shards can still serve when the monolith is absent.
            if not published:
                continue
            st = None
        if st is not None:
            # Size is stable across deploy checkouts. mtime is not: Railway/git
            # rewrite timestamps, which used to reject shipped shards and reload
            # the ~50MB monolith into a multi-GB RSS spike.
            if int(manifest.get('source_size') or 0) != int(st.st_size):
                continue
            if not published and int(manifest.get('source_mtime_ns') or 0) != int(
                getattr(st, 'st_mtime_ns', int(st.st_mtime * 1e9))
            ):
                continue
        uids = manifest.get('unit_ids') or []
        if len(uids) < 100:
            continue
        ok = True
        for uid in uids[:5]:
            if not os.path.isfile(_bsp_unit_shard_path(shard_dir, uid)):
                ok = False
                break
        if ok:
            return shard_dir, manifest
    return None, None


def _bsp_write_shards_from_groups(cache_key, groups, *, source_path, total_pilot_candidates,
                                  bsp_rules_version, shard_dir=None):
    """Materialize per-unit gzip shards so runtime can drop the full catalog from RAM."""
    if shard_dir is None:
        shard_dir = _bsp_runtime_shard_dir(cache_key)
    os.makedirs(shard_dir, exist_ok=True)
    unit_ids = []
    A = _app()
    rows = []
    for g in groups or []:
        uid = A.normalize_id((g.get('unit') or {}).get('id'))
        if not uid:
            continue
        rows.append((uid, g))
        unit_ids.append(uid)

    def _write_one(item):
        uid, g = item
        _bsp_write_unit_shard(shard_dir, uid, g, atomic=False)
        return uid

    workers = max(2, min(8, (os.cpu_count() or 4)))
    if len(rows) <= 8:
        for item in rows:
            _write_one(item)
    else:
        with ThreadPoolExecutor(max_workers=workers) as ex:
            list(ex.map(_write_one, rows))
    try:
        st = os.stat(source_path)
        mtime_ns = int(getattr(st, 'st_mtime_ns', int(st.st_mtime * 1e9)))
        size = int(st.st_size)
    except OSError:
        mtime_ns, size = 0, 0
    manifest = {
        'cache_key': list(cache_key),
        'build_engine': _BSP_DC_BUILD_ENGINE,
        'bsp_rules_version': int(bsp_rules_version or _BSP_DC_RULES_VERSION),
        'total_pilot_candidates': int(total_pilot_candidates or 0),
        'unit_ids': unit_ids,
        'unit_count': len(unit_ids),
        'source_mtime_ns': mtime_ns,
        'source_size': size,
        'source_basename': os.path.basename(source_path),
    }
    man_path = _bsp_shard_manifest_path(shard_dir)
    tmp = man_path + f'.{os.getpid()}.tmp'
    try:
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(manifest, f, ensure_ascii=False, separators=(',', ':'))
        _atomic_replace_with_retry(tmp, man_path)
    finally:
        try:
            if os.path.isfile(tmp):
                os.remove(tmp)
        except OSError:
            pass
    print(f'BSP shards ready: {len(unit_ids)} units ({shard_dir})')
    return shard_dir, manifest


def _bsp_memory_stub_from_shards(cache_key, shard_dir, manifest):
    uids = list(manifest.get('unit_ids') or [])
    _bsp_index_unit_ids(cache_key, uids)
    return {
        'groups': [],  # intentionally empty — units served from shards + LRU
        'unit_ids': uids,
        'unit_count': int(manifest.get('unit_count') or len(uids)),
        'total_pilot_candidates': int(manifest.get('total_pilot_candidates') or 0),
        'bsp_rules_version': int(manifest.get('bsp_rules_version') or 1),
        'cache_key': tuple(manifest.get('cache_key') or cache_key),
        'shard_dir': shard_dir,
        'sharded': True,
        'build_engine': _BSP_DC_BUILD_ENGINE,
    }


def _bsp_published_unit_count(disk):
    if not disk:
        return 0
    n = int(disk.get('unit_count') or 0)
    if n:
        return n
    uids = disk.get('unit_ids') or []
    if uids:
        return len(uids)
    return len(disk.get('groups') or [])


def _bsp_load_group_from_shards(cache_key, uid, shard_dir):
    uid = _app().normalize_id(uid)
    hit = _bsp_lru_get(cache_key, uid)
    if hit is not None:
        return hit
    g = _bsp_read_unit_shard(shard_dir, uid)
    if g is not None:
        _bsp_lru_put(cache_key, uid, g)
    return g


_CORRUPT_BSP_CACHE_PATHS = set()
_CORRUPT_BSP_CACHE_LOCK = threading.Lock()


def _quarantine_corrupt_bsp_cache(path):
    """Rename a corrupt gzip catalog so we stop retrying it every Top 10 open."""
    with _CORRUPT_BSP_CACHE_LOCK:
        if path in _CORRUPT_BSP_CACHE_PATHS:
            return
        _CORRUPT_BSP_CACHE_PATHS.add(path)
    if not os.path.isfile(path):
        return
    bad = path + '.corrupt'
    try:
        if os.path.isfile(bad):
            os.remove(bad)
        os.replace(path, bad)
        print(f'BSP cache quarantined corrupt file: {path} -> {bad}')
    except OSError as e:
        print(f'BSP cache quarantine failed ({path}): {e}')


def _load_bsp_published_cache(cache_key, *, use_memory=True, min_rules=None, keep_groups=False):
    """Published BSP rankings built from live /cal (reject legacy python-lite caches).

    Default (keep_groups=False): ensure per-unit shards, keep only a metadata stub +
    small group LRU in RAM. Build scripts pass keep_groups=True for full catalog edits.
    """
    global _BSP_PUBLISHED_MEMORY
    if min_rules is None:
        # Serve any real /cal catalog (v15 rules=2+) while a newer rebuild is incomplete.
        # Never serve python-lite (those lack build_engine=calculateDamage).
        min_rules = 2
    ck_t = tuple(cache_key)
    if use_memory and not keep_groups:
        with _BSP_PUBLISHED_MEMORY_LOCK:
            hit = _BSP_PUBLISHED_MEMORY.get(ck_t)
            if hit is not None and hit.get('sharded'):
                return hit
            # Rare: a keep_groups load left a full catalog in memory — still serve it,
            # but prefer not to accumulate; callers should use shards.
            if hit is not None and hit.get('groups'):
                return hit
    for label, path in (
        ('persistent', _msy_disk_path(cache_key)),
        ('published', _msy_published_path(cache_key)),
    ):
        if not os.path.isfile(path):
            continue
        with _CORRUPT_BSP_CACHE_LOCK:
            if path in _CORRUPT_BSP_CACHE_PATHS:
                continue
        try:
            with _bsp_shard_ensure_lock(ck_t):
                if not keep_groups:
                    shard_dir, manifest = _bsp_find_ready_shard_dir(ck_t, path, min_rules)
                    if shard_dir and manifest:
                        out = _bsp_memory_stub_from_shards(ck_t, shard_dir, manifest)
                        if use_memory:
                            with _BSP_PUBLISHED_MEMORY_LOCK:
                                _BSP_PUBLISHED_MEMORY[ck_t] = out
                                if out['cache_key'] != ck_t:
                                    _BSP_PUBLISHED_MEMORY[out['cache_key']] = out
                        print(
                            f'BSP {label} sharded cache: {out["unit_count"]} units '
                            f'({shard_dir})'
                        )
                        return out

                with gzip.open(path, 'rt', encoding='utf-8') as f:
                    data = json.load(f)
                if data.get('build_engine') != _BSP_DC_BUILD_ENGINE:
                    continue
                if int(data.get('bsp_rules_version') or 1) < int(min_rules):
                    continue
                file_key = tuple(data.get('cache_key') or ())
                if file_key and file_key != tuple(cache_key):
                    continue
                groups = data.get('groups')
                if not groups:
                    continue
                print(f'BSP {label} DC cache hit: {len(groups)} units ({path})')
                rules_v = int(data.get('bsp_rules_version') or 1)
                total_pc = int(data.get('total_pilot_candidates') or 0)
                file_ck = file_key or tuple(cache_key)

                if keep_groups:
                    out = {
                        'groups': groups,
                        'total_pilot_candidates': total_pc,
                        'bsp_rules_version': rules_v,
                        'cache_key': file_ck,
                        'unit_count': len(groups),
                        'sharded': False,
                    }
                    _bsp_index_groups(out['cache_key'], groups)
                    if use_memory:
                        with _BSP_PUBLISHED_MEMORY_LOCK:
                            _BSP_PUBLISHED_MEMORY[ck_t] = out
                            if out['cache_key'] != ck_t:
                                _BSP_PUBLISHED_MEMORY[out['cache_key']] = out
                    return out

                shard_dir, manifest = _bsp_write_shards_from_groups(
                    file_ck, groups,
                    source_path=path,
                    total_pilot_candidates=total_pc,
                    bsp_rules_version=rules_v,
                )
                # Drop monolith from RAM before returning.
                del groups
                del data
                gc.collect()
                out = _bsp_memory_stub_from_shards(file_ck, shard_dir, manifest)
                if use_memory:
                    with _BSP_PUBLISHED_MEMORY_LOCK:
                        _BSP_PUBLISHED_MEMORY[ck_t] = out
                        if out['cache_key'] != ck_t:
                            _BSP_PUBLISHED_MEMORY[out['cache_key']] = out
                return out
        except Exception as e:
            print(f'BSP published cache load failed ({path}): {e}')
            err = str(e).lower()
            if 'decompress' in err or 'invalid block' in err or 'not a gzipped file' in err:
                _quarantine_corrupt_bsp_cache(path)
    return None


def _load_bsp_unit_warm_cache(uid, lc, kwargs):
    path = _bsp_unit_warm_cache_path(uid, lc, kwargs)
    if not os.path.isfile(path):
        return None
    try:
        with gzip.open(path, 'rt', encoding='utf-8') as f:
            data = json.load(f)
        if data.get('build_engine') != _BSP_DC_BUILD_ENGINE:
            return None
        # Warm caches are per-unit client /cal results — accept recent rules.
        if int(data.get('bsp_rules_version') or 1) < max(1, int(_BSP_DC_RULES_VERSION) - 2):
            return None
        pilots = data.get('pilots') or []
        return pilots if pilots else None
    except Exception as e:
        print(f'BSP unit warm cache load failed ({path}): {e}')
        return None


def _bsp_unit_warm_cache_path(uid, lc, kwargs):
    rm = kwargs.get('rank_mode', 'super_crit') or 'super_crit'
    dt = max(1, min(4, int(kwargs.get('def_tier') or 3)))
    lb = int(kwargs.get('lb_tier', 3) or 3)
    d = os.path.join(_msy_persistent_dir(), 'bsp_units')
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, f'{lc or "EN"}_{uid}_lb{lb}_dt{dt}_{rm}.json.gz')


def save_bsp_unit_warm_cache(uid, lc, kwargs, pilots):
    """Persist one unit's DC-ranked pilots (instant on next open)."""
    uid = _app().normalize_id(uid)
    pilots = list(pilots or [])
    if not pilots:
        return None
    path = _bsp_unit_warm_cache_path(uid, lc, kwargs)
    payload = {
        'version': _MSY_DISK_VERSION,
        'build_engine': _BSP_DC_BUILD_ENGINE,
        'bsp_rules_version': _BSP_DC_RULES_VERSION,
        'unit_id': uid,
        'pilots': pilots,
    }
    _msy_gzip_json_atomic_write(path, payload)
    return path


def _bsp_group_variant_quality(g):
    """Higher = better for No UR / No Shinn / Same Role UI (prefer v16-style catalogs)."""
    if not g:
        return -1
    score = 0
    main = _bsp_pilots_from_rankings_block(g.get('rankings'), 'super_crit')
    if not main and g.get('pilots'):
        main = list(g.get('pilots') or [])
    score += min(len(main), 40)
    no_ur = _bsp_pilots_from_rankings_block(g.get('rankings_no_ur'), 'super_crit')
    if no_ur and _bsp_pilots_look_like_dc(no_ur):
        score += 100 + min(len(no_ur), 20)
    no_shinn = _bsp_pilots_from_rankings_block(g.get('rankings_no_shinn'), 'super_crit')
    if no_shinn and _bsp_pilots_look_like_dc(no_shinn):
        score += 40 + min(len(no_shinn), 20)
    same_role = _bsp_pilots_from_rankings_block(g.get('rankings_same_role'), 'super_crit')
    if same_role and _bsp_pilots_look_like_dc(same_role):
        score += 100 + min(len(same_role), 20)
    support_role = _bsp_pilots_from_rankings_block(g.get('rankings_support_role'), 'super_crit')
    if support_role and _bsp_pilots_look_like_dc(support_role):
        score += 80 + min(len(support_role), 20)
    support_role_ur = _bsp_pilots_from_rankings_block(g.get('rankings_support_role_ur_only'), 'super_crit')
    if support_role_ur and _bsp_pilots_look_like_dc(support_role_ur):
        score += 60 + min(len(support_role_ur), 20)
    return score


def _lookup_bsp_published_group(uid, lc, kwargs):
    """O(1) unit lookup from the latest published BSP catalog only.

    Older tag fallbacks are intentionally not retained in RAM. Published files are
    EN-only; other langs use the EN catalog and re-localize names in
    `_bsp_pilots_response`.
    """
    uid = _app().normalize_id(uid)
    primary = _bsp_published_cache_key(lc, kwargs)
    keys = [primary]
    # EN published catalog is the shared damage board; names are relocalized per request.
    if (lc or 'EN').upper() != 'EN':
        en_kwargs = dict(kwargs or {})
        en_kwargs['lc'] = 'EN'
        keys.append(_bsp_published_cache_key('EN', en_kwargs))

    def _group_from(cache_key, *, retain=True):
        disk = _load_bsp_published_cache(
            cache_key, use_memory=retain, keep_groups=False,
        )
        if not disk:
            return None, None
        ck = tuple(disk.get('cache_key') or cache_key)
        idx = _BSP_PUBLISHED_INDEX.get(ck)
        if idx is None:
            idx = _bsp_index_unit_ids(ck, disk.get('unit_ids') or [])
            if not idx and disk.get('groups'):
                idx = _bsp_index_groups(ck, disk.get('groups') or [])
        if uid not in idx:
            return None, disk
        if disk.get('sharded') and disk.get('shard_dir'):
            return _bsp_load_group_from_shards(ck, uid, disk['shard_dir']), disk
        for g in disk.get('groups') or []:
            if _app().normalize_id((g.get('unit') or {}).get('id')) == uid:
                return g, disk
        return None, disk

    # Fast path: current published tag already has the unit — never scan legacy catalogs.
    for cache_key in keys:
        g, disk = _group_from(cache_key, retain=True)
        if g:
            return g

    # Fallback: older tags (v19…) only when the unit is missing from the current catalog.
    # Do not retain legacy catalogs in _BSP_PUBLISHED_MEMORY (memory spike).
    best = None
    best_score = -1
    for tag in _BSP_LEGACY_PUBLISHED_TAGS:
        if tag == _BSP_PUBLISHED_CACHE_TAG:
            continue
        cache_key = (
            tag,
            'EN',
            int(kwargs.get('lb_tier', 3) or 3),
            int(_BSP_STORE_TOP_PILOTS),
            None,
            None,
        )
        g, disk = _group_from(cache_key, retain=True)
        if not g or not disk:
            continue
        score = (
            _bsp_group_variant_quality(g) * 1000
            + min(_bsp_published_unit_count(disk), 2000)
            + int(disk.get('bsp_rules_version') or 0) * 10
        )
        if score > best_score:
            best = g
            best_score = score
    return best


def _bsp_sanitize_zero_crit_damage(pilots):
    """0% crit cannot land crit — clamp peak/super/crit fields to normal_dmg."""
    for p in pilots or []:
        if not isinstance(p, dict):
            continue
        cr = int(p.get('crit_rate') or 0)
        gc = bool(p.get('guaranteed_crit')) or cr >= 100
        if gc or cr > 0:
            continue
        normal = int(p.get('normal_dmg') or 0)
        if normal <= 0:
            continue
        p['super_crit_dmg'] = normal
        p['crit_dmg'] = normal
        p['peak_dmg'] = normal
        if int(p.get('score') or 0) > normal:
            p['score'] = normal
    return pilots


def _bsp_patch_guaranteed_crit_flags(pilots, lc='EN', *, rank_mode='super_crit',
                                       allow_skill_crit=True):
    """Patch GC + skill crit % onto published/warm rows (respect board vigor)."""
    vigor = _VIGOR_FOR_RANK_MODE.get(rank_mode or 'super_crit', 'super')
    for p in pilots or []:
        if not isinstance(p, dict):
            continue
        cid = _app().normalize_id(((p.get('char') or {}).get('id')))
        if not cid:
            continue
        row_vigor = str(p.get('vigor') or vigor or 'super')
        skills_on = p.get('active_skills_on')
        if skills_on is None:
            skills_on = allow_skill_crit
        if _char_guaranteed_crit(cid, lc, vigor=row_vigor, cp_on=True):
            p['guaranteed_crit'] = True
            p['crit_rate'] = 100
            continue
        # Do not invent GC from super-vigor when this row is high/max.
        if p.get('guaranteed_crit') and row_vigor != 'super':
            p['guaranteed_crit'] = False
        base = int(p.get('crit_rate') or 0)
        if base >= 100 and row_vigor != 'super' and not p.get('guaranteed_crit'):
            # Crit rate was forced to 100 by a prior super-vigor GC patch — reset.
            base = 0
            p['crit_rate'] = 0
        skill = int(_char_skill_crit_rate(cid, lc) or 0) if skills_on else 0
        if skill > 0 and base < skill:
            p['crit_rate'] = min(100, base + skill)
        elif skill > 0:
            p['crit_rate'] = min(100, max(base, skill))
        p['guaranteed_crit'] = bool(p.get('guaranteed_crit')) or int(p.get('crit_rate') or 0) >= 100
    _bsp_sanitize_zero_crit_damage(pilots)
    return pilots


def _bsp_pilots_look_like_dc(pilots):
    """True when rows look like live /cal output (not python-lite / cheap preview).

    Lite rows almost always have vigor_dmg_pct=0 and often peak_dmg >> super_crit_dmg.
    Real /cal BSP rows use super vigor and set vigor_dmg_pct (typically 30).
    """
    rows = list(pilots or [])
    if not rows:
        return False
    vigor_hits = sum(1 for p in rows if int(p.get('vigor_dmg_pct') or 0) > 0)
    return vigor_hits >= max(1, (len(rows) + 1) // 2)


def _bsp_pilots_from_rankings_block(block, rank_mode):
    if not block:
        return []
    mode = rank_mode or 'super_crit'
    row = block.get(mode) or block.get('super_crit') or block.get('crit') or block.get('normal') or {}
    return list(row.get('pilots') or [])


def _bsp_filter_pilots_client_side(pilots, *, no_ur=False, ur_only=False, no_shinn=False,
                                   same_role=False, support_role=False, unit_id=None):
    """Fallback filter when variant rankings are missing (never invent lite damage)."""
    A = _app()
    sid = A.normalize_id(SHINN_EX_CHAR_ID)
    uid = A.normalize_id(unit_id) if unit_id else None
    unit_role = _unit_role(uid) if uid else None
    out = []
    for p in pilots or []:
        ch = p.get('char') or {}
        cid = A.normalize_id(ch.get('id'))
        rarity = str(ch.get('rarity') or A.RARITY_MAP.get(str(ch.get('rarity_id') or '1'), 'N'))
        if no_ur and rarity == 'UR':
            continue
        if ur_only and rarity != 'UR':
            continue
        if no_shinn and cid == sid:
            continue
        role = str(ch.get('role_id') or '')
        if support_role and role != _SUPPORT_ROLE_ID:
            continue
        if same_role and unit_role is not None:
            if role != unit_role:
                continue
        out.append(p)
    return out


def _bsp_dc_variant_pilots(block, rank_mode, *, fallback_pilots, no_ur=False, ur_only=False,
                           no_shinn=False, same_role=False, support_role=False, unit_id=None):
    """Prefer real /cal variant boards; never serve python-lite fakes.

    Keep store depth (v16 top-20) so client combined filters (Same Role + No UR)
    can still fill a full UI top-10 after intersecting constraints.
    """
    store_n = int(_BSP_STORE_TOP_PILOTS)
    rows = _bsp_pilots_from_rankings_block(block, rank_mode)
    need_filter = bool(no_ur or ur_only or no_shinn or same_role or support_role)
    if rows and _bsp_pilots_look_like_dc(rows):
        if need_filter:
            # e.g. SAC mixed store → Support-role / UR slice for Attack MS Supporters-only
            filtered = _bsp_filter_pilots_client_side(
                rows,
                no_ur=no_ur,
                ur_only=ur_only,
                no_shinn=no_shinn or no_ur,
                same_role=same_role,
                support_role=support_role,
                unit_id=unit_id,
            )
            return filtered[:store_n], len(filtered) < _BSP_UI_TOP_PILOTS
        return rows[:store_n], len(rows) < _BSP_UI_TOP_PILOTS
    filtered = _bsp_filter_pilots_client_side(
        fallback_pilots,
        no_ur=no_ur,
        ur_only=ur_only,
        no_shinn=no_shinn or no_ur,
        same_role=same_role,
        support_role=support_role,
        unit_id=unit_id,
    )
    # Partial only when we could not fill a full UI top-10 from store depth.
    partial = len(filtered) < _BSP_UI_TOP_PILOTS
    return filtered[:store_n], partial


_BSP_MODE_DMG_FIELD = {
    'super_crit': 'super_crit_dmg',
    'crit': 'crit_dmg',
    'normal': 'normal_dmg',
    'expected': 'expected_dmg',
}


def _bsp_pilot_sort_damage(pilot, rank_mode='super_crit'):
    """Damage used for Top 10 ordering for the selected metric."""
    mode = rank_mode or 'super_crit'
    field = _BSP_MODE_DMG_FIELD.get(mode, 'super_crit_dmg')
    cr = int(pilot.get('crit_rate') or 0)
    gc = bool(pilot.get('guaranteed_crit')) or cr >= 100
    can_crit = gc or cr > 0
    normal = int(pilot.get('normal_dmg') or 0)
    if mode == 'super_crit' and not can_crit:
        return normal
    if mode == 'crit' and not can_crit:
        return normal
    val = int(pilot.get(field) or 0)
    if val <= 0:
        val = int(pilot.get('peak_dmg') or 0) or int(pilot.get('score') or 0) or normal
    return val


def _bsp_merge_pilot_stores_prefer_expected(primary, secondary, limit, rank_mode='super_crit'):
    """Union Support stores by char id.

    Mixed Support top-N is cut by Super Crit at bake; high expected / SAC kits (e.g. Argi)
    can live only on Support×UR. Merge so Attack-MS Supporters discoverability sees them.
    Prefer higher expected_dmg; fall back to metric damage.
    """
    A = _app()
    by = {}

    def _key(p):
        exp = int((p or {}).get('expected_dmg') or 0)
        if exp > 0:
            return (exp, _bsp_pilot_sort_damage(p, rank_mode))
        return (0, _bsp_pilot_sort_damage(p, rank_mode))

    for src in (primary or [], secondary or []):
        for p in src:
            if not isinstance(p, dict):
                continue
            ch = p.get('char') if isinstance(p.get('char'), dict) else {}
            cid = A.normalize_id(ch.get('id'))
            if not cid:
                continue
            prev = by.get(cid)
            if prev is None or _key(p) > _key(prev):
                by[cid] = dict(p)
                if isinstance(ch, dict):
                    by[cid]['char'] = dict(ch)
    merged = sorted(by.values(), key=_key, reverse=True)
    out = []
    for i, p in enumerate(merged[: max(1, int(limit or 0))]):
        row = dict(p)
        row['rank'] = i + 1
        out.append(row)
    return out


def _bsp_copy_pilot_rows(rows):
    """Shallow-copy pilot dicts so rank/locale patches never mutate published cache."""
    out = []
    for p in rows or []:
        if isinstance(p, dict):
            row = dict(p)
            ch = row.get('char')
            if isinstance(ch, dict):
                row['char'] = dict(ch)
            out.append(row)
        else:
            out.append(p)
    return out


def _bsp_index_pilots_by_cid(pilots):
    A = _app()
    out = {}
    for p in pilots or []:
        if not isinstance(p, dict):
            continue
        ch = p.get('char') if isinstance(p.get('char'), dict) else {}
        cid = A.normalize_id(ch.get('id'))
        if cid:
            out[cid] = p
    return out


def _bsp_cross_fill_dmg_fields(pilots, by_mode_pilots):
    """Fill normal/crit/super_crit from each metric board for the same char.

    published_dc JS stores one vigor per board with crit_dmg==super_crit_dmg inside
    that board. Metric switch needs Max vs Supercharged numbers on every row.
    """
    if not pilots:
        return pilots
    idx = {
        m: _bsp_index_pilots_by_cid(rows)
        for m, rows in (by_mode_pilots or {}).items()
    }
    A = _app()
    for p in pilots:
        if not isinstance(p, dict):
            continue
        ch = p.get('char') if isinstance(p.get('char'), dict) else {}
        cid = A.normalize_id(ch.get('id'))
        if not cid:
            continue
        n_src = (idx.get('normal') or {}).get(cid)
        c_src = (idx.get('crit') or {}).get(cid)
        s_src = (idx.get('super_crit') or {}).get(cid)
        if n_src:
            p['normal_dmg'] = int(n_src.get('normal_dmg') or 0)
        if c_src:
            p['crit_dmg'] = int(
                c_src.get('crit_dmg') or c_src.get('super_crit_dmg') or 0
            )
        if s_src:
            p['super_crit_dmg'] = int(
                s_src.get('super_crit_dmg') or s_src.get('crit_dmg') or 0
            )
    return pilots


def _bsp_cross_fill_dmg_from_store(pilots, store_block):
    """Cross-fill from a rankings_* store that has super_crit/crit/normal keys."""
    if not pilots or not isinstance(store_block, dict):
        return pilots
    by_mode = {}
    for mode in ('super_crit', 'crit', 'normal'):
        by_mode[mode] = _bsp_pilots_from_rankings_block(store_block, mode)
    return _bsp_cross_fill_dmg_fields(pilots, by_mode)


def _bsp_merge_live_damage(pilot, dmg, rank_mode):
    """Overlay live calculator fields onto a pilot row."""
    if not pilot or not dmg:
        return pilot
    mode = rank_mode or 'super_crit'
    field = _BSP_MODE_DMG_FIELD.get(mode, 'super_crit_dmg')
    normal = int(dmg.get('normal_dmg') or 0)
    super_crit = int(dmg.get('super_crit_dmg') or 0)
    crit_dmg = int(dmg.get('crit_dmg') or 0)
    crit_rate = int(dmg.get('crit_rate') or 0)
    gc = bool(dmg.get('guaranteed_crit'))
    can_crit = gc or crit_rate > 0
    peak = int(dmg.get('peak_dmg') or 0)
    if not can_crit:
        super_crit = normal
        crit_dmg = normal
        peak = normal
    pilot['normal_dmg'] = normal
    pilot['crit_dmg'] = crit_dmg
    pilot['super_crit_dmg'] = super_crit
    pilot['expected_dmg'] = int(dmg.get('expected_dmg') or 0)
    pilot['peak_dmg'] = peak if can_crit else normal
    pilot['guaranteed_crit'] = gc
    pilot['crit_rate'] = crit_rate
    sc = int(dmg.get(field) or 0) or (peak if can_crit else normal)
    pilot['score'] = sc
    pilot['char_atk'] = dmg.get('char_atk', pilot.get('char_atk'))
    pilot['formula_stat'] = dmg.get('formula_stat', pilot.get('formula_stat'))
    pilot['dmg_dealt_pct'] = int(dmg.get('dmg_dealt_pct') or 0)
    pilot['dmg_dealt_passive_pct'] = int(
        dmg.get('dmg_dealt_passive_pct', dmg.get('dmg_dealt_pct')) or 0
    )
    pilot['vigor_dmg_pct'] = int(dmg.get('vigor_dmg_pct') or 0)
    pilot['active_skills_on'] = bool(dmg.get('active_skills_on'))
    pilot['pair_ok'] = dmg.get('pair_ok', pilot.get('pair_ok'))
    return pilot


def _bsp_live_pair_damage(uid, cid, lc, def_tier, rank_mode, *, active_skills=True,
                          cp_on=True, pep_on=True, cache=None):
    vigor = _VIGOR_FOR_RANK_MODE.get(rank_mode or 'super_crit', 'super')
    key = (uid, cid, lc, def_tier, vigor, active_skills, cp_on, pep_on)
    if cache is not None and key in cache:
        return cache[key]
    dmg = compute_pair_damage(
        uid, cid, lc, lb_tier=3, vigor=vigor, def_tier=def_tier,
        cp_on=cp_on, pep_on=pep_on, active_skills=active_skills,
    )
    if cache is not None and dmg:
        cache[key] = dmg
    return dmg


def _bsp_resync_pilot_rows(uid, rows, lc, def_tier, rank_mode, *, active_skills=True, cache=None):
    """Recompute damage with correct PEP/skills flags (fixes stale variant boards)."""
    if not rows:
        return rows
    A = _app()
    uid = A.normalize_id(uid)
    out = []
    for p in rows:
        if not isinstance(p, dict):
            out.append(p)
            continue
        row = dict(p)
        ch = row.get('char')
        if isinstance(ch, dict):
            row['char'] = dict(ch)
        cid = A.normalize_id((row.get('char') or {}).get('id'))
        if not cid:
            out.append(row)
            continue
        # Published Support Attack/Counter boards are live /cal with SAC ATK% on.
        # python-lite resync has no supportCounterAtk and would wipe those scores
        # (Attack MS Supporters-only / Argi +10% on Barbatos EX).
        if row.get('support_counter_atk'):
            out.append(row)
            continue
        dmg = _bsp_live_pair_damage(
            uid, cid, lc, def_tier, rank_mode, active_skills=active_skills, cache=cache,
        )
        _bsp_merge_live_damage(row, dmg, rank_mode)
        out.append(row)
    return out


def _bsp_relocalize_pilot_chars(pilots, lc):
    """Re-resolve pilot display names/roles for the request language (published cache is EN)."""
    for p in pilots or []:
        if not isinstance(p, dict):
            continue
        ch = p.get('char') or {}
        cid = _app().normalize_id(ch.get('id'))
        if not cid:
            continue
        brief = _entity_brief_char(cid, lc)
        # Keep any extra client fields; overwrite localized display fields.
        merged = dict(ch)
        merged.update(brief)
        p['char'] = merged
    return pilots


def _bsp_pilots_response(uid, pilots, *, source, def_tier, rank_mode, lc, kwargs,
                         pilots_no_ur=None, pilots_ur_only=None, pilots_no_shinn=None,
                         pilots_same_role=None,
                         pilots_support_role=None,
                         pilots_support_role_ur_only=None,
                         pilots_support_role_no_ur=None,
                         pilots_no_active_skills=None,
                         pilots_same_role_no_active_skills=None,
                         pilots_support_role_no_active_skills=None,
                         pilots_support_role_ur_only_no_active_skills=None,
                         pilots_support_role_no_ur_no_active_skills=None,
                         pilots_support_counter=None,
                         pilots_support_counter_no_ur=None,
                         pilots_support_counter_ur_only=None,
                         pilots_support_counter_same_role=None,
                         pilots_support_counter_no_ur_same_role=None,
                         pilots_support_counter_ur_only_same_role=None,
                         pilots_defender=None, pilots_defender_no_skills=None,
                         no_ur_partial=False, ur_only_partial=False, no_shinn_partial=False,
                         same_role_partial=False,
                         support_role_partial=False,
                         support_role_ur_only_partial=False,
                         support_role_no_ur_partial=False,
                         no_active_skills_partial=False,
                         support_counter_partial=False,
                         support_counter_no_ur_partial=False,
                         support_counter_ur_only_partial=False,
                         support_counter_same_role_partial=False,
                         support_counter_no_ur_same_role_partial=False,
                         support_counter_ur_only_same_role_partial=False,
                         defender_partial=False, defender_no_skills_partial=False):
    mode = rank_mode or 'super_crit'
    store_n = int(_BSP_STORE_TOP_PILOTS)
    resync_cache = {}
    # Published boards are the Top 10 source of truth. Recomputing every stored
    # pair on the request path held the only worker for seconds and stalled
    # /health, browse, and /domination. Keep published damages; refresh shards
    # when the formula or MasterData moves.
    live_resync = source != 'published_dc'

    def _sync_skills_on(rows):
        copied = _bsp_copy_pilot_rows(rows)
        if not live_resync:
            return copied
        return _bsp_resync_pilot_rows(
            uid, copied, lc, def_tier, mode,
            active_skills=True, cache=resync_cache,
        )

    def _sync_skills_off(rows):
        copied = _bsp_copy_pilot_rows(rows)
        if not live_resync:
            return copied
        return _bsp_resync_pilot_rows(
            uid, copied, lc, def_tier, mode,
            active_skills=False, cache=resync_cache,
        )

    def _rank(rows, limit=_BSP_UI_TOP_PILOTS, *, by_score=False):
        rows = _bsp_copy_pilot_rows(rows)
        if by_score:
            rows.sort(
                key=lambda p: (
                    -float(p.get('score') or 0),
                    -float(p.get('ehtk') or 0),
                    str((p.get('char') or {}).get('id') or ''),
                ),
            )
        else:
            rows.sort(
                key=lambda p: (
                    -_bsp_pilot_sort_damage(p, mode),
                    str((p.get('char') or {}).get('id') or ''),
                ),
            )
        out = rows[: max(1, int(limit or _BSP_UI_TOP_PILOTS))]
        for i, pilot in enumerate(out):
            pilot['rank'] = i + 1
        return out

    # Main UI list is top-10; variant boards keep store depth for combined filters.
    store_pilots = _sync_skills_on(pilots)
    pilots = _rank(store_pilots, _BSP_UI_TOP_PILOTS)
    no_ur = _rank(
        _sync_skills_on(
            pilots_no_ur if pilots_no_ur is not None else _bsp_filter_pilots_client_side(
                store_pilots, no_ur=True, no_shinn=True
            ),
        ),
        store_n,
    )
    ur_only = _rank(
        _sync_skills_on(
            pilots_ur_only if pilots_ur_only is not None else _bsp_filter_pilots_client_side(
                store_pilots, ur_only=True
            ),
        ),
        store_n,
    )
    no_shinn = _rank(
        _sync_skills_on(
            pilots_no_shinn if pilots_no_shinn is not None else _bsp_filter_pilots_client_side(
                store_pilots, no_shinn=True
            ),
        ),
        store_n,
    )
    same_role = _rank(
        _sync_skills_on(
            pilots_same_role if pilots_same_role is not None else _bsp_filter_pilots_client_side(
                store_pilots, same_role=True, unit_id=uid
            ),
        ),
        store_n,
    )
    support_role = _rank(
        _sync_skills_on(
            pilots_support_role if pilots_support_role is not None else (
                _bsp_filter_pilots_client_side(store_pilots, support_role=True, unit_id=uid)
                if _unit_is_attack_role(uid) else []
            ),
        ),
        store_n,
    )
    support_role_ur_only = _rank(
        _sync_skills_on(
            pilots_support_role_ur_only if pilots_support_role_ur_only is not None else (
                _bsp_filter_pilots_client_side(
                    store_pilots, support_role=True, ur_only=True, unit_id=uid,
                ) if _unit_is_attack_role(uid) else []
            ),
        ),
        store_n,
    )
    support_role_no_ur = _rank(
        _sync_skills_on(
            pilots_support_role_no_ur if pilots_support_role_no_ur is not None else (
                _bsp_filter_pilots_client_side(
                    store_pilots, support_role=True, no_ur=True, no_shinn=True, unit_id=uid,
                ) if _unit_is_attack_role(uid) else []
            ),
        ),
        store_n,
    )
    # Keep store depth so No Shinn / role filters can promote ranks 11–20 into Top 10.
    no_active = _rank(_sync_skills_off(list(pilots_no_active_skills or [])), store_n)
    support_counter = _rank(
        _sync_skills_on(list(pilots_support_counter or [])), store_n,
    )
    support_counter_no_ur = _rank(
        _sync_skills_on(list(pilots_support_counter_no_ur or [])), store_n,
    )
    support_counter_ur_only = _rank(
        _sync_skills_on(list(pilots_support_counter_ur_only or [])), store_n,
    )
    support_counter_same_role = _rank(
        _sync_skills_on(list(pilots_support_counter_same_role or [])), store_n,
    )
    support_counter_no_ur_same_role = _rank(
        _sync_skills_on(list(pilots_support_counter_no_ur_same_role or [])), store_n,
    )
    support_counter_ur_only_same_role = _rank(
        _sync_skills_on(list(pilots_support_counter_ur_only_same_role or [])), store_n,
    )
    support_role_off = _rank(
        _sync_skills_off(list(pilots_support_role_no_active_skills or [])),
        store_n,
    )
    if not support_role_off and pilots_support_role:
        support_role_off = _rank(_sync_skills_off(list(pilots_support_role or [])), store_n)
    support_role_ur_only_off = _rank(
        _sync_skills_off(list(pilots_support_role_ur_only_no_active_skills or [])),
        store_n,
    )
    if not support_role_ur_only_off and support_role_ur_only:
        support_role_ur_only_off = _rank(
            _sync_skills_off(list(support_role_ur_only or [])), store_n,
        )
    support_role_no_ur_off = _rank(
        _sync_skills_off(list(pilots_support_role_no_ur_no_active_skills or [])),
        store_n,
    )
    if not support_role_no_ur_off and support_role_no_ur:
        support_role_no_ur_off = _rank(
            _sync_skills_off(list(support_role_no_ur or [])), store_n,
        )
    same_role_off = _rank(
        _sync_skills_off(list(pilots_same_role_no_active_skills or [])),
        store_n,
    )
    if not same_role_off and pilots_same_role:
        same_role_off = _rank(_sync_skills_off(list(pilots_same_role or [])), store_n)
    no_ur_off = _rank(_sync_skills_off(list(pilots_no_ur or [])), store_n) if pilots_no_ur else []
    ur_only_off = _rank(_sync_skills_off(list(pilots_ur_only or [])), store_n) if pilots_ur_only else []
    if not ur_only_off and ur_only:
        ur_only_off = _rank(_sync_skills_off(list(ur_only or [])), store_n)
    no_shinn_off = _rank(_sync_skills_off(list(pilots_no_shinn or [])), store_n) if pilots_no_shinn else []
    defenders = _rank(list(pilots_defender or []), _BSP_UI_DEFENDER_TOP, by_score=True)
    defenders_off = _rank(
        list(pilots_defender_no_skills or []), _BSP_UI_DEFENDER_TOP, by_score=True,
    )
    # Published defender boards may still carry false SDx2 chips — fix on the way out.
    _patch_defender_sd_chips(defenders, uid, lc)
    _patch_defender_sd_chips(defenders_off, uid, lc)
    # Always relocalize — published catalog is EN; never skip or we poison shared rows.
    _bsp_relocalize_pilot_chars(pilots, lc)
    _bsp_relocalize_pilot_chars(no_ur, lc)
    _bsp_relocalize_pilot_chars(ur_only, lc)
    _bsp_relocalize_pilot_chars(no_shinn, lc)
    _bsp_relocalize_pilot_chars(same_role, lc)
    _bsp_relocalize_pilot_chars(support_role, lc)
    _bsp_relocalize_pilot_chars(support_role_ur_only, lc)
    _bsp_relocalize_pilot_chars(support_role_no_ur, lc)
    _bsp_relocalize_pilot_chars(no_active, lc)
    _bsp_relocalize_pilot_chars(support_counter, lc)
    _bsp_relocalize_pilot_chars(support_counter_no_ur, lc)
    _bsp_relocalize_pilot_chars(support_counter_ur_only, lc)
    _bsp_relocalize_pilot_chars(support_counter_same_role, lc)
    _bsp_relocalize_pilot_chars(support_counter_no_ur_same_role, lc)
    _bsp_relocalize_pilot_chars(support_counter_ur_only_same_role, lc)
    _bsp_relocalize_pilot_chars(support_role_off, lc)
    _bsp_relocalize_pilot_chars(support_role_ur_only_off, lc)
    _bsp_relocalize_pilot_chars(support_role_no_ur_off, lc)
    _bsp_relocalize_pilot_chars(same_role_off, lc)
    _bsp_relocalize_pilot_chars(no_ur_off, lc)
    _bsp_relocalize_pilot_chars(ur_only_off, lc)
    _bsp_relocalize_pilot_chars(no_shinn_off, lc)
    _bsp_relocalize_pilot_chars(defenders, lc)
    _bsp_relocalize_pilot_chars(defenders_off, lc)
    _bsp_patch_guaranteed_crit_flags(pilots, lc, rank_mode=mode)
    _bsp_patch_guaranteed_crit_flags(no_ur, lc, rank_mode=mode)
    _bsp_patch_guaranteed_crit_flags(ur_only, lc, rank_mode=mode)
    _bsp_patch_guaranteed_crit_flags(no_shinn, lc, rank_mode=mode)
    _bsp_patch_guaranteed_crit_flags(same_role, lc, rank_mode=mode)
    _bsp_patch_guaranteed_crit_flags(support_role, lc, rank_mode=mode)
    _bsp_patch_guaranteed_crit_flags(support_role_ur_only, lc, rank_mode=mode)
    _bsp_patch_guaranteed_crit_flags(support_role_no_ur, lc, rank_mode=mode)
    _bsp_patch_guaranteed_crit_flags(no_active, lc, rank_mode=mode, allow_skill_crit=False)
    _bsp_patch_guaranteed_crit_flags(support_counter, lc, rank_mode=mode)
    _bsp_patch_guaranteed_crit_flags(support_counter_no_ur, lc, rank_mode=mode)
    _bsp_patch_guaranteed_crit_flags(support_counter_ur_only, lc, rank_mode=mode)
    _bsp_patch_guaranteed_crit_flags(support_counter_same_role, lc, rank_mode=mode)
    _bsp_patch_guaranteed_crit_flags(support_counter_no_ur_same_role, lc, rank_mode=mode)
    _bsp_patch_guaranteed_crit_flags(support_counter_ur_only_same_role, lc, rank_mode=mode)
    _bsp_patch_guaranteed_crit_flags(support_role_off, lc, rank_mode=mode, allow_skill_crit=False)
    _bsp_patch_guaranteed_crit_flags(support_role_ur_only_off, lc, rank_mode=mode, allow_skill_crit=False)
    _bsp_patch_guaranteed_crit_flags(support_role_no_ur_off, lc, rank_mode=mode, allow_skill_crit=False)
    _bsp_patch_guaranteed_crit_flags(same_role_off, lc, rank_mode=mode, allow_skill_crit=False)
    _bsp_patch_guaranteed_crit_flags(no_ur_off, lc, rank_mode=mode, allow_skill_crit=False)
    _bsp_patch_guaranteed_crit_flags(ur_only_off, lc, rank_mode=mode, allow_skill_crit=False)
    _bsp_patch_guaranteed_crit_flags(no_shinn_off, lc, rank_mode=mode, allow_skill_crit=False)
    # Re-rank after sanitize (0% crit peak clamp can change order).
    pilots = _rank(pilots, _BSP_UI_TOP_PILOTS)
    no_ur = _rank(no_ur, store_n)
    ur_only = _rank(ur_only, store_n)
    no_shinn = _rank(no_shinn, store_n)
    same_role = _rank(same_role, store_n)
    support_role = _rank(support_role, store_n)
    support_role_ur_only = _rank(support_role_ur_only, store_n)
    support_role_no_ur = _rank(support_role_no_ur, store_n)
    # Attack MS Supporters list must include Support×UR SAC/expected kits cut from mixed store.
    if _unit_is_attack_role(uid):
        support_role = _bsp_merge_pilot_stores_prefer_expected(
            support_role, support_role_ur_only, store_n, mode,
        )
        # Stamp matching SAC % only (do not mark whole list as SAC board).
        A = _app()
        for p in support_role or []:
            if not isinstance(p, dict):
                continue
            ch = p.get('char') if isinstance(p.get('char'), dict) else {}
            cid = A.normalize_id(ch.get('id'))
            if not cid:
                continue
            pct = _pair_support_counter_atk_pct(uid, cid, lc)
            if pct > 0:
                p['support_counter_atk_pct'] = pct
            else:
                p.pop('support_counter_atk_pct', None)
    no_active = _rank(no_active, store_n)
    support_counter = _rank(support_counter, store_n)
    support_counter_no_ur = _rank(support_counter_no_ur, store_n)
    support_counter_ur_only = _rank(support_counter_ur_only, store_n)
    support_counter_same_role = _rank(support_counter_same_role, store_n)
    support_counter_no_ur_same_role = _rank(support_counter_no_ur_same_role, store_n)
    support_counter_ur_only_same_role = _rank(support_counter_ur_only_same_role, store_n)
    support_role_off = _rank(support_role_off, store_n)
    support_role_ur_only_off = _rank(support_role_ur_only_off, store_n)
    support_role_no_ur_off = _rank(support_role_no_ur_off, store_n)
    same_role_off = _rank(same_role_off, store_n)
    no_ur_off = _rank(no_ur_off, store_n)
    ur_only_off = _rank(ur_only_off, store_n)
    no_shinn_off = _rank(no_shinn_off, store_n)
    top_dmg = _bsp_pilot_sort_damage(pilots[0], mode) if pilots else 0
    wi = _weapon_info_for_msy(uid, lc)
    return {
        'eligible': True,
        'unit_id': uid,
        'pilots': pilots,
        'pilots_no_ur': no_ur,
        'pilots_ur_only': ur_only,
        'pilots_no_shinn': no_shinn,
        'pilots_same_role': same_role,
        'pilots_support_role': support_role,
        'pilots_support_role_ur_only': support_role_ur_only,
        'pilots_support_role_no_ur': support_role_no_ur,
        'pilots_no_active_skills': no_active,
        'pilots_support_counter': support_counter,
        'pilots_support_counter_no_ur': support_counter_no_ur,
        'pilots_support_counter_ur_only': support_counter_ur_only,
        'pilots_support_counter_same_role': support_counter_same_role,
        'pilots_support_counter_no_ur_same_role': support_counter_no_ur_same_role,
        'pilots_support_counter_ur_only_same_role': support_counter_ur_only_same_role,
        'pilots_support_role_no_active_skills': support_role_off,
        'pilots_support_role_ur_only_no_active_skills': support_role_ur_only_off,
        'pilots_support_role_no_ur_no_active_skills': support_role_no_ur_off,
        'pilots_same_role_no_active_skills': same_role_off,
        'pilots_no_ur_no_active_skills': no_ur_off,
        'pilots_ur_only_no_active_skills': ur_only_off,
        'pilots_no_shinn_no_active_skills': no_shinn_off,
        'pilots_defender': defenders,
        'pilots_defender_no_skills': defenders_off,
        'no_ur_partial': bool(no_ur_partial) or len(no_ur) < _BSP_UI_TOP_PILOTS,
        'ur_only_partial': bool(ur_only_partial) or len(ur_only) < _BSP_UI_TOP_PILOTS,
        'no_shinn_partial': bool(no_shinn_partial) or len(no_shinn) < _BSP_UI_TOP_PILOTS,
        'same_role_partial': bool(same_role_partial) or len(same_role) < _BSP_UI_TOP_PILOTS,
        'support_role_partial': bool(support_role_partial) or (
            _unit_is_attack_role(uid) and len(support_role) < _BSP_UI_TOP_PILOTS
        ),
        'support_role_ur_only_partial': bool(support_role_ur_only_partial) or (
            _unit_is_attack_role(uid) and len(support_role_ur_only) < _BSP_UI_TOP_PILOTS
        ),
        'support_role_no_ur_partial': bool(support_role_no_ur_partial) or (
            _unit_is_attack_role(uid) and len(support_role_no_ur) < _BSP_UI_TOP_PILOTS
        ),
        'no_active_skills_partial': bool(no_active_skills_partial) or (
            bool(pilots_no_active_skills is not None) and len(no_active) < _BSP_UI_TOP_PILOTS
        ),
        'support_counter_partial': bool(support_counter_partial) or (
            bool(pilots_support_counter is not None) and len(support_counter) < _BSP_UI_TOP_PILOTS
        ),
        'support_counter_no_ur_partial': bool(support_counter_no_ur_partial) or (
            bool(pilots_support_counter_no_ur is not None)
            and len(support_counter_no_ur) < _BSP_UI_TOP_PILOTS
        ),
        'support_counter_ur_only_partial': bool(support_counter_ur_only_partial) or (
            bool(pilots_support_counter_ur_only is not None)
            and len(support_counter_ur_only) < _BSP_UI_TOP_PILOTS
        ),
        'support_counter_same_role_partial': bool(support_counter_same_role_partial) or (
            bool(pilots_support_counter_same_role is not None)
            and len(support_counter_same_role) < _BSP_UI_TOP_PILOTS
        ),
        'support_counter_no_ur_same_role_partial': bool(
            support_counter_no_ur_same_role_partial
        ) or (
            bool(pilots_support_counter_no_ur_same_role is not None)
            and len(support_counter_no_ur_same_role) < _BSP_UI_TOP_PILOTS
        ),
        'support_counter_ur_only_same_role_partial': bool(
            support_counter_ur_only_same_role_partial
        ) or (
            bool(pilots_support_counter_ur_only_same_role is not None)
            and len(support_counter_ur_only_same_role) < _BSP_UI_TOP_PILOTS
        ),
        'defender_partial': bool(defender_partial) or (
            _unit_is_defense_role(uid) and len(defenders) < _BSP_UI_DEFENDER_TOP
        ),
        'defender_no_skills_partial': bool(defender_no_skills_partial) or (
            _unit_is_defense_role(uid)
            and bool(pilots_defender_no_skills is not None)
            and len(defenders_off) < _BSP_UI_DEFENDER_TOP
        ),
        'is_defense_unit': _unit_is_defense_role(uid),
        'is_support_unit': _unit_role(uid) == _SUPPORT_ROLE_ID,
        'source': source,
        'rank_mode': mode,
        'def_tier': def_tier,
        'defender_note': _settings_note(def_tier),
        'max_damage': top_dmg,
        'weapon_info': wi,
    }


def _lookup_unit_group_from_master_cache(uid, lc, kwargs):
    """Instant pilots from published MSY master cache when available."""
    cache_key = _master_cache_key(lc, kwargs)
    disk = _load_master_from_disk(cache_key, allow_legacy=True)
    if not disk:
        with _rankings_build_lock:
            disk = _rankings_result_cache.get(cache_key)
    if not disk:
        return None
    for g in disk.get('groups') or []:
        if _app().normalize_id((g.get('unit') or {}).get('id')) == uid:
            if g.get('pilots') or (g.get('rankings') or {}).get('super_crit', {}).get('pilots'):
                return g
    return None


def unit_best_synergy_pilots_payload(unit_id, kwargs):
    """Soshage-style: one unit, server-built pilot ranking (lazy, cached)."""
    lc = kwargs.get('lc', 'EN')
    uid = _app().normalize_id(unit_id)
    if not unit_is_rankable(uid, lc):
        return {'eligible': False, 'unit_id': uid, 'pilots': []}

    rank_mode = kwargs.get('rank_mode', 'super_crit') or 'super_crit'
    if rank_mode not in _BSP_MODE_DMG_FIELD:
        rank_mode = 'super_crit'
    def_tier = max(1, min(4, int(kwargs.get('def_tier') or 3)))
    top_pilots = max(1, min(20, int(kwargs.get('top_pilots') or 10)))
    # Return all three metric boards from the same published group (no rebuild).
    include_all_modes = str(kwargs.get('all_modes') or '1').lower() not in ('0', 'false', 'no')

    ck = _unit_best_pilot_api_cache_key(uid, lc, kwargs)
    if include_all_modes:
        ck = ck + ('all_modes',)
    cached = _unit_best_pilot_api_cache.get(ck)
    if cached is not None:
        return cached

    def _payload_for_mode(g_row, mode):
        # Keep full store depth (v16 top-20) for variant fallbacks / No Shinn promote.
        store_pilots = _bsp_pilots_from_rankings_block(g_row.get('rankings'), mode)
        if not store_pilots:
            store_pilots = list(g_row.get('pilots') or [])
        row = _normalize_group_for_mode(g_row, mode) or g_row
        pilots = list(row.get('pilots') or []) or list(store_pilots)
        pilots_no_ur, no_ur_partial = _bsp_dc_variant_pilots(
            g_row.get('rankings_no_ur') or row.get('rankings_no_ur'), mode,
            fallback_pilots=store_pilots or pilots, no_ur=True, no_shinn=True,
        )
        pilots_ur_only, ur_only_partial = _bsp_dc_variant_pilots(
            g_row.get('rankings_ur_only') or row.get('rankings_ur_only'), mode,
            fallback_pilots=store_pilots or pilots, ur_only=True,
        )
        pilots_no_shinn, no_shinn_partial = _bsp_dc_variant_pilots(
            g_row.get('rankings_no_shinn') or row.get('rankings_no_shinn'), mode,
            fallback_pilots=store_pilots or pilots, no_shinn=True,
        )
        pilots_same_role, same_role_partial = _bsp_dc_variant_pilots(
            g_row.get('rankings_same_role') or row.get('rankings_same_role'), mode,
            fallback_pilots=store_pilots or pilots, same_role=True, unit_id=uid,
        )
        pilots_support_role, support_role_partial = _bsp_dc_variant_pilots(
            g_row.get('rankings_support_role') or row.get('rankings_support_role'), mode,
            fallback_pilots=store_pilots or pilots, support_role=True, unit_id=uid,
        )
        # Prefer Support-store depth for Support×UR fallback — main/UR top-20 underfills.
        pilots_support_role_ur_only, support_role_ur_only_partial = _bsp_dc_variant_pilots(
            g_row.get('rankings_support_role_ur_only') or row.get('rankings_support_role_ur_only'),
            mode,
            fallback_pilots=pilots_support_role or store_pilots or pilots,
            support_role=True, ur_only=True, unit_id=uid,
        )
        pilots_support_role_no_ur, support_role_no_ur_partial = _bsp_dc_variant_pilots(
            g_row.get('rankings_support_role_no_ur') or row.get('rankings_support_role_no_ur'),
            mode,
            fallback_pilots=pilots_support_role or store_pilots or pilots,
            support_role=True, no_ur=True, no_shinn=True, unit_id=uid,
        )
        if not _unit_is_attack_role(uid):
            pilots_support_role, support_role_partial = [], False
            pilots_support_role_ur_only, support_role_ur_only_partial = [], False
            pilots_support_role_no_ur, support_role_no_ur_partial = [], False
        pilots_no_active, no_active_partial = _bsp_dc_variant_pilots(
            g_row.get('rankings_no_active_skills') or row.get('rankings_no_active_skills'),
            mode, fallback_pilots=[],
        )
        pilots_support_counter, support_counter_partial = _bsp_dc_variant_pilots(
            g_row.get('rankings_support_counter') or row.get('rankings_support_counter'),
            mode, fallback_pilots=[],
        )
        pilots_support_counter_no_ur, support_counter_no_ur_partial = _bsp_dc_variant_pilots(
            g_row.get('rankings_support_counter_no_ur')
            or row.get('rankings_support_counter_no_ur'),
            mode, fallback_pilots=[],
        )
        pilots_support_counter_ur_only, support_counter_ur_only_partial = _bsp_dc_variant_pilots(
            g_row.get('rankings_support_counter_ur_only')
            or row.get('rankings_support_counter_ur_only'),
            mode, fallback_pilots=[],
        )
        pilots_support_counter_same_role, support_counter_same_role_partial = (
            _bsp_dc_variant_pilots(
                g_row.get('rankings_support_counter_same_role')
                or row.get('rankings_support_counter_same_role'),
                mode, fallback_pilots=[],
            )
        )
        pilots_support_counter_no_ur_same_role, support_counter_no_ur_same_role_partial = (
            _bsp_dc_variant_pilots(
                g_row.get('rankings_support_counter_no_ur_same_role')
                or row.get('rankings_support_counter_no_ur_same_role'),
                mode, fallback_pilots=[],
            )
        )
        pilots_support_counter_ur_only_same_role, support_counter_ur_only_same_role_partial = (
            _bsp_dc_variant_pilots(
                g_row.get('rankings_support_counter_ur_only_same_role')
                or row.get('rankings_support_counter_ur_only_same_role'),
                mode, fallback_pilots=[],
            )
        )
        # Always re-stamp SAC ATK % from live ability parse (ungated EX lines like Argi +10%).
        # Published boards may predate the empty-condition fix and omit support_counter_atk_pct.
        for _plist in (
            pilots_support_counter,
            pilots_support_counter_no_ur,
            pilots_support_counter_ur_only,
            pilots_support_counter_same_role,
            pilots_support_counter_no_ur_same_role,
            pilots_support_counter_ur_only_same_role,
        ):
            _annotate_support_counter_atk_pct(_plist, uid, lc)
        # Attack MS + Supporters only → Support Attack ranking (matching affinity + SAC ATK%).
        # SAC toggle stays Support-MS-only in the UI; this remaps the Supporters filter.
        if _unit_is_attack_role(uid):
            sac_sr, sac_sr_partial = _bsp_dc_variant_pilots(
                g_row.get('rankings_support_counter_support_role')
                or row.get('rankings_support_counter_support_role'),
                mode, fallback_pilots=[],
            )
            sac_sr_ur, sac_sr_ur_partial = _bsp_dc_variant_pilots(
                g_row.get('rankings_support_counter_support_role_ur_only')
                or row.get('rankings_support_counter_support_role_ur_only'),
                mode, fallback_pilots=[],
            )
            sac_sr_no_ur, sac_sr_no_ur_partial = _bsp_dc_variant_pilots(
                g_row.get('rankings_support_counter_support_role_no_ur')
                or row.get('rankings_support_counter_support_role_no_ur'),
                mode, fallback_pilots=[],
            )
            if sac_sr:
                pilots_support_role, support_role_partial = sac_sr, sac_sr_partial
            elif pilots_support_counter:
                pilots_support_role, support_role_partial = _bsp_dc_variant_pilots(
                    g_row.get('rankings_support_counter') or row.get('rankings_support_counter'),
                    mode,
                    fallback_pilots=pilots_support_counter,
                    support_role=True, unit_id=uid,
                )
            if sac_sr_ur:
                pilots_support_role_ur_only, support_role_ur_only_partial = (
                    sac_sr_ur, sac_sr_ur_partial
                )
            elif pilots_support_counter_ur_only or pilots_support_counter:
                pilots_support_role_ur_only, support_role_ur_only_partial = _bsp_dc_variant_pilots(
                    g_row.get('rankings_support_counter_ur_only')
                    or row.get('rankings_support_counter_ur_only')
                    or g_row.get('rankings_support_counter')
                    or row.get('rankings_support_counter'),
                    mode,
                    fallback_pilots=pilots_support_counter_ur_only or pilots_support_counter,
                    support_role=True, ur_only=True, unit_id=uid,
                )
            if sac_sr_no_ur:
                pilots_support_role_no_ur, support_role_no_ur_partial = (
                    sac_sr_no_ur, sac_sr_no_ur_partial
                )
            elif pilots_support_counter_no_ur or pilots_support_counter:
                pilots_support_role_no_ur, support_role_no_ur_partial = _bsp_dc_variant_pilots(
                    g_row.get('rankings_support_counter_no_ur')
                    or row.get('rankings_support_counter_no_ur')
                    or g_row.get('rankings_support_counter')
                    or row.get('rankings_support_counter'),
                    mode,
                    fallback_pilots=pilots_support_counter_no_ur or pilots_support_counter,
                    support_role=True, no_ur=True, no_shinn=True, unit_id=uid,
                )
            for _plist in (
                pilots_support_role,
                pilots_support_role_ur_only,
                pilots_support_role_no_ur,
            ):
                _annotate_support_counter_atk_pct(_plist, uid, lc)
        pilots_support_off, _support_off_partial = _bsp_dc_variant_pilots(
            g_row.get('rankings_no_active_skills_support_role')
            or row.get('rankings_no_active_skills_support_role'),
            mode, fallback_pilots=[],
        )
        pilots_support_ur_off, _support_ur_off_partial = _bsp_dc_variant_pilots(
            g_row.get('rankings_no_active_skills_support_role_ur_only')
            or row.get('rankings_no_active_skills_support_role_ur_only'),
            mode, fallback_pilots=[],
        )
        pilots_support_no_ur_off, _support_no_ur_off_partial = _bsp_dc_variant_pilots(
            g_row.get('rankings_no_active_skills_support_role_no_ur')
            or row.get('rankings_no_active_skills_support_role_no_ur'),
            mode, fallback_pilots=[],
        )
        pilots_same_off, _same_off_partial = _bsp_dc_variant_pilots(
            g_row.get('rankings_no_active_skills_same_role')
            or row.get('rankings_no_active_skills_same_role'),
            mode, fallback_pilots=[],
        )
        if not _unit_is_attack_role(uid):
            pilots_support_off, _support_off_partial = [], False
            pilots_support_ur_off, _support_ur_off_partial = [], False
            pilots_support_no_ur_off, _support_no_ur_off_partial = [], False
        def_block = (g_row.get('rankings_defender') or row.get('rankings_defender') or {})
        pilots_defender = list((def_block.get('defender') or {}).get('pilots') or [])
        pilots_defender_off = list(
            (def_block.get('defender_no_skills') or {}).get('pilots') or []
        )
        defender_partial = _unit_is_defense_role(uid) and len(pilots_defender) < _BSP_UI_DEFENDER_TOP
        defender_off_partial = (
            _unit_is_defense_role(uid) and len(pilots_defender_off) < _BSP_UI_DEFENDER_TOP
        )
        # Rank and clamp on this mode's own damages first. Cross-fill writes the
        # high-vigor hit into normal_dmg; sanitizing after that used to replace a
        # 0% crit Supercharged score with the weaker high-vigor number.
        out = _bsp_pilots_response(
            uid, pilots, source='published_dc', def_tier=def_tier,
            rank_mode=mode, lc=lc, kwargs=kwargs,
            pilots_no_ur=pilots_no_ur,
            pilots_ur_only=pilots_ur_only,
            pilots_no_shinn=pilots_no_shinn,
            pilots_same_role=pilots_same_role,
            pilots_support_role=pilots_support_role,
            pilots_support_role_ur_only=pilots_support_role_ur_only,
            pilots_support_role_no_ur=pilots_support_role_no_ur,
            pilots_no_active_skills=pilots_no_active,
            pilots_support_counter=pilots_support_counter,
            pilots_support_counter_no_ur=pilots_support_counter_no_ur,
            pilots_support_counter_ur_only=pilots_support_counter_ur_only,
            pilots_support_counter_same_role=pilots_support_counter_same_role,
            pilots_support_counter_no_ur_same_role=pilots_support_counter_no_ur_same_role,
            pilots_support_counter_ur_only_same_role=pilots_support_counter_ur_only_same_role,
            pilots_support_role_no_active_skills=pilots_support_off,
            pilots_support_role_ur_only_no_active_skills=pilots_support_ur_off,
            pilots_support_role_no_ur_no_active_skills=pilots_support_no_ur_off,
            pilots_same_role_no_active_skills=pilots_same_off,
            pilots_defender=pilots_defender,
            pilots_defender_no_skills=pilots_defender_off,
            no_ur_partial=no_ur_partial,
            ur_only_partial=ur_only_partial,
            no_shinn_partial=no_shinn_partial,
            same_role_partial=same_role_partial,
            support_role_partial=support_role_partial,
            support_role_ur_only_partial=support_role_ur_only_partial,
            support_role_no_ur_partial=support_role_no_ur_partial,
            no_active_skills_partial=no_active_partial,
            support_counter_partial=support_counter_partial,
            support_counter_no_ur_partial=support_counter_no_ur_partial,
            support_counter_ur_only_partial=support_counter_ur_only_partial,
            support_counter_same_role_partial=support_counter_same_role_partial,
            support_counter_no_ur_same_role_partial=support_counter_no_ur_same_role_partial,
            support_counter_ur_only_same_role_partial=support_counter_ur_only_same_role_partial,
            defender_partial=defender_partial,
            defender_no_skills_partial=defender_off_partial,
        )
        # Overlay Max vs Supercharged damages from sibling metric boards after the
        # mode score is already ranked. published_dc stores one vigor per board.
        _sac_sr_store = (
            g_row.get('rankings_support_counter_support_role')
            or row.get('rankings_support_counter_support_role')
            or g_row.get('rankings_support_role')
            or row.get('rankings_support_role')
        )
        _bsp_cross_fill_dmg_from_store(out.get('pilots'), g_row.get('rankings') or row.get('rankings'))
        _bsp_cross_fill_dmg_from_store(
            out.get('pilots_no_ur'), g_row.get('rankings_no_ur') or row.get('rankings_no_ur')
        )
        _bsp_cross_fill_dmg_from_store(
            out.get('pilots_ur_only'), g_row.get('rankings_ur_only') or row.get('rankings_ur_only')
        )
        _bsp_cross_fill_dmg_from_store(
            out.get('pilots_no_shinn'), g_row.get('rankings_no_shinn') or row.get('rankings_no_shinn')
        )
        _bsp_cross_fill_dmg_from_store(
            out.get('pilots_same_role'), g_row.get('rankings_same_role') or row.get('rankings_same_role')
        )
        _bsp_cross_fill_dmg_from_store(out.get('pilots_support_role'), _sac_sr_store)
        _bsp_cross_fill_dmg_from_store(
            out.get('pilots_support_role_ur_only'),
            g_row.get('rankings_support_counter_support_role_ur_only')
            or row.get('rankings_support_counter_support_role_ur_only')
            or _sac_sr_store,
        )
        _bsp_cross_fill_dmg_from_store(
            out.get('pilots_support_role_no_ur'),
            g_row.get('rankings_support_counter_support_role_no_ur')
            or row.get('rankings_support_counter_support_role_no_ur')
            or _sac_sr_store,
        )
        for _key, _store in (
            ('pilots_support_counter', 'rankings_support_counter'),
            ('pilots_support_counter_no_ur', 'rankings_support_counter_no_ur'),
            ('pilots_support_counter_ur_only', 'rankings_support_counter_ur_only'),
            ('pilots_support_counter_same_role', 'rankings_support_counter_same_role'),
            ('pilots_support_counter_no_ur_same_role', 'rankings_support_counter_no_ur_same_role'),
            ('pilots_support_counter_ur_only_same_role', 'rankings_support_counter_ur_only_same_role'),
            ('pilots_no_active_skills', 'rankings_no_active_skills'),
            ('pilots_support_role_no_active_skills', 'rankings_no_active_skills_support_role'),
            ('pilots_support_role_ur_only_no_active_skills', 'rankings_no_active_skills_support_role_ur_only'),
            ('pilots_support_role_no_ur_no_active_skills', 'rankings_no_active_skills_support_role_no_ur'),
            ('pilots_same_role_no_active_skills', 'rankings_no_active_skills_same_role'),
        ):
            _bsp_cross_fill_dmg_from_store(
                out.get(_key), g_row.get(_store) or row.get(_store)
            )
        return out

    # Prefer published /cal BSP cache for the MAIN list (real calculator).
    # v15 rankings_no_ur / rankings_no_shinn were polluted by python-lite — reject those.
    g = _lookup_bsp_published_group(uid, lc, kwargs)
    if g:
        row_base = _group_for_def_tier(g, def_tier) if g.get('rankings_by_tier') else g
        if not row_base:
            row_base = g
        # Instant path for fresh boards. Empty skills-off / defender boards sync-enrich;
        # stale boards serve published immediately and refresh in the background.
        has_off = bool(
            ((row_base.get('rankings_no_active_skills') or {}).get(rank_mode) or {}).get('pilots')
        )
        has_def_on = bool(
            ((row_base.get('rankings_defender') or {}).get('defender') or {}).get('pilots')
        )
        has_def_off = bool(
            ((row_base.get('rankings_defender') or {}).get('defender_no_skills') or {}).get('pilots')
        )
        off_ver = int(row_base.get('skills_off_board_version') or 0)
        def_ver = int((row_base.get('rankings_defender') or {}).get('board_version') or 0)
        dc_off = str(row_base.get('skills_off_build_engine') or '') == _BSP_DC_BUILD_ENGINE
        missing_off = not has_off
        stale_off = (not dc_off) and has_off and off_ver < int(_SKILLS_OFF_BOARD_VERSION)
        is_def_role = _unit_is_defense_role(uid)
        missing_def = is_def_role and (not has_def_on or not has_def_off)
        stale_def = (
            is_def_role
            and has_def_on
            and has_def_off
            and def_ver < int(_DEFENDER_BOARD_VERSION)
        )
        refresh_off = missing_off or stale_off
        refresh_def = missing_def or stale_def
        if refresh_off or refresh_def:
            # Never block Top 10 on live defender/skills-off sim — OOM/timeouts take down the worker.
            _schedule_bsp_board_refresh(
                g, uid, lc, rank_mode=rank_mode, def_tier=def_tier,
                refresh_off=refresh_off, refresh_def=refresh_def,
            )
        if include_all_modes and isinstance(row_base.get('rankings'), dict):
            modes_out = {}
            for mode in ('super_crit', 'crit', 'normal'):
                if (row_base.get('rankings') or {}).get(mode):
                    modes_out[mode] = _payload_for_mode(row_base, mode)
            out = dict(modes_out.get(rank_mode) or _payload_for_mode(row_base, rank_mode))
            out['modes'] = modes_out
            out['rank_mode'] = rank_mode
        else:
            out = _payload_for_mode(row_base, rank_mode)
    else:
        warm = _load_bsp_unit_warm_cache(uid, lc, kwargs)
        if warm:
            out = _bsp_pilots_response(
                uid, warm, source='unit_warm_cache', def_tier=def_tier,
                rank_mode=rank_mode, lc=lc, kwargs=kwargs,
            )
        else:
            out = {
                'eligible': True,
                'unit_id': uid,
                'pilots': [],
                'pilots_no_ur': [],
                'pilots_ur_only': [],
                'pilots_no_shinn': [],
                'pilots_same_role': [],
                'pilots_support_role': [],
                'pending': True,
                'source': 'client_dc',
                'rank_mode': rank_mode,
                'def_tier': def_tier,
                'defender_note': _settings_note(def_tier),
            }
    # Published all-modes boards are ~3.5 MB each as Python objects. Warm HTTP
    # already serves the gzip body, so retaining these dicts only raises RSS
    # after a catalog of Top 10 opens. Pending / client boards stay cached.
    if str((out or {}).get('source') or '') != 'published_dc':
        _cache_put_bounded(_unit_best_pilot_api_cache, ck, out, _UNIT_BEST_PILOT_API_CACHE_MAX)
    return out


def unit_best_synergy_pilots_warm_payload(unit_id, pilots, kwargs):
    """Store client /cal results so the next BSP open is instant."""
    lc = kwargs.get('lc', 'EN')
    uid = _app().normalize_id(unit_id)
    if not unit_is_rankable(uid, lc):
        return {'ok': False, 'error': 'not_rankable'}
    pilots = list(pilots or [])
    if not pilots:
        return {'ok': False, 'error': 'empty_pilots'}
    path = save_bsp_unit_warm_cache(uid, lc, kwargs, pilots)
    ck = _unit_best_pilot_api_cache_key(uid, lc, kwargs)
    with _bounded_cache_lock:
        _unit_best_pilot_api_cache.pop(ck, None)
    return {'ok': True, 'unit_id': uid, 'path': path, 'pilot_count': len(pilots)}


def _msy_dc_candidates_cache_key(unit_id, kwargs):
    """Stable key for one unit's DC candidate list. Unused query fields stay out."""
    kwargs = kwargs or {}
    uid = _app().normalize_id(unit_id)
    roles = kwargs.get('pilot_roles')
    if isinstance(roles, str):
        roles = tuple(x.strip() for x in roles.split(',') if x.strip())
    elif roles:
        roles = tuple(roles)
    else:
        roles = ()
    exclude = []
    for pair in kwargs.get('exclude_pairs') or []:
        if isinstance(pair, (list, tuple)) and len(pair) >= 2:
            exclude.append((str(pair[0]), str(pair[1])))
    blob = {
        'uid': uid,
        'lc': kwargs.get('lc', 'EN'),
        'bsp': bool(kwargs.get('bsp')),
        'pilot_rarity': kwargs.get('pilot_rarity', 'ALL'),
        'role': kwargs.get('role') if kwargs.get('role') is not None else kwargs.get('unit_role'),
        'pilot_roles': roles,
        'exclude_pairs': tuple(sorted(exclude)),
    }
    return json.dumps(blob, sort_keys=True, default=str, separators=(',', ':'))


def _msy_dc_cand_cache_get(key):
    with _MSY_DC_CAND_LOCK:
        hit = _MSY_DC_CAND.get(key)
        if hit is None:
            return None
        _MSY_DC_CAND.move_to_end(key)
        return list(hit)


def _msy_dc_cand_cache_put(key, pilot_ids):
    with _MSY_DC_CAND_LOCK:
        _MSY_DC_CAND[key] = tuple(pilot_ids or ())
        _MSY_DC_CAND.move_to_end(key)
        while len(_MSY_DC_CAND) > _MSY_DC_CAND_MAX:
            _MSY_DC_CAND.popitem(last=False)


def dc_candidates_payload(unit_id, kwargs):
    """Pilot candidate IDs for one unit (DC prefilter)."""
    lc = kwargs.get('lc', 'EN')
    uid = _app().normalize_id(unit_id)
    ck = _msy_dc_candidates_cache_key(uid, kwargs)
    cached = _msy_dc_cand_cache_get(ck)
    if cached is not None:
        return {'unit_id': uid, 'pilot_ids': cached}
    pilot_ids = _msy_pilot_ids_from_kwargs(kwargs)
    exclude = _exclude_set_from_kwargs(kwargs)
    candidates = dc_candidate_pilots_for_unit(
        uid, pilot_ids, exclude, lc, bsp=bool(kwargs.get('bsp')),
    )
    _msy_dc_cand_cache_put(ck, candidates)
    return {'unit_id': uid, 'pilot_ids': list(candidates)}


def dc_candidates_batch_payload(unit_ids, kwargs):
    """Pilot candidates for multiple units (one round-trip)."""
    out = {}
    for raw_uid in unit_ids or []:
        uid = _app().normalize_id(raw_uid)
        if not uid:
            continue
        row = dc_candidates_payload(uid, kwargs)
        out[uid] = row.get('pilot_ids') or []
    return {'candidates': out}


def dc_page_shells_payload(unit_ids, kwargs):
    """Instant index-only rows for a page of units (Soshage-style lazy fill)."""
    lc = kwargs.get('lc', 'EN')
    rank_mode = kwargs.get('rank_mode', 'super_crit') or 'super_crit'
    def_tier = max(1, min(4, int(kwargs.get('def_tier') or 3)))
    sort_index = _ensure_msy_sort_damage_index(lc)
    groups = []
    for raw_uid in unit_ids or []:
        uid = _app().normalize_id(raw_uid)
        if not uid:
            continue
        shell = _index_shell_group_for_uid(
            uid, lc, kwargs, rank_mode, def_tier, sort_index=sort_index,
        )
        shell = dict(shell)
        shell['pending'] = True
        groups.append(shell)
    return {'groups': groups}


def dc_assemble_payload(unit_id, pairs_by_tier, kwargs, *, pairs_by_tier_no_cp=None):
    """Assemble one MSY unit group from client DC pair results."""
    lc = kwargs.get('lc', 'EN')
    pilot_ids = _msy_pilot_ids_from_kwargs(kwargs)
    exclude = _exclude_set_from_kwargs(kwargs)
    top_pilots = int(kwargs.get('top_pilots') or 10)
    rank_mode = kwargs.get('rank_mode', 'super_crit') or 'super_crit'
    def_tier = max(1, min(4, int(kwargs.get('def_tier') or 3)))
    same_role_only = bool(kwargs.get('same_role_only'))
    uid = _app().normalize_id(unit_id)
    by_tier = _dc_pairs_from_json(pairs_by_tier)
    by_tier_no_cp = _dc_pairs_from_json(pairs_by_tier_no_cp) if pairs_by_tier_no_cp else None
    if not by_tier:
        return None
    g = assemble_unit_group_from_dc(
        uid, by_tier, pilot_ids, lc, top_pilots, exclude,
        pairs_by_tier_no_cp=by_tier_no_cp,
        same_role_only=same_role_only,
        # Client /cal rows already include char_atk. Skill text is loaded later
        # by /api/meta_synergy_pilot_skills — building it here held the worker.
        attach_skills=False,
    )
    if not g:
        return None
    g = _ensure_passive_variant_for_request(g, lc, rank_mode, def_tier, kwargs)
    row = _group_for_def_tier(g, def_tier) if g.get('rankings_by_tier') else g
    if not row:
        return None
    return _normalize_group_for_mode(row, rank_mode) or row


def _msy_build_worker_init(ctx):
    """Load app once per process worker (Windows spawn-safe)."""
    os.environ.setdefault('MSY_ALLOW_PYTHON_BUILD', '1')
    import app  # noqa: F401
    global _BUILD_POOL_CTX
    _BUILD_POOL_CTX = ctx


def _msy_build_worker_unit(uid):
    ctx = _BUILD_POOL_CTX
    return _build_single_unit_group(
        uid, ctx['pilot_ids'], ctx['lc'], ctx['lb_tier'], 'super', 1,
        ctx['exclude'], ctx['top_pilots'], 'super_crit',
        def_unit_override=ctx.get('def_unit_override'),
        def_char_override=ctx.get('def_char_override'),
        def_tiers=ctx.get('def_tiers'),
        publish_build=bool(ctx.get('publish_build')),
    )


def _build_all_unit_groups(unit_ids, pilot_ids, lc, lb_tier, vigor, def_tier, exclude, top_pilots, metric, *,
                             def_unit_override=None, def_char_override=None, def_tiers=None,
                             on_progress=None, publish_build=False, use_processes=None):
    if not unit_ids:
        return []
    groups = []
    use_proc = _MSY_USE_PROCESS_BUILD if use_processes is None else bool(use_processes)
    workers = min(_MSY_BUILD_WORKERS, max(1, len(unit_ids)))
    build_kw = dict(
        pilot_ids=pilot_ids, lc=lc, lb_tier=lb_tier, exclude=exclude, top_pilots=top_pilots,
        def_unit_override=def_unit_override, def_char_override=def_char_override,
        def_tiers=def_tiers, publish_build=publish_build,
    )

    def _maybe_progress():
        if on_progress and groups:
            on_progress(list(groups))

    if use_proc and workers > 1:
        ctx = {
            'pilot_ids': list(pilot_ids),
            'lc': lc,
            'lb_tier': lb_tier,
            'exclude': set(exclude or ()),
            'top_pilots': top_pilots,
            'def_unit_override': def_unit_override,
            'def_char_override': def_char_override,
            'def_tiers': def_tiers,
            'publish_build': publish_build,
        }
        with ProcessPoolExecutor(
            max_workers=workers,
            initializer=_msy_build_worker_init,
            initargs=(ctx,),
        ) as ex:
            futs = {ex.submit(_msy_build_worker_unit, uid): uid for uid in unit_ids}
            for fut in as_completed(futs):
                try:
                    g = fut.result()
                    if g:
                        groups.append(g)
                        _maybe_progress()
                except Exception as e:
                    print(f'MSY unit build error ({futs.get(fut)}): {e}')
        _maybe_progress()
        return groups

    if workers <= 1:
        for uid in unit_ids:
            try:
                g = _build_single_unit_group(
                    uid, pilot_ids, lc, lb_tier, vigor, def_tier, exclude, top_pilots, metric,
                    def_unit_override=def_unit_override, def_char_override=def_char_override,
                    def_tiers=def_tiers, publish_build=publish_build,
                )
                if g:
                    groups.append(g)
                    _maybe_progress()
            except Exception as e:
                print(f'MSY unit build error: {e}')
        return groups
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [
            ex.submit(
                _build_single_unit_group, uid, pilot_ids, lc, lb_tier, vigor,
                def_tier, exclude, top_pilots, metric,
                def_unit_override=def_unit_override, def_char_override=def_char_override,
                def_tiers=def_tiers, publish_build=publish_build,
            )
            for uid in unit_ids
        ]
        for fut in as_completed(futs):
            try:
                g = fut.result()
                if g:
                    groups.append(g)
                    _maybe_progress()
            except Exception as e:
                print(f'MSY unit build error: {e}')
    _maybe_progress()
    return groups


def _entity_brief_unit(uid, lc, role_filter=None):
    A = _app()
    uid = A.normalize_id(uid)
    info = A.unit_info_map.get(uid) or {}
    if role_filter:
        uid = A._unit_role_filter_display_id(uid, info, role_filter)
        info = A.unit_info_map.get(uid) or info
    ri = str(info.get('rarity', '1'))
    thum = A.find_list_thumb(info.get('resource_ids', []), uid, 'images/unit_portraits')
    return {
        'id': uid,
        'name': _resolve_unit_name(uid, lc),
        'thum': thum or '',
        'rarity': A.RARITY_MAP.get(ri, 'N'),
        'rarity_id': ri,
        'rarity_icon': A.RARITY_ICON_MAP.get(ri, ''),
        'role': A.resolve_role_label(info.get('role', '0'), lc),
        'role_id': str(info.get('role', '0')),
        'role_icon': A.ROLE_ICON_MAP.get(str(info.get('role', '0')), ''),
        'is_ultimate': bool(info.get('is_ultimate', False)),
    }


_BSP_CHAR_BRIEF_CACHE = {}
_BSP_CHAR_BRIEF_CACHE_MAX = 8000


def _entity_brief_char(cid, lc):
    A = _app()
    cid = A.normalize_id(cid)
    key = (cid, lc or 'EN')
    hit = _BSP_CHAR_BRIEF_CACHE.get(key)
    if hit is not None:
        return dict(hit)
    info = A.char_info_map.get(cid) or {}
    ri = str(info.get('rarity', '1'))
    portrait = A.find_portrait(info.get('resource_ids', []), cid, 'images/portraits')
    thum = A.find_list_thumb(info.get('resource_ids', []), cid, 'images/portraits') or portrait
    brief = {
        'id': cid,
        'name': _resolve_char_name(cid, lc),
        'thum': thum or '',
        'portrait': portrait or thum or '',
        'rarity': A.RARITY_MAP.get(ri, 'N'),
        'rarity_id': ri,
        'rarity_icon': A.RARITY_ICON_MAP.get(ri, ''),
        'role': A.resolve_role_label(info.get('role', '0'), lc),
        'role_id': str(info.get('role', '0')),
        'role_icon': A.ROLE_ICON_MAP.get(str(info.get('role', '0')), ''),
    }
    if len(_BSP_CHAR_BRIEF_CACHE) >= _BSP_CHAR_BRIEF_CACHE_MAX:
        _BSP_CHAR_BRIEF_CACHE.clear()
    _BSP_CHAR_BRIEF_CACHE[key] = brief
    return dict(brief)


def _weapon_elem_label(uid, lc):
    stat_mode = _unit_stat_mode(
        (_app().unit_info_map.get(_app().normalize_id(uid)) or {}).get('rarity', '1'),
        uid=uid,
    )
    wpn = _best_ex_weapon(uid, stat_mode, lc)
    if not wpn:
        return ''
    attr = str((wpn.get('wm') or {}).get('attack_attribute', '1') or '1')
    return {'1': 'Beam', '2': 'Physical', '3': 'Special', '7': 'Special'}.get(attr, 'Mixed')


_WPN_TYPE_LABEL = {'1': 'Normal', '2': 'Active', '3': 'Map'}
_SKILL_AUTO_ACTIVE_RE = re.compile(r'(?:damage\s+dealt|造成的損傷|傷害|ダメージ)', re.I)
_AWAKEN_BOOST_SKILL_ID_RE = re.compile(r'^200170[1-5]01$')


def _msy_skill_relevant_for_sim(blob, sid='', name=''):
    """Skills that MSY damage sim auto-applies at max level (display + active flags)."""
    text = str(blob or '')
    if _SKILL_DMG_RE.search(text) or _SKILL_ATK_RE.search(text) or _SKILL_CRIT_RE.search(text):
        return True
    sid = str(sid or '').strip()
    if sid and _AWAKEN_BOOST_SKILL_ID_RE.match(sid):
        return True
    nm = str(name or '')
    if re.search(r'awaken\s+boost|覺醒值增幅|覚醒ブースト|boost\s+critical', nm, re.I):
        return True
    if re.search(r'critical\s*rate|暴擊率|暴击率|爆擊率|クリティカル率', text, re.I):
        return True
    return False


def _parse_skill_dmg_taken_down_pct(blob):
    """Sum Reduce damage taken / Damage Taken -N% from an active skill description."""
    total = 0
    for m in _DMG_TAKEN_DOWN_RE.finditer(str(blob or '')):
        g = next((x for x in m.groups() if x), None)
        if g and str(g).isdigit():
            total += int(g)
    return min(80, max(0, total))


def _msy_skill_relevant_for_defense(blob, sid='', name=''):
    """Active skills that improve inbound survivability (e.g. Force Guard)."""
    text = str(blob or '')
    nm = str(name or '')
    if _parse_skill_dmg_taken_down_pct(text) > 0:
        return True
    if re.search(r'force\s*guard|フォースガード|力場防護|防護力場', nm, re.I):
        return True
    if re.search(
        r'reduce\s+(?:own\s+)?damage\s+taken|damage\s+taken\s*[-\u2212]|'
        r'自身受到的損傷減輕|被ダメージ(?:を)?(?:軽減|減少)',
        text, re.I,
    ):
        return True
    return False


@lru_cache(maxsize=8192)
def _msy_auto_defense_skill_ids(cid, lc):
    """Max-LV active skills that grant damage-taken reduction for DEF boards."""
    stat_mode = _msy_char_stat_mode(cid)
    rows = _msy_char_skill_rows(cid, lc)
    by_base = {}
    for row in _msy_pilot_skills_visible(stat_mode, rows):
        sid = row['id']
        rsk = _msy_resolve_skill_for_mode(row, rows, stat_mode)
        name = str(rsk.get('name') or '')
        base = _msy_skill_base_name(name)
        blob = _msy_skill_blob(rsk)
        if not _msy_skill_relevant_for_defense(blob, sid, name):
            continue
        lv = _msy_skill_lv_from_name(name)
        prev = by_base.get(base)
        if not prev or lv > prev[0]:
            by_base[base] = (lv, sid)
    return {sid for _, sid in by_base.values()}


@lru_cache(maxsize=8192)
def _char_active_skill_survivability(cid, lc):
    """Damage-taken-down % + skill rows used for DEF ranking (skills-on board)."""
    A = _app()
    cid = A.normalize_id(cid)
    stat_mode = _msy_char_stat_mode(cid)
    rows = _msy_char_skill_rows(cid, lc)
    active_ids = _msy_auto_defense_skill_ids(cid, lc)
    total = 0
    skills = []
    seen_base = set()
    for row in _msy_pilot_skills_visible(stat_mode, rows):
        sid = row['id']
        if sid not in active_ids:
            continue
        rsk = _msy_resolve_skill_for_mode(row, rows, stat_mode)
        name = str(rsk.get('name') or '')
        base = _msy_skill_base_name(name)
        if base in seen_base:
            continue
        blob = _msy_skill_blob(rsk)
        pct = _parse_skill_dmg_taken_down_pct(blob)
        if pct <= 0 and not _msy_skill_relevant_for_defense(blob, sid, name):
            continue
        seen_base.add(base)
        total += pct
        details = []
        for x in (rsk.get('details') or []):
            if isinstance(x, dict):
                t = str(x.get('text') or '').strip()
            else:
                t = str(x or '').strip()
            if t:
                details.append(t)
        desc = str(rsk.get('desc') or '').strip()
        if desc and desc not in details:
            details.insert(0, desc)
        skills.append({
            'id': sid,
            'name': name,
            'icon': rsk.get('icon') or '',
            'taken_down_pct': pct,
            'level': _msy_skill_lv_from_name(name) or None,
            'desc': desc or (details[0] if details else ''),
            'details': details,
            'active': True,
        })
    return {
        'taken_down_pct': min(80, max(0, total)),
        'skills': tuple(skills),
    }


@lru_cache(maxsize=2048)
def _weapon_info_for_msy(uid, lc):
    A = _app()
    uid = A.normalize_id(uid)
    info = A.unit_info_map.get(uid) or {}
    stat_mode = _unit_stat_mode(str(info.get('rarity', '1')), info=info)
    wpn = _cached_best_ex_weapon(uid, stat_mode, lc)
    if not wpn:
        return None
    wm = wpn.get('wm') or {}
    ld = _ldc(lc)
    wid = wpn.get('wid')
    wn = ld.get('weapon_text_map', {}).get(wm.get('name_lang_id', '0'), 'Unknown')
    ai = wm.get('attribute', '0')
    attr_label = A.resolve_weapon_attribute_label(ai, ld)
    at = A.resolve_attack_attribute_types(wm.get('attack_attribute', '0'), ld)
    wt = str(wm.get('weapon_type', '1') or '1')
    attack_types = [str(x.get('label') or '').strip() for x in (at or []) if x.get('label')]
    return {
        'id': wid,
        'name': wn,
        'weapon_type': _WPN_TYPE_LABEL.get(wt, wt),
        'attribute': attr_label,
        'attack_types': attack_types,
        'power': int(wpn.get('power') or 0),
        'level': int(wpn.get('wpn_lv', 0) or 0) + 1,
    }


@lru_cache(maxsize=8192)
def _msy_auto_active_skill_ids(cid, lc):
    """Auto-enable max-LV sim-relevant skills (resolved text — SP mode uses SP skill copy)."""
    stat_mode = _msy_char_stat_mode(cid)
    rows = _msy_char_skill_rows(cid, lc)
    by_base = {}
    for row in _msy_pilot_skills_visible(stat_mode, rows):
        sid = row['id']
        rsk = _msy_resolve_skill_for_mode(row, rows, stat_mode)
        name = str(rsk.get('name') or '')
        base = _msy_skill_base_name(name)
        blob = _msy_skill_blob(rsk)
        if not _msy_skill_relevant_for_sim(blob, sid, name):
            continue
        lv = _msy_skill_lv_from_name(name)
        prev = by_base.get(base)
        if not prev or lv > prev[0]:
            by_base[base] = (lv, sid)
    return {sid for _, sid in by_base.values()}


@lru_cache(maxsize=8192)
def _msy_pilot_active_skills(cid, lc):
    stat_mode = _msy_char_stat_mode(cid)
    rows = _msy_char_skill_rows(cid, lc)
    active_ids = _msy_auto_active_skill_ids(cid, lc)
    out = []
    seen_base = set()
    for row in _msy_pilot_skills_visible(stat_mode, rows):
        sid = row['id']
        rsk = _msy_resolve_skill_for_mode(row, rows, stat_mode)
        name = str(rsk.get('name') or '')
        base = _msy_skill_base_name(name)
        blob = _msy_skill_blob(rsk)
        if not _msy_skill_relevant_for_sim(blob, sid, name):
            continue
        if base in seen_base:
            continue
        seen_base.add(base)
        details = []
        for x in (rsk.get('details') or []):
            if isinstance(x, dict):
                t = str(x.get('text') or '').strip()
            else:
                t = str(x or '').strip()
            if t:
                details.append(t)
        desc = str(rsk.get('desc') or '').strip()
        if desc and desc not in details:
            details.insert(0, desc)
        out.append({
            'id': sid,
            'name': name,
            'icon': rsk.get('icon') or '',
            'active': sid in active_ids,
            'level': _msy_skill_lv_from_name(name) or None,
            'desc': desc or (details[0] if details else ''),
            'details': details,
        })
    return out


_MSY_ALL_PILOT_ROLES = ('1', '2', '3')
_MSY_STD_DEF_TIERS = (1, 2, 3)


def _pilot_role_set_for_filters(role_filter, pilot_roles):
    """Pilot pool must match unit role filter (same as Units browse tab)."""
    if pilot_roles is not None:
        explicit = {str(r) for r in pilot_roles if str(r).strip()}
        if explicit:
            return explicit
    if role_filter is not None:
        if not role_filter:
            return set()
        return {str(r) for r in role_filter}
    return {str(r) for r in _MSY_ALL_PILOT_ROLES}


@lru_cache(maxsize=1)
def _pilot_pool_ids():
    return tuple(sorted(_app().char_list_playable_ids))


def _settings_note(def_tier, *, def_unit_override=None, def_char_override=None):
    return ''


def build_meta_synergy_rankings(
    lc='EN',
    *,
    unit_rarity='ALL',
    unit_role='ALL',
    rarity=None,
    role=None,
    series_id=None,
    source=None,
    lineage_id=None,
    lineage_op=None,
    pilot_rarity='ALL',
    pilot_roles=None,
    metric='super_crit',
    vigor='super',
    lb_tier=3,
    def_tier=1,
    def_unit_override=None,
    def_char_override=None,
    top_pilots=20,
    page=1,
    per_page=50,
    exclude_pairs=None,
    unit_q='',
):
    A = _app()
    lc = lc or A.DEFAULT_LANG
    exclude = set()
    for p in exclude_pairs or []:
        if isinstance(p, (list, tuple)) and len(p) >= 2:
            exclude.add((A.normalize_id(p[0]), A.normalize_id(p[1])))
    pilot_rarity_filter = None if not pilot_rarity or pilot_rarity.upper() == 'ALL' else pilot_rarity.upper()

    rarity_raw = (rarity if rarity is not None else unit_rarity) or ''
    if str(rarity_raw).upper() in ('ALL', ''):
        rarity_filter = None
    elif ',' in str(rarity_raw) or str(rarity_raw).upper() in ('LT', 'ULT', 'NLT', '__NONE__'):
        rarity_filter = A.parse_list_rarity_filter(str(rarity_raw))
    elif str(rarity_raw).upper() in A.RARITY_LETTERS:
        rarity_filter = A.parse_list_rarity_filter(str(rarity_raw).upper())
    else:
        rarity_filter = None

    role_raw = role if role is not None else unit_role
    if role_raw is None or str(role_raw).upper() in ('ALL', ''):
        role_filter = None
    else:
        role_filter = A.parse_list_role_filter(str(role_raw))

    pilot_role_set = _pilot_role_set_for_filters(role_filter, pilot_roles)

    series_filter = A.parse_list_series_filter(series_id or '')
    source_filter = A.parse_list_source_filter(source or '')
    lineage_filter = A.parse_list_lineage_filter(lineage_id or '')
    lineage_combine = A.normalize_filter_combine_op(lineage_op or 'and', 'and')

    unit_rows = []
    for uid in sorted(A.unit_list_playable_ids):
        info = A.unit_info_map.get(uid)
        if not info:
            continue
        ri = str(info.get('rarity', '1'))
        role_id = str(info.get('role', '0'))
        if role_filter is not None:
            if not role_filter:
                continue
            if not A.unit_matches_role_filter(uid, info, role_filter):
                continue
        if rarity_filter is not None:
            if not rarity_filter:
                continue
            letter = A.RARITY_MAP.get(ri, 'N')
            lim = uid in A.LIMITED_TIME_UNIT_IDS
            if not A.row_matches_rarity_filter(
                rarity_filter, letter, lim, bool(info.get('is_ultimate', False)),
            ):
                continue
        acq_route = str(info.get('acquisition_route', '0'))
        if source_filter is not None:
            if not A.entity_matches_source_category(acq_route, role_id, source_filter):
                continue
        if series_filter is not None:
            if not A.entity_matches_series(_unit_series_set_id(uid, info), series_filter, lc):
                continue
        if lineage_filter is not None:
            if not A.entity_matches_lineage(A.unit_lin_map, uid, lineage_filter, lineage_combine):
                continue
        if not _cached_best_ex_weapon(uid, _unit_stat_mode(ri, info=info, uid=uid), lc):
            continue
        unit_rows.append(uid)

    pilot_ids = []
    for cid in _pilot_pool_ids():
        info = A.char_info_map.get(cid) or {}
        ri = str(info.get('rarity', '1'))
        role = str(info.get('role', '0'))
        if role not in pilot_role_set:
            continue
        if pilot_rarity_filter and A.RARITY_MAP.get(ri, 'N') != pilot_rarity_filter:
            continue
        pilot_ids.append(cid)

    sim_units = unit_rows
    if len(unit_rows) > _PREFILTER_THRESHOLD:
        sim_units = _prefilter_unit_ids(
            unit_rows, pilot_ids, lc, lb_tier, vigor, def_tier, exclude,
            def_unit_override=def_unit_override, def_char_override=def_char_override,
        )

    use_multi_tier = (
        not def_unit_override
        and not def_char_override
    )
    def_tiers = _MSY_STD_DEF_TIERS if use_multi_tier else None

    groups = _build_all_unit_groups(
        sim_units, pilot_ids, lc, lb_tier, vigor, def_tier, exclude, top_pilots, metric,
        def_unit_override=def_unit_override, def_char_override=def_char_override,
        def_tiers=def_tiers,
    )

    dt = max(1, min(4, int(def_tier or 1)))
    display_groups = groups
    if use_multi_tier:
        display_groups = [_group_for_def_tier(g, dt) for g in groups]
        display_groups = [g for g in display_groups if g]

    display_groups.sort(
        key=lambda g: (
            -((g.get('rankings') or {}).get('super_crit', {}).get('max_damage', g.get('max_damage', 0))),
            (g.get('unit') or {}).get('name', '').lower(),
        ),
    )
    total = len(display_groups)
    page = max(1, int(page or 1))
    per_page = max(1, min(100, int(per_page or 50)))
    start = (page - 1) * per_page
    page_groups = display_groups[start:start + per_page]
    total_pages = max(1, (total + per_page - 1) // per_page)

    return {
        'groups': page_groups,
        'all_groups': groups if use_multi_tier else display_groups,
        'total': total,
        'total_pilot_candidates': len(pilot_ids),
        'page': page,
        'per_page': per_page,
        'total_pages': total_pages,
        'metric': metric,
        'vigor': vigor,
        'def_tier': dt,
        'defender_tiers': defender_tiers_public(),
        'settings': {
            'unit_rarity': rarity_raw,
            'unit_role': role_raw,
            'series_id': series_id or '',
            'source': source or '',
            'lineage_id': lineage_id or '',
            'lineage_op': lineage_op or '',
            'pilot_rarity': pilot_rarity,
            'pilot_roles': list(pilot_role_set),
            'same_role_only': False,
            'lb_tier': lb_tier,
            'def_tier': dt,
            'def_unit_override': def_unit_override,
            'def_char_override': def_char_override,
            'defender_note': _settings_note(
                dt, def_unit_override=def_unit_override, def_char_override=def_char_override,
            ),
        },
    }


def _group_for_def_tier(g, def_tier):
    """Expand a multi-tier group blob into a single-tier view for sorting/display."""
    if not g:
        return None
    dt = int(def_tier or 1)
    rbt = g.get('rankings_by_tier')
    if not rbt:
        return g
    rankings = rbt.get(dt) or rbt.get(str(dt))
    if not rankings:
        return None
    rnub = (g.get('rankings_no_ur_by_tier') or {}).get(dt) or (g.get('rankings_no_ur_by_tier') or {}).get(str(dt))
    rnsh = (g.get('rankings_no_shinn_by_tier') or {}).get(dt) or (g.get('rankings_no_shinn_by_tier') or {}).get(str(dt))
    rngc = (g.get('rankings_no_gc_by_tier') or {}).get(dt) or (g.get('rankings_no_gc_by_tier') or {}).get(str(dt))
    rncp = (g.get('rankings_no_cp_by_tier') or {}).get(dt) or (g.get('rankings_no_cp_by_tier') or {}).get(str(dt))
    rnpep = (g.get('rankings_no_pep_by_tier') or {}).get(dt) or (g.get('rankings_no_pep_by_tier') or {}).get(str(dt))
    rncp_pep = (g.get('rankings_no_cp_pep_by_tier') or {}).get(dt) or (g.get('rankings_no_cp_pep_by_tier') or {}).get(str(dt))
    primary = rankings.get('super_crit') or rankings.get('crit') or rankings.get('normal')
    if not primary:
        return None
    return {
        'unit': g.get('unit'),
        'weapon_elems': g.get('weapon_elems'),
        'weapon_info': g.get('weapon_info'),
        'rankings': rankings,
        'rankings_no_ur': rnub or rankings,
        'rankings_no_shinn': rnsh or g.get('rankings_no_shinn') or rankings,
        'rankings_no_gc': rngc or g.get('rankings_no_gc') or rankings,
        'rankings_no_cp': rncp or g.get('rankings_no_cp') or rankings,
        'rankings_no_pep': rnpep or g.get('rankings_no_pep') or rankings,
        'rankings_no_cp_pep': rncp_pep or g.get('rankings_no_cp_pep') or rankings,
        'max_damage': primary.get('max_damage', 0),
        'metric': g.get('metric'),
        'pilots': primary.get('pilots') or [],
        'is_sd': g.get('is_sd', False),
        'bundled_pilot_id': g.get('bundled_pilot_id'),
    }


def _expand_unit_search_query(q):
    s = (q or '').strip()
    if not s:
        return ''
    import re
    s = re.sub(r'\bdevil\s+gundam\b', 'dark gundam', s, flags=re.I)
    s = re.sub(r'\bfatb\b', 'full armor gundam thunderbolt', s, flags=re.I)
    s = re.sub(r'\bsf\b', 'strike freedom', s, flags=re.I)
    s = re.sub(r'\bij\b', 'infinite justice', s, flags=re.I)
    s = re.sub(r'\bgod\b', 'burning gundam', s, flags=re.I)
    return s.strip()


def _unit_matches_q(uid, info, unit_q, lc):
    sq = _expand_unit_search_query(unit_q).lower()
    if not sq:
        return True
    A = _app()
    uid = A.normalize_id(uid)
    ld = _ldc(lc)
    lid = ld.get('unit_id_map', {}).get(uid, '')
    name = ld.get('unit_text_map', {}).get(lid, '') if lid else ''
    if not name:
        name = f'Unknown ({uid})'
    ser_list = A.resolve_series(_unit_series_set_id(uid, info), lc)
    ser_names_lower = A.series_names_lower_for_search(ser_list)
    alias_h = ' '.join(A.series_alias_tokens_for_haystack(ser_list))
    ss = (
        f'{name} {uid} '
        + ' '.join([t['name'] for t in A.resolve_tags(A.unit_lin_map, uid, lc, 'unit')])
        + ' '
        + ' '.join([s['name'] for s in ser_list])
        + ' '
        + alias_h
    ).strip()
    extra = getattr(A, 'UNIT_SEARCH_HAYSTACK_EXTRA_BY_ID', {}).get(uid, '')
    ss = (ss + extra).strip().lower()
    return A.search_row_matches_query(
        sq, ss, ser_names_lower, ser_list, entity_id=uid, primary=True,
    )


def _filter_groups_by_unit_q(groups, unit_q, lc):
    if not (unit_q or '').strip():
        return groups
    out = []
    for g in groups:
        u = g.get('unit') or {}
        uid = u.get('id')
        info = _app().unit_info_map.get(_app().normalize_id(uid)) if uid else None
        if uid and info and _unit_matches_q(uid, info, unit_q, lc):
            out.append(g)
    return out


def _browse_request_active(browse, unit_q):
    """Browse filters only — text search (unit_q) filters the master cache in memory."""
    return any(
        browse.get(k) is not None
        for k in ('role_filter', 'rarity_filter', 'series_filter', 'source_filter', 'lineage_filter')
    )


def _msy_rankable_unit_ids(lc='EN'):
    """Playable units with a sim-eligible weapon (non-map, max power)."""
    A = _app()
    lc = lc or A.DEFAULT_LANG
    with _MSY_RANKABLE_IDS_LOCK:
        hit = _MSY_RANKABLE_IDS.get(lc)
        if hit is not None:
            return list(hit)
    out = []
    n = 0
    for uid in sorted(A.unit_list_playable_ids):
        n += 1
        if n % 8 == 0:
            time.sleep(0)
        info = A.unit_info_map.get(uid)
        if not info:
            continue
        stat_mode = _unit_stat_mode(str(info.get('rarity', '1')), info=info)
        if _cached_best_ex_weapon(uid, stat_mode, lc):
            out.append(uid)
    with _MSY_RANKABLE_IDS_LOCK:
        _MSY_RANKABLE_IDS[lc] = tuple(out)
    return list(out)


def _bsp_cached_unit_ids_from_groups(groups):
    A = _app()
    out = set()
    for g in groups or []:
        uid = A.normalize_id((g.get('unit') or {}).get('id'))
        if uid:
            out.add(uid)
    return out


def _bsp_cached_unit_ids_from_disk(disk):
    """Unit ids from a sharded stub or a full keep_groups payload."""
    if not disk:
        return set()
    uids = disk.get('unit_ids') or []
    if uids:
        A = _app()
        return {A.normalize_id(u) for u in uids if A.normalize_id(u)}
    return _bsp_cached_unit_ids_from_groups(disk.get('groups') or [])


def _bsp_incremental_rebuild_unit_ids(lc='EN', *, existing_groups=None, top_n=None):
    """Units to rebuild on formula/criteria updates (v16+).

    Scope:
      - top ``top_n`` (default 250) by published sort-damage / cache peak
      - plus any rankable units not yet present in the published BSP cache
        (newly added units going forward)

    Long-tail units keep their last cached ranking until they enter top-N
    or are rebuilt explicitly.
    """
    A = _app()
    lc = lc or A.DEFAULT_LANG
    top_n = int(top_n if top_n is not None else _BSP_INCREMENTAL_TOP_N)
    top_n = max(1, top_n)
    rankable = [_app().normalize_id(u) for u in _msy_rankable_unit_ids(lc)]
    cached = _bsp_cached_unit_ids_from_groups(existing_groups)
    sort_index = _ensure_msy_sort_damage_index(lc, existing_groups) or {}

    scored = []
    for uid in rankable:
        uid = A.normalize_id(uid)
        sc = 0
        if isinstance(sort_index, dict):
            sc = int(sort_index.get(uid) or 0)
        scored.append((sc, uid))
    scored.sort(key=lambda x: (-x[0], x[1]))
    top_ids = {uid for _, uid in scored[:top_n]}
    new_ids = {uid for uid in rankable if uid not in cached}
    selected = [uid for uid in rankable if uid in top_ids or uid in new_ids]
    return selected, {
        'top_n': top_n,
        'top_count': len(top_ids),
        'new_count': len(new_ids - top_ids),
        'selected_count': len(selected),
        'rankable_count': len(rankable),
        'cached_count': len(cached),
    }


def _msy_default_master_unit_ids(lc='EN'):
    """Default bundled master cache: units whose best weapon is an active skill (EX meta pool)."""
    A = _app()
    lc = lc or A.DEFAULT_LANG
    out = []
    for uid in _msy_rankable_unit_ids(lc):
        info = A.unit_info_map.get(uid) or {}
        stat_mode = _unit_stat_mode(str(info.get('rarity', '1')), info=info)
        wpn = _cached_best_ex_weapon(uid, stat_mode, lc)
        if wpn and str(wpn.get('weapon_type', '1') or '1') == '2':
            out.append(uid)
    return out


def _filtered_rankable_unit_ids(lc, browse, unit_q=''):
    ids = []
    for uid in _msy_rankable_unit_ids(lc):
        info = _app().unit_info_map.get(uid)
        if not info:
            continue
        if not _unit_passes_browse_filters(uid, info, lc, browse):
            continue
        if not _unit_matches_q(uid, info, unit_q, lc):
            continue
        ids.append(uid)
    return ids


def _exclude_set_from_kwargs(kwargs):
    exclude = set()
    for p in kwargs.get('exclude_pairs') or []:
        if isinstance(p, (list, tuple)) and len(p) >= 2:
            exclude.add((_app().normalize_id(p[0]), _app().normalize_id(p[1])))
    return exclude


def _cheap_unit_peak_score(uid, lc, kwargs):
    """Fast unit sort key for filtered browse (weapon power × unit ATK)."""
    A = _app()
    uid = A.normalize_id(uid)
    lc = lc or A.DEFAULT_LANG
    with _MSY_CHEAP_PEAK_LOCK:
        bucket = _MSY_CHEAP_PEAK.get(lc)
        if bucket is not None and uid in bucket:
            return bucket[uid]
    info = A.unit_info_map.get(uid) or {}
    stat_mode = _unit_stat_mode(str(info.get('rarity', '1')), info=info)
    wpn = _cached_best_ex_weapon(uid, stat_mode, lc)
    if not wpn:
        score = 0
    else:
        block = A._unit_max_lb_stat_block(uid, info, A.unit_stat_map.get(uid, {}), _ldc(lc))
        if not block:
            score = 0
        else:
            fs = A._unit_lb_row_to_api(block, stat_mode, True)
            unit_atk = float(fs.get('ATK', 0) or 0)
            score = unit_atk * float(wpn.get('power') or 0)
    with _MSY_CHEAP_PEAK_LOCK:
        bucket = _MSY_CHEAP_PEAK.get(lc)
        if bucket is None:
            bucket = {}
            _MSY_CHEAP_PEAK[lc] = bucket
        bucket[uid] = score
    return score


def _unit_browse_sort_damage(g, rank_mode, def_tier=None):
    """Peak damage for a unit group in the active rank mode (for browse ordering)."""
    if not g:
        return 0
    row = g
    if def_tier and g.get('rankings_by_tier'):
        row = _group_for_def_tier(g, def_tier) or g
    rk = row.get('rankings') or {}
    block = rk.get(rank_mode) or rk.get('super_crit') or rk.get('crit') or rk.get('normal') or {}
    return block.get('max_damage') or row.get('max_damage') or 0


_CHEAP_SCORE_TO_DAMAGE = 480.0
_MSY_ORDER_PREBUILD_LIMIT = 0


def _msy_sort_index_path(lc):
    return os.path.join(_msy_app_root(), 'data', 'published', f'msy_sort_index_{lc or "EN"}.json.gz')


def _load_msy_sort_index_from_disk(lc):
    path = _msy_sort_index_path(lc)
    if not os.path.isfile(path):
        return None
    try:
        with gzip.open(path, 'rt', encoding='utf-8') as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return None
        A = _app()
        return {A.normalize_id(k): int(v or 0) for k, v in data.items()}
    except Exception as e:
        print(f'MSY sort index load failed ({path}): {e}')
        return None


def _build_msy_sort_damage_index(lc, master_groups=None):
    """Precompute per-unit browse sort keys (sim peak when cached, else weapon×ATK proxy)."""
    A = _app()
    lc = lc or A.DEFAULT_LANG
    idx = {}
    for g in master_groups or []:
        uid = A.normalize_id((g.get('unit') or {}).get('id'))
        if not uid:
            continue
        dm = _unit_browse_sort_damage(g, 'super_crit', None) or g.get('max_damage') or 0
        if dm:
            idx[uid] = int(dm)
    for uid in _msy_rankable_unit_ids(lc):
        uid = A.normalize_id(uid)
        if uid in idx:
            continue
        idx[uid] = int(_cheap_unit_peak_score(uid, lc, {}) / _CHEAP_SCORE_TO_DAMAGE)
    return idx


def _ensure_msy_sort_damage_index(lc='EN', master_groups=None):
    lc = lc or 'EN'
    with _MSY_SORT_DAMAGE_INDEX_LOCK:
        cached = _MSY_SORT_DAMAGE_INDEX.get(lc)
        if cached is not None:
            return cached
    disk = _load_msy_sort_index_from_disk(lc)
    if disk is not None:
        with _MSY_SORT_DAMAGE_INDEX_LOCK:
            _MSY_SORT_DAMAGE_INDEX[lc] = disk
            return disk
    idx = _build_msy_sort_damage_index(lc, master_groups)
    with _MSY_SORT_DAMAGE_INDEX_LOCK:
        _MSY_SORT_DAMAGE_INDEX[lc] = idx
        return idx


def save_published_sort_index(lc='EN', master_groups=None):
    """Write browse sort index for instant filtered MSY browse (no per-request scoring)."""
    lc = lc or 'EN'
    idx = _build_msy_sort_damage_index(lc, master_groups)
    path = _msy_sort_index_path(lc)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with gzip.open(path, 'wt', encoding='utf-8') as f:
        json.dump(idx, f, separators=(',', ':'))
    with _MSY_SORT_DAMAGE_INDEX_LOCK:
        _MSY_SORT_DAMAGE_INDEX[lc] = idx
    return path


def _estimate_uncached_unit_damage(uid, lc, kwargs, *, sort_index=None):
    """Rough super-crit peak proxy for units not yet in the master cache."""
    if sort_index is None:
        sort_index = _ensure_msy_sort_damage_index(lc)
    return sort_index.get(_app().normalize_id(uid), 0)


def _ordered_unit_ids_for_browse(unit_ids, master_groups, lc, kwargs, rank_mode, def_tier=None,
                                   *, browse=None, unit_q=''):
    A = _app()
    same_role_only = _same_role_only_from_kwargs(kwargs)
    by_uid = {}
    for g in master_groups or []:
        uid = A.normalize_id((g.get('unit') or {}).get('id'))
        if uid:
            by_uid[uid] = g

    browse_active = _browse_filters_active(browse or {}, unit_q)
    sort_index = _ensure_msy_sort_damage_index(lc, master_groups) if browse_active else None

    if not browse_active:
        cached_scored = []
        uncached_ids = []
        for uid in unit_ids:
            uid = A.normalize_id(uid)
            g = by_uid.get(uid)
            if g:
                cached_scored.append((_unit_browse_sort_damage(g, rank_mode, def_tier), uid))
            else:
                uncached_ids.append(uid)
        cached_scored.sort(key=lambda x: (-x[0], x[1]))
        return [uid for _, uid in cached_scored] + uncached_ids

    scored = []
    for uid in unit_ids:
        uid = A.normalize_id(uid)
        g = by_uid.get(uid)
        if g:
            sc = _unit_browse_sort_damage(g, rank_mode, def_tier)
        else:
            sc = sort_index.get(uid, 0)
        scored.append((sc, uid))
    scored.sort(key=lambda x: (-x[0], x[1]))
    return [uid for _, uid in scored]


def _browse_filters_active(browse, unit_q=''):
    if (unit_q or '').strip():
        return True
    for k in ('role_filter', 'rarity_filter', 'series_filter', 'source_filter', 'lineage_filter'):
        if browse.get(k) is not None:
            return True
    return False


def _resolve_groups_for_unit_ids(unit_ids, master_groups, lc, kwargs, *, browse_fast=False, def_tier=3,
                                   max_build=None, page_build_lite=False, build_budget_sec=None,
                                   rank_mode='super_crit', unit_q=''):
    A = _app()
    same_role_only = _same_role_only_from_kwargs(kwargs)
    browse = _parse_browse_filters(kwargs, lc)
    browse_active = _browse_filters_active(browse, unit_q)
    by_uid = {}
    for g in master_groups or []:
        uid = A.normalize_id((g.get('unit') or {}).get('id'))
        if uid:
            by_uid[uid] = g
    out = []
    to_build = []
    for uid in unit_ids:
        uid = A.normalize_id(uid)
        cached = by_uid.get(uid)
        if _is_ready_cached_group(cached):
            out.append(cached)
        else:
            to_build.append(uid)
    if to_build:
        if not _msy_page_build_allowed():
            build_cap = 0
        elif max_build is None:
            build_cap = _MSY_PAGE_BUILD_LIMIT
        else:
            build_cap = min(_MSY_PAGE_BUILD_LIMIT, max(0, int(max_build)))
        if build_cap > 0:
            to_build = to_build[:build_cap]
            exclude = _exclude_set_from_kwargs(kwargs)
            top_p = int(kwargs.get('top_pilots', 10) or 10)
            dt = max(1, min(4, int(kwargs.get('def_tier', def_tier) or def_tier)))
            budget = build_budget_sec if build_budget_sec is not None else _MSY_PAGE_BUILD_BUDGET_SEC
            deadline = time.monotonic() + budget
            pilot_ids = list(_pilot_pool_ids())
            lb = int(kwargs.get('lb_tier', 3) or 3)
            du = kwargs.get('def_unit_override')
            dc = kwargs.get('def_char_override')
            tiers = None if browse_fast else _MSY_STD_DEF_TIERS
            built = []
            workers = min(_MSY_BUILD_WORKERS, max(1, len(to_build)))

            def _build_one(uid):
                return _build_single_unit_group(
                    uid, pilot_ids, lc, lb, 'super', dt, exclude, top_p, 'super_crit',
                    def_unit_override=du, def_char_override=dc, def_tiers=tiers, lite=page_build_lite,
                    rank_mode=rank_mode, same_role_only=same_role_only, browse_fast=browse_fast,
                )

            if workers <= 1:
                for uid in to_build:
                    if time.monotonic() >= deadline:
                        break
                    try:
                        g = _build_one(uid)
                        if g:
                            built.append(g)
                    except Exception as e:
                        print(f'MSY page build error ({uid}): {e}')
            else:
                ex = ThreadPoolExecutor(max_workers=workers)
                try:
                    futs = {ex.submit(_build_one, uid): uid for uid in to_build}
                    for fut in as_completed(futs):
                        if time.monotonic() >= deadline:
                            break
                        uid = futs[fut]
                        try:
                            g = fut.result(timeout=max(0.05, deadline - time.monotonic()))
                            if g:
                                built.append(g)
                        except Exception as e:
                            print(f'MSY page build error ({uid}): {e}')
                finally:
                    ex.shutdown(wait=False, cancel_futures=True)
            out.extend(built)
    # Preserve caller page order; prefer freshly simmed rows over cache/preview.
    def _group_rank(g):
        if g.get('cross_role_built'):
            return 3
        if not g.get('pilot_preview') and not g.get('pending'):
            return 2
        if g.get('pilot_preview'):
            return 1
        return 0

    out_by_uid = {}
    for g in out:
        uid = A.normalize_id((g.get('unit') or {}).get('id'))
        if not uid:
            continue
        prev = out_by_uid.get(uid)
        if not prev or _group_rank(g) > _group_rank(prev):
            out_by_uid[uid] = g
    return [out_by_uid[uid] for uid in unit_ids if uid in out_by_uid]


def _parse_browse_filters(kwargs, lc):
    """Parse unit browse filter kwargs (same semantics as /api/units)."""
    A = _app()
    rarity_raw = kwargs.get('rarity') or kwargs.get('unit_rarity') or ''
    if str(rarity_raw).upper() in ('ALL', ''):
        rarity_filter = None
    elif ',' in str(rarity_raw) or str(rarity_raw).upper() in ('LT', 'ULT', 'NLT', '__NONE__'):
        rarity_filter = A.parse_list_rarity_filter(str(rarity_raw))
    elif str(rarity_raw).upper() in A.RARITY_LETTERS:
        rarity_filter = A.parse_list_rarity_filter(str(rarity_raw).upper())
    else:
        rarity_filter = None

    role_raw = kwargs.get('role') if kwargs.get('role') is not None else kwargs.get('unit_role')
    if role_raw is None or str(role_raw).upper() in ('ALL', ''):
        role_filter = None
    else:
        role_filter = A.parse_list_role_filter(str(role_raw))

    return {
        'role_filter': role_filter,
        'rarity_filter': rarity_filter,
        'series_filter': A.parse_list_series_filter(kwargs.get('series_id') or ''),
        'series_combine': A.normalize_filter_combine_op(kwargs.get('series_op') or 'or', 'or'),
        'source_filter': A.parse_list_source_filter(kwargs.get('source') or ''),
        'lineage_filter': A.parse_list_lineage_filter(kwargs.get('lineage_id') or ''),
        'lineage_combine': A.normalize_filter_combine_op(kwargs.get('lineage_op') or 'and', 'and'),
    }


def _unit_passes_browse_filters(uid, info, lc, filters):
    A = _app()
    uid = A.normalize_id(uid)
    ri = str(info.get('rarity', '1'))
    role_id = str(info.get('role', '0'))
    role_filter = filters.get('role_filter')
    if role_filter is not None:
        if not role_filter:
            return False
        if not A.unit_matches_role_filter(uid, info, role_filter):
            return False
    rarity_filter = filters.get('rarity_filter')
    if rarity_filter is not None:
        if not rarity_filter:
            return False
        letter = A.RARITY_MAP.get(ri, 'N')
        lim = uid in A.LIMITED_TIME_UNIT_IDS
        if not A.row_matches_rarity_filter(
            rarity_filter, letter, lim, bool(info.get('is_ultimate', False)),
        ):
            return False
    source_filter = filters.get('source_filter')
    if source_filter is not None:
        acq_route = str(info.get('acquisition_route', '0'))
        if not A.entity_matches_source_category(acq_route, role_id, source_filter):
            return False
    series_filter = filters.get('series_filter')
    if series_filter is not None:
        if not A.entity_matches_series(
            _unit_series_set_id(uid, info), series_filter, lc,
            filters.get('series_combine', 'or'),
        ):
            return False
    lineage_filter = filters.get('lineage_filter')
    if lineage_filter is not None:
        if not A.entity_matches_lineage(
            A.unit_lin_map, uid, lineage_filter, filters.get('lineage_combine', 'and'),
        ):
            return False
    return True


def _filter_master_groups(groups, lc, filters):
    A = _app()
    if not filters or not any(
        filters.get(k) is not None
        for k in ('role_filter', 'rarity_filter', 'series_filter', 'source_filter', 'lineage_filter')
    ):
        return list(groups or [])
    out = []
    for g in groups or []:
        uid = A.normalize_id((g.get('unit') or {}).get('id'))
        info = A.unit_info_map.get(uid)
        if not info:
            continue
        if _unit_passes_browse_filters(uid, info, lc, filters):
            out.append(g)
    return out


def _master_cache_key(lc, kwargs):
    return (
        '_v14_dc_master',
        lc or 'EN',
        int(kwargs.get('lb_tier', 3) or 3),
        int(kwargs.get('top_pilots', 10) or 10),
        kwargs.get('def_unit_override'),
        kwargs.get('def_char_override'),
    )


def _browse_payload_cache_key(lc, rank_mode, page, per_page, unit_q, def_tier, kwargs, summary_only):
    return (
        lc or 'EN',
        rank_mode or 'super_crit',
        int(page or 1),
        int(per_page or 10),
        (unit_q or '').strip().lower(),
        int(def_tier or 3),
        bool(summary_only),
        bool(_passive_cp_on_from_kwargs(kwargs)),
        bool(_passive_pep_on_from_kwargs(kwargs)),
        kwargs.get('rarity') or kwargs.get('unit_rarity') or '',
        kwargs.get('role') or kwargs.get('unit_role') or '',
        kwargs.get('series_id') or '',
        kwargs.get('series_op') or '',
        kwargs.get('source') or '',
        kwargs.get('lineage_id') or '',
        kwargs.get('lineage_op') or '',
        int(kwargs.get('lb_tier', 3) or 3),
        int(kwargs.get('top_pilots', 10) or 10),
        bool(_same_role_only_from_kwargs(kwargs)),
    )


def _get_browse_payload_cache(key):
    if not key:
        return None
    entry = _rankings_browse_payload_cache.get(key)
    if not entry:
        return None
    if time.monotonic() - entry['ts'] > _MSY_BROWSE_PAYLOAD_CACHE_TTL:
        _rankings_browse_payload_cache.pop(key, None)
        return None
    return entry['payload']


def _group_quality_rank(g):
    """Higher = better cached row (prefer full sim over preview/pending)."""
    if not g:
        return -1
    if g.get('cross_role_built'):
        return 3
    if not g.get('pilot_preview') and not g.get('pending'):
        return 2
    if g.get('pilot_preview'):
        return 1
    return 0


def _group_has_ranked_pilots(g, rank_mode='super_crit'):
    """True when a group carries a real top-pilot ranking block."""
    if not g or g.get('pending') or g.get('pilot_preview'):
        return False
    rm = rank_mode or 'super_crit'
    for key in (rm, 'super_crit', 'crit', 'normal'):
        block = (g.get('rankings') or {}).get(key)
        if block and (block.get('pilots') or []):
            return True
    return bool(g.get('pilots'))


def _set_browse_payload_cache(key, payload):
    if not key or not payload:
        return
    if payload.get('warming') or payload.get('partial'):
        return
    if payload.get('cache_incomplete'):
        return
    if not payload.get('groups'):
        return
    if any((g or {}).get('pending') or (g or {}).get('pilot_preview') or (g or {}).get('index_only') for g in payload.get('groups') or []):
        return
    _rankings_browse_payload_cache[key] = {'ts': time.monotonic(), 'payload': payload}
    if len(_rankings_browse_payload_cache) > 48:
        oldest = min(
            _rankings_browse_payload_cache,
            key=lambda k: _rankings_browse_payload_cache[k]['ts'],
        )
        _rankings_browse_payload_cache.pop(oldest, None)


def build_meta_synergy_master(lc='EN', *, lb_tier=3, top_pilots=20, exclude_pairs=None,
                            def_unit_override=None, def_char_override=None, on_progress=None,
                            unit_ids=None, publish_build=False, use_processes=None):
    """One-time full rankings build (all units, all roles). Filters applied afterward."""
    A = _app()
    lc = lc or A.DEFAULT_LANG
    exclude = set()
    for p in exclude_pairs or []:
        if isinstance(p, (list, tuple)) and len(p) >= 2:
            exclude.add((A.normalize_id(p[0]), A.normalize_id(p[1])))

    pilot_ids = list(_pilot_pool_ids())
    if unit_ids is None:
        unit_ids = _msy_rankable_unit_ids(lc)

    use_multi_tier = not def_unit_override and not def_char_override
    def_tiers = _MSY_STD_DEF_TIERS if use_multi_tier else None
    groups = _build_all_unit_groups(
        unit_ids, pilot_ids, lc, lb_tier, 'super', 1, exclude, top_pilots, 'super_crit',
        def_unit_override=def_unit_override, def_char_override=def_char_override,
        def_tiers=def_tiers, on_progress=on_progress,
        publish_build=publish_build, use_processes=use_processes,
    )
    return {
        'groups': groups,
        'total_pilot_candidates': len(pilot_ids),
    }


def _store_partial_master(cache_key, groups, total_pilot_candidates=0):
    if not groups:
        return
    with _rankings_build_lock:
        _rankings_result_cache[cache_key] = {
            'groups': groups,
            'total_pilot_candidates': total_pilot_candidates,
            'partial': True,
        }


def _rankings_cache_key(lc, def_tier, kwargs):
    return _master_cache_key(lc, kwargs)


def _sort_groups_by_mode(groups, rank_mode):
    rank_mode = rank_mode or 'super_crit'

    def _key(g):
        block = (g.get('rankings') or {}).get(rank_mode) or {}
        md = block.get('max_damage', 0) or g.get('max_damage', 0) or 0
        return (-md, ((g.get('unit') or {}).get('name') or '').lower())

    return sorted(groups, key=_key)


def _enrich_pilot_row(pilot, lc):
    if not pilot or pilot.get('active_skills'):
        return pilot
    cid = _app().normalize_id((pilot.get('char') or {}).get('id'))
    if not cid:
        return pilot
    row = dict(pilot)
    row['active_skills'] = _msy_pilot_active_skills(cid, lc)
    return row


def _enrich_rankings_pilots(rankings, lc):
    if not isinstance(rankings, dict):
        return rankings
    out = {}
    for mode, block in rankings.items():
        if not isinstance(block, dict):
            out[mode] = block
            continue
        pilots = block.get('pilots') or []
        if pilots and not pilots[0].get('active_skills'):
            block = dict(block)
            block['pilots'] = [_enrich_pilot_row(p, lc) for p in pilots]
        out[mode] = block
    return out


def _copy_pilot_skills_from_main(main_rankings, variant_rankings):
    """Reuse resolved active_skills from main rankings for CP-off variants."""
    if not isinstance(main_rankings, dict) or not isinstance(variant_rankings, dict):
        return variant_rankings
    skill_by_cid = {}
    for block in main_rankings.values():
        for pilot in (block or {}).get('pilots') or []:
            cid = _app().normalize_id((pilot.get('char') or {}).get('id'))
            if cid and pilot.get('active_skills'):
                skill_by_cid[cid] = pilot['active_skills']
    if not skill_by_cid:
        return variant_rankings
    out = {}
    for mode, block in variant_rankings.items():
        if not isinstance(block, dict):
            out[mode] = block
            continue
        pilots = block.get('pilots') or []
        if pilots and not pilots[0].get('active_skills'):
            block = dict(block)
            patched = []
            for pilot in pilots:
                row = dict(pilot)
                cid = _app().normalize_id((row.get('char') or {}).get('id'))
                if cid in skill_by_cid:
                    row['active_skills'] = skill_by_cid[cid]
                patched.append(row)
            block['pilots'] = patched
        out[mode] = block
    return out


def _slim_rankings_for_mode(rankings, rank_mode):
    if not isinstance(rankings, dict) or not rank_mode:
        return rankings
    block = rankings.get(rank_mode)
    return {rank_mode: block} if block else {}


def _ensure_group_enriched(g, lc, rank_mode='super_crit', include_skills=True):
    """Backfill weapon/subtitle and (optionally) pilot skills once per cached unit group (per rank mode)."""
    if not g:
        return g
    rank_mode = rank_mode or 'super_crit'
    done_modes = g.get('_msy_enriched_rm')
    if not isinstance(done_modes, dict):
        done_modes = {}
        g['_msy_enriched_rm'] = done_modes
    block = (g.get('rankings') or {}).get(rank_mode) or {}
    pilots = block.get('pilots') or []
    if rank_mode in done_modes and g.get('weapon_info'):
        if not include_skills or not pilots or pilots[0].get('active_skills'):
            return g
    uid = _app().normalize_id((g.get('unit') or {}).get('id'))
    if uid and not g.get('weapon_info'):
        wi = _weapon_info_for_msy(uid, lc)
        if wi:
            g['weapon_info'] = wi
        info = _app().unit_info_map.get(uid) or {}
        is_sd = _is_sd_unit(uid, info)
        g['is_sd'] = is_sd
        if is_sd:
            g['bundled_pilot_id'] = _bundled_pilot_id(uid)
    if include_skills and g.get('rankings') and rank_mode not in done_modes:
        src = (g.get('rankings') or {}).get(rank_mode)
        if src:
            enriched = _enrich_rankings_pilots({rank_mode: src}, lc)
            g['rankings'] = dict(g.get('rankings') or {})
            g['rankings'][rank_mode] = enriched.get(rank_mode, src)
            done_modes[rank_mode] = True
    elif not include_skills and g.get('weapon_info') and rank_mode not in done_modes:
        done_modes[rank_mode] = True
    if include_skills and g.get('rankings_no_cp'):
        slim_cp = _slim_rankings_for_mode(g['rankings_no_cp'], rank_mode)
        cp_block = (slim_cp or {}).get(rank_mode) or {}
        cp_pilots = cp_block.get('pilots') or []
        if cp_pilots and not cp_pilots[0].get('active_skills'):
            g['rankings_no_cp'] = dict(g.get('rankings_no_cp') or {})
            g['rankings_no_cp'][rank_mode] = _copy_pilot_skills_from_main(
                g.get('rankings'), {rank_mode: cp_block},
            ).get(rank_mode, cp_block)
    return g


def _slim_variant_rankings_if_populated(rankings, rank_mode):
    """Slim CP/PEP variant blobs only when they contain pilot rows (skip empty shells)."""
    if not rankings:
        return None
    slim = _slim_rankings_for_mode(rankings, rank_mode)
    block = (slim or {}).get(rank_mode) or {}
    if block.get('pilots'):
        return slim
    return None


def _normalize_group_for_mode(g, rank_mode):
    block = (g.get('rankings') or {}).get(rank_mode)
    if block:
        rankings = _slim_rankings_for_mode(g.get('rankings'), rank_mode)
        rankings_no_cp = _slim_variant_rankings_if_populated(g.get('rankings_no_cp'), rank_mode)
        rankings_no_pep = _slim_variant_rankings_if_populated(g.get('rankings_no_pep'), rank_mode)
        rankings_no_cp_pep = _slim_variant_rankings_if_populated(g.get('rankings_no_cp_pep'), rank_mode)
        rankings_no_ur = _slim_variant_rankings_if_populated(g.get('rankings_no_ur'), rank_mode)
        rankings_no_shinn = _slim_variant_rankings_if_populated(g.get('rankings_no_shinn'), rank_mode)
        rankings_same_role = _slim_variant_rankings_if_populated(g.get('rankings_same_role'), rank_mode)
        rankings_support_role = _slim_variant_rankings_if_populated(g.get('rankings_support_role'), rank_mode)
        rankings_support_role_no_ur = _slim_variant_rankings_if_populated(
            g.get('rankings_support_role_no_ur'), rank_mode,
        )
        rankings_support_role_ur_only = _slim_variant_rankings_if_populated(
            g.get('rankings_support_role_ur_only'), rank_mode,
        )
        rankings_no_active_skills = _slim_variant_rankings_if_populated(
            g.get('rankings_no_active_skills'), rank_mode,
        )
        rankings_support_counter = _slim_variant_rankings_if_populated(
            g.get('rankings_support_counter'), rank_mode,
        )
        rankings_support_counter_no_ur = _slim_variant_rankings_if_populated(
            g.get('rankings_support_counter_no_ur'), rank_mode,
        )
        rankings_support_counter_ur_only = _slim_variant_rankings_if_populated(
            g.get('rankings_support_counter_ur_only'), rank_mode,
        )
        rankings_support_counter_same_role = _slim_variant_rankings_if_populated(
            g.get('rankings_support_counter_same_role'), rank_mode,
        )
        rankings_support_counter_no_ur_same_role = _slim_variant_rankings_if_populated(
            g.get('rankings_support_counter_no_ur_same_role'), rank_mode,
        )
        rankings_support_counter_ur_only_same_role = _slim_variant_rankings_if_populated(
            g.get('rankings_support_counter_ur_only_same_role'), rank_mode,
        )
        rankings_defender = g.get('rankings_defender')
        return {
            'unit': g.get('unit'),
            'weapon_elems': g.get('weapon_elems'),
            'max_damage': block.get('max_damage', 0),
            'pilots': block.get('pilots') or [],
            'rankings': rankings,
            'rankings_no_cp': rankings_no_cp,
            'rankings_no_pep': rankings_no_pep,
            'rankings_no_cp_pep': rankings_no_cp_pep,
            'rankings_no_ur': rankings_no_ur,
            'rankings_no_shinn': rankings_no_shinn,
            'rankings_same_role': rankings_same_role,
            'rankings_support_role': rankings_support_role,
            'rankings_support_role_ur_only': rankings_support_role_ur_only,
            'rankings_support_role_no_ur': rankings_support_role_no_ur,
            'rankings_no_active_skills': rankings_no_active_skills,
            'rankings_support_counter': rankings_support_counter,
            'rankings_support_counter_no_ur': rankings_support_counter_no_ur,
            'rankings_support_counter_ur_only': rankings_support_counter_ur_only,
            'rankings_support_counter_same_role': rankings_support_counter_same_role,
            'rankings_support_counter_no_ur_same_role': rankings_support_counter_no_ur_same_role,
            'rankings_support_counter_ur_only_same_role': rankings_support_counter_ur_only_same_role,
            'rankings_defender': rankings_defender,
            'weapon_info': g.get('weapon_info'),
            'is_sd': g.get('is_sd', False),
            'bundled_pilot_id': g.get('bundled_pilot_id'),
            'pending': g.get('pending'),
            'cross_role_built': g.get('cross_role_built'),
            'pilot_preview': g.get('pilot_preview'),
            'index_only': g.get('index_only'),
        }
    if rank_mode == 'super_crit' and g.get('pilots'):
        return g
    return None


def _merge_groups_into_cache(cache_key, new_groups):
    """Append freshly built unit groups to the in-memory master cache."""
    if not new_groups:
        return
    with _rankings_build_lock:
        entry = _rankings_result_cache.get(cache_key)
        if entry is None:
            entry = {'groups': [], 'total_pilot_candidates': len(_pilot_pool_ids())}
            _rankings_result_cache[cache_key] = entry
        by_uid = {}
        for g in entry.get('groups') or []:
            uid = _app().normalize_id((g.get('unit') or {}).get('id'))
            if uid:
                by_uid[uid] = g
        merged = list(entry.get('groups') or [])
        for g in new_groups:
            uid = _app().normalize_id((g.get('unit') or {}).get('id'))
            if not uid:
                continue
            prev = by_uid.get(uid)
            if prev:
                if _group_quality_rank(g) > _group_quality_rank(prev):
                    merged = [x for x in merged if _app().normalize_id((x.get('unit') or {}).get('id')) != uid]
                    merged.append(g)
                    by_uid[uid] = g
                continue
            merged.append(g)
            by_uid[uid] = g
        entry['groups'] = merged


def _ensure_rankings_cache(cache_key, build_fn):
    cached = _rankings_result_cache.get(cache_key)
    if cached is not None:
        return cached, False
    disk = _load_master_from_disk(cache_key, allow_legacy=True)
    if disk is not None:
        _rankings_result_cache[cache_key] = disk
        return disk, False
    with _rankings_build_lock:
        cached = _rankings_result_cache.get(cache_key)
        if cached is not None:
            return cached, False
        disk = _load_master_from_disk(cache_key, allow_legacy=True)
        if disk is not None:
            _rankings_result_cache[cache_key] = disk
            return disk, False
        if not _msy_python_build_allowed():
            empty = {
                'groups': [],
                'total_pilot_candidates': len(_pilot_pool_ids()),
            }
            _rankings_result_cache[cache_key] = empty
            return empty, False
        if cache_key in _rankings_inflight:
            return None, True
        _rankings_inflight.add(cache_key)

    def _worker():
        tpc = len(_pilot_pool_ids())
        try:
            def _on_progress(groups):
                _store_partial_master(cache_key, groups, total_pilot_candidates=tpc)

            result = build_fn(on_progress=_on_progress)
            with _rankings_build_lock:
                _rankings_result_cache[cache_key] = result
            _save_master_to_disk(cache_key, result)
        except Exception as e:
            print(f'MSY rankings build failed ({cache_key!r}): {e}')
            import traceback
            traceback.print_exc()
            with _rankings_build_lock:
                _rankings_inflight.discard(cache_key)
            return
        with _rankings_build_lock:
            _rankings_inflight.discard(cache_key)

    threading.Thread(
        target=_worker, daemon=True, name=f'msy-rank-{hash(cache_key) & 0xffff:x}',
    ).start()
    return None, True


def _warming_payload(rank_mode, vigor, def_tier, kwargs):
    role_raw = kwargs.get('role') or kwargs.get('unit_role')
    if role_raw is None or str(role_raw).upper() in ('ALL', ''):
        role_filter = None
    else:
        role_filter = _app().parse_list_role_filter(str(role_raw))
    pilot_role_set = _pilot_role_set_for_filters(role_filter, kwargs.get('pilot_roles'))
    dt = def_tier
    du = kwargs.get('def_unit_override')
    dc = kwargs.get('def_char_override')
    return {
        'warming': True,
        'retry_after': 3,
        'groups': [],
        'total': 0,
        'total_pilot_candidates': 0,
        'page': 1,
        'per_page': 50,
        'total_pages': 1,
        'rank_mode': rank_mode or 'super_crit',
        'metric': kwargs.get('metric', 'super_crit'),
        'vigor': vigor,
        'def_tier': dt,
        'defender_tiers': defender_tiers_public(),
        'settings': {
            'unit_rarity': kwargs.get('rarity') or kwargs.get('unit_rarity', 'ALL'),
            'unit_role': kwargs.get('role') or kwargs.get('unit_role', 'ALL'),
            'series_id': kwargs.get('series_id') or '',
            'source': kwargs.get('source') or '',
            'lineage_id': kwargs.get('lineage_id') or '',
            'lineage_op': kwargs.get('lineage_op') or '',
            'pilot_rarity': kwargs.get('pilot_rarity', 'ALL'),
            'pilot_roles': list(pilot_role_set),
            'same_role_only': _same_role_only_from_kwargs(kwargs),
            'lb_tier': int(kwargs.get('lb_tier', 3) or 3),
            'def_tier': dt,
            'def_unit_override': du,
            'def_char_override': dc,
            'defender_note': _settings_note(dt, def_unit_override=du, def_char_override=dc),
        },
    }


def _is_ready_cached_group(g):
    return bool(g) and not g.get('pending') and not g.get('pilot_preview')


def _preview_pilot_score(uid, cid, info, unit_wpn, stat_mode, lc, *, cp_on=True, pep_on=True):
    """Lightweight pilot ranking for instant preview cards (no pair-total sim)."""
    char_atk = float(_formula_char_atk_for_pair(
        cid, uid, lc, unit_wpn.get('attr'), cp_on=cp_on,
    )[0])
    unit_atk = _unit_atk_max(uid, info, stat_mode, lc, cid, False, cp_on=cp_on)
    if pep_on:
        pep_atk_pct = _pilot_pep_unit_stat_bonus_pct(cid, uid, lc, cp_on=cp_on, pair_ok=False)
        if pep_atk_pct:
            unit_atk = math.floor(unit_atk * (100 + pep_atk_pct) / 100)
    wp = float(unit_wpn.get('power') or 0)
    return (unit_atk + 2.0 * char_atk) * wp


def _preview_pilot_id_sample():
    """Small stable pilot id sample for instant MSY preview cards."""
    ids = list(_pilot_pool_ids())
    cap = min(len(ids), _MSY_PREVIEW_PILOT_SCAN * 4)
    if len(ids) <= cap:
        return ids
    step = max(1, len(ids) // cap)
    return [ids[i] for i in range(0, len(ids), step)][:cap]


def _cheap_pilot_top_for_unit(uid, lc, kwargs, need, info, unit_wpn, stat_mode, *, non_ur_only=False,
                              cp_on=True, pep_on=True):
    """Score a bounded pilot sample for one unit (preview / fast browse)."""
    import heapq
    A = _app()
    uid = A.normalize_id(uid)
    exclude = _exclude_set_from_kwargs(kwargs)
    same_role_only = _same_role_only_from_kwargs(kwargs)
    linked = _linked_character_ids()
    need = max(1, int(need or 10))
    if _is_sd_unit(uid, info):
        bp = _bundled_pilot_id(uid)
        if bp and (uid, bp) not in exclude:
            sc = _cheap_pilot_score(uid, bp, info, unit_wpn, stat_mode, lc, cp_on=cp_on, pep_on=pep_on)
            return [(sc, bp)]
        return []
    heap = []
    use_fast_score = cp_on and pep_on
    for cid in _preview_pilot_id_sample():
        cid_n = A.normalize_id(cid)
        if cid_n in linked:
            continue
        if (uid, cid_n) in exclude:
            continue
        if same_role_only and not _pilot_role_matches_unit(uid, cid_n):
            continue
        if non_ur_only:
            ri = str((A.char_info_map.get(cid_n) or {}).get('rarity', '1'))
            if A.RARITY_MAP.get(ri, 'N') == 'UR':
                continue
        if use_fast_score:
            sc = _preview_pilot_score(uid, cid_n, info, unit_wpn, stat_mode, lc, cp_on=cp_on, pep_on=pep_on)
        else:
            sc = _cheap_pilot_score(uid, cid_n, info, unit_wpn, stat_mode, lc, cp_on=cp_on, pep_on=pep_on)
        if len(heap) < need:
            heapq.heappush(heap, (sc, cid_n))
        elif sc > heap[0][0]:
            heapq.heapreplace(heap, (sc, cid_n))
    heap.sort(key=lambda x: (-x[0], x[1]))
    return heap


def _cheap_pilot_top_candidates(uid, active_pilots, need, info, unit_wpn, stat_mode, lc, *,
                                  non_ur_only=False):
    """Top pilot ids by cheap score without scanning the full pool."""
    del active_pilots
    return _cheap_pilot_top_for_unit(
        uid, lc, {}, need, info, unit_wpn, stat_mode, non_ur_only=non_ur_only,
    )


def _cheap_preview_pilot_rows(uid, active_pilots, top_pilots, info, unit_wpn, stat_mode, lc, *,
                              non_ur_only=False, kwargs=None, cp_on=True, pep_on=True):
    """Instant pilot cards from cheap affinity/stat scores (no damage sim)."""
    scored = _cheap_pilot_top_for_unit(
        uid, lc, kwargs or {}, top_pilots, info, unit_wpn, stat_mode, non_ur_only=non_ur_only,
        cp_on=cp_on, pep_on=pep_on,
    )
    rows = []
    attr = str(unit_wpn.get('attr', '1'))
    top_score = scored[0][0] if scored else 0.0
    top_dmg = max(1, int(top_score / _CHEAP_SCORE_TO_DAMAGE)) if top_score > 0 else 1
    for i, (score, cid) in enumerate(scored):
        if i == 0 or top_score <= 0:
            dmg = top_dmg
        else:
            dmg = max(1, int(round(top_dmg * float(score) / float(top_score))))
        char_atk, formula_stat = _formula_char_atk_for_pair(cid, uid, lc, attr, cp_on=cp_on)
        rows.append({
            'rank': i + 1,
            'char': _entity_brief_char(cid, lc),
            'normal_dmg': dmg,
            'crit_dmg': dmg,
            'super_crit_dmg': dmg,
            'expected_dmg': dmg,
            'peak_dmg': dmg,
            'guaranteed_crit': False,
            'crit_rate': 0,
            'pair_ok': False,
            'char_atk': char_atk,
            'formula_stat': formula_stat,
            'score': dmg,
        })
    return rows


def _preview_rankings_block(uid, lc, kwargs, rank_mode, info, unit_wpn, stat_mode, top_p, *,
                            cp_on=True, pep_on=True, non_ur_only=False):
    """One rank-mode preview block for a CP/PEP variant."""
    pilots = _cheap_preview_pilot_rows(
        uid, [], top_p, info, unit_wpn, stat_mode, lc, non_ur_only=non_ur_only, kwargs=kwargs,
        cp_on=cp_on, pep_on=pep_on,
    )
    if not pilots:
        return None
    return {
        'max_damage': pilots[0]['score'],
        'pilots': pilots,
        'vigor': _VIGOR_FOR_RANK_MODE.get(rank_mode, 'super'),
    }


def _preview_group_for_uid(uid, lc, kwargs, rank_mode, def_tier, *, role_filter=None):
    """Fast pilot preview for browse/search rows (upgraded to full sim in background)."""
    A = _app()
    uid = A.normalize_id(uid)
    info = A.unit_info_map.get(uid) or {}
    stat_mode = _unit_stat_mode(str(info.get('rarity', '1')), info=info)
    unit_wpn = _cached_best_ex_weapon(uid, stat_mode, lc)
    if not unit_wpn:
        return _stub_group_for_uid(uid, lc, kwargs, rank_mode, def_tier, role_filter=role_filter)
    top_p = int(kwargs.get('top_pilots', 10) or 10)
    cp_on = _passive_cp_on_from_kwargs(kwargs)
    pep_on = _passive_pep_on_from_kwargs(kwargs)
    block = _preview_rankings_block(
        uid, lc, kwargs, rank_mode, info, unit_wpn, stat_mode, top_p, cp_on=cp_on, pep_on=pep_on,
    )
    if not block:
        return _stub_group_for_uid(uid, lc, kwargs, rank_mode, def_tier, role_filter=role_filter)
    nu_block = _preview_rankings_block(
        uid, lc, kwargs, rank_mode, info, unit_wpn, stat_mode, top_p,
        cp_on=cp_on, pep_on=pep_on, non_ur_only=True,
    )
    wi = _weapon_info_for_msy(uid, lc)
    is_sd = _is_sd_unit(uid, info)
    out = {
        'unit': _entity_brief_unit(uid, lc, role_filter=role_filter),
        'weapon_elems': _weapon_elem_label(uid, lc),
        'weapon_info': wi,
        'max_damage': block['max_damage'],
        'pilot_preview': True,
        'rankings': {rank_mode: block},
        'pilots': block['pilots'],
        'is_sd': is_sd,
        'bundled_pilot_id': _bundled_pilot_id(uid) if is_sd else None,
    }
    if nu_block:
        out['rankings_no_ur'] = {rank_mode: nu_block}
    return out


def _stub_group_for_uid(uid, lc, kwargs, rank_mode, def_tier, *, role_filter=None):
    """Fast placeholder row for filtered browse (unit shell + estimated peak damage)."""
    A = _app()
    uid = A.normalize_id(uid)
    info = A.unit_info_map.get(uid) or {}
    est = int(_estimate_uncached_unit_damage(uid, lc, kwargs))
    wi = _weapon_info_for_msy(uid, lc)
    is_sd = _is_sd_unit(uid, info)
    block = {'max_damage': est, 'pilots': []}
    return {
        'unit': _entity_brief_unit(uid, lc, role_filter=role_filter),
        'weapon_elems': _weapon_elem_label(uid, lc),
        'weapon_info': wi,
        'max_damage': est,
        'pending': True,
        'rankings': {rank_mode: block},
        'pilots': [],
        'is_sd': is_sd,
        'bundled_pilot_id': _bundled_pilot_id(uid) if is_sd else None,
    }


def _index_shell_group_for_uid(uid, lc, kwargs, rank_mode, def_tier, *, role_filter=None, sort_index=None):
    """Instant filtered-browse row: unit shell + precomputed peak damage, no pilot sim."""
    A = _app()
    uid = A.normalize_id(uid)
    info = A.unit_info_map.get(uid) or {}
    if sort_index is None:
        sort_index = _ensure_msy_sort_damage_index(lc)
    est = int(sort_index.get(uid, 0))
    wi = _weapon_info_for_msy(uid, lc)
    is_sd = _is_sd_unit(uid, info)
    block = {'max_damage': est, 'pilots': [], 'vigor': _VIGOR_FOR_RANK_MODE.get(rank_mode, 'super')}
    return {
        'unit': _entity_brief_unit(uid, lc, role_filter=role_filter),
        'weapon_elems': _weapon_elem_label(uid, lc),
        'weapon_info': wi,
        'max_damage': est,
        'index_only': True,
        'rankings': {rank_mode: block},
        'pilots': [],
        'is_sd': is_sd,
        'bundled_pilot_id': _bundled_pilot_id(uid) if is_sd else None,
    }


def _build_browse_group_for_uid(uid, lc, kwargs, rank_mode, def_tier, *, role_filter=None, browse_fast=True):
    """On-demand real damage sim for one browse row (no cheap preview)."""
    if not _msy_page_build_allowed():
        return None
    A = _app()
    uid = A.normalize_id(uid)
    exclude = _exclude_set_from_kwargs(kwargs)
    top_p = int(kwargs.get('top_pilots', 10) or 10)
    dt = max(1, min(4, int(kwargs.get('def_tier', def_tier) or def_tier)))
    pilot_ids = list(_pilot_pool_ids())
    lb = int(kwargs.get('lb_tier', 3) or 3)
    du = kwargs.get('def_unit_override')
    dc = kwargs.get('def_char_override')
    same_role_only = _same_role_only_from_kwargs(kwargs)
    try:
        g = _build_single_unit_group(
            uid, pilot_ids, lc, lb, 'super', dt, exclude, top_p, 'super_crit',
            def_unit_override=du, def_char_override=dc,
            def_tiers=None if browse_fast else _MSY_STD_DEF_TIERS,
            lite=True, rank_mode=rank_mode, same_role_only=same_role_only, browse_fast=browse_fast,
        )
    except Exception as e:
        print(f'MSY browse build error ({uid}): {e}')
        return None
    if g and role_filter:
        u = g.get('unit') or {}
        g = dict(g)
        g['unit'] = _entity_brief_unit(u.get('id'), lc, role_filter=role_filter)
    return g


def _ready_units_set_from_kwargs(kwargs):
    """Unit ids the client already has pilot rankings for (stateless progressive builds)."""
    A = _app()
    out = set()
    for part in (kwargs.get('ready_units') or '').split(','):
        part = part.strip()
        if part:
            out.add(A.normalize_id(part))
    return out


def _resolve_browse_page_groups(page_ids, working_groups, lc, kwargs, rank_mode, def_tier, *,
                                unit_q='', cache_key=None, role_filter=None, pilot_build_limit=None):
    """Page units: cache first; bounded real-sim builds; instant index shells for the rest."""
    del unit_q
    dt = max(1, min(4, int(def_tier or 3)))
    kwargs_resolve = dict(kwargs)
    kwargs_resolve['def_tier'] = dt
    ready_uids = _ready_units_set_from_kwargs(kwargs_resolve)
    master_by_uid = {}
    for g in working_groups or []:
        uid = _app().normalize_id((g.get('unit') or {}).get('id'))
        if uid:
            master_by_uid[uid] = g
    sort_index = _ensure_msy_sort_damage_index(lc, working_groups)
    if pilot_build_limit is None:
        pilot_build_limit = _MSY_PILOT_BUILD_PER_REQUEST
    pilot_build_limit = max(0, int(pilot_build_limit or 0))

    def _shell(uid):
        shell = _index_shell_group_for_uid(
            uid, lc, kwargs, rank_mode, dt, role_filter=role_filter, sort_index=sort_index,
        )
        if pilot_build_limit > 0:
            shell = dict(shell)
            shell['pending'] = True
        return shell

    if pilot_build_limit == 0:
        out = []
        for uid in page_ids or []:
            uid = _app().normalize_id(uid)
            cached = master_by_uid.get(uid)
            if cached and _group_has_ranked_pilots(cached, rank_mode):
                out.append(cached)
            else:
                out.append(_index_shell_group_for_uid(
                    uid, lc, kwargs, rank_mode, dt, role_filter=role_filter, sort_index=sort_index,
                ))
        return out

    built_by_uid = {}
    built_count = 0
    for uid in page_ids or []:
        uid = _app().normalize_id(uid)
        cached = master_by_uid.get(uid)
        if cached and _group_has_ranked_pilots(cached, rank_mode):
            continue
        if uid in ready_uids:
            continue
        if built_count >= pilot_build_limit or not _msy_page_build_allowed():
            continue
        built = _build_browse_group_for_uid(
            uid, lc, kwargs_resolve, rank_mode, dt, role_filter=role_filter,
        )
        if built and _group_has_ranked_pilots(built, rank_mode):
            if cache_key:
                _merge_groups_into_cache(cache_key, [built])
            built_by_uid[uid] = built
            built_count += 1

    out = []
    for uid in page_ids or []:
        uid = _app().normalize_id(uid)
        cached = master_by_uid.get(uid)
        if cached and _group_has_ranked_pilots(cached, rank_mode):
            out.append(cached)
            continue
        if uid in built_by_uid:
            out.append(built_by_uid[uid])
            continue
        out.append(_shell(uid))
    return out


def _filtered_browse_row_for_uid(uid, by_uid, lc, kwargs, rank_mode, def_tier, role_filter, sort_index,
                                  *, include_skills=True):
    """Cached sim when available; otherwise on-demand real sim for this page row."""
    del sort_index
    A = _app()
    uid = A.normalize_id(uid)
    g = by_uid.get(uid)
    if _is_ready_cached_group(g):
        row = _group_for_def_tier(g, def_tier) if g.get('rankings_by_tier') else g
        if row:
            row = _ensure_passive_variant_for_request(row, lc, rank_mode, def_tier, kwargs)
            row = _backfill_pilot_formula_stats(row, lc, rank_mode, kwargs)
            if include_skills:
                _ensure_group_enriched(row, lc, rank_mode, include_skills=True)
            norm = _normalize_group_for_mode(row, rank_mode)
            if norm:
                if role_filter:
                    u = norm.get('unit') or {}
                    norm = dict(norm)
                    norm['unit'] = _entity_brief_unit(u.get('id'), lc, role_filter=role_filter)
                return norm
    built = _build_browse_group_for_uid(
        uid, lc, kwargs, rank_mode, def_tier, role_filter=role_filter,
    )
    if not built:
        built = _stub_group_for_uid(uid, lc, kwargs, rank_mode, def_tier, role_filter=role_filter)
    built = _backfill_pilot_formula_stats(built, lc, rank_mode, kwargs)
    if include_skills:
        _ensure_group_enriched(built, lc, rank_mode, include_skills=True)
    norm = _normalize_group_for_mode(built, rank_mode)
    return norm or built


def _cached_summary_from_groups(groups, *, total_pilot_candidates, rank_mode, page, per_page, vigor,
                                 def_tier, kwargs, unit_q='', include_skills=True):
    """Filtered browse page rows with cached or on-demand real damage sim."""
    dt = max(1, min(4, int(def_tier or 3)))
    lc = kwargs.get('lc', 'EN')
    browse = _parse_browse_filters(kwargs, lc)
    page = max(1, int(page or 1))
    per_page = max(1, min(100, int(per_page or 50)))
    browse_active = _browse_filters_active(browse, unit_q)
    role_filter = browse.get('role_filter')
    matching_ids = _filtered_rankable_unit_ids(lc, browse, unit_q)
    working_groups = list(groups or [])
    ordered_ids = _ordered_unit_ids_for_browse(
        matching_ids, working_groups, lc, kwargs, rank_mode, def_tier=dt,
        browse=browse, unit_q=unit_q,
    )
    total = len(ordered_ids)
    start = (page - 1) * per_page
    page_ids = ordered_ids[start:start + per_page]
    by_uid = {}
    for g in working_groups:
        uid = _app().normalize_id((g.get('unit') or {}).get('id'))
        if uid:
            by_uid[uid] = g

    if browse_active:
        page_groups_raw = _resolve_browse_page_groups(
            page_ids, working_groups, lc, kwargs, rank_mode, dt,
            unit_q=unit_q, role_filter=role_filter, pilot_build_limit=0,
        )
        expanded = []
        for g in page_groups_raw:
            g = _ensure_passive_variant_for_request(g, lc, rank_mode, dt, kwargs)
            g = _backfill_pilot_formula_stats(g, lc, rank_mode, kwargs)
            if include_skills:
                _ensure_group_enriched(g, lc, rank_mode, include_skills=True)
            row = _group_for_def_tier(g, dt) if g.get('rankings_by_tier') else g
            if row:
                norm = _normalize_group_for_mode(row, rank_mode)
                if norm:
                    if role_filter:
                        u = norm.get('unit') or {}
                        norm = dict(norm)
                        norm['unit'] = _entity_brief_unit(u.get('id'), lc, role_filter=role_filter)
                    expanded.append(norm)
    else:
        def _summary_row_for_uid(uid):
            uid = _app().normalize_id(uid)
            g = by_uid.get(uid)
            if _is_ready_cached_group(g):
                row = _group_for_def_tier(g, dt) if g.get('rankings_by_tier') else g
                if row:
                    row = _ensure_passive_variant_for_request(row, lc, rank_mode, dt, kwargs)
                    row = _backfill_pilot_formula_stats(row, lc, rank_mode, kwargs)
                    if include_skills:
                        _ensure_group_enriched(row, lc, rank_mode, include_skills=True)
                    norm = _normalize_group_for_mode(row, rank_mode)
                    if norm:
                        if role_filter:
                            u = norm.get('unit') or {}
                            norm = dict(norm)
                            norm['unit'] = _entity_brief_unit(u.get('id'), lc, role_filter=role_filter)
                        return norm
            preview = _preview_group_for_uid(uid, lc, kwargs, rank_mode, dt, role_filter=role_filter)
            norm = _normalize_group_for_mode(preview, rank_mode)
            return norm or preview

        if len(page_ids) > 1:
            workers = min(6, len(page_ids))
            with ThreadPoolExecutor(max_workers=workers) as ex:
                expanded = list(ex.map(_summary_row_for_uid, page_ids))
        else:
            expanded = [_summary_row_for_uid(uid) for uid in page_ids]
    expanded.sort(key=lambda g: (
        -_unit_browse_sort_damage(g, rank_mode, dt),
        _app().normalize_id((g.get('unit') or {}).get('id')),
    ))
    total_pages = max(1, (total + per_page - 1) // per_page)
    pilot_role_set = _pilot_role_set_for_filters(role_filter, kwargs.get('pilot_roles'))
    du = kwargs.get('def_unit_override')
    dc = kwargs.get('def_char_override')
    return {
        'groups': expanded,
        'total': total,
        'total_pilot_candidates': total_pilot_candidates,
        'page': page,
        'per_page': per_page,
        'total_pages': total_pages,
        'rank_mode': rank_mode or 'super_crit',
        'metric': kwargs.get('metric', 'super_crit'),
        'vigor': vigor,
        'def_tier': dt,
        'defender_tiers': defender_tiers_public(),
        'summary': True,
        'cache_incomplete': any(
            not _group_has_ranked_pilots(g, rank_mode) for g in expanded
        ),
        'index_browse': browse_active,
        'filtered_browse': browse_active,
        'settings': {
            'unit_rarity': kwargs.get('rarity') or kwargs.get('unit_rarity', 'ALL'),
            'unit_role': kwargs.get('role') or kwargs.get('unit_role', 'ALL'),
            'series_id': kwargs.get('series_id') or '',
            'source': kwargs.get('source') or '',
            'lineage_id': kwargs.get('lineage_id') or '',
            'lineage_op': kwargs.get('lineage_op') or '',
            'pilot_rarity': kwargs.get('pilot_rarity', 'ALL'),
            'pilot_roles': list(pilot_role_set),
            'same_role_only': _same_role_only_from_kwargs(kwargs),
            'lb_tier': int(kwargs.get('lb_tier', 3) or 3),
            'def_tier': dt,
            'def_unit_override': du,
            'def_char_override': dc,
            'defender_note': _settings_note(dt, def_unit_override=du, def_char_override=dc),
        },
    }


def _cached_payload_from_groups(groups, *, total_pilot_candidates, rank_mode, page, per_page, vigor,
                                def_tier, kwargs, unit_q='', cache_key=None, include_skills=True):
    dt = max(1, min(4, int(def_tier or 3)))
    lc = kwargs.get('lc', 'EN')
    browse = _parse_browse_filters(kwargs, lc)
    page = max(1, int(page or 1))
    per_page = max(1, min(100, int(per_page or 50)))
    matching_ids = _filtered_rankable_unit_ids(lc, browse, unit_q)
    working_groups = list(groups or [])
    browse_active = _browse_filters_active(browse, unit_q)
    ordered_ids = _ordered_unit_ids_for_browse(
        matching_ids, working_groups, lc, kwargs, rank_mode, def_tier=dt,
        browse=browse, unit_q=unit_q,
    )
    total = len(ordered_ids)
    start = (page - 1) * per_page
    page_ids = ordered_ids[start:start + per_page]
    role_filter = browse.get('role_filter')
    pilot_build_limit = kwargs.get('pilot_build')
    if pilot_build_limit is None:
        pilot_build_limit = _MSY_PILOT_BUILD_PER_REQUEST
    page_groups_raw = _resolve_browse_page_groups(
        page_ids, working_groups, lc, kwargs, rank_mode, dt,
        unit_q=unit_q, cache_key=cache_key, role_filter=role_filter,
        pilot_build_limit=pilot_build_limit,
    )
    expanded = []
    for g in page_groups_raw:
        g = _ensure_passive_variant_for_request(g, lc, rank_mode, dt, kwargs)
        g = _backfill_pilot_formula_stats(g, lc, rank_mode, kwargs)
        _ensure_group_enriched(g, lc, rank_mode, include_skills=include_skills)
        row = _group_for_def_tier(g, dt) if g.get('rankings_by_tier') else g
        if row:
            norm = _normalize_group_for_mode(row, rank_mode)
            if norm:
                if role_filter:
                    u = norm.get('unit') or {}
                    norm = dict(norm)
                    norm['unit'] = _entity_brief_unit(u.get('id'), lc, role_filter=role_filter)
                expanded.append(norm)
    expanded.sort(key=lambda g: (
        -_unit_browse_sort_damage(g, rank_mode, dt),
        _app().normalize_id((g.get('unit') or {}).get('id')),
    ))
    total_pages = max(1, (total + per_page - 1) // per_page)
    page_incomplete = any(
        not _group_has_ranked_pilots(g, rank_mode) for g in expanded
    ) or len(expanded) < len(page_ids)
    role_raw = kwargs.get('role') or kwargs.get('unit_role')
    if role_raw is None or str(role_raw).upper() in ('ALL', ''):
        role_filter = None
    else:
        role_filter = _app().parse_list_role_filter(str(role_raw))
    pilot_role_set = _pilot_role_set_for_filters(role_filter, kwargs.get('pilot_roles'))
    du = kwargs.get('def_unit_override')
    dc = kwargs.get('def_char_override')
    return {
        'groups': expanded,
        'total': total,
        'total_pilot_candidates': total_pilot_candidates,
        'page': page,
        'per_page': per_page,
        'total_pages': total_pages,
        'rank_mode': rank_mode or 'super_crit',
        'metric': kwargs.get('metric', 'super_crit'),
        'vigor': vigor,
        'def_tier': dt,
        'defender_tiers': defender_tiers_public(),
        'cache_incomplete': page_incomplete,
        'index_browse': browse_active,
        'filtered_browse': browse_active,
        'settings': {
            'unit_rarity': kwargs.get('rarity') or kwargs.get('unit_rarity', 'ALL'),
            'unit_role': kwargs.get('role') or kwargs.get('unit_role', 'ALL'),
            'series_id': kwargs.get('series_id') or '',
            'source': kwargs.get('source') or '',
            'lineage_id': kwargs.get('lineage_id') or '',
            'lineage_op': kwargs.get('lineage_op') or '',
            'pilot_rarity': kwargs.get('pilot_rarity', 'ALL'),
            'pilot_roles': list(pilot_role_set),
            'same_role_only': _same_role_only_from_kwargs(kwargs),
            'lb_tier': int(kwargs.get('lb_tier', 3) or 3),
            'def_tier': dt,
            'def_unit_override': du,
            'def_char_override': dc,
            'defender_note': _settings_note(dt, def_unit_override=du, def_char_override=dc),
        },
    }


def _msy_sim_unit_ids(lc='EN'):
    """Rankable units (used for MSY browse-filter option pools)."""
    return _msy_rankable_unit_ids(lc)


def msy_browse_filter_pools(lc='EN', query_args=None):
    """Series/lineage filter options scoped to MSY sim-eligible units."""
    A = _app()
    lc = lc or A.DEFAULT_LANG
    args = dict(query_args or {})
    filters = _parse_browse_filters({
        'rarity': args.get('rarity'),
        'role': args.get('role'),
        'source': args.get('source'),
        'series_id': args.get('series_id'),
        'series_op': args.get('series_op'),
        'lineage_id': args.get('lineage_id'),
        'lineage_op': args.get('lineage_op'),
    }, lc)
    unit_ids = []
    for uid in _msy_sim_unit_ids(lc):
        info = A.unit_info_map.get(uid)
        if info and _unit_passes_browse_filters(uid, info, lc, filters):
            unit_ids.append(uid)
    series_seen = {}
    lineage_seen = {}
    for uid in unit_ids:
        info = A.unit_info_map.get(uid) or {}
        for s in A.resolve_series(_unit_series_set_id(uid, info), lc):
            sid = A.normalize_id(s.get('id'))
            if sid and sid not in ('', '0') and sid not in series_seen:
                series_seen[sid] = {
                    'id': sid,
                    'name': s.get('name') or sid,
                    'icon': s.get('icon') or '',
                }
        for t in A.resolve_tags(A.unit_lin_map, uid, lc, 'unit'):
            lid = A.normalize_id(t.get('id'))
            if not lid or lid in lineage_seen:
                continue
            lineage_seen[lid] = {
                'id': lid,
                'name': t.get('name') or lid,
                'icon': t.get('icon') or '',
            }
    return {
        'series': sorted(series_seen.values(), key=lambda x: (x.get('name') or '').lower()),
        'lineages': sorted(lineage_seen.values(), key=lambda x: (x.get('name') or '').lower()),
    }


def prewarm_default_rankings():
    """Load published MSY + BSP v15 DC caches at startup."""
    A = _app()
    lc = A.DEFAULT_LANG
    kwargs = {
        'lb_tier': 3,
        'top_pilots': 10,
        'def_unit_override': None,
        'def_char_override': None,
    }
    bsp_key = _bsp_published_cache_key(lc, kwargs)
    bsp_disk = _load_bsp_published_cache(bsp_key)
    if bsp_disk:
        print(
            f'BSP prewarm: loaded {_bsp_published_unit_count(bsp_disk)} units '
            f'({"sharded" if bsp_disk.get("sharded") else "full"})'
        )
    else:
        print('BSP prewarm: no v15 DC cache — run scripts/build_msy_rankings_dc.py')

    cache_key = _rankings_cache_key(lc, 3, kwargs)
    disk = _load_master_from_disk(cache_key, allow_legacy=True)
    if disk:
        _rankings_result_cache[cache_key] = disk
        print(f'MSY prewarm: loaded {len(disk.get("groups") or [])} units from disk')
        def _prewarm_sort_index():
            try:
                path = save_published_sort_index(lc, disk.get('groups'))
                print(f'MSY prewarm: sort index ready ({len(_MSY_SORT_DAMAGE_INDEX.get(lc) or {})} units) -> {path}')
            except Exception as e:
                print(f'MSY prewarm: sort index build failed: {e}')
        threading.Thread(target=_prewarm_sort_index, daemon=True).start()
        return
    print('MSY prewarm: no published cache — run scripts/build_msy_rankings_dc.py')


def build_meta_synergy_rankings_cached(lc='EN', **kwargs):
    rank_mode = kwargs.pop('rank_mode', 'super_crit') or 'super_crit'
    page = max(1, int(kwargs.pop('page', 1) or 1))
    per_page = max(1, min(100, int(kwargs.pop('per_page', 50) or 50)))
    unit_q = kwargs.pop('unit_q', '') or ''
    def_tier = max(1, min(4, int(kwargs.pop('def_tier', 1) or 1)))
    include_skills = kwargs.pop('include_skills', True)
    summary_only = kwargs.pop('summary', False)
    pilot_build = kwargs.pop('pilot_build', None)
    if summary_only:
        kwargs['pilot_build'] = 0
    elif pilot_build is not None:
        kwargs['pilot_build'] = max(0, min(4, int(pilot_build or 0)))
    if isinstance(include_skills, str):
        include_skills = include_skills not in ('0', 'false', 'no', '')
    vigor = _VIGOR_FOR_RANK_MODE.get(rank_mode, kwargs.pop('vigor', 'super') or 'super')
    kwargs.pop('vigor', None)
    cache_key = _master_cache_key(lc, kwargs)
    browse_cache_key = _browse_payload_cache_key(
        lc, rank_mode, page, per_page, unit_q, def_tier, kwargs, summary_only,
    )
    cached_browse = _get_browse_payload_cache(browse_cache_key)
    if cached_browse is not None:
        return cached_browse

    def _do_build(on_progress=None):
        if not _msy_python_build_allowed():
            raise RuntimeError(
                'MSY Python build disabled — run scripts/build_msy_rankings_dc.py and deploy published cache'
            )
        return build_meta_synergy_master(
            lc=lc,
            lb_tier=int(kwargs.get('lb_tier', 3) or 3),
            top_pilots=int(kwargs.get('top_pilots', 20) or 20),
            exclude_pairs=kwargs.get('exclude_pairs'),
            def_unit_override=kwargs.get('def_unit_override'),
            def_char_override=kwargs.get('def_char_override'),
            on_progress=on_progress,
        )

    cached, warming = _ensure_rankings_cache(cache_key, _do_build)
    if warming:
        partial = _rankings_result_cache.get(cache_key)
        if partial and (partial.get('groups') or []):
            kwargs['lc'] = lc
            payload = _cached_payload_from_groups(
                partial.get('groups') or [],
                total_pilot_candidates=partial.get('total_pilot_candidates', 0),
                rank_mode=rank_mode,
                page=page,
                per_page=per_page,
                vigor=vigor,
                def_tier=def_tier,
                kwargs=kwargs,
                unit_q=unit_q,
                cache_key=cache_key,
                include_skills=include_skills,
            )
            payload['warming'] = True
            payload['partial'] = bool(partial.get('partial'))
            payload['retry_after'] = 5
            return payload
        return _warming_payload(rank_mode, vigor, def_tier, kwargs)

    all_groups = cached.get('groups') or []
    kwargs['lc'] = lc
    if summary_only:
        payload = _cached_summary_from_groups(
            all_groups,
            total_pilot_candidates=cached.get('total_pilot_candidates', 0),
            rank_mode=rank_mode,
            page=page,
            per_page=per_page,
            vigor=vigor,
            def_tier=def_tier,
            kwargs=kwargs,
            unit_q=unit_q,
            include_skills=include_skills,
        )
        _set_browse_payload_cache(browse_cache_key, payload)
        return payload
    payload = _cached_payload_from_groups(
        all_groups,
        total_pilot_candidates=cached.get('total_pilot_candidates', 0),
        rank_mode=rank_mode,
        page=page,
        per_page=per_page,
        vigor=vigor,
        def_tier=def_tier,
        kwargs=kwargs,
        unit_q=unit_q,
        cache_key=cache_key,
        include_skills=include_skills,
    )
    if cached.get('legacy'):
        payload['cache_incomplete'] = True
    _set_browse_payload_cache(browse_cache_key, payload)
    return payload


def build_msy_pilot_skills_batch(lc, char_ids, pairs=None):
    """Resolve active skill + unit affinity metadata for MSY pilot cards (lazy load)."""
    lc = lc or 'EN'
    A = _app()
    skills = {}
    affinity = {}
    for raw in char_ids or []:
        cid = A.normalize_id(raw)
        if not cid or cid in skills:
            continue
        skills[cid] = _msy_pilot_active_skills(cid, lc)
    for pair in pairs or []:
        if not isinstance(pair, (list, tuple)) or len(pair) < 2:
            continue
        uid = A.normalize_id(pair[0])
        cid = A.normalize_id(pair[1])
        if not uid or not cid:
            continue
        key = f'{uid}:{cid}'
        if key in affinity:
            continue
        affinity[key] = _msy_pilot_unit_affinities(cid, uid, lc)
    return {'skills_by_char': skills, 'affinity_by_pair': affinity}
