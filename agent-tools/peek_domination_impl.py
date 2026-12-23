# -*- coding: utf-8 -*-
import json
from collections import Counter

def load(p):
    return json.load(open(p, encoding='utf-8'))

# Stage 93010303
stages = load(r'data/EN/master/m_stage.json')
by_id = {int(s['Id']): s for s in stages}
s = by_id.get(93010303)
print('=== stage 93010303 keys ===')
for k in sorted(s):
    print(f'  {k}: {s[k]}')

# all domination stage id prefixes
dom_ids = [sid for sid in by_id if str(sid).startswith('9301')]
print('dom stage count', len(dom_ids), 'min', min(dom_ids), 'max', max(dom_ids))
print('sortie counts', Counter(by_id[i].get('Group1SortieCount') for i in dom_ids))
print('restrict sets', Counter(by_id[i].get('Group1SortieRestrictionSetId') for i in dom_ids))
print('cp', sorted(set(by_id[i].get('RecommendedCombatPower') for i in dom_ids)))
print('terrain', Counter(by_id[i].get('StageTerrainTypeIndex') for i in dom_ids))

# restriction type 2 meaning in other stages
print('=== restriction types in group content ===')
gc = load(r'data/EN/master/m_stage_sortie_restriction_set_group_content.json')
print(Counter(r.get('SortieRestrictionTypeIndex') for r in gc))

# LANG for tag 1006
for loc in ['EN', 'JA', 'TW', 'HK']:
    # try common tag lang files
    pass

import os
for fn in os.listdir(r'data/EN/lang'):
    if 'tag' in fn.lower() or 'lineage' in fn.lower():
        print('lang file', fn)

# citadel waves
waves = load(r'data/EN/master/m_domination_citadel_battle_wave.json')
print('citadel waves', len(waves), 'sample', waves[0] if waves else None)
print('wave keys', list(waves[0].keys()) if waves else None)
print('waves per citadel', Counter(w.get('DominationCitadelBattleId') for w in waves))

# eval conditions
ev = load(r'data/EN/master/m_domination_outpost_battle_evaluation_condition.json')
print('eval rows', len(ev), 'sample', ev[0])
print('eval keys', list(ev[0].keys()))

# difficulty outpost counts
ops = load(r'data/EN/master/m_domination_outpost_battle_stage.json')
print('outposts', len(ops), Counter(o['DominationDifficultyId'] for o in ops))

# stage names
print('=== EN stage names ===')
lang = load(r'data/EN/lang/m_domination_outpost_battle_stage.json')
for r in lang[:8]:
    print(r)
print('count lang', len(lang))

cit_lang = load(r'data/EN/lang/m_domination_citadel_battle.json') if os.path.exists(r'data/EN/lang/m_domination_citadel_battle.json') else None
print('citadel lang', cit_lang[:4] if cit_lang else 'missing')

# season lang
print('season lang', load(r'data/EN/lang/m_domination_season.json'))
print('appeal', [r for r in load(r'data/EN/lang/m_domination_season.json')])

# check restriction LANG helper existing
# tag 1006 in m_unit_lineage or similar
for fn in os.listdir(r'data/EN/master'):
    if 'lineage' in fn.lower() or fn.startswith('m_tag') or 'unit_tag' in fn:
        print('master', fn)
