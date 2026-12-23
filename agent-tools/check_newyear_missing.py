"""List newyear2027 assets referenced by all locales that are not on disk."""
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


def disk_index():
    by_name = {}
    for dirpath, _, files in os.walk(ROOT):
        for name in files:
            path = os.path.join(dirpath, name)
            by_name[name.lower()] = path
    return by_name


def main() -> None:
    urls: set[str] = set()
    pages = [f"{BASE}/{loc}/newyear2027/" for loc in LOCALES]
    for page in pages:
        html = fetch(page).decode("utf-8", "replace")
        for m in ASSET_RE.finditer(html):
            raw = next(g for g in m.groups() if g and not g.startswith(("'", '"')))
            urls.add(urljoin(page, raw))
    extra = [u for u in urls if u.endswith((".css", ".js"))]
    for src in extra:
        body = fetch(src).decode("utf-8", "replace")
        for m in ASSET_RE.finditer(body):
            raw = next(g for g in m.groups() if g and not g.startswith(("'", '"')))
            urls.add(urljoin(src, raw))

    have = disk_index()
    missing = []
    stale = []
    for url in sorted(urls):
        name = os.path.basename(urlparse(url).path)
        if not name or "." not in name:
            continue
        if "/newyear2027/" not in url and "/assets/" not in url:
            continue
        path = have.get(name.lower())
        if not path:
            missing.append(url)
            continue
        if name.lower().endswith((".css", ".js", ".woff2")):
            data = fetch(url)
            with open(path, "rb") as f:
                local = f.read()
            if hashlib.sha256(data).digest() != hashlib.sha256(local).digest():
                stale.append((url, len(local), len(data)))
    print("discovered", len(urls))
    print("missing", len(missing))
    for u in missing:
        print("MISSING", u)
    print("same-name-different-bytes", len(stale))
    for url, a, b in stale:
        print("STALE", url, "local", a, "remote", b)
    counts = {}
    for dirpath, _, files in os.walk(ROOT):
        rel = os.path.relpath(dirpath, ROOT)
        if rel == ".":
            continue
        counts[rel.split(os.sep)[0]] = counts.get(rel.split(os.sep)[0], 0) + len(files)
    print("folder_counts", counts)


if __name__ == "__main__":
    main()
