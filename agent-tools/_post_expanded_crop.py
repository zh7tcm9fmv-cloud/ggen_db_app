#!/usr/bin/env python3
import io
import json
import urllib.error
import urllib.request
from PIL import Image

SRC = r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\dom_crop_now.png"


def main():
    im = Image.open(SRC).convert("RGB")
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    raw = buf.getvalue()
    boundary = "----ggenpanel"
    body = (
        b"--" + boundary.encode() + b"\r\nContent-Disposition: form-data; name=\"stage_id\"\r\n\r\n93010304\r\n"
        + b"--" + boundary.encode() + b"\r\nContent-Disposition: form-data; name=\"author\"\r\n\r\nCropFix\r\n"
        + b"--" + boundary.encode() + b"\r\nContent-Disposition: form-data; name=\"panel\"; filename=\"panel.png\"\r\nContent-Type: image/png\r\n\r\n"
        + raw + b"\r\n--" + boundary.encode() + b"--\r\n"
    )
    req = urllib.request.Request("http://127.0.0.1:5000/api/domination/teams?lang=EN", data=body, method="POST")
    req.add_header("Content-Type", "multipart/form-data; boundary=" + boundary)
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            data = json.loads(r.read().decode())
            print("status", r.status, data.get("team", {}).get("id"), im.size)
    except urllib.error.HTTPError as e:
        print("status", e.code, e.read().decode())


if __name__ == "__main__":
    main()
