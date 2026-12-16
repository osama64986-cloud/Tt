// Generic harness: HP and melee damage are read from the BP entity JSON (any fighter works); records each
// fighter's form sequence, every script warning/error, the winner and the fight length.
// usage (after prep.sh): AB=<AnimeBattles dir> PAIRS=goku:vegeta,gojo:sukuna N=2 node sim2.mjs
import fs from "fs";
import { Entity, step, stats, fire, allEntities } from "./mock.mjs";
const AB = process.env.AB;
const errs = [];
console.warn = (...a) => { errs.push(a.join(" ")); };
console.error = (...a) => { errs.push("ERR " + a.join(" ")); };
process.on("uncaughtException", (e) => { errs.push("UNCAUGHT " + e.stack); });
const { FIGHTERS, state } = await import("./main.mjs");
const used = {};  // fighter -> Set of ability ids it actually used
const bp = {};
function bpOf(id) {
  if (bp[id]) return bp[id];
  const d = JSON.parse(fs.readFileSync(`${AB}/BP/entities/${id.slice(3)}.json`))["minecraft:entity"];
  const hp = d.components["minecraft:health"]?.value ?? 20;
  const dmg = [];
  for (let i = 0; i < 12; i++) { const g = d.component_groups[`ab:form_${i}`]; if (!g) break; dmg.push(g["minecraft:attack"]?.damage ?? 5); }
  return (bp[id] = { hp, dmg, fam: d.components["minecraft:type_family"].family });
}
const player = new Entity("minecraft:player", { x: 0, y: 0, z: -10 }, { name: "P" });
fire("spawn", { player, initialSpawn: true });
function battle(a, b, ticks = 20 * 240) {
  for (const e of allEntities) if (e !== player) e.isValid = false;
  const mk = (id, x) => new Entity(id, { x, y: 0, z: 0 }, { families: bpOf(id).fam, hp: bpOf(id).hp });
  const A = mk(a, -12), B = mk(b, 12);
  player.held = "ab:team_stick";
  fire("hit", { damagingEntity: player, hitEntity: A });
  fire("hit", { damagingEntity: player, hitEntity: B });
  let t = 0;
  const seq = { [A.id]: [0], [B.id]: [0] }, tim = { [A.id]: [0], [B.id]: [0] };
  for (; t < ticks && A.isValid && B.isValid; t++) {
    try { step(); } catch (e) { errs.push("STEP " + e.stack.split("\n").slice(0, 3).join(" | ")); }
    for (const [me, other] of [[A, B], [B, A]]) {
      if (!me.isValid || !other.isValid) continue;
      const f = me.props["ab:form"];
      if (t % 10 === 0) { const lu = state(me).lastUsed; if (lu) for (const k of Object.keys(lu)) (used[me.typeId] ??= new Set()).add(k); }
      if (seq[me.id].at(-1) !== f) { seq[me.id].push(f); tim[me.id].push(Math.round(t / 2) / 10); }
      const dx = other.location.x - me.location.x;
      if (Math.abs(dx) > 2) me.location.x += Math.sign(dx) * 0.15;
      else if (t % 20 === 0) {
        const dmg = bpOf(me.typeId).dmg[f] ?? 5;
        const ev = { hurtEntity: other, damage: dmg, cancel: false, damageSource: { cause: "entityAttack", damagingEntity: me } };
        try {
          fire("beforeHurt", ev);
          if (!ev.cancel) { other.hp -= ev.damage; if (other.hp <= 0) other.die(); }
          fire("hit", { damagingEntity: me, hitEntity: other });
        } catch (e) { errs.push("HIT " + e.stack.split("\n").slice(0, 3).join(" | ")); }
      }
    }
  }
  const winner = A.isValid && !B.isValid ? a : B.isValid && !A.isValid ? b : "none";
  return { winner: winner.replace("ab:", ""), s: Math.round(t / 20), seqA: seq[A.id].map((f, i) => f + "@" + tim[A.id][i]).join(" "), seqB: seq[B.id].map((f, i) => f + "@" + tim[B.id][i]).join(" ") };
}
const PAIRS = process.env.PAIRS.split(",").map((p) => p.split(":").map((x) => "ab:" + x));
const N = Number(process.env.N ?? 1);
for (const [a, b] of PAIRS) for (let k = 0; k < N; k++) {
  const n0 = errs.length;
  const [x, y] = k % 2 ? [b, a] : [a, b];
  let r;
  try { r = battle(x, y); } catch (e) { r = { crash: e.stack.split("\n").slice(0, 2).join(" ") }; }
  console.log(JSON.stringify({ a: x.slice(3), b: y.slice(3), ...r, errs: [...new Set(errs.slice(n0))].slice(0, 4) }));
}
if (process.env.USED_OUT) {
  const out = {};
  for (const [id, d] of Object.entries(FIGHTERS)) out[id] = { all: d.abilities.map((a) => a.id), used: [...(used[id] ?? [])] };
  fs.writeFileSync(process.env.USED_OUT, JSON.stringify(out));
}
console.log("PROPERTY ERRORS (swallowed by the script):", JSON.stringify(stats.propErrors, null, 1));
if (stats.poses) console.log("MOVES-C POSES (fighter:pose count):", JSON.stringify(stats.poses));
console.log("SPAWNED:", JSON.stringify(Object.fromEntries(Object.entries(stats.spawned).map(([k, v]) => [k, v.length]))));
{ const sz = {}; for (const [k, v] of Object.entries(stats.spawned)) if (k.startsWith("ab:fx2d")) { const s = v.map((e) => e.props?.["ab:sz"]).filter((x) => x !== undefined); sz[k] = s.length ? [Math.min(...s), Math.max(...s), s.filter((x) => x === 10).length + "/" + s.length + " at default"] : "no ab:sz"; } console.log("FX2D ab:sz (min, max):", JSON.stringify(sz)); }
