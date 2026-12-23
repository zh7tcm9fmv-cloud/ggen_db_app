import re
s = open(r'static/js/app.js', encoding='utf-8').read()
for m in re.finditer(r"tb_pick_supp:'([^']*)'", s):
    print(m.group(1))
