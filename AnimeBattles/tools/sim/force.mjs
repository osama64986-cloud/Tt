// Forces every ability of every fighter in every form, and records which creatures it spawns and which
// construct acts (ab:summon values) it plays, plus script errors.
import { Entity, step, stats, fire, allEntities } from "./mock.mjs";
const errs = [];
console.warn = (...a) => { errs.push(a.join(" ")); };
const { FIGHTERS, state } = await import("./main.mjs");
const only = process.env.ONLY ? process.env.ONLY.split(",") : null;
const p = new Entity("minecraft:player", { x: 0, y: 0, z: -40 }, {});
const out = {};
let runs = 0;
for (const [id, def] of Object.entries(FIGHTERS)) {
  if (only && !only.includes(id.slice(3))) continue;
  for (let f = 0; f < def.forms.length; f++) {
    for (const ab of def.abilities) {
      for (const e of allEntities) if (e !== p && e.isValid) e.remove();
      const A = new Entity(id, { x: 0, y: 0, z: 0 }, { families: ["anime_fighter", "mob"], hp: 5000 });
      const B = new Entity("ab:goku", { x: 0, y: 0, z: 6 }, { families: ["anime_fighter", "mob"], hp: 1e7 });
      p.held = "ab:team_stick"; fire("hit", { damagingEntity: p, hitEntity: A }); fire("hit", { damagingEntity: p, hitEntity: B });
      A.triggerEvent(`ab:form_${f}`);
      for (let i = 0; i < 3; i++) step();
      const s = state(A); s.energy = 1e6;
      let ok = true;
      try { ok = !ab.cond || ab.cond(A, s, { dist: 6, power: 100, tPower: 100, hp: 0.2 }); } catch { ok = false; }
      if (!ok) continue;
      const before = Object.fromEntries(Object.entries(stats.spawned).map(([k, v]) => [k, v.length]));
      const e0 = errs.length;
      A.propLog = [];
      try { ab.run(A, s, B, { dist: 6, power: 100, tPower: 100, hp: 1 }); } catch (err) { errs.push(`${id} ${ab.id}: ${err.stack}`); }
      for (let i = 0; i < 160; i++) { step(); if (B.isValid) B.location = { x: 0, y: 0, z: 6 }; }
      runs++;
      const spawned = Object.entries(stats.spawned).filter(([k, v]) => k !== "ab:vfx" && v.length > (before[k] ?? 0)).map(([k]) => k);
      const acts = [...new Set(A.propLog.filter(([, k]) => k === "ab:summon").map(([, , v]) => v))];
      const left = allEntities.filter((e) => e.isValid && e.typeId !== "ab:vfx" && e !== A && e !== B && e !== p && !FIGHTERS[e.typeId]).map((e) => e.typeId);
      if (spawned.length || acts.length || left.length || errs.length > e0) {
        const key = `${id.slice(3)}[${f}] ${ab.id}`;
        out[key] = { spawned, acts, left, errs: errs.slice(e0) };
        if (A.isValid && A.props["ab:summon"]) out[key].endSummon = A.props["ab:summon"];
      }
    }
  }
}
for (const [k, v] of Object.entries(out)) console.log(k.padEnd(34), JSON.stringify(v));
console.log("runs", runs, "errors", errs.length);
