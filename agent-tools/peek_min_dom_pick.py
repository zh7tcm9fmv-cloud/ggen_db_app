text = open('static/js/app.min.js', encoding='utf-8').read()
for key in ('GgenDomination.picking', 'tbWantUseCollections'):
    idx = 0
    n = 0
    while n < 6:
        i = text.find(key, idx)
        if i < 0:
            break
        n += 1
        snippet = text[max(0, i-120):i+220]
        if 'picking' in snippet or 'Domination' in snippet or key == 'GgenDomination.picking':
            print('---', key, n)
            print(snippet)
            print()
        idx = i + len(key)
