"""Build labeled New Year 2027 gacha-sim preview pools.

Used only while m_gasha has no rows for 2612500301 / 2612500406.
When those gasha ids land in MasterData, the sim stops serving these files
and builds the official pool instead.
Base pool is the current featured assembly 2612100302 (official rates + master).
Announced UR kits are rate-up pickups. Announced new SSR use the featured
up from previous pickup banners: 2.0% per SSR unit when five units are
featured, 1.0% per featured SSR supporter. Official 提供割合 replaces this.
New-kit display names stay the official JA announcement strings until game LANG exists.

  python scripts/build_gacha_sim_newyear_preview.py
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE_GASHA = "2612100302"
OUT_DIR = ROOT / "data" / "published" / "gacha_sim"
LANGS = ("EN", "JA", "TW", "HK")

# Official JA announcement names (PR Times 2026-12-23). Game LANG for the new kits is not in yet.
NEW_UNITS = (
    {
        "id": "preview-g4200u00850",
        "name": "G-セルフ(パーフェクトパック)(EX)",
        "art": "unit_portraits/ub_g4200u00850.webp",
        "charArt": "portraits/cb_g4200c00102.webp",
        "limited": True,
    },
    {
        "id": "preview-g3500u00550",
        "name": "デスティニーガンダムSpecⅡ(EX)",
        "art": "unit_portraits/ub_g3500u00550.webp",
        "charArt": "portraits/cb_g3500c00500.webp",
        "limited": True,
        # Wings fill the top of the bromide; H2/14% crops only the wing tips.
        "bromide_height": "5",
    },
    {
        "id": "preview-g4200u02250",
        "name": "カバカーリー(EX)",
        "art": "unit_portraits/ub_g4200u02250.webp",
        "charArt": "portraits/cb_g4200c01901.webp",
        "limited": False,
    },
)
NEW_SUPPORTER = {
    "id": "preview-g4200s00100",
    "name": "アイーダ・スルガン&メガファウナ",
    "art": "Supporters/sb_g4200s00100.webp",
    "limited": True,
}

# Official slide 新登場 SSR on the new limited pickup banner. Names stay the JA slide strings.
# ザンスガット（ケルベス機） is ub_g4200u02700 (rounded red head / pink visor), not the
# Gundam-head develop unit whose icon is Sprite/devm_3178.webp (ub_g4200u00400).
NEW_SSR_UNITS = (
    {
        "id": "preview-g4200u02700",
        "name": "ザンスガット（ケルベス機）",
        "art": "unit_portraits/ub_g4200u02700.webp",
        "charArt": "portraits/cb_g4200c00701.webp",
        "bromide_height": "2",
    },
    {
        "id": "preview-g4200u03600",
        "name": "宇宙用ジャハナム（クリム・ニック専用機）",
        "art": "unit_portraits/ub_g4200u03600.webp",
        "charArt": "portraits/cb_g4200c01401.webp",
        "bromide_height": "3",
    },
    {
        "id": "preview-g4200u04600",
        "name": "マックナイフ（マスク機）",
        "art": "unit_portraits/ub_g4200u04600.webp",
        "charArt": "portraits/cb_g4200c01900.webp",
        "bromide_height": "3",
    },
    {
        "id": "preview-g4200u02000",
        "name": "ガイトラッシュ",
        "art": "unit_portraits/ub_g4200u02000.webp",
        "charArt": "portraits/cb_g4200c02600.webp",
        "bromide_height": "2",
    },
    {
        "id": "preview-g3300u07000",
        "name": "デスティニーガンダム（ハイネ・ヴェステンフルス専用機）",
        "art": "unit_portraits/ub_g3300u07000.webp",
        "charArt": "portraits/cb_g3300c01100.webp",
        "bromide_height": "2",
    },
)
NEW_SSR_SUPPORTERS = (
    {
        "id": "preview-g4200s00300",
        "name": "グシオン・スルガン＆ラトルパイソン",
        "art": "Supporters/sb_g4200s00300.webp",
    },
    {
        "id": "preview-g4200s00200",
        "name": "マッシュナー・ヒューム＆クノッソス",
        "art": "Supporters/sb_g4200s00200.webp",
    },
    {
        "id": "preview-g3000s00800",
        "name": "アーノルド・ノイマン＆アークエンジェル",
        "art": "Supporters/sb_g3000s00800.webp",
    },
)

BANNER_NAME = {
    "2612500301": {
        "EN": "New Limited UR Unit & New Limited UR Supporter!",
        "JA": "新限定URユニット＆新限定URサポーター追加！",
        "TW": "追加新限定UR單位＆新限定UR支援人員！",
        "HK": "追加新限定UR單位＆新限定UR支援人員！",
    },
    "2612500406": {
        "EN": "Limited UR Unit & Limited UR Supporter Returns!",
        "JA": "限定URユニット＆限定URサポーター再登場！",
        "TW": "限定UR單位＆限定UR支援人員復刻登場！",
        "HK": "限定UR單位＆限定UR支援人員復刻登場！",
    },
}

UR_PICKUP_W = 0.75
URS_PICKUP_W = 0.30
# Previous 5-SSR-unit pickup banners (2611200302 / 2610500306 / 2609500301).
SSRU_PICKUP_W = 2.0
# Previous featured SSR supporter rate. Three at 1.0% fill the 3% SSRS slot.
SSRS_PICKUP_W = 1.0
# Same BromideHeightIndex → object-position Y map as the official pool builder.
POR_Y_BY_HEIGHT = {"0": "8%", "1": "12%", "2": "14%", "3": "24%", "4": "34%", "5": "44%"}


def _load_builder():
    path = ROOT / "_mocks" / "build_gacha_sim_pool.py"
    spec = importlib.util.spec_from_file_location("build_gacha_sim_pool", path)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


def _category_map(rows):
    return {str(k): float(v) for k, v in rows}


def _reweight(pool: dict, normal: list) -> None:
    cat = _category_map(normal)
    for bucket, items in pool.items():
        picks = [it for it in items if it.get("pickup")]
        rest = [it for it in items if not it.get("pickup")]
        pick_sum = sum(float(it.get("w") or 0) for it in picks)
        remain = max(float(cat.get(bucket) or 0) - pick_sum, 0.0)
        each = (remain / len(rest)) if rest else 0.0
        for it in rest:
            it["pickup"] = False
            it["w"] = each


def _limited_unit_ids() -> set[str]:
    rows = json.loads((ROOT / "data" / "EN" / "master" / "m_gasha_content_detail.json").read_text(encoding="utf-8"))
    out = set()
    for row in rows:
        if str(row.get("RewardTypeIndex")) != "3":
            continue
        if row.get("IsLimitedTime") not in (True, 1, "1", "true", "True"):
            continue
        tid = str(row.get("RewardTargetId") or "").strip()
        if tid and tid != "0":
            out.add(tid)
    return out


def _master_unit_card(unit_id: str, lang: str) -> dict:
    units = json.loads((ROOT / "data" / "EN" / "master" / "m_unit.json").read_text(encoding="utf-8"))
    chars = json.loads((ROOT / "data" / "EN" / "master" / "m_character.json").read_text(encoding="utf-8"))
    ulang = {
        str(r["id"]): r["value"]
        for r in json.loads((ROOT / "data" / lang / "lang" / "m_unit.json").read_text(encoding="utf-8"))
    }
    unit = next(u for u in units if str(u.get("Id")) == str(unit_id))
    char_res = {}
    for c in chars:
        cid = str(c.get("Id") or "")
        for k in ("BromideResourceId", "ResourceId", "ListResourceId"):
            v = str(c.get(k) or "").strip()
            if v and v != "0":
                char_res[cid] = v
                break
    role = {"1": "Attack", "2": "Durability", "3": "Support"}.get(str(unit.get("RoleTypeIndex")), "")
    brom = str(unit.get("BromideResourceId") or "").strip()
    rec = str(unit.get("RecommendCharacterId") or "0")
    char_art = ""
    if rec and rec != "0":
        rid = char_res.get(rec) or ""
        if rid:
            char_art = f"portraits/cb_{rid}.webp"
    name = ulang.get(str(unit.get("NameLanguageId") or ""), str(unit_id))
    height = str(unit.get("BromideHeightIndex") or "0")
    limited_ids = _limited_unit_ids()
    return {
        "id": str(unit_id),
        "name": name,
        "role": role,
        "art": f"unit_portraits/ub_{brom}.webp" if brom else "",
        "charArt": char_art,
        "recommend_character_id": rec if rec != "0" else "",
        "por_y": POR_Y_BY_HEIGHT.get(height, "14%"),
        "bromide_height": height,
        "limited": str(unit_id) in limited_ids,
        "pickup": True,
        "w": UR_PICKUP_W,
    }


def _master_supp_card(supp_id: str, lang: str) -> dict:
    supps = json.loads((ROOT / "data" / "EN" / "master" / "m_supporter.json").read_text(encoding="utf-8"))
    slang = {
        str(r["id"]): r["value"]
        for r in json.loads((ROOT / "data" / lang / "lang" / "m_supporter.json").read_text(encoding="utf-8"))
    }
    supp = next(s for s in supps if str(s.get("Id")) == str(supp_id))
    brom = str(supp.get("ResourceId") or supp.get("BromideResourceId") or "").strip()
    name = slang.get(str(supp.get("NameLanguageId") or ""), str(supp_id))
    return {
        "id": str(supp_id),
        "name": name,
        "role": "",
        "art": f"Supporters/sb_{brom}.webp" if brom else "",
        "charArt": "",
        "limited": True,
        "pickup": True,
        "w": URS_PICKUP_W,
    }


def _upsert(bucket: list, card: dict) -> None:
    cid = str(card["id"])
    for i, it in enumerate(bucket):
        if str(it.get("id")) == cid:
            bucket[i] = card
            return
    bucket.append(card)


def _clear_pickups(pool: dict) -> None:
    for items in pool.values():
        for it in items:
            it["pickup"] = False


def build_preview(mod, gasha_id: str, lang: str) -> dict:
    data = mod.build(BASE_GASHA, lang=lang)
    pool = data["pool"]
    _clear_pickups(pool)

    if gasha_id == "2612500301":
        for spec in NEW_UNITS:
            card = {
                "id": spec["id"],
                "name": spec["name"],
                "role": "",
                "art": spec["art"],
                "charArt": spec["charArt"],
                "recommend_character_id": "",
                "bromide_height": str(spec.get("bromide_height") or "2"),
                "por_y": POR_Y_BY_HEIGHT.get(str(spec.get("bromide_height") or "2"), "14%"),
                "limited": bool(spec["limited"]),
                "pickup": True,
                "w": UR_PICKUP_W,
                "preview_only": True,
            }
            _upsert(pool["URU"], card)
        _upsert(
            pool["URS"],
            {
                "id": NEW_SUPPORTER["id"],
                "name": NEW_SUPPORTER["name"],
                "role": "",
                "art": NEW_SUPPORTER["art"],
                "charArt": "",
                "limited": True,
                "pickup": True,
                "w": URS_PICKUP_W,
                "preview_only": True,
            },
        )
        for spec in NEW_SSR_UNITS:
            height = str(spec.get("bromide_height") or "2")
            _upsert(
                pool["SSRU"],
                {
                    "id": spec["id"],
                    "name": spec["name"],
                    "role": "",
                    "art": spec["art"],
                    "charArt": spec["charArt"],
                    "recommend_character_id": "",
                    "bromide_height": height,
                    "por_y": POR_Y_BY_HEIGHT.get(height, "14%"),
                    "limited": False,
                    "pickup": True,
                    "w": SSRU_PICKUP_W,
                    "preview_only": True,
                },
            )
        for spec in NEW_SSR_SUPPORTERS:
            _upsert(
                pool["SSRS"],
                {
                    "id": spec["id"],
                    "name": spec["name"],
                    "role": "",
                    "art": spec["art"],
                    "charArt": "",
                    "limited": False,
                    "pickup": True,
                    "w": SSRS_PICKUP_W,
                    "preview_only": True,
                },
            )
    elif gasha_id == "2612500406":
        # 12/31 return notice: Destiny Gundam (EX), Red Frame Kai (EX), Infinite Justice Gundam (EX).
        # Limited UR supporter remains Lacus Clyne & Eternal from the New Year return banner.
        # Existing kits keep locale LANG. Infinite Justice Gundam (EX) is not a limited unit.
        _upsert(pool["URU"], _master_unit_card("1330000750", lang))
        _upsert(pool["URU"], _master_unit_card("1339000150", lang))
        _upsert(pool["URU"], _master_unit_card("1330002850", lang))
        _upsert(pool["URS"], _master_supp_card("1300000450", lang))
    else:
        raise ValueError(gasha_id)

    _reweight(pool, data["normal"])
    data["gasha_id"] = gasha_id
    data["name"] = BANNER_NAME[gasha_id][lang]
    data["lang"] = lang
    data["logo_resource_id"] = f"gasha_logo_{gasha_id}"
    data["appeal_banner_id"] = gasha_id
    data["pity_count"] = 100
    data["once_roll_count"] = 10
    data["fake_once_roll_count"] = 0
    data["display_pull_n"] = 10
    data["required_tickets"] = 0
    data["guarantee_tail"] = 1
    data["bulk_mode"] = False
    data["preview"] = True
    data["preview_base_gasha_id"] = BASE_GASHA
    data["pickup_ids"] = sorted(
        str(it.get("id"))
        for bucket in pool.values()
        for it in bucket
        if it.get("pickup")
    )
    data["counts"] = {k: len(v) for k, v in pool.items()}
    return data


def main() -> None:
    mod = _load_builder()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for gid in ("2612500301", "2612500406"):
        for lang in LANGS:
            data = build_preview(mod, gid, lang)
            path = OUT_DIR / f"pool_{gid}_{lang}.json"
            path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            picks = [
                (it.get("name"), it.get("w"), it.get("limited"))
                for bucket in ("URU", "URS", "SSRU", "SSRS")
                for it in data["pool"][bucket]
                if it.get("pickup")
            ]
            new_ssr = [
                it.get("name")
                for bucket in ("SSRU", "SSRS")
                for it in data["pool"][bucket]
                if str(it.get("id") or "").startswith("preview-")
            ]
            print(path.name, "counts", data["counts"], "pickups", picks, "new_ssr", new_ssr)


if __name__ == "__main__":
    main()
