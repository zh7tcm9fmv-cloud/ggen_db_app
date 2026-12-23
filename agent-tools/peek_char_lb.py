import json, urllib.request

def get(url):
    return json.load(urllib.request.urlopen(url))

chars = get('http://127.0.0.1:5000/api/characters?lang=EN&page=1&per_page=5&sort=rarity&dir=desc&rarity=SSR')
rows = chars.get('rows') or []
print('ssr chars', [(r.get('id'), r.get('name'), r.get('rarity')) for r in rows[:3]])
if rows:
    cid = rows[0]['id']
    d = get(f'http://127.0.0.1:5000/api/character/{cid}?lang=EN')
    print('char', cid, d.get('name'), d.get('rarity'))
    print(' lb keys', [k for k in d.keys() if 'lb' in k.lower() or 'limit' in k.lower()])
    print(' lb_data', type(d.get('lb_data')).__name__, (len(d['lb_data']) if isinstance(d.get('lb_data'), list) else d.get('lb_data')))

units = get('http://127.0.0.1:5000/api/units?lang=EN&page=1&per_page=3&sort=rarity&dir=asc&rarity=R')
print('R units', [(r.get('id'), r.get('name'), r.get('rarity')) for r in (units.get('rows') or [])[:2]])
if units.get('rows'):
    uid = units['rows'][0]['id']
    u = get(f'http://127.0.0.1:5000/api/unit/{uid}?lang=EN')
    print('R unit lb_data', type(u.get('lb_data')).__name__, (len(u['lb_data']) if isinstance(u.get('lb_data'), list) else None), 'ult', u.get('is_ultimate'))

sups = get('http://127.0.0.1:5000/api/supporters?lang=EN&page=1&per_page=1&sort=rarity&dir=asc&rarity=SR')
print('SR supp', [(r.get('id'), r.get('name')) for r in (sups.get('rows') or [])[:1]])
if sups.get('rows'):
    sid = sups['rows'][0]['id']
    s = get(f'http://127.0.0.1:5000/api/supporter/{sid}?lang=EN&level=100&lb_tier=3')
    print('supp lb keys', [k for k in s.keys() if 'lb' in k.lower()])
    print('supp lb_data', type(s.get('lb_data')).__name__, (len(s['lb_data']) if isinstance(s.get('lb_data'), list) else s.get('lb_tier')))
