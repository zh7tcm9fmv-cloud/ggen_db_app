#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Confirm Unit·Character review EX ladder rows against live /cal (Playwright).

Baseline (site ranking bar):
  Eternal Expert DEF · LB3 · Supercharged · skills on · CP/PEP on · EX weapon
  · Awaken Boost / max relevant pilot skills · Unit Skill turn buff when the
    kit grants Guaranteed Critical / ATK (Todesritter)
  · Rey SEED ×N via squadCondPct (not exSquadAtkPct)
  · Qubeley Neo Zeon via exSquadAtkPct
  · no OP / no Supporter

Usage:
  python scripts/kit_review_cal_canary.py [--base http://127.0.0.1:5000]
"""
from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

EE_UNIT_DEF = 25072
EE_CHAR_DEF = 705

# key, unit, char, squad_cond_pct, ex_squad_atk_pct, unit_skill_on, support_counter, note
CASES = [
    ("legend_seed5_rey", "1330005250", "1330000501", 15, 0, False, False, "Legend+Rey SEED×5"),
    ("legend_alone_rey", "1330005250", "1330000501", 0, 0, False, False, "Legend+Rey no SEED"),
    ("heavyarms_trowa", "1219000450", "1219000301", 0, 0, False, False, "Heavyarms+Trowa"),
    ("wing_zero_ew", "1219000150", "1219000101", 0, 0, False, False, "Wing Zero+Heero"),
    ("qubeley_haman_20", "1095002550", "1095001801", 0, 20, False, False, "Qubeley+Haman NeoZeon20"),
    ("neue_ziel_gato_15", "1060001850", "1060001503", 15, 0, False, False, "Neue Ziel+Gato stack15"),
    ("sazabi_char", "1110000550", "1110000200", 0, 0, False, False, "Sazabi+Char"),
    ("freedom_kira", "1300004250", "1300000100", 0, 0, False, False, "Freedom+Kira?"),
    ("todes_chloe_usk", "1029000750", "1029000601", 0, 0, True, False, "Todes+Chloe UnitSkill GC"),
    ("todes_chloe_off", "1029000750", "1029000601", 0, 0, False, False, "Todes+Chloe no UnitSkill"),
    ("burning_domon_usk", "1200003950", "1200000103", 0, 0, True, False, "Burning+Domon UnitSkill"),
    ("zeta_kamille_usk", "1080000150", "1080000101", 0, 0, True, False, "Zeta+Kamille UnitSkill"),
    ("overon_mashiro_sac", "1100000150", "1100000102", 0, 0, False, True, "Over.on+Mashiro SupportCnt"),
    ("altron_wufei_sac", "1219000650", "1219000501", 0, 0, False, True, "Altron+Wufei SupportCnt"),
    ("reborns_ribbons_sac", "1370011150", "1370003501", 0, 0, False, True, "Reborns+Ribbons SupportCnt"),
    ("age2_asemu_sac", "1400000550", "1400002000", 0, 0, False, True, "AGE-2+Asemu SupportCnt"),
    ("noir_sven_sac", "1336000150", "1336000100", 0, 0, False, True, "Noir+Sven SupportCnt"),
    ("unicorn_banagher_sac", "1125001450", "1125000102", 0, 0, False, True, "UnicornAwak+Banagher SupportCnt"),
    ("nu_amuro_sac", "1110000150", "1110000100", 0, 0, False, True, "Nu+Amuro SupportCnt"),
    ("force_shinn_sac", "1330000350", "1330000101", 0, 0, False, True, "Force Impulse+Shinn SupportCnt"),
]


def _eternal_expert_defs():
    try:
        sys.path.insert(0, ROOT)
        import meta_synergy_rank as msy  # noqa: WPS433

        tiers = msy._defender_tiers()
        t = tiers.get(3) or {}
        return int(t.get("unit_def") or EE_UNIT_DEF), int(t.get("char_def") or EE_CHAR_DEF)
    except Exception:
        return EE_UNIT_DEF, EE_CHAR_DEF


EVAL_JS = r"""
async ([uid, cid, uDef, cDef, scPct, exa, usk, sac]) => {
  const fetchJ = async (path) => {
    const r = await fetch(path);
    if (!r.ok) throw new Error(path + ' ' + r.status);
    return r.json();
  };
  let ud, cd;
  try {
    ud = await fetchJ('/api/unit/' + uid + '?lang=EN');
    cd = await fetchJ('/api/character/' + cid + '?lang=EN');
  } catch (e) {
    return { error: String(e), uid, cid };
  }
  if (ud.error || cd.error) return { error: (ud.error || cd.error), uid, cid };

  const sl = _dcCreateEmptyAttackerSlot();
  sl.atkUnit = String(ud.id);
  sl.atkChar = String(cd.id);
  sl.atkUnitData = ud;
  sl.atkCharData = cd;
  if (typeof _dcMsyUnitStatMode === 'function') sl.unitStatMode = _dcMsyUnitStatMode(ud);
  else sl.unitStatMode = 'ssp';
  S.dc.unitStatMode = sl.unitStatMode;
  S.dc.atkUnitData = ud;
  S.dc.atkCharData = cd;

  // Prefer EX weapon (highest power EX if several)
  const wpns = _dcNonMapWeapons(ud) || [];
  let bestEx = -1, bestPow = -1;
  for (let i = 0; i < wpns.length; i++) {
    const w = wpns[i];
    if (!w || !w.is_ex) continue;
    const lv = (w.levels || [])[(w.levels || []).length - 1] || {};
    const pow = lv.power | 0;
    if (pow >= bestPow) { bestPow = pow; bestEx = i; }
  }
  if (bestEx >= 0) {
    sl.wpnIdx = bestEx;
    sl.wpnLv = Math.max(0, ((wpns[bestEx].levels || []).length) - 1);
  } else {
    const bw = _dcPickBestWeaponIndices(ud);
    sl.wpnIdx = bw.wpnIdx; sl.wpnLv = bw.wpnLv;
  }

  sl.lbTier = 3;
  sl.unitCondPassive = true;
  sl.charStatMode = 'normal';
  sl.mpLevel = 'super';
  S.dc.mpLevel = 'super';
  sl.charCondPassive = typeof _dcShouldAutoCharCondPassive === 'function'
    ? _dcShouldAutoCharCondPassive(cd, ud) : true;
  sl.dcSuperchargedExTier = 0;
  if (sl.charCondPassive && cd.ex_supercharged_tiers && cd.ex_supercharged_tiers.length > 1) {
    sl.dcSuperchargedExTier = cd.ex_supercharged_tiers.length - 1;
  }
  sl.unitTurnBuffAtk = !!usk;
  sl.unitTurnBuffDef = !!usk;
  sl.supportCounterAtk = !!sac;
  sl.exSquadAtkPct = exa | 0;
  sl.exSquadAtkPctExplicitZero = (exa === 0);
  sl.squadCondPct = scPct | 0;
  sl.applyAdvantageEnemyTag = false;

  S.dc.exSquadAtkPct = sl.exSquadAtkPct;
  S.dc.exSquadAtkPctExplicitZero = !!sl.exSquadAtkPctExplicitZero;
  S.dc.squadCondPct = sl.squadCondPct;
  if (typeof _dcSyncSquadCondEffectiveFromState === 'function') _dcSyncSquadCondEffectiveFromState();
  S.dc.supportCounterAtk = !!sac;
  S.dc.applyAdvantageEnemyTag = false;
  S.dc._activeSkills = {};
  if (typeof _dcMsyAutoEnableSkills === 'function') _dcMsyAutoEnableSkills(ud, cd);
  else if (typeof _dcAutoEnableMaxDamageSkills === 'function') _dcAutoEnableMaxDamageSkills();
  sl._activeSkills = Object.assign({}, S.dc._activeSkills || {});

  S.dc.defTargetMode = 'custom';
  S.dc.defNpc = _dcManualDefNpcFromDefC({
    un: 'Defender', cn: 'Defender Pilot',
    uHP: 0, uATK: 0, uDEF: uDef, uMOB: 0,
    cRNG: 0, cMEL: 0, cAWK: 0, cDEF: cDef, cREA: 0
  });
  if (!S.dc.atkSlots) S.dc.atkSlots = [null, null, null];
  S.dc.atkSlotIndex = 0;
  S.dc.atkSlots[0] = sl;

  let r = null;
  try { r = _dcCalculateDamageWithSlot(0); }
  catch (e) { return { error: String(e), uid, cid }; }
  if (!r) return { error: 'null result', uid, cid };

  const wpn = wpns[sl.wpnIdx] || null;
  const gcChar = typeof _dcCharGuaranteedCritActive === 'function' ? !!_dcCharGuaranteedCritActive() : false;
  const uskText = (() => {
    const sk = (ud.skills || [])[0];
    if (!sk) return '';
    return ((sk.details || []).map(d => (d && d.text) || d || '').join('\n') + '\n' + (sk.name || ''));
  })();
  const gcUsk = !!usk && /guaranteed\s+critical/i.test(uskText);
  const publish = (gcChar || gcUsk) ? (r.critDmg | 0) : (r.critDmg | 0); // still report both
  return {
    uid, cid,
    unit: ud.name, char: cd.name,
    weapon: wpn && (wpn.name || wpn.display_name || ''),
    is_ex: !!(wpn && wpn.is_ex),
    normal: r.normalDmg | 0,
    crit: r.critDmg | 0,
    publish,
    gcChar, gcUsk,
    scAtk: S.dc.squadCondAtkPct | 0,
    scDef: S.dc.squadCondDefPct | 0,
    exaEff: typeof _dcEffectiveExSquadAtkPct === 'function' ? (_dcEffectiveExSquadAtkPct() | 0) : (exa | 0),
    usk: !!usk,
    sac: !!sac,
    skills: Object.keys(sl._activeSkills || {}).length
  };
}
"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:5000")
    ap.add_argument("--timeout-ms", type=int, default=180000)
    args = ap.parse_args()
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("playwright required", file=sys.stderr)
        return 2

    u_def, c_def = _eternal_expert_defs()
    print(f"Eternal Expert DEF unit={u_def} char={c_def}", flush=True)

    results = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(args.base.rstrip("/") + "/cal", wait_until="domcontentloaded", timeout=args.timeout_ms)
        page.wait_for_function(
            "() => !!(window.S && S.dc && typeof _dcCalculateDamageWithSlot === 'function'"
            " && typeof _dcCreateEmptyAttackerSlot === 'function'"
            " && typeof _dcSyncSquadCondEffectiveFromState === 'function')",
            timeout=args.timeout_ms,
        )
        page.evaluate("() => { if (typeof initDmgCalc === 'function') initDmgCalc(); }")

        # Resolve Freedom pilot if Kira id wrong
        for key, uid, cid, sc, exa, usk, sac, note in CASES:
            raw = page.evaluate(EVAL_JS, [uid, cid, u_def, c_def, sc, exa, usk, sac])
            # Freedom fallback: try common Kira ids
            if key.startswith("freedom") and raw and raw.get("error"):
                for alt in ("1300000101", "1300000102", "1300000103", "1330000100"):
                    raw = page.evaluate(EVAL_JS, [uid, alt, u_def, c_def, sc, exa, usk, sac])
                    if raw and not raw.get("error"):
                        cid = alt
                        break
            row = {"key": key, "note": note, "char_id": cid, **(raw or {})}
            results.append(row)
            if raw and not raw.get("error"):
                k = int(round((raw.get("crit") or 0) / 1000.0))
                print(
                    f"{key:26} crit={raw['crit']:7d} (~{k}k) n={raw['normal']:7d} "
                    f"sc={raw.get('scAtk',0):2d} exa={raw.get('exaEff',0):2d} "
                    f"usk={int(raw.get('usk') or 0)} gcU={int(raw.get('gcUsk') or 0)} "
                    f"{raw.get('unit')} / {raw.get('char')} [{raw.get('weapon')}]",
                    flush=True,
                )
            else:
                print(f"{key:26} ERROR {raw}", flush=True)

        browser.close()

    out = os.path.join(ROOT, "data", "persistent", "kit_review_cal_canary.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump({"def": {"unit": u_def, "char": c_def, "label": "Eternal Expert"}, "rows": results}, f, indent=2)
    print(f"wrote {out}", flush=True)
    bad = [r for r in results if r.get("error")]
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
