# Detail dossier shards (`d3`)

Prebuilt anonymous unit/char JSON gzip for `/api/unit/<id>` and `/api/character/<id>`
(default view only — not ranking / SP / SSP / cond).

Serve path: `app._try_serve_detail_shard` → same bytes as live, no GIL assemble.

Build (local Flask up):

```text
python scripts/build_detail_shards.py --langs EN,TW,JA --units 40 --chars 24
python scripts/build_detail_shards.py --all-playable --langs EN
```

Layout: `d3/{unit|character}/{LANG}/{id}.json.gz`. The serve path reads `d3`; `d1` is unused after the splash cache-key bump.
