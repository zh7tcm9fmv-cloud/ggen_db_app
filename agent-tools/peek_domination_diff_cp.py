import json, urllib.request
from pathlib import Path

d = json.load(urllib.request.urlopen('http://127.0.0.1:5000/api/domination?lang=EN'))
for x in d['seasons'][0]['difficulties']:
    cps = [s.get('recommended_cp') for s in x['stages']]
    print(x['sort_order'], x['name'], x['id'], 'n', len(x['stages']), 'cp', cps[:3], '...', cps[-1] if cps else None, 'labels', [s.get('label') for s in x['stages'][:2]])

# unit names
ids = ['1001003000', '1013001200', '1330000700', '1125001500']
for uid in ids:
    try:
        u = json.load(urllib.request.urlopen('http://127.0.0.1:5000/api/unit/' + uid + '?lang=EN'))
        print(uid, u.get('name') or u.get('unit_name'), 'portrait', u.get('portrait') or u.get('image') or list(u)[:12])
    except Exception as e:
        print(uid, 'ERR', e)

# help difficulty
help_rows = json.loads(Path('data/EN/lang/m_help.json').read_text(encoding='utf-8'))
if isinstance(help_rows, dict):
    help_rows = next(v for v in help_rows.values() if isinstance(v, list))
for r in help_rows:
    if str(r.get('id') or r.get('Id')) == '170300000001113011':
        print('HELP', (r.get('value') or '')[:800])
