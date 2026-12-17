#!/usr/bin/env python3
"""One-shot Diff_auto 2026-12-17 resolver — write markdown to Desktop/dump."""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

MD = Path(r"C:\Users\Mikew0911\Desktop\GGen_Database\MasterData_2026-12-17")
OLD = Path(r"C:\Users\Mikew0911\Desktop\GGen_Database\MasterData_2026-12-12")
LANG = Path(r"C:\Users\Mikew0911\Desktop\GGen_Database\Lang_MasterData_2026-12-17")
OUT = Path(r"C:\Users\Mikew0911\Desktop\dump")
JST = timezone(timedelta(hours=9))


def load(p: Path):
    d = json.loads(p.read_text(encoding="utf-8"))
    if isinstance(d, dict):
        for k in ("data", "Data"):
            if isinstance(d.get(k), list):
                return d[k]
        vals = list(d.values())
        if vals and isinstance(vals[0], list):
            return vals[0]
    return d if isinstance(d, list) else []


def nid(v) -> str:
    if v is None:
        return "0"
    s = str(v).strip()
    return s if s else "0"


def lang_map(name: str) -> dict[str, str]:
    rows = load(LANG / name)
    out: dict[str, str] = {}
    for r in rows:
        if not isinstance(r, dict):
            continue
        i = r.get("id", r.get("Id"))
        v = r.get("value", r.get("Text", r.get("text")))
        if i is not None and v is not None:
            out[str(i)] = str(v)
    return out


def fmt_ms(ms) -> str:
    if not ms:
        return "?"
    return datetime.fromtimestamp(ms / 1000, tz=JST).strftime("%Y-%m-%d %H:%M JST")


def main() -> None:
    sched = {nid(r["Id"]): r for r in load(MD / "m_schedule.json")}

    def sched_lab(sid) -> str:
        r = sched.get(nid(sid))
        if not r:
            return f"schedule {sid} MISSING"
        return f"{fmt_ms(r.get('StartDatetime'))} → {fmt_ms(r.get('EndDatetime'))}"

    ev_lang = lang_map("m_event.json")
    item_lang = lang_map("m_item.json")
    gift_lang = lang_map("m_gift_message.json")
    op_lang = lang_map("m_option_parts.json")
    title_lang = lang_map("m_profile_title.json")
    unit_lang = lang_map("m_unit.json")
    rest_lang = lang_map("m_invasion_restriction_event_restriction.json")
    rest_lvl_lang = lang_map("m_invasion_restriction_event_restriction_level.json")
    mission_lang = lang_map("m_mission.json")
    motif_lang = lang_map("m_league_event_motif.json")
    bc_lang = lang_map("m_invasion_restriction_event_battle_condition.json")
    stage_lang = lang_map("m_stage.json")

    lines: list[str] = []
    lines.append("# GGEN Diff_auto 2026-12-17 — EN + notes")
    lines.append("")
    lines.append("Source: `MasterData_2026-12-12` → `MasterData_2026-12-17` (+ Lang same dates).")
    lines.append("")

    # ---- Special Ops ----
    lines.append("## 1. Fierce Enemy Assault — Special Ops (特務) for Destiny Impulse")
    lines.append("")
    so_stages = load(MD / "m_invasion_restriction_event_stage.json")
    for r in so_stages:
        gid = nid(r.get("InvasionEventStageGroupId"))
        uid = nid(r.get("UnitId"))
        uname = unit_lang.get(f"11010000{uid}") or unit_lang.get(f"110100001{uid}") or "?"
        # Destiny Impulse NameLanguageId 110100001333000100
        if uid == "1333000100":
            uname = unit_lang.get("110100001333000100", uname)
        if uid == "1055000260":
            uname = unit_lang.get("110100001055000260", uname)
        lines.append(
            f"- SO stage `{r.get('Id')}` · FEA group `{gid}` · combat StageId `{r.get('StageId')}` · "
            f"Unit `{uid}` ({uname}) · unlock clear Lv `{r.get('ReleaseConditionClearLevel')}` · "
            f"score unlock `{r.get('RestrictionReleaseConditionScore')}` · Haro record `{r.get('ProfileAchievementRecordId')}`"
        )
    lines.append("")

    for eid in (120001, 120002):
        ev = next(r for r in load(MD / "m_event.json") if r.get("Id") == eid)
        title = ev_lang.get(str(ev["TitleLanguageId"]), "LANG missing")
        lines.append(f"### Event `{eid}` — {title}")
        lines.append(f"- ResourceId: `{ev.get('ResourceId')}`")
        lines.append(f"- Schedule: {sched_lab(ev.get('ScheduleId'))}")
        lines.append(f"- Challenge schedule: {sched_lab(ev.get('ChallengeScheduleId'))}")
        lines.append(f"- PickupRewardSetId: `{ev.get('PickupRewardSetId')}`")
        lines.append("")

    rest04 = [
        r
        for r in load(MD / "m_invasion_restriction_event_restriction.json")
        if nid(r.get("InvasionEventStageGroupId")) == "90200004"
    ]
    lines.append(f"### Restrictions for FEA `90200004` ({len(rest04)})")
    for r in sorted(rest04, key=lambda x: (x.get("SortOrder") or 0, x.get("Id") or 0)):
        name = rest_lang.get(str(r.get("NameLanguageId")), "")
        desc = rest_lang.get(str(r.get("DescriptionLanguageId")), "")
        lines.append(
            f"- sort `{r.get('SortOrder')}` · Id `{r.get('Id')}` · cat `{r.get('CategoryTypeIndex')}` · "
            f"icon `{r.get('IconResourceId')}` · **{name}**"
        )
        if desc:
            lines.append(f"  - {desc}")
    lines.append("")

    mgs = [g for g in load(MD / "m_mission_group.json") if g.get("EventId") == 120002]
    missions = [
        m
        for m in load(MD / "m_mission.json")
        if any(m.get("MissionGroupId") == g["Id"] for g in mgs)
    ]
    lines.append(f"### Missions for event 120002: {len(missions)} (groups {len(mgs)})")
    for g in mgs:
        lines.append(
            f"- MissionGroup `{g.get('Id')}` TransitionId `{g.get('TransitionId')}` "
            f"avail `{g.get('AvailableScheduleId')}` recv `{g.get('ReceivableScheduleId')}`"
        )
    for m in missions[:8]:
        t = mission_lang.get(str(m.get("TitleLanguageId")), "")
        lines.append(f"- Mission `{m.get('Id')}` — {t}")
    if len(missions) > 8:
        lines.append(f"- … +{len(missions) - 8} more")
    lines.append("")

    # New tables
    lines.append("## 2. New MasterData tables")
    lines.append("")
    for name in (
        "m_invasion_restriction_event_bromide.json",
        "m_invasion_restriction_event_weapon_trait.json",
        "m_league_buff_set_content.json",
        "m_league_event_rank_appeal_reward.json",
    ):
        rows = load(MD / name)
        lines.append(f"### `{name}` ({len(rows)} rows)")
        for r in rows[:12]:
            lines.append(f"- `{r}`")
        if len(rows) > 12:
            lines.append(f"- … +{len(rows) - 12} more")
        lines.append("")

    # New events
    lines.append("## 3. New / changed events")
    lines.append("")
    old_e = {r["Id"] for r in load(OLD / "m_event.json")}
    for r in load(MD / "m_event.json"):
        if r["Id"] in old_e:
            continue
        title = ev_lang.get(str(r.get("TitleLanguageId")), "LANG missing")
        lines.append(f"- **Event `{r['Id']}`** type `{r.get('EventTypeIndex')}` — {title}")
        lines.append(f"  - Resource `{r.get('ResourceId')}`")
        lines.append(f"  - {sched_lab(r.get('ScheduleId'))}")
        lines.append(f"  - Challenge: {sched_lab(r.get('ChallengeScheduleId'))}")
    lines.append("")

    # Event banner
    old_eb = {r["Id"] for r in load(OLD / "m_event_banner.json")}
    new_eb = [r for r in load(MD / "m_event_banner.json") if r["Id"] not in old_eb]
    if new_eb:
        lines.append("### Event banners added")
        for r in new_eb:
            lines.append(f"- `{r}`")
        lines.append("")

    # Gift
    lines.append("## 4. Gift + schedules")
    lines.append("")
    old_g = {r["Id"] for r in load(OLD / "m_gift_message.json")}
    for r in load(MD / "m_gift_message.json"):
        if r["Id"] in old_g:
            continue
        lines.append(f"- **GiftMessage `{r.get('Id')}`**")
        for k, v in r.items():
            extra = ""
            if "Language" in k:
                extra = f" → {gift_lang.get(str(v), '')}"
            lines.append(f"  - {k}: `{v}`{extra}")
    lines.append("")
    old_s = {r["Id"] for r in load(OLD / "m_schedule.json")}
    lines.append("### New schedules")
    for r in load(MD / "m_schedule.json"):
        if r["Id"] in old_s:
            continue
        lines.append(f"- `{r['Id']}` — {sched_lab(r['Id'])}")
    lines.append("")

    # Option parts
    lines.append("## 5. Option parts (Modifications / 選擇性零件)")
    lines.append("")
    old_op = {r["Id"] for r in load(OLD / "m_option_parts.json")}
    for r in load(MD / "m_option_parts.json"):
        if r["Id"] in old_op:
            continue
        name = op_lang.get(str(r.get("NameLanguageId")), "")
        lines.append(
            f"- `{r.get('Id')}` — **{name}** · rarity `{r.get('RarityTypeIndex')}` · "
            f"resource `{r.get('ResourceId')}`"
        )
    lines.append("")

    # Items
    lines.append("## 6. New items")
    lines.append("")
    old_i = {r["Id"] for r in load(OLD / "m_item.json")}
    for r in load(MD / "m_item.json"):
        if r["Id"] in old_i:
            continue
        name = item_lang.get(str(r.get("NameLanguageId")), "")
        lines.append(
            f"- `{r.get('Id')}` · ItemTypeIndex `{r.get('ItemTypeIndex')}` — **{name}** · "
            f"resource `{r.get('ResourceId')}`"
        )
    lines.append("")

    # League
    lines.append("## 7. Master League")
    lines.append("")
    def row_id(r: dict):
        return r.get("Id", r.get("id", r.get("EventId", r.get("eventId"))))

    old_le = {row_id(r) for r in load(OLD / "m_league_event.json") if isinstance(r, dict)}
    for r in load(MD / "m_league_event.json"):
        if not isinstance(r, dict) or row_id(r) in old_le:
            continue
        lines.append(f"- **New league event EventId `{row_id(r)}`**")
        for k in (
            "ScheduleId",
            "MotifId",
            "MotifTypeIndex",
            "LeagueBuffSetId",
            "StageId",
            "BuffId",
        ):
            if k in r and r.get(k) not in (None, 0, "0"):
                lines.append(f"  - {k}: `{r[k]}`" + (f" — {sched_lab(r[k])}" if k == "ScheduleId" else ""))
        lines.append(f"  - full: `{r}`")
    old_m = {row_id(r) for r in load(OLD / "m_league_event_motif.json") if isinstance(r, dict)}
    for r in load(MD / "m_league_event_motif.json"):
        if not isinstance(r, dict) or row_id(r) in old_m:
            continue
        lab = motif_lang.get(str(r.get("NameLanguageId") or r.get("TitleLanguageId") or ""), "")
        lines.append(f"- New motif `{row_id(r)}` — {lab} · `{r}`")
    lines.append("")
    lines.append(
        f"- league_buff_target +2; battle_result +4; cut_in +8; season_reward_group_content +36; "
        f"rank_group +6; stage_initial_position groups expanded; new tables "
        f"`m_league_buff_set_content`, `m_league_event_rank_appeal_reward`."
    )
    lines.append("")

    # Profile titles
    lines.append("## 8. Profile titles")
    lines.append("")
    old_t = {r["Id"] for r in load(OLD / "m_profile_title.json")}
    nt = [r for r in load(MD / "m_profile_title.json") if r["Id"] not in old_t]
    lines.append(f"Added **{len(nt)}** titles:")
    for r in nt:
        name = title_lang.get(str(r.get("NameLanguageId") or r.get("TitleLanguageId") or ""), "")
        lines.append(f"- `{r.get('Id')}` — {name}")
    lines.append("")

    # Stages
    lines.append("## 9. Stages / maps")
    lines.append("")
    old_st = {r["Id"] for r in load(OLD / "m_stage.json")}
    for r in load(MD / "m_stage.json"):
        if r["Id"] in old_st:
            continue
        sn = stage_lang.get(str(r.get("NameLanguageId") or ""), "")
        lines.append(f"- Stage `{r.get('Id')}` — {sn} · `{ {k:r.get(k) for k in list(r)[:12]} }`")
    lines.append("")
    lines.append(
        "- Map NPC / AI: +7 NPCs; large `m_map_npc_ai` churn (~23423 rows) includes schema removal of "
        "`AiSupportActionRuleParameterTypeIndex` (100% of changed rows)."
    )
    lines.append("")

    # Traits / abilities
    lines.append("## 10. Traits / abilities / SP targets")
    lines.append("")
    lines.append(
        f"- abilities +3; traits +10; trait_condition +7; trait_set +8; trait_set_detail +5; "
        f"unit_specialize_material_target +2; formation indexes expanded."
    )
    lines.append("")

    # Rewards volume
    lines.append("## 11. Rewards / missions volume")
    lines.append("")
    lines.append(
        f"- reward / reward_set_content **+209** each; missions +33; mission_groups +8; "
        f"game_event_condition +23; transitions +2."
    )
    lines.append("")

    # SO readiness note
    lines.append("## 12. Site readiness notes")
    lines.append("")
    lines.append(
        "- FEA Special Ops for `90200004` is fully present in this MD (stage `90240004`, event `120002`)."
    )
    lines.append(
        "- App resolver must pick event per group (not hardcode `120001`) — already patched locally."
    )
    lines.append(
        "- New banner asset expected: `ie_restriction_banner_120002` (+ locale variants). "
        "Restriction icons may reuse existing `trait_restriction_*` or add new ResourceIds."
    )
    lines.append(
        "- New SO tables `m_invasion_restriction_event_bromide` / `_weapon_trait` are client/combat "
        "hooks; site Special Ops panel does not need them for browse/detail unless we surface bromide/weapon overrides later."
    )
    lines.append("")

    OUT.mkdir(parents=True, exist_ok=True)
    out_path = OUT / "GGEN_Diff_auto_20261217_EN.md"
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("wrote", out_path)
    print("SO restrictions 90200004:", len(rest04))
    print("event 120002 title:", ev_lang.get("250100000000120002"))
    print("missions 120002:", len(missions))


if __name__ == "__main__":
    main()
