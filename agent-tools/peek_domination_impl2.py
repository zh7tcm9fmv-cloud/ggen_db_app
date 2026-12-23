# -*- coding: utf-8 -*-
import json, os

def load(p):
    return json.load(open(p, encoding='utf-8'))

# lineage 1006
lin = load(r'data/EN/master/m_lineage.json')
print('lineage sample', lin[0] if isinstance(lin, list) else list(lin)[:3])
rows = lin if isinstance(lin, list) else lin.get('data') or lin.get('list') or []
if isinstance(lin, dict) and not rows:
    # try first list value
    for v in lin.values():
        if isinstance(v, list):
            rows = v
            break
print('lineage count', len(rows) if isinstance(rows, list) else type(rows))

# print a few ids around 1006
ids_wanted = {1006, 1092, 1011}

def extract_list(d):
    if isinstance(d, list):
        return d
    if isinstance(d, dict):
        for k in ('data', 'list', 'items', 'rows'):
            if isinstance(d.get(k), list):
                return d[k]
        # dumped as {id: row}?
        vals = list(d.values())
        if vals and isinstance(vals[0], dict) and 'Id' in vals[0]:
            return vals
    return []

lin_rows = extract_list(lin)
print('lineage rows', len(lin_rows))
for r in lin_rows:
    rid = r.get('Id') or r.get('id')
    if rid in ids_wanted:
        print('lineage', r)

# LANG lineage
for loc in ['EN', 'JA', 'TW', 'HK']:
    lang = load(rf'data/{loc}/lang/m_lineage.json')
    lrows = extract_list(lang)
    print('---', loc, 'lineage lang', len(lrows), 'sample', lrows[0] if lrows else None)
    # lineage lang ids?
    for r in lrows:
        rid = r.get('id') or r.get('Id')
        val = r.get('value') or r.get('Value')
        if str(rid) in ('1006',) or (val and '1006' in str(val)):
            print(loc, r)

# print lineage master row keys
if lin_rows:
    print('lineage keys', list(lin_rows[0].keys()))
    print('first 3', lin_rows[:3])

# map restriction sets used by domination
gc = extract_list(load(r'data/EN/master/m_stage_sortie_restriction_set_group_content.json'))
sc = extract_list(load(r'data/EN/master/m_stage_sortie_restriction_set_content.json'))
sets = {130031,130032,130033,130034,130035,130036,130037,130041,130042,130043,130044,130046,900007}
print('=== set content ===')
for r in sc:
    sid = r.get('StageSortieRestrictionSetId')
    if sid in sets:
        print(r)
print('=== group content ===')
gids = set()
for r in sc:
    if r.get('StageSortieRestrictionSetId') in sets:
        gids.add(r.get('StageSortieRestrictionSetGroupId'))
for r in gc:
    if r.get('StageSortieRestrictionSetGroupId') in gids:
        print(r)

# eval LANG
print('eval lang EN', load(r'data/EN/lang/m_domination_outpost_battle_evaluation_condition.json'))
print('eval lang JA', load(r'data/JA/lang/m_domination_outpost_battle_evaluation_condition.json'))
print('eval lang TW', load(r'data/TW/lang/m_domination_outpost_battle_evaluation_condition.json'))

# labels
lab = load(r'data/EN/lang/m_domination_outpost_battle_stage.json')
print('outpost lang count', len(lab))
# print unique values
vals = sorted(set(r['value'] for r in lab))
print('unique outpost lang values', vals)

cit_lab = load(r'data/EN/lang/m_domination_citadel_battle.json')
print('citadel lang all', cit_lab)

# HR help
print('HR help domination?')
for loc in ['HR']:
    p = rf'data/{loc}/lang/m_help.json'
    if os.path.exists(p):
        rows = load(p)
        for r in rows:
            if r.get('id') in (170200000001113011, 170300000001113011):
                print(loc, r['id'], str(r['value'])[:160].replace('\n',' | '))
        tips_p = rf'data/{loc}/lang/m_function_tips_detail_set_content.json'
        if os.path.exists(tips_p):
            for r in load(tips_p):
                if r.get('id') in (170700000000600201, 170700000000600301):
                    print(loc, 'tip', r['id'], r['value'])

# EN help difficulty
print('EN help tips')
for r in load(r'data/EN/lang/m_function_tips_detail_set_content.json'):
    if r.get('id') in (170700000000600201, 170700000000600203, 170700000000600301):
        print(r)

# maps?
ms = extract_list(load(r'data/EN/master/m_map_stage.json'))
dom_maps = [r for r in ms if str(r.get('StageId','')).startswith('9301')]
print('map_stage domination rows', len(dom_maps), 'sample', dom_maps[0] if dom_maps else None)

# battle conditions
# m_stage_battle_condition?
for fn in os.listdir(r'data/EN/master'):
    if 'battle_condition' in fn.lower() or fn == 'm_stage_condition.json':
        print('cond file', fn)

# stage 93010303 battle condition set
# check m_stage lang for 93010303
stlang = load(r'data/EN/lang/m_stage.json')
strows = extract_list(stlang)
hits = [r for r in strows if str(r.get('id')) in ('93010303', '400000000093010303') or '93010303' in str(r)]
print('m_stage lang hits', hits[:5], 'count search skipped')

# SortieRestrictionTypeIndex enum comments? skip

# check difficulty type in dump enum if present
print('outpost labels sample ids')
ops = extract_list(load(r'data/EN/master/m_domination_outpost_battle_stage.json'))
print(ops[0])
# language ids for labels
label_ids = sorted(set(o['LabelLanguageId'] for o in ops))[:5]
print('label ids', label_ids)

# find label texts
lang_by_id = {r['id']: r['value'] for r in lab}
for o in ops[:6]:
    print('name', lang_by_id.get(o['StageNameLanguageId']), 'label', lang_by_id.get(o['LabelLanguageId']), 'diff', o['DominationDifficultyId'])

# HQ stage ids for expert
print('=== citadel wave stages expert ===')
waves = extract_list(load(r'data/EN/master/m_domination_citadel_battle_wave.json'))
for w in waves:
    if w['DominationCitadelBattleId'] == 93010401:
        sid = w['StageId']
        st = None
        stages = extract_list(load(r'data/EN/master/m_stage.json'))
        break
# reload once
stages = {s['Id']: s for s in extract_list(load(r'data/EN/master/m_stage.json'))}
for w in waves:
    st = stages.get(w['StageId'], {})
    print('wave', w, 'cp', st.get('RecommendedCombatPower'), 'restrict', st.get('Group1SortieRestrictionSetId'), 'sortie', st.get('Group1SortieCount'))

# restriction set 900007
print('900007 content')
for r in sc:
    if r.get('StageSortieRestrictionSetId') == 900007:
        print(r)
for r in gc:
    if r.get('StageSortieRestrictionSetGroupId') == 900007:
        print('g', r)
