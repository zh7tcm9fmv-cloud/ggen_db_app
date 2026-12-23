# -*- coding: utf-8 -*-
import json, os, urllib.request
from PIL import Image
IMG_ROOT = r"C:\Users\Mikew0911\Desktop\ggen_db_images\images"
OUT = r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\notice_1223\formation_list"
want_u = {"Psycho Zaku", "Apsaras III", "II Neo Zeong", "Justice Gundam METEOR", "Qubeley", "Sazabi (EX)", "Banshee Norn (Destroy Mode)", "Legend Gundam", "Altron Gundam (EW)", "The-O", "Gundam F90 II I Type", "The-O (EX)"}
want_c = {"Chara Soon", "Amuro Ray", "Quattro Bajeena", "Vincent Gleissner", "Oliver Inoe"}

def local_path(url):
    p = str(url or "").split("?")[0]
    if "/images/" not in p:
        return ""
    return os.path.join(IMG_ROOT, p.split("/images/", 1)[1].replace("/", os.sep))

def fetch_all(kind):
    rows, page = [], 1
    while True:
        url = f"http://127.0.0.1:5000/api/{kind}?lang=EN&page={page}&per_page=200"
        with urllib.request.urlopen(url, timeout=60) as r:
            data = json.load(r)
        batch = next((v for v in data.values() if isinstance(v, list) and v and isinstance(v[0], dict) and "id" in v[0]), None)
        if not batch:
            break
        rows.extend(batch)
        if len(rows) >= int(data.get("total") or 0) or len(batch) < 50:
            break
        page += 1
    return rows

for kind, want in (("units", want_u), ("characters", want_c)):
    for row in fetch_all(kind):
        name = row.get("name") or ""
        if name not in want:
            continue
        path = local_path(row.get("thum") or "")
        if path and os.path.isfile(path):
            safe = "".join(ch if ch.isalnum() else "_" for ch in name)[:40]
            Image.open(path).convert("RGB").resize((72, 72)).save(os.path.join(OUT, "cat_" + safe + ".png"))
            print(kind, name, os.path.basename(path))
