"""Download only new Happy Holidays 26-27 assets across all locales."""
from __future__ import annotations

import hashlib
import os
import re
import urllib.request
from urllib.parse import urljoin, urlparse

ROOT = r"C:\Users\Mikew0911\Desktop\2026 → 2027"
LOCALES = ("en", "jp", "hk", "tw", "sc", "kr")
BASE = "https://gget.ggame.jp"
ASSET_RE = re.compile(
    r"""(?:src|href|poster|content)=["']([^"']+\.(?:webp|png|jpg|jpeg|svg|gif|mp4|webm|woff2|css|js))["']"""
    r"""|url\((['"]?)([^)'"]+\.(?:webp|png|jpg|jpeg|svg|gif|mp4|webm|woff2))\2\)"""
    r"""|["'](/assets/newyear2027/[^"']+)["']"""
    r"""|["'](\.?\.?/?(?:img|video|fonts|meta|css|js)/[^"']+)["']""",
    re.I,
)


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read()


def existing_names() -> set[str]:
    names = set()
    for dirpath, _, files in os.walk(ROOT):
        for name in files:
            names.add(name.lower())
    return names


def existing_hashes() -> set[str]:
    out = set()
    for dirpath, _, files in os.walk(ROOT):
        for name in files:
            path = os.path.join(dirpath, name)
            h = hashlib.sha256()
            with open(path, "rb") as f:
                for chunk in iter(lambda: f.read(1 << 16), b""):
                    h.update(chunk)
            out.add(h.hexdigest())
    return out


def collect_urls() -> set[str]:
    urls: set[str] = set()
    pages = [f"{BASE}/{loc}/newyear2027/" for loc in LOCALES]
    texts = []
    for page in pages:
        html = fetch(page).decode("utf-8", "replace")
        texts.append((page, html))
        for m in ASSET_RE.finditer(html):
            raw = next(g for g in m.groups() if g and not g.startswith(("'", '"')))
            urls.add(urljoin(page, raw))
    # Follow CSS/JS discovered from pages
    extra = [u for u in urls if u.endswith((".css", ".js"))]
    for src in extra:
        try:
            body = fetch(src).decode("utf-8", "replace")
        except Exception as exc:
            print("skip", src, exc)
            continue
        texts.append((src, body))
        for m in ASSET_RE.finditer(body):
            raw = next(g for g in m.groups() if g and not g.startswith(("'", '"')))
            urls.add(urljoin(src, raw))
    return urls


def folder_for(url: str) -> str:
    path = urlparse(url).path.lower()
    if "/video/" in path or path.endswith((".mp4", ".webm")):
        return "video"
    if "/fonts/" in path or path.endswith(".woff2"):
        return "fonts"
    if "/meta/" in path or path.endswith(("ogp_en.png", "favicon.png")):
        return "meta"
    if path.endswith(".css"):
        return "css"
    if path.endswith(".js"):
        return "js"
    return "img"


def main() -> None:
    names = existing_names()
    hashes = existing_hashes()
    urls = sorted(u for u in collect_urls() if "/newyear2027/" in u or "/assets/" in u)
    print("discovered", len(urls))
    added = []
    skipped = 0
    for url in urls:
        name = os.path.basename(urlparse(url).path)
        if not name or name.endswith("/"):
            continue
        if name.lower() in names:
            skipped += 1
            continue
        try:
            data = fetch(url)
        except Exception as exc:
            print("FAIL", url, exc)
            continue
        digest = hashlib.sha256(data).hexdigest()
        if digest in hashes:
            skipped += 1
            print("same-bytes", name)
            continue
        dest_dir = os.path.join(ROOT, folder_for(url))
        os.makedirs(dest_dir, exist_ok=True)
        dest = os.path.join(dest_dir, name)
        with open(dest, "wb") as f:
            f.write(data)
        names.add(name.lower())
        hashes.add(digest)
        added.append(f"{folder_for(url)}/{name} ({len(data)} bytes) {url}")
        print("ADD", added[-1])
    print("skipped_existing", skipped)
    print("added", len(added))
    for line in added:
        print(line)


if __name__ == "__main__":
    main()
