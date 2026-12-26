import time
import urllib.request

for _ in range(40):
    try:
        body = urllib.request.urlopen("http://127.0.0.1:5000/health", timeout=5).read().decode("utf-8", "replace")
        print(body[:280])
        if '"booting":false' in body or '"booting": false' in body:
            break
    except Exception as exc:
        print("wait", exc)
    time.sleep(1)
