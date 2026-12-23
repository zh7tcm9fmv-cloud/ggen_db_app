# -*- coding: utf-8 -*-
import json, os, urllib.request
from PIL import Image

IMG_ROOT = r"C:\Users\Mikew0911\Desktop\ggen_db_images\images"
OUT = r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\notice_1223\dom_shot_crops"

def local_path(url):
    p = str(url).split("?")[0]
    if "/images/" in p:
        rel = p.split("/images/", 1)[1]
    else:
        rel = p
    return os.path.join(IMG_ROOT, rel.replace("/", os.sep))

ids = {
    "unit": ["1031000300", "1013001200", "1144001000", "1300004500", "1330006900"],
    "character": ["1029000700", "1029000600", "1024000100", "1175000701", "1217000500"],
}
for kind, want in ids.items():
    path = "units" if kind == "unit" else "characters"
    # fetch detail
    for i in want:
        url = f"http://127.0.0.1:5000/api/{kind}/{i}?lang=EN"
        with urllib.request.urlopen(url, timeout=30) as r:
            d = json.load(r)
        th = d.get("thum") or d.get("thumb")
        lp = local_path(th)
        print(kind, i, d.get("name"), th, os.path.isfile(lp), Image.open(lp).size if os.path.isfile(lp) else None)
        if os.path.isfile(lp):
            Image.open(lp).convert("RGB").save(os.path.join(OUT, f"ref_{kind}_{i}.png"))
