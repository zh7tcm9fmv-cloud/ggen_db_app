import json, os, re
roots = [
    r'data/EN/lang',
    r'data/JA/lang',
    r'data/TW/lang',
    r'data/HK/lang',
    r'data/HR/lang',
]
needles = {'Back', 'Return', '戻る', '返回', '돌아가기', '뒤로'}
for root in roots:
    if not os.path.isdir(root):
        print('missing', root)
        continue
    hits = []
    for name in os.listdir(root):
        if not name.endswith('.json'):
            continue
        path = os.path.join(root, name)
        try:
            data = json.load(open(path, encoding='utf-8'))
        except Exception:
            continue
        rows = data if isinstance(data, list) else data.get('data') or data.get('list') or []
        if isinstance(data, dict) and not rows:
            # maybe {id: value}
            if all(isinstance(v, str) for v in list(data.values())[:3]):
                rows = [{'id': k, 'value': v} for k, v in data.items()]
        if not isinstance(rows, list):
            continue
        for row in rows:
            if not isinstance(row, dict):
                continue
            val = str(row.get('value') or row.get('text') or '')
            if val in needles or val.strip() in needles:
                hits.append((name, row.get('id'), val))
                if len(hits) >= 8:
                    break
        if len(hits) >= 8:
            break
    print(root, hits[:8])
