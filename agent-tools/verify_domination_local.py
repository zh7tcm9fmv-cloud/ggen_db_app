# -*- coding: utf-8 -*-
import json
import urllib.request

base = 'http://127.0.0.1:5000'

def get(path):
    with urllib.request.urlopen(base + path, timeout=30) as r:
        return r.status, r.read()

st, body = get('/health')
print('health', st, body[:180])

st, body = get('/domination')
print('page', st, b'domination' in body.lower() or b'stageSourceDominationBtn' in body, len(body))

st, body = get('/api/domination?lang=EN')
data = json.loads(body)
print('catalog', st, data.get('mode_name'), data.get('base_name'), data.get('hq_name'))
season = (data.get('seasons') or [None])[0]
print('season', season.get('title') if season else None, 'banner', (season or {}).get('banner'))
diffs = (season or {}).get('difficulties') or []
print('diffs', [(d.get('name'), len(d.get('stages') or [])) for d in diffs])
expert = next((d for d in diffs if d.get('code') == 'expert'), None)
stages = (expert or {}).get('stages') or []
s3 = next((s for s in stages if s.get('id') == '93010303'), None)
print('expert stage3', None if not s3 else {
    'name': s3.get('name'),
    'cp': s3.get('recommended_cp'),
    'terrain': s3.get('terrain'),
    'sortie': s3.get('sortie_count'),
    'restrict': s3.get('restrictions'),
    'eval': s3.get('evaluations'),
    'thumb': s3.get('thumb'),
})
hq = next((s for s in stages if s.get('kind') == 'hq'), None)
print('hq', None if not hq else {'id': hq.get('id'), 'name': hq.get('name'), 'cp': hq.get('recommended_cp'), 'g2': hq.get('squad2_count'), 'waves': hq.get('waves')})

st, body = get('/api/domination/stage/93010303?lang=EN')
detail = json.loads(body)
print('detail', st, detail.get('stage', {}).get('name'), 'teams', len(detail.get('teams') or []))

st, body = get('/api/domination?lang=JA')
ja = json.loads(body)
print('JA', ja.get('mode_name'), [d.get('name') for d in ((ja.get('seasons') or [{}])[0].get('difficulties') or [])])

st, body = get('/api/domination?lang=TW')
tw = json.loads(body)
print('TW', tw.get('mode_name'), tw.get('base_name'), tw.get('hq_name'))

# thumb local
thumb = (s3 or {}).get('thumb') or ''
print('thumb path', thumb)
if thumb.startswith('/'):
    try:
        st, body = get(thumb)
        print('thumb bytes', st, len(body))
    except Exception as e:
        print('thumb fetch', e)
elif thumb.startswith('http'):
    try:
        with urllib.request.urlopen(thumb, timeout=20) as r:
            print('cdn thumb', r.status, len(r.read()))
    except Exception as e:
        print('cdn thumb', e)
