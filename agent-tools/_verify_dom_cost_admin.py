#!/usr/bin/env python3
import json
import os
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:5000"
BOUNDARY = "----ggenbound"


def multipart(stage, author, filename, blob, mime="image/webp"):
    parts = []
    parts.append(("--" + BOUNDARY + "\r\nContent-Disposition: form-data; name=\"stage_id\"\r\n\r\n" + stage + "\r\n").encode())
    parts.append(("--" + BOUNDARY + "\r\nContent-Disposition: form-data; name=\"author\"\r\n\r\n" + author + "\r\n").encode())
    parts.append((
        "--" + BOUNDARY + "\r\nContent-Disposition: form-data; name=\"panel\"; filename=\"" + filename + "\"\r\n"
        "Content-Type: " + mime + "\r\n\r\n"
    ).encode() + blob + b"\r\n")
    parts.append(("--" + BOUNDARY + "--\r\n").encode())
    return b"".join(parts)


def post(path, body, headers):
    req = urllib.request.Request(BASE + path, data=body, method="POST", headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            payload = json.loads(raw.decode())
        except Exception:
            payload = {"raw": raw[:160].decode("utf-8", "replace")}
        return e.code, payload


def main():
    health = json.loads(urllib.request.urlopen(BASE + "/health", timeout=20).read().decode())
    print("health", health.get("ok"), health.get("booting"))
    status = json.loads(urllib.request.urlopen(BASE + "/api/domination/admin/status", timeout=15).read().decode())
    print("admin", status)

    code, payload = post(
        "/api/domination/teams?lang=EN",
        multipart("93010304", "SizeCap", "big.webp", b"x" * 1100000),
        {"Content-Type": "multipart/form-data; boundary=" + BOUNDARY},
    )
    print("oversized", code, payload)

    panel_path = os.path.join("data", "persistent", "domination_panels", "fcc4d1152f1ee41e.webp")
    panel = open(panel_path, "rb").read()
    print("sample_bytes", len(panel))
    code, payload = post(
        "/api/domination/teams?lang=EN",
        multipart("93010304", "SizeCheck", "panel.webp", panel),
        {"Content-Type": "multipart/form-data; boundary=" + BOUNDARY},
    )
    print("posted", code, payload.get("team", {}).get("id"), payload.get("team", {}).get("panel_url"), payload.get("error"))
    tid = (payload.get("team") or {}).get("id")
    code, payload = post(
        "/api/domination/admin/remove",
        json.dumps({"id": tid}).encode(),
        {"Content-Type": "application/json"},
    )
    print("unauth", code, payload)
    with urllib.request.urlopen(BASE + "/api/domination/panel/" + tid, timeout=15) as resp:
        raw = resp.read()
        print("panel", resp.status, resp.headers.get("content-type"), len(raw))
    print("TID", tid)


if __name__ == "__main__":
    main()
