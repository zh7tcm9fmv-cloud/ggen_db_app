t = open('static/js/app.min.js', encoding='utf-8').read()
for needle in ("_prevTab==='stages'", 'prevTab==="stages"', "stages'&&", 'GgenDomination.hide'):
    print(needle, t.find(needle), t.count(needle))
i = t.find('GgenDomination.hide')
print('first hide context', t[max(0, i-120):i+80])
