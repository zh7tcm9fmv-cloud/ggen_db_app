# -*- coding: utf-8 -*-
import json, os, urllib.parse, urllib.request
from PIL import Image

IMG = r"C:\Users\Mikew0911\Desktop\ggen_db_images\images"
OUT = r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\notice_1223\formation_list"

def fetch(kind, q):
    url = "http://127.0.0.1:5000/api/%s?lang=EN&page=1&per_page=50&q=%s" % (kind, urllib.parse.quote(q))
    data = json.load(urllib.request.urlopen(url, timeout=30))
    rows = data.get(kind) or next(v for v in data.values() if isinstance(v, list))
    return rows

def save_thum(row, name):
    th = str(row.get("thum") or "")
    rel = th.split("/images/", 1)[-1].replace("/", os.sep)
    path = os.path.join(IMG, rel)
    print(row.get("id"), row.get("name"), th, os.path.isfile(path))
    if os.path.isfile(path):
        Image.open(path).save(os.path.join(OUT, name))

import urllib.parse
for q in ("Qubeley", "Psycho Zaku"):
    print("UNIT", q)
    for row in fetch("units", q)[:8]:
        save_thum(row, "id_" + str(row["id"]) + ".png")

for q in ("Vincent Gleissner", "Chloe Croce", "Master Pierce", "Silver Crown", "Flit Asuno", "Hathaway Noa", "Amuro Ray", "Juca Meilasch"):
    print("CHAR", q)
    rows = fetch("characters", q)
    for row in rows[:3]:
        save_thum(row, "ch_" + str(row["id"]) + ".png")
