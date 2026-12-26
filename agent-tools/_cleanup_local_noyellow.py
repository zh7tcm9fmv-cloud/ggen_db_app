import json
import urllib.request

POSTS = [
    ("8eaf2c4780bc0581", "aXreUEQKD4dwS6J7DKpfFutL-_SpqGGk", "i787A_mVBKryEpZml75C9YgvQ5WyEMoY"),
    ("55780d99f01675c3", "UXwmaEApWY_jULG9CXdvuXrp1YcokkzW", "s0WOPDKNBn5qUBLkIHRJJp-nwPAKqTXT"),
    ("f69e250e7e7d1315", "cd5cPxZEntmx-0iF8nVZnlSHlfW4FwDG", "yrQZ38SnIUb_ZDRqljtWmuLQqkRflIA_"),
]
for tid, token, author_token in POSTS:
    req = urllib.request.Request(
        "http://127.0.0.1:5000/api/domination/teams/delete",
        data=json.dumps({"id": tid, "token": token, "author_token": author_token}).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        print(tid, resp.status, resp.read().decode())
