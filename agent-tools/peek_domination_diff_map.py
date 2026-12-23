import json
from pathlib import Path

diffs = json.loads(Path('data/EN/master/m_domination_difficulty.json').read_text(encoding='utf-8'))
outposts = json.loads(Path('data/EN/master/m_domination_outpost.json').read_text(encoding='utf-8'))
# lang names
lang = {}
lp = Path('data/EN/lang/m_domination_outpost.json')
if not lp.exists():
    cands = list(Path('data/EN/lang').glob('*domination*'))
    print('lang files', [c.name for c in cands])
else:
    rows = json.loads(lp.read_text(encoding='utf-8'))
    if isinstance(rows, dict):
        rows = next((v for v in rows.values() if isinstance(v, list)), [])
    for r in rows:
        if isinstance(r, dict):
            lang[str(r.get('id') or r.get('Id'))] = r.get('value') or r.get('Value')

by = {}
for op in outposts:
    by.setdefault(str(op.get('DominationDifficultyId')), []).append(op)

units = {}
up = Path('data/EN/master/m_unit.json')
# names from lang
ulang = {}
for cand in (Path('data/EN/lang/m_unit.json'), Path('data/EN/lang/unit.json')):
    if cand.exists():
        rows = json.loads(cand.read_text(encoding='utf-8'))
        if isinstance(rows, dict):
            rows = next((v for v in rows.values() if isinstance(v, list)), list(rows.items()))
        print('unit lang', cand, type(rows), len(rows) if hasattr(rows, '__len__') else '')
        break

for d in sorted(diffs, key=lambda r: r['SortOrder']):
    did = str(d['Id'])
    ops = by.get(did) or []
    sample = ops[0] if ops else {}
    name = lang.get(str(sample.get('StageNameLanguageId')), '')
    print('sort', d['SortOrder'], 'type', d['DifficultyTypeIndex'], 'id', did,
          'monument', d['MonumentImageResourceId'], 'unit', d['BromideUnitId'],
          'prereq', d['PrerequisiteDifficultyId'], 'outposts', len(ops),
          'sample', sample.get('StageId'), name, 'label', lang.get(str(sample.get('LabelLanguageId')), ''))

print('stage 93010301')
for op in outposts:
    if str(op.get('StageId')) == '93010301' or str(op.get('Id')) == '93010301':
        print(op)
        print('name', lang.get(str(op.get('StageNameLanguageId'))))
