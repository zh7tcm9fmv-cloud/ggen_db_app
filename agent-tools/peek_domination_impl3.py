# -*- coding: utf-8 -*-
import json

def load(p):
    return json.load(open(p, encoding='utf-8'))

def extract_list(d):
    if isinstance(d, list):
        return d
    if isinstance(d, dict):
        for k in ('data', 'list', 'items', 'rows'):
            if isinstance(d.get(k), list):
                return d[k]
    return []

lang = {r['id']: r['value'] for r in load(r'data/EN/lang/m_lineage.json')}
for lid in (1006, 1011, 1081, 1092, 1134):
    print(lid, lang.get(110600000000000000 + lid) or lang.get(110600000000001000 + (lid - 1000)))
# NameLanguageId = 110600000000001006 for 1006
for r in load(r'data/EN/master/m_lineage.json'):
    if r['Id'] in (1006, 1011, 1081, 1092, 1134):
        print('EN', r['Id'], lang.get(r['NameLanguageId']))
for loc in ('JA', 'TW', 'HK', 'HR'):
    lm = {r['id']: r['value'] for r in load(rf'data/{loc}/lang/m_lineage.json')}
    print(loc, [(i, lm.get(next(x['NameLanguageId'] for x in load(r'data/EN/master/m_lineage.json') if x['Id']==i))) for i in (1006,1011,1081,1092,1134)])

stages = {s['Id']: s for s in extract_list(load(r'data/EN/master/m_stage.json'))}
print('=== citadel stage sortie ===')
for sid in (93010201, 93010401, 93010601, 93010801, 93010101, 93010303):
    s = stages[sid]
    print(sid, 'g1', s.get('Group1SortieCount'), 'g2', s.get('Group2SortieCount'), 'r1', s.get('Group1SortieRestrictionSetId'), 'r2', s.get('Group2SortieRestrictionSetId'), 'type', s.get('StageTypeIndex'), 'cp', s.get('RecommendedCombatPower'))

# bonus set / season tags?
print('bonus', load(r'data/EN/master/m_domination_bonus_set_content.json')[:8])

# difficulty type index vs map StageDifficultyTypeIndex
ms = extract_list(load(r'data/EN/master/m_map_stage.json'))
from collections import Counter
c = Counter()
for r in ms:
    sid = r.get('StageId')
    if str(sid).startswith('9301'):
        c[(str(sid)[:5], r.get('StageDifficultyTypeIndex'))] += 1
print('map diff by stage prefix', c)

# existing difficulty labels in app.js
print('help JA tips')
for r in load(r'data/JA/lang/m_function_tips_detail_set_content.json'):
    if r.get('id') in (170700000000600201, 170700000000600301):
        print(r)

# HQ help JA
for loc, hid in (('JA', 170300000001113021), ('TW', 170300000001113021), ('EN', 170300000001113021)):
    for r in load(rf'data/{loc}/lang/m_help.json'):
        if r.get('id') == hid:
            print('====', loc, 'rules first 400')
            print(r['value'][:500])
