# Official Unit/Character Adjustment history

Player-facing Balance History (`/bh` + detail panels) shows **Bandai-announced adjustments only**.
Raw MasterData dump diffs (taxonomy, Chara Soon reshapes, no-ops) stay in
`balance_history.json` for audits but are **not** shipped (`official: false`).

## Rule of thumb

| Include | Exclude |
|---|---|
| In-game “About Adjustments to Certain Units/Characters” | Dump-only days (e.g. **2026-09-11 Chara Soon**) |
| Official X / notice ability buffs or hotfixes | LANG-identical trait remaps |
| Scoped pre-series buffs (entity allowlist) | Mass character fingerprint noise on mixed days |

## Pre-series (before the monthly notice title)

| Date | What | Source | Notes |
|---|---|---|---|
| **2025-10-09** | UR Support **Anavel Gato** EX — add phys max range +1 when piloting **GP02A (EX)** | Official X `@ggene_eternal` | First known released-UR kit adjustment; **curated** (no local 2025 MD) |
| **2025-11-11** | **Sinanju (EX)** — Vigor beam-range ability → phys+beam (intended fix) | Official X / in-game notice | Curated; framed as bugfix but player-facing |
| **2026-03-25** | GN Field / Positron Reflector / Deathscythe evade ability family | Dengeki / Altema 1st Anniv | MD-backed; **units only** (char fingerprint noise out) |
| **2026-04-30** | **Narrative A-Packs (EX)** NT-D + DEF/ACC ability | Official notice / Dengeki | MD-backed; unit `1144000150` only |

## Monthly notice series

Units (and supporters) on these dump days ship as official. **Characters** only ship when the MD row has a real ability/content signal — SpMax/tag fingerprint reshuffles and **TraitType-only renumbers** (e.g. 51→86 Support Attack/Counter, same value/cond/desc_lid) stay `official: false` (archive only). Cross-check pilot lists against Dengeki / f2pggene, not “every char id that moved in the dump.”

| Date (JST data update) | Theme | Archive sources |
|---|---|---|
| **2026-06-30** | Durability first pass (F91 EX / Seabook) | Altema update log |
| **2026-07-08** | Durability follow-up | [f2pggene](https://f2pggene.cloudfree.jp/2026/07/08/) |
| **2026-07-31** | Gundam W + SD Gaiden | [Dengeki](https://dengekionline.com/article/202608/83091), [f2pggene](https://f2pggene.cloudfree.jp/2026/07/31/) — pilots: Duo EW + Monster Black Dragon only (not Trowa/Wufei SpMax noise) |
| **2026-08-31** | Z / ZZ | Dengeki 202608/86136 — Kamille / Judau ability adds; **not** Asemu/Banagher/Argi TraitType 51→86 taxonomy |
| **2026-09-30** | MAP after-move + broad ATK | [f2pggene](https://f2pggene.cloudfree.jp/2026/10/03/13113/), AppMedia, Dengeki |
| **2026-10-31** | Alternative series (Gaelio / Argi / Suletta + kits) | [f2pggene](https://f2pggene.cloudfree.jp/2026/10/31/14586/), AppMedia |
| **2026-11-30** | Universal Century + low-HP WP threshold | [f2pggene](https://f2pggene.cloudfree.jp/2026/11/30/), AppMedia |

Cross-check hubs: [Altema update](https://altema.jp/ggeneeternal/update), [AppMedia 上方修正](https://appmedia.jp/ggene_eternal/80531245).

## Explicitly **not** official (keep out of player BH)

| Dump day | Why excluded |
|---|---|
| **2026-09-11** (Chara Soon) | MD-only rebalance; never in an official adjustment notice |
| **2026-09-17** | Single-char dump stat reshape; no notice |
| Other early dump diffs without Bandai notice | Taxonomy / packaging noise |

## Wiring

- Allowlist: `scripts/build_balance_history.py` → `OFFICIAL_NOTICE_DATES` + `OFFICIAL_SCOPED` + `CURATED_OFFICIAL`
- Player API: `app.py` `_bh_enrich_entry` requires `official` + drops LANG-identical no-op rows
