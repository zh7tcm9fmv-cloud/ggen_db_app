#!/usr/bin/env python3
"""Build durable per-entity balance-adjustment archive from MasterData dumps.

Walks every MasterData_* folder under GGen_Database (or --root), diffs consecutive
dumps for units / characters / supporters that already existed, and writes
data/published/balance_history.json keyed by entity id.

Unlike recent_adjustments.json (7-day highlight), this is append-only history for
detail pages (/u /c /s). Does not import app.py.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone
from typing import Any

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_MD_ROOT = os.path.join(os.path.dirname(ROOT), 'GGen_Database')

# Player-facing official adjustments (Bandai notice / official X), NOT raw MD diffs.
# Sources: data/published/official_balance_notice_dates.md
# Live BH serves rows with official=True only (app.py `_bh_enrich_entry`).
# Dump-only days (e.g. 2026-09-11 Chara Soon) stay in JSON for audits but never ship.

# Monthly "About Adjustments to Certain Units/Characters" series.
# Starts 2026-06-30 with F91 EX + Seabook (same day as F91 stage) — gget-db style
# allowlists only; never "whole dump day" or fingerprint heuristics.
OFFICIAL_NOTICE_DATES = frozenset({
    '2026-06-30',  # Durability first (F91 / Seabook)
    '2026-07-08',  # Durability follow-up
    '2026-07-31',  # W + SD Gaiden (Dengeki 202608/83091)
    '2026-08-31',  # Z / ZZ
    '2026-09-30',  # MAP after-move + broad ATK
    '2026-10-31',  # Alternative series
    '2026-11-30',  # UC + low-HP WP threshold
    '2026-12-23',  # SEED series units/characters
})

# Source of truth: date -> kind -> frozenset of ids (or '*' for that kind).
# Names from Dengeki / f2pggene / notices -> JA LANG ids. See official_balance_notice_dates.md.
OFFICIAL_SCOPED = {
    '2026-03-25': {'units': '*', 'characters': frozenset(), 'supporters': frozenset()},
    '2026-04-30': {
        'units': frozenset({'1144000150'}),
        'characters': frozenset(),
        'supporters': frozenset(),
    },
    '2026-06-30': {
        'units': frozenset({'1162000150'}),
        'characters': frozenset({'1162000100'}),
        'supporters': frozenset(),
    },
    '2026-07-08': {
        'units': frozenset({
            '1001000150', '1003000310', '1031000150', '1055000610',
            '1060000450', '1060000550',
        }),
        'characters': frozenset({'1001000100'}),
        'supporters': frozenset(),
    },
    '2026-07-31': {
        'units': frozenset({
            '1210000500', '1210000800', '1210001200', '1210002600', '1210002900',
            '1210003000', '1210003500', '1210003600', '1211000100', '1211000101',
            '1211000102', '1211000200', '1211000201', '1211000202', '1211000300',
            '1211000400', '1211001000', '1217000310', '1219000250', '1219000300',
            '1705000100', '1705000800', '1705001510', '1709000100',
        }),
        'characters': frozenset({'1219000201', '1705000200'}),
        'supporters': frozenset(),
    },
    '2026-08-31': {
        'units': frozenset({
            '1080000150', '1080000600', '1080000700', '1080001200', '1080002100',
            '1080003200', '1080003700', '1080003800', '1080003900', '1080004300',
            '1095000350', '1095001100', '1095001800', '1095003110', '1095003300',
            '1095003400', '1095003700', '1115000300', '1728000100', '1750000110',
            '1750000210', '1761000100', '1761000101', '1761000102', '1850002200',
            '1850002360', '1850005310',
        }),
        'characters': frozenset({'1080000101', '1095000100'}),
        'supporters': frozenset(),
    },
    '2026-09-30': {
        'units': frozenset({
            '1001000200', '1001001110', '1001001200', '1001001700', '1001002900',
            '1005000110', '1008000300', '1009000510', '1013000200', '1013000850',
            '1017000100', '1017000200', '1017000410', '1017000610', '1017000700',
            '1017001100', '1022000600', '1022000700', '1031000900', '1031002200',
            '1031002500', '1060000300', '1060001700', '1060001800', '1060002300',
            '1098000310', '1098000700', '1175000110', '1219000150', '1308000500',
            '1308000501', '1308000502', '1370000100', '1370000900', '1370001400',
            '1370001900', '1370004700', '1370006200', '1370008500', '1370008800',
            '1370009200', '1370009810', '1370010700', '1375000310', '1378000110',
            '1379000300', '1379000610', '1760000100', '1760000110', '1850001210',
            '1850002510',
        }),
        'characters': frozenset(),
        'supporters': frozenset(),
    },
    '2026-10-31': {
        'units': frozenset({
            '1200000410', '1200000610', '1200000900', '1200001200', '1200002210',
            '1200002300', '1200002400', '1200002500', '1200002600', '1200002700',
            '1200002800', '1200002900', '1200003000', '1200003500', '1200003510',
            '1200003600', '1200003900', '1200005000', '1230000200', '1230002800',
            '1230003200', '1230003800', '1230004300', '1230004400', '1230004510',
            '1430000100', '1430000350', '1430000400', '1430000800', '1430002310',
            '1430002800', '1430004850', '1430005500', '1430007800', '1431000100',
            '1431001310', '1431001400', '1434000160', '1500000200', '1501001200',
            '1501001400', '1501001650', '1501003010', '1501003400',
        }),
        'characters': frozenset({'1430002602', '1431000100', '1501000103'}),
        'supporters': frozenset(),
    },
    '2026-11-30': {
        'units': frozenset({
            '1099000110', '1101000110', '1110000600', '1114000100', '1114000300',
            '1114000450', '1125000200', '1125001150', '1125003500', '1125004800',
            '1125004900', '1125005300', '1144000150', '1144000300', '1144000400',
            '1144001000', '1150000100', '1150000250',
        }),
        'characters': frozenset({'1125000200', '1150000201'}),
        'supporters': frozenset(),
    },
    '2026-12-23': {
        # In-game notice 2026-12-23 12:00 JST. Ultimate = finalized Amaterasu only.
        # MA forms listed separately on the notice. Earlier Amaterasu stages changed
        # in MD but were not named on the sheet.
        'units': frozenset({
            '1300000200', '1300000900', '1300001000', '1300001100', '1300001300',
            '1300001600', '1300002000', '1300004000', '1300004450', '1300004600',
            '1305000100', '1305000350', '1307000410', '1330000300', '1330000700',
            '1330001100', '1330001500', '1330002100', '1330002600', '1330004300',
            '1330006510', '1330006610', '1336000200', '1339000150', '1342000102',
        }),
        'characters': frozenset({'1300001701', '1305001400'}),
        'supporters': frozenset(),
    },
}

# Compat alias used by older callers / published summary.
OFFICIAL_BALANCE_DATES = {d: 'official' for d in sorted(
    set(OFFICIAL_NOTICE_DATES)
    | set(OFFICIAL_SCOPED)
    | {'2025-10-09', '2025-11-11'}  # curated pre-MD (see CURATED_OFFICIAL)
)}


def _trait_core_sig(tr: dict | None) -> tuple:
    """Player-facing trait identity — ignores TraitType taxonomy renumbers."""
    if not isinstance(tr, dict):
        return ('', '', '', '', '', '')
    return (
        str(tr.get('id') or ''),
        '' if tr.get('value') is None else str(tr.get('value')),
        '' if tr.get('value2') is None else str(tr.get('value2')),
        str(tr.get('cond') or ''),
        str(tr.get('target_cond') or ''),
        str(tr.get('desc_lid') or ''),
    )


def _traits_only_type_remap(from_traits, to_traits) -> bool:
    """True when MD only renumbered TraitType (e.g. 51→86 Support Attack/Counter)."""
    ft = [t for t in (from_traits or []) if isinstance(t, dict)]
    tt = [t for t in (to_traits or []) if isinstance(t, dict)]
    if not ft or not tt or len(ft) != len(tt):
        return False
    fm = {str(t.get('id') or ''): t for t in ft}
    tm = {str(t.get('id') or ''): t for t in tt}
    if set(fm) != set(tm) or not fm:
        return False
    saw_type_change = False
    for tid, a in fm.items():
        b = tm[tid]
        if _trait_core_sig(a) != _trait_core_sig(b):
            return False
        if str(a.get('type')) != str(b.get('type')):
            saw_type_change = True
    return saw_type_change


def _char_entry_has_official_signal(body: dict | None) -> bool:
    """Bandai pilot sheets change EX/ability text — not SpMax / TraitType taxonomy noise."""
    if not isinstance(body, dict):
        return False
    ab = body.get('abilities')
    if not isinstance(ab, dict):
        return False
    for c in ab.get('content') or []:
        if not isinstance(c, dict):
            continue
        if _traits_only_type_remap(c.get('from_traits'), c.get('to_traits')):
            continue
        # Real content edit (values / conds / trait rows added).
        return True
    for k in ('added', 'removed', 'from', 'to'):
        v = ab.get(k)
        if v:
            return True
    return False


def _entity_is_official(date: str, kind: str, eid: str, body: dict | None = None) -> bool:
    """True only for explicitly allowlisted entities (gget-db / notice name lists).

    `body` kept for call-site compat; allowlists are the source of truth — never
    infer official from dump-day fingerprints alone.
    """
    del body  # allowlist-only; heuristics removed on purpose
    scoped = OFFICIAL_SCOPED.get(date)
    if scoped is None:
        return False
    allow = scoped.get(kind)
    if allow == '*':
        return True
    if isinstance(allow, (set, frozenset)):
        return str(eid) in allow
    return False


# Pre-MasterData curated rows (no local dump before 2026-02). LANG-sourced text.
# First known released-UR kit adjustment: UR Support Anavel Gato (1060001500) for GP02A (EX) range.
CURATED_OFFICIAL = [
    {
        'date': '2025-10-09',
        'prev': None,
        'kind': 'character',
        'id': '1060001500',  # UR Anavel Gato (GP02A limited EX range buff)
        'source': 'official_x',  # @ggene_eternal 2025-10-09
        'manual_abilities': [{
            'from': {'EN': 'EX Ability', 'JA': 'EXキャラアビリティ', 'TW': 'EX角色能力', 'HK': 'EX角色能力'},
            'to': {'EN': 'EX Ability', 'JA': 'EXキャラアビリティ', 'TW': 'EX角色能力', 'HK': 'EX角色能力'},
            'from_text': {
                'EN': '(prior — no GP02A physical-range clause)',
                'JA': '（調整前 — 試作2号機(EX)射程上昇なし）',
                'TW': '（調整前 — 無試作2號機(EX)射程提升）',
                'HK': '（調整前 — 無試作2號機(EX)射程提升）',
            },
            'to_text': {
                # data/*/lang/m_trait.json
                'EN': 'When piloting Gundam GP02A (EX),\nincrease max range of Physical Weapon by 1.',
                'JA': '「ガンダム試作2号機(EX)」搭乗時、\n物理武装の最大射程が1上昇',
                'TW': '搭乘「鋼彈試作2號機 (EX)」時，\n物理武裝的最大射程提升1',
                'HK': '搭乘「高達試作2號機 (EX)」時，\n物理武裝的最大射程提升1',
            },
        }],
    },
    {
        'date': '2025-11-11',
        'prev': None,
        'kind': 'unit',
        'id': '1125001250',  # Sinanju (EX) — official bugfix → intended ability
        'source': 'official_x',
        'manual_abilities': [{
            # data/*/lang/m_trait_set_detail.json
            'from': {
                'EN': '(Cond: Vigor) Beam Weapons Max Range Up LV 1',
                'JA': '(テンション条件)ビーム武装最大射程アップ LV1',
                'TW': '(戰意條件) 光束武裝最大射程提升 LV1',
                'HK': '(戰意條件) 鐳射武裝最大射程提升 LV1',
            },
            'to': {
                'EN': '(Cond: Vigor) Physical & Beam Weapons Max Range Up LV 1',
                'JA': '(テンション条件)物理・ビーム武装最大射程アップ LV1',
                'TW': '(戰意條件) 物理、光束武裝最大射程提升 LV1',
                'HK': '(戰意條件) 物理、鐳射武裝最大射程提升 LV1',
            },
            'from_text': {
                'EN': '(Cond: Vigor) Beam Weapons Max Range Up LV 1',
                'JA': '(テンション条件)ビーム武装最大射程アップ LV1',
                'TW': '(戰意條件) 光束武裝最大射程提升 LV1',
                'HK': '(戰意條件) 鐳射武裝最大射程提升 LV1',
            },
            'to_text': {
                'EN': '(Cond: Vigor) Physical & Beam Weapons Max Range Up LV 1',
                'JA': '(テンション条件)物理・ビーム武装最大射程アップ LV1',
                'TW': '(戰意條件) 物理、光束武裝最大射程提升 LV1',
                'HK': '(戰意條件) 物理、鐳射武裝最大射程提升 LV1',
            },
        }],
    },
]

UNIT_STAT_FIELDS = (
    ('Attack', 'SpMaxAttack', 'MaxAttack'),
    ('Defense', 'SpMaxDefense', 'MaxDefense'),
    ('HP', 'SpMaxHp', 'MaxHp'),
    ('EN', 'SpMaxEn', 'MaxEn'),
    ('Mobility', 'SpMaxMobility', 'MaxMobility'),
    ('Move', 'SpMaxMovement', 'MaxMovement'),
)
# Official notices publish LB3 display ATK (SpMax × 1.4), matching detail SP stats.
UNIT_LB3_SCALE_KEYS = frozenset({'Attack', 'Defense', 'HP', 'EN', 'Mobility'})
CHAR_STAT_FIELDS = (
    ('Ranged', 'SpMaxRanged', 'MaxRanged'),
    ('Melee', 'SpMaxMelee', 'MaxMelee'),
    ('Defense', 'SpMaxDefense', 'MaxDefense'),
    ('Reaction', 'SpMaxReaction', 'MaxReaction'),
    ('Awaken', 'SpMaxAwaken', 'MaxAwaken'),
)


def _lb_scale_stat(value, mult=1.4) -> int:
    """Match app.py _lb_scale_stat — integer tenths (e.g. SpMaxAttack×1.4 → notice ATK)."""
    v = int(value or 0)
    tenths = int(round(float(mult) * 10))
    if tenths <= 0:
        return 0
    return (v * tenths) // 10
WEAPON_STATUS_KEYS = (
    'Power', 'En', 'RangeMin', 'RangeMax', 'HitRate', 'CriticalRate',
    'MapWeaponCanUseAfterMove', 'MapWeaponShootingRange', 'MapWeaponEffectRange',
)
# Player-facing weapon sheet fields from m_weapon (not status numerics).
# Attribute = Beam/Physical/Special (WeaponAttributeSetId).
# AttackType = Ranged/Melee/Awaken (AttackAttributeSetId) — notice 武装タイプ.
WEAPON_META_KEYS = (
    ('Attribute', 'WeaponAttributeSetId'),
    ('AttackType', 'AttackAttributeSetId'),
)
# Official shared combat rule: low-HP weapon POWER curve max threshold (f2pggene 2026-11-30).
# m_ingame_coefficient_config IngameCoefficientConfigTypeIndex 56: Value 0 -> 25.
BH_COEFF_LOW_HP_WEAPON_POWER = 56


def load_json(path: str):
    if not os.path.isfile(path):
        return None
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def extract_data_list(data):
    if data is None:
        return []
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for k in ('data', 'Data', 'list', 'List', 'rows', 'Rows'):
            if isinstance(data.get(k), list):
                return data[k]
        for v in data.values():
            if isinstance(v, list) and v and isinstance(v[0], dict):
                return v
    return []


def nid(v, default='0') -> str:
    if v is None:
        return default
    s = str(v).strip()
    return s if s else default


def folder_date(name: str) -> str:
    """MasterData_2026-11-30 or MasterData_2026-11-30-a -> 2026-11-30."""
    m = re.search(r'(20\d{2}-\d{2}-\d{2})', name)
    return m.group(1) if m else name


def list_master_dirs(root: str) -> list[str]:
    if not root or not os.path.isdir(root):
        return []
    out = []
    for name in os.listdir(root):
        if not name.startswith('MasterData_'):
            continue
        path = os.path.join(root, name)
        if os.path.isdir(path):
            out.append(path)
    # Chronological: date then suffix (plain before -a)
    def sort_key(p):
        base = os.path.basename(p)
        d = folder_date(base)
        # plain date folder before dated-a / dateda variants
        suffix = base.split(d, 1)[-1] if d in base else base
        return (d, suffix)
    out.sort(key=sort_key)
    return out


def map_by_id(rows, *id_keys) -> dict[str, dict]:
    out = {}
    for item in rows:
        if not isinstance(item, dict):
            continue
        eid = '0'
        for k in id_keys:
            eid = nid(item.get(k))
            if eid != '0':
                break
        if eid == '0':
            continue
        out[eid] = item
    return out


def load_side(master_dir: str) -> dict[str, Any]:
    unit_status = map_by_id(
        extract_data_list(load_json(os.path.join(master_dir, 'm_unit_status.json'))),
        'Id', 'UnitId', 'id',
    )
    char_status = map_by_id(
        extract_data_list(load_json(os.path.join(master_dir, 'm_character_status.json'))),
        'Id', 'CharacterId', 'id',
    )
    weapon_status = map_by_id(
        extract_data_list(load_json(os.path.join(master_dir, 'm_weapon_status.json'))),
        'Id', 'id',
    )
    weapons = map_by_id(
        extract_data_list(load_json(os.path.join(master_dir, 'm_weapon.json'))),
        'Id', 'id',
    )
    coeff_cfg = {}
    for item in extract_data_list(load_json(os.path.join(master_dir, 'm_ingame_coefficient_config.json'))):
        if not isinstance(item, dict):
            continue
        ti = item.get('IngameCoefficientConfigTypeIndex')
        if ti is None:
            continue
        coeff_cfg[int(ti)] = item.get('Value')

    unit_abil: dict[str, list[str]] = {}
    for item in extract_data_list(load_json(os.path.join(master_dir, 'm_unit_ability_set.json'))):
        if not isinstance(item, dict):
            continue
        uid = nid(item.get('UnitId') or item.get('unitId'))
        aid = nid(item.get('AbilityId') or item.get('abilityId'))
        if uid == '0' or aid == '0':
            continue
        sort = int(item.get('SortOrder') or 0)
        unit_abil.setdefault(uid, []).append((sort, aid))
    for k, rows in unit_abil.items():
        rows.sort(key=lambda x: x[0])
        unit_abil[k] = [a for _, a in rows]

    char_abil: dict[str, list[str]] = {}
    # All AbilityId + SpAbilityId refs (for in-place EX trait tweaks that keep the same slot ids).
    char_abil_refs: dict[str, list[str]] = {}
    for item in extract_data_list(load_json(os.path.join(master_dir, 'm_character_ability_set.json'))):
        if not isinstance(item, dict):
            continue
        cid = nid(item.get('CharacterId') or item.get('characterId'))
        if cid == '0':
            continue
        aid = nid(item.get('AbilityId') or item.get('abilityId'))
        sp = nid(item.get('SpAbilityId') or item.get('spAbilityId') or '0')
        eff = sp if sp and sp != '0' else aid
        if not eff or eff == '0':
            continue
        sort = int(item.get('SortOrder') or 0)
        char_abil.setdefault(cid, []).append((sort, eff))
        refs = char_abil_refs.setdefault(cid, [])
        for x in (aid, sp):
            if x and x != '0' and x not in refs:
                refs.append(x)
    for k, rows in char_abil.items():
        rows.sort(key=lambda x: x[0])
        char_abil[k] = [a for _, a in rows]

    abilities = map_by_id(
        extract_data_list(load_json(os.path.join(master_dir, 'm_ability.json'))),
        'Id', 'id',
    )
    trait_set_members: dict[str, list[str]] = {}
    for item in extract_data_list(load_json(os.path.join(master_dir, 'm_trait_set.json'))):
        if not isinstance(item, dict):
            continue
        sid = nid(item.get('Id') or item.get('id'))
        tid = nid(item.get('TraitId') or item.get('traitId'))
        if sid == '0' or tid == '0':
            continue
        trait_set_members.setdefault(sid, [])
        if tid not in trait_set_members[sid]:
            trait_set_members[sid].append(tid)
    for sid in trait_set_members:
        trait_set_members[sid] = sorted(trait_set_members[sid], key=lambda x: int(x) if x.isdigit() else x)
    traits = map_by_id(
        extract_data_list(load_json(os.path.join(master_dir, 'm_trait.json'))),
        'Id', 'id',
    )

    unit_wpn: dict[str, list[str]] = {}
    for item in extract_data_list(load_json(os.path.join(master_dir, 'm_unit_weapon.json'))):
        if not isinstance(item, dict):
            continue
        uid = nid(item.get('UnitId') or item.get('unitId'))
        wid = nid(item.get('WeaponId') or item.get('weaponId'))
        if uid == '0' or wid == '0':
            continue
        sort = int(item.get('SortOrder') or item.get('Slot') or 0)
        unit_wpn.setdefault(uid, []).append((sort, wid))
    for k, rows in unit_wpn.items():
        rows.sort(key=lambda x: x[0])
        unit_wpn[k] = [w for _, w in rows]

    unit_main: dict[str, str] = {}
    unit_rarity: dict[str, str] = {}
    unit_ult: set[str] = set()
    for item in extract_data_list(load_json(os.path.join(master_dir, 'm_unit.json'))):
        if not isinstance(item, dict):
            continue
        uid = nid(item.get('Id') or item.get('id'))
        if uid == '0':
            continue
        mid = nid(item.get('MainUnitId') or item.get('mainUnitId') or uid)
        unit_main[uid] = mid if mid and mid != '0' else uid
        unit_rarity[uid] = nid(item.get('RarityTypeIndex') or item.get('rarityTypeIndex') or '0')
        ult_raw = item.get('IsUltimateDevelopment') or item.get('isUltimateDevelopment')
        if ult_raw in (True, 1, '1', 'true', 'True'):
            unit_ult.add(uid)

    weapon_growth: dict[str, dict[str, str]] = {}
    for item in extract_data_list(load_json(os.path.join(master_dir, 'm_weapon_level_growth_pattern_set.json'))):
        if not isinstance(item, dict):
            continue
        sid = nid(item.get('Id') or item.get('id'))
        if sid == '0':
            continue
        weapon_growth[sid] = {
            'trait_set': nid(item.get('WeaponTraitChangePatternSetId')),
            'status_set': nid(item.get('WeaponStatusChangePatternSetId')),
        }
    weapon_trait_levels: dict[str, dict[int, list[str]]] = {}
    for item in extract_data_list(load_json(os.path.join(master_dir, 'm_weapon_trait_change_pattern.json'))):
        if not isinstance(item, dict):
            continue
        sid = nid(item.get('WeaponTraitChangePatternSetId'))
        tid = nid(item.get('WeaponTraitId'))
        if sid == '0' or tid == '0':
            continue
        try:
            lv = int(item.get('CurrentWeaponLevel') or 1)
            slot = int(item.get('SlotNumber') or 0)
        except (TypeError, ValueError):
            continue
        weapon_trait_levels.setdefault(sid, {}).setdefault(lv, []).append((slot, tid))
    for sid, levels in weapon_trait_levels.items():
        for lv, rows in list(levels.items()):
            rows.sort()
            seen = []
            for _, tid in rows:
                if tid not in seen:
                    seen.append(tid)
            levels[lv] = seen

    unit_tags: dict[str, list[str]] = {}
    for item in extract_data_list(load_json(os.path.join(master_dir, 'm_unit_lineage.json'))):
        if not isinstance(item, dict):
            continue
        uid = nid(item.get('UnitId') or item.get('unitId'))
        lid = nid(item.get('LineageId') or item.get('lineageId'))
        if uid != '0' and lid != '0':
            unit_tags.setdefault(uid, [])
            if lid not in unit_tags[uid]:
                unit_tags[uid].append(lid)

    char_tags: dict[str, list[str]] = {}
    for item in extract_data_list(load_json(os.path.join(master_dir, 'm_character_lineage.json'))):
        if not isinstance(item, dict):
            continue
        cid = nid(item.get('CharacterId') or item.get('characterId'))
        lid = nid(item.get('LineageId') or item.get('lineageId'))
        if cid != '0' and lid != '0':
            char_tags.setdefault(cid, [])
            if lid not in char_tags[cid]:
                char_tags[cid].append(lid)

    supporters = map_by_id(
        extract_data_list(load_json(os.path.join(master_dir, 'm_supporter.json'))),
        'Id', 'id',
    )
    leader_skills = map_by_id(
        extract_data_list(load_json(os.path.join(master_dir, 'm_supporter_leader_skill.json'))),
        'Id', 'id',
    )
    active_skills = map_by_id(
        extract_data_list(load_json(os.path.join(master_dir, 'm_supporter_active_skill.json'))),
        'Id', 'id',
    )
    leader_trait = map_by_id(
        extract_data_list(load_json(os.path.join(master_dir, 'm_supporter_leader_skill_trait_content.json'))),
        'Id', 'id',
    )
    # leader content rows keyed by set id → sorted trait set ids + desc lids
    leader_content: dict[str, list[tuple]] = {}
    for item in extract_data_list(load_json(os.path.join(master_dir, 'm_supporter_leader_skill_content.json'))):
        if not isinstance(item, dict):
            continue
        sid = nid(item.get('SupporterLeaderSkillContentSetId'))
        if sid == '0':
            continue
        sort = int(item.get('SortOrder') or 0)
        leader_content.setdefault(sid, []).append((
            sort,
            nid(item.get('SupporterLeaderSkillTraitSetId')),
            nid(item.get('DescriptionLanguageId')),
            nid(item.get('TraitConditionSetId')),
        ))
    for k, rows in leader_content.items():
        rows.sort(key=lambda x: x[0])
        leader_content[k] = [(a, b, c) for _, a, b, c in rows]

    return {
        'unit_status': unit_status,
        'char_status': char_status,
        'weapon_status': weapon_status,
        'weapons': weapons,
        'coeff_cfg': coeff_cfg,
        'unit_abil': unit_abil,
        'char_abil': char_abil,
        'char_abil_refs': char_abil_refs,
        'abilities': abilities,
        'trait_set_members': trait_set_members,
        'traits': traits,
        'unit_wpn': unit_wpn,
        'unit_main': unit_main,
        'unit_rarity': unit_rarity,
        'unit_ult': unit_ult,
        'weapon_growth': weapon_growth,
        'weapon_trait_levels': weapon_trait_levels,
        'unit_tags': unit_tags,
        'char_tags': char_tags,
        'supporters': supporters,
        'leader_skills': leader_skills,
        'active_skills': active_skills,
        'leader_trait': leader_trait,
        'leader_content': leader_content,
    }


def _stat_diffs(
    old_row: dict | None,
    new_row: dict | None,
    fields,
    *,
    lb3_scale: bool = False,
    prefer_max: bool = False,
) -> list[dict]:
    if not old_row or not new_row:
        return []
    out = []
    for label, sp_key, max_key in fields:
        # Units: SP max is the notice ATK path (LB3 ×1.4 applied by caller).
        # Characters: official sheets publish LV-max (Max*), which can move while SpMax stays put.
        o_sp = old_row.get(sp_key)
        n_sp = new_row.get(sp_key)
        o_max = old_row.get(max_key)
        n_max = new_row.get(max_key)
        use_sp = o_sp is not None or n_sp is not None
        if prefer_max and (o_max is not None or n_max is not None):
            ov = int(o_max or 0)
            nv = int(n_max or 0)
            field = max_key
            if ov == nv and use_sp:
                ov = int(o_sp or 0)
                nv = int(n_sp or 0)
                field = sp_key
        elif use_sp:
            ov = int(o_sp or o_max or 0)
            nv = int(n_sp or n_max or 0)
            field = sp_key
        else:
            ov = int(o_max or 0)
            nv = int(n_max or 0)
            field = max_key
        if ov == nv:
            continue
        if lb3_scale and label in UNIT_LB3_SCALE_KEYS:
            ov, nv = _lb_scale_stat(ov), _lb_scale_stat(nv)
            if ov == nv:
                continue
        out.append({'key': label, 'from': ov, 'to': nv, 'field': field})
    return out


def _list_change_is_addition_only(ch: dict | None) -> bool:
    """True when ids were only appended (no removals) — new slots, not 性能調整."""
    if not isinstance(ch, dict):
        return False
    fr = [str(x) for x in (ch.get('from') or [])]
    to = [str(x) for x in (ch.get('to') or [])]
    added = ch.get('added')
    removed = ch.get('removed')
    if added is None:
        added = [x for x in to if x not in fr]
    if removed is None:
        removed = [x for x in fr if x not in to]
    return bool(added) and not removed


def _is_new_character_kit(entry: dict) -> bool:
    """True when MD filled an empty kit (new release), not a balance patch.

    Official Nov-30 notice only lists ability tweaks (e.g. Riddhe / Lane Aim) —
    Quess-style empty→full abilities + mass tags are Challenge unlocks, not 性能調整.
    """
    ab = entry.get('abilities')
    if not isinstance(ab, dict):
        return False
    # In-place EX trait edits keep the same ability ids — never treat as new kit.
    if ab.get('content'):
        return False
    if not (ab.get('from') or []) and (ab.get('to') or []):
        return True
    # Ability slots only appended (Previous —) while nothing else combat-facing changed.
    keys = {k for k in entry.keys() if k not in ('date', 'prev', 'official')}
    if keys <= {'abilities', 'tags'} and _list_change_is_addition_only(ab):
        return True
    return False


def _strip_addition_only_weapons(entry: dict) -> dict:
    """Drop newly added weapon slots (e.g. ULT Funnels) — keep real weapon status edits."""
    w = entry.get('weapons')
    if not isinstance(w, dict):
        return entry
    slots = w.get('slots')
    if isinstance(slots, dict) and _list_change_is_addition_only(slots):
        w = dict(w)
        w.pop('slots', None)
        if not w.get('status'):
            entry = {k: v for k, v in entry.items() if k != 'weapons'}
        else:
            entry = dict(entry)
            entry['weapons'] = w
    return entry


def _strip_addition_only_abilities(entry: dict) -> dict:
    """Drop ability slot appends; keep in-place trait content diffs."""
    ab = entry.get('abilities')
    if not isinstance(ab, dict):
        return entry
    if ab.get('content'):
        if _list_change_is_addition_only(ab) or (ab.get('from') or ab.get('to')):
            # Keep content; drop slot list if it was append-only.
            if _list_change_is_addition_only(ab):
                entry = dict(entry)
                entry['abilities'] = {'content': ab.get('content')}
        return entry
    if _list_change_is_addition_only(ab):
        entry = {k: v for k, v in entry.items() if k != 'abilities'}
    return entry


def _ability_trait_fingerprint(side: dict, ability_id: str) -> list[dict] | None:
    """Compact trait membership + key fields for one ability id (None if missing)."""
    ab = (side.get('abilities') or {}).get(ability_id)
    if not ab:
        return None
    tsid = nid(ab.get('TraitSetId'))
    members = (side.get('trait_set_members') or {}).get(tsid) or []
    out = []
    traits = side.get('traits') or {}
    for tid in members:
        tr = traits.get(tid) or {}
        out.append({
            'id': tid,
            'type': tr.get('TraitTypeIndex'),
            'value': tr.get('TraitValue'),
            'value2': tr.get('TraitValue2'),
            'cond': nid(tr.get('ActiveConditionSetId')),
            'target_cond': nid(tr.get('TargetConditionSetId')),
            'desc_lid': nid(tr.get('DescriptionLanguageId')),
        })
    return out


def _char_ability_content_diffs(old_side: dict, new_side: dict, cid: str) -> list[dict]:
    """Detect EX/ability effect edits that keep the same AbilityId (official char notices)."""
    refs = sorted(
        set((old_side.get('char_abil_refs') or {}).get(cid) or [])
        | set((new_side.get('char_abil_refs') or {}).get(cid) or [])
    )
    out = []
    for aid in refs:
        ofp = _ability_trait_fingerprint(old_side, aid)
        nfp = _ability_trait_fingerprint(new_side, aid)
        if ofp is None or nfp is None:
            continue
        if ofp == nfp:
            continue
        # TraitType-only renumbers (51→86 etc.) are taxonomy, not Bandai pilot sheets.
        if _traits_only_type_remap(ofp, nfp):
            continue
        out.append({'id': aid, 'from_traits': ofp, 'to_traits': nfp})
    return out


def _id_list_change(old_ids: list[str] | None, new_ids: list[str] | None) -> dict | None:
    oa = [str(x) for x in (old_ids or [])]
    na = [str(x) for x in (new_ids or [])]
    if oa == na:
        return None
    return {
        'from': oa,
        'to': na,
        'added': [x for x in na if x not in oa],
        'removed': [x for x in oa if x not in na],
    }


def _tag_change(old_tags: list[str] | None, new_tags: list[str] | None) -> dict | None:
    oa = list(old_tags or [])
    na = list(new_tags or [])
    if oa == na:
        return None
    return {
        'from': oa,
        'to': na,
        'added': [x for x in na if x not in oa],
        'removed': [x for x in oa if x not in na],
    }


def _weapon_max_trait_ids(side: dict | None, weapon_id: str) -> list[str]:
    """Max weapon-LV trait ids, honoring OverrideWeaponTraitChangePatternSetId."""
    if not side or not weapon_id:
        return []
    ws = (side.get('weapon_status') or {}).get(weapon_id) or {}
    override = nid(ws.get('OverrideWeaponTraitChangePatternSetId'), '0')
    growth_id = nid(ws.get('WeaponLevelGrowthPatternSetId'), '0')
    growth = (side.get('weapon_growth') or {}).get(growth_id) or {}
    set_id = override if override not in ('', '0') else (growth.get('trait_set') or '0')
    levels = (side.get('weapon_trait_levels') or {}).get(set_id) or {}
    if not levels:
        return []
    return list(levels[max(levels)])


def _weapon_payload_diffs(
    old_wids: list[str],
    new_wids: list[str],
    old_ws: dict,
    new_ws: dict,
    old_weapons: dict | None = None,
    new_weapons: dict | None = None,
    old_side: dict | None = None,
    new_side: dict | None = None,
) -> list[dict]:
    """Per-weapon status + attribute/type diffs for weapons that exist on both sides."""
    out = []
    common = set(old_wids or []) & set(new_wids or [])
    old_weapons = old_weapons or {}
    new_weapons = new_weapons or {}
    for wid in sorted(common):
        o = old_ws.get(wid) or {}
        n = new_ws.get(wid) or {}
        changes = []
        for k in WEAPON_STATUS_KEYS:
            ov, nv = o.get(k), n.get(k)
            if ov is None and nv is None:
                continue
            # normalize bools / numbers / strings
            if isinstance(ov, bool) or isinstance(nv, bool):
                ob, nb = bool(ov), bool(nv)
                if ob != nb:
                    changes.append({'key': k, 'from': ob, 'to': nb})
            else:
                try:
                    oi = int(ov) if ov not in (None, '') else None
                    ni = int(nv) if nv not in (None, '') else None
                    if oi is not None and ni is not None and oi != ni:
                        changes.append({'key': k, 'from': oi, 'to': ni})
                        continue
                except (TypeError, ValueError):
                    pass
                os_, ns_ = '' if ov is None else str(ov), '' if nv is None else str(nv)
                if os_ != ns_:
                    changes.append({'key': k, 'from': os_, 'to': ns_})
        ow = old_weapons.get(wid) or {}
        nw = new_weapons.get(wid) or {}
        for label, field in WEAPON_META_KEYS:
            ov, nv = ow.get(field), nw.get(field)
            if ov is None and nv is None:
                continue
            os_, ns_ = nid(ov, ''), nid(nv, '')
            if os_ != ns_:
                changes.append({'key': label, 'from': os_, 'to': ns_, 'field': field})
        old_traits = _weapon_max_trait_ids(old_side, wid)
        new_traits = _weapon_max_trait_ids(new_side, wid)
        if old_traits != new_traits and (old_traits or new_traits):
            changes.append({'key': 'Effect', 'from': old_traits, 'to': new_traits})
        if changes:
            out.append({'id': wid, 'changes': changes})
    return out


def _coeff_global_diffs(old_side: dict, new_side: dict) -> list[dict]:
    """Shared combat-rule changes (not per-unit) — official notice effect sections."""
    out = []
    o = (old_side.get('coeff_cfg') or {}).get(BH_COEFF_LOW_HP_WEAPON_POWER)
    n = (new_side.get('coeff_cfg') or {}).get(BH_COEFF_LOW_HP_WEAPON_POWER)
    if o is None and n is None:
        return out
    try:
        oi = int(o) if o is not None else None
        ni = int(n) if n is not None else None
    except (TypeError, ValueError):
        return out
    # Skip first-seen / missing rows — only real before→after rule edits (e.g. 0→25).
    if oi is None or ni is None or oi == ni:
        return out
    out.append({
        'id': f'coeff_{BH_COEFF_LOW_HP_WEAPON_POWER}',
        'kind': 'weapon_effect_rule',
        'key': 'low_hp_weapon_power_max_at_hp_pct',
        'from': oi,
        'to': ni,
        'official': True,
    })
    return out


def _supporter_skill_sig(sid: str, side: dict) -> dict:
    """Compact fingerprint of leader/active skills for a supporter id."""
    leaders = []
    for lid, row in sorted(side['leader_skills'].items()):
        if not (lid == sid or lid.startswith(sid)):
            continue
        set_id = nid(row.get('SupporterLeaderSkillContentSetId'))
        content = side['leader_content'].get(set_id) or []
        trait_vals = []
        for trait_set_id, desc_lid, cond in content:
            # trait content ids often equal trait set; record Value when present
            tr = side['leader_trait'].get(trait_set_id) or {}
            trait_vals.append({
                'trait_set': trait_set_id,
                'desc_lid': desc_lid,
                'cond': cond,
                'value': tr.get('Value'),
                'type': tr.get('TraitTypeIndex'),
            })
        leaders.append({
            'id': lid,
            'desc_lid': nid(row.get('DescriptionLanguageId')),
            'set': set_id,
            'traits': trait_vals,
        })
    actives = []
    for aid, row in sorted(side['active_skills'].items()):
        if not (aid == sid or aid.startswith(sid)):
            continue
        actives.append({
            'id': aid,
            'desc_lid': nid(row.get('DescriptionLanguageId')),
            'name_lid': nid(row.get('NameLanguageId')),
            'set': nid(row.get('SupporterActiveSkillTraitContentSetId')),
            'range': row.get('EffectRange'),
        })
    return {'leaders': leaders, 'actives': actives}


def diff_pair(old_side: dict, new_side: dict, patch_date: str, prev_date: str) -> dict:
    units: dict[str, dict] = {}
    chars: dict[str, dict] = {}
    supporters: dict[str, dict] = {}

    # Units — only ids present in both status maps (existed before)
    for uid, nrow in new_side['unit_status'].items():
        orow = old_side['unit_status'].get(uid)
        if orow is None:
            continue
        entry: dict[str, Any] = {}
        is_ult = uid in (new_side.get('unit_ult') or set())
        # Ultimate notice stats are final-stage / max LV, not LB3 ×1.4.
        stats = _stat_diffs(orow, nrow, UNIT_STAT_FIELDS, lb3_scale=not is_ult)
        if stats:
            entry['stats'] = stats
        ab = _id_list_change(old_side['unit_abil'].get(uid), new_side['unit_abil'].get(uid))
        if ab:
            entry['abilities'] = ab
        ow = old_side['unit_wpn'].get(uid) or []
        nw = new_side['unit_wpn'].get(uid) or []
        wlist = _id_list_change(ow, nw)
        wpay = _weapon_payload_diffs(
            ow, nw,
            old_side['weapon_status'], new_side['weapon_status'],
            old_side.get('weapons') or {}, new_side.get('weapons') or {},
            old_side, new_side,
        )
        if wlist or wpay:
            weapons: dict[str, Any] = {}
            if wlist:
                weapons['slots'] = wlist
            if wpay:
                weapons['status'] = wpay
            entry['weapons'] = weapons
        tags = _tag_change(old_side['unit_tags'].get(uid), new_side['unit_tags'].get(uid))
        if tags:
            entry['tags'] = tags
        entry = _strip_addition_only_weapons(entry)
        ab_u = entry.get('abilities')
        if isinstance(ab_u, dict):
            entry = _strip_addition_only_abilities(entry)
        # Tags-only rows are taxonomy noise for this archive (official lists combat changes).
        if not entry or _is_tags_only(entry):
            continue
        # Non-playable shells (RarityTypeIndex 0) share names with real kits — e.g. Wing Zero EW EX duplicate.
        rarity = (new_side.get('unit_rarity') or {}).get(uid) or '0'
        if rarity in ('0', ''):
            continue
        # Drop transform-alternate pure slot shuffles (same player-facing kit listed twice).
        if _is_pure_weapon_reorder(entry) and _is_transform_alternate(new_side, uid):
            continue
        units[uid] = entry

    for cid, nrow in new_side['char_status'].items():
        orow = old_side['char_status'].get(cid)
        if orow is None:
            continue
        entry = {}
        stats = _stat_diffs(orow, nrow, CHAR_STAT_FIELDS, prefer_max=True)
        if stats:
            entry['stats'] = stats
        ab = _id_list_change(old_side['char_abil'].get(cid), new_side['char_abil'].get(cid))
        content = _char_ability_content_diffs(old_side, new_side, cid)
        if ab or content:
            ab_out = dict(ab) if ab else {}
            if content:
                ab_out['content'] = content
            entry['abilities'] = ab_out
        tags = _tag_change(old_side['char_tags'].get(cid), new_side['char_tags'].get(cid))
        if tags:
            entry['tags'] = tags
        entry = _strip_addition_only_abilities(entry)
        if not entry or _is_tags_only(entry) or _is_new_character_kit(entry):
            continue
        chars[cid] = entry

    for sid, nrow in new_side['supporters'].items():
        orow = old_side['supporters'].get(sid)
        if orow is None:
            continue
        entry = {}
        stats = []
        for label, key in (('HP', 'MaxHpAdditionValue'), ('Attack', 'MaxAttackAdditionValue')):
            ov, nv = int(orow.get(key) or 0), int(nrow.get(key) or 0)
            if ov != nv:
                stats.append({'key': label, 'from': ov, 'to': nv, 'field': key})
        if stats:
            entry['stats'] = stats
        o_sig = _supporter_skill_sig(sid, old_side)
        n_sig = _supporter_skill_sig(sid, new_side)
        if o_sig != n_sig:
            entry['skills'] = {'from': o_sig, 'to': n_sig}
        if entry:
            supporters[sid] = entry

    for uid, body in units.items():
        body['official'] = _entity_is_official(patch_date, 'units', uid, body)
    for cid, body in chars.items():
        body['official'] = _entity_is_official(patch_date, 'characters', cid, body)
    for sid, body in supporters.items():
        body['official'] = _entity_is_official(patch_date, 'supporters', sid, body)
    any_official = any(
        b.get('official')
        for bucket in (units, chars, supporters)
        for b in bucket.values()
    )
    globals_ = _coeff_global_diffs(old_side, new_side)
    # Global official rules count even with no entity rows that day.
    if globals_ and any(g.get('official') for g in globals_):
        any_official = True
    if not units and not chars and not supporters and not globals_:
        return {}
    patch = {
        'date': patch_date,
        'prev': prev_date,
        'official': bool(any_official),
        'units': units,
        'characters': chars,
        'supporters': supporters,
        'globals': globals_,
        'counts': {
            'units': len(units),
            'characters': len(chars),
            'supporters': len(supporters),
            'globals': len(globals_),
        },
    }
    return patch


def _is_tags_only(body: dict) -> bool:
    keys = {k for k in body.keys() if k not in ('date', 'prev', 'official')}
    return keys == {'tags'}


def _is_transform_alternate(side: dict, uid: str) -> bool:
    mid = (side.get('unit_main') or {}).get(uid) or uid
    return bool(mid) and mid != uid


def _is_pure_weapon_reorder(entry: dict) -> bool:
    """True when the only change is reordering the same weapon ids across slots.

    Transform forms (e.g. Wing Zero EW EX ↔ flight) often get a mirrored slot swap and
    would otherwise show as two identical-looking kits in the archive.
    """
    keys = {k for k in entry.keys() if k not in ('date', 'prev', 'official')}
    if keys != {'weapons'}:
        return False
    w = entry.get('weapons') or {}
    if w.get('status'):
        return False
    slots = w.get('slots') or {}
    if not isinstance(slots, dict):
        return False
    if slots.get('added') or slots.get('removed'):
        return False
    return bool(slots.get('from')) and bool(slots.get('to'))


def _is_ability_content_only(body: dict) -> bool:
    """True when the only signal is in-place ability trait edits (no slot/stat/tag change)."""
    keys = {k for k in body.keys() if k not in ('date', 'prev', 'official')}
    if keys != {'abilities'}:
        return False
    ab = body.get('abilities')
    if not isinstance(ab, dict):
        return False
    if ab.get('from') or ab.get('to'):
        return False
    return bool(ab.get('content'))


def _filter_bulk_taxonomy_noise(patches: list[dict]) -> list[dict]:
    """Drop tags-only / mass ability-content rows when a dump mass-touched many kits.

    Real balance patches keep stats / abilities / weapons (and tags paired with those).
    Bulk lineage rolls (e.g. 7001 on 1000+ units) are not player-facing balance history.
    Schema-wide trait reshuffles that hit hundreds of EX kits in one dump are also noise.
    """
    out = []
    for p in patches:
        units = dict(p.get('units') or {})
        chars = dict(p.get('characters') or {})
        supporters = dict(p.get('supporters') or {})
        unit_tags_only = sum(1 for b in units.values() if _is_tags_only(b))
        char_tags_only = sum(1 for b in chars.values() if _is_tags_only(b))
        char_content_only = sum(1 for b in chars.values() if _is_ability_content_only(b))
        drop_unit_tags = unit_tags_only >= 40
        drop_char_tags = char_tags_only >= 40
        drop_char_content = char_content_only >= 40
        if drop_unit_tags:
            units = {k: v for k, v in units.items() if not _is_tags_only(v)}
        if drop_char_tags:
            chars = {k: v for k, v in chars.items() if not _is_tags_only(v)}
        if drop_char_content:
            chars = {k: v for k, v in chars.items() if not _is_ability_content_only(v)}
        if not units and not chars and not supporters:
            continue
        q = dict(p)
        q['units'] = units
        q['characters'] = chars
        q['supporters'] = supporters
        q['counts'] = {
            'units': len(units),
            'characters': len(chars),
            'supporters': len(supporters),
        }
        if drop_unit_tags or drop_char_tags or drop_char_content:
            q['filtered_bulk_tags'] = {
                'units': bool(drop_unit_tags),
                'characters': bool(drop_char_tags),
                'character_ability_content': bool(drop_char_content),
            }
        out.append(q)
    return out


def _merge_curated(by_id: dict) -> None:
    """Inject pre-MD official one-offs (Gato/GP02A, Sinanju, …) into the index."""
    kind_key = {'unit': 'units', 'character': 'characters', 'supporter': 'supporters'}
    for c in CURATED_OFFICIAL:
        bucket = kind_key.get(c.get('kind') or '')
        eid = str(c.get('id') or '')
        if not bucket or not eid:
            continue
        row = {
            'date': c['date'],
            'prev': c.get('prev'),
            'official': True,
            'source': c.get('source') or 'curated',
            'manual_abilities': c.get('manual_abilities') or [],
        }
        rows = by_id[bucket].setdefault(eid, [])
        # Replace same-date curated if rebuilding; else append.
        rows = [r for r in rows if r.get('date') != c['date'] or not r.get('manual_abilities')]
        rows.append(row)
        by_id[bucket][eid] = rows


def index_by_entity(patches: list[dict]) -> dict:
    units: dict[str, list] = {}
    chars: dict[str, list] = {}
    supporters: dict[str, list] = {}
    for p in patches:
        for uid, body in (p.get('units') or {}).items():
            row = {
                'date': p['date'],
                'prev': p.get('prev'),
                'official': bool(body.get('official', p.get('official'))),
            }
            row.update({k: v for k, v in body.items() if k != 'official'})
            row['official'] = bool(body.get('official', p.get('official')))
            units.setdefault(uid, []).append(row)
        for cid, body in (p.get('characters') or {}).items():
            row = {
                'date': p['date'],
                'prev': p.get('prev'),
                'official': bool(body.get('official', p.get('official'))),
            }
            row.update({k: v for k, v in body.items() if k != 'official'})
            row['official'] = bool(body.get('official', p.get('official')))
            chars.setdefault(cid, []).append(row)
        for sid, body in (p.get('supporters') or {}).items():
            row = {
                'date': p['date'],
                'prev': p.get('prev'),
                'official': bool(body.get('official', p.get('official'))),
            }
            row.update({k: v for k, v in body.items() if k != 'official'})
            row['official'] = bool(body.get('official', p.get('official')))
            supporters.setdefault(sid, []).append(row)
    # Newest first within each entity
    for bucket in (units, chars, supporters):
        for eid in bucket:
            bucket[eid].sort(key=lambda r: r.get('date') or '', reverse=True)
    return {
        'units': units,
        'characters': chars,
        'supporters': supporters,
    }


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root', default=DEFAULT_MD_ROOT, help='Folder containing MasterData_* dumps')
    ap.add_argument(
        '--out',
        default=os.path.join(ROOT, 'data', 'published', 'balance_history.json'),
    )
    ap.add_argument('--since', default='', help='Only include patches on/after YYYY-MM-DD')
    ap.add_argument('--until', default='', help='Only include patches on/before YYYY-MM-DD')
    args = ap.parse_args()
    root = os.path.abspath(args.root)
    dirs = list_master_dirs(root)
    if len(dirs) < 2:
        print(f'Need at least 2 MasterData_* under {root}', file=sys.stderr)
        return 1

    print(f'Scanning {len(dirs)} MasterData folders under {root}', flush=True)
    patches: list[dict] = []
    prev_path = dirs[0]
    prev_side = load_side(prev_path)
    prev_name = os.path.basename(prev_path)
    for path in dirs[1:]:
        name = os.path.basename(path)
        patch_date = folder_date(name)
        prev_date = folder_date(prev_name)
        if args.since and patch_date < args.since:
            prev_path, prev_name = path, name
            prev_side = load_side(path)
            continue
        if args.until and patch_date > args.until:
            break
        print(f'  Diff {prev_name} → {name} …', flush=True)
        new_side = load_side(path)
        patch = diff_pair(prev_side, new_side, patch_date, prev_date)
        if patch:
            c = patch['counts']
            print(
                f'    + units={c["units"]} chars={c["characters"]} '
                f'supporters={c["supporters"]} official={patch["official"]}',
                flush=True,
            )
            patches.append(patch)
        prev_path, prev_name, prev_side = path, name, new_side

    patches = _filter_bulk_taxonomy_noise(patches)
    by_id = index_by_entity(patches)
    _merge_curated(by_id)
    # Re-sort after curated inject.
    for bucket in (by_id['units'], by_id['characters'], by_id['supporters']):
        for eid in bucket:
            bucket[eid].sort(key=lambda r: r.get('date') or '', reverse=True)
    official_dates = sorted(OFFICIAL_BALANCE_DATES.keys())
    # Patch summary: mark curated-only dates too.
    patch_summaries = [
        {
            'date': p['date'],
            'prev': p['prev'],
            'official': p['official'],
            'counts': p['counts'],
        }
        for p in patches
    ]
    for c in CURATED_OFFICIAL:
        if not any(s['date'] == c['date'] for s in patch_summaries):
            patch_summaries.append({
                'date': c['date'],
                'prev': c.get('prev'),
                'official': True,
                'counts': {'units': 0, 'characters': 0, 'supporters': 0, 'curated': 1},
            })
    patch_summaries.sort(key=lambda s: s['date'] or '')
    globals_by_date = {}
    for p in patches:
        g = [x for x in (p.get('globals') or []) if x.get('official')]
        if g:
            globals_by_date[p['date']] = g
    payload = {
        'version': 1,
        'built_at': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
        'source_root': root,
        'sources': [os.path.basename(p) for p in dirs],
        'patch_count': len(patches),
        'entity_counts': {
            'units': len(by_id['units']),
            'characters': len(by_id['characters']),
            'supporters': len(by_id['supporters']),
        },
        'official_dates': official_dates,
        'patches': patch_summaries,
        'globals': globals_by_date,
        'units': by_id['units'],
        'characters': by_id['characters'],
        'supporters': by_id['supporters'],
    }
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, 'w', encoding='utf-8') as f:
        json.dump(payload, f, ensure_ascii=False, separators=(',', ':'))
    size_mb = os.path.getsize(args.out) / (1024 * 1024)
    print(
        f'Wrote {args.out} ({size_mb:.2f} MB) — '
        f'{payload["entity_counts"]} across {len(patches)} patch transitions',
        flush=True,
    )
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
