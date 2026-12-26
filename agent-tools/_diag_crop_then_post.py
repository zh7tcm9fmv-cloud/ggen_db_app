"""Capture the live client crop, then ask the live server to accept that crop."""
import json
import sys
import uuid
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import domination_mode as dm

ASSETS = Path(
    r"C:\Users\Mikew0911\.grok\agent-host-daemon\projects\C-Users-Mikew0911-Desktop-ggen-db-app\assets"
)
OUT = Path(r"C:\Users\Mikew0911\Desktop\ggen_db_app\agent-tools\crop_check")
OUT.mkdir(parents=True, exist_ok=True)
BASE = "https://ggendb.up.railway.app"
SHOTS = [
    ("expert11_yellow_guide", "image-a37625f0-907a-402a-95b4-5bff8fdd7445.jpg", "93010311"),
    ("expert9_no_yellow", "image-8e672cb3-a5f2-4720-8e88-81c37c923a9d.jpg", "93010309"),
    ("used_yellow_guide", "image-0b77b043-b6c6-40c0-bb83-c8be1274e0cc.jpg", "93010304"),
    ("used_no_yellow", "image-77e985e3-b7c5-4af9-863a-831121351c91.jpg", "93010303"),
]


def hide_gate(page):
    page.evaluate(
        """() => {
          const ov = document.getElementById('humanGateOverlay');
          if (ov) ov.remove();
          document.documentElement.classList.remove('human-gate-lock');
          document.body.classList.remove('human-gate-open');
        }"""
    )


def post_bytes(stage_id, author, raw, filename, ctype):
    boundary = uuid.uuid4().hex
    parts = []

    def add(name, value, fname=None, ct=None):
        head = f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\""
        if fname:
            head += f"; filename=\"{fname}\""
        head += "\r\n"
        if ct:
            head += f"Content-Type: {ct}\r\n"
        head += "\r\n"
        payload = value if isinstance(value, bytes) else str(value).encode()
        parts.append(head.encode() + payload + b"\r\n")

    add("stage_id", stage_id)
    add("author", author)
    add("note", "")
    add("author_token", "")
    add("panel", raw, fname=filename, ct=ctype)
    body = b"".join(parts) + f"--{boundary}--\r\n".encode()
    req = urllib.request.Request(
        BASE + "/api/domination/teams?lang=EN",
        data=body,
        headers={
            "User-Agent": "Mozilla/5.0",
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=40) as resp:
            payload = json.loads(resp.read().decode())
            return resp.status, payload
    except Exception as exc:
        if hasattr(exc, "read"):
            return getattr(exc, "code", None), json.loads(exc.read().decode())
        raise


def delete_team(payload):
    team = payload.get("team") or {}
    tid = team.get("id")
    token = payload.get("delete_token")
    if not tid or not token:
        return
    req = urllib.request.Request(
        BASE + "/api/domination/teams/delete",
        data=json.dumps(
            {
                "id": tid,
                "token": token,
                "author_token": payload.get("author_token") or "",
            }
        ).encode(),
        headers={"User-Agent": "Mozilla/5.0", "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        print("  deleted", tid, resp.status)


def capture_crop(page, shot):
    hide_gate(page)
    page.evaluate(
        """() => {
          const status = document.getElementById('domPanelStatus');
          if (status) status.textContent = '';
          document.querySelectorAll('.dom-panel-preview').forEach((n) => n.remove());
        }"""
    )
    page.set_input_files("#domPanelFile", str(shot))
    page.wait_for_function(
        """() => {
          const preview = document.querySelector('.dom-panel-preview');
          const status = document.getElementById('domPanelStatus');
          return !!preview || !!(status && status.textContent.trim());
        }""",
        timeout=20000,
    )
    info = page.evaluate(
        """async () => {
          const preview = document.querySelector('.dom-panel-preview');
          const status = document.getElementById('domPanelStatus');
          if (!preview) {
            return { preview: false, status: status ? status.textContent.trim() : '' };
          }
          const blob = await fetch(preview.src).then((r) => r.blob());
          const buf = await blob.arrayBuffer();
          const bytes = Array.from(new Uint8Array(buf));
          return {
            preview: true,
            status: status ? status.textContent.trim() : '',
            type: blob.type,
            size: blob.size,
            natural: [preview.naturalWidth, preview.naturalHeight],
            bytes: bytes,
          };
        }"""
    )
    return info


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        for label, name, stage in SHOTS:
            shot = ASSETS / name
            page.goto(BASE + "/domination/" + stage, wait_until="networkidle", timeout=60000)
            hide_gate(page)
            page.wait_for_selector("#domPanelFile", timeout=25000)
            info = capture_crop(page, shot)
            print("===", label, name, "stage", stage)
            if not info.get("preview"):
                print("  client FAIL", info.get("status"))
                continue
            raw = bytes(info["bytes"])
            crop_path = OUT / f"{label}_client_crop.webp"
            crop_path.write_bytes(raw)
            local_out, local_err = dm._normalize_panel_bytes(raw)
            print(
                "  client crop",
                info["natural"],
                info["type"],
                info["size"],
                "local_norm",
                "OK" if local_out else local_err,
            )
            status, payload = post_bytes(
                stage,
                "CropPostChk",
                raw,
                "panel.webp",
                info.get("type") or "image/webp",
            )
            print("  live post crop", status, payload.get("error") or payload.get("ok"), (payload.get("team") or {}).get("id"))
            if payload.get("ok"):
                delete_team(payload)
            orig_status, orig_payload = post_bytes(
                stage,
                "OrigPostChk",
                shot.read_bytes(),
                "panel.jpg",
                "image/jpeg",
            )
            print(
                "  live post original",
                orig_status,
                orig_payload.get("error") or orig_payload.get("ok"),
                (orig_payload.get("team") or {}).get("id"),
            )
            if orig_payload.get("ok"):
                delete_team(orig_payload)
        browser.close()


if __name__ == "__main__":
    main()
