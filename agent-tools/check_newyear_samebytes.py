import hashlib
import os
import urllib.request

ROOT = r"C:\Users\Mikew0911\Desktop\2026 → 2027"
URLS = [
    "https://gget.ggame.jp/assets/newyear2027/img/cdae10953ba9.webp",
    "https://gget.ggame.jp/assets/newyear2027/img/e49000b72192.webp",
]


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> None:
    local = {}
    for dirpath, _, files in os.walk(ROOT):
        for name in files:
            path = os.path.join(dirpath, name)
            with open(path, "rb") as f:
                local.setdefault(sha(f.read()), []).append(os.path.relpath(path, ROOT))
    for url in URLS:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = resp.read()
        digest = sha(data)
        print(os.path.basename(url), len(data), digest[:12], "local", local.get(digest))


if __name__ == "__main__":
    main()
