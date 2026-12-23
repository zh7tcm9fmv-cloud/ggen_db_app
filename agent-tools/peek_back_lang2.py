import json, os

# Find official LANG values that are short back-like labels.
needles = ('Back', 'Return', '戻る', '返回', '돌아가기', '뒤로', '返回上一頁', '返回上页')
for loc in ('EN', 'JA', 'TW', 'HK', 'HR'):
    root = os.path.join('data', loc, 'lang')
    print('====', loc, os.path.isdir(root))
    if not os.path.isdir(root):
        continue
    hits = []
    for name in sorted(os.listdir(root)):
        if not name.endswith('.json'):
            continue
        path = os.path.join(root, name)
        try:
            data = json.load(open(path, encoding='utf-8'))
        except Exception:
            continue
        rows = data if isinstance(data, list) else []
        if isinstance(data, dict):
            for v in data.values():
                if isinstance(v, list):
                    rows = v
                    break
        for row in rows:
            if not isinstance(row, dict):
                continue
            val = row.get('value')
            if val is None:
                val = row.get('Value')
            if not isinstance(val, str):
                continue
            s = val.strip()
            if s in needles or s.replace(' ', '') in needles:
                hits.append((name, row.get('id') or row.get('Id'), s))
    print('exact', hits[:30], 'count', len(hits))

# app.js keys
text = open('static/js/app.js', encoding='utf-8').read()
for key in ('ml_calc_back', 'gs_back', 'detail_back_stage'):
    i = text.find(key + ":")
    print(key, 'first', i)
# extract EN assignments nearby by scanning T.EN object assign lines is huge; use regex-like find of key:'...'
import re
for key in ('ml_calc_back', 'gs_back', 'detail_back_stage'):
    found = re.findall(key + r":'([^']*)'", text)
    print(key, found[:12])
