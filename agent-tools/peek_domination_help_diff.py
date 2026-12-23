import json
from pathlib import Path
for loc in ('EN', 'JA', 'TW', 'HK', 'HR'):
    rows = json.loads(Path(f'data/{loc}/lang/m_help.json').read_text(encoding='utf-8'))
    if isinstance(rows, dict):
        rows = next(v for v in rows.values() if isinstance(v, list))
    for r in rows:
        if str(r.get('id')) == '170300000001113011':
            print('====', loc)
            print(r.get('value'))
            print()
