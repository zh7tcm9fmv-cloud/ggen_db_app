import os
import tempfile

tmp = tempfile.mkdtemp(prefix='ggen-dom-name-')
os.environ['GGEN_DOMINATION_TEAMS_PATH'] = os.path.join(tmp, 'teams.json')
os.environ['GGEN_DOMINATION_TEAMS_SYNC_MODE'] = 'off'
os.environ.pop('GGEN_DOMINATION_NAME_LOCK', None)

import domination_mode as dom

dom._HYDRATED = True


def post(author, ip, token=''):
    saved, err, code = dom._store_prepared(
        [{'stage_id': '93010302', 'author': author, 'note': '', 'squad1': []}],
        ip=ip,
        author_token=token,
    )
    row = saved[0] if saved else {}
    return {
        'err': err,
        'code': code,
        'token': row.get('_author_token') or '',
        'owner': row.get('name_owner'),
        'id': row.get('id'),
    }


def main():
    first = post('小雲', '10.0.0.1')
    assert first['err'] is None and first['token'] and first['owner'] is True, first
    claim = dom._load_teams(hydrate=False)['name_claims'][dom._author_key('小雲')]

    guest = post('小雲', '10.0.0.2')
    assert guest['err'] is None and guest['token'] == '' and guest['owner'] is False, guest
    data = dom._load_teams(hydrate=False)
    assert data['name_claims'][dom._author_key('小雲')] == claim
    assert dom._author_may_manage(data, '小雲', first['token'], '10.0.0.1')
    assert not dom._author_may_manage(data, '小雲', '', '10.0.0.2')

    again = post('小雲', '10.0.0.9', first['token'])
    assert again['err'] is None and again['token'] == first['token'] and again['owner'] is True, again

    os.environ['GGEN_DOMINATION_NAME_LOCK'] = '1'
    blocked = post('小雲', '10.0.0.2')
    assert blocked['err'] == 'name_taken' and blocked['code'] == 409, blocked
    unlocked = post('小雲', '10.0.0.8', first['token'])
    assert unlocked['err'] is None and unlocked['owner'] is True, unlocked
    print('open name post ok', tmp)


if __name__ == '__main__':
    main()
