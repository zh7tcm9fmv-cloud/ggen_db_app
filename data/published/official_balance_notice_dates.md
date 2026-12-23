# Official Unit/Character Adjustment history

Player-facing Balance History (`/bh` + detail panels) shows **Bandai-announced adjustments only**.
Raw MasterData dump diffs stay in `balance_history.json` for audits but are **not** shipped
(`official: false`).

## How we decide (gget-db style)

**Explicit entity allowlists per date** in `scripts/build_balance_history.py` → `OFFICIAL_SCOPED`.

| Do | Don’t |
|---|---|
| Copy names from Dengeki / f2pggene / in-game notice → resolve to LANG ids | Treat a whole dump day as official |
| Keep curated pre-series one-offs | Infer pilots from “any ability fingerprint” |
| Archive official **weapon attribute / type** (`m_weapon`) + status Power/EN | Ship Gaplant body / Asemu TraitType remaps / F90 on 7/08 |
| Archive official **shared combat rules** (e.g. 11/30 low-HP weapon POWER threshold) | Leave taxonomy / SpMax / sibling-form noise as player BH |
| Leave taxonomy / SpMax / sibling-form noise `official: false` |  |

This matches how [gget-db](https://gget-db.com/) keeps **性能調整履歴**: notice-listed kits only, not every MD row that moved that day.

## Timeline

### Pre-series (before the monthly notice title)

| Date | What | Source |
|---|---|---|
| **2025-10-09** | UR Support **Anavel Gato** EX — GP02A (EX) phys max range +1 | Official X `@ggene_eternal` (curated) |
| **2025-11-11** | **Sinanju (EX)** — Vigor beam-range → phys+beam | Official X / notice (curated) |
| **2026-03-25** | GN Field / Positron Reflector / Deathscythe evade family | Dengeki / Altema 1st Anniv — **units only** |
| **2026-04-30** | **Narrative A-Packs (EX)** | Official notice — unit `1144000150` only |

### Monthly notice series (from F91 day)

Same day as **F91 main stage / gacha** (2026-06-30), Bandai started the ongoing
“About Adjustments to Certain Units/Characters” durability / series passes.
That is the start of the regular official sheet — not every prior dump.

| Date (JST) | Theme | Allowlist source |
|---|---|---|
| **2026-06-30** | F91 EX + Seabook Durability only | Altema / stream |
| **2026-07-08** | Durability follow-up (Gundam EX, FA Thunderbolt, GP03… + Amuro MSG) | [f2pggene](https://f2pggene.cloudfree.jp/2026/07/08/) — **not** F90 |
| **2026-07-31** | Gundam W + SD Gaiden | [Dengeki](https://dengekionline.com/article/202608/83091) — Duo EW + Black Dragon pilots |
| **2026-08-31** | Z / ZZ | [f2pggene](https://f2pggene.cloudfree.jp/2026/08/31/) — Kamille + Judau only |
| **2026-09-30** | MAP after-move + ATK | [f2pggene](https://f2pggene.cloudfree.jp/2026/10/03/13113/) |
| **2026-10-31** | Alternative series | [f2pggene](https://f2pggene.cloudfree.jp/2026/10/31/14586/) |
| **2026-11-30** | UC + low-HP WP threshold | [f2pggene](https://f2pggene.cloudfree.jp/2026/11/30/) |
| **2026-12-23** | SEED series units/characters | In-game notice 2026-12-23 12:00 JST（一部ユニット/キャラクターの調整） |

## Explicitly **not** official

| Dump day / row class | Why |
|---|---|
| **2026-09-11** Chara Soon | MD-only; never in an official adjustment notice |
| **2026-09-17** | Single-char dump reshape; no notice |
| TraitType-only renumbers (51→86) | Taxonomy (Asemu / Banagher / Argi on 8/31) |
| SpMax / tag fingerprint noise | Same dump as a notice, not on the sheet |
| Extra transform bodies not named | e.g. Gaplant (non-MA), Hambrabi MA on 8/31 |

## Wiring

- Allowlist: `OFFICIAL_SCOPED` + `CURATED_OFFICIAL` in `scripts/build_balance_history.py`
- Player API: `app.py` `_bh_enrich_entry` requires `official` + drops LANG-identical / type-remap no-ops
- After editing allowlists: `python scripts/build_balance_history.py`
