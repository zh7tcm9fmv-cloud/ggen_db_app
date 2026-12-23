# -*- coding: utf-8 -*-
import re
text = open(r"static/js/app.js", encoding="utf-8").read()
# T.EN starts at const T={EN:{
start = text.find("const T={EN:{")
chunk = text[start:start+80000]
for key in ("tb_load", "tb_saved_formations", "tb_formation", "tb_copy_link"):
    m = re.search(r"%s:'((?:\\'|[^'])*)'" % key, chunk)
    print(key, m.group(1) if m else "MISSING")
# JA
ja = text.find("JP_CORE_LABELS={")
print("ja block", ja)
