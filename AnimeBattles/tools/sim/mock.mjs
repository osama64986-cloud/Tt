import fs from "fs";
// Minimal fake of @minecraft/server, enough to run Anime Battles' logic headless.
export const EntityDamageCause = { magic: "magic", override: "override", fall: "fall", entityAttack: "entityAttack" };
export const EquipmentSlot = { Mainhand: "Mainhand" };
export class ItemStack { constructor(typeId, amount) { this.typeId = typeId; this.amount = amount; } }
export class MolangVariableMap {
  constructor() { this.v = {}; }
  setColorRGB(n, c) { if (![c.red, c.green, c.blue].every((x) => typeof x === "number")) throw new Error("bad color " + n); this.v[n] = c; }
  setFloat(n, x) { if (typeof x !== "number" || Number.isNaN(x)) throw new Error("bad float " + n + "=" + x); this.v[n] = x; }
}

export const stats = { particles: {}, sounds: 0, carved: 0, damage: [], events: [], errors: [], propErrors: {}, spawned: {}, fighters: 0 };
// entity property definitions of the behaviour pack ({typeId: {prop: {type, range, default}}}), written by prep.sh
import { readFileSync, existsSync } from "node:fs";
const propsFile = new URL("./props.json", import.meta.url);
export const PROPS = existsSync(propsFile) ? JSON.parse(readFileSync(propsFile, "utf8")) : {};
let tick = 0;
const timers = [];
let nextId = 1;
export const system = {
  get currentTick() { return tick; },
  runInterval(fn, every = 1) { const id = nextId++; timers.push({ id, fn, every, at: tick + every, repeat: true }); return id; },
  runTimeout(fn, delay = 1) { const id = nextId++; timers.push({ id, fn, every: delay, at: tick + delay, repeat: false }); return id; },
  run(fn) { return this.runTimeout(fn, 1); },
  clearRun(id) { const i = timers.findIndex((t) => t.id === id); if (i >= 0) timers.splice(i, 1); },
  afterEvents: { scriptEventReceive: { subscribe(fn) { (handlers.scriptevent ??= []).push(fn); return fn; } } },
};
export function step() {
  tick++;
  for (const t of [...timers]) {
    if (t.at > tick || !timers.includes(t)) continue;
    if (t.repeat) t.at += t.every; else system.clearRun(t.id);
    t.fn();
  }
}

var handlers = {};
const signal = (name) => ({ subscribe(fn) { (handlers[name] ??= []).push(fn); return fn; } });
const dyn = {};
const entities = [];
const blocks = new Map(); // "x,y,z" -> typeId (default: stone below y=0, air above)
const blockAt = (x, y, z) => blocks.get(`${x},${y},${z}`) ?? (y < 0 ? "minecraft:stone" : "minecraft:air");

class Dim {
  constructor(id) { this.id = id; }
  getEntities(o = {}) {
    return entities.filter((e) => e.isValid && e.dimension === this &&
      (!o.families || o.families.every((f) => e.families.includes(f))) &&
      (!o.excludeFamilies || !o.excludeFamilies.some((f) => e.families.includes(f))) &&
      (!o.tags || o.tags.every((t) => e.tags.has(t))) && (!o.type || e.typeId === o.type) &&
      (!o.location || Math.hypot(e.location.x - o.location.x, e.location.y - o.location.y, e.location.z - o.location.z) <= o.maxDistance));
  }
  getPlayers(o) { return this.getEntities(o).filter((e) => e.typeId === "minecraft:player"); }
  spawnParticle(id, loc, m) {
    if (!PARTICLES().includes(id)) throw new Error("unknown particle " + id);
    for (const k of ["variable.color", "variable.size", "variable.life"]) if (!(k in m.v)) throw new Error("missing var " + k);
    if (![loc.x, loc.y, loc.z].every(Number.isFinite)) throw new Error("bad particle loc");
    stats.particles[id] = (stats.particles[id] ?? 0) + 1;
  }
  playSound() { stats.sounds++; }
  runCommand(c) { stats.cmds = (stats.cmds ?? 0) + 1; return { successCount: 1 }; }
  spawnEntity(id, loc) {
    if (![loc.x, loc.y, loc.z].every(Number.isFinite)) throw new Error("bad spawn loc");
    const defs = PROPS[id] ?? propsOf(id);
    // effects (ab:vfx) and creatures (an entity type of the pack without the fighters' ab:form)
    const creature = id !== "ab:vfx" && !!defs && !("ab:form" in defs);
    if (id !== "ab:vfx" && !creature) {  // a fighter (shadow clones, /scriptevent battles, boss, tournament)
      if (!process.env.AB || !id.startsWith("ab:")) throw new Error("unexpected spawn " + id);
      const d = JSON.parse(fs.readFileSync(`${process.env.AB}/BP/entities/${id.slice(3)}.json`))["minecraft:entity"];
      const e = new Entity(id, loc, { families: d.components["minecraft:type_family"].family, hp: d.components["minecraft:health"]?.value ?? 20 });
      e.dimension = this; stats.fighters++; return e;
    }
    // a creature's health and families from its BP file (companions can be hurt and killed)
    let fam = [creature ? "ab_creature" : "ab_vfx"], hp = 1;
    if (creature && process.env.AB) try {
      const c = JSON.parse(fs.readFileSync(`${process.env.AB}/BP/entities/creature_${id.slice(3)}.json`))["minecraft:entity"].components;
      fam = c["minecraft:type_family"]?.family ?? fam; hp = c["minecraft:health"]?.value ?? hp;
    } catch (err) { /* keep the defaults */ }
    const e = new Entity(id, loc, { families: fam, hp });
    e.props = {};
    for (const [k, d] of Object.entries(defs ?? {})) e.props[k] = d.default;
    e.dimension = this; stats.vfx = (stats.vfx ?? 0) + 1;
    (stats.spawned[id] ??= []).push(e);
    return e;
  }
  getBlockFromRay(from, dir, o = {}) {
    if (![from.x, from.y, from.z, dir.x, dir.y, dir.z].every(Number.isFinite)) throw new Error("bad ray");
    for (let d = 0; d <= (o.maxDistance ?? 64); d += 0.25) {
      const p = { x: Math.floor(from.x + dir.x * d), y: Math.floor(from.y + dir.y * d), z: Math.floor(from.z + dir.z * d) };
      if (blockAt(p.x, p.y, p.z) !== "minecraft:air") return { block: { location: p, typeId: blockAt(p.x, p.y, p.z) }, face: "Up" };
    }
    return undefined;
  }
  getBlock(p) {
    const self = this;
    return {
      get typeId() { return blockAt(p.x, p.y, p.z); },
      get isAir() { return blockAt(p.x, p.y, p.z) === "minecraft:air"; },
      isLiquid: false,
      location: { x: p.x, y: p.y, z: p.z },
      get permutation() { return BlockPermutation.resolve(blockAt(p.x, p.y, p.z), {}); },
      getComponent() { return undefined; },
      setType(t) { blocks.set(`${p.x},${p.y},${p.z}`, t); stats.carved++; void self; },
      setPermutation(pm) { blocks.set(`${p.x},${p.y},${p.z}`, pm.type.id); stats.healed = (stats.healed ?? 0) + 1; },
    };
  }
}
const dims = { overworld: new Dim("overworld"), nether: new Dim("nether"), the_end: new Dim("the_end") };

const propCache = {};
// the particle ids the resource pack really has (AB set), else the known list
let particleIds;
function PARTICLES() {
  if (!particleIds) {
    particleIds = ["ab:orb", "ab:orb_solid", "ab:burst", "ab:aura", "ab:streak", "ab:shock", "ab:shock_v", "ab:flash", "ab:smoke", "ab:rubble", "ab:rubble_dirt"];
    if (process.env.AB) try {
      particleIds = fs.readdirSync(`${process.env.AB}/RP/particles`).filter((f) => f.endsWith(".json"))
        .map((f) => JSON.parse(fs.readFileSync(`${process.env.AB}/RP/particles/${f}`, "utf8")).particle_effect.description.identifier);
    } catch (e) { /* keep the known list */ }
  }
  return particleIds;
}
function propsOf(typeId) {
  if (!process.env.AB || !typeId.startsWith("ab:")) return undefined;
  if (!(typeId in propCache)) {
    try { propCache[typeId] = JSON.parse(fs.readFileSync(`${process.env.AB}/BP/entities/${typeId.slice(3)}.json`))["minecraft:entity"].description.properties ?? {}; }
    catch (e) { propCache[typeId] = undefined; }
  }
  return propCache[typeId];
}
export class Entity {
  constructor(typeId, loc, opts = {}) {
    this.id = String(nextId++);
    this.typeId = typeId;
    this.location = { ...loc };
    this.dimension = dims.overworld;
    this.families = opts.families ?? [];
    this.tags = new Set();
    this.props = { "ab:form": 0, "ab:pose": 0 };
    this.maxHp = opts.hp ?? 20;
    this.hp = this.maxHp;
    this.isValid = true;
    this.nameTag = "";
    this.isSneaking = false;
    this.held = opts.held;
    this.groups = new Set(["ab:form_0"]);
    this.effects = {};
    this.name = opts.name ?? typeId;
    this.onScreenDisplay = { setActionBar: (t) => { this.actionbar = t; } };
    entities.push(this);
  }
  hasTag(t) { this.#check(); return this.tags.has(t); }
  addTag(t) { this.#check(); this.tags.add(t); return true; }
  removeTag(t) { this.#check(); return this.tags.delete(t); }
  #check() { if (!this.isValid) throw new Error("invalid entity used: " + this.typeId); }
  getComponent(id) {
    this.#check();
    const self = this;
    if (id === "minecraft:health") return {
      get currentValue() { return self.hp; }, get effectiveMax() { return self.maxHp; },
      setCurrentValue(v) { self.hp = v; return true; },
    };
    if (id === "minecraft:equippable") return { getEquipment: () => (self.held ? { typeId: self.held } : undefined) };
    if (id === "minecraft:inventory") return { container: { addItem: (it) => { (self.inv ??= []).push(it.typeId); } } };
    return undefined;
  }
  getProperty(k) { this.#check(); return this.props[k]; }
  setProperty(k, v) {
    if (k === "ab:pose" && (v >= 200 || (process.env.TWO_IDS ?? "").split(",").includes(this.typeId.slice(3)))) { const t = (stats.poses ??= {}); const key = `${this.typeId.slice(3)}:${v}`; t[key] = (t[key] ?? 0) + 1; }  // MOVES-C poses
    try { this.#setProperty(k, v); } catch (e) {  // logged even when the script swallows it (try/catch ignore)
      const key = `${this.typeId} ${e.message}`.replace(/: [-\d.e]+$/, ": " + (typeof v === "number" ? Math.round(v * 100) / 100 : v));
      stats.propErrors[key] = (stats.propErrors[key] ?? 0) + 1;
      throw e;
    }
  }
  #setProperty(k, v) {
    this.#check();
    // ranges come from the real BP (props.json written by prep.sh, or the entity file when AB is set), else a fallback table
    const defs = PROPS[this.typeId] ?? propsOf(this.typeId);
    const P = defs?.[k];
    const R = P ? (P.type === "bool" ? null : P.range) : { "ab:pose": [0, 80], "ab:kind": [0, 2], "ab:color": [0, 16], "ab:len": [0, 80], "ab:size": [0, 40], "ab:pitch": [-90, 90] }[k];
    if (P?.type === "bool" && typeof v !== "boolean") throw new Error(`property ${k} must be bool: ${v}`);
    if (P?.type === "int" && !Number.isInteger(v)) throw new Error(`property ${k} must be int: ${v}`);
    if (R && (typeof v !== "number" || Number.isNaN(v) || v < R[0] || v > R[1])) throw new Error(`property ${this.typeId} ${k} out of range: ${v}`);
    if (defs && !P) throw new Error(`property ${k} not declared on ${this.typeId}`);
    this.props[k] = v;
    (this.propLog ??= []).push([tick, k, v]);
  }
  getRotation() { this.#check(); return { x: 0, y: this.yaw ?? 0 }; }
  setRotation(r) { this.#check(); this.yaw = r.y; }
  getVelocity() { this.#check(); return { x: 0, y: 0, z: 0 }; }
  clearVelocity() { this.#check(); }
  removeEffect(t) { this.#check(); delete this.effects[t]; }
  get isOnGround() { return this.location.y <= 0.01; }
  triggerEvent(ev) {
    this.#check();
    stats.events.push(`${this.typeId} ${ev}`);
    const m = /^ab:form_(\d)$/.exec(ev);
    if (m) this.props["ab:form"] = Number(m[1]);
  }
  getHeadLocation() { return { x: this.location.x, y: this.location.y + 1.6, z: this.location.z }; }
  getViewDirection() { return { x: 0, y: 0, z: 1 }; }
  teleport(loc, o) { this.#check(); if (![loc.x, loc.y, loc.z].every(Number.isFinite)) throw new Error("bad tp"); this.location = { ...loc }; void o; }
  tryTeleport(loc, o) { this.teleport(loc, o); return true; }
  applyKnockback(h, v) { this.#check(); if (!Number.isFinite(h.x) || !Number.isFinite(h.z) || !Number.isFinite(v)) throw new Error("bad knockback"); }
  applyImpulse(v) { this.#check(); if (this.typeId === "minecraft:player") throw new Error("impulse on player"); this.location.x += v.x; this.location.z += v.z; }
  addEffect(t, d, o) { this.#check(); if (!Number.isFinite(d)) throw new Error("bad effect duration"); this.effects[t] = d; void o; }
  applyDamage(amount, opts) {
    this.#check();
    if (!Number.isFinite(amount)) throw new Error("bad damage " + amount);
    const ev = { hurtEntity: this, damage: amount, cancel: false, damageSource: { cause: opts?.cause, damagingEntity: opts?.damagingEntity } };
    for (const h of handlers.beforeHurt ?? []) h(ev);
    if (ev.cancel) return false;
    this.hp -= ev.damage;
    stats.damage.push({ from: opts?.damagingEntity?.typeId ?? "-", to: this.typeId, amount: ev.damage });
    if (this.hp <= 0) this.die();
    return true;
  }
  kill() { const ev = { hurtEntity: this, damage: 9999, cancel: false, damageSource: { cause: "selfDestruct" } };
    for (const h of handlers.beforeHurt ?? []) h(ev);
    if (!ev.cancel) this.die(); return !ev.cancel; }
  die() { if (!this.isValid) return; this.hp = 0; for (const h of handlers.die ?? []) h({ deadEntity: this }); this.isValid = false; }
  remove() { this.isValid = false; }
  setDynamicProperty(k, v) { (this.dyn ??= {})[k] = v; }
  getDynamicProperty(k) { return this.dyn?.[k]; }
  sendMessage(m) { this.lastMsg = m; }
}

export const world = {
  getDimension: (id) => dims[id],
  getPlayers: () => entities.filter((e) => e.isValid && e.typeId === "minecraft:player"),
  getDynamicProperty: (k) => dyn[k],
  setDynamicProperty: (k, v) => { dyn[k] = v; },
  afterEvents: new Proxy({
    entityHitEntity: signal("hit"), entityDie: signal("die"), entityRemove: signal("remove"),
    playerSpawn: signal("spawn"), itemUse: signal("use"), entitySpawn: signal("entitySpawn"),
  }, { get: (t, k) => t[k] ?? (t[k] = signal(String(k))) }),
  beforeEvents: new Proxy({ entityHurt: signal("beforeHurt") }, { get: (t, k) => t[k] ?? (t[k] = signal(String(k))) }),
};
export const fire = (name, ev) => { for (const h of handlers[name] ?? []) h(ev); };
export const allEntities = entities;
export class BlockVolume { constructor(a, b) { this.from = a; this.to = b; } }
export const BlockPermutation = {
  resolve(id, st = {}) {
    if (typeof id !== "string" || !id.includes(":")) throw new Error("bad block id " + id);
    return { type: { id }, getAllStates: () => ({ ...st }) };
  },
};
