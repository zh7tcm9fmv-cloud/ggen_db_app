import re
text = open('static/js/app.js', encoding='utf-8').read()
for key in ('mls_limit_break', 'supp_lb_tier'):
    found = re.findall(key + r":'([^']*)'", text)
    print(key, found[:8])
