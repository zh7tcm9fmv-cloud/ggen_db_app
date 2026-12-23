# -*- coding: utf-8 -*-
import json
import time
import urllib.request

base = 'http://127.0.0.1:5000'

def get(path):
    with urllib.request.urlopen(base + path, timeout=30) as r:
        return json.loads(r.read())

# wait until units browse is ready
for i in range(40):
    try:
        h = get('/health')
        if h.get('browse_ready'):
            break
    except Exception:
        pass
    time.sleep(1)

units = get('/api/units?lang=EN&page=1&per_page=10&q=gundam')
chars = get('/api/characters?lang=EN&page=1&per_page=10&q=amuro')
print('unit rows', len(units.get('rows') or []), 'keys', list((units.get('rows') or [{}])[0].keys())[:8])
print('char rows', len(chars.get('rows') or []))
u = (units.get('rows') or [None])[0]
c = (chars.get('rows') or [None])[0]
print('pick', u and u.get('id'), u and u.get('name'), c and c.get('id'), c and c.get('name'))

payload = {
    'stage_id': '93010303',
    'author': 'LocalTest',
    'note': 'Expert Stage 3 sample',
    'squad1': [{'unit_id': str(u['id']), 'character_id': str(c['id'])}] if u and c else [],
}
req = urllib.request.Request(
    base + '/api/domination/teams?lang=EN',
    data=json.dumps(payload).encode('utf-8'),
    headers={'Content-Type': 'application/json'},
    method='POST',
)
try:
    with urllib.request.urlopen(req, timeout=30) as r:
        print('post', r.status, r.read()[:300])
except Exception as e:
    body = getattr(e, 'read', lambda: b'')()
    print('post fail', e, body[:300])

detail = get('/api/domination/stage/93010303?lang=EN')
print('teams after', len(detail.get('teams') or []), (detail.get('teams') or [{}])[0].get('author'))

bad = urllib.request.Request(
    base + '/api/domination/teams?lang=EN',
    data=json.dumps({'stage_id': '93010303', 'author': 'X', 'screenshot': 'nope', 'squad1': payload['squad1']}).encode('utf-8'),
    headers={'Content-Type': 'application/json'},
    method='POST',
)
try:
    urllib.request.urlopen(bad, timeout=20)
    print('upload field accepted unexpectedly')
except Exception as e:
    print('upload rejected', getattr(e, 'code', e))
