from pathlib import Path
import urllib.request

local = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_images\images\Stages\Domination\domination_sortie_ref_full.webp").read_bytes()
served = urllib.request.urlopen(
    "http://127.0.0.1:5000/static/images/Stages/Domination/domination_sortie_ref_full.webp",
    timeout=15,
).read()
print("local", len(local), "served", len(served), "same", local == served)
