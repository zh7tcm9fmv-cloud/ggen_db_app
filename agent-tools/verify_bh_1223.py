import json

ALLOW_U = {
    '1300000200', '1300000900', '1300001000', '1300001100', '1300001300',
    '1300001600', '1300002000', '1300004000', '1300004450', '1300004600',
    '1305000100', '1305000350', '1307000410', '1330000300', '1330000700',
    '1330001100', '1330001500', '1330002100', '1330002600', '1330004300',
    '1330006510', '1330006610', '1336000200', '1339000150', '1342000102',
}
ALLOW_C = {'1300001701', '1305001400'}

d = json.load(open(r'data/published/balance_history.json', encoding='utf-8'))
print('built', d.get('built_at'))
print('official_dates tail', (d.get('official_dates') or [])[-3:])
print('sources tail', (d.get('sources') or [])[-3:])

off_u = []
extra_u = []
for uid, rows in d['units'].items():
    for r in rows:
        if r.get('date') != '2026-12-23':
            continue
        if r.get('official'):
            off_u.append(uid)
        else:
            extra_u.append(uid)
off_c = []
extra_c = []
for cid, rows in d['characters'].items():
    for r in rows:
        if r.get('date') != '2026-12-23':
            continue
        (off_c if r.get('official') else extra_c).append(cid)
off_s = []
for sid, rows in d['supporters'].items():
    for r in rows:
        if r.get('date') == '2026-12-23' and r.get('official'):
            off_s.append(sid)

print('official units', len(off_u), 'missing', sorted(ALLOW_U - set(off_u)), 'extra official', sorted(set(off_u) - ALLOW_U))
print('unofficial units', sorted(extra_u))
print('official chars', sorted(off_c), 'missing', sorted(ALLOW_C - set(off_c)))
print('unofficial chars', sorted(extra_c))
print('official supporters', off_s)

def row(bucket, eid):
    for r in d[bucket].get(eid) or []:
        if r.get('date') == '2026-12-23':
            return r
    return None

for uid, label in (
    ('1300004450', 'justice'),
    ('1342000102', 'amaterasu'),
    ('1339000150', 'kai'),
    ('1300001100', 'blitz'),
    ('1300001000', 'buster'),
):
    r = row('units', uid)
    print(label, 'stats', r.get('stats') if r else None)
    print('  weapons', (r or {}).get('weapons'))

for cid, label in (('1300001701', 'athrun'), ('1305001400', 'mina')):
    r = row('characters', cid)
    print(label, 'stats', r.get('stats') if r else None)
    ab = (r or {}).get('abilities') or {}
    print('  ability content', len(ab.get('content') or []), 'keys', list(ab))
