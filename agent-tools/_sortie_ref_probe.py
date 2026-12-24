from PIL import Image
import urllib.request

for p in [
    r"C:\Users\Mikew0911\Desktop\ggen_db_images\images\Stages\Domination\domination_sortie_ref.webp",
    r"C:\Users\Mikew0911\Desktop\ggen_db_images\images\Stages\Domination\domination_sortie_ref_full.webp",
    r"C:\Users\Mikew0911\Desktop\ggen_db_images\images\Stages\Domination\domination_used_formation_ref_full.webp",
]:
    im = Image.open(p)
    print(p.split("\\")[-1], im.size, im.mode)

try:
    body = urllib.request.urlopen("http://127.0.0.1:5000/health", timeout=5).read()
    print(body[:400])
except Exception as e:
    print("health", type(e).__name__, e)
