# -*- coding: utf-8 -*-
import re
from pathlib import Path

t = Path("templates/index.html").read_text(encoding="utf-8")
i = t.find('id="panel-units"')
chunk = t[i:i + 40000]
ids = re.findall(r'id="([^"]+)"', chunk)
keep = [x for x in ids if x.endswith("Wrap") or x.endswith("ClearBtn")]
print(keep)
