# Official Unit/Character Adjustment notice dates

In-game “About Adjustments to Certain Units/Characters” (一部ユニット/キャラクターの調整) **replaces** the previous list each time. Public archives below are the durable history.

## Confirmed notice days (serve these only)

| Date (JST data update) | Theme | Archive sources |
|---|---|---|
| **2026-06-30** | Durability first pass (F91 EX / Seabook) | Altema update log |
| **2026-07-08** | Durability follow-up | [f2pggene](https://f2pggene.cloudfree.jp/2026/07/08/) |
| **2026-07-31** | Gundam W + SD Gaiden | [f2pggene](https://f2pggene.cloudfree.jp/2026/07/31/), Dengeki |
| **2026-08-31** | Z / ZZ | Dengeki 202608/86136 |
| **2026-09-30** | MAP after-move + broad ATK | [f2pggene](https://f2pggene.cloudfree.jp/2026/10/03/13113/), AppMedia, Dengeki |
| **2026-10-31** | Alternative series (Gaelio / Argi / Suletta + kits) | [f2pggene](https://f2pggene.cloudfree.jp/2026/10/31/14586/), AppMedia |
| **2026-11-30** | Universal Century + low-HP WP threshold | [f2pggene](https://f2pggene.cloudfree.jp/2026/11/30/), AppMedia |

Cross-check hubs: [Altema update](https://altema.jp/ggeneeternal/update), [AppMedia 上方修正](https://appmedia.jp/ggene_eternal/80531245).

## Explicitly **not** official (keep out of player BH)

| Dump day | Why excluded |
|---|---|
| **2026-09-11** (Chara Soon) | MD-only rebalance; never in an official adjustment notice |
| **2026-09-17** | Single-char dump stat reshape; no notice |
| **2026-03-25** (and earlier dump diffs) | Mass ability fingerprint noise / taxonomy — not notice patches |

## Wiring

- Allowlist: `scripts/build_balance_history.py` → `OFFICIAL_BALANCE_DATES`
- Player API: `app.py` `_bh_enrich_entry` requires `official` + drops LANG-identical no-op rows
