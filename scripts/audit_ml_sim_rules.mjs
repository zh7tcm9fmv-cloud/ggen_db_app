import fs from 'fs';
import vm from 'vm';

const ctx = { module: { exports: {} }, exports: {}, console };
ctx.globalThis = ctx;
vm.runInNewContext(fs.readFileSync(new URL('../static/js/ml_sim_rules.js', import.meta.url), 'utf8'), ctx);
const rules = ctx.module.exports;

function assert(cond, msg) {
  if (!cond) {
    console.error('FAIL', msg);
    process.exitCode = 1;
  }
}

/* Land-capable stub so LANG SD terrain gate (canSupportDefendOnTarget) can pass in fixtures. */
const LAND_UNIT = {
  terrain: [
    { name: 'Ground', level: 3 },
    { name: 'Atmospheric', level: 3 },
    { name: 'Space', level: 3 }
  ]
};
function withLand(u) {
  return Object.assign({ fieldTerrain: 'Ground', unit: LAND_UNIT }, u);
}

const units = [
  { id: 'a', hp: 10, mobility: 5, reaction: 1, x: 0, y: 0 },
  { id: 'b', hp: 10, mobility: 9, reaction: 2, x: 1, y: 0 },
  { id: 'c', hp: 0, mobility: 99, reaction: 99, x: 2, y: 0 }
];
const order = rules.actionOrder(units).map((u) => u.id);
assert(order.join(',') === 'b,a', 'order is mobility+reaction, dead skipped, got ' + order.join(','));

/* Manhattan (not Chebyshev): (0,0)→(3,4) = 7 */
assert(rules.distance({ x: 0, y: 0 }, { x: 3, y: 4 }) === 7, 'manhattan 3+4=7');
assert(rules.distance({ x: 8, y: 11, size: 1 }, { x: 12, y: 11, size: 1 }) === 4, 'LINE gap x 8→12 = 4');

const atk = {
  x: 12, y: 11, move: 5, size: 1, side: 'ally',
  weapons: [{ name: 'short', min_range: 1, max_range: 2, power: 100 }, { name: 'long', min_range: 1, max_range: 5, power: 500 }]
};
const foes = [
  withLand({ id: 'near', hp: 80, x: 8, y: 10, n: 1, move: 5, size: 1, side: 'enemy', sdLimit: 1, usedSupportDefendCount: 0 }),
  withLand({ id: 'low', hp: 20, x: 8, y: 9, n: 2, move: 5, size: 1, side: 'enemy', sdLimit: 0, usedSupportDefendCount: 0 })
];
const bounds = { minX: 0, maxX: 20, minY: 0, maxY: 20 };
const all = [atk].concat(foes);

const engage = rules.pickEngage(atk, foes, all, bounds, (a, d, w) => w.power | 0);
assert(engage && engage.target.id === 'low', 'engage lowest HP reachable, got ' + (engage && engage.target && engage.target.id));
assert(engage.weapon.name === 'long', 'engage picks highest-damage in-range weapon');

const next = rules.getBestMoveDestination(atk, engage.target, 5, engage.minR, engage.maxR, all, bounds);
assert(next && typeof next.x === 'number', 'getBestMoveDestination returns a cell');
/* From (12,11) to hit (8,9) with maxR=5: manhattan 4+2=6 > 5, so must move closer */
assert(next.moved === true, 'must move when current dist 6 > maxR 5, got ' + JSON.stringify(next));

const guard = rules.pickSupportDefender(engage.target, foes);
assert(guard && guard.id === 'near', 'support defend is other ally with SD uses in move range, got ' + (guard && guard.id));

const tank = withLand({ id: 'tank', hp: 90, x: 8, y: 10, move: 5, sdLimit: 1, usedSupportDefendCount: 0 });
const noSd = rules.pickSupportDefender(tank, [
  tank,
  withLand({ id: 'spent', hp: 99, x: 8, y: 9, move: 5, sdLimit: 1, usedSupportDefendCount: 1 })
]);
assert(noSd == null, 'no SD when only self / spent uses');

const sa = rules.pickSupportAttacker(
  { id: 'atk', n: 1, x: 12, y: 11, mobility: 8, reaction: 2, weapons: [{ name: 'gun', min_range: 1, max_range: 5 }] },
  [
    { id: 'atk', n: 1, x: 12, y: 11, mobility: 8, reaction: 2, weapons: [{ name: 'gun', min_range: 1, max_range: 5 }] },
    { id: 'sa', n: 2, x: 9, y: 9, mobility: 10, reaction: 3, hp: 50, weapons: [{ name: 'beam', min_range: 1, max_range: 3 }] },
    { id: 'far', n: 3, x: 0, y: 0, mobility: 99, reaction: 99, hp: 50, weapons: [{ name: 'beam', min_range: 1, max_range: 3 }] }
  ],
  { id: 'low', hp: 20, x: 8, y: 9 },
  1
);
assert(sa && sa.id === 'sa', 'support attack picks in-range ally, got ' + (sa && sa.id));

const kit = rules.buildPilotSkillKit({
  skills: [
    { name: 'High Speed LV 1', sp: 5 },
    { name: 'HP Repair LV 3', sp: 5 },
    { name: 'Force Guard LV 4', sp: 5 }
  ]
});
assert(kit.list.length === 3, 'pilot skill kit parses known skills');

const skill = rules.pickSkill({
  hp: 40, maxHp: 100, mp: 3, skillUsed: false, currentSp: 10,
  pilotSkills: kit,
  weapons: [{ min_range: 1, max_range: 5 }]
}, foes);
assert(skill && skill.key === 'high_speed', 'MLS: High Speed before Repair when not yet in range, got ' + (skill && skill.key));
const skillInRange = rules.pickSkill({
  hp: 40, maxHp: 100, mp: 3, skillUsed: false, currentSp: 10,
  x: 8, y: 9, move: 5, size: 1,
  pilotSkills: kit,
  weapons: [{ min_range: 1, max_range: 5 }]
}, foes);
assert(skillInRange && skillInRange.key === 'repair', 'repair when already in range and HP under 50%, got ' + (skillInRange && skillInRange.key));

const lim = rules.supportDefendLimit({
  char: {
    abilities: [{
      name: 'Support Defense LV 4',
      details: [{ text: 'Support Defense +1 time(s).' }]
    }]
  }
});
assert(lim === 1, 'SD limit parses +1 time(s), got ' + lim);

/* Full Frontal kit: Support Defense LV + EX each +1 → 2 per turn */
const ffNz = {
  id: 'nz', hp: 90000, x: 5, y: 5, move: 4, size: 2, side: 'ally',
  fieldTerrain: 'Ground',
  usedSupportDefendCount: 0, battleSupportDefendedCount: 0, mp: 0,
  unit: {
    id: '1125001550', name: 'Neo Zeong (EX)', role: 'Durability', abilities: [],
    terrain: LAND_UNIT.terrain
  },
  char: {
    role: 'Durability',
    abilities: [
      {
        name: 'Support Defense LV 5',
        details: [
          { text: 'Support Defense +1 time(s).', conditions: [] },
          {
            text: 'When piloting units with specified types and executing Support Defense, increase own DEF by 25%.',
            conditions: [{ id: 'role_2', name: 'Durability Type', type: 'unit_role' }]
          }
        ]
      },
      {
        name: 'EX Character Ability',
        details: [
          { text: 'Support Defense +1 time(s).', conditions: [] },
          {
            text: 'When piloting the Neo Zeong (EX), improve Cond:Area…',
            conditions: [{ id: '1125001550', name: 'Neo Zeong (EX)', type: 'unit' }]
          }
        ]
      }
    ]
  }
};
assert(rules.supportDefendLimit(ffNz) === 2, 'FF+NZ SD limit 2, got ' + rules.supportDefendLimit(ffNz));
const allyA = withLand({ id: 'ally', hp: 40000, x: 6, y: 5, move: 3, size: 1, side: 'ally' });
let g = rules.pickSupportDefender(allyA, [ffNz, allyA]);
assert(g === ffNz, 'first SD picks NZ');
ffNz.usedSupportDefendCount = 1;
ffNz.battleSupportDefendedCount = 1;
g = rules.pickSupportDefender(allyA, [ffNz, allyA]);
assert(g === ffNz, 'second SD still available with stock 2');
ffNz.usedSupportDefendCount = 2;
assert(rules.pickSupportDefender(allyA, [ffNz, allyA]) == null, 'third SD blocked after 2 uses');

/* SA: two +1 lines sum to 2; SD text must not inflate SA (no bare 支援) */
const saPilot = {
  mp: 0, usedSupportCount: 0,
  unit: { role: 'Support', abilities: [] },
  char: {
    abilities: [
      { name: 'Support Attack LV 5', details: [{ text: 'Support Attack / Support Counter +1 time(s).', conditions: [] }] },
      { name: 'EX', details: [{ text: 'Support Attack / Support Counter +1 time(s).', conditions: [] }] }
    ]
  }
};
assert(rules.supportAttackLimit(saPilot) === 2, 'SA limit sums two +1 lines, got ' + rules.supportAttackLimit(saPilot));
assert(rules.supportAttackLimit(ffNz) === 0, 'FF SD lines must not count as SA, got ' + rules.supportAttackLimit(ffNz));

/* LANG role baseline: max(text, 1) — Support→SA, Durability→SD; Attack→0 */
const roleDurSilent = {
  mp: 0, usedSupportDefendCount: 0, battleSupportDefendedCount: 0,
  unit: { abilities: [] },
  char: { role: 'Durability', role_id: '2', abilities: [] }
};
const roleSupSilent = {
  mp: 0, usedSupportCount: 0,
  unit: { abilities: [] },
  char: { role: 'Support', role_id: '3', abilities: [] }
};
const roleAtkSilent = {
  mp: 0,
  unit: { abilities: [] },
  char: { role: 'Attack', role_id: '1', abilities: [] }
};
assert(rules.supportDefendLimit(roleDurSilent) === 1, 'Durability role baseline SD 1, got ' + rules.supportDefendLimit(roleDurSilent));
assert(rules.supportAttackLimit(roleSupSilent) === 1, 'Support role baseline SA 1, got ' + rules.supportAttackLimit(roleSupSilent));
assert(rules.supportAttackLimit(roleAtkSilent) === 0, 'Attack role no SA baseline');
assert(rules.supportDefendLimit(roleAtkSilent) === 0, 'Attack role no SD baseline');
assert(rules.supportDefendLimit(ffNz) === 2, 'role baseline does not double-count written SD, got ' + rules.supportDefendLimit(ffNz));
/* Oliver-style "Support Attack/Counter +1" (no spaces) still parses above role floor */
assert(rules.supportAttackLimit({
  mp: 0, unit: { abilities: [] },
  char: { role: 'Support', role_id: '3', abilities: [
    { name: 'SA', details: [{ text: 'Support Attack/Counter +1 time(s).', conditions: [] }] }
  ] }
}) === 1, 'Support Attack/Counter compact EN parses');

const saJa = {
  mp: 0,
  unit: { abilities: [] },
  char: { abilities: [{ name: 'x', details: [{ text: '「支援攻撃／反撃」+2回', conditions: [] }] }] }
};
assert(rules.supportAttackLimit(saJa) === 2, 'JA SA +2, got ' + rules.supportAttackLimit(saJa));
const sdJaOnly = {
  mp: 0,
  unit: { abilities: [] },
  char: { abilities: [{ name: 'x', details: [{ text: '「支援防御」+1回', conditions: [] }] }] }
};
assert(rules.supportAttackLimit(sdJaOnly) === 0, 'JA SD must not count as SA');
assert(rules.supportDefendLimit(sdJaOnly) === 1, 'JA SD +1 parsed');

assert(rules.rankedPoints('attack', true, 1, false) === 15, '1-turn win +15');
assert(rules.rankedPoints('attack', true, 1, true) === 30, 'upset doubles a win');

/* MLS combat systems */
const preW = { name: 'P', min_range: 1, max_range: 3, power: 100, en: 10, ammo: 0, is_preemptive: true, traits: ['Preemptive Strike'], raw: { is_preemptive: true } };
assert(rules.isPreemptiveWeapon({}, preW) === true, 'preemptive flag');
assert(rules.isAbsoluteHitWeapon({ traits: ['Absolute Hit'] }) === true, 'absolute hit');
assert(rules.determineDefenseAction({ hp: 100, unit: { mechanisms: [] } }, 200, false, false) === 'evade', 'evade when defend still dies');
assert(rules.determineDefenseAction({ hp: 100, unit: { mechanisms: ['シールド'] } }, 50, false, true) === 'none', 'preemptive counter skips defend');
const enActor = { maxEn: 100, currentEn: 100, mp: 0, weapons: [], unit: { abilities: [] }, char: { abilities: [] } };
assert(rules.getEffectiveEnCost(enActor, { en: 20 }, false) === 20, 'base EN cost');
assert(Array.isArray(rules.getValidWeapons({ ...enActor, weapons: [preW], currentEn: 100, mp: 0 }, 2, false)), 'getValidWeapons');
const cqAtk = {
  x: 12, y: 5, size: 1, side: 'ally', hp: 5000, maxEn: 200, currentEn: 200, mp: 0,
  mobility: 5, reaction: 1, saLimit: 0, sdLimit: 0, usedSupportCount: 0, usedSupportDefendCount: 0,
  weapons: [preW], unit: { mechanisms: [] }, char: { abilities: [] }
};
const cqDef = {
  x: 8, y: 5, size: 1, side: 'enemy', hp: 4000, maxEn: 180, currentEn: 180, mp: 0,
  mobility: 4, reaction: 1, saLimit: 0, sdLimit: 0, usedSupportCount: 0, usedSupportDefendCount: 0,
  weapons: [{ name: 'R', min_range: 1, max_range: 5, power: 50, en: 5, ammo: 0, traits: [], raw: {} }],
  unit: { mechanisms: [] }, char: { abilities: [] }
};
const cq = rules.buildCombatQueue(cqAtk, cqDef, preW, [cqAtk], [cqDef], (a, d, w) => w.power | 0);
assert(cq.queue.some((q) => q.wave === 0), 'preemptive pulled to wave 0');
assert(cq.queue.some((q) => q.wave === 4 || q.type === 'counter'), 'counter wave present when surviving');
enActor.mp = 12;
enActor.hp = 100;
enActor.chanceStepsLeft = 2;
enActor.char = { abilities: [{ name: 'u', details: ['無条件チャンスステップ'] }] };
assert(rules.checkAndAcquireUnconditionalCS(enActor) === true, 'unconditional CS acquire');
assert((enActor.unconditionalCSStock | 0) === 1, 'unconditional CS stock');
assert((enActor.chanceStepsLeft | 0) === 3, 'Guaranteed CS raises Bonus Action count (2→3), got ' + (enActor.chanceStepsLeft | 0));
/* Uso UR EX: Chance Step +1 (budget 2) + Guaranteed +1 at Supercharged → 3 left → 4 actions total. */
const usoLike = {
  mp: 12, hp: 100, chanceStepsLeft: 2, hasAcquiredUnconditionalCS: false, unconditionalCSStock: 0,
  unit: { tags: ['League Militaire'] },
  char: {
    abilities: [{
      name: 'EX Character Ability', is_ex: true,
      details: [{
        text: 'When piloting units with specified tags\nand Vigor is "Supercharged" or greater,\nGuaranteed Chance Step +1 time(s).\n(Once per battle)\n*Any count increase granted by this ability will remain until used.',
        conditions: [{ type: 'unit', id: '1086', name: 'League Militaire', source: 'unit_tags' }]
      }]
    }]
  }
};
assert(rules.checkAndAcquireUnconditionalCS(usoLike) === true, 'Uso-like Guaranteed CS acquire');
assert((usoLike.unconditionalCSStock | 0) === 1 && (usoLike.chanceStepsLeft | 0) === 3,
  'Uso-like Guaranteed +1 raises left to 3 (got stock=' + (usoLike.unconditionalCSStock | 0) +
  ' left=' + (usoLike.chanceStepsLeft | 0) + ')');

/* Neo Zeong Cond:Area −20 + Full Frontal addition −15 → −35 on beam/physical ranged */
const auraSrc = {
  x: 8, y: 5, size: 1, side: 'ally', hp: 1,
  unit: {
    abilities: [{
      sim_effects: [{
        kind: 'weapon_power_pct', is_area_aura: true, value: -20,
        range_min: 1, range_max: 4, weapon_attrs: ['beam', 'physical'], attack_types: ['ranged']
      }]
    }]
  },
  char: {
    abilities: [{ sim_effects: [{ kind: 'aura_buff_value_addition', value: -15 }] }]
  }
};
const atkAura = { x: 12, y: 5, size: 1, side: 'enemy', hp: 1 };
const beamRanged = {
  power: 6000, attribute: 'Beam',
  raw: { attribute: 'Beam', attack_types: [{ key: 'ranged' }] }
};
const meleeBeam = {
  power: 4800, attribute: 'Beam',
  raw: { attribute: 'Beam', attack_types: [{ key: 'melee' }] }
};
assert(rules.areaWeaponPowerAuraPct(atkAura, [auraSrc], beamRanged) === -35, 'NZ+FF aura −35 on beam ranged');
assert(rules.areaWeaponPowerAuraPct(atkAura, [auraSrc], meleeBeam) === 0, 'melee exempt from ranged aura');

const ranked = rules.rankWeaponsByDamage(
  { }, { },
  [
    { name: 'Claw', power: 4440, is_ex: false },
    { name: 'Mega Cannon EX', power: 6120, is_ex: true }
  ],
  (a, d, w) => (w.is_ex ? w.power : 160000) /* simulate EX cal-fail vs Claw success */
);
assert(ranked[0].weapon.name === 'Mega Cannon EX', 'rank prefers EX when cal collapses to raw power');

/* pickEngage honors getWeaponRangeBonus (melee +1 etc.) on maxR */
const rangeAtk = {
  x: 10, y: 10, move: 0, size: 1, side: 'ally', hp: 100, maxHp: 100, mp: 0,
  weapons: [{
    name: 'blade', min_range: 1, max_range: 1, power: 200,
    weapon_type: 'Melee', attribute: 'Physical',
    raw: { weapon_type: 'Melee', attribute: 'Physical', attack_types: [{ key: 'melee' }] }
  }],
  unit: {
    abilities: [{
      name: 'Melee Range',
      details: [{ text: 'Melee Weapon Range +1.', conditions: [] }]
    }]
  },
  char: { abilities: [] },
  activeSkills: []
};
const rangeFoe = withLand({ id: 'rf', hp: 50, x: 10, y: 12, n: 1, move: 0, size: 1, side: 'enemy' });
assert(rules.getWeaponRangeBonus(rangeAtk, rangeAtk.weapons[0], false) >= 1, 'Melee Weapon Range +1 parsed');
const rangeEngage = rules.pickEngage(rangeAtk, [rangeFoe], [rangeAtk, rangeFoe], bounds, (a, d, w) => w.power | 0);
assert(rangeEngage && rangeEngage.target.id === 'rf', 'range-bonus engage reaches foe at dist 2');
assert(rangeEngage && (rangeEngage.maxR | 0) >= 2, 'engage maxR includes weapon range bonus, got ' + (rangeEngage && rangeEngage.maxR));

/* Parry — Valkyrie-style Cond:Vigor kit (ability 1017103) */
const parryUnit = {
  id: '1705002050',
  abilities: [{
    name: '(Cond: Vigor) Parry LV 3',
    resource_id: 'trait_11760100',
    details: [{
      text: 'When Vigor is "Max" or greater, 40% chance to evade Physical Melee, Beam Melee, and Physical Ranged attacks. (Up to 3 time(s) per turn.)'
    }]
  }]
};
const parryKit = rules.parseParryKit(parryUnit);
assert(parryKit && parryKit.chance === 40, 'parry chance 40, got ' + (parryKit && parryKit.chance));
assert(parryKit && parryKit.maxUses === 3, 'parry maxUses 3, got ' + (parryKit && parryKit.maxUses));
assert(parryKit && parryKit.pairs.length === 3, 'parry three weapon pairs');

const parryDef = {
  mp: 8, usedParryCount: 0, parryKit: parryKit,
  unit: parryUnit, activeSkills: []
};
const parryAtk = { activeSkills: [] };
const physMel = {
  name: 'Slash', attribute: 'Physical', is_map: false,
  raw: { attribute: 'Physical', attack_types: [{ key: 'melee' }], traits: [] },
  traits: []
};
const absHit = {
  name: 'Lock', attribute: 'Physical', is_map: false,
  raw: { attribute: 'Physical', attack_types: [{ key: 'melee' }], traits: ['Absolute Hit'] },
  traits: ['Absolute Hit']
};
let parryHits = 0;
for (let pi = 0; pi < 40; pi++) {
  parryDef.usedParryCount = 0;
  parryDef._lastMissReason = '';
  if (rules.tryParry(parryAtk, parryDef, physMel)) parryHits++;
}
assert(parryHits > 0, 'Parry can trigger vs Physical Melee at Max Vigor');
assert(rules.tryParry(parryAtk, Object.assign({}, parryDef, { usedParryCount: 3 }), physMel) === false, 'Parry spent after 3/3');
assert(rules.checkHit(parryAtk, Object.assign({}, parryDef, { usedParryCount: 0, mp: 0 }), physMel, 'defend') === true, 'Parry blocked below Max Vigor');
assert(rules.isAbsoluteHitWeapon(absHit) === true, 'Abs Hit weapon flagged');
assert(rules.checkHit(parryAtk, Object.assign({}, parryDef, { usedParryCount: 0, mp: 8 }), absHit, 'defend') === true, 'Abs Hit bypasses Parry');

/* LANG: max 3 SA participants per combat (Mobility order keeps the top three) */
{
  const gun = {
    name: 'gun', min_range: 1, max_range: 8, power: 50, en: 0, ammo: 0,
    traits: [], raw: { attribute: 'Physical', attack_types: [{ key: 'ranged' }] }
  };
  const mainAtk = {
    id: 'main', x: 12, y: 5, size: 1, side: 'ally', hp: 5000, maxEn: 200, currentEn: 200, mp: 0,
    mobility: 5, reaction: 1, usedSupportCount: 0,
    weapons: [gun], unit: { mechanisms: [], abilities: [] }, char: { abilities: [] }
  };
  const tgt = {
    id: 'tgt', x: 8, y: 5, size: 1, side: 'enemy', hp: 40000, maxEn: 180, currentEn: 180, mp: 0,
    mobility: 4, reaction: 1, usedSupportCount: 0, usedSupportDefendCount: 0, sdLimit: 0,
    weapons: [], unit: { mechanisms: [], abilities: [] }, char: { abilities: [] }
  };
  const friends = [mainAtk];
  for (let si = 0; si < 5; si++) {
    friends.push({
      id: 'sa' + si, x: 11 - (si % 3), y: 5 + (si % 2), size: 1, side: 'ally',
      hp: 3000, maxEn: 100, currentEn: 100, mp: 0,
      mobility: 20 - si, reaction: si, usedSupportCount: 0, saLimit: 1,
      weapons: [gun], unit: { abilities: [] },
      char: { role: 'Support', role_id: '3', abilities: [] }
    });
  }
  const cqCap = rules.buildCombatQueue(mainAtk, tgt, gun, friends, [tgt], (a, d, w) => w.power | 0);
  const saWave = (cqCap.queue || []).filter((q) => q.type === 'support');
  assert(saWave.length <= 3, 'SA participants capped at 3, got ' + saWave.length);
  assert(saWave.length === 3, 'exactly 3 SA when 5 eligible, got ' + saWave.length);
  assert(saWave[0].attacker.mobility >= saWave[2].attacker.mobility, 'SA cap keeps highest mobility');
}

/* F90 A.D.S. Barrage — Bahamut ML MAP priority (rules 1–4 + situation 0).
 * LINE ally slot 4 (12,7) facing left; cone covers (8,7)+(8,9). */
{
  const barrageMap = {
    name: 'Barrage', power: 4560, min_range: 1, max_range: 4, en: 54, en_cost: 54, ammo: 1,
    is_map: true, is_map_weapon: true, map_range_type: '3', map_impact_point_max_select_count: 0,
    map_single_pou: false,
    usage_restrictions: ['Useable only before moving.'],
    map_coords: [
      { x: -3, y: 4 }, { x: -2, y: 4 }, { x: -1, y: 4 }, { x: 0, y: 4 }, { x: 1, y: 4 }, { x: 2, y: 4 }, { x: 3, y: 4 },
      { x: -2, y: 3 }, { x: -1, y: 3 }, { x: 0, y: 3 }, { x: 1, y: 3 }, { x: 2, y: 3 },
      { x: -1, y: 2 }, { x: 0, y: 2 }, { x: 1, y: 2 }, { x: 0, y: 1 }
    ],
    raw: { is_map: true, map_range_type: '3', map_coords: null }
  };
  barrageMap.raw.map_coords = barrageMap.map_coords;
  const barrageEx = {
    name: 'Barrage EX', power: 6120, min_range: 1, max_range: 5, en: 43, en_cost: 43, ammo: 0,
    is_map: false, is_ex: true, usage_restrictions: []
  };
  const f90 = {
    id: 'f90', name: 'Gundam F90 A.D.S. Type (EX)', side: 'ally',
    x: 12, y: 7, startX: 12, startY: 7, size: 1, direction: 3, move: 5,
    hp: 50000, maxHp: 50000, currentEn: 200, maxEn: 200, mp: 0,
    weapons: [barrageMap, barrageEx]
  };
  const lineFoes = [
    { id: 'e1', hp: 80000, x: 8, y: 11, size: 1, side: 'enemy' },
    { id: 'e2', hp: 75000, x: 8, y: 9, size: 1, side: 'enemy' },
    { id: 'e4', hp: 70000, x: 8, y: 7, size: 1, side: 'enemy' }
  ];
  const lineAll = [f90].concat(lineFoes);
  const lineBounds = { minX: 0, maxX: 20, minY: 0, maxY: 20 };
  /* Chip MAP: EX 6120 cannot finish 70k; ≥2 in cone → MAP opens (no engage-KO gate). */
  const mapPlanChip = rules.evaluateMapWeapon(
    f90, lineFoes[2], lineFoes, lineAll, lineBounds, (a, d, w) => w.power | 0
  );
  assert(mapPlanChip && mapPlanChip.weapon && mapPlanChip.weapon.name === 'Barrage',
    'F90 Barrage MAP used on chip when EX cannot kill + 2+ in cone, got ' +
    (mapPlanChip && mapPlanChip.weapon && mapPlanChip.weapon.name));

  /* Soft foes: EX kills engage; Barrage 4560 cannot KO 5500 → rule 1 fails → no MAP. */
  const softFoes = [
    { id: 's2', hp: 5500, x: 8, y: 9, size: 1, side: 'enemy' },
    { id: 's4', hp: 5500, x: 8, y: 7, size: 1, side: 'enemy' }
  ];
  const mapPlanSoft = rules.evaluateMapWeapon(
    f90, softFoes[1], softFoes, [f90].concat(softFoes), lineBounds, (a, d, w) => w.power | 0
  );
  assert(!mapPlanSoft, 'F90 Barrage MAP skipped when EX kills and MAP cannot KO engage, got ' +
    (mapPlanSoft && mapPlanSoft.weapon && mapPlanSoft.weapon.name));

  /* Rule 1: EX finishes, but multi-MAP also KOs engage with higher realized dmg → MAP. */
  const NoelMap = Object.assign({}, barrageMap, { name: 'All-Range Attack', power: 8000 });
  NoelMap.raw = Object.assign({}, barrageMap.raw, { map_coords: barrageMap.map_coords });
  const noelEx = Object.assign({}, barrageEx, { power: 12000 });
  const noelUnit = Object.assign({}, f90, { weapons: [NoelMap, noelEx] });
  const noelFoes = [
    { id: 'n2', hp: 7000, x: 8, y: 9, size: 1, side: 'enemy' },
    { id: 'n4', hp: 7000, x: 8, y: 7, size: 1, side: 'enemy' }
  ];
  const mapPlanRule1 = rules.evaluateMapWeapon(
    noelUnit, noelFoes[1], noelFoes, [noelUnit].concat(noelFoes), lineBounds, (a, d, w) => w.power | 0
  );
  assert(mapPlanRule1 && mapPlanRule1.weapon && mapPlanRule1.weapon.name === 'All-Range Attack',
    'Rule 1: multi-MAP beats EX when both finish engage (realized), got ' +
    (mapPlanRule1 && mapPlanRule1.weapon && mapPlanRule1.weapon.name));

  /* Situation 0: EX overkill ≥4× engage HP → force EX even if multi-MAP would win rule 1. */
  const steelMap = Object.assign({}, barrageMap, { name: 'Steel MAP', power: 50000 });
  steelMap.raw = Object.assign({}, barrageMap.raw, { map_coords: barrageMap.map_coords });
  const steelEx = Object.assign({}, barrageEx, { power: 50000 });
  const steelUnit = Object.assign({}, f90, { weapons: [steelMap, steelEx] });
  const steelFoes = [
    { id: 'ball2', hp: 1000, x: 8, y: 9, size: 1, side: 'enemy' },
    { id: 'ball4', hp: 1000, x: 8, y: 7, size: 1, side: 'enemy' }
  ];
  const mapPlanSit0 = rules.evaluateMapWeapon(
    steelUnit, steelFoes[1], steelFoes, [steelUnit].concat(steelFoes), lineBounds, (a, d, w) => w.power | 0
  );
  assert(!mapPlanSit0, 'Situation 0: MAP skipped on steel-ball overkill, got ' +
    (mapPlanSit0 && mapPlanSit0.weapon && mapPlanSit0.weapon.name));

  /* EX cannot kill + 2+ in cone → MAP (whether or not MAP KOs). */
  const midEx = {
    name: 'Barrage EX', power: 3000, min_range: 1, max_range: 5, en: 43, en_cost: 43, ammo: 0,
    is_map: false, is_ex: true, usage_restrictions: []
  };
  const f90Mid = Object.assign({}, f90, { weapons: [barrageMap, midEx] });
  const midFoes = [
    { id: 'm2', hp: 4000, x: 8, y: 9, size: 1, side: 'enemy' },
    { id: 'm4', hp: 4000, x: 8, y: 7, size: 1, side: 'enemy' }
  ];
  const mapPlanMid = rules.evaluateMapWeapon(
    f90Mid, midFoes[1], midFoes, [f90Mid].concat(midFoes), lineBounds, (a, d, w) => w.power | 0
  );
  assert(mapPlanMid && mapPlanMid.weapon && mapPlanMid.weapon.name === 'Barrage',
    'F90 Barrage MAP used when EX cannot kill engage + 2+ in cone, got ' +
    (mapPlanMid && mapPlanMid.weapon && mapPlanMid.weapon.name));

  /* Line = same gates as Standard (no thr+1). */
  const f90Line = Object.assign({}, f90Mid, { isLine: true });
  const mapPlanLine = rules.evaluateMapWeapon(
    f90Line, midFoes[1], midFoes, [f90Line].concat(midFoes), lineBounds, (a, d, w) => w.power | 0
  );
  assert(mapPlanLine && mapPlanLine.weapon && mapPlanLine.weapon.name === 'Barrage',
    'Line: same as Standard — MAP with 2 in cone when EX cannot kill, got ' +
    (mapPlanLine && mapPlanLine.weapon && mapPlanLine.weapon.name));

  /* Only one foe in cone + thr default 2 → no MAP. */
  const soloFoe = [{ id: 'solo', hp: 4000, x: 8, y: 7, size: 1, side: 'enemy' }];
  const mapPlanSolo = rules.evaluateMapWeapon(
    f90Mid, soloFoe[0], soloFoe, [f90Mid].concat(soloFoe), lineBounds, (a, d, w) => w.power | 0
  );
  assert(!mapPlanSolo, 'AoE MAP skipped with only 1 foe in shape, got ' +
    (mapPlanSolo && mapPlanSolo.weapon && mapPlanSolo.weapon.name));

  /* Rule 3: sniper / thr=1 MAP may open on a single engage when EX cannot finish. */
  const clawMap = {
    name: 'Dragon Fang', power: 3800, min_range: 1, max_range: 5, en: 30, en_cost: 30, ammo: 1,
    is_map: true, is_map_weapon: true, map_range_type: '2',
    map_impact_point_max_select_count: 1,
    ml_map_auto_usage_attack_target_threshold: 1,
    map_auto_usage_attack_target_threshold: 1,
    map_can_use_after_move: true,
    usage_restrictions: [],
    map_coords: [{ x: 0, y: 0 }],
    raw: {
      is_map: true, map_range_type: '2',
      ml_map_auto_usage_attack_target_threshold: 1,
      map_auto_usage_attack_target_threshold: 1,
      map_can_use_after_move: true,
      map_coords: [{ x: 0, y: 0 }]
    }
  };
  const clawEx = {
    name: 'Altron EX', power: 2000, min_range: 1, max_range: 5, en: 40, en_cost: 40, ammo: 0,
    is_map: false, is_ex: true, usage_restrictions: []
  };
  const altron = {
    id: 'altron', name: 'Altron Gundam (EW)', side: 'ally',
    x: 12, y: 7, startX: 12, startY: 7, size: 1, direction: 3, move: 6,
    hp: 50000, maxHp: 50000, currentEn: 200, maxEn: 200, mp: 0,
    weapons: [clawMap, clawEx]
  };
  const clawSolo = [{ id: 'clawT', hp: 5000, x: 10, y: 7, size: 1, side: 'enemy' }];
  assert(rules.isSniperMapWeapon(clawMap), 'Dragon Fang is sniper-class MAP');
  assert(rules.mapOpenMinTargets(clawMap) === 1, 'sniper thr honors MD 1');
  const mapPlanSniper = rules.evaluateMapWeapon(
    altron, clawSolo[0], clawSolo, [altron].concat(clawSolo), lineBounds, (a, d, w) => w.power | 0
  );
  assert(mapPlanSniper && mapPlanSniper.weapon && mapPlanSniper.weapon.name === 'Dragon Fang',
    'Rule 3: sniper MAP opens on 1 target when EX cannot finish, got ' +
    (mapPlanSniper && mapPlanSniper.weapon && mapPlanSniper.weapon.name));

  /* Engage survives MAP but 2+ in cone + EX cannot kill → MAP still opens. */
  const tankEngage = [
    { id: 't2', hp: 4000, x: 8, y: 9, size: 1, side: 'enemy' },
    { id: 't4', hp: 80000, x: 8, y: 7, size: 1, side: 'enemy' }
  ];
  const mapPlanSideOnly = rules.evaluateMapWeapon(
    f90Mid, tankEngage[1], tankEngage, [f90Mid].concat(tankEngage), lineBounds, (a, d, w) => w.power | 0
  );
  assert(mapPlanSideOnly && mapPlanSideOnly.weapon && mapPlanSideOnly.weapon.name === 'Barrage',
    'MAP opens when engage lives (chip) if EX cannot kill + 2+ in cone, got ' +
    (mapPlanSideOnly && mapPlanSideOnly.weapon && mapPlanSideOnly.weapon.name));

  /* MAP bypasses Shield — raw KO still opens MAP even if Shield Defense is equipped. */
  const rollingMap = Object.assign({}, barrageMap, { name: 'Rolling Buster Rifle', power: 100000 });
  rollingMap.raw = Object.assign({}, barrageMap.raw, { map_coords: barrageMap.map_coords });
  const wingLike = Object.assign({}, f90, {
    weapons: [rollingMap, midEx]
  });
  const shieldEngage = [
    {
      id: 'sh2', hp: 80000, x: 8, y: 9, size: 1, side: 'enemy',
      mechanisms: [{ mechanism_type_key: 'ShieldDefense', name: 'Shield Defense' }]
    },
    {
      id: 'sh4', hp: 80000, x: 8, y: 7, size: 1, side: 'enemy',
      mechanisms: [{ mechanism_type_key: 'ShieldDefense', name: 'Shield Defense' }]
    }
  ];
  const mapPlanShield = rules.evaluateMapWeapon(
    wingLike, shieldEngage[1], shieldEngage, [wingLike].concat(shieldEngage), lineBounds,
    (a, d, w) => w.power | 0
  );
  assert(mapPlanShield && mapPlanShield.weapon && mapPlanShield.weapon.name === 'Rolling Buster Rifle',
    'MAP opens on raw KO (Shield ignored on MAP), got ' +
    (mapPlanShield && mapPlanShield.weapon && mapPlanShield.weapon.name));

  /* Strong EX finishes; MAP also multi-KOs with higher realized → rule 1 MAP (Nöel class). */
  const strongEx = Object.assign({}, barrageEx, { power: 150000 });
  const wingEx = Object.assign({}, f90, { weapons: [rollingMap, strongEx] });
  const shieldEngageExFirst = [
    {
      id: 'sh2e', hp: 95000, x: 8, y: 9, size: 1, side: 'enemy',
      unit: { mechanisms: [{ mechanism_type_key: 'ShieldDefense', name: 'Shield Defense' }] }
    },
    {
      id: 'sh4e', hp: 95000, x: 8, y: 7, size: 1, side: 'enemy',
      unit: { mechanisms: [{ mechanism_type_key: 'ShieldDefense', name: 'Shield Defense' }] }
    }
  ];
  const mapPlanExFirst = rules.evaluateMapWeapon(
    wingEx, shieldEngageExFirst[1], shieldEngageExFirst, [wingEx].concat(shieldEngageExFirst), lineBounds,
    (a, d, w) => w.power | 0
  );
  assert(mapPlanExFirst && mapPlanExFirst.weapon && mapPlanExFirst.weapon.name === 'Rolling Buster Rifle',
    'Rule 1: MAP preferred when EX finishes but multi-MAP realized is higher, got ' +
    (mapPlanExFirst && mapPlanExFirst.weapon && mapPlanExFirst.weapon.name));

  /* WZC chip: EX cannot finish + 2+ in cone → MAP opens (no engage-KO gate). */
  const twinBuster = Object.assign({}, barrageMap, {
    name: 'Twin Buster Rifle', power: 4320, min_range: 1, max_range: 6
  });
  twinBuster.raw = Object.assign({}, barrageMap.raw, { map_coords: barrageMap.map_coords });
  const weakExWz = Object.assign({}, barrageEx, { power: 6720 });
  const wzc = Object.assign({}, f90, {
    name: 'Wing Gundam Zero (EW)',
    weapons: [twinBuster, weakExWz]
  });
  const highCpFoes = [
    { id: 'h2', hp: 180000, x: 8, y: 9, size: 1, side: 'enemy' },
    { id: 'h4', hp: 150000, x: 8, y: 7, size: 1, side: 'enemy' }
  ];
  const mapPlanWzChip = rules.evaluateMapWeapon(
    wzc, highCpFoes[1], highCpFoes, [wzc].concat(highCpFoes), lineBounds,
    (a, d, w) => w.power | 0
  );
  assert(mapPlanWzChip && mapPlanWzChip.weapon && mapPlanWzChip.weapon.name === 'Twin Buster Rifle',
    'WZC Twin Buster MAP opens on chip when EX cannot kill + 2+ in cone, got ' +
    (mapPlanWzChip && mapPlanWzChip.weapon && mapPlanWzChip.weapon.name));

  /*
   * Live ML: MAP pick ignores Cond:Area WP. Raw 200k KOs 180k even if fire tile
   * would take Neo Zeong −35% (130k chip on apply). Decision still opens MAP.
   */
  const rollingAfter = Object.assign({}, barrageMap, {
    name: 'Rolling Buster Rifle',
    power: 200000,
    usage_restrictions: [],
    map_can_use_after_move: true,
    attribute: 'Beam'
  });
  rollingAfter.raw = Object.assign({}, barrageMap.raw, {
    map_coords: barrageMap.map_coords,
    map_can_use_after_move: true,
    attribute: 'Beam',
    attack_types: [{ key: 'ranged' }]
  });
  const weakExAura = Object.assign({}, barrageEx, {
    power: 5000,
    attribute: 'Beam',
    raw: { attribute: 'Beam', attack_types: [{ key: 'ranged' }] }
  });
  const wzcAura = Object.assign({}, f90, {
    id: 'wzc_aura',
    name: 'Wing Gundam Zero (EW) (EX)',
    x: 14, y: 7, startX: 14, startY: 7, move: 5,
    weapons: [rollingAfter, weakExAura]
  });
  const nzEngage = {
    id: 'nz', name: 'Neo Zeong (EX)', hp: 180000, x: 8, y: 7, size: 1, side: 'enemy',
    unit: {
      abilities: [{
        sim_effects: [{
          kind: 'weapon_power_pct', is_area_aura: true, value: -20,
          range_min: 1, range_max: 4, weapon_attrs: ['beam', 'physical'],
          attack_types: ['ranged']
        }]
      }]
    },
    char: {
      abilities: [{ sim_effects: [{ kind: 'aura_buff_value_addition', value: -15 }] }]
    }
  };
  const auraFoes = [
    nzEngage,
    { id: 'gottr', hp: 200000, x: 8, y: 9, size: 1, side: 'enemy' }
  ];
  const auraAll = [wzcAura].concat(auraFoes);
  const mapPlanAuraIgnore = rules.evaluateMapWeapon(
    wzcAura, nzEngage, auraFoes, auraAll, lineBounds,
    function (a, d, w) {
      var dmg = w.power | 0;
      /* Mimic battleDamage: apply aura unless decision flag is set. */
      if (!(a && a._mlsIgnoreAreaAura)) {
        var pct = rules.areaWeaponPowerAuraPct(a, auraAll, w) | 0;
        if (pct) dmg = Math.max(0, Math.ceil(dmg * (100 + pct) / 100));
      }
      return dmg;
    }
  );
  assert(mapPlanAuraIgnore && mapPlanAuraIgnore.weapon &&
    mapPlanAuraIgnore.weapon.name === 'Rolling Buster Rifle',
    'WZC Rolling Buster MAP opens on raw KO even under Cond:Area (aura ignored for pick), got ' +
    (mapPlanAuraIgnore && mapPlanAuraIgnore.weapon && mapPlanAuraIgnore.weapon.name));
}

/* V2AB Wings of Light — dash MAP (type 4): land at far shooting_coord; skip when EX kills. */
{
  const wings = {
    name: 'Wings of Light', power: 4560, min_range: 1, max_range: 4, en: 54, en_cost: 54, ammo: 1,
    is_map: true, is_map_weapon: true, map_range_type: '4', is_dash: true,
    map_impact_point_max_select_count: 0, map_single_pou: false,
    usage_restrictions: [],
    map_coords: [
      { x: -1, y: 4 }, { x: 0, y: 4 }, { x: 1, y: 4 },
      { x: -1, y: 3 }, { x: 0, y: 3 }, { x: 1, y: 3 },
      { x: -1, y: 2 }, { x: 0, y: 2 }, { x: 1, y: 2 },
      { x: -1, y: 1 }, { x: 0, y: 1 }, { x: 1, y: 1 }
    ],
    shooting_coords: [{ x: 0, y: 4 }, { x: 0, y: 3 }, { x: 0, y: 2 }, { x: 0, y: 1 }]
  };
  const barrageEx = {
    name: 'Barrage EX', power: 7200, min_range: 1, max_range: 5, en: 43, en_cost: 43, ammo: 0,
    is_map: false, is_ex: true, usage_restrictions: []
  };
  const v2 = {
    id: 'v2ab', name: 'V2 Assault Buster Gundam (EX)', side: 'ally',
    x: 12, y: 7, startX: 12, startY: 7, size: 1, direction: 3, move: 5,
    hp: 50000, maxHp: 50000, currentEn: 200, maxEn: 200, mp: 0,
    weapons: [wings, barrageEx]
  };
  /* HP picks Defend vs EX 7200 (not Evade); audit damageOf ignores defend → EX still KOs. */
  const soft = [
    { id: 'e2', hp: 6000, x: 10, y: 7, size: 1, side: 'enemy' },
    { id: 'e4', hp: 6000, x: 9, y: 7, size: 1, side: 'enemy' }
  ];
  const bounds = { minX: 0, maxX: 20, minY: 0, maxY: 20 };
  /* Facing left (dir 3): local (0,y) → world x = 12 - y. Soft anchors at x=10,9 on the dash path. */
  const skipWings = rules.evaluateMapWeapon(
    v2, soft[0], soft, [v2].concat(soft), bounds, (a, d, w) => w.power | 0
  );
  assert(!skipWings, 'V2AB Wings skipped when Barrage EX kills engage, got ' +
    (skipWings && skipWings.weapon && skipWings.weapon.name));

  assert(rules.isDashMapWeapon(wings), 'Wings of Light is dash MAP (type 4)');
  const land = rules.resolveDashLandCell(v2, wings, [v2].concat(soft), bounds);
  assert(land && land.x === 8 && land.y === 7,
    'V2AB Wings dash lands at far shooting end (8,7), got ' + JSON.stringify(land));

  const weakEx = Object.assign({}, barrageEx, { power: 3000 });
  const v2Weak = Object.assign({}, v2, { weapons: [wings, weakEx] });
  /* Lower HP so Wings MAP KOs engage; EX 3000 still cannot finish through Defend. */
  const softMap = [
    { id: 'e2m', hp: 4000, x: 10, y: 7, size: 1, side: 'enemy' },
    { id: 'e4m', hp: 4000, x: 9, y: 7, size: 1, side: 'enemy' }
  ];
  const mapWings = rules.evaluateMapWeapon(
    v2Weak, softMap[0], softMap, [v2Weak].concat(softMap), bounds, (a, d, w) => w.power | 0
  );
  assert(mapWings && mapWings.weapon && mapWings.weapon.name === 'Wings of Light',
    'V2AB Wings used when EX cannot kill, MAP kills engage, 2+ on path, got ' +
    (mapWings && mapWings.weapon && mapWings.weapon.name));
  assert(mapWings && mapWings.dashTo && mapWings.dashTo.x === 8 && mapWings.dashTo.y === 7,
    'V2AB Wings plan includes dashTo (8,7), got ' + JSON.stringify(mapWings && mapWings.dashTo));

  /* Dash MAP: refuse entirely when no free land cell along the path (all candidates blocked). */
  const blockLands = [
    { id: 'b8', hp: 1000, x: 8, y: 7, size: 1, side: 'enemy' },
    { id: 'b11', hp: 1000, x: 11, y: 7, size: 1, side: 'enemy' }
  ];
  /* softMap already occupies 9,7 and 10,7 — together every dash land candidate is full. */
  const softBlocked = softMap.concat(blockLands);
  const noLand = rules.resolveDashLandCell(v2Weak, wings, [v2Weak].concat(softBlocked), bounds);
  assert(!noLand, 'Dash land null when all path ends occupied, got ' + JSON.stringify(noLand));
  const skipNoLand = rules.evaluateMapWeapon(
    v2Weak, softMap[0], softMap, [v2Weak].concat(softBlocked), bounds, (a, d, w) => w.power | 0
  );
  assert(!skipNoLand || (skipNoLand.weapon && skipNoLand.weapon.name !== 'Wings of Light'),
    'Dash MAP refused when landing blocked, got ' + (skipNoLand && skipNoLand.weapon && skipNoLand.weapon.name));

  /* Dash MAP: refuse after the unit has already moved this action. */
  const v2Moved = Object.assign({}, v2Weak, { x: 11, y: 7, startX: 12, startY: 7 });
  const skipMoved = rules.evaluateMapWeapon(
    v2Moved, softMap[0], softMap, [v2Moved].concat(softMap), bounds, (a, d, w) => w.power | 0
  );
  assert(!skipMoved || (skipMoved.weapon && skipMoved.weapon.name !== 'Wings of Light'),
    'Dash MAP refused after move, got ' + (skipMoved && skipMoved.weapon && skipMoved.weapon.name));
}

/* S.Def: path + empty adjacent footprint — surrounded 1-cell guard cannot cover. */
{
  const tank = withLand({ id: 'tank', hp: 50000, x: 10, y: 10, size: 1, side: 'ally', move: 5 });
  const guard = withLand({
    id: 'g1', hp: 80000, x: 8, y: 10, size: 1, side: 'ally', move: 5,
    usedSupportDefendCount: 0, battleSupportDefendedCount: 0,
    unit: Object.assign({}, LAND_UNIT, { role: 'Durability' }),
    char: { role: 'Durability', abilities: [{ name: 'SD', details: [{ text: 'Support Defense +1 time(s).', conditions: [] }] }] }
  });
  const bounds = { minX: 0, maxX: 20, minY: 0, maxY: 20 };
  const openBoard = [tank, guard];
  assert(rules.canSupportDefendReach(guard, tank, openBoard, bounds, 5),
    'open board: 1-cell guard can reach adjacent land');
  assert(rules.pickSupportDefender(tank, [guard, tank], openBoard, bounds) === guard,
    'open board: pickSupportDefender returns guard');

  /* Box the tank: all 4 orthogonal neighbors occupied → no land cell. */
  const wall = [
    { id: 'n', hp: 1000, x: 10, y: 9, size: 1, side: 'enemy' },
    { id: 's', hp: 1000, x: 10, y: 11, size: 1, side: 'enemy' },
    { id: 'w', hp: 1000, x: 9, y: 10, size: 1, side: 'enemy' },
    { id: 'e', hp: 1000, x: 11, y: 10, size: 1, side: 'enemy' }
  ];
  const boxed = [tank, guard].concat(wall);
  assert(!rules.canSupportDefendReach(guard, tank, boxed, bounds, 5),
    'boxed tank: no empty adjacent land for S.Def');
  assert(rules.pickSupportDefender(tank, [guard, tank], boxed, bounds) == null,
    'boxed tank: pickSupportDefender null');

  /* 2×2 Neo Zeong: needs 4 empty cells beside the ally. */
  const nz = withLand({
    id: 'nz2', hp: 90000, x: 4, y: 10, size: 2, side: 'ally', move: 6, direction: 3,
    usedSupportDefendCount: 0, battleSupportDefendedCount: 0,
    unit: Object.assign({}, LAND_UNIT, { id: '1125001550', role: 'Durability' }),
    char: { role: 'Durability', abilities: [{ name: 'SD', details: [{ text: 'Support Defense +1 time(s).', conditions: [] }] }] }
  });
  const softAlly = withLand({ id: 'sa', hp: 40000, x: 8, y: 10, size: 1, side: 'ally', move: 3 });
  const nzBoard = [nz, softAlly];
  assert(rules.canSupportDefendReach(nz, softAlly, nzBoard, bounds, 6),
    '2×2 NZ can S.Def when adjacent 4-cell stance is free');
  /* Occupy every candidate 2×2 stance near softAlly by packing blockers around it. */
  const ring = [];
  for (let x = 6; x <= 10; x++) {
    for (let y = 8; y <= 12; y++) {
      if (x === 8 && y === 10) continue;
      ring.push({ id: 'r' + x + '_' + y, hp: 1000, x: x, y: y, size: 1, side: 'enemy' });
    }
  }
  const nzBoxed = [nz, softAlly].concat(ring);
  assert(!rules.canSupportDefendReach(nz, softAlly, nzBoxed, bounds, 6),
    '2×2 NZ cannot S.Def when no 4-cell empty land beside ally');
}

if (!process.exitCode) console.log('ml sim rules audit OK');
