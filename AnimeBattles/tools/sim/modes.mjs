// Drives the game modes headless: /scriptevent ab:vs, ab:random, ab:war, ab:boss, ab:tournament, the kit items
// (arena builder, crown, trophy, sticks). Every fighter on a team walks at its nearest enemy and melees it.
// usage (after prep.sh): AB=<AnimeBattles dir> ALLWARN=1 node modes.mjs
import fs from "fs";
import { Entity, step, stats, fire, allEntities } from "./mock.mjs";
const errs = [];
console.warn = (...a) => { errs.push(a.join(" ")); };
await import("./main.mjs");
const AB = process.env.AB;
const atk = {};
function meleeOf(id) {
  if (!(id in atk)) {
    try {
      const d = JSON.parse(fs.readFileSync(`${AB}/BP/entities/${id.slice(3)}.json`))["minecraft:entity"];
      atk[id] = Object.entries(d.component_groups).filter(([k]) => k.startsWith("ab:form_")).map(([, g]) => g["minecraft:attack"]?.damage ?? 5);
    } catch (e) { atk[id] = [5]; }
  }
  return atk[id];
}
const player = new Entity("minecraft:player", { x: 0, y: 0, z: -10 }, { name: "P" });
player.getViewDirection = () => ({ x: 0, y: 0, z: 1 });
fire("spawn", { player, initialSpawn: true });
const teamOf = (e) => (e.tags.has("ab_red") ? "ab_red" : e.tags.has("ab_blue") ? "ab_blue" : undefined);
function run(label, ticks) {
  const n0 = errs.length, p0 = JSON.stringify(stats.propErrors);
  let t = 0;
  for (; t < ticks; t++) {
    try { step(); } catch (e) { errs.push("STEP " + e.stack.split("\n").slice(0, 3).join(" | ")); }
    const fighters = allEntities.filter((e) => e.isValid && e.typeId.startsWith("ab:") && e.typeId !== "ab:vfx" && !e.families.includes("ab_creature") && teamOf(e));
    for (const me of fighters) {
      let best, bd = 1e9;
      for (const o of fighters) if (o.isValid && teamOf(o) !== teamOf(me)) { const d = Math.hypot(o.location.x - me.location.x, o.location.z - me.location.z); if (d < bd) { bd = d; best = o; } }
      if (!best) continue;
      if (bd > 2) { me.location.x += (best.location.x - me.location.x) / bd * 0.15; me.location.z += (best.location.z - me.location.z) / bd * 0.15; }
      else if (t % 20 === 0) {
        const ev = { hurtEntity: best, damage: meleeOf(me.typeId)[me.props["ab:form"]] ?? 5, cancel: false, damageSource: { cause: "entityAttack", damagingEntity: me } };
        try { fire("beforeHurt", ev); if (!ev.cancel) { best.hp -= ev.damage; if (best.hp <= 0) best.die(); } fire("hit", { damagingEntity: me, hitEntity: best }); } catch (e) { errs.push("HIT " + e.stack.split("\n").slice(0, 3).join(" | ")); }
      }
    }
  }
  const alive = allEntities.filter((e) => e.isValid && e.typeId.startsWith("ab:") && e.typeId !== "ab:vfx" && !e.families.includes("ab_creature"));
  const vfx = allEntities.filter((e) => e.isValid && (e.typeId === "ab:vfx" || e.families.includes("ab_creature"))).length;
  console.log(`== ${label}: ${Math.round(t / 20)}s, fighters alive ${alive.length} (${alive.map((e) => e.typeId.slice(3) + (teamOf(e) ? "/" + teamOf(e).slice(3) : "") + "@" + Math.round(e.hp)).join(" ")}), vfx/creatures alive ${vfx}, actionbar "${player.actionbar ?? ""}"`);
  for (const x of [...new Set(errs.slice(n0))].slice(0, 8)) console.log("   ERR", x.slice(0, 300));
  if (JSON.stringify(stats.propErrors) !== p0) console.log("   PROP", JSON.stringify(stats.propErrors));
}
const se = (id, message) => fire("scriptevent", { id, message, sourceEntity: player });
const use = (item, sneak = false) => { player.isSneaking = sneak; player.held = item; fire("use", { source: player, itemStack: { typeId: item } }); player.isSneaking = false; };
const clear = () => { use("ab:team_stick", true); for (const e of allEntities) if (e !== player) e.isValid = false; run("cleared", 40); };

console.log("kit:", player.inv);
se("ab:vs", "goku vegeta"); run("vs goku vegeta", 20 * 120); clear();
se("ab:vs", "nobody somebody"); run("vs with unknown names", 100); clear();
se("ab:random", ""); run("random", 20 * 90); clear();
se("ab:war", "3"); run("war 3v3", 20 * 150); clear();
use("ab:arena_builder"); run("arena builder", 200);
use("ab:arena_builder", true); run("arena builder sneak", 100);
se("ab:vs", "gojo sukuna"); run("vs in arena", 20 * 120); clear();
se("ab:boss", "kaido 4"); run("boss kaido", 20 * 150); clear();
se("ab:boss", "muzan 2"); run("boss muzan", 20 * 150); clear();
se("ab:boss", "notaboss"); run("boss unknown", 100); clear();
use("ab:boss_crown"); run("crown use", 20 * 120); clear();
se("ab:tournament", "4"); run("tournament 4", 20 * 400); clear();
use("ab:tournament_trophy"); run("trophy use", 20 * 60); use("ab:tournament_trophy", true); run("trophy stop", 100); clear();
use("ab:kill_stick"); use("ab:kill_stick", true); run("kill stick use", 40);
console.log("PROPERTY ERRORS (swallowed):", JSON.stringify(stats.propErrors, null, 1));
