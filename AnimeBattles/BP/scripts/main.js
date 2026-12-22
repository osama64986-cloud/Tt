// Anime Multiverse Clash (formerly Anime Battles) — anime legends fight in red and blue teams
// Team Stick: hit = red, next hit = blue (alternates). Use = switch next team. Sneak + use = reset all teams.
// Kill Stick: hit = instant permanent kill (any mob, even the Warden). Use = toggle block damage. Sneak + use = effects quality.
import { world, system, MolangVariableMap, EntityDamageCause, EquipmentSlot, ItemStack, BlockVolume, BlockPermutation } from "@minecraft/server";

// ------------------------------------------------------------------ settings
const RED = "ab_red";
const BLUE = "ab_blue";
const FIGHTER_FAMILY = "anime_fighter";
const DIMENSIONS = ["overworld", "nether", "the_end"];
const UNBREAKABLE = new Set([
  "minecraft:bedrock", "minecraft:barrier", "minecraft:command_block", "minecraft:chain_command_block",
  "minecraft:repeating_command_block", "minecraft:structure_block", "minecraft:jigsaw", "minecraft:end_portal_frame",
  "minecraft:end_portal", "minecraft:portal", "minecraft:light_block", "minecraft:allow", "minecraft:deny", "minecraft:border_block",
]);
// Creatures called up by a technique, each an entity type of its own (see "creatures" below): never a target.
const CR = { crow: "ab:crow", hound: "ab:ninja_hound", dogBlack: "ab:divine_dog_black", dogWhite: "ab:divine_dog_white", dogTotality: "ab:divine_dog_totality",
  tiger: "ab:flame_tiger", fireFist: "ab:fire_fist", ofaFist: "ab:ofa_fist", nenFist: "ab:nen_fist", yoyo: "ab:yoyo",
  mahoraga: "ab:mahoraga", infant: "ab:muzan_infant", dragon: "ab:kaido_dragon", guanyin: "ab:guanyin", foxDevil: "ab:fox_devil",
  nue: "ab:nue", serpent: "ab:great_serpent", toad: "ab:toad", elephant: "ab:max_elephant", rabbit: "ab:rabbit_escape", deer: "ab:round_deer",
  ox: "ab:piercing_ox", tigerFuneral: "ab:tiger_funeral",  // Megumi's Ten Shadows
  igris: "ab:igris", beru: "ab:beru", tank: "ab:tank", shadowSoldier: "ab:shadow_soldier", wallTitan: "ab:wall_titan",  // v2.1 batch B: Jinwoo's shadows
  rika: "ab:rika", rikaArm: "ab:rika_arm",  // Yuta Okkotsu's Rika (full / partial manifestation)
  agito: "ab:agito" };  // R1: Sukuna's Merged Beast Agito
// The Ten Shadows' flat 2D effects (tools/shiki_fx.py): Max Elephant's water jet and the splash waves where it lands,
// Nue's pink lightning, Round Deer's healing glow — entity types of their own, drawn at full size from the start.
const FXE = { jet: "ab:fx_water_jet", wave: "ab:fx_water_wave", bolts: "ab:fx_nue_bolts", heal: "ab:fx_heal_glow" };
const IGNORE_TYPES = new Set(["ab:vfx", "ab:domain_void", "ab:domain_shrine", "ab:fx2d_beam", "ab:fx2d_orb", "ab:fx2d_slash", "ab:fx2d_mark", ...Object.values(CR), ...Object.values(FXE), "minecraft:item", "minecraft:xp_orb", "minecraft:arrow", "minecraft:armor_stand", "minecraft:painting",
  "minecraft:leash_knot", "minecraft:fishing_hook", "minecraft:falling_block", "minecraft:tnt", "minecraft:boat", "minecraft:minecart"]);
// Divine Dog: Totality - a creature of its own once the pack has one (until then the black wolf stands in for it)

// Settings are read from the world at most once per tick: fxLevel() alone is asked hundreds of times a second.
const settingCache = new Map();
function setting(key, fallback) {
  const t = system.currentTick;
  const c = settingCache.get(key);
  if (c && c.t === t) return c.v;
  let v = world.getDynamicProperty(key);
  if (v === undefined) v = fallback;
  settingCache.set(key, { t, v });
  return v;
}
const griefing = () => setting("ab:griefing", true);
const fxLevel = () => setting("ab:fx", 1); // 1 = full, 0.5 = low (for weaker phones)

// ------------------------------------------------------------------ math
const V = {
  add: (a, b) => ({ x: a.x + b.x, y: a.y + b.y, z: a.z + b.z }),
  sub: (a, b) => ({ x: a.x - b.x, y: a.y - b.y, z: a.z - b.z }),
  mul: (a, s) => ({ x: a.x * s, y: a.y * s, z: a.z * s }),
  len: (a) => Math.hypot(a.x, a.y, a.z),
  dist: (a, b) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z),
  norm(a) { const l = Math.hypot(a.x, a.y, a.z) || 1; return { x: a.x / l, y: a.y / l, z: a.z / l }; },
  up: (a, y) => ({ x: a.x, y: a.y + y, z: a.z }),
  randSphere() {
    const u = Math.random() * 2 - 1, t = Math.random() * Math.PI * 2, s = Math.sqrt(1 - u * u);
    return { x: s * Math.cos(t), y: u, z: s * Math.sin(t) };
  },
};
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const now = () => system.currentTick;

const warned = new Set();
function warn(tag, e) {
  if (warned.has(tag)) return;
  warned.add(tag);
  console.warn(`[AnimeBattles] ${tag}: ${e}`);
}
function later(ticks, fn) {
  system.runTimeout(() => { try { fn(); } catch (e) { warn("later", e); } }, Math.max(1, Math.round(ticks)));
}
function every(ticks, count, fn) {
  let i = 0;
  const id = system.runInterval(() => {
    try {
      if (fn(i) === false || ++i >= count) system.clearRun(id);
    } catch (e) { warn("every", e); system.clearRun(id); }
  }, ticks);
}

// ------------------------------------------------------------------ colours
const C = {
  white: { red: 1, green: 1, blue: 1 },
  kiYellow: { red: 1, green: 0.93, blue: 0.55 },
  kameBlue: { red: 0.35, green: 0.75, blue: 1 },
  gold: { red: 1, green: 0.85, blue: 0.2 },
  ssbBlue: { red: 0.2, green: 0.7, blue: 1 },
  silver: { red: 0.85, green: 0.88, blue: 1 },
  kaioken: { red: 1, green: 0.15, blue: 0.1 },
  galick: { red: 0.75, green: 0.3, blue: 1 },
  bigBang: { red: 0.6, green: 0.85, blue: 1 },
  flash: { red: 1, green: 0.95, blue: 0.4 },
  ego: { red: 0.75, green: 0.2, blue: 0.95 },
  hakai: { red: 0.45, green: 0.05, blue: 0.6 },
  blue: { red: 0.15, green: 0.45, blue: 1 },
  red: { red: 1, green: 0.12, blue: 0.12 },
  purple: { red: 0.7, green: 0.2, blue: 1 },
  void: { red: 0.04, green: 0.04, blue: 0.1 },
  black: { red: 0.02, green: 0.02, blue: 0.02 },
  heal: { red: 0.6, green: 1, blue: 0.8 },
  team: { [RED]: { red: 1, green: 0.2, blue: 0.2 }, [BLUE]: { red: 0.2, green: 0.45, blue: 1 } },
  fire: { red: 1, green: 0.45, blue: 0.08 },
  blood: { red: 0.75, green: 0.02, blue: 0.08 },
  haki: { red: 0.55, green: 0.05, blue: 0.1 },
  nika: { red: 1, green: 0.97, blue: 0.85 },
  steam: { red: 1, green: 0.78, blue: 0.8 },
  ce: { red: 0.35, green: 0.55, blue: 1 },
  death: { red: 0.9, green: 0.3, blue: 0.85 },
  zoro: { red: 0.55, green: 0.95, blue: 0.55 },
  nue: { red: 1, green: 0.32, blue: 0.85 },     // Nue's electricity: pink, as the anime draws it
  water: { red: 0.35, green: 0.72, blue: 1 },
};

// ------------------------------------------------------------------ 3D energy entities (beams + balls)
const SLOT = new Map([[C.kameBlue, 0], [C.ssbBlue, 0], [C.galick, 1], [C.ego, 1], [C.flash, 2], [C.bigBang, 3], [C.red, 4], [C.kaioken, 4],
  [C.blue, 5], [C.purple, 6], [C.hakai, 7], [C.kiYellow, 9], [C.gold, 9], [C.silver, 10], [C.white, 10],
  [C.fire, 11], [C.blood, 12], [C.haki, 13], [C.black, 13], [C.nika, 14], [C.ce, 5], [C.death, 15], [C.zoro, 16]]);
const slotOf = (c) => SLOT.get(c) ?? 10;
const vfxAlive = new Map();
// Every beam, ball and flying slash is a flat painted 2D effect (tools/fx2d.py): ab:fx2d_beam / _orb / _slash, its
// painting picked by ab:skin (a colour slot 0..16 keeps its colour; FX2D_SKIN names the special looks).
const FX2D_TYPE = ["ab:fx2d_beam", "ab:fx2d_orb", "ab:fx2d_slash"];
function spawnVfx(dim, kind, loc, o) {
  try {
    const v = dim.spawnEntity(FX2D_TYPE[kind] ?? FX2D_TYPE[1], loc);
    const skin = o.skin ?? skinOf(o.color, o.slot);
    const size = clamp((o.size ?? 1) * VFX_SCALE, 0, 40);
    v.setProperty("ab:skin", skin);
    v.setProperty("ab:size", size);
    v.setProperty("ab:len", 0);
    later(1, () => vset(v, "ab:skin", skin));  // a value set in the very tick an entity appears can be missed
    if (o.dir) orientVfx(v, loc, o.dir);
    vfxAlive.set(v.id, now() + (o.life ?? 200));
    return v;
  } catch (e) { warn("vfx", e); return undefined; }
}
function orientVfx(v, loc, dir) {
  const yaw = (Math.atan2(-dir.x, dir.z) * 180) / Math.PI;
  const pitch = (-Math.asin(clamp(dir.y, -1, 1)) * 180) / Math.PI;
  try { v.teleport(loc, { rotation: { x: 0, y: yaw } }); v.setProperty("ab:pitch", clamp(pitch, -90, 90)); } catch (e) { /* ignore */ }
}
function vset(v, k, val) { try { if (v && v.isValid) v.setProperty(k, val); } catch (e) { /* ignore */ } }
function killVfx(v) { try { if (v && v.isValid) { vfxAlive.delete(v.id); v.remove(); } } catch (e) { /* ignore */ } }
function fadeVfx(v, from, ticks = 5) {
  every(1, ticks, (i) => { vset(v, "ab:size", from * (1 - (i + 1) / ticks)); if (i === ticks - 1) killVfx(v); });
}
// ------------------------------------------------------------------ 2D painted effects (tools/fx2d.py)
// Skins: 0..16 = the colour slots above, then the named looks. Painted body colours (for colours that have no slot).
const FX2D_SKIN = { kame: 0, galick: 1, flash: 2, bigbang: 3, red: 4, blue: 5, purple: 6, hakai: 7, rasen: 8, gold: 9, white: 10,
  fire: 11, blood: 12, dark: 13, nika: 14, death: 15, zoro: 16, bolt: 17, water: 18, wind: 19, thunder: 20, sun: 21, sukuna: 22,
  yuji: 23, ofa: 24, pink: 25, hollow: 26, piercing: 27 };
const FX2D_BODY = [[89, 191, 255], [191, 77, 255], [255, 242, 102], [153, 217, 255], [255, 31, 31], [38, 115, 255], [179, 51, 255],
  [115, 13, 153], [120, 200, 255], [255, 217, 51], [217, 224, 255], [255, 115, 20], [191, 5, 20], [20, 4, 10], [255, 247, 217],
  [230, 77, 217], [140, 242, 140], [166, 224, 255], [89, 184, 255], [153, 255, 179], [255, 220, 40], [255, 128, 31], null, null,
  [115, 255, 140], [255, 158, 209], null, null];
const skinCache = new Map();
function skinOf(color, slot) {
  if (slot !== undefined) return slot;
  if (!color) return 10;
  if (SLOT.has(color)) return SLOT.get(color);
  if (skinCache.has(color)) return skinCache.get(color);
  const r = color.red * 255, g = color.green * 255, b = color.blue * 255;
  let best = 10, bd = 1e9;
  FX2D_BODY.forEach((c, i) => { if (!c) return; const d = (c[0] - r) ** 2 + (c[1] - g) ** 2 + (c[2] - b) ** 2; if (d < bd) { bd = d; best = i; } });
  skinCache.set(color, best);
  return best;
}
// A fighter's own cut: Sukuna's rough pixel cut, Final Yuji's thin clean one, the Breathing styles' colours.
const CUT_SKIN = { "ab:sukuna": FX2D_SKIN.sukuna, "ab:yuji_final": FX2D_SKIN.yuji, "ab:giyu": FX2D_SKIN.water, "ab:sanemi": FX2D_SKIN.wind,
  "ab:zenitsu": FX2D_SKIN.thunder, "ab:rengoku": FX2D_SKIN.sun, "ab:yoriichi": FX2D_SKIN.sun, "ab:tanjiro": FX2D_SKIN.sun };
const cutSkin = (src, color) => { try { return CUT_SKIN[src?.typeId] ?? skinOf(color); } catch (e) { return skinOf(color); } };
const FX2D_CAP = 64;   // live effect entities at most: past it, only the cosmetic ones (bursts, rings, marks) are skipped
const MARK_CAP = 14;
const MARK = { crack: 0, crater: 1, scorch: 2, gash: 3, splat: 4, trench: 5 };
const marks = [];
function fx2d(dim, type, loc, skin, size, life, o = {}) {
  if (type === "ab:fx2d_burst" || type === "ab:fx2d_wave") return undefined;  // removed from the add-on (2.9.10)
  if (vfxAlive.size >= FX2D_CAP || fxLevel() < 1 && Math.random() < 0.4) return undefined;
  try {
    const v = dim.spawnEntity(type, loc);
    v.setProperty("ab:skin", skin);
    v.setProperty("ab:size", clamp(size, 0, 40));
    if (o.roll !== undefined) v.setProperty("ab:roll", clamp(o.roll, -360, 360));
    later(1, () => vset(v, "ab:skin", skin));
    if (o.dir) { try { v.teleport(loc, { rotation: { x: 0, y: (Math.atan2(-o.dir.x, o.dir.z) * 180) / Math.PI } }); } catch (e) { /* ignore */ } }
    vfxAlive.set(v.id, now() + life + 10);
    later(life, () => killVfx(v));
    return v;
  } catch (e) { warn("fx2d", e); return undefined; }
}
// The painted impact: a star burst where it struck (and a white one inside it for the big ones).
// the user (2.9.9 / 2.9.10): the painted spiky star and the painted ground ring are removed from the add-on entirely
// (their entity types no longer exist); these two stay as empty calls so the many techniques that called them still run
const NO_STAR_RING = true;
function burst2d() { /* removed */ }
function ring2d() { /* removed */ }
// A ground mark (crack, crater, scorch, straight cut, blood splat) where a blow landed; it stays ~5 s then shrinks.
// Only on the ground (a hit in the air leaves none); at most MARK_CAP at a time (the oldest goes first).
function mark2d(dim, pos, kind, size, roll = Math.random() * 360) {
  const g = groundUnder(dim, V.up(pos, 0.3));
  if (g === undefined || pos.y - g > 2.5) return;
  while (marks.length >= MARK_CAP) killVfx(marks.shift());
  const v = fx2d(dim, "ab:fx2d_mark", { x: pos.x, y: g + 0.02, z: pos.z }, MARK[kind] ?? 0, size, 100, { roll });
  if (v) marks.push(v);
}
// ------------------------------------------------------------------ creatures
// Creatures called up by a technique - Mahoraga, the ninja hounds and Divine Dogs, Itachi's crows, the flame tiger,
// the fists of fire / wind / nen, Killua's yo-yos, Kaido's dragon, the Guanyin Bodhisattva, the Fox Devil, Muzan's
// infant form - are entity types of their own, built like the fighters (tools/constructs.py): each one draws at its
// full size from the moment it exists, so how it looks never waits on a property the client may not have yet. It
// grows in and shrinks away by itself; ab:pose plays its moves (1 swing, 3 leap, 4 bite, 7 barrage, VANISH).
const CR_VANISH = 8;
// what the summoning chakra looks like, and how big the creature is (blocks per 16 model units)
const CR_LOOK = { [CR.mahoraga]: [C.white, 2.1], [CR.infant]: [C.blood, 2.4], [CR.dragon]: [C.kameBlue, 2.4], [CR.guanyin]: [C.gold, 2.25],
  [CR.foxDevil]: [C.white, 1.8] };
const MAHORAGA_SIZE = 2.1;
function spawnCreature(dim, type, at, face, life) {
  const v = dim.spawnEntity(type, at);
  if (face) { try { v.teleport(at, { facingLocation: face }); } catch (err) { /* ignore */ } }
  vfxAlive.set(v.id, now() + life + 30);
  return v;
}
// One of the Ten Shadows' flat effects (FXE) at `at`, facing `dir` (flat), gone after `life` ticks.
function shikiFx(dim, type, at, dir, life) {
  try {
    const v = dim.spawnEntity(type, at);
    if (dir) v.teleport(at, { facingLocation: { x: at.x + dir.x, y: at.y, z: at.z + dir.z } });
    vfxAlive.set(v.id, now() + life + 10);
    later(life, () => killVfx(v));
    return v;
  } catch (e) { warn("shikifx", e); return undefined; }
}
function fxMove(v, at, dir) {  // keeps an effect on what carries it
  if (!v || !v.isValid) return;
  try { v.teleport(at, dir ? { facingLocation: { x: at.x + dir.x, y: at.y, z: at.z + dir.z } } : undefined); } catch (e) { /* ignore */ }
}
// A move of a creature. Set again a tick later: a value set in the very tick a creature appears can be missed.
function creaturePose(v, pose) {
  vset(v, "ab:pose", pose);
  later(1, () => vset(v, "ab:pose", pose));
}
function dismiss(v, ticks = 8) {  // it shrinks away, then it is gone
  if (!v || !v.isValid) return;
  creaturePose(v, CR_VANISH);
  later(ticks, () => killVfx(v));
}
// A big creature rising behind its summoner (or at o.at) out of a burst of chakra, facing the target; it acts
// (o.pose at o.poseAt) and shrinks away after o.life ticks. The cleanup loop removes any that outlive their time.
function summonCreature(e, type, t, o = {}) {
  try {
    let dir = alive(t) ? V.sub(t.location, e.location) : e.getViewDirection();
    dir = V.norm({ x: dir.x, y: 0, z: dir.z });
    const at = o.at ?? V.add(e.location, V.mul(dir, -(o.behind ?? 2.5)));
    const life = o.life ?? 60;
    const [col, size] = CR_LOOK[type] ?? [C.white, 1];
    const dim = e.dimension;
    const v = spawnCreature(dim, type, at, V.add(at, V.mul(dir, 10)), life);
    fx(dim, "aura", V.up(at, 3), col, 1 + size * 0.4, 1.0, { count: 30 * fxLevel(), speed: 3 });
    burst(dim, V.up(at, 2), col, 20, 3 + size, 0.4, 0.6);
    if (size >= 2.25) shake(dim, at, 0.3, 0.5);
    if (o.pose) later(o.poseAt ?? 1, () => creaturePose(v, o.pose));
    later(life, () => dismiss(v));
    return v;
  } catch (err) { warn("creature", err); return undefined; }
}
// Ace's Fire Fist (Hiken): a giant fist of flame thrown from his punch, exploding where it lands.
function fireFist(e, t, dmg) {
  const dim = e.dimension;
  const start = handPos(e, t).pos;
  const goal = alive(t) ? aim(t) : V.add(start, V.mul(e.getViewDirection(), 16));
  const dir = V.norm(V.sub(goal, start));
  let v;
  try { v = spawnCreature(dim, CR.fireFist, V.add(start, { x: 0, y: -0.5, z: 0 }), V.add(start, dir), 10); } catch (err) { warn("firefist", err); return; }
  sound(dim, "mob.blaze.shoot", start, 1, 0.5);
  every(1, 14, (i) => {
    if (!v.isValid) return false;
    const tgt = alive(t) ? aim(t) : goal;
    const p = V.add(start, V.mul(V.sub(tgt, start), (i + 1) / 12));
    try { v.teleport(V.add(p, { x: 0, y: -0.5, z: 0 }), { facingLocation: V.add(p, dir) }); } catch (err) { return false; }
    fx(dim, "aura", p, C.fire, 1.6, 0.5, { count: 12, speed: 2 });
    if (i === 11) {
      explosion(e, tgt, { radius: 4, dmg, color: C.fire, slot: 11, carve: 1, knock: 3 });
      later(1, () => killVfx(v));
      return false;
    }
  });
}
// Killua's yo-yos: two spinning steel discs on strings fly out, smash into the target and snap back to his hands.
function yoyoThrow(e, t, dmg) {
  const dim = e.dimension;
  const yoyos = [];
  for (const side of [1, -1]) {
    try { yoyos.push({ v: spawnCreature(dim, CR.yoyo, handPos(e, t).pos, null, 10), side }); } catch (err) { warn("yoyo", err); }
  }
  every(1, 18, (i) => {
    for (const y of yoyos) {
      if (!y.v.isValid || !e.isValid) continue;
      const hand = V.add(handPos(e, alive(t) ? t : e).pos, V.mul(sideOf(e.getViewDirection()), y.side * 0.4));
      const tgt = alive(t) ? V.add(aim(t), V.mul(sideOf(e.getViewDirection()), y.side * 0.6)) : V.add(hand, V.mul(e.getViewDirection(), 10));
      const k = i < 9 ? (i + 1) / 9 : (17 - i) / 9;                      // out to the target, then back on the string
      const p = V.add(hand, V.mul(V.sub(tgt, hand), k));
      try { y.v.teleport(p, { facingLocation: V.add(p, V.sub(tgt, hand)) }); } catch (err) { /* ignore */ }
      for (let s2 = 1; s2 < 6; s2++) fx(dim, "orb", V.add(hand, V.mul(V.sub(p, hand), s2 / 6)), C.white, 0.12, 0.1);  // the string
      if (i === 8 && alive(t) && y.side === 1) {
        deal(e, t, dmg); fx(dim, "flash", aim(t), C.white, 2.4, 0.15); burst(dim, aim(t), C.silver, 16, 3, 0.35, 0.4);
        sound(dim, "random.anvil_land", t.location, 0.5, 1.6);
      }
    }
    if (i === 17) for (const y of yoyos) killVfx(y.v);
  });
}
// Rengoku's Flame Tiger: a tiger of fire bursts out of his swing, leaps in an arc onto the target and bites down in flame.
function flameTiger(e, t, dmg) {
  const dim = e.dimension;
  const fwd = V.norm({ x: t.location.x - e.location.x, y: 0, z: t.location.z - e.location.z });
  const start = V.add(e.location, V.mul(fwd, 1.5));
  let v;
  try { v = spawnCreature(dim, CR.tiger, start, V.add(start, fwd), 20); } catch (err) { warn("tiger", err); return; }
  sound(dim, "mob.blaze.shoot", start, 1, 0.6);
  every(1, 16, (i) => {
    if (!v.isValid) return false;
    const goal = alive(t) ? t.location : V.add(start, V.mul(fwd, 14));
    const k = (i + 1) / 16;
    const p = V.add(V.add(start, V.mul(V.sub(goal, start), k)), { x: 0, y: Math.sin(k * Math.PI) * 3, z: 0 });  // the leap's arc
    try { v.teleport(p, { facingLocation: V.add(p, V.sub(goal, start)) }); } catch (err) { return false; }
    fx(dim, "aura", p, C.fire, 1.2, 0.5, { count: 8, speed: 1.5 });
    if (i === 10) creaturePose(v, 4);  // jaws open to bite
    if (i === 15) {
      if (alive(t)) { deal(e, t, dmg); fx(dim, "flash", aim(t), C.fire, 4, 0.25); burst(dim, aim(t), C.fire, 40, 5, 0.5, 0.7); groundTear(dim, t.location, 1.8); }
      later(2, () => killVfx(v));
    }
  });
}
// Itachi's crows: real birds (not particles). A small flock flies out of him, swirls once and dives at the target;
// each crow that strikes bursts into black feathers.
function crowFlock(e, t, n = 5, dmg = 6) {
  const dim = e.dimension;
  const crows = [];
  for (let i = 0; i < n; i++) {
    const at = V.add(V.up(e.location, 1.6 + Math.random()), { x: (Math.random() - 0.5) * 2, y: 0, z: (Math.random() - 0.5) * 2 });
    try { crows.push({ v: spawnCreature(dim, CR.crow, at, alive(t) ? aim(t) : null, 60), ph: Math.random() * Math.PI * 2, done: false }); } catch (err) { warn("crow", err); }
  }
  sound(dim, "mob.parrot.fly", e.location, 1.2, 0.6);
  every(1, 60, (i) => {
    for (const c of crows) {
      if (c.done || !c.v.isValid) continue;
      const tgt = alive(t) ? aim(t) : V.add(e.location, V.mul(e.getViewDirection(), 10));
      const pos = c.v.location;
      const to = V.sub(tgt, pos), d = V.len(to);
      if (d < 1.2 || i === 59) {
        c.done = true;
        if (alive(t) && d < 1.6) deal(e, t, dmg * powerOf(e) / 100);
        burst(dim, pos, C.black, 14, 3, 0.35, 0.6);
        killVfx(c.v);
        continue;
      }
      const swirl = i < 12 ? 1 : 0.25;  // they circle out first, then dive
      const side = V.norm({ x: -to.z, y: 0, z: to.x });
      const step = V.add(V.mul(V.norm(to), Math.min(d, 0.55 + i * 0.02)), V.mul(side, Math.sin(c.ph + i * 0.5) * 0.35 * swirl));
      const next = V.add(pos, V.add(step, { x: 0, y: Math.sin(c.ph + i * 0.7) * 0.08, z: 0 }));
      try { c.v.teleport(next, { facingLocation: V.add(next, step) }); } catch (err) { c.done = true; }
    }
    if (crows.every((c) => c.done)) return false;
  });
}
// Kakashi's ninja hounds (Megumi's Divine Dogs): they burst out of the ground round the target and bite down, pinning it.
function houndAmbush(e, t, n = 3, types = [CR.hound]) {
  const dim = e.dimension;
  for (let i = 0; i < n; i++) {
    const a = (i / n) * Math.PI * 2 + Math.random();
    const at = V.add(t.location, { x: Math.cos(a) * 1.8, y: -0.8, z: Math.sin(a) * 1.8 });
    try {
      const v = spawnCreature(dim, types[i % types.length], at, aim(t), 40);
      burst(dim, V.up(at, 1), DUST, 18, 3, 0.45, 0.6);
      every(1, 6, (k) => { if (v.isValid) { try { v.teleport(V.up(at, (k + 1) * 0.14), { facingLocation: aim(t) }); } catch (err) { /* ignore */ } } });
      later(2, () => creaturePose(v, 4));  // bite
      later(32, () => { burst(dim, V.up(v.location, 0.6), C.white, 12, 2, 0.4, 0.5); dismiss(v); });
    } catch (err) { warn("hound", err); }
  }
}

// ------------------------------------------------------------------ companions
// Shikigami and shadow soldiers that STAY and fight beside their summoner: they walk (or fly) to the enemy, strike
// again and again (ab:pose 1 atk1, 2 atk2, 3 special, then back to 0), follow their summoner when there is nobody to
// fight, can be hurt by the other team and die, and go back into the shadows when their time is up, when their
// summoner falls or leaves the team, or when the fight is over. They are flown by the script (no gravity, no
// collision: tools/constructs.py), walking along the ground under them; ab:move (synced) is true while they walk, so
// the client plays their walk cycle. Their team is a tag of its own (PET_TAG): the fighters' brains and the vanilla
// target goals look for ab_red / ab_blue and so keep fighting the summoner, while blasts (canHit) and a fighter that
// is being mauled (petSwat) do hit them. Health is per creature (constructs.COMPANIONS).
const PET_TAG = { [RED]: "ab_red_pet", [BLUE]: "ab_blue_pet" };
const PETS = new Map();  // creature id -> companion
let PET_N = 0;
const PET_STEP = 2;      // ticks between two moves of the companions' loop
const PET_RISE = 14;     // ticks Jinwoo's shadows take to climb out of the ground (their appear: tools/summons_v21b.py APPEAR)
// how many companions (slots) one summoner keeps out at once
const PET_CAP = { "ab:megumi": 3, "ab:sukuna": 3, "ab:jinwoo": 6 };
// A companion's kind. life: ticks; speed: blocks a tick; reach: blocks to its strikes; gap: ticks between moves;
// fly: blocks over the ground; slots: of its summoner's cap; heavy: big blows send the enemy sliding.
// moves: { pose, hit (tick the blow lands), len (ticks the move takes), dmg (x summoner power / 100), w (weight),
//   min/max (range it is used from), cd (ticks before the same move again), run (a move of its own) }
const PET = {
  // the Divine Dogs track by scent: they keep after their prey further off and put on a burst of speed to close in
  [CR.dogBlack]: { life: 600, speed: 0.34, reach: 2.2, gap: 14, slots: 1, col: C.black, track: true, moves: [
    { pose: 1, hit: 6, len: 12, dmg: 7, w: 3 }, { pose: 2, hit: 5, len: 11, dmg: 6, w: 2 },
    { pose: 3, hit: 9, len: 16, dmg: 13, w: 2, min: 3.5, max: 8, cd: 90, run: petPounce }] },
  [CR.dogTotality]: { life: 800, speed: 0.36, reach: 2.8, gap: 12, slots: 2, col: C.black, track: true, moves: [
    { pose: 1, hit: 6, len: 12, dmg: 11, w: 3 }, { pose: 2, hit: 5, len: 11, dmg: 9, w: 2 },
    { pose: 3, hit: 9, len: 16, dmg: 22, w: 2, min: 3.5, max: 9, cd: 80, run: petPounce },
    { pose: 4, hit: 9, len: 28, dmg: 3, w: 1, max: 6, cd: 360, run: petHowl }] },                // a howl that rattles the enemy
  // Nue: talons up close, pink lightning, and its dive — up high over the enemy, then down on it like a griffin
  [CR.nue]: { life: 500, speed: 0.38, reach: 2.6, gap: 16, fly: 3.2, slots: 1, col: C.nue, moves: [
    { pose: 1, hit: 6, len: 12, dmg: 6, w: 3 },
    { pose: 2, hit: 7, len: 26, dmg: 8, w: 2, max: 10, run: petBolt },
    { pose: 3, lead: 4, hit: 24, len: 36, dmg: 18, w: 3, max: 14, cd: 120, run: petDive }] },
  [CR.toad]: { life: 440, speed: 0.22, reach: 2.0, gap: 18, slots: 1, guard: 2.5, col: C.steam, moves: [
    { pose: 1, hit: 5, len: 12, dmg: 6, w: 3, max: 7, run: petTongue },
    { pose: 2, hit: 5, len: 11, dmg: 6, w: 2 },
    { pose: 3, hit: 6, len: 18, dmg: 8, w: 4, max: 8, cd: 160, run: petGrab }] },
  [CR.deer]: { life: 500, speed: 0.22, reach: 2.2, gap: 20, slots: 1, guard: 2, healer: true, col: C.heal, moves: [
    { pose: 2, hit: 6, len: 12, dmg: 5, w: 1 }] },
  // Piercing Ox: it can only charge in a straight line, and the further it runs the harder it hits — so it backs off
  // for a run-up (runup), stops and stares the enemy down (pose 4, `hit` ticks), then charges straight through
  [CR.ox]: { life: 340, speed: 0.26, reach: 2.4, gap: 16, slots: 1, col: C.black, heavy: true, runup: 10, moves: [
    { pose: 1, hit: 6, len: 12, dmg: 8, w: 2 }, { pose: 2, hit: 7, len: 14, dmg: 6, w: 1, run: petStomp },
    { pose: 3, lead: 4, hit: 16, len: 52, dmg: 5, w: 4, min: 5.5, max: 20, cd: 90, run: petCharge }] },
  [CR.tigerFuneral]: { life: 440, speed: 0.32, reach: 2.4, gap: 14, slots: 1, col: C.white, heavy: true, moves: [
    { pose: 1, hit: 6, len: 12, dmg: 9, w: 3 }, { pose: 2, hit: 5, len: 11, dmg: 7, w: 2 },
    { pose: 3, hit: 9, len: 16, dmg: 16, w: 2, min: 3.5, max: 9, cd: 90, run: petPounce }] },
  [CR.mahoraga]: { life: 600, speed: 0.24, reach: 3.6, gap: 16, slots: 3, col: C.white, heavy: true, moves: [
    { pose: 1, hits: [10, 19, 29], len: 39, dmg: 6, w: 4, run: petCombo },          // jab, cross, hook
    { pose: 2, hits: [14, 29], len: 40, dmg: 9, w: 3, run: petCombo },              // hammer fist, uppercut
    { pose: 7, hit: 3, len: 22, dmg: 4, w: 2, run: petBarrage },                    // a storm of punches
    { pose: 3, hit: 26, len: 56, dmg: 17, w: 2, cd: 160, run: petSword }] },        // the Sword of Extermination, now and then
  // the technique-like ones: a few seconds each, driven by their own technique (no brain of their own)
  [CR.serpent]: { life: 60, scripted: true, slots: 0 },
  [CR.elephant]: { life: 80, scripted: true, slots: 0 },
  [CR.rabbit]: { life: 70, scripted: true, slots: 0 },
  // Jinwoo's shadows
  [CR.shadowSoldier]: { life: 900, speed: 0.3, reach: 2.2, gap: 16, slots: 1, jw: true, moves: [
    { pose: 1, hit: 6, len: 12, dmg: 4, w: 3 }, { pose: 2, hit: 5, len: 11, dmg: 4, w: 2 },
    { pose: 3, hit: 7, len: 14, dmg: 7, w: 2, min: 3, max: 7, cd: 80, run: petPounce }] },
  [CR.tank]: { life: 1500, speed: 0.24, reach: 2.8, gap: 18, slots: 1, jw: true, heavy: true, moves: [
    { pose: 1, hit: 7, len: 14, dmg: 8, w: 3 }, { pose: 2, hit: 6, len: 12, dmg: 8, w: 2 },
    { pose: 3, hit: 10, len: 20, dmg: 12, w: 2, cd: 120, run: petSlam }] },
  [CR.igris]: { life: 1800, speed: 0.32, reach: 2.8, gap: 14, slots: 1, jw: true, moves: [
    { pose: 1, hit: 5, len: 11, dmg: 8, w: 3, run: petCut }, { pose: 2, hit: 5, len: 11, dmg: 8, w: 2, run: petCut },
    { pose: 3, hit: 6, len: 16, dmg: 15, w: 2, max: 8, cd: 100, run: petCross }] },
  [CR.beru]: { life: 1800, speed: 0.38, reach: 2.4, gap: 12, slots: 1, jw: true, moves: [
    { pose: 1, hit: 5, len: 10, dmg: 7, w: 3 }, { pose: 2, hit: 5, len: 11, dmg: 7, w: 2 },
    { pose: 3, hit: 3, len: 20, dmg: 3, w: 2, cd: 100, run: petBarrage }] },
};
PET[CR.dogWhite] = PET[CR.dogBlack];
const petColor = (p) => (p.def.jw ? V21.shadow : p.def.col ?? C.black);
const isPet = (o) => !!o && PETS.has(o.id);
// how far a companion is from `t` for its moves: along the ground (a crater or a step up does not keep it out of reach)
function petDist(v, t) {
  const a = v.location, b = t.location;
  return Math.hypot(a.x - b.x, a.z - b.z) + Math.max(0, Math.abs(a.y - b.y) - 2.5);
}
function petsOf(owner, type) {
  const out = [];
  for (const p of PETS.values()) if (p.ownerId === owner.id && (!type || p.type === type) && !p.gone) out.push(p);
  return out;
}
const petSlotsUsed = (owner) => petsOf(owner).reduce((n, p) => n + p.def.slots, 0);
// room for `slots` more companions (and none of `type` out already)
function petRoom(owner, slots = 1, type) {
  if (type && petsOf(owner, type).length) return false;
  return petSlotsUsed(owner) + slots <= (PET_CAP[owner.typeId] ?? 2);
}
// A companion rising for `owner` at `at`, facing `look`. Returns the creature (or undefined). o.life overrides its time.
function summonPet(owner, type, at, look, o = {}) {
  const def = PET[type];
  if (!def || !owner.isValid) return undefined;
  const life = o.life ?? def.life;
  let v;
  try { v = spawnCreature(owner.dimension, type, at, look, life); } catch (err) {
    if (!o.fallback) { warn("pet", err); return undefined; }
    try { v = spawnCreature(owner.dimension, o.fallback, at, look, life); } catch (err2) { warn("pet", err2); return undefined; }  // a creature this pack does not have
  }
  const team = teamOf(owner);
  if (team) { try { v.addTag(PET_TAG[team]); } catch (err) { /* ignore */ } }
  const wait = o.wait ?? (def.jw ? PET_RISE : 6);  // nothing until it has risen
  const p = { v, id: v.id, type, def, owner, ownerId: owner.id, team, born: now(), until: now() + life, nextAt: now() + wait,
    busyUntil: now() + wait, moveCd: {}, bonus: 1, moving: false, seenFoe: now(), side: (PET_N++ % 2) ? 1 : -1 };
  PETS.set(v.id, p);
  petTag(p);
  return p;
}
function petOk(p) { return !!p && !p.gone && p.v.isValid; }
function petTag(p) {  // a small health bar in its team's colour (shown when looked at)
  const h = health(p.v);
  if (!h || !p.team) return;
  const n = clamp(Math.round(10 * h.currentValue / h.effectiveMax), 1, 10);
  const text = `${p.team === RED ? "§c" : "§9"}${"|".repeat(n)}§8${"|".repeat(10 - n)}`;
  try { if (p.v.nameTag !== text) p.v.nameTag = text; } catch (err) { /* ignore */ }
}
function setMove(p, on) {
  if (p.moving === on) return;
  p.moving = on;
  vset(p.v, "ab:move", on);
}
// Gone: killed (a burst of shadow as it breaks apart) or dismissed (it sinks back into a pool of shadow).
function petGone(p, killed = false) {
  if (!p || p.gone) return;
  p.gone = true;
  PETS.delete(p.id);
  const v = p.v;
  if (!v.isValid) return;
  try { if (p.team) v.removeTag(PET_TAG[p.team]); } catch (err) { /* ignore */ }
  setMove(p, false);
  const dim = v.dimension, at = v.location, col = petColor(p);
  if (killed) {
    burst(dim, V.up(at, 1), col, 22, 3.5, 0.45, 0.6); burst(dim, V.up(at, 0.6), C.black, 16, 2, 0.5, 0.7);
    fx(dim, "flash", V.up(at, 1), C.white, 1.6, 0.15);
    sound(dim, "mob.wither.hurt", at, 0.5, 1.6);
  } else {
    for (let k = 0; k < 6 * fxLevel(); k++) {
      const a = Math.random() * Math.PI * 2, r = Math.random() * 1.4;
      fx(dim, "orb_solid", V.add(at, { x: Math.cos(a) * r, y: 0.1, z: Math.sin(a) * r }), C.black, 0.8, 0.6);
    }
  }
  dismiss(v, killed ? 6 : 8);
}
function dismissPets(owner, killed = false) { for (const p of petsOf(owner)) petGone(p, killed); }
function petFace(p, loc) {
  const v = p.v;
  try { v.teleport(v.location, { facingLocation: { x: loc.x, y: v.location.y, z: loc.z } }); } catch (err) { /* ignore */ }
}
// One step toward `goal`, stopping `stop` blocks short, along the ground (or `fly` blocks over it), facing `look`.
function petWalk(p, goal, stop, look) {
  const v = p.v, pos = v.location;
  const dx = goal.x - pos.x, dz = goal.z - pos.z, d = Math.hypot(dx, dz);
  let nx = pos.x, nz = pos.z, moved = false;
  if (d > stop + 0.05) {
    const k = Math.min(p.def.speed * (p.sprint ?? 1) * PET_STEP, d - stop) / d;
    nx += dx * k; nz += dz * k; moved = true;
  }
  const g = groundUnder(v.dimension, { x: nx, y: pos.y + 1.5, z: nz }) ?? pos.y - (p.def.fly ? 0 : 0.3);
  const fly = p.def.fly ? p.def.fly + Math.sin((now() - p.born) * 0.12) * 0.3 : 0;
  const ty = g + fly;
  const y = pos.y + clamp(ty - pos.y, -0.8, 0.6);
  const at = { x: nx, y, z: nz };
  const lk = look ?? (moved ? { x: nx + dx, y, z: nz + dz } : undefined);
  if (!moved && Math.abs(y - pos.y) < 0.02 && !lk) { setMove(p, false); return; }
  try { v.teleport(at, lk ? { facingLocation: { x: lk.x, y, z: lk.z } } : undefined); } catch (err) { /* ignore */ }
  setMove(p, moved);
}
// The enemy it goes for: the nearest of the other team round it (fighters first, the summoner's own foe most of
// all, enemy companions only when they are right there), never one far from its summoner.
function petPickTarget(p) {
  if (!p.team) return undefined;
  const v = p.v, foe = enemyOf(p.team);
  let best, bestS = Infinity;
  const ownerFoe = p.owner.isValid ? nearestEnemy(p.owner, p.team, 40) : undefined;
  const far = p.def.track ? 40 : 28;  // a Divine Dog follows the scent further
  for (const tag of [foe, PET_TAG[foe]]) {
    let list = [];
    try { list = v.dimension.getEntities({ location: v.location, maxDistance: far, tags: [tag] }); } catch (err) { continue; }
    for (const o of list) {
      if (!alive(o) || (tag === PET_TAG[foe] && !isPet(o))) continue;
      const d = V.dist(o.location, v.location);
      if (p.owner.isValid && V.dist(o.location, p.owner.location) > far + 2) continue;
      const sc = d + (tag === foe ? 0 : 6) - (ownerFoe && o.id === ownerFoe.id ? 4 : 0);
      if (sc < bestS) { bestS = sc; best = o; }
    }
  }
  return best;
}
// Its next move against `t` at distance `d` (undefined: nothing fits, walk closer).
function petChoose(p, t, d) {
  const ok = p.def.moves.filter((m) => d >= (m.min ?? 0) && d <= (m.max ?? p.def.reach) && now() >= (p.moveCd[m.pose] ?? 0));
  if (!ok.length) return undefined;
  let r = Math.random() * ok.reduce((n, m) => n + m.w, 0);
  return ok.find((m) => (r -= m.w) <= 0) ?? ok[0];
}
function petAct(p, t, m) {
  const v = p.v;
  p.busyUntil = now() + m.len;
  p.nextAt = now() + m.len + Math.round(p.def.gap * (0.7 + Math.random() * 0.6));
  if (m.cd) p.moveCd[m.pose] = now() + m.cd;
  setMove(p, false);
  petFace(p, t.location);
  creaturePose(v, m.lead ?? m.pose);  // (a move with a lead-in plays that first: its run switches to m.pose)
  p.posed = m.pose;
  if (m.run) m.run(p, t, m);
  else later(m.hit, () => petStrike(p, t, m.dmg));
  later(m.len, () => { if (petOk(p) && p.posed === m.pose) { p.posed = 0; vset(v, "ab:pose", 0); } });
}
const petPower = (p) => (p.owner.isValid ? powerOf(p.owner) : 50) / 100;
// A blow of the companion on `t` (counted as its summoner's, like the shikigami techniques always were).
function petHit(p, t, dmg, o = {}) {
  if (!petOk(p) || !alive(t) || !p.owner.isValid) return false;
  deal(p.owner, t, dmg * petPower(p) * p.bonus, !!o.sure);
  const c = aim(t), col = petColor(p);
  fx(t.dimension, "shock_v", c, col, o.big ? 2.6 : 1.8, 0.25);
  burst(t.dimension, c, col, o.big ? 14 : 8, o.big ? 3.5 : 2.5, 0.35, 0.4);
  sound(t.dimension, "ab.impact", c, o.big ? 0.8 : 0.5, 0.9 + Math.random() * 0.3);
  if (o.launch && isFighter(t)) launch(p.v, t, o.launch);
  return true;
}
function petStrike(p, t, dmg) {  // a plain bite / claw / slash: lands if the enemy is still within reach
  if (!petOk(p) || !alive(t)) return;
  if (petDist(p.v, t) > p.def.reach + 1.6) return;
  petHit(p, t, dmg);
}
// --- moves of their own
function petPounce(p, t, m) {  // a leap in an arc onto the enemy, then the bite
  const v = p.v, from = { ...v.location }, n = Math.max(2, m.hit);
  every(1, n, (i) => {
    if (!petOk(p) || !alive(t)) return false;
    const goal = V.add(t.location, V.mul(flatDir(t.location, from), 1.4));
    const k = (i + 1) / n;
    const at = V.add(V.add(from, V.mul(V.sub(goal, from), k)), { x: 0, y: Math.sin(k * Math.PI) * 1.8, z: 0 });
    try { v.teleport(at, { facingLocation: { x: t.location.x, y: at.y, z: t.location.z } }); } catch (err) { return false; }
    if (i === n - 1) petHit(p, t, m.dmg, { big: true, launch: p.def.heavy ? 0.9 : 0 });
  });
}
// Nue's pink lightning crackling round its body (an FXE.bolts riding on it) for `ticks`.
function nueBolts(p, ticks) {
  const v = p.v;
  const fxv = shikiFx(v.dimension, FXE.bolts, V.up(v.location, NUE_MID), undefined, ticks);
  every(1, ticks, () => { if (!petOk(p)) { killVfx(fxv); return false; } fxMove(fxv, V.up(v.location, NUE_MID)); });
  return fxv;
}
const NUE_MID = 1.35;  // blocks from its feet to the middle of its body (tools/ten_shadows.py NUE_BONES body x 1.4)
function pinkArc(dim, a, b) {  // a jagged pink bolt from a to b (particles), white at its heart
  const n = 10;
  let prev = a;
  for (let k = 1; k <= n; k++) {
    const q = k === n ? b : V.add(V.add(a, V.mul(V.sub(b, a), k / n)), { x: (Math.random() - 0.5) * 0.7, y: (Math.random() - 0.5) * 0.7, z: (Math.random() - 0.5) * 0.7 });
    for (let j = 0; j < 3; j++) fx(dim, "orb", V.add(prev, V.mul(V.sub(q, prev), j / 3)), j === 1 ? C.white : C.nue, 0.32, 0.18);
    prev = q;
  }
}
function petBolt(p, t, m) {  // Nue: its wings thrown wide, pink lightning crackling all over it, a bolt into the enemy
  nueBolts(p, m.len - 4);
  sound(p.v.dimension, "ambient.weather.lightning.impact", p.v.location, 0.2, 1.9);
  later(m.hit, () => {
    if (!petOk(p) || !alive(t)) return;
    const b = aim(t);
    pinkArc(p.v.dimension, V.up(p.v.location, NUE_MID), b);
    fx(t.dimension, "flash", b, C.nue, 1.6, 0.15);
    sound(p.v.dimension, "ambient.weather.lightning.impact", b, 0.3, 1.8);
    petHit(p, t, m.dmg);
  });
}
// Nue's dive: it climbs high over the enemy (pose 4), hangs there a moment, folds its wings and plunges onto it like a
// griffin with pink lightning crackling round its whole body (pose 3), talons first, then pulls up again.
function petDive(p, t, m) {
  const v = p.v, dim = v.dimension, start = { ...v.location };
  const CLIMB = 11, HANG = 5, DIVE = m.hit - CLIMB - HANG;   // 11 + 5 + 8 = the blow at m.hit
  let top, low, bolts;
  every(1, m.len - 2, (i) => {
    if (!petOk(p)) { killVfx(bolts); return false; }
    const tl = alive(t) ? t.location : low;
    if (!tl) { killVfx(bolts); p.busyUntil = now(); p.posed = 0; vset(v, "ab:pose", 0); return false; }
    if (i <= CLIMB + HANG) {   // up over it, a little to the side it came from, and keep it in sight
      top = V.add(V.up(tl, 8), V.mul(flatDir(tl, start), 3));
      const k = Math.min(1, (i + 1) / CLIMB), e = k * k * (3 - 2 * k);
      const at = i < CLIMB ? V.add(start, V.mul(V.sub(top, start), e)) : V.up(top, Math.sin(i * 0.8) * 0.15);
      try { v.teleport(at, { facingLocation: { x: tl.x, y: at.y, z: tl.z } }); } catch (err) { return false; }
      if (i === CLIMB - 2) bolts = nueBolts(p, DIVE + HANG + 8);
      if (i === CLIMB + HANG) { creaturePose(v, 3); sound(dim, "mob.phantom.swoop", at, 0.8, 0.8); }
      return;
    }
    const j = i - CLIMB - HANG;   // the dive, faster and faster
    if (j <= DIVE) {
      if (alive(t)) low = V.up(t.location, 0.6);
      const from = V.add(V.up(low, 8), V.mul(flatDir(low, start), 3));
      const k = Math.pow(j / DIVE, 1.6);
      const at = V.add(from, V.mul(V.sub(low, from), k));
      try { v.teleport(at, { facingLocation: { x: low.x, y: at.y, z: low.z } }); } catch (err) { return false; }
      if (j % 2 === 0) fx(dim, "orb", V.up(at, NUE_MID), C.nue, 0.6, 0.25);
      if (j === DIVE && p.owner.isValid) {   // talons and lightning into it
        explosion(p.owner, V.up(low, 0.6), { radius: 2.4, dmg: m.dmg * petPower(p) * p.bonus, color: C.nue, slot: 15, knock: 1.0 });
        shikiFx(dim, FXE.bolts, V.up(low, 0.8), undefined, 8);
        for (let k2 = 0; k2 < 3; k2++) pinkArc(dim, V.up(low, 4), V.add(low, { x: (Math.random() - 0.5) * 3, y: 0, z: (Math.random() - 0.5) * 3 }));
        sound(dim, "ambient.weather.lightning.impact", low, 0.5, 1.6);
        if (alive(t)) stunFor(t, 8);
      }
      return;
    }
    const k = (j - DIVE) / (m.len - 3 - m.hit);   // pull up and away again
    const g = groundUnder(dim, V.up(low, 1.5)) ?? low.y;
    const to = V.add({ x: low.x, y: g + p.def.fly, z: low.z }, V.mul(flatDir(low, start), 2.5));
    const at = V.add(low, V.mul(V.sub(to, low), Math.min(1, k)));
    try { v.teleport(at); } catch (err) { return false; }
  });
}
function petTongue(p, t, m) {  // Toad: the tongue lashes out
  later(m.hit, () => {
    if (!petOk(p) || !alive(t)) return;
    const a = V.up(p.v.location, 0.8), b = aim(t);
    for (let k = 0; k <= 10; k++) fx(p.v.dimension, "orb", V.add(a, V.mul(V.sub(b, a), k / 10)), C.steam, 0.3, 0.25);
    petHit(p, t, m.dmg);
  });
}
function petGrab(p, t, m) {  // Toad: the tongue wraps round the enemy and drags it to the summoner
  later(m.hit, () => {
    if (!petOk(p) || !alive(t) || !p.owner.isValid) return;
    const a = V.up(p.v.location, 0.8), b = aim(t);
    for (let k = 0; k <= 10; k++) fx(p.v.dimension, "orb", V.add(a, V.mul(V.sub(b, a), k / 10)), C.steam, 0.35, 0.3);
    petHit(p, t, m.dmg); stunFor(t, 12);
    if (!isBoss(t)) {
      const o = p.owner, goal = V.add(o.location, V.mul(flatDir(o.location, t.location), 2.2));
      try { t.teleport({ x: goal.x, y: Math.max(goal.y, t.location.y), z: goal.z }); } catch (err) { /* ignore */ }
    }
  });
}
// Toad: its tongue snaps out and yanks its summoner out of danger, behind itself (he is badly hurt, a foe on him).
function toadRescue(p, foe) {
  const v = p.v, o = p.owner, dim = v.dimension;
  p.moveCd.rescue = now() + 360;
  p.busyUntil = now() + 18; p.nextAt = now() + 24;
  setMove(p, false); petFace(p, o.location);
  creaturePose(v, 3); p.posed = 3;
  later(4, () => {
    if (!petOk(p) || !alive(o)) return;
    const a = V.up(v.location, 1.0), b = aim(o);
    for (let k = 0; k <= 10; k++) fx(dim, "orb", V.add(a, V.mul(V.sub(b, a), k / 10)), C.steam, 0.35, 0.3);
    sound(dim, "mob.slime.attack", o.location, 0.8, 0.7);
    const goal = V.add(v.location, V.mul(alive(foe) ? flatDir(foe.location, v.location) : flatDir(o.location, v.location), 2.6));
    const from = { ...o.location };
    every(1, 5, (i) => {
      if (!alive(o)) return false;
      const q = V.add(from, V.mul(V.sub(goal, from), (i + 1) / 5));
      const g = groundUnder(dim, V.up(q, 2)) ?? q.y;
      try { o.teleport({ x: q.x, y: Math.max(g, q.y) + Math.sin((i + 1) / 5 * Math.PI) * 0.8, z: q.z }); } catch (err) { return false; }
    });
    later(5, () => { if (alive(o) && alive(foe)) face(o, aim(foe)); });
  });
  later(18, () => { if (petOk(p) && p.posed === 3) { p.posed = 0; vset(v, "ab:pose", 0); } });
}
function petStomp(p, t, m) {  // Piercing Ox: a stamp of the hooves round it
  later(m.hit, () => {
    if (!petOk(p) || !p.owner.isValid) return;
    const at = p.v.location;
    fx(p.v.dimension, "shock", V.up(at, 0.1), DUST, 5, 0.4); burst(p.v.dimension, V.up(at, 0.3), DUST, 12, 3, 0.4, 0.5);
    hitArea(p.owner, at, 3, m.dmg * petPower(p) * p.bonus, new Set(), { knock: 1.2, lift: 0.3 });
  });
}
// Everyone of the other side within `radius` of the stretch a-b, once each (hitSet): hurt and hurled along `dir`.
function gore(src, by, a, b, radius, dmg, hitSet, dir, push) {
  const ab = V.sub(b, a), L2 = ab.x * ab.x + ab.y * ab.y + ab.z * ab.z;
  const team = teamOf(src);
  let list = [];
  try { list = src.dimension.getEntities({ location: V.add(a, V.mul(ab, 0.5)), maxDistance: Math.sqrt(L2) / 2 + radius + 1 }); } catch (e) { return []; }
  const out = [];
  for (const o of list) {
    if (hitSet.has(o.id) || !canHit(src, team, o)) continue;
    const ol = o.location;
    const k = L2 > 0 ? clamp(((ol.x - a.x) * ab.x + (ol.y - a.y) * ab.y + (ol.z - a.z) * ab.z) / L2, 0, 1) : 0;
    if (V.dist(ol, V.add(a, V.mul(ab, k))) > radius) continue;
    hitSet.add(o.id);
    deal(src, o, dmg);
    if (isFighter(o) && push >= 1) launch(by, o, push);
    else { try { o.applyKnockback({ x: dir.x * push, z: dir.z * push }, 0.12); } catch (e) { /* ignore */ } }
    out.push(o);
  }
  return out;
}
// Piercing Ox: it stops and stares the enemy down — head lowered, a forehoof scraping the ground (pose 4, m.hit
// ticks) — then charges in a dead straight line through where the enemy stood and carries on past: the further it has
// run when it reaches someone, the harder it hits (its trait in the manga).
function petCharge(p, t, m) {
  const v = p.v, dim = v.dimension;
  every(1, m.hit, (i) => {
    if (!petOk(p) || !alive(t)) return false;
    petFace(p, t.location);
    if (i % 5 === 1) {   // the hoof scrapes the dirt
      const f = V.add(v.location, V.mul(flatDir(v.location, t.location), 1.3));
      burst(dim, V.up(f, 0.2), DUST, 6, 1.6, 0.35, 0.5);
      sound(dim, "mob.ravager.step", f, 0.6, 0.8);
    }
    if (i === 6) { sound(dim, "mob.hoglin.angry", v.location, 0.9, 0.6); fx(dim, "aura", V.up(v.location, 1.2), DUST, 0.6, 0.5, { count: 4, speed: 1 }); }
  });
  later(m.hit, () => {
    if (!petOk(p)) return;
    if (!alive(t)) { p.posed = 0; vset(v, "ab:pose", 0); p.busyUntil = now(); return; }
    const from = { ...v.location }, dir = flatDir(from, t.location);
    const dist = Math.min(24, V.dist(from, t.location) + 6), SPEED = 0.95, n = Math.ceil(dist / SPEED);
    creaturePose(v, 3);
    sound(dim, "mob.ravager.roar", from, 0.7, 1.1);
    const hit = new Set();
    let prev = from;
    p.busyUntil = now() + n + 6; p.nextAt = now() + n + 6 + p.def.gap;
    every(1, n, (i) => {
      if (!petOk(p) || !p.owner.isValid) return false;
      const run = Math.min(dist, (i + 1) * SPEED);
      const q = V.add(from, V.mul(dir, run));
      const g = groundUnder(dim, V.up(q, 1.5));
      const at = { x: q.x, y: g ?? q.y, z: q.z };
      try { v.teleport(at, { facingLocation: V.add(at, dir) }); } catch (err) { return false; }
      burst(dim, V.up(at, 0.2), DUST, 6, 2, 0.4, 0.4);
      if (i % 3 === 0) sound(dim, "mob.ravager.step", at, 0.7, 0.9);
      const dmg = (m.dmg + run * 1.0) * petPower(p) * p.bonus;   // the run-up is the blow
      for (const o of gore(p.owner, v, V.up(prev, 1), V.up(at, 1), 1.7, dmg, hit, dir, 0.9 + run * 0.02)) {
        const c = aim(o);
        fx(dim, "shock_v", c, C.white, 1.6 + run * 0.08, 0.3); burst(dim, c, DUST, 16, 4, 0.45, 0.5); burst(dim, c, C.black, 10, 3, 0.4, 0.4);
        if (run > 10) { shake(dim, c, 0.35, 0.3); fx(dim, "flash", c, C.white, 2, 0.12); }
        sound(dim, "ab.impact", c, 0.6 + run * 0.02, 0.75);
      }
      prev = at;
      if (i === n - 1) later(6, () => { if (petOk(p)) { p.posed = 0; vset(v, "ab:pose", 0); } });
    });
  });
}
// Divine Dog: Totality — it rears and howls: the enemies round it flinch.
function petHowl(p, t, m) {
  later(m.hit, () => {
    if (!petOk(p) || !p.owner.isValid) return;
    const at = p.v.location, dim = p.v.dimension;
    sound(dim, "mob.wolf.growl", at, 1, 0.5); sound(dim, "mob.ravager.roar", at, 0.5, 1.4);
    for (let k = 0; k < 3; k++) later(k * 3, () => ring(dim, V.up(at, 1.5), 2 + k * 1.5, C.white, 18, 0.35));
    const team = teamOf(p.owner);
    let list = [];
    try { list = dim.getEntities({ location: at, maxDistance: 5 }); } catch (err) { return; }
    for (const o of list) {
      if (!canHit(p.owner, team, o)) continue;
      deal(p.owner, o, m.dmg * petPower(p));
      if (!isBoss(o)) stunFor(o, 10);
    }
  });
}
function petSlam(p, t, m) {  // Tank: up on its hind legs, then down on the ground
  later(m.hit, () => {
    if (!petOk(p) || !p.owner.isValid) return;
    const at = p.v.location, dim = p.v.dimension;
    fx(dim, "shock", V.up(at, 0.1), V21.shadow, 7, 0.5); burst(dim, V.up(at, 0.3), DUST, 18, 4, 0.45, 0.6);
    shake(dim, at, 0.3, 0.3); sound(dim, "ab.boom", at, 0.6, 0.9);
    hitArea(p.owner, at, 3.4, m.dmg * petPower(p) * p.bonus, new Set(), { knock: 1.8, lift: 0.4 });
  });
}
function petCut(p, t, m) {  // Igris: a sword cut with a red trail
  later(m.hit, () => {
    if (!petOk(p) || !alive(t) || petDist(p.v, t) > p.def.reach + 1.6) return;
    const c = aim(t);
    const sv = slashVfx(t.dimension, c, V.norm(V.sub(c, V.up(p.v.location, 2))), C.red, 1.6);
    later(4, () => killVfx(sv));
    petHit(p, t, m.dmg);
  });
}
function petCross(p, t, m) {  // Igris: a dash straight through the enemy, two crossing cuts
  later(m.hit, () => {
    if (!petOk(p) || !alive(t)) return;
    const v = p.v, dir = flatDir(v.location, t.location), c = aim(t);
    const to = V.add(t.location, V.mul(dir, 2));
    try { v.teleport({ x: to.x, y: v.location.y, z: to.z }, { facingLocation: t.location }); } catch (err) { /* ignore */ }
    for (const roll of [45, -45]) { const sv = slashVfx(t.dimension, c, dir, C.red, 2.2, roll); later(5, () => killVfx(sv)); }
    fx(t.dimension, "flash", c, C.red, 2.2, 0.15);
    petHit(p, t, m.dmg, { big: true });
  });
}
function petCombo(p, t, m) {  // Mahoraga's boxing: each blow lands on its own beat of the animation, the last one heavier
  m.hits.forEach((h, k) => later(h, () => {
    if (!petOk(p) || !alive(t) || petDist(p.v, t) > p.def.reach + 1.6) return;
    const last = k === m.hits.length - 1;
    petFace(p, t.location);
    petHit(p, t, last ? m.dmg * 1.6 : m.dmg, { big: last, launch: last ? 0.7 : 0 });
  }));
}
function petBarrage(p, t, m) {  // Mahoraga's and Beru's storm of blows: five quick hits, the last one heavy
  every(3, 5, (k) => {
    if (!petOk(p) || !alive(t)) return false;
    if (k === 0) return;
    if (petDist(p.v, t) > p.def.reach + 1.6) return false;
    petHit(p, t, k === 4 ? m.dmg * 2.5 : m.dmg, { big: k === 4, launch: k === 4 && p.def.heavy ? 1.0 : 0 });
  });
}
function petSword(p, t, m) {  // Mahoraga: the Sword of Extermination, raised and brought down with a silver trail
  later(m.hit - 2, () => { if (petOk(p) && alive(t)) mahoragaTrail(p.v, t); });
  later(m.hit, () => {
    if (!petOk(p) || !alive(t) || petDist(p.v, t) > p.def.reach + 2) return;
    petHit(p, t, m.dmg, { big: true, sure: (p.turns ?? 0) >= 2, launch: 0.9 });  // adapted twice: nothing stops the blade
    shake(t.dimension, t.location, 0.4, 0.3);
  });
}
// Mahoraga's wheel turns (special, pose 3): adapted to a technique, it heals a little and strikes harder.
function mahoragaTurn(p) {
  if (!petOk(p)) return;
  const v = p.v;
  p.turns = (p.turns ?? 0) + 1;
  p.bonus = 1 + 0.2 * Math.min(p.turns, 4);
  const h = health(v);
  if (h) try { h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + h.effectiveMax * 0.08)); } catch (err) { /* ignore */ }
  const at = V.up(v.location, 55 * MAHORAGA_SIZE / 16);
  ring(v.dimension, at, 3.5, C.gold, 28, 0.5); fx(v.dimension, "flash", at, C.gold, 3, 0.2);
  sound(v.dimension, "random.anvil_use", at, 1.2, 0.6);
  if (now() >= p.busyUntil) {
    p.busyUntil = now() + 16; p.nextAt = Math.max(p.nextAt, now() + 18);
    setMove(p, false);
  }
  petTag(p);
}
// Round Deer: its reversed cursed energy (positive energy) closes its summoner's wounds — a soft glow every two
// seconds while he is hurt, a stronger burst now and then when he is in real danger — as long as it is near him. It
// heals noticeably, not endlessly (its time is short and it can be killed). Its positive energy also cancels a cursed
// technique now and then (deerNegate, from the hurt event).
const DEER = { every: 40, pulse: 0.016, low: 0.35, burst: 0.06, burstCd: 260, range: 10 };
function healGlow(o, ticks = 26) {
  const fxv = shikiFx(o.dimension, FXE.heal, o.location, undefined, ticks);
  every(1, ticks, () => { if (!alive(o)) { killVfx(fxv); return false; } fxMove(fxv, o.location); });
}
function deerHeal(p) {
  const o = p.owner, v = p.v;
  const h = health(o);
  if (!h || !alive(o) || V.dist(v.location, o.location) > DEER.range) return;
  const low = h.currentValue < h.effectiveMax * DEER.low && now() >= (p.moveCd.big ?? 0);
  if (h.currentValue >= h.effectiveMax && !low) return;
  const amt = h.effectiveMax * (low ? DEER.burst : DEER.pulse);
  if (low) { p.moveCd.big = now() + DEER.burstCd; const os = state(o); os.stunUntil = Math.min(os.stunUntil, now()); }
  try { h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + amt)); } catch (err) { /* ignore */ }
  healGlow(o, low ? 34 : 26);
  fx(o.dimension, "aura", o.location, C.heal, low ? 1.4 : 0.9, 0.6, { count: (low ? 16 : 6) * fxLevel(), speed: 1.2 });
  sound(o.dimension, low ? "beacon.power" : "random.orb", o.location, 0.5, low ? 1.4 : 0.8);
  const pose = low ? 3 : 1;
  p.busyUntil = now() + 14; creaturePose(v, pose); p.posed = pose;
  for (let k = 0; k <= 6; k++) fx(v.dimension, "orb", V.add(V.up(v.location, 1.4), V.mul(V.sub(V.up(o.location, 1), V.up(v.location, 1.4)), k / 6)), C.heal, 0.4, 0.4);
  later(14, () => { if (petOk(p) && p.posed === pose) { p.posed = 0; vset(v, "ab:pose", 0); } });
}
// Round Deer by Megumi's side: its positive energy cancels a cursed technique striking him — half of that blow is
// undone, at most once every 8 s. (Called from the hurt event: returns the damage multiplier.)
function deerNegate(v, src) {
  if (v.typeId !== "ab:megumi" || !src || !src.isValid || !isFighter(src)) return 1;
  const ss = state(src), s = state(v);
  if (!ss.curAb || now() - (ss.curAbAt ?? -99) > 40 || now() < (s.negateAt ?? 0)) return 1;
  const d = petsOf(v, CR.deer).find((p) => p.v.isValid && V.dist(p.v.location, v.location) < 8);
  if (!d) return 1;
  s.negateAt = now() + 160;
  system.run(() => {
    if (!v.isValid) return;
    ring(v.dimension, V.up(v.location, 1), 1.3, C.heal, 16, 0.3); ring(v.dimension, V.up(v.location, 0.4), 1.8, C.white, 14, 0.25);
    fx(v.dimension, "flash", V.up(v.location, 1), C.heal, 1.6, 0.15);
    sound(v.dimension, "beacon.deactivate", v.location, 0.5, 1.5);
    if (petOk(d) && now() >= d.busyUntil) { d.busyUntil = now() + 14; creaturePose(d.v, 1); d.posed = 1; later(14, () => { if (petOk(d) && d.posed === 1) { d.posed = 0; vset(d.v, "ab:pose", 0); } }); }
  });
  return 0.5;
}
// The companions' loop.
function petThink(p, tick) {
  const v = p.v, o = p.owner;
  if (!v.isValid) { PETS.delete(p.id); return; }
  if (!alive(o) || (p.team && teamOf(o) !== p.team) || tick >= p.until) { petGone(p); return; }
  if (p.def.scripted) return;  // a technique moves it
  vfxAlive.set(v.id, p.until + 40);
  if (inCountdown()) { setMove(p, false); return; }
  if (tick < p.busyUntil) return;  // in the middle of a move (a leap, a charge: the move flies it)
  if (p.def.healer && tick >= (p.healAt ?? 0)) { p.healAt = tick + DEER.every; deerHeal(p); if (tick < p.busyUntil) return; }
  if (p.type === CR.toad && tick >= (p.moveCd.rescue ?? 0) && hpPct(o) < 0.45) {  // the tongue pulls him to safety
    const foe = nearestEnemy(o, p.team, 3.5);
    if (foe && V.dist(v.location, o.location) < 9) { toadRescue(p, foe); return; }
  }
  if (!p.target || !alive(p.target) || (tick >= (p.retarget ?? 0))) { p.target = petPickTarget(p); p.retarget = tick + 10; }
  const t = p.target;
  const dOwner = V.dist(v.location, o.location);
  if (dOwner > 34) {  // lost far behind (its summoner dashed off): it steps out of his shadow again
    const at = V.add(o.location, V.mul(sideOf(o.getViewDirection()), 1.8));
    try { v.teleport(at); } catch (err) { /* ignore */ }
    fx(v.dimension, "orb_solid", V.up(at, 0.1), C.black, 1.2, 0.5);
    return;
  }
  if (t) p.seenFoe = tick;
  else if (tick - p.seenFoe > 100 && !hasFoeNear(o, p.team)) { petGone(p); return; }  // the fight is over
  if (t && !(p.def.guard && dOwner > 12)) {
    const d = petDist(v, t);
    p.sprint = p.def.track && d > 8 ? 1.6 : 1;   // the Divine Dogs close in fast on the scent
    if (p.def.runup && tick >= (p.moveCd[3] ?? 0)) {  // Piercing Ox: it backs off for a run-up, then waits for its charge
      if (d < p.def.runup - 1.5) { petWalk(p, V.add(t.location, V.mul(flatDir(t.location, v.location), p.def.runup)), 0.4); return; }
      if (tick < p.nextAt) { setMove(p, false); petFace(p, t.location); return; }
    }
    if (tick >= p.nextAt) {
      const m = petChoose(p, t, d);
      if (m) { petAct(p, t, m); return; }
    }
    // a guard (Toad, Round Deer) keeps by its summoner, on his enemy's side; the rest go for the enemy
    if (p.def.guard || p.def.healer) {
      const goal = V.add(o.location, V.mul(flatDir(o.location, t.location), p.def.guard ?? 2));
      petWalk(p, goal, 0.6, t.location);
    } else petWalk(p, t.location, Math.max(1.2, p.def.reach - 0.6), t.location);
    return;
  }
  // nobody to fight: at its summoner's side
  const side = V.add(o.location, V.mul(sideOf(flatDir(o.location, V.add(o.location, o.getViewDirection()))), p.side * 2.2));
  petWalk(p, side, 1.2, V.dist(v.location, side) > 1.6 ? undefined : V.add(o.location, o.getViewDirection()));
}
system.runInterval(() => {
  if (!PETS.size) return;
  const tick = now();
  for (const p of [...PETS.values()]) { try { petThink(p, tick); } catch (e) { warn("pet", e); } }
  if (tick % 20 === 0) for (const p of PETS.values()) if (p.v.isValid) petTag(p);
}, PET_STEP);
// A blow on a companion (from the hurt event, before it lands): never from its own side; the killing blow becomes
// its death (a burst of shadow) instead of the vanilla fall. Mahoraga adapts to whatever keeps hitting it.
function petHurt(ev, p, src, cause) {
  if (!p.team || p.gone) { ev.cancel = true; return; }
  if (src && src.isValid && (src.id === p.ownerId || teamOf(src) === p.team)) { ev.cancel = true; return; }
  if (cause === EntityDamageCause.fall) { ev.cancel = true; return; }
  if (p.type === CR.mahoraga && src && src.isValid) {
    const ss = isFighter(src) ? state(src) : undefined;
    const tech = ss && now() - (ss.curAbAt ?? -99) < 40 ? ss.curAb : "body";
    const key = src.id + ":" + tech;
    const a = (p.adapt ??= {})[key] ?? { hits: 0, n: 0, at: -99 };
    ev.damage *= [1, 0.55, 0.25, 0.08][Math.min(a.n, 3)];
    if (now() - a.at > 8) {
      a.hits++; a.at = now();
      if (a.hits >= 3 && a.n < 3) { a.hits = 0; a.n++; system.run(() => mahoragaTurn(p)); }
    }
    p.adapt[key] = a;
  }
  if (p.type === CR.mahoraga && now() >= p.busyUntil && ev.damage >= 4) {  // a hard blow rocks it (ab:pose 4: its hit reaction)
    p.busyUntil = now() + 10; p.nextAt = Math.max(p.nextAt, now() + 10);
    system.run(() => { if (petOk(p)) { setMove(p, false); creaturePose(p.v, 4); } });
    later(12, () => { if (petOk(p) && now() >= p.busyUntil) creaturePose(p.v, 0); });
  }
  const h = health(p.v);
  if (h && ev.damage >= h.currentValue) { ev.cancel = true; system.run(() => petGone(p, true)); return; }
  system.run(() => { if (petOk(p)) petTag(p); });
}
// A fighter being mauled by an enemy companion now and then turns on it (it mostly keeps fighting the summoner).
function petSwat(e, s, team, tick) {
  if (tick < (s.cd.swat ?? 0) || !PETS.size) return false;
  s.cd.swat = tick + 20;
  const foe = enemyOf(team);
  let best, bd = 3.6;
  for (const p of PETS.values()) {
    if (p.team !== foe || p.gone || !p.v.isValid || p.target?.id !== e.id) continue;
    const d = V.dist(p.v.location, e.location);
    if (d < bd) { bd = d; best = p; }
  }
  if (!best || Math.random() > 0.3) return false;
  s.cd.swat = tick + 50 + Math.floor(Math.random() * 40);
  const v = best.v;
  face(e, aim(v)); setPose(e, Math.random() < 0.5 ? 5 : 8);
  busy(s, 8);
  later(3, () => {
    if (!e.isValid || !v.isValid) return;
    deal(e, v, 22 * powerOf(e) / 100);
    fx(e.dimension, "flash", aim(v), HIT_COLOR[e.typeId] ?? C.white, 1.6, 0.15);
    burst(e.dimension, aim(v), C.white, 8, 3, 0.3, 0.35);
  });
  later(8, () => { if (e.isValid) setPose(e, 0); });
  return true;
}

// ------------------------------------------------------------------ constructs in the fighter's own model
// The Susanoo (Sasuke, Itachi, Madara, Kakashi), the Kurama avatar (Naruto in Kurama mode) and Gamabunta (young
// Naruto rides on its head) are built INTO their fighter's model (tools/constructs.py), like Luffy's Tankman belly:
// they draw exactly as the fighter does. A Susanoo belongs to its form; Kurama and Gamabunta are shown while
// ab:summon > 0 (CON.PRESENT idle, or one of their moves, CON.SWING .. CON.SPIN).
const CON = { SWING: 1, AIM: 2, LEAP: 3, BITE: 4, SWIPE: 5, SPIN: 6, PRESENT: 8 };
// the fighters that have the ab:summon property (tools/constructs.py, checked by the build)
const CONSTRUCT_FIGHTERS = new Set(["ab:itachi", "ab:kakashi", "ab:madara", "ab:naruto_adult", "ab:naruto_kid", "ab:naruto_teen", "ab:naruto_war", "ab:sasuke", "ab:sasuke_adult", "ab:sasuke_war"]);
function setSummon(e, v) { try { if (e.isValid && CONSTRUCT_FIGHTERS.has(e.typeId)) e.setProperty("ab:summon", v); } catch (err) { /* ignore */ } }
// A move of the construct (ab:summon = act) for `ticks`, then back to rest (idle while it is still shown).
function constructAct(e, act, ticks) {
  if (!e.isValid) return;
  const s = state(e);
  const tok = (s.conAct = (s.conAct ?? 0) + 1);
  setSummon(e, act);
  later(ticks, () => { if (e.isValid && s.conAct === tok) setSummon(e, now() < (s.conUntil ?? 0) ? CON.PRESENT : 0); });
}
// Kurama / Gamabunta called up for `ticks`, playing `acts` ([at, act, for]) on the way; gone in a puff of smoke.
function showConstruct(e, ticks, acts = [], col = C.white) {
  const s = state(e);
  const tok = (s.conShow = (s.conShow ?? 0) + 1);
  s.conUntil = now() + ticks;
  setSummon(e, CON.PRESENT);
  for (const [at, act, dur] of acts) later(at, () => { if (e.isValid && s.conShow === tok) constructAct(e, act, dur); });
  later(ticks, () => {
    if (!e.isValid || s.conShow !== tok) return;
    s.conAct = (s.conAct ?? 0) + 1;
    setSummon(e, 0);
    fx(e.dimension, "aura", V.up(e.location, 1), col, 2.4, 0.9, { count: 30 * fxLevel(), speed: 3 });
    burst(e.dimension, V.up(e.location, 2), col, 24, 5, 0.45, 0.6);
  });
}
// The Susanoo is built up in stages while its owner fights (tools/susanoo.py; the synced int property ab:sus):
// 0 none, 1 ribcage, 2 skeleton with one arm, 3 full skeleton, 4 armoured upper body, 5 complete armoured body,
// 6 Perfect Susanoo. Nobody has one at the start: once a Susanoo owner, in a form that has it, has lost SUS_START of
// his health, the ribcage appears; every blow it takes after that builds it further, one stage per chunk of damage
// (SUS_NEXT), up to the form's cap (SUS_CAP). It is armour: blows hit it (SUS_HP, its health so far, grows with every
// stage) instead of its owner. Broken, it shatters; its owner fights on foot and SUS_REFORM ticks later it starts
// again from the ribcage. From stage 4 on its owner floats in its chest, SUS_LIFT blocks over the ground.
const SUS_CAP = { "ab:itachi": [0, 0, 5], "ab:kakashi": [0, 0, 5], "ab:madara": [0, 6, 0], "ab:sasuke": [0, 0, 4], "ab:sasuke_adult": [0, 6], "ab:sasuke_war": [5, 6, 6] };
const SUS_LIFT = { "ab:itachi": [0, 0, 0, 0, 1.55, 5.62], "ab:kakashi": [0, 0, 0, 0, 1.55, 5.74], "ab:madara": [0, 0, 0, 0, 1.55, 6.1, 6.1], "ab:sasuke": [0, 0, 0, 0, 1.55], "ab:sasuke_adult": [0, 0, 0, 0, 1.5, 5.94, 5.94], "ab:sasuke_war": [0, 0, 0, 0, 1.55, 5.98, 5.98] };
const SUS_PERFECT = 6;
const SUS_START = 0.9;       // share of his health below which an owner's Susanoo starts to appear
const SUS_HP = [0, 30, 55, 85, 120, 160, 210];   // the Susanoo's health at each stage (total blows it takes before it breaks)
const SUS_NEXT = [0, 0, 22, 45, 72, 105, 145];    // damage it must have taken to grow to that stage (below the stage before's SUS_HP)
const SUS_TOUGH = { "ab:sasuke": 0.8, "ab:itachi": 0.25, "ab:kakashi": 0.25 };   // a younger / weaker owner's Susanoo is thinner
const SUS_STEP = 30;         // ticks at least between two stages
const SUS_REFORM = 600;      // ticks on foot after it shatters before the ribcage forms again
const SUS_COLOR = { "ab:sasuke": C.purple, "ab:sasuke_war": C.purple, "ab:sasuke_adult": C.purple, "ab:madara": C.blue, "ab:itachi": C.kaioken, "ab:kakashi": C.kameBlue };
const SUS_SAY = ["", "§5(a ribcage of chakra closes round him)", "§5(the skeleton rises — an arm reaches out)", "§5(the skeleton stands whole)",
  "§5§lSusanoo! §7— armour forms over the bones", "§5§lSusanoo! §7— a complete warrior of chakra", "§5§lPerfect Susanoo!"];
const BOSS_GROWTH = 1.6;  // a raid boss is drawn 1.6x bigger (BP ab:boss), its Susanoo with it
const susCap = (e) => SUS_CAP[e.typeId]?.[formOf(e)] ?? 0;
const susStage = (e) => (SUS_CAP[e.typeId] ? (state(e).susStage ?? 0) : 0);
const susLift = (e) => SUS_LIFT[e.typeId]?.[susStage(e)] ?? 0;
function setSus(e, n) { try { if (e.isValid && SUS_CAP[e.typeId] && e.getProperty("ab:sus") !== n) e.setProperty("ab:sus", n); } catch (err) { /* ignore */ } }
function groundUnder(dim, at) {
  try {
    const hit = dim.getBlockFromRay(V.up(at, 0.2), { x: 0, y: -1, z: 0 }, { maxDistance: 40, includeLiquidBlocks: true, includePassableBlocks: false });
    if (hit && hit.block) return hit.block.location.y + 1;
  } catch (err) { /* ignore */ }
  return undefined;
}
function holdAloft(e, s, height) {  // keep a fighter floating `height` blocks over the ground under him
  const g = groundUnder(e.dimension, e.location);
  if (g !== undefined) s.groundY = g;
  // he sinks only slowly between two holds (the loop runs every 5 ticks), so whatever stands round him stays put
  try { e.addEffect("slow_falling", 12, { amplifier: 0, showParticles: false }); } catch (err) { /* ignore */ }
  const y = (s.groundY ?? e.location.y) + height;
  if (Math.abs(e.location.y - y) <= 0.15) return;
  let rot;
  try { rot = e.getRotation(); } catch (err) { rot = undefined; }
  try { e.teleport({ x: e.location.x, y, z: e.location.z }, rot ? { keepVelocity: false, rotation: rot } : { keepVelocity: false }); } catch (err) { /* ignore */ }
}
// Gamabunta: Naruto stands on the top of its head, TOAD_RIDE blocks up (its size: TOAD_SIZE).
const TOAD_RIDE = 6.19;
const TOAD_SIZE = 3;
function updateConstruct(e, s) {
  if (now() < (s.rideUntil ?? 0)) { holdAloft(e, s, TOAD_RIDE); return; }
  if (!SUS_CAP[e.typeId]) return;
  const cap = susCap(e), st = s.susStage ?? 0;
  if (st > cap) {  // a form without it (Madara as the Ten-Tails' jinchuriki): it fades away
    s.susStage = 0; s.susAbs = 0;
    if (st > 0) fx(e.dimension, "aura", V.up(e.location, 1), SUS_COLOR[e.typeId], 2.2, 0.8, { count: 12 * fxLevel(), speed: 2 });
  } else if (st === 0 && cap > 0 && now() >= (s.susReformAt ?? 0)) {
    const h = health(e);
    if (h && (h.currentValue <= h.effectiveMax * SUS_START || s.susReformAt)) { s.susStage = 1; s.susAbs = 0; s.susReformAt = 0; s.susStepAt = now() + SUS_STEP; susGrown(e, 1); }
  }
  setSus(e, s.susStage ?? 0);
  const lift = susLift(e);
  if (lift > 0) holdAloft(e, s, lift * (e.hasTag("ab_boss") ? BOSS_GROWTH : 1));
}
// A blow on a fighter inside his Susanoo (called from the hurt event, before the damage lands): the Susanoo takes it,
// grows with it, and breaks once its health is spent. Returns the part of the blow that gets through to him.
function susAbsorb(v, s, dmg) {
  const st0 = s.susStage ?? 0;
  if (st0 <= 0 || dmg <= 0) return dmg;
  const tough = SUS_TOUGH[v.typeId] ?? 1, cap = Math.max(st0, susCap(v));
  s.susAbs = (s.susAbs ?? 0) + dmg / tough;
  let st = st0;
  // one stage at a time, each given a moment to form (SUS_STEP ticks), so it is seen to build up
  if (st < cap && s.susAbs >= SUS_NEXT[st + 1] && now() >= (s.susStepAt ?? 0)) { st++; s.susStepAt = now() + SUS_STEP; }
  let over = 0;
  if (s.susAbs >= SUS_HP[st]) {
    over = (s.susAbs - SUS_HP[st]) * tough;  // what the shell cannot hold reaches its owner
    if (st >= cap) {  // grown as far as it can: it shatters
      s.susStage = 0; s.susAbs = 0; s.susReformAt = now() + SUS_REFORM;
      system.run(() => shatterSusanoo(v, s, st));
      return over;
    }
    s.susAbs = SUS_HP[st];  // still growing: it cracks but holds, and grows again at the next blow
  }
  s.susStage = st;
  if (st !== st0) system.run(() => susGrown(v, st));
  else if (Math.random() < 0.5) system.run(() => { if (v.isValid) fx(v.dimension, "flash", V.up(v.location, 1.2), SUS_COLOR[v.typeId], 1.6, 0.15); });
  return over;
}
// A new stage materialises: a faint swirl of light round the new part, a soft hum for the first and the whole body.
function susGrown(e, n) {
  if (!e.isValid) return;
  setSus(e, n);
  const col = SUS_COLOR[e.typeId] ?? C.purple, lift = SUS_LIFT[e.typeId]?.[n] ?? 0;
  const at = V.up(e.location, n >= 4 ? 0.6 : 1.1);
  fx(e.dimension, "aura", at, col, n >= 5 ? 2.6 : 1.8, 0.8, { count: (n >= 5 ? 16 : 10) * fxLevel(), speed: 1.5 });
  if (n === 4 || n >= 5) ring(e.dimension, V.up(e.location, -lift + 0.3), n >= 5 ? 4 : 2.6, col, 12, 0.25);
  if (n === 1 || n === 5) sound(e.dimension, "mob.wither.spawn", e.location, 0.35, 1.5);
  if (n >= 4) announce(e, SUS_SAY[n]);
}
function shatterSusanoo(e, s, st) {
  if (!e.isValid) return;
  s.conAct = (s.conAct ?? 0) + 1;  // a Susanoo move still pending must not play on
  setSus(e, 0);
  setSummon(e, 0);
  const col = SUS_COLOR[e.typeId] ?? C.purple, at = V.up(e.location, 1), lift = SUS_LIFT[e.typeId]?.[st] ?? 0;
  const step = Math.max(1.2, (lift + 2) / 4);
  for (let i = 0; i < 4; i++) burst(e.dimension, V.add(at, { x: 0, y: -i * step, z: 0 }), col, st >= 4 ? 18 : 10, 3 + i, 0.5, 0.7);
  sound(e.dimension, "random.glass", at, 1.0, 0.6);
  sound(e.dimension, "random.explode", at, st >= 4 ? 0.8 : 0.5, 0.8);
  shake(e.dimension, at, st >= 4 ? 0.4 : 0.2, 0.6);
  announce(e, "§5The Susanoo shatters!");
}
const susanooPose = (e, act, ticks) => { if (susStage(e) >= 2) constructAct(e, act, ticks); };
const kuramaAvatar = (e) => (e.typeId === "ab:naruto_war" && formOf(e) >= 1) || (e.typeId === "ab:naruto_adult" && formOf(e) === 2);
function shake(dim, loc, power = 0.25, secs = 0.3) {
  try { dim.runCommand(`camerashake add @a[x=${Math.floor(loc.x)},y=${Math.floor(loc.y)},z=${Math.floor(loc.z)},r=14] ${power} ${secs} positional`); } catch (e) { /* ignore */ }
}

// ------------------------------------------------------------------ effects
const VFX_SCALE = 1.3;  // every technique drawn bigger and clearer
// ...but never so big that it walls off the camera: the glowing, camera-facing particles are capped (blocks, before
// VFX_SCALE). Flat ground rings may stay wide; a white star or orb the size of a house hides the whole fight.
const FX_MAX = { flash: 3.2, orb: 2.2, orb_solid: 2.4, shock_v: 4, burst: 0.6, aura: 1.6, streak: 2.6, shock: 16 };
// Energy auras (every "aura" cloud: the body aura, power-ups, charging, transformations) are drawn thin: about a third
// of the particles, and the particle itself is small and faint (RP/particles/aura.json), so the fighter is always
// clearly visible inside it - how it moves, how it strikes.
const AURA_THIN = 0.35;
// Particle budget (phones): at most FX_CAP emitters a tick (half on low effects). The big readable accents (flashes,
// shock rings) are kept first; once several techniques pile up the small decorative particles are thinned, and when
// the load stays high for a while (a team war) every emitter sheds part of its particles. The look of a single duel
// is untouched: its average load sits well under the budget.
const FX_KEY = new Set(["flash", "shock", "shock_v"]);
const FX_CAP = 56;
let fxTickAt = -1, fxN = 0, fxLoad = 0, fxThin = 1;
function fxBudget(kind) {
  const t = system.currentTick;
  if (t !== fxTickAt) {
    const dt = fxTickAt < 0 ? 1 : t - fxTickAt;
    fxLoad = (fxLoad * 0.92 + fxN * 0.08) * Math.pow(0.92, Math.min(60, Math.max(0, dt - 1)));  // emitters a tick, ~1 s memory
    fxTickAt = t; fxN = 0;
    const lvl = fxLevel();
    fxThin = clamp((FX_CAP * 0.45 * lvl) / Math.max(1, fxLoad), lvl < 1 ? 0.3 : 0.4, 1);
  }
  const cap = FX_CAP * (fxLevel() < 1 ? 0.5 : 1);
  if (++fxN > cap * 1.4) return 0;
  const key = FX_KEY.has(kind);
  if (fxN > cap && !key) return 0;
  if (key) return 1;
  if (fxN > cap * 0.6 && (fxN & 1)) return 0;  // a burst of many emitters in one tick: every other small one
  return fxThin;
}
function fx(dim, kind, loc, color, size, life, extra) {
  const keep = fxBudget(kind);
  if (keep <= 0) return;
  let count = extra?.count ?? 1;
  if (kind === "aura" && count > 1) count = Math.max(1, Math.round(count * AURA_THIN));
  if (keep < 1) {
    if (count > 1.5) count = Math.max(1, Math.round(count * keep));  // a cloud of particles: fewer of them
    else if (Math.random() > keep) return;                         // a single orb: drop some of them
  }
  try {
    const m = new MolangVariableMap();
    m.setColorRGB("variable.color", color);
    m.setFloat("variable.size", Math.min(size, FX_MAX[kind] ?? size) * VFX_SCALE);
    m.setFloat("variable.life", life);
    m.setFloat("variable.count", count);
    m.setFloat("variable.speed", extra?.speed ?? 0);
    m.setFloat("variable.radius", extra?.radius ?? 0);
    dim.spawnParticle(`ab:${kind}`, loc, m);
  } catch (e) { /* chunk not loaded or particle missing */ }
}
// Alpha-blended smoke: unlike the glowing (additive) effects, dark colours such as black actually show.
function smoke(dim, loc, color, size, life, count, alpha = 0.85, radius = 0, speed = 0.6) {
  const keep = fxBudget("smoke");
  if (keep <= 0) return;
  count *= keep;
  try {
    const m = new MolangVariableMap();
    m.setColorRGB("variable.color", color);
    // smoke must never wall off the view of the fight: small puffs, see-through, few of them
    m.setFloat("variable.size", Math.min(size, 0.8) * 0.5 * VFX_SCALE); m.setFloat("variable.life", Math.min(life, 1.0));
    m.setFloat("variable.count", Math.max(1, Math.ceil(count * 0.4))); m.setFloat("variable.speed", speed);
    m.setFloat("variable.radius", radius); m.setFloat("variable.alpha", Math.min(alpha, 0.85) * 0.45);
    dim.spawnParticle("ab:smoke", loc, m);
  } catch (e) { /* ignore */ }
}
// Our own effect names mapped onto Minecraft's recorded sounds (natural, not synthetic), and every sound played
// quieter than before so fights never get loud.
const SOUND_MAP = {
  "ab.impact": ["mob.irongolem.hit", 0.8], "ab.whoosh": ["mob.phantom.swoop", 1.4], "ab.boom": ["random.explode", 0.7],
  "ab.domain": ["block.end_portal.spawn", 0.8], "ab.blackflash": ["ambient.weather.lightning.impact", 1.5],
};
const SOUND_GAIN = 0.55;
function sound(dim, id, loc, volume = 1, pitch = 1) {
  const m = SOUND_MAP[id];
  if (m) { id = m[0]; pitch *= m[1]; volume *= 0.8; }
  try { dim.playSound(id, loc, { volume: Math.min(1, volume * SOUND_GAIN), pitch: Math.max(0.5, Math.min(2, pitch)) }); } catch (e) { /* ignore */ }
}
function burst(dim, loc, color, count, speed, size = 0.35, life = 0.6) {
  fx(dim, "burst", loc, color, size, life, { count: Math.ceil(count * fxLevel()), speed, radius: 0.2 });
}
function implode(dim, loc, color, radius, count) {
  fx(dim, "burst", loc, color, 0.3, 0.5, { count: Math.ceil(count * fxLevel()), speed: -radius * 2, radius });
}
function ring(dim, center, radius, color, points = 16, size = 0.3) {
  const n = Math.ceil(points * fxLevel());
  for (let i = 0; i < n; i++) {
    const a = (i / n) * Math.PI * 2;
    fx(dim, "orb", { x: center.x + Math.cos(a) * radius, y: center.y, z: center.z + Math.sin(a) * radius }, color, size, 0.5);
  }
}
function sphereFx(dim, center, radius, color, points, size, kind = "orb", life = 0.4) {
  const n = Math.ceil(points * fxLevel());
  for (let i = 0; i < n; i++) fx(dim, kind, V.add(center, V.mul(V.randSphere(), radius)), color, size, life);
}

// ------------------------------------------------------------------ entity helpers
function alive(e) {
  try {
    if (!e || !e.isValid) return false;
    const h = e.getComponent("minecraft:health");
    return !h || h.currentValue > 0;
  } catch (e2) { return false; }
}
function health(e) {
  try { return e.getComponent("minecraft:health"); } catch (e2) { return undefined; }
}
function hpPct(e) {
  const h = health(e);
  return h ? h.currentValue / h.effectiveMax : 1;
}
function teamOf(e) {
  try {
    if (e.hasTag(RED)) return RED;
    if (e.hasTag(BLUE)) return BLUE;
    if (PETS.has(e.id)) return PETS.get(e.id).team;  // a companion: its summoner's side
  } catch (e2) { /* invalid */ }
  return undefined;
}
const enemyOf = (team) => (team === RED ? BLUE : RED);
const isFighter = (e) => !!FIGHTERS[e.typeId];
function aim(e) { return V.up(e.location, 1.0); }
function face(e, loc) {
  try { e.teleport(e.location, { facingLocation: loc }); } catch (e2) { /* ignore */ }
}
// Pose numbers (ab:pose -> animation, see tools/build.py): 1 beam release, 2 beam charge, 3 arms raised, 4 aim,
// 5-12 strikes (jab_r, jab_l, kick, roundhouse, uppercut, axe kick, rush, left roundhouse), 13-36 special poses,
// 37 two-handed cleave, 38 thrust, 39 prayer, 40 tail strike, 41 palm, 42 beam firing, 43 rising cut,
// 44 sword flurry, 45 horizontal sweep, 46 palm on the ground.
const POSE = { CLEAVE: 37, THRUST: 38, PRAYER: 39, TAIL: 40, PALM: 41, BEAM_FIRE: 42, RISING: 43, BLADE_RUSH: 44, SWEEP: 45, GROUND: 46, CUT: 19 };
// signature techniques, guard and knockback (combat_anims.SIG_POSES, poses 47..77)
Object.assign(POSE, { FF_FIRE: 47, GALICK: 48, GALICK_FIRE: 49, BIGBANG: 50, HURL: 51, MASENKO: 52, HURL_ONE: 53, PURPLE_SPLIT: 54,
  PURPLE_JOIN: 55, SHRINE: 56, FLICK_R: 57, FLICK_L: 58, SHINRA: 59, BIG_SLASH: 60, LEAP_CLEAVE: 61, VSPIN: 62, HAKAI: 63, WINDUP: 64,
  HAYMAKER: 65, VOLLEY: 66, FINGER: 67, FIRE_BREATH: 68, CHIDORI: 69, CHIDORI_THRUST: 70, ONIGIRI: 71, BLAZE: 72, THUMB: 73, MASK: 74,
  BLOCK: 75, GUARD_BREAK: 76, KNOCKED: 77, RASENGAN: 36, SEAL: 35, HANDSIGN: 21, POWERUP: 22, FINGER_UP: 23, VOID: 26, RAISE: 3 });
// How a generic pose reads on a fighter's own body: Kaido's "uppercut" is his kanabo coming down,
// Meruem's is his tail, Mahito's aim is a hand laid on the soul.
const POSE_STYLE = {
  "ab:kaido": { 9: POSE.CLEAVE },
  "ab:meruem": { 9: POSE.TAIL },
  "ab:mahito": { 4: POSE.PALM },
};
// strikes and blocks: set for a blow, never held (see the stale-pose check in updateFighter)
const MELEE_POSES = new Set([5, 6, 7, 8, 9, 10, 11, 12, 19, 28, 33, 37, 38, 40, 41, 43, 44, 45, 57, 58, 60, 61, 62, 65, 70, 71, 75, 76]);
function setPose(e, pose) {
  // a technique's own "back to guard" timer must not drop the arms in the middle of a clash it got locked into
  // (the fighter stood there, arms down, while the beams pushed): the clash puts the pose back itself when it ends
  if (!e.isValid || (pose === 0 && inClash(e))) return;  // a "back to guard" timer can outlive a fighter that died
  const sty = POSE_STYLE[e.typeId];  // a table, or a function of (fighter, pose) for a style that changes with the form
  try { e.setProperty("ab:pose", (typeof sty === "function" ? sty(e, pose) : sty?.[pose]) ?? pose); } catch (e2) { /* ignore */ }
  const st = states.get(e.id); if (st) { st.pose = pose; st.poseAt = now(); }
}
function formOf(e) {
  try { return e.getProperty("ab:form") ?? 0; } catch (e2) { return 0; }
}
function handPos(e, target) {
  const head = e.getHeadLocation();
  const dir = V.norm(V.sub(aim(target), head));
  return { pos: V.add(V.add(head, V.mul(dir, 0.9)), { x: 0, y: -0.45, z: 0 }), dir };
}
function sideOf(dir) { return V.norm({ x: -dir.z, y: 0, z: dir.x }); }
function slow(e, ticks, amp = 4) {
  try { e.addEffect("slowness", Math.max(1, ticks), { amplifier: amp, showParticles: false }); } catch (e2) { /* ignore */ }
  const st = states.get(e.id);  // remembered so the brain can tell a fighter rooted to the spot (see the stall check)
  if (st && amp >= 6) st.rootedUntil = Math.max(st.rootedUntil ?? 0, now() + ticks);
}
function unroot(e, s) {  // lets a fighter move again at once (a technique that was cut short)
  s.rootedUntil = 0;
  try { e.removeEffect("slowness"); } catch (e2) { /* ignore */ }
}
function nearbyPlayers(dim, loc, r = 64) {
  try { return dim.getPlayers({ location: loc, maxDistance: r }); } catch (e) { return []; }
}
// Face expression shown by the render controller: 0 normal (blinks on its own), 1 shout, 2 pain.
function setExpr(e, v, ticks) {
  if (!e || !e.isValid || !FIGHTERS[e.typeId]) return;
  const s = state(e);
  s.exprUntil = now() + ticks;
  if (s.expr !== v) {
    s.expr = v;
    try { e.setProperty("ab:expr", v); } catch (e2) { /* ignore */ }
  }
}
function announce(e, text) {  // the fighter shouts (face only) — no text is ever shown on screen
  void text;
  setExpr(e, 1, 30);
}
function prettyType(id) {
  return id.replace(/^.*:/, "").split("_").map((w) => w[0].toUpperCase() + w.slice(1)).join(" ");
}

function nearestEnemy(e, team, range) {
  let best, bestD = range;
  let list = [];
  try { list = e.dimension.getEntities({ location: e.location, maxDistance: range, tags: [enemyOf(team)] }); } catch (err) { return undefined; }
  for (const o of list) {
    if (o.id === e.id || !alive(o)) continue;
    const d = V.dist(o.location, e.location);
    if (d < bestD) { bestD = d; best = o; }
  }
  return best;
}

// Who can be hit by an ability from `src`: enemies, and un-teamed mobs caught in the blast.
// Players are only hit when they joined a team. Allies are never hit.
function canHit(src, srcTeam, o) {
  if (!o.isValid || o.id === src.id || (IGNORE_TYPES.has(o.typeId) && !isPet(o))) return false;
  const t = teamOf(o);
  if (t && t === srcTeam) return false;
  if (o.typeId === "minecraft:player" && !t) return false;
  return alive(o);
}

// ------------------------------------------------------------------ fighter state
const states = new Map();
function state(e) {
  let s = states.get(e.id);
  if (!s) {
    const def = FIGHTERS[e.typeId];
    s = {
      energy: def ? def.energy : 0, cd: {}, busyUntil: 0, stunUntil: 0, burnoutUntil: 0,
      infinityBrokenUntil: 0, kaiokenUntil: 0, ego: 0, transformUntil: 0, nextTransform: 0, combatSince: 0, lastCombat: 0, meleeCd: 0,
    };
    states.set(e.id, s);
    if (def) {
      // A fighter met for the first time since the script (re)started. The timers that end a clone's life and reset a
      // pose or a face live only in memory, so after a reload: a shadow clone poofs at once (a fresh clone gets its
      // real lifetime right after this), and a pose/expression saved mid-move goes back to the guard.
      try { if (e.hasTag?.("ab_clone")) s.cloneUntil = now(); } catch (err) { /* ignore */ }
      if (e.isValid) try { e.setProperty("ab:pose", 0); e.setProperty("ab:expr", 0); } catch (err) { /* ignore */ }
      setSummon(e, 0);  // a Kurama / Gamabunta left shown (or a Susanoo move left playing) when the timer was lost
    }
  }
  return s;
}

// A fighter's full potential: the last form at full ego/rage. Two fighters with close potential are near-equals,
// whatever forms they happen to be in at the moment.
const potentialCache = new Map();
function potentialOf(e) {
  const def = FIGHTERS[e.typeId];
  if (!def) return powerOf(e);
  let p = potentialCache.get(e.typeId);
  if (p === undefined) {
    p = Math.max(...def.forms.map((f) => f.power)) * (def.ego ? 1 + (def.egoMax ?? 0.1) : 1);
    potentialCache.set(e.typeId, p);
  }
  return p;
}
function powerOf(e) {
  const def = FIGHTERS[e.typeId];
  if (def) {
    const s = state(e);
    const f = def.forms[clamp(formOf(e), 0, def.forms.length - 1)];
    let p = f.power;
    if (s.kaiokenUntil > now()) p *= 1.5;
    p *= 1 + s.ego;
    return p;
  }
  const h = health(e);
  return h ? Math.max(5, Math.sqrt(h.effectiveMax) * 3) : 5;
}

// ------------------------------------------------------------------ damage
// cause "override" is used for sure-hit damage (Domain Expansion) that Infinity and dodging cannot stop.
function deal(src, v, amount, sureHit = false) {
  if (!alive(v) || amount <= 0) return;
  try {
    const opts = { cause: sureHit ? EntityDamageCause.override : EntityDamageCause.magic };
    if (src && src.isValid) opts.damagingEntity = src;
    v.applyDamage(amount, opts);
  } catch (e) { warn("deal", e); }
}
function hitArea(src, center, radius, dmg, hitSet, opt = {}) {
  const team = teamOf(src);
  let list = [];
  try { list = src.dimension.getEntities({ location: center, maxDistance: radius }); } catch (e) { return 0; }
  let n = 0;
  for (const o of list) {
    if (hitSet && hitSet.has(o.id)) continue;
    if (!canHit(src, team, o)) continue;
    hitSet?.add(o.id);
    deal(src, o, dmg, opt.sureHit);
    if (opt.knock) {
      const d = V.norm(V.sub(o.location, center));
      try { o.applyKnockback({ x: d.x * opt.knock, z: d.z * opt.knock }, lowLift(opt.lift ?? 0.4)); } catch (e) { /* ignore */ }
    }
    n++;
  }
  return n;
}
// Everyone within `radius` of the segment a-b (a beam's new stretch), knocked away from the nearest point on it.
function hitSegment(src, a, b, radius, dmg, hitSet, opt = {}) {
  const ab = V.sub(b, a), L2 = ab.x * ab.x + ab.y * ab.y + ab.z * ab.z;
  const mid = V.add(a, V.mul(ab, 0.5));
  const team = teamOf(src);
  let list = [];
  try { list = src.dimension.getEntities({ location: mid, maxDistance: Math.sqrt(L2) / 2 + radius + 1 }); } catch (e) { return 0; }
  let n = 0;
  for (const o of list) {
    if (hitSet && hitSet.has(o.id)) continue;
    if (!canHit(src, team, o)) continue;
    const ol = o.location;
    const k = L2 > 0 ? clamp(((ol.x - a.x) * ab.x + (ol.y - a.y) * ab.y + (ol.z - a.z) * ab.z) / L2, 0, 1) : 0;
    const near = V.add(a, V.mul(ab, k));
    if (V.dist(ol, near) > radius) continue;
    hitSet?.add(o.id);
    deal(src, o, dmg, opt.sureHit);
    if (opt.knock) {
      const d = V.norm(V.sub(ol, near));
      try { o.applyKnockback({ x: d.x * opt.knock, z: d.z * opt.knock }, lowLift(opt.lift ?? 0.4)); } catch (e) { /* ignore */ }
    }
    n++;
  }
  return n;
}
// The arena does not fall apart: inside it, blows CRACK the floor, wall and stands instead of digging them out.
let ARENA_AT = undefined;
function arenaAt() {
  if (ARENA_AT === undefined) { try { ARENA_AT = JSON.parse(world.getDynamicProperty("ab:arena") ?? "null"); } catch (e) { ARENA_AT = null; } }
  return ARENA_AT;
}
const CRACKED = {
  "minecraft:polished_andesite": "minecraft:cracked_stone_bricks", "minecraft:smooth_stone": "minecraft:cracked_stone_bricks",
  "minecraft:stone_bricks": "minecraft:cracked_stone_bricks", "minecraft:chiseled_stone_bricks": "minecraft:cracked_stone_bricks",
  "minecraft:deepslate_tiles": "minecraft:cracked_deepslate_tiles", "minecraft:polished_deepslate": "minecraft:cracked_deepslate_tiles",
  "minecraft:polished_blackstone": "minecraft:cracked_polished_blackstone_bricks", "minecraft:polished_blackstone_bricks": "minecraft:cracked_polished_blackstone_bricks",
};
function inArena(dim, x, y, z) {
  const a = arenaAt();
  if (!a || a.dim !== dim.id) return false;
  return Math.hypot(x + 0.5 - a.x, z + 0.5 - a.z) <= ARENA.OUT + 1 && y >= a.y - 6 && y <= a.y + 14;
}
// `power` is the attacker's power: inside the arena only the biggest blows of very strong fighters blow blocks out
// (a crater, see arenaBreakCore); every other blow only cracks them. Both heal after the fight.
function carve(dim, center, r, budget = 160, power = 0) {
  if (!griefing() || r <= 0) return;
  if (r >= 1.5 && Math.random() < 0.4) rubble(dim, center, Math.round(4 + r * 3), 5 + r);
  const R = Math.ceil(r), r2 = r * r;
  const core = arenaBreakCore(r, power), core2 = core * core;
  let n = 0, broke = 0;
  for (let x = -R; x <= R && n < budget; x++) for (let y = -R; y <= R && n < budget; y++) for (let z = -R; z <= R && n < budget; z++) {
    const d2 = x * x + y * y + z * z;
    if (d2 > r2) continue;
    try {
      const b = dim.getBlock({ x: Math.floor(center.x + x), y: Math.floor(center.y + y), z: Math.floor(center.z + z) });
      if (!b || b.isAir || b.isLiquid || UNBREAKABLE.has(b.typeId) || DOME_BLOCKS.has(b.typeId)) continue;
      if (b.getComponent("minecraft:inventory")) continue;  // never break chests and other containers
      if (inArena(dim, b.location.x, b.location.y, b.location.z)) {  // the arena mostly cracks (and heals after the fight)
        if (core > 0 && d2 <= core2 && arenaBreakOk(dim, b)) {  // the heart of a huge blast: the block is blown out
          if (scar(dim, b)) { b.setType("minecraft:air"); broke++; }
          n++;
          continue;
        }
        const cr = CRACKED[b.typeId];
        if (cr && Math.random() < 0.6 && scar(dim, b, cr)) { b.setType(cr); n++; }
        continue;
      }
      if (!scar(dim, b)) { n = budget; continue; }  // the memory is full: nothing more is broken until the ground heals
      b.setType("minecraft:air");
      n++;
    } catch (e) { /* unloaded */ }
  }
  if (broke) craterFx(dim, center, core, broke);
}
// ------------------------------------------------------------------ arena memory (Jujutsu Craft mob-battle style)
// Fights tear the ground apart (trenches, craters, cut lines); every broken block is remembered and the arena
// rebuilds itself block by block once the fighting has stopped (or right after a team wins). /scriptevent ab:regen off
const SCARS = [];
let lastScar = 0;
const regenOn = () => setting("ab:regen", true);
const SCAR_MAX = 30000;
// Remembers a block about to be broken or cracked. Returns false when the memory is full: the caller then leaves the
// block alone, so no block is ever destroyed without being remembered.
function scar(dim, b, cur = "minecraft:air") {  // cur: what the block is turned into (air, or its cracked form)
  if (SCARS.length >= SCAR_MAX) return false;
  SCARS.push({ dim, loc: { x: b.location.x, y: b.location.y, z: b.location.z }, perm: b.permutation, cur });
  lastScar = now(); scarsDirty = true;
  return true;
}
// The memory also survives closing the world: every few seconds (when it changed) it is written to world dynamic
// properties (a table of the distinct blocks + "x,y,z,block,cur" entries, split over several keys), and read back
// when the script starts, so the ground still heals after a reload.
let scarsDirty = false;
const SCAR_KEY = "ab:scars", SCAR_CHUNK = 30000;
function saveScars() {
  scarsDirty = false;
  const blocks = [], index = new Map(), rows = [];
  const idOf = (key, val) => { if (!index.has(key)) { index.set(key, blocks.length); blocks.push(val); } return index.get(key); };
  for (const sc of SCARS) {
    try {
      const st = sc.perm.getAllStates();
      const pi = idOf(sc.perm.type.id + JSON.stringify(st), [sc.perm.type.id, st]);
      const ci = idOf(sc.cur, [sc.cur, {}]);
      rows.push(`${sc.dim.id}|${sc.loc.x}|${sc.loc.y}|${sc.loc.z}|${pi}|${ci}`);
    } catch (e) { /* a block without a permutation (never in game): skip */ }
  }
  const text = JSON.stringify({ blocks, rows: rows.join(";") });
  const n = Math.ceil(text.length / SCAR_CHUNK);
  try {
    const old = world.getDynamicProperty(SCAR_KEY + "_n") ?? 0;
    for (let i = 0; i < n; i++) world.setDynamicProperty(`${SCAR_KEY}_${i}`, text.slice(i * SCAR_CHUNK, (i + 1) * SCAR_CHUNK));
    for (let i = n; i < old; i++) world.setDynamicProperty(`${SCAR_KEY}_${i}`, undefined);
    world.setDynamicProperty(SCAR_KEY + "_n", rows.length ? n : 0);
  } catch (e) { warn("scars save", e); }
}
function loadScars() {
  try {
    const n = world.getDynamicProperty(SCAR_KEY + "_n") ?? 0;
    if (!n) return;
    let text = "";
    for (let i = 0; i < n; i++) text += world.getDynamicProperty(`${SCAR_KEY}_${i}`) ?? "";
    const { blocks, rows } = JSON.parse(text);
    const perms = blocks.map(([id, st]) => { try { return BlockPermutation.resolve(id, st); } catch (e) { return undefined; } });
    for (const r of rows ? rows.split(";") : []) {
      const [d, x, y, z, pi, ci] = r.split("|");
      const perm = perms[+pi], dim = world.getDimension(d);
      if (perm && dim && SCARS.length < SCAR_MAX) SCARS.push({ dim, loc: { x: +x, y: +y, z: +z }, perm, cur: blocks[+ci]?.[0] ?? "minecraft:air" });
    }
  } catch (e) { warn("scars load", e); }
}
system.run(loadScars);
system.runInterval(() => { if (scarsDirty || (!SCARS.length && (world.getDynamicProperty(SCAR_KEY + "_n") ?? 0))) saveScars(); }, 100);
function healArenaSoon(ticks = 60) { lastScar = Math.min(lastScar, now() - 600 + ticks); }
system.runInterval(() => {
  if (!SCARS.length || !regenOn()) return;
  if (now() - lastScar < 600) return;  // only once the ground has been left alone for 30 s (or a team has won)
  // one entity query per tick around the blocks being restored (not one per block)
  let near = null, nearAt = null, nearDim = null;
  const blocked = (dim, c) => {
    if (!near || nearDim !== dim || V.dist(nearAt, c) > 20) {
      nearDim = dim; nearAt = c;
      try { near = dim.getEntities({ location: c, maxDistance: 22 }).filter((o) => !IGNORE_TYPES.has(o.typeId)); } catch (e) { near = []; }
    }
    return near.some((o) => { try { return o.isValid && V.dist(o.location, c) <= 1.2; } catch (e) { return false; } });
  };
  const deferred = [];
  for (let k = 0; k < 48 && SCARS.length; k++) {
    const sc = SCARS.pop();
    try {
      const b = sc.dim.getBlock(sc.loc);
      if (!b || !(b.isAir || b.typeId === sc.cur)) continue;  // something else is there now: leave it (a cracked block heals too)
      const c = { x: sc.loc.x + 0.5, y: sc.loc.y + 0.5, z: sc.loc.z + 0.5 };
      if (blocked(sc.dim, c)) { deferred.push(sc); continue; }
      b.setPermutation(sc.perm);
      if (k % 6 === 0) fx(sc.dim, "aura", c, DUST, 0.6, 0.5, { count: 3, speed: 1 });
    } catch (e) { /* chunk unloaded: drop it */ }
  }
  if (deferred.length) SCARS.unshift(...deferred);  // someone stands there: try again later
  scarsDirty = true;
}, 1);
// A trench torn along the ground under a fighter sliding back from a hit.
function groundTear(dim, loc, r = 1.1) {
  const g = { x: loc.x, y: Math.floor(loc.y) - 0.5, z: loc.z };
  if (!solidAt(dim, g)) return;
  rubble(dim, g, Math.round(5 + r * 6), 4 + r * 2.5);
  if (r >= 2.2) sound(dim, "ab.boom", g, 1.5, 0.9 + Math.random() * 0.2);
  carve(dim, g, r, 14);
}
// Chunks of the ground thrown up and bouncing back down — textured with the block that broke.
function rubble(dim, loc, count, speed) {
  let earthy = false;
  try { const b = dim.getBlock({ x: Math.floor(loc.x), y: Math.floor(loc.y), z: Math.floor(loc.z) }); earthy = !!b && /dirt|grass|mud|podzol|mycelium|farmland|sand|gravel/.test(b.typeId); } catch (e) { /* ignore */ }
  const tone = earthy ? { red: 0.95, green: 0.9, blue: 0.85 } : { red: 0.9, green: 0.9, blue: 0.9 };
  fx(dim, earthy ? "rubble_dirt" : "rubble", V.up(loc, 0.6), tone, 0.32, 1.6, { count: Math.ceil(count * fxLevel()), speed, radius: 0.5 });
}

// ------------------------------------------------------------------ domain barrier (a real dome of blocks)
// Like Jujutsu Craft: the barrier closes from the ground up into a full dome that traps both fighters, then
// shatters when the domain ends or loses a clash. Only air is ever replaced, and it all turns back to air.
const DOME_BLOCKS = new Set(["minecraft:black_concrete", "minecraft:sea_lantern", "minecraft:obsidian", "minecraft:crying_obsidian",
  "minecraft:white_concrete", "minecraft:pearlescent_froglight", "minecraft:polished_blackstone", "minecraft:polished_blackstone_bricks",
  "minecraft:red_nether_brick", "minecraft:nether_wart_block", "minecraft:bone_block"]);
const DOMES = new Map();
function buildDome(e, center, R, shell, star, ticks) {
  const dim = e.dimension;
  const cells = [];
  const Ri = Math.ceil(R + 0.5);
  for (let x = -Ri; x <= Ri; x++) for (let y = -Ri; y <= Ri; y++) for (let z = -Ri; z <= Ri; z++) {
    const d = Math.sqrt(x * x + y * y + z * z);
    if (d >= R - 0.5 && d < R + 0.5) cells.push({ x: Math.floor(center.x) + x, y: Math.floor(center.y) + y, z: Math.floor(center.z) + z });
  }
  cells.sort((a, b) => a.y - b.y);  // it rises from the ground and seals at the top
  const rec = { dim, placed: [], open: true };
  breakDome(e.id, false);
  sound(dim, "ab.domain", center, 3, 1);
  DOMES.set(e.id, rec);
  const slices = 10, per = Math.ceil(cells.length / slices);
  let bodies = [];
  try { bodies = dim.getEntities({ location: center, maxDistance: R + 3 }).filter((o) => !IGNORE_TYPES.has(o.typeId)).map((o) => o.location); } catch (err) { /* ignore */ }
  every(1, slices, (i) => {
    if (!rec.open) return false;
    for (const c of cells.slice(i * per, (i + 1) * per)) {
      if (bodies.some((p) => Math.abs(p.x - c.x - 0.5) < 1.4 && Math.abs(p.z - c.z - 0.5) < 1.4 && c.y >= p.y - 1 && c.y <= p.y + 2.5)) continue;
      try {
        const b = dim.getBlock(c);
        if (!b || !b.isAir) continue;
        const t = Math.random() < 0.07 ? star : shell;
        b.setType(t); rec.placed.push({ c, t });
      } catch (err) { /* unloaded */ }
    }
    if (i === slices - 1) {
      sound(dim, "random.door_close", center, 2, 0.4); sound(dim, "block.end_portal.spawn", center, 1, 0.8);
      screenFade(dim, center, R + 10, 0.05, 0.25, 0.45, [0, 0, 0]);
      shake(dim, center, 0.5, 0.5);
    }
  });
  later(ticks, () => breakDome(e.id, true));
}
// A domain drawn by one effect entity (tools/domains.py: ab:domain_void, ab:domain_shrine) instead of blocks. It grows
// out of the caster's hand sign, stays DOMAIN_FX_TICKS (40 s), and when it ends or is broken it falls apart (ab:dphase 1:
// the void shatters like glass, the shrine sinks away) and is removed. Purely visual: the gameplay stays in its loop.
const DOMAIN_FX_TICKS = 800;  // 40 s
function domainFx(e, type, key, yaw) {
  const dim = e.dimension;
  breakDome(key, false);
  let v;
  try { v = dim.spawnEntity(type, { x: e.location.x, y: Math.floor(e.location.y + 0.01), z: e.location.z }); } catch (err) { warn("domain", err); return undefined; }
  if (yaw !== undefined) try { v.setRotation({ x: 0, y: yaw }); } catch (err) { /* ignore */ }
  vfxAlive.set(v.id, now() + DOMAIN_FX_TICKS + 60);
  const rec = { dim, placed: [], open: true, fx: v };
  DOMES.set(key, rec);
  sound(dim, "ab.domain", e.location, 3, 1);
  later(24, () => { if (!rec.open) return; sound(dim, "block.end_portal.spawn", e.location, 1, 0.8); screenFade(dim, e.location, 26, 0.05, 0.3, 0.5, [0, 0, 0]); shake(dim, e.location, 0.5, 0.5); });
  later(DOMAIN_FX_TICKS, () => { if (DOMES.get(key) === rec) breakDome(key, true); });
  return v;
}
function breakDome(id, shatter) {
  const rec = DOMES.get(id);
  if (!rec) return;
  DOMES.delete(id);
  rec.open = false;
  if (rec.fx) {  // the effect entity: it plays its collapse, then goes (the sweep removes it if this is missed)
    const v = rec.fx;
    try { if (v.isValid) { v.setProperty("ab:dphase", 1); if (shatter) sound(rec.dim, v.typeId === "ab:domain_shrine" ? "dig.gravel" : "random.glass", v.location, 3, 0.5); } } catch (err) { /* ignore */ }
    vfxAlive.set(v.id, now() + 32);
    later(shatter ? 28 : 2, () => killVfx(v));
    return;
  }
  const list = rec.placed;
  const per = Math.ceil(list.length / 6);
  every(1, 6, (i) => {
    for (const { c, t } of list.slice(i * per, (i + 1) * per)) {
      try {
        const b = rec.dim.getBlock(c);
        if (b && b.typeId === t) b.setType("minecraft:air");
        if (shatter && Math.random() < 0.05) fx(rec.dim, "burst", { x: c.x + 0.5, y: c.y + 0.5, z: c.z + 0.5 }, C.black, 0.4, 0.6, { count: 4, speed: 3, radius: 0.2 });
      } catch (err) { /* ignore */ }
    }
  });
  if (shatter && list.length) sound(rec.dim, "random.glass", list[Math.floor(list.length / 2)].c, 3, 0.5);
}
// Raise a temporary structure (list of {c, t}) from the ground up over `slices` ticks; it crumbles after `ticks`.
function raise(key, dim, cells, slices, ticks) {
  breakDome(key, false);
  const rec = { dim, placed: [], open: true };
  DOMES.set(key, rec);
  cells.sort((a, b) => a.c.y - b.c.y);
  const per = Math.ceil(cells.length / slices);
  every(1, slices, (i) => {
    if (!rec.open) return false;
    let bodies = [];
    try { bodies = dim.getEntities({ location: cells[0].c, maxDistance: 24 }).filter((o) => !IGNORE_TYPES.has(o.typeId)).map((o) => o.location); } catch (err) { /* ignore */ }
    for (const { c, t } of cells.slice(i * per, (i + 1) * per)) {
      if (bodies.some((p) => Math.abs(p.x - c.x - 0.5) < 1.3 && Math.abs(p.z - c.z - 0.5) < 1.3 && c.y >= p.y - 1 && c.y <= p.y + 2.5)) continue;
      try { const b = dim.getBlock(c); if (b && b.isAir) { b.setType(t); rec.placed.push({ c, t }); } } catch (err) { /* unloaded */ }
    }
  });
  later(ticks, () => breakDome(key, true));
}
// Malevolent Shrine: Sukuna's open domain — no barrier, but the shrine itself rises behind him: a blackstone
// platform heaped with bones, red pillars, a fanged mouth of flesh and a three-tier roof with upturned eaves.
function shrineCells(e) {
  const f = V.norm({ x: e.getViewDirection().x, y: 0, z: e.getViewDirection().z });
  const back = V.mul(f, -1), side = sideOf(f);
  const o = V.add(e.location, V.mul(back, 4));
  const y0 = Math.floor(e.location.y);
  const cells = [], seen = new Set();
  const put = (u, w, y, t) => {
    const c = V.add(o, V.add(V.mul(side, u), V.mul(back, w)));
    const k = { x: Math.floor(c.x), y: y0 + y, z: Math.floor(c.z) };
    const id = `${k.x},${k.y},${k.z}`;
    if (seen.has(id)) return;
    seen.add(id); cells.push({ c: k, t });
  };
  const BS = "minecraft:polished_blackstone", BB = "minecraft:polished_blackstone_bricks", RN = "minecraft:red_nether_brick",
    FL = "minecraft:nether_wart_block", BO = "minecraft:bone_block", BK = "minecraft:black_concrete";
  // pillars and mouth first so the platform never overwrites them
  for (const u of [-3, 3]) for (const w of [0, 4]) for (let y = 1; y <= 5; y++) put(u, w, y, RN);
  for (const u of [-2, 2]) for (let y = 1; y <= 4; y++) put(u, 1, y, FL);
  for (const u of [-1, 0, 1]) { put(u, 1, 4, u === 0 ? FL : BO); put(u, 1, 1, u === 0 ? BK : BO); }
  for (const u of [-1, 0, 1]) for (let y = 2; y <= 3; y++) put(u, 1, y, BK);
  put(-1, 1, 3, BO); put(1, 1, 2, BO);  // fangs
  for (let u = -2; u <= 2; u++) for (let y = 1; y <= 5; y++) put(u, 4, y, FL);
  for (let u = -4; u <= 4; u++) for (let w = -1; w <= 5; w++) {
    put(u, w, 0, (u + w) % 3 === 0 ? BB : BS);
    if ((Math.abs(u) === 4 || w === -1 || w === 5) && (u * 7 + w * 3) % 3 !== 0) put(u, w, 1, BO);
  }
  for (let u = -4; u <= 4; u++) for (let w = -1; w <= 5; w++) put(u, w, 6, BS);
  for (let u = -3; u <= 3; u++) for (let w = 0; w <= 4; w++) put(u, w, 7, BB);
  for (let u = -2; u <= 2; u++) for (let w = 1; w <= 3; w++) put(u, w, 8, BS);
  for (let u = -1; u <= 1; u++) put(u, 2, 9, RN);
  for (const u of [-5, 5]) for (const w of [-2, 6]) { put(u, w, 6, RN); put(u, w, 7, RN); }  // upturned eaves
  return cells;
}
// Cinematic shot (the "cinematic ultimates" of the Java anime mods): watching players' cameras swing round the
// fighter for a couple of seconds, then cut back through black. Each player at most once every ~14 s.
// /scriptevent ab:cinema off
const cinemaOn = () => setting("ab:cinema", true);
const camBusy = new Map();
const xyz = (p) => `${p.x.toFixed(2)} ${p.y.toFixed(2)} ${p.z.toFixed(2)}`;
function cinematic(focus, ticks = 44, dist = 7) {
  if (!alive(focus)) return;
  cinematicAt(focus.dimension, focus.location, ticks, dist);
}
function cinematicAt(dim, f, ticks = 44, dist = 7, look = V.up(f, 1.3)) {
  if (!cinemaOn()) return;
  let players = [];
  try { players = dim.getPlayers({ location: f, maxDistance: 48 }); } catch (e) { return; }
  const ang = Math.random() * Math.PI * 2;
  const at = (a, r, h) => ({ x: f.x + Math.cos(a) * r, y: f.y + h, z: f.z + Math.sin(a) * r });
  const p0 = at(ang, dist * 0.7, 0.6), p1 = at(ang + 1.2, dist * 1.3, dist * 0.45);
  for (const p of players) {
    if ((camBusy.get(p.id) ?? 0) > now()) continue;
    camBusy.set(p.id, now() + ticks + 240);
    try { p.runCommand(`camera @s set minecraft:free pos ${xyz(p0)} facing ${xyz(look)}`); } catch (e) { continue; }
    later(1, () => { try { if (p.isValid) p.runCommand(`camera @s set minecraft:free ease ${((ticks - 6) / 20).toFixed(2)} in_out_sine pos ${xyz(p1)} facing ${xyz(look)}`); } catch (e) { /* ignore */ } });
    later(ticks - 4, () => { try { if (p.isValid) p.runCommand("camera @s fade time 0.15 0.1 0.3 color 0 0 0"); } catch (e) { /* ignore */ } });
    later(ticks, () => { try { if (p.isValid) p.runCommand("camera @s clear"); } catch (e) { /* ignore */ } });
  }
}
// Pull enemies standing at the edge inside the barrier before it closes.
function drawInside(e, center, R) {
  let list = [];
  try { list = e.dimension.getEntities({ location: center, maxDistance: R + 6 }); } catch (err) { return; }
  for (const o of list) {
    if (!canHit(e, teamOf(e), o)) continue;
    const d = { x: o.location.x - center.x, y: 0, z: o.location.z - center.z };
    const L = Math.hypot(d.x, d.z);
    if (L < R - 3) continue;
    const to = V.add({ x: center.x, y: o.location.y, z: center.z }, V.mul(V.norm(d), R - 4));
    try { o.tryTeleport(to, { checkForBlocks: true }); } catch (err) { /* ignore */ }
  }
}
// A cinematic flash of colour over the screens of players watching nearby (no text).
function screenFade(dim, loc, r, fin, hold, fout, rgb) {
  const top = Math.max(...rgb);
  if (top > 150) {  // a bright fade is only a quick flicker, and never pure white: the fight must stay visible
    rgb = rgb.map((c) => Math.round(c * 150 / top));
    fin = Math.min(fin, 0.05); hold = Math.min(hold, 0.03); fout = Math.min(fout, 0.2);
  }
  try {
    dim.runCommand(`camera @a[x=${Math.floor(loc.x)},y=${Math.floor(loc.y)},z=${Math.floor(loc.z)},r=${Math.round(r)}] fade time ${fin} ${hold} ${fout} color ${rgb[0]} ${rgb[1]} ${rgb[2]}`);
  } catch (e) { /* ignore */ }
}
function solidAt(dim, p) {
  try {
    const b = dim.getBlock({ x: Math.floor(p.x), y: Math.floor(p.y), z: Math.floor(p.z) });
    return !!b && !b.isAir && !b.isLiquid;
  } catch (e) { return false; }
}
function explosion(src, pos, o) {
  const dim = src.dimension;
  // painted 2D: a star burst where it struck (white heart), a ring spreading over the ground, a few sparks, and a mark
  // left on the ground (cracks; a crater for the big ones). Only the arena-breaking techniques carve blocks.
  const big = o.radius >= 4;
  burst2d(dim, pos, o.color, Math.min(0.8 + o.radius * 0.55, 5), o.skin);
  if (big) later(2, () => burst2d(dim, pos, C.white, Math.min(o.radius * 0.35, 2.4), FX2D_SKIN.white));
  ring2d(dim, V.up(pos, -1), o.color, Math.min(o.radius * 0.9, 12), o.skin);
  fx(dim, "flash", pos, C.white, Math.min(o.radius * 0.5, 2), 0.15);
  fx(dim, "streak", pos, o.color, 1.4 + o.radius * 0.15, 0.4, { count: Math.ceil((6 + o.radius * 2) * fxLevel()), speed: 7 + o.radius * 2 });
  if (o.radius >= 3) shake(dim, pos, Math.min(0.6, 0.12 * o.radius), 0.4);
  sound(dim, "random.explode", pos, 1 + o.radius * 0.3, o.radius > 4 ? 0.6 : 0.9);
  hitArea(src, pos, o.radius, o.dmg, new Set(), { knock: o.knock ?? 1.2, lift: 0.45 });
  const breaks = (o.carve ?? 0) > 0 && breaksArena(src);
  if (breaks) carve(dim, pos, o.carve, 160, carvePower(src));
  mark2d(dim, pos, breaks || big ? "crater" : o.scorch ? "scorch" : "crack", clamp(0.6 + o.radius * 0.35, 0.8, 4));
}

// Beams in flight (for the clash of attacks, see startClash): caster id -> { target, until, side, stop }.
const activeBeams = new Map();
// Fighters whose signature beam is written by hand (not SIG.beam) answer an incoming beam with it.
const COUNTER_BEAM = { "ab:goku": ["§b§lKAMEHAMEHA!", C.kameBlue], "ab:vegeta": ["§d§lGALICK GUN!", C.galick],
  "ab:frieza": ["§5§lDeath Beam!", C.death], "ab:ichigo": ["§4§lCero!", C.red] };

// A beam that grows from the caster toward the target, hitting everything along it once.
function beam(src, target, o) {
  if (isFighter(src) && inClash(src)) return;  // a shot that was still charging when its caster got locked in a clash
  if (target && target.isValid && target !== src && isFighter(src) && isFighter(target) && clashOn() && tryBeamClash(src, target, o)) return;
  setExpr(src, 1, 26);
  const dim = src.dimension;
  const { pos: start, dir } = handPos(src, target);
  const hit = new Set();
  const len = o.length ?? 45, steps = o.ticks ?? 8, grow = len / steps;
  let reach = 0, ended = false, carved = 0;
  sound(dim, o.sound ?? "mob.wither.shoot", start, 2, o.pitch ?? 0.8);
  const spacing = 0.7;  // the painted 2D shaft (ab:fx2d_beam) is the whole look; the steps only find a wall in its way
  const side = sideOf(dir);
  const up2 = V.norm({ x: dir.y * side.z - dir.z * side.y, y: dir.z * side.x - dir.x * side.z, z: dir.x * side.y - dir.y * side.x });
  const bsize = o.width * 0.85;
  const shaft = spawnVfx(dim, 0, start, { slot: o.slot, color: o.color, skin: o.skin, size: bsize, dir, life: 120 });
  beamGrow(shaft, len, grow);  // W2: the client grows it to full length at the script's rate (no per-tick steps)
  const breaks = !!o.carve && breaksArena(src);
  fx(dim, "shock_v", start, o.color, o.width * 3, 0.4);
  const id = system.runInterval(() => {
    try {
      if (!src.isValid || ended) { system.clearRun(id); killVfx(shaft); return; }
      const prev = reach;
      reach = Math.min(len, reach + grow);
      for (let s = prev; s <= reach; s += spacing) {
        const p = V.add(start, V.mul(dir, s));
        if (!griefing() && solidAt(dim, p)) { reach = s; ended = true; vset(shaft, "ab:len", reach); break; }
      }
      fx(dim, "streak", V.add(start, V.mul(dir, reach)), o.color, 1.2 + o.width * 0.4, 0.3, { count: 3 * fxLevel(), speed: 6 });
      // one entity query for the whole new stretch of the beam (it used to be one query per block)
      hitSegment(src, V.add(start, V.mul(dir, prev)), V.add(start, V.mul(dir, reach)), o.width * 0.8 + 0.7, o.dmg, hit, { knock: 0.8, lift: 0.2 });
      if (mine && activeBalls.size && clashOn()) {  // an enemy energy ball in the beam's path: the two lock in a clash
        const bl = ballOnSegment(src, start, V.add(start, V.mul(dir, reach)), o.width);
        if (bl) { mine.stop(); bl.stop(); startClash(mine.side, bl.side, { at: bl.pos }); return; }
      }
      if (breaks) for (let s = prev; s <= reach; s += 1) {
        if (carved < 600 && Math.floor(s) % 2 === 0) { carve(dim, V.add(start, V.mul(dir, s)), o.carve, 40, carvePower(src)); carved += 20; }
      } else if (o.width >= 1.2) for (let s = Math.ceil(prev / 6) * 6; s <= reach; s += 6) mark2d(dim, V.add(start, V.mul(dir, s)), "scorch", o.width * 0.6);
      if (reach >= len || ended) {
        ended = true;
        system.clearRun(id);
        const tip = V.add(start, V.mul(dir, reach));
        later(8, () => fadeVfx(shaft, bsize, 6));
        explosion(src, tip, { radius: o.blast ?? 2.5, dmg: o.dmg * 0.35, color: o.color, skin: o.skin, carve: o.carve ? o.carve + 1 : 0, scorch: true });
      }
    } catch (e) { warn("beam", e); system.clearRun(id); }
  }, 1);
  // a fighter's beam at a fighter is remembered while it flies: an answering beam meets it in a clash
  const mine = isFighter(src) && target && target.isValid && target !== src && isFighter(target) ? {
    target: target.id, until: now() + steps + 2, side: clashSide(src, "beam", o),
    stop: () => { ended = true; system.clearRun(id); killVfx(shaft); if (activeBeams.get(src.id) === mine) activeBeams.delete(src.id); },
  } : undefined;
  if (mine) activeBeams.set(src.id, mine);
}

// A moving energy ball. Pierce = keeps going through everything (Hollow Purple).
function projectile(src, start, dir, o) {
  if (isFighter(src) && inClash(src)) return;  // released after its caster got locked in a clash: swallowed by it
  const dim = src.dimension;
  let pos = start, travelled = 0, done = false, spent = false;
  const hit = new Set();
  const team = teamOf(src);
  const sub = Math.max(1, Math.ceil(o.speed));
  // the giant balls (Spirit Bomb, Hollow Purple, Supernova) stay big, but never big enough to swallow the arena
  const bsz = o.fxSize ?? Math.min(o.size, 5) * (o.size >= 0.7 ? 0.62 : 0.8);  // fxSize: how big it is drawn (no effect on the fight)
  const ball = o.size >= 0.3 ? spawnVfx(dim, 1, start, { slot: o.slot, color: o.color, skin: o.skin, size: bsz, life: 400 }) : undefined;
  if (ball && !o.homing) flyVfx(ball, start, dir, o.speed, o.maxDist);  // W2: it flies on the client, smoothly
  const breaks = !!o.carve && breaksArena(src);
  // a big ball from a fighter can meet an enemy ball or beam head-on (a clash), or be answered by the target's own move
  const entry = isFighter(src) && o.size >= 0.8 && team ? { src, team, pos, side: clashSide(src, "ball", { color: o.color, size: o.size, dmg: o.explode?.dmg ?? o.dmg, carve: o.explode?.carve ?? o.carve }),
    stop: () => { done = true; system.clearRun(id); killVfx(ball); activeBalls.delete(entry); }, counter: undefined } : undefined;
  if (entry) { activeBalls.add(entry); ballCounter(entry, o, dir); }
  const id = system.runInterval(() => {
    try {
      if (done || !src.isValid) { system.clearRun(id); killVfx(ball); if (entry) activeBalls.delete(entry); return; }
      if (o.homing && alive(o.homing)) dir = V.norm(V.add(dir, V.mul(V.norm(V.sub(aim(o.homing), pos)), o.homingStrength ?? 0.08)));
      for (let i = 0; i < sub && !done; i++) {
        pos = V.add(pos, V.mul(dir, o.speed / sub));
        travelled += o.speed / sub;
        if (!ball) fx(dim, o.solid ? "orb_solid" : "orb", pos, o.color, o.size, 0.25);
        if (o.trail && i === 0) fx(dim, "orb", pos, o.color, o.size * 0.4, 0.35);
        if (o.pierce) {
          hitArea(src, pos, o.radius, o.dmg, hit, { knock: 0.6 });
          if (breaks) { carve(dim, pos, o.carve, 90, carvePower(src)); if (i === 0 && Math.floor(travelled) % 3 === 0) mark2d(dim, V.up(pos, -1), "trench", clamp(o.carve * 0.7, 1, 4), (Math.atan2(-dir.x, dir.z) * 180) / Math.PI + 90); }
          else if (o.carve && Math.floor(travelled) % 5 === 0 && i === 0) mark2d(dim, pos, "gash", 1 + o.size * 0.5, 0);
        } else {
          let list = [];
          try { list = dim.getEntities({ location: pos, maxDistance: o.radius }); } catch (e) { /* ignore */ }
          const struck = list.some((x) => canHit(src, team, x));
          if (struck || solidAt(dim, pos)) done = true;
        }
        if (travelled >= o.maxDist) { done = true; spent = true; }
      }
      flyTo(ball, pos);  // W2: no teleport while it is where the client already draws it
      if (entry && !done && clashOn() && ballClashStep(entry, pos, travelled)) return;
      if (done) {
        system.clearRun(id);
        if (spent && !o.explode) fadeVfx(ball, bsz * VFX_SCALE, 5); else killVfx(ball);  // ran out of range: it fades away
        if (entry) activeBalls.delete(entry);
        if (o.explode) explosion(src, pos, { skin: o.skin, ...o.explode });
        else if (!spent && !o.pierce) { burst2d(dim, pos, o.color, 0.8 + o.size, o.skin); mark2d(dim, pos, "crack", 0.6 + o.size * 0.4); }
        o.onEnd?.(pos);
      }
    } catch (e) { warn("projectile", e); system.clearRun(id); }
  }, 1);
}

function chargeOrb(src, target, ticks, color, fromSize, toSize, pose) {
  setPose(src, pose);
  slow(src, ticks + 4, 6);
  const ball = spawnVfx(src.dimension, 1, handPos(src, alive(target) ? target : src).pos, { color: color, size: toSize * 0.55 / VFX_SCALE, life: ticks + 20 });
  growVfx(ball, ticks, fromSize / Math.max(0.01, toSize));  // W2: it swells on the client
  every(1, ticks, (i) => {
    if (!src.isValid) { killVfx(ball); return false; }
    const { pos } = handPos(src, alive(target) ? target : src);
    try { if (ball && ball.isValid && V.dist(ball.location, pos) > 0.05) ball.teleport(pos); } catch (e) { /* ignore */ }
    if (i === ticks - 1) killVfx(ball);
  });
  every(2, Math.ceil(ticks / 2), (i) => {
    if (!src.isValid) return false;
    const t = alive(target) ? target : src;
    const { pos } = handPos(src, t);
    const k = (i * 2) / ticks;
    fx(src.dimension, "orb", pos, C.white, (fromSize + (toSize - fromSize) * k) * 0.6, 0.15);
    fx(src.dimension, "orb", pos, color, fromSize + (toSize - fromSize) * k, 0.15);
    if (i % 3 === 0) implode(src.dimension, pos, color, 2.5, 6);
  });
}
function busy(s, ticks) { s.busyUntil = now() + ticks; }

function teleportNear(src, target, behind = true, dist = 1.6) {
  try {
    let dir;
    try { dir = target.getViewDirection(); } catch (e) { dir = V.norm(V.sub(target.location, src.location)); }
    const flat = V.norm({ x: dir.x, y: 0, z: dir.z });
    const spot = V.add(target.location, V.mul(flat, behind ? -dist : dist));
    burst(src.dimension, V.up(src.location, 1), C.white, 10, 2, 0.3, 0.3);
    if (!src.tryTeleport(spot, { checkForBlocks: true, facingLocation: aim(target) })) {
      src.teleport(V.up(target.location, 0.2), { facingLocation: aim(target) });
    }
    sound(src.dimension, "mob.endermen.portal", spot, 1, 1.6);
    burst(src.dimension, V.up(spot, 1), C.white, 10, 2, 0.3, 0.3);
    return true;
  } catch (e) { return false; }
}
function punches(src, target, count, dmg, color) {
  every(3, count, () => {
    if (!alive(target) || !src.isValid) return false;
    face(src, aim(target));
    deal(src, target, dmg);
    burst(src.dimension, aim(target), color, 8, 3, 0.3, 0.3);
    sound(src.dimension, "random.anvil_land", target.location, 0.4, 1.8);
  });
}

// ------------------------------------------------------------------ transformations
const CALM = new Set(["ab:giyu", "ab:shinobu", "ab:muichiro", "ab:gyomei", "ab:shanks", "ab:pain", "ab:minato", "ab:ulquiorra", "ab:netero", "ab:meruem", "ab:aki", "ab:whis", "ab:beerus", "ab:aizen", "ab:byakuya", "ab:makima", "ab:itachi", "ab:kurapika", "ab:hisoka", "ab:kakashi"]);
function transform(e, s, to, label, color, extraSound) {
  const dim = e.dimension;
  const def = FIGHTERS[e.typeId];
  busy(s, 32);
  const hpc = health(e);  // the surge of a new form restores a little strength
  if (hpc) try { hpc.setCurrentValue(Math.min(hpc.effectiveMax, hpc.currentValue + hpc.effectiveMax * 0.06)); } catch (err) { /* ignore */ }
  // Ultra Instinct awakens in silence; the composed ones (gods, angels, Aizen, the Kuchiki head...) never scream or crater the floor
  const calm = (e.typeId === "ab:goku" && to === 6) || CALM.has(e.typeId);
  if (e.typeId === "ab:beerus") {  // he cracks his neck; a purple shock ring spreads across the ground with a low hum
    every(3, 3, (i) => { if (e.isValid) fx(dim, "shock", V.up(e.location, 0.1), to === 2 ? C.ego : C.hakai, 6 + i * 4, 0.6); });
    sound(dim, "mob.wither.ambient", e.location, 0.6, 0.4);
  }
  if (e.typeId === "ab:whis") {  // a tap of the staff on the ground: a cyan ring of light
    every(2, 3, (i) => { if (e.isValid) fx(dim, "shock", V.up(e.location, 0.1), C.bigBang, 4 + i * 3, 0.5); });
  }
  if (e.typeId === "ab:frieza" && to === 2) {  // Black Frieza: the gold drains to black in a storm of dark energy
    later(4, () => { if (e.isValid) { fx(dim, "shock", e.location, C.void, 10, 0.6); shake(dim, e.location, 0.6, 0.8); } });
  }
  if (e.typeId === "ab:frieza" && to === 1) {  // Golden Frieza is born inside a cocoon of golden light
    const cocoon = spawnVfx(dim, 1, V.up(e.location, 1.1), { slot: 9, size: 1.7, life: 34 });
    later(30, () => killVfx(cocoon));
  }
  if (e.typeId === "ab:denji") {  // he yanks the cord in his chest: blood, an engine roar, and the devil bursts out
    later(4, () => { if (!e.isValid) return; fx(dim, "streak", V.up(e.location, 1.2), C.ember, 1.2, 0.3, { count: 12, speed: 6 }); });
    sound(dim, "mob.ravager.roar", e.location, 0.8, 1.5);
  }
  if (e.typeId === "ab:killua" && to === 1) {  // Godspeed: he strikes himself with his own lightning to charge up
    later(10, () => { if (!e.isValid) return; for (let y = 0; y < 12; y++) fx(dim, "streak", V.up(e.location, y), C.volt, 1.2, 0.3, { count: 4, speed: 4 }); fx(dim, "flash", V.up(e.location, 1), C.white, 4, 0.2); });
    sound(dim, "ambient.weather.lightning.impact", e.location, 0.6, 1.4);
  }
  if (e.typeId === "ab:deku") every(3, 8, () => { if (e.isValid) fx(dim, "streak", V.up(e.location, 1), to === 2 ? C.whip : C.ofa, 1.2, 0.3, { count: 10, speed: 7 }); });
  if (e.typeId === "ab:rengoku" || e.typeId === "ab:ace") every(3, 3, (i) => { if (e.isValid) fx(dim, "shock", V.up(e.location, 0.1), C.fire, 4 + i * 2, 0.5); });
  if (e.typeId === "ab:gohan") every(3, 8, (i) => { if (e.isValid) fx(dim, "streak", V.up(e.location, 1), to === 4 ? C.silver : to === 2 ? C.kameBlue : C.gold, 1.2, 0.3, { count: 10, speed: 7 }); });
  if (e.typeId === "ab:bakugo") every(4, 5, () => { if (e.isValid) { fx(dim, "flash", V.up(e.location, 1), C.fire, 3, 0.2); } });
  if (e.typeId === "ab:gon" && to === 2) {  // the Vow: black nen bursts out of him, he goes grey — and about two seconds later he is normal again, his aura gold
    later(4, () => { if (e.isValid) fx(dim, "shock", e.location, C.black, 8, 0.6); });
    sound(dim, "mob.wither.spawn", e.location, 0.5, 0.8);
    later(45, () => { if (e.isValid && formOf(e) === 2) { const st = state(e); st.formSince = now(); transform(e, st, 3, def.forms[3].label, C.gold, def.formSound[3]); } });
  }
  if (e.typeId === "ab:gon" && to === 3) {  // grown in an instant: the black nen turns gold
    later(4, () => { if (e.isValid) { fx(dim, "shock", e.location, C.gold, 9, 0.6); } });
  }
  if (e.typeId === "ab:akaza" && to === 1) every(2, 3, (i) => { if (e.isValid) fx(dim, "shock", V.up(e.location, 0.1), C.kameBlue, 5 + i * 3, 0.5); });  // his compass on the ground
  if (e.typeId === "ab:megumi") fx(dim, "shock", V.up(e.location, 0.1), C.purple, 6, 0.6);
  if (!calm) setExpr(e, 1, 34);
  s.transformUntil = now() + 32;
  s.nextTransform = now() + (def.transformCd ?? 160);
  // DB-style power-up; Luffy has a move per gear: pump (G2), thumb/arm to the mouth and blow (G3, G4), laugh arms wide (G5)
  setPose(e, e.typeId === "ab:luffy" ? (to === 1 ? 30 : to === 6 ? 27 : POSE.THUMB)
    : e.typeId === "ab:zoro" ? 32      // ties the bandana on
    : e.typeId === "ab:gojo" ? POSE.MASK      // pulls the blindfold off
    : (e.typeId === "ab:ichigo" && to === 3) ? POSE.MASK   // drags the Hollow mask down over his face
    : (e.typeId === "ab:naruto_teen" && to === 3) || (e.typeId === "ab:naruto_war" && to === 2) || (e.typeId === "ab:naruto_adult" && to === 1) ? 35   // still, hands in a seal, gathering nature energy
    : calm ? 0
    : 22);
  slow(e, 30, 8);
  if (to === def.forms.length - 1 && !e.hasTag("ab_clone")) cinematic(e, 34, 5);
  if (!calm) sound(dim, "ambient.weather.thunder", e.location, 1.5, 1.2);
  every(4, 7, (i) => {
    if (!e.isValid) return false;
    fx(dim, "aura", e.location, color, 1.0, 0.6, { count: 12 * fxLevel(), speed: 1.5 });  // the body glow swells (no dots)
    if (i === 6) {
      try { e.triggerEvent(`ab:form_${to}`); } catch (err) { warn("transform", err); }
      s.formSince = now();  // the hold in a form counts from when it appears, not from when the power-up began
      if (!calm) groundTear(dim, e.location, to === def.forms.length - 1 ? 2.8 : 1.8);
      setPose(e, 0);
      // the new form is here: straight back into the fight (it used to stand rooted for a few more ticks)
      if (s.busyUntil > now() + 2) { s.busyUntil = now() + 2; unroot(e, s); }
      fx(dim, "shock", V.up(e.location, 0.1), color, 7, 0.5);  // a flat ring of light on the ground (no round pixel dots)
      sound(dim, extraSound ?? (calm ? "beacon.activate" : "random.explode"), e.location, calm ? 0.8 : 1.5, 0.7);
      if (!calm) hitArea(e, e.location, 4, 0, null, { knock: 1.5, lift: 0.3 });
      const line = (TRANSFORM_LINES[e.typeId] ?? [])[to];
      announce(e, line ? `${line} §r§7(${label})` : `§l${def.color}${def.name} §r§f→ §l${label}`);
    }
  });
}

function aura(e, s, def) {
  if (Math.random() < 0.45) return;  // a light aura: the fighter must stay clearly visible while it fights
  const form = formOf(e);
  const c = def.forms[form]?.aura;
  if (s.kaiokenUntil > now()) fx(e.dimension, "aura", e.location, C.kaioken, 0.8, 0.45, { count: 3 * fxLevel(), speed: 1.0 });
  if (c) {
    // The body aura is only the soft glow that hugs the body (ab:aura wisps). No round pixel dots or smoke puffs around
    // the fighter: a dark aura (black, haki, blood, destruction) would vanish as glowing light, so it glows a brighter rim.
    const dark = c.red + c.green + c.blue < 1.0;
    const glow = dark ? { red: Math.min(1, c.red * 2 + 0.1), green: Math.min(1, c.green * 2 + 0.05), blue: Math.min(1, c.blue * 2 + 0.1) } : c;
    fx(e.dimension, "aura", e.location, glow, 0.8, 0.4, { count: 1, speed: 1.0 });
  }
  if (e.typeId === "ab:deku" && form <= 1 && Math.random() < 0.7) saiyanLightning(e, C.ofa);       // Full Cowl: green lightning crackling over him
  if (e.typeId === "ab:killua" && form === 1 && Math.random() < 0.7) saiyanLightning(e, C.volt);   // Godspeed
  if (((e.typeId === "ab:gohan" && form === 2) || (e.typeId === "ab:goku" && (form === 2 || form === 3)) || (e.typeId === "ab:vegeta" && form === 2)) && Math.random() < 0.4) saiyanLightning(e);  // SSJ2 / SSJ3 lightning
  // Sage Mode: no flame and no dots — the orange eye marks on the model show it
  if (e.typeId === "ab:gon" && form === 2) fx(e.dimension, "aura", e.location, C.purple, 0.8, 0.4, { count: 1, speed: 1.0 });  // the Vow: dark nen glow
  if (e.typeId === "ab:gon" && form === 3) fx(e.dimension, "aura", e.location, C.gold, 0.9, 0.5, { count: 1, speed: 1.2 });     // Adult Gon: gold
}

// ------------------------------------------------------------------ characters
const G = (...f) => (e) => f.includes(formOf(e));
// Signature-move helpers for the roster additions
const SIG = {
  beam: (id, label, o) => ({ id, label, cd: o.cd ?? 320, cost: o.cost ?? 220, min: 0, max: o.max ?? 42, weight: o.weight ?? 5, cond: o.cond, clash: { kind: "beam", o },
    run(e, s, t) {
      const ch = o.charge ?? 14;
      busy(s, ch + 16); face(e, aim(t)); announce(e, o.say); chargingAt(e, s, t, ch, "beam", o);
      chargeOrb(e, t, ch, o.color, 0.4, o.orb ?? 1.6, o.pose ?? 2);
      if (o.aura) every(2, Math.ceil(ch / 2), () => { if (e.isValid) fx(e.dimension, "aura", e.location, o.aura, 1.7, 0.6, { count: 16, speed: 2.5 }); });
      later(ch, () => {
        if (!e.isValid) return;
        // release: out of the cupped charge the palms snap forward and he braces against the recoil
        const fire = o.fire ?? ((o.pose ?? 2) <= 2 ? POSE.BEAM_FIRE : 0);
        if (fire) setPose(e, fire);
        beam(e, alive(t) ? t : e, { color: o.color, width: o.width ?? 1.6, length: o.length ?? 44, dmg: o.dmg * powerOf(e) / 100, carve: o.carve ?? 1, blast: o.blast ?? 4, ticks: 7 });
        later(14, () => { if (e.isValid) setPose(e, 0); });
      });
    } }),
  ball: (id, label, o) => ({ id, label, cd: o.cd ?? 200, cost: o.cost ?? 120, min: 0, max: o.max ?? 36, weight: o.weight ?? 4, cond: o.cond, clash: { kind: "ball", o },
    run(e, s, t) {  // one or more energy balls, optionally homing
      const ch = o.charge ?? 8, n = o.count ?? 1;
      busy(s, ch + n * 2 + 10); face(e, aim(t)); announce(e, o.say); chargingAt(e, s, t, ch, "ball", o);
      chargeOrb(e, t, ch, o.color, 0.3, o.size ?? 1, o.pose ?? 4);
      later(ch, () => {
        if (!e.isValid) return;
        every(2, n, (i) => {
          if (!e.isValid) return false;
          const { pos } = handPos(e, alive(t) ? t : e);
          const tgt = alive(t) ? V.add(aim(t), { x: (Math.random() - 0.5) * (o.spread ?? 0), y: 0, z: (Math.random() - 0.5) * (o.spread ?? 0) }) : V.add(pos, e.getViewDirection());
          projectile(e, pos, V.norm(V.sub(tgt, pos)), { speed: o.speed ?? 1.3, maxDist: 40, radius: 1.3, size: o.size ?? 1, color: o.color, trail: true,
            homing: o.homing && alive(t) ? t : undefined, homingStrength: 0.1, target: alive(t) ? t : undefined,
            explode: { radius: o.radius ?? 2.4, dmg: o.dmg * powerOf(e) / 100, color: o.color, knock: o.knock ?? 1.6, carve: o.carve ?? 0 } });
        });
        later(n * 2 + 8, () => { if (e.isValid) setPose(e, 0); });
      });
    } }),
  drop: (id, label, o) => ({ id, label, cd: o.cd ?? 500, cost: o.cost ?? 320, min: 0, max: o.max ?? 40, weight: o.weight ?? 5, cond: o.cond, clash: { kind: "ball", o: { ...o, size: o.size ?? 3 } },
    run(e, s, t) {  // a giant sphere raised overhead, then hurled down on the target
      busy(s, 30); setPose(e, 23); announce(e, o.say);
      const dim = e.dimension;
      const ball = spawnVfx(dim, 1, V.up(e.location, 5), { color: o.color, size: 0.4, life: 50 });
      every(1, 20, (i) => { vset(ball, "ab:size", 0.4 + i * (o.grow ?? 0.1)); try { if (ball?.isValid && e.isValid) ball.teleport(V.up(e.location, 5)); } catch (err) { /* ignore */ } });
      later(20, () => {
        killVfx(ball);
        if (!e.isValid) return;
        setPose(e, POSE.HURL_ONE);
        const start = V.up(e.location, 5);
        const tgt = alive(t) ? aim(t) : V.add(e.location, V.mul(e.getViewDirection(), 10));
        projectile(e, start, V.norm(V.sub(tgt, start)), { speed: 0.9, maxDist: 50, radius: 2.4, size: o.size ?? 3, color: o.color, target: alive(t) ? t : undefined,
          explode: { radius: o.radius ?? 6, dmg: o.dmg * powerOf(e) / 100, color: o.color, carve: 3, knock: 3 } });
        later(10, () => { if (e.isValid) setPose(e, 0); });
      });
    } }),
  wave: (id, label, o) => ({ id, label, cd: o.cd ?? 220, cost: o.cost ?? 100, min: 0, max: o.max ?? Math.max(2.5, (o.radius ?? 5) - 0.8), weight: o.weight ?? 4, cond: o.cond, wave: true,
    run(e, s, t) {  // a burst of power all around
      busy(s, 14); setPose(e, o.pose ?? 22); setExpr(e, 1, 12); announce(e, o.say);
      const dim = e.dimension;
      ring2d(dim, e.location, o.color, o.radius ?? 5); later(3, () => ring2d(dim, e.location, C.white, (o.radius ?? 5) * 0.7, FX2D_SKIN.white));
      burst2d(dim, V.up(e.location, 1), o.color, 2.4);
      if ((o.radius ?? 5) >= 6) mark2d(dim, e.location, "crack", Math.min(5, (o.radius ?? 5) * 0.45));
      hitArea(e, V.up(e.location, 1), o.radius ?? 5, o.dmg * powerOf(e) / 100, new Set(), { knock: o.knock ?? 2.8, lift: 0.5 });
      later(12, () => { if (e.isValid) setPose(e, 0); });
    } }),
  slash: (id, label, o) => ({ id, label, cd: o.cd ?? 160, cost: o.cost ?? 90, min: 0, max: o.max ?? 28, weight: o.weight ?? 4, cond: o.cond,
    run(e, s, t) {  // flying slashes, one or several
      const n = o.count ?? 1;
      busy(s, n * 4 + 10); announce(e, o.say);
      every(4, n, (i) => {
        if (!e.isValid) return false;
        setPose(e, o.poses ? o.poses[i % o.poses.length] : i % 2 ? 28 : (o.pose ?? 19));
        flyingSlash(e, t, { color: o.color, dmg: o.dmg * powerOf(e) / 100, range: o.range ?? 28, roll: (o.roll ?? 0) + i * 40, carve: true, size: o.size ?? 1.8 });
      });
      later(n * 4 + 8, () => { if (e.isValid) setPose(e, 0); });
    } }),
  rush: (id, label, o) => ({ id, label, cd: o.cd ?? 200, cost: o.cost ?? 120, min: 0, max: o.max ?? 18, weight: o.weight ?? 5, cond: o.cond,
    run(e, s, t) {
      const n = o.hits ?? 5;
      busy(s, n * 4 + 10); announce(e, o.say);
      every(4, n, (i) => {
        if (!alive(t) || !e.isValid) return false;
        afterimage(e); teleportNear(e, t, i % 2 === 0, 1.3); face(e, aim(t));
        setPose(e, (o.poses ?? [5, 6, 7, 9])[i % (o.poses ?? [5, 6, 7, 9]).length]);
        deal(e, t, (i === n - 1 ? (o.finisher ?? o.dmg * 2.5) : o.dmg) * powerOf(e) / 100);
        burst2d(t.dimension, aim(t), o.color, i === n - 1 ? 2.4 : 1.4);
        burst(t.dimension, aim(t), o.color, 6, 3, 0.4, 0.4);
        if (i === n - 1) { if (o.slam) { try { t.applyKnockback({ x: 0, z: 0 }, lowLift(-1.6)); } catch (err) { /* ignore */ } fx(t.dimension, "shock", t.location, o.color, 6, 0.4); }
          later(6, () => { if (e.isValid) setPose(e, 0); }); }
      });
    } }),
};

// A strike that lands UP CLOSE (fist, kick, blade, palm explosion): dash in, then each blow hits on contact.
SIG.strike = (id, label, o) => ({ id, label, cd: o.cd ?? 160, cost: o.cost ?? 80, min: 0, max: o.max ?? 14, weight: o.weight ?? 5, cond: o.cond,
  run(e, s, t) {
    const n = o.hits ?? 1, poses = o.poses ?? [5];
    if (bigStrike(o) && tryFistClash(e, t, { color: o.color, blade: o.blade, dmg: (o.finisher ?? o.dmg) * powerOf(e) / 100 })) return;  // met head-on: a clash of blows
    busy(s, 8 + n * 5); announce(e, o.say);
    afterimage(e); teleportNear(e, t, !!o.behind, 1.5); face(e, aim(t));
    every(5, n, (i) => {
      if (!alive(t) || !e.isValid) return false;
      face(e, aim(t)); setPose(e, poses[i % poses.length]);
      const c = aim(t), last = i === n - 1, dim = t.dimension;
      if (o.blade) { const v = slashVfx(dim, c, V.norm(V.sub(c, V.up(e.location, 1.2))), o.color, o.size ?? 1.6, (o.roll ?? 0) + swordRoll(i), cutSkin(e, o.color)); later(5, () => killVfx(v)); }
      deal(e, t, (last ? (o.finisher ?? o.dmg) : o.dmg) * powerOf(e) / 100);
      burst2d(dim, c, o.color, o.blast ? 2.6 : 1.5);
      burst(dim, c, o.color, o.blast ? 10 : 6, o.blast ? 3 : 2, 0.4, 0.4);
      if (last) {
        if (o.slam) { try { t.applyKnockback({ x: 0, z: 0 }, lowLift(-1.6)); } catch (err) { /* ignore */ } ring2d(dim, t.location, o.color, 3); mark2d(dim, t.location, "crack", 1.6); }
        else if (o.launch) launch(e, t, o.launch);
        later(6, () => { if (e.isValid) setPose(e, 0); });
      }
    });
  } });
// A fist that swells with power ON the fighter's hand and is driven into the enemy (Adult Gon's Rock).
function heldFist(e, t, dmg, type, col) {
  if (tryFistClash(e, t, { color: col, dmg })) return;
  const dim = e.dimension;
  let v;
  try {
    const { pos, dir } = handPos(e, t);
    v = spawnCreature(dim, type, V.add(pos, { x: 0, y: -0.5, z: 0 }), V.add(pos, dir), 0);  // it swells round his fist (client animation)
  } catch (err) { warn("heldFist", err); return; }
  every(1, 10, (i) => {
    if (!v.isValid || !e.isValid) return false;
    const { pos, dir } = handPos(e, alive(t) ? t : e);
    const p = V.add(pos, V.mul(dir, 0.5 + i * 0.08));
    try { v.teleport(V.add(p, { x: 0, y: -0.5, z: 0 }), { facingLocation: V.add(p, dir) }); } catch (err) { /* ignore */ }
    fx(dim, "streak", p, col, 1.0, 0.25, { count: 6, speed: 4 });
  });
  later(10, () => {
    if (alive(t)) {
      const c = aim(t);
      deal(e, t, dmg);
      fx(dim, "flash", c, C.white, 5, 0.25); fx(dim, "shock", t.location, col, 9, 0.5); burst(dim, c, col, 40, 5, 0.5, 0.6);
      shake(dim, c, 0.6, 0.5); sound(dim, "ab.boom", c, 1, 0.9);
      launch(e, t, 1.2);
    }
    later(3, () => killVfx(v));
  });
}

const GOKU = {
  name: "Goku", color: "§6", energy: 1000, regen: 15, energyName: "§bKI",
  dodge: (e, s) => (formOf(e) === 6 ? 0.6 : 0.1),
  forms: [
    { label: "Base", power: 170 },
    { label: "Super Saiyan", power: 250, aura: C.gold },
    { label: "Super Saiyan 2", power: 295, aura: C.gold },
    { label: "Super Saiyan 3", power: 340, aura: C.gold },
    { label: "Super Saiyan God", power: 480, aura: C.red, gate: true },  // gate: never skipped on the way up
    { label: "Super Saiyan Blue", power: 640, aura: C.ssbBlue },
    { label: "Ultra Instinct", power: 1000, aura: C.silver },
  ],
  thresholds: [0.92, 0.8, 0.66, 0.52, 0.4, 0.28],
  transformCd: 80,
  formSound: [null, "mob.enderdragon.growl", "mob.enderdragon.growl", "mob.enderdragon.growl", "beacon.power", "beacon.power", "beacon.activate"],
  abilities: [
    SIG.wave("kiai", "Kiai", { say: "§e§lHAA! §7— a shout that blows everything away", color: C.white, radius: 6, dmg: 12, cd: 200 }),
    SIG.ball("kivolley", "Ki Barrage", { say: "§e§lHaa-haa-haa-haa! §7— a storm of ki blasts", color: C.kiYellow, count: 8, size: 0.8, dmg: 7, spread: 2, cd: 180, pose: POSE.VOLLEY }),
    SIG.beam("godkame", "God Kamehameha", { cond: (e) => formOf(e) === 4, say: "§c§lThe power of a god... §4§lKAMEHAMEHA!", color: C.red, aura: C.red, width: 2.4, dmg: 120, charge: 16, cd: 520 }),
    SIG.beam("uikame", "Ultra Instinct Kamehameha", { cond: (e) => formOf(e) === 6, say: "§f§l(silent) §7— a silver Kamehameha", color: C.silver, aura: C.silver, width: 3.0, dmg: 190, charge: 12, cd: 600, cost: 500 }),
    { id: "dragonthrow", label: "Dragon Throw", cd: 220, cost: 80, min: 0, max: 6, weight: 4,
      run(e, s, t) {  // grabs the tail/arm, spins round and hurls
        busy(s, 20); announce(e, "§6§lDragon Throw!");
        afterimage(e); teleportNear(e, t, true, 1.2); setPose(e, 24);
        every(2, 6, () => { if (e.isValid) ring(e.dimension, V.up(e.location, 1), 2.2, C.gold, 16, 0.3); });
        later(12, () => { if (!alive(t) || !e.isValid) return; deal(e, t, 26 * powerOf(e) / 100); launch(e, t, 1.25); setPose(e, 0); });
      } },
    { id: "afterimage", label: "Afterimage Technique", cd: 260, cost: 60, min: 0, max: 8, weight: 3,
      run(e, s, t) {  // leaves an image behind and strikes from the blind spot
        busy(s, 12); announce(e, "§f§lAfterimage! §7— he was never there");
        afterimage(e); afterimage(e); teleportNear(e, t, true, 1.3); setPose(e, 8);
        later(3, () => { if (alive(t)) { deal(e, t, 22 * powerOf(e) / 100); launch(e, t, 1); } if (e.isValid) later(6, () => setPose(e, 0)); });
      } },
    { id: "solarflare", label: "Solar Flare", cd: 320, cost: 60, min: 0, max: 14, weight: 4,
      run(e, s, t) {  // a blinding flash: everyone looking at him loses sight of him
        busy(s, 10); setPose(e, 3); announce(e, "§e§lSOLAR FLARE! §7— Taiyoken!");
        fx(e.dimension, "flash", V.up(e.location, 1.8), C.white, 3, 0.35);
        burst(e.dimension, V.up(e.location, 1.8), C.white, 24, 5, 0.3, 0.4);
        let list = []; try { list = e.dimension.getEntities({ location: e.location, maxDistance: 14 }); } catch (err) { /* ignore */ }
        for (const x of list) if (canHit(e, teamOf(e), x) && isFighter(x)) { const xs = state(x); xs.stunUntil = Math.max(xs.stunUntil, now() + 24); }
        later(10, () => { if (e.isValid) setPose(e, 0); });
      } },
    SIG.beam("superkame", "10x Kaioken Kamehameha", { cond: (e) => formOf(e) === 5, say: "§c§lKaioken times TEN! §b§lKAMEHAMEHA!", color: C.ssbBlue, aura: C.kaioken, width: 2.8, dmg: 150, charge: 18, cd: 700, cost: 520 }),
    SIG.rush("meteor", "Meteor Smash", { cond: (e) => formOf(e) >= 1, say: "§6§lMeteor Smash!", color: C.gold, dmg: 8, finisher: 30, hits: 5, poses: [5, 6, 7, 9, 10], slam: true }),
    SIG.rush("silverdragon", "Silver Dragon Flash", { cond: (e) => formOf(e) === 6, say: "§f§l(silence) §7— Silver Dragon Flash", color: C.silver, dmg: 14, finisher: 46, hits: 6, poses: [5, 7, 6, 9, 8, 5], cd: 260 }),
    {
      id: "ki", label: "Ki Blast", cd: 60, cost: 40, min: 3, max: 32, weight: 3,
      run(e, s, t) {
        busy(s, 12); setPose(e, POSE.VOLLEY);
        every(2, 5, () => {
          if (!alive(t) || !e.isValid) return false;
          face(e, aim(t));
          const { pos, dir } = handPos(e, t);
          projectile(e, pos, dir, { speed: 1.5, maxDist: 34, radius: 0.9, size: 0.5, color: C.kiYellow, core: C.white,
            explode: { radius: 1.3, dmg: 7 * powerOf(e) / 100, color: C.kiYellow, knock: 0.5 } });
          sound(e.dimension, "mob.blaze.shoot", pos, 0.6, 1.6);
        });
        later(12, () => setPose(e, 0));
      },
    },
    {
      id: "kame", label: "Kamehameha", cd: 240, cost: 220, min: 5, max: 45, weight: 4,
      run(e, s, t) {
        busy(s, 52); face(e, aim(t));
        sound(e.dimension, "beacon.activate", e.location, 1.5, 1.4);
        // the chant, one syllable at a time while the ki ball grows in his cupped hands
        ["§bKa...", "§bKa... me...", "§bKa... me... ha...", "§bKa... me... ha... me..."].forEach((txt, i) =>
          later(i * 7, () => { if (e.isValid) announce(e, txt); }));
        chargeOrb(e, t, 30, C.kameBlue, 0.3, 1.4, 2);
        later(30, () => {
          if (!e.isValid) return;
          if (alive(t)) face(e, aim(t));
          setPose(e, 1);
          announce(e, "§b§lHAAAAA!");
          const f = formOf(e);
          beam(e, alive(t) ? t : e, { color: C.kameBlue, width: 1.1 + 0.25 * f, dmg: 65 * powerOf(e) / 100, carve: f >= 3 ? 2 : 1, blast: 3 + f * 0.5 });
          later(20, () => setPose(e, 0));
        });
      },
    },
    {
      id: "it", label: "Instant Transmission", cd: 140, cost: 70, min: 8, max: 48, weight: 3,
      run(e, s, t) {
        busy(s, 20); setPose(e, 25);  // two fingers to the forehead, lock on to the ki... then vanish
        later(6, () => {
          if (!e.isValid) return;
          setPose(e, 0);
          if (alive(t) && teleportNear(e, t, true)) punches(e, t, 3, 10 * powerOf(e) / 100, C.kiYellow);
        });
      },
    },
    {
      // Cell Games: charge the Kamehameha, vanish with Instant Transmission, fire point-blank from beside the enemy
      id: "itkame", label: "Instant Kamehameha", cd: 520, cost: 300, min: 0, max: 48, weight: 4, cond: (e) => formOf(e) >= 1,
      run(e, s, t) {
        busy(s, 44); face(e, aim(t));
        announce(e, "§bKa... me... ha... me...");
        chargeOrb(e, t, 18, C.kameBlue, 0.3, 1.3, 2);
        later(18, () => { if (e.isValid) setPose(e, 25); });
        later(24, () => {
          if (!e.isValid || !alive(t)) { if (e.isValid) setPose(e, 0); return; }
          afterimage(e);
          teleportNear(e, t, false, 2.2);
          face(e, aim(t)); setPose(e, 1);
          announce(e, "§b§lHAAAAA! §7(Instant Kamehameha)");
          beam(e, t, { color: C.kameBlue, width: 1.5 + 0.25 * formOf(e), length: 30, dmg: 95 * powerOf(e) / 100, carve: 1, blast: 4, ticks: 5 });
          later(16, () => { if (e.isValid) setPose(e, 0); });
        });
      },
    },
    {
      id: "kaioken", label: "Kaioken", cd: 900, cost: 120, min: 0, max: 48, weight: 5,
      cond: (e, s, c) => (formOf(e) === 0 || formOf(e) === 5) && s.kaiokenUntil < now() && c.tPower >= c.power * 0.85,
      run(e, s) {
        busy(s, 10); s.kaiokenUntil = now() + 240;
        burst(e.dimension, V.up(e.location, 1), C.kaioken, 40, 5, 0.5, 0.7);
        sound(e.dimension, "mob.enderdragon.growl", e.location, 1, 1.4);
        announce(e, formOf(e) === 5 ? "§9Super Saiyan Blue §c§lKaioken!" : "§c§lKaioken!");
      },
    },
    {
      id: "dragonfist", label: "Dragon Fist", cd: 500, cost: 320, min: 2, max: 14, weight: 3,
      cond: () => true,
      run(e, s, t) {
        busy(s, 22); setPose(e, POSE.HAYMAKER);  // a full-body punch, not an open palm
        announce(e, "§6§lDragon Fist!");
        sound(e.dimension, "mob.enderdragon.growl", e.location, 2, 0.8);
        every(1, 6, (i) => {
          if (!alive(t) || !e.isValid) return false;
          const d = V.sub(t.location, e.location);
          const step = V.add(e.location, V.mul(d, 0.35));
          try { e.teleport(step, { facingLocation: aim(t) }); } catch (err) { /* ignore */ }
          const c = V.up(e.location, 1);
          for (let k = 0; k < 6; k++) {
            const a = i * 1.2 + k;
            fx(e.dimension, "orb", V.add(c, { x: Math.cos(a) * 1.2, y: Math.sin(a) * 1.2, z: 0 }), C.gold, 0.7, 0.6);
          }
          if (i === 5) {
            deal(e, t, 130 * powerOf(e) / 100);
            explosion(e, aim(t), { radius: 3, dmg: 30 * powerOf(e) / 100, color: C.gold, carve: 2, knock: 2.5 });
            setPose(e, 0);
          }
        });
      },
    },
    {
      id: "spiritbomb", label: "Spirit Bomb", cd: 1800, cost: 0, min: 6, max: 40, weight: 3,
      cond: () => true,
      run(e, s, t) {
        busy(s, 100); setPose(e, 3); slow(e, 92, 8);
        announce(e, "§b§lEveryone, lend me your energy!  §f(Spirit Bomb)");
        sound(e.dimension, "beacon.power", e.location, 2, 0.6);
        const ticks = 90;
        const sb = spawnVfx(e.dimension, 1, V.up(e.location, 4.6), { slot: 8, size: 3.5 * 1.25 / VFX_SCALE, life: ticks + 10 });
        growVfx(sb, ticks, 0.6 / 3.5); flyVfx(sb, V.up(e.location, 4.6), { x: 0, y: 1, z: 0 }, 2.9 / ticks, 2.9);  // W2: it rises and swells on the client
        every(1, ticks, (i) => {
          if (!e.isValid) { killVfx(sb); return false; }
          const r = 0.6 + (2.9 * i) / ticks;
          flyTo(sb, V.up(e.location, 4 + r));  // W2
          if (i === ticks - 1) killVfx(sb);
        });
        every(3, ticks / 3, (i) => {
          if (!e.isValid) return false;
          const r = 0.6 + (2.9 * i * 3) / ticks;
          const c = V.up(e.location, 4 + r);
          sphereFx(e.dimension, c, r, C.kameBlue, 10 + r * 6, 0.8, "orb", 0.3);
          fx(e.dimension, "orb", c, C.white, r * 1.6, 0.2);
          implode(e.dimension, c, C.kameBlue, 10, 8);
        });
        later(ticks, () => {
          if (!e.isValid) return;
          setPose(e, POSE.HURL);  // both arms hurl the Spirit Bomb down
          const c = V.up(e.location, 7.4);
          const tgt = alive(t) ? aim(t) : V.add(e.location, V.mul(e.getViewDirection(), 10));
          projectile(e, c, V.norm(V.sub(tgt, c)), { speed: 0.55, maxDist: 60, radius: 2.5, size: 6, color: C.kameBlue, core: C.white,
            homing: t, homingStrength: 0.05,
            explode: { radius: 7, dmg: 280, color: C.kameBlue, carve: 4, knock: 3 } });
          later(15, () => setPose(e, 0));
        });
      },
    },
  ],
};

const VEGETA = {
  name: "Vegeta", color: "§9", energy: 1000, regen: 14, energyName: "§bKI",
  dodge: () => 0.08,
  ego: 5,
  forms: [
    { label: "Base", power: 160 },
    { label: "Super Saiyan", power: 240, aura: C.gold },
    { label: "Super Saiyan 2", power: 285, aura: C.gold },
    { label: "Super Saiyan God", power: 460, aura: C.red, gate: true },
    { label: "Super Saiyan Blue", power: 600, aura: C.ssbBlue },
    { label: "Ultra Ego", power: 820, aura: C.ego },
  ],
  thresholds: [0.88, 0.75, 0.6, 0.45, 0.3],
  transformCd: 80,
  formSound: [null, "mob.enderdragon.growl", "mob.enderdragon.growl", "beacon.power", "beacon.power", "mob.wither.spawn"],
  abilities: [
    SIG.beam("finalgalick", "Final Galick Cannon", { cond: (e) => formOf(e) >= 4, say: "§9§lFINAL GALICK CANNON!", color: C.galick, aura: C.ssbBlue, width: 2.8, dmg: 150, charge: 18, pose: POSE.GALICK, fire: POSE.GALICK_FIRE, cd: 600, cost: 480 }),
    SIG.beam("atomic", "Atomic Blast", { cond: (e) => formOf(e) >= 1, say: "§e§lAtomic Blast!", color: C.kiYellow, width: 1.8, dmg: 70, charge: 10, pose: POSE.BIGBANG, fire: POSE.BIGBANG, cd: 300 }),
    SIG.drop("galaxy", "Galaxy Breaker", { cond: (e) => formOf(e) >= 4, say: "§9§lGALAXY BREAKER!", color: C.ssbBlue, dmg: 140, cd: 700, cost: 480 }),
    SIG.wave("barrier", "Energy Barrier", { say: "§e§lHaaa! §7— a dome of ki bursts out of him", color: C.kiYellow, radius: 5, dmg: 16, cd: 240 }),
    { id: "finalimpact", label: "Final Impact", cd: 300, cost: 200, min: 0, max: 16, weight: 5, cond: (e) => formOf(e) >= 4,
      run(e, s, t) {  // all his ki packed into one punch
        busy(s, 18); setPose(e, POSE.WINDUP); announce(e, "§9§lFINAL IMPACT!");
        chargeOrb(e, t, 8, C.ssbBlue, 0.4, 1.4, POSE.WINDUP);
        later(8, () => {
          if (!e.isValid || !alive(t)) return;
          afterimage(e); teleportNear(e, t, false, 1.3); setPose(e, POSE.HAYMAKER);
          deal(e, t, 60 * powerOf(e) / 100);
          explosion(e, aim(t), { radius: 3.5, dmg: 20 * powerOf(e) / 100, color: C.ssbBlue, knock: 2.8 });
          later(8, () => { if (e.isValid) setPose(e, 0); });
        });
      } },
    SIG.beam("gammaburst", "Gamma Burst Flash", { cond: (e) => formOf(e) >= 4, say: "§e§lGamma Burst Flash!", color: C.flash, aura: C.ssbBlue, width: 2.6, dmg: 140, charge: 16, pose: POSE.MASENKO, fire: POSE.BEAM_FIRE, cd: 600, cost: 460 }),
    SIG.rush("egorush", "Ultra Ego: Destruction Barrage", { cond: (e) => formOf(e) === 5, say: "§5§lThe more you hit me, the stronger I get!", color: C.ego, dmg: 12, finisher: 40, hits: 6, poses: [5, 6, 5, 6, 9, 10] }),
    {
      id: "barrage", label: "Ki Barrage", cd: 80, cost: 60, min: 3, max: 32, weight: 3,
      run(e, s, t) {
        busy(s, 18); setPose(e, POSE.VOLLEY);  // alternating palms, one blast per hand
        every(2, 8, () => {
          if (!alive(t) || !e.isValid) return false;
          face(e, aim(t));
          const { pos, dir } = handPos(e, t);
          const jit = { x: (Math.random() - 0.5) * 0.15, y: (Math.random() - 0.5) * 0.1, z: (Math.random() - 0.5) * 0.15 };
          projectile(e, pos, V.norm(V.add(dir, jit)), { speed: 1.6, maxDist: 34, radius: 0.9, size: 0.5, color: C.kiYellow, core: C.white,
            explode: { radius: 1.3, dmg: 6 * powerOf(e) / 100, color: C.kiYellow, knock: 0.4 } });
          sound(e.dimension, "mob.blaze.shoot", pos, 0.5, 1.7);
        });
        later(18, () => setPose(e, 0));
      },
    },
    {
      id: "galick", label: "Galick Gun", cd: 220, cost: 210, min: 5, max: 45, weight: 4,
      run(e, s, t) {
        busy(s, 44); face(e, aim(t));
        announce(e, "§dGalick...");
        chargeOrb(e, t, 22, C.galick, 0.3, 1.2, POSE.GALICK);  // twisted side-on, both palms back past the hip
        later(22, () => {
          if (!e.isValid) return;
          if (alive(t)) face(e, aim(t));
          setPose(e, POSE.GALICK_FIRE);
          announce(e, "§d§lGUN!! FIRE!!");
          beam(e, alive(t) ? t : e, { color: C.galick, width: 1.1 + 0.2 * formOf(e), dmg: 62 * powerOf(e) / 100, carve: 1, blast: 3 });
          later(18, () => setPose(e, 0));
        });
      },
    },
    {
      id: "bigbang", label: "Big Bang Attack", cd: 260, cost: 240, min: 4, max: 40, weight: 3,
      run(e, s, t) {
        busy(s, 20); face(e, aim(t)); setPose(e, POSE.BIGBANG);
        announce(e, "§b§lBig Bang Attack!");
        chargeOrb(e, t, 10, C.bigBang, 0.4, 1.2, POSE.BIGBANG);
        later(10, () => {
          if (!e.isValid) return;
          const tt = alive(t) ? t : e;
          const { pos, dir } = handPos(e, tt);
          sound(e.dimension, "mob.wither.shoot", pos, 1.5, 1);
          projectile(e, pos, dir, { speed: 1.1, maxDist: 42, radius: 1.3, size: 1.4, color: C.bigBang, core: C.white, trail: true,
            explode: { radius: 4.5, dmg: 85 * powerOf(e) / 100, color: C.bigBang, carve: 2, knock: 2 } });
          later(8, () => setPose(e, 0));
        });
      },
    },
    {
      id: "finalflash", label: "Final Flash", cd: 600, cost: 420, min: 6, max: 48, weight: 4,
      cond: () => true,
      run(e, s, t) {
        busy(s, 72); face(e, aim(t));
        announce(e, "§e§lFinal...");
        sound(e.dimension, "beacon.activate", e.location, 2, 0.8);
        chargeOrb(e, t, 45, C.flash, 0.4, 2.0, 1);
        setPose(e, 27);                                      // arms thrown wide while the ki gathers
        later(32, () => { if (e.isValid) setPose(e, POSE.FF_FIRE); });   // ...then the arms clap shut in front, palms stacked
        later(45, () => {
          if (!e.isValid) return;
          if (alive(t)) face(e, aim(t));
          announce(e, "§e§lFLASH!!");
          const f = formOf(e);
          beam(e, alive(t) ? t : e, { color: C.flash, width: 2.0 + 0.3 * f, length: 48, dmg: 150 * powerOf(e) / 100, carve: 2, blast: 5, ticks: 10, pitch: 0.6 });
          later(24, () => setPose(e, 0));
        });
      },
    },
    {
      id: "hakai", label: "Hakai", cd: 700, cost: 320, min: 0, max: 12, weight: 6,
      cond: (e) => formOf(e) === 5,
      run(e, s, t) {
        busy(s, 24); face(e, aim(t)); setPose(e, POSE.HAKAI);
        announce(e, "§5§lHakai!");
        sound(e.dimension, "mob.wither.ambient", e.location, 1.5, 0.6);
        later(8, () => {
          if (!e.isValid) return;
          const tt = alive(t) ? t : e;
          const { pos, dir } = handPos(e, tt);
          projectile(e, pos, dir, { speed: 0.9, maxDist: 16, radius: 1.2, size: 1.0, color: C.hakai, core: C.ego, solid: true, homing: t,
            onEnd(p) {
              // Destruction fails on someone stronger than the God of Destruction's student: it only scorches them
              if (alive(t) && V.dist(aim(t), p) < 3) deal(e, t, 210 * powerOf(e) / 100 * (powerOf(t) > powerOf(e) ? 0.3 : 1));
              for (let k = 0; k < 3; k++) sphereFx(e.dimension, p, 1 + k * 0.6, k % 2 ? C.ego : C.hakai, 14, 0.5, "orb_solid", 0.9);
              sound(e.dimension, "mob.wither.death", p, 0.8, 1.6);
            } });
          later(8, () => setPose(e, 0));
        });
      },
    },
    {
      id: "dash", label: "Dash", cd: 120, cost: 50, min: 10, max: 48, weight: 3,
      run(e, s, t) {
        busy(s, 12);
        if (teleportNear(e, t, false, 1.4)) punches(e, t, 2, 12 * powerOf(e) / 100, C.ssbBlue);
      },
    },
  ],
};

// Domain clash (Shinjuku): two domains opened against each other push at their boundary;
// the stronger one holds and the other shatters.
const activeDomains = new Map();
function domainOpened(e) {
  for (const [id, d] of activeDomains) if (now() > d.until || !alive(d.e) || !(DOMES.has(id) || DOMES.has(`shrine${id}`))) activeDomains.delete(id);
  for (const d of activeDomains.values()) {
    const o = d.e;
    if (o !== e && teamOf(o) && teamOf(o) !== teamOf(e) && V.dist(o.location, e.location) < 40) {
      activeDomains.set(e.id, { e, until: now() + DOMAIN_FX_TICKS });
      domainClash(e, o);
      return;
    }
  }
  activeDomains.set(e.id, { e, until: now() + DOMAIN_FX_TICKS });
  counterDomain(e);
}
function counterDomain(e) {
  let list = [];
  try { list = e.dimension.getEntities({ location: e.location, maxDistance: 30, families: ["anime_fighter"] }); } catch (err) { return; }
  for (const o of list) {
    if (o === e || !alive(o) || o.hasTag("ab_clone") || !teamOf(o) || teamOf(o) === teamOf(e)) continue;
    const os = state(o);
    if (now() < os.busyUntil || Math.random() > 0.6) continue;
    if (o.typeId === "ab:gojo" && os.energy >= 400 && now() >= os.burnoutUntil) {
      os.energy -= 400; later(4, () => { if (alive(o)) domain(o, os); }); return;
    }
    if (o.typeId === "ab:sukuna") {
      const shrine = FIGHTERS["ab:sukuna"].abilities.find((a) => a.id === "shrine");
      if (shrine && os.energy >= shrine.cost) { os.energy -= shrine.cost; later(4, () => { if (alive(o)) shrine.run(o, os); }); return; }
    }
  }
}
function domainClash(a, b) {
  const dim = a.dimension;
  announce(a, "§5§lDOMAIN CLASH! §7— the two domains push against each other");
  const winner = powerOf(a) >= powerOf(b) ? a : b;
  const loser = winner === a ? b : a;
  every(3, 10, (i) => {
    if (!a.isValid || !b.isValid) return false;
    const pa = a.location, pb = b.location;
    const mid = V.up(V.add(pa, V.mul(V.sub(pb, pa), 0.5 + (winner === a ? 1 : -1) * i * 0.02)), 1.5);
    fx(dim, "flash", mid, C.white, 4, 0.25);
    fx(dim, "shock_v", mid, C.purple, 6, 0.3);
    fx(dim, "streak", mid, i % 2 ? C.blood : C.void, 2, 0.4, { count: 12, speed: 10 });
    shake(dim, mid, 0.4, 0.25);
  });
  later(32, () => {
    if (!alive(loser)) return;
    state(loser).domainBroken = now() + 200;
    breakDome(loser.id, true); breakDome(`shrine${loser.id}`, true);
    screenFade(dim, loser.location, 40, 0.02, 0.05, 0.3, [255, 255, 255]);
    announce(loser, "§c§lThe domain shatters!");
    burst(dim, V.up(loser.location, 2), C.white, 40, 6, 0.4, 0.6);
    sound(dim, "random.glass", loser.location, 2, 0.6);
  });
}

function domain(e, s) {
  const dim = e.dimension;
  const center = V.up(e.location, 1);
  const R = 14;
  busy(s, 24); setPose(e, 26); slow(e, 20, 8);
  if (formOf(e) === 0) { try { e.triggerEvent("ab:form_1"); } catch (err) { /* ignore */ } }
  announce(e, "§b§lDomain Expansion: §f§lUnlimited Void");
  sound(dim, "mob.warden.sonic_boom", center, 2, 0.5);
  sound(dim, "ambient.weather.thunder", center, 1, 0.5);
  later(20, () => setPose(e, 0));
  const gojoPower = powerOf(e);
  const team = teamOf(e);
  drawInside(e, center, R);
  cinematic(e, 40, 6);
  const vfx = domainFx(e, "ab:domain_void", e.id);  // the dome itself (tools/domains.py), 40 s, shatters at the end
  domainOpened(e);
  if (vfx) domainField(e, s, e.id, center, { start: 120, r: R, pct: 1.0, burn: 160, void: true });
  every(4, 30, (i) => {
    if (!e.isValid || (state(e).domainBroken ?? 0) > now()) return false;
    if (i % 3 === 0) sphereFx(dim, center, R * 0.85, C.white, 8, 0.2, "orb", 0.6);
    if (i % 5 === 0) {
      let list = [];
      try { list = dim.getEntities({ location: center, maxDistance: R }); } catch (err) { /* ignore */ }
      for (const o of list) {
        if (!canHit(e, team, o) || domainAdapt(e, e.id, o)) continue;
        const ratio = clamp(gojoPower / powerOf(o), 0.25, 1);
        const ticks = Math.round(24 * ratio);
        if (isFighter(o)) { const os = state(o); os.stunUntil = Math.max(os.stunUntil, now() + ticks); setPose(o, 0); }
        slow(o, ticks, 255);
        try { o.addEffect("weakness", ticks, { amplifier: 255, showParticles: false }); } catch (err) { /* ignore */ }
        try { if (o.typeId === "minecraft:player") o.addEffect("darkness", 40, { amplifier: 0, showParticles: false }); } catch (err) { /* ignore */ }
        deal(e, o, 8 * gojoPower / 100, true);
        fx(dim, "orb", aim(o), C.white, 0.6, 0.6);
      }
    }
    if (i === 29 && !vfx) {
      s.burnoutUntil = now() + 160;
      announce(e, "§7Gojo: domain ended — §cburnout§7 (no techniques for 8s)");
    }
  });
}

const GOJO = {
  name: "Gojo", color: "§b", energy: 1500, regen: 25, energyName: "§dCE",
  infinity: true,
  dodge: () => 0,
  forms: [
    { label: "Blindfold", power: 100 },
    { label: "Six Eyes", power: 115, aura: null },
  ],
  thresholds: [0.75],
  formSound: [null, "beacon.activate"],
  abilities: [
    SIG.beam("maxred", "Reversal Red: Maximum", { cond: G(1), say: "§c§lReversal: §4§lRed — Maximum Output", color: C.red, width: 2.2, dmg: 110, charge: 10, pose: 25, cd: 420, cost: 280 }),
    SIG.ball("blueorbs", "Lapse Blue: Orbs", { say: "§9§lBlue. §7— three points of attraction", color: C.blue, count: 3, size: 1.1, dmg: 16, homing: true, cd: 220, pose: 25 }),
    SIG.rush("infinityrush", "Infinity Barrage", { say: "§b§lUntouchable. §7— he hits; nothing touches him", color: C.blue, dmg: 8, finisher: 30, hits: 6, poses: [5, 6, 7, 5, 6, 9] }),
    { id: "maxblue", label: "Lapse Blue: Maximum Output", cd: 360, cost: 240, min: 0, max: 20, weight: 5, cond: G(1),
      run(e, s, t) {  // everything nearby is dragged into one point and crushed
        busy(s, 26); setPose(e, POSE.HAKAI); announce(e, "§9§lCursed Technique Lapse: §1§lBlue — Maximum Output");
        const dim = e.dimension;
        const c = alive(t) ? V.up(t.location, 1.5) : V.add(e.location, V.mul(e.getViewDirection(), 6));
        const ball = spawnVfx(dim, 1, c, { slot: 5, size: 1.2, life: 40 });
        every(2, 12, () => {
          let list = []; try { list = dim.getEntities({ location: c, maxDistance: 12 }); } catch (err) { /* ignore */ }
          for (const x of list) if (canHit(e, teamOf(e), x)) { const d = V.norm(V.sub(c, x.location)); try { x.applyKnockback({ x: d.x * 1.0, z: d.z * 1.0 }, lowLift(0.2)); } catch (err) { /* ignore */ } }
          implode(dim, c, C.blue, 6, 14);
        });
        later(24, () => { killVfx(ball); explosion(e, c, { radius: 4, dmg: 60 * powerOf(e) / 100, color: C.blue, knock: 0.5, carve: 2 }); setPose(e, 0); });
      } },
    SIG.rush("gojobf", "Black Flash", { say: "§0§lBLACK FLASH! §7— Gojo's fist distorts space", color: C.haki, dmg: 10, finisher: 46, hits: 3, poses: [5, 6, 5] }),
    {
      id: "blue", label: "Blue", cd: 160, cost: 140, min: 3, max: 30, weight: 4, technique: true,
      run(e, s, t) {
        busy(s, 14); face(e, aim(t)); setPose(e, POSE.FINGER);
        announce(e, "§9§lCursed Technique Lapse: Blue");
        const dim = e.dimension;
        const center = V.up(t.location, 1.2);
        const team = teamOf(e);
        sound(dim, "mob.endermen.portal", center, 2, 0.5);
        carve(dim, center, 2);
        later(10, () => setPose(e, 0));
        const vb = spawnVfx(dim, 1, center, { slot: 5, size: 0.4, life: 60 });
        every(1, 8, (i) => vset(vb, "ab:size", 0.4 + i * 0.18));
        later(38, () => fadeVfx(vb, 1.8, 4));
        every(2, 20, (i) => {
          if (!e.isValid) return false;
          fx(dim, "orb", center, C.blue, 1.4, 0.2);
          fx(dim, "orb", center, C.white, 0.6, 0.2);
          for (let k = 0; k < 4; k++) {
            const a = i * 0.7 + k * (Math.PI / 2);
            fx(dim, "orb", V.add(center, { x: Math.cos(a) * 2, y: Math.sin(a * 0.5) * 0.6, z: Math.sin(a) * 2 }), C.blue, 0.35, 0.3);
          }
          implode(dim, center, C.blue, 5, 6);
          let list = [];
          try { list = dim.getEntities({ location: center, maxDistance: 7 }); } catch (err) { /* ignore */ }
          for (const o of list) {
            if (!canHit(e, team, o)) continue;
            const d = V.sub(center, o.location);
            const n = V.norm(d);
            try { o.applyKnockback({ x: n.x * 0.6, z: n.z * 0.6 }, lowLift(clamp(n.y * 0.4, 0, 0.3))); } catch (err) { /* ignore */ }
            if (i % 2 === 0) deal(e, o, 5 * powerOf(e) / 100);
          }
          if (i === 19) burst(dim, center, C.blue, 30, -3, 0.4, 0.5);
        });
      },
    },
    {
      id: "red", label: "Red", cd: 200, cost: 180, min: 3, max: 28, weight: 4, technique: true,
      run(e, s, t) {
        busy(s, 18); face(e, aim(t)); setPose(e, POSE.FINGER);
        announce(e, "§c§lReversed Cursed Technique: Red");
        chargeOrb(e, t, 10, C.red, 0.2, 0.7, POSE.FINGER);
        later(10, () => {
          if (!e.isValid) return;
          const tt = alive(t) ? t : e;
          const { pos, dir } = handPos(e, tt);
          sound(e.dimension, "mob.wither.shoot", pos, 1.5, 1.5);
          projectile(e, pos, dir, { speed: 1.8, maxDist: 32, radius: 1.1, size: 0.8, color: C.red, core: C.white, trail: true,
            explode: { radius: 3.5, dmg: 75 * powerOf(e) / 100, color: C.red, carve: 2, knock: 3.5 } });
          later(6, () => setPose(e, 0));
        });
      },
    },
    {
      // Shinjuku: the full incantation doubles the output — Hollow Purple at 200%
      id: "purple200", label: "Hollow Purple 200%", cd: 1400, cost: 520, min: 5, max: 60, weight: 6, technique: true,
      cond: (e) => formOf(e) === 1,
      run(e, s, t) {
        const dim = e.dimension;
        busy(s, 64); face(e, aim(t)); setPose(e, POSE.PURPLE_SPLIT); slow(e, 60, 8);
        ["§d§oNine ropes, polarized light...", "§d§o...crow and declaration...", "§d§o...between front and back.", "§5§lHollow Technique: Purple §d§l(200%)"]
          .forEach((txt, i) => later(i * 12, () => { if (e.isValid) announce(e, txt); }));
        chargeOrb(e, t, 44, C.purple, 0.4, 3.2, POSE.PURPLE_SPLIT);  // Blue in one hand, Red in the other
        later(44, () => { if (e.isValid) setPose(e, POSE.PURPLE_JOIN); });  // ...the hands meet and send it
        later(48, () => {
          if (!e.isValid) return;
          const tt = alive(t) ? t : e;
          const { pos, dir } = handPos(e, tt);
          sound(dim, "mob.warden.sonic_boom", pos, 3, 0.5);
          shake(dim, pos, 0.7, 0.7);
          projectile(e, pos, dir, { speed: 0.8, maxDist: 70, radius: 4.5, size: 9, color: C.purple, core: C.white, skin: FX2D_SKIN.hollow, fxSize: 7.5,
            pierce: true, carve: 5, dmg: 380 * powerOf(e) / 100 });
          later(14, () => { if (e.isValid) setPose(e, 0); });
        });
      },
    },
    {
      id: "purple", label: "Hollow Purple", cd: 600, cost: 420, min: 4, max: 60, weight: 7, technique: true,
      cond: () => true,
      run(e, s, t) {
        const dim = e.dimension;
        busy(s, 50); face(e, aim(t)); setPose(e, POSE.PURPLE_SPLIT); slow(e, 38, 8);  // Blue on one side, Red on the other
        later(32, () => { if (e.isValid) setPose(e, POSE.PURPLE_JOIN); });  // the hands swing together, then one sends it
        announce(e, "§5§lHollow Technique: Purple");
        sound(dim, "beacon.activate", e.location, 2, 0.5);
        const bb = spawnVfx(dim, 1, e.location, { slot: 5, size: 1.1, life: 50 });  // the painted Blue in one hand
        const rb = spawnVfx(dim, 1, e.location, { slot: 4, size: 1.1, life: 50 });  // the painted Red in the other
        every(2, 17, (i) => {
          if (!e.isValid) { killVfx(bb); killVfx(rb); return false; }
          const tt0 = alive(t) ? t : e;
          const hp0 = handPos(e, tt0), sd0 = sideOf(hp0.dir), k0 = 1 - i / 16;
          try { bb.teleport(V.add(hp0.pos, V.mul(sd0, 1.6 * k0))); rb.teleport(V.add(hp0.pos, V.mul(sd0, -1.6 * k0))); } catch (err) { /* ignore */ }
          if (i === 16) { killVfx(bb); killVfx(rb); }
          const tt = alive(t) ? t : e;
          const { pos, dir } = handPos(e, tt);
          const side = sideOf(dir);
          const k = 1 - i / 16;
          fx(dim, "orb", V.add(pos, V.mul(side, 1.6 * k)), C.blue, 0.9, 0.15);
          fx(dim, "orb", V.add(pos, V.mul(side, -1.6 * k)), C.red, 0.9, 0.15);
          if (i === 16) { burst2d(dim, pos, C.purple, 3, FX2D_SKIN.hollow); burst(dim, pos, C.purple, 12, 3, 0.5, 0.5); }  // they meet
        });
        later(36, () => {
          if (!e.isValid) return;
          const tt = alive(t) ? t : e;
          const { pos, dir } = handPos(e, tt);
          const f = formOf(e);
          sound(dim, "mob.warden.sonic_boom", pos, 2, 0.7);
          projectile(e, pos, dir, { speed: 0.9, maxDist: 60, radius: 2.2 + f, size: 4 + f * 1.5, color: C.purple, core: C.white, skin: FX2D_SKIN.hollow, fxSize: 4.6 + f * 1.2,
            pierce: true, carve: 2.5 + f, dmg: 220 * powerOf(e) / 100 });
          later(10, () => setPose(e, 0));
        });
      },
    },
    {
      id: "domain", label: "Domain Expansion", cd: 1800, cost: 800, min: 0, max: 13, weight: 6, technique: true,
      cond: () => true,
      run: (e, s) => domain(e, s),
    },
    {
      id: "rct", label: "Reverse Cursed Technique", cd: 400, cost: 200, min: 0, max: 64, weight: 5,
      cond: (e, s, c) => c.hp < 0.95,
      run(e, s) {
        busy(s, 10);
        const h = health(e);
        if (h) h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + 140));
        fx(e.dimension, "aura", e.location, C.heal, 1, 0.8, { count: 25 * fxLevel(), speed: 2 });
        sound(e.dimension, "random.levelup", e.location, 1, 1.4);
        announce(e, "§aGojo: Reverse Cursed Technique");
      },
    },
    {
      id: "tp", label: "Teleport", cd: 240, cost: 40, min: 12, max: 48, weight: 1, technique: true,
      run(e, s, t) { busy(s, 6); teleportNear(e, t, Math.random() < 0.5, 2); },
    },
  ],
};


// ------------------------------------------------------------------ shared helpers for the new characters
function lineHit(src, from, dir, reach, radius, dmg, opt = {}) {
  const hit = new Set();
  for (let s = 0.5; s <= reach; s += 0.6) hitArea(src, V.add(from, V.mul(dir, s)), radius, dmg, hit, opt);
  return hit.size;
}
// Rubber stretch attack: the arm/leg bone is scaled by the animation; the script hits along the line.
function stretch(e, s, t, o) {
  busy(s, o.ticks + 4); face(e, aim(t)); setPose(e, o.pose);
  if (o.say) announce(e, o.say);
  const hits = o.hits ?? 1;
  every(o.every ?? 2, hits, (i) => {
    if (!alive(t) || !e.isValid) return false;
    face(e, aim(t));
    const { pos, dir } = handPos(e, t);
    const reach = Math.max(o.reach, V.dist(pos, aim(t)) + 1.2);
    lineHit(e, pos, dir, reach, o.radius ?? 0.9, o.dmg * powerOf(e) / 100, { knock: o.knock ?? 0.6, lift: o.lift ?? 0.15 });
    const style = e.typeId === "ab:luffy" ? [null, "steam", null, "haki", "haki", "haki", "nika"][formOf(e)] : null;
    for (let k = 1; k <= reach; k += 1.5) {
      const q = V.add(pos, V.mul(dir, k));
      fx(e.dimension, "orb", q, o.trail ?? C.white, 0.25, 0.15);
      if (style === "steam") fx(e.dimension, "aura", V.up(q, -0.9), C.steam, 0.6, 0.5, { count: 2, speed: 1 });
      if (style === "haki") { fx(e.dimension, "orb", q, C.fire, 0.45, 0.25); fx(e.dimension, "orb_solid", q, C.black, 0.3, 0.2); }
    }
    if (style === "nika") { fx(e.dimension, "shock_v", aim(t), C.nika, 3.5, 0.4); for (let k = 0; k < 3; k++) fx(e.dimension, "flash", V.up(aim(t), 0.8 + k * 0.4), C.nika, 0.7, 0.4); }
    if (style === "haki") fx(e.dimension, "streak", aim(t), C.fire, 1.4, 0.35, { count: 10, speed: 9 });
    impact(e, t, o.strong || i === hits - 1, o.color ?? C.white, o.ground ? { ground: true } : undefined);
  });
  later(o.ticks, () => { if (e.isValid) setPose(e, 0); });
}
// the user (2.9.12): sword cuts follow a real swordsman's order (down one way, down the other way, across) instead of
// a random tilt each time; swordRoll(i) gives the i-th cut of a string, and a cut with no roll takes the next one
const SWORD_ROLLS = [-35, 35, 0];
let SLASH_SEQ = 0;
function swordRoll(i) { return SWORD_ROLLS[((i % 3) + 3) % 3]; }
function slashVfx(dim, pos, dir, color, size, roll, skin) {
  const v = spawnVfx(dim, 2, pos, { color, skin, size, dir, life: 30 });
  vset(v, "ab:roll", (((roll ?? swordRoll(SLASH_SEQ++)) % 360) + 360) % 360);
  return v;
}
// A flying slash (Dismantle, Getsuga, a Breathing form, Zoro's cuts): a painted 2D crescent that cuts everything it
// passes and flies to its range, then thins away; if it meets a wall it breaks on it (a burst and a cut in the ground).
// It cuts a line in the ground only for the arena-breaking techniques; otherwise it leaves a painted gash that fades.
// One of the Malevolent Shrine's cuts: Sukuna's approved rough pixel cut (fx2d skin "sukuna"), gone in 4 ticks.
function shrineCut(dim, p) {
  const d = V.norm({ x: Math.random() - 0.5, y: (Math.random() - 0.5) * 0.4, z: Math.random() - 0.5 });
  const v = slashVfx(dim, p, d, C.white, 1.6 + Math.random() * 0.8, undefined, FX2D_SKIN.sukuna);
  later(4, () => killVfx(v));
}
function flyingSlash(src, t, o) {
  const dim = src.dimension;
  const { pos, dir } = handPos(src, t);
  const skin = o.skin ?? cutSkin(src, o.color);
  const size = o.size ?? 1.2;
  const v = slashVfx(dim, pos, dir, o.color, size, o.roll, skin);
  flyVfx(v, pos, dir, 1.6, o.range ?? 20);  // W2
  const breaks = !!o.carve && breaksArena(src);
  let p = pos, d = 0;
  const hit = new Set();
  const steps = Math.ceil((o.range ?? 20) / 1.6);
  every(1, steps, (i) => {
    p = V.add(p, V.mul(dir, 1.6)); d += 1.6;
    flyTo(v, p);  // W2
    const n0 = hit.size;
    hitArea(src, p, 1.3, o.dmg, hit, { knock: 0.3 });
    if (hit.size > n0) burst2d(dim, p, o.color, 0.9 + size * 0.3, skin === FX2D_SKIN.yuji ? FX2D_SKIN.white : skin);
    if (breaks) carve(dim, p, 1, 12);
    else if (o.carve && i % 3 === 1) mark2d(dim, V.up(p, -1), "gash", 0.7 + size * 0.25, (Math.atan2(-dir.x, dir.z) * 180) / Math.PI + 90);
    if (solidAt(dim, p)) { burst2d(dim, p, o.color, 1 + size * 0.4, skin); flyStop(v); fadeVfx(v, size * VFX_SCALE, 3); return false; }
    if (d >= (o.range ?? 20)) { fadeVfx(v, size * VFX_SCALE, 4); return false; }
  });
  later(steps + 6, () => killVfx(v));
}
// Cleave / slash marks appearing ON the target.
function slashMarks(e, t, color, n, dmg) {
  every(2, n, (i) => {
    if (!alive(t)) return false;
    const c = aim(t);
    const v = slashVfx(t.dimension, c, w2CutDir(e, c), color, 0.9 + Math.random() * 0.5, swordRoll(i), cutSkin(e, color));  // W2: along the blow
    later(4, () => killVfx(v));
    deal(e, t, dmg);
    fx(t.dimension, "flash", c, color, 1.2, 0.15);
    fx(t.dimension, "streak", c, C.white, 1, 0.25, { count: 6, speed: 7 });
  });
}
// Two Conqueror's Haki users release at once: black lightning crackles between them without touching;
// the weaker will buckles and is frozen for a moment.
function hakiClash(a, b) {
  const dim = a.dimension;
  announce(a, "§0§lCONQUEROR'S HAKI CLASH! §4§l— the sky splits");
  const winner = powerOf(a) >= powerOf(b) ? a : b;
  const loser = winner === a ? b : a;
  every(2, 12, (i) => {
    if (!a.isValid || !b.isValid) return false;
    const pa = aim(a), pb = aim(b);
    for (let k = 0; k <= 8; k++) {
      const t = k / 8, j = (k % 2 ? 1 : -1) * 0.4 * Math.sin(i + k);
      fx(dim, "orb_solid", V.add(V.add(pa, V.mul(V.sub(pb, pa), t)), { x: j, y: Math.cos(i * 2 + k) * 0.4, z: -j }), k % 3 ? C.haki : C.red, 0.7, 0.25);
    }
    if (i % 3 === 0) { fx(dim, "flash", V.add(pa, V.mul(V.sub(pb, pa), 0.5)), C.red, 3, 0.2); shake(dim, pa, 0.3, 0.2); }
  });
  later(26, () => {
    if (!alive(loser)) return;
    const ls = state(loser);
    ls.stunUntil = Math.max(ls.stunUntil, now() + 30);
    announce(loser, "§7...overwhelmed by the stronger will.");
  });
}
function conqueror(e, s) {
  busy(s, 16); setPose(e, 22);  // haki pouring out: fists clenched, braced
  const dim = e.dimension, c = V.up(e.location, 1);
  announce(e, "§4§lConqueror's Haki!");
  try {  // a rival Conqueror (Zoro, King of Hell) answers in kind
    for (const o of dim.getEntities({ location: e.location, maxDistance: 25, families: ["anime_fighter"] })) {
      if (o.typeId === "ab:zoro" && formOf(o) === 1 && alive(o) && teamOf(o) && teamOf(o) !== teamOf(e)) {
        later(4, () => { if (alive(o) && e.isValid) { setPose(o, 22); hakiClash(e, o); later(18, () => { if (o.isValid) setPose(o, 0); }); } });
        break;
      }
    }
  } catch (err) { /* ignore */ }
  fx(dim, "shock", e.location, C.haki, 18, 0.8);
  fx(dim, "shock_v", c, C.haki, 10, 0.5);
  for (let k = 0; k < 14; k++) {
    const d = V.randSphere(); const p = V.add(c, V.mul({ x: d.x, y: Math.abs(d.y) * 0.4, z: d.z }, 2 + Math.random() * 6));
    fx(dim, "streak", p, k % 2 ? C.haki : C.black, 2.2, 0.35, { count: 4, speed: 10 });
  }
  shake(dim, c, 0.35, 0.5);
  const mine = powerOf(e);
  let list = [];
  try { list = dim.getEntities({ location: c, maxDistance: 14 }); } catch (err) { /* ignore */ }
  for (const o of list) {
    if (!canHit(e, teamOf(e), o)) continue;
    const ratio = powerOf(o) / mine;
    if (ratio < 0.35 && !isFighter(o)) { deal(e, o, 999, true); continue; }  // weak-willed creatures faint
    if (ratio < 0.8) { if (isFighter(o)) state(o).stunUntil = now() + 30; slow(o, 30, 255); deal(e, o, 20 * mine / 100); }
  }
  later(14, () => setPose(e, 0));
}

// ------------------------------------------------------------------ Itadori Yuji (three versions)
const yujiCommon = (bf) => ({
  id: "blackflash", label: "Black Flash", cd: 260, cost: 120, min: 0, max: 8, weight: 4,
  run(e, s, t) {
    busy(s, 12); setPose(e, POSE.HAYMAKER);
    if (V.dist(e.location, t.location) > 2.2) teleportNear(e, t, false, 1.3);
    later(3, () => {
      if (!alive(t)) return;
      const zone = (s.zoneUntil ?? 0) > now();
      const hitBF = Math.random() < (zone ? Math.min(0.75, bf * 2.2) : bf);
      if (hitBF) { s.zoneUntil = now() + 200; every(5, 40, () => { if (!alive(e) || (s.zoneUntil ?? 0) < now()) return false; fx(e.dimension, "streak", aim(e), Math.random() < 0.5 ? C.black : C.red, 0.7, 0.25, { count: 3, speed: 4 }); }); }
      deal(e, t, (hitBF ? 2.5 : 1) * 22 * powerOf(e) / 100);
      const c = aim(t);
      fx(e.dimension, "orb_solid", c, C.black, hitBF ? 2.2 : 1, 0.35);
      fx(e.dimension, "streak", c, hitBF ? C.red : C.ce, 1.8, 0.4, { count: hitBF ? 22 : 10, speed: 12 });
      fx(e.dimension, "streak", c, C.black, 1.6, 0.4, { count: hitBF ? 16 : 6, speed: 9 });
      if (hitBF) { fx(e.dimension, "shock_v", c, C.red, 5, 0.35); shake(e.dimension, c, 0.3, 0.3); screenFade(e.dimension, c, 30, 0.02, 0.06, 0.2, [70, 0, 0]); sound(e.dimension, "ab.blackflash", c, 2, 0.95 + Math.random() * 0.1); announce(e, "§0§l§kX§r §4§lBlack Flash §0§l§kX"); }
      try { const n = V.norm(V.sub(t.location, e.location)); t.applyKnockback({ x: n.x * 2.2, z: n.z * 2.2 }, lowLift(0.35)); } catch (err) { /* ignore */ }
      setPose(e, 0);
    });
  },
});
const divergent = {
  id: "divergent", label: "Divergent Fist", cd: 120, cost: 50, min: 0, max: 5, weight: 4,
  run(e, s, t) {
    busy(s, 14); setPose(e, POSE.HAYMAKER);
    if (V.dist(e.location, t.location) > 2.2) { afterimage(e); teleportNear(e, t, false, 1.4); }
    later(2, () => { if (!alive(t)) return; deal(e, t, 10 * powerOf(e) / 100); impact(e, t, false, C.ce); });
    later(8, () => {  // the delayed cursed-energy impact
      if (!alive(t)) return;
      deal(e, t, 14 * powerOf(e) / 100);
      fx(t.dimension, "shock_v", aim(t), C.ce, 3.5, 0.3);
      fx(t.dimension, "streak", aim(t), C.ce, 1.4, 0.35, { count: 12, speed: 9 });
      setPose(e, 0);
    });
  },
};
const YUJI = {
  name: "Itadori", color: "§d", energy: 600, regen: 10, energyName: "§dCE",
  dodge: () => 0.05,
  forms: [{ label: "Vessel", power: 45 }],
  thresholds: [], formSound: [null],
  abilities: [
    SIG.rush("lariat", "Lariat", { say: "§d§lLARIAT!", color: C.white, dmg: 6, finisher: 22, hits: 2, poses: [11, 31] }),
    SIG.rush("bfchain", "Black Flash Chain", { say: "§0§lBLACK FLASH! §c§lx4 — in the zone", color: C.haki, dmg: 12, finisher: 26, hits: 4, poses: [5, 6, 5, 9], cd: 400, cost: 200 }),
    SIG.rush("divergentrush", "Divergent Fist Barrage", { say: "§d§lDivergent Fist! §7— the cursed energy lands a beat late", color: C.ce, dmg: 6, finisher: 18, hits: 5, poses: [5, 6, 5, 6, 5] }),
    SIG.rush("slaughter", "Slaughter Demon", { say: "§c§lSlaughter Demon! §7— the knife from Nanami", color: C.blood, dmg: 6, finisher: 18, hits: 4, poses: [19, 28, 19, 5] }),divergent, yujiCommon(0.2), {
    id: "manji", label: "Manji Kick", cd: 140, cost: 40, min: 0, max: 4, weight: 3,
    run(e, s, t) { stretch(e, s, t, { pose: 7, ticks: 8, reach: 2.6, dmg: 16, color: C.ce, knock: 1.6, strong: true }); },
  }],
};
const YUJI_FINAL = {
  name: "Itadori", color: "§c", energy: 1200, regen: 22, energyName: "§dCE",
  dodge: () => 0.12,
  // Modulo: above Gojo (100/115) and Sukuna's True Form (145) with no contest; still under the top of the ladder
  // (Naruto's Six Paths / Baryon, Ichigo's True Bankai, the Saiyans' transformed forms)
  forms: [{ label: "Modulo (2086)", power: 190, aura: C.blood }],
  thresholds: [], formSound: [null],
  abilities: [
    SIG.rush("flowingred", "Flowing Red Scale", { say: "§c§lFlowing Red Scale! §7— his blood races", color: C.blood, dmg: 10, finisher: 34, hits: 5, poses: [5, 7, 6, 8, 9] }),
    divergent, yujiCommon(0.6), {
    id: "bloodmeteor", label: "Blood Meteorite", cd: 260, cost: 140, min: 3, max: 30, weight: 3,
    run(e, s, t) {  // his blood hardened into one dense ball in his hand, then thrown hard
      busy(s, 18); face(e, aim(t)); announce(e, "§4§lBlood Meteorite!");
      chargeOrb(e, t, 8, C.blood, 0.3, 0.9, 2);
      later(9, () => {
        if (!e.isValid) return;
        setPose(e, 4);
        const { pos, dir } = handPos(e, alive(t) ? t : e);
        sound(e.dimension, "mob.blaze.shoot", pos, 1.2, 0.7);
        projectile(e, pos, dir, { speed: 2.4, maxDist: 32, radius: 1.0, size: 1.0, color: C.blood, skin: FX2D_SKIN.blood, solid: true,
          explode: { radius: 1.6, dmg: 48 * powerOf(e) / 100, color: C.blood, knock: 1.8 },
          onEnd: (p) => mark2d(e.dimension, p, "splat", 1.4) });
        later(8, () => setPose(e, 0));
      });
    },
  }, {
    id: "bf7", label: "Black Flash x7", cd: 700, cost: 400, min: 0, max: 10, weight: 5,
    run(e, s, t) {
      busy(s, 30); announce(e, "§0§l§kX§r §4§lBlack Flash x7 §0§l§kX");
      every(4, 7, (i) => {
        if (!alive(t) || !e.isValid) return false;
        if (V.dist(e.location, t.location) > 2.4) teleportNear(e, t, i % 2 === 0, 1.3);
        face(e, aim(t)); setPose(e, i % 2 ? 6 : 5);
        deal(e, t, 2.5 * 9 * powerOf(e) / 100);
        const c = aim(t);
        fx(e.dimension, "orb_solid", c, C.black, 1.6, 0.3);
        fx(e.dimension, "streak", c, C.red, 1.6, 0.35, { count: 14, speed: 11 });
        fx(e.dimension, "shock_v", c, C.red, 3.5, 0.3);
        if (i === 6) { shake(e.dimension, c, 0.4, 0.4); setPose(e, 0); }
      });
    },
  }, {
    id: "dismantle", label: "Dismantle", cd: 120, cost: 120, min: 3, max: 24, weight: 4, technique: true,
    run(e, s, t) {
      busy(s, 14); setPose(e, POSE.FLICK_R); announce(e, "§c§lDismantle");
      every(3, 3, (i) => { if (!alive(t) || !e.isValid) return false; face(e, aim(t)); flyingSlash(e, t, { color: C.white, skin: FX2D_SKIN.yuji, size: 1.0, dmg: 16 * powerOf(e) / 100, range: 22, roll: 20 + i * 70, carve: true }); });
      later(12, () => setPose(e, 0));
    },
  }, {
    id: "cleave", label: "Cleave", cd: 220, cost: 160, min: 0, max: 4, weight: 4, technique: true,
    run(e, s, t) {
      busy(s, 16); setPose(e, POSE.FLICK_L); announce(e, "§c§lCleave");
      const h = health(t); const extra = h ? Math.min(8, h.effectiveMax * 0.01) : 0;  // Cleave adjusts to the target's toughness (capped)
      slashMarks(e, t, C.white, 5, (6 * powerOf(e) / 100) + extra);
      later(12, () => setPose(e, 0));
    },
  }, {
    id: "piercing", label: "Piercing Blood", cd: 200, cost: 140, min: 4, max: 40, weight: 3,
    run(e, s, t) {
      busy(s, 22); face(e, aim(t)); announce(e, "§4§lPiercing Blood");
      chargeOrb(e, t, 10, C.blood, 0.2, 0.6, 2);
      later(10, () => { if (!e.isValid) return; setPose(e, 1); beam(e, alive(t) ? t : e, { color: C.blood, skin: FX2D_SKIN.piercing, width: 0.5, length: 40, dmg: 55 * powerOf(e) / 100, ticks: 3, blast: 1.2, pitch: 1.6 }); later(8, () => setPose(e, 0)); });
    },
  }, {
    id: "supernova", label: "Supernova", cd: 300, cost: 180, min: 0, max: 14, weight: 3,
    run(e, s, t) {  // blood compressed into orbs round him, then burst: a spray of small blood pellets in every direction
      busy(s, 22); setPose(e, 3); announce(e, "§4§lSupernova");
      const dim = e.dimension;
      const orbs = [0, 1, 2, 3, 4].map(() => spawnVfx(dim, 1, V.up(e.location, 2.5), { skin: FX2D_SKIN.blood, size: 0.35, life: 40 }));
      every(1, 12, (i) => orbs.forEach((o, k) => {
        const a = k * 1.256 + i * 0.4;
        try { if (o && o.isValid) o.teleport(V.add(V.up(e.location, 1.6), { x: Math.cos(a) * 1.2, y: Math.sin(a * 2) * 0.3, z: Math.sin(a) * 1.2 })); } catch (err) { /* ignore */ }
      }));
      later(12, () => {
        orbs.forEach(killVfx);
        if (!e.isValid) return;
        setPose(e, 4);
        const c = V.up(e.location, 1.0), pw = powerOf(e) / 100;  // chest height: a pellet reaches a body (hit radius 1.2)
        sound(dim, "mob.slime.big", c, 1.4, 0.6);
        const shot = (dir) => projectile(e, V.add(c, V.mul(dir, 0.6)), dir,
          { speed: 1.3, maxDist: 14, radius: 1.2, size: 0.32, color: C.blood, skin: FX2D_SKIN.blood, pierce: true, dmg: 9 * pw });
        for (let k = 0; k < 14; k++) {  // all round him, like buckshot
          const a = (k / 14) * Math.PI * 2 + Math.random() * 0.2, y = (Math.random() - 0.4) * 0.5;
          shot(V.norm({ x: Math.cos(a), y, z: Math.sin(a) }));
        }
        if (alive(t)) {  // the densest part of the spray at whoever is in front of him
          const d0 = V.norm(V.sub(aim(t), c));
          for (let k = 0; k < 6; k++) shot(V.norm(V.add(d0, { x: (Math.random() - 0.5) * 0.25, y: (Math.random() - 0.5) * 0.15, z: (Math.random() - 0.5) * 0.25 })));
        }
        later(10, () => setPose(e, 0));
      });
    },
  }, {
    id: "rct", label: "Reverse Cursed Technique", cd: 500, cost: 300, min: 0, max: 64, weight: 5,
    cond: (e, s, c) => c.hp < 0.95,
    run(e, s) { busy(s, 10); const h = health(e); if (h) h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + 110)); fx(e.dimension, "aura", e.location, C.heal, 1, 0.8, { count: 22, speed: 2 }); announce(e, "§aItadori: Reverse Cursed Technique"); },
  }, {
    id: "domain", label: "Domain Expansion", cd: 1800, cost: 700, min: 0, max: 12, weight: 6, technique: true,
    cond: () => true,
    run(e, s, t) {
      busy(s, 20); setPose(e, 21); announce(e, "§f§lItadori: Domain Expansion");
      const dim = e.dimension, center = V.up(e.location, 1);
      drawInside(e, center, 12);
      cinematic(e, 40, 6);
      buildDome(e, center, 13, "minecraft:white_concrete", "minecraft:pearlescent_froglight", 104);
      domainOpened(e);
      fx(dim, "shock", e.location, C.white, 26, 1.2);
      every(4, 25, (i) => {
        if (!e.isValid) return false;
        sphereFx(dim, center, 12, { red: 0.95, green: 0.9, blue: 0.75 }, 30, 1.2, "orb", 0.5);
        if (i % 5 === 0) {
          let list = []; try { list = dim.getEntities({ location: center, maxDistance: 12 }); } catch (err) { /* ignore */ }
          for (const o of list) if (canHit(e, teamOf(e), o)) { deal(e, o, 9 * powerOf(e) / 100, true); fx(dim, "flash", aim(o), C.white, 1.4, 0.2); }
        }
        if (i === 24) s.burnoutUntil = now() + 140;
      });
      later(18, () => setPose(e, 0));
    },
  }],
};
function mahoragaWheel(e) {
  if (!e.isValid) return;
  const c = V.up(e.location, 2.9);
  for (let k = 0; k < 8; k++) {
    const a = (k / 8) * Math.PI * 2 + now() * 0.05;
    for (let r = 0.2; r <= 0.8; r += 0.3) fx(e.dimension, "orb", { x: c.x + Math.cos(a) * r, y: c.y, z: c.z + Math.sin(a) * r }, C.gold, 0.18, 0.5);
  }
  fx(e.dimension, "shock", c, C.gold, 2.2, 0.5);
  sound(e.dimension, "block.bell.hit", c, 0.8, 0.6);
}
function worldSlash(e, s, t) {
  busy(s, 34); setPose(e, POSE.SHRINE); slow(e, 30, 8);
  announce(e, "§f§lSukuna: §c§lWorld-Cutting Slash");
  const dim = e.dimension;
  later(18, () => {
    if (!e.isValid || !alive(t)) return;
    setPose(e, POSE.BIG_SLASH);
    const c = aim(t);
    const dir = V.norm(V.sub(c, aim(e)));
    for (let k = -3; k <= 3; k++) {
      const v = slashVfx(dim, V.add(c, V.mul(dir, k * 1.6)), dir, C.white, 3.2, 10);
      later(10, () => killVfx(v));
    }
    fx(dim, "flash", c, C.white, 6, 0.3);
    fx(dim, "streak", c, C.white, 3, 0.5, { count: 30, speed: 14 });
    shake(dim, c, 0.7, 0.6);
    deal(e, t, 160 * powerOf(e) / 100, true);  // cuts space itself: Infinity cannot stop it
    for (let k = 0; k < 10; k++) carve(dim, V.add(c, V.mul(dir, k - 5)), 1.3, 20);
    later(10, () => setPose(e, 0));
  });
}
const SUKUNA = {
  name: "Sukuna", color: "§4", energy: 1600, regen: 26, energyName: "§dCE",
  dodge: () => 0.1,
  forms: [
    { label: "In Yuji's body", power: 90, aura: C.haki },
    { label: "In Megumi's body (Ten Shadows)", power: 120, aura: C.haki },
    { label: "True Form (Heian)", power: 145, aura: C.blood },  // the King of Curses at full power: above Yuji alone (138), who won only with everyone together
  ],
  thresholds: [0.7, 0.4], transformCd: 120,
  formSound: [null, "mob.wither.spawn", "mob.enderdragon.growl"],
  abilities: [
    SIG.slash("web", "Dismantle: Web", { say: "§c§lDismantle: Web §7— the ground is cut in a net", color: C.red, count: 4, dmg: 14, size: 2.2, roll: 20, cd: 300, cost: 200, poses: [POSE.FLICK_R, POSE.FLICK_L] }),
    SIG.wave("maxelephant", "Max Elephant", { cond: G(1), say: "§9§lTen Shadows: Max Elephant! §7— a flood pours down", color: C.blue, radius: 6, dmg: 30, cd: 400, cost: 220 }),
    SIG.slash("dismantlebarrage", "Dismantle Barrage", { say: "§c§lDismantle. §7— cut after cut after cut", color: C.red, count: 6, dmg: 7, size: 1.6, cd: 240, poses: [POSE.FLICK_R, POSE.FLICK_L] }),
    { id: "mahoraga", label: "Ten Shadows: Mahoraga", cd: 1200, cost: 600, min: 0, max: 26, weight: 7,
      cond: (e) => G(1, 2)(e) && !petsOf(e, CR.mahoraga).length,
      run(e, s, t) {  // the strongest shikigami of the Ten Shadows fights beside him, and ADAPTS (summonMahoraga)
        busy(s, 34); setPose(e, 21); announce(e, "§f§lWith this treasure I summon... §lEight-Handled Sword Divergent Sila Divine General MAHORAGA!");
        summonMahoraga(e, t);
        shake(e.dimension, e.location, 0.3, 0.5);
        later(12, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "nue", label: "Ten Shadows: Nue", cd: 260, cost: 140, min: 0, max: 36, weight: 4, cond: G(1, 2),
      run(e, s, t) {  // the owl shikigami dives out of the sky wreathed in lightning
        busy(s, 16); setPose(e, 21); announce(e, "§b§lNue! §7— the shikigami dives, crackling with lightning");
        later(10, () => {
          if (!e.isValid || !alive(t)) return;
          const c = t.location;
          for (let y = 16; y > 0; y -= 1) fx(e.dimension, "orb", V.add(c, { x: Math.sin(y) * 0.6, y, z: Math.cos(y * 2) * 0.6 }), C.kameBlue, 1.4, 0.3);
          explosion(e, V.up(c, 1), { radius: 3, dmg: 34 * powerOf(e) / 100, color: C.kameBlue, knock: 1.6 });
          if (isFighter(t)) { const ts2 = state(t); ts2.stunUntil = Math.max(ts2.stunUntil, now() + 10); }
          setPose(e, 0);
        });
      } },
    SIG.rush("dogs", "Divine Dogs", { cond: G(1), say: "§8§lDivine Dogs! §7— the black and white wolves tear in", color: C.white, dmg: 7, finisher: 20, hits: 4, poses: [34, 34, 34, 34] }),yujiCommon(0.2), {
    id: "dismantle", label: "Dismantle", cd: 120, cost: 100, min: 3, max: 26, weight: 5, technique: true,
    run(e, s, t) {
      busy(s, 16); setPose(e, POSE.FLICK_R); announce(e, formOf(e) === 2 ? "§4§lDismantle §7(four arms)" : "§4§lDismantle");
      every(2, 5 + formOf(e) * 3, (i) => { if (!alive(t) || !e.isValid) return false; face(e, aim(t)); flyingSlash(e, t, { color: C.white, dmg: 15 * powerOf(e) / 100, range: 24, roll: i * 37, carve: true }); });
      later(12, () => setPose(e, 0));
    },
  }, {
    id: "cleave", label: "Cleave", cd: 180, cost: 140, min: 0, max: 4, weight: 4, technique: true,
    run(e, s, t) { busy(s, 16); setPose(e, POSE.FLICK_L); announce(e, "§4§lCleave"); const h = health(t); slashMarks(e, t, C.red, 6, 6 * powerOf(e) / 100 + (h ? Math.min(9, h.effectiveMax * 0.012) : 0)); later(12, () => setPose(e, 0)); },
  }, {
    id: "fuga", label: "Fuga", cd: 600, cost: 380, min: 3, max: 40, weight: 6, technique: true,
    cond: () => true,
    run(e, s, t) {
      // ■ Open: flame gathers in his hands and is drawn into a bow and arrow of fire; one arrow, then a dome of flame
      busy(s, 44); face(e, aim(t)); announce(e, "§6§l■ Open — Fuga");
      setPose(e, 20); slow(e, 30, 8);
      every(2, 13, (i) => {
        if (!e.isValid) return false;
        const d = V.norm(V.sub(alive(t) ? aim(t) : V.add(e.location, e.getViewDirection()), V.up(e.location, 1.4))), side = sideOf(d);
        const c = V.add(V.up(e.location, 1.4), V.mul(d, 0.8));
        for (let k = -4; k <= 4; k++) {  // the bow's arc of fire
          const a = k / 4;
          fx(e.dimension, "orb", V.add(V.add(c, V.mul(side, a * 1.3)), V.mul(d, (1 - a * a) * 0.5)), C.fire, 0.35, 0.25);
        }
        fx(e.dimension, "orb", V.sub(c, V.mul(d, 0.3 * i / 13)), C.flash, 0.4, 0.25);  // the arrow drawn back
      });
      later(26, () => {
        if (!e.isValid) return;
        const start = V.up(e.location, 1.4);
        const tgt = alive(t) ? aim(t) : V.add(start, V.mul(e.getViewDirection(), 20));
        projectile(e, start, V.norm(V.sub(tgt, start)), { speed: 1.6, maxDist: 48, radius: 1.2, size: 0.8, color: C.fire, trail: true,
          explode: { radius: 4, dmg: 70 * powerOf(e) / 100, color: C.fire, carve: 2, knock: 2.5 },
          onEnd(p) {  // the arrow detonates into a huge dome of fire that keeps burning
            const dim = e.dimension;
            every(3, 10, (i) => {
              sphereFx(dim, p, 3 + i * 0.6, i % 2 ? C.flash : C.fire, 26, 0.6, "orb", 0.5);
              if (i % 3 === 0 && e.isValid) hitArea(e, p, 9, 18 * powerOf(e) / 100, new Set(), { knock: 1, lift: 0.3 });
            });
            shake(dim, p, 0.7, 1.0); sound(dim, "random.explode", p, 2, 0.5);
          } });
        later(10, () => setPose(e, 0));
      });
    },
  }, {
    id: "rct", label: "Reverse Cursed Technique", cd: 400, cost: 250, min: 0, max: 64, weight: 5,
    cond: (e, s, c) => c.hp < 0.95,
    run(e, s) { busy(s, 10); const h = health(e); if (h) h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + 150)); fx(e.dimension, "aura", e.location, C.heal, 1, 0.8, { count: 22, speed: 2 }); },
  }, {
    id: "worldslash", label: "World-Cutting Slash", cd: 900, cost: 600, min: 0, max: 30, weight: 6, technique: true,
    cond: (e) => formOf(e) >= 1,
    run: (e, s, t) => worldSlash(e, s, t),
  }, {
    id: "shrine", label: "Malevolent Shrine", cd: 1800, cost: 800, min: 0, max: 14, weight: 7, technique: true,
    cond: () => true,
    run(e, s) {
      busy(s, 24); setPose(e, POSE.SHRINE);
      announce(e, "§4§lDomain Expansion: §c§lMalevolent Shrine");
      // One cast, two stages (tools/shrine_domain.py): a CLOSED barrier (dark crimson dome, the shrine inside) for
      // 6 s, then it cracks and breaks away and the OPEN domain is left, its cuts reaching much farther. The sure-hit
      // total is what it was before the barrier stage existed (20 cuts of 5% power): 10 inside the barrier (radius
      // 13), 10 in the open domain (radius 20). The shrine stands on to ~22 s and sinks.
      const dim = e.dimension, center = V.up(e.location, 1), R = 13, R_OPEN = 20, BARRIER = 120;
      sound(dim, "mob.warden.sonic_boom", center, 2, 0.4);
      fx(dim, "shock", e.location, C.blood, R * 2.4, 1.4);
      shake(dim, center, 0.5, 1);
      const key = `shrine${e.id}`;
      const fxv = domainFx(e, "ab:domain_shrine", key, e.getRotation().y);
      const mine = () => { const rec = DOMES.get(key); return !!rec && rec.fx === fxv && !!fxv && fxv.isValid; };
      cinematic(e, 44, 9);
      screenFade(dim, center, 40, 0.05, 0.2, 0.5, [90, 0, 0]);
      domainOpened(e);
      const at = (r) => V.add(center, { x: (Math.random() - 0.5) * r * 1.6, y: Math.random() * 3 - 0.5, z: (Math.random() - 0.5) * r * 1.6 });
      const sureHit = (r) => {
        let list = []; try { list = dim.getEntities({ location: center, maxDistance: r }); } catch (err) { /* ignore */ }
        for (const o of list) if (canHit(e, teamOf(e), o) && !domainAdapt(e, key, o)) { deal(e, o, 5 * powerOf(e) / 100, true); fx(dim, "flash", aim(o), C.white, 1, 0.12); }
      };
      const stage = (r, last) => (i) => {
        if (!e.isValid || (state(e).domainBroken ?? 0) > now()) return false;
        for (let k = 0; k < 2; k++) {
          const p = at(r);
          shrineCut(dim, p);
          if (Math.random() < 0.15) carve(dim, p, 1.2, 10);
        }
        if (i % 4 === 0) sureHit(r);
        if (last && i === 39 && !fxv) s.burnoutUntil = now() + 140;
      };
      every(3, 40, stage(R, false));   // inside the barrier
      later(BARRIER, () => {
        if (!e.isValid || (state(e).domainBroken ?? 0) > now()) return;
        if (fxv && mine()) {  // the barrier breaks: red shards, a crack of sound, the open domain
          vset(fxv, "ab:dphase", 2);
          sound(dim, "random.glass", center, 3, 0.4); sound(dim, "mob.warden.sonic_boom", center, 2, 0.6);
          shake(dim, center, 0.6, 0.6);
          screenFade(dim, center, 40, 0.02, 0.1, 0.4, [120, 0, 0]);
          for (let k = 0; k < 4; k++) burst2d(dim, V.add(center, { x: (Math.random() - 0.5) * 20, y: 4 + Math.random() * 6, z: (Math.random() - 0.5) * 20 }), C.blood, 3, FX2D_SKIN.red);
          announce(e, "§4§lThe barrier opens — §c§lthe shrine's cuts reach everything");
        }
        every(3, 40, stage(R_OPEN, true));   // the open domain
      });
      // after the sure-hit window the shrine stands on to the end of the domain (40 s): cuts keep flashing round it
      // (cosmetic only; at most one every 6 ticks, each gone in 4 ticks)
      if (fxv) domainField(e, s, key, center, { start: BARRIER + 120, r: R_OPEN, pct: 2.5, burn: 140 });
      if (fxv) later(BARRIER + 120, () => every(6, Math.floor((DOMAIN_FX_TICKS - BARRIER - 130) / 6), () => {
        if (!mine()) return false;
        shrineCut(dim, at(R_OPEN));
      }));
      later(20, () => setPose(e, 0));
    },
  }],
};

// ------------------------------------------------------------------ Monkey D. Luffy (all gears)
// forms: 0 base, 1 Gear 2, 2 Gear 3, 3 Gear 4 Boundman, 4 Gear 4 Snakeman, 5 Gear 4 Tankman, 6 Gear 5
const LUFFY = {
  name: "Luffy", color: "§c", energy: 1100, regen: 20, energyName: "§6HAKI",
  dodge: (e) => (formOf(e) === 6 ? 0.15 : formOf(e) === 4 ? 0.2 : 0.08),
  forms: [
    { label: "Base", power: 55 },
    { label: "Gear 2", power: 70, aura: C.steam },
    { label: "Gear 3", power: 76 },
    { label: "Gear 4: Boundman", power: 110, aura: C.steam },
    { label: "Gear 4: Snakeman", power: 118, aura: C.steam },
    { label: "Gear 4: Tankman", power: 122, aura: C.steam },
    { label: "Gear 5", power: 170, aura: C.nika },
  ],
  thresholds: [0.92, 0.82, 0.7, 0.5, 0.5, 0.5],
  transformCd: 70,
  nextForm: (f) => (f === 2 ? 3 + Math.floor(Math.random() * 3) : f >= 3 && f <= 5 ? 6 : f + 1),
  variants: [3, 4, 5],  // the three Gear 4 forms
  formSound: [null, "random.fizz", "random.fizz", "mob.enderdragon.growl", "mob.enderdragon.growl", "mob.enderdragon.growl", "ambient.weather.thunder"],
  abilities: [
    { id: "cannonball", label: "Gomu Gomu no Cannon Ball", cd: 320, cost: 160, min: 0, max: 18, weight: 9, cond: G(5),
      run(e, s, t) {  // Tankman: he swells even bigger, soaks up every blow — then lets it all out and fires himself at the enemy
        busy(s, 34); setPose(e, 22); announce(e, "§c§lGomu Gomu no... §4§lCANNON BALL!");
        s.tankAbsorbUntil = now() + 22;
        every(3, 7, (i) => { if (e.isValid) { ring(e.dimension, V.up(e.location, 1.4), 2.4 + i * 0.15, C.haki, 24, 0.4); smoke(e.dimension, V.up(e.location, 2.5), C.steam, 1, 0.8, 4 * fxLevel(), 0.5, 0.6, 0.6); } });
        later(22, () => {
          if (!e.isValid || !alive(t)) return;
          teleportNear(e, t, false, 1.6);
          setPose(e, 5);
          deal(e, t, 55 * powerOf(e) / 100); launch(e, t, 1.6);
          fx(e.dimension, "shock", t.location, C.haki, 9, 0.5); shake(e.dimension, t.location, 0.6, 0.5);
          sound(e.dimension, "random.explode", t.location, 1.2, 0.7);
        });
        later(32, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "bellybounce", label: "Tankman: Belly Bounce", cd: 220, cost: 100, min: 0, max: 9, weight: 7, cond: G(5),
      run(e, s, t) {  // he bounces high on his rubber belly and crashes down: a shock ring rolls across the ground
        busy(s, 20); setPose(e, 22); announce(e, "§c§lBoing!");
        try { e.applyKnockback({ x: 0, z: 0 }, 0.9); } catch (err) { try { e.applyKnockback(0, 0, 0, 0.9); } catch (err2) { /* ignore */ } }
        later(14, () => {
          if (!e.isValid) return;
          const c = e.location;
          ring(e.dimension, V.up(c, 0.2), 4, C.haki, 32, 0.6); ring(e.dimension, V.up(c, 0.2), 6.5, C.steam, 36, 0.5);
          hitArea(e, V.up(c, 0.8), 6.5, 24 * powerOf(e) / 100, new Set(), { knock: 2.6, lift: 0.5 });
          shake(e.dimension, c, 0.5, 0.4); setPose(e, 0);
        });
      } },
    { id: "jetpistol", label: "Jet Pistol", cd: 140, cost: 70, min: 0, max: 12, weight: 4, cond: G(1),
      run(e, s, t) { stretch(e, s, t, { pose: 13, ticks: 6, reach: 6, radius: 2, dmg: 34, color: C.white, knock: 2.6, strong: true, say: "§c§lGum-Gum JET PISTOL!" }); } },
    { id: "giantpistol", label: "Giant Pistol", cd: 220, cost: 140, min: 0, max: 12, weight: 4, cond: G(2),
      run(e, s, t) { stretch(e, s, t, { pose: 16, ticks: 14, reach: 7, radius: 3, dmg: 60, color: C.haki, knock: 3, strong: true, say: "§c§lGum-Gum GIANT PISTOL!" }); } },
    { id: "kongorgan", label: "Kong Organ", cd: 320, cost: 200, min: 0, max: 12, weight: 5, cond: G(3),
      run(e, s, t) {
        busy(s, 24); announce(e, "§8§lGum-Gum KONG ORGAN! §7— a barrage of giant haki fists");
        every(3, 6, (i) => { if (alive(t) && e.isValid) { setPose(e, i % 2 ? 13 : 16); deal(e, t, 12 * powerOf(e) / 100); fx(t.dimension, "shock_v", aim(t), C.haki, 3, 0.3); if (i === 5) launch(e, t, 1.25); } });
        later(20, () => { if (e.isValid) setPose(e, 0); });
      } },
    SIG.slash("dawnwhip", "Dawn Whip", { cond: G(6), say: "§f§lGum-Gum DAWN WHIP! §7— his leg stretches into a cartoon whip", color: C.nika, count: 2, dmg: 30, size: 2.6, cd: 260, pose: 17 }),
    SIG.rush("dawnrocket", "Dawn Rocket", { cond: G(6), say: "§f§lGum-Gum DAWN ROCKET!", color: C.nika, dmg: 14, finisher: 48, hits: 3, poses: [9, 9, 18] }),
    { id: "redhawk", label: "Red Hawk", cd: 200, cost: 120, min: 0, max: 10, weight: 5, cond: G(1),
      run(e, s, t) { stretch(e, s, t, { pose: 13, ticks: 10, reach: 6, radius: 2.2, dmg: 46, color: C.fire, knock: 2.6, strong: true, say: "§c§lGum-Gum RED HAWK!" });
        later(8, () => { if (alive(t)) explosion(e, aim(t), { radius: 2.5, dmg: 14 * powerOf(e) / 100, color: C.fire, knock: 1 }); }); } },
    SIG.rush("jetgatling", "Jet Gatling", { cond: G(1), say: "§c§lGum-Gum JET GATLING!", color: C.white, dmg: 5, finisher: 14, hits: 7, poses: [14, 14, 14, 14] }),
    { id: "culverin", label: "Culverin", cd: 220, cost: 140, min: 0, max: 12, weight: 5, cond: G(4),  // Snakeman: the Culverin snakes round corners
      run(e, s, t) { stretch(e, s, t, { pose: 13, ticks: 12, reach: 7, radius: 2.4, dmg: 60, color: C.haki, knock: 3, strong: true, say: "§8§lGum-Gum CULVERIN! §7— the punch that bends" }); } },
    SIG.rush("rhino", "Rhino Schneider", { cond: G(3), say: "§8§lGum-Gum RHINO SCHNEIDER!", color: C.haki, dmg: 10, finisher: 44, hits: 3, poses: [7, 12, 7], slam: true }),
    SIG.rush("blackmamba", "Black Mamba", { cond: G(4), say: "§8§lGum-Gum BLACK MAMBA! §7— punches that chase you round corners", color: C.haki, dmg: 6, finisher: 22, hits: 8, poses: [13, 14, 13, 14] }),
    { id: "pistol", label: "Gum-Gum Pistol", cd: 70, cost: 30, min: 2, max: 7, weight: 4, cond: G(0, 1),
      run(e, s, t) { const jet = formOf(e) === 1; stretch(e, s, t, { pose: 13, ticks: 8, reach: 6.5, dmg: jet ? 22 : 14, color: jet ? C.steam : C.white, knock: 1.4, strong: jet, say: jet ? "§c§lJet Pistol!" : "§c§lGum-Gum Pistol!" }); } },
    { id: "gatling", label: "Gum-Gum Gatling", cd: 130, cost: 60, min: 1, max: 6, weight: 4, cond: G(0, 1, 2),
      run(e, s, t) { const jet = formOf(e) === 1; stretch(e, s, t, { pose: 14, ticks: 22, hits: 10, every: 2, reach: 5, dmg: jet ? 5 : 3.5, color: jet ? C.steam : C.white, knock: 0.15, say: jet ? "§c§lJet Gatling!" : "§c§lGum-Gum Gatling!" }); } },
    { id: "bazooka", label: "Gum-Gum Bazooka", cd: 160, cost: 60, min: 1, max: 5, weight: 3, cond: G(0, 1, 2),
      run(e, s, t) { stretch(e, s, t, { pose: 15, ticks: 10, reach: 4.5, dmg: 20, color: C.white, knock: 3.2, lift: 0.5, strong: true, say: "§c§lGum-Gum Bazooka!" }); } },
    { id: "whip", label: "Gum-Gum Whip", cd: 110, cost: 30, min: 0, max: 5, weight: 3, cond: G(0, 1, 2),
      run(e, s, t) { stretch(e, s, t, { pose: 17, ticks: 8, reach: 4.5, radius: 1.6, dmg: formOf(e) === 6 ? 30 : 13, color: C.white, knock: 2, strong: true, say: formOf(e) === 6 ? "§f§lGum-Gum Dawn Whip!" : "§c§lGum-Gum Whip!" }); } },
    { id: "elephant", label: "Elephant Gun", cd: 220, cost: 150, min: 1, max: 6, weight: 5, cond: G(2),
      run(e, s, t) { stretch(e, s, t, { pose: 16, ticks: 14, reach: 5.5, radius: 2.2, dmg: 48, color: C.haki, knock: 3, lift: 0.4, strong: true, ground: true, say: "§8§lGum-Gum Elephant Gun!" }); } },
    { id: "kong", label: "Kong Gun", cd: 240, cost: 200, min: 1, max: 9, weight: 5, cond: G(3),
      run(e, s, t) {
        stretch(e, s, t, { pose: 16, ticks: 14, reach: 8, radius: 2.4, dmg: 70, color: C.haki, knock: 4, lift: 0.5, strong: true, say: "§4§lGum-Gum Kong Gun!" });
        later(4, () => { if (alive(t)) explosion(e, aim(t), { radius: 3, dmg: 20 * powerOf(e) / 100, color: C.haki, slot: 13, carve: 1, knock: 2 }); });
      } },
    { id: "leo", label: "Leo Bazooka", cd: 200, cost: 150, min: 0, max: 5, weight: 4, cond: G(3),
      run(e, s, t) { stretch(e, s, t, { pose: 15, ticks: 12, reach: 4.5, radius: 1.8, dmg: 45, color: C.haki, knock: 4.5, lift: 0.5, strong: true, say: "§4§lGum-Gum Leo Bazooka!" }); } },
    { id: "bound", label: "Bound", cd: 120, cost: 60, min: 3, max: 18, weight: 3, cond: G(3),
      run(e, s, t) {  // bouncing leap and slam
        busy(s, 16); afterimage(e);
        try { e.applyKnockback({ x: 0, z: 0 }, lowLift(1.2)); } catch (err) { /* ignore */ }
        later(10, () => { if (!alive(t) || !e.isValid) return; teleportNear(e, t, false, 1.5); explosion(e, t.location, { radius: 3, dmg: 30 * powerOf(e) / 100, color: C.haki, slot: 13, knock: 2.2 }); });
      } },
    { id: "cobra", label: "King Cobra", cd: 220, cost: 180, min: 2, max: 14, weight: 5, cond: G(4),
      run(e, s, t) {
        stretch(e, s, t, { pose: 13, ticks: 10, reach: 12, radius: 1.2, dmg: 60, color: C.haki, knock: 3, strong: true, say: "§4§lGum-Gum King Cobra!" });
        const { pos } = handPos(e, t);
        for (let k = 0; k < 10; k++) fx(e.dimension, "orb", V.add(pos, { x: Math.sin(k * 0.8) * 1.2, y: Math.cos(k * 0.5) * 0.4, z: 0 }), C.haki, 0.6, 0.4);
      } },
    { id: "python", label: "Python", cd: 160, cost: 120, min: 1, max: 10, weight: 4, cond: G(4),
      run(e, s, t) { stretch(e, s, t, { pose: 14, ticks: 18, hits: 6, every: 3, reach: 9, radius: 1.2, dmg: 12, color: C.haki, knock: 0.6, say: "§4§lGum-Gum Black Mamba!" }); } },
    { id: "cannon", label: "Tankman: Armament Belly Slam", cd: 160, cost: 120, min: 2, max: 14, weight: 4, cond: G(5),
      run(e, s, t) { busy(s, 14); afterimage(e); teleportNear(e, t, false, 1.2); later(2, () => { if (alive(t)) explosion(e, t.location, { radius: 3.5, dmg: 45 * powerOf(e) / 100, color: C.haki, slot: 13, knock: 4 }); }); announce(e, "§4§lTankman! §7— the haki-hardened belly crashes down"); } },
    { id: "conqueror", label: "Conqueror's Haki", cd: 900, cost: 200, min: 0, max: 14, weight: 3, cond: (e) => formOf(e) >= 2,
      run(e, s) { conqueror(e, s); } },
    { id: "bajrang", label: "Bajrang Gun", cd: 500, cost: 400, min: 2, max: 14, weight: 6, cond: G(6),
      run(e, s, t) {
        busy(s, 30); face(e, aim(t)); setPose(e, 18); slow(e, 26, 8);
        announce(e, "§f§lGum-Gum Bajrang Gun!");
        fx(e.dimension, "aura", e.location, C.nika, 1.4, 0.8, { count: 30, speed: 3 });
        later(18, () => {
          if (!alive(t) || !e.isValid) return;
          setPose(e, 16);
          explosion(e, t.location, { radius: 6, dmg: 150 * powerOf(e) / 100, color: C.nika, slot: 14, carve: 3, knock: 4 });
          fx(e.dimension, "shock", t.location, C.nika, 22, 1);
          later(8, () => setPose(e, 0));
        });
      } },
    { id: "lightning", label: "Grab Lightning", cd: 380, cost: 250, min: 5, max: 40, weight: 4, cond: G(6),
      run(e, s, t) {
        busy(s, 24); setPose(e, 3); announce(e, "§e§lLuffy grabs the lightning!");
        sound(e.dimension, "ambient.weather.thunder", e.location, 2, 1.4);
        chargeOrb(e, t, 12, C.flash, 0.4, 1.0, 3);
        later(12, () => { if (!e.isValid) return; setPose(e, 1); beam(e, alive(t) ? t : e, { color: C.flash, width: 0.8, length: 40, dmg: 90 * powerOf(e) / 100, ticks: 3, blast: 3.5, pitch: 1.8 }); later(8, () => setPose(e, 0)); });
      } },
    { id: "rubber", label: "Rubber Ground", cd: 360, cost: 200, min: 0, max: 12, weight: 4, cond: G(6),
      run(e, s) {
        busy(s, 14); setPose(e, 10); announce(e, "§f§lThe ground turns to rubber!");
        const dim = e.dimension;
        fx(dim, "shock", e.location, C.nika, 24, 1.1);
        let list = []; try { list = dim.getEntities({ location: e.location, maxDistance: 12 }); } catch (err) { /* ignore */ }
        for (const o of list) if (canHit(e, teamOf(e), o)) {
          try { o.applyKnockback({ x: 0, z: 0 }, lowLift(1.6)); } catch (err) { /* ignore */ }
          deal(e, o, 25 * powerOf(e) / 100);
          for (let k = 0; k < 4; k++) fx(dim, "flash", V.up(o.location, 2.4 + k * 0.4), C.nika, 0.8, 0.5);
        }
        later(12, () => setPose(e, 0));
      } },
    { id: "gigant", label: "Gigant", cd: 1400, cost: 300, min: 0, max: 24, weight: 4, cond: G(6),
      run(e, s) {
        busy(s, 10); announce(e, "§f§lLuffy grows giant!");
        try { e.triggerEvent("ab:gigant_on"); } catch (err) { /* ignore */ }
        fx(e.dimension, "shock", e.location, C.nika, 14, 0.8);
        s.gigantUntil = now() + 200;
        later(200, () => { try { if (e.isValid) e.triggerEvent("ab:gigant_off"); } catch (err) { /* ignore */ } });
      } },
  ],
};


// ------------------------------------------------------------------ Roronoa Zoro (Santoryu)
const ZORO = {
  name: "Zoro", color: "§a", energy: 1100, regen: 20, energyName: "§aSTAMINA",
  dodge: () => 0.12,
  forms: [
    { label: "Three Sword Style", power: 85 },
    { label: "King of Hell", power: 120, aura: C.haki },
  ],
  thresholds: [0.6], transformCd: 100,
  formSound: [null, "mob.wither.spawn"],
  abilities: [
    SIG.slash("pound108", "108 Pound Cannon", { say: "§a§lThree Sword Style: 108 POUND CANNON!", color: C.zoro, count: 1, dmg: 44, size: 3.0, range: 32, cd: 260, cost: 160, pose: 1 }),
    SIG.rush("toragari", "Tiger Hunt", { say: "§a§lThree Sword Style: TIGER HUNT!", color: C.zoro, dmg: 10, finisher: 40, hits: 2, poses: [3, 10], slam: true }),
    SIG.rush("ushibari", "Bull Needle", { say: "§a§lThree Sword Style: BULL NEEDLE!", color: C.zoro, dmg: 8, finisher: 36, hits: 2, poses: [11, 5] }),
    { id: "hiryu", label: "Flying Dragon Blaze", cd: 200, cost: 110, min: 0, max: 10, weight: 5,
      run(e, s, t) {  // a rising slash that sets the cut ablaze
        busy(s, 16); announce(e, "§a§lOne Sword Style: §6§lFlying Dragon Blaze! §7— Hiryu Kaen");
        afterimage(e); teleportNear(e, t, false, 1.4); setPose(e, 9);
        const v = slashVfx(e.dimension, aim(t), w2Tilt(e, t, -40), C.fire, 2, 90); later(5, () => killVfx(v));  // W2: a rising cut along the blow
        deal(e, t, 30 * powerOf(e) / 100);
        try { t.applyKnockback({ x: 0, z: 0 }, lowLift(1.0)); } catch (err) { /* ignore */ }
        every(8, 6, () => { if (!alive(t)) return false; deal(e, t, 3 * powerOf(e) / 100); fx(t.dimension, "aura", t.location, C.fire, 1, 0.5, { count: 8, speed: 1.4 }); });
        later(10, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "kokujo", label: "Black Rope Dragon Twister", cd: 280, cost: 160, min: 0, max: 4.7, weight: 5, cond: G(1),
      run(e, s, t) {  // a tornado of black haki slashes
        busy(s, 22); setPose(e, 24); announce(e, "§0§lNine Sword Style... §2§lBlack Rope Great Dragon Twister!");
        const dim = e.dimension;
        every(3, 6, (i) => { if (!e.isValid) return false; ring(dim, V.up(e.location, i * 0.6), 2 + i * 0.6, i % 2 ? C.haki : C.zoro, 24, 0.5); });
        hitArea(e, V.up(e.location, 1), 5.5, 40 * powerOf(e) / 100, new Set(), { knock: 1.6, lift: 1.2 });
        later(18, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "yakkodori", label: "Yakkodori", cd: 140, cost: 70, min: 0, max: 26, weight: 4,
      run(e, s, t) {
        busy(s, 12); setPose(e, 19); announce(e, "§a§lOne Sword Style: Yakkodori!");
        flyingSlash(e, t, { color: C.zoro, dmg: 26 * powerOf(e) / 100, range: 26, roll: 0, size: 1.6 });
        later(8, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "onigiri", label: "Oni Giri", cd: 120, cost: 60, min: 0, max: 8, weight: 4,
      run(e, s, t) {
        busy(s, 12); announce(e, "§a§lSantoryu: Oni Giri!"); setPose(e, POSE.ONIGIRI); afterimage(e);
        teleportNear(e, t, true, 1.6);
        later(2, () => { if (alive(t)) slashMarks(e, t, formOf(e) ? C.haki : C.zoro, 3, 9 * powerOf(e) / 100); });
        later(10, () => setPose(e, 0));
      } },
    { id: "tatsumaki", label: "Tatsumaki", cd: 220, cost: 120, min: 0, max: 6, weight: 3,
      run(e, s, t) {
        busy(s, 24); announce(e, "§a§lSantoryu: Tatsumaki!"); setPose(e, 24);
        const dim = e.dimension;
        every(2, 11, (i) => {
          if (!e.isValid) return false;
          const c = V.up(e.location, 1);
          for (let k = 0; k < 3; k++) {
            const a = i * 0.9 + k * 2.09;
            const v = slashVfx(dim, V.add(c, { x: Math.cos(a) * 2.2, y: i * 0.25, z: Math.sin(a) * 2.2 }), { x: -Math.sin(a), y: 0.3, z: Math.cos(a) }, C.zoro, 0.8, 0);
            later(3, () => killVfx(v));
          }
          fx(dim, "aura", e.location, C.zoro, 1, 0.5, { count: 10, speed: 3 });
          let list = []; try { list = dim.getEntities({ location: c, maxDistance: 5 }); } catch (err) { /* ignore */ }
          for (const o of list) if (canHit(e, teamOf(e), o)) { deal(e, o, 4 * powerOf(e) / 100); try { o.applyKnockback({ x: 0, z: 0 }, lowLift(0.35)); } catch (err) { /* ignore */ } }
          if (i === 10) setPose(e, 0);
        });
      } },
    { id: "phoenix", label: "36 Pound Phoenix", cd: 140, cost: 80, min: 0, max: 30, weight: 4,
      run(e, s, t) {
        busy(s, 14); setPose(e, 19); announce(e, "§a§lSanjuroku Pound Ho!");
        flyingSlash(e, t, { color: formOf(e) ? C.haki : C.zoro, dmg: 30 * powerOf(e) / 100, range: 28, roll: 10, carve: true, size: 1.5 });
        later(8, () => { if (e.isValid) flyingSlash(e, t, { color: C.zoro, dmg: 18 * powerOf(e) / 100, range: 26, roll: 170, size: 1.2 }); setPose(e, 0); });
      } },
    { id: "shishi", label: "Shishi Sonson", cd: 160, cost: 70, min: 0, max: 10, weight: 4,
      run(e, s, t) {
        busy(s, 12); announce(e, "§a§lShishi Sonson!"); setPose(e, 19); afterimage(e);
        teleportNear(e, t, true, 2);
        later(1, () => {
          if (!alive(t)) return;
          deal(e, t, 45 * powerOf(e) / 100);
          const v = slashVfx(t.dimension, aim(t), V.norm(V.sub(aim(t), aim(e))), C.white, 2.2, 0);
          later(5, () => killVfx(v));
          fx(t.dimension, "flash", aim(t), C.zoro, 3, 0.2);
          setPose(e, 0);
        });
      } },
    { id: "asura", label: "Kyutoryu Asura", cd: 600, cost: 300, min: 0, max: 12, weight: 5,
      run(e, s, t) {
        busy(s, 34); setPose(e, 21); announce(e, "§2§lKyutoryu: §4§lAsura — Ichibugin!");
        const dim = e.dimension;
        every(2, 8, () => {  // the three-headed, six-armed demon illusion
          if (!e.isValid) return false;
          for (const sx of [-1.4, 0, 1.4]) fx(dim, "orb_solid", V.add(e.location, { x: sx, y: 2.6, z: 0 }), C.haki, 0.9, 0.4);
          for (const sx of [-2, -1.6, -1.2, 1.2, 1.6, 2]) fx(dim, "orb", V.add(e.location, { x: sx, y: 1.6 + Math.abs(sx) * 0.2, z: 0 }), C.zoro, 0.5, 0.4);
          fx(dim, "aura", e.location, C.haki, 1.4, 0.6, { count: 12, speed: 2 });
        });
        later(16, () => {
          if (!e.isValid || !alive(t)) return;
          afterimage(e); teleportNear(e, t, true, 2); setPose(e, POSE.ONIGIRI);
          slashMarks(e, t, C.zoro, 9, 10 * powerOf(e) / 100);
          later(16, () => setPose(e, 0));
        });
      } },
    { id: "rengoku", label: "Purgatory Oni Giri", cd: 280, cost: 180, min: 0, max: 12, weight: 5, cond: (e) => formOf(e) === 1,
      run(e, s, t) {
        busy(s, 16); setPose(e, 1); announce(e, "§4§lSantoryu: Rengoku Oni Giri! §7— Purgatory");
        afterimage(e); teleportNear(e, t, true, 1.8);
        later(2, () => {
          if (!alive(t) || !e.isValid) return;
          setPose(e, 19);
          slashMarks(e, t, C.haki, 3, 15 * powerOf(e) / 100);
          fx(t.dimension, "aura", t.location, C.fire, 1.6, 0.7, { count: 18, speed: 2.5 });   // the slashes leave dark flames behind
          every(8, 4, () => { if (alive(t)) { deal(e, t, 3 * powerOf(e) / 100); fx(t.dimension, "orb_solid", V.up(t.location, 1.2), C.haki, 1.2, 0.5); } });
          later(10, () => { if (e.isValid) setPose(e, 0); });
        });
      } },
    { id: "sanzen", label: "Three Thousand Worlds", cd: 500, cost: 350, min: 0, max: 20, weight: 6, cond: (e) => formOf(e) === 1,
      run(e, s, t) {
        busy(s, 26); setPose(e, 1); announce(e, "§0§lKing of Hell — §4§lSanzen Sekai!");
        const dim = e.dimension;
        later(10, () => {
          if (!e.isValid || !alive(t)) return;
          const dir = V.norm(V.sub(aim(t), aim(e)));
          afterimage(e); teleportNear(e, t, true, 2.2); setPose(e, POSE.ONIGIRI);  // the cut lands as he dashes through
          for (let k = -2; k <= 2; k++) { const v = slashVfx(dim, V.add(aim(t), V.mul(dir, k * 1.2)), dir, C.haki, 2.6, 30 + k * 25); later(8, () => killVfx(v)); }
          deal(e, t, 120 * powerOf(e) / 100);
          fx(dim, "flash", aim(t), C.white, 5, 0.25);
          fx(dim, "streak", aim(t), C.haki, 2.4, 0.5, { count: 26, speed: 13 });
          shake(dim, aim(t), 0.5, 0.5);
          later(8, () => setPose(e, 0));
        });
      } },
  ],
};

// ------------------------------------------------------------------ Frieza
const FRIEZA = {
  name: "Frieza", color: "§5", energy: 1300, regen: 22, energyName: "§bKI",
  dodge: () => 0.12,
  forms: [
    { label: "Final Form", power: 220 },
    { label: "Golden Frieza", power: 650, aura: C.gold },
    { label: "Black Frieza", power: 1650, aura: { red: 0.66, green: 0.3, blue: 0.86 } },  // black smoke core (aura()), violet edge  // manga: beyond Ultra Instinct Goku and Ultra Ego Vegeta together
  ],
  thresholds: [0.6, 0.4], transformCd: 100,
  formSound: [null, "beacon.power", "mob.wither.spawn"],
  abilities: [
    SIG.beam("blackbeam", "Black Death Beam", { say: "§0§lDeath Beam. §7— black lightning", color: C.void, dmg: 70, width: 0.8, length: 48, charge: 4, cd: 160, cost: 120, cond: G(2), pose: POSE.FINGER, fire: POSE.FINGER }),
    SIG.strike("blackchop", "Black Frieza: One Blow", { say: "§0§l...", color: C.void, blast: true, hits: 1, dmg: 80, cd: 220, cost: 150, poses: [19], launch: 1.2, cond: G(2), weight: 7 }),
    SIG.wave("blackwave", "Black Frieza: Black Storm", { say: "§0§lDeath Storm. §7— the ground blackens", color: C.void, radius: 8, dmg: 60, cd: 360, cost: 220, cond: G(2) }),
    SIG.slash("deathwave", "Death Wave", { say: "§5§lDeath Wave. §7— a flick of the finger", color: C.death, count: 2, dmg: 24, size: 2.0, poses: [POSE.FLICK_R, POSE.FLICK_L] }),
    SIG.wave("deathstorm", "Death Storm", { say: "§5§lDeath Storm! §7— the ground explodes all round him", color: C.death, radius: 6, dmg: 26, cd: 300 }),
    SIG.ball("deathchaser", "Death Chaser", { say: "§5§lYou can run... §7— a homing ball of death", color: C.death, count: 2, size: 1.2, dmg: 24, homing: true, cd: 240 }),
    { id: "supernova", label: "Supernova", cd: 700, cost: 500, min: 0, max: 40, weight: 6, cond: G(1),
      run(e, s, t) {  // a giant golden-orange sun raised on one finger
        busy(s, 34); setPose(e, 23); announce(e, "§6§lSUPERNOVA! §7— this planet ends here");
        const dim = e.dimension;
        const ball = spawnVfx(dim, 1, V.up(e.location, 5), { slot: 11, size: 0.4, life: 60 });
        every(1, 22, (i) => { vset(ball, "ab:size", 0.4 + i * 0.12); try { if (ball?.isValid && e.isValid) ball.teleport(V.up(e.location, 5)); } catch (err) { /* ignore */ } });
        later(22, () => {
          killVfx(ball);
          if (!e.isValid) return;
          setPose(e, POSE.HURL_ONE);  // the sun is flicked down off one finger
          const start = V.up(e.location, 5);
          const tgt = alive(t) ? aim(t) : V.add(e.location, V.mul(e.getViewDirection(), 12));
          projectile(e, start, V.norm(V.sub(tgt, start)), { speed: 0.8, maxDist: 50, radius: 2.6, size: 3.6, color: C.fire, slot: 11,
            explode: { radius: 7, dmg: 150 * powerOf(e) / 100, color: C.fire, carve: 3, knock: 3 } });
          later(10, () => { if (e.isValid) setPose(e, 0); });
        });
      } },
    { id: "psychobomb", label: "Death Psycho Bomb", cd: 260, cost: 140, min: 0, max: 24, weight: 4,
      run(e, s, t) {  // a pointed finger plants the energy inside the target — then it detonates
        busy(s, 12); face(e, aim(t)); setPose(e, 4); announce(e, "§5§lDeath Psycho Bomb. §7— you're already a bomb");
        if (!alive(t)) return;
        every(3, 6, () => { if (alive(t)) fx(t.dimension, "aura", t.location, C.death, 1.2, 0.5, { count: 10, speed: 1 }); });
        later(18, () => { if (alive(t)) explosion(e, aim(t), { radius: 2.8, dmg: 56 * powerOf(e) / 100, color: C.death, knock: 2 }); if (e.isValid) setPose(e, 0); });
      } },
    { id: "deathbeam", label: "Death Beam", cd: 60, cost: 40, min: 0, max: 40, weight: 4,
      run(e, s, t) {
        busy(s, 10); face(e, aim(t)); setPose(e, POSE.FINGER);
        beam(e, t, { color: C.death, width: 0.22 + formOf(e) * 0.1, length: 40, dmg: 28 * powerOf(e) / 100, ticks: 2, blast: 1.2, pitch: 2 });
        later(6, () => setPose(e, 0));
      } },
    { id: "barrage", label: "Death Beam Barrage", cd: 160, cost: 120, min: 0, max: 40, weight: 3,
      run(e, s, t) {
        busy(s, 16); setPose(e, POSE.FINGER); announce(e, "§5§lDeath Beam!");
        every(3, 5, () => { if (!alive(t) || !e.isValid) return false; face(e, aim(t)); beam(e, t, { color: C.death, width: 0.2, length: 40, dmg: 14 * powerOf(e) / 100, ticks: 2, blast: 0.8, pitch: 2.2 }); });
        later(15, () => setPose(e, 0));
      } },
    { id: "deathball", label: "Death Ball", cd: 600, cost: 400, min: 0, max: 40, weight: 4,
      run(e, s, t) {
        busy(s, 52); setPose(e, 23); slow(e, 44, 8); announce(e, "§6§lDeath Ball!");
        const dim = e.dimension;
        const ball = spawnVfx(dim, 1, V.up(e.location, 3.2), { slot: 11, size: 3.81 / VFX_SCALE, life: 60 });
        growVfx(ball, 40, 0.3 / 3.81); flyVfx(ball, V.up(e.location, 3.2), { x: 0, y: 1, z: 0 }, 0.04, 1.6);  // W2: rises and swells on the client
        every(1, 40, (i) => { if (!e.isValid) { killVfx(ball); return false; } flyTo(ball, V.up(e.location, 3.2 + i * 0.04)); });
        later(40, () => {
          killVfx(ball);
          if (!e.isValid) return;
          setPose(e, POSE.HURL_ONE);  // the Death Ball is flicked down off one finger
          const c = V.up(e.location, 4.8);
          const tgt = alive(t) ? aim(t) : V.add(e.location, V.mul(e.getViewDirection(), 10));
          projectile(e, c, V.norm(V.sub(tgt, c)), { speed: 0.6, maxDist: 50, radius: 2.4, size: 5.6, color: C.fire, slot: 11, homing: t, homingStrength: 0.05,
            explode: { radius: 7, dmg: 220 * powerOf(e) / 100, color: C.fire, carve: 4, knock: 3 } });
          later(10, () => setPose(e, 0));
        });
      } },
    { id: "saucer", label: "Death Saucer", cd: 220, cost: 120, min: 0, max: 30, weight: 3,
      run(e, s, t) {
        busy(s, 14); setPose(e, 23); announce(e, "§d§lDeath Saucer!");
        later(6, () => { if (!e.isValid) return; setPose(e, POSE.HURL_ONE);
          flyingSlash(e, t, { color: C.death, dmg: 40 * powerOf(e) / 100, range: 30, roll: 0, size: 1.3, carve: true });
          later(4, () => { if (e.isValid) flyingSlash(e, t, { color: C.death, dmg: 40 * powerOf(e) / 100, range: 30, roll: 0, size: 1.3 }); setPose(e, 0); }); });
      } },
    { id: "nova", label: "Nova Strike", cd: 200, cost: 150, min: 0, max: 25, weight: 3,
      run(e, s, t) {
        busy(s, 14); announce(e, "§5§lNova Strike!");
        fx(e.dimension, "aura", e.location, C.death, 1.4, 0.6, { count: 20, speed: 3 });
        every(1, 6, (i) => {
          if (!alive(t) || !e.isValid) return false;
          const step = V.add(e.location, V.mul(V.sub(t.location, e.location), 0.4));
          try { e.teleport(step, { facingLocation: aim(t) }); } catch (err) { /* ignore */ }
          fx(e.dimension, "orb", V.up(e.location, 1), C.death, 1.6, 0.4);
          if (i === 5) explosion(e, aim(t), { radius: 3, dmg: 50 * powerOf(e) / 100, color: C.death, slot: 15, knock: 3 });
        });
      } },
    { id: "telekinesis", label: "Telekinesis", cd: 260, cost: 140, min: 0, max: 30, weight: 3,
      run(e, s, t) {
        busy(s, 22); setPose(e, 4); announce(e, "§5Frieza lifts his enemy with telekinesis");
        try { t.applyKnockback({ x: 0, z: 0 }, lowLift(1.4)); } catch (err) { /* ignore */ }
        every(2, 6, () => { if (alive(t)) fx(t.dimension, "orb", aim(t), C.death, 1.2, 0.3); });
        later(14, () => {
          if (!alive(t)) return;
          try { t.applyKnockback({ x: 0, z: 0 }, lowLift(-2)); } catch (err) { /* ignore */ }
          deal(e, t, 40 * powerOf(e) / 100);
          fx(t.dimension, "shock", t.location, C.death, 6, 0.5);
          setPose(e, 0);
        });
      } },
    { id: "goldbeam", label: "Golden Death Beam", cd: 300, cost: 250, min: 0, max: 45, weight: 5, cond: (e) => formOf(e) === 1,
      run(e, s, t) {
        busy(s, 22); face(e, aim(t)); setPose(e, POSE.FINGER); announce(e, "§6§lGolden Frieza: §5§lDeath Beam!");
        chargeOrb(e, t, 8, C.death, 0.2, 0.6, POSE.FINGER);
        later(8, () => { if (!e.isValid) return; beam(e, alive(t) ? t : e, { color: C.death, width: 0.8, length: 45, dmg: 120 * powerOf(e) / 100, ticks: 3, blast: 4, carve: 1, pitch: 1.6 }); later(8, () => setPose(e, 0)); });
      } },
  ],
};


// ------------------------------------------------------------------ Naruto (style 2: four ages)
function poof(e) {
  if (!e || !e.isValid) return;
  try {
    burst(e.dimension, V.up(e.location, 1), C.white, 18, 2.5, 0.6, 0.6);
    fx(e.dimension, "aura", e.location, C.white, 1.4, 0.7, { count: 14 * fxLevel(), speed: 1.5 });
    sound(e.dimension, "random.pop", e.location, 1, 0.8);
  } catch (err) { /* ignore */ }
  try { e.remove(); } catch (err) { /* ignore */ }
}
// Shadow Clone Jutsu: real fighters on the same team that vanish in smoke at the first hit.
function shadowClones(e, s, n, life = 220) {
  const team = teamOf(e);
  if (!team) return 0;
  s.clones = (s.clones ?? []).filter((c) => c.isValid);
  let made = 0;
  for (let i = 0; i < n && s.clones.length < 3; i++) {
    const a = Math.random() * Math.PI * 2;
    const pos = V.add(e.location, { x: Math.cos(a) * 1.8, y: 0, z: Math.sin(a) * 1.8 });
    let c;
    try { c = e.dimension.spawnEntity(e.typeId, pos); } catch (err) { break; }
    try {
      c.addTag("ab_clone");
      const cs = state(c);
      cs.cloneUntil = now() + life; cs.owner = e.id;
      setTeam(c, team);
      const f = formOf(e);
      if (f) c.triggerEvent(`ab:form_${f}`);
    } catch (err) { /* ignore */ }
    burst(e.dimension, V.up(pos, 1), C.white, 14, 2, 0.6, 0.6);
    s.clones.push(c);
    made++;
  }
  return made;
}
const cloneJutsu = (n, say = "§6§lShadow Clone Jutsu!") => ({
  id: "clones", label: "Shadow Clone Jutsu", cd: 360, cost: 120, min: 0, max: 30, weight: 3,
  run(e, s) {
    busy(s, 14); setPose(e, 35); announce(e, say);
    later(6, () => { if (e.isValid) shadowClones(e, s, n); });
    later(14, () => { if (e.isValid) setPose(e, 0); });
  },
});
// Valley of the End: Sasuke meets a Rasengan with a Chidori; the two collide halfway and the stronger pushes through.
function rasenganVsChidori(n, sk, o) {
  const ns = state(n), ss = state(sk);
  busy(ns, 30); busy(ss, 30);
  announce(n, "§b§lRASENGAN! §f§l— §b§lCHIDORI!");
  chargeOrb(n, sk, 12, C.blue, 0.3, o.size, POSE.RASENGAN);
  chargeOrb(sk, n, 12, C.kameBlue, 0.4, 1.1, POSE.CHIDORI);
  later(12, () => {
    if (!alive(n) || !alive(sk)) return;
    const a = n.location, b = sk.location;
    const mid = V.add(a, V.mul(V.sub(b, a), 0.5));
    try { n.teleport(V.add(a, V.mul(V.sub(b, a), 0.38)), { facingLocation: aim(sk) }); } catch (err) { /* ignore */ }
    try { sk.teleport(V.add(b, V.mul(V.sub(a, b), 0.38)), { facingLocation: aim(n) }); } catch (err) { /* ignore */ }
    setPose(n, POSE.PALM); setPose(sk, POSE.CHIDORI_THRUST);
    const dim = n.dimension, c = V.up(mid, 1.2);
    every(2, 8, (i) => {
      fx(dim, "flash", c, C.white, 3 + i * 0.4, 0.2);
      fx(dim, "orb", V.add(c, { x: -0.6, y: 0, z: 0 }), C.blue, 2.2, 0.2);
      fx(dim, "orb", V.add(c, { x: 0.6, y: 0, z: 0 }), C.kameBlue, 2.2, 0.2);
      fx(dim, "streak", c, C.white, 1.8, 0.3, { count: 10, speed: 10 });
      if (i % 2 === 0) shake(dim, c, 0.35, 0.2);
    });
    later(16, () => {
      const winner = powerOf(n) >= powerOf(sk) ? n : sk;
      const loser = winner === n ? sk : n;
      if (winner.isValid) explosion(winner, c, { radius: 3.5, dmg: 34 * powerOf(winner) / 100, color: winner === n ? C.blue : C.kameBlue, knock: 2.5, carve: 1 });
      if (alive(loser)) deal(winner, loser, 10 * powerOf(winner) / 100);
      for (const f of [n, sk]) if (f.isValid) later(6, () => setPose(f, 0));
    });
  });
}
function rasengan(e, s, t, o) {
  if (SASUKES.has(t.typeId) && !t.hasTag("ab_clone") && !e.hasTag("ab_clone")) {
    const ts = state(t);
    if (now() >= ts.busyUntil && ts.energy >= 90 && Math.random() < 0.6) {
      ts.energy -= 90;
      rasenganVsChidori(e, t, o);
      return;
    }
  }
  busy(s, 26); face(e, aim(t)); announce(e, o.say);
  chargeOrb(e, t, 12, o.color, 0.3, o.size, 36);
  later(12, () => {
    if (!e.isValid) return;
    if (!alive(t)) { setPose(e, 0); return; }
    afterimage(e); teleportNear(e, t, false, 1.3); face(e, aim(t)); setPose(e, POSE.PALM);  // the sphere is driven in
    const c = aim(t), dim = e.dimension, pw = powerOf(e) / 100;
    deal(e, t, o.dmg * pw);
    const n = V.norm(V.sub(t.location, e.location));
    try { t.applyKnockback({ x: n.x * (o.knock ?? 2.5), z: n.z * (o.knock ?? 2.5) }, lowLift(0.45)); } catch (err) { /* ignore */ }
    for (let k = 0; k < 28; k++) {  // the spiralling sphere grinding in
      const a = (k / 28) * Math.PI * 4, r = 0.25 + k * 0.05 * o.size;
      fx(dim, "orb", V.add(c, { x: Math.cos(a) * r, y: Math.sin(a * 0.5) * 0.35, z: Math.sin(a) * r }), o.color, 0.5, 0.4);
    }
    explosion(e, c, { radius: o.radius ?? 2, dmg: o.dmg * 0.25 * pw, color: o.color, knock: 1.5, carve: o.carve ?? 0 });
    later(8, () => { if (e.isValid) setPose(e, 0); });
  });
}
function rasenshuriken(e, s, t, o) {
  busy(s, 34); announce(e, o.say); setPose(e, 23); slow(e, 30, 6);
  if (o.color === C.hakai && kuramaAvatar(e)) showConstruct(e, 40, [[6, CON.AIM, 34]], C.gold);
  const dim = e.dimension;
  const orb = spawnVfx(dim, 1, V.up(e.location, 3.3), { slot: 10, size: 0.3, life: 40 });
  every(1, 18, (i) => {
    if (!e.isValid) { killVfx(orb); return false; }
    const c = V.up(e.location, 3.3);
    try { if (orb && orb.isValid) orb.teleport(c); } catch (err) { /* ignore */ }
    vset(orb, "ab:size", 0.3 + i * 0.05 * o.size);
    for (let k = 0; k < 4; k++) {  // the four screaming wind blades
      const a = i * 0.8 + (k * Math.PI) / 2, r = 0.9 + o.size * 0.5;
      fx(dim, "streak", V.add(c, { x: Math.cos(a) * r, y: 0, z: Math.sin(a) * r }), C.white, 0.7, 0.2);
    }
    if (i === 17) killVfx(orb);
  });
  later(18, () => {
    if (!e.isValid) return;
    setPose(e, POSE.HURL_ONE);
    const start = V.up(e.location, 3.3), pw = powerOf(e) / 100;
    const tgt = alive(t) ? aim(t) : V.add(e.location, V.mul(e.getViewDirection(), 12));
    projectile(e, start, V.norm(V.sub(tgt, start)), {
      speed: 0.9, maxDist: 45, radius: 1.6, size: 1.8 * o.size, color: o.color ?? C.white, slot: o.color ? slotOf(o.color) : 10, trail: true, core: o.color ? C.white : undefined,
      homing: alive(t) ? t : undefined, homingStrength: 0.08,
      explode: { radius: o.radius, dmg: o.dmg * pw, color: o.color ?? C.white, carve: o.carve ?? 1, knock: 2 },
      onEnd: (pos) => {  // the wind sphere keeps slicing for a moment
        const dome = spawnVfx(dim, 1, pos, { slot: o.color ? slotOf(o.color) : 10, size: o.radius * 0.5, life: 30 });
        every(4, 5, () => {
          hitArea(e, pos, o.radius, o.dmg * 0.08 * pw, new Set(), { knock: 0.2 });
          fx(dim, "streak", pos, o.color ?? C.white, 2, 0.3, { count: 10, speed: 9 });
          if (o.burn) fx(dim, "aura", pos, o.color, o.radius * 0.5, 0.8, { count: 12, speed: 2 });
        });
        later(22, () => fadeVfx(dome, o.radius * 0.5, 6));
      },
    });
    later(10, () => { if (e.isValid) setPose(e, 0); });
  });
}
function bijuudama(e, s, t, o) {
  busy(s, 44); face(e, aim(t)); announce(e, "§5§lTailed Beast Bomb!");
  chargeOrb(e, t, 26, C.hakai, 0.4, o.size ?? 3, 1);
  later(26, () => {
    if (!e.isValid) return;
    const { pos } = handPos(e, alive(t) ? t : e);
    const tgt = alive(t) ? aim(t) : V.add(e.location, V.mul(e.getViewDirection(), 12));
    projectile(e, pos, V.norm(V.sub(tgt, pos)), {
      speed: 0.8, maxDist: 50, radius: 2.2, size: (o.size ?? 3) * 1.4, color: C.hakai, slot: 7,
      homing: alive(t) ? t : undefined, homingStrength: 0.05,
      explode: { radius: o.radius ?? 7, dmg: o.dmg * powerOf(e) / 100, color: C.hakai, carve: 3, knock: 3 },
    });
    later(10, () => { if (e.isValid) setPose(e, 0); });
  });
}
function rasenganAbility(id, label, o, cond) {
  return { id, label, cd: o.cd ?? 160, cost: o.cost ?? 90, min: 0, max: 30, weight: o.weight ?? 4, cond,
    run(e, s, t) { rasengan(e, s, t, o); } };
}
function shurikenAbility(id, label, o, cond) {
  return { id, label, cd: o.cd ?? 300, cost: o.cost ?? 220, min: 0, max: 45, weight: o.weight ?? 4, cond,
    run(e, s, t) { rasenshuriken(e, s, t, o); } };
}
const chakraArms = (color, cond) => ({
  id: "arms", label: "Chakra Arms", cd: 160, cost: 100, min: 0, max: 12, weight: 3, cond,
  run(e, s, t) {
    busy(s, 18); announce(e, "§6§lChakra Arms!"); afterimage(e); teleportNear(e, t, false, 2.2);
    punches(e, t, 6, 7 * powerOf(e) / 100, color);
    slashMarks(e, t, color, 3, 5 * powerOf(e) / 100);
  },
});

// Summoning: Gamabunta lands on the battlefield a few blocks short of the target with Naruto standing on its head,
// crushes the ground, swings its dosu and spits a water bullet. The toad is built into Naruto's own model.
const TOAD_TIME = 48;  // ticks Naruto rides it
const summonToad = (cond) => ({ id: "gamabunta", label: "Summoning: Gamabunta", cd: 900, cost: 300, min: 0, max: 30, weight: 5, cond,
  run(e, s, t) {
    busy(s, 8 + TOAD_TIME); setPose(e, 35); announce(e, "§a§lSummoning Jutsu! §6— §lGamabunta!");
    const dim = e.dimension;
    later(8, () => {
      if (!e.isValid) return;
      const c = alive(t) ? t.location : e.location;
      let toDir = V.norm({ x: c.x - e.location.x, y: 0, z: c.z - e.location.z });
      if (!V.len(toDir)) toDir = V.norm({ ...e.getViewDirection(), y: 0 });
      const toadAt = V.sub(c, V.mul(toDir, 6));  // it lands a few blocks short of the target, not on top of the fight
      const ground = groundUnder(dim, V.up(toadAt, 3)) ?? e.location.y;
      afterimage(e);
      s.groundY = ground; s.rideUntil = now() + TOAD_TIME;
      try { e.teleport({ x: toadAt.x, y: ground + TOAD_RIDE, z: toadAt.z }, { facingLocation: { x: c.x, y: ground + TOAD_RIDE, z: c.z }, keepVelocity: false }); } catch (err) { /* ignore */ }
      setPose(e, POSE.GROUND);  // the palm slammed down: Kuchiyose
      fx(dim, "aura", V.up(toadAt, 2), C.white, 2.4, 1.0, { count: 30 * fxLevel(), speed: 3 });   // the summoning smoke
      showConstruct(e, TOAD_TIME, [[1, CON.LEAP, 12], [10, CON.SWING, 14], [28, CON.BITE, 16]]);
      later(18, () => {  // the dosu comes down
        if (alive(t)) { flyingSlash(e, t, { color: C.white, dmg: 30 * powerOf(e) / 100, range: 14, roll: 80, size: 3 }); shake(dim, t.location, 0.4, 0.3); }
      });
      later(34, () => {  // Water Style: Water Gun — straight from its mouth
        if (!alive(t) || !e.isValid || now() >= (s.rideUntil ?? 0)) return;
        const fwd = V.norm({ x: t.location.x - e.location.x, y: 0, z: t.location.z - e.location.z });
        const mouth = V.add({ x: e.location.x, y: (s.groundY ?? e.location.y) + 21 * TOAD_SIZE / 16, z: e.location.z }, V.mul(fwd, 11 * TOAD_SIZE / 16));
        projectile(e, mouth, V.norm(V.sub(aim(t), mouth)), { speed: 1.6, maxDist: 30, radius: 1.8, size: 2.6, color: C.kameBlue, trail: true,
          explode: { radius: 3.6, dmg: 30 * powerOf(e) / 100, color: C.kameBlue, knock: 2.4 } });
      });
      later(6, () => {
        if (!e.isValid) return;
        fx(dim, "shock", c, { red: 0.55, green: 0.25, blue: 0.15 }, 10, 0.6);
        shake(dim, c, 0.6, 0.5);
        hitArea(e, V.up(c, 1), 5, 34 * powerOf(e) / 100, new Set(), { knock: 2.4, lift: 0.6 });
        later(8, () => { if (e.isValid) setPose(e, 0); });
      });
      later(TOAD_TIME, () => {  // the toad is gone in a puff of smoke; Naruto drops to the ground
        if (!e.isValid) return;
        s.rideUntil = 0;
        const g = groundUnder(dim, e.location);
        if (g !== undefined) { try { e.teleport({ x: e.location.x, y: g, z: e.location.z }, { keepVelocity: false, rotation: e.getRotation() }); } catch (err) { /* ignore */ } }
      });
    });
  } });
const rasenRendan = (cond, o = {}) => ({ id: o.id ?? "rendan2", label: o.label ?? "Rasengan Barrage", cd: 300, cost: 200, min: 0, max: 16, weight: 5, cond,
  run(e, s, t) {
    busy(s, 30); announce(e, o.say ?? "§b§lRasengan Barrage!");
    shadowClones(e, s, 3, 80);
    every(6, 4, (i) => {
      if (!alive(t) || !e.isValid) return false;
      afterimage(e); teleportNear(e, t, i % 2 === 0, 1.3); setPose(e, POSE.PALM);
      deal(e, t, (o.dmg ?? 16) * powerOf(e) / 100);
      const c = aim(t);
      for (let k = 0; k < 14; k++) { const a = (k / 14) * Math.PI * 4; fx(e.dimension, "orb", V.add(c, { x: Math.cos(a) * 0.7, y: 0, z: Math.sin(a) * 0.7 }), o.color ?? C.blue, 0.5, 0.3); }
      fx(e.dimension, "shock_v", c, o.color ?? C.blue, 2.5, 0.3);
      if (i === 3) later(6, () => { if (e.isValid) setPose(e, 0); });
    });
  } });
const kuramaBomb = (cond, o = {}) => ({ id: o.id ?? "bijuu", label: o.label ?? "Tailed Beast Bomb", cd: o.cd ?? 520, cost: o.cost ?? 380, min: 0, max: 45, weight: o.weight ?? 5, cond,
  run(e, s, t) {
    if (kuramaAvatar(e)) { showConstruct(e, 50, [[6, CON.AIM, 44]], C.gold); announce(e, "§6§lKurama! §7— the giant fox rises behind him"); }
    bijuudama(e, s, t, { size: o.size ?? 3, radius: o.radius ?? 7, dmg: o.dmg ?? 150 });
  } });
const kuramaAssault = (cond) => ({ id: "kassault", label: "Kurama Avatar Assault", cd: 700, cost: 420, min: 0, max: 24, weight: 6, cond,
  run(e, s, t) {
    busy(s, 30); setPose(e, 22); announce(e, "§6§lKurama! §7— the giant fox rises and attacks");
    showConstruct(e, 70, [[6, CON.SWIPE, 14], [24, CON.SPIN, 16], [40, CON.BITE, 14]], C.gold);  // the claw, the tails, the jaws
    const dim = e.dimension;
    later(10, () => {  // a sweep of the claw
      if (alive(t)) { slashMarks(e, t, C.gold, 3, 14 * powerOf(e) / 100); fx(dim, "shock", t.location, C.gold, 7, 0.4); }
    });
    later(28, () => {  // the nine tails lash round
      if (alive(t)) hitArea(e, V.up(t.location, 1), 6, 28 * powerOf(e) / 100, new Set(), { knock: 3, lift: 0.7 });
      ring(dim, V.up(e.location, 1), 7, C.gold, 40, 0.6);
    });
    later(46, () => {  // and the jaws close on the target
      if (alive(t)) { deal(e, t, 50 * powerOf(e) / 100); sphereFx(dim, aim(t), 2, C.gold, 24, 0.6, "orb", 0.4); sound(dim, "mob.ravager.bite", t.location, 2, 0.5); }
    });
    later(14, () => { if (e.isValid) setPose(e, 0); });
  } });
const sixPathsHeal = (cond) => ({ id: "yang", label: "Six Paths: Yang Power", cd: 700, cost: 200, min: 0, max: 60, weight: 8, cond: (e, s, c) => cond(e) && c.hp < 0.45,
  run(e, s) {
    busy(s, 14); setPose(e, 35); announce(e, "§e§lSix Paths Yang Power! §7— the life force mends his wounds");
    const h = health(e);
    if (h) h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + h.effectiveMax * 0.12));
    fx(e.dimension, "aura", e.location, C.gold, 1.4, 0.8, { count: 26, speed: 2 });
    ring(e.dimension, V.up(e.location, 0.2), 2.5, C.gold, 24, 0.5);
    later(12, () => { if (e.isValid) setPose(e, 0); });
  } });

const NARUTO_KID = {
  name: "Naruto", color: "§6", energy: 600, regen: 12, energyName: "§6CHAKRA",
  dodge: () => 0.08,
  forms: [{ label: "Genin (Part I)", power: 25 }, { label: "Nine-Tails Cloak", power: 45, aura: C.fire }],
  thresholds: [0.6], transformCd: 100, formSound: [null, "mob.enderdragon.growl"],
  abilities: [
    SIG.ball("kunai", "Kunai & Shuriken Barrage", { say: "§6§lShadow Clone Shuriken! §7— kunai from every clone", color: C.silver, count: 6, size: 0.4, dmg: 4, spread: 2, cd: 160, charge: 2, speed: 2 }),
    SIG.rush("clonebody", "Clone Body Blow", { say: "§6§lClones — dogpile!", color: C.white, dmg: 5, finisher: 16, hits: 4, poses: [5, 7, 6, 10], slam: true }),
    cloneJutsu(2),
    { id: "rendan", label: "Uzumaki Barrage", cd: 220, cost: 90, min: 0, max: 10, weight: 4,
      run(e, s, t) {
        busy(s, 30); announce(e, "§6§lU! ZU! MA! KI! — Naruto Uzumaki Barrage!");
        shadowClones(e, s, 2, 100);
        later(4, () => {
          if (!alive(t) || !e.isValid) return;
          teleportNear(e, t, false, 1.2); setPose(e, 7);
          deal(e, t, 10 * powerOf(e) / 100);
          try { t.applyKnockback({ x: 0, z: 0 }, lowLift(1.1)); } catch (err) { /* ignore */ }
          burst(e.dimension, aim(t), C.white, 12, 3, 0.4, 0.4);
        });
        later(14, () => {
          if (!alive(t) || !e.isValid) return;
          try { e.teleport(V.up(t.location, 3), { facingLocation: aim(t) }); } catch (err) { /* ignore */ }
          setPose(e, 10);
          deal(e, t, 16 * powerOf(e) / 100);
          try { t.applyKnockback({ x: 0, z: 0 }, lowLift(-1.6)); } catch (err) { /* ignore */ }
          fx(e.dimension, "shock", t.location, C.white, 4, 0.4);
          later(8, () => { if (e.isValid) setPose(e, 0); });
        });
      } },
    rasenganAbility("rasengan", "Rasengan", { say: "§b§lRasengan!", color: C.blue, size: 0.8, dmg: 28, radius: 1.6 }),
    summonToad(),
    { id: "claw", label: "Chakra Claw", cd: 120, cost: 60, min: 0, max: 8, weight: 4, cond: G(1),
      run(e, s, t) {
        busy(s, 12); announce(e, "§c§lThe Nine-Tails' claw!"); afterimage(e); teleportNear(e, t, false, 1.6);
        slashMarks(e, t, C.fire, 3, 9 * powerOf(e) / 100);
      } },
    { id: "roar", label: "Nine-Tails Roar", cd: 260, cost: 120, min: 0, max: 3.7, weight: 3, cond: G(1),
      run(e, s, t) {
        busy(s, 16); setPose(e, 22); announce(e, "§4§lRAAAAGH!");
        const dim = e.dimension;
        fx(dim, "shock", e.location, C.fire, 8, 0.5); ring(dim, V.up(e.location, 0.2), 4, C.fire, 28, 0.5);
        sound(dim, "mob.enderdragon.growl", e.location, 1.4, 1.3);
        hitArea(e, V.up(e.location, 1), 4.5, 14 * powerOf(e) / 100, new Set(), { knock: 2.5, lift: 0.4 });
        later(14, () => { if (e.isValid) setPose(e, 0); });
      } },
  ],
};

const NARUTO_TEEN = {
  name: "Naruto", color: "§6", energy: 1000, regen: 18, energyName: "§6CHAKRA",
  dodge: (e) => (formOf(e) === 3 ? 0.14 : 0.1),  // Sage Mode senses every attack coming
  forms: [{ label: "Shippuden", power: 50 }, { label: "Version 1 — Three Tails", power: 60, aura: C.fire },
    { label: "Four-Tails (Version 2)", power: 70, aura: C.blood },
    { label: "Sage Mode", power: 88 }, { label: "Eight-Tails Form", power: 106, aura: C.blood }],  // Sage Mode has no flame aura
  thresholds: [0.85, 0.7, 0.5, 0.3], transformCd: 90, formSound: [null, "mob.enderdragon.growl", "mob.enderdragon.growl", "beacon.power", "mob.enderdragon.growl"],
  abilities: [
    SIG.ball("kunai", "Shadow Clone Kunai Barrage", { cond: G(0, 3), say: "§6§lMulti Shadow Clone — kunai!", color: C.silver, count: 8, size: 0.4, dmg: 4, spread: 2, cd: 160, charge: 2, speed: 2 }),
    rasenRendan(G(3), { id: "rengan", label: "Sage Art: Super Big Ball Rasen-Rengan", say: "§e§lSage Art: Super Big Ball Rasen-Rengan!", dmg: 22 }),
    { id: "shroudrush", label: "Chakra Shroud Rush", cd: 130, cost: 70, min: 0, max: 14, weight: 5, cond: G(1),
      run(e, s, t) {
        busy(s, 18); announce(e, "§c§l(on all fours, the shroud boiling — he pounces)");
        every(4, 4, (i) => {
          if (!alive(t) || !e.isValid) return false;
          afterimage(e); teleportNear(e, t, i % 2 === 0, 1.3); setPose(e, 34);
          slashMarks(e, t, C.fire, 2, 6 * powerOf(e) / 100);
          fx(t.dimension, "aura", t.location, C.fire, 1.2, 0.5, { count: 10, speed: 2 });
          if (i === 3) later(4, () => { if (e.isValid) setPose(e, 0); });
        });
      } },
    cloneJutsu(3, "§6§lMulti Shadow Clone Jutsu!"),
    rasenganAbility("rasengan", "Rasengan", { say: "§b§lRasengan!", color: C.blue, size: 1.0, dmg: 34, radius: 2 }, G(0, 1, 3)),
    rasenganAbility("odama", "Big Ball Rasengan", { say: "§b§lBig Ball Rasengan!", color: C.blue, size: 1.8, dmg: 52, radius: 3.4, carve: 1, cd: 260, cost: 160 }, G(0, 3)),
    rasenganAbility("wind", "Wind Style: Rasenshuriken", { say: "§f§lWind Style: Rasenshuriken! §7— driven home by hand", color: C.white, size: 1.6, dmg: 64, radius: 3.6, carve: 1, cd: 420, cost: 260 }, G(0)),
    summonToad(G(0, 3)),
    { id: "v2arms", label: "Chakra Arm Stretch", cd: 150, cost: 80, min: 0, max: 14, weight: 5, cond: G(1, 2, 4),
      run(e, s, t) {
        busy(s, 16); setPose(e, 13); announce(e, "§4§l(a chakra arm lashes out across the field)");
        afterimage(e); teleportNear(e, t, false, 2.2);
        punches(e, t, 4, 9 * powerOf(e) / 100, C.blood);
        slashMarks(e, t, C.blood, 3, 6 * powerOf(e) / 100);
      } },
    { id: "v2roar", label: "Chakra Roar", cd: 240, cost: 120, min: 0, max: 4.2, weight: 4, cond: G(1, 2, 4),
      run(e, s, t) {
        busy(s, 16); setPose(e, 22); announce(e, "§4§lGRRRAAAAH!");
        const dim = e.dimension;
        fx(dim, "shock", e.location, C.blood, 9, 0.5); ring(dim, V.up(e.location, 0.2), 4.5, C.blood, 30, 0.5);
        sound(dim, "mob.enderdragon.growl", e.location, 1.5, 1.1);
        hitArea(e, V.up(e.location, 1), 5, 18 * powerOf(e) / 100, new Set(), { knock: 2.8, lift: 0.5 });
        later(14, () => { if (e.isValid) setPose(e, 0); });
      } },
    kuramaBomb(G(2), { id: "minibijuu", label: "Mini Tailed Beast Bomb", size: 1.4, radius: 4, dmg: 70, cd: 400, cost: 260 }),
    kuramaBomb(G(4), { label: "Tailed Beast Bomb", size: 2.6, radius: 6.5, dmg: 120 }),
    shurikenAbility("shuriken", "Sage Art: Rasenshuriken", { say: "§f§lSage Art: Wind Style Rasenshuriken!", size: 1.0, dmg: 80, radius: 4.5, carve: 1 }, G(3)),
    rasenRendan(G(3), { label: "Sage Art: Rasengan Barrage", say: "§e§lSage Art: Rasengan Barrage!", dmg: 16 }),
    { id: "kumite", label: "Frog Kumite", cd: 140, cost: 70, min: 0, max: 10, weight: 4, cond: G(3),
      run(e, s, t) {
        busy(s, 16); announce(e, "§e§lSage Art: Frog Kumite!"); afterimage(e); teleportNear(e, t, false, 1.6);
        punches(e, t, 5, 8 * powerOf(e) / 100, C.kiYellow);
        later(6, () => { if (alive(t)) hitArea(e, aim(t), 2.6, 8 * powerOf(e) / 100, new Set(), { knock: 1.8, lift: 0.3 }); });
      } },
  ],
};

const NARUTO_WAR = {
  name: "Naruto", color: "§e", energy: 1700, regen: 28, energyName: "§6CHAKRA",
  dodge: (e) => (formOf(e) >= 2 ? 0.18 : 0.14),
  forms: [
    { label: "Nine-Tails Chakra Mode", power: 140, aura: C.gold },
    { label: "Kurama Mode", power: 165, aura: C.gold },
    { label: "Sage + Kurama Mode", power: 190, aura: C.gold },
    { label: "Six Paths Sage Mode", power: 240, aura: C.gold },
  ],
  thresholds: [0.75, 0.55, 0.35], transformCd: 80, formSound: [null, "mob.enderdragon.growl", "beacon.power", "beacon.activate"],
  abilities: [
    SIG.rush("kuramafist", "Kurama Mode Fists", { cond: G(1, 2, 3), say: "§6§lTailed Beast fists! §7— chakra arms pound the ground", color: C.gold, dmg: 12, finisher: 44, hits: 5, poses: [5, 6, 16, 6, 16], slam: true }),
    SIG.ball("tbballs", "Mini Tailed Beast Bomb Barrage", { cond: G(1, 2, 3), say: "§5§lMini Tailed Beast Bombs!", color: C.hakai, count: 4, size: 1.2, dmg: 30, spread: 1.5, cd: 380, cost: 260 }),
    kuramaAssault(G(1, 2, 3)),
    cloneJutsu(3, "§6§lMulti Shadow Clone Jutsu!"),
    rasenganAbility("rasengan", "Flash Rasengan", { say: "§e§lRasengan!", color: C.blue, size: 1.4, dmg: 40, radius: 2.6, cd: 140 }),
    shurikenAbility("shuriken", "Rasenshuriken", { say: "§f§lRasenshuriken!", size: 1.2, dmg: 70, radius: 5, carve: 2 }),
    rasenRendan(G(0, 1, 2, 3), { label: "Rasengan Barrage", say: "§e§lMulti Rasengan Barrage!", dmg: 18 }),
    chakraArms(C.gold),
    kuramaBomb(G(1, 2, 3), { dmg: 150 }),
    shurikenAbility("bijuushuriken", "Tailed Beast Rasenshuriken", { say: "§5§lTailed Beast Rasenshuriken!", size: 1.8, dmg: 130, radius: 7, carve: 3, color: C.hakai, cd: 560, cost: 400, weight: 5 }, G(1, 2, 3)),
    { id: "kclaw", label: "Kurama's Claws", cd: 200, cost: 120, min: 0, max: 12, weight: 4, cond: G(1, 2, 3),
      run(e, s, t) {
        busy(s, 16); announce(e, "§6§lKurama, lend me your power!"); afterimage(e); teleportNear(e, t, false, 2);
        slashMarks(e, t, C.gold, 5, 14 * powerOf(e) / 100);
        fx(e.dimension, "shock", t.location, C.gold, 6, 0.4);
      } },
    rasenganAbility("sageodama", "Sage Art: Super Big Ball Rasengan", { say: "§e§lSage Art: Super Big Ball Rasengan!", color: C.blue, size: 2.6, dmg: 90, radius: 4.5, carve: 2, cd: 360, cost: 260 }, G(2, 3)),
    { id: "gudo", label: "Truth-Seeking Balls", cd: 260, cost: 200, min: 0, max: 40, weight: 4, cond: G(3),
      run(e, s, t) {
        busy(s, 24); setPose(e, 4); announce(e, "§0§lTruth-Seeking Balls!");
        every(3, 6, (i) => {
          if (!e.isValid || !alive(t)) return false;
          const start = V.add(V.up(e.location, 2.2), { x: Math.cos(i * 1.1) * 1.3, y: Math.sin(i * 1.7) * 0.6, z: Math.sin(i * 1.1) * 1.3 });
          projectile(e, start, V.norm(V.sub(aim(t), start)), { speed: 1.1, maxDist: 40, radius: 1, size: 0.9, color: C.black, slot: 13, solid: true,
            homing: t, homingStrength: 0.12, explode: { radius: 1.6, dmg: 18 * powerOf(e) / 100, color: C.black, knock: 1 } });
        });
        later(20, () => { if (e.isValid) setPose(e, 0); });
      } },
    shurikenAbility("lava", "Lava Release: Rasenshuriken", { say: "§6§lSix Paths: Lava Release Rasenshuriken!", size: 1.6, dmg: 120, radius: 6, carve: 2, color: C.fire, burn: true, cd: 480, cost: 320 }, G(3)),
    rasenganAbility("magnet", "Magnet Release: Rasengan", { say: "§0§lSix Paths: Magnet Release Rasengan!", color: C.black, size: 1.6, dmg: 80, radius: 3.4, cd: 300, cost: 200 }, G(3)),
    rasenganAbility("planetary", "Planetary Rasengan", { say: "§b§lPlanetary Rasengan!", color: C.blue, size: 2.2, dmg: 110, radius: 4, carve: 2, cd: 420, cost: 300, weight: 5 }, G(3)),
    sixPathsHeal(G(3)),
    shurikenAbility("ultra", "Six Paths Ultra Big Ball Rasenshuriken",
      { say: "§e§lSix Paths: Ultra Big Ball Rasenshuriken!", size: 2.6, dmg: 170, radius: 9, carve: 3, cd: 600, cost: 450, weight: 6 }, G(3)),
  ],
};

const NARUTO_ADULT = {
  name: "Naruto", color: "§6", energy: 1800, regen: 30, energyName: "§6CHAKRA",
  dodge: (e) => (formOf(e) === 1 ? 0.17 : 0.14),
  forms: [
    { label: "Seventh Hokage", power: 150 },
    { label: "Sage Mode", power: 175 },
    { label: "Kurama Link Mode", power: 210, aura: C.gold },
    { label: "Baryon Mode", power: 290, aura: C.blood },
  ],
  thresholds: [0.8, 0.6, 0.35], transformCd: 80, formSound: [null, "beacon.power", "mob.enderdragon.growl", "mob.wither.spawn"],
  abilities: [
    SIG.rush("hokagecombo", "Hokage Clone Combo", { say: "§6§lShadow Clones — taijutsu!", color: C.white, dmg: 8, finisher: 30, hits: 5, poses: [5, 7, 6, 12, 10], slam: true }),
    SIG.ball("tbballs", "Mini Tailed Beast Bomb Barrage", { cond: G(2, 3), say: "§5§lMini Tailed Beast Bombs!", color: C.hakai, count: 4, size: 1.2, dmg: 32, spread: 1.5, cd: 380, cost: 260 }),
    kuramaAssault(G(2)),
    cloneJutsu(3, "§6§lMulti Shadow Clone Jutsu!"),
    rasenganAbility("rasengan", "Rasengan", { say: "§b§lRasengan!", color: C.blue, size: 1.4, dmg: 42, radius: 2.6, cd: 140 }),
    rasenganAbility("odama", "Big Ball Rasengan", { say: "§b§lBig Ball Rasengan!", color: C.blue, size: 2.0, dmg: 60, radius: 3.6, carve: 1, cd: 260, cost: 160 }, G(0, 1)),
    shurikenAbility("shuriken", "Rasenshuriken", { say: "§f§lRasenshuriken!", size: 1.4, dmg: 85, radius: 5.5, carve: 2 }),
    rasenRendan(G(1, 2), { label: "Sage Art: Rasengan Barrage", say: "§e§lSage Art: Rasengan Barrage!", dmg: 20 }),
    { id: "kumite", label: "Frog Kumite", cd: 140, cost: 70, min: 0, max: 10, weight: 4, cond: G(1),
      run(e, s, t) {
        busy(s, 16); announce(e, "§e§lSage Art: Frog Kumite!"); afterimage(e); teleportNear(e, t, false, 1.6);
        punches(e, t, 5, 9 * powerOf(e) / 100, C.kiYellow);
      } },
    chakraArms(C.gold, G(2)),
    kuramaBomb(G(2), { size: 3.2, radius: 7.5, dmg: 160 }),
    shurikenAbility("bijuushuriken", "Tailed Beast Rasenshuriken", { say: "§5§lTailed Beast Rasenshuriken!", size: 2.0, dmg: 140, radius: 7.5, carve: 3, color: C.hakai, cd: 560, cost: 400, weight: 5 }, G(2)),
    { id: "baryon", label: "Baryon Punch", cd: 180, cost: 140, min: 0, max: 14, weight: 6, cond: G(3),
      run(e, s, t) {
        busy(s, 22); announce(e, "§c§lBaryon Mode: every blow burns away the enemy's life!");
        afterimage(e); teleportNear(e, t, true, 1.3);
        every(3, 5, (i) => {
          if (!alive(t) || !e.isValid) return false;
          face(e, aim(t)); setPose(e, i % 2 ? 6 : 5);
          deal(e, t, 14 * powerOf(e) / 100);
          fx(t.dimension, "orb", aim(t), C.blood, 1.6, 0.3);
          burst(t.dimension, aim(t), C.blood, 12, 3, 0.4, 0.4);
          if (i === 4) setPose(e, 0);
        });
        every(10, 6, () => {  // the drained life keeps burning
          if (!alive(t)) return false;
          deal(e, t, 4 * powerOf(e) / 100);
          fx(t.dimension, "aura", t.location, C.blood, 1, 0.5, { count: 6, speed: 1 });
        });
      } },
    { id: "baryonrush", label: "Baryon Rush", cd: 240, cost: 160, min: 0, max: 20, weight: 4, cond: G(3),
      run(e, s, t) {
        busy(s, 26); announce(e, "§4§lBaryon Mode!");
        every(4, 6, (i) => {
          if (!alive(t) || !e.isValid) return false;
          afterimage(e); teleportNear(e, t, i % 2 === 0, 1.3); setPose(e, [5, 7, 6, 9, 5, 10][i]);
          deal(e, t, 11 * powerOf(e) / 100);
          fx(t.dimension, "shock_v", aim(t), C.blood, 3, 0.3);
          if (i === 5) { shake(t.dimension, aim(t), 0.4, 0.4); setPose(e, 0); }
        });
      } },
  ],
};

// ------------------------------------------------------------------ Sasuke Uchiha (Part I, Shippuden, War, Adult)
// One move library, four versions: each version picks the techniques he really had at that age.
const SASUKES = new Set(["ab:sasuke_kid", "ab:sasuke", "ab:sasuke_war", "ab:sasuke_adult"]);
const SAS = {
  chidori: (o = {}) => ({ id: o.id ?? "chidori", label: o.label ?? "Chidori", cd: 140, cost: 90, min: 0, max: o.teleport ? 20 : 26, weight: 5, cond: o.cond,
    run(e, s, t) {
      const col = o.color ?? C.kameBlue;
      busy(s, o.teleport ? 22 : 34); face(e, aim(t)); announce(e, o.say ?? "§b§lChidori!");
      later(8, () => susanooPose(e, 5, 14));      // his Susanoo swings with him
      chargeOrb(e, t, 10, col, 0.4, 1.1, POSE.CHIDORI);  // crouched, the lightning hand held low, gripped at the wrist
      every(2, 5, () => { if (e.isValid) fx(e.dimension, "streak", handPos(e, alive(t) ? t : e).pos, C.white, 0.8, 0.2, { count: 4, speed: 6 }); });
      const strike = () => {
        if (!e.isValid || !alive(t)) return;
        setPose(e, POSE.CHIDORI_THRUST);
        const c = aim(t);
        // can the target slip it? quick, clever fighters can (their own dodge, sharper eyes); a far stronger attacker can't be dodged
        const td = FIGHTERS[t.typeId];
        const slip = td && powerOf(e) < powerOf(t) * 1.5 ? clamp((td.dodge ? td.dodge(t) : 0) * 2.6 + (iqOf(t) - iqOf(e)) * 0.04, 0, 0.6) : 0;
        if (!o.teleport && Math.random() < slip) {
          dodgeFx(t, e);
          fx(e.dimension, "streak", c, col, 1.4, 0.3, { count: 14, speed: 9 });  // the blade of lightning cuts empty air
          later(8, () => { if (e.isValid) setPose(e, 0); });
          return;
        }
        deal(e, t, (o.dmg ?? 34) * powerOf(e) / 100);
        if (isFighter(t)) { const ts2 = state(t); ts2.stunUntil = Math.max(ts2.stunUntil, now() + 8); }  // the lightning locks the muscles
        fx(e.dimension, "streak", c, col, 1.8, 0.4, { count: 22, speed: 12 });
        fx(e.dimension, "flash", c, C.white, 3, 0.2);
        burst(e.dimension, c, col, 20, 4, 0.4, 0.4);
        later(8, () => { if (e.isValid) setPose(e, 0); });
      };
      later(10, () => {
        if (!e.isValid || !alive(t)) return;
        if (o.teleport) { afterimage(e); teleportNear(e, t, false, 1.2); strike(); return; }
        // the charge: he sprints straight at the target along the ground, lightning screaming from his hand
        sound(e.dimension, "ambient.weather.lightning.impact", e.location, 0.6, 1.8);
        every(1, 16, (i) => {
          if (!e.isValid || !alive(t)) return false;
          const to = V.sub(t.location, e.location);
          const d = Math.hypot(to.x, to.z);
          if (d <= 1.6 || i === 15) { strike(); return false; }
          const step = V.mul(V.norm({ x: to.x, y: 0, z: to.z }), Math.min(d - 1.4, 1.5));
          try { e.tryTeleport(V.add(e.location, step), { checkForBlocks: true, facingLocation: aim(t) }); } catch (err) { /* ignore */ }
          const hp = handPos(e, t).pos;
          fx(e.dimension, "streak", hp, col, 1.0, 0.25, { count: 6, speed: 7 });
          fx(e.dimension, "orb", hp, C.white, 0.5, 0.15);
          if (i % 2 === 0) fx(e.dimension, "aura", e.location, DUST, 0.6, 0.4, { count: 3, speed: 1 });
          if (i % 3 === 0) groundTear(e.dimension, e.location, 0.9);  // his hand gouges the ground as he runs
        });
      });
    } }),
  fireball: (o = {}) => ({ id: "fireball", label: "Great Fireball", cd: 160, cost: 90, min: 0, max: 30, weight: 4, cond: o.cond,
    run(e, s, t) {
      busy(s, 16); face(e, aim(t)); setPose(e, POSE.SEAL); announce(e, "§6§lFire Style: Great Fireball Technique!");
      later(8, () => {
        if (!e.isValid) return;
        setPose(e, 4);
        const { pos } = handPos(e, alive(t) ? t : e);
        const tgt = alive(t) ? aim(t) : V.add(e.location, V.mul(e.getViewDirection(), 10));
        projectile(e, pos, V.norm(V.sub(tgt, pos)), { speed: 0.9, maxDist: 30, radius: 1.6, size: (o.size ?? 2.4), color: C.fire, slot: 11, trail: true,
          explode: { radius: 3.5, dmg: 30 * powerOf(e) / 100, color: C.fire, carve: 1, knock: 1.6 } });
        later(8, () => { if (e.isValid) setPose(e, 0); });
      });
    } }),
  phoenix: () => ({ id: "phoenix", label: "Phoenix Flower", cd: 150, cost: 70, min: 0, max: 26, weight: 4,
    run(e, s, t) {
      busy(s, 16); face(e, aim(t)); setPose(e, POSE.SEAL); announce(e, "§6§lFire Style: Phoenix Flower Technique!");
      later(6, () => {
        if (!e.isValid) return;
        setPose(e, 4);
        const { pos } = handPos(e, alive(t) ? t : e);
        const base = V.norm(V.sub(alive(t) ? aim(t) : V.add(e.location, V.mul(e.getViewDirection(), 10)), pos));
        const side = { x: -base.z, y: 0, z: base.x };
        for (let k = -2; k <= 2; k++) {  // five fireballs fanning out, each hiding a shuriken
          const d = V.norm(V.add(base, V.mul(side, k * 0.12)));
          later(Math.abs(k) * 2, () => projectile(e, pos, d, { speed: 1.1, maxDist: 26, radius: 1.1, size: 0.9, color: C.fire, slot: 11, trail: true,
            explode: { radius: 1.6, dmg: 9 * powerOf(e) / 100, color: C.fire, knock: 0.6 } }));
        }
        later(10, () => { if (e.isValid) setPose(e, 0); });
      });
    } }),
  lion: () => ({ id: "lion", label: "Lion Combo", cd: 170, cost: 70, min: 0, max: 8, weight: 4,
    run(e, s, t) {
      busy(s, 22); announce(e, "§9§lLion Combo! §7— the move he copied from Lee");
      afterimage(e); teleportNear(e, t, false, 1.2); setPose(e, 9);
      deal(e, t, 8 * powerOf(e) / 100);
      try { t.applyKnockback({ x: 0, z: 0 }, lowLift(1.1)); } catch (err) { /* ignore */ }
      later(8, () => {  // shadow of the leaf: behind him in the air, then the crushing heel
        if (!e.isValid || !alive(t)) return;
        try { e.teleport(V.up(t.location, 1.6), { facingLocation: aim(t) }); } catch (err) { /* ignore */ }
        setPose(e, 7); deal(e, t, 8 * powerOf(e) / 100);
        later(4, () => {
          if (!e.isValid || !alive(t)) return;
          setPose(e, 10); deal(e, t, 18 * powerOf(e) / 100);
          try { t.applyKnockback({ x: 0, z: 0 }, lowLift(-1.6)); } catch (err) { /* ignore */ }
          fx(t.dimension, "shock", t.location, C.white, 5, 0.4);
          later(8, () => { if (e.isValid) setPose(e, 0); });
        });
      });
    } }),
  nagashi: (o = {}) => ({ id: "nagashi", label: "Chidori Current", cd: 200, cost: 100, min: 0, max: 3.2, weight: 3, cond: o.cond,
    run(e, s, t) {
      busy(s, 14); setPose(e, 22); announce(e, "§b§lChidori Current!");
      const dim = e.dimension;
      fx(dim, "shock", e.location, C.kameBlue, 7, 0.4);
      fx(dim, "streak", V.up(e.location, 1), C.white, 2, 0.4, { count: 26, speed: 10 });
      let list = []; try { list = dim.getEntities({ location: e.location, maxDistance: 4 }); } catch (err) { /* ignore */ }
      for (const x of list) {
        if (!canHit(e, teamOf(e), x)) continue;
        deal(e, x, 16 * powerOf(e) / 100);
        if (isFighter(x)) { const xs = state(x); xs.stunUntil = Math.max(xs.stunUntil, now() + 16); }  // paralysed by the current
      }
      later(12, () => { if (e.isValid) setPose(e, 0); });
    } }),
  spear: () => ({ id: "spear", label: "Chidori Spear", cd: 150, cost: 80, min: 0, max: 16, weight: 4,
    run(e, s, t) {
      busy(s, 14); face(e, aim(t)); setPose(e, 4); announce(e, "§b§lChidori Sharp Spear!");
      beam(e, alive(t) ? t : e, { color: C.kameBlue, width: 0.45, length: 16, dmg: 30 * powerOf(e) / 100, blast: 1.2, ticks: 3, sound: "random.anvil_land", pitch: 1.6 });
      later(10, () => { if (e.isValid) setPose(e, 0); });
    } }),
  senbon: () => ({ id: "senbon", label: "Chidori Senbon", cd: 160, cost: 80, min: 0, max: 22, weight: 3,
    run(e, s, t) {
      busy(s, 14); face(e, aim(t)); setPose(e, 27); announce(e, "§b§lChidori Senbon!");
      later(4, () => {
        if (!e.isValid) return;
        const { pos } = handPos(e, alive(t) ? t : e);
        for (let k = 0; k < 6; k++) {
          const tgt = alive(t) ? V.add(aim(t), { x: (Math.random() - 0.5) * 1.2, y: (Math.random() - 0.5) * 1.2, z: (Math.random() - 0.5) * 1.2 }) : V.add(pos, e.getViewDirection());
          later(k, () => projectile(e, pos, V.norm(V.sub(tgt, pos)), { speed: 2.2, maxDist: 24, radius: 0.8, size: 0.35, color: C.kameBlue,
            explode: { radius: 0.8, dmg: 6 * powerOf(e) / 100, color: C.kameBlue, knock: 0.2 } }));
        }
        later(10, () => { if (e.isValid) setPose(e, 0); });
      });
    } }),
  kirin: () => ({ id: "kirin", label: "Kirin", cd: 700, cost: 400, min: 0, max: 40, weight: 5,
    run(e, s, t) {
      busy(s, 34); setPose(e, 23); announce(e, "§b§lKirin! §7— the lightning of the heavens");
      const dim = e.dimension;
      later(22, () => {
        if (!e.isValid || !alive(t)) return;
        const c = t.location;
        for (let y = 30; y > 0; y -= 1.5) fx(dim, "orb", V.add(c, { x: Math.sin(y) * 0.8, y, z: Math.cos(y) * 0.8 }), C.kameBlue, 2.2, 0.4);
        fx(dim, "flash", V.up(c, 2), C.white, 8, 0.3);
        explosion(e, V.up(c, 1), { radius: 5.5, dmg: 120 * powerOf(e) / 100, color: C.kameBlue, carve: 2, knock: 2.5 });
        shake(dim, c, 0.6, 0.6);
        later(6, () => { if (e.isValid) setPose(e, 0); });
      });
    } }),
  genjutsu: (o = {}) => ({ id: "genjutsu", label: o.label ?? "Sharingan Genjutsu", cd: 380, cost: 160, min: 0, max: 14, weight: 4, cond: o.cond,
    run(e, s, t) {
      busy(s, 12); face(e, aim(t)); setPose(e, 26); announce(e, o.say ?? "§c§l(the Sharingan turns) §7— look into my eyes");
      if (!alive(t)) return;
      fx(t.dimension, "flash", V.up(t.location, 1.6), C.red, 2.4, 0.3);
      ring(t.dimension, V.up(t.location, 1.7), 1.2, C.red, 18, 0.4);
      if (isFighter(t)) { const ts2 = state(t); ts2.stunUntil = Math.max(ts2.stunUntil, now() + (o.stun ?? 30)); }
      deal(e, t, (o.dmg ?? 8) * powerOf(e) / 100);
      later(12, () => { if (e.isValid) setPose(e, 0); });
    } }),
  amaterasu: (o = {}) => ({ id: "amaterasu", label: "Amaterasu", cd: 400, cost: 220, min: 0, max: 30, weight: 5, cond: o.cond,
    run(e, s, t) {
      busy(s, 14); face(e, aim(t)); setPose(e, 26); announce(e, "§0§lAmaterasu! §7— black flames that never go out");
      every(8, 12, () => {
        if (!alive(t)) return false;
        deal(e, t, 7 * powerOf(e) / 100);
        fx(t.dimension, "orb_solid", V.up(t.location, 1 + Math.random()), C.black, 1.6, 0.6);
        fx(t.dimension, "aura", t.location, C.black, 1.2, 0.7, { count: 8, speed: 1.5 });
      });
      later(12, () => { if (e.isValid) setPose(e, 0); });
    } }),
  kagutsuchi: (o = {}) => ({ id: "kagutsuchi", label: "Blaze Release: Kagutsuchi", cd: 300, cost: 180, min: 0, max: 26, weight: 4, cond: o.cond,
    run(e, s, t) {
      busy(s, 18); setPose(e, 19); announce(e, "§0§lBlaze Release: §4§lKagutsuchi's Sword!");
      flyingSlash(e, t, { color: C.black, dmg: 34 * powerOf(e) / 100, range: 26, roll: 30, size: 2.2 });
      every(8, 6, () => {  // the shaped black flame keeps burning where it cut
        if (!alive(t)) return false;
        deal(e, t, 4 * powerOf(e) / 100);
        fx(t.dimension, "aura", t.location, C.black, 1.1, 0.6, { count: 8, speed: 1.4 });
      });
      later(10, () => { if (e.isValid) setPose(e, 0); });
    } }),
  arrow: (o = {}) => ({ id: "arrow", label: "Susanoo Arrow", cd: 260, cost: 200, min: 0, max: 45, weight: 4, cond: o.cond,
    run(e, s, t) {
      busy(s, 20); face(e, aim(t)); setPose(e, 20); announce(e, o.say ?? "§5§lSusanoo: Arrow!");
      susanooPose(e, 2, 22);
      later(10, () => {
        if (!e.isValid) return;
        const { pos } = handPos(e, alive(t) ? t : e);
        const tgt = alive(t) ? aim(t) : V.add(e.location, V.mul(e.getViewDirection(), 12));
        projectile(e, pos, V.norm(V.sub(tgt, pos)), { speed: 2.2, maxDist: 50, radius: 1.4, size: o.size ?? 1.2, color: o.color ?? C.purple, slot: 6, pierce: true, trail: true,
          dmg: (o.dmg ?? 60) * powerOf(e) / 100, explode: { radius: 3, dmg: 20 * powerOf(e) / 100, color: o.color ?? C.purple, knock: 2 } });
        later(8, () => { if (e.isValid) setPose(e, 0); });
      });
    } }),
  susSword: (o = {}) => ({ id: "susSword", label: "Susanoo Sword", cd: 240, cost: 180, min: 0, max: 30, weight: 5, cond: o.cond,
    run(e, s, t) {
      busy(s, 20); setPose(e, 23); announce(e, "§5§lSusanoo! §7— the great blade comes down");
      later(4, () => susanooPose(e, 1, 20));
      later(8, () => {
        if (!e.isValid) return;
        setPose(e, 19);
        flyingSlash(e, t, { color: C.purple, dmg: (o.dmg ?? 56) * powerOf(e) / 100, range: 30, roll: 85, carve: true, size: 3.4 });
        if (alive(t)) { fx(t.dimension, "shock", t.location, C.purple, 6, 0.4); shake(t.dimension, t.location, 0.35, 0.3); }
        later(10, () => { if (e.isValid) setPose(e, 0); });
      });
    } }),
  indra: () => ({ id: "indra", label: "Indra's Arrow", cd: 1000, cost: 700, min: 0, max: 50, weight: 8, cond: G(2),
    run(e, s, t) {
      busy(s, 44); setPose(e, 20); face(e, aim(t)); announce(e, "§5§lIndra's Arrow! §7— the chakra of all nine tailed beasts in one shot");
      susanooPose(e, 2, 42);
      const dim = e.dimension;
      chargeOrb(e, t, 22, C.purple, 0.5, 2.6, 20);
      every(2, 11, () => { if (e.isValid) { fx(dim, "streak", V.up(e.location, 1.5), C.kameBlue, 2, 0.3, { count: 8, speed: 10 }); fx(dim, "aura", e.location, C.purple, 2.2, 0.8, { count: 16, speed: 3 }); } });
      later(22, () => {
        if (!e.isValid) return;
        beam(e, alive(t) ? t : e, { color: C.purple, width: 3.4, length: 52, dmg: 220 * powerOf(e) / 100, carve: 3, blast: 7.5, ticks: 8, pitch: 0.5 });
        later(18, () => { if (e.isValid) setPose(e, 0); });
      });
    } }),
  ameno: (o = {}) => ({ id: "ameno", label: "Amenotejikara", cd: 150, cost: 80, min: 0, max: 30, weight: 5, cond: o.cond,
    run(e, s, t) {
      busy(s, 12); announce(e, "§5§l(Rinnegan) §d§lAmenotejikara! §7— they've switched places");
      if (!alive(t)) return;
      const a = e.location, b = t.location;
      fx(e.dimension, "flash", V.up(a, 1), C.purple, 2, 0.15); fx(e.dimension, "flash", V.up(b, 1), C.purple, 2, 0.15);
      try { e.teleport(V.add(b, V.mul(V.norm(V.sub(a, b)), -1.4)), { facingLocation: aim(t) }); } catch (err) { /* ignore */ }
      setPose(e, 19);
      later(2, () => {
        if (!e.isValid || !alive(t)) return;
        slashMarks(e, t, C.kameBlue, 2, 14 * powerOf(e) / 100);
        later(8, () => { if (e.isValid) setPose(e, 0); });
      });
    } }),
  raiha: () => ({ id: "raiha", label: "Yin Release: Lightning", cd: 260, cost: 160, min: 0, max: 36, weight: 5,
    run(e, s, t) {
      busy(s, 20); setPose(e, 23); announce(e, "§5§lYin Release Lightning! §7— purple bolts from the Rinnegan");
      const dim = e.dimension;
      every(5, 3, () => {
        if (!e.isValid || !alive(t)) return false;
        const c = t.location;
        for (let y = 14; y > 0; y -= 1) fx(dim, "orb", V.add(c, { x: Math.sin(y * 2) * 0.5, y, z: Math.cos(y * 3) * 0.5 }), C.purple, 1.4, 0.3);
        explosion(e, V.up(c, 0.6), { radius: 2.5, dmg: 22 * powerOf(e) / 100, color: C.purple, knock: 1 });
      });
      later(18, () => { if (e.isValid) setPose(e, 0); });
    } }),
  blackChidori: () => ({ id: "blackChidori", label: "Chidori (Cursed Seal)", cd: 160, cost: 110, min: 0, max: 20, weight: 6, cond: (e) => formOf(e) >= 1,
    run(e, s, t) {
      busy(s, 24); face(e, aim(t)); announce(e, "§0§lChidori! §5§l— blackened by the Cursed Seal");
      chargeOrb(e, t, 12, C.hakai, 0.4, 1.4, POSE.CHIDORI);
      later(12, () => {
        if (!e.isValid || !alive(t)) return;
        afterimage(e); teleportNear(e, t, false, 1.2); setPose(e, POSE.CHIDORI_THRUST);
        const c = aim(t);
        deal(e, t, 44 * powerOf(e) / 100);
        if (isFighter(t)) { const ts2 = state(t); ts2.stunUntil = Math.max(ts2.stunUntil, now() + 10); }
        fx(e.dimension, "streak", c, C.hakai, 2, 0.4, { count: 24, speed: 12 });
        explosion(e, c, { radius: 2.2, dmg: 10 * powerOf(e) / 100, color: C.hakai, knock: 1.6 });
        later(8, () => { if (e.isValid) setPose(e, 0); });
      });
    } }),
};
SAS.dragonFlame = () => ({ id: "dragonflame", label: "Dragon Flame Jutsu", cd: 220, cost: 110, min: 0, max: 22, weight: 4,
  run(e, s, t) {  // a stream of fire racing along a line to the target
    busy(s, 18); face(e, aim(t)); setPose(e, POSE.SEAL); announce(e, "§6§lFire Style: Dragon Flame Jutsu!");
    later(6, () => {
      if (!e.isValid) return;
      setPose(e, 4);
      const { pos } = handPos(e, alive(t) ? t : e);
      const d = V.norm(V.sub(alive(t) ? aim(t) : V.add(pos, e.getViewDirection()), pos));
      every(1, 8, (i) => projectile(e, pos, d, { speed: 1.4, maxDist: 24, radius: 1.2, size: 1.4 + i * 0.1, color: C.fire, slot: 11,
        explode: i === 7 ? { radius: 3, dmg: 24 * powerOf(e) / 100, color: C.fire, knock: 1.4 } : undefined, dmg: 3 * powerOf(e) / 100, pierce: i < 7 }));
      later(12, () => { if (e.isValid) setPose(e, 0); });
    });
  } });
SAS.fuma = () => ({ id: "fuma", label: "Demon Wind Shuriken", cd: 160, cost: 50, min: 0, max: 24, weight: 3,
  run(e, s, t) {  // the giant folding shuriken, with a second one hidden in its shadow
    busy(s, 14); face(e, aim(t)); setPose(e, 13); announce(e, "§7§lDemon Wind Shadow Shuriken! §8— a second one hides in its shadow");
    const { pos } = handPos(e, alive(t) ? t : e);
    const d = V.norm(V.sub(alive(t) ? aim(t) : V.add(pos, e.getViewDirection()), pos));
    for (const k of [0, 4]) later(k, () => projectile(e, pos, d, { speed: 1.3, maxDist: 26, radius: 1.2, size: 1.0, color: C.silver, trail: true,
      explode: { radius: 1.6, dmg: 12 * powerOf(e) / 100, color: C.silver, knock: 0.6 } }));
    later(10, () => { if (e.isValid) setPose(e, 0); });
  } });
SAS.katana = () => SIG.rush("chidorikatana", "Chidori Katana", { say: "§b§lChidori Katana! §7— lightning runs down the Kusanagi", color: C.kameBlue, dmg: 10, finisher: 34, hits: 4, poses: [19, 28, 19, 5] });
SAS.onslaught = () => ({ id: "onslaught", label: "Susanoo Onslaught", cd: 420, cost: 260, min: 0, max: 26, weight: 6, cond: (e) => susStage(e) >= 1,
  run(e, s, t) {  // the Susanoo itself fights: the sword, the fist, then the bow
    busy(s, 40); setPose(e, 26); announce(e, "§5§lSusanoo! §7— sword, fist, arrow");
    later(4, () => { susanooPose(e, 1, 16); if (alive(t)) { flyingSlash(e, t, { color: C.purple, dmg: 40 * powerOf(e) / 100, range: 30, roll: 85, size: 3.4 }); } });
    later(20, () => { susanooPose(e, 5, 14); if (alive(t)) { hitArea(e, V.up(t.location, 1), 4, 26 * powerOf(e) / 100, new Set(), { knock: 3, lift: 0.5 }); fx(e.dimension, "shock", t.location, C.purple, 7, 0.4); } });
    later(34, () => {
      susanooPose(e, 2, 16);
      if (!alive(t) || !e.isValid) return;
      const start = V.up(e.location, 4);
      projectile(e, start, V.norm(V.sub(aim(t), start)), { speed: 2.4, maxDist: 50, radius: 1.5, size: 1.6, color: C.purple, slot: 6, pierce: true, trail: true,
        dmg: 50 * powerOf(e) / 100, explode: { radius: 3.4, dmg: 20 * powerOf(e) / 100, color: C.purple, knock: 2 } });
    });
    later(40, () => { if (e.isValid) setPose(e, 0); });
  } });
const SASUKE_KID = {
  name: "Sasuke", color: "§9", energy: 520, regen: 10, energyName: "§6CHAKRA",
  dodge: (e) => 0.12,
  forms: [{ label: "Sharingan", power: 24 }, { label: "Cursed Seal Level 1", power: 34, aura: C.hakai }, { label: "Cursed Seal Level 2", power: 50, aura: C.purple }],
  thresholds: [0.7, 0.45], transformCd: 90, formSound: [null, "mob.wither.ambient", "mob.wither.spawn"],
  abilities: [SAS.fireball({ size: 1.8 }), SAS.phoenix(), SAS.lion(), SAS.chidori({ cond: G(0) }), SAS.blackChidori(), SAS.fuma(), SAS.dragonFlame()],
};
const SASUKE = {
  name: "Sasuke", color: "§9", energy: 900, regen: 16, energyName: "§6CHAKRA",
  dodge: (e) => (formOf(e) === 2 ? 0.18 : 0.14),  // the Sharingan reads the blow before it lands
  forms: [{ label: "Sharingan", power: 70 }, { label: "Cursed Seal Level 2", power: 80, aura: C.hakai }, { label: "Mangekyo Sharingan — Susanoo", power: 98, aura: C.purple }],
  thresholds: [0.7, 0.45], transformCd: 100, formSound: [null, "mob.wither.ambient", "mob.wither.spawn"],
  abilities: [SAS.katana(), SAS.dragonFlame(), SAS.onslaught(), SAS.chidori(), SAS.fireball(), SAS.nagashi(), SAS.spear(), SAS.senbon(), SAS.kirin(), SAS.genjutsu({ cond: G(0, 1) }),
    SAS.blackChidori(), SAS.amaterasu({ cond: G(2) }), SAS.kagutsuchi({ cond: G(2) }), SAS.arrow({ cond: G(2) })],
};
const SASUKE_WAR = {
  name: "Sasuke", color: "§5", energy: 1500, regen: 26, energyName: "§6CHAKRA",
  dodge: (e) => (formOf(e) === 2 ? 0.2 : 0.17),
  forms: [{ label: "Eternal Mangekyo — Susanoo", power: 150, aura: C.purple }, { label: "Perfect Susanoo", power: 175, aura: C.purple },
    { label: "Rinnegan — Six Paths chakra", power: 230, aura: C.galick }],
  thresholds: [0.6, 0.35], transformCd: 100, formSound: [null, "mob.wither.spawn", "beacon.activate"],
  abilities: [SAS.katana(), SAS.dragonFlame(), SAS.onslaught(), SAS.chidori({ dmg: 40 }), SAS.spear(), SAS.senbon(), SAS.nagashi(), SAS.kirin(), SAS.fireball({ size: 3 }), SAS.amaterasu(), SAS.kagutsuchi(),
    SAS.arrow({ say: "§5§lSusanoo: Yasaka Magatama!", dmg: 70 }), SAS.susSword({ cond: G(1, 2) }), SAS.indra(),
    SAS.ameno({ cond: G(2) }), SAS.chidori({ id: "susChidori", label: "Susanoo Chidori", say: "§5§lSusanoo Chidori!", color: C.purple, dmg: 60, cond: G(1, 2), teleport: true })],
};
const SASUKE_ADULT = {
  name: "Sasuke", color: "§5", energy: 1500, regen: 28, energyName: "§6CHAKRA",
  dodge: (e) => 0.19,
  forms: [{ label: "Rinnegan", power: 160, aura: C.galick }, { label: "Perfect Susanoo", power: 190, aura: C.purple }],
  thresholds: [0.5], transformCd: 100, formSound: [null, "mob.wither.spawn"],
  abilities: [SAS.katana(), SAS.onslaught(), SAS.chidori({ dmg: 42 }), SAS.spear(), SAS.kirin(), SAS.amaterasu(), SAS.kagutsuchi(), SAS.ameno(), SAS.raiha(),
    SAS.genjutsu({ label: "Rinnegan Genjutsu", say: "§5§l(the Rinnegan glows) §7— you are already in my genjutsu", stun: 34, dmg: 12 }),
    SAS.arrow({ cond: G(1), dmg: 76 }), SAS.susSword({ cond: G(1), dmg: 64 })],
};

// ------------------------------------------------------------------ Itachi Uchiha (Akatsuki)
const ITACHI = {
  name: "Itachi", color: "§4", energy: 1300, regen: 22, energyName: "§6CHAKRA",
  dodge: (e) => [0.18, 0.2, 0.2][formOf(e)] ?? 0.18,  // he sees every move before it starts
  forms: [{ label: "Sharingan", power: 85 }, { label: "Mangekyo Sharingan", power: 120, aura: C.red },
    { label: "Susanoo", power: 140, aura: C.red }],
  thresholds: [0.75, 0.5], transformCd: 110, formSound: [null, "mob.wither.ambient", "mob.wither.spawn"],
  abilities: [
    SIG.ball("watershark", "Water Shark Bullet", { say: "§9§lWater Style: Water Shark Bullet", color: C.kameBlue, count: 1, size: 1.8, dmg: 26, speed: 1.6, cd: 200, cost: 100, charge: 8 }),
    SIG.ball("magatama", "Susanoo: Yasaka Magatama", { say: "§c§lYasaka Magatama", color: C.red, count: 3, size: 1.4, dmg: 22, spread: 3, speed: 1.8, cd: 240, cost: 130, charge: 6, cond: G(2) }),
    SAS.fireball({ size: 2.8 }), SAS.phoenix(),
    SIG.ball("shuriken", "Shuriken Jutsu", { say: "§7§l(shuriken — every one finds its mark)", color: C.silver, count: 6, size: 0.35, dmg: 5, spread: 1.5, cd: 100, cost: 40, charge: 2, speed: 2.2 }),
    { id: "crows", label: "Crow Clone", cd: 200, cost: 90, min: 0, max: 30, weight: 4,
      run(e, s, t) {  // a flock of real crows bursts out of him and dives at the target
        busy(s, 12); face(e, aim(t)); setPose(e, POSE.SEAL); announce(e, "§0§lCrow Clone!");
        crowFlock(e, t, 5, 7);
        later(10, () => { if (e.isValid) setPose(e, 0); });
      } },
    SAS.genjutsu({ cond: G(0), say: "§c§l(the Sharingan turns) §7— genjutsu" }),
    { ...SAS.genjutsu({ label: "Tsukuyomi", say: "§4§lTsukuyomi. §7— seventy-two hours in an instant", stun: 50, dmg: 34, cond: G(1, 2) }), id: "tsukuyomi", cd: 520, cost: 260 },
    SAS.amaterasu({ cond: G(1, 2) }),
    SAS.arrow({ say: "§4§lSusanoo: Yasaka Magatama!", color: C.red, dmg: 64, cond: G(2) }),
    { id: "totsuka", label: "Totsuka Blade", cd: 520, cost: 320, min: 0, max: 30, weight: 6, cond: G(2),
      run(e, s, t) {  // the sealing sword: a long thrust of liquid fire that seals what it pierces
        busy(s, 22); setPose(e, 23); announce(e, "§4§lTotsuka Blade! §7— sealed for eternity");
        later(4, () => susanooPose(e, 1, 20));
        later(8, () => {
          if (!e.isValid) return;
          setPose(e, 19);
          flyingSlash(e, t, { color: C.red, dmg: 74 * powerOf(e) / 100, range: 30, roll: 0, carve: true, size: 3.4 });
          if (alive(t)) {
            if (isFighter(t)) { const ts2 = state(t); ts2.stunUntil = Math.max(ts2.stunUntil, now() + 30); }  // sealed in a drunken dream
            fx(t.dimension, "shock", t.location, C.red, 6, 0.4); implode(t.dimension, aim(t), C.red, 3, 24); shake(t.dimension, t.location, 0.35, 0.3);
          }
          later(10, () => { if (e.isValid) setPose(e, 0); });
        });
      } },
  ],
};

// ------------------------------------------------------------------ Kakashi Hatake (the Copy Ninja)
// Copy: he copies the technique his opponent used last and turns it back on them.
const COPY_BLOCK = /domain|shrine|transform|gigant|kaioken|barrier|rct|regen|heal|spiritbomb|clone/;
const KAKASHI = {
  name: "Kakashi", color: "§7", energy: 1200, regen: 20, energyName: "§6CHAKRA",
  dodge: (e) => [0.14, 0.17, 0.19][formOf(e)] ?? 0.14,
  forms: [{ label: "Copy Ninja", power: 60 }, { label: "Sharingan", power: 90, aura: C.red },
    { label: "Double Mangekyo — Susanoo", power: 150, aura: C.kameBlue }],
  thresholds: [0.8, 0.45], transformCd: 110, formSound: [null, "mob.wither.ambient", "beacon.activate"],
  abilities: [
    SIG.beam("shiden", "Purple Lightning", { say: "§5§lPurple Lightning! §7— Shiden", color: C.purple, dmg: 36, width: 1.0, length: 36, charge: 6, cd: 220, cost: 110 }),
    SIG.ball("kamuishuriken", "Susanoo: Kamui Shuriken", { say: "§5§lKamui Shuriken", color: C.void, count: 2, size: 1.8, dmg: 34, speed: 1.6, cd: 260, cost: 140, charge: 8, cond: G(2) }),
    SAS.chidori({ id: "raikiri", label: "Raikiri", say: "§b§lRaikiri! §7— the blade that cut lightning", dmg: 42 }),
    SIG.ball("hound", "Lightning Beast Running", { say: "§b§lLightning Release: Lightning Beast Running!", color: C.kameBlue, count: 1, size: 1.3, dmg: 30, homing: true, speed: 1.8, cd: 180, cost: 110 }),
    SIG.ball("waterdragon", "Water Dragon Bullet", { say: "§9§lWater Style: Water Dragon Bullet!", color: C.blue, count: 1, size: 2.4, dmg: 34, speed: 1.1, cd: 220, cost: 130, charge: 10, radius: 3.2 }),
    { id: "hounds", label: "Tracking Fang", cd: 300, cost: 120, min: 0, max: 24, weight: 4,
      run(e, s, t) {  // his ninja hounds burst out of the ground and pin the target
        busy(s, 12); setPose(e, 21); announce(e, "§6§lSummoning: Earth Style — Tracking Fang!");
        if (!alive(t)) return;
        later(2, () => { if (alive(t)) houndAmbush(e, t, 3); });
        later(8, () => {
          if (!alive(t)) return;
          fx(t.dimension, "shock", t.location, DUST, 4, 0.4);
          deal(e, t, 12 * powerOf(e) / 100);
          if (isFighter(t)) { const ts2 = state(t); ts2.stunUntil = Math.max(ts2.stunUntil, now() + 28); }
        });
        later(12, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "copy", label: "Copy", cd: 260, cost: 120, min: 0, max: 30, weight: 5, cond: G(1, 2),
      run(e, s, t) {  // the Sharingan copied it: the opponent's own last technique, turned back on them
        const td = FIGHTERS[t.typeId], tst = isFighter(t) ? state(t) : undefined;
        let pick;
        if (td && tst && tst.lastUsed) {
          const ids = Object.entries(tst.lastUsed).sort((a, b) => b[1] - a[1]).map(([k]) => k);
          for (const id of ids) {
            const a = td.abilities.find((x) => x.id === id);
            if (a && !COPY_BLOCK.test(id) && a.cost < 600) { pick = a; break; }
          }
        }
        if (!pick) { SAS.chidori({ id: "raikiri", dmg: 42 }).run(e, s, t); return; }
        fx(e.dimension, "flash", V.up(e.location, 1.6), C.red, 1.6, 0.3);
        try { pick.run(e, s, t, { dist: V.dist(e.location, t.location), power: powerOf(e), tPower: powerOf(t), hp: hpPct(e) }); } catch (err) { warn("copy", err); }
      } },
    { id: "kamui", label: "Kamui", cd: 420, cost: 240, min: 0, max: 36, weight: 5, cond: G(1, 2),
      run(e, s, t) {  // space twists round the target and tears it away into another dimension
        busy(s, 18); face(e, aim(t)); setPose(e, 26); announce(e, "§5§lKamui! §7— space itself twists");
        every(3, 8, (i) => {
          if (!alive(t)) return false;
          implode(t.dimension, aim(t), i % 2 ? C.black : C.purple, 2.6 - i * 0.2, 18);
          ring(t.dimension, aim(t), 1.8 - i * 0.15, C.purple, 14, 0.3);
          if (i % 2 === 1) deal(e, t, 10 * powerOf(e) / 100, true);
        });
        later(26, () => { if (alive(t)) { fx(t.dimension, "flash", aim(t), C.white, 3, 0.2); deal(e, t, 24 * powerOf(e) / 100); } });
        later(14, () => { if (e.isValid) setPose(e, 0); });
      } },
    SAS.chidori({ id: "kamuiraikiri", label: "Kamui Raikiri", say: "§5§lKamui Raikiri! §7— through space, straight to the heart", color: C.purple, dmg: 66, cond: G(2), teleport: true }),
    SAS.arrow({ say: "§b§lSusanoo: Kamui Shuriken!", color: C.kameBlue, dmg: 66, size: 1.6, cond: G(2) }),
  ],
};

// ------------------------------------------------------------------ Ichigo Kurosaki (Bleach)
// Getsuga colour per form: Shikai/Fullbring blue, Bankai black-red, Hollow/Vasto red, Mugetsu black, True Bankai blue-white
const ICH_GETSUGA = [C.kameBlue, C.kameBlue, C.haki, C.red, C.red, C.black, C.bigBang];
const ICHIGO = {
  name: "Ichigo", color: "§6", energy: 1600, regen: 28, energyName: "§bREIATSU",
  dodge: (e) => [0.12, 0.14, 0.15, 0.15, 0.17, 0.15, 0.16][formOf(e)] ?? 0.12,  // Bankai/Sonido speed
  forms: [
    { label: "Shikai — Zangetsu", power: 55 },
    { label: "Complete Fullbring", power: 70, aura: C.white },
    { label: "Bankai — Tensa Zangetsu", power: 90, aura: C.black },
    { label: "Hollow Mask", power: 110, aura: C.red },
    { label: "Vasto Lorde", power: 140, aura: C.haki },
    { label: "Final Getsuga Tensho (Mugetsu)", power: 210, aura: C.black },
    { label: "True Bankai — Zangetsu", power: 225, aura: C.bigBang },
  ],
  thresholds: [0.85, 0.72, 0.6, 0.48, 0.36, 0.25], transformCd: 80,
  formSound: [null, "beacon.activate", "mob.wither.spawn", "mob.enderdragon.growl", "mob.enderdragon.growl", "mob.wither.spawn", "beacon.power"],
  abilities: [
    SIG.slash("getsugabarrage", "Getsuga Tensho Barrage", { cond: G(2, 3, 6), say: "§4§lGetsuga — Getsuga — GETSUGA TENSHO!", color: C.haki, count: 3, dmg: 26, size: 2.2, cd: 300, cost: 200 }),
    SIG.slash("cerogetsuga", "Cero Getsuga", { cond: G(3, 4), say: "§4§lA Getsuga Tensho soaked in Cero!", color: C.red, count: 1, dmg: 60, size: 3.2, cd: 320, cost: 220 }),
    { id: "getsuga", label: "Getsuga Tensho", cd: 110, cost: 70, min: 0, max: 30, weight: 5, cond: G(0, 1, 2, 3, 6),
      run(e, s, t) {
        busy(s, 14); setPose(e, POSE.BIG_SLASH); announce(e, formOf(e) === 3 ? "§4§lGetsuga... TENSHO! §7(the mask's red reiatsu)" : "§b§lGetsuga... TENSHO!");
        const f = formOf(e), col = ICH_GETSUGA[f];
        flyingSlash(e, t, { color: col, dmg: 30 * powerOf(e) / 100, range: 28, roll: 20, carve: true, size: 1.6 + f * 0.2 });
        if (f >= 2) flyingSlash(e, t, { color: C.white, dmg: 0, range: 28, roll: 20, size: 1.1 + f * 0.15 });  // the bright edge
        later(10, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "clothswing", label: "Zangetsu: Cloth Swing", cd: 150, cost: 60, min: 0, max: 3.4, weight: 4, cond: G(0),
      run(e, s, t) {
        busy(s, 18); setPose(e, 24); announce(e, "§f§lZangetsu! §7— swung round by its cloth");
        const dim = e.dimension, hit = new Set();
        every(3, 5, (i) => {
          if (!e.isValid) return false;
          ring(dim, V.up(e.location, 1), 3.6, C.white, 22, 0.4);
          const v = slashVfx(dim, V.up(e.location, 1), { x: Math.cos(i * 1.3), y: 0, z: Math.sin(i * 1.3) }, C.kameBlue, 1.8, 0);  // W2: swung flat round him
          later(3, () => killVfx(v));
          if (i === 2) hitArea(e, V.up(e.location, 1), 4.2, 26 * powerOf(e) / 100, hit, { knock: 1.6, lift: 0.4 });
        });
        later(16, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "bringer", label: "Bringer Light", cd: 140, cost: 80, min: 0, max: 22, weight: 5, cond: G(1),
      run(e, s, t) {
        busy(s, 20); announce(e, "§f§lFullbring: Bringer Light!");
        every(4, 4, (i) => {
          if (!alive(t) || !e.isValid) return false;
          fx(e.dimension, "streak", V.up(e.location, 1), C.white, 1.4, 0.4, { count: 12, speed: 8 });
          afterimage(e); teleportNear(e, t, i % 2 === 0, 1.4); setPose(e, i % 2 ? 28 : 19);
          slashMarks(e, t, C.kameBlue, 2, 6 * powerOf(e) / 100);
          if (i === 3) setPose(e, 0);
        });
      } },
    { id: "fbgetsuga", label: "Fullbring Getsuga Tensho", cd: 200, cost: 120, min: 0, max: 30, weight: 4, cond: G(1),
      run(e, s, t) {
        busy(s, 18); setPose(e, 1); announce(e, "§b§lFullbring... §f§lGetsuga Tensho!");
        flyingSlash(e, t, { color: C.kameBlue, dmg: 40 * powerOf(e) / 100, range: 30, roll: 0, carve: true, size: 2.4 });
        flyingSlash(e, t, { color: C.white, dmg: 0, range: 30, roll: 0, size: 1.5 });
        later(12, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "jujisho", label: "Getsuga Jujisho", cd: 220, cost: 130, min: 0, max: 28, weight: 4, cond: G(2, 3, 6),
      run(e, s, t) {
        busy(s, 16); setPose(e, 1); announce(e, "§4§lGetsuga Jujisho!");
        const col = ICH_GETSUGA[formOf(e)];
        for (const roll of [45, -45]) flyingSlash(e, t, { color: col, dmg: 28 * powerOf(e) / 100, range: 28, roll, carve: true, size: 1.8 });
        later(10, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "kuroi", label: "Kuroi Getsuga", cd: 300, cost: 180, min: 0, max: 34, weight: 5, cond: G(2, 3),
      run(e, s, t) {
        busy(s, 22); setPose(e, 22); announce(e, "§0§lKuroi... §4§lGetsuga! §7— the black moon fang");
        every(2, 5, () => { if (e.isValid) fx(e.dimension, "aura", e.location, C.black, 1.6, 0.6, { count: 14, speed: 2.5 }); });
        later(10, () => {
          if (!e.isValid) return;
          setPose(e, 19);
          flyingSlash(e, t, { color: C.black, dmg: 48 * powerOf(e) / 100, range: 34, roll: 10, carve: true, size: 3.0 });
          flyingSlash(e, t, { color: C.haki, dmg: 0, range: 34, roll: 10, size: 3.4 });
          shake(e.dimension, e.location, 0.3, 0.3);
          later(10, () => { if (e.isValid) setPose(e, 0); });
        });
      } },
    { id: "shunpo", label: "Flash Step", cd: 160, cost: 90, min: 0, max: 20, weight: 4, cond: G(2, 3, 6),
      run(e, s, t) {
        busy(s, 20); announce(e, "§f§lFlash Step!");
        every(4, 4, (i) => {
          if (!alive(t) || !e.isValid) return false;
          afterimage(e); teleportNear(e, t, i % 2 === 0, 1.4); setPose(e, i % 2 ? 28 : 19);
          slashMarks(e, t, formOf(e) === 6 ? C.bigBang : C.haki, 2, 6 * powerOf(e) / 100);
          if (i === 3) setPose(e, 0);
        });
      } },
    { id: "cero", label: "Cero", cd: 260, cost: 180, min: 0, max: 40, weight: 5, cond: G(3),
      run(e, s, t) {
        busy(s, 26); face(e, aim(t)); announce(e, "§4§lCero!");
        chargeOrb(e, t, 12, C.red, 0.3, 1.2, 4);
        later(12, () => {
          if (!e.isValid) return;
          beam(e, alive(t) ? t : e, { color: C.red, width: 1.3, length: 40, dmg: 70 * powerOf(e) / 100, carve: 1, blast: 3.5, ticks: 6 });
          later(14, () => { if (e.isValid) setPose(e, 0); });
        });
      } },
    { id: "regen", label: "Instant Regeneration", cd: 600, cost: 120, min: 0, max: 60, weight: 8, cond: (e, s, c) => (formOf(e) === 3 || formOf(e) === 4) && c.hp < 0.5,
      run(e, s) {
        busy(s, 12); setPose(e, 22); announce(e, "§4§l(the Hollow's flesh knits back together)");
        const h = health(e);
        if (h) h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + h.effectiveMax * 0.12));
        fx(e.dimension, "aura", e.location, C.white, 1.2, 0.8, { count: 22, speed: 2 });
        burst(e.dimension, V.up(e.location, 1), C.red, 14, 2, 0.3, 0.4);
        later(10, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "sonido", label: "Sonido Claws", cd: 140, cost: 80, min: 0, max: 22, weight: 5, cond: G(4),
      run(e, s, t) {
        busy(s, 22); announce(e, "§4§l(Sonido — he is simply there)");
        every(4, 5, (i) => {
          if (!alive(t) || !e.isValid) return false;
          afterimage(e); teleportNear(e, t, i % 2 === 0, 1.2); setPose(e, i % 2 ? 34 : 9);
          slashMarks(e, t, C.haki, 1, 9 * powerOf(e) / 100);
          fx(t.dimension, "shock_v", aim(t), C.red, 2, 0.3);
          if (i === 4) setPose(e, 0);
        });
      } },
    { id: "hornCero", label: "Cero (Vasto Lorde)", cd: 320, cost: 220, min: 0, max: 44, weight: 6, cond: G(4),
      run(e, s, t) {
        busy(s, 30); face(e, aim(t)); announce(e, "§0§lCero... §4§lfrom between the horns");
        chargeOrb(e, t, 16, C.haki, 0.4, 1.8, 2);
        every(2, 8, () => { if (e.isValid) fx(e.dimension, "orb", V.up(e.location, 2.4), C.black, 1.4, 0.2); });
        later(16, () => {
          if (!e.isValid) return;
          beam(e, alive(t) ? t : e, { color: C.haki, width: 2.2, length: 46, dmg: 110 * powerOf(e) / 100, carve: 2, blast: 5, ticks: 7, pitch: 0.6 });
          later(16, () => { if (e.isValid) setPose(e, 0); });
        });
      } },
    { id: "mugetsu", label: "Mugetsu", cd: 900, cost: 700, min: 0, max: 40, weight: 7, cond: G(5),
      run(e, s, t) {
        busy(s, 40); setPose(e, 23); announce(e, "§0§lFinal Getsuga Tensho... §4§lMUGETSU");
        const dim = e.dimension;
        every(2, 10, () => { if (e.isValid) fx(dim, "aura", e.location, C.black, 2, 0.8, { count: 18, speed: 3 }); });
        later(20, () => {
          if (!e.isValid) return;
          setPose(e, 19);
          beam(e, alive(t) ? t : e, { color: C.black, width: 3.2, length: 48, dmg: 200 * powerOf(e) / 100, carve: 3, blast: 7, ticks: 10, pitch: 0.5 });
          later(20, () => { if (e.isValid) setPose(e, 0); });
        });
      } },
    { id: "barehand", label: "One Hand", cd: 150, cost: 60, min: 0, max: 18, weight: 5, cond: G(5),
      run(e, s, t) {  // Final Getsuga Ichigo stops the blade with a bare hand, then one blow ends it
        busy(s, 18); announce(e, "§0§l(he catches it bare-handed)");
        afterimage(e); teleportNear(e, t, false, 1.3); setPose(e, 13);
        if (isFighter(t)) { const ts2 = state(t); ts2.stunUntil = Math.max(ts2.stunUntil, now() + 10); }
        later(8, () => {
          if (!e.isValid || !alive(t)) return;
          setPose(e, 5);
          deal(e, t, 50 * powerOf(e) / 100);
          fx(t.dimension, "shock", t.location, C.black, 6, 0.4); fx(t.dimension, "flash", aim(t), C.white, 3, 0.2);
          try { t.applyKnockback({ x: 0, z: 0 }, lowLift(0.8)); } catch (err) { /* ignore */ }
          later(8, () => { if (e.isValid) setPose(e, 0); });
        });
      } },
    { id: "trueGetsuga", label: "Getsuga Tensho — True Bankai", cd: 260, cost: 200, min: 0, max: 40, weight: 6, cond: G(6),
      run(e, s, t) {
        busy(s, 24); setPose(e, 22); announce(e, "§b§lZangetsu... §f§lGETSUGA TENSHO! §7— both blades at once");
        every(2, 5, () => { if (e.isValid) fx(e.dimension, "aura", e.location, C.bigBang, 1.8, 0.6, { count: 14, speed: 3 }); });
        later(10, () => {
          if (!e.isValid) return;
          setPose(e, 1);
          flyingSlash(e, t, { color: C.bigBang, dmg: 70 * powerOf(e) / 100, range: 40, roll: 0, carve: true, size: 3.6 });
          flyingSlash(e, t, { color: C.white, dmg: 0, range: 40, roll: 0, size: 2.4 });
          flyingSlash(e, t, { color: C.black, dmg: 20 * powerOf(e) / 100, range: 34, roll: 90, size: 1.8 });  // the short blade's black fang
          shake(e.dimension, e.location, 0.4, 0.4);
          later(12, () => { if (e.isValid) setPose(e, 0); });
        });
      } },
  ],
};

// ------------------------------------------------------------------ Tanjiro Kamado (Demon Slayer)
const TANJIRO = {
  name: "Tanjiro", color: "§2", energy: 700, regen: 14, energyName: "§bBREATH",
  dodge: () => 0.1,
  forms: [{ label: "Water Breathing", power: 40 }, { label: "Hinokami Kagura (Sun Breathing)", power: 50, aura: C.fire },
    { label: "Demon Slayer Mark — Crimson Blade", power: 66, aura: C.fire }],
  thresholds: [0.75, 0.45], transformCd: 100, formSound: [null, "mob.blaze.shoot", "mob.blaze.shoot"],
  abilities: [
    { id: "surface", label: "Water Surface Slash", cd: 90, cost: 40, min: 0, max: 12, weight: 4, cond: G(0),
      run(e, s, t) {
        busy(s, 12); announce(e, "§b§lWater Breathing, First Form: Water Surface Slash!");
        afterimage(e); teleportNear(e, t, false, 1.5); setPose(e, 19);
        const v = slashVfx(e.dimension, aim(t), V.norm(V.sub(aim(t), aim(e))), C.kameBlue, 1.6, 0);
        later(5, () => killVfx(v));
        deal(e, t, 20 * powerOf(e) / 100);
        burst(e.dimension, aim(t), C.kameBlue, 18, 3, 0.4, 0.5);
        later(8, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "wheel", label: "Water Wheel", cd: 130, cost: 60, min: 0, max: 10, weight: 4, cond: G(0),
      run(e, s, t) {
        busy(s, 14); announce(e, "§b§lSecond Form: Water Wheel!");
        afterimage(e); teleportNear(e, t, false, 1.5); setPose(e, POSE.VSPIN);
        w2Wheel(e.dimension, aim(t), w2Flat(e, t), FX2D_SKIN.water, 1.4, 4, true);  // W2: a vertical wheel along the blow
        deal(e, t, 24 * powerOf(e) / 100);
        try { t.applyKnockback({ x: 0, z: 0 }, lowLift(0.9)); } catch (err) { /* ignore */ }
        later(10, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "flux", label: "Constant Flux", cd: 260, cost: 140, min: 0, max: 20, weight: 5, cond: G(0),
      run(e, s, t) {
        busy(s, 26); announce(e, "§b§lTenth Form: Constant Flux! §7— the water dragon");
        const dim = e.dimension;
        every(3, 7, (i) => {  // a flowing water dragon that hits harder with every turn
          if (!alive(t) || !e.isValid) return false;
          afterimage(e); teleportNear(e, t, i % 2 === 0, 1.6); setPose(e, i % 2 ? 28 : 19);
          const v = slashVfx(dim, aim(t), V.norm(V.sub(aim(t), aim(e))), C.kameBlue, 1.2 + i * 0.15, swordRoll(i));
          later(4, () => killVfx(v));
          deal(e, t, (5 + i * 1.5) * powerOf(e) / 100);
          for (let k = 0; k < 10; k++) fx(dim, "orb", V.add(aim(t), { x: Math.cos(k + i) * 1.4, y: (k - 5) * 0.2, z: Math.sin(k + i) * 1.4 }), C.kameBlue, 0.6, 0.5);
          if (i === 6) setPose(e, 0);
        });
      } },
    { id: "nezuko", label: "Nezuko: Exploding Blood", cd: 900, cost: 0, min: 0, max: 4.2, weight: 9, cond: (e, s, c) => c.hp < 0.4,
      run(e, s, t) {
        busy(s, 16); setPose(e, 1); announce(e, "§d§lNezuko! §5§lBlood Demon Art: Exploding Blood!");
        const dim = e.dimension, c = V.up(e.location, 1), pink = { red: 1, green: 0.35, blue: 0.6 };
        burst(dim, V.up(e.location, 1.6), pink, 30, 4, 0.5, 0.6);   // she bursts out of the box on his back
        fx(dim, "shock", e.location, pink, 9, 0.5);
        ring(dim, V.up(e.location, 0.3), 4, pink, 30, 0.5);
        hitArea(e, c, 4.5, 18 * powerOf(e) / 100, new Set(), { knock: 1.4, lift: 0.3 });
        every(8, 6, () => {  // the blood keeps burning on the enemies around him
          if (!e.isValid) return false;
          let list = []; try { list = dim.getEntities({ location: e.location, maxDistance: 5 }); } catch (err) { /* ignore */ }
          for (const o of list) if (canHit(e, teamOf(e), o)) { deal(e, o, 3 * powerOf(e) / 100); fx(dim, "aura", o.location, pink, 1, 0.5, { count: 6, speed: 1.5 }); }
        });
        later(14, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "calm", label: "Dead Calm", cd: 300, cost: 120, min: 0, max: 8, weight: 3, cond: G(0),
      run(e, s, t) {
        busy(s, 40); setPose(e, 19); announce(e, "§b§lEleventh Form: Dead Calm §7— every blow is turned aside");
        s.calmUntil = now() + 40;
        every(4, 10, () => { if (e.isValid) ring(e.dimension, V.up(e.location, 0.1), 1.6, C.kameBlue, 18, 0.35); });
        later(40, () => { if (e.isValid) setPose(e, 0); });
      } },
    SIG.strike("dance", "Hinokami Kagura: Dance", { say: "§6§lHinokami Kagura: Dance!", color: C.fire, blade: true, hits: 2, dmg: 13, finisher: 13, cd: 110, cost: 60, size: 1.6, roll: 30, poses: [19, 28], cond: G(1, 2) }),
    { id: "bluesky", label: "Clear Blue Sky", cd: 180, cost: 90, min: 0, max: 3.2, weight: 4, cond: G(1, 2),
      run(e, s, t) {
        busy(s, 16); setPose(e, 24); announce(e, "§6§lHinokami Kagura: Clear Blue Sky!");
        const dim = e.dimension;
        ring(dim, V.up(e.location, 1), 3.5, C.fire, 32, 0.6); fx(dim, "shock", e.location, C.fire, 7, 0.4);
        hitArea(e, V.up(e.location, 1), 4, 24 * powerOf(e) / 100, new Set(), { knock: 1.6, lift: 0.4 });
        later(14, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "sunflower", label: "Sunflower Thrust", cd: 160, cost: 80, min: 0, max: 14, weight: 4, cond: G(1, 2),
      run(e, s, t) {
        busy(s, 12); announce(e, "§6§lHinokami Kagura: Sunflower Thrust!");
        afterimage(e); teleportNear(e, t, false, 1.4); setPose(e, 5);
        deal(e, t, 34 * powerOf(e) / 100);
        fx(e.dimension, "flash", aim(t), C.fire, 3, 0.25); burst(e.dimension, aim(t), C.fire, 24, 5, 0.45, 0.5);
        later(8, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "flowing", label: "Flowing Dance", cd: 140, cost: 60, min: 0, max: 10, weight: 4, cond: G(0),
      run(e, s, t) {
        busy(s, 18); announce(e, "§b§lWater Breathing, Third Form: Flowing Dance!");
        every(3, 4, (i) => {
          if (!alive(t) || !e.isValid) return false;
          afterimage(e); teleportNear(e, t, i % 2 === 0, 1.5); setPose(e, i % 2 ? 28 : 19);
          const v = slashVfx(e.dimension, aim(t), V.norm(V.sub(aim(t), aim(e))), C.kameBlue, 1.3, swordRoll(i)); later(4, () => killVfx(v));
          deal(e, t, 7 * powerOf(e) / 100);
          if (i === 3) setPose(e, 0);
        });
      } },
    { id: "tide", label: "Striking Tide", cd: 170, cost: 80, min: 0, max: 10, weight: 4, cond: G(0),
      run(e, s, t) {
        busy(s, 18); announce(e, "§b§lFourth Form: Striking Tide!");
        afterimage(e); teleportNear(e, t, false, 1.5);
        slashMarks(e, t, C.kameBlue, 4, 6 * powerOf(e) / 100);
        every(2, 4, (i) => { if (alive(t)) fx(t.dimension, "shock_v", aim(t), C.kameBlue, 2 + i * 0.4, 0.3); });
        later(10, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "ripple", label: "Drop Ripple Thrust", cd: 120, cost: 50, min: 0, max: 8, weight: 3, cond: G(0),
      run(e, s, t) {
        busy(s, 10); announce(e, "§b§lSeventh Form: Drop Ripple Thrust!");
        afterimage(e); teleportNear(e, t, false, 1.4); setPose(e, 5);
        deal(e, t, 24 * powerOf(e) / 100);
        ring(e.dimension, aim(t), 1.4, C.kameBlue, 20, 0.4); fx(e.dimension, "flash", aim(t), C.white, 2, 0.15);
        later(8, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "basin", label: "Waterfall Basin", cd: 160, cost: 70, min: 0, max: 8, weight: 4, cond: G(0),
      run(e, s, t) {
        busy(s, 16); announce(e, "§b§lEighth Form: Waterfall Basin!");
        if (alive(t)) { try { e.teleport(V.up(t.location, 3), { facingLocation: aim(t) }); } catch (err) { /* ignore */ } }
        setPose(e, 10);
        later(4, () => {
          if (!e.isValid || !alive(t)) return;
          for (let y = 3; y > 0; y -= 0.5) fx(e.dimension, "orb", V.up(t.location, y), C.kameBlue, 1.4, 0.4);
          deal(e, t, 30 * powerOf(e) / 100);
          fx(e.dimension, "shock", t.location, C.kameBlue, 5, 0.4);
          later(8, () => { if (e.isValid) setPose(e, 0); });
        });
      } },
    { id: "headbutt", label: "Headbutt", cd: 220, cost: 30, min: 0, max: 4, weight: 3,
      run(e, s, t) {  // the hardest head in the Demon Slayer Corps
        busy(s, 12); announce(e, "§2§lTanjiro's HEADBUTT! §7— his skull is harder than a rock");
        afterimage(e); teleportNear(e, t, false, 1.0); setPose(e, 11);
        deal(e, t, 20 * powerOf(e) / 100);
        if (isFighter(t)) { const ts2 = state(t); ts2.stunUntil = Math.max(ts2.stunUntil, now() + 14); }
        ring(t.dimension, V.up(t.location, 2.2), 0.6, C.kiYellow, 10, 0.5);
        fx(t.dimension, "flash", V.up(t.location, 1.6), C.white, 1.6, 0.15);
        later(8, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "firewheel", label: "Fire Wheel", cd: 150, cost: 70, min: 0, max: 10, weight: 4, cond: G(1, 2),
      run(e, s, t) {
        busy(s, 14); announce(e, "§6§lHinokami Kagura: Fire Wheel!");
        if (alive(t)) { try { e.teleport(V.up(t.location, 2.6), { facingLocation: aim(t) }); } catch (err) { /* ignore */ } }
        setPose(e, POSE.VSPIN);
        w2Wheel(e.dimension, V.up(e.location, 1), w2Flat(e, t), FX2D_SKIN.sun, 1.6, 4, true);  // W2
        later(4, () => {
          if (!e.isValid || !alive(t)) return;
          deal(e, t, 30 * powerOf(e) / 100);
          fx(e.dimension, "shock", t.location, C.fire, 5, 0.4);
          later(8, () => { if (e.isValid) setPose(e, 0); });
        });
      } },
    { id: "halo", label: "Dragon Sun Halo Head Dance", cd: 260, cost: 140, min: 0, max: 20, weight: 5, cond: G(1, 2),
      run(e, s, t) {
        busy(s, 26); announce(e, "§6§lHinokami Kagura: Dragon Sun Halo Head Dance! §7— a dragon of fire");
        const dim = e.dimension;
        every(3, 7, (i) => {  // the fiery dragon coils round the target while he slashes
          if (!alive(t) || !e.isValid) return false;
          afterimage(e); teleportNear(e, t, i % 2 === 0, 1.6); setPose(e, i % 2 ? 28 : 19);
          for (let k = 0; k < 12; k++) {
            const a = k * 0.5 + i;
            fx(dim, "orb", V.add(aim(t), { x: Math.cos(a) * 1.6, y: (k - 6) * 0.18, z: Math.sin(a) * 1.6 }), C.fire, 0.8, 0.5);
          }
          deal(e, t, 8 * powerOf(e) / 100);
          if (i === 6) setPose(e, 0);
        });
      } },
    { id: "bones", label: "Burning Bones Summer Sun", cd: 200, cost: 100, min: 0, max: 3.0, weight: 4, cond: G(2),
      run(e, s, t) {
        busy(s, 14); setPose(e, 24); announce(e, "§6§lBurning Bones, Summer Sun!");
        const dim = e.dimension;
        ring(dim, V.up(e.location, 1), 3.2, C.fire, 30, 0.5); ring(dim, V.up(e.location, 1.4), 2.4, C.flash, 24, 0.4);
        hitArea(e, V.up(e.location, 1), 3.8, 30 * powerOf(e) / 100, new Set(), { knock: 1.4, lift: 0.3 });
        later(12, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "setting", label: "Setting Sun Transformation", cd: 220, cost: 110, min: 0, max: 10, weight: 4, cond: G(2),
      run(e, s, t) {
        busy(s, 14); announce(e, "§6§lSetting Sun Transformation!");
        afterimage(e); teleportNear(e, t, true, 1.4); setPose(e, 28);
        w2Wheel(e.dimension, aim(t), w2Flat(e, t), FX2D_SKIN.sun, 2, 4, false);  // W2: a flat spinning cut
        deal(e, t, 36 * powerOf(e) / 100);
        burst(e.dimension, aim(t), C.fire, 22, 4, 0.45, 0.5);
        later(8, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "thirteenth", label: "Hinokami Kagura: Thirteenth Form", cd: 900, cost: 400, min: 0, max: 14, weight: 7, cond: G(2),
      run(e, s, t) {  // all twelve forms linked in one endless circle — the form that was made to kill Muzan
        busy(s, 44); announce(e, "§c§lSun Breathing, Thirteenth Form! §7— all twelve dances linked without end");
        const dim = e.dimension;
        every(3, 12, (i) => {
          if (!alive(t) || !e.isValid) return false;
          afterimage(e); teleportNear(e, t, i % 2 === 0, 1.5); setPose(e, [19, 28, 24, 5, 19, 28, 10, 24, 19, 28, 5, 1][i]);
          const v = slashVfx(dim, aim(t), w2CutDir(e, aim(t)), i % 3 ? C.fire : C.flash, 1.6, swordRoll(i));  // W2: along the blow
          later(4, () => killVfx(v));
          deal(e, t, 8 * powerOf(e) / 100);
          if (i === 11) { explosion(e, aim(t), { radius: 3.5, dmg: 30 * powerOf(e) / 100, color: C.fire, knock: 2 }); setPose(e, 0); }
        });
      } },
  ],
};

// ------------------------------------------------------------------ Demon Slayer: the demons
// A lash of flesh: a curved line of particles from the hand to the target, then the cut.
function whipLash(e, t, color, dmg, o = {}) {
  if (!alive(t)) return;
  const dim = e.dimension;
  const { pos } = handPos(e, t);
  const end = aim(t);
  const side = sideOf(V.norm(V.sub(end, pos)));
  const bend = (o.bend ?? 1.6) * (Math.random() < 0.5 ? -1 : 1);
  for (let k = 0; k <= 16; k++) {
    const u = k / 16, arc = Math.sin(u * Math.PI) * bend;
    fx(dim, "orb", V.add(V.add(pos, V.mul(V.sub(end, pos), u)), V.add(V.mul(side, arc), { x: 0, y: arc * 0.4, z: 0 })), color, 0.5, 0.3);
  }
  const v = slashVfx(dim, end, V.norm(V.sub(end, pos)), color, 1.2);
  later(4, () => killVfx(v));
  deal(e, t, dmg);
  burst(dim, end, color, 10, 3, 0.35, 0.4);
}
const regenAbility = (label, say, pct, cond, cd = 600) => ({ id: "regen", label, cd, cost: 100, min: 0, max: 60, weight: 8, cond: (e, s, c) => (!cond || cond(e)) && c.hp < 0.5,
  run(e, s) {
    busy(s, 10); setPose(e, 22); announce(e, say);
    const h = health(e);
    if (h) h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + h.effectiveMax * pct));
    fx(e.dimension, "aura", e.location, C.blood, 1.2, 0.8, { count: 24, speed: 2 });
    burst(e.dimension, V.up(e.location, 1), C.blood, 16, 2, 0.35, 0.5);
    later(10, () => { if (e.isValid) setPose(e, 0); });
  } });

const TANJIRO_DEMON = {
  name: "Tanjiro", color: "§4", energy: 900, regen: 18, energyName: "§4BLOOD",
  dodge: () => 0.12,
  forms: [{ label: "Demon (feral)", power: 70, aura: C.blood }, { label: "Demon King — the sun conquered", power: 86, aura: C.fire }],
  thresholds: [0.55], transformCd: 100, formSound: [null, "mob.enderdragon.growl"],
  abilities: [
    { id: "claws", label: "Feral Claws", cd: 100, cost: 40, min: 0, max: 10, weight: 5,
      run(e, s, t) {
        busy(s, 16); announce(e, "§4§l(a feral snarl — he lunges)");
        every(3, 4, (i) => {
          if (!alive(t) || !e.isValid) return false;
          afterimage(e); teleportNear(e, t, i % 2 === 0, 1.2); setPose(e, 34);
          slashMarks(e, t, C.blood, 1, 7 * powerOf(e) / 100);
          if (i === 3) later(4, () => { if (e.isValid) setPose(e, 0); });
        });
      } },
    { id: "roar", label: "Demon Roar", cd: 220, cost: 90, min: 0, max: 3.8, weight: 4,
      run(e, s, t) {
        busy(s, 14); setPose(e, 22); setExpr(e, 1, 20); announce(e, "§4§lGRRAAAAAH!");
        const dim = e.dimension;
        fx(dim, "shock", e.location, C.blood, 8, 0.5); ring(dim, V.up(e.location, 0.3), 4, C.blood, 28, 0.5);
        sound(dim, "mob.ravager.roar", e.location, 1.6, 1.2);
        hitArea(e, V.up(e.location, 1), 4.6, 16 * powerOf(e) / 100, new Set(), { knock: 2.6, lift: 0.5 });
        later(12, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "bite", label: "Demon Bite", cd: 160, cost: 60, min: 0, max: 6, weight: 4,
      run(e, s, t) {
        busy(s, 12); announce(e, "§4§l(he bites down — the blood heals him)");
        afterimage(e); teleportNear(e, t, false, 1.0); setPose(e, 11); setExpr(e, 1, 12);
        deal(e, t, 24 * powerOf(e) / 100);
        const h = health(e); if (h) h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + 30));
        burst(e.dimension, aim(t), C.blood, 18, 3, 0.4, 0.5);
        later(8, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "headbutt", label: "Demon Headbutt", cd: 220, cost: 30, min: 0, max: 4, weight: 3,
      run(e, s, t) {
        busy(s, 12); announce(e, "§4§lDEMON HEADBUTT! §7— even harder than before");
        afterimage(e); teleportNear(e, t, false, 1.0); setPose(e, 11);
        deal(e, t, 26 * powerOf(e) / 100);
        if (isFighter(t)) { const ts2 = state(t); ts2.stunUntil = Math.max(ts2.stunUntil, now() + 16); }
        ring(t.dimension, V.up(t.location, 2.2), 0.6, C.kiYellow, 10, 0.5);
        later(8, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "tendrils", label: "Flesh Tendrils", cd: 180, cost: 100, min: 0, max: 14, weight: 5, cond: G(1),
      run(e, s, t) {
        busy(s, 18); setPose(e, 27); announce(e, "§4§lThe Demon King's blood! §7— tendrils burst from his back");
        every(3, 5, () => { if (e.isValid && alive(t)) whipLash(e, t, C.blood, 8 * powerOf(e) / 100, { bend: 2.4 }); });
        later(16, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "sunrush", label: "Sun-Proof Rampage", cd: 260, cost: 140, min: 0, max: 18, weight: 5, cond: G(1),
      run(e, s, t) {
        busy(s, 24); announce(e, "§6§lHe walks in the sunlight! §4§l— nothing can stop him now");
        every(4, 5, (i) => {
          if (!alive(t) || !e.isValid) return false;
          afterimage(e); teleportNear(e, t, i % 2 === 0, 1.2); setPose(e, [34, 5, 7, 34, 10][i]);
          deal(e, t, 9 * powerOf(e) / 100);
          fx(t.dimension, "shock_v", aim(t), C.fire, 2.6, 0.3);
          if (i === 4) later(6, () => { if (e.isValid) setPose(e, 0); });
        });
      } },
    regenAbility("Nigh-Absolute Regeneration", "§4§l(his wounds close almost instantly — he regrows what was cut)", 0.11, null, 600),
  ],
};

const MUZAN = {
  name: "Muzan", color: "§4", energy: 1300, regen: 24, energyName: "§4BLOOD",
  dodge: (e) => (formOf(e) ? 0.16 : 0.13),
  forms: [{ label: "Muzan Kibutsuji", power: 82, aura: C.blood }, { label: "Final Form — the Progenitor", power: 92, aura: C.blood }],
  thresholds: [0.65], transformCd: 100, formSound: [null, "mob.wither.spawn"],
  abilities: [
    { id: "whips", label: "Arm Whips", cd: 110, cost: 50, min: 0, max: 14, weight: 5,
      run(e, s, t) {
        busy(s, 18); setPose(e, 17); announce(e, "§d§l(his arms become flesh whips sharp as swords)");
        every(3, 4, (i) => { if (e.isValid && alive(t)) { setPose(e, i % 2 ? 17 : 28); whipLash(e, t, { red: 0.95, green: 0.5, blue: 0.6 }, 9 * powerOf(e) / 100); } });
        later(16, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "brambles", label: "Black Blood: Brambles", cd: 200, cost: 110, min: 0, max: 18, weight: 5,
      run(e, s, t) {
        busy(s, 18); face(e, aim(t)); setPose(e, 4); announce(e, "§4§lBlack Blood, Brambles! §7— Kokketsu Kikyoku");
        if (!alive(t)) return;
        const c = t.location, dim = e.dimension;
        every(2, 6, (i) => {  // thorny black-red tendrils erupt round the target and entangle it
          for (let k = 0; k < 6; k++) {
            const a = k + i * 0.9;
            for (let y = 0; y < 2.6; y += 0.4) fx(dim, "orb", V.add(c, { x: Math.cos(a) * (1.4 - y * 0.4), y, z: Math.sin(a) * (1.4 - y * 0.4) }), i % 2 ? C.black : C.blood, 0.45, 0.4);
          }
          if (alive(t)) deal(e, t, 5 * powerOf(e) / 100);
        });
        if (isFighter(t)) { const ts2 = state(t); ts2.stunUntil = Math.max(ts2.stunUntil, now() + 18); }
        later(14, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "predator", label: "Indiscriminate Predator", cd: 240, cost: 120, min: 0, max: 8, weight: 4,
      run(e, s, t) {  // the arm swells into a huge mouth full of eyes and devours
        busy(s, 16); announce(e, "§4§l(his arm becomes a monstrous maw — it devours)");
        afterimage(e); teleportNear(e, t, false, 1.5); setPose(e, 16);
        later(4, () => {
          if (!e.isValid || !alive(t)) return;
          deal(e, t, 30 * powerOf(e) / 100);
          const h = health(e); if (h) h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + 25));
          sphereFx(e.dimension, aim(t), 1.4, C.blood, 20, 0.6, "orb", 0.4);
          sound(e.dimension, "mob.ravager.bite", t.location, 1.4, 0.7);
          later(8, () => { if (e.isValid) setPose(e, 0); });
        });
      } },
    { id: "blood", label: "Demon King's Blood", cd: 320, cost: 140, min: 0, max: 10, weight: 4,
      run(e, s, t) {  // his blood floods the body and destroys the cells from inside
        busy(s, 12); announce(e, "§4§lMy blood will destroy your cells.");
        afterimage(e); teleportNear(e, t, false, 1.3); setPose(e, 5);
        deal(e, t, 12 * powerOf(e) / 100);
        every(10, 8, () => {
          if (!alive(t)) return false;
          deal(e, t, 4 * powerOf(e) / 100);
          fx(t.dimension, "aura", t.location, C.blood, 1, 0.6, { count: 8, speed: 1 });
        });
        if (t.typeId === "ab:tanjiro_demon" && isFighter(t)) {  // a demon of his blood: he seizes its cells
          const ts2 = state(t); ts2.stunUntil = Math.max(ts2.stunUntil, now() + 30);
          announce(e, "§4§lYou are a demon of MY blood. §7— your cells obey me");
        }
        later(8, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "backwhips", label: "Nine Back Whips", cd: 180, cost: 120, min: 0, max: 16, weight: 6, cond: G(1),
      run(e, s, t) {
        busy(s, 22); setPose(e, 27); announce(e, "§4§l(nine bladed whips tear out of his back)");
        every(2, 9, () => { if (e.isValid && alive(t)) whipLash(e, t, C.blood, 6 * powerOf(e) / 100, { bend: 3 }); });
        later(20, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "suction", label: "Mouths: Suction", cd: 220, cost: 120, min: 0, max: 16, weight: 4, cond: G(1),
      run(e, s, t) {  // the mouths on his whips suck the target in to be sliced apart
        busy(s, 20); setPose(e, 27); announce(e, "§4§l(the mouths on his whips inhale — everything is dragged in)");
        const dim = e.dimension;
        every(2, 6, () => {
          if (!alive(t) || !e.isValid) return false;
          const d = V.norm(V.sub(e.location, t.location));
          try { t.applyKnockback({ x: d.x * 1.2, z: d.z * 1.2 }, lowLift(0.1)); } catch (err) { /* ignore */ }
          implode(dim, V.up(e.location, 1), C.blood, 4, 10);
        });
        later(12, () => { if (e.isValid && alive(t)) { slashMarks(e, t, C.blood, 4, 7 * powerOf(e) / 100); } });
        later(18, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "maw", label: "Chest Maw Shockwave", cd: 260, cost: 160, min: 0, max: 5.2, weight: 5, cond: G(1),
      run(e, s, t) {  // his torso splits into a giant mouth and blasts out a shockwave
        busy(s, 16); setPose(e, 27); setExpr(e, 1, 14); announce(e, "§4§l(his torso opens into a giant maw)");
        const dim = e.dimension;
        later(6, () => {
          if (!e.isValid) return;
          fx(dim, "shock", e.location, C.blood, 10, 0.5); fx(dim, "shock_v", V.up(e.location, 1.2), C.blood, 5, 0.4);
          sound(dim, "mob.ravager.roar", e.location, 2, 0.6);
          hitArea(e, V.up(e.location, 1), 6, 28 * powerOf(e) / 100, new Set(), { knock: 3, lift: 0.6 });
          later(8, () => { if (e.isValid) setPose(e, 0); });
        });
      } },
    regenAbility("Regeneration (five brains, seven hearts)", "§4§l(his flesh knits back — five brains, seven hearts)", 0.06, null, 800),
    { id: "infant", label: "Giant Infant Form", cd: 2000, cost: 0, min: 0, max: 20, weight: 10, cond: (e, s, c) => formOf(e) === 1 && c.hp < 0.3,
      run(e, s, t) {  // at the very end, to hide from the dawn, he swells into a gigantic infant of flesh
        busy(s, 40); setPose(e, 22); announce(e, "§4§lMuzan swells into a GIANT INFANT of flesh! §7— he will not die");
        const dim = e.dimension;
        const v = summonCreature(e, CR.infant, t, { behind: 3, life: 60, pose: 3, poseAt: 12 });
        later(30, () => creaturePose(v, 4));  // its jaws snap shut as the bite lands
        later(36, () => { if (alive(t)) { deal(e, t, 30 * powerOf(e) / 100); sound(dim, "mob.ravager.bite", t.location, 2, 0.4); } });
        later(22, () => {  // it crashes down on everything in front of it
          if (!e.isValid) return;
          const c = alive(t) ? t.location : e.location;
          fx(dim, "shock", c, C.blood, 12, 0.6); shake(dim, c, 0.7, 0.6);
          hitArea(e, V.up(c, 1), 7, 60 * powerOf(e) / 100, new Set(), { knock: 3, lift: 0.8 });
          const h = health(e); if (h) h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + h.effectiveMax * 0.05));
          later(10, () => { if (e.isValid) setPose(e, 0); });
        });
      } },
  ],
};

// ------------------------------------------------------------------ Broly (Dragon Ball Super)
const BG = C.zoro;  // Broly's green ki
const BROLY = {
  name: "Broly", color: "§a", energy: 2200, regen: 40, energyName: "§aKI",
  dodge: (e) => (formOf(e) >= 2 ? 0.1 : 0.06),
  ego: 3, egoMax: 0.24,  // the angrier he gets, the stronger: every blow he takes feeds his rage (+24% at most)
  forms: [{ label: "Base", power: 180 }, { label: "Wrathful", power: 340, aura: C.red },
    { label: "Super Saiyan", power: 540, aura: C.gold }, { label: "Legendary Super Saiyan — Full Power", power: 700, aura: BG }],
  thresholds: [0.85, 0.65, 0.45], transformCd: 120, formSound: [null, "mob.enderdragon.growl", "mob.enderdragon.growl", "mob.wither.spawn"],
  abilities: [
    SIG.wave("roar", "Gigantic Roar", { say: "§a§lRAAAAAAAGH! §7— the roar alone flattens the ground", color: BG, radius: 7, dmg: 18, cd: 220 }),
    SIG.ball("eraser", "Eraser Cannon", { say: "§a§lEraser Cannon!", color: BG, size: 1.8, dmg: 44, radius: 3.6, charge: 10, cd: 200 }),
    SIG.ball("blastermeteor", "Blaster Meteor", { cond: (e) => formOf(e) >= 1, say: "§a§lBlaster Meteor! §7— green ki rains everywhere", color: BG, count: 10, size: 1.0, dmg: 10, spread: 4, cd: 300, cost: 220 }),
    SIG.rush("giganticrush", "Gigantic Rush", { say: "§a§lGigantic Rush!", color: BG, dmg: 9, finisher: 38, hits: 6, poses: [5, 6, 5, 6, 9, 16], cd: 180 }),
    SIG.rush("hammer", "Gigantic Hammer", { say: "§a§lGigantic Hammer! §7— both fists brought down", color: BG, dmg: 10, finisher: 46, hits: 2, poses: [3, 10], slam: true, cd: 220 }),
    SIG.rush("press", "Gigantic Press", { cond: (e) => formOf(e) >= 1, say: "§a§l(he grabs them by the head and drives them into the ground)", color: BG, dmg: 8, finisher: 50, hits: 3, poses: [13, 13, 10], slam: true, cd: 260 }),
    SIG.rush("wrath", "Wrathful Rampage", { cond: G(1), say: "§4§lRAAAGH! §7— blind rage, blow after blow", color: C.red, dmg: 11, finisher: 40, hits: 7, poses: [5, 6, 7, 6, 5, 8, 16], cd: 260 }),
    SIG.beam("eraserblow", "Eraser Blow", { cond: (e) => formOf(e) >= 2, say: "§a§lERASER BLOW!", color: BG, aura: BG, width: 2.6, dmg: 130, charge: 14, pose: 1, cd: 480, cost: 400 }),
    SIG.drop("omega", "Omega Blaster", { cond: G(3), say: "§a§lOMEGA BLASTER! §7— a green sun hurled down", color: BG, size: 3.6, radius: 8, dmg: 170, grow: 0.14, cd: 800, cost: 600 }),
    { id: "impact", label: "Gigantic Impact", cd: 360, cost: 260, min: 0, max: 18, weight: 6, cond: (e) => formOf(e) >= 2,
      run(e, s, t) {  // a charging fist that detonates on contact
        busy(s, 20); setPose(e, 22); announce(e, "§a§lGIGANTIC IMPACT!");
        chargeOrb(e, t, 10, BG, 0.5, 1.6, 22);
        later(10, () => {
          if (!e.isValid || !alive(t)) return;
          afterimage(e); teleportNear(e, t, false, 1.3); setPose(e, 16);
          deal(e, t, 60 * powerOf(e) / 100); launch(e, t, 1.2);
          explosion(e, aim(t), { radius: 4.5, dmg: 24 * powerOf(e) / 100, color: BG, knock: 1, carve: 2 });
          later(8, () => { if (e.isValid) setPose(e, 0); });
        });
      } },
  ],
};

// ------------------------------------------------------------------ Madara Uchiha (Naruto)
const MADARA = {
  name: "Madara", color: "§c", energy: 2000, regen: 34, energyName: "§6CHAKRA",
  dodge: (e) => (formOf(e) === 2 ? 0.2 : 0.16),
  forms: [{ label: "Reanimated — Rinnegan", power: 160, aura: C.purple }, { label: "Perfect Susanoo", power: 195, aura: C.blue },
    { label: "Ten-Tails Jinchuriki — Six Paths", power: 260, aura: C.white }],
  thresholds: [0.65, 0.4], transformCd: 140, formSound: [null, "mob.wither.spawn", "beacon.activate"],
  abilities: [
    SIG.ball("annihilation", "Great Fire Annihilation", { say: "§6§lFire Style: Great Fire Annihilation! §7— a sea of flame", color: C.fire, count: 9, size: 1.8, dmg: 14, spread: 6, radius: 3, cd: 260, cost: 200, pose: POSE.FIRE_BREATH }),
    SIG.beam("destroyer", "Majestic Destroyer Flame", { say: "§6§lFire Style: Majestic Destroyer Flame!", color: C.fire, width: 2.6, dmg: 90, charge: 10, pose: 21, cd: 340, cost: 240 }),
    { id: "deepforest", label: "Wood Release: Deep Forest Emergence", cd: 280, cost: 200, min: 0, max: 30, weight: 5,
      run(e, s, t) {  // trees and thorned roots erupt round the target and pin it
        busy(s, 18); setPose(e, 35); announce(e, "§2§lWood Release: Deep Forest Emergence!");
        if (!alive(t)) return;
        const c = t.location, dim = e.dimension, wood = { red: 0.45, green: 0.32, blue: 0.18 };
        every(2, 8, (i) => {
          for (let k = 0; k < 6; k++) {
            const a = k + i * 0.7;
            for (let y = 0; y < 3.5; y += 0.5) fx(dim, "orb", V.add(c, { x: Math.cos(a) * (2 - y * 0.4), y, z: Math.sin(a) * (2 - y * 0.4) }), i % 2 ? wood : C.zoro, 0.6, 0.6);
          }
          if (alive(t)) deal(e, t, 5 * powerOf(e) / 100);
        });
        if (isFighter(t)) { const ts2 = state(t); ts2.stunUntil = Math.max(ts2.stunUntil, now() + 20); }
        later(16, () => { if (e.isValid) setPose(e, 0); });
      } },
    SIG.ball("wooddragon", "Wood Release: Wood Dragon", { say: "§2§lWood Dragon! §7— it drains chakra as it bites", color: { red: 0.45, green: 0.32, blue: 0.18 }, size: 2.0, dmg: 48, homing: true, cd: 260 }),
    { id: "meteor", label: "Tengai Shinsei", cd: 1000, cost: 700, min: 0, max: 50, weight: 7,
      run(e, s, t) {  // two meteors — the second hidden behind the first
        busy(s, 30); setPose(e, 23); announce(e, "§c§lTengai Shinsei! §7— a meteorite falls from the sky... and a second behind it");
        if (!alive(t)) return;
        const rock = { red: 0.5, green: 0.38, blue: 0.3 };
        for (const delay of [10, 34]) later(delay, () => {
          if (!e.isValid || !alive(t)) return;
          const c = t.location, start = V.add(c, { x: 8, y: 34, z: 4 });
          projectile(e, start, V.norm(V.sub(V.up(c, 0.5), start)), { speed: 1.4, maxDist: 60, radius: 3, size: 4.5, color: rock, slot: 12, solid: true, trail: true,
            explode: { radius: 8, dmg: 110 * powerOf(e) / 100, color: C.fire, carve: 4, knock: 2 } });
          shake(e.dimension, c, 0.7, 1.0);
        });
        later(36, () => { if (e.isValid) setPose(e, 0); });
      } },
    SIG.wave("shinra", "Shinra Tensei", { say: "§5§lShinra Tensei! §7— everything is repelled", color: C.purple, radius: 7, dmg: 22, knock: 3.4, cd: 260, pose: POSE.SHINRA }),
    { id: "uchihareturn", label: "Uchiha Return", cd: 320, cost: 120, min: 0, max: 10, weight: 4, cond: G(0, 1),
      run(e, s, t) {  // the gunbai catches the blow and sends it straight back
        busy(s, 30); setPose(e, 19); announce(e, "§c§lUchiha Return! §7— the war fan turns every blow back");
        s.calmUntil = now() + 40;
        every(4, 9, () => { if (e.isValid) ring(e.dimension, V.up(e.location, 1), 1.8, C.fire, 18, 0.35); });
        later(30, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "pssword", label: "Susanoo Sword", cd: 240, cost: 180, min: 0, max: 32, weight: 6, cond: G(1),
      run(e, s, t) {
        busy(s, 20); setPose(e, 23); announce(e, "§9§lPerfect Susanoo — the blade that splits mountains");
        later(4, () => susanooPose(e, 1, 18));
        later(10, () => { if (alive(t)) { flyingSlash(e, t, { color: C.blue, dmg: 64 * powerOf(e) / 100, range: 34, roll: 85, carve: true, size: 3.8 }); shake(e.dimension, t.location, 0.5, 0.4); } if (e.isValid) setPose(e, 0); });
      } },
    { id: "limbo", label: "Limbo: Border Jail", cd: 260, cost: 200, min: 0, max: 24, weight: 6, cond: G(2),
      run(e, s, t) {  // invisible shadows in another dimension beat the target from every side
        busy(s, 14); setPose(e, 35); announce(e, "§8§lLimbo: Border Jail §7— shadows no one can see");
        every(3, 6, () => { if (alive(t)) slashMarks(e, t, C.void, 1, 9 * powerOf(e) / 100); });
        later(12, () => { if (e.isValid) setPose(e, 0); });
      } },
    SIG.ball("gudo", "Truth-Seeking Balls", { cond: G(2), say: "§0§lTruth-Seeking Balls! §7— they erase ninjutsu itself", color: C.black, count: 6, size: 1.0, dmg: 20, homing: true, cd: 260 }),
    { id: "chibaku", label: "Six Paths: Chibaku Tensei", cd: 500, cost: 360, min: 0, max: 30, weight: 6, cond: G(2),
      run(e, s, t) {  // a black core drags everything in and crushes it under rock
        busy(s, 30); setPose(e, 23); announce(e, "§8§lSix Paths: Chibaku Tensei!");
        const dim = e.dimension;
        const c = alive(t) ? V.up(t.location, 3) : V.add(e.location, V.mul(e.getViewDirection(), 8));
        const ball = spawnVfx(dim, 1, c, { slot: 13, size: 0.8, life: 50 });
        every(2, 14, () => {
          let list = []; try { list = dim.getEntities({ location: c, maxDistance: 14 }); } catch (err) { /* ignore */ }
          for (const x of list) if (canHit(e, teamOf(e), x)) { const d = V.norm(V.sub(c, x.location)); try { x.applyKnockback({ x: d.x * 1.1, z: d.z * 1.1 }, lowLift(0.1)); } catch (err) { /* ignore */ } }
          implode(dim, c, { red: 0.5, green: 0.42, blue: 0.34 }, 8, 18);
        });
        later(28, () => { killVfx(ball); explosion(e, c, { radius: 6, dmg: 90 * powerOf(e) / 100, color: C.void, knock: 1, carve: 3 }); if (e.isValid) setPose(e, 0); });
      } },
    { id: "tsukuyomi", label: "Infinite Tsukuyomi", cd: 2000, cost: 900, min: 0, max: 60, weight: 9, cond: G(2),
      run(e, s, t) {  // the moon turns red: everyone caught in the dream
        busy(s, 30); setPose(e, 23); announce(e, "§4§lINFINITE TSUKUYOMI! §7— the moon blazes red; the world sleeps");
        const dim = e.dimension;
        fx(dim, "orb", V.up(e.location, 14), C.red, 2.2, 1.6);  // the red moon, high above
        ring(dim, V.up(e.location, 0.5), 16, C.red, 60, 0.8);
        let list = []; try { list = dim.getEntities({ location: e.location, maxDistance: 32 }); } catch (err) { /* ignore */ }
        for (const x of list) if (canHit(e, teamOf(e), x)) {
          deal(e, x, 30 * powerOf(e) / 100);
          if (isFighter(x) && powerOf(x) < powerOf(e) * 1.1) { const xs = state(x); xs.stunUntil = Math.max(xs.stunUntil, now() + 50); }
          fx(dim, "aura", x.location, C.red, 1.2, 1, { count: 12, speed: 1 });
        }
        later(26, () => { if (e.isValid) setPose(e, 0); });
      } },
    regenAbility("Rinnegan: Preta Path", "§5§l(the Rinnegan absorbs the chakra thrown at him)", 0.1, null, 600),
  ],
};

const KI_CHARGERS = new Set(["ab:goku", "ab:vegeta", "ab:frieza", "ab:broly"]);
// what each fighter shouts as the transformation lands (by target form)
const TRANSFORM_LINES = {
  "ab:ichigo": [null, "§f§lFullbring! §7— the badge burns white", "§f§lBAN... §4§lKAI! §f§lTensa Zangetsu!", "§4§l(the Hollow mask slams over his face)",
    "§4§l(a roar that shakes the sky) §f§lVasto Lorde!", "§0§lThis is the Final Getsuga Tensho... §4§lMUGETSU.", "§b§lBankai! §f§lZangetsu — §7both of you are my power."],
  "ab:naruto_kid": [null, "§4§l(the Nine-Tails' red chakra boils over)"],
  "ab:naruto_teen": [null, "§c§l(the Nine-Tails' chakra wraps him — three tails)", "§4§l(four tails of red chakra boil out of him)", "§6§lSage Mode! §7— nature energy, gathered", "§4§l(eight tails... the Nine-Tails' bones form round him)"],
  "ab:naruto_war": [null, "§6§lLet's go, Kurama!", "§6§lSage Mode and Kurama — together!", "§e§lSix Paths Sage Mode!"],
  "ab:naruto_adult": [null, "§6§lSage Mode. §7— the toads taught me well", "§6§lKurama, let's do this!", "§4§lBaryon Mode! §7— it's burning our lives away"],
  "ab:sasuke_kid": [null, "§5§l(the Cursed Seal spreads over his skin)", "§5§lCursed Seal... §0§lLevel Two!"],
  "ab:sasuke": [null, "§5§lCursed Seal Level Two! §7— the wings tear free", "§c§lMangekyo Sharingan... §5§lSusanoo!"],
  "ab:sasuke_war": [null, "§5§lPerfect Susanoo! §7— a giant with wings", "§5§l(the Rinnegan opens) §7— I'll be the one to change the world"],
  "ab:sasuke_adult": [null, "§5§lSusanoo. §7— Perfect form"],
  "ab:tanjiro": [null, "§6§lHinokami Kagura! §7— his father's dance of fire", "§c§lThe Demon Slayer Mark blazes! §7— the blade turns crimson"],
  "ab:tanjiro_demon": [null, "§6§l(the third mark burns on his head) §4§l— he has conquered the sun"],
  "ab:broly": [null, "§4§lRAAAAAGH! §7— the wrath of the Legendary Saiyan", "§e§lSuper Saiyan! §7— his hair blazes gold-green", "§a§lLEGENDARY SUPER SAIYAN! §7— full power"],
  "ab:madara": [null, "§9§lPerfect Susanoo. §7— now, dance with me", "§f§lSix Paths... §7— I am the Ten-Tails' jinchuriki"],
  "ab:muzan": [null, "§4§lI am the Progenitor of all demons. §7— his hair turns white, mouths open all over his body"],
  "ab:goku": [null, "§e§lHAAAAAAA! §6§lSuper Saiyan!", "§e§lThis is a Super Saiyan who has ascended past a Super Saiyan! §7— Super Saiyan 2", "§e§l...and this is to go even further beyond!", "§c§lThe power of a god... §4§lSuper Saiyan God!",
    "§b§lSuper Saiyan God Super Saiyan!", "§7§l(silence) §f§lUltra Instinct"],
  "ab:vegeta": [null, "§e§lI am the Prince of all Saiyans!", "§e§lSuper Saiyan 2! §7— lightning crackles round him", "§c§lA god's red ki... §4§lSuper Saiyan God!", "§b§lSuper Saiyan Blue!", "§5§lUltra Ego! §7— destruction is my pride"],
  "ab:frieza": [null, "§6§lThis is Golden Frieza!"],
  "ab:zoro": [null, "§0§lI am... §4§lthe King of Hell."],
};
const SWORDSMEN = new Set(["ab:zoro", "ab:ichigo", "ab:tanjiro", "ab:sasuke", "ab:sasuke_war", "ab:sasuke_adult"]);
// ------------------------------------------------------------------ five new fighters
C.ofa = { red: 0.45, green: 1.0, blue: 0.55 };      // One For All green lightning
C.whip = { red: 0.08, green: 0.12, blue: 0.09 };    // Blackwhip
C.smoke = { red: 0.55, green: 0.55, blue: 0.58 };
C.volt = { red: 0.65, green: 0.88, blue: 1.0 };     // Killua's electricity
C.saw = { red: 0.85, green: 0.86, blue: 0.9 };
C.ember = { red: 1.0, green: 0.55, blue: 0.12 };
// their colours on the 3D energy entities (beams, balls): One For All green, electric blue, fire, blackwhip, steel
for (const [c, slot] of [[C.ofa, 16], [C.volt, 0], [C.ember, 11], [C.whip, 13], [C.smoke, 10], [C.saw, 10]]) SLOT.set(c, slot);

// Izuku Midoriya (Deku): One For All's smashes, Blackwhip, and the quirks he inherited
const DEKU = {
  name: "Deku", color: "§a", energy: 1300, regen: 22, energyName: "§aOFA",
  dodge: (e) => [0.12, 0.15, 0.18][formOf(e)] ?? 0.12,
  forms: [{ label: "Full Cowl 20%", power: 45, aura: C.ofa }, { label: "Full Cowl 45%", power: 65, aura: C.ofa },
    { label: "Dark Deku — every quirk", power: 105, aura: C.whip }],
  thresholds: [0.75, 0.45], transformCd: 110, formSound: [null, "ambient.weather.thunder", "mob.wither.ambient"],
  abilities: [
    SIG.ball("airforce", "Air Force", { say: "§a§lAir Force!", color: C.white, count: 3, size: 0.7, dmg: 12, speed: 2.6, cd: 130, cost: 60, charge: 3, pose: POSE.FLICK_R }),
    SIG.rush("fajin", "Fa Jin: Kinetic Smash", { say: "§a§lFa Jin!", color: C.ofa, hits: 3, dmg: 10, finisher: 40, cd: 220, cost: 100, slam: true, cond: G(2) }),
    SIG.ball("delaware", "Delaware Smash", { say: "§a§lDelaware Smash! §7— a flick of air", color: C.white, count: 1, size: 1.4, dmg: 22, speed: 2.4, cd: 110, cost: 60, charge: 4, radius: 2.2, knock: 2.4 }),
    { id: "detroit", label: "Detroit Smash", cd: 200, cost: 110, min: 0, max: 18, weight: 9,
      run(e, s, t) {  // in close, a full-power punch — and the wind of it becomes a giant green fist
        busy(s, 18); announce(e, "§a§lDETROIT... SMASH!"); setPose(e, POSE.WINDUP);
        later(6, () => {
          if (!e.isValid || !alive(t)) return;
          afterimage(e); teleportNear(e, t, false, 1.6); face(e, aim(t)); setPose(e, POSE.HAYMAKER);
          heldFist(e, t, 60 * powerOf(e) / 100, CR.ofaFist, C.ofa);  // the punch lands, then its wind roars on past the target
          later(10, () => { if (!e.isValid) return; const d = e.getViewDirection(); for (let k = 2; k < 14; k++) fx(e.dimension, "streak", V.add(V.up(e.location, 1.3), V.mul(d, k * 1.2)), C.ofa, 1.4, 0.3, { count: 6, speed: 8 }); });
          later(10, () => { if (e.isValid) setPose(e, 0); });
        });
      } },
    SIG.strike("stlouis", "St. Louis Smash", { say: "§a§lSt. Louis Smash!", color: C.ofa, dmg: 30, cd: 150, cost: 80, poses: [8], launch: 1 }),
    SIG.strike("manchester", "Manchester Smash", { say: "§a§lManchester Smash! §7— he flips over and kicks straight down", color: C.ofa, dmg: 50, cd: 300, cost: 150, poses: [10], slam: true, behind: true, cond: G(1, 2) }),
    { id: "blackwhip", label: "Blackwhip", cd: 240, cost: 110, min: 3, max: 24, weight: 5, cond: G(1, 2),
      run(e, s, t) {  // black tendrils lash out, seize the target and drag it in
        busy(s, 16); face(e, aim(t)); setPose(e, 4); announce(e, "§0§lBlackwhip!");
        const dim = e.dimension;
        every(1, 6, (i) => {
          if (!alive(t) || !e.isValid) return false;
          const a = aim(e), b = aim(t);
          for (let k = 0; k <= 8; k++) fx(dim, "orb_solid", V.add(a, V.mul(V.sub(b, a), (k / 8) * ((i + 1) / 6))), C.whip, 0.5, 0.25);
        });
        later(7, () => {
          if (!alive(t) || !e.isValid) return;
          const d = V.norm(V.sub(e.location, t.location));
          try { t.tryTeleport(V.add(e.location, V.mul(d, -2.2)), { checkForBlocks: true }); } catch (err) { /* ignore */ }
          if (isFighter(t)) { const ts2 = state(t); ts2.stunUntil = Math.max(ts2.stunUntil, now() + 18); }
          deal(e, t, 10 * powerOf(e) / 100);
          burst(dim, aim(t), C.whip, 20, 3, 0.4, 0.5);
          later(6, () => { if (e.isValid) setPose(e, 0); });
        });
      } },
    SIG.wave("smokescreen", "Smokescreen", { say: "§7§lSmokescreen!", color: C.smoke, radius: 5, dmg: 6, cd: 400, cost: 90, cond: G(2), knock: 0.6 }),
    SIG.drop("unitedstates", "United States of Smash", { say: "§a§lUNITED... STATES OF... §2§lSMASH!", color: C.ofa, dmg: 130, cd: 1000, cost: 600, size: 3.2, radius: 7, cond: G(2) }),
    SIG.rush("ofarush", "One For All Rush", { say: "§a§lShoot Style!", color: C.ofa, dmg: 7, finisher: 28, hits: 5, poses: [7, 8, 12, 9, 10], cd: 180, cost: 90 }),
  ],
};

// Killua Zoldyck: assassin's speed, Transmutation into electricity, Godspeed
const KILLUA = {
  name: "Killua", color: "§b", energy: 1100, regen: 22, energyName: "§bAURA",
  dodge: (e) => (formOf(e) === 1 ? 0.32 : 0.18),  // Godspeed: Whirlwind reacts before he even thinks
  forms: [{ label: "Assassin", power: 50 }, { label: "Godspeed", power: 85, aura: C.volt }],
  thresholds: [0.6], transformCd: 110, formSound: [null, "ambient.weather.thunder"],
  abilities: [
    SIG.wave("lightpalm", "Lightning Palm", { say: "§b§lLightning Palm! §7— Kanmuru", color: C.volt, radius: 3.6, dmg: 26, cd: 150, cost: 70, pose: 5 }),
    SIG.rush("claws", "Assassin Claws", { say: "§f§lAssassin claws", color: C.white, hits: 4, dmg: 7, finisher: 20, cd: 170, cost: 70, poses: [5, 6, 5, 9] }),
    { id: "yoyo", label: "Yo-Yo Strike", cd: 120, cost: 50, min: 2, max: 16, weight: 4,
      run(e, s, t) {  // his 50 kg steel yo-yos, out and back on their strings
        busy(s, 18); face(e, aim(t)); setPose(e, 4); announce(e, "§7§lYo-yos!");
        yoyoThrow(e, t, 24 * powerOf(e) / 100);
        later(18, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "heart", label: "Rhythm Echo — Heart Grab", cd: 220, cost: 90, min: 0, max: 20, weight: 5,
      run(e, s, t) {  // afterimages all round the target, then the claw from behind
        busy(s, 18); announce(e, "§b§lRhythm Echo...");
        every(2, 4, (i) => { if (!alive(t) || !e.isValid) return false; afterimage(e); teleportNear(e, t, i % 2 === 1, 2.6); fx(e.dimension, "aura", e.location, C.silver, 0.9, 0.4, { count: 10, speed: 0 }); });
        later(10, () => {
          if (!alive(t) || !e.isValid) return;
          teleportNear(e, t, true, 1.1); setPose(e, 5);
          deal(e, t, 36 * powerOf(e) / 100);
          fx(e.dimension, "streak", aim(t), C.blood, 1.6, 0.35, { count: 18, speed: 9 }); burst(e.dimension, aim(t), C.blood, 16, 3, 0.4, 0.5);
          later(6, () => { if (e.isValid) setPose(e, 0); });
        });
      } },
    { id: "thunderbolt", label: "Thunderbolt", cd: 240, cost: 120, min: 2, max: 30, weight: 5,
      run(e, s, t) {  // lightning hurled down from above onto the target
        busy(s, 14); face(e, aim(t)); setPose(e, 3); announce(e, "§b§lThunderbolt!");
        later(6, () => {
          if (!alive(t)) return;
          const dim = t.dimension;
          for (let y = 0; y < 14; y++) fx(dim, "streak", V.up(t.location, y), y % 2 ? C.volt : C.white, 1.4, 0.3, { count: 4, speed: 4 });
          fx(dim, "flash", aim(t), C.white, 5, 0.2); fx(dim, "shock", t.location, C.volt, 6, 0.4);
          sound(dim, "ambient.weather.lightning.impact", t.location, 0.7, 1.3);
          deal(e, t, 34 * powerOf(e) / 100);
          if (isFighter(t)) { const ts2 = state(t); ts2.stunUntil = Math.max(ts2.stunUntil, now() + 10); }
          later(8, () => { if (e.isValid) setPose(e, 0); });
        });
      } },
    SIG.beam("narukami", "Narukami", { say: "§b§lNarukami!", color: C.volt, width: 1.2, dmg: 44, charge: 8, cd: 260, cost: 160, pose: 4 }),
    SIG.rush("whirlwind", "Godspeed: Speed of Lightning", { say: "§b§lGodspeed — Speed of Lightning!", color: C.volt, dmg: 8, finisher: 34, hits: 7, poses: [5, 6, 7, 8, 9, 5, 10], cd: 260, cost: 160, cond: G(1) }),
  ],
};

// Denji: a devil hunter who becomes Chainsaw Man
const DENJI = {
  name: "Denji", color: "§6", energy: 1000, regen: 18, energyName: "§cBLOOD",
  dodge: () => 0.06,
  forms: [{ label: "Devil Hunter", power: 25 }, { label: "Chainsaw Man", power: 70, aura: C.blood },
    { label: "True Chainsaw Man", power: 108, aura: C.black }],
  thresholds: [0.85, 0.4], transformCd: 90, formSound: [null, "mob.ravager.roar", "mob.warden.roar"],
  abilities: [
    SIG.rush("sawram", "Chainsaw Head Ram", { say: "§7§lVRRRRRM!", color: C.saw, hits: 3, dmg: 10, finisher: 28, cd: 200, cost: 80, poses: [9, 5, 7], cond: G(1, 2) }),
    SIG.wave("sawspin", "Chainsaw Spin", { say: "§7§lChainsaw spin", color: C.saw, radius: 4.5, dmg: 24, cd: 190, cost: 80, cond: G(1, 2) }),
    SIG.rush("brawl", "Street Brawl", { say: "§6§lDenji throws himself at it!", color: C.white, dmg: 5, finisher: 14, hits: 4, cd: 140, cost: 40, cond: G(0) }),
    SIG.rush("sawrush", "Chainsaw Frenzy", { say: "§c§lVRRRRRRRMMM!", color: C.blood, dmg: 9, finisher: 30, hits: 7, poses: [5, 6, 5, 6, 9, 5, 10], cd: 160, cost: 80, cond: G(1, 2) }),
    { id: "chainwhip", label: "Chain Whip", cd: 220, cost: 90, min: 3, max: 22, weight: 4, cond: G(1, 2),
      run(e, s, t) {  // the starter chain shoots out of his chest, lashes the target and reels it in onto the saws
        busy(s, 14); face(e, aim(t)); setPose(e, 4); announce(e, "§6§lChain!");
        const dim = e.dimension;
        every(1, 5, (i) => { if (!alive(t) || !e.isValid) return false; const a = V.up(e.location, 1.2), b = aim(t);
          for (let k = 0; k <= 8; k++) fx(dim, "orb", V.add(a, V.mul(V.sub(b, a), (k / 8) * ((i + 1) / 5))), C.ember, 0.35, 0.25); });
        later(6, () => {
          if (!alive(t) || !e.isValid) return;
          const d = V.norm(V.sub(e.location, t.location));
          try { t.tryTeleport(V.add(e.location, V.mul(d, -1.8)), { checkForBlocks: true }); } catch (err) { /* ignore */ }
          deal(e, t, 20 * powerOf(e) / 100); fx(dim, "streak", aim(t), C.blood, 1.4, 0.3, { count: 16, speed: 7 });
          later(6, () => { if (e.isValid) setPose(e, 0); });
        });
      } },
    SIG.strike("sawslash", "Chainsaw Slash", { say: "§c§lChainsaw Slash!", color: C.saw, blade: true, hits: 2, dmg: 22, cd: 150, cost: 70, size: 2.0, poses: [19, 28], cond: G(1, 2) }),
    SIG.wave("rev", "Revving Roar", { say: "§c§lVRRRRRMMMMM!!", color: C.blood, radius: 5, dmg: 16, cd: 240, cost: 80, cond: G(1, 2), knock: 3 }),
    { id: "blood", label: "Drink Blood", cd: 600, cost: 100, min: 0, max: 64, weight: 3, cond: G(1, 2),
      run(e, s) {  // blood restores Chainsaw Man
        busy(s, 12); setPose(e, 22); announce(e, "§4§lDenji drinks blood!");
        const h = health(e); if (h) h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + 90));
        fx(e.dimension, "aura", e.location, C.blood, 1.1, 0.7, { count: 26, speed: 2 });
        later(12, () => { if (e.isValid) setPose(e, 0); });
      } },
    SIG.rush("truesaw", "Chainsaw Man: True Form", { say: "§0§lThe true Chainsaw Man...", color: C.black, dmg: 12, finisher: 56, hits: 8, poses: [5, 6, 7, 9, 5, 6, 8, 10], cd: 500, cost: 300, cond: G(2), slam: true }),
  ],
};

// Kyojuro Rengoku: the Flame Hashira and his nine forms of Flame Breathing
const RENGOKU = {
  name: "Rengoku", color: "§6", energy: 1200, regen: 22, energyName: "§6BREATH",
  dodge: () => 0.12,
  forms: [{ label: "Flame Breathing", power: 56, aura: C.fire }, { label: "Ninth Form: Rengoku", power: 64, aura: C.fire }],
  thresholds: [0.5], transformCd: 120, formSound: [null, "mob.blaze.shoot"],
  abilities: [
    { id: "unknowing", label: "First Form: Unknowing Fire", cd: 130, cost: 60, min: 0, max: 16, weight: 5,
      run(e, s, t) {  // a burning dash straight through the target
        busy(s, 12); announce(e, "§6§lFlame Breathing, First Form: Unknowing Fire!"); setPose(e, 19); afterimage(e);
        const a = e.location; teleportNear(e, t, true, 1.4);
        const b = e.location;
        for (let k = 0; k <= 10; k++) fx(e.dimension, "aura", V.add(a, V.mul(V.sub(b, a), k / 10)), C.fire, 1.0, 0.5, { count: 6, speed: 1 });
        deal(e, t, 26 * powerOf(e) / 100); burst(e.dimension, aim(t), C.fire, 18, 4, 0.45, 0.5);
        later(8, () => { if (e.isValid) setPose(e, 0); });
      } },
    SIG.strike("rising", "Second Form: Rising Scorching Sun", { say: "§6§lSecond Form: Rising Scorching Sun!", color: C.fire, blade: true, dmg: 24, cd: 150, cost: 70, size: 2.2, roll: 80, poses: [28] }),
    SIG.strike("universe", "Third Form: Blazing Universe", { say: "§6§lThird Form: Blazing Universe!", color: C.fire, blade: true, dmg: 30, cd: 170, cost: 80, size: 2.6, roll: 90, poses: [19], slam: true }),
    SIG.wave("bloom", "Fourth Form: Blooming Flame Undulation", { say: "§6§lFourth Form: Blooming Flame Undulation!", color: C.fire, radius: 4.5, dmg: 18, cd: 200, cost: 70, pose: 24 }),
    { id: "tiger", label: "Fifth Form: Flame Tiger", cd: 240, cost: 105, min: 2, max: 26, weight: 8,
      run(e, s, t) {  // a real tiger of flame leaps from his sword
        busy(s, 22); face(e, aim(t)); setPose(e, 19); announce(e, "§6§lFifth Form: Flame Tiger!");
        later(4, () => { if (e.isValid && alive(t)) flameTiger(e, t, 46 * powerOf(e) / 100); });
        later(16, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "ninth", label: "Ninth Form: Rengoku", cd: 900, cost: 400, min: 0, max: 30, weight: 7, cond: G(1),
      run(e, s, t) {  // he gathers everything, then charges straight through the enemy wrapped in a dragon of flame
        busy(s, 40); face(e, aim(t)); setPose(e, 19); announce(e, "§4§lNinth Form... §6§lRENGOKU!");
        const dim = e.dimension;
        every(2, 7, () => { if (e.isValid) { fx(dim, "aura", e.location, C.fire, 1.8, 0.7, { count: 26, speed: 3 }); implode(dim, V.up(e.location, 1), C.fire, 4, 14); } });
        sound(dim, "mob.blaze.shoot", e.location, 1, 0.5);
        later(14, () => {
          if (!e.isValid || !alive(t)) return;
          const start = e.location;
          const dir = V.norm({ x: t.location.x - start.x, y: 0, z: t.location.z - start.z });
          const total = Math.max(6, Math.hypot(t.location.x - start.x, t.location.z - start.z) + 4);
          let hit = false;
          every(1, 10, (i) => {
            if (!e.isValid) return false;
            const p = V.add(start, V.mul(dir, total * (i + 1) / 10));
            try { e.tryTeleport(p, { checkForBlocks: true, facingLocation: V.add(p, dir) }); } catch (err) { /* ignore */ }
            // the flame dragon coiling round his charge
            for (let k = 0; k < 6; k++) {
              const a = i * 0.9 + k * 1.05;
              fx(dim, "orb_solid", V.add(V.up(e.location, 1.2), { x: Math.cos(a) * 1.6 * dir.z, y: Math.sin(a) * 1.6, z: -Math.cos(a) * 1.6 * dir.x }), k % 2 ? C.fire : C.ember, 1.3, 0.5);
            }
            fx(dim, "aura", e.location, C.fire, 1.6, 0.6, { count: 18, speed: 2 });
            if (i % 2 === 0) groundTear(dim, e.location, 1.1);
            if (!hit && alive(t) && V.dist(e.location, t.location) < 2.6) {
              hit = true;
              deal(e, t, 96 * powerOf(e) / 100);
              fx(dim, "flash", aim(t), C.white, 5, 0.25); burst(dim, aim(t), C.fire, 50, 6, 0.6, 0.8); shake(dim, t.location, 0.5, 0.5);
              launch(e, t, 1.2);
            }
          });
          later(12, () => { if (e.isValid) setPose(e, 0); });
        });
      } },
  ],
};

// Portgas D. Ace: Fire Fist, the Flame-Flame Fruit
const ACE = {
  name: "Ace", color: "§6", energy: 1200, regen: 22, energyName: "§6FLAME",
  dodge: (e) => (formOf(e) === 1 ? 0.24 : 0.16),  // a Logia body: blows pass through flame
  forms: [{ label: "Fire Fist", power: 62, aura: C.fire }, { label: "Flame Emperor", power: 90, aura: C.fire }],
  thresholds: [0.55], transformCd: 120, formSound: [null, "mob.blaze.shoot"],
  abilities: [
    SIG.ball("jujika", "Cross Fire", { say: "§6§lCross Fire! §7— Jujika", color: C.fire, count: 2, size: 1.2, dmg: 20, speed: 2.2, cd: 170, cost: 80, charge: 4, pose: 4 }),
    SIG.beam("shiranui", "Shinka: Shiranui", { say: "§6§lShinka: Shiranui!", color: C.ember, dmg: 34, width: 0.9, length: 34, charge: 8, cd: 240, cost: 110 }),
    { id: "hiken", label: "Fire Fist", cd: 190, cost: 100, min: 2, max: 34, weight: 9,
      run(e, s, t) {  // his fist bursts into a giant fist of flame and flies at the enemy
        busy(s, 20); face(e, aim(t)); setPose(e, POSE.WINDUP); announce(e, "§6§lFIRE FIST! §7— Hiken");
        chargeOrb(e, t, 6, C.fire, 0.4, 1.2, 4);
        later(6, () => { if (e.isValid) { setPose(e, POSE.HAYMAKER); fireFist(e, t, 50 * powerOf(e) / 100); } });
        later(18, () => { if (e.isValid) setPose(e, 0); });
      } },
    SIG.ball("higan", "Fire Gun", { say: "§6§lFire Gun! §7— Higan", color: C.ember, count: 8, size: 0.5, dmg: 6, spread: 2.5, speed: 2.4, cd: 140, cost: 70, charge: 3, pose: 4 }),
    SIG.ball("hotarubi", "Firefly: Hidaruma", { say: "§6§lFirefly — Hidaruma!", color: C.ember, count: 6, size: 0.5, dmg: 8, spread: 3, homing: true, speed: 0.9, cd: 220, cost: 100, charge: 6 }),
    SIG.wave("pillar", "Flame Pillar", { say: "§6§lFlame Pillar! §7— Enjomo", color: C.fire, radius: 5, dmg: 22, cd: 220, cost: 90, pose: 22 }),
    SIG.drop("entei", "Great Flame Commandment: Entei", { say: "§4§lGreat Flame Commandment... §6§lENTEI!", color: C.fire, dmg: 110, cd: 900, cost: 500, size: 3.6, radius: 8, grow: 0.12, cond: G(1) }),
  ],
};

// ------------------------------------------------------------------ 1.19: five more fighters
const abFrom = (D, id, extra) => ({ ...D.abilities.find((a) => a.id === id), ...extra });

// Son Gohan: the scholar who becomes a beast. Piccolo's Special Beam Cannon is his last word.
const GOHAN = {
  name: "Gohan", color: "§5", energy: 1200, regen: 20, energyName: "§bKI",
  dodge: (e) => [0.1, 0.12, 0.14, 0.18, 0.24][formOf(e)] ?? 0.1,
  forms: [{ label: "Base", power: 160 }, { label: "Super Saiyan", power: 230, aura: C.gold }, { label: "Super Saiyan 2", power: 300, aura: C.gold },
    { label: "Ultimate (Mystic)", power: 560, aura: C.white }, { label: "Beast", power: 780, aura: C.silver }],
  thresholds: [0.9, 0.72, 0.5, 0.3], transformCd: 80, formSound: [null, "mob.blaze.shoot", "mob.enderdragon.growl", "beacon.power", "beacon.activate"],
  abilities: [
    SIG.ball("kiblast", "Ki Barrage", { say: "§e§lKi barrage", color: C.kiYellow, count: 8, size: 0.5, dmg: 6, spread: 3, speed: 2.4, cd: 120, cost: 60, charge: 3, pose: POSE.VOLLEY }),
    SIG.beam("masenko", "Masenko", { say: "§e§lMasenko... HA!", color: C.kiYellow, dmg: 42, width: 1.4, charge: 10, cd: 220, cost: 140, pose: POSE.MASENKO, fire: POSE.BEAM_FIRE }),
    SIG.beam("kame", "Kamehameha", { say: "§b§lKa... me... ha... me... HA!", color: C.kameBlue, dmg: 55, width: 1.8, charge: 14, cd: 300, cost: 180 }),
    SIG.wave("rage", "Rage Burst", { say: "§e§lRAAAAH!", color: C.gold, radius: 5, dmg: 24, cd: 220, cost: 100, cond: G(1, 2, 3, 4) }),
    SIG.rush("ultrush", "Ultimate Rush", { say: "§f§lUltimate rush", color: C.white, hits: 6, dmg: 8, finisher: 30, cd: 180, cost: 100, cond: G(3, 4) }),
    ((b) => ({ ...b, run(e, s, t) {  // Piccolo's technique: a thin beam with a spiral of ki coiling round it
      b.run(e, s, t);
      later(16, () => {
        if (!e.isValid || !alive(t)) return;
        const from = V.up(e.location, 1.4), d = V.norm(V.sub(aim(t), from)), side = sideOf(d), up = { x: 0, y: 1, z: 0 };
        for (let k = 0; k < 40 * fxLevel(); k++) {
          const a = k * 0.7, r = 0.9, p = V.add(V.add(from, V.mul(d, k * 0.9)), V.add(V.mul(side, Math.cos(a) * r), V.mul(up, Math.sin(a) * r)));
          fx(e.dimension, "orb", p, C.gold, 0.5, 0.4);
        }
      });
    } }))(SIG.beam("sbc", "Special Beam Cannon", { say: "§e§lSpecial Beam Cannon! §7— Makankosappo", color: C.kiYellow, dmg: 70, width: 0.6, length: 48, charge: 16, cd: 360, cost: 220, cond: G(4), pose: 25, fire: POSE.FINGER })),
    SIG.beam("beastkame", "Beast Kamehameha", { say: "§f§lKAMEHAMEHA! §7— Beast", color: C.white, dmg: 95, width: 2.6, charge: 18, cd: 600, cost: 400, cond: G(4), carve: 2 }),
  ],
};

// Katsuki Bakugo: nitro-glycerin sweat, explosions from his palms, the grenade gauntlets.
const BAKUGO = {
  name: "Bakugo", color: "§6", energy: 1100, regen: 22, energyName: "§6NITRO",
  dodge: () => 0.11,
  forms: [{ label: "Explosion", power: 62, aura: C.fire }, { label: "Cluster", power: 84, aura: C.ember }],
  thresholds: [0.5], transformCd: 120, formSound: [null, "random.explode"],
  abilities: [
    SIG.strike("blast", "Explosion", { say: "§6§lDIE!", color: C.fire, blast: true, dmg: 13, cd: 130, cost: 50, poses: [5] }),
    SIG.beam("apshot", "AP Shot", { say: "§e§lAP Shot!", color: C.kiYellow, dmg: 28, width: 0.7, length: 36, charge: 6, cd: 200, cost: 100, pose: 4 }),
    SIG.wave("stun", "Stun Grenade", { say: "§f§lStun Grenade!", color: C.white, radius: 5, dmg: 11, cd: 300, cost: 80, weight: 3 }),
    SIG.rush("blastrush", "Blast Rush", { say: "§6§lBlast rush!", color: C.fire, hits: 5, dmg: 6, finisher: 20, cd: 170, cost: 90 }),
    SIG.wave("howitzer", "Howitzer Impact", { say: "§6§lHOWITZER... IMPACT!", color: C.fire, radius: 6.5, dmg: 40, cd: 300, cost: 110, pose: 23, weight: 8 }),
    SIG.ball("cluster", "Cluster", { say: "§6§lCluster!", color: C.ember, count: 6, size: 0.8, dmg: 10, spread: 3, homing: true, speed: 1.4, cd: 240, cost: 120, charge: 5, cond: G(1) }),
    SIG.beam("maxcannon", "Grenade Bracer: Max Cannon", { say: "§6§lMAX... CANNON!", color: C.fire, dmg: 70, width: 2.4, charge: 16, cd: 520, cost: 320, cond: G(1), carve: 2 }),
  ],
};

// Gon Freecss: Jajanken — Rock, Paper, Scissors. And the vow that turned him into a man.
const GON = {
  name: "Gon", color: "§a", energy: 1000, regen: 18, energyName: "§eNEN",
  dodge: () => 0.12,
  forms: [{ label: "Enhancer", power: 45 }, { label: "Jajanken", power: 65, aura: C.kiYellow },
    { label: "The Vow — darkness", power: 95 }, { label: "Adult Gon", power: 110 }],
  thresholds: [0.75, 0.3], transformCd: 110, formSound: [null, "beacon.power", "mob.wither.spawn", "beacon.activate"],
  abilities: [
    SIG.ball("rod", "Fishing Rod Cast", { say: "§a§lFishing rod!", color: C.white, count: 1, size: 0.6, dmg: 12, speed: 2.6, cd: 180, cost: 40, charge: 2, pose: 5 }),
    SIG.rush("wild", "Wild Rush", { say: "§a§lHyaa!", color: C.white, hits: 4, dmg: 7, finisher: 18, cd: 150, cost: 60 }),
    SIG.rush("rock", "Jajanken: Rock", { say: "§e§lFirst comes rock... ROCK!", color: C.kiYellow, hits: 2, dmg: 8, finisher: 40, cd: 200, cost: 70, slam: true, weight: 8, poses: [5, POSE.HAYMAKER] }),
    SIG.ball("paper", "Jajanken: Paper", { say: "§e§lPaper!", color: C.kiYellow, count: 1, size: 1.8, dmg: 30, speed: 1.8, cd: 220, cost: 80, charge: 8, cond: G(1, 2, 3), weight: 6 }),
    SIG.strike("scissors", "Jajanken: Scissors", { say: "§e§lScissors! §7— a blade of nen from his two fingers", color: C.kiYellow, blade: true, dmg: 28, cd: 180, cost: 90, size: 2.0, poses: [19], cond: G(1, 2, 3) }),
    SIG.wave("nenburst", "Nen Burst", { say: "§8§l(a crushing, dark nen fills the air)", color: C.void, radius: 6, dmg: 34, cd: 300, cost: 150, cond: G(3) }),
    { id: "adultrock", label: "Adult Gon: Jajanken Rock", cd: 480, cost: 260, min: 0, max: 18, weight: 7, cond: G(3),
      run(e, s, t) {  // "First comes rock..." — the nen gathers in his fist, then a giant fist of yellow nen
        busy(s, 26); announce(e, "§e§lFirst comes rock... JAJANKEN... ROCK!"); setPose(e, POSE.WINDUP);
        fx(e.dimension, "aura", e.location, C.kiYellow, 2, 1.0, { count: 40, speed: 3 });
        later(12, () => {
          if (!e.isValid || !alive(t)) return;
          afterimage(e); teleportNear(e, t, false, 1.6); face(e, aim(t)); setPose(e, POSE.HAYMAKER);
          heldFist(e, t, 90 * powerOf(e) / 100, CR.nenFist, C.kiYellow);
          later(10, () => { if (e.isValid) setPose(e, 0); });
        });
      } },
  ],
};

// Akaza, Upper Moon Three: Destructive Death — every technique a martial art.
const AKAZA = {
  name: "Akaza", color: "§d", energy: 1200, regen: 24, energyName: "§dBLOOD ART",
  dodge: (e) => (formOf(e) === 1 ? 0.24 : 0.14),  // Compass Needle: he reads every fighting spirit
  forms: [{ label: "Upper Moon Three", power: 68, aura: C.blood }, { label: "Destructive Death: Compass Needle", power: 78, aura: C.kameBlue }],
  thresholds: [0.55], transformCd: 110, formSound: [null, "random.glass"],
  abilities: [
    SIG.ball("airtype", "Destructive Death: Air Type", { say: "§d§lDestructive Death: Air Type!", color: C.white, count: 6, size: 0.6, dmg: 9, spread: 2, speed: 3, cd: 120, cost: 60, charge: 2, pose: 5 }),
    SIG.rush("lightbulbs", "Disordered Light Bulbs", { say: "§b§lDisordered Light Bulbs!", color: C.kameBlue, hits: 7, dmg: 6, finisher: 22, cd: 170, cost: 80 }),
    SIG.strike("flowingflash", "Leg Type: Flowing Flash", { say: "§b§lLeg Type: Flowing Flash!", color: C.kameBlue, hits: 2, dmg: 13, finisher: 15, cd: 180, cost: 90, poses: [8, 12], launch: 1 }),
    SIG.wave("chaotic", "Destructive Death: Chaotic Type", { say: "§b§lDestructive Death: Chaotic Type!", color: C.kameBlue, radius: 5.5, dmg: 30, cd: 240, cost: 110 }),
    SIG.rush("annihilation", "Destructive Death: Annihilation Type", { say: "§d§lAnnihilation Type!", color: C.blood, hits: 4, dmg: 10, finisher: 45, slam: true, cd: 260, cost: 140 }),
    { id: "afterglow", label: "Final Form: Blue Silver Chaotic Afterglow", cd: 380, cost: 250, min: 0, max: 7, weight: 6, cond: G(1),
      run(e, s, t) {  // a storm of hundreds of blows thrown in every direction at once, blue-silver light everywhere
        busy(s, 26); setPose(e, 7); announce(e, "§b§lFinal Form: Blue Silver Chaotic Afterglow!");
        const dim = e.dimension, hit = new Set();
        every(2, 12, (i) => {
          if (!e.isValid) return false;
          for (let k = 0; k < 4; k++) {
            const a = Math.random() * Math.PI * 2, r = 1.5 + Math.random() * 4, y = 0.4 + Math.random() * 2.2;
            const p = V.add(e.location, { x: Math.cos(a) * r, y, z: Math.sin(a) * r });
            fx(dim, "flash", p, k % 2 ? C.silver : C.kameBlue, 1.2, 0.15);
          }
          ring(dim, V.up(e.location, 0.15), 2 + (i % 4), C.kameBlue, 20, 0.35);
          if (i % 3 === 0) { hit.clear(); hitArea(e, V.up(e.location, 1), 6, 9 * powerOf(e) / 100, hit, { knock: 0.8, lift: 0.2 }); }
          sound(dim, "random.anvil_land", e.location, 0.3, 1.9);
        });
        later(26, () => { if (e.isValid) setPose(e, 0); });
      } },
    regenAbility("Upper Moon Regeneration", "§d§l(his wounds close in an instant)", 0.08),
  ],
};

// Megumi's Ten Shadows shikigami (tools/summons.py, entity types of their own like the Divine Dogs and Mahoraga)
// A shikigami rising out of a pool of shadow at `at`, facing `look`: gone again after `life` ticks.
function shadowPool(dim, at, n = 10) {
  for (let k = 0; k < n * fxLevel(); k++) {
    const a = Math.random() * Math.PI * 2, r = Math.random() * 1.8;
    fx(dim, "orb_solid", V.add(at, { x: Math.cos(a) * r, y: 0.1, z: Math.sin(a) * r }), C.black, 0.9, 0.6);
  }
  burst(dim, V.up(at, 1), C.black, 14, 2.5, 0.4, 0.5);
}
// A shikigami rising out of a pool of shadow at `at`, facing `look`: a companion (PET) that fights on beside him, or,
// for the technique-like ones, gone again after `life` ticks. Returns the creature.
function shadowShiki(e, type, at, look, life, o = {}) {
  const dim = e.dimension;
  let v;
  if (PET[type]) v = summonPet(e, type, at, look, { life: PET[type].scripted ? life : undefined, ...o })?.v;
  else {
    try { v = spawnCreature(dim, type, at, look, life); } catch (err) { warn("shiki", err); return undefined; }
    later(life, () => dismiss(v));
  }
  if (v) shadowPool(dim, at);
  return v;
}
// its first move, straight out of the shadow (then it fights on by itself)
function petOpen(v, t, pose, wait = 3) {
  const p = v && PETS.get(v.id);
  if (!p) return;
  const m = p.def.moves?.find((x) => x.pose === pose);
  if (!m) return;
  p.busyUntil = now() + wait + m.len;
  later(wait, () => {
    if (petOk(p) && alive(t) && petDist(p.v, t) <= (m.max ?? p.def.reach) + 3) petAct(p, t, m);
    else if (petOk(p)) p.busyUntil = now();  // too far for it: it runs in instead
  });
}
const flatDir = (a, b) => V.norm({ x: b.x - a.x, y: 0, z: b.z - a.z });
// Great Serpent (its grab animation, tools/ten_shadows.py, keeps these beats): it rises out of a pool of shadow right
// under the enemy, the jaws gaping up catch it from below and carry it up (ticks 4-8), snap shut, hold it high and
// thrash, then the head whips forward and hurls it away from Megumi (tick 31). A boss is only bitten.
const SERPENT_LIFT = [1.3, 2.6, 3.9, 5.0, 5.6];   // its mouth, blocks over the ground, ticks 4-8 of the rise
function serpentGrab(e, t) {
  if (!alive(t)) return;
  const dim = e.dimension, dir = flatDir(e.location, t.location);
  const base = { ...t.location, y: groundUnder(dim, V.up(t.location, 1)) ?? t.location.y };
  const v = shadowShiki(e, CR.serpent, base, V.add(base, V.mul(dir, 6)), 58);
  if (!v) return;
  creaturePose(v, 3);
  shake(dim, base, 0.4, 0.4); sound(dim, "mob.enderdragon.growl", base, 0.6, 0.6); sound(dim, "random.break", base, 1, 0.5);
  burst(dim, V.up(base, 0.3), DUST, 26, 4, 0.5, 0.7); fx(dim, "shock", V.up(base, 0.1), DUST, 5, 0.4);
  const boss = isBoss(t);
  let held = false;
  stunFor(t, boss ? 10 : 34);
  every(1, 31, (i) => {
    if (!v.isValid || !e.isValid || !alive(t)) return false;
    if (i === 7) {   // the jaws snap shut
      held = !boss && V.dist(t.location, base) < 3.2;
      deal(e, t, (boss ? 20 : 14) * powerOf(e) / 100);
      fx(dim, "shock_v", aim(t), C.white, 2.2, 0.25); burst(dim, aim(t), C.purple, 12, 3, 0.4, 0.5);
      sound(dim, "mob.ravager.bite", t.location, 1, 0.6);
    }
    if (boss || i < 4 || (i >= 8 && !held)) return;
    const y = i <= 8 ? SERPENT_LIFT[i - 4] : 5.6 + Math.sin(i * 0.9) * 0.15;
    const side = i >= 10 && i < 26 ? Math.sin(i * Math.PI / 2) * 0.3 : 0;   // thrashing its head side to side
    const at = V.add({ x: base.x, y: base.y + y - 1.0, z: base.z }, V.mul({ x: -dir.z, y: 0, z: dir.x }, side));
    try { t.teleport(at, { facingLocation: e.location }); } catch (err) { /* ignore */ }
    if (i === 30) {   // the head whips forward: away it goes
      deal(e, t, 16 * powerOf(e) / 100);
      fx(dim, "shock_v", aim(t), C.white, 2.6, 0.3); burst(dim, aim(t), C.purple, 16, 3, 0.4, 0.5);
      sound(dim, "ab.whoosh", t.location, 1, 0.7);
      launch(v, t, 1.2);
    }
  });
  later(44, () => dismiss(v, 10));
}
// Max Elephant: it falls out of the sky onto the enemy with its whole weight (pose 5), then turns its trunk on it and
// floods it (pose 1): a jet of water (FXE.jet at the trunk's tip, ELE_TIP) arcing to the ground, a splash wave
// (FXE.wave) rolling out where it lands, everyone in the stream pushed back along it.
const ELE_TIP = { f: 5.15, u: 2.05 }, ELE_JET = 6.5;   // blocks: the trunk's tip in the flood pose; the jet's reach past it
function elephantFlood(e, v, t) {
  const dim = e.dimension;
  let dir = alive(t) ? flatDir(v.location, t.location) : flatDir(e.location, v.location);
  const loc = { ...v.location };
  creaturePose(v, 1);
  sound(dim, "mob.ravager.roar", loc, 0.8, 1.5);   // a trumpet
  let jet, hit = new Set(), waved = new Set();
  const tip = () => V.add(V.up(loc, ELE_TIP.u), V.mul(dir, ELE_TIP.f));
  const end = () => { const q = V.add(loc, V.mul(dir, ELE_TIP.f + ELE_JET)); return { x: q.x, y: groundUnder(dim, V.up(q, 3)) ?? loc.y, z: q.z }; };
  every(1, 40, (i) => {
    if (!v.isValid || !e.isValid) { killVfx(jet); return false; }
    if (alive(t) && i >= 4 && i < 36) {   // the trunk follows the enemy, slowly
      const want = flatDir(loc, t.location);
      const a0 = Math.atan2(dir.z, dir.x), a1 = Math.atan2(want.z, want.x);
      let da = a1 - a0; while (da > Math.PI) da -= 2 * Math.PI; while (da < -Math.PI) da += 2 * Math.PI;
      const a = a0 + clamp(da, -0.06, 0.06);
      dir = { x: Math.cos(a), y: 0, z: Math.sin(a) };
      try { v.teleport(loc, { facingLocation: V.add(loc, dir) }); } catch (err) { /* ignore */ }
      fxMove(jet, tip(), dir);
    }
    if (i === 9) { jet = shikiFx(dim, FXE.jet, tip(), dir, 32); sound(dim, "bucket.empty_water", tip(), 1, 0.6); }
    if (i >= 11 && i <= 39 && (i - 11) % 7 === 0) {   // the water crashing down and rolling out where it lands
      const q = end();
      shikiFx(dim, FXE.wave, q, dir, 26);
      sound(dim, "random.splash", q, 1, 0.6 + Math.random() * 0.2);
      for (let k = 0; k < 8 * fxLevel(); k++) fx(dim, "orb", V.add(q, { x: (Math.random() - 0.5) * 4, y: Math.random() * 1.5, z: (Math.random() - 0.5) * 4 }), C.water, 0.5, 0.5);
      if (i - 11 === 14) hit = new Set();   // a second soaking for whoever is still in it
      const got = gore(e, v, V.up(tip(), -0.6), V.up(q, 0.6), 1.7, 6 * powerOf(e) / 100, hit, dir, 1.2);
      got.push(...gore(e, v, q, V.up(q, 0.8), 3.2, 6 * powerOf(e) / 100, hit, dir, 1.2));
      for (const o of got) if (!waved.has(o.id) && V.dist(o.location, q) > 2.5) { waved.add(o.id); shikiFx(dim, FXE.wave, o.location, dir, 26); }
    }
  });
  later(42, () => { if (v.isValid) creaturePose(v, 0); });
}
function stunFor(t, ticks) { if (isFighter(t)) { const ts2 = state(t); ts2.stunUntil = Math.max(ts2.stunUntil ?? 0, now() + ticks); } }
const MEGUMI_SHIKI = {
  nue: { id: "nue", label: "Ten Shadows: Nue", cd: 300, cost: 80, min: 0, max: 36, weight: 6, cond: (e) => petRoom(e, 1, CR.nue),
    run(e, s, t) {  // the owl dives out of the sky onto the enemy, wings crackling with lightning — and stays up there
      busy(s, 16); setPose(e, 21); announce(e, "§b§lNue! §7— the owl dives, crackling with lightning");
      const top = V.up(t.location, 7);
      const v = shadowShiki(e, CR.nue, top, t.location, 0);
      petOpen(v, t, 3, 2);
      later(14, () => { if (e.isValid) setPose(e, 0); });
    } },
  serpent: { id: "serpent", label: "Ten Shadows: Great Serpent", cd: 300, cost: 120, min: 0, max: 30, weight: 5,
    run(e, s, t) {  // the giant snake bursts up out of the ground under the enemy, catches it in its jaws, lifts it high and hurls it
      busy(s, 16); setPose(e, 21); announce(e, "§5§lGreat Serpent! §7— it bursts out of the ground");
      serpentGrab(e, t);
      later(14, () => { if (e.isValid) setPose(e, 0); });
    } },
  toad: { id: "toad", label: "Ten Shadows: Toad", cd: 280, cost: 60, min: 4, max: 24, weight: 4, cond: (e) => petRoom(e, 1, CR.toad),
    run(e, s, t) {  // the toad squats beside him: its tongue snaps out, wraps round the enemy and drags them in to Megumi
      busy(s, 16); setPose(e, 21); announce(e, "§2§lToad! §7— its tongue lashes out");
      const dir = flatDir(e.location, t.location);
      const at = V.add(e.location, V.mul(dir, 1.6));
      const v = shadowShiki(e, CR.toad, at, t.location, 0);
      petOpen(v, t, 3, 2);
      later(12, () => { if (alive(t) && e.isValid && V.dist(e.location, t.location) < 4) { face(e, aim(t)); setPose(e, 9); deal(e, t, 10 * powerOf(e) / 100); launch(e, t, 0.9); } });
      later(18, () => { if (e.isValid) setPose(e, 0); });
    } },
  elephant: { id: "maxelephant", label: "Ten Shadows: Max Elephant", cd: 380, cost: 140, min: 0, max: 26, weight: 5, cond: G(1),
    run(e, s, t) {  // the elephant drops out of the sky onto the enemy with all its weight, then floods it from its trunk
      busy(s, 18); setPose(e, 21); announce(e, "§9§lMax Elephant! §7— it crashes down, then the flood");
      const top = V.up(t.location, 9);
      const look = V.add(top, flatDir(e.location, t.location));
      const v = shadowShiki(e, CR.elephant, top, look, 78);
      creaturePose(v, 5);
      every(1, 10, (i) => {
        if (!v?.isValid) return false;
        const p = V.up(alive(t) ? t.location : top, 9 - (i + 1) * 0.9);
        try { v.teleport(p, { facingLocation: { x: look.x + p.x - top.x, y: p.y, z: look.z + p.z - top.z } }); } catch (err) { return false; }
        if (i === 9) {   // its whole weight
          explosion(e, t.location, { radius: 5, dmg: 28 * powerOf(e) / 100, color: DUST, knock: 2.2 });
          ring(e.dimension, V.up(t.location, 0.2), 6, C.white, 32, 0.5); shake(e.dimension, t.location, 0.7, 0.5);
          shikiFx(e.dimension, FXE.wave, t.location, flatDir(e.location, t.location), 26);
          stunFor(t, 12);
        }
      });
      later(17, () => { if (v?.isValid && e.isValid) elephantFlood(e, v, t); });
      later(16, () => { if (e.isValid) setPose(e, 0); });
    } },
  rabbits: { id: "rabbits", label: "Ten Shadows: Rabbit Escape", cd: 320, cost: 70, min: 0, max: 20, weight: 4,
    cond: (e, s, c) => c.hp < 0.8,
    run(e, s, t) {  // a swarm of white rabbits pours out: the enemy loses sight of him while they scatter (decoys: blows hit them)
      busy(s, 10); setPose(e, 21); announce(e, "§f§lRabbit Escape! §7— a swarm of rabbits hides him");
      s.rabbitUntil = now() + 80;
      stunFor(t, 8);
      for (let n = 0; n < 9; n++) {
        const a = (n / 9) * Math.PI * 2, guard = n % 3 === 0;   // every third one stays round him as a screen
        const at = V.add(e.location, { x: Math.cos(a) * 1.5, y: 0, z: Math.sin(a) * 1.5 });
        const v = shadowShiki(e, CR.rabbit, at, t.location, 64);
        vset(v, "ab:move", true);
        every(6, 9, (i) => {  // hopping round the enemy (getting in its way) or round him
          if (!v?.isValid || !alive(t) || !e.isValid) return false;
          const b = a + i * 0.7 * (guard ? -1 : 1), c = guard ? e.location : t.location, r = guard ? 1.4 : 1.5 + (n % 3);
          const p = V.add(c, { x: Math.cos(b) * r, y: 0, z: Math.sin(b) * r });
          try { v.teleport(p, { facingLocation: guard ? V.add(p, { x: -Math.sin(b), y: 0, z: Math.cos(b) }) : aim(t) }); } catch (err) { return false; }
          if (!guard && i % 3 === 0) fx(e.dimension, "aura", V.up(p, 0.3), C.white, 0.5, 0.4, { count: 3, speed: 0.6 });
        });
      }
      later(4, () => { if (e.isValid && alive(t)) { afterimage(e); teleportNear(e, t, true, 4); } });
      later(10, () => { if (e.isValid) setPose(e, 0); });
    } },
  deer: { id: "rounddeer", label: "Ten Shadows: Round Deer", cd: 700, cost: 150, min: 0, max: 60, weight: 8,
    cond: (e, s, c) => c.hp < 0.6 && petRoom(e, 1, CR.deer),
    run(e, s, t) {  // the round deer stays at his side: its reversed cursed energy keeps closing his wounds
      busy(s, 20); setPose(e, 21); announce(e, "§a§lRound Deer! §7— its light heals his wounds");
      const dir = alive(t) ? flatDir(e.location, t.location) : { x: 0, y: 0, z: 1 };
      const at = V.add(e.location, V.mul({ x: -dir.z, y: 0, z: dir.x }, 2));
      shadowShiki(e, CR.deer, at, V.add(at, dir), 0);
      later(20, () => { if (e.isValid) setPose(e, 0); });
    } },
  ox: { id: "ox", label: "Ten Shadows: Piercing Ox", cd: 320, cost: 100, min: 6, max: 30, weight: 5, cond: (e) => petRoom(e, 1, CR.ox),
    run(e, s, t) {  // the bull charges in a dead straight line (the longer its run, the harder it hits) — and again, and again
      busy(s, 14); setPose(e, 21); announce(e, "§8§lPiercing Ox! §7— a straight-line charge");
      const dir = flatDir(e.location, t.location);
      const from = V.add(e.location, V.mul(dir, -2));
      const v = shadowShiki(e, CR.ox, from, V.add(from, dir), 0);
      petOpen(v, t, 3, 3);
      later(14, () => { if (e.isValid) setPose(e, 0); });
    } },
  tiger: { id: "tigerfuneral", label: "Ten Shadows: Tiger Funeral", cd: 300, cost: 90, min: 0, max: 22, weight: 5, cond: (e) => petRoom(e, 1, CR.tigerFuneral),
    run(e, s, t) {  // the tiger shikigami leaps out of the shadows and mauls — then keeps on hunting
      busy(s, 16); setPose(e, 21); announce(e, "§f§lTiger Funeral! §7— the tiger pounces");
      const dir = flatDir(e.location, t.location);
      const at = V.add(t.location, V.mul({ x: -dir.z, y: 0, z: dir.x }, 4.5));
      const v = shadowShiki(e, CR.tigerFuneral, at, t.location, 0);
      petOpen(v, t, 3, 2);
      later(16, () => { if (e.isValid) setPose(e, 0); });
    } },
  totality: { id: "totality", label: "Ten Shadows: Divine Dog Totality", cd: 600, cost: 160, min: 0, max: 30, weight: 6,
    cond: (e) => formOf(e) === 1 && !petsOf(e, CR.dogTotality).length && petRoom(e, 2) && (state(e).cd.dogs ?? 0) > now() &&
      !petsOf(e, CR.dogBlack).length && !petsOf(e, CR.dogWhite).length,  // once a Divine Dog has fallen
    run(e, s, t) {  // what was left of the Divine Dogs: their power passed on, one wolf, bigger and far fiercer
      busy(s, 14); setPose(e, 21); announce(e, "§8§lDivine Dog: Totality! §7— the two wolves become one");
      for (const p of [...petsOf(e, CR.dogBlack), ...petsOf(e, CR.dogWhite)]) petGone(p);
      const dir = flatDir(e.location, t.location);
      const at = V.add(e.location, V.mul(dir, 2));
      later(4, () => {
        if (!e.isValid || !alive(t)) return;
        const v = shadowShiki(e, CR.dogTotality, at, t.location, 0, { fallback: CR.dogBlack });
        petOpen(v, t, 3, 2);
      });
      later(14, () => { if (e.isValid) setPose(e, 0); });
    } },
};
function divineDogs(e, t) {  // the black and white wolves burst out of the enemy's shadow, bite, and stay on the hunt
  for (let i = 0; i < 2; i++) {
    const a = (i / 2) * Math.PI * 2 + Math.random();
    const at = V.add(t.location, { x: Math.cos(a) * 2.2, y: 0, z: Math.sin(a) * 2.2 });
    const v = shadowShiki(e, i ? CR.dogWhite : CR.dogBlack, at, aim(t), 0);
    burst(t.dimension, V.up(at, 1), DUST, 18, 3, 0.45, 0.6);
    petOpen(v, t, 1, 1);
  }
}
// Mahoraga stands up behind its summoner out of a burst of light and fights beside him. It ADAPTS: whatever keeps
// hitting it soon stops working on it, every turn of its wheel heals it a little and makes its blows land harder.
function summonMahoraga(e, t) {
  for (const p of petsOf(e)) if (p.type !== CR.mahoraga) petGone(p);  // the other shikigami make way for it
  const dir = alive(t) ? flatDir(e.location, t.location) : flatDir({ x: 0, y: 0, z: 0 }, e.getViewDirection());
  const at = V.add(e.location, V.mul(dir, -3)), dim = e.dimension;
  const p = summonPet(e, CR.mahoraga, at, V.add(at, V.mul(dir, 10)), { wait: 20 });  // the sword slides out first
  fx(dim, "aura", V.up(at, 3), C.white, 1.84, 1.0, { count: 30 * fxLevel(), speed: 3 });
  burst(dim, V.up(at, 2), C.white, 20, 5.1, 0.4, 0.6);
  return p;
}

// Megumi Fushiguro: the Ten Shadows Technique — shikigami from his own shadow.
const MEGUMI = {
  name: "Megumi", color: "§3", energy: 1100, regen: 20, energyName: "§3CE",
  dodge: (e) => (now() < (state(e).rabbitUntil ?? 0) ? 0.6 : 0.12),  // Rabbit Escape: the swarm hides him
  forms: [{ label: "Ten Shadows", power: 50 }, { label: "Ten Shadows: Unleashed", power: 72, aura: C.black }],
  thresholds: [0.65], transformCd: 120, formSound: [null, "mob.wither.ambient"],
  abilities: [
    { id: "dogs", label: "Divine Dogs", cd: 300, cost: 90, min: 0, max: 30, weight: 6,
      cond: (e) => petRoom(e, 2) && !petsOf(e, CR.dogBlack).length && !petsOf(e, CR.dogWhite).length && !petsOf(e, CR.dogTotality).length,
      run(e, s, t) {  // the black and white wolves burst out of the target's shadow, bite — and stay on the hunt
        busy(s, 12); setPose(e, 21); announce(e, "§8§lDivine Dogs!");
        later(3, () => { if (alive(t) && e.isValid) divineDogs(e, t); });
        later(12, () => { if (e.isValid) setPose(e, 0); });
      } },
    MEGUMI_SHIKI.totality, MEGUMI_SHIKI.nue, MEGUMI_SHIKI.toad, MEGUMI_SHIKI.serpent, MEGUMI_SHIKI.ox, MEGUMI_SHIKI.tiger, MEGUMI_SHIKI.rabbits, MEGUMI_SHIKI.deer,
    SIG.strike("shadowsword", "Shadow Sword", { say: "§8§l(a sword drawn out of his shadow)", color: C.black, blade: true, hits: 2, dmg: 13, finisher: 13, cd: 180, cost: 60, weight: 3, poses: [19, 28] }),
    MEGUMI_SHIKI.elephant,
    ((b) => ({ ...b, run(e, s, t) {  // the ground floods with liquid shadow; shikigami rise out of it and the enemy sinks
      b.run(e, s, t);
      const c = e.location, dim = e.dimension;
      every(4, 15, (i) => {
        for (let k = 0; k < 10 * fxLevel(); k++) {
          const a = Math.random() * Math.PI * 2, r = Math.random() * (3 + i * 0.5);
          fx(dim, "orb_solid", V.add(c, { x: Math.cos(a) * r, y: 0.1, z: Math.sin(a) * r }), C.black, 0.9, 0.8);
        }
        if (i % 5 === 2 && alive(t) && V.dist(t.location, c) < 10) {
          deal(e, t, 6 * powerOf(e) / 100);
          if (isFighter(t)) { const ts2 = state(t); ts2.stunUntil = Math.max(ts2.stunUntil, now() + 8); }
          burst(dim, V.up(t.location, 0.3), C.black, 14, 2, 0.3, 0.5);
        }
      });
    } }))(SIG.wave("garden", "Domain Expansion: Chimera Shadow Garden", { say: "§8§lDomain Expansion: Chimera Shadow Garden", color: C.black, radius: 7, dmg: 30, cd: 900, cost: 400, cond: G(1) })),
    abFrom(SUKUNA, "mahoraga", { cond: (e, s, c) => c.hp < 0.3 && !petsOf(e, CR.mahoraga).length, weight: 12 }),  // his last resort, as in the anime: only when he is about to lose
  ],
};

// ------------------------------------------------------------------ 1.20: eight more fighters
C.petal = { red: 1.0, green: 0.62, blue: 0.82 };
const GUM = { red: 1.0, green: 0.47, blue: 0.78 };  // Bungee Gum pink
SLOT.set(C.petal, 14);
const bindTarget = (t, ticks) => { if (isFighter(t)) { const ts2 = state(t); ts2.stunUntil = Math.max(ts2.stunUntil ?? 0, now() + ticks); } };

// Sosuke Aizen: Kyoka Suigetsu's complete hypnosis, kido without incantation, and the Hogyoku.
const AIZEN = {
  name: "Aizen", color: "§5", energy: 1400, regen: 24, energyName: "§5REIATSU",
  dodge: () => 0.28,  // Kyoka Suigetsu: what you hit was an illusion
  forms: [{ label: "Captain — Kyoka Suigetsu", power: 120 }, { label: "Hogyoku Fusion", power: 155, aura: C.purple },
    { label: "Final Form — Hogyoku Chrysalis", power: 180, aura: C.void }],
  thresholds: [0.7, 0.4], transformCd: 120, formSound: [null, "beacon.power", "mob.wither.spawn"],
  abilities: [
    SIG.strike("kyoka", "Kyoka Suigetsu", { say: "§5§l...when did you think I was standing there?", color: C.white, blade: true, hits: 2, dmg: 16, finisher: 22, behind: true, poses: [19, 28] }),
    SIG.beam("raikoho", "Hado #63: Raikoho", { say: "§e§lHado #63: Raikoho", color: C.kiYellow, dmg: 40, width: 1.2, charge: 6, cd: 220, cost: 120 }),
    { id: "kurohitsugi", label: "Hado #90: Kurohitsugi", cd: 420, cost: 240, min: 0, max: 30, weight: 6,
      run(e, s, t) {  // the black coffin closes round the enemy, then a hundred black spears pierce it
        busy(s, 20); setPose(e, 21); announce(e, "§0§lHado #90: Kurohitsugi");
        const dim = e.dimension;
        every(3, 8, (i) => {
          if (!alive(t) || !e.isValid) return false;
          const c = t.location;
          smoke(dim, c, C.black, 1.6, 0.6, 14 * fxLevel(), 0.9, 0.6, 0.3);
          for (const [dx, dz] of [[1.4, 0], [-1.4, 0], [0, 1.4], [0, -1.4]]) fx(dim, "streak", V.add(c, { x: dx, y: 1 + i * 0.3, z: dz }), C.void, 1.2, 0.4, { count: 3, speed: 4 });
          bindTarget(t, 8);
          if (i % 2 === 1) deal(e, t, 11 * powerOf(e) / 100);
        });
        later(26, () => { if (e.isValid) setPose(e, 0); });
      } },
    SIG.wave("reiatsu", "Overwhelming Reiatsu", { say: "§5§l(the air turns to lead)", color: C.purple, radius: 6, dmg: 26, cd: 260, cost: 130, cond: G(1, 2) }),
    SIG.ball("hogyokuorbs", "Hogyoku Blasts", { say: "§5§lThe Hogyoku answers me.", color: C.purple, count: 5, size: 0.9, dmg: 14, homing: true, speed: 1.6, cd: 240, cost: 140, charge: 6, cond: G(2) }),
    regenAbility("Hogyoku Regeneration", "§5§l(his wounds close — the Hogyoku will not let him die)", 0.1, (e) => formOf(e) >= 1),
  ],
};

// Byakuya Kuchiki: Senbonzakura — a thousand cherry-blossom blades.
const BYAKUYA = {
  name: "Byakuya", color: "§d", energy: 1300, regen: 22, energyName: "§dREIATSU",
  dodge: () => 0.16,
  forms: [{ label: "Shikai — Senbonzakura", power: 75 }, { label: "Bankai — Senbonzakura Kageyoshi", power: 95, aura: C.petal }],
  thresholds: [0.55], transformCd: 120, formSound: [null, "beacon.power"],
  abilities: [
    SIG.ball("petals", "Scatter, Senbonzakura", { say: "§d§lScatter, Senbonzakura.", color: C.petal, count: 12, size: 0.4, dmg: 5, spread: 4, homing: true, speed: 1.6, cd: 160, cost: 80, charge: 4 }),
    SIG.strike("senka", "Senka", { say: "§f§lSenka. §7— behind you, both hits at once", color: C.white, blade: true, hits: 2, dmg: 15, behind: true, poses: [19, 28], cd: 170, cost: 80 }),
    SIG.beam("byakurai", "Hado #4: Byakurai", { say: "§f§lHado #4: Byakurai", color: C.white, dmg: 32, width: 0.5, charge: 4, cd: 180, cost: 90 }),
    SIG.wave("kageyoshi", "Bankai: Senbonzakura Kageyoshi", { say: "§d§lBankai. Senbonzakura Kageyoshi.", color: C.petal, radius: 7, dmg: 30, cd: 260, cost: 150, cond: G(1) }),
    SIG.ball("gokei", "Gokei", { say: "§d§lGokei. §7— every blade at once", color: C.petal, count: 20, size: 0.4, dmg: 4, spread: 2, homing: true, speed: 2.0, cd: 320, cost: 180, charge: 6, cond: G(1) }),
    SIG.wave("senkei", "Senkei: Senbonzakura Kageyoshi", { say: "§f§lSenkei. §7— a ring of a thousand swords", color: C.white, radius: 5, dmg: 44, cd: 420, cost: 240, cond: G(1) }),
  ],
};

// Power, the Blood Fiend: weapons out of her own blood.
const POWER = {
  name: "Power", color: "§c", energy: 1100, regen: 22, energyName: "§cBLOOD",
  dodge: () => 0.1,
  forms: [{ label: "Blood Fiend", power: 45 }, { label: "Blood Devil", power: 68, aura: C.blood }],
  thresholds: [0.5], transformCd: 120, formSound: [null, "mob.ravager.roar"],
  abilities: [
    SIG.strike("hammer", "Blood Hammer", { say: "§c§lI AM THE GREATEST!", color: C.blood, blast: true, dmg: 34, slam: true, poses: [10], cd: 180, cost: 90 }),
    SIG.beam("spear", "Blood Spear", { say: "§c§lBlood Spear!", color: C.blood, dmg: 30, width: 0.6, charge: 4, cd: 180, cost: 90 }),
    SIG.strike("scythe", "Blood Scythe", { say: "§c§lBlood Scythe!", color: C.blood, blade: true, hits: 2, dmg: 14, poses: [19, 28], cd: 150, cost: 70 }),
    SIG.ball("bloodrain", "Blood Rain", { say: "§c§lRain of blood!", color: C.blood, count: 10, size: 0.5, dmg: 6, spread: 4, speed: 2.2, cd: 220, cost: 100, charge: 4 }),
    SIG.wave("powerburst", "Power is the best!", { say: "§c§lBOW BEFORE POWER!", color: C.blood, radius: 5, dmg: 24, cd: 260, cost: 120, cond: G(1) }),
    regenAbility("Drink Blood", "§c§l(she drinks — and the wounds close)", 0.1),
  ],
};

// Makima, the Control Devil: she points — and you are crushed.
const MAKIMA = {
  name: "Makima", color: "§6", energy: 1300, regen: 24, energyName: "§6CONTROL",
  dodge: () => 0.12,
  forms: [{ label: "Public Safety", power: 100 }, { label: "The Control Devil", power: 115, aura: C.gold }],
  thresholds: [0.5], transformCd: 120, formSound: [null, "mob.evocation_illager.prepare_summon"],
  abilities: [
    { id: "bang", label: "Bang", cd: 140, cost: 90, min: 0, max: 40, weight: 6,
      run(e, s, t) {  // a finger gun... and the target is crushed where it stands
        busy(s, 12); face(e, aim(t)); setPose(e, POSE.FINGER); announce(e, "§6§lBang.");
        later(6, () => {
          if (!alive(t) || !e.isValid) return;
          deal(e, t, 36 * powerOf(e) / 100);
          fx(t.dimension, "flash", aim(t), C.blood, 3, 0.2); burst(t.dimension, aim(t), C.blood, 18, 3, 0.4, 0.5);
          sound(t.dimension, "ab.boom", t.location, 0.8, 1.4);
        });
        later(12, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "kneel", label: "Kneel", cd: 300, cost: 150, min: 0, max: 30, weight: 5,
      run(e, s, t) {  // her control presses the enemy flat into the ground
        busy(s, 14); setPose(e, 21); announce(e, "§6§lKneel.");
        later(4, () => {
          if (!alive(t) || !e.isValid) return;
          hitArea(e, V.up(t.location, 0.5), 3, 28 * powerOf(e) / 100, new Set(), { knock: 0.2, lift: -1 });
          smoke(t.dimension, t.location, C.black, 1.2, 0.8, 16 * fxLevel(), 0.8, 0.6, 0.2);
          bindTarget(t, 24);
        });
        later(14, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "dominate", label: "Control: Domination", cd: 300, cost: 160, min: 0, max: 26, weight: 6,
      run(e, s, t) {  // her ringed eyes lock onto the enemy: the same rings close round its head, and it strikes its own body
        busy(s, 14); face(e, aim(t)); setPose(e, 4); announce(e, "§6§lYou're mine now.");
        const eye = V.up(e.location, 1.65);
        for (let k = 0; k < 3; k++) later(k * 2, () => { if (e.isValid) ring(e.dimension, eye, 0.3 + k * 0.25, k % 2 ? C.red : C.gold, 12, 0.18); });
        later(4, () => {
          if (!alive(t) || !e.isValid) return;
          const head = V.up(t.location, 1.7);
          every(3, 6, (i) => { if (alive(t)) { ring(t.dimension, head, 1.6 - i * 0.22, i % 2 ? C.red : C.gold, 18, 0.25); } });
          bindTarget(t, 40);
          every(8, 3, () => { if (alive(t)) { deal(e, t, 12 * powerOf(e) / 100); fx(t.dimension, "shock_v", aim(t), C.gold, 2, 0.3); } });
        });
        later(14, () => { if (e.isValid) setPose(e, 0); });
      } },
    SIG.ball("devils", "Contract Devils", { say: "§6§lCome.", color: C.blood, count: 3, size: 1.2, dmg: 18, homing: true, speed: 1.3, cd: 280, cost: 150, charge: 8, cond: G(1) }),
  ],
};

// All Might: the Symbol of Peace — every Smash a natural disaster.
const ALLMIGHT = {
  name: "All Might", color: "§9", energy: 1300, regen: 22, energyName: "§aOFA",
  dodge: () => 0.12,
  forms: [{ label: "Symbol of Peace", power: 95, aura: C.white }, { label: "United States of Smash", power: 110, aura: C.ofa }],
  thresholds: [0.45], transformCd: 120, formSound: [null, "ambient.weather.thunder"],
  abilities: [
    SIG.ball("texas", "Texas Smash", { say: "§9§lTEXAS SMASH!", color: C.white, count: 1, size: 1.8, dmg: 26, speed: 2.6, cd: 140, cost: 70, charge: 3, pose: POSE.HAYMAKER, radius: 3 }),
    { id: "detroit", label: "Detroit Smash", cd: 200, cost: 110, min: 0, max: 18, weight: 9,
      run(e, s, t) {  // a single punch that changes the weather
        busy(s, 18); announce(e, "§9§lDETROIT... SMASH!"); setPose(e, POSE.WINDUP);
        later(6, () => {
          if (!e.isValid || !alive(t)) return;
          afterimage(e); teleportNear(e, t, false, 1.6); face(e, aim(t)); setPose(e, POSE.HAYMAKER);
          heldFist(e, t, 70 * powerOf(e) / 100, CR.ofaFist, C.white);
          later(10, () => { if (!e.isValid) return; const d = e.getViewDirection(); for (let k = 2; k < 16; k++) fx(e.dimension, "streak", V.add(V.up(e.location, 1.3), V.mul(d, k * 1.2)), C.white, 1.6, 0.3, { count: 6, speed: 8 }); });
          later(10, () => { if (e.isValid) setPose(e, 0); });
        });
      } },
    SIG.strike("carolina", "Carolina Smash", { say: "§9§lCAROLINA SMASH!", color: C.white, blade: true, hits: 2, dmg: 16, poses: [19, 28], cd: 170, cost: 80 }),
    SIG.wave("oklahoma", "Oklahoma Smash", { say: "§9§lOKLAHOMA SMASH!", color: C.white, radius: 5, dmg: 28, cd: 240, cost: 110 }),
    SIG.rush("newhampshire", "New Hampshire Smash", { say: "§9§lNEW HAMPSHIRE SMASH!", color: C.white, hits: 5, dmg: 7, finisher: 24, cd: 200, cost: 100 }),
    { id: "uss", label: "United States of Smash", cd: 600, cost: 400, min: 0, max: 18, weight: 8, cond: G(1),
      run(e, s, t) {  // the last ember of One For All, everything in one punch
        busy(s, 26); announce(e, "§9§lUNITED... STATES OF... SMASH!"); setPose(e, 22);
        fx(e.dimension, "aura", e.location, C.ofa, 2, 1.0, { count: 50, speed: 4 });
        later(12, () => {
          if (!e.isValid || !alive(t)) return;
          afterimage(e); teleportNear(e, t, false, 1.6); face(e, aim(t)); setPose(e, POSE.HAYMAKER);
          heldFist(e, t, 140 * powerOf(e) / 100, CR.ofaFist, C.ofa);
          later(10, () => { if (e.isValid) { setPose(e, 0); fx(e.dimension, "shock", e.location, C.white, 14, 0.8); } });
        });
      } },
  ],
};

// Shoto Todoroki: Half-Cold Half-Hot.
const TODOROKI = {
  name: "Todoroki", color: "§b", energy: 1200, regen: 22, energyName: "§bQUIRK",
  dodge: () => 0.12,
  forms: [{ label: "Half-Cold Half-Hot", power: 58, aura: C.kameBlue }, { label: "Flashfire Fist", power: 80, aura: C.fire }],
  thresholds: [0.5], transformCd: 120, formSound: [null, "mob.blaze.shoot"],
  abilities: [
    SIG.ball("icespikes", "Ice Spikes", { say: "§b§lIce!", color: C.kameBlue, count: 4, size: 0.7, dmg: 9, spread: 3, speed: 2.4, cd: 120, cost: 60, charge: 3 }),
    { id: "icewall", label: "Heaven-Piercing Ice Wall", cd: 260, cost: 130, min: 0, max: 26, weight: 6,
      run(e, s, t) {  // a glacier racing along the ground, freezing whatever it reaches
        busy(s, 16); face(e, aim(t)); setPose(e, POSE.GROUND); announce(e, "§b§lHeaven-Piercing Ice Wall!");
        const dim = e.dimension, from = e.location, d = V.norm(V.sub(t.location, from));
        const hit = new Set();
        every(1, 12, (i) => {
          const p = V.add(from, V.mul(d, 2 + i * 1.6));
          fx(dim, "shock_v", V.up(p, 1 + (i % 3)), C.kameBlue, 2.4, 0.6); burst(dim, V.up(p, 0.5), C.white, 6, 2, 0.4, 0.6);
          if (hitArea(e, V.up(p, 1), 2, 22 * powerOf(e) / 100, hit, { knock: 0.2, lift: 0.1 }) && alive(t) && hit.has(t.id)) bindTarget(t, 20);
        });
        later(16, () => { if (e.isValid) setPose(e, 0); });
      } },
    SIG.wave("glacier", "Ice Floor", { say: "§b§lFreeze!", color: C.kameBlue, radius: 5.5, dmg: 18, cd: 220, cost: 100 }),
    SIG.beam("jetburn", "Flashfire Fist: Jet Burn", { say: "§c§lFlashfire Fist — Jet Burn!", color: C.fire, dmg: 40, width: 1.2, charge: 6, cd: 200, cost: 120, cond: G(1) }),
    SIG.wave("phosphor", "Flashfire Fist: Phosphor", { say: "§c§lPhosphor!", color: C.fire, radius: 5, dmg: 30, cd: 240, cost: 120, cond: G(1) }),
    SIG.beam("heatwave", "Flashfreeze Heatwave", { say: "§c§lFlashfreeze Heatwave!", color: C.fire, dmg: 60, width: 2.2, charge: 12, cd: 500, cost: 300, cond: G(1), carve: 2 }),
  ],
};

// Hisoka: a magician's tricks — Bungee Gum has the properties of both rubber and gum.
const HISOKA = {
  name: "Hisoka", color: "§d", energy: 1200, regen: 22, energyName: "§dNEN",
  dodge: () => 0.2,  // Texture Surprise: the wound you saw was painted on
  forms: [{ label: "The Magician", power: 80 }, { label: "Serious", power: 92, aura: C.nika }],
  thresholds: [0.5], transformCd: 120, formSound: [null, "mob.witch.ambient"],
  abilities: [
    SIG.ball("cards", "Playing Cards", { say: "§d§l♠ ♥ ♦ ♣", color: C.white, count: 4, size: 0.5, dmg: 9, spread: 2, speed: 3, cd: 120, cost: 60, charge: 2, pose: 5 }),
    SIG.strike("cardcut", "Card Slash", { say: "§d§l(a single card, sharp as a razor)", color: C.white, blade: true, hits: 2, dmg: 12, poses: [19, 28], cd: 150, cost: 70 }),
    { id: "bungee", label: "Bungee Gum", cd: 220, cost: 110, min: 0, max: 26, weight: 6,
      run(e, s, t) {  // the gum sticks — then contracts, dragging the enemy straight into his fist
        busy(s, 14); face(e, aim(t)); setPose(e, 4); announce(e, "§d§lBungee Gum has the properties of both rubber and gum ♥");
        busy(s, 36);
        every(2, 20, () => {  // the pink gum stays stuck between his finger and the enemy
          if (!alive(t) || !e.isValid) return false;
          const a = V.up(e.location, 1.2), b = aim(t);
          for (let k = 1; k < 8; k++) fx(e.dimension, "orb", V.add(a, V.mul(V.sub(b, a), k / 8)), GUM, 0.3, 0.15);
        });
        for (const at of [6, 18, 30]) later(at, () => {  // and contracts — yank after yank into his fist
          if (!alive(t) || !e.isValid) return;
          const dir = V.norm(V.sub(t.location, e.location));
          try { t.tryTeleport(V.add(e.location, V.mul(dir, 1.6)), { checkForBlocks: true }); } catch (err) { /* ignore */ }
          later(2, () => { if (alive(t)) { setPose(e, 5); deal(e, t, 11 * powerOf(e) / 100); bindTarget(t, 6); fx(t.dimension, "shock_v", aim(t), GUM, 2.4, 0.3); } });
          later(6, () => { if (e.isValid) setPose(e, 4); });
        });
        later(36, () => { if (e.isValid) setPose(e, 0); });
      } },
    SIG.ball("slingshot", "Bungee Gum Slingshot", { say: "§d§lBoing ♦", color: GUM, count: 1, size: 1.6, dmg: 30, speed: 2.2, cd: 220, cost: 110, charge: 6, cond: G(1) }),
    SIG.rush("bloodlust", "Bloodlust", { say: "§d§l(he can't stop smiling)", color: C.purple, hits: 5, dmg: 7, finisher: 22, cd: 200, cost: 100, cond: G(1) }),
  ],
};

// Kurapika: the chains of his nen — and Emperor Time.
const KURAPIKA = {
  name: "Kurapika", color: "§9", energy: 1200, regen: 22, energyName: "§9NEN",
  dodge: () => 0.14,
  forms: [{ label: "Chain User", power: 75 }, { label: "Emperor Time — Scarlet Eyes", power: 92, aura: C.red }],
  thresholds: [0.6], transformCd: 120, formSound: [null, "beacon.activate"],
  abilities: [
    SIG.ball("dowsing", "Dowsing Chain", { say: "§9§lDowsing Chain", color: C.silver, count: 1, size: 0.7, dmg: 20, homing: true, speed: 2.0, cd: 150, cost: 70, charge: 3 }),
    SIG.strike("chainlash", "Chain Lash", { say: "§9§l(the chains whip out)", color: C.silver, blade: true, hits: 3, dmg: 9, finisher: 14, poses: [5, 6, 5], cd: 150, cost: 70 }),
    { id: "chainjail", label: "Chain Jail", cd: 360, cost: 200, min: 0, max: 26, weight: 7,
      run(e, s, t) {  // the chain coils round the enemy and binds it: no nen, no escape
        busy(s, 14); face(e, aim(t)); setPose(e, 4); announce(e, "§9§lChain Jail.");
        later(4, () => {
          if (!alive(t) || !e.isValid) return;
          for (let k = 0; k < 12; k++) fx(t.dimension, "orb", V.add(t.location, { x: Math.cos(k) * 0.9, y: 0.3 + k * 0.18, z: Math.sin(k) * 0.9 }), C.silver, 0.4, 1.2);
          deal(e, t, (formOf(e) === 1 ? 26 : 16) * powerOf(e) / 100);
          bindTarget(t, formOf(e) === 1 ? 50 : 30);
        });
        later(12, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "judgment", label: "Judgment Chain", cd: 300, cost: 160, min: 0, max: 22, weight: 5, cond: G(1),
      run(e, s, t) {  // the chain on his little finger shoots out and plunges into the heart
        busy(s, 16); face(e, aim(t)); setPose(e, 4); announce(e, "§c§lJudgment Chain.");
        later(4, () => {
          if (!alive(t) || !e.isValid) return;
          const { pos } = handPos(e, t), b = V.up(t.location, 1.25);
          const n = Math.max(6, Math.round(V.dist(pos, b) * 2.2));
          for (let k = 1; k <= n; k++) later(Math.floor(k / 3), () => { if (e.isValid) fx(e.dimension, "orb_solid", V.add(pos, V.mul(V.sub(b, pos), k / n)), C.silver, k % 2 ? 0.28 : 0.2, 0.9); });
          later(Math.ceil(n / 3) + 1, () => {
            if (!alive(t)) return;
            deal(e, t, 46 * powerOf(e) / 100); bindTarget(t, 24);
            sphereFx(t.dimension, b, 0.8, C.red, 10, 0.3, "orb", 0.4); sound(t.dimension, "random.chestclosed", b, 1, 0.6);
          });
        });
        later(16, () => { if (e.isValid) setPose(e, 0); });
      } },
    SIG.rush("allchains", "Emperor Time: all five chains", { say: "§c§lEmperor Time.", color: C.red, hits: 5, dmg: 8, finisher: 24, cd: 240, cost: 120, cond: G(1) }),
    regenAbility("Holy Chain", "§9§l(the thumb's chain heals him)", 0.1),
  ],
};

// Beerus, God of Destruction of Universe 7: lazy, catlike, and able to erase anything he points his palm at.
const SUN = { red: 1, green: 0.72, blue: 0.25 };
const BEERUS = {
  name: "Beerus", color: "§5", energy: 2200, regen: 36, energyName: "§5DESTRUCTION",
  dodge: () => 0.18,  // his imperfect Ultra Instinct: he leans out of the way without looking
  // Ladder: Whis > Beerus > Black Frieza > Ultra Instinct Goku / Ultra Ego Vegeta. Even relaxed, Beerus outclasses Goku and
  // Vegeta (they still train under Whis to close that gap); Black Frieza dreams of beating him but has not done it yet.
  forms: [{ label: "Lord Beerus", power: 2400 }, { label: "God of Destruction", power: 2900, aura: C.hakai },
    { label: "Full Power", power: 3400, aura: C.ego }],  // far above Black Frieza: even bored, he toys with him
  thresholds: [0.7, 0.4], transformCd: 120, formSound: [null, "mob.wither.ambient", "mob.wither.spawn"],
  abilities: [
    { id: "hakai", label: "Hakai", cd: 900, cost: 500, min: 0, max: 16, weight: 6, cond: G(1, 2),
      run(e, s, t) {  // an open palm — the target glows purple-white and crumbles into rising motes. No projectile.
        busy(s, 28); face(e, aim(t)); setPose(e, POSE.HAKAI); announce(e, "§5§lHakai.");
        sound(e.dimension, "mob.wither.ambient", e.location, 1.2, 0.5);
        if (!alive(t)) return;
        every(3, 6, () => { if (alive(t)) { sphereFx(t.dimension, aim(t), 1.4, C.ego, 14, 0.35, "orb", 0.4); fx(t.dimension, "aura", t.location, C.white, 1, 0.4, { count: 8, speed: 0.5 }); } });
        later(18, () => {
          if (!e.isValid) return;
          if (alive(t)) {
            // erasure only works on someone far weaker who has nothing left to power up into
            const weak = powerOf(t) < powerOf(e) * 0.4 && formOf(t) >= (FIGHTERS[t.typeId]?.forms.length ?? 1) - 1;
            deal(e, t, 150 * powerOf(e) / 100 * (weak ? 3 : 1));
            for (let k = 0; k < 4; k++) later(k * 3, () => { if (t.isValid) fx(t.dimension, "streak", V.up(t.location, 0.5 + k * 0.5), k % 2 ? C.white : C.ego, 0.8, 0.9, { count: 14, speed: 3 }); });
            sound(e.dimension, "mob.wither.death", t.location, 0.6, 1.8);
          }
          later(8, () => { if (e.isValid) setPose(e, 0); });
        });
      } },
    SIG.drop("sphere", "Sphere of Destruction", { cond: G(1, 2), say: "§6§lSphere of Destruction. §7— a small sun between his hands", color: C.fire, size: 3.6, radius: 8, dmg: 150, grow: 0.16, cd: 700, cost: 450 }),
    ((b) => ({ ...b, run(e, s, t) {  // a sun-like glow wraps him, then the wave
      busy(s, 16); setPose(e, 22); announce(e, "§6§lDestruction before Creation.");
      every(2, 7, (i) => { if (e.isValid) { sphereFx(e.dimension, V.up(e.location, 1), 1.6 + i * 0.15, i % 2 ? SUN : C.gold, 18, 0.45, "orb", 0.3); } });
      later(15, () => { if (e.isValid) b.run(e, s, t); });
    } }))(SIG.wave("dbc", "Destruction Before Creation", { color: SUN, radius: 8, dmg: 70, cd: 420, cost: 260, cond: G(2) })),
    SIG.strike("chop", "Neck Chop", { say: "§5§lSleep. §7— one chop", color: C.hakai, behind: true, hits: 1, dmg: 40, launch: 2.0, cd: 160, cost: 80, poses: [19], weight: 6 }),
    ((b) => ({ ...b, run(e, s, t) {  // one punch, and shock rings roll out across the ground and the sky
      b.run(e, s, t);
      const dim = e.dimension;
      later(8, () => {
        if (!e.isValid) return;
        const c = V.up(e.location, 1);
        every(3, 5, (i) => { ring(dim, V.up(c, -0.8), 3 + i * 3, i % 2 ? C.white : C.ego, 36, 0.55); ring(dim, V.up(c, 2 + i), 2 + i * 2.5, C.ego, 28, 0.4); });
        hitArea(e, c, 9, 30 * powerOf(e) / 100, new Set(), { knock: 3, lift: 0.4 });
        shake(dim, c, 0.6, 0.8); sound(dim, "random.explode", c, 1.2, 0.5);
      });
    } }))(SIG.strike("godfist", "God's Fist", { say: "§5§lA god's fist.", color: C.ego, blast: true, hits: 1, dmg: 55, cd: 300, cost: 180, poses: [POSE.HAYMAKER], cond: G(1, 2) })),
    SIG.ball("orbs", "Destruction Spheres", { say: "§5§lDestruction spheres", color: C.hakai, count: 4, size: 0.7, dmg: 22, spread: 3, homing: true, speed: 1.6, carve: 2, cd: 220, cost: 120 }),
    SIG.beam("godbeam", "Destruction Beam", { say: "§5§lBe gone.", color: C.ego, dmg: 80, width: 1.6, charge: 8, cd: 360, cost: 220, cond: G(2), pose: 4 }),
  ],
};

// Whis, the Angel who serves Beerus: the strongest in the roster. He rarely bothers to attack — he toys with you.
const WHIS = {
  name: "Whis", color: "§b", energy: 3000, regen: 50, energyName: "§bANGEL",
  dodge: (e) => [0.75, 0.9][formOf(e)] ?? 0.75,  // Autonomous Ultra Instinct
  forms: [{ label: "Attendant", power: 4800 }, { label: "Angel", power: 6000, aura: C.silver }],  // an angel: far above Beerus
  thresholds: [0.5], transformCd: 200, formSound: [null, "beacon.activate"],
  abilities: [
    { id: "rewind", label: "Temporal Do-Over", cd: 1600, cost: 600, min: 0, max: 60, weight: 7, cond: (e) => hpPct(e) < 0.85,
      run(e, s, t) {  // a tap of the staff, a clock of light across the ground — and the last three seconds never happened
        busy(s, 24); setPose(e, 23); announce(e, "§b§lTemporal Do-Over. §7— let us try that again");
        const dim = e.dimension, c = e.location;
        for (let k = 0; k < 12; k++) { const a = k * Math.PI / 6; fx(dim, "orb", V.add(c, { x: Math.cos(a) * 6, y: 0.2, z: Math.sin(a) * 6 }), C.bigBang, 0.6, 1.2); }
        every(2, 8, (i) => ring(dim, V.up(c, 0.15), 2 + i * 0.6, i % 2 ? C.white : C.bigBang, 32, 0.4));
        screenFade(dim, c, 40, 0.2, 0.3, 0.5, [235, 245, 255]);
        sound(dim, "beacon.deactivate", c, 1.2, 1.5);
        later(10, () => {
          const snap = (s.whisHist ?? [])[0];
          if (!snap || !e.isValid) return;
          const h = health(e); if (h) try { h.setCurrentValue(Math.max(h.currentValue, snap.hp)); } catch (err) { /* ignore */ }
          for (const [id, loc] of snap.pos) {
            const o = dim.getEntities({ location: c, maxDistance: 48 }).find((x) => x.id === id);
            if (o && alive(o)) try { o.teleport(loc); fx(dim, "flash", V.up(loc, 1), C.bigBang, 2, 0.2); } catch (err) { /* ignore */ }
          }
          setPose(e, 0);
        });
      } },
    SIG.strike("staff", "Staff Strike", { say: "§b§lOh my. §7— a tap of the staff", color: C.white, hits: 1, dmg: 45, launch: 2.2, cd: 140, cost: 60, poses: [19], weight: 6 }),
    ((b) => ({ ...b, run(e, s, t) {  // behind you before you blink: one chop to the neck and you are asleep
      b.run(e, s, t);
      later(8, () => { if (alive(t)) { bindTarget(t, 60); fx(t.dimension, "orb", V.up(t.location, 2.2), C.white, 0.6, 2.5); } });
    } }))(SIG.strike("neckchop", "Neck Chop", { say: "§b§lGood night.", color: C.silver, behind: true, hits: 1, dmg: 30, cd: 300, cost: 120, poses: [19] })),
    { id: "barrier", label: "Angelic Barrier", cd: 600, cost: 200, min: 0, max: 60, weight: 4,
      run(e, s, t) {  // a clear sphere of light: blows and blasts ripple off it
        busy(s, 8); announce(e, "§b§lA barrier.");
        s.barrierUntil = now() + 120;
        every(6, 20, () => { if (e.isValid && now() < s.barrierUntil) sphereFx(e.dimension, V.up(e.location, 1), 2.6, C.bigBang, 22, 0.3, "orb", 0.35); });
        sound(e.dimension, "beacon.power", e.location, 0.8, 1.6);
      } },
    { id: "lighttravel", label: "Light Travel", cd: 360, cost: 120, min: 6, max: 60, weight: 3,
      run(e, s, t) {  // a pillar of white light into the sky; a streak of light comes down where he reappears
        busy(s, 14); setPose(e, 23);
        const dim = e.dimension;
        for (let y = 0; y < 14; y++) fx(dim, "streak", V.up(e.location, y), C.white, 1.1, 0.4, { count: 3, speed: 6 });
        sound(dim, "mob.endermen.portal", e.location, 0.8, 1.6);
        later(6, () => {
          if (!e.isValid || !alive(t)) return;
          teleportNear(e, t, true, 2.5);
          for (let y = 14; y > 0; y--) fx(dim, "streak", V.up(e.location, y), C.bigBang, 1.1, 0.4, { count: 3, speed: 6 });
          fx(dim, "flash", V.up(e.location, 1), C.white, 3, 0.2);
          setPose(e, 0);
        });
      } },
    SIG.ball("pearl", "Finger-Flick Ki", { say: "§b§l*flick*", color: C.bigBang, count: 1, size: 0.3, dmg: 30, speed: 3, radius: 5, charge: 3, cd: 120, cost: 50 }),
    { id: "restore", label: "Restoration", cd: 900, cost: 200, min: 0, max: 60, weight: 8, cond: (e, s, c) => c.hp < 0.5,
      run(e, s) {  // the staff's orb glows: a soft cyan wave mends Whis and the ground under everyone's feet
        busy(s, 10); setPose(e, 23); announce(e, "§b§lRestoration. §7— everything as it was");
        const h = health(e); if (h) try { h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + h.effectiveMax * 0.15)); } catch (err) { /* ignore */ }
        every(2, 6, (i) => ring(e.dimension, V.up(e.location, 0.2), 1.5 + i * 1.3, C.bigBang, 36, 0.45));
        fx(e.dimension, "aura", e.location, C.bigBang, 1.2, 0.8, { count: 24, speed: 2 });
        healArenaSoon(1);
        later(10, () => { if (e.isValid) setPose(e, 0); });
      } },
  ],
};

// ==================================================================================
// 1.22: twenty-four new fighters — two more for every anime, and the remaining Hashira of the Demon Slayer Corps.
// ==================================================================================
const N22 = {
  water: C.kameBlue, mist: { red: 0.85, green: 0.92, blue: 0.95 }, wind: { red: 0.6, green: 1, blue: 0.7 },
  stone: { red: 0.72, green: 0.62, blue: 0.48 }, love: { red: 1, green: 0.55, blue: 0.75 }, serpent: { red: 0.65, green: 0.45, blue: 0.85 },
  insect: { red: 0.8, green: 0.6, blue: 1 }, sound: { red: 1, green: 0.8, blue: 0.3 }, decay: { red: 0.55, green: 0.5, blue: 0.45 },
  cero: { red: 0.3, green: 0.95, blue: 0.55 }, bomb: { red: 1, green: 0.5, blue: 0.15 }, conq: { red: 0.85, green: 0.1, blue: 0.15 },
};
// a breathing-style form: dash in with the blade, the coloured trail of the style behind every cut
const breath = (id, label, col, o) => SIG.strike(id, label, { color: col, blade: true, hits: o.hits ?? 1, dmg: o.dmg, cd: o.cd ?? 160, cost: o.cost ?? 80,
  poses: o.poses ?? [POSE.CUT, POSE.RISING], launch: o.launch, behind: o.behind, finisher: o.finisher, cond: o.cond, say: o.say, weight: o.weight });
const whipLashAbility = (id, label, col, dmg) => ({ id, label, cd: 160, cost: 70, min: 0, max: 10, weight: 6,
  run(e, s, t) {  // her thin, flexible sword whips out like a lash
    busy(s, 14); setPose(e, POSE.SWEEP); announce(e, "§d§lLove Breathing: Cat-Legged Winds of Love");
    every(3, 4, () => { if (e.isValid && alive(t)) whipLash(e, t, col, dmg / 4 * powerOf(e) / 100, { bend: 2.0 }); });
    later(14, () => { if (e.isValid) setPose(e, 0); });
  } });
const deadCalm = (id, label, say, cond) => ({ id, label, cd: 420, cost: 120, min: 0, max: 6, weight: 6, cond,
  run(e, s) {  // a perfectly still stance: every blow that comes inside the reach of his sword is cut down
    busy(s, 20); setPose(e, 0); announce(e, say);
    s.calmUntil = now() + 60;
    every(4, 15, (i) => { if (e.isValid) ring(e.dimension, V.up(e.location, 0.1), 2.4, N22.water, 24, 0.3); });
  } });

// ---------------------------------------------------------------- Demon Slayer: the Hashira
const GIYU = {
  name: "Giyu", color: "§9", energy: 900, regen: 18, energyName: "§9BREATH", dodge: () => 0.16,
  forms: [{ label: "Water Hashira", power: 60 }, { label: "Demon Slayer Mark", power: 70, aura: N22.water }],
  thresholds: [0.45], transformCd: 120, formSound: [null, "random.splash"],
  abilities: [
    breath("surface", "First Form: Water Surface Slash", N22.water, { say: "§9§lWater Breathing, First Form: Water Surface Slash", dmg: 16, launch: 1.1, poses: [POSE.SWEEP] }),
    breath("tide", "Fourth Form: Striking Tide", N22.water, { say: "§9§lFourth Form: Striking Tide", hits: 4, dmg: 6, finisher: 12, poses: [POSE.CUT, POSE.RISING, POSE.CUT, POSE.CLEAVE] }),
    SIG.wave("whirlpool", "Sixth Form: Whirlpool", { say: "§9§lSixth Form: Whirlpool", color: N22.water, radius: 5.5, dmg: 18, cd: 240, pose: 24 }),
    SIG.slash("waterwheel", "Second Form: Water Wheel", { say: "§9§lSecond Form: Water Wheel", color: N22.water, count: 1, dmg: 18, size: 2.2, cd: 200, poses: [POSE.VSPIN] }),
    deadCalm("deadcalm", "Eleventh Form: Dead Calm", "§9§lEleventh Form: Dead Calm. §7— the water is still"),
  ],
};
const SHINOBU = {
  name: "Shinobu", color: "§d", energy: 900, regen: 20, energyName: "§dPOISON", dodge: () => 0.24,
  forms: [{ label: "Insect Hashira", power: 50 }, { label: "Wisteria Poison", power: 56, aura: N22.insect }],
  thresholds: [0.4], transformCd: 140, formSound: [null, "mob.bat.takeoff"],
  abilities: [
    { id: "beesting", label: "Dance of the Bee Sting: True Flutter", cd: 150, cost: 70, min: 0, max: 14, weight: 8,
      run(e, s, t) {  // one blinding thrust of her stinger sword — and the wisteria poison keeps working
        busy(s, 10); announce(e, "§d§lInsect Breathing, Butterfly Dance: Caprice... §5§lBee Sting!");
        if (!teleportNear(e, t, false, 1.4) || !alive(t)) return;
        setPose(e, POSE.THRUST); deal(e, t, 12 * powerOf(e) / 100); fx(e.dimension, "flash", aim(t), N22.insect, 1.6, 0.15);
        every(15, 5, () => { if (alive(t)) { deal(e, t, 3 * powerOf(e) / 100, true); fx(t.dimension, "aura", t.location, N22.insect, 0.8, 0.5, { count: 6, speed: 0.5 }); } });
        later(8, () => { if (e.isValid) setPose(e, 0); });
      } },
    breath("centipede", "Dance of the Centipede: Hundred-Legged Zigzag", N22.insect, { say: "§d§lDance of the Centipede!", hits: 6, dmg: 4, finisher: 10, poses: [POSE.CUT, POSE.RISING, POSE.CUT, POSE.RISING, POSE.CUT, POSE.THRUST] }),
    breath("dragonfly", "Dance of the Dragonfly: Compound Eye Hexagon", N22.insect, { say: "§d§lCompound Eye Hexagon", hits: 6, dmg: 5, cd: 260, cost: 120, cond: G(1), poses: [POSE.THRUST, POSE.CUT, POSE.THRUST, POSE.RISING, POSE.THRUST, POSE.SWEEP] }),
    breath("caprice", "Butterfly Dance: Caprice", N22.insect, { say: "§d§lButterfly Dance: Caprice", dmg: 10, behind: true, poses: [POSE.THRUST] }),
  ],
};
const TENGEN = {
  name: "Tengen", color: "§6", energy: 950, regen: 20, energyName: "§6SOUND", dodge: () => 0.15,
  forms: [{ label: "Sound Hashira", power: 58 }, { label: "Musical Score", power: 66, aura: N22.sound }],
  thresholds: [0.5], transformCd: 120, formSound: [null, "note.bell"],
  abilities: [
    { id: "roar", label: "First Form: Roar", cd: 160, cost: 80, min: 0, max: 10, weight: 7,
      run(e, s, t) {  // the dual cleavers come down and the gunpowder in his blades explodes on impact
        busy(s, 12); announce(e, "§6§lSound Breathing, First Form: Roar!");
        if (!teleportNear(e, t, false, 1.6) || !alive(t)) return;
        setPose(e, POSE.CLEAVE);
        later(3, () => { if (alive(t)) explosion(e, aim(t), { radius: 3, dmg: 18 * powerOf(e) / 100, color: N22.sound, knock: 2 }); });
        later(10, () => { if (e.isValid) setPose(e, 0); });
      } },
    SIG.rush("resounding", "Fourth Form: Constant Resounding Slashes", { say: "§6§lConstant Resounding Slashes!", color: N22.sound, hits: 6, dmg: 5, finisher: 16, poses: [19, 28, POSE.CLEAVE, 28, 19, POSE.CLEAVE] }),
    SIG.ball("bombs", "Gunpowder Bombs", { say: "§6§lFlashy!", color: N22.bomb, count: 5, size: 0.5, dmg: 6, spread: 4, speed: 1.6, radius: 2.4, cd: 200, cost: 90 }),
    { id: "score", label: "Musical Score", cd: 400, cost: 150, min: 0, max: 20, weight: 5, cond: G(1),
      run(e, s) {  // he has decoded the rhythm of the enemy's attacks: for a while he reads every blow
        busy(s, 8); announce(e, "§6§lThe Musical Score is complete.");
        s.calmUntil = now() + 50;
        every(4, 12, () => { if (e.isValid) fx(e.dimension, "orb", V.up(e.location, 2.4), N22.sound, 0.4, 0.5); });
      } },
  ],
};
const MITSURI = {
  name: "Mitsuri", color: "§d", energy: 950, regen: 20, energyName: "§dLOVE", dodge: () => 0.2,
  forms: [{ label: "Love Hashira", power: 58 }, { label: "Demon Slayer Mark", power: 68, aura: N22.love }],
  thresholds: [0.45], transformCd: 120, formSound: [null, "random.levelup"],
  abilities: [
    SIG.slash("catlove", "Fifth Form: Swaying Love — Wildclaw", { say: "§d§lLove Breathing: Swaying Love, Wildclaw!", color: N22.love, count: 4, dmg: 7, size: 1.4, cd: 180, poses: [POSE.CUT, POSE.RISING, POSE.SWEEP, POSE.CUT] }),
    breath("firstlove", "First Form: Shivers of First Love", N22.love, { say: "§d§lShivers of First Love!", hits: 5, dmg: 5, finisher: 12, poses: [POSE.CUT, POSE.RISING, POSE.CUT, POSE.RISING, POSE.SWEEP] }),
    SIG.wave("lovepangs", "Second Form: Love Pangs", { say: "§d§lLove Pangs!", color: N22.love, radius: 6, dmg: 16, cd: 240, pose: 24 }),
    whipLashAbility("whipsword", "Her Whip-Thin Sword", N22.love, 14),
  ],
};
const MUICHIRO = {
  name: "Muichiro", color: "§b", energy: 900, regen: 20, energyName: "§bMIST", dodge: () => 0.22,
  forms: [{ label: "Mist Hashira", power: 62 }, { label: "Demon Slayer Mark", power: 72, aura: N22.mist }],
  thresholds: [0.45], transformCd: 120, formSound: [null, "random.fizz"],
  abilities: [
    { id: "obscuring", label: "Seventh Form: Obscuring Clouds", cd: 260, cost: 120, min: 0, max: 16, weight: 8,
      run(e, s, t) {  // the form only he created: he vanishes into a mist and cuts from where he isn't
        busy(s, 16); announce(e, "§b§lMist Breathing, Seventh Form: Obscuring Clouds");
        smoke(e.dimension, e.location, N22.mist, 1.6, 1.4, 30 * fxLevel(), 0.6, 1.4, 1.0);
        every(4, 3, (i) => { if (alive(t) && teleportNear(e, t, true, 1.4)) { setPose(e, [POSE.CUT, POSE.RISING, POSE.SWEEP][i]); deal(e, t, 8 * powerOf(e) / 100); swingArc(e, t, "slash", N22.mist); } });
        later(16, () => { if (e.isValid) setPose(e, 0); });
      } },
    SIG.slash("seaclouds", "Fourth Form: Shifting Flow Slash", { say: "§b§lShifting Flow Slash", color: N22.mist, count: 3, dmg: 7, size: 1.4, cd: 180, poses: [POSE.SWEEP, POSE.CUT, POSE.RISING] }),
    breath("lingering", "Second Form: Eight-Layered Mist", N22.mist, { say: "§b§lEight-Layered Mist", hits: 8, dmg: 3, finisher: 10, poses: [POSE.CUT, POSE.RISING, POSE.CUT, POSE.RISING, POSE.SWEEP, POSE.CUT, POSE.RISING, POSE.CLEAVE] }),
    breath("distant", "First Form: Low Clouds, Distant Haze", N22.mist, { say: "§b§lLow Clouds, Distant Haze", dmg: 15, launch: 1.2, poses: [POSE.THRUST] }),
  ],
};
const GYOMEI = {
  name: "Gyomei", color: "§7", energy: 1100, regen: 22, energyName: "§7STONE", dodge: () => 0.06,
  forms: [{ label: "Stone Hashira", power: 76 }, { label: "Demon Slayer Mark", power: 86, aura: N22.stone }],
  thresholds: [0.45], transformCd: 120, formSound: [null, "dig.stone"],
  abilities: [
    SIG.ball("serpentinite", "First Form: Serpentinite Bipolar", { say: "§7§lStone Breathing, First Form: Serpentinite Bipolar", color: N22.stone, count: 2, size: 1.3, dmg: 18, speed: 1.4, radius: 3, carve: 1, cd: 200, cost: 100 }),
    SIG.rush("volcanic", "Fourth Form: Volcanic Rock, Rapid Conquest", { say: "§7§lVolcanic Rock, Rapid Conquest!", color: N22.stone, hits: 6, dmg: 6, finisher: 20, poses: [POSE.CLEAVE, POSE.RISING, POSE.CLEAVE, POSE.SWEEP, POSE.RISING, POSE.CLEAVE] }),
    SIG.drop("arcs", "Fifth Form: Arcs of Justice", { say: "§7§lFifth Form: Arcs of Justice", color: N22.stone, size: 2.2, radius: 5, dmg: 70, grow: 0.1, cd: 500, cost: 260, cond: G(1) }),
    SIG.wave("skin", "Second Form: Upper Smash", { say: "§7§lUpper Smash", color: N22.stone, radius: 5, dmg: 18, cd: 220, pose: POSE.CLEAVE }),
  ],
};
const OBANAI = {
  name: "Obanai", color: "§5", energy: 900, regen: 20, energyName: "§5SERPENT", dodge: () => 0.2,
  forms: [{ label: "Serpent Hashira", power: 58 }, { label: "Demon Slayer Mark", power: 68, aura: N22.serpent }],
  thresholds: [0.45], transformCd: 120, formSound: [null, "mob.cat.hiss"],
  abilities: [
    breath("winding", "First Form: Winding Serpent Slash", N22.serpent, { say: "§5§lSerpent Breathing, First Form: Winding Serpent Slash", dmg: 15, behind: true, poses: [POSE.SWEEP] }),
    SIG.slash("twinhead", "Fifth Form: Slithering Serpent", { say: "§5§lSlithering Serpent", color: N22.serpent, count: 2, dmg: 9, size: 1.6, cd: 180, poses: [POSE.CUT, POSE.RISING] }),
    breath("coil", "Fourth Form: Twin-Headed Reptile", N22.serpent, { say: "§5§lTwin-Headed Reptile", hits: 4, dmg: 6, finisher: 12, poses: [POSE.CUT, POSE.RISING, POSE.SWEEP, POSE.THRUST] }),
    breath("venom", "Second Form: Venom Fangs of the Narrow Head", N22.serpent, { say: "§5§lVenom Fangs of the Narrow Head", hits: 2, dmg: 10, cd: 220, cond: G(1), poses: [POSE.THRUST, POSE.RISING] }),
  ],
};
const SANEMI = {
  name: "Sanemi", color: "§a", energy: 950, regen: 20, energyName: "§aWIND", dodge: () => 0.15,
  forms: [{ label: "Wind Hashira", power: 64 }, { label: "Demon Slayer Mark", power: 74, aura: N22.wind }],
  thresholds: [0.45], transformCd: 120, formSound: [null, "mob.enderdragon.flap"],
  abilities: [
    SIG.wave("dustwhirl", "First Form: Dust Whirlwind Cutter", { say: "§a§lWind Breathing, First Form: Dust Whirlwind Cutter!", color: N22.wind, radius: 5.5, dmg: 18, cd: 200, pose: 24 }),
    SIG.slash("gale", "Third Form: Clean Storm Wind Tree", { say: "§a§lClean Storm Wind Tree!", color: N22.wind, count: 3, dmg: 8, size: 1.6, cd: 180, poses: [POSE.RISING, POSE.CUT, POSE.SWEEP] }),
    SIG.rush("blackwind", "Seventh Form: Gale, Sudden Gusts", { say: "§a§lGale, Sudden Gusts!", color: N22.wind, hits: 6, dmg: 5, finisher: 18, poses: [POSE.CUT, POSE.RISING, POSE.SWEEP, POSE.CUT, POSE.RISING, POSE.CLEAVE] }),
    breath("idaten", "Ninth Form: Idaten Typhoon", N22.wind, { say: "§a§lNinth Form: Idaten Typhoon!", dmg: 30, launch: 1.6, cd: 300, cost: 150, cond: G(1), poses: [POSE.CLEAVE] }),
  ],
};

// ---------------------------------------------------------------- Dragon Ball
const PICCOLO = {
  name: "Piccolo", color: "§a", energy: 1100, regen: 20, energyName: "§bKI", dodge: () => 0.12,
  forms: [{ label: "Weighted Cape", power: 150 }, { label: "Cape Off", power: 220 }, { label: "Orange Piccolo", power: 600, aura: C.fire }],
  thresholds: [0.85, 0.45], transformCd: 120, formSound: [null, "random.anvil_land", "mob.enderdragon.growl"],
  abilities: [
    ((b) => ({ ...b, run(e, s, t) {  // the Makankosappo: a thin beam with a spiral of ki coiling round it
      b.run(e, s, t);
      later(16, () => {
        if (!e.isValid || !alive(t)) return;
        const from = V.up(e.location, 1.4), d = V.norm(V.sub(aim(t), from)), side = sideOf(d), up = { x: 0, y: 1, z: 0 };
        for (let k = 0; k < 40 * fxLevel(); k++) { const a = k * 0.7; fx(e.dimension, "orb", V.add(V.add(from, V.mul(d, k * 0.9)), V.add(V.mul(side, Math.cos(a) * 0.9), V.mul(up, Math.sin(a) * 0.9))), C.kiYellow, 0.5, 0.4); }
      });
    } }))(SIG.beam("sbc", "Special Beam Cannon", { say: "§e§lSpecial Beam Cannon! §7— Makankosappo", color: C.kiYellow, dmg: 70, width: 0.6, length: 48, charge: 16, cd: 320, cost: 200, pose: 25, fire: POSE.FINGER })),
    SIG.ball("hellzone", "Hellzone Grenade", { say: "§a§lHellzone Grenade!", color: C.kiYellow, count: 10, size: 0.6, dmg: 6, spread: 6, homing: true, speed: 1.4, cd: 280, cost: 160, charge: 6 }),
    SIG.ball("lightgrenade", "Light Grenade", { say: "§a§lLight Grenade!", color: C.ofa, count: 1, size: 1.6, dmg: 34, speed: 1.4, radius: 3.5, cd: 240, cost: 140, charge: 8 }),
    SIG.strike("giantfist", "Giant Fist", { say: "§6§lHe stretches into a giant!", color: C.fire, blast: true, hits: 1, dmg: 40, launch: 1.6, cd: 260, cost: 140, poses: [16], cond: G(2) }),
    regenAbility("Regeneration", "§a§lA Namekian regrows what he loses", 0.12, null, 700),
  ],
};
const CELL = {
  name: "Cell", color: "§a", energy: 1300, regen: 24, energyName: "§bKI", dodge: () => 0.12,
  forms: [{ label: "Perfect Cell", power: 250 }, { label: "Super Perfect Cell", power: 290, aura: C.gold }],
  thresholds: [0.4], transformCd: 160, formSound: [null, "beacon.power"],
  abilities: [
    SIG.beam("cellkame", "Kamehameha", { say: "§b§lKa... me... ha... me... HA!", color: C.kameBlue, dmg: 60, width: 1.8, charge: 14, cd: 280, cost: 180 }),
    SIG.beam("solarkame", "Solar Kamehameha", { say: "§b§lSOLAR KAMEHAMEHA! §7— it could wipe out the solar system", color: C.kameBlue, aura: C.gold, dmg: 110, width: 2.8, charge: 18, cd: 600, cost: 400, cond: G(1), carve: 2 }),
    SIG.wave("barrier", "Perfect Barrier", { say: "§a§lPerfect Barrier", color: C.ofa, radius: 6, dmg: 22, cd: 260 }),
    SIG.ball("cellbeam", "Death Beam Barrage", { say: "§a§lYou can't escape", color: C.death, count: 5, size: 0.4, dmg: 8, spread: 3, speed: 2.6, cd: 160, cost: 80, charge: 4, pose: POSE.FINGER }),
    regenAbility("Namekian Regeneration", "§a§lHe regenerates from a single cell", 0.15, null, 700),
  ],
};

// ---------------------------------------------------------------- Jujutsu Kaisen
const TOJI = {
  name: "Toji", color: "§8", energy: 900, regen: 18, energyName: "§7BODY", dodge: () => 0.26,  // Heavenly Restriction: no cursed energy at all
  forms: [{ label: "Sorcerer Killer", power: 100 }, { label: "Resurrected", power: 108, aura: C.black }],
  thresholds: [0.4], transformCd: 140, formSound: [null, "mob.wither.ambient"],
  abilities: [
    { id: "invspear", label: "Inverted Spear of Heaven", cd: 220, cost: 100, min: 0, max: 10, weight: 8,
      run(e, s, t) {  // the cursed tool that cancels any technique it touches: Infinity breaks
        busy(s, 10); announce(e, "§7§lInverted Spear of Heaven");
        if (!teleportNear(e, t, false, 1.4) || !alive(t)) return;
        setPose(e, POSE.THRUST);
        try { if (t.hasTag("ab_infinity")) t.removeTag("ab_infinity"); } catch (err) { /* ignore */ }
        const ts = state(t); ts.infinityBrokenUntil = now() + 100;
        deal(e, t, 20 * powerOf(e) / 100, true); fx(e.dimension, "flash", aim(t), C.silver, 2, 0.15);
        later(8, () => { if (e.isValid) setPose(e, 0); });
      } },
    SIG.strike("playfulcloud", "Playful Cloud", { say: "§7§lPlayful Cloud §7— three-section staff", color: C.silver, hits: 5, dmg: 6, finisher: 14, poses: [POSE.SWEEP, POSE.CUT, POSE.RISING, POSE.SWEEP, POSE.CLEAVE] }),
    SIG.strike("splitsoul", "Split Soul Katana", { say: "§7§lSplit Soul Katana — it cuts the soul", color: C.white, blade: true, hits: 1, dmg: 22, launch: 1.2, cd: 220, cost: 110, poses: [POSE.SWEEP] }),
    SIG.rush("killer", "Heavenly Restriction", { say: "§7§l...", color: C.silver, hits: 6, dmg: 5, finisher: 16, poses: [5, POSE.CUT, 6, POSE.THRUST, POSE.RISING, POSE.CLEAVE] }),
  ],
};
const MAHITO = {
  name: "Mahito", color: "§7", energy: 1100, regen: 22, energyName: "§bCE", dodge: () => 0.14,
  forms: [{ label: "Cursed Spirit", power: 85 }, { label: "Instant Spirit Body of Distorted Killing", power: 105, aura: C.ce }],
  thresholds: [0.4], transformCd: 140, formSound: [null, "mob.zombie.unfect"],
  abilities: [
    { id: "idletrans", label: "Idle Transfiguration", cd: 220, cost: 110, min: 0, max: 8, weight: 8,
      run(e, s, t) {  // one touch on the soul and the body is reshaped
        busy(s, 12); announce(e, "§7§lIdle Transfiguration");
        if (!teleportNear(e, t, false, 1.3) || !alive(t)) return;
        setPose(e, 4);
        later(3, () => { if (!alive(t)) return; deal(e, t, 22 * powerOf(e) / 100, true); slow(t, 40, 2);
          for (let k = 0; k < 6; k++) fx(t.dimension, "orb", V.add(aim(t), { x: (Math.random() - 0.5) * 1.4, y: (Math.random() - 0.5) * 1.4, z: (Math.random() - 0.5) * 1.4 }), C.ce, 0.5, 0.6); });
        later(10, () => { if (e.isValid) setPose(e, 0); });
      } },
    SIG.ball("isomer", "Polymorphic Soul Isomer", { say: "§7§lPolymorphic Soul Isomer", color: C.ce, count: 4, size: 0.9, dmg: 10, homing: true, speed: 1.2, cd: 240, cost: 130 }),
    SIG.wave("bodyrepel", "Body Repel", { say: "§7§lBody Repel §7— spikes burst out of him", color: C.ce, radius: 5, dmg: 16, cd: 200 }),
    SIG.strike("distorted", "Distorted Killing", { say: "§7§lI am a curse born of humanity", color: C.ce, blast: true, hits: 3, dmg: 10, cd: 260, cost: 130, cond: G(1) }),
    regenAbility("Reshape His Own Soul", "§7§lHe reshapes his own soul", 0.1, null, 700),
  ],
};

// ---------------------------------------------------------------- One Piece
const KAIDO = {
  name: "Kaido", color: "§5", energy: 1400, regen: 24, energyName: "§4HAKI", dodge: () => 0.04,
  forms: [{ label: "Strongest Creature", power: 140 }, { label: "Hybrid Form", power: 160, aura: C.haki }],
  thresholds: [0.5], transformCd: 140, formSound: [null, "mob.enderdragon.growl"],
  abilities: [
    SIG.strike("bagua", "Thunder Bagua", { say: "§5§lThunder Bagua!", color: C.haki, blast: true, hits: 1, dmg: 46, launch: 2.0, cd: 240, cost: 140, poses: [POSE.LEAP_CLEAVE] }),
    SIG.beam("blastbreath", "Blast Breath", { say: "§6§lBlast Breath! §7— fire from the dragon's mouth", color: C.fire, dmg: 60, width: 2.2, charge: 12, cd: 300, cost: 180, carve: 2, pose: POSE.FIRE_BREATH, fire: POSE.FIRE_BREATH }),
    { id: "dragon", label: "Azure Dragon", cd: 600, cost: 300, min: 0, max: 40, weight: 6,
      run(e, s, t) {  // he becomes the great azure dragon: it coils above the field and breathes down fire
        busy(s, 20); setPose(e, 22); announce(e, "§9§lThe Azure Dragon!");
        const dragon = summonCreature(e, CR.dragon, t, { behind: 4, life: 70 });
        for (const k of [16, 32, 48]) later(k, () => {
          if (!alive(t) || !dragon?.isValid) return;
          const mouth = V.up(dragon.location, 34 * 2.4 / 16);  // its jaws (model y 34 at its size)
          projectile(e, mouth, V.norm(V.sub(aim(t), mouth)), { speed: 1.4, maxDist: 40, radius: 1.8, size: 1.8, color: C.fire, trail: true,
            explode: { radius: 3.5, dmg: 24 * powerOf(e) / 100, color: C.fire, knock: 2, carve: 1 } });
        });
      } },
    SIG.wave("conqkaido", "Conqueror's Haki", { say: "§4§lConqueror's Haki", color: C.haki, radius: 7, dmg: 16, cd: 300, cond: G(1) }),
    SIG.rush("raimei", "Raimei Hakke", { say: "§5§lRaimei Hakke!", color: C.haki, hits: 5, dmg: 8, finisher: 26, cond: G(1) }),
  ],
};
const SHANKS = {
  name: "Shanks", color: "§c", energy: 1300, regen: 24, energyName: "§4HAKI", dodge: () => 0.2,
  forms: [{ label: "Red-Haired Captain", power: 150 }, { label: "Conqueror's Haki", power: 168, aura: N22.conq }],
  thresholds: [0.5], transformCd: 140, formSound: [null, "mob.wither.ambient"],
  abilities: [
    { id: "kamusari", label: "Divine Departure", cd: 300, cost: 160, min: 0, max: 18, weight: 8,
      run(e, s, t) {  // Kamusari: one stroke of Gryphon coated in Conqueror's haki — black-red lightning, no contact
        busy(s, 16); announce(e, "§4§lDivine Departure! §7— Kamusari");
        if (!alive(t)) return;
        setPose(e, POSE.BIG_SLASH);
        flyingSlash(e, t, { color: N22.conq, dmg: 44 * powerOf(e) / 100, range: 18, roll: 20, size: 3 });
        every(2, 5, () => { if (alive(t)) fx(t.dimension, "streak", aim(t), C.black, 1.2, 0.3, { count: 6, speed: 5 }); });
        later(12, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "shankshaki", label: "Conqueror's Haki", cd: 420, cost: 160, min: 0, max: 30, weight: 6, run(e, s) { conqueror(e, s); } },
    breath("gryphon", "Gryphon", N22.conq, { say: "§c§lGryphon", hits: 3, dmg: 9, finisher: 14, poses: [POSE.CUT, POSE.RISING, POSE.SWEEP] }),
    SIG.strike("hakipunch", "Armament Haki", { say: "§c§l...", color: C.haki, blast: true, hits: 1, dmg: 22, launch: 1.2, cd: 160, cost: 80, poses: [POSE.HAYMAKER] }),
  ],
};

// ---------------------------------------------------------------- Naruto
const PAIN = {
  name: "Pain", color: "§5", energy: 1300, regen: 22, energyName: "§5CHAKRA", dodge: () => 0.12,
  forms: [{ label: "Deva Path", power: 86 }, { label: "Six Paths of Pain", power: 97, aura: C.purple }],
  thresholds: [0.45], transformCd: 140, formSound: [null, "mob.wither.ambient"],
  abilities: [
    { id: "shinra", label: "Shinra Tensei", cd: 260, cost: 140, min: 0, max: 8, weight: 8,
      run(e, s) {  // Almighty Push: everything round him is blown away
        busy(s, 12); setPose(e, POSE.SHINRA); announce(e, "§5§lShinra Tensei.");
        const dim = e.dimension;
        fx(dim, "shock", e.location, C.white, 14, 0.5); ring(dim, V.up(e.location, 0.4), 7, C.white, 40, 0.5);
        hitArea(e, V.up(e.location, 1), 7.5, 22 * powerOf(e) / 100, new Set(), { knock: 4.5, lift: 0.5 });
        shake(dim, e.location, 0.5, 0.5);
        later(10, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "bansho", label: "Bansho Ten'in", cd: 200, cost: 100, min: 6, max: 30, weight: 6,
      run(e, s, t) {  // Universal Pull: the enemy is dragged straight to him — onto a chakra rod
        busy(s, 12); setPose(e, 4); announce(e, "§5§lBansho Ten'in.");
        if (!alive(t)) return;
        const dir = V.norm(V.sub(t.location, e.location));
        try { t.tryTeleport(V.add(e.location, V.mul(dir, 1.6)), { checkForBlocks: true }); } catch (err) { /* ignore */ }
        later(2, () => { if (alive(t)) { deal(e, t, 16 * powerOf(e) / 100); bindTarget(t, 16); fx(t.dimension, "flash", aim(t), C.black, 1.6, 0.2); } });
        later(10, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "chibaku", label: "Chibaku Tensei", cd: 800, cost: 420, min: 0, max: 30, weight: 6, cond: G(1),
      run(e, s, t) {  // Planetary Devastation: a black sphere pulls the earth round the enemy into a moon
        busy(s, 30); setPose(e, 23); announce(e, "§5§lChibaku Tensei.");
        if (!alive(t)) return;
        const c = V.up(t.location, 3);
        bindTarget(t, 60);
        every(3, 18, (i) => { sphereFx(e.dimension, c, 4 - i * 0.12, N22.stone, 26, 0.6, "orb_solid", 0.5); if (alive(t)) try { t.teleport(V.up(c, -1)); } catch (err) { /* ignore */ } });
        later(56, () => { if (alive(t)) { deal(e, t, 90 * powerOf(e) / 100, true); explosion(e, c, { radius: 4, dmg: 0, color: N22.stone, knock: 1 }); } if (e.isValid) setPose(e, 0); });
      } },
    SIG.ball("rods", "Chakra Receivers", { say: "§5§lChakra rods", color: C.black, count: 4, size: 0.4, dmg: 8, spread: 3, speed: 2.4, cd: 160, cost: 70, charge: 4 }),
  ],
};
const MINATO = {
  name: "Minato", color: "§e", energy: 1100, regen: 22, energyName: "§6CHAKRA", dodge: () => 0.3,  // the Yellow Flash
  forms: [{ label: "Fourth Hokage", power: 120 }, { label: "Kurama Chakra Mode", power: 160, aura: C.gold }],
  thresholds: [0.5], transformCd: 120, formSound: [null, "beacon.power"],
  abilities: [
    { id: "raijin", label: "Flying Raijin", cd: 140, cost: 70, min: 0, max: 40, weight: 8,
      run(e, s, t) {  // a marked kunai thrown — and he is already there, behind you, Rasengan in hand
        busy(s, 10); announce(e, "§e§lFlying Thunder God Technique!");
        if (!alive(t)) return;
        fx(e.dimension, "flash", V.up(e.location, 1), C.kiYellow, 2, 0.15);
        later(2, () => {
          if (!alive(t) || !teleportNear(e, t, true, 1.3)) return;
          fx(e.dimension, "flash", V.up(e.location, 1), C.kiYellow, 2, 0.15);
          setPose(e, POSE.PALM); deal(e, t, 18 * powerOf(e) / 100); explosion(e, aim(t), { radius: 1.8, dmg: 0, color: C.blue, knock: 2 });
        });
        later(10, () => { if (e.isValid) setPose(e, 0); });
      } },
    rasenganAbility("minatorasen", "Rasengan", { say: "§b§lRasengan!", color: C.blue, size: 0.8, dmg: 30, radius: 1.8 }),
    SIG.ball("kunai", "Marked Kunai", { say: "§e§lKunai", color: C.silver, count: 3, size: 0.4, dmg: 6, spread: 4, speed: 2.6, cd: 120, cost: 40, charge: 2 }),
    SIG.ball("tbb", "Tailed Beast Bomb", { say: "§6§lTailed Beast Bomb!", color: C.black, count: 1, size: 2.2, dmg: 70, speed: 1.2, radius: 5, carve: 2, cd: 500, cost: 300, charge: 14, cond: G(1) }),
  ],
};

// ---------------------------------------------------------------- Bleach
const KENPACHI = {
  name: "Kenpachi", color: "§e", energy: 1200, regen: 22, energyName: "§eREIATSU", dodge: () => 0.04,
  forms: [{ label: "Eyepatch On", power: 88 }, { label: "Shikai: Nozarashi", power: 160, aura: C.gold }, { label: "Bankai", power: 210, aura: C.blood }],  // Soul Society: Bankai Ichigo (90) outlasted the eyepatched Kenpachi
  thresholds: [0.7, 0.35], transformCd: 120, formSound: [null, "mob.enderdragon.growl", "mob.wither.spawn"],
  abilities: [
    breath("kendo", "Kendo", C.gold, { say: "§e§lKendo. §7— both hands on the hilt", dmg: 30, launch: 1.6, cd: 260, cost: 140, poses: [POSE.CLEAVE] }),
    SIG.rush("berserk", "Berserk", { say: "§e§lMore! Let's have more fun!", color: C.gold, hits: 6, dmg: 6, finisher: 18, poses: [POSE.CUT, POSE.RISING, POSE.CLEAVE, POSE.SWEEP, POSE.CUT, POSE.CLEAVE] }),
    SIG.slash("nozarashi", "Nozarashi", { say: "§e§lDrink, Nozarashi", color: C.gold, count: 1, dmg: 28, size: 3, cd: 220, cost: 120, cond: G(1, 2), poses: [POSE.CLEAVE] }),
    breath("bankaiken", "Bankai Strike", C.blood, { say: "§4§l...", dmg: 40, launch: 2, hits: 2, cd: 300, cost: 160, cond: G(2), poses: [POSE.CLEAVE, POSE.RISING] }),
  ],
};
const ULQUIORRA = {
  name: "Ulquiorra", color: "§a", energy: 1300, regen: 22, energyName: "§aREIATSU", dodge: () => 0.18,
  forms: [{ label: "Espada No. 4", power: 100 }, { label: "Murcielago", power: 118, aura: N22.cero }, { label: "Segunda Etapa", power: 132, aura: C.black }],  // Vasto Lorde Ichigo (140) beat the Segunda Etapa
  thresholds: [0.7, 0.4], transformCd: 140, formSound: [null, "mob.bat.takeoff", "mob.wither.spawn"],
  abilities: [
    SIG.beam("cero", "Cero", { say: "§a§lCero.", color: N22.cero, dmg: 40, width: 1.2, charge: 6, cd: 180, cost: 100, pose: POSE.FINGER, fire: POSE.FINGER }),
    SIG.beam("oscuras", "Cero Oscuras", { say: "§2§lCero Oscuras.", color: C.black, dmg: 80, width: 2.2, charge: 12, cd: 360, cost: 220, cond: G(1, 2), pose: 4, carve: 2 }),
    SIG.drop("lanza", "Lanza del Relampago", { say: "§a§lLanza del Relampago.", color: N22.cero, size: 1.2, radius: 7, dmg: 110, grow: 0.06, cd: 600, cost: 360, cond: G(1, 2) }),
    SIG.strike("sonido", "Sonido", { say: "§a§l...", color: N22.cero, behind: true, hits: 2, dmg: 9, cd: 140, cost: 60, poses: [5, 6] }),
    regenAbility("High-Speed Regeneration", "§a§lHigh-speed regeneration", 0.12, G(1, 2), 700),
  ],
};

// ---------------------------------------------------------------- My Hero Academia
const ENDEAVOR = {
  name: "Endeavor", color: "§6", energy: 1200, regen: 22, energyName: "§6FLAME", dodge: () => 0.08,
  forms: [{ label: "Flame Hero", power: 95 }, { label: "Prominence Burn", power: 108, aura: C.fire }],
  thresholds: [0.45], transformCd: 140, formSound: [null, "mob.blaze.shoot"],
  abilities: [
    SIG.beam("prominence", "Prominence Burn", { say: "§6§lPROMINENCE BURN!", color: C.fire, dmg: 80, width: 2.4, charge: 14, cd: 420, cost: 260, cond: G(1), carve: 2, pose: 22, fire: POSE.BLAZE }),
    { id: "hellspider", label: "Hell Spider", cd: 200, cost: 100, min: 0, max: 16, weight: 6,
      run(e, s, t) {  // thin threads of flame from his fingertips, slicing down like a net
        busy(s, 12); setPose(e, 4); announce(e, "§6§lHell Spider!");
        if (!alive(t)) return;
        for (let k = 0; k < 5; k++) later(k, () => { if (e.isValid && alive(t)) beam(e, t, { color: C.fire, width: 0.18, length: 20, dmg: 5 * powerOf(e) / 100, ticks: 2, blast: 0.6 }); });
        later(10, () => { if (e.isValid) setPose(e, 0); });
      } },
    SIG.ball("hellflame", "Hellflame", { say: "§6§lHellflame", color: C.fire, count: 3, size: 1, dmg: 10, speed: 1.6, radius: 2.6, cd: 160, cost: 80 }),
    SIG.strike("jetburn", "Jet Burn", { say: "§6§lJet Burn!", color: C.fire, blast: true, hits: 1, dmg: 26, launch: 1.4, cd: 180, cost: 90, poses: [5] }),
    SIG.wave("flashfire", "Flashfire Fist", { say: "§6§lFlashfire Fist", color: C.fire, radius: 5, dmg: 18, cd: 220 }),
  ],
};
const SHIGARAKI = {
  name: "Shigaraki", color: "§7", energy: 1200, regen: 22, energyName: "§7DECAY", dodge: () => 0.14,
  forms: [{ label: "League of Villains", power: 100 }, { label: "Awakened Decay", power: 125, aura: N22.decay }],
  thresholds: [0.45], transformCd: 140, formSound: [null, "mob.wither.ambient"],
  abilities: [
    { id: "decay", label: "Decay", cd: 300, cost: 160, min: 0, max: 14, weight: 8,
      run(e, s, t) {  // all five fingers on the ground: the decay spreads through the earth in a widening wave
        busy(s, 20); setPose(e, POSE.GROUND); announce(e, "§7§lDecay.");
        const dim = e.dimension, c = e.location, hit = new Set();
        every(3, 8, (i) => {
          ring(dim, V.up(c, 0.1), 1.5 + i * 1.3, N22.decay, 30 + i * 4, 0.6);
          smoke(dim, V.add(c, { x: (Math.random() - 0.5) * i * 2, y: 0.2, z: (Math.random() - 0.5) * i * 2 }), N22.decay, 1.0, 0.8, 6 * fxLevel(), 0.7, 0.4, 0.4);
          hitArea(e, V.up(c, 0.6), 1.5 + i * 1.3, 4 * powerOf(e) / 100, hit, { knock: 0.2, lift: 0 });
          if (i % 3 === 2) hit.clear();
        });
        later(22, () => { if (e.isValid) setPose(e, 0); });
      } },
    SIG.strike("touch", "Five-Finger Touch", { say: "§7§l...", color: N22.decay, hits: 1, dmg: 20, cd: 180, cost: 90, poses: [POSE.PALM] }),
    SIG.ball("crumble", "Crumbling Debris", { say: "§7§lCrumbling debris", color: N22.decay, count: 5, size: 0.7, dmg: 6, spread: 4, speed: 1.6, cd: 160, cost: 70 }),
    SIG.rush("allforone", "All For One's Power", { say: "§7§lAll For One", color: C.black, hits: 5, dmg: 7, finisher: 20, cond: G(1) }),
  ],
};

// ---------------------------------------------------------------- Hunter x Hunter
const NETERO = {
  name: "Netero", color: "§e", energy: 1300, regen: 24, energyName: "§eNEN", dodge: () => 0.24,
  forms: [{ label: "Chairman", power: 100 }, { label: "100-Type Guanyin Bodhisattva", power: 120, aura: C.gold }],
  thresholds: [0.6], transformCd: 140, formSound: [null, "note.bell"],
  abilities: [
    { id: "guanyin", label: "100-Type Guanyin Bodhisattva", cd: 360, cost: 200, min: 0, max: 30, weight: 8,
      run(e, s, t) {  // a prayer faster than sound: the golden Bodhisattva rises behind him and its palms rain down
        busy(s, 24); setPose(e, POSE.PRAYER); announce(e, "§e§l100-Type Guanyin Bodhisattva");
        summonCreature(e, CR.guanyin, t, { behind: 4, life: 46 });
        every(3, 8, () => { if (!alive(t)) return false; deal(e, t, 7 * powerOf(e) / 100); fx(t.dimension, "flash", V.up(t.location, 1 + Math.random() * 2), C.gold, 2.4, 0.15); shake(t.dimension, t.location, 0.2, 0.2); });
        later(26, () => { if (e.isValid) setPose(e, 0); });
      } },
    SIG.beam("zerohand", "Zero Hand", { say: "§e§lZero Hand. §7— the 100th hand", color: C.gold, dmg: 100, width: 3, charge: 16, cd: 700, cost: 400, cond: G(1), carve: 2, pose: POSE.PRAYER, fire: POSE.PALM }),
    SIG.strike("first", "First Hand", { say: "§e§lFirst Hand", color: C.gold, blast: true, hits: 1, dmg: 24, launch: 1.4, cd: 160, cost: 70, poses: [POSE.PALM] }),
    SIG.rush("prayer", "Prayer", { say: "§e§l(he bows in prayer)", color: C.gold, hits: 6, dmg: 5, finisher: 14, poses: [POSE.PRAYER, POSE.PALM, POSE.PRAYER, POSE.PALM, POSE.PRAYER, POSE.PALM] }),
  ],
};

// Mahoraga, the Eight-Handled Sword Divergent Sila Divine General, fighting on its own (the shikigami's own model).
// It ADAPTS: hit it with the same technique again and again and its wheel turns, and that technique hurts it less
// every time (see the hurt handler, MAHO_ADAPT).
const MAHO_ADAPT = [1, 0.7, 0.45, 0.25, 0.1];  // damage taken from one technique after 0..4 turns of the wheel
const MAHO_HITS = 3;                            // hits by the same technique that turn the wheel once
const MAHORAGA_GEN = {
  name: "Mahoraga", color: "§f", energy: 1300, regen: 26, energyName: "§6WHEEL",
  dodge: () => 0.08,
  forms: [{ label: "Divine General", power: 92, aura: C.gold }],  // below Gojo, Sukuna and Final Yuji: they beat it
  thresholds: [], formSound: [null],
  abilities: [
    SIG.strike("extermination", "Sword of Extermination", { say: "§f§l(the Sword of Extermination comes down)", color: C.white, blade: true, hits: 2, dmg: 16, finisher: 28, cd: 150, cost: 70, weight: 7, poses: [POSE.CLEAVE, POSE.BIG_SLASH] }),
    SIG.slash("swordwave", "Severing Slash", { say: "§f§l(one swing of the blade splits the air)", color: C.white, count: 2, dmg: 18, size: 3.2, roll: 80, cd: 220, cost: 110, weight: 5, poses: [POSE.BIG_SLASH, 28] }),
    SIG.rush("barrage", "Divine General's Barrage", { say: "§f§l(a storm of crushing blows)", color: C.white, hits: 6, dmg: 7, finisher: 24, cd: 200, cost: 100, weight: 6, poses: [5, 6, 5, 6, 7, 9] }),
    { id: "wheelturn", label: "The Wheel Turns", cd: 600, cost: 150, min: 0, max: 60, weight: 8, cond: (e, s, c) => c.hp < 0.5,
      run(e, s) {  // it adapts to its own wounds: the wheel turns and the flesh closes
        busy(s, 14); setPose(e, 22); announce(e, "§6§l*clang* §7— the wheel turns: Mahoraga adapts to its wounds");
        mahoragaWheel(e);
        const h = health(e);
        if (h) h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + h.effectiveMax * 0.1));
        fx(e.dimension, "aura", e.location, C.gold, 1.6, 0.8, { count: 24, speed: 2 });
        later(12, () => { if (e.isValid) setPose(e, 0); });
      } },
  ],
};
const MERUEM = {
  name: "Meruem", color: "§2", energy: 1400, regen: 24, energyName: "§2AURA",
  // the King's speed; inside his En, or reading the fight like a gungi board, he slips nearly everything
  dodge: (e) => { const s = state(e); return now() < (s.enUntil ?? 0) || now() < (s.gungiUntil ?? 0) ? 0.55 : 0.3; },
  forms: [{ label: "The King", power: 140 }, { label: "Reborn", power: 170, aura: C.purple }],
  thresholds: [], transformCd: 140, formSound: [null, "mob.wither.spawn"],  // no plain power-up: he is reborn only by Absorbing the Royal Guards
  abilities: [
    { id: "tail", label: "Tail Strike", cd: 150, cost: 70, min: 0, max: 10, weight: 7,
      run(e, s, t) {  // the tail lashes faster than the eye can follow: a sweep that cuts, then the spike drives through
        busy(s, 20); announce(e, "§2§l...");
        if (!teleportNear(e, t, false, 2.2) || !alive(t)) return;
        const dim = e.dimension;
        face(e, aim(t)); setPose(e, 33);
        later(3, () => {
          if (!alive(t) || !e.isValid) return;
          const c = aim(t);
          const v = slashVfx(dim, c, V.norm(V.sub(c, V.up(e.location, 0.5))), C.purple, 2.4, 160); later(4, () => killVfx(v));
          deal(e, t, 12 * powerOf(e) / 100); burst(dim, c, C.purple, 16, 3, 0.4, 0.4);
        });
        later(10, () => {
          if (!alive(t) || !e.isValid) return;
          face(e, aim(t)); setPose(e, 9);
          const c = aim(t);
          deal(e, t, 20 * powerOf(e) / 100);
          fx(dim, "shock_v", c, C.purple, 3.2, 0.3); fx(dim, "flash", c, C.white, 2.2, 0.15); burst(dim, c, C.blood, 10, 2, 0.35, 0.5);
          sound(dim, "ab.whoosh", c, 1, 0.7);
          launch(e, t, 1.5);
        });
        later(18, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "kingspeed", label: "The King's Speed", cd: 200, cost: 110, min: 0, max: 22, weight: 6,
      run(e, s, t) {  // gone before the eye can follow: blows from every side, each from a new afterimage, the last with the tail
        const n = 7;
        busy(s, n * 3 + 12); announce(e, "§2§lYou are beneath me.");
        every(3, n, (i) => {
          if (!alive(t) || !e.isValid) return false;
          afterimage(e); teleportNear(e, t, i % 2 === 0, 1.3); face(e, aim(t));
          const last = i === n - 1, c = aim(t);
          setPose(e, last ? 33 : [5, 6, 7, 9][i % 4]);
          deal(e, t, (last ? 22 : 5) * powerOf(e) / 100);
          fx(t.dimension, "shock_v", c, C.purple, last ? 4.2 : 2.2, 0.25);
          burst(t.dimension, c, C.purple, last ? 24 : 10, last ? 4 : 2.5, 0.4, 0.4);
          if (last) { launch(e, t, 1.4); later(6, () => { if (e.isValid) setPose(e, 0); }); }
        });
      } },
    { id: "en", label: "En", cd: 420, cost: 120, min: 0, max: 14, weight: 5,
      run(e, s, t) {  // his aura spreads in a vast sphere: nothing inside escapes his senses — its pressure crushes, he slips every blow
        busy(s, 14); setPose(e, 22); announce(e, "§2§lEn §7— nothing within his aura escapes him");
        const dim = e.dimension;
        s.enUntil = now() + 220;
        for (let k = 0; k < 5; k++) later(k * 2, () => { if (e.isValid) ring(dim, V.up(e.location, 0.2 + k * 0.5), 3 + k * 2.4, C.purple, 40, 0.45); });
        sphereFx(dim, V.up(e.location, 1), 7, C.purple, 36, 0.6, "orb", 0.7);
        later(6, () => {
          if (!e.isValid) return;
          hitArea(e, V.up(e.location, 1), 12, 10 * powerOf(e) / 100, new Set(), { knock: 0.6, lift: 0.1 });
          if (alive(t) && V.dist(t.location, e.location) < 12) { slow(t, 50, 2); fx(dim, "shock", t.location, C.purple, 4, 0.4); }
        });
        every(20, 10, () => {  // the sphere stays: a faint pulse round him while it lasts
          if (!e.isValid || now() > s.enUntil) return false;
          ring(dim, V.up(e.location, 0.3), 6, C.purple, 24, 0.3);
        });
        later(14, () => { if (e.isValid) setPose(e, 0); });
      } },
    SIG.strike("enhance", "Aura Enhancement", { say: "§2§lOne blow. §7— his aura poured into a single strike", color: C.purple, blast: true, hits: 1, dmg: 34, launch: 2.0, cd: 220, cost: 120, poses: [5] }),
    { id: "synthesis", label: "Aura Synthesis", cd: 520, cost: 160, min: 0, max: 8, weight: 6,
      run(e, s, t) {  // he devours a nen user's aura and makes their power his own
        busy(s, 26); announce(e, "§2§lAura Synthesis §7— your power is mine now");
        if (!teleportNear(e, t, false, 1.2) || !alive(t)) return;
        const dim = e.dimension;
        setPose(e, 4); bindTarget(t, 20);
        every(3, 6, () => {
          if (!alive(t) || !e.isValid) return false;
          const from = aim(t), to = V.up(e.location, 1.3);
          for (let k = 0; k < 5; k++) fx(dim, "orb", V.add(from, V.mul(V.sub(to, from), Math.random())), C.purple, 0.5, 0.4);
          deal(e, t, 5 * powerOf(e) / 100, true);
          if (isFighter(t)) { const ts = state(t); ts.energy = Math.max(0, ts.energy - 40); }
          s.energy = Math.min(MERUEM.energy, s.energy + 40);
          const h = health(e);
          if (h) h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + h.effectiveMax * 0.012));
        });
        later(20, () => {
          if (!e.isValid) return;
          setPose(e, 0);
          s.ego = 0.12;  // the absorbed aura is his for a while: a little stronger
          fx(dim, "aura", e.location, C.purple, 1.4, 0.8, { count: 24 * fxLevel(), speed: 2 });
          later(300, () => { s.ego = 0; });
        });
      } },
    { id: "gungi", label: "Gungi Genius", cd: 480, cost: 60, min: 0, max: 40, weight: 4,
      run(e, s, t) {  // the mind that mastered gungi in days reads the fight like a board: every move foreseen, the opening found
        busy(s, 18); announce(e, "§2§lI can see every move you will make.");
        s.gungiUntil = now() + 240;
        if (!alive(t)) return;
        const dim = e.dimension;
        for (let gx = -2; gx <= 2; gx++) for (let gz = -2; gz <= 2; gz++) {  // a board of light under the foe
          if ((gx + gz) % 2 === 0) fx(dim, "orb", V.add(t.location, { x: gx * 0.8, y: 0.1, z: gz * 0.8 }), C.gold, 0.3, 0.8);
        }
        later(8, () => {
          if (!alive(t) || !e.isValid) return;
          afterimage(e); teleportNear(e, t, true, 1.3); face(e, aim(t)); setPose(e, 9);
          deal(e, t, 18 * powerOf(e) / 100); bindTarget(t, 12);
          fx(dim, "flash", aim(t), C.gold, 2.4, 0.15); burst(dim, aim(t), C.purple, 14, 3, 0.4, 0.4);
          later(6, () => { if (e.isValid) setPose(e, 0); });
        });
      } },
    { id: "absorb", label: "Absorbing the Royal Guards", cd: 1200, cost: 0, min: 0, max: 60, weight: 9,
      cond: (e, s, c) => formOf(e) === 0 && (c.hp < 0.6 || c.tPower > c.power * 1.02) && !s.cloneUntil && now() >= s.transformUntil,
      run(e, s) {  // Pouf and Youpi give themselves to him: he devours their cells and is reborn stronger
        busy(s, 34); setPose(e, 22); announce(e, "§5§lPouf... Youpi... §7— he devours his Royal Guards");
        const dim = e.dimension;
        every(2, 8, (i) => {  // the two guards' auras pour into him from either side: Pouf's pale violet, Youpi's red
          if (!e.isValid) return false;
          const c = V.up(e.location, 1.2), k = 1 - i / 8;
          for (const [sx, col] of [[1, C.death], [-1, C.red]]) {
            const p = V.add(c, { x: sx * 3 * k, y: 0.6 * k, z: 0 });
            fx(dim, "orb", p, col, 0.9, 0.4); burst(dim, p, col, 4, 1, 0.3, 0.3);
          }
        });
        later(16, () => {
          if (!e.isValid || formOf(e) !== 0) return;
          const h = health(e);
          if (h) h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + h.effectiveMax * 0.2));
          s.formSince = now();
          transform(e, s, 1, MERUEM.forms[1].label, C.purple, MERUEM.formSound[1]);
        });
      } },
    { id: "rageblast", label: "Rage Blast", cd: 600, cost: 380, min: 0, max: 42, weight: 6, cond: G(1),
      run(e, s, t) {  // Youpi's rage, now the King's own: his aura swells into a vast blast that tears through everything ahead
        busy(s, 40); face(e, aim(t)); setExpr(e, 1, 36); announce(e, "§4§lRage Blast!");
        const dim = e.dimension;
        every(2, 9, (i) => {
          if (!e.isValid) return false;
          smoke(dim, e.location, C.red, 1.2, 1.2, 8 * fxLevel(), 0.6, 0.5 + i * 0.1, 1.6);
          implode(dim, V.up(e.location, 1), C.red, 4, 8);
        });
        chargeOrb(e, t, 18, C.red, 0.4, 2.6, 2);
        later(18, () => {
          if (!e.isValid) return;
          explosion(e, V.up(e.location, 1), { radius: 5, dmg: 28 * powerOf(e) / 100, color: C.red, carve: 1, knock: 2.4 });
          beam(e, alive(t) ? t : e, { color: C.red, width: 3.6, length: 46, dmg: 95 * powerOf(e) / 100, carve: 2, blast: 6, ticks: 7 });
          later(16, () => { if (e.isValid) setPose(e, 0); });
        });
      } },
    { id: "beelzebub", label: "Beelzebub", cd: 520, cost: 200, min: 0, max: 30, weight: 5, cond: G(1),
      run(e, s, t) {  // Pouf's power, absorbed: he splits off copies of himself and a swarm of tiny winged clones whose scales
        // carry the Spiritual Message, reading and dulling the enemy's mind
        busy(s, 18); setPose(e, 27); announce(e, "§d§lBeelzebub §7— Pouf's power, now the King's");
        const dim = e.dimension;
        burst(dim, V.up(e.location, 1.2), C.death, 30, 3, 0.4, 0.8);
        later(6, () => { if (e.isValid) shadowClones(e, s, 2, 200); });
        every(2, 8, () => {
          if (!e.isValid) return false;
          const { pos } = handPos(e, alive(t) ? t : e);
          const p = V.add(pos, { x: (Math.random() - 0.5) * 1.6, y: Math.random(), z: (Math.random() - 0.5) * 1.6 });
          const tgt = alive(t) ? aim(t) : V.add(p, e.getViewDirection());
          projectile(e, p, V.norm(V.sub(tgt, p)), { speed: 1.1, maxDist: 34, radius: 1, size: 0.35, color: C.death, trail: true,
            homing: alive(t) ? t : undefined, homingStrength: 0.15, explode: { radius: 1.4, dmg: 5 * powerOf(e) / 100, color: C.death, knock: 0.3 } });
        });
        later(18, () => {
          if (alive(t)) { slow(t, 50, 2); fx(t.dimension, "aura", t.location, C.death, 1.0, 0.8, { count: 16 * fxLevel(), speed: 1 }); }
          if (e.isValid) setPose(e, 0);
        });
      } },
    regenAbility("Absorbed Power", "§2§lHis guards' cells knit his body back together", 0.12, G(1), 700),
  ],
};

// ---------------------------------------------------------------- Chainsaw Man
const AKI = {
  name: "Aki", color: "§9", energy: 900, regen: 18, energyName: "§9CONTRACT",
  dodge: (e) => [0.12, 0.34][formOf(e)] ?? 0.12,  // the Future Devil: he sees the next few seconds
  forms: [{ label: "Devil Hunter", power: 60 }, { label: "Future Devil", power: 75, aura: C.white }],
  thresholds: [0.5], transformCd: 140, formSound: [null, "mob.evocation_illager.prepare_attack"],
  abilities: [
    { id: "fox", label: "Fox Devil", cd: 300, cost: 140, min: 0, max: 24, weight: 8,
      run(e, s, t) {  // "Kon." A giant fox head bursts from the ground and bites
        busy(s, 14); setPose(e, 4); announce(e, "§9§lKon.");
        if (!alive(t)) return;
        summonCreature(e, CR.foxDevil, t, { at: V.add(t.location, V.mul(V.norm(V.sub(e.location, t.location)), 2)), life: 24, pose: 4, poseAt: 2 });  // "Kon." — it bites
        later(8, () => { if (alive(t)) { deal(e, t, 30 * powerOf(e) / 100); bindTarget(t, 12); shake(t.dimension, t.location, 0.4, 0.3); } });
        later(12, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "curse", label: "Curse Devil", cd: 700, cost: 300, min: 0, max: 8, weight: 6,
      run(e, s, t) {  // three stabs of the nail sword — and the Curse Devil crushes what it marked
        busy(s, 16); announce(e, "§5§lCurse Devil.");
        if (!teleportNear(e, t, false, 1.3) || !alive(t)) return;
        every(4, 3, (i) => { if (alive(t)) { setPose(e, [POSE.THRUST, POSE.CUT, POSE.THRUST][i]); deal(e, t, 6 * powerOf(e) / 100); fx(t.dimension, "flash", aim(t), C.purple, 1.4, 0.15); } });
        later(16, () => { if (alive(t)) { deal(e, t, 50 * powerOf(e) / 100, true); bindTarget(t, 20); fx(t.dimension, "shock", t.location, C.black, 8, 0.5); } if (e.isValid) setPose(e, 0); });
      } },
    breath("katana", "Katana", C.silver, { say: "§9§l...", hits: 2, dmg: 8, poses: [POSE.CUT, POSE.RISING] }),
    { id: "future", label: "Future Devil: Foresight", cd: 240, cost: 110, min: 0, max: 14, weight: 6, cond: G(1),
      run(e, s, t) {  // the right eye sees a few seconds ahead: he is already where the opening will be, and cuts
        busy(s, 16); announce(e, "§f§lThe future is the best. §7— he has already seen it");
        if (!alive(t)) return;
        fx(e.dimension, "flash", V.up(e.location, 1.6), C.white, 1.2, 0.2);
        afterimage(e); teleportNear(e, t, true, 1.4); face(e, aim(t)); bindTarget(t, 8);
        every(5, 3, (i) => {
          if (!alive(t) || !e.isValid) return false;
          setPose(e, [POSE.CUT, POSE.RISING, POSE.THRUST][i]);
          deal(e, t, (i === 2 ? 20 : 9) * powerOf(e) / 100);
          fx(t.dimension, "streak", aim(t), C.silver, 1.4, 0.3, { count: 8, speed: 8 });
          if (i === 2) { fx(t.dimension, "shock_v", aim(t), C.white, 2.6, 0.3); later(6, () => { if (e.isValid) setPose(e, 0); }); }
        });
      } },
  ],
};
const REZE = {
  name: "Reze", color: "§6", energy: 1000, regen: 20, energyName: "§6BOMB", dodge: () => 0.16,
  forms: [{ label: "Reze", power: 55 }, { label: "Bomb Devil", power: 82, aura: N22.bomb }],  // Chainsaw Man still beat her
  thresholds: [0.7], transformCd: 100, formSound: [null, "random.explode"],
  abilities: [
    SIG.strike("boom", "Explosive Punch", { say: "§6§lBoom.", color: N22.bomb, blast: true, hits: 1, dmg: 20, launch: 1.4, cd: 140, cost: 70, poses: [POSE.HAYMAKER] }),
    SIG.ball("torpedo", "Torpedo", { say: "§6§lTorpedo!", color: N22.bomb, count: 1, size: 0.8, dmg: 34, speed: 2.4, radius: 3.5, carve: 1, cd: 220, cost: 120, cond: G(1) }),
    SIG.ball("bombs", "Bomb Scatter", { say: "§6§lBoom, boom, boom", color: N22.bomb, count: 6, size: 0.5, dmg: 6, spread: 5, speed: 1.6, radius: 2.4, cd: 200, cost: 100, cond: G(1) }),
    SIG.wave("detonate", "Detonation", { say: "§6§lBOOM!", color: N22.bomb, radius: 5.5, dmg: 20, cd: 220, cond: G(1) }),
  ],
};

const FIGHTERS = { "ab:goku": GOKU, "ab:vegeta": VEGETA, "ab:gojo": GOJO, "ab:yuji": YUJI, "ab:yuji_final": YUJI_FINAL, "ab:sukuna": SUKUNA, "ab:luffy": LUFFY, "ab:zoro": ZORO, "ab:frieza": FRIEZA,
  "ab:naruto_kid": NARUTO_KID, "ab:naruto_teen": NARUTO_TEEN, "ab:naruto_war": NARUTO_WAR, "ab:naruto_adult": NARUTO_ADULT,
  "ab:tanjiro_demon": TANJIRO_DEMON, "ab:muzan": MUZAN, "ab:broly": BROLY, "ab:madara": MADARA, "ab:sasuke_kid": SASUKE_KID, "ab:sasuke": SASUKE, "ab:sasuke_war": SASUKE_WAR, "ab:sasuke_adult": SASUKE_ADULT, "ab:ichigo": ICHIGO, "ab:tanjiro": TANJIRO,
  "ab:itachi": ITACHI, "ab:kakashi": KAKASHI,
  "ab:deku": DEKU, "ab:killua": KILLUA, "ab:denji": DENJI, "ab:rengoku": RENGOKU, "ab:ace": ACE,
  "ab:gohan": GOHAN, "ab:bakugo": BAKUGO, "ab:gon": GON, "ab:akaza": AKAZA, "ab:megumi": MEGUMI,
  "ab:aizen": AIZEN, "ab:byakuya": BYAKUYA, "ab:power": POWER, "ab:makima": MAKIMA, "ab:allmight": ALLMIGHT, "ab:todoroki": TODOROKI, "ab:hisoka": HISOKA, "ab:kurapika": KURAPIKA,
  "ab:beerus": BEERUS, "ab:whis": WHIS,
  "ab:giyu": GIYU, "ab:shinobu": SHINOBU, "ab:tengen": TENGEN, "ab:mitsuri": MITSURI, "ab:muichiro": MUICHIRO, "ab:gyomei": GYOMEI, "ab:obanai": OBANAI, "ab:sanemi": SANEMI, "ab:piccolo": PICCOLO, "ab:cell": CELL, "ab:toji": TOJI, "ab:mahito": MAHITO, "ab:kaido": KAIDO, "ab:shanks": SHANKS, "ab:pain": PAIN, "ab:minato": MINATO, "ab:kenpachi": KENPACHI, "ab:ulquiorra": ULQUIORRA, "ab:endeavor": ENDEAVOR, "ab:shigaraki": SHIGARAKI, "ab:netero": NETERO, "ab:meruem": MERUEM, "ab:mahoraga_general": MAHORAGA_GEN, "ab:aki": AKI, "ab:reze": REZE };

// ------------------------------------------------------------------ battle intelligence
// Every fighter is smart, but some read a fight better than others (1-10). Intelligence decides HOW they fight:
// which technique fits the moment, when to punish an opening, when to dodge, when to back off and heal.
// It also makes their blows land better (they hit the gaps), so a much smarter fighter can beat a slightly
// stronger one. Against a far stronger opponent no amount of cleverness is enough.
const IQ = {
  "ab:goku": 8, "ab:vegeta": 8, "ab:broly": 3, "ab:frieza": 8, "ab:gojo": 9, "ab:sukuna": 9, "ab:yuji": 6, "ab:yuji_final": 7,
  "ab:luffy": 6, "ab:zoro": 6, "ab:ichigo": 6, "ab:naruto_kid": 3, "ab:naruto_teen": 5, "ab:naruto_war": 7, "ab:naruto_adult": 8,
  "ab:sasuke_kid": 6, "ab:sasuke": 7, "ab:sasuke_war": 8, "ab:sasuke_adult": 9, "ab:tanjiro": 7, "ab:tanjiro_demon": 3,
  "ab:muzan": 7, "ab:madara": 9, "ab:itachi": 10, "ab:kakashi": 9,
  "ab:deku": 8, "ab:killua": 9, "ab:denji": 4, "ab:rengoku": 7, "ab:ace": 6, "ab:gohan": 8, "ab:bakugo": 8, "ab:gon": 4, "ab:akaza": 7, "ab:megumi": 8, "ab:aizen": 10, "ab:byakuya": 8, "ab:power": 2, "ab:makima": 10, "ab:allmight": 8, "ab:todoroki": 7, "ab:hisoka": 9, "ab:kurapika": 9, "ab:beerus": 7, "ab:whis": 10, "ab:giyu": 7, "ab:shinobu": 9, "ab:tengen": 8, "ab:mitsuri": 6, "ab:muichiro": 8, "ab:gyomei": 8, "ab:obanai": 7, "ab:sanemi": 6, "ab:piccolo": 9, "ab:cell": 9, "ab:toji": 9, "ab:mahito": 8, "ab:kaido": 6, "ab:shanks": 9, "ab:pain": 9, "ab:minato": 10, "ab:kenpachi": 3, "ab:ulquiorra": 9, "ab:endeavor": 7, "ab:shigaraki": 8, "ab:netero": 10, "ab:meruem": 10, "ab:mahoraga_general": 8, "ab:aki": 7, "ab:reze": 7,
};
const iqOf = (e) => IQ[e.typeId] ?? 6;
const isMeleeAb = (a) => (a.max ?? 99) <= 9;
const isRangedAb = (a) => (a.min ?? 0) >= 3 || (a.max ?? 0) >= 24;
const isHealAb = (a) => /rct|heal|regen|recover|blood/.test(a.id);
// Guards and parries: a technique that keeps a blow off rather than dealing one.
const isGuardAb = (a) => /^(barrier|calm|deadcalm|afterimage|smokescreen|rewind)$/.test(a.id);
// Fighting style from the kit: the share of techniques thrown from range (0 = pure brawler, 1 = pure ranged).
// Ranged fighters keep their distance, brawlers close in.
const STYLE = new Map();
function styleOf(e) {
  let st = STYLE.get(e.typeId);
  if (st === undefined) {
    const ab = (FIGHTERS[e.typeId]?.abilities ?? []).filter((a) => !isHealAb(a));
    st = ab.length ? ab.filter((a) => (a.max ?? 0) >= 24).length / ab.length : 0.5;
    STYLE.set(e.typeId, st);
  }
  return st;
}
const RANGED_STYLE = 0.72, MELEE_STYLE = 0.3;
const AB_BY_ID = new Map();
function abById(typeId, id) {  // a fighter's technique by id (to read what the opponent is doing)
  let m = AB_BY_ID.get(typeId);
  if (!m) { m = new Map((FIGHTERS[typeId]?.abilities ?? []).map((a) => [a.id, a])); AB_BY_ID.set(typeId, m); }
  return m.get(id);
}
// How well a technique fits the moment, scaled by how clearly the fighter reads it.
function abilityScore(a, e, s, target, ctx, tick) {
  const iq = iqOf(e);
  let sc = a.weight * (1 + Math.min(2, (tick - (s.lastUsed?.[a.id] ?? 0)) / 400));
  const d = ctx.dist;
  const inRange = d <= a.max && d >= (a.min ?? 0);
  if (d > a.max) sc *= Math.max(0.25, 1 - 0.06 * iq);          // would have to dash in first: telegraphed
  if (d < (a.min ?? 0)) sc *= Math.max(0.2, 1 - 0.07 * iq);    // too close for this one
  if (d > 10 && isRangedAb(a)) sc *= 1 + 0.12 * iq;               // far away: hit from range
  if (d <= 6 && isMeleeAb(a)) sc *= 1 + 0.1 * iq;                 // up close: close-range techniques
  if (ctx.opening && a.cost >= 250) sc *= 1 + 0.2 * iq;           // the opponent is stuck: the big one now
  if (ctx.opening && a.cd <= 160) sc *= 1 + 0.08 * iq;            // ...or something fast that lands for sure
  // a slow trump card thrown at a free, watchful opponent is easily read: a sharp fighter keeps it for an opening
  if (!ctx.opening && !ctx.follow && a.cost >= 250 && !isHealAb(a) && ctx.tHp > 0.25) sc *= Math.max(0.55, 1 - 0.045 * iq);
  // a combo has just knocked the opponent away: chain straight into a signature move that reaches it
  if (ctx.follow && a.cost >= 120 && !isHealAb(a) && !isGuardAb(a) && inRange) sc *= 1 + 0.25 * iq;
  if (ctx.tHp < 0.25 && a.cost >= 250) sc *= 1 + 0.15 * iq;       // finish it
  if (isHealAb(a)) sc *= ctx.hp < 0.4 ? 1 + 0.4 * iq : Math.max(0.05, 1 - 0.11 * iq);  // heal when it matters
  // badly hurt with the opponent on top of them: a guard, a parry or a burst that blows it away comes first
  if (ctx.hp < 0.35 && d < 6 && (a.wave || isGuardAb(a))) sc *= 1 + 0.2 * iq;
  else if (isGuardAb(a) && ctx.hp > 0.7) sc *= Math.max(0.3, 1 - 0.07 * iq);  // ...and is not wasted while still fresh
  if (a.cost >= 300 && (ctx.hp < 0.6 || ctx.tPower >= ctx.power)) sc *= 1.6;
  if (ctx.tDomain && /domain|shrine/.test(a.id)) sc *= 1 + 0.5 * iq;  // answer a domain with a domain
  // A fight builds up: the trump cards wait out the first exchanges (about eight seconds) unless the fight
  // turns early — someone badly hurt — or a domain must be answered.
  const age = tick - (s.combatSince ?? tick);
  if (a.cost >= 300 && !isHealAb(a) && age < 160 && ctx.hp > 0.55 && ctx.tHp > 0.55 && !ctx.tDomain) sc *= 0.08 + 0.92 * (age / 160);
  return Math.max(0.01, sc);
}
// A quick slip out of the line of an attack (an afterimage left behind).
function sidestep(e, from, dist) {
  afterimage(e);
  const side = V.mul(sideOf(V.norm(V.sub(e.location, from.location))), Math.random() < 0.5 ? dist : -dist);
  let ok = false;
  try { ok = e.tryTeleport(V.add(e.location, side), { checkForBlocks: true, facingLocation: aim(from) }); } catch (err) { ok = false; }
  if (!ok) try { e.tryTeleport(V.sub(e.location, side), { checkForBlocks: true, facingLocation: aim(from) }); } catch (err) { /* ignore */ }
  sound(e.dimension, "mob.endermen.portal", e.location, 0.5, 2);
}
// A charged beam or ball aimed at a fighter: a sharp fighter reads it and answers at the instant of release —
// slipping out of its line, powering up into the next form (the transformation's aura pushes the blow back), or,
// too close to slip it, bracing behind a guard. The cleverer the fighter, the more surely it reads
// the attack; against a clearly stronger (faster) attacker there is little time to read anything.
function readIncoming(t, src, ticks, kind) {
  if (!isFighter(t) || !isFighter(src) || t.hasTag("ab_clone") || !teamOf(t)) return;
  const ts = state(t);
  const gap = powerOf(src) / Math.max(1, powerOf(t));
  const chance = (0.06 + 0.055 * iqOf(t)) * clamp((1.4 - gap) / 0.4, 0, 1);
  if (Math.random() > chance) return;
  later(ticks + (kind === "beam" ? 1 : 2), () => {
    if (!alive(t) || !alive(src) || inClash(t) || inClash(src) || now() < ts.stunUntil) return;
    if (now() < ts.busyUntil - 2) return;  // caught in its own technique: no time to answer
    if (tryTransform(t, ts, src, now(), true)) return;
    if (V.dist(t.location, src.location) < 5) { ts.braceUntil = now() + 14; setPose(t, POSE.BLOCK); later(10, () => { if (t.isValid && now() >= state(t).busyUntil) setPose(t, 0); }); return; }
    sidestep(t, src, 3.8);
  });
}

// ------------------------------------------------------------------ melee combos
// Varied chains (jabs, kicks, roundhouse, knee, elbow, uppercut, rush barrage). Gojo blinks behind his target.
const MOVES = {
  jab_r: { pose: 5, t: 3, dmg: 8, kb: 0.3, arc: "punch" },
  jab_l: { pose: 6, t: 3, dmg: 8, kb: 0.3, arc: "punch" },
  kick: { pose: 7, t: 5, dmg: 13, kb: 1.1, lift: 0.25, arc: "front" },
  kick_r: { pose: 8, t: 6, dmg: 16, kb: 1.8, lift: 0.3, strong: true, arc: "right" },
  upper: { pose: 9, t: 5, dmg: 15, kb: 0.4, lift: 0.9, strong: true, arc: "up" },
  axe: { pose: 10, t: 7, dmg: 20, kb: 0.4, lift: -0.6, strong: true, arc: "down", ground: true },
  rush: { pose: 11, t: 16, dmg: 3.5, hits: 8, kb: 0.1, arc: "punch" },
  kick_l: { pose: 12, t: 6, dmg: 16, kb: 1.8, lift: 0.3, strong: true, arc: "left" },
  kiburst: { pose: 4, t: 7, ki: true, dmg: 24, kb: 2.6, strong: true },
  // sword cuts (Zoro): right-hand cut, left-hand cut, and the two-sword X cross-cut
  cut_r: { pose: 19, t: 3, dmg: 8, kb: 0.3, arc: "right", sword: true },
  cut_l: { pose: 28, t: 3, dmg: 8, kb: 0.3, arc: "left", sword: true },
  cut_x: { pose: 1, t: 5, dmg: 15, kb: 0.4, strong: true, arc: "front", sword: true },
  chop: { pose: 19, t: 3, dmg: 8, kb: 0.3, arc: "right", sword: true },  // Sukuna's knife-hand: the cut flies off the palm
  tail: { pose: 33, t: 6, dmg: 16, kb: 1.8, lift: 0.3, strong: true, arc: "left" },  // Frieza's tail lash
  blink: { tp: "behind", t: 3 },
  blinkfront: { tp: "front", t: 3 },
  // one-sword and heavy-weapon technique (the cut hand is always the sword hand)
  rising: { pose: 43, t: 5, dmg: 14, kb: 0.4, lift: 0.9, strong: true, arc: "up", sword: true },       // low-to-high launcher
  sweep: { pose: 45, t: 5, dmg: 13, kb: 1.6, strong: true, arc: "right", sword: true },                // flat cut from the hip
  thrust: { pose: 38, t: 4, dmg: 11, kb: 0.9, arc: "punch", sword: true },                             // lunging stab
  cleave: { pose: 37, t: 7, dmg: 20, kb: 0.4, lift: -0.5, strong: true, arc: "down", sword: true, ground: true },  // two-handed, into the ground
  bladerush: { pose: 44, t: 16, dmg: 3.5, hits: 8, kb: 0.1, arc: "right", sword: true },              // sword flurry, 10 cuts/s
  smash: { pose: 37, t: 7, dmg: 21, kb: 0.5, lift: -0.6, strong: true, arc: "down", ground: true },   // club / flail brought down overhead
  palm: { pose: 41, t: 4, dmg: 12, kb: 1.8, strong: true, arc: "punch" },                              // open-palm strike
  tailstrike: { pose: 40, t: 6, dmg: 17, kb: 2, lift: 0.3, strong: true, arc: "left" },                // spin, the tail cracks across
};
const COMBOS = {
  "ab:goku": [["jab_r", "jab_l", "jab_r", "rush", "kick_r", "axe"], ["rush", "kick_l", "kick_r", "upper", "axe"], ["jab_l", "jab_r", "rush", "rush", "kick_l"]],
  "ab:vegeta": [["jab_l", "jab_r", "rush", "kick_l", "kiburst"], ["jab_r", "jab_l", "jab_r", "kick_r", "axe", "kiburst"], ["rush", "axe", "kick_r"]],
  "ab:gojo": [["jab_r", "jab_l", "blink", "kick_l", "blinkfront", "rush", "axe"], ["rush", "blink", "kick_r", "blink", "axe"], ["jab_l", "jab_r", "jab_l", "blink", "kick_l"]],
  "ab:yuji": [["jab_r", "jab_l", "kick", "jab_r"], ["jab_l", "jab_r", "kick_r"], ["rush", "kick_l"]],
  "ab:yuji_final": [["jab_r", "chop", "rush", "kick_l", "upper"], ["jab_l", "jab_r", "chop", "kick_r", "axe"], ["rush", "rush", "kick_r"]],
  "ab:sukuna": [["chop", "kick_l", "rush", "upper"], ["jab_l", "chop", "kick_r", "axe"], ["rush", "kick_l", "kick_r"]],
  "ab:luffy": [["jab_r", "jab_l", "sgatling", "swhip"], ["jab_l", "spistol", "kick_r", "axe"], ["sgatling", "kick_l", "spistol"]],
  "ab:zoro": [["cut_r", "cut_l", "cut_r", "kick_r", "cut_x"], ["cut_l", "cut_r", "cut_l", "kick_l", "cut_x"], ["cut_r", "cut_l", "axe", "cut_x"]],
  "ab:naruto_kid": [["jab_r", "jab_l", "kick", "upper"], ["jab_l", "jab_r", "blink", "axe"], ["kick_r", "jab_r", "jab_l", "kick_l"]],
  "ab:naruto_teen": [["jab_r", "jab_l", "kick_r", "upper"], ["rush", "kick_l", "blink", "axe"], ["jab_l", "jab_r", "kick", "kick_r"]],
  "ab:naruto_war": [["jab_r", "jab_l", "rush", "kick_r", "kiburst"], ["blink", "jab_l", "jab_r", "upper", "axe"], ["rush", "kick_l", "kick_r", "kiburst"]],
  "ab:naruto_adult": [["jab_r", "jab_l", "rush", "kick_r", "kiburst"], ["blink", "jab_r", "kick_l", "upper", "axe"], ["rush", "jab_l", "kick_r", "kiburst"]],
  "ab:sasuke": [["cut_r", "cut_l", "kick_r", "upper"], ["jab_r", "jab_l", "blink", "axe"], ["cut_l", "cut_r", "kick_l", "cut_x"]],
  "ab:sasuke_kid": [["jab_r", "jab_l", "kick", "upper"], ["kick_r", "jab_r", "blink", "axe"], ["jab_l", "kick_l", "kick_r"]],
  "ab:sasuke_war": [["cut_r", "cut_l", "kick_r", "upper"], ["jab_r", "jab_l", "blink", "axe"], ["cut_l", "cut_r", "kick_l", "cut_x"]],
  "ab:sasuke_adult": [["cut_r", "cut_l", "kick_r", "upper"], ["jab_r", "jab_l", "blink", "axe"], ["cut_l", "cut_r", "kick_l", "cut_x"]],
  "ab:ichigo": [["cut_r", "rising", "cut_r", "cleave"], ["sweep", "blink", "cut_r", "cut_x"], ["bladerush", "rising", "cleave"]],
  "ab:tanjiro": [["cut_r", "rising", "cut_r", "cut_x"], ["thrust", "cut_r", "kick", "sweep"], ["cut_r", "sweep", "rising", "cleave"]],
  "ab:tanjiro_demon": [["jab_r", "jab_l", "kick", "upper"], ["jab_l", "jab_r", "blink", "axe"], ["kick_r", "jab_r", "jab_l", "kick_l"]],
  "ab:muzan": [["jab_r", "jab_l", "kick_r", "upper"], ["blink", "jab_r", "kick_l", "axe"], ["jab_l", "jab_r", "kick", "kick_r"]],
  "ab:broly": [["jab_r", "jab_l", "rush", "kick_r", "kiburst"], ["jab_l", "jab_r", "upper", "axe"], ["rush", "kick_l", "kick_r", "kiburst"]],
  "ab:madara": [["jab_r", "jab_l", "kick_r", "upper"], ["blink", "jab_r", "kick_l", "axe"], ["jab_l", "kick", "kick_r"]],
  "ab:itachi": [["blink", "jab_r", "kick_l", "kick_r"], ["jab_l", "jab_r", "upper"], ["blink", "kick", "axe"]],
  "ab:kakashi": [["jab_r", "jab_l", "kick", "kick_r"], ["blink", "jab_r", "upper", "axe"], ["kick_l", "jab_l", "kick_r"]],
  "ab:deku": [["kick", "kick_r", "kick_l", "axe"], ["jab_r", "jab_l", "upper"], ["blink", "kick_r", "kiburst"]],
  "ab:killua": [["blink", "jab_r", "jab_l", "kick_r"], ["blink", "kick", "upper"], ["jab_l", "jab_r", "rush"]],
  "ab:denji": [["jab_r", "jab_l", "upper"], ["rush", "kick"], ["jab_r", "kick_r", "axe"]],
  "ab:rengoku": [["cut_r", "rising", "sweep"], ["blink", "thrust", "cut_r", "cleave"], ["cut_r", "sweep", "kiburst"]],
  "ab:gohan": [["jab_r", "jab_l", "rush", "kick_r", "kiburst"], ["blink", "jab_r", "upper", "axe"], ["rush", "kick_l", "kick_r", "kiburst"]],
  "ab:bakugo": [["jab_r", "kiburst", "kick_l"], ["blink", "jab_l", "upper", "kiburst"], ["kick_r", "jab_r", "axe"]],
  "ab:gon": [["jab_r", "jab_l", "kick", "upper"], ["jab_l", "jab_r", "kick_r"], ["rush", "kick_l", "axe"]],
  "ab:akaza": [["jab_r", "jab_l", "rush", "kick_r", "kick_l"], ["kick", "kick_r", "upper", "axe"], ["rush", "rush", "kick_l", "kiburst"]],
  "ab:megumi": [["jab_r", "kick", "kick_r"], ["jab_l", "jab_r", "upper"], ["blink", "kick_l", "axe"]],
  "ab:aizen": [["cut_r", "blink", "cut_l", "cut_x"], ["cut_r", "cut_l", "kick_r"], ["blink", "cut_r", "axe"]],
  "ab:byakuya": [["cut_r", "cut_l", "blink", "cut_x"], ["cut_l", "cut_r", "kick_l"], ["blink", "cut_r", "cut_x"]],
  "ab:power": [["jab_r", "jab_l", "kick", "axe"], ["rush", "kick_r"], ["jab_l", "upper", "kick_l"]],
  "ab:makima": [["jab_r", "kick", "kick_r"], ["blink", "jab_l", "upper"], ["kick_l", "jab_r", "axe"]],
  "ab:allmight": [["jab_r", "jab_l", "rush", "kick_r", "kiburst"], ["jab_l", "jab_r", "upper", "axe"], ["rush", "rush", "kiburst"]],
  "ab:todoroki": [["jab_r", "kick", "kick_r"], ["jab_l", "jab_r", "upper"], ["kick_l", "kiburst"]],
  "ab:hisoka": [["blink", "jab_r", "kick_l", "kick_r"], ["jab_l", "jab_r", "upper", "axe"], ["blink", "rush", "kick"]],
  "ab:kurapika": [["jab_r", "jab_l", "kick"], ["blink", "kick_r", "upper"], ["jab_l", "jab_r", "kick_l"]],
  "ab:beerus": [["jab_r", "kick", "kick_r"], ["blink", "upper", "axe"], ["jab_l", "jab_r", "chop", "kiburst"]],
  "ab:whis": [["jab_r", "blink"], ["blink", "jab_l"], ["kick_r", "blink"]],
  "ab:giyu": [["cut_r", "rising", "cut_r", "sweep"], ["thrust", "cut_r", "rising", "cleave"], ["bladerush", "sweep", "cleave"]],
  "ab:shinobu": [["thrust", "cut_r", "thrust", "kick"], ["blink", "thrust", "rising", "thrust"], ["kick_l", "thrust", "sweep", "thrust"]],
  "ab:tengen": [["cut_r", "cut_l", "cut_r", "cleave"], ["bladerush", "cut_l", "cleave"], ["cut_l", "cut_r", "kick_r", "cleave"]],
  "ab:mitsuri": [["sweep", "cut_r", "sweep", "rising"], ["cut_r", "rising", "kick_l", "sweep"], ["bladerush", "sweep", "rising"]],
  "ab:muichiro": [["cut_r", "rising", "blink", "sweep"], ["blink", "thrust", "cut_r", "cleave"], ["bladerush", "blink", "rising"]],
  "ab:gyomei": [["jab_r", "jab_l", "smash"], ["smash", "kick_r", "smash"], ["jab_l", "jab_r", "upper", "smash"]],
  "ab:obanai": [["cut_r", "thrust", "sweep"], ["blink", "cut_r", "rising", "thrust"], ["thrust", "cut_r", "thrust", "kick_l"]],
  "ab:sanemi": [["cut_r", "rising", "cut_r", "sweep"], ["bladerush", "rising", "cleave"], ["kick_r", "cut_r", "sweep", "cleave"]],
  "ab:piccolo": [["jab_r", "jab_l", "kick_r", "upper"], ["rush", "kick_l", "kiburst"], ["jab_l", "jab_r", "kick", "axe"]],
  "ab:cell": [["jab_r", "jab_l", "rush", "kick_r", "kiburst"], ["kick_l", "kick_r", "upper", "axe"], ["blink", "jab_l", "jab_r", "kick", "kiburst"]],
  "ab:toji": [["cut_r", "thrust", "jab_r", "sweep"], ["blink", "jab_l", "jab_r", "rising", "cleave"], ["thrust", "kick_r", "cut_r", "sweep"]],
  "ab:mahito": [["jab_r", "jab_l", "palm", "kick_r"], ["blink", "palm", "upper"], ["rush", "kick_l", "palm"]],
  "ab:kaido": [["smash", "jab_l", "kick_r", "smash"], ["jab_r", "jab_l", "rush", "smash"], ["rush", "kick_l", "smash"]],
  "ab:shanks": [["cut_r", "rising", "sweep"], ["thrust", "cut_r", "kick", "sweep"], ["blink", "cut_r", "rising", "cut_r"]],
  "ab:pain": [["jab_r", "jab_l", "kick_r", "palm"], ["blink", "jab_r", "kick", "palm"], ["kick_l", "jab_r", "jab_l", "upper"]],
  "ab:minato": [["blink", "jab_r", "jab_l", "kick_r"], ["jab_l", "jab_r", "blink", "kick_l", "axe"], ["rush", "blinkfront", "upper"]],
  "ab:kenpachi": [["cleave", "rising", "cleave"], ["cut_r", "sweep", "cleave"], ["bladerush", "rising", "cleave"]],
  "ab:ulquiorra": [["jab_r", "blink", "kick_r", "upper"], ["blink", "jab_l", "kick_l", "axe"], ["kick", "jab_r", "kiburst"]],
  "ab:endeavor": [["jab_r", "jab_l", "jab_r", "upper", "kiburst"], ["rush", "kick_r", "kiburst"], ["jab_l", "jab_r", "kick", "axe"]],
  "ab:shigaraki": [["jab_r", "palm", "kick_l"], ["blink", "palm", "kick_r"], ["jab_l", "jab_r", "palm"]],
  "ab:netero": [["palm", "jab_r", "jab_l", "kick_r"], ["rush", "palm", "axe"], ["blink", "jab_l", "palm", "upper"]],
  "ab:mahoraga_general": [["jab_l", "jab_r", "jab_l", "upper"], ["rush", "jab_r", "axe"], ["cut_r", "thrust", "cleave"], ["jab_l", "jab_r", "kick_r", "sweep"], ["jab_r", "jab_l", "cleave"]],
  "ab:meruem": [["jab_r", "jab_l", "tailstrike", "kick_r"], ["blink", "tailstrike", "jab_l", "axe"], ["rush", "kick_l", "tailstrike"]],
  "ab:aki": [["cut_r", "rising", "thrust"], ["blink", "cut_r", "sweep"], ["thrust", "cut_r", "kick", "rising"]],
  "ab:reze": [["jab_r", "jab_l", "kick_r", "kiburst"], ["kick", "kick_l", "upper", "kiburst"], ["jab_l", "jab_r", "rush", "kiburst"]],
  "ab:ace": [["jab_r", "jab_l", "kick_r", "kiburst"], ["kick", "upper", "axe"], ["blink", "jab_r", "kick_l"]],
  "ab:frieza": [["jab_r", "tail", "rush", "kiburst"], ["kick", "jab_l", "jab_r", "axe"], ["rush", "kick_r", "kiburst"]],
};
MOVES.spistol = { pose: 13, t: 5, dmg: 12, kb: 1.4, strong: true, arc: "punch" };
MOVES.sgatling = { pose: 14, t: 16, dmg: 3, hits: 8, kb: 0.1, arc: "punch" };
MOVES.swhip = { pose: 17, t: 6, dmg: 15, kb: 2, lift: 0.3, strong: true, arc: "right" };
const BLACK_FLASH = { "ab:gojo": 0.25, "ab:yuji": 0.2, "ab:yuji_final": 0.45, "ab:sukuna": 0.2 };
const HIT_COLOR = { "ab:goku": C.kiYellow, "ab:vegeta": C.bigBang, "ab:gojo": C.blue, "ab:yuji": C.ce, "ab:yuji_final": C.blood, "ab:sukuna": C.red, "ab:luffy": C.white, "ab:zoro": C.zoro, "ab:frieza": C.death,
  "ab:naruto_kid": C.white, "ab:naruto_teen": C.blue, "ab:naruto_war": C.gold, "ab:naruto_adult": C.gold,
  "ab:sasuke": C.kameBlue, "ab:sasuke_kid": C.kameBlue, "ab:sasuke_war": C.purple, "ab:sasuke_adult": C.purple, "ab:ichigo": C.kameBlue, "ab:tanjiro": C.kameBlue, "ab:tanjiro_demon": C.blood, "ab:muzan": C.blood, "ab:broly": BG, "ab:madara": C.fire, "ab:itachi": C.red, "ab:kakashi": C.kameBlue,
  "ab:deku": C.ofa, "ab:killua": C.volt, "ab:denji": C.blood, "ab:rengoku": C.fire, "ab:ace": C.fire, "ab:gohan": C.kiYellow, "ab:bakugo": C.fire, "ab:gon": C.kiYellow, "ab:akaza": C.kameBlue, "ab:megumi": C.black, "ab:aizen": C.purple, "ab:byakuya": C.petal, "ab:power": C.blood, "ab:makima": C.gold, "ab:allmight": C.white, "ab:todoroki": C.kameBlue, "ab:hisoka": C.nika, "ab:kurapika": C.silver, "ab:beerus": C.hakai, "ab:whis": C.bigBang };
Object.assign(HIT_COLOR, { "ab:giyu": N22.water, "ab:shinobu": N22.insect, "ab:tengen": N22.sound, "ab:mitsuri": N22.love, "ab:muichiro": N22.mist, "ab:gyomei": N22.stone, "ab:obanai": N22.serpent, "ab:sanemi": N22.wind, "ab:piccolo": C.kiYellow, "ab:cell": C.kameBlue, "ab:toji": C.silver, "ab:mahito": C.ce, "ab:kaido": C.haki, "ab:shanks": N22.conq, "ab:pain": C.purple, "ab:minato": C.kiYellow, "ab:kenpachi": C.gold, "ab:ulquiorra": N22.cero, "ab:endeavor": C.fire, "ab:shigaraki": N22.decay, "ab:netero": C.gold, "ab:meruem": C.purple, "ab:mahoraga_general": C.gold, "ab:aki": C.silver, "ab:reze": N22.bomb });

// ===== v2.1 anims =====
// The v2.1 fighters' own animations (tools/anims_v21.py: ab:pose >= 100, their own pose controller). The ids below
// are generated by `python3 tools/anims_v21.py` and must match it (check_script.py lists any pose without a state).
Object.assign(POSE, { ER_BITE: 100, ER_ODM: 101, ER_SPIN: 102, ER_BLADES_X: 103, ER_ROAR: 104, ER_HARDEN: 105, ER_HOOK: 106, ER_HOOK_L: 107, ER_RUMBLE: 108, GG_BBK: 109, GG_BBK_FIRE: 110, GG_STARDUST: 111, GG_SOUL: 112, GG_KNEE: 113, GG_HAMMER: 114, JR_MEDITATE: 115, JR_GLARE: 116, JR_PUNCH_R: 117, JR_PUNCH_L: 118, JR_GUARD: 119, JR_BLAST: 120, GB_LASSO: 121, GB_SCYTHE: 122, GB_SCYTHE_BACK: 123, GB_KAME: 124, GB_KAME_FIRE: 125, GB_BLADE: 126, ST_PUNCH: 127, ST_PUNCH_L: 128, ST_CNP: 129, ST_WINDUP: 130, ST_SERIOUS: 131, ST_TABLE: 132, ST_HOP: 133, ST_OK: 134, RM_IAIDO: 135, RM_KESA: 136, RM_PREDATOR: 137, RM_CAST: 138, RM_WATER: 139, RM_WATER_L: 140, RM_WING: 141, JW_X: 142, JW_OPEN: 143, JW_ARISE: 144, JW_AUTHORITY: 145, JW_DOMAIN: 146, YR_CALM: 147, YR_DANCE: 148, YR_CIRCLE: 149, YR_THRUST: 150, YR_FLOW: 151, KK_SWEEP: 152, KK_SWEEP_BACK: 153, KK_DRAW: 154, KK_MULTI: 155, KK_BIG: 156, KK_STANCE: 157, WB_GRAB: 158, WB_QUAKE: 159, WB_BUBBLE: 160, WB_TWOHAND: 161, WB_SWEEP: 162, WB_CHOP: 163 });
// how the generic strikes and cuts of their melee combos read on each of them
Object.assign(POSE_STYLE, {
  "ab:saitama": { 5: POSE.ST_PUNCH, 6: POSE.ST_PUNCH_L, 11: POSE.ST_CNP },             // just a punch. Then a lot of them.
  "ab:jiren": { 5: POSE.JR_PUNCH_R, 6: POSE.JR_PUNCH_L },                               // point-blank, no wind-up
  "ab:gogeta": { 7: POSE.GG_KNEE, 10: POSE.GG_HAMMER },
  "ab:goku_black": { 19: POSE.GB_BLADE, 28: POSE.GB_SCYTHE_BACK },                      // the knife-hand of ki
  "ab:rimuru_human": { 19: POSE.RM_IAIDO, 28: POSE.RM_KESA, 37: POSE.RM_KESA },
  "ab:rimuru_demon_lord": { 19: POSE.RM_IAIDO, 28: POSE.RM_KESA, 37: POSE.RM_KESA },
  "ab:jinwoo": { 19: POSE.JW_X, 28: POSE.JW_OPEN, 1: POSE.JW_X },                       // the two daggers
  "ab:yoriichi": { 19: POSE.YR_CIRCLE, 37: POSE.YR_CIRCLE, 43: POSE.YR_FLOW, 45: POSE.YR_DANCE, 38: POSE.YR_THRUST },
  "ab:kokushibo": { 19: POSE.KK_SWEEP_BACK, 28: POSE.KK_SWEEP_BACK, 43: POSE.KK_DRAW, 45: POSE.KK_SWEEP, 37: POSE.KK_BIG, 44: POSE.KK_MULTI },
  "ab:whitebeard": { 45: POSE.WB_SWEEP, 37: POSE.WB_CHOP },                             // the bisento
  // Eren: the twin blades of the ODM gear as a man, the titan's fists after he shifts
  "ab:eren": (e, p) => (formOf(e) === 0 ? { 19: POSE.ER_BLADES_X, 28: POSE.ER_SPIN, 1: POSE.ER_BLADES_X }
    : { 5: POSE.ER_HOOK, 6: POSE.ER_HOOK_L, 9: POSE.ER_HARDEN, 10: POSE.ER_HARDEN })[p],
});
for (const k of ["ER_SPIN", "ER_BLADES_X", "ER_HARDEN", "ER_HOOK", "ER_HOOK_L", "GG_KNEE", "GG_HAMMER", "JR_PUNCH_R", "JR_PUNCH_L",
  "GB_SCYTHE", "GB_SCYTHE_BACK", "GB_BLADE", "ST_PUNCH", "ST_PUNCH_L", "RM_IAIDO", "RM_KESA", "RM_WATER", "RM_WATER_L", "JW_X", "JW_OPEN",
  "YR_DANCE", "YR_CIRCLE", "YR_THRUST", "YR_FLOW", "KK_SWEEP", "KK_SWEEP_BACK", "KK_DRAW", "KK_BIG", "WB_SWEEP", "WB_CHOP"]) MELEE_POSES.add(POSE[k]);
// Eren bites his hand before every shift: hand to the mouth, the bite, then the lightning (batch B, delayed to follow it)
const _transformPrevV21Anim = transform;
transform = function (e, s, to, label, color, extraSound) {  // eslint-disable-line no-func-assign
  const r = _transformPrevV21Anim(e, s, to, label, color, extraSound);
  if (e.typeId === "ab:eren") setPose(e, POSE.ER_BITE);
  return r;
};
// ===== end v2.1 anims =====

// ===== Mahoraga anims =====
// Mahoraga the fighter moves on the fighters' shared rig and poses (R1: tools/mahoraga.py): it boxes with the shared
// punches and cuts with the shared sword strikes; the Sword of Extermination on its right forearm is shown by the
// client only in the sword poses. Its combos are ordinary combo strings (COMBOS, near the other fighters').
const COMBO_PICK = {};
// ===== end Mahoraga anims =====

// ===== v2.1 batch A =====
// Gogeta, Jiren, Goku Black, Saitama. Power ladder kept: Whis >> Beerus >> Saitama > Black Frieza > SSB Gogeta >
// UI Goku > Full Power Jiren > UE Vegeta ... Super Saiyan Rose Black ~ Super Saiyan Blue Goku / Vegeta.
const V21A = { rose: C.death, jiren: C.red };
// Instant Transmission: two fingers to the forehead, gone, and the blow lands from behind
const itFlicker = (id, label, say, col, dmg) => ({ id, label, cd: 180, cost: 70, min: 0, max: 30, weight: 5,
  run(e, s, t) {
    busy(s, 16); setPose(e, 25); announce(e, say);  // two fingers to the forehead
    const dim = e.dimension;
    later(5, () => {
      if (!e.isValid || !alive(t)) return;
      fx(dim, "flash", V.up(e.location, 1), col, 1.6, 0.15);
      teleportNear(e, t, true, 1.4); face(e, aim(t)); setPose(e, 8);
      later(2, () => {
        if (!e.isValid || !alive(t)) return;
        deal(e, t, dmg * powerOf(e) / 100);
        fx(dim, "shock_v", aim(t), col, 2.6, 0.25); burst(dim, aim(t), col, 12, 3, 0.35, 0.4);
        launch(e, t, 1.3);
        later(6, () => { if (e.isValid) setPose(e, 0); });
      });
    });
  } });

const GOGETA = {
  name: "Gogeta", color: "§b", energy: 2000, regen: 34, energyName: "§bKI",
  dodge: (e) => [0.18, 0.24, 0.3][formOf(e)] ?? 0.2,
  // the Fusion Dance: SSB Gogeta stands just under Black Frieza and above Ultra Instinct Goku
  forms: [{ label: "Gogeta", power: 700 }, { label: "Super Saiyan", power: 1150, aura: C.gold },
    { label: "Super Saiyan Blue", power: 1600, aura: C.ssbBlue }],
  thresholds: [0.85, 0.6], transformCd: 100, formSound: [null, "mob.enderdragon.growl", "beacon.power"],
  abilities: [
    SIG.beam("bbkame", "Big Bang Kamehameha", { cond: G(1, 2), say: "§b§lBig Bang... §e§lKAMEHAMEHA!", color: C.bigBang, aura: C.ssbBlue, width: 2.8, dmg: 160, charge: 16, cd: 560, cost: 420, pose: POSE.GG_BBK, fire: POSE.GG_BBK_FIRE }),
    SIG.ball("stardust", "Stardust Breaker", { cond: G(1, 2), say: "§5§lStardust Breaker. §7— a dark orb that tears the energy out of you", color: C.galick, count: 1, size: 1.3, dmg: 80, radius: 4, homing: true, speed: 1.2, charge: 10, cd: 360, cost: 240, pose: POSE.GG_STARDUST }),
    SIG.ball("soulpunisher", "Soul Punisher", { cond: G(2), say: "§b§lSoul Punisher! §7— a sphere of pure light", color: C.ssbBlue, count: 1, size: 1.8, dmg: 130, radius: 5, speed: 1.1, charge: 14, cd: 600, cost: 380, pose: POSE.GG_SOUL }),
    SIG.rush("punisher", "Punisher Drive", { say: "§e§lPunisher Drive!", color: C.kiYellow, hits: 6, dmg: 7, finisher: 30, cd: 220, cost: 140, poses: [5, POSE.GG_KNEE, 6, 8, POSE.GG_KNEE, POSE.GG_HAMMER] }),
    itFlicker("itflick", "Instant Transmission", "§b§l(two fingers to his forehead — gone)", C.bigBang, 18),
    SIG.ball("kivolley", "Ki Barrage", { say: "§e§lHaa! §7— a volley of ki blasts", color: C.kiYellow, count: 6, size: 0.7, dmg: 7, spread: 2, cd: 180, pose: POSE.VOLLEY }),
  ],
};

const JIREN = {
  name: "Jiren", color: "§c", energy: 1800, regen: 30, energyName: "§cPOWER",
  dodge: () => 0.08,
  forms: [{ label: "Pride Trooper", power: 480 }, { label: "Full Power", power: 900, aura: C.red }],  // just under Ultra Instinct Goku
  thresholds: [0.55], transformCd: 200, formSound: [null, "mob.wither.spawn"],
  abilities: [
    { id: "glare", label: "Power Impact", cd: 240, cost: 110, min: 0, max: 22, weight: 6,
      run(e, s, t) {  // no gesture at all: he stares, and the air in front of him detonates
        busy(s, 12); face(e, aim(t)); setPose(e, POSE.JR_GLARE); announce(e, "§c§l...");
        if (!alive(t)) return;
        const dim = e.dimension;
        fx(dim, "flash", V.up(e.location, 1.7), C.red, 0.8, 0.12);
        later(4, () => {
          if (!alive(t) || !e.isValid) return;
          const c = aim(t);
          deal(e, t, 20 * powerOf(e) / 100);
          fx(dim, "shock_v", c, C.red, 3.4, 0.3); fx(dim, "flash", c, C.white, 2, 0.15); burst(dim, c, C.red, 14, 3, 0.35, 0.4);
          sound(dim, "random.explode", c, 0.6, 1.4);
          launch(e, t, 1.6);
        });
      } },
    { id: "meditate", label: "Meditation Counter", cd: 560, cost: 100, min: 0, max: 8, weight: 5,
      run(e, s, t) {  // eyes closed, arms crossed: the first blow that reaches him is answered at once
        busy(s, 40); setPose(e, POSE.JR_MEDITATE); announce(e, "§c§l(he closes his eyes)");
        const h0 = health(e); let last = h0 ? h0.currentValue : 0, done = false;
        every(2, 20, () => {
          if (!e.isValid || done) return false;
          s.braceUntil = now() + 4;
          const h = health(e); const cur = h ? h.currentValue : last;
          if (cur < last - 0.5 && alive(t)) {  // struck: the counter
            done = true;
            teleportNear(e, t, false, 1.3); face(e, aim(t)); setPose(e, POSE.JR_PUNCH_R);
            deal(e, t, 26 * powerOf(e) / 100);
            fx(e.dimension, "shock_v", aim(t), C.red, 3.4, 0.3); burst(e.dimension, aim(t), C.red, 16, 3, 0.4, 0.4);
            launch(e, t, 1.8);
            s.busyUntil = now() + 6;
            later(6, () => { if (e.isValid) setPose(e, 0); });
            return false;
          }
          last = cur;
        });
        later(40, () => { if (e.isValid && !done) setPose(e, 0); });
      } },
    SIG.rush("infinityrush", "Infinity Rush", { say: "§c§lInfinity Rush.", color: C.red, hits: 8, dmg: 6, finisher: 28, cd: 240, cost: 160, poses: [POSE.JR_PUNCH_R, POSE.JR_PUNCH_L] }),
    SIG.ball("barrage", "Energy Barrage", { say: "§c§l(a storm of red energy balls)", color: C.red, count: 7, size: 0.8, dmg: 8, spread: 3, cd: 200, cost: 110, pose: POSE.VOLLEY }),
    { id: "barrier", label: "Unbreakable Guard", cd: 520, cost: 90, min: 0, max: 10, weight: 4,
      run(e, s) {  // arms crossed, feet planted: even the heaviest blows break on it
        busy(s, 34); setPose(e, POSE.JR_GUARD); announce(e, "§c§lYour strength is not enough.");
        every(3, 11, () => {
          if (!e.isValid) return false;
          s.braceUntil = now() + 5;
          ring(e.dimension, V.up(e.location, 1), 1.3, C.red, 12, 0.2);
        });
        later(34, () => { if (e.isValid) setPose(e, 0); });
      } },
    SIG.beam("fullblast", "Full Power Blast", { cond: G(1), say: "§4§lDisappear.", color: C.red, width: 2.4, dmg: 140, charge: 12, cd: 520, cost: 380, pose: POSE.JR_BLAST, fire: POSE.JR_BLAST }),
  ],
};

const GOKU_BLACK = {
  name: "Goku Black", color: "§d", energy: 1200, regen: 20, energyName: "§dKI",
  dodge: () => 0.14,
  forms: [{ label: "Goku Black", power: 300 }, { label: "Super Saiyan Rose", power: 630, aura: V21A.rose }],  // about Super Saiyan Blue
  thresholds: [0.75], transformCd: 120, formSound: [null, "beacon.power"],
  noChase: true,  // he savours the fight in base form until he is pushed: Rose answers a stronger form or real damage
  abilities: [
    SIG.beam("blackkame", "Black Kamehameha", { say: "§d§lKamehameha. §7— in black and rose", color: V21A.rose, aura: V21A.rose, width: 2.2, dmg: 120, charge: 14, cd: 460, cost: 300, pose: POSE.GB_KAME, fire: POSE.GB_KAME_FIRE }),
    { id: "lasso", label: "Divine Lasso", cd: 260, cost: 120, min: 2, max: 14, weight: 5,
      run(e, s, t) {  // a lash of ki that binds the mortal where he stands
        busy(s, 16); setPose(e, POSE.GB_LASSO); announce(e, "§d§lDivine Lasso.");
        every(4, 3, () => { if (e.isValid && alive(t)) whipLash(e, t, V21A.rose, 9 * powerOf(e) / 100, { bend: 1.8 }); });
        later(10, () => { if (alive(t)) { bindTarget(t, 24); ring(t.dimension, V.up(t.location, 1), 1.0, V21A.rose, 16, 0.25); } });
        later(16, () => { if (e.isValid) setPose(e, 0); });
      } },
    SIG.strike("holywrath", "Holy Wrath", { cond: G(1), say: "§d§lHoly Wrath! §7— a scythe of rose ki", color: V21A.rose, blade: true, size: 2.4, hits: 3, dmg: 12, finisher: 34, poses: [POSE.GB_SCYTHE, POSE.GB_SCYTHE_BACK, POSE.GB_SCYTHE], launch: 1.8, cd: 300, cost: 200 }),
    SIG.slash("roseslash", "Rose Blade", { cond: G(1), say: "§d§lBe judged.", color: V21A.rose, count: 2, dmg: 30, size: 2.4, cd: 260, cost: 160, poses: [POSE.GB_SCYTHE, POSE.GB_SCYTHE_BACK] }),
    SIG.strike("kiblade", "Ki Blade", { say: "§5§lA blade of ki.", color: C.galick, blade: true, hits: 2, dmg: 14, poses: [POSE.GB_BLADE, POSE.GB_SCYTHE_BACK], cd: 180, cost: 80 }),
    itFlicker("teleport", "Teleport", "§d§l(gone)", V21A.rose, 16),
  ],
};

const SAITAMA = {
  name: "Saitama", color: "§e", energy: 2400, regen: 44, energyName: "§eHERO",
  dodge: (e) => (formOf(e) === 1 ? 0.3 : 0.2),
  // below Gojo (100/115) and every Dragon Ball fighter (Goku base 170); he only gets serious at half health or vs someone stronger
  forms: [{ label: "Caped Baldy", power: 86 }, { label: "Serious", power: 100, aura: C.white }],
  thresholds: [0.5], transformCd: 200, formSound: [null, "random.anvil_land"],
  abilities: [
    SIG.strike("normalpunch", "Normal Punch", { say: "§e§lNormal Punch.", color: C.white, blast: true, hits: 1, dmg: 42, launch: 2.4, cd: 150, cost: 60, poses: [POSE.ST_PUNCH], weight: 7 }),
    SIG.strike("cnp", "Consecutive Normal Punches", { say: "§e§lConsecutive Normal Punches.", color: C.white, hits: 6, dmg: 7, finisher: 26, cd: 220, cost: 120, poses: [POSE.ST_CNP, POSE.ST_CNP, POSE.ST_CNP, POSE.ST_CNP, POSE.ST_CNP, POSE.ST_PUNCH] }),
    { id: "seriouspunch", label: "Serious Punch", cd: 700, cost: 500, min: 0, max: 16, weight: 7, cond: G(1),
      run(e, s, t) {  // one serious punch: a wide, short wall of force that splits the sky
        busy(s, 30); face(e, aim(t)); setPose(e, POSE.ST_WINDUP); announce(e, "§e§lKiller Move: §f§lSerious Series — §c§lSerious Punch.");
        const dim = e.dimension;
        later(10, () => {
          if (!e.isValid) return;
          setPose(e, POSE.ST_SERIOUS);
          beam(e, alive(t) ? t : e, { color: C.white, width: 6, length: 18, dmg: 150 * powerOf(e) / 100, carve: 2, blast: 5, ticks: 5 });
          shake(dim, e.location, 0.8, 0.8); sound(dim, "random.explode", e.location, 1.6, 0.5);
          later(14, () => { if (e.isValid) setPose(e, 0); });
        });
      } },
    { id: "sidehops", label: "Serious Side Hops", cd: 300, cost: 160, min: 0, max: 18, weight: 5, cond: G(1),
      run(e, s, t) {  // left, right, left, right — so fast the afterimages fill the field
        busy(s, 30); setPose(e, POSE.ST_HOP); announce(e, "§e§lSerious Side Hops.");
        every(3, 7, (i) => {
          if (!e.isValid || !alive(t)) return false;
          afterimage(e); teleportNear(e, t, i % 2 === 0, 3.2); face(e, aim(t));
          if (i === 6) {
            teleportNear(e, t, true, 1.2); setPose(e, POSE.ST_PUNCH);
            deal(e, t, 36 * powerOf(e) / 100); fx(t.dimension, "flash", aim(t), C.white, 2.6, 0.2); launch(e, t, 2);
            later(6, () => { if (e.isValid) setPose(e, 0); });
          }
        });
      } },
    { id: "tableflip", label: "Serious Table Flip", cd: 420, cost: 220, min: 0, max: 20, weight: 5, cond: G(1),
      run(e, s, t) {  // he flips the ground itself like a table: a wave of earth rolls over everything in front
        busy(s, 24); face(e, aim(t)); setPose(e, POSE.ST_TABLE); announce(e, "§e§lSerious Table Flip.");
        const dim = e.dimension, o = e.location;
        const dir = alive(t) ? V.norm({ x: t.location.x - o.x, y: 0, z: t.location.z - o.z }) : V.norm({ ...e.getViewDirection(), y: 0 });
        const hits = new Set();
        every(2, 8, (i) => {
          if (!e.isValid) return false;
          const p = V.add(o, V.mul(dir, 2 + i * 1.8));
          fx(dim, "shock", V.up(p, 0.1), { red: 0.6, green: 0.5, blue: 0.4 }, 3.4, 0.4); groundTear(dim, p, 1.2);
          hitArea(e, V.up(p, 0.5), 2.4, 16 * powerOf(e) / 100, hits, { knock: 1.2, lift: 1.0 });
        });
        later(20, () => { if (e.isValid) setPose(e, 0); });
      } },
    SIG.wave("okay", "Ok.", { say: "§e§lOk.", color: C.white, radius: 5, dmg: 20, cd: 260, pose: POSE.ST_OK }),
  ],
};

Object.assign(FIGHTERS, { "ab:gogeta": GOGETA, "ab:jiren": JIREN, "ab:goku_black": GOKU_BLACK, "ab:saitama": SAITAMA });
Object.assign(IQ, { "ab:gogeta": 9, "ab:jiren": 7, "ab:goku_black": 9, "ab:saitama": 6 });
Object.assign(COMBOS, {
  "ab:gogeta": [["jab_r", "jab_l", "rush", "kick_r", "kiburst"], ["blink", "jab_l", "upper", "axe"], ["rush", "kick_l", "kick_r", "kiburst"]],
  "ab:jiren": [["jab_r", "jab_l", "kick_r", "upper"], ["jab_r", "rush", "axe"], ["palm", "jab_l", "kick"]],
  "ab:goku_black": [["jab_r", "chop", "kick_l", "upper"], ["blink", "jab_l", "jab_r", "axe"], ["chop", "rush", "kick_r"]],
  "ab:saitama": [["jab_r"], ["jab_r", "jab_l"], ["kick", "jab_r"]],  // casual: a blow or two, no flourish
});
Object.assign(HIT_COLOR, { "ab:gogeta": C.kiYellow, "ab:jiren": C.red, "ab:goku_black": V21A.rose, "ab:saitama": C.white });
Object.assign(TRANSFORM_LINES, {
  "ab:gogeta": [null, "§e§lSuper Saiyan. §7— the fusion's golden power", "§b§lSuper Saiyan Blue... §7I am Gogeta!"],
  "ab:jiren": [null, "§4§l(the ground splits as his true power erupts) §c§lFull Power."],
  "ab:goku_black": [null, "§d§lSuper Saiyan Rose. §7— beautiful, isn't it?"],
  "ab:saitama": [null, "§e§lOkay. §7Serious mode."],
});
CALM.add("ab:saitama");  // he never screams to power up
const V21A_EGGS = ["ab:gogeta_spawn_egg", "ab:jiren_spawn_egg", "ab:goku_black_spawn_egg", "ab:saitama_spawn_egg"];
// ===== end v2.1 batch A =====

function combo(e, s, t) {
  const list = COMBOS[e.typeId];
  const seq = COMBO_PICK[e.typeId]?.(e, s, t, list) ?? list[Math.floor(Math.random() * list.length)];
  let delay = 0;
  seq.forEach((k, i) => {
    const mv = MOVES[k];
    const last = i === seq.length - 1;
    later(delay + 1, () => comboStep(e, t, mv, last));
    delay += mv.t;
  });
  busy(s, delay + 4);
  s.followUntil = now() + delay + 24; s.followTarget = t.id;  // ...then a signature move to finish the chain
  later(delay + 2, () => { if (e.isValid) setPose(e, 0); });
}

function afterimage(e) {
  fx(e.dimension, "aura", e.location, C.white, 0.9, 0.35, { count: 10 * fxLevel(), speed: 0 });
  if ((lastWhoosh.get(e.id) ?? -99) + 8 > now()) return;  // a rush of blinks is one whoosh, not a buzz
  lastWhoosh.set(e.id, now());
  sound(e.dimension, "ab.whoosh", e.location, 0.9, 0.9 + Math.random() * 0.3);
}
const lastWhoosh = new Map();

// Visual impact: star flash, speed-line streaks, sparks; strong hits add a shockwave ring and camera shake.
function impact(e, t, strong, color, mv) {
  const dim = t.dimension;
  const c = V.add(aim(t), V.mul(V.norm(V.sub(aim(e), aim(t))), 0.45));
  fx(dim, "flash", c, C.white, strong ? 2.6 : 1.3, strong ? 0.22 : 0.14);
  fx(dim, "flash", c, color, strong ? 1.8 : 0.9, 0.18);
  fx(dim, "streak", c, color, strong ? 1.5 : 0.9, 0.35, { count: Math.ceil((strong ? 16 : 7) * fxLevel()), speed: strong ? 11 : 7 });
  burst(dim, c, color, strong ? 14 : 6, strong ? 5 : 3, 0.22, 0.3);
  if (strong) {
    shake(dim, c, 0.18, 0.2);
  }
  if (mv?.ground) {
    // the user (2.9.8): no 2D ring or crack under a heavy blow
    fx(dim, "aura", t.location, { red: 0.4, green: 0.37, blue: 0.33 }, 1.2, 1.0, { count: 14 * fxLevel(), speed: 1 });
  }
  sound(dim, "random.anvil_land", c, 0.18, 2);
}

// Swing trails: an arc of light where the fist / leg travels.
// Mahoraga's sword trail: the arc swept by the blade (shoulder to tip) as the arm comes down, drawn over four ticks.
function mahoragaTrail(v, t) {
  const dim = v.dimension, k = MAHORAGA_SIZE / 16;  // model units -> blocks at Mahoraga's size
  const fwd = V.norm({ x: t.location.x - v.location.x, y: 0, z: t.location.z - v.location.z });
  const side = sideOf(fwd);
  const shoulder = V.add(V.up(v.location, 37 * k), V.mul(side, -10.6 * k));
  every(1, 4, (i) => {
    for (let j = 0; j < 5; j++) {
      const th = (165 - (i * 5 + j) * 8) * Math.PI / 180;  // from overhead down to the front
      const dir = V.add(V.mul({ x: 0, y: -1, z: 0 }, Math.cos(th)), V.mul(fwd, Math.sin(th)));
      for (const r of [20, 28, 36, 42]) {
        const p = V.add(shoulder, V.mul(dir, r * k));
        fx(dim, "orb", p, r > 30 ? C.white : C.silver, r > 30 ? 0.9 : 0.6, 0.35);
      }
    }
  });
  sound(dim, "mob.phantom.swoop", v.location, 1, 0.6);
}
// Super Saiyan 2 / 3 lightning: short jagged bolts flickering round the body (blue-white), several a second.
function saiyanLightning(e, col = C.kameBlue) {
  const dim = e.dimension;
  const a = Math.random() * Math.PI * 2, r = 0.5 + Math.random() * 0.5;
  let p = V.add(e.location, { x: Math.cos(a) * r, y: 0.3 + Math.random() * 1.8, z: Math.sin(a) * r });
  for (let k = 0; k < 5; k++) {  // a zig-zag bolt
    const q = V.add(p, { x: (Math.random() - 0.5) * 0.5, y: 0.22 + Math.random() * 0.15, z: (Math.random() - 0.5) * 0.5 });
    for (let j = 1; j <= 2; j++) fx(dim, "orb", V.add(p, V.mul(V.sub(q, p), j / 2)), k % 2 ? C.white : col, 0.16, 0.12);
    p = q;
  }
}
function swingArc(e, t, kind, color) {
  if (!kind || kind === "punch") {
    const { pos, dir } = handPos(e, t);
    for (let k = 0; k < 4; k++) fx(e.dimension, "orb", V.add(pos, V.mul(dir, k * 0.35)), color, 0.35 - k * 0.05, 0.18);
    return;
  }
  const base = V.up(e.location, kind === "up" ? 1.2 : kind === "down" ? 1.6 : 0.9);
  const fwd = V.norm({ x: t.location.x - e.location.x, y: 0, z: t.location.z - e.location.z });
  const side = sideOf(fwd);
  const pts = [];
  for (let k = 0; k <= 10; k++) {
    const a = (k / 10) * Math.PI;
    let p;
    if (kind === "left" || kind === "right") {
      const sgn = kind === "left" ? 1 : -1;
      p = V.add(base, V.add(V.mul(side, Math.cos(a) * 1.3 * sgn), V.mul(fwd, Math.sin(a) * 1.3)));
    } else if (kind === "down") {
      p = V.add(base, V.add(V.mul(fwd, Math.sin(a) * 1.3), { x: 0, y: Math.cos(a) * 1.4, z: 0 }));
    } else {
      p = V.add(base, V.add(V.mul(fwd, Math.sin(a) * 1.2), { x: 0, y: -Math.cos(a) * 1.1, z: 0 }));
    }
    pts.push(p);
  }
  // the trail is drawn along the path over three ticks, following the limb or blade like an anime smear
  every(1, 3, (i) => {
    if (!e.isValid) return false;
    for (let k = i * 4; k < Math.min(pts.length, i * 4 + 4); k++) {
      fx(e.dimension, "orb", pts[k], color, 0.5 - i * 0.05, 0.3);
      fx(e.dimension, "orb", pts[k], C.white, 0.24, 0.22);
      if (k > 0) fx(e.dimension, "orb", V.add(pts[k], V.mul(V.sub(pts[k - 1], pts[k]), 0.5)), color, 0.38, 0.25);
    }
  });
}

// The blade streak drawn across the target follows the cut: X for the cross-cut, vertical for the cleave,
// flat for the sweep, the opposite diagonal for the rising cut, alternating diagonals in a flurry.
const CUT_ROLLS = { 1: () => [45, -45], 28: () => [-35], 37: () => [90], 38: () => [0], 43: () => [-55], 44: (h) => [h % 2 ? -35 : 35], 45: () => [0] };
function comboStep(e, t, mv, last) {
  if (!e.isValid || !alive(t)) { if (e.isValid) setPose(e, 0); return; }
  if (mv.tp) {
    afterimage(e);
    teleportNear(e, t, mv.tp === "behind", 1.3);
    return;
  }
  if (mv.stance) {  // a change of stance, no blow (Mahoraga drawing or sheathing its sword)
    face(e, aim(t)); setPose(e, mv.pose); mv.stance(e);
    return;
  }
  if (last) setExpr(e, 1, 12);  // battle cry on the finisher
  const d = V.dist(e.location, t.location);
  if (d > 2.3) {  // dash in (a fast step, not a teleport)
    afterimage(e);
    const n = V.norm(V.sub(t.location, e.location));
    try { e.tryTeleport(V.sub(t.location, V.mul({ x: n.x, y: 0, z: n.z }, 1.6)), { checkForBlocks: true, facingLocation: aim(t) }); } catch (err) { /* ignore */ }
  }
  face(e, aim(t));
  setPose(e, mv.pose);
  const pw = powerOf(e) / 100;
  const color = mv.sword && e.typeId === "ab:yuji_final" ? C.white : (HIT_COLOR[e.typeId] ?? C.white);  // Final Yuji's cut: black and white, no red
  const hits = mv.hits ?? 1;
  for (let h = 0; h < hits; h++) {
    later(h * 2 + (mv.at ?? 1), () => {  // mv.at: a heavier wind-up lands later (Mahoraga)
      if (!alive(t) || !e.isValid) return;
      if (mv.ki) {
        fx(e.dimension, "orb", aim(t), C.bigBang, 2.2, 0.3);
        burst(e.dimension, aim(t), C.bigBang, 30, 6, 0.5, 0.6);
        sound(e.dimension, "mob.wither.shoot", t.location, 1, 1.4);
      }
      deal(e, t, mv.dmg * pw * (last ? 1.3 : 1));
      swingArc(e, t, mv.arc, color);
      if (mv.sword && SWORDSMEN.has(t.typeId) && Math.random() < 0.2) {  // blade lock between two swordsmen
        const c = V.add(aim(e), V.mul(V.sub(aim(t), aim(e)), 0.5));
        fx(e.dimension, "flash", c, C.white, 2.6, 0.2);
        fx(e.dimension, "streak", c, C.kiYellow, 1.4, 0.35, { count: 16, speed: 9 });
        sound(e.dimension, "random.anvil_land", c, 0.6, 1.6);
        announce(e, "§f§lBlade lock!");
        const n2 = V.norm(V.sub(t.location, e.location));
        try { e.applyKnockback({ x: -n2.x * 0.8, z: -n2.z * 0.8 }, lowLift(0.15)); } catch (err) { /* ignore */ }
        try { t.applyKnockback({ x: n2.x * 0.8, z: n2.z * 0.8 }, lowLift(0.15)); } catch (err) { /* ignore */ }
      }
      // the user (2.9.12): a plain sword cut (no technique) shows its painted streak only now and then - on the
      // finishing or heavy cut, and about one plain cut in three; techniques keep theirs every time
      if (mv.sword && (last || mv.strong || Math.random() < 0.33)) {
        const sd = V.norm(V.sub(aim(t), aim(e)));
        for (const roll of CUT_ROLLS[mv.pose]?.(h) ?? [35]) {
          const sc = e.typeId === "ab:tanjiro" ? (formOf(e) ? C.fire : C.kameBlue) : (formOf(e) && (e.typeId === "ab:zoro" || e.typeId === "ab:ichigo") ? C.haki : color);
          const v = slashVfx(t.dimension, aim(t), sd, sc, 1.0, roll, e.typeId === "ab:tanjiro" ? undefined : CUT_SKIN[e.typeId]);  // each swordsman's own painted cut
          later(4, () => killVfx(v));
        }
      }
      impact(e, t, mv.strong || last, color, mv);
      const n = V.norm(V.sub(t.location, e.location));
      const kb = mv.kb * (last ? 1.8 : 1);
      try { t.applyKnockback({ x: n.x * kb, z: n.z * kb }, lowLift(Math.max(0, mv.lift ?? 0.08))); } catch (err) { /* ignore */ }
      if (isFighter(t) && !last) { const ts = state(t); ts.stunUntil = Math.max(ts.stunUntil, now() + 6); }
      if (last && Math.random() < (BLACK_FLASH[e.typeId] ?? 0)) {
        deal(e, t, 35 * pw);
        fx(e.dimension, "orb_solid", aim(t), C.black, 1.6, 0.4);
        burst(e.dimension, aim(t), C.red, 24, 5, 0.35, 0.45);
        burst(e.dimension, aim(t), C.black, 16, 4, 0.4, 0.45);
        announce(e, "§0§l§kX§r §4§lBlack Flash §0§l§kX");
      }
    });
  }
}



// Transformations climb ONE step at a time, never straight to the last form: a fighter powers up when the
// opponent's current form outclasses theirs (answered quickly), when badly hurt, or after a long even exchange.
// Never in the middle of its own technique or a clash. A clever fighter picks its moment: it powers up while the
// opponent is stunned, committed to a technique or out of reach, or right as a big attack comes in (readIncoming),
// a little earlier than it otherwise would, letting the transformation's aura take the blow.
function tryTransform(e, s, target, tick, defensive = false, stunned = false) {
  const def = FIGHTERS[e.typeId];
  const form = formOf(e);
  if (s.cloneUntil || form >= def.forms.length - 1 || def.thresholds[form] === undefined || tick < s.transformUntil ||
      s.busyUntil - tick > 4 || inClash(e) || !alive(target)) return false;
  const power = powerOf(e), tPower = powerOf(target), hp = hpPct(e);
  const pMine = potentialOf(e), pTheirs = isFighter(target) ? potentialOf(target) : tPower;
  // a fighter far above in potential answers a little early (the opponent's form at 85% of its own), so a sudden
  // jump of the weaker side never catches it a form behind
  const outmatched = tPower > power * (pMine >= CASUAL_GAP * pTheirs ? 0.85 : 1.02);
  const inForm = tick - (s.formSince ?? s.combatSince);
  // Against a near-equal (close full potential) the climb is a duel of its own: each form is held a few seconds and
  // fought in before the next answer, so the transformations are spread over the fight instead of a race in the
  // first ten seconds. Against a far stronger opponent the answer comes at once.
  const nearEqual = Math.max(pMine, pTheirs) / Math.max(1, Math.min(pMine, pTheirs)) < 1.3;
  // Power dynamics: a fighter far above its opponent does not power up for it. Already beyond everything the
  // opponent can ever reach: never. Far above in full potential: only as far as it has to (when the opponent's
  // current form comes close to its own, or it is in real trouble), not just because a few blows landed.
  // facing a far stronger fighter (full potential 1.3x or more above), it climbs its forms quickly, one after the
  // other, as if outmatched — even while the opponent is still holding back in a low form
  const chasing = !nearEqual && pTheirs > pMine && !def.noChase;  // noChase: answers only a stronger CURRENT form (v2.1 batch A)
  const urgent = outmatched || chasing;
  if (stunned && !urgent) return false;
  if (casualVs(e, target)) return false;
  if (pMine >= CASUAL_GAP * pTheirs && !outmatched && hp > 0.3) return false;
  // ...but a starting form far below the opponent's (Denji before the cord, Gon before the Vow) is answered at once
  // a gate form (Super Saiyan God) is always held long enough to be seen and fought in
  // between near-equals each form is fought in for a few seconds even when the opponent's current form is far ahead
  // (its techniques get their turn); only once badly hurt does the answer come quicker
  // far behind a much stronger opponent the climb is quick, but every form is still seen: its flare (~1.5 s until the
  // new form appears) and a second in it, about 2.5 s per form
  const hold = def.forms[form]?.gate ? 140 : urgent ? (nearEqual ? (tPower < power * 1.6 || hp > 0.55 ? 100 : 40) : 20) : 100;
  const thr = def.thresholds[form] + (defensive ? 0.12 : 0);
  // the next step of a quick climb is due in a moment: no new technique in between (see the AI loop), so it is not
  // pushed back by seconds
  if (urgent && !defensive && !stunned && inForm < hold && hold - inForm <= 10 && tick - s.combatSince > 20) { s.climbAt = tick + hold - inForm; return false; }
  if (!(tick - s.combatSince > (urgent ? 20 : 40) && inForm >= hold && (urgent || tick >= s.nextTransform) &&
      (urgent || hp < thr || (inForm > 400 && tPower > power * 0.8)))) { if (!defensive) s.wantFormAt = undefined; return false; }
  const iq = iqOf(e);
  if (!defensive && !urgent && iq >= 5) {  // wait (a few seconds at most) for a safe moment
    const ts = isFighter(target) ? state(target) : undefined;
    const safe = !ts || tick < ts.stunUntil || ts.busyUntil - tick > 8 || V.dist(e.location, target.location) > 7 || hp < thr - 0.15;
    s.wantFormAt ??= tick;
    if (!safe && tick - s.wantFormAt < 20 + 6 * iq) return false;
  }
  // Every transformation goes ONE step at a time, never skipping a form, whatever the opponent: against a far
  // stronger one the steps simply come quicker (see hold). Designed branches go through nextForm: Luffy's Gear 3
  // steps into one of his three Gear 4 forms (picked at random), and from any of them to Gear 5.
  const next = def.nextForm ? def.nextForm(form) : form + 1;
  if (next <= form || next >= def.forms.length) return false;  // never a step down (or sideways) by accident
  s.wantFormAt = undefined;
  s.formSince = tick;
  const nf = def.forms[next];
  transform(e, s, next, nf.label, nf.aura ?? C.white, def.formSound[next]);
  return true;
}

// ------------------------------------------------------------------ fight rhythm: power dynamics and footwork
// How hard a fighter has to try. Far above everything its opponent can ever reach (its CURRENT power at least
// CASUAL_GAP x the opponent's full potential), a fighter does not exert itself: it does not transform, drops the
// fighting stance (its idle shows whenever it stands: arms crossed, a hand on the hip), walks in calmly, lands single
// effortless blows instead of combos and keeps its big techniques for the finish, so the fight is over quickly.
// Anyone closer than that goes all out (near-equals: a long, intense fight with every form and signature move).
const CASUAL_GAP = 1.4;
function casualVs(e, t) {
  if (!t || !isFighter(t) || !isFighter(e) || isBoss(e) || isBoss(t)) return false;
  return powerOf(e) >= CASUAL_GAP * Math.max(potentialOf(t), powerOf(t));
}
function setStance(e, s, on) {
  if (s.stance === on) return;
  s.stance = on;
  try { e.setProperty("ab:stance", on); } catch (err) { /* ignore */ }
}
// A burst of speed straight at the opponent, stopping `gap` blocks in front of it (an afterimage left behind).
function dashIn(e, t, gap) {
  const d = V.norm({ x: t.location.x - e.location.x, y: 0, z: t.location.z - e.location.z });
  afterimage(e);
  try { e.tryTeleport(V.sub(t.location, V.mul(d, gap)), { checkForBlocks: true, facingLocation: aim(t) }); } catch (err) { /* ignore */ }
}
// A short exchange: one to three blows taken from the fighter's own combo strings (so swordsmen cut, Frieza lashes
// with his tail...). A strong blow at the end knocks the opponent back.
function exchange(e, s, t, n) {
  const list = COMBOS[e.typeId];
  if (!list) return false;
  const seq = list[Math.floor(Math.random() * list.length)].filter((k) => MOVES[k] && !MOVES[k].tp && !(MOVES[k].hits > 1));
  if (!seq.length) return false;
  const i0 = Math.floor(Math.random() * Math.max(1, seq.length - n + 1));
  const part = seq.slice(i0, i0 + n);
  let delay = 0;
  part.forEach((k, i) => {
    const mv = MOVES[k];
    const last = i === part.length - 1 && !!mv.strong;
    later(delay + 1, () => { if (e.isValid && alive(t) && now() >= state(e).stunUntil) comboStep(e, t, mv, last); });
    delay += mv.t + 2;
  });
  busy(s, delay + 3);
  s.lastStrike = now();
  later(delay + 2, () => { if (e.isValid && now() >= state(e).busyUntil - 1) setPose(e, 0); });
  return true;
}
// One effortless blow from a fighter taking it easy: a flick, a jab, an open palm - and often the opponent flies.
function casualBlow(e, s, t) {
  const pose = [POSE.FLICK_R, 5, POSE.PALM][Math.floor(Math.random() * 3)];
  face(e, aim(t)); setPose(e, pose); busy(s, 10);
  later(2, () => {
    if (!alive(t) || !e.isValid) return;
    deal(e, t, 34 * powerOf(e) / 100);  // little effort, but a blow from far above lands hard
    impact(e, t, true, HIT_COLOR[e.typeId] ?? C.white);
    if (Math.random() < 0.5) launch(e, t, 1);
  });
  later(8, () => { if (e.isValid && now() >= state(e).busyUntil - 2) setPose(e, 0); });
}
// Footwork: what a free fighter does on a beat that does not go to a combo or a technique, so it is never left
// standing about. Brawlers press in and trade blows; ranged fighters hold their distance and circle; everyone slips
// aside, feints, or gets the guard up now and then. Spaced out (about one move a second) so the fight stays readable.
function footwork(e, s, t, ctx, style, iq, casual) {
  const tick = now();
  if (tick < (s.cd.foot ?? 0)) return;
  const d = ctx.dist, r = Math.random();
  if (casual) {  // a calm walk, now and then simply there in front of the opponent; a single blow once in reach
    s.cd.foot = tick + 18 + Math.floor(Math.random() * 14);
    slow(e, 30, 1);
    if (d > 7 && r < 0.35) { dashIn(e, t, 2); busy(s, 3); } else if (d <= 3.4) casualBlow(e, s, t);
    return;
  }
  s.cd.foot = tick + Math.max(10, 24 - 2 * iq + Math.floor(Math.random() * 10));
  const ranged = style >= RANGED_STYLE;
  const want = ranged ? 9 : 2;
  if (d > want + 4) {  // too far: dash in; a brawler goes straight into a blow, a ranged fighter stops at its range
    dashIn(e, t, ranged ? want : 1.8);
    if (ranged) busy(s, 3); else exchange(e, s, t, 1 + (r < 0.5 ? 1 : 0));
    return;
  }
  if (ranged && d < 4 && r < 0.5) { hopBack(e, t, 5 + Math.random() * 2); busy(s, 3); return; }  // make room
  if (ranged && d > 4) { sidestep(e, t, 2.5 + Math.random()); busy(s, 3); return; }               // circle at range
  if (r < 0.45) { exchange(e, s, t, 1 + Math.floor(Math.random() * 3)); return; }                // trade blows
  if (r < 0.7) {  // circle to the flank and strike from the side
    sidestep(e, t, 2.2); busy(s, 4);
    later(3, () => { if (e.isValid && alive(t) && now() >= s.stunUntil) exchange(e, s, t, 1); });
    return;
  }
  if (r < 0.85) {  // feint: hop back, then come straight back in with a blow
    hopBack(e, t, 3); busy(s, 8);
    later(6, () => { if (e.isValid && alive(t) && now() >= s.stunUntil) { dashIn(e, t, 1.8); exchange(e, s, t, 1); } });
    return;
  }
  // guard up for a moment, reading the opponent (the braced guard takes the next blow)
  s.braceUntil = tick + 14; setPose(e, POSE.BLOCK); busy(s, 8);
  later(10, () => { if (e.isValid && now() >= state(e).busyUntil) setPose(e, 0); });
}

// ------------------------------------------------------------------ fighter brain
function updateFighter(e, tick) {
  const def = FIGHTERS[e.typeId];
  if (!def) return;
  const s = state(e);
  if (s.cloneUntil && tick >= s.cloneUntil) { poof(e); return; }
  updateConstruct(e, s);
  s.energy = Math.min(def.energy, s.energy + def.regen / 4);
  const team = teamOf(e);
  if (team && inCountdown()) {  // waiting for the countdown: stand ready, facing the enemy, no moves yet
    const foe = nearestEnemy(e, team, 64);
    if (foe) face(e, foe.location);
    setStance(e, s, !!foe && !casualVs(e, foe));  // a fighter with nobody to face stays relaxed
    slow(e, 6, 255);
    s.busyUntil = Math.max(s.busyUntil, FIGHT_HOLD_UNTIL);
    return;
  }

  if (def.infinity) {
    // once it has run dry, Infinity stays down until enough cursed energy is back for his techniques too (it used to
    // flicker on and off at the edge, leaving him nothing for anything else for the rest of the fight)
    const on = s.energy > (e.hasTag("ab_infinity") ? 60 : 240) && tick >= s.burnoutUntil && tick >= s.infinityBrokenUntil;
    if (on && !e.hasTag("ab_infinity")) e.addTag("ab_infinity");
    if (!on && e.hasTag("ab_infinity")) e.removeTag("ab_infinity");
    if (on && team) s.energy -= 1.5;
  }
  if (s.kaiokenUntil > tick && onBeat(20)) deal(undefined, e, 2);
  if (e.typeId === "ab:gohan" && !s.enraged && team && hpPct(e) < 0.25) {  // his hidden power, unleashed by anger
    s.enraged = true;
    const h = health(e); if (h) try { h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + h.effectiveMax * 0.06)); } catch (err) { /* ignore */ }
    fx(e.dimension, "shock", e.location, C.gold, 9, 0.6); fx(e.dimension, "aura", e.location, C.white, 2, 0.9, { count: 50, speed: 4 });
    shake(e.dimension, e.location, 0.4, 0.5); setExpr(e, 1, 30); sound(e.dimension, "mob.enderdragon.growl", e.location, 0.6, 1.2);
  }
  if (e.typeId === "ab:rengoku" && !s.ablaze && team && hpPct(e) < 0.2) {  // "Set your heart ablaze!" — his last stand
    s.ablaze = true;
    const h = health(e); if (h) try { h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + h.effectiveMax * 0.08)); } catch (err) { /* ignore */ }
    fx(e.dimension, "shock", e.location, C.fire, 8, 0.6); ring(e.dimension, V.up(e.location, 0.3), 3, C.fire, 30, 0.6);
    fx(e.dimension, "aura", e.location, C.fire, 1.8, 0.8, { count: 40, speed: 3 }); setExpr(e, 1, 30);
    sound(e.dimension, "mob.blaze.shoot", e.location, 1, 0.6);
  }
  aura(e, s, def);
  if (e.typeId === "ab:whis" && team && onBeat(10)) {  // Whis remembers the last three seconds, for his Temporal Do-Over
    const pos = [];
    try { for (const x of e.dimension.getEntities({ location: e.location, maxDistance: 40 })) if (isFighter(x) && canHit(e, team, x)) pos.push([x.id, { ...x.location }]); } catch (err) { /* ignore */ }
    const h = health(e);
    (s.whisHist ??= []).push({ hp: h ? h.currentValue : 0, pos });
    if (s.whisHist.length > 7) s.whisHist.shift();
  }
  if (team) {  // inside the arena the ring wall holds: a fighter knocked to the wall is kept in the ring
    const a = arenaAt();
    if (a && a.dim === e.dimension.id) {
      const dx = e.location.x - a.x, dz = e.location.z - a.z, d = Math.hypot(dx, dz);
      if (d > ARENA.R - 1.2 && d < ARENA.OUT + 10) {
        const k = (ARENA.R - 2.4) / d;
        try { e.teleport({ x: a.x + dx * k, y: Math.max(a.y, Math.min(e.location.y, a.y + 6)), z: a.z + dz * k }); } catch (err) { /* ignore */ }
      }
    }
  }
  if (s.expr && tick >= s.exprUntil) {
    s.expr = 0;
    try { e.setProperty("ab:expr", 0); } catch (e2) { /* ignore */ }
  }
  if (e.typeId === "ab:gojo" && formOf(e) === 1 && team && onBeat(50)) {  // the Six Eyes glint
    try {
      const hp = e.getHeadLocation(), vd = e.getViewDirection();
      fx(e.dimension, "flash", { x: hp.x + vd.x * 0.32, y: hp.y + 0.05, z: hp.z + vd.z * 0.32 }, C.blue, 0.35, 0.2);
    } catch (err) { /* ignore */ }
  }
  // A melee blow, a flurry or a block whose "back to guard" got skipped (stunned or busy at that moment: the brain
  // returns early below) must not stay set: the arms would hang in the air while the fighter walks about.
  if (s.pose && MELEE_POSES.has(s.pose) && tick - (s.poseAt ?? 0) > 24 && !inClash(e)) setPose(e, 0);
  if (!s.expr && onBeat(70) && team) {  // worn out: below 20% health the fighter winces and staggers now and then
    const hh = health(e);
    if (hh && hh.currentValue < hh.effectiveMax * 0.2) setExpr(e, 2, 10);
  }

  if (!team) return;
  if (tick < s.stunUntil) {
    if (onBeat(10)) ring(e.dimension, V.up(e.location, 2.2), 0.5, C.white, 6, 0.15);
    // far behind a stronger opponent, it bursts out of the stun into its next form (only then: see tryTransform)
    if (onBeat(4)) { const t0 = nearestEnemy(e, team, 48); if (t0) tryTransform(e, s, t0, tick, false, true); }
    return;
  }
  const target = nearestEnemy(e, team, 48);
  if (!target) {  // nobody in sight: an enemy further off (knocked away, lost behind blocks) is hunted down
    if (onBeat(20) && tick >= s.busyUntil && seekFarEnemy(e, team)) return;
    // nobody left to fight at all (a lone fighter waiting for an opponent, or the last one standing): it relaxes
    // into its idle instead of holding the fighting stance with its fists up
    if (tick - s.lastCombat > 30) setStance(e, s, false);
    return;
  }
  if (tick - s.lastCombat > 100) { s.combatSince = tick; s.nearSince = tick; }
  s.lastCombat = tick;
  // Power dynamics: far above everything the opponent can reach, a fighter does not exert itself (see casualVs)
  const casual = casualVs(e, target);
  setStance(e, s, !casual);
  // A technique cut short (knocked out of it, its pose reset by a hit) must not leave the fighter rooted to the spot,
  // arms down, until the technique's timer runs out: after a moment it is free to move and fight again.
  if (tick < s.busyUntil && tick < (s.rootedUntil ?? 0) && !s.pose && !inClash(e) && tick >= (s.transformUntil ?? 0)) {
    s.stallSince ??= tick;
    if (tick - s.stallSince >= 5) { s.busyUntil = tick; unroot(e, s); s.stallSince = undefined; }
  } else s.stallSince = undefined;
  LAST_FIGHT_ACTION = tick;  // a fight is on (a lone winner standing around afterwards does not count)
  const ctx = { dist: V.dist(e.location, target.location), power: powerOf(e), tPower: powerOf(target), hp: hpPct(e),
    targetType: target.typeId, adaptTotal: Object.values(s.adapt ?? {}).reduce((a, b) => a + b, 0) };
  // ground made since the last beat (to catch a fighter whose walk got nowhere, below)
  const stepped = s.lastPos ? Math.hypot(e.location.x - s.lastPos.x, e.location.z - s.lastPos.z) : 1;
  s.lastPos = { x: e.location.x, z: e.location.z };
  if (tryTransform(e, s, target, tick)) return;
  if (tick < s.busyUntil) { s.stillSince = tick; return; }
  if (petSwat(e, s, team, tick)) return;  // a companion of the other side mauling it: now and then it turns on it
  if (tick < (s.climbAt ?? 0)) return;  // gathering itself for the next form, due in a moment
  // a pose whose reset was skipped (the fighter was busy at that moment) must not stay frozen: arms held out, standing still
  if (s.pose && tick - (s.poseAt ?? 0) > 16) setPose(e, 0);
  // Never stuck in front of the opponent either: out of reach (a ranged fighter: out of its range) and no ground made
  // for a second - its path blocked by a crater, a ledge, a wall - it dashes in instead of standing there.
  if (stepped > 0.25 || ctx.dist <= (styleOf(e) >= RANGED_STYLE ? 12 : 3.2)) s.stillSince = tick;
  else if (tick - (s.stillSince ?? tick) >= 20 && !inGiantNow(e)) {
    s.stillSince = tick;
    dashIn(e, target, styleOf(e) >= RANGED_STYLE ? 8 : 1.8);
    busy(s, 3);
    return;
  }
  // Never stuck at a distance: a fighter that has not got within reach for a few seconds (lost its path, walled
  // off, knocked far away) closes the gap in a flash.
  if (ctx.dist <= 12 || s.nearSince === undefined) s.nearSince = tick;
  else if (tick - s.nearSince > 70 && !inGiantNow(e)) {
    s.nearSince = tick;
    afterimage(e);
    teleportNear(e, target, Math.random() < 0.3, 2.5 + Math.random() * 2);
    busy(s, 4);
    return;
  }
  const iq = iqOf(e);
  const ts = isFighter(target) ? state(target) : undefined;
  ctx.opening = !!ts && (now() < ts.stunUntil || (now() < ts.busyUntil && (ts.busyUntil - now()) > 8));
  // Dragon Ball fighters stop to power up when their ki runs low: crouch, yell, aura surging. A clever one does it
  // out of reach or while the opponent is tied up, not right in front of it (unless the ki is nearly gone).
  if (KI_CHARGERS.has(e.typeId) && s.energy < def.energy * 0.2 && tick >= (s.nextCharge ?? 0) &&
      (iq < 6 || ctx.dist > 6 || ctx.opening || s.energy < def.energy * 0.08)) {
    s.nextCharge = tick + 400;
    busy(s, 30); setPose(e, 22); setExpr(e, 1, 30);
    announce(e, `${def.color}§l${def.name} §r§fis charging ki!`);
    const ac = def.forms[clamp(formOf(e), 0, def.forms.length - 1)].aura ?? C.white;
    every(3, 10, () => {
      if (!e.isValid) return false;
      s.energy = Math.min(def.energy, s.energy + def.energy * 0.035);
      fx(e.dimension, "aura", e.location, ac, 1.3, 0.6, { count: 14 * fxLevel(), speed: 2 });
    });
    later(30, () => { if (e.isValid) setPose(e, 0); });
    return;
  }
  ctx.tHp = hpPct(target);
  ctx.tDomain = activeDomains.has(target.id);
  ctx.follow = tick < (s.followUntil ?? 0) && s.followTarget === target.id;
  const style = styleOf(e);
  const inGiant = susLift(e) > 2.5;  // floating in a Susanoo's chest: the Susanoo does the fighting, no fist combos
  // Smart retreat: badly hurt and outclassed up close, a clever fighter breaks off to fight from range.
  if (iq >= 7 && ctx.hp < 0.3 && ctx.tPower > ctx.power && ctx.dist < 5 && tick >= (s.cd.retreat ?? 0) && Math.random() < 0.05 * iq) {
    s.cd.retreat = tick + 220;
    hopBack(e, target, 9);
    return;
  }
  // Spacing: a ranged fighter caught up close by a free opponent slips back to its own range (the sharper it is,
  // the sooner); a brawler left at mid range closes in with a burst of speed and goes straight into a combo.
  if (!s.cloneUntil && !inGiant && !ctx.follow && iq >= 5 && tick >= (s.cd.space ?? 0)) {
    if (style >= RANGED_STYLE && ctx.dist < 3.5 && !ctx.opening && Math.random() < 0.1 + 0.04 * iq) {
      s.cd.space = tick + 200 - 10 * iq;
      hopBack(e, target, 5 + Math.random() * 2);
      busy(s, 4);
      return;
    }
    if (style <= MELEE_STYLE && ctx.dist > 7 && ctx.dist < 20 && !(ts && ts.busyUntil - now() > 8 && ctx.dist > 10) && Math.random() < 0.03 * iq) {
      s.cd.space = tick + 160 - 6 * iq;
      afterimage(e);
      teleportNear(e, target, false, 1.8);
      s.cd.combo = 0;
      ctx.dist = V.dist(e.location, target.location);
    }
  }
  // Up close they still fight with their powers: a combo some of the time, more when the opponent is open. Brawlers
  // reach for their fists more, ranged fighters less (the clever ones would rather make room).
  let comboChance = s.cloneUntil ? 0.7 : ctx.opening ? 0.25 + 0.05 * iq : 0.32;
  if (!s.cloneUntil && iq >= 5) comboChance *= style <= MELEE_STYLE ? 1.2 : style >= RANGED_STYLE ? 0.8 : 1;
  if (ctx.follow && Math.random() < 0.3 + 0.07 * iq) comboChance = 0;  // a combo just ended: the follow-up comes next
  if (casual) comboChance *= 0.15;  // no full combos against a far weaker opponent: single effortless blows (footwork)
  if (!inGiant && ctx.dist <= 6 && tick >= (s.cd.combo ?? 0) && Math.random() < comboChance) {
    s.cd.combo = tick + 50 + Math.floor(Math.random() * 40);
    if (ts && !s.cloneUntil && now() < ts.busyUntil && (ts.lastCombo ?? 0) > now() - 6 && Math.random() < 0.5) { if (!(Math.random() < 0.4 && tryFistClash(e, target, { color: HIT_COLOR[e.typeId] ?? C.white, dmg: 22 * powerOf(e) / 100 }, true))) fistClash(e, target); return; }
    s.lastCombo = now();
    combo(e, s, target);
    return;
  }
  if (s.cloneUntil) return;  // shadow clones only brawl
  // a combo's follow-up does not hesitate (the sharper the fighter, the surer); otherwise now and then (and most of
  // the time for a fighter taking it easy) the beat goes to footwork - closing in, trading blows, slipping aside -
  // instead of a technique. It used to be a plain pause: the fighter just stood there.
  const followNow = ctx.follow && Math.random() < 0.3 + 0.07 * iq;
  if (!followNow && Math.random() < (casual ? (ctx.tHp < 0.3 ? 0.5 : 0.8) : 0.2) && !inGiant) { footwork(e, s, target, ctx, style, iq, casual); return; }
  // Read the fight: when the opponent is winding up a big technique (one that is not a charged beam or ball: those
  // are read at the moment they are released), slip out of its way; once per technique.
  const tAb = ts && ts.curAb && now() - (ts.curAbAt ?? -99) < 30 ? abById(target.typeId, ts.curAb) : undefined;
  if (tAb && !tAb.clash && tAb.cost >= 160 && now() < ts.busyUntil && ctx.dist > 4 && s.readAb !== ts.curAbAt &&
      Math.random() < 0.1 + 0.05 * iq) {
    s.readAb = ts.curAbAt;
    sidestep(e, target, 3.5);
    return;
  }
  const burnt = tick < s.burnoutUntil;
  // Abilities are free to use at any range; close-range ones dash in first.
  const ok = def.abilities.filter((a) => (s.cd[a.id] ?? 0) <= tick && s.energy >= a.cost &&
    !(burnt && a.technique) && (!a.cond || a.cond(e, s, ctx)));
  if (!ok.length) { if (!inGiant) footwork(e, s, target, ctx, style, iq, casual); return; }  // nothing ready: keep fighting
  // the technique that fits the moment; the smarter the fighter, the more surely it picks the best one
  const sharp = 1 + iq / 3;
  // Variety: a technique among the last few picks loses ground to the rest of the kit (applied after the IQ
  // sharpening, so even the sharpest reader mixes in their other signature moves instead of repeating one).
  const recent = (s.recent ??= []);
  const W = new Map(ok.map((a) => {
    const rep = recent.reduce((n, id) => n + (id === a.id ? 1 : 0), 0);
    const fresh = s.lastUsed?.[a.id] === undefined ? 2.5 : 1;  // a signature move not yet shown in this fight comes forward
    // taking it easy: the big techniques stay unused unless it is time to end it (and a domain is never needed)
    const effort = casual && a.cost >= 200 && !isHealAb(a) ? (/domain|shrine/.test(a.id) ? 0.01 : ctx.tHp < 0.3 ? 1 : 0.04) : 1;
    return [a, Math.pow(abilityScore(a, e, s, target, ctx, tick), sharp) * Math.pow(0.4, rep) * fresh * effort];
  }));
  let r = Math.random() * ok.reduce((n, a) => n + W.get(a), 0);
  const pick = ok.find((a) => (r -= W.get(a)) <= 0) ?? ok[0];
  recent.push(pick.id); if (recent.length > 4) recent.shift();
  (s.lastUsed ??= {})[pick.id] = tick;
  s.curAb = pick.id; s.curAbAt = now();  // what it is hitting with (Mahoraga adapts to each technique)
  s.energy -= pick.cost;
  s.cd[pick.id] = tick + pick.cd;
  s.followUntil = 0;
  if (ctx.dist > pick.max) {
    afterimage(e);
    teleportNear(e, target, false, Math.max(1.4, Math.min(pick.max * 0.5, 3)));
    busy(s, 3);
    later(2, () => { if (e.isValid && alive(target)) pick.run(e, s, target, { ...ctx, dist: V.dist(e.location, target.location) }); });
    return;
  }
  pick.run(e, s, target, ctx);
}
// A quick hop straight back from the opponent (an afterimage left behind).
function hopBack(e, from, dist) {
  afterimage(e);
  const away = V.norm({ x: e.location.x - from.location.x, y: 0, z: e.location.z - from.location.z });
  try { e.tryTeleport(V.add(e.location, V.mul(away, dist)), { checkForBlocks: true, facingLocation: aim(from) }); } catch (err) { /* ignore */ }
}

const inGiantNow = (e) => (SASUKES.has(e.typeId) || e.typeId === "ab:madara" || e.typeId === "ab:itachi" || e.typeId === "ab:kakashi") && susLift(e) > 2.5;
function seekFarEnemy(e, team) {
  const far = nearestEnemy(e, team, 128);
  if (!far) return false;
  LAST_FIGHT_ACTION = now();
  const d = V.dist(e.location, far.location);
  const dir = V.norm({ x: far.location.x - e.location.x, y: 0, z: far.location.z - e.location.z });
  afterimage(e);
  try { e.tryTeleport(V.add(e.location, V.mul(dir, Math.min(16, d - 8))), { checkForBlocks: true, facingLocation: aim(far) }); } catch (err) { /* ignore */ }
  return true;
}

// Vanilla mobs put on a team get a simple fighting brain: walk at the nearest enemy and hit it.
const VANILLA_DMG = { "minecraft:warden": 30, "minecraft:iron_golem": 15, "minecraft:ravager": 12, "minecraft:wither": 12,
  "minecraft:ender_dragon": 15, "minecraft:vindicator": 9, "minecraft:piglin_brute": 10, "minecraft:hoglin": 6, "minecraft:zoglin": 6 };
function updateVanilla(e, tick) {
  if (e.typeId === "minecraft:player" || isFighter(e)) return;
  const team = teamOf(e);
  const target = nearestEnemy(e, team, 24);
  if (!target) return;
  const s = state(e);
  const d = V.dist(e.location, target.location);
  if (d > 2.6) {
    const n = V.norm(V.sub(target.location, e.location));
    try { e.applyImpulse({ x: n.x * 0.2, y: 0, z: n.z * 0.2 }); } catch (err) { /* ignore */ }
  } else if (tick >= s.meleeCd) {
    s.meleeCd = tick + 20;
    face(e, aim(target));
    deal(e, target, VANILLA_DMG[e.typeId] ?? 4);
  }
}

// ------------------------------------------------------------------ name tags with health bars
function bar(pct) {
  const n = 20, full = Math.round(clamp(pct, 0, 1) * n);
  const col = pct > 0.6 ? "§a" : pct > 0.3 ? "§e" : "§c";
  return `${col}${"|".repeat(full)}§8${"|".repeat(n - full)}`;
}
function ebar(pct) {
  const n = 12, full = Math.round(clamp(pct, 0, 1) * n);
  return `§b${"|".repeat(full)}§8${"|".repeat(n - full)}`;
}
function teamLabel(team) {
  return team === RED ? "§c[RED] " : team === BLUE ? "§9[BLUE] " : "";
}
function updateTag(e) {
  if (isBoss(e)) { const bt = bossTag(e); if (e.nameTag !== bt) e.nameTag = bt; return; }  // the boss health bar shows this name
  const h = health(e);
  if (!h) return;
  const team = teamOf(e);
  const pct = h.currentValue / h.effectiveMax;
  let text;
  if (isFighter(e)) {
    text = `${team === RED ? "§c" : team === BLUE ? "§9" : "§7"}▌${bar(pct)}`;
    const st = susStage(e);
    if (st > 0) {  // the Susanoo's own health, after his
      const s = state(e), left = clamp(1 - (s.susAbs ?? 0) / SUS_HP[st], 0, 1), n = Math.max(1, Math.round(left * 6));
      text += ` §d${"|".repeat(n)}§8${"|".repeat(6 - n)}`;
    }
  } else if (team) {
    text = `${team === RED ? "§c" : "§9"}▌${bar(pct)}`;
  } else return;
  if (e.nameTag !== text) e.nameTag = text;
}

// ------------------------------------------------------------------ main loop
// The loop runs every 5 ticks. Its periodic jobs count loop beats, not world ticks: after a /reload the world tick
// is no longer a multiple of 5 and `tick % 10 === 0` would never come round (no health bars, no vfx cleanup).
let BEAT = 0;
const onBeat = (ticks) => (BEAT * 5) % ticks === 0;
system.runInterval(() => {
  BEAT++;
  const tick = now();
  for (const id of DIMENSIONS) {
    let dim;
    try { dim = world.getDimension(id); } catch (e) { continue; }
    let fighters = [];
    try { fighters = dim.getEntities({ families: [FIGHTER_FAMILY] }); } catch (e) { continue; }
    for (const f of fighters) {
      try {
        if (!alive(f)) continue;
        updateFighter(f, tick);
        if (onBeat(10)) updateTag(f);
      } catch (e) { warn("fighter", e); }
    }
    // effect entities past their time are removed every second while any are tracked, and a slow sweep every
    // 10 s also catches strays left from before a reload
    if ((vfxAlive.size && onBeat(20)) || onBeat(200)) {
      let vs = [];
      try { vs = [...dim.getEntities({ families: ["ab_vfx"] }), ...dim.getEntities({ families: ["ab_creature"] })]; } catch (e) { /* ignore */ }
      for (const v of vs) { const exp = vfxAlive.get(v.id); if (exp === undefined || exp < tick) { vfxAlive.delete(v.id); try { v.remove(); } catch (e) { /* ignore */ } } }
    }
    if (onBeat(10)) {
      for (const tag of [RED, BLUE]) {
        let list = [];
        try { list = dim.getEntities({ tags: [tag], excludeFamilies: [FIGHTER_FAMILY] }); } catch (e) { continue; }
        for (const v of list) {
          try {
            if (!alive(v)) continue;
            updateVanilla(v, tick);
            if (v.typeId !== "minecraft:player") updateTag(v);
          } catch (e) { warn("vanilla", e); }
        }
      }
    }
  }
  if (onBeat(200)) {  // forget what belongs to entities that are gone (ids are never reused)
    for (const [k, exp] of vfxAlive) if (exp < tick - 200) vfxAlive.delete(k);
    for (const [k, b] of activeBeams) if (b.until < tick) activeBeams.delete(k);
    for (const [k, t] of lastWhoosh) if (t < tick - 100) lastWhoosh.delete(k);
    for (const [k, t] of camBusy) if (t < tick) camBusy.delete(k);
  }
}, 5);

// ------------------------------------------------------------------ damage rules (Infinity, dodges, Ultra Ego, sticks)
function heldItem(p) {
  try { return p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand)?.typeId; } catch (e) { return undefined; }
}
const killing = new Set(); // Kill Stick targets: nothing may save them
world.beforeEvents.entityHurt.subscribe((ev) => {
  try {
    const v = ev.hurtEntity;
    if (killing.has(v.id)) return;
    const src = ev.damageSource.damagingEntity;
    const cause = ev.damageSource.cause;
    if (inCountdown() && isFighter(v)) { ev.cancel = true; return; }  // nobody gets hurt before FIGHT!
    if (src && src.typeId === "minecraft:player") {
      const item = heldItem(src);
      if (item === "ab:team_stick" || item === "ab:kill_stick" || item === "ab:boss_crown" || item === "ab:tournament_trophy") { ev.cancel = true; return; }
    }
    const pet = PETS.get(v.id);
    if (pet) { petHurt(ev, pet, src, cause); return; }
    if (v.hasTag?.("ab_red_pet") || v.hasTag?.("ab_blue_pet")) { ev.cancel = true; return; }  // a companion left from before a reload
    const def = FIGHTERS[v.typeId];
    if (def && cause === EntityDamageCause.fall) { ev.cancel = true; return; }  // fighters land from any height unhurt (leaving a Susanoo)
    if (!def) return;
    if (v.hasTag("ab_clone")) { ev.cancel = true; system.run(() => poof(v)); return; }  // a shadow clone: one hit and it's smoke
    const s = state(v);
    const attackerP = src && src.isValid && isFighter(src) ? powerOf(src) : 0;
    const defenderP = powerOf(v);
    let closeness = 0, paceMul = 1;
    if (attackerP > 0) {
      // Near-equals duel: blows between fighters of about the same full potential land softer, so the fight becomes a
      // long back-and-forth with forms and signature moves on show. The effect fades out by a 1.7x gap in potential:
      // a far weaker fighter still falls in about 5-15 blows.
      const pa = potentialOf(src), pd = potentialOf(v);
      closeness = clamp((CLOSE_GAP - Math.max(pa, pd) / Math.min(pa, pd)) / (CLOSE_GAP - 1), 0, 1);
      paceMul = 1 - (1 - CLOSE_PACE) * closeness;
      // Power decides the fight: a stronger fighter's blows land harder, a weaker one's barely scratch. Between
      // near-equals a form ahead still tells, but less brutally: the other side has its own transformation to answer with.
      ev.damage *= clamp(Math.pow(attackerP / defenderP, 3 - closeness), 0.08, 4 - 1.5 * closeness);
      // ...and between true near-equals (within ~20% potential) the one with the greater full potential keeps a steady
      // edge through the whole duel, whatever the forms, so the stronger usually wins and IQ only tips the closest ones
      const pr = Math.max(pa, pd) / Math.min(pa, pd);
      ev.damage *= Math.pow(pa / pd, 2.5 * clamp((1.2 - pr) / 0.2, 0, 1));
      // the smarter fighter hits the gaps — that counts fully between near equals and fades to nothing once one side is
      // 30% stronger: against a far stronger opponent no amount of cleverness is enough
      const gap = Math.max(attackerP, defenderP) / Math.max(1, Math.min(attackerP, defenderP));
      ev.damage *= 1 + 0.035 * (iqOf(src) - iqOf(v)) * clamp((1.3 - gap) / 0.3, 0, 1);
      if (now() < (s.transformUntil ?? 0)) ev.damage *= 0.25;  // the transformation aura pushes blows back
      ev.damage *= paceMul;
    }
    if (v.typeId === "ab:makima") ev.damage *= 0.75;
    if (v.typeId === "ab:whis" && now() < (s.barrierUntil ?? 0)) {  // the Angelic Barrier: blows ripple off the sphere of light
      ev.damage *= 0.15;
      system.run(() => { if (v.isValid) sphereFx(v.dimension, V.up(v.location, 1), 2.6, C.white, 16, 0.35, "orb", 0.25); });
    }  // her contract with the Prime Minister: her injuries pass to Japanese citizens
    // fighter vs fighter: damage is measured against the pair's own power, so every tier fights at the same pace
    // (near-equals duel ~40-90 s thanks to CLOSE_PACE, a far weaker fighter falls in about 5-15 blows); players and mobs still use TOUGHNESS
    ev.damage /= attackerP > 0 ? Math.sqrt(attackerP * defenderP) / DUEL_PACE : TOUGHNESS;
    // No one-shots between fighters: one blow takes at most a slice of the health bar — 12% between exact equals,
    // 20% against a far weaker fighter (who still falls in about 5-15 blows). Only Hakai may erase someone outright.
    const erasing = attackerP > 0 && state(src).curAb === "hakai" && now() - (state(src).curAbAt ?? 0) < 40 &&
      defenderP < attackerP * 0.4 && formOf(v) >= def.forms.length - 1;  // the same rule as Hakai's own erasure
    if (attackerP > 0 && !erasing) {
      const hb = health(v);
      if (hb) ev.damage = Math.min(ev.damage, hb.effectiveMax * (MAX_HIT + (MAX_HIT_MISMATCH - MAX_HIT) * (1 - closeness)));
      // Sudden death: a duel still going after 90 s (regen, Susanoo, Kamui trading forever) heats up — every blow
      // lands harder the longer it lasts (x2 at 2 min), so even the sturdiest pairs settle it in well under 3 minutes
      const age = now() - Math.max(s.combatSince ?? now(), state(src).combatSince ?? now());
      if (age > SUDDEN_DEATH) ev.damage *= 1 + (age - SUDDEN_DEATH) / SUDDEN_DEATH_RAMP;
    }
    if (BOSS) ev.damage = bossDamage(src, v, ev.damage);  // boss raid: the boss hits harder and has a huge health pool
    if (now() < (s.calmUntil ?? 0) && src && src.isValid) {  // Tanjiro's Dead Calm: parry and counter
      ev.damage *= 0.3;
      system.run(() => {
        if (!v.isValid || !alive(src)) return;
        face(v, aim(src));
        const cv = slashVfx(v.dimension, aim(src), V.norm(V.sub(aim(src), aim(v))), C.kameBlue, 1.2);
        later(4, () => killVfx(cv));
        deal(v, src, 8 * powerOf(v) / 100);
      });
    }
    // Sure-hit techniques (domains, World-Cutting Slash) only force a hit on someone not far stronger.
    const forced = cause === EntityDamageCause.override && !(attackerP > 0 && defenderP > attackerP * 1.1);
    if (forced) { system.run(() => setExpr(v, 2, 10)); return; }
    if (def.infinity && v.hasTag("ab_infinity")) {
      // Infinity stops everything, but holding back stronger attacks costs more cursed energy.
      const attackerPower = src && src.isValid ? powerOf(src) : 50;
      const cost = ev.damage / paceMul * 1.2 * Math.max(1, Math.pow(attackerPower / 100, 1.5));  // a duel's softer blows still tax it
      s.energy -= cost;
      if (s.energy >= 0) {
        ev.cancel = true;
        system.run(() => { if (v.isValid) ring(v.dimension, V.up(v.location, 1), 1.1, C.blue, 12, 0.2); });
        return;
      }
      const over = -s.energy * paceMul / (1.2 * Math.max(1, Math.pow(attackerPower / 100, 1.5)));
      s.energy = 0;
      s.infinityBrokenUntil = now() + 120;
      ev.damage = over;
      system.run(() => { if (v.isValid) { burst(v.dimension, V.up(v.location, 1), C.blue, 30, 4); announce(v, "§cGojo's Infinity was overwhelmed!"); } });
    }
    // Guard (Dragon Ball: Re style): arms crossed, the blow mostly absorbed — unless the attacker is far stronger.
    // A sharper fighter gets its guard up more often, and one that read a big attack coming (readIncoming) has it
    // up already.
    const braced = now() < (s.braceUntil ?? 0);
    if (attackerP > 0 && (braced || (now() >= s.busyUntil && now() >= (s.guardCd ?? 0) &&
        Math.random() < 0.1 + 0.014 * iqOf(v) + (hpPct(v) < 0.4 ? 0.1 : 0)))) {
      s.guardCd = now() + 50;
      if (braced && ev.damage > 0) s.braceUntil = now() + 3;  // the braced guard holds through one attack
      const broken = attackerP > defenderP * 1.3;
      ev.damage *= broken ? 0.8 : 0.35;
      system.run(() => guardFx(v, src, broken));
    }
    if (now() >= s.busyUntil || (v.typeId === "ab:goku" && formOf(v) === 6)) {
      // between near-equals the attacker can keep up with the dodger: evasion counts for less, blows trade both ways
      const chance = def.dodge(v, s) * (1 - 0.6 * closeness);
      if (chance > 0 && Math.random() < chance) {
        ev.cancel = true;
        system.run(() => dodgeFx(v, src));
        return;
      }
    }
    // Inside a Susanoo: the blow strikes the Susanoo, not him (only the Kill Stick and sure-hit techniques reach him)
    if ((s.susStage ?? 0) > 0) {
      ev.damage = susAbsorb(v, s, ev.damage);
      if (ev.damage <= 0) { ev.cancel = true; return; }
    }
    if (attackerP > 0 && v.typeId === "ab:megumi") ev.damage *= deerNegate(v, src);  // Round Deer's positive energy
    if (ev.damage > 1.5) system.run(() => setExpr(v, 2, ev.damage > 25 ? 14 : 8));
    // A heavy blow sends the target flying (about seven blocks) with a trail and a crash where it lands.
    if (attackerP > 0 && src && src.isValid && now() >= (s.launchedUntil ?? 0)) {
      const hp = health(v);
      if (hp && ev.damage >= hp.effectiveMax * 0.035) {
        s.launchedUntil = now() + 30;
        const strength = clamp(ev.damage / (hp.effectiveMax * 0.06), 0.8, 1.25);
        system.run(() => launch(src, v, strength));
      }
    }
    if (def.ego && formOf(v) === def.ego) s.ego = Math.min(def.egoMax ?? 0.1, s.ego + ev.damage / (def.egoMax ? 260 : 500));
    if (v.typeId === "ab:luffy" && formOf(v) === 5) {  // Tankman: rubber fat absorbs blows, and punches bounce straight back
      ev.damage *= now() < (s.tankAbsorbUntil ?? 0) ? 0.25 : 0.5;
      if (src && src.isValid && isFighter(src) && V.dist(src.location, v.location) < 4 && Math.random() < 0.4) {
        system.run(() => { if (src.isValid && v.isValid) { launch(v, src, 1.0); fx(v.dimension, "flash", V.up(v.location, 1.4), C.haki, 2.2, 0.15); } });
      }
    }
    if (v.typeId === "ab:sukuna" && formOf(v) >= 1 && src && src.isValid && !(attackerP > defenderP)) {  // Mahoraga's wheel adapts to each attacker
      s.adapt = s.adapt ?? {};
      const n = (s.adapt[src.id] ?? 0) + 1;
      s.adapt[src.id] = n;
      ev.damage *= 1 - Math.min(0.6, n * 0.03);
      if (n % 6 === 0) system.run(() => { mahoragaWheel(v); announce(v, "§6The wheel turns — Sukuna adapts"); });
    }
    if (v.typeId === "ab:mahoraga_general" && src && src.isValid && src.id !== v.id) {  // the Divine General adapts to each technique
      const ss = isFighter(src) ? state(src) : undefined;
      const tech = ss && now() - (ss.curAbAt ?? -99) < 40 ? ss.curAb : "body";
      const key = src.id + ":" + tech;
      const a = (s.genAdapt ??= {})[key] ?? { hits: 0, turns: 0, at: -99 };
      ev.damage *= MAHO_ADAPT[Math.min(a.turns, MAHO_ADAPT.length - 1)];
      if (now() - a.at > 8) {  // one blow of a flurry counts once
        a.hits++; a.at = now();
        if (a.hits >= MAHO_HITS && a.turns < MAHO_ADAPT.length - 1) {
          a.hits = 0; a.turns++;
          const label = tech === "body" ? "plain blows" : (abById(src.typeId, tech)?.label ?? tech);
          system.run(() => {
            if (!v.isValid) return;
            mahoragaWheel(v); announce(v, `§6§l*clang* §7— the wheel turns: Mahoraga adapts to §f${label}§7 (${Math.round(100 - 100 * MAHO_ADAPT[a.turns])}% less)`);
            if (now() >= s.busyUntil) { setPose(v, 22); later(12, () => { if (v.isValid && state(v).pose === 22) setPose(v, 0); }); }  // its wheel clangs round
          });
        }
      }
      s.genAdapt[key] = a;
    }
  } catch (e) { warn("hurt", e); }
});
const TOUGHNESS = 6.5;
const DUEL_PACE = 100;
const CLOSE_PACE = 0.33;  // damage multiplier between exact equals (fades to 1 at CLOSE_GAP)
const CLOSE_GAP = 1.7;    // power ratio from which a fight is a mismatch and runs at full pace
const MAX_HIT = 0.12;     // largest share of the health bar one blow can take between exact equals
const MAX_HIT_MISMATCH = 0.2;  // ...and against a far weaker fighter
const SUDDEN_DEATH = 20 * 90;      // ticks of continuous fighting before blows start to land harder
const SUDDEN_DEATH_RAMP = 20 * 30; // ...+100% for every further 30 s
// Launch: a heavy blow drives the target back about seven blocks ALONG THE GROUND (no flying): fast at first,
// then slowing, dust ploughed up behind, a dust shockwave where it stops (or where it hits a wall).
const DUST = { red: 0.6, green: 0.55, blue: 0.48 };
function lowLift(v) { return Math.min(v, 0.12); }
function launch(src, v, strength = 1) {
  if (!alive(v) || !src || !src.isValid) return;
  if (isBoss(v)) { impactFrame(src, v); return; }  // a boss is not knocked around
  const d = V.norm({ x: v.location.x - src.location.x, y: 0, z: v.location.z - src.location.z });
  const total = 7 * clamp(strength, 0.85, 1.2), steps = 8, tri = (steps * (steps + 1)) / 2;
  const dim = v.dimension;
  impactFrame(src, v);
  fx(dim, "shock_v", aim(v), C.white, 2.4, 0.3);
  sound(dim, "random.explode", v.location, 0.5, 1.6);
  if (isFighter(v)) { const vs = state(v); vs.stunUntil = Math.max(vs.stunUntil, now() + 12); }
  if (isFighter(v)) {  // hurled back: folded round the blow, then a skid with one hand on the ground
    setPose(v, POSE.KNOCKED);
    later(12, () => { try { if (v.isValid && v.getProperty("ab:pose") === POSE.KNOCKED) setPose(v, 0); } catch (err) { /* ignore */ } });
  }
  if (isFighter(src) && Math.random() < 0.35) later(9, () => {  // vanish chase: reappear where they land and keep going
    if (!alive(v) || !alive(src) || now() < state(src).busyUntil) return;
    afterimage(src); teleportNear(src, v, Math.random() < 0.5, 1.4); face(src, aim(v)); setPose(src, [7, 10, 9][Math.floor(Math.random() * 3)]);
    deal(src, v, 10 * powerOf(src) / 100);
    fx(dim, "shock_v", aim(v), C.white, 2.2, 0.25);
    later(6, () => { if (src.isValid) setPose(src, 0); });
  });
  every(1, steps, (i) => {
    if (!alive(v)) return false;
    const next = V.add(v.location, V.mul(d, (total * (steps - i)) / tri));
    let ok = false;
    try { ok = v.tryTeleport(next, { checkForBlocks: true, keepVelocity: false }); } catch (e) { ok = false; }
    fx(dim, "aura", v.location, DUST, 0.9, 0.6, { count: 5 * fxLevel(), speed: 1 });
    fx(dim, "streak", aim(v), C.white, 0.7, 0.25, { count: 2, speed: 2 });
    if (i % 2 === 1) groundTear(dim, v.location, 1.0);
    if (!ok || i === steps - 1) {
      if (!ok) {  // slammed into a wall: the wall caves in around them
        const wall = V.up(V.add(v.location, V.mul(d, 1.2)), 1);
        rubble(dim, wall, 14, 6); carve(dim, wall, 1.6, 30);
        sound(dim, "ab.boom", wall, 1.2, 1.2); shake(dim, wall, 0.4, 0.4);
      }
      fx(dim, "shock", v.location, DUST, 4, 0.5);
      burst(dim, V.up(v.location, 0.3), DUST, 16, 3, 0.4, 0.5);
      groundTear(dim, v.location, strength >= 1.1 ? 2.2 : 1.6);
      if (!ok) sound(dim, "random.anvil_land", v.location, 0.4, 0.6);
      return false;
    }
  });
}
function guardFx(v, src, broken) {
  if (!v.isValid) return;
  const s = state(v);
  busy(s, 8); setPose(v, broken ? POSE.GUARD_BREAK : POSE.BLOCK);
  const c = V.up(v.location, 1.2);
  if (broken) {  // guard break: the arms are knocked apart, a burst of shards, a long stagger
    burst(v.dimension, c, C.white, 26, 5, 0.4, 0.5); fx(v.dimension, "shock_v", c, C.white, 3, 0.3);
    sound(v.dimension, "random.break", v.location, 1, 0.6);
    s.stunUntil = Math.max(s.stunUntil, now() + 16);
  } else {
    fx(v.dimension, "streak", c, C.kiYellow, 1, 0.25, { count: 8, speed: 6 }); ring(v.dimension, c, 0.9, C.white, 12, 0.25);
    sound(v.dimension, "random.anvil_land", v.location, 0.5, 1.8);
  }
  later(8, () => { if (v.isValid) setPose(v, 0); });
}
// Impact frame: on a heavy hit both fighters freeze for an instant, a white flash, the screen shakes.
function impactFrame(src, v) {
  for (const x of [src, v]) { if (alive(x)) { slow(x, 4, 10); if (isFighter(x)) busy(state(x), Math.max(0, state(x).busyUntil - now()) + 3); } }
  if (!alive(v)) return;
  const c = aim(v);
  fx(v.dimension, "flash", c, C.white, 2.5, 0.12); sphereFx(v.dimension, c, 0.7, C.white, 14, 0.5, "orb", 0.2);
  sound(v.dimension, "ab.impact", c, 1.4, 0.9 + Math.random() * 0.2);
  shake(v.dimension, v.location, 0.35, 0.25);
}
// Fist clash: two fighters swinging at the same instant meet in the middle — a shockwave, both slide back.
function fistClash(a, b) {
  const c = V.add(aim(a), V.mul(V.sub(aim(b), aim(a)), 0.5));
  const dim = a.dimension;
  for (const x of [a, b]) { setPose(x, 5); busy(state(x), 12); }
  fx(dim, "flash", c, C.white, 4, 0.15); fx(dim, "shock_v", c, C.kiYellow, 4, 0.3); fx(dim, "shock", V.up(c, -1), C.white, 7, 0.4);
  burst(dim, c, C.white, 30, 6, 0.4, 0.5); shake(dim, c, 0.45, 0.35);
  sound(dim, "ab.impact", c, 1.6, 0.75);
  sound(dim, "random.explode", c, 0.8, 1.4);
  later(3, () => {
    for (const [x, y] of [[a, b], [b, a]]) {
      if (!alive(x) || !alive(y)) continue;
      const d = V.norm({ x: x.location.x - y.location.x, y: 0, z: x.location.z - y.location.z });
      try { x.tryTeleport(V.add(x.location, V.mul(d, 2.5)), { checkForBlocks: true, facingLocation: aim(y) }); } catch (err) { /* ignore */ }
      setPose(x, 0);
    }
  });
}
function dodgeFx(v, src) {
  if (!v.isValid) return;
  const ui = (v.typeId === "ab:goku" && formOf(v) === 6) || v.typeId === "ab:whis";
  if (v.typeId === "ab:whis" && src && src.isValid && isFighter(src) && Math.random() < 0.3) {  // a single finger tap back
    later(3, () => { if (v.isValid && alive(src)) { deal(v, src, 10 * powerOf(v) / 100); launch(v, src, 1.1); fx(v.dimension, "flash", V.up(src.location, 1.2), C.white, 1.6, 0.15); } });
  }
  const color = ui ? C.silver : C.white;
  fx(v.dimension, "aura", v.location, color, 1, 0.4, { count: 12 * fxLevel(), speed: 0 });
  const from = src && src.isValid ? src.location : V.add(v.location, { x: 1, y: 0, z: 0 });
  if (v.typeId === "ab:itachi" && now() >= (state(v).crowDodge ?? 0)) {  // the blow hits a crow clone: it bursts into crows
    state(v).crowDodge = now() + 120;
    const dim = v.dimension, o = V.up(v.location, 1.2);
    for (let i = 0; i < 4; i++) {
      try {
        const dir = V.norm({ x: Math.cos(i * 1.6 + 0.3), y: 0.5, z: Math.sin(i * 1.6 + 0.3) });
        const c = spawnCreature(dim, CR.crow, o, V.add(o, dir), 10);
        every(1, 18, (k) => { if (!c.isValid) return false; const nx = V.add(c.location, V.mul(dir, 0.45)); try { c.teleport(nx, { facingLocation: V.add(nx, dir) }); } catch (err) { return false; } });
        later(19, () => { burst(dim, c.location, C.black, 8, 2, 0.3, 0.5); killVfx(c); });
      } catch (err) { break; }
    }
    sound(dim, "mob.parrot.fly", o, 1, 0.7);
  }
  if (v.typeId === "ab:deku" && formOf(v) === 2) {  // Danger Sense: a green flash over his head an instant before the blow
    const h = V.up(v.location, 2.3);
    fx(v.dimension, "flash", h, C.ofa, 1.4, 0.15); fx(v.dimension, "streak", h, C.ofa, 0.8, 0.25, { count: 8, speed: 5 });
  }
  if (v.typeId === "ab:ace") {  // Logia: the blow passes straight through a body of flame
    burst(v.dimension, V.up(v.location, 1.1), C.fire, 26, 3, 0.45, 0.5); fx(v.dimension, "aura", v.location, C.fire, 1.2, 0.5, { count: 16, speed: 2 });
  }
  if (v.typeId === "ab:akaza" && formOf(v) === 1 && src && src.isValid && alive(src) && now() >= (state(v).compass ?? 0)) {
    state(v).compass = now() + 50;  // Compass Needle: he reads the fighting spirit, slips the blow and kicks back at once
    later(2, () => {
      if (!alive(v) || !alive(src)) return;
      afterimage(v); teleportNear(v, src, true, 1.3); face(v, aim(src)); setPose(v, 7);
      deal(v, src, 20 * powerOf(v) / 100);
      ring(v.dimension, V.up(v.location, 0.1), 2.5, C.kameBlue, 24, 0.4); fx(v.dimension, "flash", aim(src), C.kameBlue, 2.2, 0.15);
      later(6, () => { if (v.isValid) setPose(v, 0); });
    });
  }
  if (v.typeId === "ab:bakugo") {  // he blasts himself aside with an explosion from his palms
    fx(v.dimension, "flash", V.up(v.location, 1), C.fire, 2.4, 0.15); burst(v.dimension, V.up(v.location, 0.8), C.ember, 20, 3, 0.4, 0.5);
  }
  if (v.typeId === "ab:megumi") {  // he sinks into his own shadow for an instant
    burst(v.dimension, V.up(v.location, 0.2), C.black, 24, 2, 0.3, 0.6); ring(v.dimension, V.up(v.location, 0.05), 1.6, C.black, 18, 0.5);
  }
  if (v.typeId === "ab:killua" && formOf(v) === 1 && src && src.isValid && alive(src) && now() >= (state(v).whirl ?? 0)) {
    state(v).whirl = now() + 40;  // Godspeed, Whirlwind: his body counters with lightning before he even thinks
    later(2, () => {
      if (!alive(v) || !alive(src)) return;
      afterimage(v); teleportNear(v, src, true, 1.3); face(v, aim(src)); setPose(v, 5);
      deal(v, src, 22 * powerOf(v) / 100);
      fx(v.dimension, "streak", aim(src), C.volt, 1.6, 0.3, { count: 18, speed: 10 }); fx(v.dimension, "flash", aim(src), C.white, 2.5, 0.15);
      later(6, () => { if (v.isValid) setPose(v, 0); });
    });
  }
  const side = V.mul(sideOf(V.norm(V.sub(v.location, from))), Math.random() < 0.5 ? 1.6 : -1.6);
  try { v.tryTeleport(V.add(v.location, side), { checkForBlocks: true }); } catch (e) { /* ignore */ }
  sound(v.dimension, "mob.endermen.portal", v.location, 0.6, 2);
  if (ui && src && src.isValid && alive(src)) {  // Ultra Instinct: the body answers on its own
    later(2, () => {
      if (!v.isValid || !alive(src)) return;
      face(v, aim(src)); setPose(v, Math.random() < 0.5 ? 5 : 8);
      deal(v, src, 16 * powerOf(v) / 100);
      fx(v.dimension, "flash", aim(src), C.silver, 2.2, 0.2);
      burst(v.dimension, aim(src), C.silver, 14, 3, 0.35, 0.35);
      later(6, () => { if (v.isValid) setPose(v, 0); });
    });
    return;
  }
  const s = state(v);
  if (src && src.isValid && alive(src) && Math.random() < 0.45) {  // Perfect Counter: vanish behind the attacker and strike
    later(3, () => {
      if (!v.isValid || !alive(src)) return;
      afterimage(v); teleportNear(v, src, true, 1.3); face(v, aim(src)); setPose(v, Math.random() < 0.5 ? 5 : 8);
      deal(v, src, 14 * powerOf(v) / 100);
      fx(v.dimension, "flash", aim(src), C.white, 2, 0.15);
      later(6, () => { if (v.isValid) setPose(v, 0); });
    });
    return;
  }
  if (now() >= s.busyUntil) {  // visible sway, only when not in the middle of a technique
    setPose(v, 29);
    later(6, () => { if (v.isValid && now() >= state(v).busyUntil) setPose(v, 0); });
  }
}

// Gojo's Black Flash: a rare melee hit with distorted cursed energy.
world.afterEvents.entityHitEntity.subscribe((ev) => {
  try {
    const a = ev.damagingEntity, t = ev.hitEntity;
    if (a.typeId === "minecraft:player") { onStickHit(a, t); return; }
    if (a.typeId === "ab:gojo" && alive(t) && Math.random() < (globalThis.W1_GOJO_BF ?? 0.1)) {
      deal(a, t, 35 * powerOf(a) / 100);
      fx(a.dimension, "orb_solid", aim(t), C.black, 1.4, 0.4);
      burst(a.dimension, aim(t), C.red, 20, 4, 0.3, 0.4);
      burst(a.dimension, aim(t), C.black, 14, 3, 0.4, 0.4);
      sound(a.dimension, "random.explode", t.location, 0.6, 1.6);
      announce(a, "§0§l§kX§r §4§lBlack Flash §0§l§kX");
    }
  } catch (e) { warn("hit", e); }
});

// ------------------------------------------------------------------ sticks
const nextTeam = new Map();
// ------------------------------------------------------------------ pre-fight countdown
// When a new fight starts (fighters given a team after a quiet spell), everyone freezes and a big 3, 2, 1, FIGHT! plays.
let FIGHT_HOLD_UNTIL = 0, LAST_FIGHT_ACTION = -9999;
function startCountdown(dim, loc) {
  FIGHT_HOLD_UNTIL = now() + 70;
  const sel = `@a[x=${Math.floor(loc.x)},y=${Math.floor(loc.y)},z=${Math.floor(loc.z)},r=96]`;
  const cmd = (c) => { try { dim.runCommand(c); } catch (err) { /* ignore */ } };
  cmd(`title ${sel} times 2 14 4`);
  later(3, () => { const sub = countdownSubtitle(dim, loc); if (sub) cmd(`title ${sel} subtitle ${sub}`); });  // rivals, tournament round, boss
  [["§c§l3", 0.8], ["§6§l2", 0.9], ["§e§l1", 1.0]].forEach(([t, pitch], i) => later(5 + i * 20, () => {
    cmd(`title ${sel} title ${t}`);
    sound(dim, "note.pling", loc, 1.2, pitch);
  }));
  later(65, () => {
    cmd(`title ${sel} title §c§lFIGHT!`);
    sound(dim, "random.explode", loc, 0.6, 1.4); sound(dim, "note.bass", loc, 1.2, 0.6);
    ring(dim, V.up(loc, 0.2), 6, C.white, 40, 0.5);
  });
}
const inCountdown = () => now() < FIGHT_HOLD_UNTIL;
function hasFoeNear(e, team) {
  try { return e.dimension.getEntities({ location: e.location, maxDistance: 64, tags: [enemyOf(team)] }).some((x) => alive(x)); } catch (err) { return false; }
}
function setTeam(e, team) {
  e.removeTag(RED);
  e.removeTag(BLUE);
  e.addTag(team);
  // A new fight gets its countdown once both sides have someone: the first fighter handed a team waits for an
  // opponent (with the stick that can take a few seconds), so the 3-2-1 never runs out before the fight exists.
  if (isFighter(e) && !inCountdown() && now() - LAST_FIGHT_ACTION > 200 && hasFoeNear(e, team)) startCountdown(e.dimension, e.location);
  if (isFighter(e)) {
    try { e.triggerEvent("ab:enter_combat"); } catch (err) { /* ignore */ }
    // the stance goes up once there is someone to face (the brain relaxes it again when nobody is there)
    setStance(e, state(e), hasFoeNear(e, team));
  }
  const c = C.team[team];
  ring(e.dimension, V.up(e.location, 0.1), 1.2, c, 20, 0.35);
  fx(e.dimension, "aura", e.location, c, 0.8, 0.6, { count: 14, speed: 1.5 });
  updateTag(e);
}
function onStickHit(p, t) {
  const item = heldItem(p);
  if (item === "ab:team_stick") {
    if (!t.isValid || PETS.has(t.id)) return;  // a companion is on its summoner's side
    const team = nextTeam.get(p.id) ?? RED;
    setTeam(t, team);
    nextTeam.set(p.id, enemyOf(team));
    const name = FIGHTERS[t.typeId]?.name ?? (t.typeId === "minecraft:player" ? t.name : prettyType(t.typeId));
    sound(p.dimension, "random.orb", p.location, 1, team === RED ? 0.8 : 1.3);
    p.onScreenDisplay.setActionBar(`${teamLabel(team)}§f${name}   §7next: ${teamLabel(enemyOf(team))}`);
  } else if (item === "ab:kill_stick") {
    if (!t.isValid || t.typeId === "minecraft:player") return;
    const dim = t.dimension, loc = aim(t);
    fx(dim, "orb_solid", loc, C.black, 2, 0.5);
    burst(dim, loc, C.red, 30, 4, 0.4, 0.6);
    sound(dim, "mob.warden.sonic_boom", loc, 1, 1.4);
    if (PETS.has(t.id)) { petGone(PETS.get(t.id), true); later(7, () => { if (t.isValid) try { t.remove(); } catch (e) { /* ignore */ } }); return; }  // a companion
    states.delete(t.id);
    killing.add(t.id);
    later(4, () => killing.delete(t.id));
    try { t.kill(); } catch (e) { /* ignore */ }
    later(2, () => { if (t.isValid) { try { t.remove(); } catch (e) { /* ignore */ } } });
  }
}
function resetTeams(p) {
  let n = 0;
  for (const id of DIMENSIONS) {
    let dim;
    try { dim = world.getDimension(id); } catch (e) { continue; }
    for (const tag of [RED, BLUE]) {
      let list = [];
      try { list = dim.getEntities({ tags: [tag] }); } catch (e) { continue; }
      for (const e of list) {
        try {
          e.removeTag(RED); e.removeTag(BLUE);
          if (isFighter(e)) {
            e.triggerEvent("ab:leave_combat");
            try { e.setProperty("ab:stance", false); e.setProperty("ab:expr", 0); } catch (err) { /* ignore */ }
            e.triggerEvent("ab:form_0");
            if (e.typeId === "ab:luffy") e.triggerEvent("ab:gigant_off");
            setPose(e, 0);
            states.delete(e.id);
            updateTag(e);
          } else if (e.typeId !== "minecraft:player") e.nameTag = "";
          n++;
        } catch (err) { /* ignore */ }
      }
    }
  }
  nextTeam.set(p.id, RED);
  p.onScreenDisplay.setActionBar(`§aTeams cleared (${n}). §7Next hit: §c[RED]`);
}
world.afterEvents.itemUse.subscribe((ev) => {
  try {
    const p = ev.source, id = ev.itemStack?.typeId;
    if (id === "ab:team_stick") {
      if (p.isSneaking) { resetTeams(p); return; }
      const team = enemyOf(nextTeam.get(p.id) ?? RED);
      nextTeam.set(p.id, team);
      p.onScreenDisplay.setActionBar(`§fNext hit joins ${teamLabel(team)}§r §7(sneak + use = reset)`);
    } else if (id === "ab:arena_builder") {
      buildArena(p);
    } else if (id === "ab:kill_stick") {
      if (p.isSneaking) {
        const v = fxLevel() === 1 ? 0.5 : 1;
        world.setDynamicProperty("ab:fx", v);
        p.onScreenDisplay.setActionBar(`§fEffects: ${v === 1 ? "§aFULL" : "§eLOW (for weak phones)"}`);
      } else {
        const g = !griefing();
        world.setDynamicProperty("ab:griefing", g);
        p.onScreenDisplay.setActionBar(`§fAbilities break blocks: ${g ? "§aON" : "§cOFF"}`);
      }
    }
  } catch (e) { warn("use", e); }
});

// ------------------------------------------------------------------ misc
world.afterEvents.entityDie.subscribe((ev) => {
  try {
    const e = ev.deadEntity;
    const def = FIGHTERS[e.typeId];
    if (def && teamOf(e)) announce(e, `${teamLabel(teamOf(e))}${def.color}§l${def.name} §r§fhas been defeated!`);
    if (def) { try { e.setProperty("ab:expr", 2); e.setProperty("ab:pose", 0); } catch (err) { /* ignore */ } }  // falls with a pained face
    const ds = states.get(e.id);
    if (ds && ds.clones) for (const c of ds.clones) poof(c);  // the original falls: every clone vanishes
    if (def) dismissPets(e);  // ...and every companion goes back into the shadows
    const dp = PETS.get(e.id);
    if (dp) { dp.gone = true; PETS.delete(e.id); }  // a companion killed outright (not through its own death)
    states.delete(e.id);
    if (def && !e.hasTag("ab_clone")) {  // the finishing blow: the fallen fighter is slammed into a crater, their domain breaks
      const dim = e.dimension, at = e.location;
      breakDome(e.id, true); breakDome(`shrine${e.id}`, true);
      groundTear(dim, at, 2.6);
      fx(dim, "shock", at, DUST, 9, 0.7); fx(dim, "flash", V.up(at, 1), C.white, 6, 0.2);
      burst(dim, V.up(at, 0.5), DUST, 40, 6, 0.5, 0.8);
      sound(dim, "ab.boom", at, 2, 0.85); shake(dim, at, 0.6, 0.6);
    }
    if (def && teamOf(e)) { const lt = teamOf(e), dim = e.dimension; later(10, () => checkWinner(dim, lt)); }  // team read now: the body may be gone by then
    // victory: the fighter who landed the last blow raises a fist with a shout
    const k = ev.damageSource && ev.damageSource.damagingEntity;
    if (k && k.isValid && FIGHTERS[k.typeId] && k.id !== e.id) {
      const ks = state(k);
      if (now() >= ks.busyUntil) {
        const vp = VICTORY[k.typeId] ?? 3;
        busy(ks, 22);
        setPose(k, vp);
        // the cool ones keep a straight, smug face; Frieza crosses his arms but laughs ("Ohohoho")
        if (!(vp === 0 || vp === 26 || (vp === 31 && k.typeId !== "ab:frieza"))) setExpr(k, 1, 22);
        later(22, () => { if (k.isValid && formOf(k) >= 0) setPose(k, 0); });
      }
    }
  } catch (err) { /* ignore */ }
});
world.afterEvents.entityRemove.subscribe((ev) => {
  const id = ev.removedEntityId;
  states.delete(id); lastWhoosh.delete(id); activeBeams.delete(id); vfxAlive.delete(id); nextTeam.delete(id);
  const rp = PETS.get(id); if (rp) { rp.gone = true; PETS.delete(id); }
});
// Victory screen: when one side has no fighters left standing, the winners' names and forms fill the screen.
function checkWinner(dim, losingTeam) {
  try {
    const left = (tag) => dim.getEntities({ tags: [tag], families: [FIGHTER_FAMILY] }).filter((x) => alive(x) && !x.hasTag("ab_clone"));
    if (left(losingTeam).length) return;
    const winTeam = losingTeam === RED ? BLUE : RED;
    const winners = left(winTeam);
    if (!winners.length) return;
    if (modeResult(dim, winTeam, winners)) return;  // a boss raid or a tournament match has its own ending
    const w = winners[0], wd = FIGHTERS[w.typeId];
    healArenaSoon(80);
    later(6, () => cinematic(w, 56, 6));
    screenFade(dim, w.location, 60, 0.05, 0.1, 0.6, [255, 255, 255]);
    const title = winTeam === RED ? "§c§lRED TEAM WINS!" : "§9§lBLUE TEAM WINS!";
    for (const p of world.getPlayers()) {
      try { p.onScreenDisplay.setTitle(title, { fadeInDuration: 5, stayDuration: 60, fadeOutDuration: 15 }); } catch (err) { /* ignore */ }
      sound(p.dimension, "random.levelup", p.location, 1, 1);
    }
    fx(dim, "flash", V.up(w.location, 2), wd.forms[clamp(formOf(w), 0, wd.forms.length - 1)].aura ?? C.gold, 6, 0.6);
    ring(dim, V.up(w.location, 0.2), 4, C.gold, 40, 0.6);
  } catch (err) { /* ignore */ }
}
// Instant battles from chat: /scriptevent ab:vs goku vegeta  — or /scriptevent ab:random
function startBattle(p, a, b) {
  const ida = "ab:" + a, idb = "ab:" + b;
  if (!FIGHTERS[ida] || !FIGHTERS[idb]) { p.sendMessage(`§c[Anime Battles] unknown fighter. Names: ${Object.keys(FIGHTERS).map((k) => k.slice(3)).join(", ")}`); return; }
  const arena = nearArena(p);
  const d = V.norm({ x: p.getViewDirection().x, y: 0, z: p.getViewDirection().z });
  const mid = arena ? { x: arena.x, y: arena.y, z: arena.z } : V.add(p.location, V.mul(d, 14));
  const side = arena ? { x: 1, y: 0, z: 0 } : sideOf(d);
  const gap = arena ? 17 : 7;
  for (const [id, team, off] of [[ida, RED, -gap], [idb, BLUE, gap]]) {
    try {
      const f = p.dimension.spawnEntity(id, V.add(mid, V.mul(side, off)));
      later(25, () => { if (f.isValid) setTeam(f, team); });
    } catch (err) { warn("vs", err); }
  }
  later(6, () => cinematicAt(p.dimension, mid, 40, 11, V.up(mid, 1.2)));  // face-off: the camera sweeps past both fighters

}

// Team war (Mob Battle Mod style): two lines of fighters face each other across the field. Fighters are drawn at
// random, then dealt out strongest-first in a snake draft (1-2-2-1...) so the two sides come out about even.
function startWar(p, n) {
  const ids = Object.keys(FIGHTERS);
  const pick = [];
  while (pick.length < n * 2 && pick.length < ids.length) {
    const id = ids[Math.floor(Math.random() * ids.length)];
    if (!pick.includes(id)) pick.push(id);
  }
  const peak = (id) => { const f = FIGHTERS[id].forms; return f[f.length - 1].power * (1 + (FIGHTERS[id].egoMax ?? 0)); };
  pick.sort((a, b) => peak(b) - peak(a));
  const red = [], blue = [];
  pick.forEach((id, i) => ((i % 4 === 0 || i % 4 === 3) ? red : blue).push(id));
  const arena = nearArena(p);  // inside a built arena: the teams line up on its red and blue sides
  const d = arena ? { x: 0, y: 0, z: 1 } : V.norm({ x: p.getViewDirection().x, y: 0, z: p.getViewDirection().z });
  const mid = arena ? { x: arena.x, y: arena.y, z: arena.z } : V.add(p.location, V.mul(d, 18));
  const side = arena ? { x: 1, y: 0, z: 0 } : sideOf(d);
  later(4, () => cinematicAt(p.dimension, mid, 50, 16, V.up(mid, 1.2)));
  for (const [list, team, off] of [[red, RED, -10], [blue, BLUE, 10]]) {
    list.forEach((id, k) => {
      later(k * 6, () => {
        try {
          const at = V.add(V.add(mid, V.mul(side, off)), V.mul(d, (k - (list.length - 1) / 2) * 4));
          const f = p.dimension.spawnEntity(id, at);
          later(30, () => { if (f.isValid) setTeam(f, team); });
        } catch (err) { warn("war", err); }
      });
    });
  }
}

// ------------------------------------------------------------------ the Arena Builder
// Use (long press on a phone) builds a full fighting arena centred where you stand. Build it again anywhere else
// whenever the old one is wrecked. Design (open circle first, then stands — gameplay before decoration):
//   - a fighting floor 27 blocks in radius (room for 7-block knockbacks, long beams and the giant Susanoo),
//     cleared 28 blocks up and laid on a stone foundation so it also works over valleys and water;
//   - stone tiles with an inner ring line, a centre emblem, a red and a blue starting pad;
//   - sea lanterns set flush into the floor and the stands (block light everywhere: no hostile mobs spawn);
//   - a low wall with tall lit pillars and two gates (red and blue), then stands rising in steps to watch from.
// Built in slices over a few seconds so the game never stalls. Fights scar it; it rebuilds itself afterwards.
const ARENA = { R: 27, OUT: 34, CLEAR: 28 };
const arenaBusy = new Set();
const AR = {
  tileA: "minecraft:polished_andesite", tileB: "minecraft:smooth_stone", line: "minecraft:deepslate_tiles",
  edge: "minecraft:polished_deepslate", emblem: "minecraft:quartz_block", core: "minecraft:sea_lantern", light: "minecraft:sea_lantern",
  wall: "minecraft:stone_bricks", pillar: "minecraft:chiseled_stone_bricks", stand: "minecraft:stone_bricks", seat: "minecraft:smooth_stone",
  base: "minecraft:stone", red: "minecraft:red_concrete", blue: "minecraft:blue_concrete",
  ring: "minecraft:polished_blackstone", spoke: "minecraft:polished_deepslate", seat2: "minecraft:polished_andesite",
  arch: "minecraft:stone_bricks", key: "minecraft:chiseled_stone_bricks", brazier: "minecraft:campfire",
};
function arenaFloorBlock(x, z) {
  const r = Math.hypot(x, z);
  if (r < 1.6) return AR.core;
  if (r < 3.6) return AR.emblem;
  if (r < 4.6) return AR.ring;                                                // dark ring round the emblem
  if (r < 9.5) {                                                               // eight spokes, like a compass rose
    const deg = (Math.atan2(z, x) * 180 / Math.PI + 360) % 45;
    if (deg < 4.5 || deg > 40.5) return AR.spoke;
  }
  if (Math.abs(r - 12) < 0.5 || r >= ARENA.R - 2) return r >= ARENA.R - 2 ? AR.edge : AR.line;
  for (const [px, col] of [[-17, AR.red], [17, AR.blue]]) if (Math.abs(x - px) <= 1 && Math.abs(z) <= 1) return col;
  for (const [rr, n, off] of [[12, 4, 45], [20, 12, 15]]) {  // floor lights
    for (let k = 0; k < n; k++) {
      const a = (off + (360 / n) * k) * Math.PI / 180;
      if (Math.round(Math.cos(a) * rr) === x && Math.round(Math.sin(a) * rr) === z) return AR.light;
    }
  }
  return (Math.floor((x + 300) / 3) + Math.floor((z + 300) / 3)) % 2 ? AR.tileA : AR.tileB;
}
function buildArena(p) {
  if (arenaBusy.has(p.id)) return;
  arenaBusy.add(p.id);
  const dim = p.dimension;
  const c = { x: Math.floor(p.location.x), y: Math.floor(p.location.y) - 1, z: Math.floor(p.location.z) };
  const { R, OUT, CLEAR } = ARENA;
  const cols = [];
  for (let x = -OUT; x <= OUT; x++) for (let z = -OUT; z <= OUT; z++) if (Math.hypot(x, z) <= OUT + 0.5) cols.push([x, z]);
  const fill = (x, z, y0, y1, block) => {
    if (y1 < y0) return;
    try { dim.fillBlocks(new BlockVolume({ x: c.x + x, y: c.y + y0, z: c.z + z }, { x: c.x + x, y: c.y + y1, z: c.z + z }), block); } catch (e) { /* unloaded */ }
  };
  const set = (x, y, z, block) => { try { dim.getBlock({ x: c.x + x, y: c.y + y, z: c.z + z })?.setType(block); } catch (e) { /* unloaded */ } };
  const gate = (x, z) => Math.abs(z) <= 1.5 && Math.abs(x) > R - 1;
  sound(dim, "random.anvil_use", p.location, 1, 0.6);
  const per = 220, steps = Math.ceil(cols.length / per);
  every(1, steps * 2 + 2, (i) => {
    if (i < steps) {  // 1) clear the air above and lay the foundation
      for (const [x, z] of cols.slice(i * per, (i + 1) * per)) {  // clear the air; stone foundation with a BEDROCK layer right under the floor
        fill(x, z, 1, CLEAR, "minecraft:air"); fill(x, z, -4, -2, AR.base); fill(x, z, -1, -1, "minecraft:bedrock");
      }
      if (i % 3 === 0) fx(dim, "aura", { x: c.x + 0.5, y: c.y + 1, z: c.z + 0.5 }, C.white, 2, 0.6, { count: 10, speed: 3 });
      return;
    }
    const j = i - steps;
    if (j < steps) {  // 2) floor, wall, pillars, stands
      for (const [x, z] of cols.slice(j * per, (j + 1) * per)) {
        const r = Math.hypot(x, z);
        if (r < R) { set(x, 0, z, arenaFloorBlock(x, z)); continue; }
        if (gate(x, z)) {  // the two team gates and their corridors through the stands
          set(x, 0, z, x < 0 ? AR.red : AR.blue);
          if (r < R + 1.2) { set(x, 5, z, z === 0 ? AR.key : AR.arch); set(x, 6, z, z === 0 ? (x < 0 ? AR.red : AR.blue) : AR.arch); }  // the arch over the gate
          continue;
        }
        if (r < R + 1.2) {  // the low ring wall, with a lit pillar every 30 degrees
          const deg = (Math.atan2(z, x) * 180 / Math.PI + 360) % 30;
          const pillar = deg < 2.2 || deg > 27.8;
          fill(x, z, 0, pillar ? 5 : 2, pillar ? AR.pillar : AR.wall);
          if (pillar) set(x, 6, z, AR.brazier);                                // a brazier burning on every pillar
          if (Math.abs(z) <= 2.6 && Math.abs(z) > 1.5) {                       // gate posts in team colours, crowned by an arch
            fill(x, z, 0, 4, x < 0 ? AR.red : AR.blue);
            set(x, 5, z, AR.light);
          }
          continue;
        }
        const h = Math.min(9, 3 + Math.floor(r - (R + 1.2)));  // stands rising in steps
        fill(x, z, 0, h - 1, AR.stand);
        const lamp = Math.round(((Math.atan2(z, x) * 180 / Math.PI) + 360) % 20) === 0 && Math.floor(r) === R + 3;
        set(x, h, z, lamp ? AR.light : (h % 2 ? AR.seat : AR.seat2));        // seat rows in two tones
        if (r > OUT - 1) {  // the back rail, with a lantern burning on it every 15 degrees
          fill(x, z, h + 1, h + 1, AR.wall);
          if (Math.round(((Math.atan2(z, x) * 180 / Math.PI) + 360) % 15) === 0) set(x, h + 2, z, "minecraft:lantern");
        }
      }
      return;
    }
    // 3) done: remember it so battles started nearby use its team pads
    world.setDynamicProperty("ab:arena", JSON.stringify({ x: c.x + 0.5, y: c.y + 1, z: c.z + 0.5, dim: dim.id }));
    ARENA_AT = { x: c.x + 0.5, y: c.y + 1, z: c.z + 0.5, dim: dim.id };
    arenaBusy.delete(p.id);
    sound(dim, "random.levelup", p.location, 1, 0.8);
    ring(dim, { x: c.x + 0.5, y: c.y + 1.2, z: c.z + 0.5 }, 6, C.gold, 40, 0.6);
    return false;
  });
}
function nearArena(p) {
  try {
    const a = JSON.parse(world.getDynamicProperty("ab:arena") ?? "null");
    if (a && a.dim === p.dimension.id && Math.hypot(a.x - p.location.x, a.z - p.location.z) < ARENA.OUT + 6) return a;
  } catch (e) { /* ignore */ }
  return null;
}

const VICTORY = { "ab:giyu": 0, "ab:shinobu": 0, "ab:tengen": 22, "ab:mitsuri": 22, "ab:muichiro": 0, "ab:gyomei": 0, "ab:obanai": 22, "ab:sanemi": 22, "ab:piccolo": 22, "ab:cell": 22, "ab:toji": 22, "ab:mahito": 22, "ab:kaido": 22, "ab:shanks": 0, "ab:pain": 0, "ab:minato": 0, "ab:kenpachi": 22, "ab:ulquiorra": 0, "ab:endeavor": 22, "ab:shigaraki": 22, "ab:netero": 0, "ab:meruem": 0, "ab:mahoraga_general": 22, "ab:aki": 0, "ab:reze": 22, "ab:beerus": 0, "ab:whis": 0, "ab:aizen": 21, "ab:byakuya": 21, "ab:power": 27, "ab:makima": 0, "ab:allmight": 22, "ab:todoroki": 22, "ab:hisoka": 26, "ab:kurapika": 21, "ab:gohan": 31, "ab:bakugo": 22, "ab:gon": 27, "ab:akaza": 22, "ab:megumi": 21, "ab:deku": 22, "ab:killua": 0, "ab:denji": 27, "ab:rengoku": 21, "ab:ace": 26, "ab:goku": 34, "ab:vegeta": 31, "ab:frieza": 31, "ab:luffy": 27, "ab:gojo": 26, "ab:sukuna": 21, "ab:zoro": 0, "ab:yuji_final": 0, "ab:sasuke": 0, "ab:sasuke_kid": 0, "ab:sasuke_war": 0, "ab:sasuke_adult": 0, "ab:ichigo": 0 };
const ENTRANCE_LINES = {
  "ab:goku": "§6§lHey, it's me, Goku! §7Let's fight!", "ab:vegeta": "§9§lKakarot! §7The Prince of all Saiyans is here.",
  "ab:frieza": "§5§lOhohoho... §7you should be honoured.", "ab:gojo": "§b§lThroughout heaven and earth, I alone am the honoured one.",
  "ab:sukuna": "§c§lKnow your place, fool.", "ab:yuji": "§d§lI'll save as many people as I can!", "ab:yuji_final": "§c§l...",
  "ab:luffy": "§c§lI'm Luffy! §7The man who'll become King of the Pirates!", "ab:zoro": "§a§lNothing happened.",
  "ab:naruto_kid": "§6§lBelieve it! §7I'm gonna be Hokage!", "ab:naruto_teen": "§6§lI never go back on my word — that's my ninja way!",
  "ab:naruto_war": "§e§lKurama and I will end this war!", "ab:naruto_adult": "§6§lThe Seventh Hokage is here. §7Believe it.",
  "ab:sasuke_kid": "§9§lI'm an avenger. §7I have to kill a certain man.", "ab:sasuke": "§9§lI have only one goal.",
  "ab:sasuke_war": "§5§lI will become Hokage — and change the shinobi world.", "ab:sasuke_adult": "§5§lI'm the shadow that supports the Hokage.", "ab:ichigo": "§6§lI'm Ichigo Kurosaki, Substitute Soul Reaper.",
  "ab:tanjiro": "§2§lI'll turn Nezuko back into a human!", "ab:tanjiro_demon": "§4§l(a low growl — his eyes are slits)",
  "ab:muzan": "§4§lI am the closest thing to perfection. §7— Muzan Kibutsuji",
  "ab:broly": "§a§lKa... ka... KAKAROT! §7— no: Broly", "ab:madara": "§c§lWake up to reality! §7— Madara Uchiha",
  "ab:itachi": "§4§lForgive me, Sasuke... §7— Itachi Uchiha", "ab:kakashi": "§7§lYo. §7— Kakashi Hatake",
  "ab:deku": "§a§lI'm here! §7— Deku", "ab:killua": "§b§lI'm an assassin. §7— Killua", "ab:denji": "§6§lLet's go! §7— Denji",
  "ab:rengoku": "§6§lSet your heart ablaze! §7— Rengoku", "ab:ace": "§6§lFire Fist Ace! §7— Portgas D. Ace",
  "ab:gohan": "§5§lI won't let you hurt anyone. §7— Son Gohan", "ab:bakugo": "§6§lI'm gonna win. §7— Bakugo",
  "ab:gon": "§a§lRock, paper, scissors! §7— Gon",
  "ab:aizen": "§5§lSince when were you under the impression... §7— Sosuke Aizen", "ab:byakuya": "§d§lScatter. §7— Byakuya Kuchiki",
  "ab:power": "§c§lPOWER IS HERE! §7— the Blood Fiend", "ab:makima": "§6§lGood dogs only need to answer yes. §7— Makima",
  "ab:allmight": "§9§lFear not! Why? Because I am here! §7— All Might", "ab:todoroki": "§b§lIt's my power. §7— Shoto Todoroki",
  "ab:hisoka": "§d§lSo ripe ♠ §7— Hisoka", "ab:kurapika": "§9§lMy chains judge you. §7— Kurapika", "ab:beerus": "§5§lHow boring. §7— Beerus", "ab:giyu": "§9§lI am not hated. §7— Giyu", "ab:shinobu": "§d§lShall we be friends? §7— Shinobu", "ab:tengen": "§6§lFlashy! §7— Tengen", "ab:mitsuri": "§d§lI won't let you hurt them! §7— Mitsuri", "ab:muichiro": "§b§lI'll forget you anyway. §7— Muichiro", "ab:gyomei": "§7§lNamu Amida Butsu... §7— Gyomei", "ab:obanai": "§5§lYou're not worthy. §7— Obanai", "ab:sanemi": "§a§lDie, demon! §7— Sanemi", "ab:piccolo": "§a§lI'm Piccolo. §7— Piccolo", "ab:cell": "§a§lPerfect. §7— Cell", "ab:toji": "§7§lI'm not a sorcerer. §7— Toji", "ab:mahito": "§7§lThe soul shapes the body. §7— Mahito", "ab:kaido": "§5§lI'm the strongest creature! §7— Kaido", "ab:shanks": "§c§lLet's end this. §7— Shanks", "ab:pain": "§5§lFeel pain. §7— Pain", "ab:minato": "§e§lThe Yellow Flash. §7— Minato", "ab:kenpachi": "§e§lLet's enjoy this! §7— Kenpachi", "ab:ulquiorra": "§a§lTrash. §7— Ulquiorra", "ab:endeavor": "§6§lI am the Number One! §7— Endeavor", "ab:shigaraki": "§7§lI'll destroy it all. §7— Shigaraki", "ab:netero": "§e§lThank you. §7— Netero", "ab:meruem": "§2§lI am the King. §7— Meruem", "ab:mahoraga_general": "§6§l*the wheel turns* §7— Mahoraga", "ab:aki": "§9§lI'll avenge them. §7— Aki", "ab:reze": "§6§lBoom. §7— Reze", "ab:whis": "§b§lOh my, was that all? §7— Whis", "ab:akaza": "§d§lBecome a demon! §7— Akaza", "ab:megumi": "§3§lTen Shadows. §7— Megumi Fushiguro",
};
// Entrance: a freshly spawned fighter strikes its signature pose with a shout before joining the fight.
const ENTRANCE = { "ab:giyu": 21, "ab:shinobu": 21, "ab:tengen": 22, "ab:mitsuri": 22, "ab:muichiro": 21, "ab:gyomei": 21, "ab:obanai": 22, "ab:sanemi": 22, "ab:piccolo": 22, "ab:cell": 22, "ab:toji": 22, "ab:mahito": 22, "ab:kaido": 22, "ab:shanks": 21, "ab:pain": 21, "ab:minato": 21, "ab:kenpachi": 22, "ab:ulquiorra": 21, "ab:endeavor": 22, "ab:shigaraki": 22, "ab:netero": 21, "ab:meruem": 21, "ab:mahoraga_general": 22, "ab:aki": 21, "ab:reze": 22, "ab:beerus": 21, "ab:whis": 21, "ab:aizen": 21, "ab:byakuya": 21, "ab:power": 22, "ab:makima": 21, "ab:allmight": 22, "ab:todoroki": 22, "ab:hisoka": 26, "ab:kurapika": 21, "ab:gohan": 22, "ab:bakugo": 22, "ab:gon": 1, "ab:akaza": 22, "ab:megumi": 21, "ab:goku": 22, "ab:vegeta": 22, "ab:frieza": 23, "ab:gojo": 26, "ab:yuji": 5, "ab:yuji_final": 19,
  "ab:sukuna": 21, "ab:luffy": 27, "ab:zoro": 1, "ab:naruto_kid": 35, "ab:naruto_teen": 35, "ab:naruto_war": 35, "ab:naruto_adult": 35,
  "ab:tanjiro_demon": 22, "ab:muzan": 0, "ab:broly": 22, "ab:madara": 23, "ab:itachi": 21, "ab:kakashi": 21, "ab:deku": 22, "ab:killua": 1, "ab:denji": 22, "ab:rengoku": 19, "ab:ace": 22, "ab:sasuke": 21, "ab:sasuke_kid": 21, "ab:sasuke_war": 21, "ab:sasuke_adult": 0, "ab:ichigo": 19, "ab:tanjiro": 19 };
// ===== v2.1 batch A (entrances, victory) =====
Object.assign(VICTORY, { "ab:gogeta": 23, "ab:jiren": 0, "ab:goku_black": 21, "ab:saitama": 0 });
Object.assign(ENTRANCE, { "ab:gogeta": 22, "ab:jiren": POSE.JR_MEDITATE, "ab:goku_black": 21, "ab:saitama": POSE.ST_OK });
Object.assign(ENTRANCE_LINES, {
  "ab:gogeta": "§b§lI'm neither Goku nor Vegeta. §7I'm the one who'll defeat you! — Gogeta",
  "ab:jiren": "§c§lStrength is everything. §7— Jiren", "ab:goku_black": "§d§lThis body... is magnificent. §7— Goku Black",
  "ab:saitama": "§e§lI'm just a guy who's a hero for fun. §7— Saitama",
});
// ===== end v2.1 batch A =====
world.afterEvents.entitySpawn.subscribe((ev) => {
  try {
    const e = ev.entity;
    if (!e || ENTRANCE[e.typeId] === undefined) return;
    later(4, () => {
      if (!e.isValid || e.hasTag("ab_clone")) return;
      const s = state(e);
      busy(s, 30);
      setPose(e, ENTRANCE[e.typeId]);
      setExpr(e, 1, 26);
      if (ENTRANCE_LINES[e.typeId]) announce(e, ENTRANCE_LINES[e.typeId]);
      const c = HIT_COLOR[e.typeId] ?? C.white;  // arrival burst in the fighter's own colour
      ring(e.dimension, V.up(e.location, 0.1), 1.6, c, 24, 0.4);
      fx(e.dimension, "aura", e.location, c, 1.3, 0.6, { count: 18 * fxLevel(), speed: 2 });
      later(30, () => { if (e.isValid && now() >= state(e).busyUntil) setPose(e, 0); });
    });
  } catch (err) { /* ignore */ }
});

world.afterEvents.playerSpawn.subscribe((ev) => {
  try {
    const p = ev.player;
    // a cinematic shot cut short (relog, /reload) must never leave the camera parked: every spawn frees it
    try { p.runCommand("camera @s clear"); } catch (err) { /* ignore */ }
    if (!ev.initialSpawn || p.getDynamicProperty("ab:kit3")) return;
    p.setDynamicProperty("ab:kit", true);
    giveKit(p);
  } catch (e) { warn("kit", e); }
});

// ...and when the script (re)starts (a /reload mid-shot loses the timer that would have freed it)
system.run(() => { for (const p of world.getPlayers()) try { p.runCommand("camera @s clear"); } catch (err) { /* ignore */ } });

function giveKit(p) {
    const inv = p.getComponent("minecraft:inventory")?.container;
    const has = new Set();
    for (let i = 0; i < (inv?.size ?? 0); i++) { const it = inv.getItem(i); if (it) has.add(it.typeId); }
    for (const id of ["ab:team_stick", "ab:kill_stick", "ab:arena_builder", ...MODE_ITEMS]) {
      if (has.has(id)) continue;  // only what is missing (an older kit had no Boss Crown or Tournament Trophy)
      try { inv?.addItem(new ItemStack(id, 1)); } catch (e) { warn("kit " + id, e); }
    }
    try { p.setDynamicProperty("ab:kit3", true); } catch (e) { /* ignore */ }
}
function giveEggs(p) {  // every fighter's spawn egg: /scriptevent ab:eggs
    const inv = p.getComponent("minecraft:inventory")?.container;
    for (const id of ["ab:goku_spawn_egg", "ab:vegeta_spawn_egg", "ab:gojo_spawn_egg", "ab:yuji_spawn_egg", "ab:yuji_final_spawn_egg", "ab:sukuna_spawn_egg", "ab:luffy_spawn_egg", "ab:zoro_spawn_egg", "ab:frieza_spawn_egg", "ab:naruto_kid_spawn_egg", "ab:naruto_teen_spawn_egg", "ab:naruto_war_spawn_egg", "ab:naruto_adult_spawn_egg", "ab:sasuke_kid_spawn_egg", "ab:sasuke_spawn_egg", "ab:sasuke_war_spawn_egg", "ab:sasuke_adult_spawn_egg", "ab:ichigo_spawn_egg", "ab:tanjiro_spawn_egg", "ab:tanjiro_demon_spawn_egg", "ab:muzan_spawn_egg", "ab:broly_spawn_egg", "ab:madara_spawn_egg", "ab:itachi_spawn_egg", "ab:kakashi_spawn_egg", "ab:deku_spawn_egg", "ab:killua_spawn_egg", "ab:denji_spawn_egg", "ab:rengoku_spawn_egg", "ab:ace_spawn_egg", "ab:gohan_spawn_egg", "ab:bakugo_spawn_egg", "ab:gon_spawn_egg", "ab:akaza_spawn_egg", "ab:megumi_spawn_egg", "ab:aizen_spawn_egg", "ab:byakuya_spawn_egg", "ab:power_spawn_egg", "ab:makima_spawn_egg", "ab:allmight_spawn_egg", "ab:todoroki_spawn_egg", "ab:hisoka_spawn_egg", "ab:kurapika_spawn_egg", "ab:beerus_spawn_egg", "ab:whis_spawn_egg", "ab:giyu_spawn_egg", "ab:shinobu_spawn_egg", "ab:tengen_spawn_egg", "ab:mitsuri_spawn_egg", "ab:muichiro_spawn_egg", "ab:gyomei_spawn_egg", "ab:obanai_spawn_egg", "ab:sanemi_spawn_egg", "ab:piccolo_spawn_egg", "ab:cell_spawn_egg", "ab:toji_spawn_egg", "ab:mahito_spawn_egg", "ab:kaido_spawn_egg", "ab:shanks_spawn_egg", "ab:pain_spawn_egg", "ab:minato_spawn_egg", "ab:kenpachi_spawn_egg", "ab:ulquiorra_spawn_egg", "ab:endeavor_spawn_egg", "ab:shigaraki_spawn_egg", "ab:netero_spawn_egg", "ab:meruem_spawn_egg", "ab:mahoraga_general_spawn_egg", "ab:aki_spawn_egg", "ab:reze_spawn_egg", "ab:yoriichi_spawn_egg", "ab:kokushibo_spawn_egg", "ab:whitebeard_spawn_egg", ...V21A_EGGS, ...V21B_EGGS]) {
      try { inv?.addItem(new ItemStack(id, 1)); } catch (e) { warn("kit " + id, e); }
    }
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  try { onScriptEvent(ev); } catch (err) { warn("scriptevent", err); }
});
function onScriptEvent(ev) {
  if (ev.id === "ab:griefing") world.setDynamicProperty("ab:griefing", ev.message.trim() !== "off");
  if (ev.id === "ab:fx") world.setDynamicProperty("ab:fx", ev.message.trim() === "low" ? 0.5 : 1);
  if (ev.id === "ab:vs" || ev.id === "ab:random") {
    const p = ev.sourceEntity && ev.sourceEntity.typeId === "minecraft:player" ? ev.sourceEntity : world.getPlayers()[0];
    if (!p) return;
    const ids = Object.keys(FIGHTERS).map((k) => k.slice(3));
    let [a, b] = ev.message.trim().toLowerCase().split(/\s+/);
    if (ev.id === "ab:random" || !a || !b) { a = ids[Math.floor(Math.random() * ids.length)]; do { b = ids[Math.floor(Math.random() * ids.length)]; } while (b === a); }
    startBattle(p, a, b);
  }
  if (ev.id === "ab:regen") world.setDynamicProperty("ab:regen", ev.message.trim() !== "off");
  if (ev.id === "ab:cinema") world.setDynamicProperty("ab:cinema", ev.message.trim() !== "off");
  if (ev.id === "ab:war") {  // team war: /scriptevent ab:war 4  (4 against 4, random fighters, fair teams)
    const p = ev.sourceEntity && ev.sourceEntity.typeId === "minecraft:player" ? ev.sourceEntity : world.getPlayers()[0];
    if (p) startWar(p, clamp(parseInt(ev.message, 10) || 3, 2, 6));
  }
  if (ev.id === "ab:eggs") { for (const p of world.getPlayers()) giveEggs(p); }
  if (ev.id === "ab:kit") {  // the sticks and the arena builder again: /scriptevent ab:kit
    for (const p of world.getPlayers()) giveKit(p);
  }
}

// ==================================================================================================================
// SPECIAL FEATURES: clash of attacks, arena craters, rivalries, Boss Raid, Tournament
// ==================================================================================================================

// ------------------------------------------------------------------ arena craters (block breaking)
// Inside the arena most blows only crack the stone. The biggest blasts (radius 2.5+) of very strong fighters
// (power 140+) blow the blocks at their heart clean out: a crater. The bedrock layer under the floor is never touched
// (it is UNBREAKABLE), so a crater is at most one block deep and the fight stays on the floor. A shared budget keeps
// the arena readable during a team war, and every broken block regrows after the fight like the cracks.
const BREAK_MIN_POWER = 140;
let breakBudget = 0, breakBudgetAt = -999;
// Which techniques tear the arena apart (blocks blown out / dug): only the huge ones (the list below, by label);
// every other technique leaves painted marks on the ground (cracks, a crater, a scorch, a cut) that fade away.
// (fighter -> ability ids; the arena column of the 2D effects research sheet)
const ARENA_BREAK = {
  "ab:goku": ["godkame", "uikame", "superkame", "dragonfist", "spiritbomb"],
  "ab:vegeta": ["finalgalick", "galaxy", "bigbang", "finalflash"],
  "ab:gojo": ["maxred", "maxblue", "purple200", "purple"],
  "ab:sukuna": ["fuga", "worldslash", "shrine"],
  "ab:luffy": ["kong", "bajrang"],
  "ab:frieza": ["supernova", "deathball"],
  "ab:naruto_teen": ["wind", "bijuu", "shuriken"],
  "ab:naruto_war": ["shuriken", "bijuu", "bijuushuriken", "lava", "ultra"],
  "ab:naruto_adult": ["shuriken", "bijuu", "bijuushuriken"],
  "ab:sasuke": ["kirin"],
  "ab:sasuke_war": ["kirin", "susSword", "indra"],
  "ab:sasuke_adult": ["kirin", "susSword"],
  "ab:broly": ["eraserblow", "omega", "impact"],
  "ab:madara": ["meteor", "pssword", "chibaku"],
  "ab:ichigo": ["mugetsu", "trueGetsuga"],
  "ab:deku": ["unitedstates"],
  "ab:rengoku": ["ninth"],
  "ab:ace": ["entei"],
  "ab:gohan": ["beastkame"],
  "ab:gon": ["adultrock"],
  "ab:allmight": ["uss"],
  "ab:beerus": ["sphere", "dbc"],
  "ab:cell": ["solarkame"],
  "ab:kaido": ["blastbreath"],
  "ab:shanks": ["kamusari"],
  "ab:pain": ["shinra", "chibaku"],
  "ab:ulquiorra": ["lanza"],
  "ab:netero": ["zerohand"],
  "ab:gogeta": ["bbkame"],
  "ab:jiren": ["fullblast"],
  "ab:saitama": ["seriouspunch", "tableflip"],
  "ab:kokushibo": ["moonbow"],
  "ab:whitebeard": ["seaquake"],
  "ab:rimuru_demon_lord": ["storm", "hellflare"],
  "ab:eren": ["rumbling"] };
const breakCache = new Map();
function breaksArena(src) {
  try {
    if (!src || !src.isValid || !isFighter(src)) return false;
    const s = state(src);
    if (!s.curAb || now() - (s.curAbAt ?? 0) > 200) return false;
    const key = src.typeId + "|" + s.curAb;
    if (!breakCache.has(key)) breakCache.set(key, (ARENA_BREAK[src.typeId] ?? []).includes(s.curAb));
    return breakCache.get(key);
  } catch (e) { return false; }
}
function carvePower(src) {
  try { return src && src.isValid && isFighter(src) ? powerOf(src) * (isBoss(src) ? 1.4 : 1) : 0; } catch (e) { return 0; }
}
function arenaBreakCore(r, power) {
  if (power < BREAK_MIN_POWER || r < 2.5) return 0;
  return r * clamp(0.3 + (power - BREAK_MIN_POWER) / 900, 0.3, 0.7);
}
function arenaBreakOk(dim, b) {
  const t = now();
  if (t - breakBudgetAt >= 100) { breakBudgetAt = t; breakBudget = 160; }  // at most 160 blocks blown out every 5 s
  if (breakBudget <= 0) return false;
  const a = arenaAt();
  if (a && b.location.y > a.y + 9) return false;  // the top of the stands and the braziers stay
  breakBudget--;
  return true;
}
function craterFx(dim, center, core, n) {
  rubble(dim, center, Math.min(30, 6 + n), 6 + core * 2);
  fx(dim, "shock", center, DUST, Math.min(16, core * 4), 0.6);
  if (n >= 6) { sound(dim, "ab.boom", center, 1.4, 0.7); shake(dim, center, 0.35, 0.4); }
}

// ------------------------------------------------------------------ clash of attacks
// Two big attacks meeting head-on lock in a struggle: beam against beam (Kamehameha vs Galick Gun), ball against
// ball or beam (Spirit Bomb vs Kamehameha), fist against fist / blade against blade. The two meet with a growing
// knot of energy and sparks, the knot sways back and forth for about two seconds (the loser surges once), then the
// stronger side (power, the weight of the move, a little IQ and luck) drives it home and blasts the loser.
// Answers: a fighter targeted by a big beam or ball may answer with its own strongest beam/ball (SIG.beam, SIG.ball,
// SIG.drop or COUNTER_BEAM), a fighter charging at the attacker lets fly early, and two balls or a beam and a ball
// that meet in the air clash on their own. A fighter clashes at most once every ~11 s.  /scriptevent ab:clash off
const clashOn = () => setting("ab:clash", true);
const CLASH_REST = 220;
const activeBalls = new Set();
let LAST_CLASH = null;  // the latest clash (tests read it)
let CLASH_COUNT = 0;
function inClash(e) { const s = e && states.get(e.id); return !!s && now() < (s.clashUntil ?? 0); }
function clashSide(e, kind, o) {
  return { e, kind, color: o.color ?? C.white, w: clamp(o.width ?? o.size ?? 1.4, 0.4, 4), dmg: o.dmg ?? 30 * powerOf(e) / 100, carve: o.carve ?? 1, blade: !!o.blade };
}
// SIG.beam / SIG.ball: remember what a fighter is charging and at whom (an incoming beam meets it early)
function chargingAt(e, s, t, ticks, kind, o) {
  if (!t || !isFighter(e) || !isFighter(t)) return;
  s.charging = { target: t.id, until: now() + ticks + 1, side: clashSide(e, kind, { ...o, dmg: o.dmg * powerOf(e) / 100 }) };
  readIncoming(t, e, ticks, kind);
}
function clashReady(d) {  // free to answer an attack with its own move right now
  if (!alive(d) || !isFighter(d) || d.hasTag("ab_clone") || inCountdown() || !teamOf(d)) return false;
  const s = state(d);
  return now() >= (s.clashUntil ?? 0) && now() >= (s.nextClash ?? 0) && now() >= s.stunUntil && now() >= s.busyUntil && !s.cloneUntil;
}
function answerChance(d, src) { return 0.22 + 0.03 * iqOf(d) + (areRivals(d, src) ? 0.25 : 0) + (isBoss(d) ? 0.15 : 0); }
const CLASH_CTX = (d) => ({ dist: 10, power: powerOf(d), tPower: powerOf(d), hp: hpPct(d), tHp: 1, adaptTotal: 0, targetType: "", opening: false });
// The fighter's strongest beam or ball that it could use right now.
function clashMoveOf(d) {
  const def = FIGHTERS[d.typeId], s = state(d), ctx = CLASH_CTX(d);
  let best;
  for (const a of def.abilities) {
    if (!a.clash || s.energy < a.cost * 0.5) continue;
    let ok;
    try { ok = !a.cond || a.cond(d, s, ctx); } catch (e) { ok = false; }
    if (ok && (!best || a.clash.o.dmg > best.clash.o.dmg)) best = a;
  }
  if (best) return { ab: best, side: clashSide(d, best.clash.kind, { ...best.clash.o, dmg: best.clash.o.dmg * powerOf(d) / 100 }) };
  const cb = COUNTER_BEAM[d.typeId];
  if (cb && !(d.typeId === "ab:ichigo" && formOf(d) !== 3 && formOf(d) !== 4) && s.energy >= 150) {
    return { cost: 150, side: clashSide(d, "beam", { color: cb[1], width: 1.4, dmg: 50 * powerOf(d) / 100, carve: 1 }) };
  }
  return undefined;
}
function payAnswer(d, m) {
  const s = state(d);
  if (m.ab) { s.energy -= m.ab.cost * 0.6; s.cd[m.ab.id] = now() + m.ab.cd; } else s.energy -= m.cost ?? 100;
}
function tryBeamClash(src, target, o) {
  if ((o.width ?? 1) < 0.75 || src.hasTag("ab_clone") || !alive(target) || !alive(src) || !teamOf(src)) return false;
  const ss = state(src);
  if (now() < (ss.nextClash ?? 0)) return false;
  const A = clashSide(src, "beam", o);
  const ob = activeBeams.get(target.id);  // 1) its own beam is already flying at us: the two meet
  if (ob && ob.target === src.id && now() < ob.until && !inClash(target)) { ob.stop(); return startClash(ob.side, A); }
  const ts = state(target), ch = ts.charging;  // 2) it is charging at us: it lets fly early, straight into our beam
  if (ch && ch.target === src.id && now() < ch.until && !inClash(target) && now() >= (ts.nextClash ?? 0) && !target.hasTag("ab_clone")) {
    ts.charging = undefined;
    return startClash(A, ch.side);
  }
  if (!clashReady(target) || Math.random() > answerChance(target, src)) return false;  // 3) it answers with its own move
  const m = clashMoveOf(target);
  if (!m) return false;
  payAnswer(target, m);
  return startClash(A, m.side);
}
// The first enemy fighter roughly along a ball's path (for balls thrown without a named target).
function guessTarget(src, pos, dir) {
  let best, bestD = 40;
  let list = [];
  try { list = src.dimension.getEntities({ location: pos, maxDistance: 40, families: [FIGHTER_FAMILY] }); } catch (e) { return undefined; }
  const team = teamOf(src);
  for (const o of list) {
    if (!canHit(src, team, o)) continue;
    const to = V.sub(aim(o), pos), d = V.len(to);
    if (d < bestD && (to.x * dir.x + to.y * dir.y + to.z * dir.z) / Math.max(0.01, d) > 0.95) { best = o; bestD = d; }
  }
  return best;
}
// A big ball flying at a fighter: it may answer with a beam or ball of its own, meeting the ball on its way.
function ballCounter(entry, o, dir) {
  if (entry.side.w < 1.1 || !clashOn() || now() < (state(entry.src).nextClash ?? 0)) return;
  const t = o.target ?? o.homing ?? guessTarget(entry.src, entry.pos, dir);
  if (!t || !isFighter(t) || !clashReady(t) || Math.random() > answerChance(t, entry.src)) return;
  const m = clashMoveOf(t);
  if (!m) return;
  payAnswer(t, m);
  const ts = state(t);
  busy(ts, 30); ts.clashUntil = now() + 30;  // it braces and gathers power while the ball comes on
  face(t, aim(entry.src)); setPose(t, m.side.kind === "beam" ? 2 : 4); setExpr(t, 1, 30);
  entry.counter = { t, side: m.side, at: Math.min(8, V.dist(entry.pos, t.location) * 0.45) };
}
function ballClashStep(entry, pos, travelled) {
  entry.pos = pos;
  if (entry.counter) {
    const c = entry.counter;
    if (travelled < c.at) return false;
    entry.counter = undefined;
    if (!alive(c.t) || !alive(entry.src)) return false;
    entry.stop();
    return startClash(entry.side, c.side, { at: pos });
  }
  for (const other of activeBalls) {
    if (other === entry || other.team === entry.team || !other.pos) continue;
    if (V.dist(other.pos, pos) > (entry.side.w + other.side.w) * 0.7 + 1) continue;
    if (!alive(other.src) || !alive(entry.src) || inClash(other.src) || inClash(entry.src)) continue;
    entry.stop(); other.stop();
    return startClash(entry.side, other.side, { at: V.mul(V.add(pos, other.pos), 0.5) });
  }
  return false;
}
function ballOnSegment(src, a, b, width) {
  const team = teamOf(src);
  const ab = V.sub(b, a), L2 = ab.x * ab.x + ab.y * ab.y + ab.z * ab.z;
  for (const bl of activeBalls) {
    if (bl.team === team || !bl.pos || !alive(bl.src) || inClash(bl.src)) continue;
    const k = L2 > 0 ? clamp(((bl.pos.x - a.x) * ab.x + (bl.pos.y - a.y) * ab.y + (bl.pos.z - a.z) * ab.z) / L2, 0, 1) : 0;
    if (V.dist(bl.pos, V.add(a, V.mul(ab, k))) <= width * 0.6 + bl.side.w * 0.6 + 0.6) return bl;
  }
  return undefined;
}
// Big blows (a launching / slamming / exploding strike, a giant fist) can be met by the enemy's own blow.
function bigStrike(o) { return !!(o.launch || o.slam || o.blast || (o.finisher ?? 0) >= (o.dmg ?? 0) * 2); }
function tryFistClash(e, t, o, force = false) {
  if (!clashOn() || !isFighter(e) || !t || !isFighter(t) || !alive(t) || !alive(e) || e.hasTag("ab_clone") || t.hasTag("ab_clone")) return false;
  if (inClash(e) || inClash(t) || !teamOf(e) || now() < (state(e).nextClash ?? 0) || V.dist(e.location, t.location) > 16) return false;
  if (!force && (!clashReady(t) || Math.random() > answerChance(t, e) * 0.6)) return false;
  if (force && now() < (state(t).nextClash ?? 0)) return false;
  return startClash(clashSide(e, "fist", { color: o.color, dmg: o.dmg, blade: o.blade, width: 1 }),
    clashSide(t, "fist", { color: HIT_COLOR[t.typeId] ?? C.white, dmg: 26 * powerOf(t) / 100, blade: SWORDSMEN.has(t.typeId), width: 1 }));
}
function oneOnOne(dim, loc) {
  try { return dim.getEntities({ location: loc, maxDistance: 48, families: [FIGHTER_FAMILY] }).filter((x) => teamOf(x) && alive(x)).length <= 2; } catch (e) { return false; }
}
// Who wins a clash: power, the weight of the move, a little IQ — and only a tiny bit of luck (a 10% edge wins ~9 in 10).
function clashOdds(A, B) {
  const score = (S) => Math.max(1, powerOf(S.e)) * Math.pow(Math.max(4, S.dmg), 0.2) * (1 + 0.03 * iqOf(S.e)) * (isBoss(S.e) ? 1.2 : 1);
  return 1 / (1 + Math.pow(score(B) / score(A), 25));
}
function startClash(A, B, opt = {}) {
  const a = A.e, b = B.e;
  if (!alive(a) || !alive(b) || a.dimension.id !== b.dimension.id) return false;
  const dim = a.dimension;
  const fist = A.kind === "fist";
  if (fist) {  // the two fighters meet face to face
    afterimage(a);
    const d = V.norm({ x: a.location.x - b.location.x, y: 0, z: a.location.z - b.location.z });
    try { a.tryTeleport(V.add(b.location, V.mul(d, 2.4)), { checkForBlocks: true, facingLocation: aim(b) }); } catch (err) { /* ignore */ }
  }
  const T = opt.ticks ?? (fist ? 24 + Math.floor(Math.random() * 8) : 40 + Math.floor(Math.random() * 16));
  const pA = clashOdds(A, B);
  const draw = !fist && Math.abs(pA - 0.5) < 0.03 && Math.random() < 0.3;
  const W = Math.random() < pA ? A : B, L = W === A ? B : A;
  const sgn = W === A ? 1 : -1;  // the knot moves toward b when A wins
  LAST_CLASH = { at: now(), a: a.typeId, b: b.typeId, kind: `${A.kind}/${B.kind}`, pA, winner: draw ? null : W.e.typeId, done: false };
  CLASH_COUNT++;
  for (const S of [A, B]) {
    const s = state(S.e), o = S === A ? b : a;
    s.clashUntil = now() + T + 6; s.nextClash = now() + T + CLASH_REST; s.charging = undefined;
    busy(s, T + 8); slow(S.e, T + 8, 255);
    face(S.e, aim(o));
    // a ball clash pushes with both palms like a beam (the aiming pose drops back to the guard on its own after a moment)
    setPose(S.e, S.kind === "beam" || S.kind === "ball" ? POSE.BEAM_FIRE : S.blade ? POSE.CUT : 5);
    setExpr(S.e, 1, T + 6);
  }
  const ends = () => {
    if (!fist) return [handPos(a, b).pos, handPos(b, a).pos];
    const d = V.norm(V.sub(aim(b), aim(a)));
    return [V.add(aim(a), V.mul(d, 0.8)), V.sub(aim(b), V.mul(d, 0.8))];
  };
  let [ha, hb] = ends();
  const knotAt = (k) => V.add(ha, V.mul(V.sub(hb, ha), k));
  let k0 = 0.5;
  if (opt.at) {
    const ab = V.sub(hb, ha), L2 = Math.max(0.01, ab.x * ab.x + ab.y * ab.y + ab.z * ab.z);
    k0 = clamp(((opt.at.x - ha.x) * ab.x + (opt.at.y - ha.y) * ab.y + (opt.at.z - ha.z) * ab.z) / L2, 0.15, 0.85);
  }
  let k = k0, knot = knotAt(k);
  const vf = [A, B].map((S, j) => {
    const h = j ? hb : ha;
    if (S.kind === "beam") return spawnVfx(dim, 0, h, { color: S.color, size: S.w * 0.85, dir: V.norm(V.sub(knot, h)), life: T + 60 });
    if (S.kind === "ball") return spawnVfx(dim, 1, knot, { color: S.color, size: Math.min(S.w, 4) * 0.5, life: T + 60 });
    return undefined;
  });
  const core = spawnVfx(dim, 1, knot, { slot: 10, size: 0.3, life: T + 60 });
  const floorY = Math.min(a.location.y, b.location.y);
  sound(dim, fist ? "ab.impact" : "mob.wither.shoot", knot, 1.6, 0.6);
  fx(dim, "flash", knot, C.white, 3, 0.2); fx(dim, "shock_v", knot, C.white, 4, 0.3);
  if (!fist && opt.cinema !== false && oneOnOne(dim, knot) && Math.random() < 0.75) cinematicAt(dim, knot, T + 16, 9, knot);
  const n = Math.ceil(T / 2), ph = Math.random() * 6;
  const release = () => {
    killVfx(core);
    for (const x of [a, b]) {
      if (!x.isValid) continue;
      const s = state(x);
      s.clashUntil = now();
      busy(s, x === W.e ? 8 : 4);
      later(8, () => { if (x.isValid && now() >= state(x).busyUntil) setPose(x, 0); });
    }
  };
  every(2, n + 1, (i) => {
    if (!alive(a) || !alive(b)) {
      for (const v of vf) killVfx(v);
      release(); LAST_CLASH.done = true;
      return false;
    }
    [ha, hb] = ends();
    const u = i / n;
    if (i < n) {
      // the knot sways back and forth, the losing side surges once, then the winner drives it home
      const surge = u > 0.3 && u < 0.55 ? Math.sin(((u - 0.3) / 0.25) * Math.PI) * 0.16 : 0;
      const drive = u < 0.65 ? 0.08 * u : 0.052 + Math.pow((u - 0.65) / 0.35, 2) * 0.45;
      const sway = Math.sin(i * 1.1 + ph) * 0.05 * (1 - u) + (Math.random() - 0.5) * 0.03;
      const kNew = clamp(k0 + sgn * (draw ? 0 : drive - surge) + sway, 0.08, 0.92);
      const pushed = kNew > k ? b : a, back = Math.abs(kNew - k);
      if (back > 0.012 && i % 2 === 0) {  // the side losing ground is shoved back, feet ploughing the floor
        const other = pushed === a ? b : a;
        const d = V.norm({ x: pushed.location.x - other.location.x, y: 0, z: pushed.location.z - other.location.z });
        try { pushed.tryTeleport(V.add(pushed.location, V.mul(d, Math.min(0.5, 0.1 + back * 3))), { checkForBlocks: true, facingLocation: aim(other) }); } catch (err) { /* ignore */ }
        fx(dim, "aura", pushed.location, DUST, 0.9, 0.6, { count: 5 * fxLevel(), speed: 1 });
      }
      k = kNew; knot = knotAt(k);
      for (let j = 0; j < 2; j++) {
        const S = j ? B : A, v = vf[j], h = j ? hb : ha;
        if (S.kind === "beam" && v) {
          orientVfx(v, h, V.norm(V.sub(knot, h))); vset(v, "ab:len", clamp(V.dist(h, knot), 0, 80));
          if (i % 2 === 0) fx(dim, "orb", V.add(h, V.mul(V.sub(knot, h), Math.random())), S.color, S.w * 1.1, 0.25);
        } else if (S.kind === "ball" && v) {
          const away = V.norm(V.sub(h, knot));
          try { v.teleport(V.add(knot, V.mul(away, S.w * 0.35))); } catch (err) { /* ignore */ }
          vset(v, "ab:size", clamp(Math.min(S.w, 4) * 0.5 * VFX_SCALE * (S === W ? 1 + u * 0.3 : 1 - u * 0.25), 0, 40));
        } else if (i % 4 === 0) {  // fists / blades: the arms keep driving in
          setPose(S.e, S.blade ? (i % 8 ? POSE.CUT : 28) : (i % 8 ? 5 : 6));
        }
      }
      const pulse = 1 + Math.sin(i * 2.3) * 0.15;
      try { if (core && core.isValid) core.teleport(knot); } catch (err) { /* ignore */ }
      vset(core, "ab:size", clamp((0.5 + u * 1.8) * pulse * VFX_SCALE * (fist ? 0.45 : 1), 0, 40));
      const ca = i % 2 ? A.color : B.color;
      fx(dim, "flash", knot, C.white, (fist ? 1.3 : 2) + u * 1.4, 0.15);
      fx(dim, "streak", knot, fist && (A.blade || B.blade) ? C.kiYellow : ca, 1.3 + u, 0.3, { count: Math.ceil((5 + u * 6) * fxLevel()), speed: 7 + u * 5 });
      if (i % 3 === 0) fx(dim, "shock_v", knot, ca, 2.5 + u * 2.5, 0.25);
      if (i % 4 === 0) ring(dim, { x: knot.x, y: floorY + 0.15, z: knot.z }, 1 + u * 4, C.white, 12, 0.3);
      if (i % 2 === 0) burst(dim, knot, ca, 6, 4 + u * 4, 0.35, 0.35);
      if (i % 4 === 1) shake(dim, knot, 0.12 + u * 0.3, 0.25);
      if (i % 3 === 0) sound(dim, fist ? ((A.blade || B.blade) ? "random.anvil_land" : "ab.impact") : "mob.blaze.shoot", knot, 0.7 + u, 0.5 + u * 0.7);
      if (i === Math.floor(n * 0.6) && !fist) {  // the ground under the knot gives way
        carve(dim, { x: knot.x, y: floorY - 0.5, z: knot.z }, 2.6, 40, Math.max(carvePower(a), carvePower(b)));
        fx(dim, "shock", { x: knot.x, y: floorY + 0.1, z: knot.z }, DUST, 7, 0.5);
      }
      return;
    }
    // ---- the end of the struggle
    LAST_CLASH.done = true;
    sound(dim, "random.explode", knot, 1.4, 0.7); fx(dim, "flash", knot, C.white, 3.2, 0.2);
    if (draw) {  // dead even: both attacks detonate between them and both fighters are thrown back
      for (const v of vf) fadeVfx(v, 1, 4);
      killVfx(core);
      const dmg = (A.dmg + B.dmg) * 0.3;
      explosion(a, knot, { radius: 4, dmg, color: A.color, knock: 2.5, carve: 3 });
      hitArea(b, knot, 4, dmg, new Set(), { knock: 2.5, lift: 0.3 });
      later(1, () => { if (alive(a) && alive(b)) { launch(b, a, 1); launch(a, b, 1); } });
      release();
      return false;
    }
    const w = W.e, l = L.e, wi = W === A ? 0 : 1, wv = vf[wi], lv = vf[1 - wi];
    killVfx(lv); burst(dim, knot, L.color, 20, 6, 0.4, 0.5);
    const hw = wi === 0 ? ha : hb;
    if (W.kind === "beam" && wv) {  // the winner's beam surges through to the loser
      every(1, 3, (j) => { if (!alive(l)) return false; orientVfx(wv, hw, V.norm(V.sub(aim(l), hw))); vset(wv, "ab:len", clamp(V.dist(hw, aim(l)) * (j + 1) / 3 + 2, 0, 80)); });
      later(10, () => fadeVfx(wv, W.w * 0.85, 6));
    } else if (W.kind === "ball" && wv) {
      every(1, 4, (j) => { if (!alive(l)) return false; try { wv.teleport(V.add(knot, V.mul(V.sub(aim(l), knot), (j + 1) / 4))); } catch (err) { /* ignore */ } });
      later(5, () => killVfx(wv));
    }
    killVfx(core);
    later(fist ? 1 : 4, () => {
      if (!alive(l) || !w.isValid) return;
      if (W.kind === "fist") {
        impactFrame(w, l); deal(w, l, W.dmg * 1.3);
        fx(dim, "shock", l.location, W.color, 8, 0.5); burst(dim, aim(l), W.color, 30, 5, 0.45, 0.5);
        launch(w, l, 1.25);
      } else {
        explosion(w, aim(l), { radius: 2.5 + W.w * 0.8, dmg: W.dmg * 1.35, color: W.color, knock: 2.4, carve: Math.min(4, (W.carve ?? 1) + 1.5), color: W.color });
      }
      if (alive(l) && isFighter(l)) { const ls = state(l); ls.stunUntil = Math.max(ls.stunUntil, now() + 16); setExpr(l, 2, 16); }
      if (w.isValid) setExpr(w, 1, 16);
    });
    release();
    return false;
  });
  return true;
}

// ------------------------------------------------------------------ rivalries
// Canon rivals meeting one-on-one get a rivalry intro during the countdown (lightning crackling between them, their
// auras flaring, "RIVALS" under the countdown), they answer each other's big moves far more often, and at FIGHT! they
// rush in and their first blows collide.
const NARUTOS = ["ab:naruto_kid", "ab:naruto_teen", "ab:naruto_war", "ab:naruto_adult"];
const SASUKE_IDS = ["ab:sasuke_kid", "ab:sasuke", "ab:sasuke_war", "ab:sasuke_adult"];
const RIVAL_PAIRS = [
  ["goku", "vegeta"], ["goku", "frieza"], ["goku", "broly"], ["vegeta", "frieza"], ["vegeta", "broly"], ["gohan", "cell"], ["goku", "cell"],
  ["goku", "beerus"], ["goku", "piccolo"], ["gojo", "sukuna"], ["gojo", "toji"], ["yuji", "sukuna"], ["yuji_final", "sukuna"], ["yuji", "mahito"],
  ["yuji_final", "mahito"], ["megumi", "sukuna"], ["sukuna", "mahoraga_general"], ["luffy", "kaido"], ["zoro", "kaido"], ["luffy", "shanks"], ["ichigo", "aizen"], ["ichigo", "ulquiorra"],
  ["ichigo", "kenpachi"], ["ichigo", "byakuya"], ["tanjiro", "muzan"], ["tanjiro_demon", "muzan"], ["rengoku", "akaza"], ["tanjiro", "akaza"],
  ["giyu", "akaza"], ["gyomei", "muzan"], ["deku", "bakugo"], ["deku", "shigaraki"], ["allmight", "shigaraki"], ["todoroki", "endeavor"],
  ["gon", "hisoka"], ["netero", "meruem"], ["denji", "makima"], ["denji", "reze"], ["aki", "makima"], ["power", "makima"], ["kurapika", "hisoka"],
  ["madara", "naruto_war"], ["madara", "sasuke_war"], ["itachi", "sasuke"], ["itachi", "sasuke_kid"], ["pain", "naruto_teen"], ["minato", "madara"],
  ["kakashi", "madara"], ["sanemi", "muzan"], ["killua", "gon"], ["ace", "luffy"],
].map(([x, y]) => ["ab:" + x, "ab:" + y]);
for (const n1 of NARUTOS) for (const s1 of SASUKE_IDS) RIVAL_PAIRS.push([n1, s1]);
RIVAL_PAIRS.push(...[["gogeta", "broly"], ["goku", "jiren"], ["vegeta", "jiren"], ["goku", "goku_black"], ["vegeta", "goku_black"]].map(([x, y]) => ["ab:" + x, "ab:" + y]));  // v2.1 batch A
const RIVALS = new Set(RIVAL_PAIRS.flatMap(([x, y]) => [`${x}|${y}`, `${y}|${x}`]));
function areRivals(a, b) { return !!a && !!b && RIVALS.has(`${a.typeId}|${b.typeId}`); }
let LAST_RIVALRY = null;
function rivalIntro(a, b) {
  const dim = a.dimension;
  LAST_RIVALRY = { a: a.typeId, b: b.typeId, at: now() };
  every(10, 6, (i) => {
    if (!alive(a) || !alive(b)) return false;
    const pa = V.up(a.location, 1.2), pb = V.up(b.location, 1.2), mid = V.mul(V.add(pa, pb), 0.5);
    for (let s = 0; s <= 6; s++) {  // a jagged bolt of lightning between the two
      const p = V.add(V.add(pa, V.mul(V.sub(pb, pa), s / 6)), { x: (Math.random() - 0.5) * 0.8, y: (Math.random() - 0.5) * 0.8, z: (Math.random() - 0.5) * 0.8 });
      fx(dim, "orb", p, i % 2 ? HIT_COLOR[a.typeId] ?? C.white : HIT_COLOR[b.typeId] ?? C.white, 0.4, 0.2);
    }
    fx(dim, "flash", mid, C.white, 1.6, 0.15);
    for (const x of [a, b]) fx(dim, "aura", x.location, HIT_COLOR[x.typeId] ?? C.white, 1.4, 0.6, { count: 10 * fxLevel(), speed: 2 });
    if (i % 2 === 0) sound(dim, "ambient.weather.thunder", mid, 0.5, 1.4);
  });
  later(67, () => {  // FIGHT!: they rush each other and their first blows collide
    if (!alive(a) || !alive(b) || inClash(a) || inClash(b)) return;
    tryFistClash(a, b, { color: HIT_COLOR[a.typeId] ?? C.white, dmg: 24 * powerOf(a) / 100, blade: SWORDSMEN.has(a.typeId) }, true);
  });
}
// Text under the 3-2-1 countdown: the tournament round, the boss raid, or a rivalry.
function countdownSubtitle(dim, loc) {
  let list = [];
  try { list = dim.getEntities({ location: loc, maxDistance: 64, families: [FIGHTER_FAMILY] }).filter((x) => teamOf(x) && alive(x) && !x.hasTag("ab_clone")); } catch (e) { list = []; }
  const rivals = !BOSS && list.length === 2 && teamOf(list[0]) !== teamOf(list[1]) && areRivals(list[0], list[1]);
  if (rivals) rivalIntro(list[0], list[1]);
  if (TOUR && TOUR.cur) return TOUR.cur.sub + (rivals ? " §6§l- RIVALS" : "");
  if (BOSS) return BOSS.sub;
  return rivals ? `§6§lRIVALS §r§f${FIGHTERS[list[0].typeId].name} §7vs §f${FIGHTERS[list[1].typeId].name}` : undefined;
}

// ===== v2.1 batch C =====
// Yoriichi Tsugikuni, Kokushibo (Upper Moon One), Whitebeard (Edward Newgate). Every table below is merged into the
// shared maps (Object.assign / Set.add) so the batches stay independent of each other.
const V21C = {
  sun: { red: 1, green: 0.5, blue: 0.12 }, sunHot: { red: 1, green: 0.28, blue: 0.08 },
  moon: { red: 0.72, green: 0.42, blue: 1 }, quake: { red: 0.86, green: 0.95, blue: 1 },
};
// See-Through World: he reads every muscle of the opponent; blows that come in are cut down before they land
// (the same parry-and-counter as Dead Calm, s.calmUntil), the air round him shimmering faintly
const seeThroughWorld = (col, say, pose = 0) => ({ id: "deadcalm", label: "See-Through World", cd: 380, cost: 110, min: 0, max: 8, weight: 6,
  run(e, s) {
    busy(s, 10); setPose(e, pose); announce(e, say);
    s.calmUntil = now() + 70;
    every(6, 12, () => { if (e.isValid) ring(e.dimension, V.up(e.location, 0.1), 2.2, col, 10, 0.2); });
  } });
// A Moon Breathing cut flying out, small crescent moons scattered along it (three faint dots on a little arc each)
function moonSlash(src, t, o) {
  const dim = src.dimension;
  const { pos, dir: d0 } = handPos(src, alive(t) ? t : src);
  const side = sideOf(d0);
  const dir = o.yaw ? V.norm(V.add(d0, V.mul(side, o.yaw))) : d0;
  const v = slashVfx(dim, pos, dir, o.color, o.size ?? 1.4, o.roll);
  const range = o.range ?? 22, n = Math.ceil(range / 1.6), hit = new Set();
  flyVfx(v, pos, dir, 1.6, range);  // W2
  let p = pos;
  every(1, n, (i) => {
    p = V.add(p, V.mul(dir, 1.6));
    flyTo(v, p);  // W2
    if (i % 2 === 0) {
      const c = V.add(p, { x: (Math.random() - 0.5) * 2.4, y: (Math.random() - 0.3) * 1.8, z: (Math.random() - 0.5) * 2.4 });
      for (let j = 0; j < 3; j++) {
        const a = -1 + j;
        fx(dim, "orb", V.add(c, V.add(V.mul(side, Math.sin(a) * 0.35), { x: 0, y: Math.cos(a) * 0.35, z: 0 })), o.color, 0.16, 0.35);
      }
    }
    hitArea(src, p, 1.4, o.dmg, hit, { knock: 0.4 });
    if (o.carve && i % 2 === 0) carve(dim, p, 1, 8, powerOf(src));
    if (i >= n - 1) { killVfx(v); return false; }
  });
  later(n + 2, () => killVfx(v));
}
const moonCuts = (id, label, o) => ({ id, label, cd: o.cd ?? 180, cost: o.cost ?? 90, min: 0, max: o.max ?? 24, weight: o.weight ?? 6, cond: o.cond,
  run(e, s, t) {  // one or more Moon Breathing cuts released together (a fan, a cross) or one after the other
    const n = o.yaws.length, gap = o.gap ?? 0;
    busy(s, 12 + n * gap); face(e, aim(t)); announce(e, o.say);
    o.yaws.forEach((y, i) => later(1 + i * gap, () => {
      if (!e.isValid) return;
      setPose(e, o.poses[i % o.poses.length]);
      moonSlash(e, t, { color: V21C.moon, dmg: o.dmg * powerOf(e) / 100, yaw: y, roll: (o.roll ?? 0) + (o.rolls ? o.rolls[i] : i * 40), size: o.size, range: o.range, carve: true });
    }));
    later(10 + n * gap, () => { if (e.isValid) setPose(e, 0); });
  } });
// The Gura Gura no Mi: the punch cracks the air itself like glass and a shockwave runs out along the ground
function quakeWave(e, t, o) {
  const dim = e.dimension;
  const { pos, dir } = handPos(e, alive(t) ? t : e);
  const flat = V.norm({ x: dir.x, y: 0, z: dir.z }), side = sideOf(flat);
  const crack = V.add(pos, V.mul(flat, 0.8));
  for (let k = 0; k < 5; k++) {  // jagged white cracks spreading in the air from the fist
    const a = k * 1.256 + Math.random() * 0.4;
    let p = crack;
    for (let j = 0; j < 4; j++) {
      p = V.add(p, V.add(V.mul(side, Math.cos(a + (j % 2 ? 0.4 : -0.4)) * 0.45), { x: 0, y: Math.sin(a) * 0.45, z: 0 }));
      fx(dim, "orb_solid", p, C.white, 0.2, 0.7);
    }
  }
  fx(dim, "flash", crack, C.white, 2.6, 0.2);
  sound(dim, "random.glass", crack, 1, 0.6); sound(dim, "ab.boom", crack, 1, 0.7);
  shake(dim, crack, o.shake ?? 0.6, 0.6);
  const hit = new Set(), len = o.len ?? 8;
  every(1, len, (i) => {
    if (!e.isValid) return false;
    const p = V.add(crack, V.mul(flat, 1.2 + i * 1.5));
    fx(dim, "shock_v", p, V21C.quake, 2.4 + i * 0.2, 0.3);
    hitArea(e, p, 1.9, o.dmg, hit, { knock: o.knock ?? 3, lift: 0.6 });
    if (i % 2 === 0) carve(dim, { x: p.x, y: e.location.y - 1, z: p.z }, 1.3, 12, powerOf(e));  // the floor cracks under the wave
  });
}

const YORIICHI = {
  name: "Yoriichi", color: "§c", energy: 1300, regen: 26, energyName: "§6SUN BREATH",
  dodge: (e) => (formOf(e) ? 0.3 : 0.24),  // the See-Through World: he is never where the blow lands
  forms: [{ label: "Sun Breathing", power: 128 }, { label: "Demon Slayer Mark — Selfless State", power: 145, aura: V21C.sun }],
  thresholds: [0.5], transformCd: 120, formSound: [null, "mob.blaze.shoot"],
  abilities: [
    breath("dance", "First Form: Dance", V21C.sun, { say: "§6§lSun Breathing, First Form: Dance", hits: 2, dmg: 11, finisher: 16, poses: [POSE.YR_FLOW, POSE.YR_DANCE] }),
    breath("clearsky", "Second Form: Clear Blue Sky", V21C.sun, { say: "§6§lSecond Form: Clear Blue Sky", dmg: 22, launch: 1.1, poses: [POSE.YR_CIRCLE] }),
    SIG.rush("raging", "Third Form: Raging Sun", { say: "§6§lThird Form: Raging Sun", color: V21C.sun, hits: 4, dmg: 7, finisher: 18, poses: [POSE.YR_CIRCLE, POSE.YR_FLOW, POSE.YR_DANCE, POSE.YR_THRUST], cd: 200, cost: 100 }),
    breath("burningbones", "Fourth Form: Burning Bones, Summer Sun", V21C.sun, { say: "§6§lFourth Form: Burning Bones, Summer Sun", hits: 3, dmg: 8, finisher: 18, poses: [POSE.YR_CIRCLE, POSE.YR_FLOW, POSE.YR_CIRCLE] }),
    SIG.wave("settingsun", "Fifth Form: Setting Sun Transformation", { say: "§6§lFifth Form: Setting Sun Transformation", color: V21C.sun, radius: 4.5, dmg: 20, cd: 220, pose: POSE.YR_DANCE }),
    SIG.strike("heathaze", "Sixth Form: Solar Heat Haze", { say: "§6§lSixth Form: Solar Heat Haze §7— the afterimage was a lie", color: V21C.sun, blade: true, behind: true, hits: 2, dmg: 12, finisher: 18, poses: [POSE.YR_FLOW, POSE.YR_DANCE] }),
    breath("radiance", "Seventh Form: Beneficent Radiance", V21C.sun, { say: "§6§lSeventh Form: Beneficent Radiance", dmg: 24, launch: 1.2, poses: [POSE.YR_DANCE] }),
    breath("sunflower", "Eighth Form: Sunflower Thrust", V21C.sun, { say: "§6§lEighth Form: Sunflower Thrust", dmg: 22, launch: 1.0, poses: [POSE.YR_THRUST] }),
    { id: "halo", label: "Ninth Form: Dragon Sun Halo Head Dance", cd: 300, cost: 160, min: 0, max: 22, weight: 7,
      run(e, s, t) {  // a fiery dragon of halos winds from his blade to the enemy, and he is there with it
        busy(s, 26); announce(e, "§6§lNinth Form: Dragon Sun Halo Head Dance");
        if (!alive(t)) return;
        const dim = e.dimension, a = V.up(e.location, 1.2);
        every(4, 3, (i) => { if (e.isValid) setPose(e, [POSE.YR_FLOW, POSE.YR_CIRCLE, POSE.YR_DANCE][i]); });
        every(1, 12, (i) => {
          if (!e.isValid || !alive(t)) return false;
          const d = V.sub(aim(t), a), f = (i + 1) / 12, sd = sideOf(V.norm(d));
          const p = V.add(V.add(a, V.mul(d, f)), V.add(V.mul(sd, Math.sin(f * Math.PI * 3) * 1.2), { x: 0, y: Math.cos(f * Math.PI * 3) * 0.6, z: 0 }));
          fx(dim, "orb", p, i % 3 ? V21C.sun : C.gold, 0.5, 0.5);
          if (i % 3 === 0) ring(dim, p, 0.6, V21C.sun, 6, 0.16);
        });
        later(12, () => {
          if (!alive(t) || !e.isValid) return;
          teleportNear(e, t, true, 1.4); setPose(e, POSE.YR_CIRCLE);
          const v = slashVfx(dim, aim(t), V.norm(V.sub(aim(t), V.up(e.location, 1.2))), V21C.sun, 2, 30); later(5, () => killVfx(v));
          deal(e, t, 34 * powerOf(e) / 100); burst(dim, aim(t), V21C.sun, 18, 3, 0.4, 0.5); launch(e, t, 1.2);
        });
        later(24, () => { if (e.isValid) setPose(e, 0); });
      } },
    SIG.slash("firewheel", "Tenth Form: Fire Wheel", { say: "§6§lTenth Form: Fire Wheel", color: V21C.sun, count: 1, dmg: 22, size: 2.2, cd: 200, poses: [POSE.YR_CIRCLE] }),
    SIG.rush("rainbow", "Eleventh Form: Fake Rainbow", { say: "§6§lEleventh Form: Fake Rainbow §7— his afterimages everywhere", color: V21C.sun, hits: 5, dmg: 6, finisher: 16, poses: [POSE.YR_DANCE, POSE.YR_FLOW, POSE.YR_THRUST], cd: 220, cost: 110 }),
    breath("flamedance", "Twelfth Form: Flame Dance", V21C.sun, { say: "§6§lTwelfth Form: Flame Dance", hits: 2, dmg: 13, finisher: 20, poses: [POSE.YR_CIRCLE, POSE.YR_DANCE] }),
    SIG.rush("thirteenth", "Thirteenth Form", { say: "§c§lThirteenth Form §7— the twelve forms joined in one endless circle", color: V21C.sunHot, hits: 12, dmg: 5, finisher: 36,
      poses: [POSE.YR_FLOW, POSE.YR_CIRCLE, POSE.YR_DANCE, POSE.YR_THRUST], cd: 600, cost: 320, cond: G(1) }),
    seeThroughWorld(V21C.sun, "§6§lThe See-Through World §7— he sees every muscle move", POSE.YR_CALM),
  ],
};

const KOKUSHIBO = {
  name: "Kokushibo", color: "§5", energy: 1300, regen: 24, energyName: "§5MOON BREATH",
  dodge: (e) => (formOf(e) ? 0.2 : 0.18),
  forms: [{ label: "Upper Moon One", power: 80, aura: C.blood }, { label: "Final Form — Kyokokukamusari Unleashed", power: 90, aura: V21C.moon }],
  thresholds: [0.5], transformCd: 120, formSound: [null, "mob.wither.ambient"],
  abilities: [
    breath("evening", "First Form: Dark Moon, Evening Palace", V21C.moon, { say: "§5§lMoon Breathing, First Form: Dark Moon, Evening Palace", dmg: 20, launch: 1.0, poses: [POSE.KK_DRAW] }),
    moonCuts("pearl", "Second Form: Pearl Flower Moongazing", { say: "§5§lSecond Form: Pearl Flower Moongazing", yaws: [-0.3, 0, 0.3], dmg: 11, poses: [POSE.KK_SWEEP] }),
    moonCuts("loathsome", "Third Form: Loathsome Moon, Chains", { say: "§5§lThird Form: Loathsome Moon, Chains", yaws: [0, 0], rolls: [45, -45], gap: 3, dmg: 13, poses: [POSE.KK_SWEEP, POSE.KK_SWEEP_BACK] }),
    SIG.wave("eddy", "Fifth Form: Moon Spirit Calamitous Eddy", { say: "§5§lFifth Form: Moon Spirit Calamitous Eddy", color: V21C.moon, radius: 5.5, dmg: 22, cd: 230, pose: POSE.KK_MULTI }),
    moonCuts("perpetual", "Sixth Form: Perpetual Night, Lonely Moon", { say: "§5§lSixth Form: Perpetual Night, Lonely Moon - Incessant", yaws: [-0.15, 0.1, -0.05, 0.15, 0], gap: 2, dmg: 8, poses: [POSE.KK_MULTI], cd: 220, cost: 110 }),
    moonCuts("tenman", "Fourteenth Form: Catastrophe, Tenman Crescent Moon", { say: "§5§lFourteenth Form: Catastrophe, Tenman Crescent Moon", yaws: [-0.6, -0.3, 0, 0.3, 0.6], rolls: [0, 60, 120, 180, 240],
      dmg: 13, range: 26, size: 1.8, poses: [POSE.KK_BIG], cd: 300, cost: 170, cond: G(1) }),
    moonCuts("moonbow", "Sixteenth Form: Moonbow, Half Moon", { say: "§5§lSixteenth Form: Moonbow, Half Moon §7— the branching blade sweeps the field", yaws: [0, 0, 0], rolls: [80, 90, 100],
      dmg: 15, range: 32, size: 2.6, max: 30, poses: [POSE.KK_BIG], cd: 340, cost: 190, cond: G(1) }),
    regenAbility("Upper Moon Regeneration", "§5§l(the wound closes in an instant)", 0.08),
    seeThroughWorld(V21C.moon, "§5§lThe See-Through World §7— the world his brother saw", POSE.KK_STANCE),
  ],
};

const WHITEBEARD = {
  name: "Whitebeard", color: "§f", energy: 1500, regen: 24, energyName: "§bQUAKE", dodge: () => 0.05,
  forms: [{ label: "Strongest Man in the World", power: 142 }, { label: "Last Stand", power: 160, aura: V21C.quake }],
  thresholds: [0.35], transformCd: 140, formSound: [null, "mob.enderdragon.growl"],
  abilities: [
    { id: "quakepunch", label: "Gura Gura no Mi: Quake Punch", cd: 220, cost: 130, min: 0, max: 14, weight: 8,
      run(e, s, t) {  // he punches the air itself: it cracks like glass and the shockwave tears forward
        busy(s, 18); face(e, aim(t)); setPose(e, POSE.WB_GRAB); announce(e, "§f§lGurararara! §7— the air cracks");
        later(6, () => { if (!e.isValid) return; setPose(e, POSE.WB_QUAKE); quakeWave(e, t, { dmg: 40 * powerOf(e) / 100, len: 8, shake: 0.7 }); });
        later(16, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "quakebubble", label: "Quake Bubble", cd: 260, cost: 150, min: 0, max: 10, weight: 7,
      run(e, s, t) {  // the vibration gathers round his fist in a white bubble, then it is driven into the enemy
        busy(s, 22); setPose(e, POSE.WB_BUBBLE); announce(e, "§f§lQuake Bubble");
        const dim = e.dimension;
        every(2, 5, () => { if (e.isValid) { const { pos } = handPos(e, alive(t) ? t : e); sphereFx(dim, pos, 0.75, V21C.quake, 5, 0.22, "orb", 0.3); } });
        later(10, () => {
          if (!alive(t) || !e.isValid) return;
          if (V.dist(e.location, t.location) > 3.5) teleportNear(e, t, false, 2.2);
          face(e, aim(t)); setPose(e, POSE.WB_QUAKE);
          deal(e, t, 40 * powerOf(e) / 100);
          explosion(e, aim(t), { radius: 3, dmg: 10 * powerOf(e) / 100, color: V21C.quake, knock: 2.6, carve: 1 });
          sound(dim, "random.glass", aim(t), 1, 0.5);
          launch(e, t, 1.25);
        });
        later(20, () => { if (e.isValid) setPose(e, 0); });
      } },
    SIG.strike("bisento", "Bisento Sweep", { say: "§f§lHrrah!", color: V21C.quake, blade: true, hits: 2, dmg: 14, finisher: 22, launch: 1.4, size: 2.4, poses: [POSE.WB_SWEEP, POSE.WB_CHOP], cd: 150, cost: 70 }),
    { id: "seaquake", label: "Sea-Quake", cd: 300, cost: 180, min: 0, max: 20, weight: 7,
      run(e, s, t) {  // a blow to the ground: the quake runs across the floor in a rolling wave, cracking it
        busy(s, 24); face(e, aim(t)); setPose(e, POSE.WB_TWOHAND); announce(e, "§b§lKaishin! §7— Sea-Quake");
        const dim = e.dimension, start = e.location;
        const dir = V.norm({ x: (alive(t) ? t.location.x : start.x + 1) - start.x, y: 0, z: (alive(t) ? t.location.z : start.z) - start.z });
        const hit = new Set();
        later(5, () => {
          shake(dim, start, 0.6, 0.8); sound(dim, "ab.boom", start, 1, 0.6);
          every(1, 14, (i) => {
            if (!e.isValid) return false;
            const p = V.add(start, V.mul(dir, 1.5 + i * 1.4));
            ring(dim, V.up(p, 0.15), 1.2, V21C.quake, 8, 0.24);
            if (i % 2 === 0) fx(dim, "shock", p, V21C.quake, 3, 0.4);
            hitArea(e, V.up(p, 0.6), 2.2, 30 * powerOf(e) / 100, hit, { knock: 2.2, lift: 0.9 });
            carve(dim, V.up(p, -1), 1.4, 12, powerOf(e));
          });
        });
        later(20, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "wbhaki", label: "Conqueror's Haki", cd: 420, cost: 160, min: 0, max: 30, weight: 6, run(e, s) { conqueror(e, s); } },
    SIG.strike("gekishin", "Quake Bisento: Gekishin", { say: "§b§lGekishin! §7— the quake rides the bisento's edge", color: V21C.quake, blast: true, slam: true, blade: true, hits: 1, dmg: 56, size: 2.8,
      cd: 360, cost: 220, poses: [POSE.WB_CHOP], cond: G(1) }),
  ],
};

Object.assign(FIGHTERS, { "ab:yoriichi": YORIICHI, "ab:kokushibo": KOKUSHIBO, "ab:whitebeard": WHITEBEARD });
Object.assign(IQ, { "ab:yoriichi": 10, "ab:kokushibo": 9, "ab:whitebeard": 8 });
Object.assign(COMBOS, {
  "ab:yoriichi": [["cut_r", "rising", "cut_r", "sweep"], ["thrust", "cut_r", "rising", "cleave"], ["bladerush", "sweep", "rising"], ["blink", "cut_r", "sweep", "cleave"]],
  "ab:kokushibo": [["sweep", "cut_r", "rising"], ["cut_r", "cut_r", "sweep", "cleave"], ["bladerush", "sweep", "kick"], ["blink", "rising", "sweep"]],
  "ab:whitebeard": [["jab_r", "jab_l", "smash"], ["sweep", "jab_r", "upper", "smash"], ["jab_l", "kick_r", "sweep", "kiburst"]],
});
Object.assign(HIT_COLOR, { "ab:yoriichi": V21C.sun, "ab:kokushibo": V21C.moon, "ab:whitebeard": V21C.quake });
Object.assign(VICTORY, { "ab:yoriichi": 0, "ab:kokushibo": 0, "ab:whitebeard": 22 });
Object.assign(ENTRANCE, { "ab:yoriichi": POSE.YR_CALM, "ab:kokushibo": POSE.KK_STANCE, "ab:whitebeard": 22 });
Object.assign(ENTRANCE_LINES, {
  "ab:yoriichi": "§c§lWe were born into this world with a purpose. §7— Yoriichi Tsugikuni",
  "ab:kokushibo": "§5§lI wanted to become you... §7— Kokushibo",
  "ab:whitebeard": "§f§lGurararara! Who do you think I am? §7— Whitebeard",
});
for (const id of ["ab:yoriichi", "ab:kokushibo"]) { CALM.add(id); SWORDSMEN.add(id); }
for (const [x, y] of [["yoriichi", "kokushibo"], ["yoriichi", "muzan"], ["whitebeard", "shanks"], ["whitebeard", "kaido"], ["whitebeard", "ace"]]) {
  RIVAL_PAIRS.push(["ab:" + x, "ab:" + y]);
  RIVALS.add(`ab:${x}|ab:${y}`); RIVALS.add(`ab:${y}|ab:${x}`);
}
// ===== end v2.1 batch C =====

// ------------------------------------------------------------------ shared helpers for the modes
const peakOf = (id) => { const d = FIGHTERS[id]; return Math.max(...d.forms.map((f) => f.power)) * (d.ego ? 1 + (d.egoMax ?? 0.1) : 1); };
const nameOf = (id) => FIGHTERS[id]?.name ?? prettyType(id);
function shuffle(a) { for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; }
function titleNear(dim, loc, title, sub, stay = 40) {
  for (const p of nearbyPlayers(dim, loc, 96)) {
    try { p.onScreenDisplay.setTitle(title, { subtitle: sub ?? "", fadeInDuration: 5, stayDuration: stay, fadeOutDuration: 10 }); } catch (e) { /* ignore */ }
  }
}
function chatNear(dim, loc, lines) {
  for (const p of nearbyPlayers(dim, loc, 96)) { try { p.sendMessage(lines.join("\n")); } catch (e) { /* ignore */ } }
}
// where a mode's fights take place: the arena's team pads, or the open ground in front of the player
function modeField(p) {
  const arena = nearArena(p);
  const d = arena ? { x: 0, y: 0, z: 1 } : V.norm({ x: p.getViewDirection().x, y: 0, z: p.getViewDirection().z });
  const mid = arena ? { x: arena.x, y: arena.y, z: arena.z } : V.add(p.location, V.mul(d, 16));
  return { dim: p.dimension, mid, d, side: arena ? { x: 1, y: 0, z: 0 } : sideOf(d), gap: arena ? 15 : 8 };
}
function spawnFighter(dim, id, at) {
  try { return dim.spawnEntity(id, at); } catch (e) { warn("mode spawn", e); return undefined; }
}
function removeFighter(e) {  // leaves the field: a flash, and its clones, domain and summons go with it
  if (!e || !e.isValid) return;
  try {
    const ds = states.get(e.id);
    if (ds && ds.clones) for (const c of ds.clones) poof(c);
    breakDome(e.id, false); breakDome(`shrine${e.id}`, false);
    fx(e.dimension, "flash", V.up(e.location, 1), C.white, 2.4, 0.2); fx(e.dimension, "aura", e.location, C.white, 1.2, 0.6, { count: 16 * fxLevel(), speed: 3 });
    states.delete(e.id);
    e.remove();
  } catch (err) { /* ignore */ }
}
function fireworks(dim, center, bursts = 10) {
  const cols = [C.gold, C.red, C.kameBlue, C.zoro, C.purple, C.white, C.fire];
  every(7, bursts, (i) => {
    const a = Math.random() * Math.PI * 2, r = 5 + Math.random() * 8;
    const ground = { x: center.x + Math.cos(a) * r, y: center.y, z: center.z + Math.sin(a) * r };
    const top = V.up(ground, 10 + Math.random() * 6), col = cols[i % cols.length];
    sound(dim, "firework.launch", ground, 1, 1);
    every(1, 6, (j) => fx(dim, "orb", V.add(ground, V.mul(V.sub(top, ground), (j + 1) / 6)), C.kiYellow, 0.3, 0.3));
    later(7, () => {
      sphereFx(dim, top, 2.6, col, 22, 0.45, "orb", 0.9);
      burst(dim, top, col, 30, 6, 0.4, 1.0);
      fx(dim, "flash", top, col, 2.2, 0.2);
      sound(dim, i % 3 ? "firework.blast" : "firework.large_blast", top, 1.4, 1);
      later(8, () => sound(dim, "firework.twinkle", top, 1, 1));
    });
  });
}

// ------------------------------------------------------------------ Boss Raid
// One giant boss against a whole team. Boss Crown: use = a random boss (or the one chosen with sneak + use) against
// four heroes picked to be weaker one by one but a match together; hit a fighter = it becomes the boss against every
// other fighter nearby (or four fresh heroes if there are none). The boss is scaled up (entity group ab:boss), shows
// the boss health bar, has a big health pool and hits harder; at 66% and 33% health it flies into a rage (roar,
// shockwave, its techniques ready again, one form up, harder blows, ground slams).  /scriptevent ab:boss kaido 4
const BOSS_POOL = ["ab:kaido", "ab:meruem", "ab:muzan", "ab:broly", "ab:madara"];
const RAGE = ["", "", "§c§lENRAGED", "§4§lBERSERK"];
let BOSS = null;
const bossPick = new Map();
function isBoss(e) { return !!BOSS && !!e && e.id === BOSS.id; }
function bossTag(e) { return `§4§l${FIGHTERS[e.typeId].name.toUpperCase()}${BOSS.phase > 1 ? ` §r${RAGE[BOSS.phase]}` : ""}`; }
// Between the boss and the heroes most of the power gap is taken out of each blow (the normal duel rules would let a
// far stronger boss erase weaker heroes one blow at a time and shrug theirs off) and put into the boss's health
// pool instead: the boss outlasts the team rather than one-shotting it. A part of the edge stays in the blows.
const BOSS_EDGE = 0.7;  // share of the per-blow power factor taken out (the duel rules' r^3, clamped to 0.08-4)
function bossDamage(src, v, dmg) {
  const duel = src && src.isValid && src !== v && isFighter(src) && isFighter(v);
  const f = duel ? clamp(Math.pow(powerOf(src) / Math.max(1, powerOf(v)), 3), 0.08, 4) : 1;
  const undo = Math.pow(f, -BOSS_EDGE);
  if (duel && isBoss(src)) dmg *= BOSS.dmg * undo;
  if (isBoss(v)) dmg = Math.min(dmg * undo, (health(v)?.effectiveMax ?? 1000) * 0.08) / BOSS.mul;
  return dmg;
}
// The boss's health pool grows with the team it faces: N heroes as strong as the boss would need a pool of about
// N(N+1)/4 for an even fight (the boss takes them down one by one); weaker heroes count for less.
function bossPool(bossPeak, heroPeaks) {
  const n = heroPeaks.reduce((s, p) => s + Math.pow(Math.min(1.3, p / bossPeak), BOSS_POOL_EXP), 0);
  return clamp(n * (n + 1) / 4 * BOSS_POOL_K, 1.2, 12);
}
const BOSS_POOL_K = 2.0, BOSS_POOL_EXP = 2.0;  // tuned in the sim: a raid is about even, the boss a little ahead
function makeBoss(e, heroes) {
  const pb = peakOf(e.typeId);
  BOSS = { id: e.id, ent: e, typeId: e.typeId, mul: bossPool(pb, heroes.map(peakOf)), dmg: 1.25, phase: 1, started: now(), slamAt: 0, form: formOf(e),
    heroes: heroes.length, sub: `§4§lBOSS §r§c${FIGHTERS[e.typeId].name} §7vs §9${heroes.length} heroes`, over: false };
  try { e.addTag("ab_boss"); e.triggerEvent("ab:boss_on"); } catch (err) { /* ignore */ }
  const h = health(e); if (h) try { h.setCurrentValue(h.effectiveMax); } catch (err) { /* ignore */ }
  const dim = e.dimension, at = e.location;
  fx(dim, "shock", at, C.haki, 14, 0.8); fx(dim, "flash", V.up(at, 2), C.red, 3.2, 0.3);
  fx(dim, "aura", at, C.black, 2.4, 1.2, { count: 30 * fxLevel(), speed: 3 });
  sound(dim, "ambient.weather.thunder", at, 1.5, 0.7); sound(dim, "mob.enderdragon.growl", at, 1, 0.6); shake(dim, at, 0.5, 0.6);
  return BOSS;
}
function unBoss(e) {
  if (!e || !e.isValid) return;
  try {
    e.removeTag("ab_boss"); e.triggerEvent("ab:boss_off");
    e.triggerEvent(`ab:form_${formOf(e)}`);  // forms with their own size get it back
    if (e.typeId === "ab:luffy") e.triggerEvent("ab:gigant_off");
  } catch (err) { /* ignore */ }
}
function stopBoss() {
  if (!BOSS) return;
  const e = BOSS.ent;
  BOSS = null;
  unBoss(e);
  if (e && e.isValid) updateTag(e);
}
function bossHeroes(bossId, n) {  // weaker one by one (0.35-1.0x the boss's potential), a match together
  const pb = peakOf(bossId);
  const ids = Object.keys(FIGHTERS).filter((id) => id !== bossId);
  const pool = shuffle(ids.filter((id) => { const r = peakOf(id) / pb; return r >= 0.4 && r <= 0.85; }));
  const rest = ids.filter((id) => !pool.includes(id)).sort((x, y) => Math.abs(Math.log(peakOf(x) / pb / 0.65)) - Math.abs(Math.log(peakOf(y) / pb / 0.65)));
  return [...pool, ...rest.filter((id) => peakOf(id) < pb)].slice(0, n);
}
function startBossRaid(p, bossId, n = 4) {
  if (TOUR) { p.onScreenDisplay.setActionBar("§cA tournament is running. §7Sneak + use the Trophy to stop it"); return; }
  stopBoss(); resetTeams(p);
  if (!bossId || !FIGHTERS[bossId]) bossId = BOSS_POOL[Math.floor(Math.random() * BOSS_POOL.length)];
  const heroes = bossHeroes(bossId, clamp(n, 1, 8));
  const F = modeField(p), dim = F.dim;
  const bossAt = V.add(F.mid, V.mul(F.side, -F.gap));
  titleNear(dim, F.mid, "§4§lBOSS RAID", `§c${nameOf(bossId)} §7vs §9${heroes.map(nameOf).join(", ")}`, 50);
  later(4, () => cinematicAt(dim, bossAt, 50, 9, V.up(bossAt, 2.5)));
  const b = spawnFighter(dim, bossId, bossAt);
  if (!b) return;
  if (bossId === "ab:muzan") later(2, () => { try { if (b.isValid) b.triggerEvent(`ab:form_${FIGHTERS[bossId].forms.length - 1}`); } catch (err) { /* ignore */ } });  // his true, final form
  makeBoss(b, heroes);
  const list = [];
  heroes.forEach((id, k) => later(4 + k * 5, () => {
    const at = V.add(V.add(F.mid, V.mul(F.side, F.gap)), V.mul(F.d, (k - (heroes.length - 1) / 2) * 3.5));
    const h = spawnFighter(dim, id, at);
    if (h) list.push(h);
  }));
  later(50, () => {
    LAST_FIGHT_ACTION = -9999;
    if (b.isValid) setTeam(b, RED);
    for (const h of list) if (h.isValid) setTeam(h, BLUE);
  });
}
// Boss Crown hit: this fighter becomes the boss against every other fighter around it.
function crownBoss(p, t) {
  if (!isFighter(t) || !alive(t) || t.hasTag("ab_clone")) return;
  if (TOUR) { p.onScreenDisplay.setActionBar("§cA tournament is running"); return; }
  stopBoss();
  let heroes = [];
  try { heroes = t.dimension.getEntities({ location: t.location, maxDistance: 40, families: [FIGHTER_FAMILY] }).filter((x) => x.id !== t.id && alive(x) && !x.hasTag("ab_clone")).slice(0, 8); } catch (err) { /* ignore */ }
  resetTeams(p);
  if (!heroes.length) {  // nobody to face it: four heroes come to answer
    const ids = bossHeroes(t.typeId, 4);
    const d = V.norm({ x: p.location.x - t.location.x, y: 0, z: p.location.z - t.location.z });
    ids.forEach((id, k) => { const h = spawnFighter(t.dimension, id, V.add(V.add(t.location, V.mul(d, 12)), V.mul(sideOf(d), (k - 1.5) * 3.5))); if (h) heroes.push(h); });
  }
  makeBoss(t, heroes.map((h) => h.typeId));
  titleNear(t.dimension, t.location, "§4§lBOSS RAID", `§c${nameOf(t.typeId)} §7vs §9${heroes.length} heroes`, 40);
  later(heroes.some((h) => !teamOf(h)) ? 30 : 5, () => {
    LAST_FIGHT_ACTION = -9999;
    if (t.isValid) setTeam(t, RED);
    for (const h of heroes) if (h.isValid) setTeam(h, BLUE);
  });
}
function bossRage(e, phase) {
  const s = state(e), def = FIGHTERS[e.typeId], dim = e.dimension;
  BOSS.dmg = 1.25 + 0.2 * (phase - 1);
  s.energy = def.energy; s.cd = {};  // every technique ready again
  busy(s, 30); setPose(e, 22); setExpr(e, 1, 30);
  sound(dim, "mob.enderdragon.growl", e.location, 1.5, 0.7); sound(dim, "ambient.weather.thunder", e.location, 1, 0.6);
  shake(dim, e.location, 0.7, 0.8);
  screenFade(dim, e.location, 48, 0.05, 0.1, 0.5, [120, 0, 0]);
  every(4, 3, (i) => {
    if (!e.isValid) return false;
    fx(dim, "shock", e.location, phase === 3 ? C.red : C.haki, 8 + i * 6, 0.6);
    ring(dim, V.up(e.location, 0.3), 3 + i * 3, phase === 3 ? C.red : C.haki, 24, 0.5);
  });
  fx(dim, "aura", e.location, C.red, 2.4, 1, { count: 40 * fxLevel(), speed: 4 });
  hitArea(e, V.up(e.location, 1), 8, 16 * powerOf(e) / 100, new Set(), { knock: 3, lift: 0.4 });
  carve(dim, V.up(e.location, -0.5), 3, 60, carvePower(e));
  const f = formOf(e);
  if (f < def.forms.length - 1) later(32, () => every(5, 24, () => {  // (after any clash it is locked in)
    if (!alive(e) || formOf(e) !== f) return false;
    if (inClash(e)) return;
    const st = state(e), nf = def.forms[f + 1];
    st.formSince = now();
    transform(e, st, f + 1, nf.label, nf.aura ?? C.red, def.formSound?.[f + 1]);
    return false;
  }));
}
function bossSlam(e) {  // the boss leaps and smashes the ground: a shockwave all around
  const s = state(e), dim = e.dimension;
  busy(s, 22); setPose(e, 3); setExpr(e, 1, 20);
  later(10, () => {
    if (!alive(e)) return;
    setPose(e, POSE.GROUND);
    const at = e.location;
    fx(dim, "shock", at, C.haki, 14, 0.6); fx(dim, "flash", V.up(at, 1), C.white, 3, 0.2);
    ring(dim, V.up(at, 0.2), 6, C.red, 30, 0.5); burst(dim, V.up(at, 0.4), DUST, 30, 6, 0.5, 0.7);
    sound(dim, "ab.boom", at, 1.6, 0.6); shake(dim, at, 0.6, 0.5);
    hitArea(e, V.up(at, 1), 7, 22 * powerOf(e) / 100, new Set(), { knock: 2.8, lift: 0.4 });
    carve(dim, V.up(at, -0.5), 3, 50, carvePower(e));
    later(10, () => { if (e.isValid) setPose(e, 0); });
  });
}
system.runInterval(() => {
  if (!BOSS || BOSS.over) return;
  const e = BOSS.ent;
  if (!e.isValid) return;
  if (!alive(e) || !teamOf(e) || inCountdown()) return;
  const f = formOf(e);
  if (f !== BOSS.form) { BOSS.form = f; try { e.triggerEvent("ab:boss_on"); } catch (err) { /* ignore */ } }  // a new form keeps the boss size
  const hp = hpPct(e);
  const want = hp < 0.33 ? 3 : hp < 0.66 ? 2 : 1;
  if (want > BOSS.phase) { BOSS.phase = want; bossRage(e, want); updateTag(e); return; }
  if (BOSS.phase >= 2 && now() >= BOSS.slamAt && now() >= state(e).busyUntil && !inClash(e)) {
    BOSS.slamAt = now() + (BOSS.phase === 3 ? 140 : 220);
    if (BOSS.slamAt - 140 > BOSS.started) bossSlam(e);
  }
  if (onBeat(20)) fx(e.dimension, "aura", e.location, BOSS.phase === 3 ? C.red : C.haki, 1.8, 0.7, { count: BOSS.phase * 6 * fxLevel(), speed: 2 });
}, 5);
function bossResult(dim, winTeam, winners) {
  const e = BOSS.ent, bossWon = alive(e) && teamOf(e) === winTeam;
  BOSS.over = true;
  healArenaSoon(80);
  if (bossWon) {
    titleNear(dim, e.location, "§4§lTHE BOSS WINS", `§c${nameOf(e.typeId)} §7stands alone`, 60);
    sound(dim, "mob.enderdragon.growl", e.location, 1.5, 0.8);
    later(6, () => cinematic(e, 56, 8));
    later(100, () => { if (BOSS && BOSS.ent === e) stopBoss(); });
  } else {
    const at = winners[0].location;
    titleNear(dim, at, "§a§lBOSS DEFEATED!", `§f${[...new Set(winners.map((w) => nameOf(w.typeId)))].join(", ")}`, 60);
    for (const p of nearbyPlayers(dim, at, 96)) sound(p.dimension, "random.levelup", p.location, 1, 1);
    later(6, () => cinematic(winners[0], 56, 7));
    fireworks(dim, at, 8);
    BOSS = null;
  }
  return true;
}

// ------------------------------------------------------------------ Tournament
// Tournament Trophy: use = start a knockout tournament (sneak + use picks 8, 16, or the fighters standing nearby).
// One match after another in the arena, each with the countdown; between matches the result, the bracket (in chat)
// and the next pairing are shown for a few seconds while the arena heals; the champion is crowned with a title,
// fireworks and a victory camera.  Use during a tournament = show the bracket, sneak + use = stop it.
//   /scriptevent ab:tournament 8|16|here|stop
let TOUR = null;
const tourPick = new Map();
const TOUR_SIZES = [8, 16, "here"];
const ROUND_NAME = (left) => (left === 2 ? "Final" : left === 4 ? "Semi-final" : left === 8 ? "Quarter-final" : `Round of ${left}`);
const MATCH_LIMIT = 3600;  // 3 minutes, then the judges decide on health
function startTournament(p, mode) {
  if (TOUR) { showBracket(); return; }
  stopBoss();
  const F = modeField(p);
  let ids;
  if (mode === "here") {
    let list = [];
    try { list = p.dimension.getEntities({ location: p.location, maxDistance: 40, families: [FIGHTER_FAMILY] }).filter((x) => alive(x) && !x.hasTag("ab_clone")); } catch (e) { /* ignore */ }
    list = list.slice(0, 16);
    if (list.length < 2) { p.onScreenDisplay.setActionBar("§cA tournament needs at least 2 fighters nearby"); return; }
    ids = list.map((x) => x.typeId);
    resetTeams(p);
    for (const x of list) removeFighter(x);  // they wait for their turn off the field
  } else {
    const all = shuffle(Object.keys(FIGHTERS));
    ids = all.slice(0, clamp(Number(mode) || 8, 2, 16));
    resetTeams(p);
  }
  shuffle(ids);
  const size = Math.pow(2, Math.ceil(Math.log2(ids.length)));
  const real = ids.length - size / 2;  // first-round matches; the rest of the field gets a bye
  const round0 = [];
  for (let i = 0; i < size / 2; i++) round0.push(ids[i], i < real ? ids[size / 2 + i] : null);
  TOUR = { ...F, rounds: [round0], r: 0, m: 0, cur: null, results: [], n: ids.length, champion: null };
  titleNear(F.dim, F.mid, "§6§lTOURNAMENT", `§f${ids.length} fighters §7- knockout`, 50);
  sound(F.dim, "random.levelup", F.mid, 1, 0.7);
  later(20, showBracket);
  later(70, tourNext);
}
function stopTournament(p, quiet = false) {
  const T = TOUR;
  if (!T) return;
  TOUR = null;
  if (T.cur) { removeFighter(T.cur.ea); removeFighter(T.cur.eb); }
  if (!quiet) { try { p.onScreenDisplay.setActionBar("§6Tournament stopped"); } catch (e) { /* ignore */ } }
}
function showBracket() {
  const T = TOUR;
  if (!T) return;
  const lines = [`§6§l== TOURNAMENT ==§r §7${T.n} fighters`];
  T.rounds.forEach((rd, ri) => {
    const pairs = [];
    for (let i = 0; i < rd.length / 2; i++) {
      const a = rd[2 * i], b = rd[2 * i + 1], w = T.rounds[ri + 1]?.[i];
      const nm = (x) => (x ? (w === x ? `§a${nameOf(x)}` : w ? `§8${nameOf(x)}` : `§f${nameOf(x)}`) : "§8bye");
      pairs.push(`${nm(a)} §7v ${nm(b)}`);
    }
    if (rd.length > 1) lines.push(`§e${ROUND_NAME(rd.length)}: ${pairs.join("§7, ")}`);
  });
  chatNear(T.dim, T.mid, lines);
}
function tourNext() {
  const T = TOUR;
  if (!T || T.cur) return;
  let round = T.rounds[T.r];
  if (round.length === 1) { tourChampion(round[0], T.lastWinner); return; }
  while (T.m < round.length / 2 && !(round[2 * T.m] && round[2 * T.m + 1])) {  // byes go straight through
    (T.rounds[T.r + 1] ??= [])[T.m] = round[2 * T.m] ?? round[2 * T.m + 1];
    T.m++;
  }
  if (T.m >= round.length / 2) {
    T.r++; T.m = 0;
    round = T.rounds[T.r];
    if (round.length === 1) { tourChampion(round[0], T.lastWinner); return; }
    showBracket();
    later(40, tourNext);
    return;
  }
  const a = round[2 * T.m], b = round[2 * T.m + 1], left = round.length;
  const label = `${ROUND_NAME(left)}${left > 2 ? ` ${T.m + 1}/${left / 2}` : ""}`;
  T.cur = { a, b, label, sub: `§6${label}: §c${nameOf(a)} §7vs §9${nameOf(b)}`, ea: null, eb: null, start: 0, done: false };
  titleNear(T.dim, T.mid, `§6§l${label}`, `§c${nameOf(a)} §7vs §9${nameOf(b)}`, 40);
  later(40, () => {
    const c = T.cur;
    if (TOUR !== T || !c) return;
    c.ea = spawnFighter(T.dim, a, V.add(T.mid, V.mul(T.side, -T.gap)));
    c.eb = spawnFighter(T.dim, b, V.add(T.mid, V.mul(T.side, T.gap)));
    later(6, () => cinematicAt(T.dim, T.mid, 40, 11, V.up(T.mid, 1.2)));
    later(25, () => {
      if (TOUR !== T || T.cur !== c) return;
      LAST_FIGHT_ACTION = -9999;  // every match gets its own countdown
      if (c.ea && c.ea.isValid) setTeam(c.ea, RED);
      if (c.eb && c.eb.isValid) setTeam(c.eb, BLUE);
      c.start = now();
    });
  });
}
function tourMatchEnd(winId, winEnt, how = "") {
  const T = TOUR, c = T && T.cur;
  if (!c || c.done) return;
  c.done = true;
  const loseId = winId === c.a ? c.b : c.a;
  const loser = winId === c.a ? c.eb : c.ea;
  if (alive(loser)) removeFighter(loser);  // decided on the judges' cards: the loser leaves the ring at once, the fight stops
  (T.rounds[T.r + 1] ??= [])[T.m] = winId;
  T.results.push({ round: c.label, winner: winId, loser: loseId, how });
  T.m++;
  T.lastWinner = winEnt;
  const final = T.rounds[T.r].length === 2;
  healArenaSoon(30);
  if (!final) {
    const nextLeft = T.rounds[T.r].length / 2;
    titleNear(T.dim, T.mid, `§e${nameOf(winId)} §fwins!`, `${how ? `§7${how} - ` : ""}§7on to the ${ROUND_NAME(nextLeft)}`, 50);
    later(60, () => {
      if (TOUR !== T) return;
      removeFighter(c.ea); removeFighter(c.eb);
      T.cur = null;
      if (T.m >= T.rounds[T.r].length / 2) showBracket();
      later(60, tourNext);  // the arena heals in the meantime
    });
  } else {
    later(30, () => { if (TOUR !== T) return; removeFighter(winId === c.a ? c.eb : c.ea); T.cur = null; T.r++; tourChampion(winId, winEnt); });
  }
}
function tourChampion(id, ent) {
  const T = TOUR;
  if (!T) return;
  T.champion = id;
  TOUR = null;
  const dim = T.dim;
  let e = ent && ent.isValid ? ent : spawnFighter(dim, id, T.mid);
  let titles = 1;
  try {
    const hall = JSON.parse(world.getDynamicProperty("ab:champions") ?? "{}");
    titles = hall[id] = (hall[id] ?? 0) + 1;
    world.setDynamicProperty("ab:champions", JSON.stringify(hall));
  } catch (err) { /* ignore */ }
  titleNear(dim, T.mid, "§6§lCHAMPION!", `§e${nameOf(id)}${titles > 1 ? ` §7- title no. ${titles}` : ""}`, 80);
  chatNear(dim, T.mid, [`§6§l== CHAMPION: ${nameOf(id)} ==`, ...T.results.slice(-3).map((r) => `§7${r.round}: §a${nameOf(r.winner)} §7beat §f${nameOf(r.loser)}`)]);
  for (const p of nearbyPlayers(dim, T.mid, 96)) sound(p.dimension, "random.levelup", p.location, 1, 1.2);
  fireworks(dim, T.mid, 12);
  healArenaSoon(60);
  if (!e) return;
  later(10, () => {
    if (!e.isValid) return;
    try { e.removeTag(RED); e.removeTag(BLUE); e.triggerEvent("ab:leave_combat"); } catch (err) { /* ignore */ }
    try { e.teleport(T.mid, { facingLocation: V.add(T.mid, V.mul(T.d, -5)) }); } catch (err) { /* ignore */ }
    const s = state(e);
    busy(s, 70); setPose(e, VICTORY[e.typeId] ?? 3); setExpr(e, 1, 40);
    ring(dim, V.up(T.mid, 0.2), 4, C.gold, 40, 0.6); fx(dim, "flash", V.up(T.mid, 2), C.gold, 3.2, 0.5);
    every(10, 7, () => { if (e.isValid) fx(dim, "aura", e.location, C.gold, 1.6, 0.8, { count: 14 * fxLevel(), speed: 2 }); });
    later(4, () => cinematic(e, 70, 6));
    later(70, () => { if (e.isValid) { setPose(e, 0); updateTag(e); } });
  });
}
// A match that ends without a death (a fighter removed or lost, or the time limit) is still decided.
system.runInterval(() => {
  const T = TOUR, c = T && T.cur;
  if (!c || c.done || !c.start) return;
  const va = alive(c.ea), vb = alive(c.eb);
  if (va && vb) {
    if (now() - c.start > MATCH_LIMIT) {
      const wa = hpPct(c.ea) >= hpPct(c.eb);
      tourMatchEnd(wa ? c.a : c.b, wa ? c.ea : c.eb, "judges' decision");
    }
    return;
  }
  c.goneAt ??= now();
  if (now() - c.goneAt < 40) return;  // a death is handled by checkWinner in the meantime
  if (va) tourMatchEnd(c.a, c.ea); else if (vb) tourMatchEnd(c.b, c.eb);
  else tourMatchEnd(peakOf(c.a) >= peakOf(c.b) ? c.a : c.b, undefined);
}, 20);

// checkWinner hands the end of a boss raid or a tournament match to its mode.
function modeResult(dim, winTeam, winners) {
  if (TOUR && TOUR.cur && !TOUR.cur.done) {
    const c = TOUR.cur, w = winners.find((x) => x.id === c.ea?.id || x.id === c.eb?.id);
    if (!w) return false;
    tourMatchEnd(w.id === c.ea?.id ? c.a : c.b, w);
    return true;
  }
  if (BOSS && !BOSS.over) return bossResult(dim, winTeam, winners);
  return false;
}
function stopModes(p) {
  stopTournament(p, true);
  stopBoss();
}

// ------------------------------------------------------------------ the two mode items
const MODE_ITEMS = ["ab:boss_crown", "ab:tournament_trophy"];
function useCrown(p) {
  const list = ["random", ...BOSS_POOL];
  if (p.isSneaking) {
    const k = ((bossPick.get(p.id) ?? 0) + 1) % list.length;
    bossPick.set(p.id, k);
    p.onScreenDisplay.setActionBar(`§4Boss: §f${k ? nameOf(list[k]) : "Random"} §7(use = start, hit a fighter = make it the boss)`);
    return;
  }
  if (BOSS) { p.onScreenDisplay.setActionBar("§cA boss raid is on. §7Sneak + use the Team Stick to stop it"); return; }
  const k = bossPick.get(p.id) ?? 0;
  startBossRaid(p, k ? list[k] : undefined);
}
function useTrophy(p) {
  if (TOUR) { if (p.isSneaking) stopTournament(p); else showBracket(); return; }
  if (p.isSneaking) {
    const k = ((tourPick.get(p.id) ?? 0) + 1) % TOUR_SIZES.length;
    tourPick.set(p.id, k);
    const v = TOUR_SIZES[k];
    p.onScreenDisplay.setActionBar(`§6Tournament: §f${v === "here" ? "the fighters around you" : `${v} random fighters`} §7(use = start)`);
    return;
  }
  startTournament(p, TOUR_SIZES[tourPick.get(p.id) ?? 0]);
}
world.afterEvents.itemUse.subscribe((ev) => {
  try {
    const p = ev.source, id = ev.itemStack?.typeId;
    if (id === "ab:team_stick" && p.isSneaking) stopModes(p);  // reset = every mode stops too
    else if (id === "ab:boss_crown") useCrown(p);
    else if (id === "ab:tournament_trophy") useTrophy(p);
  } catch (e) { warn("mode use", e); }
});
world.afterEvents.entityHitEntity.subscribe((ev) => {
  try {
    const p = ev.damagingEntity;
    if (p.typeId === "minecraft:player" && heldItem(p) === "ab:boss_crown") crownBoss(p, ev.hitEntity);
  } catch (e) { warn("crown", e); }
});
// (players who got an older kit receive the missing items from giveKit, which only hands out what is not in the
// inventory yet; a second spawn handler here used to hand new players the Crown and Trophy twice)
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  try {
    const p = ev.sourceEntity && ev.sourceEntity.typeId === "minecraft:player" ? ev.sourceEntity : world.getPlayers()[0];
    const [arg, arg2] = ev.message.trim().toLowerCase().split(/\s+/);
    if (ev.id === "ab:clash") world.setDynamicProperty("ab:clash", arg !== "off");
    if (!p) return;
    if (ev.id === "ab:boss") {  // /scriptevent ab:boss [name] [heroes]
      if (arg === "stop") { stopModes(p); return; }
      startBossRaid(p, arg && arg !== "random" ? "ab:" + arg : undefined, parseInt(arg2, 10) || 4);
    }
    if (ev.id === "ab:tournament") {  // /scriptevent ab:tournament 8|16|here|stop
      if (arg === "stop") stopTournament(p);
      else startTournament(p, arg === "here" ? "here" : clamp(parseInt(arg, 10) || 8, 2, 16));
    }
  } catch (e) { warn("mode event", e); }
});

// ===== v2.1 batch B =====  Rimuru Tempest (three fighters: slime, human form, True Demon Lord), Sung Jinwoo, Eren Yeager
const V21 = {
  slime: { red: 0.45, green: 0.78, blue: 1.0 }, water: C.kameBlue, blackFlame: { red: 0.32, green: 0.12, blue: 0.42 },
  blackBolt: { red: 0.42, green: 0.25, blue: 0.75 }, gold: C.gold, disint: { red: 1.0, green: 0.96, blue: 0.82 },
  shadow: { red: 0.58, green: 0.32, blue: 1.0 }, steam: C.steam, harden: { red: 0.7, green: 0.88, blue: 1.0 },
  titan: { red: 1.0, green: 0.85, blue: 0.4 },
};
Object.assign(CR_LOOK, { [CR.igris]: [V21.shadow, 1.25], [CR.beru]: [V21.shadow, 1.2], [CR.tank]: [V21.shadow, 1.6],
  [CR.shadowSoldier]: [V21.shadow, 1.0], [CR.wallTitan]: [V21.steam, 2.4] });

// Black Lightning: a dark violet bolt cracks down out of the sky onto the target
function blackBolt(e, at, dmg, t, big = false) {
  const dim = e.dimension;
  for (let y = 0; y < (big ? 14 : 9); y += 1.5) fx(dim, "streak", V.add(at, { x: (Math.random() - 0.5) * 0.6, y, z: (Math.random() - 0.5) * 0.6 }), V21.blackBolt, big ? 1.6 : 1.1, 0.25, { count: 3, speed: 3 });
  fx(dim, "flash", V.up(at, 1), C.white, big ? 3.6 : 2.2, 0.12);
  fx(dim, "shock", V.up(at, 0.1), V21.blackBolt, big ? 6 : 3.5, 0.4);
  sound(dim, "ambient.weather.lightning.impact", at, big ? 0.9 : 0.5, 1.3);
  if (t && alive(t) && V.dist(t.location, at) < (big ? 3.2 : 2.2)) { deal(e, t, dmg); stunFor(t, big ? 10 : 5); }
  else hitArea(e, V.up(at, 1), big ? 3 : 2, dmg, new Set(), { knock: 0.6, lift: 0.2 });
}
// Predator: Rimuru swallows what comes at him — techniques vanish into him for a while, he heals and drains the foe
function predator(e, s, t, o) {
  busy(s, 14); setPose(e, POSE.RM_PREDATOR); announce(e, o.say);
  const dim = e.dimension;
  s.predUntil = now() + (o.window ?? 60);
  implode(dim, V.up(e.location, 1), V21.slime, 2.5, 14);
  later(4, () => {
    if (!e.isValid) return;
    const h = health(e);
    if (h) h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + h.effectiveMax * (o.heal ?? 0.05)));
    if (alive(t) && V.dist(t.location, e.location) < (o.reach ?? 6)) {
      deal(e, t, (o.dmg ?? 8) * powerOf(e) / 100);
      if (isFighter(t)) { const ts = state(t); ts.energy = Math.max(0, ts.energy - (o.drain ?? 60)); }
      for (let k = 0; k < 6; k++) fx(dim, "orb", V.add(aim(t), V.mul(V.sub(V.up(e.location, 0.8), aim(t)), k / 6)), V21.slime, 0.5, 0.4);
    }
    fx(dim, "aura", e.location, V21.slime, 1.0, 0.5, { count: 10, speed: 1.2 });
  });
  later(14, () => { if (e.isValid) setPose(e, 0); });
}

const RIMURU_SLIME = {
  name: "Rimuru", color: "§b", energy: 900, regen: 18, energyName: "§bMAGICULE",
  dodge: (e) => (now() < (state(e).predUntil ?? 0) ? 0.5 : 0.18),  // small and bouncy; Predator swallows what comes
  forms: [{ label: "Slime", power: 85 }],
  thresholds: [], formSound: [null],
  abilities: [
    { id: "predator", label: "Predator", cd: 320, cost: 80, min: 0, max: 8, weight: 6,
      run(e, s, t) { predator(e, s, t, { say: "§b§lPredator! §7— *gulp*", heal: 0.05, dmg: 8, window: 50 }); } },
    SIG.slash("watercutter", "Water Cutter", { say: "§9§lWater Cutter!", color: V21.water, count: 2, dmg: 12, size: 1.3, cd: 150, cost: 60, weight: 6 }),
    SIG.strike("slimebounce", "Slime Tackle", { say: "§b§l*boing!*", color: V21.slime, blast: true, hits: 2, dmg: 9, finisher: 14, launch: 1.2, cd: 120, cost: 40, weight: 6 }),
    { id: "spark", label: "Black Lightning", cd: 260, cost: 90, min: 0, max: 20, weight: 4,
      run(e, s, t) {  // a small spark of Black Lightning
        busy(s, 12); setPose(e, POSE.FINGER_UP); announce(e, "§5§lBlack Lightning! §7— a little one");  // the slime's tip crackles
        later(6, () => { if (e.isValid && alive(t)) blackBolt(e, t.location, 18 * powerOf(e) / 100, t); });
        later(12, () => { if (e.isValid) setPose(e, 0); });
      } },
  ],
};
const RIMURU_HUMAN = {
  name: "Rimuru", color: "§b", energy: 1300, regen: 24, energyName: "§bMAGICULE",
  dodge: (e) => (now() < (state(e).predUntil ?? 0) ? 0.55 : 0.24),  // Great Sage's Thought Acceleration
  forms: [{ label: "Human Form", power: 90 }],
  thresholds: [], formSound: [null],
  abilities: [
    breath("katana", "Katana Combo", C.white, { say: "§f§l...", hits: 3, dmg: 9, finisher: 16, poses: [POSE.RM_IAIDO, POSE.RM_KESA, POSE.RISING], weight: 6 }),
    SIG.slash("watercutter", "Water Cutter", { say: "§9§lWater Cutter!", color: V21.water, count: 3, dmg: 14, size: 1.6, cd: 180, cost: 80, weight: 5, poses: [POSE.RM_WATER, POSE.RM_WATER_L] }),
    SIG.ball("blackflame", "Black Flame", { say: "§5§lBlack Flame §7— Shizu's fire", color: V21.blackFlame, count: 3, size: 0.9, dmg: 13, spread: 2, speed: 1.4, homing: true, cd: 220, cost: 110, weight: 5, pose: POSE.RM_CAST }),
    { id: "blacklightning", label: "Black Lightning", cd: 280, cost: 140, min: 0, max: 26, weight: 5,
      run(e, s, t) {
        busy(s, 16); setPose(e, POSE.RM_CAST); announce(e, "§5§lBlack Lightning!");
        later(8, () => { if (e.isValid && alive(t)) blackBolt(e, t.location, 34 * powerOf(e) / 100, t, true); });
        later(16, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "predator", label: "Predator", cd: 380, cost: 120, min: 0, max: 8, weight: 4, cond: (e, s, c) => c.hp < 0.8,
      run(e, s, t) { predator(e, s, t, { say: "§b§lPredator. §7— it all goes inside me", heal: 0.08, dmg: 14, window: 70, drain: 120 }); } },
  ],
};
const RIMURU_DL = {
  name: "Rimuru", color: "§6", energy: 2400, regen: 40, energyName: "§6MAGICULE",
  // he flies; Raphael (Ciel) reads every attack before it is thrown
  dodge: (e) => { const s = state(e); return now() < (s.raphaelUntil ?? 0) ? 0.3 : now() < (s.predUntil ?? 0) ? 0.22 : 0.12; },
  // he holds back until he must: then Ciel, the Manas his Great Sage became, takes the reins
  forms: [{ label: "Demon Lord", power: 170 }, { label: "Awakened Demon Lord", power: 300, aura: V21.blackFlame },
    { label: "True Demon Lord", power: 500, aura: V21.blackFlame },
    { label: "Ciel — Lord of Wisdom", power: 800, aura: V21.gold }],
  thresholds: [0.75, 0.5, 0.3], transformCd: 140, formSound: [null, "mob.wither.ambient", "mob.wither.spawn", "beacon.activate"],
  abilities: [
    SIG.beam("disintegration", "Disintegration", { say: "§f§lDisintegration.", color: V21.disint, dmg: 75, width: 2.6, charge: 16, cd: 520, cost: 420, carve: 2, pose: POSE.RM_CAST, fire: POSE.RM_CAST, weight: 6 }),
    { id: "beelzebuth", label: "Beelzebuth", cd: 560, cost: 300, min: 0, max: 18, weight: 6,
      run(e, s, t) {  // the Lord of Gluttony: a black void opens round the foe and devours everything in it
        busy(s, 26); setPose(e, POSE.RM_PREDATOR); announce(e, "§0§lBeelzebuth, Lord of Gluttony. §7— everything is devoured");
        if (!alive(t)) return;
        const dim = e.dimension, c = V.up(t.location, 1);
        s.predUntil = now() + 120;
        every(3, 8, (i) => {
          if (!e.isValid) return false;
          sphereFx(dim, c, 3.4 - i * 0.2, C.black, 24, 0.9, "orb_solid", 0.5);
          implode(dim, c, C.void, 4, 10);
          if (alive(t) && V.dist(t.location, c) < 5) {
            deal(e, t, 6 * powerOf(e) / 100); slow(t, 10, 2);
            if (isFighter(t)) { const ts = state(t); ts.energy = Math.max(0, ts.energy - 50); }
          }
        });
        later(26, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "raphael", label: "Raphael: Analysis", cd: 600, cost: 120, min: 0, max: 60, weight: 5,
      run(e, s, t) {  // Ciel reads the foe: their next big technique is foreseen and countered before it lands
        busy(s, 8); setPose(e, POSE.RM_WING); announce(e, "§e§l<Analysis complete. The next attack is predicted.> §7— Raphael");
        s.raphaelUntil = now() + 200;
        ring(e.dimension, V.up(e.location, 2.4), 1.2, C.gold, 16, 0.3);
        every(4, 50, () => {
          if (!e.isValid || now() > s.raphaelUntil) return false;
          if (!alive(t) || !isFighter(t)) return;
          const ts = state(t);
          if (ts.busyUntil - now() > 8 && V.dist(t.location, e.location) < 30) {  // a technique is being wound up: counter it
            s.raphaelUntil = 0;
            afterimage(e); teleportNear(e, t, true, 1.4); face(e, aim(t)); setPose(e, POSE.RM_IAIDO);
            announce(e, "§e§l<Countered.>");
            deal(e, t, 30 * powerOf(e) / 100); ts.busyUntil = now(); stunFor(t, 12);
            fx(t.dimension, "flash", aim(t), C.gold, 3, 0.15); burst(t.dimension, aim(t), C.gold, 18, 3, 0.4, 0.4);
            later(8, () => { if (e.isValid) setPose(e, 0); });
            return false;
          }
        });
      } },
    { id: "storm", label: "Black Lightning Storm", cd: 420, cost: 260, min: 0, max: 30, weight: 5,
      run(e, s, t) {
        busy(s, 30); setPose(e, POSE.RM_CAST); announce(e, "§5§lBlack Lightning — a storm of it");
        every(4, 6, () => {
          if (!e.isValid || !alive(t)) return false;
          blackBolt(e, V.add(t.location, { x: (Math.random() - 0.5) * 3, y: 0, z: (Math.random() - 0.5) * 3 }), 11 * powerOf(e) / 100, t, false);
        });
        later(28, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "hellflare", label: "Hell Flare", cd: 500, cost: 320, min: 0, max: 32, weight: 5,
      run(e, s, t) {  // a dome of black flame closes over the target and burns everything inside
        busy(s, 22); setPose(e, POSE.RM_CAST); announce(e, "§0§lHell Flare.");
        if (!alive(t)) return;
        const dim = e.dimension, c = t.location;
        every(2, 6, (i) => { sphereFx(dim, c, 4, V21.blackFlame, 18 + i * 4, 0.8, "orb_solid", 0.6); });
        later(12, () => {
          if (!e.isValid) return;
          explosion(e, V.up(c, 1), { radius: 4.5, dmg: 55 * powerOf(e) / 100, color: V21.blackFlame, knock: 1.4, carve: 1 });
          ring(dim, V.up(c, 0.2), 4.5, V21.blackFlame, 32, 0.5);
        });
        later(20, () => { if (e.isValid) setPose(e, 0); });
      } },
    breath("dlkatana", "Demon Lord's Blade", C.gold, { say: "§6§l...", hits: 3, dmg: 11, finisher: 20, poses: [POSE.RM_IAIDO, POSE.RM_KESA, POSE.BIG_SLASH], weight: 5 }),
    { id: "dlpredator", label: "Predator", cd: 500, cost: 160, min: 0, max: 8, weight: 3, cond: (e, s, c) => c.hp < 0.7,
      run(e, s, t) { predator(e, s, t, { say: "§b§lPredator.", heal: 0.05, dmg: 24, window: 90, drain: 200 }); } },
  ],
};

// ---------------------------------------------------------------- Sung Jinwoo: ARISE — the shadow soldiers are creatures
function ariseShadow(e, type, at, look) {  // a shadow soldier climbs out of the ground and fights on beside him
  const dim = e.dimension;
  const v = summonPet(e, type, at, look)?.v;
  if (!v) return undefined;
  for (let k = 0; k < 8 * fxLevel(); k++) {
    const a = Math.random() * Math.PI * 2, r = Math.random() * 1.4;
    fx(dim, "orb_solid", V.add(at, { x: Math.cos(a) * r, y: 0.1, z: Math.sin(a) * r }), C.black, 0.8, 0.6);
  }
  fx(dim, "aura", at, V21.shadow, 1.0, 0.6, { count: 8, speed: 2 });
  return v;
}
const JINWOO = {
  name: "Jinwoo", color: "§5", energy: 1600, regen: 28, energyName: "§5MANA",
  dodge: (e) => (now() < (state(e).exchangeUntil ?? 0) ? 0.5 : 0.26),
  forms: [{ label: "S-Rank Hunter", power: 150 }, { label: "Shadow Monarch", power: 220, aura: V21.shadow }],
  thresholds: [0.6], transformCd: 140, formSound: [null, "mob.wither.spawn"],
  abilities: [
    SIG.strike("daggers", "Dual Daggers", { say: "§5§l...", color: V21.shadow, blade: true, hits: 4, dmg: 8, finisher: 16, cd: 120, cost: 50, weight: 7, poses: [POSE.JW_X, POSE.JW_OPEN, POSE.JW_X, POSE.JW_OPEN] }),
    SIG.rush("mutilation", "Mutilation", { say: "§5§lMutilation.", color: V21.shadow, hits: 6, dmg: 7, finisher: 20, cd: 220, cost: 110, weight: 5, poses: [POSE.JW_X, POSE.JW_OPEN, POSE.THRUST, POSE.JW_OPEN, POSE.JW_X, POSE.BIG_SLASH] }),
    { id: "authority", label: "Ruler's Authority", cd: 260, cost: 120, min: 0, max: 20, weight: 5,
      run(e, s, t) {  // an invisible hand: the foe is lifted off the ground and slammed back down
        busy(s, 18); setPose(e, POSE.JW_AUTHORITY); announce(e, "§5§lRuler's Authority.");
        if (!alive(t)) return;
        const dim = t.dimension;
        try { t.applyKnockback({ x: 0, z: 0 }, 0.9); } catch (err) { /* ignore */ }
        fx(dim, "shock", t.location, V21.shadow, 3, 0.3); stunFor(t, 14);
        later(9, () => {
          if (!alive(t) || !e.isValid) return;
          try { t.applyKnockback({ x: 0, z: 0 }, -2.0); } catch (err) { /* ignore */ }
          deal(e, t, 28 * powerOf(e) / 100);
          fx(dim, "shock", t.location, V21.shadow, 6, 0.4); ring(dim, V.up(t.location, 0.2), 3, V21.shadow, 24, 0.4); shake(dim, t.location, 0.4, 0.3);
        });
        later(16, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "exchange", label: "Shadow Exchange", cd: 200, cost: 70, min: 0, max: 40, weight: 4,
      run(e, s, t) {  // he swaps places with a shadow: gone, and behind the foe
        busy(s, 10); announce(e, "§5§lShadow Exchange.");
        s.exchangeUntil = now() + 40;
        const dim = e.dimension;
        fx(dim, "aura", e.location, C.black, 1.2, 0.5, { count: 12, speed: 1.5 });
        if (!alive(t)) return;
        teleportNear(e, t, true, 1.6); face(e, aim(t));
        fx(dim, "aura", e.location, V21.shadow, 1.2, 0.5, { count: 12, speed: 1.5 });
        later(3, () => { if (e.isValid && alive(t)) { setPose(e, POSE.JW_X); deal(e, t, 16 * powerOf(e) / 100); burst(dim, aim(t), V21.shadow, 12, 3, 0.4, 0.4); } });
        later(10, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "arise", label: "ARISE", cd: 560, cost: 260, min: 0, max: 30, weight: 7, cond: (e) => petRoom(e, 2) || (G(1)(e) && !petsOf(e, CR.tank).length),  // the Monarch can always raise Tank
      run(e, s, t) {  // ARISE: shadow knights climb out of the ground behind him and fight on at his side — the Monarch's army
        busy(s, 20); setPose(e, POSE.JW_ARISE); announce(e, "§5§l...ARISE.");
        if (!alive(t)) return;
        const mon = formOf(e) === 1, dir = flatDir(e.location, t.location), side = { x: -dir.z, y: 0, z: dir.x };
        const room = (PET_CAP[e.typeId] ?? 6) - petSlotsUsed(e);
        const tank = mon && !petsOf(e, CR.tank).length;  // Tank never waits for a free slot (the soldiers last long now)
        const n = Math.max(0, Math.min(mon ? 4 : 3, room));
        for (let k = 0; k < n; k++) {
          const off = (k - (n - 1) / 2) * 2.2;
          const at = V.add(V.add(e.location, V.mul(dir, -1.5)), V.mul(side, off));
          later(2 + k * 2, () => {
            if (!e.isValid || !alive(t)) return;
            petOpen(ariseShadow(e, CR.shadowSoldier, at, t.location), t, 3, PET_RISE);
          });
        }
        if (tank) later(8, () => {  // Tank lumbers in with them
          if (!e.isValid || !alive(t)) return;
          const at = V.add(e.location, V.mul(side, 3.4));
          ariseShadow(e, CR.tank, at, t.location);
        });
        later(18, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "igris", label: "Igris", cd: 440, cost: 160, min: 0, max: 26, weight: 6, cond: (e) => petRoom(e, 1, CR.igris),
      run(e, s, t) {  // the Bloodred Commander rises at his side and duels the foe — to the end
        busy(s, 14); setPose(e, POSE.JW_ARISE); announce(e, "§4§lIgris. §7— the Bloodred Commander");
        if (!alive(t)) return;
        const at = V.add(t.location, V.mul(flatDir(t.location, e.location), 4.5));
        petOpen(ariseShadow(e, CR.igris, at, t.location), t, 3, PET_RISE);
        later(12, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "beru", label: "Beru", cd: 480, cost: 180, min: 0, max: 26, weight: 6, cond: (e) => G(1)(e) && petRoom(e, 1, CR.beru),
      run(e, s, t) {  // the ant king's shadow tears into the foe with a storm of claws, and stays on it
        busy(s, 12); setPose(e, POSE.JW_ARISE); announce(e, "§5§lBeru! §7— 'My king!'");
        if (!alive(t)) return;
        const at = V.add(t.location, V.mul(flatDir(t.location, e.location), 1.8));
        petOpen(ariseShadow(e, CR.beru, at, t.location), t, 3, PET_RISE);
        later(12, () => { if (e.isValid) setPose(e, 0); });
      } },
    SIG.wave("monarchdomain", "Monarch's Domain", { say: "§5§lThe Monarch's Domain", color: V21.shadow, radius: 6, dmg: 22, cd: 360, cost: 160, cond: G(1), pose: POSE.JW_DOMAIN }),
  ],
};

// ---------------------------------------------------------------- Eren Yeager
const EREN = {
  name: "Eren", color: "§2", energy: 1500, regen: 26, energyName: "§6TITAN",
  dodge: (e) => (formOf(e) === 0 ? 0.3 : 0.06),  // on the gear he is a hard target; a titan is not
  forms: [{ label: "Survey Corps", power: 40 }, { label: "Attack Titan", power: 92, aura: V21.steam },
    { label: "Founding Titan", power: 165, aura: V21.steam }],
  thresholds: [0.85, 0.5], transformCd: 140, formSound: [null, "mob.ravager.roar", "mob.enderdragon.growl"],
  abilities: [
    { id: "odm", label: "ODM Gear", cd: 140, cost: 50, min: 0, max: 24, weight: 7, cond: G(0),
      run(e, s, t) {  // the hooks bite, the gas roars: he swings in an arc over the foe and cuts the nape as he passes
        busy(s, 16); announce(e, "§2§l*hiss* §7— ODM gear");
        if (!alive(t)) return;
        const dim = e.dimension, from = e.location, top = V.up(t.location, 4);
        for (let k = 0; k <= 8; k++) fx(dim, "orb", V.add(V.up(from, 1.2), V.mul(V.sub(top, V.up(from, 1.2)), k / 8)), C.silver, 0.25, 0.3);
        setPose(e, POSE.ER_ODM);
        every(1, 8, (i) => {
          if (!e.isValid || !alive(t)) return false;
          const k = (i + 1) / 8, mid = V.add(from, V.mul(V.sub(t.location, from), k));
          try { e.teleport(V.up(mid, Math.sin(k * Math.PI) * 3)); } catch (err) { return false; }
          fx(dim, "aura", e.location, C.steam, 0.6, 0.3, { count: 2, speed: 1 });
          if (i === 7) {
            face(e, aim(t)); setPose(e, POSE.ER_SPIN);
            deal(e, t, 20 * powerOf(e) / 100);
            const sv = slashVfx(dim, aim(t), V.norm(V.sub(aim(t), V.up(e.location, 1))), C.silver, 1.8, 30); later(4, () => killVfx(sv));
          }
        });
        later(14, () => { if (e.isValid) setPose(e, 0); });
      } },
    SIG.strike("blades", "Dual Blades", { say: "§2§l...", color: C.silver, blade: true, hits: 3, dmg: 8, finisher: 14, cd: 120, cost: 40, weight: 6, poses: [POSE.ER_BLADES_X, POSE.ER_SPIN, POSE.ER_BLADES_X], cond: G(0) }),
    SIG.strike("titanpunch", "Titan Punch", { say: "§6§lRAAAGH!", color: V21.titan, blast: true, hits: 2, dmg: 16, finisher: 26, launch: 1.8, cd: 140, cost: 60, weight: 7, poses: [POSE.ER_HOOK, POSE.ER_HOOK_L], cond: G(1, 2) }),
    SIG.strike("harden", "Hardened Fist", { say: "§b§l(his fist crystallises) §7— Hardening", color: V21.harden, blast: true, hits: 1, dmg: 40, launch: 2.2, cd: 220, cost: 120, weight: 6, poses: [POSE.ER_HARDEN], cond: G(1, 2) }),
    SIG.wave("roar", "Titan's Roar", { say: "§6§lAAAAARGH! §7— the Attack Titan's roar", color: V21.steam, radius: 6, dmg: 14, knock: 3.2, cd: 300, cost: 100, cond: G(1, 2), pose: POSE.ER_ROAR }),
    { id: "rumbling", label: "The Rumbling", cd: 700, cost: 420, min: 0, max: 40, weight: 9, cond: G(2),
      run(e, s, t) {  // the walls crack open: the Wall Titans march in a line across the field and trample everything
        busy(s, 20); setPose(e, POSE.ER_RUMBLE); announce(e, "§4§lThe Rumbling. §7— the Wall Titans march");
        if (!alive(t)) return;
        const dim = e.dimension, dir = flatDir(e.location, t.location), side = { x: -dir.z, y: 0, z: dir.x };
        const start = V.add(e.location, V.mul(dir, -4)), dist = V.dist(start, t.location) + 10, hit = new Set();
        const titans = [];
        for (let k = -2; k <= 2; k++) {
          const at = V.add(start, V.mul(side, k * 3.2));
          const v = summonCreature(e, CR.wallTitan, t, { at, life: 46 });
          titans.push([v, at]);
        }
        every(2, 20, (i) => {
          if (!e.isValid) return false;
          const d = dist * (i + 1) / 20;
          for (const [v, at] of titans) {
            if (!v?.isValid) continue;
            const p = V.add(at, V.mul(dir, d));
            try { v.teleport(p, { facingLocation: V.add(p, dir) }); } catch (err) { /* ignore */ }
            burst(dim, V.up(p, 0.3), DUST, 4, 2, 0.4, 0.4);
          }
          const front = V.add(start, V.mul(dir, d));
          hitSegment(e, V.up(V.add(front, V.mul(side, -8)), 1), V.up(V.add(front, V.mul(side, 8)), 1), 2.2, 9 * powerOf(e) / 100, hit, { knock: 2.4, lift: 0.4 });
          if (i % 3 === 0) { shake(dim, front, 0.5, 0.4); hit.clear(); }
        });
        later(18, () => { if (e.isValid) setPose(e, 0); });
      } },
    SIG.wave("scream", "Coordinate Scream", { say: "§f§l(a scream that every Eldian hears)", color: C.white, radius: 7, dmg: 24, knock: 2.6, cd: 380, cost: 160, cond: G(2), pose: POSE.ER_ROAR }),
  ],
};

const V21B_FIGHTERS = { "ab:rimuru_slime": RIMURU_SLIME, "ab:rimuru_human": RIMURU_HUMAN, "ab:rimuru_demon_lord": RIMURU_DL, "ab:jinwoo": JINWOO, "ab:eren": EREN };
const V21B_EGGS = Object.keys(V21B_FIGHTERS).map((k) => k + "_spawn_egg");
Object.assign(FIGHTERS, V21B_FIGHTERS);
Object.assign(IQ, { "ab:rimuru_slime": 6, "ab:rimuru_human": 8, "ab:rimuru_demon_lord": 10, "ab:jinwoo": 8, "ab:eren": 5 });
for (const id of ["ab:rimuru_slime", "ab:rimuru_human", "ab:rimuru_demon_lord", "ab:jinwoo"]) CALM.add(id);
for (const id of ["ab:rimuru_human", "ab:rimuru_demon_lord", "ab:jinwoo"]) SWORDSMEN.add(id);
Object.assign(TRANSFORM_LINES, {
  "ab:jinwoo": [null, "§5§l(his eyes ignite violet) §7— the Shadow Monarch awakens"],
  "ab:rimuru_demon_lord": [null, "§0§l(the seed of a Demon Lord blooms) §7— Harvest Festival", "§0§lTrue Demon Lord. §7— Ultimate Skills awaken", "§e§l<Understood. Leave it to me, Master.> §7— Ciel"],
  "ab:eren": [null, "§6§l(he bites his hand — lightning) §7— the Attack Titan!", "§4§l(the spine of bone rises from the smoke) §7— the Founding Titan"],
});
Object.assign(COMBOS, {
  "ab:rimuru_slime": [["jab_r", "jab_l", "kick"], ["rush", "kick_r"], ["jab_l", "upper"]],
  "ab:rimuru_human": [["cut_r", "rising", "cut_r", "cleave"], ["thrust", "cut_r", "sweep"], ["blink", "cut_r", "cut_r", "rising"]],
  "ab:rimuru_demon_lord": [["cut_r", "rising", "blink", "cleave"], ["thrust", "cut_r", "sweep", "blink", "cut_r"], ["blink", "cut_r", "rising", "cleave"]],
  "ab:jinwoo": [["cut_r", "cut_l", "cut_r", "cut_l", "kick_r"], ["blink", "cut_x", "cut_l", "cut_r"], ["cut_l", "cut_r", "kick_l", "cut_x"]],
  "ab:eren": [["jab_r", "jab_l", "kick", "upper"], ["cut_r", "cut_l", "cut_x"], ["jab_l", "jab_r", "axe"]],
});
Object.assign(HIT_COLOR, { "ab:rimuru_slime": V21.slime, "ab:rimuru_human": V21.water, "ab:rimuru_demon_lord": V21.gold, "ab:jinwoo": V21.shadow, "ab:eren": V21.titan });
Object.assign(VICTORY, { "ab:rimuru_slime": 0, "ab:rimuru_human": 0, "ab:rimuru_demon_lord": 0, "ab:jinwoo": 0, "ab:eren": 22 });
Object.assign(ENTRANCE, { "ab:rimuru_slime": 0, "ab:rimuru_human": 21, "ab:rimuru_demon_lord": POSE.RM_WING, "ab:jinwoo": POSE.JW_ARISE, "ab:eren": 22 });
Object.assign(ENTRANCE_LINES, {
  "ab:rimuru_slime": "§b§lI'm not a bad slime! §7— Rimuru", "ab:rimuru_human": "§b§lI'm Rimuru Tempest. Let's get along! §7— Rimuru",
  "ab:rimuru_demon_lord": "§6§lI am Rimuru Tempest, Demon Lord. §7— Rimuru", "ab:jinwoo": "§5§lArise. §7— Sung Jinwoo",
  "ab:eren": "§2§lI'll destroy every last one of them! §7— Eren Yeager",
});
for (const [x, y] of [["rimuru_human", "rimuru_demon_lord"], ["rimuru_slime", "rimuru_human"], ["eren", "rimuru_human"], ["jinwoo", "eren"]]) {
  RIVALS.add(`ab:${x}|ab:${y}`); RIVALS.add(`ab:${y}|ab:${x}`);
}
// Eren's transformation: the lightning strike of a titan shifter, then the steam
const _transformPrevV21B = transform;
transform = function (e, s, to, label, color, extraSound) {  // eslint-disable-line no-func-assign
  if (e.typeId === "ab:eren") {
    const dim = e.dimension;
    later(9, () => {  // he bites his hand first (pose ER_BITE), then the lightning strikes
      if (!e.isValid) return;
      for (let y = 0; y < 16; y += 1.5) fx(dim, "streak", V.up(e.location, y), V21.titan, 1.6, 0.3, { count: 4, speed: 4 });
      fx(dim, "flash", V.up(e.location, 2), C.white, 5, 0.2);
      sound(dim, "ambient.weather.lightning.impact", e.location, 1.0, 1.0);
      every(4, 6, () => { if (e.isValid) smoke(dim, e.location, C.steam, 1.6, 1.0, 6 * fxLevel(), 0.6, 1.2, 0.6); });
    });
  }
  if (e.typeId === "ab:jinwoo" && to === 1) every(3, 6, (i) => { if (e.isValid) fx(dim0(e), "shock", V.up(e.location, 0.1), V21.shadow, 4 + i * 2, 0.5); });
  return _transformPrevV21B(e, s, to, label, color, extraSound);
};
function dim0(e) { return e.dimension; }
// ===== end v2.1 batch B =====

// Every fighter who fights with a blade counts as a swordsman (blade locks, blade clashes); Denji cuts with the
// chainsaws on his forearms once he is Chainsaw Man (and punches as a plain Devil Hunter).
for (const id of ["rengoku", "giyu", "shinobu", "tengen", "mitsuri", "muichiro", "obanai", "sanemi", "kenpachi", "byakuya",
  "aizen", "toji", "shanks", "aki", "kokushibo", "yoriichi", "rimuru_human", "rimuru_demon_lord", "jinwoo"]) if (FIGHTERS["ab:" + id]) SWORDSMEN.add("ab:" + id);
const DENJI_SAWS = [["cut_r", "cut_l", "rising"], ["bladerush", "cleave"], ["cut_l", "cut_r", "sweep", "cut_x"], ["thrust", "cut_r", "cleave"]];
COMBO_PICK["ab:denji"] = (e, s, t, list) => { const l = formOf(e) >= 1 ? DENJI_SAWS : list; return l[Math.floor(Math.random() * l.length)]; };
// Jinwoo's named shadows (Igris, Beru, Tank) never wait for a slot behind the long-lived soldiers: one of each at most.
const ELITE_SHADOWS = [CR.igris, CR.beru, CR.tank];
const _petRoomPrev = petRoom;
petRoom = function (owner, slots = 1, type) {  // eslint-disable-line no-func-assign
  if (owner?.typeId === "ab:jinwoo" && type && ELITE_SHADOWS.includes(type)) return !petsOf(owner, type).length;
  return _petRoomPrev(owner, slots, type);
};
// Megumi's last resort, as in the anime: once his health falls to 30% Mahoraga is summoned, whatever his cursed
// energy or his other shikigami (once per fight; Mahoraga makes the others step aside).
const MEGUMI_MAHO = MEGUMI.abilities.find((a) => a.id === "mahoraga");
world.beforeEvents.entityHurt.subscribe((ev) => {
  const e = ev.hurtEntity;
  if (e?.typeId !== "ab:megumi" || !MEGUMI_MAHO) return;
  const src = ev.damageSource?.damagingEntity;
  later(1, () => {
    if (!alive(e)) return;
    const s = state(e);
    if (s.mahoForced || hpPct(e) > 0.3 || petsOf(e, CR.mahoraga).length) return;
    s.mahoForced = true;
    const t = alive(src) ? (PETS.get(src.id)?.owner ?? src) : src;
    s.cd.mahoraga = now() + MEGUMI_MAHO.cd; (s.lastUsed ??= {}).mahoraga = now();
    MEGUMI_MAHO.run(e, s, alive(t) ? t : e);
  });
});

// ------------------------------------------------------------------ Domains last 40 s; domain breakers (2.4.3)
// After its sure-hit window (unchanged: same hits, same damage, Gojo's stun, Sukuna's open radius) a domain stays up
// to DOMAIN_FX_TICKS as an active field: a light sure-hit every 1.5 s (Gojo 1%, Sukuna 2.5% of power), about +45% on
// the old total over the whole 40 s; the caster's burnout comes when the domain ends (or is broken).
const FIELD_EVERY = 30;
function domainField(e, s, key, center, o) {
  const rec = DOMES.get(key);
  let done = false;
  const end = () => {
    if (done) return; done = true;
    if (!e.isValid || (DOMES.has(key) && DOMES.get(key) !== rec)) return;   // recast: the new domain owns the burnout
    s.burnoutUntil = Math.max(s.burnoutUntil ?? 0, now() + o.burn);
    announce(e, `§7${FIGHTERS[e.typeId]?.name ?? "The caster"}: domain ended — §cburnout§7 (no techniques for ${Math.round(o.burn / 20)}s)`);
  };
  const live = () => !!rec && DOMES.get(key) === rec && rec.open && e.isValid && (state(e).domainBroken ?? 0) <= now();
  later(DOMAIN_FX_TICKS + 2, end);   // the domain's own end (breakDome) at DOMAIN_FX_TICKS
  later(o.start, () => {
    if (!live()) { end(); return; }
    const dim = e.dimension;
    every(FIELD_EVERY, Math.floor((DOMAIN_FX_TICKS - o.start) / FIELD_EVERY), () => {
      if (!live()) { end(); return false; }
      let list = []; try { list = dim.getEntities({ location: center, maxDistance: o.r }); } catch (err) { /* ignore */ }
      for (const t of list) {
        if (!canHit(e, teamOf(e), t) || domainAdapt(e, key, t)) continue;
        deal(e, t, o.pct * powerOf(e) / 100, true);
        if (o.void) { slow(t, 14, 2); fx(dim, "orb", aim(t), C.white, 0.5, 0.5); } else shrineCut(dim, aim(t));
      }
    });
  });
}
// Domain breakers: a fighter or creature that can break a domain from inside. Mahoraga adapts: each ~5 s that the
// sure-hit keeps landing on it its wheel turns (the adaptation effect it already has); at `turns` turns the sure-hit no
// longer touches it and it tears the domain apart. Add others here as { turns } or { cond(caster, breaker) }.
const DOMAIN_BREAKERS = new Map([[CR.mahoraga, { turns: 3 }], ["ab:mahoraga_general", { turns: 3 }]]);
const DOMAIN_TURN_TICKS = 100;
const domainAdaptations = new Map();   // `${breaker.id}|${domain key}` -> { turns, at, rec }
function domainAdapt(caster, key, o) {
  const b = DOMAIN_BREAKERS.get(o.typeId);
  if (!b || (b.cond && !b.cond(caster, o))) return false;
  const id = `${o.id}|${key}`, rec = DOMES.get(key);
  let a = domainAdaptations.get(id);
  if (!a || a.rec !== rec) {   // a new domain (or a new cast of it): adaptation starts again
    for (const [k, v] of domainAdaptations) if (!DOMES.has(k.slice(k.indexOf("|") + 1))) domainAdaptations.delete(k);
    a = { turns: 0, at: now(), rec };
    domainAdaptations.set(id, a);
  }
  if (a.turns >= b.turns) return true;
  if (now() - a.at < DOMAIN_TURN_TICKS) return false;
  a.turns++; a.at = now();
  const p = PETS.get(o.id);
  system.run(() => {
    if (p) mahoragaTurn(p);
    else if (o.isValid) { mahoragaWheel(o); setPose(o, 22); later(12, () => { if (o.isValid && state(o).pose === 22) setPose(o, 0); }); }
    announce(o, `§6§l*clang* §7— the wheel turns: Mahoraga adapts to the domain (${a.turns}/${b.turns})`);
  });
  if (a.turns < b.turns) return false;
  later(10, () => {   // fully adapted: it breaks the domain from inside
    const rec = DOMES.get(key);
    if (!rec || !caster.isValid) return;
    const dim = caster.dimension;
    state(caster).domainBroken = now() + 200;
    const at = o.isValid ? V.up(o.location, 2) : V.up(caster.location, 2);
    breakDome(key, true);
    burst2d(dim, at, C.gold, 4, FX2D_SKIN.gold); ring2d(dim, at, C.gold, 8);
    shake(dim, at, 0.7, 0.6); sound(dim, "random.anvil_land", at, 2, 0.5); sound(dim, "random.glass", at, 3, 0.4);
    screenFade(dim, at, 40, 0.02, 0.05, 0.3, [255, 220, 120]);
    announce(caster, "§6§lMahoraga has adapted — §c§lit breaks the domain!");
  });
  return true;
}
// ===== rb-abilities: missing signature techniques (audit: docs/rebuild/abilities/AUDIT.md) =====
// Every technique below was missing from its fighter. They reuse the SIG builders and the painted 2D effects, take
// their place in the kit by weight (no fighter's power changes), and keep each fighter's damage scale.
const RBA = { finalShine: { red: 0.3, green: 1, blue: 0.45 }, hado88: { red: 0.6, green: 0.85, blue: 1 }, harden: { red: 0.7, green: 0.88, blue: 1 },
  megiddo: { red: 1, green: 0.96, blue: 0.82 }, fear: { red: 0.58, green: 0.32, blue: 1 }, yata: { red: 1, green: 0.45, blue: 0.2 } };
// A shaft of light (or a spike) drawn with the painted beam from `from` to `to`, then gone: hits at the end only.
function rbaShaft(e, from, to, o) {
  const dim = e.dimension, dir = V.norm(V.sub(to, from)), L = V.dist(from, to);
  const v = spawnVfx(dim, 0, from, { color: o.color, skin: o.skin, size: o.width, dir, life: 40 });
  beamGrow(v, L, L / 3);  // R2: grows along its length on the client
  later(o.hold ?? 6, () => fadeVfx(v, o.width * VFX_SCALE, 4));
  if (o.dmg) later(2, () => { if (e.isValid) hitArea(e, to, o.radius ?? 1.4, o.dmg, new Set(), { knock: o.knock ?? 0.3, lift: o.lift ?? 0.3 }); });
  return v;
}
const RG = G;  // the form test (named apart so tools/check_script.py reads each fighter's own block only)

// ---------------- Dragon Ball
// Vegeta: Final Explosion — at the end of his rope (Majin, SSJ2+), everything he has bursts out of his body at once.
VEGETA.abilities.push({ id: "finalexplosion", label: "Final Explosion", cd: 99999, cost: 300, min: 0, max: 9, weight: 6,
  cond: (e, s, c) => formOf(e) >= 2 && c.hp < 0.3,
  run(e, s, t) {
    busy(s, 46); setPose(e, POSE.POWERUP); setExpr(e, 1, 40); announce(e, "§e§lGoodbye, Trunks... Bulma... §6§lAnd you too, Kakarot.");
    const dim = e.dimension;
    sound(dim, "beacon.activate", e.location, 2, 0.5);
    every(3, 8, (i) => { if (e.isValid) { fx(dim, "aura", e.location, C.gold, 1.8 + i * 0.2, 0.6, { count: 18, speed: 3 }); burst2d(dim, V.up(e.location, 1), C.gold, 1 + i * 0.25); } });
    later(26, () => {
      if (!e.isValid) return;
      setPose(e, POSE.RAISE);
      fx(dim, "flash", V.up(e.location, 1), C.white, 8, 0.4);
      burst2d(dim, V.up(e.location, 1), C.white, 4.5, FX2D_SKIN.white); later(2, () => burst2d(dim, V.up(e.location, 1), C.gold, 5));
      ring2d(dim, e.location, C.gold, 11); later(4, () => ring2d(dim, e.location, C.white, 8, FX2D_SKIN.white));
      shake(dim, e.location, 0.9, 1.0);
      explosion(e, V.up(e.location, 1), { radius: 9, dmg: 95 * powerOf(e) / 100, color: C.gold, knock: 3.2, carve: 3 });
      s.energy = 0;  // he gives it everything: nothing left afterwards
      later(18, () => { if (e.isValid) setPose(e, 0); });
    });
  } });
VEGETA.abilities.push(SIG.beam("finalshine", "Final Shine Attack", { cond: RG(4), say: "§a§lFinal Shine Attack!", color: RBA.finalShine, aura: C.ssbBlue, width: 2.2, dmg: 110, charge: 12, cd: 520, cost: 340, weight: 3, pose: 4 }));
// Gohan: the Father-Son Kamehameha — one-handed, his father's voice behind him (the Cell Games, Super Saiyan 2).
GOHAN.abilities.push(((b) => ({ ...b, run(e, s, t) {
  announce(e, "§b§l(Goku's voice) §f§lNow, Gohan! Let it all out!");
  every(3, 6, () => { if (e.isValid) fx(e.dimension, "aura", V.add(e.location, V.mul(sideOf(V.norm(V.sub(aim(t), e.location))), -0.9)), C.gold, 1.6, 0.6, { count: 10, speed: 2 }); });
  b.run(e, s, t);
} }))(SIG.beam("fatherson", "Father-Son Kamehameha", { cond: RG(2), say: "§b§lKAMEHAMEHAAA!", color: C.kameBlue, aura: C.gold, width: 2.6, dmg: 90, charge: 16, cd: 700, cost: 380, carve: 2, weight: 4 })));
// Gogeta: Meteor Explosion — a blur of blows, then he leaps back and a rainbow burst of ki swallows the foe.
GOGETA.abilities.push(((b) => ({ ...b, run(e, s, t) {
  b.run(e, s, t); busy(s, 40);
  later(26, () => {
    if (!e.isValid || !alive(t)) return;
    setPose(e, POSE.GG_BBK_FIRE); announce(e, "§b§lMeteor... §e§lEXPLOSION!");
    const c = aim(t), dim = e.dimension;
    [C.bigBang, C.gold, C.ssbBlue, C.white].forEach((col, i) => later(i * 2, () => burst2d(dim, c, col, 2.4 + i * 0.6)));
    later(4, () => { if (e.isValid) explosion(e, c, { radius: 6, dmg: 70 * powerOf(e) / 100, color: C.bigBang, knock: 2.6, carve: 2 }); });
    later(16, () => { if (e.isValid) setPose(e, 0); });
  });
} }))(SIG.rush("meteorexplosion", "Meteor Explosion", { cond: RG(1, 2), say: "§b§lI am neither Goku nor Vegeta...", color: C.bigBang, hits: 5, dmg: 7, finisher: 14, cd: 560, cost: 360, weight: 4, poses: [5, POSE.GG_KNEE, 6, 8, POSE.GG_HAMMER] })));
// Piccolo: Explosive Demon Wave (Bakuretsu Makoha) — both palms thrust out, a broad wave of ki.
PICCOLO.abilities.push(SIG.beam("demonwave", "Explosive Demon Wave", { say: "§a§lExplosive Demon Wave! §7— Bakuretsu Makoha", color: C.flash, width: 2.0, dmg: 55, charge: 10, cd: 320, cost: 180, pose: 4, weight: 4 }));
// Cell: Solar Flare — one of the techniques in his cells (Tien's Taiyoken).
CELL.abilities.push({ ...GOKU.abilities.find((a) => a.id === "solarflare"), weight: 3 });

// ---------------- Naruto
// Itachi: the Yata Mirror — the shield of his Susanoo turns every blow aside (with the Totsuka Blade, his two treasures).
ITACHI.abilities.push({ id: "yata", label: "Susanoo: Yata Mirror", cd: 480, cost: 140, min: 0, max: 30, weight: 5, cond: RG(2),
  run(e, s) {
    busy(s, 10); setPose(e, POSE.SEAL); announce(e, "§c§lYata Mirror. §7— it reflects everything");
    s.yataUntil = now() + 70;
    const dim = e.dimension;
    every(5, 14, () => { if (e.isValid && now() < s.yataUntil) { const p = V.add(V.up(e.location, 1.2), V.mul(e.getViewDirection(), 1.2)); sphereFx(dim, p, 1.1, RBA.yata, 10, 0.3, "orb", 0.3); } });
    later(10, () => { if (e.isValid) setPose(e, 0); });
  } });
world.beforeEvents.entityHurt.subscribe((ev) => {
  const v = ev.hurtEntity;
  if (v?.typeId !== "ab:itachi") return;
  const s = state(v);
  if (now() >= (s.yataUntil ?? 0)) return;
  ev.damage *= 0.2;
  system.run(() => { if (v.isValid) burst2d(v.dimension, V.add(V.up(v.location, 1.2), V.mul(v.getViewDirection(), 1.2)), RBA.yata, 1.4); });
});
// Pain: the Asura Path's missile barrage.
PAIN.abilities.push(SIG.ball("asura", "Asura Path: Missile Barrage", { say: "§7§lAsura Path.", color: C.silver, count: 6, size: 0.6, dmg: 7, spread: 4, homing: true, speed: 1.5, cd: 240, cost: 120, charge: 6, weight: 3 }));

// ---------------- Bleach
// Byakuya: Shukei: Hakuteiken — every blade of Senbonzakura condensed into white wings and one final cut.
BYAKUYA.abilities.push({ id: "hakuteiken", label: "Shukei: Hakuteiken", cd: 700, cost: 300, min: 0, max: 18, weight: 6,
  cond: (e, s, c) => formOf(e) === 1 && c.hp < 0.5,
  run(e, s, t) {
    busy(s, 30); setPose(e, POSE.POWERUP); announce(e, "§f§lShukei: Hakuteiken.");
    const dim = e.dimension;
    every(2, 7, (i) => {  // the white wings of light unfold from his back
      if (!e.isValid) return;
      const fwd = e.getViewDirection(), side = sideOf(V.norm({ x: fwd.x, y: 0, z: fwd.z }));
      for (const sg of [-1, 1]) for (let k = 1; k <= 5; k++) fx(dim, "orb", V.add(V.up(e.location, 1.6 + Math.sin(k * 0.5) * 0.9), V.add(V.mul(side, sg * k * 0.45), V.mul(fwd, -0.4))), C.white, 0.5, 0.4);
      fx(dim, "aura", e.location, C.white, 1.5, 0.5, { count: 8, speed: 2 });
    });
    later(14, () => {
      if (!e.isValid || !alive(t) || !teleportNear(e, t, false, 1.5)) return;
      face(e, aim(t)); setPose(e, POSE.BIG_SLASH);
      const c = aim(t);
      const v = slashVfx(dim, c, V.norm(V.sub(c, V.up(e.location, 1.2))), C.white, 3.2, 30, FX2D_SKIN.white); later(6, () => killVfx(v));
      deal(e, t, 60 * powerOf(e) / 100);
      burst2d(dim, c, C.white, 3, FX2D_SKIN.white); fx(dim, "flash", c, C.white, 4, 0.2); sound(dim, "random.anvil_land", c, 1, 1.6);
      launch(e, t, 1.6);
      later(10, () => { if (e.isValid) setPose(e, 0); });
    });
  } });
// Aizen: Hado #88 (a vast beam of light, no incantation) and Fragor (dark reiatsu bolts from the Hogyoku's wings).
AIZEN.abilities.push(SIG.beam("hado88", "Hado #88: Hiryugekizoku Shinten Raiho", { say: "§b§lHado #88: Hiryugekizoku Shinten Raiho.", color: RBA.hado88, width: 2.6, dmg: 70, charge: 10, cd: 480, cost: 280, weight: 4, pose: 4 }));
AIZEN.abilities.push(SIG.ball("fragor", "Fragor", { cond: RG(2), say: "§5§lFragor.", color: C.hakai, count: 8, size: 0.7, dmg: 9, spread: 5, homing: true, speed: 1.5, cd: 300, cost: 180, charge: 8, weight: 4 }));
// Ulquiorra: Luz de la Luna — the green spears of light of the Segunda Etapa, thrown in a volley.
ULQUIORRA.abilities.push(SIG.ball("luz", "Luz de la Luna", { cond: RG(2), say: "§a§lLuz de la Luna.", color: N22.cero, count: 4, size: 0.7, dmg: 12, spread: 3, speed: 2.2, cd: 220, cost: 110, charge: 4, weight: 4 }));

// ---------------- Demon Slayer (the forms each Hashira was missing; Giyu's and Sanemi's blades keep their painted cut)
GIYU.abilities.push(breath("constantflux", "Tenth Form: Constant Flux", N22.water, { say: "§9§lTenth Form: Constant Flux §7— the water dragon grows with every cut", hits: 5, dmg: 5, finisher: 18, cd: 260, cost: 120, poses: [POSE.CUT, POSE.RISING, POSE.SWEEP, POSE.CUT, POSE.CLEAVE] }));
GIYU.abilities.push(breath("basin", "Eighth Form: Waterfall Basin", N22.water, { say: "§9§lEighth Form: Waterfall Basin", dmg: 18, poses: [POSE.CLEAVE] }));
MITSURI.abilities.push(breath("catloveshower", "Third Form: Catlove Shower", N22.love, { say: "§d§lThird Form: Catlove Shower!", hits: 6, dmg: 4, finisher: 10, poses: [POSE.SWEEP, POSE.CUT, POSE.RISING, POSE.SWEEP, POSE.CUT, POSE.RISING] }));
MUICHIRO.abilities.push(SIG.wave("scattering", "Third Form: Scattering Mist Splash", { say: "§b§lThird Form: Scattering Mist Splash", color: N22.mist, radius: 5, dmg: 16, cd: 220, pose: 24 }));
MUICHIRO.abilities.push(breath("seaofclouds", "Fifth Form: Sea of Clouds and Haze", N22.mist, { say: "§b§lFifth Form: Sea of Clouds and Haze", hits: 5, dmg: 4, finisher: 11, cond: RG(1), poses: [POSE.CUT, POSE.RISING, POSE.CUT, POSE.SWEEP, POSE.CLEAVE] }));
MUICHIRO.abilities.push(breath("lunar", "Sixth Form: Lunar Dispersing Mist", N22.mist, { say: "§b§lSixth Form: Lunar Dispersing Mist", dmg: 16, launch: 1.3, poses: [POSE.RISING] }));
OBANAI.abilities.push(breath("coilchoke", "Third Form: Coil Choke", N22.serpent, { say: "§5§lThird Form: Coil Choke", hits: 4, dmg: 5, finisher: 10, behind: true, poses: [POSE.SWEEP, POSE.CUT, POSE.SWEEP, POSE.RISING] }));
SANEMI.abilities.push(SIG.slash("claws", "Second Form: Claws-Purifying Wind", { say: "§a§lSecond Form: Claws-Purifying Wind!", color: N22.wind, count: 4, dmg: 6, size: 1.2, cd: 180, poses: [POSE.CUT, POSE.CUT, POSE.RISING, POSE.SWEEP] }));
SANEMI.abilities.push(SIG.slash("blackmist", "Sixth Form: Black Wind Mountain Mist", { say: "§a§lSixth Form: Black Wind Mountain Mist!", color: N22.wind, count: 3, dmg: 9, size: 2.0, cd: 240, cost: 120, cond: RG(1), poses: [POSE.SWEEP, POSE.CLEAVE, POSE.SWEEP] }));
SANEMI.abilities.push(breath("primary", "Eighth Form: Primary Gale Slash", N22.wind, { say: "§a§lEighth Form: Primary Gale Slash!", dmg: 20, launch: 1.2, poses: [POSE.CLEAVE] }));
// Tengen: Fifth Form: String Performance — a whirl of cuts with the chained cleavers, the gunpowder going off in the air.
TENGEN.abilities.push(((b) => ({ ...b, run(e, s, t) {
  b.run(e, s, t);
  every(5, 3, (i) => { if (e.isValid && alive(t)) explosion(e, V.add(aim(t), { x: (Math.random() - 0.5) * 2, y: Math.random(), z: (Math.random() - 0.5) * 2 }), { radius: 2, dmg: 5 * powerOf(e) / 100, color: N22.bomb, knock: 0.8 }); });
} }))(SIG.slash("string", "Fifth Form: String Performance", { say: "§6§lFifth Form: String Performance!", color: N22.sound, count: 4, dmg: 5, size: 1.4, cd: 240, cost: 110, poses: [POSE.CUT, POSE.RISING, POSE.CUT, POSE.SWEEP] })));
// Kokushibo: the Moon Breathing forms he was missing.
KOKUSHIBO.abilities.push(moonCuts("mirror", "Seventh Form: Mirror of Misfortune, Moonlit", { say: "§5§lSeventh Form: Mirror of Misfortune, Moonlit", yaws: [-0.5, -0.25, 0, 0.25, 0.5], rolls: [90, 90, 90, 90, 90], dmg: 9, poses: [POSE.KK_BIG], cd: 260, cost: 140 }));
KOKUSHIBO.abilities.push(moonCuts("ringtail", "Eighth Form: Moon-Dragon Ringtail", { say: "§5§lEighth Form: Moon-Dragon Ringtail", yaws: [-0.2, 0, 0.2], rolls: [0, 0, 0], dmg: 12, size: 2.2, range: 30, poses: [POSE.KK_SWEEP], cd: 280, cost: 150, cond: RG(1) }));
KOKUSHIBO.abilities.push(moonCuts("drilling", "Tenth Form: Drilling Slashes, Moon Through Bamboo Leaves", { say: "§5§lTenth Form: Drilling Slashes, Moon Through Bamboo Leaves", yaws: [0, 0, 0, 0], rolls: [0, 45, 90, 135], gap: 2, dmg: 9, poses: [POSE.KK_MULTI], cd: 240, cost: 120 }));

// ---------------- One Piece / Hunter x Hunter
// Luffy: Red Roc — a haki-hardened fist so fast it bursts into flame and flies like a comet (Wano, base / Gear 2).
LUFFY.abilities.push(SIG.ball("redroc", "Gum-Gum Red Roc", { cond: RG(0, 1), say: "§c§lGomu Gomu no... RED ROC!", color: C.fire, count: 1, size: 1.6, dmg: 34, speed: 2.2, radius: 3, charge: 8, cd: 260, cost: 150, weight: 4, pose: POSE.WINDUP }));
// Netero: the Ninety-Ninth Hand — the Bodhisattva's palms coming down from every side.
NETERO.abilities.push(SIG.rush("ninetynine", "Ninety-Ninth Hand", { cond: RG(1), say: "§6§lNinety-Ninth Hand.", color: C.gold, hits: 9, dmg: 4, finisher: 18, cd: 300, cost: 160, weight: 4, poses: [5, 6, 7, 9] }));

// ---------------- Tensura / Solo Leveling / Attack on Titan
// Rimuru: Megiddo — lenses of water hung in the sky focus the sunlight into rays that pierce the target.
RIMURU_DL.abilities.push({ id: "megiddo", label: "Megiddo", cd: 600, cost: 380, min: 0, max: 36, weight: 5, cond: RG(2, 3),
  run(e, s, t) {
    busy(s, 30); setPose(e, POSE.RM_CAST); announce(e, "§f§lMegiddo. §7— the light of the sun, focused");
    if (!alive(t)) return;
    const dim = e.dimension, c0 = t.location;
    const lenses = [];
    for (let k = 0; k < 5; k++) {
      const a = k * 1.2566;
      lenses.push(spawnVfx(dim, 1, V.add(c0, { x: Math.cos(a) * 4, y: 15, z: Math.sin(a) * 4 }), { skin: FX2D_SKIN.water, size: 0.9, life: 50 }));
    }
    every(2, 10, (i) => {
      if (!e.isValid || !alive(t)) return false;
      const lens = lenses[i % lenses.length];
      if (!lens?.isValid) return;
      const to = V.add(t.location, { x: (Math.random() - 0.5) * 0.8, y: 0.8, z: (Math.random() - 0.5) * 0.8 });
      rbaShaft(e, lens.location, to, { color: RBA.megiddo, skin: FX2D_SKIN.white, width: 0.35, dmg: 9 * powerOf(e) / 100, radius: 1.2, hold: 4 });
      burst2d(dim, to, RBA.megiddo, 1.1, FX2D_SKIN.white); mark2d(dim, to, "scorch", 0.7);
      if (i % 3 === 0) sound(dim, "mob.guardian.attack", to, 1, 1.8);
    });
    later(24, () => { lenses.forEach((l) => fadeVfx(l, 0.9 * VFX_SCALE, 4)); if (e.isValid) setPose(e, 0); });
  } });
// Jinwoo: Dragon's Fear — a roar of mana that freezes every enemy around him in terror.
JINWOO.abilities.push({ id: "dragonfear", label: "Dragon's Fear", cd: 420, cost: 140, min: 0, max: 10, weight: 4,
  run(e, s, t) {
    busy(s, 14); setPose(e, POSE.POWERUP); setExpr(e, 1, 14); announce(e, "§5§l(a roar of mana) §7— Dragon's Fear");
    const dim = e.dimension;
    sound(dim, "mob.enderdragon.growl", e.location, 2, 0.7);
    ring2d(dim, e.location, RBA.fear, 10); later(3, () => ring2d(dim, e.location, C.black, 7, FX2D_SKIN.dark));
    burst2d(dim, V.up(e.location, 1.2), RBA.fear, 2.4);
    let list = []; try { list = dim.getEntities({ location: e.location, maxDistance: 10 }); } catch (err) { /* ignore */ }
    for (const x of list) if (canHit(e, teamOf(e), x)) { deal(e, x, 8 * powerOf(e) / 100); stunFor(x, 26); fx(dim, "aura", x.location, RBA.fear, 1, 0.6, { count: 8, speed: 0.5 }); }
    later(12, () => { if (e.isValid) setPose(e, 0); });
  } });
// Eren: the War Hammer Titan's power — hardened spikes burst out of the ground under the foe.
EREN.abilities.push({ id: "warhammer", label: "War Hammer: Hardened Spikes", cd: 300, cost: 150, min: 0, max: 24, weight: 4, cond: RG(1, 2),
  run(e, s, t) {
    busy(s, 16); setPose(e, POSE.ER_HARDEN); announce(e, "§b§l(crystal spikes tear out of the ground) §7— the War Hammer Titan");
    if (!alive(t)) return;
    const dim = e.dimension, c = t.location;
    every(2, 4, (i) => {
      if (!e.isValid) return false;
      for (let k = 0; k < 3; k++) {
        const a = Math.random() * 6.283, r = i === 0 && k === 0 ? 0 : 0.6 + Math.random() * (1.2 + i * 0.6);
        const base = { x: c.x + Math.cos(a) * r, y: c.y - 0.3, z: c.z + Math.sin(a) * r };
        const tip = V.add(base, { x: Math.cos(a) * 0.6, y: 2.6 + Math.random() * 1.6, z: Math.sin(a) * 0.6 });
        rbaShaft(e, base, tip, { color: RBA.harden, skin: FX2D_SKIN.white, width: 0.4, hold: 14 });
      }
      mark2d(dim, c, "crack", 1.2 + i * 0.4); sound(dim, "random.glass", c, 1, 0.6 + i * 0.1);
    });
    later(2, () => { if (e.isValid && alive(t)) { hitArea(e, V.up(c, 1), 2.4, 30 * powerOf(e) / 100, new Set(), { knock: 0.6, lift: 1.0 }); } });
    later(14, () => { if (e.isValid) setPose(e, 0); });
  } });
// The big ones break the arena like the other huge techniques.
for (const [k, ids] of [["ab:vegeta", ["finalexplosion"]], ["ab:gohan", ["fatherson"]], ["ab:gogeta", ["meteorexplosion"]]]) ARENA_BREAK[k] = [...(ARENA_BREAK[k] ?? []), ...ids];
// ===== end rb-abilities =====
// ===== Yuta Okkotsu =====  (tools/chars_yuta.py, tools/rika.py, tools/love_domain.py)
// The special-grade sorcerer bound to Rika: a cursed-energy katana, Rika's arm striking from behind him, Rika fully
// manifested at his side for a while, the techniques he copies through her (Inumaki's Cursed Speech, Ishigori's Granite
// Blast, Uro's Sky Manipulation), Reverse Cursed Technique (himself and his allies), Pure Love - the beam he fires
// together with Rika - and his domain, Authentic Mutual Love (a field of swords, each holding a copied technique).
IGNORE_TYPES.add("ab:domain_love");
FX2D_SKIN.love = 28;                 // tools/fx2d.py SKINS[28]: Pure Love / Rika's black-violet cursed energy
FX2D_BODY[28] = [206, 92, 255];
const YU = { love: { red: 0.81, green: 0.36, blue: 1.0 }, ce: { red: 0.85, green: 0.9, blue: 1.0 }, granite: { red: 0.6, green: 0.8, blue: 1.0 },
  speech: { red: 0.95, green: 0.95, blue: 0.85 }, sky: { red: 0.55, green: 0.8, blue: 1.0 } };
Object.assign(CR_LOOK, { [CR.rika]: [YU.love, 1.8], [CR.rikaArm]: [YU.love, 1.5] });
PET_CAP["ab:yuta"] = 2;
const RIKA_LIFE = 6000;  // ticks Rika stays fully manifested: 5 minutes, her canon limit (killed early, she is gone at once)
const RIKA_REST = 600;   // ticks after she has gone before Yuta can call her out again
// Rika's roar: everything near her is shaken and stunned for a moment
function rikaRoar(p, t, m) {
  const v = p.v, dim = v.dimension, c = V.up(v.location, 3);
  later(m.hit, () => {
    if (!petOk(p)) return;
    sound(dim, "mob.ravager.roar", c, 2, 0.6); sound(dim, "mob.warden.roar", c, 1, 0.8);
    ring2d(dim, v.location, YU.love, 7, FX2D_SKIN.love); shake(dim, c, 0.5, 0.5);
    fx(dim, "shock_v", c, YU.love, 7, 0.35);
    let list = []; try { list = dim.getEntities({ location: c, maxDistance: 7 }); } catch (err) { /* ignore */ }
    for (const o of list) if (p.owner.isValid && canHit(p.owner, p.team, o)) { petHit(p, o, m.dmg); stunFor(o, 16); }
  });
}
PET[CR.rika] = { life: RIKA_LIFE, speed: 0.34, reach: 3.8, gap: 14, slots: 2, col: YU.love, heavy: true, moves: [
  { pose: 1, hit: 6, len: 12, dmg: 11, w: 3 }, { pose: 2, hit: 6, len: 12, dmg: 10, w: 3 },
  { pose: 3, hit: 9, len: 20, dmg: 7, w: 1, max: 8, cd: 220, run: rikaRoar },
  { pose: 4, hit: 9, len: 18, dmg: 14, w: 2, max: 5, cd: 160, run: rikaSlam }] };
const rikaOut = (e) => petsOf(e, CR.rika).length > 0;
// Rika's grab: both hands raised over her head, then slammed down together on the foe (tools/rika.py "grab", 0.45 s)
function rikaSlam(p, t, m) {
  later(m.hit, () => {
    if (!petOk(p) || !alive(t)) return;
    const v = p.v, dim = v.dimension;
    const f = flatDir(v.location, t.location), at = V.add(v.location, V.mul(f, 3.2));
    sound(dim, "random.explode", at, 0.7, 0.6); shake(dim, at, 0.4, 0.4);
    mark2d(dim, at, "crack", 3.2); burst2d(dim, V.up(at, 0.6), YU.love, 2.8, FX2D_SKIN.love);
    if (petDist(v, t) < m.max + 1 && petHit(p, t, m.dmg, { big: true })) { stunFor(t, 10); launch(v, t, 0.6); }
  });
}
// how long until Rika may be called out again: never while she is out, and RIKA_REST after she has gone
function rikaReady(e, s) {
  if (rikaOut(e)) { s.rikaSeen = now(); return false; }
  return now() - (s.rikaSeen ?? -RIKA_REST) >= RIKA_REST;
}
// Rika's arm reaching out of the ground behind him and coming down over his shoulder onto the foe
function rikaArm(e, t, dmg) {
  if (!alive(t)) return;
  const dim = e.dimension;
  const back = V.mul(flatDir(e.location, t.location), -1.6);
  const at = V.add(e.location, back);
  const v = summonCreature(e, CR.rikaArm, t, { at, life: 22, pose: 1, poseAt: 8 });
  if (!v) return;
  sound(dim, "mob.wither.ambient", at, 0.8, 1.4);
  later(14, () => {
    if (!alive(t) || !e.isValid) return;
    if (V.dist(t.location, e.location) < 9) {
      deal(e, t, dmg); launch(e, t, 1.1);
      const c = aim(t);
      burst2d(dim, c, YU.love, 2.6, FX2D_SKIN.love); mark2d(dim, t.location, "crack", 2.2);
      fx(dim, "streak", c, YU.love, 1.6, 0.35, { count: 12, speed: 9 });
      sound(dim, "ab.impact", c, 1, 0.7);
    }
  });
}
// Cursed Speech (copied from Toge Inumaki): every word is an order. The megaphone of Rika's mouth carries it.
function cursedSpeech(e, s, t, word) {
  const dim = e.dimension;
  busy(s, 16); face(e, aim(t)); setPose(e, POSE.HANDSIGN); setExpr(e, 1, 14);
  announce(e, word === "move" ? "§e§l「Don't move.」 §7— Cursed Speech" : word === "crush" ? "§e§l「Get crushed.」 §7— Cursed Speech" : "§e§l「Blast away!」 §7— Cursed Speech");
  sound(dim, "mob.warden.sonic_boom", e.location, 1.2, 1.5); sound(dim, "mob.evocation_illager.cast_spell", e.location, 1, 0.6);
  // the word leaves his mouth as rings of sound - upright crescents rolling out toward the target, growing - and a
  // ring spreads on the ground under him
  const f0 = flatDir(e.location, t.location), mouth = V.add(V.up(e.location, 1.5), V.mul(f0, 0.5));
  fx(dim, "shock_v", mouth, YU.speech, 0.8, 0.25); ring2d(dim, e.location, YU.speech, 1.6, FX2D_SKIN.white);
  for (let k = 0; k < 5; k++) later(1 + k, () => {
    const v = slashVfx(dim, V.add(mouth, V.mul(f0, 0.6 + k * 1.1)), f0, YU.speech, 0.5 + k * 0.32, 90, FX2D_SKIN.white);
    later(5, () => killVfx(v));
  });
  later(4, () => {
    if (!alive(t) || !e.isValid) return;
    const ratio = clamp(powerOf(e) / powerOf(t), 0.3, 1.3);   // the stronger the target, the less the word binds (and the more it costs)
    if (word === "move") {
      stunFor(t, Math.round(34 * ratio)); slow(t, Math.round(34 * ratio), 255);
      fx(dim, "shock_v", aim(t), YU.speech, 3, 0.3); ring2d(dim, t.location, YU.speech, 2.2, FX2D_SKIN.white);
    } else if (word === "crush") {
      deal(e, t, 26 * powerOf(e) / 100);
      try { t.applyKnockback({ x: 0, z: 0 }, lowLift(-1.4)); } catch (err) { /* ignore */ }
      mark2d(dim, t.location, "crater", 2.4); ring2d(dim, t.location, YU.speech, 3, FX2D_SKIN.white); burst2d(dim, aim(t), YU.speech, 2.2, FX2D_SKIN.white);
      shake(dim, t.location, 0.4, 0.3);
    } else {
      deal(e, t, 20 * powerOf(e) / 100); launch(e, t, 1.4);
      burst2d(dim, aim(t), YU.speech, 2.6, FX2D_SKIN.white); fx(dim, "streak", aim(t), C.white, 1.6, 0.3, { count: 14, speed: 12 });
    }
    s.energy = Math.max(0, s.energy - Math.round(40 / ratio));   // a strong target makes the throat pay (Inumaki's cough syrup)
  });
  later(14, () => { if (e.isValid) setPose(e, 0); });
}
// A big copied beam: Granite Blast (Ryu Ishigori) or Pure Love (with Rika). Only these two break the arena.
function yutaBeam(e, s, t, o) {
  const dim = e.dimension;
  busy(s, o.charge + 18); face(e, aim(t)); setPose(e, o.pose); slow(e, o.charge + 8, 6);
  chargeOrb(e, t, o.charge, o.color, 0.4, o.orb, o.pose);
  every(3, Math.ceil(o.charge / 3), () => { if (e.isValid) fx(dim, "aura", e.location, o.color, 1.6, 0.6, { count: 10 * fxLevel(), speed: 2.5 }); });
  later(o.charge, () => {
    if (!e.isValid) return;
    if (o.fire) setPose(e, o.fire);
    shake(dim, e.location, 0.5, 0.5);
    beam(e, alive(t) ? t : e, { color: o.color, skin: o.skin, width: o.width, length: o.length, dmg: o.dmg * powerOf(e) / 100, carve: o.carve, blast: o.blast,
      ticks: 8, sound: "mob.warden.sonic_boom", pitch: o.pitch ?? 0.6 });
    later(16, () => { if (e.isValid) setPose(e, 0); });
  });
}
// Sky Manipulation (copied from Takako Uro): the sky behind him folds over like a sheet - blows slide off it, and
// then it snaps back across the foe.
function skyFold(e, s, t) {
  const dim = e.dimension;
  busy(s, 10); setPose(e, POSE.PALM); announce(e, "§b§lSky Manipulation §7— the sky folds like a sheet");
  s.skyUntil = now() + 46;
  sound(dim, "item.elytra.flying", e.location, 1, 1.4); sound(dim, "random.glass", e.location, 0.6, 0.5);
  const f = flatDir(e.location, alive(t) ? t.location : V.add(e.location, e.getViewDirection()));
  every(3, 12, (i) => {
    if (!e.isValid) return false;
    const side = sideOf(f), y = 1 + (i % 4) * 0.8;
    const p = V.add(V.add(e.location, V.mul(f, 1.6)), V.add(V.mul(side, Math.sin(i * 0.9) * 1.8), { x: 0, y, z: 0 }));
    const v = slashVfx(dim, p, V.norm({ x: side.x, y: 0.3, z: side.z }), YU.sky, 2.6, 90 + i * 22, FX2D_SKIN.bigbang);
    later(5, () => killVfx(v));
  });
  later(10, () => { if (e.isValid) setPose(e, 0); });
  later(40, () => {  // the fold snaps back across the foe
    if (!e.isValid || !alive(t) || V.dist(t.location, e.location) > 12) return;
    const v = slashVfx(dim, aim(t), V.norm(V.sub(aim(t), V.up(e.location, 1))), YU.sky, 3.4, 0, FX2D_SKIN.bigbang);
    later(6, () => killVfx(v));
    deal(e, t, 22 * powerOf(e) / 100); launch(e, t, 1.3);
    burst2d(dim, aim(t), YU.sky, 2.4, FX2D_SKIN.bigbang); sound(dim, "mob.warden.sonic_boom", t.location, 0.8, 1.8);
  });
}
function yutaHeal(e, s) {  // Reverse Cursed Technique: himself, and every ally of his team close by
  busy(s, 12); setPose(e, POSE.POWERUP); announce(e, "§a§lReverse Cursed Technique §7— output: positive energy");
  const dim = e.dimension;
  const h = health(e);
  if (h) h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + 150));
  ring2d(dim, e.location, C.heal, 2.6); burst2d(dim, V.up(e.location, 1.2), C.heal, 1.4);   // positive energy welling up
  later(4, () => { if (e.isValid) ring2d(dim, e.location, C.heal, 1.8); });
  fx(dim, "aura", e.location, C.heal, 1, 0.8, { count: 25 * fxLevel(), speed: 2 });
  sound(dim, "random.levelup", e.location, 1, 1.3);
  let list = []; try { list = dim.getEntities({ location: e.location, maxDistance: 12, families: ["anime_fighter"] }); } catch (err) { /* ignore */ }
  for (const o of list) {
    if (o.id === e.id || !alive(o) || !teamOf(o) || teamOf(o) !== teamOf(e)) continue;
    const oh = health(o);
    if (oh) oh.setCurrentValue(Math.min(oh.effectiveMax, oh.currentValue + 80));
    fx(dim, "aura", o.location, C.heal, 0.8, 0.6, { count: 12 * fxLevel(), speed: 1.5 });
  }
  later(12, () => { if (e.isValid) setPose(e, 0); });
}
// Domain Expansion: Authentic Mutual Love. The painted domain (tools/love_domain.py) through the same plumbing as the
// Unlimited Void (domainFx / breakDome / DOMAIN_FX_TICKS, domain clashes). Sure hit: he draws a sword from the field,
// and the technique it holds strikes - a cut, Cursed Speech, a Granite Blast, Rika's claw.
function loveDomain(e, s) {
  const dim = e.dimension, center = V.up(e.location, 1), R = 14;
  busy(s, 24); setPose(e, POSE.VOID); slow(e, 20, 8);
  announce(e, "§d§lDomain Expansion: §f§lAuthentic Mutual Love");
  sound(dim, "mob.warden.sonic_boom", center, 2, 0.5); sound(dim, "mob.wither.ambient", center, 1, 0.6);
  later(20, () => { if (e.isValid) setPose(e, 0); });
  drawInside(e, center, R);
  cinematic(e, 40, 6);
  const fxv = domainFx(e, "ab:domain_love", e.id, e.getRotation().y);
  const mine = () => { const rec = DOMES.get(e.id); return !!rec && rec.fx === fxv && !!fxv && fxv.isValid; };
  domainOpened(e);
  const team = teamOf(e);
  const strike = (o, k) => {
    const c = aim(o);
    if (k === 0) {  // a sword's cut
      const v = slashVfx(dim, c, V.norm({ x: Math.random() - 0.5, y: (Math.random() - 0.5) * 0.5, z: Math.random() - 0.5 }), YU.love, 1.8, Math.random() * 360, FX2D_SKIN.love);
      later(5, () => killVfx(v));
      deal(e, o, 7 * powerOf(e) / 100, true);
    } else if (k === 1) {  // "Don't move."
      if (isFighter(o)) stunFor(o, 14);
      slow(o, 14, 255); ring2d(dim, o.location, YU.speech, 2, FX2D_SKIN.white);
      deal(e, o, 4 * powerOf(e) / 100, true);
    } else if (k === 2) {  // a Granite Blast from a sword in the field
      const from = V.add(center, { x: (Math.random() - 0.5) * 16, y: 1.5, z: (Math.random() - 0.5) * 16 });
      const v = spawnVfx(dim, 0, from, { skin: FX2D_SKIN.bigbang, size: 0.9, dir: V.norm(V.sub(c, from)), life: 12 });
      vset(v, "ab:len", V.dist(from, c)); later(6, () => fadeVfx(v, 0.9 * VFX_SCALE, 4));
      deal(e, o, 9 * powerOf(e) / 100, true); burst2d(dim, c, YU.granite, 1.8, FX2D_SKIN.bigbang);
    } else {  // Rika's claw out of the ground
      deal(e, o, 8 * powerOf(e) / 100, true); burst2d(dim, c, YU.love, 2.2, FX2D_SKIN.love);
      fx(dim, "streak", c, YU.love, 1.4, 0.3, { count: 8, speed: 8 });
    }
  };
  every(8, 25, (i) => {
    if (!e.isValid || (state(e).domainBroken ?? 0) > now()) return false;
    let list = [];
    try { list = dim.getEntities({ location: center, maxDistance: R }); } catch (err) { /* ignore */ }
    for (const o of list) if (canHit(e, team, o)) strike(o, i % 4);
    if (i % 3 === 0) sound(dim, "item.trident.return", center, 1, 0.7 + Math.random() * 0.4);
    if (i === 24) { s.burnoutUntil = now() + 140; announce(e, "§7Yuta: the domain's sure hit is spent"); }
  });
  // after the sure-hit window the field stands on to the end of the domain: now and then a sword glints (cosmetic)
  if (fxv) later(210, () => every(12, Math.max(1, Math.floor((DOMAIN_FX_TICKS - 220) / 12)), () => {
    if (!mine()) return false;
    burst2d(dim, V.add(center, { x: (Math.random() - 0.5) * 20, y: 1.2, z: (Math.random() - 0.5) * 20 }), YU.love, 0.8, FX2D_SKIN.love);
  }));
}

const YUTA = {
  name: "Yuta", color: "§f", energy: 1600, regen: 28, energyName: "§dCE",
  dodge: (e, s) => (now() < (s?.skyUntil ?? 0) ? 0.85 : 0.14),
  forms: [{ label: "Okkotsu", power: 95 }, { label: "Rika: Full Manifestation", power: 108, aura: YU.love }],
  thresholds: [0.62], transformCd: 140, formSound: [null, "mob.wither.spawn"],
  abilities: [
    SIG.strike("cesword", "Cursed Energy Katana", { say: "§f§lKatana — §7cursed energy poured into the blade", color: YU.love, blade: true, hits: 4, dmg: 8, finisher: 16,
      poses: [POSE.CUT, POSE.RISING, 28, POSE.CLEAVE], cd: 120, cost: 60, weight: 7 }),
    { id: "iaido", label: "Iaido Dash", cd: 160, cost: 70, min: 2, max: 16, weight: 6,
      run(e, s, t) {  // one step and he is past the foe; the cut opens behind him
        busy(s, 14); announce(e, "§f§l...");
        if (!alive(t)) return;
        const dim = e.dimension, from = { ...e.location };
        setPose(e, POSE.RM_IAIDO); afterimage(e);
        const through = V.add(t.location, V.mul(flatDir(from, t.location), 2.2));
        try { e.teleport(through, { facingLocation: t.location }); } catch (err) { /* ignore */ }
        for (let k = 0; k <= 6; k++) fx(dim, "orb", V.up(V.add(from, V.mul(V.sub(through, from), k / 6)), 1), YU.ce, 0.3, 0.2);
        later(4, () => {
          if (!alive(t)) return;
          const v = slashVfx(dim, aim(t), flatDir(from, through), YU.love, 2.4, 10, FX2D_SKIN.love); later(6, () => killVfx(v));
          deal(e, t, 26 * powerOf(e) / 100); burst2d(dim, aim(t), YU.love, 2.2, FX2D_SKIN.love);
          mark2d(dim, t.location, "gash", 2, (Math.atan2(-(through.x - from.x), through.z - from.z) * 180) / Math.PI + 90);
          sound(dim, "ab.whoosh", aim(t), 1, 1.2);
        });
        later(12, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "rikaarm", label: "Rika: Partial Manifestation", cd: 180, cost: 90, min: 0, max: 8, weight: 7,
      run(e, s, t) {
        busy(s, 14); setPose(e, POSE.CUT); announce(e, "§d§lRika! §7— her arm tears out of the ground behind him");
        rikaArm(e, t, 24 * powerOf(e) / 100);
        later(12, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "rikafull", label: "Rika: Full Manifestation", cd: 900, cost: 300, min: 0, max: 30, weight: 7,
      cond: (e, s) => formOf(e) === 1 && rikaReady(e, s) && petRoom(e, 2, CR.rika),
      run(e, s, t) { summonRika(e, s, t); } },
    { id: "dontmove", label: "Cursed Speech: Don't Move", cd: 260, cost: 120, min: 0, max: 16, weight: 5, run(e, s, t) { cursedSpeech(e, s, t, "move"); } },
    { id: "crush", label: "Cursed Speech: Get Crushed", cd: 240, cost: 110, min: 0, max: 14, weight: 5, run(e, s, t) { cursedSpeech(e, s, t, Math.random() < 0.5 ? "crush" : "blast"); } },
    { id: "granite", label: "Granite Blast", cd: 360, cost: 240, min: 4, max: 40, weight: 5,
      run(e, s, t) {
        announce(e, "§b§lGranite Blast §7— Ryu Ishigori's output");
        ring2d(e.dimension, e.location, YU.granite, 2.4, FX2D_SKIN.bigbang); later(14, () => { if (e.isValid) mark2d(e.dimension, e.location, "crack", 2.4); });
        yutaBeam(e, s, t, { charge: 14, pose: POSE.GB_KAME, fire: POSE.GB_KAME_FIRE, color: YU.granite, skin: FX2D_SKIN.bigbang, orb: 2.2, width: 3.0,
          length: 44, dmg: 90, carve: 2, blast: 4 });
      } },
    { id: "sky", label: "Sky Manipulation", cd: 300, cost: 120, min: 0, max: 10, weight: 4, run(e, s, t) { skyFold(e, s, t); } },
    { id: "purelove", label: "Pure Love", cd: 1200, cost: 520, min: 4, max: 50, weight: 7,
      cond: (e, s, c) => formOf(e) === 1 || c.hp < 0.45,
      run(e, s, t) {
        const dim = e.dimension;
        ["§d§o...I love you, Rika.", "§d§o...lend me your strength.", "§d§lPure Love!"].forEach((txt, i) => later(i * 12, () => { if (e.isValid) announce(e, txt); }));
        // Rika rises behind him and roars with him (out already: she comes round behind him; if not: she manifests for the shot)
        const fb = flatDir(e.location, alive(t) ? t.location : V.add(e.location, e.getViewDirection()));
        const behind = V.add(e.location, V.mul(fb, -2.4));
        const rk = petsOf(e, CR.rika);
        for (const p of rk) {
          try { p.v.teleport(behind, { facingLocation: V.add(behind, V.mul(fb, 10)) }); } catch (err) { /* ignore */ }
          if (alive(t)) petFace(p, t.location);
          creaturePose(p.v, 3); p.busyUntil = now() + 44;
        }
        if (!rk.length) summonCreature(e, CR.rika, t, { at: behind, life: 50, pose: 3, poseAt: 16 });
        ring2d(dim, behind, YU.love, 3.4, FX2D_SKIN.love);
        sound(dim, "mob.wither.spawn", e.location, 1, 0.7);
        yutaBeam(e, s, t, { charge: 30, pose: POSE.GB_KAME, fire: POSE.GB_KAME_FIRE, color: YU.love, skin: FX2D_SKIN.love, orb: 3.6, width: 5.0,
          length: 60, dmg: 250, carve: 3, blast: 5, pitch: 0.45 });
      } },
    { id: "rct", label: "Reverse Cursed Technique", cd: 420, cost: 200, min: 0, max: 64, weight: 5,
      cond: (e, s, c) => c.hp < 0.7, run(e, s) { yutaHeal(e, s); } },
    { id: "domain", label: "Domain Expansion", cd: 1800, cost: 800, min: 0, max: 13, weight: 6, run: (e, s) => loveDomain(e, s) },
  ],
};
function summonRika(e, s, t) {  // "Come out, Rika." - she pours up out of the ground beside him and fights on
  busy(s, 18); setPose(e, POSE.POWERUP); announce(e, "§d§lCome on out, Rika. §7— the Queen of Curses");
  const dim = e.dimension;
  const f = alive(t) ? flatDir(e.location, t.location) : flatDir(e.location, V.add(e.location, e.getViewDirection()));
  const at = V.add(V.add(e.location, V.mul(sideOf(f), 2.6)), V.mul(f, -1.2));
  const p = summonPet(e, CR.rika, at, alive(t) ? t.location : V.add(at, f), { life: RIKA_LIFE, wait: 20 });
  s.rikaSeen = now();
  sound(dim, "mob.wither.spawn", at, 1, 0.8); sound(dim, "mob.ravager.roar", at, 1.5, 0.5);
  shake(dim, at, 0.5, 0.6); ring2d(dim, at, YU.love, 4, FX2D_SKIN.love);
  if (p && alive(t)) petOpen(p.v, t, 3, 18);
  later(16, () => { if (e.isValid) setPose(e, 0); });
}
FIGHTERS["ab:yuta"] = YUTA;
V21B_EGGS.push("ab:yuta_spawn_egg");
IQ["ab:yuta"] = 8;
CALM.add("ab:yuta");
SWORDSMEN.add("ab:yuta");
CUT_SKIN["ab:yuta"] = FX2D_SKIN.love;
ARENA_BREAK["ab:yuta"] = ["purelove", "granite"];
TRANSFORM_LINES["ab:yuta"] = [null, "§d§l(the ring on his finger glows) §7— Rika, fully manifested"];
COMBOS["ab:yuta"] = [["cut_r", "rising", "cut_r", "cleave"], ["thrust", "cut_r", "sweep"], ["blink", "cut_r", "cut_r", "rising"]];
POSE_STYLE["ab:yuta"] = { 19: POSE.RM_IAIDO, 28: POSE.RM_KESA, 37: POSE.RM_KESA };
HIT_COLOR["ab:yuta"] = YU.love;
VICTORY["ab:yuta"] = 0;
ENTRANCE["ab:yuta"] = 21;
ENTRANCE_LINES["ab:yuta"] = "§f§lI'm Okkotsu Yuta. ...Let's go, Rika. §7— Yuta Okkotsu";
for (const x of ["yuji", "yuji_final", "sukuna", "megumi", "gojo"]) { RIVALS.add(`ab:yuta|ab:${x}`); RIVALS.add(`ab:${x}|ab:yuta`); }
// when Rika manifests fully (the Rika form), she is called out at once
const _transformPrevYuta = transform;
transform = function (e, s, to, label, color, extraSound) {  // eslint-disable-line no-func-assign
  const r = _transformPrevYuta(e, s, to, label, color, extraSound);
  if (e.typeId === "ab:yuta" && to === 1) later(20, () => {
    const st = state(e);
    if (!alive(e) || !rikaReady(e, st) || !petRoom(e, 2, CR.rika)) return;
    const t = nearestEnemy(e, teamOf(e), 40);
    summonRika(e, st, alive(t) ? t : e);
    st.cd.rikafull = now() + 900;
  });
  return r;
};
// another domain opened near him: Yuta answers with his own (a domain clash)
const _counterDomainPrevYuta = counterDomain;
counterDomain = function (e) {  // eslint-disable-line no-func-assign
  let list = [];
  try { list = e.dimension.getEntities({ location: e.location, maxDistance: 30, families: ["anime_fighter"] }); } catch (err) { return _counterDomainPrevYuta(e); }
  for (const o of list) {
    if (o.typeId !== "ab:yuta" || !alive(o) || !teamOf(o) || teamOf(o) === teamOf(e)) continue;
    const os = state(o);
    if (now() < os.busyUntil || Math.random() > 0.6 || os.energy < 400 || now() < (os.burnoutUntil ?? 0)) continue;
    os.energy -= 400; later(4, () => { if (alive(o)) loveDomain(o, os); }); return;
  }
  return _counterDomainPrevYuta(e);
};
// ===== end Yuta Okkotsu =====
// ===== rb-jinwoo2: signature techniques for the thinnest kits (4-5 abilities) =====
// Toji and Kenpachi fight with their bodies and blades (Toji has no cursed energy at all): their new moves are
// physical - speed, reach, weight - with dust, cuts and shockwaves, never energy blasts. Same damage scale as each
// fighter's own kit; no power change.
const RJ2 = { dust: { red: 0.78, green: 0.72, blue: 0.62 }, reiatsu: { red: 1, green: 0.86, blue: 0.25 }, afo: { red: 0.16, green: 0.1, blue: 0.14 } };
const RG2 = G;  // the form test (named apart so tools/check_script.py reads each fighter's own block only)
// A blade cut drawn where it lands (sword users hit with swords).
function rj2Cut(e, t, color, size, roll) {
  const c = aim(t), dim = t.dimension;
  const v = slashVfx(dim, c, V.norm(V.sub(c, V.up(e.location, 1.2))), color, size, roll, cutSkin(e, color)); later(5, () => killVfx(v));
  burst2d(dim, c, color, 1.4);
}

// ---------------- Toji Fushiguro: no cursed energy, only a monstrous body and cursed tools
// Chain of a Thousand Miles: the Inverted Spear on its endless chain, flung across the field and yanked back.
TOJI.abilities.push({ id: "thousandmiles", label: "Chain of a Thousand Miles", cd: 240, cost: 110, min: 5, max: 24, weight: 6,
  run(e, s, t) {
    busy(s, 16); face(e, aim(t)); setPose(e, POSE.WINDUP); announce(e, "§7§lChain of a Thousand Miles §7— the spear on an endless chain");
    sound(e.dimension, "random.bow", e.location, 1, 0.6);
    later(4, () => {
      if (!e.isValid || !alive(t)) return;
      setPose(e, POSE.THRUST);
      const from = V.up(e.location, 1.3), to = aim(t);
      rbaShaft(e, from, to, { color: C.silver, skin: FX2D_SKIN.white, width: 0.18, hold: 6 });
      deal(e, t, 20 * powerOf(e) / 100);
      burst2d(t.dimension, to, C.silver, 1.6, FX2D_SKIN.white); sound(t.dimension, "random.anvil_land", to, 0.8, 1.7);
      later(3, () => {  // the chain snaps taut and drags the foe back to him
        if (!alive(t) || !e.isValid) return;
        const dir = V.norm(V.sub(e.location, t.location));
        try { t.applyKnockback({ x: dir.x * 2.4, z: dir.z * 2.4 }, lowLift(0.3)); } catch (err) { /* ignore */ }
      });
    });
    later(14, () => { if (e.isValid) setPose(e, 0); });
  } });
// Heavenly Restriction: a burst of pure speed - he kicks off, vanishes in a spray of dust, and cuts from behind.
TOJI.abilities.push({ id: "ambush", label: "Heavenly Restriction: Blindside", cd: 200, cost: 90, min: 0, max: 18, weight: 6,
  run(e, s, t) {
    busy(s, 18); announce(e, "§7§l(he's gone) §7— Heavenly Restriction");
    const dim = e.dimension;
    ring2d(dim, e.location, RJ2.dust, 2.5); mark2d(dim, e.location, "crack", 1.4); sound(dim, "dig.gravel", e.location, 1, 0.7);
    every(3, 3, (i) => {
      if (!alive(t) || !e.isValid) return false;
      afterimage(e); teleportNear(e, t, true, 1.3); face(e, aim(t));
      setPose(e, [POSE.CUT, POSE.SWEEP, POSE.CLEAVE][i]);
      rj2Cut(e, t, C.white, i === 2 ? 2.2 : 1.6, 30 + i * 60);
      deal(e, t, (i === 2 ? 14 : 6) * powerOf(e) / 100);
      sound(t.dimension, "random.anvil_land", t.location, 0.5, 1.8);
      if (i === 2) launch(e, t, 1.2);
    });
    later(16, () => { if (e.isValid) setPose(e, 0); });
  } });

// ---------------- Kenpachi Zaraki: brute strength and monstrous reiatsu
// The eyepatch comes off: his sealed reiatsu bursts out as a towering yellow pillar that flattens everything near.
KENPACHI.abilities.push({ id: "eyepatch", label: "Eyepatch Off", cd: 520, cost: 160, min: 0, max: 7, weight: 5,
  run(e, s) {
    busy(s, 16); setPose(e, POSE.POWERUP); setExpr(e, 1, 16); announce(e, "§e§lYou want to see it? §7— the eyepatch comes off");
    const dim = e.dimension;
    sound(dim, "mob.ravager.roar", e.location, 1.5, 0.8);
    every(2, 6, (i) => { if (e.isValid) { fx(dim, "aura", e.location, RJ2.reiatsu, 1.8 + i * 0.3, 0.6, { count: 18, speed: 3 }); } });
    later(6, () => {
      if (!e.isValid) return;
      burst2d(dim, V.up(e.location, 1.2), RJ2.reiatsu, 3.4); ring2d(dim, e.location, RJ2.reiatsu, 7); later(3, () => ring2d(dim, e.location, C.white, 5, FX2D_SKIN.white));
      mark2d(dim, e.location, "crack", 3); shake(dim, e.location, 0.5, 0.5);
      hitArea(e, V.up(e.location, 1), 6.5, 24 * powerOf(e) / 100, new Set(), { knock: 3.2, lift: 0.6 });
    });
    later(14, () => { if (e.isValid) setPose(e, 0); });
  } });
// Ryote: both hands on the hilt, one overhead cut that splits the ground in a line (the blow that cut Ichigo down).
KENPACHI.abilities.push({ id: "ryote", label: "Ryote: Two-Handed Cleave", cd: 300, cost: 140, min: 0, max: 10, weight: 5,
  run(e, s, t) {
    busy(s, 18); announce(e, "§e§lKendo... §6§lboth hands!");
    if (!alive(t) || !teleportNear(e, t, false, 1.6)) return;
    face(e, aim(t)); setPose(e, POSE.LEAP_CLEAVE);
    later(5, () => {
      if (!alive(t) || !e.isValid) return;
      setPose(e, POSE.CLEAVE);
      rj2Cut(e, t, RJ2.reiatsu, 3.0, 90);
      deal(e, t, 34 * powerOf(e) / 100);
      const dim = e.dimension, fwd = V.norm(V.sub(t.location, e.location));
      for (let k = 1; k <= 4; k++) later(k, () => mark2d(dim, V.add(e.location, V.mul(fwd, k * 1.6)), "gash", 1.6, (Math.atan2(fwd.x, fwd.z) * 180) / Math.PI));
      shake(dim, t.location, 0.4, 0.4); sound(dim, "random.anvil_land", t.location, 1, 0.6);
      launch(e, t, 1.5);
    });
    later(16, () => { if (e.isValid) setPose(e, 0); });
  } });

// ---------------- Kaido: Ragnaraku - he leaps and brings Hassaikai down; the ground itself bursts under the blow.
KAIDO.abilities.push({ id: "ragnaraku", label: "Ragnaraku", cd: 360, cost: 200, min: 0, max: 12, weight: 5,
  run(e, s, t) {
    busy(s, 20); announce(e, "§5§lRagnaraku!");
    if (!alive(t)) return;
    setPose(e, POSE.LEAP_CLEAVE);
    later(6, () => {
      if (!e.isValid || !alive(t)) return;
      teleportNear(e, t, false, 1.8); face(e, aim(t));
      const dim = e.dimension, c = t.location;
      burst2d(dim, V.up(c, 0.6), C.haki, 3.2); ring2d(dim, c, C.haki, 7); later(2, () => ring2d(dim, c, RJ2.dust, 5));
      mark2d(dim, c, "crater", 3.6); shake(dim, c, 0.7, 0.6); sound(dim, "random.explode", c, 1.4, 0.6);
      hitArea(e, V.up(c, 1), 4.5, 40 * powerOf(e) / 100, new Set(), { knock: 2.2, lift: 1.2 });
    });
    later(18, () => { if (e.isValid) setPose(e, 0); });
  } });

// ---------------- Minato: Flying Thunder God, Level Two - kunai marks all round the foe, a flash between each.
MINATO.abilities.push({ id: "ftg2", label: "Flying Thunder God: Level Two", cd: 300, cost: 150, min: 0, max: 30, weight: 6,
  run(e, s, t) {
    busy(s, 22); announce(e, "§e§lFlying Thunder God... §6§lLevel Two!");
    every(3, 5, (i) => {
      if (!alive(t) || !e.isValid) return false;
      fx(e.dimension, "flash", V.up(e.location, 1), C.kiYellow, 1.6, 0.12);
      teleportNear(e, t, i % 2 === 0, 1.3); face(e, aim(t));
      fx(e.dimension, "flash", V.up(e.location, 1), C.kiYellow, 1.6, 0.12);
      if (i < 4) { setPose(e, [POSE.CUT, POSE.RISING, POSE.SWEEP, POSE.CUT][i]); rj2Cut(e, t, C.silver, 1.3, i * 70); deal(e, t, 5 * powerOf(e) / 100); }
      else { setPose(e, POSE.PALM); deal(e, t, 22 * powerOf(e) / 100); burst2d(t.dimension, aim(t), C.blue, 2.4, FX2D_SKIN.rasen); explosion(e, aim(t), { radius: 1.8, dmg: 0, color: C.blue, knock: 2.2 }); }
    });
    later(20, () => { if (e.isValid) setPose(e, 0); });
  } });

// ---------------- Shigaraki: All For One's Rivet Stab - black spikes shoot out of his arm and skewer the foe.
SHIGARAKI.abilities.push({ id: "rivet", label: "Rivet Stab", cd: 220, cost: 110, min: 0, max: 18, weight: 5, cond: RG2(1),
  run(e, s, t) {
    busy(s, 14); face(e, aim(t)); setPose(e, POSE.THRUST); announce(e, "§7§lRivet Stab §7— All For One");
    if (!alive(t)) return;
    const from = V.up(e.location, 1.3), to = aim(t);
    for (let k = 0; k < 3; k++) later(k * 2, () => {
      if (!e.isValid) return;
      const off = { x: (Math.random() - 0.5) * 0.8, y: (Math.random() - 0.5) * 0.6, z: (Math.random() - 0.5) * 0.8 };
      rbaShaft(e, from, V.add(to, off), { color: RJ2.afo, skin: FX2D_SKIN.dark, width: 0.3, hold: 8, dmg: 7 * powerOf(e) / 100, radius: 1.3, knock: 0.4, lift: 0.2 });
    });
    later(4, () => { if (alive(t)) burst2d(t.dimension, aim(t), RJ2.afo, 1.8, FX2D_SKIN.dark); });
    later(12, () => { if (e.isValid) setPose(e, 0); });
  } });

// ---------------- Makima: she says the names, and far away each of them is crushed (the Kyoto shrine).
MAKIMA.abilities.push({ id: "namecrush", label: "Crushing by Name", cd: 420, cost: 200, min: 0, max: 40, weight: 4, cond: RG2(1),
  run(e, s, t) {
    busy(s, 18); setPose(e, POSE.PRAYER); announce(e, "§6§l(she names them, one by one)");
    const dim = e.dimension;
    let list = []; try { list = dim.getEntities({ location: e.location, maxDistance: 32 }); } catch (err) { /* ignore */ }
    const foes = list.filter((x) => canHit(e, teamOf(e), x)).slice(0, 4);
    foes.forEach((x, i) => later(6 + i * 3, () => {
      if (!alive(x) || !e.isValid) return;
      deal(e, x, 18 * powerOf(e) / 100);
      bindTarget(x, 10);
      burst2d(x.dimension, aim(x), C.blood, 2, FX2D_SKIN.blood); mark2d(x.dimension, x.location, "splat", 1.4);
      sound(x.dimension, "mob.irongolem.death", x.location, 0.8, 0.7);
    }));
    later(18, () => { if (e.isValid) setPose(e, 0); });
  } });

// ---------------- Gyomei: Third Form: Stone Skin - the flail and axe whirled round him on their chain.
GYOMEI.abilities.push({ id: "stoneskin", label: "Third Form: Stone Skin", cd: 240, cost: 110, min: 0, max: 5, weight: 4,
  run(e, s) {
    busy(s, 16); setPose(e, POSE.SWEEP); announce(e, "§7§lStone Breathing, Third Form: Stone Skin");
    const dim = e.dimension, hit = new Set();
    every(3, 4, (i) => {
      if (!e.isValid) return false;
      setPose(e, i % 2 ? POSE.SWEEP : POSE.CLEAVE);
      ring2d(dim, e.location, N22.stone, 4 + i * 0.4); sound(dim, "random.anvil_land", e.location, 0.5, 0.9 + i * 0.1);
      hitArea(e, V.up(e.location, 1), 4.2, 6 * powerOf(e) / 100, hit, { knock: 1.2, lift: 0.3 });
      hit.clear();
    });
    later(14, () => { if (e.isValid) setPose(e, 0); });
  } });

// ---------------- Mitsuri: Fourth Form: Heat Pangs - her whip-thin blade flicked in long wide arcs.
MITSURI.abilities.push(breath("heatpangs", "Fourth Form: Heat Pangs", N22.love, { say: "§d§lLove Breathing, Fourth Form: Heat Pangs!", hits: 3, dmg: 5, finisher: 10, poses: [POSE.SWEEP, POSE.SWEEP, POSE.RISING], weight: 4 }));

// ---------------- Mahito: Black Flash (he landed it in Shibuya)
MAHITO.abilities.push({ ...yujiCommon(0.2), weight: 3 });
// ===== end rb-jinwoo2 =====
// ===== rb-verify: canon check of every ability (docs/rebuild/verify/VERIFY.md) =====
// Each fix below corrects an ability that had the wrong name, the wrong owner, the wrong form, or was not canon.
// Damage, cooldown and weight stay on each fighter's own scale (no power change).
const RV = G;  // the form test (named apart so tools/check_script.py reads each fighter's own block only)
const RVC = { sokatsui: { red: 0.35, green: 0.62, blue: 1 }, creciente: { red: 0.56, green: 0.2, blue: 0.86 }, hands: { red: 0.66, green: 0.78, blue: 0.86 } };
function rvSet(F, id, patch) { const a = F.abilities.find((x) => x.id === id); if (a) Object.assign(a, patch); return a; }
function rvSwap(F, id, ab) { const i = F.abilities.findIndex((x) => x.id === id); if (i >= 0) F.abilities[i] = ab; else F.abilities.push(ab); }
function rvDrop(F, id) { const i = F.abilities.findIndex((x) => x.id === id); if (i >= 0) F.abilities.splice(i, 1); }

// Vegeta: Final Shine Attack is a Super Saiyan technique (Dragon Ball GT, vs Super 17), not a Super Saiyan Blue one.
rvSwap(VEGETA, "finalshine", SIG.beam("finalshine", "Final Shine Attack", { cond: RV(1), say: "§a§lFinal Shine Attack!", color: RBA.finalShine, aura: C.gold, width: 2.2, dmg: 110, charge: 12, cd: 520, cost: 340, weight: 3, pose: 4 }));
// Zoro: Three Thousand Worlds has been his signature since Enies Lobby, long before King of Hell.
rvSet(ZORO, "sanzen", { cond: undefined });
// Ulquiorra: Luz de la Luna comes with his first Resurreccion; Lanza del Relampago only in Segunda Etapa.
rvSet(ULQUIORRA, "luz", { cond: RV(1, 2) });
rvSet(ULQUIORRA, "lanza", { cond: RV(2) });
// Kaido: "Thunder Bagua" already IS Raimei Hakke. The Hybrid-form version is Daiitoku Raimei Hakke: the club swing,
// then a second, heavier one as he bulks up (two blows, same total damage as before). Ragnaraku is Kosanze Ragnaraku,
// a Human-Beast (Hybrid) form attack.
rvSwap(KAIDO, "raimei", SIG.strike("raimei", "Daiitoku Raimei Hakke", { say: "§5§lDaiitoku... §4§lRaimei Hakke!", color: C.haki, blast: true, hits: 2, dmg: 24, finisher: 42, launch: 2.2, cd: 200, cost: 120, weight: 5, poses: [POSE.LEAP_CLEAVE, POSE.CLEAVE], cond: RV(1) }));
rvSet(KAIDO, "ragnaraku", { label: "Kosanze Ragnaraku", cond: RV(1) });
// Tanjiro: Dead Calm is Giyu's own Eleventh Form; Tanjiro never used it. His Fifth Form instead: Blessed Rain After the
// Drought, the painless single cut he gave the Mother Spider.
rvSwap(TANJIRO, "calm", SIG.strike("blessedrain", "Fifth Form: Blessed Rain After the Drought", { say: "§b§lWater Breathing, Fifth Form: Blessed Rain After the Drought §7— a cut without pain", color: C.kameBlue, blade: true, hits: 1, dmg: 20, cd: 300, cost: 120, weight: 3, size: 1.8, roll: 90, poses: [POSE.SWEEP], cond: RV(0) }));
// Mitsuri: Love Breathing has no shown Fourth Form ("Heat Pangs" was invented); her whip move already announces her
// Sixth Form, so it carries that name.
rvDrop(MITSURI, "heatpangs");
rvSet(MITSURI, "whipsword", { label: "Sixth Form: Cat-Legged Winds of Love" });
// Aizen: Hado #88 was cast AT him (by Tessai), never by him. His own: Hado #33 Sokatsui, a blast of blue fire.
rvSwap(AIZEN, "hado88", SIG.beam("sokatsui", "Hado #33: Sokatsui", { say: "§b§lHado #33: Sokatsui.", color: RVC.sokatsui, width: 2.6, dmg: 70, charge: 10, cd: 480, cost: 280, weight: 4, pose: 4 }));
// Ichigo: the Getsuga fused with a Cero is Cero Creciente (a violet Gran Rey Cero joined to a Getsuga Tensho); he fired
// it with his Hollow powers in the final arc, so True Bankai as well.
rvSwap(ICHIGO, "cerogetsuga", SIG.slash("cerogetsuga", "Cero Creciente", { cond: RV(3, 4, 6), say: "§5§lCero Creciente! §7— a Getsuga Tensho fused with a Gran Rey Cero", color: RVC.creciente, count: 1, dmg: 60, size: 3.2, cd: 320, cost: 220 }));
// Itachi: his Water Release is the Water Dragon Bullet (the Water Shark is Kisame's / Kakashi's). His Susanoo has no
// bow: its weapons are the Totsuka Blade, the Yata Mirror and the Yasaka Magatama (all three already in his kit), so the
// duplicate "Susanoo Arrow" goes. Same for Kakashi, whose Susanoo throws Kamui Shuriken (already in his kit).
rvSwap(ITACHI, "watershark", SIG.ball("watershark", "Water Dragon Bullet", { say: "§9§lWater Style: Water Dragon Bullet", color: C.kameBlue, count: 1, size: 1.8, dmg: 26, speed: 1.6, cd: 200, cost: 100, charge: 8 }));
rvDrop(ITACHI, "arrow");
rvDrop(KAKASHI, "arrow");
// Sasuke (war): his "Susanoo Arrow" announced Yasaka Magatama; it is his bow and arrow.
rvSwap(SASUKE_WAR, "arrow", SAS.arrow({ say: "§5§lSusanoo: Arrow!", dmg: 70 }));
// Mahito: his Domain Expansion, Self-Embodiment of Perfection - a cavern of hands; inside it his touch cannot miss.
MAHITO.abilities.push(((b) => ({ ...b, run(e, s, t) {
  b.run(e, s, t);
  const c = e.location, dim = e.dimension;
  ring2d(dim, c, RVC.hands, 9); later(3, () => ring2d(dim, c, C.ce, 7));
  every(4, 12, (i) => {
    if (!e.isValid) return false;
    for (let k = 0; k < 6 * fxLevel(); k++) {
      const a = Math.random() * Math.PI * 2, r = 2 + Math.random() * 6;
      fx(dim, "orb_solid", V.add(c, { x: Math.cos(a) * r, y: 0.2 + Math.random() * 3, z: Math.sin(a) * r }), RVC.hands, 0.6, 0.7);
    }
    if (i % 4 === 3 && alive(t) && V.dist(t.location, c) < 10) {  // the sure hit: Idle Transfiguration on the soul
      deal(e, t, 8 * powerOf(e) / 100, true); slow(t, 30, 2); burst2d(t.dimension, aim(t), C.ce, 1.8);
    }
  });
} }))(SIG.wave("domain", "Domain Expansion: Self-Embodiment of Perfection", { say: "§7§lDomain Expansion: §b§lSelf-Embodiment of Perfection", color: C.ce, radius: 7, dmg: 26, cd: 900, cost: 400, weight: 4, cond: (e, s, c) => c.hp < 0.75 })));
// Killua: "Narukami" is the Japanese name of Thunderbolt (already in his kit, lightning dropped from above) and he never
// fires a beam; its slot becomes Godspeed's other half, Whirlwind (Shippu Jinrai) - the reflex that strikes before the
// foe can move (Godspeed form, same damage as the old beam). Lightning Palm is Ikazuchi; Kanmuru is Godspeed.
rvSwap(KILLUA, "narukami", SIG.rush("shippu", "Godspeed: Whirlwind", { say: "§b§lGodspeed — Whirlwind! §7— his body moves before he thinks", color: C.volt, hits: 4, dmg: 6, finisher: 26, poses: [6, 5, 9, 10], cd: 260, cost: 160, cond: RV(1) }));
rvSwap(KILLUA, "lightpalm", SIG.wave("lightpalm", "Lightning Palm", { say: "§b§lLightning Palm! §7— Ikazuchi", color: C.volt, radius: 3.6, dmg: 26, cd: 150, cost: 70, pose: 5 }));
// ===== end rb-verify =====
// ==== AUDIT-B begin ====
// General audit B (JJK, Bleach, Demon Slayer, MHA, HxH, Chainsaw Man, Solo Leveling): every signature technique the
// character really used in the manga or the anime that was still missing, in its rightful form. Damage stays on each
// fighter's own scale (no power change). Names from the Jujutsu Kaisen / Bleach / Kimetsu no Yaiba wikis.
const RB = G;  // the form test (named apart so tools/check_script.py reads each fighter's own block only)
const RBB = { soul: { red: 0.72, green: 0.86, blue: 1 }, danku: { red: 0.78, green: 0.9, blue: 1 }, dragon: { red: 0.82, green: 0.78, blue: 1 },
  ultra: { red: 0.22, green: 0.06, blue: 0.32 }, bala: { red: 0.95, green: 0.15, blue: 0.2 }, horsefly: { red: 0.5, green: 0.22, blue: 0.62 },
  hfcut: { red: 1, green: 0.88, blue: 0.3 }, gun: { red: 1, green: 0.82, blue: 0.4 }, rose: { red: 1, green: 0.95, blue: 0.85 },
  stealth: { red: 0.3, green: 0.18, blue: 0.55 }, marechi: { red: 0.85, green: 0.1, blue: 0.2 }, toad: { red: 0.36, green: 0.6, blue: 0.4 } };
// A short guard window: every blow that lands meanwhile does only `factor` of its damage (Danku, Kenpachi's bare hand).
function rbGuard(e, s, ticks, factor, color) {
  s.rbGuardUntil = now() + ticks; s.rbGuardFactor = factor; s.rbGuardColor = color;
}
world.beforeEvents.entityHurt.subscribe((ev) => {
  const v = ev.hurtEntity;
  if (!v || !isFighter(v)) return;
  const s = state(v);
  if (now() >= (s.rbGuardUntil ?? 0)) return;
  ev.damage *= s.rbGuardFactor ?? 1;
  const col = s.rbGuardColor ?? C.white;
  system.run(() => { if (v.isValid) burst2d(v.dimension, V.add(V.up(v.location, 1.2), V.mul(v.getViewDirection(), 0.9)), col, 1.3); });
});
const RB_DEMONS = new Set(["ab:muzan", "ab:akaza", "ab:kokushibo", "ab:tanjiro_demon"]);

// ---------------- Jujutsu Kaisen
// Sukuna tamed Megumi's Piercing Ox and Round Deer (vs Yorozu) and hid in Gojo's shadow behind Rabbit Escape (Shinjuku).
SUKUNA.abilities.push({ ...MEGUMI_SHIKI.ox, weight: 4, cond: (e) => formOf(e) >= 1 && petRoom(e, 1, CR.ox) });
SUKUNA.abilities.push({ ...MEGUMI_SHIKI.deer, weight: 5, cond: (e, s, c) => formOf(e) >= 1 && c.hp < 0.6 && petRoom(e, 1, CR.deer) });
SUKUNA.abilities.push({ ...MEGUMI_SHIKI.rabbits, weight: 3, cond: (e, s, c) => formOf(e) >= 1 && c.hp < 0.8 });
// Domain Amplification: his own domain wrapped round his body - it neutralises the techniques it touches (Infinity).
SUKUNA.abilities.push({ id: "amplification", label: "Domain Amplification", cd: 520, cost: 160, min: 0, max: 12, weight: 4, cond: (e) => formOf(e) >= 1,
  run(e, s, t) {
    busy(s, 16); setPose(e, POSE.HANDSIGN); announce(e, "§c§lDomain Amplification. §7— his domain wraps his body: techniques melt on it");
    const dim = e.dimension;
    every(3, 20, () => { if (e.isValid) sphereFx(dim, V.up(e.location, 1), 1.3, C.blood, 8, 0.25, "orb", 0.3); });
    rbGuard(e, s, 60, 0.6, C.blood);
    later(6, () => {
      if (!e.isValid || !alive(t)) return;
      try { if (t.hasTag("ab_infinity")) t.removeTag("ab_infinity"); } catch (err) { /* ignore */ }
      if (isFighter(t)) { const ts = state(t); ts.infinityBrokenUntil = Math.max(ts.infinityBrokenUntil ?? 0, now() + 80); }
      if (teleportNear(e, t, false, 1.4)) {
        face(e, aim(t)); setPose(e, 5);
        deal(e, t, 22 * powerOf(e) / 100, true);
        burst2d(dim, aim(t), C.blood, 2); sound(dim, "random.glass", aim(t), 1, 0.6);
      }
    });
    later(16, () => { if (e.isValid) setPose(e, 0); });
  } });
// Megumi: The Well's Unknown Abyss - Nue and Toad summoned in turn fuse into winged toads whose tongues bind the foe.
MEGUMI.abilities.push({ id: "wellabyss", label: "The Well's Unknown Abyss", cd: 340, cost: 110, min: 0, max: 22, weight: 4,
  run(e, s, t) {
    busy(s, 18); setPose(e, 21); announce(e, "§2§lThe Well's Unknown Abyss §7— Nue and Toad as one: winged toads");
    const dim = e.dimension;
    if (!alive(t)) return;
    const dir = flatDir(e.location, t.location), side = { x: -dir.z, y: 0, z: dir.x };
    for (const sg of [1, -1]) {
      const at = V.add(t.location, V.add(V.mul(side, sg * 2.6), V.mul(dir, -1)));
      shadowShiki(e, CR.toad, at, t.location, 40);
      every(3, 8, () => { if (e.isValid) fx(dim, "flash", V.up(at, 1.4 + Math.random() * 0.6), C.nue, 0.8, 0.12); });  // Nue's crackling wings on them
    }
    later(6, () => {
      if (!alive(t) || !e.isValid) return;
      for (const sg of [1, -1]) {  // the two tongues lash out and wrap the foe
        const a = V.up(V.add(t.location, V.add(V.mul(side, sg * 2.6), V.mul(dir, -1))), 0.8), b = aim(t);
        for (let k = 1; k <= 10; k++) fx(dim, "orb_solid", V.add(a, V.mul(V.sub(b, a), k / 10)), { red: 0.9, green: 0.45, blue: 0.55 }, 0.25, 0.9);
      }
      bindTarget(t, 30); deal(e, t, 10 * powerOf(e) / 100);
      sound(dim, "mob.slime.big", t.location, 1, 0.8);
    });
    later(16, () => { if (e.isValid) setPose(e, 0); });
  } });
// Megumi: sinking into his own shadow and coming up out of the foe's (Shadow Technique), black blade first.
MEGUMI.abilities.push({ id: "shadowsink", label: "Shadow Technique: Shadow Sink", cd: 240, cost: 80, min: 0, max: 24, weight: 4,
  run(e, s, t) {
    busy(s, 16); announce(e, "§8§l(he sinks into his shadow)");
    const dim = e.dimension;
    mark2d(dim, e.location, "splat", 1.6); fx(dim, "aura", e.location, C.black, 1.2, 0.6, { count: 18, speed: 1 });
    rbGuard(e, s, 10, 0.1, C.black);
    later(6, () => {
      if (!e.isValid || !alive(t) || !teleportNear(e, t, true, 1.3)) return;
      mark2d(dim, e.location, "splat", 1.4); face(e, aim(t)); setPose(e, POSE.THRUST);
      const c = aim(t), v = slashVfx(dim, c, V.norm(V.sub(c, V.up(e.location, 1.2))), C.black, 1.6, 90, FX2D_SKIN.dark); later(5, () => killVfx(v));
      deal(e, t, 18 * powerOf(e) / 100); burst2d(dim, c, C.black, 1.6, FX2D_SKIN.dark);
    });
    later(16, () => { if (e.isValid) setPose(e, 0); });
  } });
// Megumi: Playful Cloud, kept in his shadow for Maki (he struck Hanami with it).
MEGUMI.abilities.push(SIG.strike("playfulcloud", "Playful Cloud", { say: "§8§lPlayful Cloud §7— drawn out of his shadow", color: C.silver, blast: true, hits: 3, dmg: 6, finisher: 13, cd: 220, cost: 80, weight: 3, poses: [POSE.SWEEP, POSE.CUT, POSE.CLEAVE] }));
// Toji: conventional weaponry - the handgun he shot Riko Amanai with, pulled out of the Inventory Curse.
TOJI.abilities.push({ id: "handgun", label: "Conventional Weaponry: Handgun", cd: 200, cost: 60, min: 4, max: 30, weight: 3,
  run(e, s, t) {
    busy(s, 14); face(e, aim(t)); setPose(e, POSE.FINGER); announce(e, "§7§l(the Inventory Curse coughs up a handgun)");
    every(3, 3, () => {
      if (!e.isValid || !alive(t)) return false;
      face(e, aim(t));
      const { pos, dir } = handPos(e, t);
      projectile(e, pos, dir, { speed: 3.2, maxDist: 34, radius: 0.7, size: 0.2, color: RBB.gun, target: t, explode: { radius: 0.9, dmg: 8 * powerOf(e) / 100, color: RBB.gun, knock: 0.3 } });
      fx(e.dimension, "flash", pos, RBB.gun, 0.8, 0.1); sound(e.dimension, "random.explode", pos, 0.4, 2);
    });
    later(12, () => { if (e.isValid) setPose(e, 0); });
  } });
// Mahito: Soul Multiplicity - souls of transfigured humans crushed together; their rejection bursts out of the lump.
MAHITO.abilities.push({ id: "multiplicity", label: "Soul Multiplicity", cd: 300, cost: 150, min: 3, max: 22, weight: 4,
  run(e, s, t) {
    busy(s, 24); face(e, aim(t)); setPose(e, POSE.PALM); announce(e, "§7§lSoul Multiplicity... §b§lBody Repel.");
    const dim = e.dimension, hold = V.add(V.up(e.location, 1.4), V.mul(flatDir(e.location, t.location), 1.2));
    every(2, 6, (i) => { if (e.isValid) { implode(dim, hold, C.ce, 1.6, 10); fx(dim, "orb_solid", hold, RVC.hands, 0.5 + i * 0.12, 0.3); } });
    later(12, () => {
      if (!e.isValid || !alive(t)) return;
      const { pos, dir } = handPos(e, t);
      projectile(e, pos, dir, { speed: 1.4, maxDist: 30, radius: 1.4, size: 1.3, color: RVC.hands, trail: true, target: t,
        explode: { radius: 3.2, dmg: 30 * powerOf(e) / 100, color: C.ce, knock: 2.4 } });
    });
    later(20, () => { if (e.isValid) setPose(e, 0); });
  } });
// Final Yuji: his blows strike the boundary of the soul itself (how he pried Megumi loose from Sukuna).
YUJI_FINAL.abilities.push({ id: "soulstrike", label: "Soul-Boundary Strike", cd: 320, cost: 140, min: 0, max: 10, weight: 4,
  run(e, s, t) {
    busy(s, 18); announce(e, "§b§lI'll hit your soul. §7— the boundary between body and soul");
    if (!alive(t) || !teleportNear(e, t, false, 1.4)) return;
    every(5, 3, (i) => {
      if (!alive(t) || !e.isValid) return false;
      face(e, aim(t)); setPose(e, [5, 6, POSE.HAYMAKER][i]);
      deal(e, t, (i === 2 ? 30 : 10) * powerOf(e) / 100, true);
      const c = aim(t);
      burst2d(t.dimension, c, RBB.soul, i === 2 ? 2.6 : 1.5, FX2D_SKIN.white);
      sphereFx(t.dimension, c, 0.9 + i * 0.2, RBB.soul, 10, 0.3, "orb", 0.35);
      if (i === 2) { slow(t, 30, 2); launch(e, t, 1.2); }
    });
    later(18, () => { if (e.isValid) setPose(e, 0); });
  } });

// ---------------- Bleach
// Aizen: Bakudo #81 Danku, unincanted - the wall that stopped Tessai's Hado #88.
AIZEN.abilities.push({ id: "danku", label: "Bakudo #81: Danku", cd: 360, cost: 120, min: 0, max: 40, weight: 4,
  run(e, s, t) {
    busy(s, 8); setPose(e, POSE.PALM); announce(e, "§b§lBakudo #81: Danku.");
    rbGuard(e, s, 60, 0.15, RBB.danku);
    every(4, 15, () => {
      if (!e.isValid || now() >= (s.rbGuardUntil ?? 0)) return false;
      const f = flatDir(e.location, alive(t) ? t.location : V.add(e.location, e.getViewDirection())), side = { x: -f.z, y: 0, z: f.x };
      for (let a = -2; a <= 2; a++) for (let y = 0; y < 3; y++) fx(e.dimension, "orb", V.add(V.add(e.location, V.mul(f, 1.4)), { x: side.x * a * 0.6, y: 0.3 + y * 0.9, z: side.z * a * 0.6 }), RBB.danku, 0.35, 0.3);
    });
    later(8, () => { if (e.isValid) setPose(e, 0); });
  } });
// Aizen: Hado #99 Goryutenmetsu (vs Yhwach) - the ground ruptures and a great dragon of energy comes down.
AIZEN.abilities.push({ id: "goryutenmetsu", label: "Hado #99: Goryutenmetsu", cd: 900, cost: 420, min: 0, max: 32, weight: 4,
  run(e, s, t) {
    busy(s, 30); setPose(e, POSE.RAISE); announce(e, "§5§lHado #99: Goryutenmetsu.");
    const dim = e.dimension;
    if (!alive(t)) return;
    ring2d(dim, e.location, RBB.dragon, 6); mark2d(dim, e.location, "crack", 3); shake(dim, e.location, 0.5, 0.6);
    sound(dim, "mob.enderdragon.growl", e.location, 1.5, 0.7);
    later(10, () => {
      if (!e.isValid || !alive(t)) return;
      const c = aim(t), start = V.add(V.up(e.location, 9), V.mul(flatDir(e.location, t.location), -2));
      every(2, 6, (i) => { if (e.isValid) fx(dim, "orb_solid", V.add(start, { x: Math.sin(i) * 1.5, y: Math.cos(i) * 0.8, z: Math.cos(i * 1.3) }), RBB.dragon, 1.4, 0.5); });
      projectile(e, start, V.norm(V.sub(c, start)), { speed: 1.2, maxDist: 50, radius: 2.4, size: 3, color: RBB.dragon, trail: true, target: t,
        explode: { radius: 6, dmg: 95 * powerOf(e) / 100, color: RBB.dragon, knock: 3, carve: 2 } });
      setPose(e, POSE.HURL_ONE);
    });
    later(28, () => { if (e.isValid) setPose(e, 0); });
  } });
// Aizen (final form): Ultrafragor - six eyes on his wings open and a ring of dark blasts closes round the foe.
AIZEN.abilities.push({ id: "ultrafragor", label: "Ultrafragor", cd: 520, cost: 280, min: 0, max: 16, weight: 5, cond: RB(2),
  run(e, s, t) {
    busy(s, 24); setPose(e, POSE.POWERUP); announce(e, "§5§l(the six eyes on his wings open) §7— Ultrafragor");
    const dim = e.dimension;
    if (!alive(t)) return;
    const c = t.location;
    every(2, 8, (i) => {
      if (!e.isValid) return false;
      for (let k = 0; k < 6; k++) {
        const a = k * Math.PI / 3 + i * 0.2, r = 4 - i * 0.45;
        fx(dim, "orb_solid", V.add(c, { x: Math.cos(a) * r, y: 1.2, z: Math.sin(a) * r }), RBB.ultra, 0.9, 0.3);
      }
    });
    later(17, () => {
      if (!e.isValid) return;
      burst2d(dim, V.up(c, 1), RBB.ultra, 3.4, FX2D_SKIN.dark); ring2d(dim, c, C.purple, 5);
      hitArea(e, V.up(c, 1), 3.2, 60 * powerOf(e) / 100, new Set(), { knock: 2.4, lift: 0.6 });
    });
    later(22, () => { if (e.isValid) setPose(e, 0); });
  } });
// Byakuya: Bakudo #61 Rikujokoro - six rods of light slam into the foe's middle and hold it.
BYAKUYA.abilities.push({ id: "rikujo", label: "Bakudo #61: Rikujokoro", cd: 320, cost: 110, min: 0, max: 24, weight: 4,
  run(e, s, t) {
    busy(s, 12); face(e, aim(t)); setPose(e, POSE.FINGER); announce(e, "§f§lBakudo #61: Rikujokoro.");
    later(4, () => {
      if (!alive(t) || !e.isValid) return;
      const c = V.up(t.location, 1.1), dim = t.dimension;
      for (let k = 0; k < 6; k++) {
        const a = k * Math.PI / 3;
        rbaShaft(e, V.add(c, { x: Math.cos(a) * 2.4, y: 0, z: Math.sin(a) * 2.4 }), c, { color: C.white, skin: FX2D_SKIN.white, width: 0.35, hold: 30 });
      }
      deal(e, t, 8 * powerOf(e) / 100); bindTarget(t, 36);
      burst2d(dim, c, C.white, 1.6, FX2D_SKIN.white); sound(dim, "random.anvil_land", c, 0.6, 1.8);
    });
    later(12, () => { if (e.isValid) setPose(e, 0); });
  } });
// Byakuya: Hado #33 Sokatsui (he burned Zommari's legs with it).
BYAKUYA.abilities.push(SIG.beam("sokatsui", "Hado #33: Sokatsui", { say: "§b§lHado #33: Sokatsui.", color: RVC.sokatsui, width: 1.8, dmg: 40, charge: 8, cd: 300, cost: 150, weight: 3, pose: 4 }));
// Byakuya (Bankai): Senkei Ogi, Ikka Senjinka - the blades close in from every side as one sphere.
BYAKUYA.abilities.push({ id: "senjinka", label: "Senkei: Ikka Senjinka", cd: 480, cost: 220, min: 0, max: 22, weight: 5, cond: RB(1),
  run(e, s, t) {
    busy(s, 22); setPose(e, POSE.PRAYER); announce(e, "§d§lIkka Senjinka. §7— a thousand blades from every side");
    if (!alive(t)) return;
    bindTarget(t, 16);
    const dim = t.dimension;
    every(2, 8, (i) => { if (alive(t)) sphereFx(dim, aim(t), 3.2 - i * 0.35, C.petal, 26, 0.3, "orb", 0.3); });
    later(16, () => {
      if (!alive(t) || !e.isValid) return;
      const c = aim(t);
      deal(e, t, 48 * powerOf(e) / 100);
      burst2d(dim, c, C.petal, 3, FX2D_SKIN.pink); later(2, () => burst2d(dim, c, C.white, 2, FX2D_SKIN.white));
      for (let k = 0; k < 4; k++) { const v = slashVfx(dim, c, V.norm(V.sub(c, aim(e))), C.petal, 1.2, swordRoll(k), FX2D_SKIN.pink); later(4, () => killVfx(v)); }
      sound(dim, "random.glass", c, 1, 1.4);
    });
    later(20, () => { if (e.isValid) setPose(e, 0); });
  } });
// Kenpachi: his two-handed cut is Ryodan (it split Nnoitra's Hierro). He caught Nnoitra's Cero with a bare hand.
rvSet(KENPACHI, "ryote", { label: "Ryodan: Two-Handed Bisection" });
KENPACHI.abilities.push({ id: "barehand", label: "Bare-Handed Deflection", cd: 300, cost: 80, min: 0, max: 40, weight: 4,
  run(e, s) {
    busy(s, 8); setPose(e, POSE.BLOCK); announce(e, "§e§l(he swats the blast aside with his bare hand)");
    rbGuard(e, s, 40, 0.25, RJ2.reiatsu);
    later(10, () => { if (e.isValid) setPose(e, 0); });
  } });
// Kenpachi (Shikai): Nozarashi's cut that split Gremmy's meteor - one swing, a cleft through everything in front.
KENPACHI.abilities.push({ id: "meteorsplit", label: "Nozarashi: Meteor Splitter", cd: 520, cost: 240, min: 0, max: 30, weight: 4, cond: RB(1, 2),
  run(e, s, t) {
    busy(s, 22); setPose(e, POSE.WINDUP); announce(e, "§e§lDrink, Nozarashi! §7— one swing splits the sky");
    const dim = e.dimension;
    every(2, 5, (i) => { if (e.isValid) fx(dim, "aura", e.location, RJ2.reiatsu, 1.8 + i * 0.3, 0.6, { count: 16, speed: 3 }); });
    later(10, () => {
      if (!e.isValid) return;
      setPose(e, POSE.BIG_SLASH);
      flyingSlash(e, t, { color: RJ2.reiatsu, dmg: 55 * powerOf(e) / 100, range: 30, roll: 90, carve: true, size: 4.2 });
      shake(dim, e.location, 0.6, 0.5); sound(dim, "random.explode", e.location, 1, 0.6);
    });
    later(20, () => { if (e.isValid) setPose(e, 0); });
  } });
// Kenpachi (Bankai): the berserker - blows so strong his own body tears (Power Overload), red reiatsu everywhere.
KENPACHI.abilities.push(((b) => ({ ...b, run(e, s, t) {
  b.run(e, s, t);
  const h = health(e); if (h) h.setCurrentValue(Math.max(1, h.currentValue - h.effectiveMax * 0.03));  // his arms tear from the strain
  every(4, 6, () => { if (e.isValid) fx(e.dimension, "aura", e.location, C.blood, 1.8, 0.6, { count: 14, speed: 3 }); });
} }))(SIG.rush("berserker", "Bankai: Berserker Rampage", { say: "§4§lRAAAAGH! §7— the Bankai's power tears his own arms", color: C.blood, hits: 5, dmg: 10, finisher: 34, cd: 320, cost: 180, weight: 5, cond: RB(2), poses: [POSE.CLEAVE, POSE.LEAP_CLEAVE, POSE.CLEAVE, POSE.SWEEP, POSE.BIG_SLASH] })));
// Ulquiorra: Bala - hardened reiatsu fired from the fist like bullets (red, as the manga draws his).
ULQUIORRA.abilities.push(SIG.ball("bala", "Bala", { say: "§a§l...", color: RBB.bala, count: 3, size: 0.6, dmg: 9, spread: 1.5, speed: 3.2, cd: 140, cost: 60, charge: 2, pose: 5, weight: 4 }));
// Ulquiorra (Segunda Etapa): Latigo - the long thin tail used as a whip.
ULQUIORRA.abilities.push({ id: "latigo", label: "Latigo", cd: 200, cost: 90, min: 0, max: 9, weight: 5, cond: RB(2),
  run(e, s, t) {
    busy(s, 14); setPose(e, POSE.TAIL); announce(e, "§2§l...");
    every(4, 3, (i) => { if (e.isValid && alive(t)) { setPose(e, i % 2 ? POSE.SWEEP : POSE.TAIL); whipLash(e, t, C.black, 9 * powerOf(e) / 100, { bend: 2.4 }); if (i === 2) launch(e, t, 1.3); } });
    later(14, () => { if (e.isValid) setPose(e, 0); });
  } });

// ---------------- Demon Slayer
// Tanjiro: the Water forms he used that were missing (Sixth: Whirlpool vs the Swamp Demon; Ninth: Splashing Water
// Flow, Turbulent in the Tsuzumi Mansion), and the Hinokami Kagura forms (Raging Sun, Flame Dance, Fake Rainbow vs Gyutaro;
// Solar Heat Haze and Beneficent Radiance vs Muzan).
TANJIRO.abilities.push(SIG.wave("whirlpool", "Sixth Form: Whirlpool", { say: "§b§lWater Breathing, Sixth Form: Whirlpool!", color: C.kameBlue, radius: 4.5, dmg: 16, cd: 220, cost: 90, pose: 24, cond: RB(0), weight: 3 }));
TANJIRO.abilities.push(SIG.rush("splashing", "Ninth Form: Splashing Water Flow, Turbulent", { say: "§b§lNinth Form: Splashing Water Flow, Turbulent!", color: C.kameBlue, hits: 4, dmg: 5, finisher: 12, cd: 220, cost: 100, cond: RB(0), weight: 3, poses: [POSE.CUT, POSE.RISING, POSE.SWEEP, POSE.CUT] }));
TANJIRO.abilities.push(breath("ragingsun", "Raging Sun", C.fire, { say: "§6§lHinokami Kagura: Raging Sun!", hits: 2, dmg: 10, finisher: 12, cond: RB(1, 2), weight: 3, poses: [POSE.SWEEP, POSE.SWEEP] }));
TANJIRO.abilities.push(breath("flamedance", "Flame Dance", C.fire, { say: "§6§lHinokami Kagura: Flame Dance!", hits: 2, dmg: 11, finisher: 13, cond: RB(1, 2), weight: 3, poses: [POSE.CLEAVE, POSE.SWEEP] }));
TANJIRO.abilities.push(SIG.rush("fakerainbow", "Fake Rainbow", { say: "§6§lHinokami Kagura: Fake Rainbow! §7— his afterimages everywhere", color: C.fire, hits: 4, dmg: 5, finisher: 12, cd: 220, cost: 100, cond: RB(1, 2), weight: 3, poses: [POSE.CUT, POSE.RISING, POSE.SWEEP, POSE.THRUST] }));
TANJIRO.abilities.push(breath("heathaze", "Solar Heat Haze", C.fire, { say: "§6§lHinokami Kagura: Solar Heat Haze! §7— the cut in the haze", hits: 1, dmg: 24, behind: true, cond: RB(2), weight: 3, poses: [POSE.SWEEP] }));
TANJIRO.abilities.push(breath("radiance", "Beneficent Radiance", C.fire, { say: "§6§lHinokami Kagura: Beneficent Radiance!", hits: 1, dmg: 26, launch: 1.3, cond: RB(2), weight: 3, poses: [POSE.VSPIN] }));
// Giyu: Third Form: Flowing Dance (against Akaza).
GIYU.abilities.push(breath("flowingdance", "Third Form: Flowing Dance", N22.water, { say: "§9§lWater Breathing, Third Form: Flowing Dance", hits: 3, dmg: 7, finisher: 12, weight: 4, poses: [POSE.SWEEP, POSE.CUT, POSE.RISING] }));
// Shinobu: Dance of the Horsefly: Enticing Slash (the Infinity Castle film, vs Doma) - a thrust off a wall, then a
// buzzing cloud of purple poison smoke full of flickering yellow cuts.
SHINOBU.abilities.push({ id: "horsefly", label: "Dance of the Horsefly: Enticing Slash", cd: 240, cost: 100, min: 0, max: 14, weight: 4,
  run(e, s, t) {
    busy(s, 18); announce(e, "§5§lInsect Breathing, Dance of the Horsefly: Enticing Slash");
    if (!alive(t) || !teleportNear(e, t, false, 1.4)) return;
    face(e, aim(t)); setPose(e, POSE.THRUST);
    deal(e, t, 10 * powerOf(e) / 100);
    const dim = t.dimension;
    smoke(dim, t.location, RBB.horsefly, 1.4, 1.2, 24 * fxLevel(), 0.7, 1.4, 0.8);
    every(2, 5, (i) => {
      if (!alive(t)) return false;
      const c = V.add(aim(t), { x: (Math.random() - 0.5) * 1.6, y: (Math.random() - 0.5) * 1.2, z: (Math.random() - 0.5) * 1.6 });
      const v = slashVfx(dim, c, w2CutDir(e, c), RBB.hfcut, 0.9, swordRoll(i)); later(3, () => killVfx(v));  // W2: along the thrust
      deal(e, t, 3 * powerOf(e) / 100, true);
    });
    later(16, () => { if (e.isValid) setPose(e, 0); });
  } });
// Sanemi: the two Wind forms still missing (Fourth: Rising Dust Storm; Fifth: Cold Mountain Wind) and his marechi blood,
// so rare it makes demons reel as if drunk.
SANEMI.abilities.push({ id: "risingdust", label: "Fourth Form: Rising Dust Storm", cd: 220, cost: 100, min: 0, max: 6, weight: 4,
  run(e, s, t) {
    busy(s, 14); setPose(e, POSE.RISING); announce(e, "§a§lWind Breathing, Fourth Form: Rising Dust Storm!");
    const dim = e.dimension;
    ring2d(dim, e.location, N22.wind, 4.5);
    every(2, 4, (i) => { if (e.isValid) { const v = slashVfx(dim, V.up(e.location, 1 + i * 0.6), w2Tilt(e, t, -85), N22.wind, 2.2, swordRoll(i), FX2D_SKIN.wind); later(3, () => killVfx(v)); } });
    hitArea(e, V.up(e.location, 1), 4.5, 18 * powerOf(e) / 100, new Set(), { knock: 0.6, lift: 1.2 });
    later(12, () => { if (e.isValid) setPose(e, 0); });
  } });
SANEMI.abilities.push(SIG.slash("coldmountain", "Fifth Form: Cold Mountain Wind", { say: "§a§lFifth Form: Cold Mountain Wind!", color: N22.wind, count: 2, dmg: 10, size: 2.2, roll: 20, cd: 200, poses: [POSE.SWEEP, POSE.SWEEP], weight: 4 }));
SANEMI.abilities.push({ id: "marechi", label: "Marechi Blood", cd: 600, cost: 60, min: 0, max: 10, weight: 6,
  cond: (e, s, c) => RB_DEMONS.has(c.targetType),
  run(e, s, t) {
    busy(s, 10); setPose(e, POSE.POWERUP); announce(e, "§c§lSmell it, demon. §7— marechi: his blood makes demons drunk");
    const dim = e.dimension;
    const h = health(e); if (h) h.setCurrentValue(Math.max(1, h.currentValue - h.effectiveMax * 0.02));  // he cuts his own arm
    burst2d(dim, V.up(e.location, 1.2), RBB.marechi, 1.6, FX2D_SKIN.blood); mark2d(dim, e.location, "splat", 1.4);
    let list = []; try { list = dim.getEntities({ location: e.location, maxDistance: 10 }); } catch (err) { /* ignore */ }
    for (const x of list) if (canHit(e, teamOf(e), x) && RB_DEMONS.has(x.typeId)) { stunFor(x, 34); slow(x, 50, 2); fx(dim, "aura", x.location, RBB.marechi, 1, 0.8, { count: 12, speed: 1 }); }
    later(10, () => { if (e.isValid) setPose(e, 0); });
  } });
// Kokushibo: Ninth Form: Waning Moonswaths - curtains of moon blades falling down onto the foe.
KOKUSHIBO.abilities.push(moonCuts("waning", "Ninth Form: Waning Moonswaths", { say: "§5§lNinth Form: Waning Moonswaths", yaws: [-0.2, -0.07, 0.07, 0.2], rolls: [80, 95, 85, 100], gap: 2, dmg: 9, poses: [POSE.KK_SWEEP, POSE.KK_SWEEP_BACK], cd: 240, cost: 120 }));
// Akaza: the Destructive Death moves from the Infinity Castle that were missing.
AKAZA.abilities.push(SIG.strike("crownsplitter", "Leg Type: Crown Splitter", { say: "§d§lDestructive Death, Leg Type: Crown Splitter!", color: C.kameBlue, hits: 1, dmg: 22, launch: 1.4, cd: 170, cost: 80, poses: [10], weight: 4 }));
AKAZA.abilities.push(SIG.strike("flyingplanet", "Leg Type: Flying Planet Thousand Wheels", { say: "§d§lLeg Type: Flying Planet Thousand Wheels!", color: C.kameBlue, blast: true, hits: 2, dmg: 9, finisher: 18, launch: 2, cd: 200, cost: 100, poses: [8, 12], weight: 4 }));
AKAZA.abilities.push(SIG.rush("demoncore", "Eight-Layered Demon Core", { say: "§d§lEight-Layered Demon Core!", color: C.kameBlue, hits: 8, dmg: 4, finisher: 16, cd: 240, cost: 120, poses: [5, 6, 5, 6, 5, 6, 5, POSE.HAYMAKER], weight: 4 }));
AKAZA.abilities.push({ id: "flashingwillow", label: "Crushing Type: Ten Thousand Leaves Flashing Willow", cd: 280, cost: 130, min: 0, max: 8, weight: 4,
  run(e, s, t) {
    busy(s, 16); announce(e, "§d§lCrushing Type: Ten Thousand Leaves Flashing Willow!");
    if (!alive(t) || !teleportNear(e, t, false, 1.6)) return;
    setPose(e, POSE.WINDUP);
    later(4, () => {
      if (!e.isValid) return;
      setPose(e, POSE.GROUND);
      const c = alive(t) ? t.location : e.location, dim = e.dimension;
      burst2d(dim, V.up(c, 0.5), C.kameBlue, 2.8); ring2d(dim, c, C.kameBlue, 6); mark2d(dim, c, "crater", 2.6); shake(dim, c, 0.6, 0.5);
      hitArea(e, V.up(c, 1), 4.5, 30 * powerOf(e) / 100, new Set(), { knock: 2, lift: 0.9 });
      sound(dim, "random.explode", c, 1, 0.8);
    });
    later(14, () => { if (e.isValid) setPose(e, 0); });
  } });
// Muzan: "Indiscriminate Predator" is a game name; in the story his flesh simply devours people (the mouths that open
// all over his body). The eight thigh whips came out in the final battle.
rvSet(MUZAN, "predator", { label: "Devouring Flesh" });
MUZAN.abilities.push({ id: "thighwhips", label: "Eight Thigh Whips", cd: 220, cost: 120, min: 0, max: 16, weight: 5, cond: RB(1),
  run(e, s, t) {
    busy(s, 20); setPose(e, 27); announce(e, "§4§l(eight more whips tear out of his thighs)");
    every(2, 8, (i) => { if (e.isValid && alive(t)) whipLash(e, t, i % 2 ? C.blood : { red: 0.95, green: 0.9, blue: 0.9 }, 5 * powerOf(e) / 100, { bend: 2.6 }); });
    later(18, () => { if (e.isValid) setPose(e, 0); });
  } });

// ---------------- My Hero Academia
// Deku (every quirk): Float (the seventh user's), Gearshift (the second user's) and Danger Sense (the fourth user's).
DEKU.abilities.push({ id: "float", label: "Float: Smash from the Sky", cd: 260, cost: 120, min: 0, max: 24, weight: 4, cond: RB(2),
  run(e, s, t) {
    busy(s, 22); announce(e, "§a§lFloat! §7— he hangs in the air, then drops a Smash");
    try { e.applyKnockback({ x: 0, z: 0 }, 1.1); } catch (err) { /* ignore */ }
    every(2, 5, () => { if (e.isValid) fx(e.dimension, "aura", e.location, C.ofa, 1, 0.5, { count: 8, speed: 1 }); });
    later(10, () => {
      if (!e.isValid || !alive(t)) return;
      teleportNear(e, t, false, 1.4); face(e, aim(t)); setPose(e, 10);
      deal(e, t, 30 * powerOf(e) / 100);
      try { t.applyKnockback({ x: 0, z: 0 }, lowLift(-1.6)); } catch (err) { /* ignore */ }
      const dim = t.dimension; burst2d(dim, aim(t), C.ofa, 2.4, FX2D_SKIN.ofa); ring2d(dim, t.location, C.ofa, 3.5); mark2d(dim, t.location, "crack", 1.8);
    });
    later(20, () => { if (e.isValid) setPose(e, 0); });
  } });
DEKU.abilities.push(SIG.rush("gearshift", "Gearshift", { say: "§a§lGearshift! §7— top gear, everything else slowed", color: C.ofa, hits: 6, dmg: 6, finisher: 24, cd: 260, cost: 130, cond: RB(2), weight: 4, poses: [5, 7, 8, 6, 12, 10] }));
DEKU.abilities.push({ id: "dangersense", label: "Danger Sense", cd: 420, cost: 90, min: 0, max: 12, weight: 4, cond: RB(2),
  run(e, s) {
    busy(s, 8); setPose(e, POSE.BLOCK); announce(e, "§a§l(Danger Sense tingles) §7— he reads the blow before it comes");
    s.calmUntil = now() + 60;
    every(6, 10, () => { if (e.isValid) ring(e.dimension, V.up(e.location, 1.9), 0.6, C.ofa, 8, 0.2); });
    later(8, () => { if (e.isValid) setPose(e, 0); });
  } });
// Bakugo: AP Shot: Auto-Cannon - the AP Shot fired over and over while he spins.
BAKUGO.abilities.push(SIG.ball("autocannon", "AP Shot: Auto-Cannon", { say: "§e§lAP Shot: AUTO-CANNON!", color: C.kiYellow, count: 6, size: 0.45, dmg: 7, spread: 1.6, speed: 3, cd: 240, cost: 110, charge: 4, pose: 4, weight: 4 }));
// All Might: the bridge-suplex that buried the USJ Nomu in the ground (his "Back Drop").
ALLMIGHT.abilities.push({ id: "backdrop", label: "Back Drop", cd: 260, cost: 120, min: 0, max: 8, weight: 4,
  run(e, s, t) {
    busy(s, 18); announce(e, "§9§lBACK DROP!");
    if (!alive(t) || !teleportNear(e, t, true, 1.1)) return;
    setPose(e, 24); bindTarget(t, 12);
    later(8, () => {
      if (!e.isValid || !alive(t)) return;
      try { t.tryTeleport(V.add(e.location, V.mul(e.getViewDirection(), -1.2)), { checkForBlocks: true }); } catch (err) { /* ignore */ }
      const c = t.location, dim = t.dimension;
      deal(e, t, 40 * powerOf(e) / 100);
      burst2d(dim, V.up(c, 0.4), C.white, 2.6); ring2d(dim, c, C.white, 5); mark2d(dim, c, "crater", 2.4); shake(dim, c, 0.6, 0.5);
      sound(dim, "random.explode", c, 1, 0.7);
    });
    later(16, () => { if (e.isValid) setPose(e, 0); });
  } });
// Endeavor: Vanishing Fist - he blasts himself off behind the foe faster than it can turn, flame fist first.
ENDEAVOR.abilities.push({ id: "vanishing", label: "Vanishing Fist", cd: 220, cost: 110, min: 0, max: 20, weight: 4,
  run(e, s, t) {
    busy(s, 14); announce(e, "§6§lVanishing Fist!");
    const dim = e.dimension;
    burst2d(dim, e.location, C.fire, 1.8); fx(dim, "aura", e.location, C.fire, 1.4, 0.5, { count: 16, speed: 3 });
    later(3, () => {
      if (!e.isValid || !alive(t) || !teleportNear(e, t, true, 1.4)) return;
      afterimage(e); face(e, aim(t)); setPose(e, POSE.HAYMAKER);
      deal(e, t, 34 * powerOf(e) / 100); burst2d(t.dimension, aim(t), C.fire, 2.4, FX2D_SKIN.fire); launch(e, t, 1.3);
    });
    later(12, () => { if (e.isValid) setPose(e, 0); });
  } });

// ---------------- Hunter x Hunter
// Hisoka: Texture Surprise - Thin Paper on his skin: the wound the foe aimed at was never there; he strikes from beside it.
HISOKA.abilities.push({ id: "texture", label: "Texture Surprise", cd: 300, cost: 90, min: 0, max: 14, weight: 4,
  run(e, s, t) {
    busy(s, 14); setPose(e, POSE.FLICK_R); announce(e, "§d§lTexture Surprise ♠ §7— it was only painted on");
    rbGuard(e, s, 16, 0.2, C.nika);
    afterimage(e); afterimage(e);
    later(6, () => {
      if (!e.isValid || !alive(t) || !teleportNear(e, t, true, 1.3)) return;
      face(e, aim(t)); setPose(e, 19);
      const c = aim(t), v = slashVfx(t.dimension, c, V.norm(V.sub(c, V.up(e.location, 1.2))), C.white, 1.3, 30, FX2D_SKIN.white); later(4, () => killVfx(v));
      deal(e, t, 20 * powerOf(e) / 100); stunFor(t, 10);
    });
    later(14, () => { if (e.isValid) setPose(e, 0); });
  } });
// Kurapika (Emperor Time): Steal Chain - the chain that takes what the foe has; here it drains their aura into him.
KURAPIKA.abilities.push({ id: "stealchain", label: "Steal Chain", cd: 380, cost: 120, min: 0, max: 22, weight: 4, cond: RB(1),
  run(e, s, t) {
    busy(s, 14); face(e, aim(t)); setPose(e, 4); announce(e, "§c§lSteal Chain.");
    later(4, () => {
      if (!alive(t) || !e.isValid) return;
      const { pos } = handPos(e, t), b = aim(t);
      for (let k = 1; k <= 10; k++) fx(e.dimension, "orb_solid", V.add(pos, V.mul(V.sub(b, pos), k / 10)), C.silver, 0.24, 0.7);
      deal(e, t, 14 * powerOf(e) / 100);
      if (isFighter(t)) { const ts = state(t), took = Math.min(ts.energy ?? 0, 260); ts.energy -= took; s.energy = (s.energy ?? 0) + took * 0.6; }
      implode(t.dimension, b, C.red, 1.6, 14); sound(t.dimension, "random.chestclosed", b, 1, 1.2);
    });
    later(14, () => { if (e.isValid) setPose(e, 0); });
  } });
// Netero: the Poor Man's Rose - at the very end he stops his own heart and the miniature rose inside him detonates.
// It leaves him at death's door (as in the manga) and its poison keeps eating at the foe.
NETERO.abilities.push({ id: "poorrose", label: "Poor Man's Rose", cd: 99999, cost: 0, min: 0, max: 18, weight: 12, cond: (e, s, c) => c.hp < 0.15,
  run(e, s, t) {
    busy(s, 40); setPose(e, POSE.PRAYER); announce(e, "§f§lYou really are... ignorant of the depths of human malice. §7— the Poor Man's Rose");
    const dim = e.dimension;
    sound(dim, "random.fuse", e.location, 1.5, 0.6);
    every(3, 6, (i) => { if (e.isValid) fx(dim, "aura", e.location, RBB.rose, 1.4 + i * 0.2, 0.5, { count: 14, speed: 2 }); });
    later(20, () => {
      if (!e.isValid) return;
      const c = V.up(e.location, 1);
      fx(dim, "flash", c, C.white, 10, 0.5);
      burst2d(dim, c, C.white, 6, FX2D_SKIN.white); later(2, () => burst2d(dim, c, C.fire, 7, FX2D_SKIN.fire));
      ring2d(dim, e.location, RBB.rose, 12); mark2d(dim, e.location, "crater", 4.5); shake(dim, c, 1.0, 1.0);
      sound(dim, "random.explode", c, 3, 0.5);
      explosion(e, c, { radius: 10, dmg: 120 * powerOf(e) / 100, color: RBB.rose, knock: 3.4, carve: 3 });
      for (const at of [4, 8]) later(at, () => {  // the blast keeps rolling outward (the mushroom cloud)
        if (!e.isValid) return;
        ring2d(dim, c, C.fire, 8 + at); hitArea(e, c, 11, 70 * powerOf(e) / 100, new Set(), { knock: 1.6, lift: 0.4 });
      });
      if (alive(t)) every(20, 10, () => { if (!alive(t)) return false; deal(e, t, 4 * powerOf(e) / 100, true); fx(t.dimension, "aura", t.location, C.purple, 0.8, 0.5, { count: 6, speed: 0.5 }); });
      const h = health(e); if (h) h.setCurrentValue(1);
      s.energy = 0;
      later(16, () => { if (e.isValid) setPose(e, 0); });
    });
  } });

// ---------------- Chainsaw Man
// Makima: her contract - every wound she takes goes to a citizen of Japan instead; she simply gets back up.
MAKIMA.abilities.push({ ...regenAbility("Contract: Japanese People's Lives", "§6§l(her wounds close) §7— the damage went to someone in Japan", 0.12, null, 700), weight: 6 });

// ---------------- Solo Leveling
// Jinwoo: Stealth (the Assassin's skill from the job change) - he disappears and the dagger comes out of nowhere.
JINWOO.abilities.push({ id: "stealth", label: "Stealth", cd: 280, cost: 100, min: 0, max: 20, weight: 4,
  run(e, s, t) {
    busy(s, 16); announce(e, "§5§l(he vanishes) §7— Stealth");
    const dim = e.dimension;
    fx(dim, "aura", e.location, RBB.stealth, 1.2, 0.5, { count: 20, speed: 1.5 });
    rbGuard(e, s, 12, 0.05, RBB.stealth);
    try { e.addEffect("invisibility", 12, { showParticles: false }); } catch (err) { /* ignore */ }
    later(10, () => {
      if (!e.isValid || !alive(t) || !teleportNear(e, t, true, 1.3)) return;
      face(e, aim(t)); setPose(e, POSE.JW_X);
      const c = aim(t), v = slashVfx(t.dimension, c, V.norm(V.sub(c, V.up(e.location, 1.2))), V21.shadow, 1.6, 45); later(5, () => killVfx(v));
      deal(e, t, 36 * powerOf(e) / 100); burst2d(t.dimension, c, V21.shadow, 2);
    });
    later(16, () => { if (e.isValid) setPose(e, 0); });
  } });
// Aki: Gun Fiend (Chainsaw Man ch. 77-79). After Aki dies the Gun Devil takes his body: barrels burst from his
// skull, mouth and right hand. A third form at the end of his bar; the contracts and the katana stay with the living Aki.
AKI.forms.push({ label: "Gun Fiend", power: 80, aura: RBB.gun });
AKI.thresholds = [0.5, 0.2];
AKI.formSound = [null, "mob.evocation_illager.prepare_attack", "mob.wither.spawn"];
for (const a of AKI.abilities) if (["fox", "curse", "katana"].includes(a.id)) a.cond = RB(0, 1);
AKI.abilities.push({ id: "gunbarrage", label: "Gun Fiend: Barrel Barrage", cd: 160, cost: 70, min: 3, max: 34, weight: 8, cond: RB(2),
  run(e, s, t) {  // every barrel in his skull fires at once, over and over
    busy(s, 22); face(e, aim(t)); setPose(e, POSE.FINGER); announce(e, "§7§lBANG BANG BANG BANG");
    every(2, 10, (i) => {
      if (!e.isValid || !alive(t)) return false;
      face(e, aim(t));
      const head = V.up(e.location, 2.1);
      const dir = V.norm(V.add(V.sub(aim(t), head), { x: (Math.random() - 0.5) * 1.2, y: (Math.random() - 0.5) * 0.6, z: (Math.random() - 0.5) * 1.2 }));
      projectile(e, head, dir, { speed: 3.4, maxDist: 36, radius: 0.7, size: 0.2, color: RBB.gun, target: t, explode: { radius: 1.0, dmg: 5 * powerOf(e) / 100, color: RBB.gun, knock: 0.2 } });
      fx(e.dimension, "flash", head, RBB.gun, 0.9, 0.1);
      if (i % 2 === 0) sound(e.dimension, "random.explode", head, 0.5, 1.8);
    });
    later(22, () => { if (e.isValid) setPose(e, 0); });
  } });
AKI.abilities.push({ id: "gunstorm", label: "Gun Fiend: Bullet Storm", cd: 420, cost: 160, min: 0, max: 14, weight: 5, cond: RB(2),
  run(e, s, t) {  // he sprays the whole street: shots in every direction, the ground torn up around him
    busy(s, 26); setPose(e, POSE.FINGER); announce(e, "§7§l(the barrels turn on everything around him)");
    every(4, 5, (i) => {
      if (!e.isValid) return false;
      const head = V.up(e.location, 2.1);
      for (let k = 0; k < 8; k++) {
        const a = (k / 8 + i * 0.07) * Math.PI * 2;
        projectile(e, head, V.norm({ x: Math.cos(a), y: -0.12, z: Math.sin(a) }), { speed: 3, maxDist: 16, radius: 0.8, size: 0.2, color: RBB.gun, explode: { radius: 1.2, dmg: 4 * powerOf(e) / 100, color: RBB.gun, knock: 0.3 } });
      }
      fx(e.dimension, "shock", e.location, RBB.gun, 4 + i, 0.3);
      sound(e.dimension, "random.explode", head, 0.7, 1.5);
      hitArea(e, e.location, 8, 7 * powerOf(e) / 100, new Set(), { knock: 0.5 });
    });
    later(26, () => { if (e.isValid) setPose(e, 0); });
  } });
AKI.abilities.push({ id: "gunarm", label: "Gun Fiend: Point-Blank Barrels", cd: 220, cost: 90, min: 0, max: 8, weight: 6, cond: RB(2),
  run(e, s, t) {  // the barrels that were his hand pressed against the target, and fired
    busy(s, 14); announce(e, "§7§lBANG.");
    if (!teleportNear(e, t, false, 1.3) || !alive(t)) return;
    face(e, aim(t)); setPose(e, POSE.THRUST);
    later(5, () => {
      if (!alive(t) || !e.isValid) return;
      deal(e, t, 30 * powerOf(e) / 100);
      explosion(e, aim(t), { radius: 2.2, dmg: 8 * powerOf(e) / 100, color: RBB.gun, knock: 1.0 });
      fx(t.dimension, "flash", aim(t), RBB.gun, 2.2, 0.2); sound(t.dimension, "random.explode", t.location, 1, 1.4);
    });
    later(12, () => { if (e.isValid) setPose(e, 0); });
  } });
// ==== AUDIT-B end ====
// ==== MOVES-C begin ====  combat feel: 2D effects that show on phones, the charged heavy strike, two-handed grips, kicks
// --- 1. The painted 2D effects (tools/fx2d.py) read only INT properties now. Every entity that shows in game (fighters,
// creatures, Mahoraga, the domains) is drawn with entity_alphatest and driven by int/bool properties; the 2D effects were
// the only things drawn with entity_alphablend AND scaled by FLOAT properties (ab:size / ab:len / ab:pitch / ab:roll),
// like the old ab:summon that never showed either. Their client files now match the proven set: alpha test, int
// properties in tenths of a block / whole degrees (ab:sz, ab:ln, ab:pt, ab:rl), a default size that draws without any
// value from the script. The script below keeps its old names: vset(v, "ab:size", 1.2) still works everywhere.
const FX2D_INT = { "ab:size": ["ab:sz", 10, 0, 400], "ab:len": ["ab:ln", 10, 0, 800], "ab:pitch": ["ab:pt", 1, -90, 90], "ab:roll": ["ab:rl", 1, -360, 360] };
function fxProp(v, k, val) {  // throws like setProperty (callers catch)
  const m = FX2D_INT[k];
  if (m) { k = m[0]; val = Math.round(clamp(Number(val) * m[1], m[2], m[3])); if (!Number.isFinite(val)) val = m[0] === "ab:sz" ? 10 : 0; }
  v.setProperty(k, val);
}
vset = function (v, k, val) { try { if (v && v.isValid) fxProp(v, k, val); } catch (e) { /* ignore */ } };  // eslint-disable-line no-func-assign
spawnVfx = function (dim, kind, loc, o) {  // eslint-disable-line no-func-assign
  try {
    const v = dim.spawnEntity(FX2D_TYPE[kind] ?? FX2D_TYPE[1], loc);
    const skin = o.skin ?? skinOf(o.color, o.slot);
    const size = clamp((o.size ?? 1) * VFX_SCALE, 0, 40);
    fxProp(v, "ab:skin", skin);
    fxProp(v, "ab:size", size);
    later(1, () => vset(v, "ab:skin", skin));  // a value set in the very tick an entity appears can be missed
    if (o.dir) orientVfx(v, loc, o.dir);
    vfxAlive.set(v.id, now() + (o.life ?? 200));
    return v;
  } catch (e) { warn("vfx", e); return undefined; }
};
orientVfx = function (v, loc, dir) {  // eslint-disable-line no-func-assign
  const yaw = (Math.atan2(-dir.x, dir.z) * 180) / Math.PI;
  const pitch = (-Math.asin(clamp(dir.y, -1, 1)) * 180) / Math.PI;
  try { v.teleport(loc, { rotation: { x: 0, y: yaw } }); fxProp(v, "ab:pitch", clamp(pitch, -90, 90)); } catch (e) { /* ignore */ }
};
fx2d = function (dim, type, loc, skin, size, life, o = {}) {  // eslint-disable-line no-func-assign
  if (vfxAlive.size >= FX2D_CAP || fxLevel() < 1 && Math.random() < 0.4) return undefined;
  try {
    const v = dim.spawnEntity(type, loc);
    fxProp(v, "ab:skin", skin);
    fxProp(v, "ab:size", clamp(size, 0, 40));
    if (o.roll !== undefined) fxProp(v, "ab:roll", clamp(o.roll, -360, 360));
    later(1, () => vset(v, "ab:skin", skin));
    if (o.dir) { try { v.teleport(loc, { rotation: { x: 0, y: (Math.atan2(-o.dir.x, o.dir.z) * 180) / Math.PI } }); } catch (e) { /* ignore */ } }
    vfxAlive.set(v.id, now() + life + 10);
    later(life, () => killVfx(v));
    return v;
  } catch (e) { warn("fx2d", e); return undefined; }
};
// In-game check of the 2D effects: /scriptevent ab:fxtest  - one of every kind 4 blocks in front of you for 10 s
// (a beam, a ball, a slash, an impact star, a shockwave ring, a ground crack), so you can see at once whether they draw.
function fxTest(p) {
  const dim = p.dimension, f = p.getViewDirection(), fwd = V.norm({ x: f.x, y: 0, z: f.z }), side = sideOf(fwd);
  const at = (a, s, up) => V.add(V.add(V.up(p.location, up), V.mul(fwd, a)), V.mul(side, s));
  const keep = (v) => { if (v) { vfxAlive.set(v.id, now() + 220); later(200, () => killVfx(v)); } };
  const beam = spawnVfx(dim, 0, at(4, -3, 1.4), { skin: FX2D_SKIN.kame, size: 1, dir: fwd, life: 220 }); vset(beam, "ab:len", 6); keep(beam);
  keep(spawnVfx(dim, 1, at(5, -1, 1.6), { skin: FX2D_SKIN.purple, size: 1.4, life: 220 }));
  const sl = spawnVfx(dim, 2, at(5, 1, 1.4), { skin: FX2D_SKIN.water, size: 1.4, dir: fwd, life: 220 }); vset(sl, "ab:roll", 30); keep(sl);
  keep(fx2d(dim, "ab:fx2d_mark", at(4, 3, 0.02), MARK.crater, 2.5, 200, { roll: 0 }));
  every(10, 20, () => { if (p.isValid) { burst2d(dim, at(5, 3, 1.5), C.gold, 1.6); ring2d(dim, at(5, 0, 0), C.kameBlue, 3); } });
  try { p.sendMessage("§e2D effects test: §fa beam (left), a purple ball, a blue slash, a gold impact star, a blue ring and a crater for 10 s."); } catch (e) { /* ignore */ }
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  try {
    if (ev.id !== "ab:fxtest") return;
    const p = ev.sourceEntity && ev.sourceEntity.typeId === "minecraft:player" ? ev.sourceEntity : world.getPlayers()[0];
    if (p) fxTest(p);
  } catch (err) { warn("fxtest", err); }
});
// --- 2-4. The charged heavy strike, two-handed weapon grips and kicks (tools/moves_c.py: ab:pose 200..212 and their
// own client controller controller.animation.ab.moves_c; the two-handed wielders also get a guard with both hands on
// the hilt). Every fighter is one of: a puncher, a one-handed weapon user (the free hand may punch where that fits
// the character), a dual wielder, or a two-handed weapon wielder (never punches; may kick).
Object.assign(POSE, { HEAVY_PUNCH: 200, HEAVY_1H: 201, HEAVY_2H: 202, KICK_FRONT: 203, KICK_SIDE: 204, KICK_FRONT_2H: 205,
  KICK_SIDE_2H: 206, CUT_2H: 207, RISING_2H: 208, SWEEP_2H: 209, THRUST_2H: 210, CLEAVE_2H: 211, RUSH_2H: 212 });
const MC_TWO = new Set(["ab:tanjiro", "ab:rengoku", "ab:yoriichi", "ab:yuta", "ab:kaido", "ab:gyomei", "ab:power"]);
// one weapon in the right hand; the value says whether a punch with the free left hand fits the character
const MC_ONE = { "ab:sasuke": true, "ab:sasuke_war": true, "ab:sasuke_adult": true, "ab:ichigo": true, "ab:toji": true, "ab:kenpachi": true,
  "ab:whitebeard": true, "ab:sanemi": true, "ab:aizen": false, "ab:byakuya": false, "ab:giyu": false, "ab:shinobu": false, "ab:mitsuri": false,
  "ab:muichiro": false, "ab:obanai": false, "ab:aki": false, "ab:kokushibo": false, "ab:rimuru_human": false, "ab:rimuru_demon_lord": false,
  "ab:shanks": false };  // Shanks has no left arm
const MC_DUAL = new Set(["ab:zoro", "ab:tengen", "ab:jinwoo"]);
const MC_SKIP = new Set(["ab:rimuru_slime", "ab:eren", "ab:saitama"]);  // own rigs / own move sets
const mcCat = (id) => (MC_TWO.has(id) ? "two" : id in MC_ONE ? "one" : MC_DUAL.has(id) ? "dual" : "fist");
Object.assign(MOVES, {
  kick_f: { pose: POSE.KICK_FRONT, t: 9, at: 3, dmg: 14, kb: 1.4, lift: 0.25, arc: "front" },                 // front kick
  kick_s: { pose: POSE.KICK_SIDE, t: 10, at: 3, dmg: 17, kb: 2.1, lift: 0.2, strong: true, arc: "front" },    // side kick
  heavy_p: { pose: POSE.HEAVY_PUNCH, t: 32, heavy: true, dmg: 34, kb: 3.0, lift: 0.45, arc: "punch" },         // charged punch
  heavy_1h: { pose: POSE.HEAVY_1H, t: 32, heavy: true, dmg: 36, kb: 2.6, lift: 0.3, sword: true, arc: "down" },  // charged cut
  heavy_2h: { pose: POSE.HEAVY_2H, t: 33, heavy: true, dmg: 40, kb: 2.0, lift: -0.4, sword: true, ground: true, arc: "down" },  // overhead
});
for (const k of ["KICK_FRONT", "KICK_SIDE", "KICK_FRONT_2H", "KICK_SIDE_2H", "CUT_2H", "RISING_2H", "SWEEP_2H", "THRUST_2H", "CLEAVE_2H", "RUSH_2H"]) MELEE_POSES.add(POSE[k]);
// How the shared strikes read on a two-handed wielder: every blow is the weapon in both hands (or a kick).
const MC_STYLE_TWO = { 5: POSE.CUT_2H, 6: POSE.CUT_2H, 1: POSE.CUT_2H, 19: POSE.CUT_2H, 28: POSE.CUT_2H, 11: POSE.RUSH_2H, 14: POSE.RUSH_2H, 44: POSE.RUSH_2H,
  43: POSE.RISING_2H, 9: POSE.RISING_2H, 45: POSE.SWEEP_2H, 38: POSE.THRUST_2H, 41: POSE.THRUST_2H, 13: POSE.THRUST_2H, 37: POSE.CLEAVE_2H, 10: POSE.CLEAVE_2H,
  7: POSE.KICK_FRONT_2H, 8: POSE.KICK_SIDE_2H, 12: POSE.KICK_SIDE_2H, [POSE.KICK_FRONT]: POSE.KICK_FRONT_2H, [POSE.KICK_SIDE]: POSE.KICK_SIDE_2H,
  [POSE.HEAVY_PUNCH]: POSE.HEAVY_2H, [POSE.HEAVY_1H]: POSE.HEAVY_2H };
// one-handed and dual: the sword hand never throws a punch (a left jab, or the blade, instead)
const MC_STYLE_ONE = { 5: 6, 11: 44, 14: 44, 9: 43, [POSE.HEAVY_PUNCH]: POSE.HEAVY_1H };
const MC_STYLE_DUAL = { 5: 19, 6: 28, 11: 44, 14: 44, 9: 43, [POSE.HEAVY_PUNCH]: POSE.HEAVY_1H };
for (const id of Object.keys(FIGHTERS)) {
  if (MC_SKIP.has(id) || typeof POSE_STYLE[id] === "function") continue;
  const cat = mcCat(id), own = POSE_STYLE[id] ?? {};
  if (cat === "two") POSE_STYLE[id] = id === "ab:yoriichi" ? { ...MC_STYLE_TWO, ...own } : { ...own, ...MC_STYLE_TWO, ...(id === "ab:kaido" ? { 9: POSE.CLEAVE_2H } : {}) };
  else if (cat === "one") POSE_STYLE[id] = { ...MC_STYLE_ONE, ...own };
  else if (cat === "dual") POSE_STYLE[id] = { ...MC_STYLE_DUAL, ...own };
}
// The combo strings, rewritten once every block has loaded: kicks become the new front / side kicks, the weapon users
// lose the punches that do not fit them, and each fighter gains one string that ends in its charged heavy strike.
function mcRewrite(id, list) {
  const cat = mcCat(id), punch = MC_ONE[id];
  const swap = {
    two: { jab_r: "cut_r", jab_l: "kick_f", rush: "bladerush", upper: "rising", palm: "thrust", chop: "cut_r", axe: "cleave", kick: "kick_f", kick_r: "kick_s", kiburst: "cleave", spistol: "thrust", sgatling: "bladerush", swhip: "sweep" },
    one: { jab_r: punch ? "jab_l" : "cut_r", jab_l: punch ? "jab_l" : "kick_f", rush: "bladerush", upper: "rising", palm: punch ? "palm" : "thrust", kick: "kick_f", kick_r: "kick_s" },
    dual: { jab_r: "cut_r", jab_l: "cut_l", rush: "bladerush", upper: "rising", palm: "thrust", kick: "kick_f", kick_r: "kick_s" },
    fist: { kick: "kick_f", kick_r: "kick_s" },
  }[cat];
  const out = list.map((seq) => seq.map((k) => (swap[k] && MOVES[swap[k]] ? swap[k] : k)));
  const heavy = cat === "two" ? "heavy_2h" : cat === "fist" ? "heavy_p" : "heavy_1h";
  if (!out.some((s) => s.includes(heavy))) {
    const lead = out[0].filter((k) => MOVES[k] && !MOVES[k].tp).slice(0, 2);
    out.push([...lead, cat === "fist" ? "kick_s" : "kick_f", heavy]);
  }
  return out;
}
function mcRewriteAll() {
  for (const [id, list] of Object.entries(COMBOS)) {
    if (MC_SKIP.has(id) || !FIGHTERS[id] || !Array.isArray(list) || !list.length || list.mcDone) continue;
    try { const r = mcRewrite(id, list); r.mcDone = true; COMBOS[id] = r; } catch (e) { warn("combos " + id, e); }
  }
}
system.run(mcRewriteAll);
// The charged heavy strike: the arm (or the weapon) drawn back and held about 0.8 s while power gathers on the fist
// or the blade, then one huge blow at 1.0 s. Damage scales with the fighter's current power, like every blow.
function mcHandGlow(e, kind) {
  const f = e.getViewDirection(), fwd = V.norm({ x: f.x, y: 0, z: f.z }), side = sideOf(fwd);
  if (kind === "two") return [V.add(V.up(e.location, 2.7), V.mul(fwd, -0.4)), V.add(V.up(e.location, 3.2), V.mul(fwd, -1.2))];
  if (kind === "one" || kind === "dual") return [V.add(V.add(V.up(e.location, 2.3), V.mul(side, 0.45)), V.mul(fwd, -0.3)),
    V.add(V.add(V.up(e.location, 2.7), V.mul(side, 0.6)), V.mul(fwd, -1.1))];
  return [V.add(V.add(V.up(e.location, 1.05), V.mul(side, 0.5)), V.mul(fwd, -0.45))];
}
function mcHeavy(e, t, mv, last) {
  if (!e.isValid || !alive(t)) { if (e.isValid) setPose(e, 0); return; }
  const dim = e.dimension, cat = mcCat(e.typeId), pw = powerOf(e) / 100;
  const color = HIT_COLOR[e.typeId] ?? C.white;
  face(e, aim(t)); setPose(e, mv.pose); setExpr(e, 1, 26);
  slow(e, 20, 3);
  sound(dim, "beacon.activate", e.location, 0.7, 1.7);
  every(2, 9, (i) => {  // the glow gathering on the fist / along the blade while the blow is held back
    if (!e.isValid) return false;
    if (alive(t)) face(e, aim(t));
    for (const p of mcHandGlow(e, cat)) {
      fx(dim, "aura", p, color, 0.35 + i * 0.05, 0.3, { count: Math.ceil(5 * fxLevel()), speed: 0.4 });
      fx(dim, "orb", p, i % 2 ? C.white : color, 0.25 + i * 0.03, 0.2);
    }
    if (i === 6) sound(dim, "random.anvil_use", e.location, 0.3, 1.9);
  });
  later(19, () => {  // step in so the blow reaches
    if (!e.isValid || !alive(t)) return;
    if (V.dist(e.location, t.location) > 2.4) {
      afterimage(e);
      const n = V.norm(V.sub(t.location, e.location));
      try { e.tryTeleport(V.sub(t.location, V.mul({ x: n.x, y: 0, z: n.z }, 1.6)), { checkForBlocks: true, facingLocation: aim(t) }); } catch (err) { /* ignore */ }
    }
    face(e, aim(t));
  });
  later(20, () => {
    if (!e.isValid || !alive(t)) return;
    deal(e, t, mv.dmg * pw * (last ? 1.15 : 1));
    const c = aim(t);
    impact(e, t, true, color, { ground: true });
    // the user (2.9.8): the heavy strike lands with no 2D (star, ring, cut); the blow, sound and shake stay
    shake(t.dimension, c, 0.4, 0.45);
    sound(t.dimension, "random.explode", c, 0.7, 1.3);
    const n = V.norm(V.sub(t.location, e.location));
    try { t.applyKnockback({ x: n.x * mv.kb, z: n.z * mv.kb }, lowLift(Math.max(0, mv.lift))); } catch (err) { /* ignore */ }
    if (isFighter(t)) { const ts = state(t); ts.stunUntil = Math.max(ts.stunUntil, now() + 10); }
  });
}
const _comboStepPrevC = comboStep;
comboStep = function (e, t, mv, last) {  // eslint-disable-line no-func-assign
  if (mv?.heavy) return mcHeavy(e, t, mv, last);
  return _comboStepPrevC(e, t, mv, last);
};
// ==== MOVES-C end ====
// ==== AUDIT-A begin ====
// General audit A (Dragon Ball, One Piece, Naruto, Saitama, Eren): missing canon techniques and forms. New forms are
// built in tools/audit_a.py. Abilities keep each fighter's own damage scale; nothing here changes a power ranking
// except where a new form is added on top of a kit (noted at that fighter).
const AG = G;  // the form test (named apart so tools/check_script.py reads each fighter's own block only)
const AC = { wind: { red: 0.82, green: 0.95, blue: 1 }, flame: { red: 1, green: 0.55, blue: 0.12 }, bolt: { red: 0.75, green: 0.85, blue: 1 },
  crystal: { red: 0.7, green: 0.88, blue: 1 } };
function aSet(F, id, patch) { const a = F.abilities.find((x) => x.id === id); if (a) Object.assign(a, patch); return a; }
function aDrop(F, id) { const i = F.abilities.findIndex((x) => x.id === id); if (i >= 0) F.abilities.splice(i, 1); }
function aFlat(e) { const d = e.getViewDirection(); return V.norm({ x: d.x, y: 0, z: d.z }); }
// A beam from any point (a dragon's jaws, a Titan's mouth...) to the target: the painted 2D shaft grows over `ticks`,
// hits everything along it once, and bursts where it ends.
function aBeam(e, start, t, o) {
  const dim = e.dimension, goal = alive(t) ? aim(t) : V.add(start, V.mul(aFlat(e), 20));
  const dir = V.norm(V.sub(goal, start)), len = o.length ?? 36, steps = r2BeamTicks(len, o.width, o.ticks ?? 7), hit = new Set();
  const shaft = spawnVfx(dim, 0, start, { color: o.color, skin: o.skin, size: o.width * 0.85, dir, life: 80 + steps });
  beamGrow(shaft, len, len / steps);  // R2: the client grows it along its length, the tip travelling out
  sound(dim, o.sound ?? "mob.ghast.fireball", start, 2, o.pitch ?? 0.7);
  let reach = 0;
  every(1, steps, (i) => {
    if (!e.isValid) { killVfx(shaft); return false; }
    const prev = reach; reach = len * (i + 1) / steps;
    hitSegment(e, V.add(start, V.mul(dir, prev)), V.add(start, V.mul(dir, reach)), o.width * 0.8 + 0.7, o.dmg, hit, { knock: 0.8, lift: 0.2 });
    fx(dim, "streak", V.add(start, V.mul(dir, reach)), o.color, 1.2 + o.width * 0.4, 0.3, { count: 3 * fxLevel(), speed: 6 });
    if (i === steps - 1) {
      later(o.hold ?? 8, () => fadeVfx(shaft, o.width * 0.85 * VFX_SCALE, 6));
      explosion(e, V.add(start, V.mul(dir, reach)), { radius: o.blast ?? 3, dmg: o.dmg * 0.35, color: o.color, skin: o.skin, carve: o.carve ?? 0, scorch: true });
    }
  });
}
// A flying slash from any point (wind blades from a mouth, a thrown blade...).
function aSlash(e, start, t, o) {
  const dim = e.dimension, goal = alive(t) ? aim(t) : V.add(start, V.mul(aFlat(e), 20));
  const dir = V.norm(V.sub(goal, start)), size = o.size ?? 1.6;
  const v = slashVfx(dim, start, dir, o.color, size, o.roll ?? 0, o.skin);
  flyVfx(v, start, dir, 1.6, o.range ?? 24);  // W2
  const hit = new Set();
  let p = start, d = 0;
  every(1, Math.ceil((o.range ?? 24) / 1.6), () => {
    p = V.add(p, V.mul(dir, 1.6)); d += 1.6;
    flyTo(v, p);  // W2
    const n0 = hit.size;
    hitArea(e, p, o.radius ?? 1.4, o.dmg, hit, { knock: 0.4 });
    if (hit.size > n0) burst2d(dim, p, o.color, 1 + size * 0.3, o.skin);
    if (solidAt(dim, p) || d >= (o.range ?? 24)) { fadeVfx(v, size * VFX_SCALE, 3); return false; }
  });
  later(Math.ceil((o.range ?? 24) / 1.6) + 6, () => killVfx(v));
}

// ---------------- Kaido: he becomes the Azure Dragon HIMSELF (Uo Uo no Mi, Model: Seiryu) - form 2, its own model.
// Human -> Azure Dragon -> Hybrid (Human-Beast), the Wano order: he fights as the dragon on Onigashima's roof and only
// turns to the Human-Beast form, his strongest, when pressed. The dragon is form 1, Hybrid moves to form 2; the dragon's
// power sits between the two (no change to his peak). The summoned stand-in dragon goes. Dragon-form techniques come from
// his mouth (Bolo Breath, Kaifu, Tatsumaki, the lightning roar, Kaen Daiko / Shoryu: Kaen Hakke); his club moves stay
// in the forms that hold Hassaikai. Hybrid gains Shuron Hakke (Drunken Dragon Bagua).
KAIDO.forms.splice(1, 0, { label: "Azure Dragon", power: 150, aura: C.kameBlue });
KAIDO.thresholds = [0.66, 0.36];
KAIDO.formSound = [null, "mob.enderdragon.growl", "mob.enderdragon.growl"];
aDrop(KAIDO, "dragon");
aSet(KAIDO, "bagua", { cond: AG(0) });
aSet(KAIDO, "blastbreath", { cond: AG(0, 2) });
aSet(KAIDO, "conqkaido", { cond: AG(1, 2) });
aSet(KAIDO, "raimei", { cond: AG(2) });
aSet(KAIDO, "ragnaraku", { cond: AG(2) });
// his jaws: high and in front of the coil (model: head at 39 of 16 per block, form scale 3)
function kaidoMouth(e) { return V.add(V.up(e.location, 6.6), V.mul(aFlat(e), 3.2)); }
KAIDO.abilities.push({ id: "bolobreath", label: "Bolo Breath", cd: 300, cost: 180, min: 0, max: 34, weight: 7, cond: AG(1),
  run(e, s, t) {  // fire gathers in his jaws, then a vast cone of flame (Kuri Castle, ch. 922)
    busy(s, 30); setPose(e, POSE.FIRE_BREATH); setExpr(e, 1, 30); announce(e, "§6§lBolo Breath!");
    const dim = e.dimension;
    sound(dim, "mob.enderdragon.growl", e.location, 2, 0.6);
    every(2, 7, (i) => { if (e.isValid) { const m = kaidoMouth(e); fx(dim, "orb", m, AC.flame, 0.8 + i * 0.25, 0.2); implode(dim, m, C.fire, 3, 6); } });
    later(14, () => {
      if (!e.isValid) return;
      if (alive(t)) face(e, aim(t));
      aBeam(e, kaidoMouth(e), t, { color: C.fire, skin: FX2D_SKIN.fire, width: 3.2, length: 38, dmg: 66 * powerOf(e) / 100, blast: 5, carve: 2, ticks: 8 });
      later(4, () => { if (e.isValid) aBeam(e, kaidoMouth(e), t, { color: AC.flame, skin: FX2D_SKIN.fire, width: 2.0, length: 34, dmg: 0, blast: 2, ticks: 7 }); });
      later(16, () => { if (e.isValid) setPose(e, 0); });
    });
  } });
KAIDO.abilities.push({ id: "bolorain", label: "Bolo Breath: Fire Barrage", cd: 240, cost: 140, min: 0, max: 32, weight: 5, cond: AG(1),
  run(e, s, t) {  // the diffused Bolo Breath of the anime (ep. 1004): a rain of fireballs on everything below
    busy(s, 26); setPose(e, POSE.FIRE_BREATH); setExpr(e, 1, 24); announce(e, "§6§lBolo Breath! §7— a barrage of fire");
    every(3, 7, () => {
      if (!e.isValid) return false;
      const m = kaidoMouth(e);
      const tgt = alive(t) ? V.add(aim(t), { x: (Math.random() - 0.5) * 6, y: 0, z: (Math.random() - 0.5) * 6 }) : V.add(m, V.mul(aFlat(e), 12));
      projectile(e, m, V.norm(V.sub(tgt, m)), { speed: 1.5, maxDist: 40, radius: 1.4, size: 1.2, color: C.fire, skin: FX2D_SKIN.fire, trail: true,
        explode: { radius: 2.6, dmg: 9 * powerOf(e) / 100, color: C.fire, knock: 1.2 } });
      sound(e.dimension, "mob.ghast.fireball", m, 1, 0.8);
    });
    later(24, () => { if (e.isValid) setPose(e, 0); });
  } });
KAIDO.abilities.push({ id: "kaifu", label: "Kaifu", cd: 200, cost: 110, min: 0, max: 28, weight: 6, cond: AG(1),
  run(e, s, t) {  // blades of wind blown from his mouth (Kikunojo's arm, ch. 993)
    busy(s, 18); setPose(e, POSE.FIRE_BREATH); announce(e, "§f§lKaifu! §7— blades of wind");
    every(3, 3, (i) => {
      if (!e.isValid) return false;
      sound(e.dimension, "mob.phantom.swoop", e.location, 1.5, 0.8 + i * 0.1);
      aSlash(e, kaidoMouth(e), t, { color: AC.wind, skin: FX2D_SKIN.wind, size: 2.4, dmg: 13 * powerOf(e) / 100, range: 30, roll: [20, 160, 90][i] });
    });
    later(14, () => { if (e.isValid) setPose(e, 0); });
  } });
KAIDO.abilities.push({ id: "tatsumaki", label: "Tatsumaki", cd: 360, cost: 170, min: 0, max: 26, weight: 5, cond: AG(1),
  run(e, s, t) {  // his coils stir the air into a roaring tornado that swallows the foe
    busy(s, 16); setPose(e, POSE.POWERUP); announce(e, "§b§lTatsumaki! §7— Dragon Twister");
    if (!alive(t)) return;
    const dim = e.dimension, c = { ...t.location };
    sound(dim, "mob.enderdragon.flap", c, 2, 0.6);
    const hit = new Set();
    every(2, 22, (i) => {
      if (!e.isValid) return false;
      for (let k = 0; k < 4; k++) {  // a funnel: wider at the top, turning fast
        const h = (k + (i % 2) * 0.5) * 1.6, r = 0.8 + h * 0.35, a = i * 0.9 + k * 1.57;
        fx(dim, "orb", V.add(c, { x: Math.cos(a) * r, y: h, z: Math.sin(a) * r }), AC.wind, 0.9, 0.35);
      }
      if (i % 4 === 0) { ring2d(dim, c, AC.wind, 2.4, FX2D_SKIN.wind); burst2d(dim, V.up(c, 2 + (i % 3)), AC.wind, 1.4, FX2D_SKIN.wind); }
      if (i % 4 === 2) { hit.clear(); hitArea(e, V.up(c, 1), 2.6, 7 * powerOf(e) / 100, hit, { knock: 0.1, lift: 0.5 }); }
    });
    later(14, () => { if (e.isValid) setPose(e, 0); });
  } });
KAIDO.abilities.push({ id: "thunderroar", label: "Thunder Roar", cd: 320, cost: 140, min: 0, max: 14, weight: 4, cond: AG(1),
  run(e, s, t) {  // his roar turns to lightning (ch. 1004)
    busy(s, 16); setPose(e, POSE.FIRE_BREATH); setExpr(e, 1, 16); announce(e, "§e§l(the dragon's roar turns to lightning)");
    const dim = e.dimension;
    sound(dim, "mob.enderdragon.growl", e.location, 2, 0.5); sound(dim, "ambient.weather.thunder", e.location, 1.5, 1.2);
    let list = []; try { list = dim.getEntities({ location: e.location, maxDistance: 14 }); } catch (err) { /* ignore */ }
    for (const x of list) if (canHit(e, teamOf(e), x)) {
      const from = kaidoMouth(e), to = aim(x);
      rbaShaft(e, from, to, { color: AC.bolt, skin: FX2D_SKIN.thunder, width: 0.5, dmg: 16 * powerOf(e) / 100, radius: 1.4, hold: 5 });
      burst2d(dim, to, AC.bolt, 1.4, FX2D_SKIN.thunder); stunFor(x, 12);
    }
    ring2d(dim, e.location, AC.bolt, 9, FX2D_SKIN.thunder);
    later(14, () => { if (e.isValid) setPose(e, 0); });
  } });
KAIDO.abilities.push({ id: "kaendaiko", label: "Kaen Daiko: Shoryu Kaen Hakke", cd: 700, cost: 320, min: 0, max: 30, weight: 6,
  cond: (e, s, c) => AG(1)(e) && c.hp < 0.75,
  run(e, s, t) {  // he breathes flame over his own body, a fire dragon that dwarfs him, then lunges with a burning bite
    busy(s, 36); setPose(e, POSE.POWERUP); setExpr(e, 1, 36); announce(e, "§6§lKaen Daiko! §7— the fire dragon");
    const dim = e.dimension;
    sound(dim, "mob.blaze.shoot", e.location, 2, 0.5);
    every(2, 10, (i) => { if (e.isValid) { fx(dim, "aura", e.location, C.fire, 3.2, 0.7, { count: 26, speed: 4 }); burst2d(dim, V.up(e.location, 2 + i * 0.5), C.fire, 3 + i * 0.2, FX2D_SKIN.fire); } });
    later(20, () => {
      if (!e.isValid || !alive(t)) return;
      announce(e, "§4§lShoryu: Kaen Hakke!");
      setPose(e, POSE.FIRE_BREATH);
      teleportNear(e, t, false, 3.5); face(e, aim(t));
      const c = aim(t);
      deal(e, t, 70 * powerOf(e) / 100);
      explosion(e, c, { radius: 5, dmg: 24 * powerOf(e) / 100, color: C.fire, skin: FX2D_SKIN.fire, knock: 3, carve: 2 });
      launch(e, t, 1.8);
      later(12, () => { if (e.isValid) setPose(e, 0); });
    });
  } });
// Hybrid: Shuron Hakke - the drunken fighting style; his moods swing, his moves cannot be read, his haki grows.
KAIDO.abilities.push(((b) => ({ ...b, run(e, s, t) {
  announce(e, ["§5§l(he takes a drink) §d§lShuron Hakke!", "§9§l(weeping drunk) §7— why can't anyone kill me...", "§c§l(angry drunk) §4§lSHURON HAKKE!"][Math.floor(Math.random() * 3)]);
  s.auDrunkUntil = now() + 160;  // his body sways: harder to hit for 8 s
  b.run(e, s, t);
} }))(SIG.rush("shuron", "Shuron Hakke (Drunken Dragon Bagua)", { cond: AG(2), say: "", color: C.haki, hits: 5, dmg: 9, finisher: 30, cd: 420, cost: 200, weight: 4, poses: [POSE.CLEAVE, 6, POSE.LEAP_CLEAVE, 9, POSE.CLEAVE] })));
// ---------------- Eren: the War Hammer Titan's power (form 2, tools/audit_a.py). After he eats Lara Tybur (Liberio,
// ch. 101) his Attack Titan grows hardened crystal at will: crystal gauntlets and forearm blades, the nape sealed in
// crystal, spikes torn out of the ground. Canon Eren never takes the War Hammer Titan's own body: the power shows
// through the Attack Titan, so the form is the Attack Titan armoured in its crystal. The Founding Titan is form 3.
EREN.forms.splice(2, 0, { label: "Attack Titan — War Hammer", power: 120, aura: AC.crystal });
EREN.thresholds = [0.85, 0.62, 0.38];
EREN.formSound = [null, "mob.ravager.roar", "random.glass", "mob.enderdragon.growl"];
TRANSFORM_LINES["ab:eren"].splice(2, 0, "§b§l(crystal spreads over his arms and seals his nape) §7— the War Hammer Titan's power");
aSet(EREN, "titanpunch", { cond: AG(1, 2, 3) });
aSet(EREN, "harden", { cond: AG(1, 2, 3) });
aSet(EREN, "roar", { cond: AG(1, 2, 3) });
aSet(EREN, "rumbling", { cond: AG(3) });
aSet(EREN, "scream", { cond: AG(3) });
aSet(EREN, "warhammer", { cond: AG(2, 3) });
// the crystal blades along his forearms (a War Hammer construct): two crossing cuts
EREN.abilities.push(SIG.strike("crystalblades", "War Hammer: Crystal Blades", { say: "§b§l(hardened blades along his forearms)", color: AC.crystal, blade: true, hits: 2, dmg: 18, finisher: 28, launch: 1.4, cd: 200, cost: 100, weight: 6, size: 2.6, poses: [POSE.ER_HOOK, POSE.ER_HOOK_L], cond: AG(2) }));
// the crystal casing over his nape: blows glance off the hardened crystal for a few seconds
EREN.abilities.push({ id: "napeseal", label: "War Hammer: Crystal Nape Casing", cd: 520, cost: 140, min: 0, max: 30, weight: 5,
  cond: (e, s, c) => AG(2, 3)(e) && c.hp < 0.7,
  run(e, s) {
    busy(s, 10); setPose(e, POSE.ER_HARDEN); announce(e, "§b§l(crystal seals his nape) §7— the War Hammer's hardening");
    s.auCrystalUntil = now() + 80;
    const dim = e.dimension;
    sound(dim, "random.glass", e.location, 1.5, 0.6);
    every(5, 16, () => { if (e.isValid && now() < s.auCrystalUntil) sphereFx(dim, V.up(e.location, 3.6), 1.4, AC.crystal, 8, 0.4, "orb", 0.3); });
    later(10, () => { if (e.isValid) setPose(e, 0); });
  } });
world.beforeEvents.entityHurt.subscribe((ev) => {
  const v = ev.hurtEntity;
  if (v?.typeId !== "ab:eren") return;
  const s = state(v);
  if (now() >= (s.auCrystalUntil ?? 0)) return;
  ev.damage *= 0.35;
  system.run(() => { if (v.isValid) burst2d(v.dimension, V.up(v.location, 3), AC.crystal, 1.6, FX2D_SKIN.white); });
});
KAIDO.dodge = (e, s) => (s && now() < (s.auDrunkUntil ?? 0) ? 0.3 : 0.04);
for (const [k, ids] of [["ab:kaido", ["bolobreath", "kaendaiko"]]]) ARENA_BREAK[k] = [...(ARENA_BREAK[k] ?? []), ...ids];
// ---------------- Cell: his first two forms come first (tools/audit_a.py): Imperfect Cell (as he hatched) and
// Semi-Perfect Cell (17 absorbed), then Perfect (18 absorbed) and Super Perfect. His peak is unchanged; both early
// forms carry the tail he drains people through (Tail Absorption).
CELL.forms.splice(0, 0, { label: "Imperfect Cell", power: 150 }, { label: "Semi-Perfect Cell", power: 200, aura: C.ofa });
CELL.thresholds = [0.85, 0.66, 0.4];
CELL.formSound = [null, "mob.zombie.unfect", "beacon.power", "beacon.power"];
aSet(CELL, "solarkame", { cond: AG(3) });
aSet(CELL, "barrier", { cond: AG(2, 3) });  // the Perfect Barrier
CELL.abilities.push({ id: "tailabsorb", label: "Tail Absorption", cd: 260, cost: 60, min: 0, max: 6, weight: 6, cond: AG(0, 1),
  run(e, s, t) {  // the stinger drives in and drinks: the foe weakens, he grows
    busy(s, 22); announce(e, "§a§lHe drives in the tail §7— Absorption");
    if (!alive(t)) return;
    teleportNear(e, t, true, 1.4); face(e, aim(t)); setPose(e, POSE.TAIL); stunFor(t, 18);
    const dim = t.dimension;
    every(3, 6, (i) => {
      if (!e.isValid || !alive(t)) return false;
      deal(e, t, 5 * powerOf(e) / 100, true);
      fx(dim, "streak", aim(t), C.ofa, 1.2, 0.3, { count: 4, speed: 3 }); burst2d(dim, aim(t), C.ofa, 1.2);
      const h = health(e); if (h) try { h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + h.effectiveMax * 0.015)); } catch (err) { /* ignore */ }
    });
    later(22, () => { if (e.isValid) setPose(e, 0); });
  } });

// ---------------- Cell: the Z Fighters' techniques his cells carry (the manga's list: Special Beam Cannon, Big Bang
// Attack; the anime adds Galick Gun and Destructo Disc), Instant Transmission (learned from Goku's cells), and the
// Semi-Perfect self-destruct, "Unforgivable!": he swells and blows up, and the core in his head regrows him as Super
// Perfect Cell (only while Perfect, once a fight). Not added: Masenko (Cell never uses it: Dragon Ball Wiki
// technique list), Cell Juniors (would need their own creature model).
CELL.abilities.push(
  SIG.beam("cellsbc", "Special Beam Cannon", { say: "§e§lSpecial Beam Cannon! §7— Piccolo's technique", color: C.kiYellow, dmg: 46, width: 0.6, length: 48, charge: 12, cd: 340, cost: 170, pose: 25, fire: POSE.FINGER, weight: 3 }),
  SIG.beam("cellgalick", "Galick Gun", { say: "§d§lGalick Gun! §7— Vegeta's technique", color: C.galick, dmg: 44, width: 1.4, charge: 12, cd: 320, cost: 170, pose: POSE.GALICK, fire: POSE.GALICK_FIRE, weight: 3, cond: AG(2, 3) }),
  SIG.ball("cellbigbang", "Big Bang Attack", { say: "§b§lBig Bang Attack! §7— Vegeta's technique", color: C.bigBang, count: 1, size: 1.6, dmg: 42, speed: 1.3, radius: 4, cd: 320, cost: 170, charge: 8, pose: POSE.BIGBANG, weight: 3 }));
CELL.abilities.push({ id: "celldisc", label: "Destructo Disc", cd: 280, cost: 120, min: 3, max: 30, weight: 3, cond: AG(2, 3),
  run(e, s, t) {  // a flat yellow disc spun up over his raised hand, then thrown
    busy(s, 20); setPose(e, POSE.FINGER_UP); announce(e, "§e§lDestructo Disc! §7— Krillin's technique");
    const dim = e.dimension, top = () => V.up(e.location, 3.0);
    const disc = slashVfx(dim, top(), aFlat(e), C.kiYellow, 0.4, 0, FX2D_SKIN.gold);
    sound(dim, "mob.bee.loop", top(), 1, 2);
    every(1, 10, (i) => { if (!e.isValid) return false; vset(disc, "ab:size", (0.4 + i * 0.12) * VFX_SCALE); try { if (disc?.isValid) disc.teleport(top()); } catch (err) { /* ignore */ } });
    later(10, () => {
      killVfx(disc);
      if (!e.isValid) return;
      setPose(e, POSE.HURL_ONE);
      aSlash(e, top(), t, { color: C.kiYellow, skin: FX2D_SKIN.gold, size: 1.6, roll: 0, range: 30, radius: 1.3, dmg: 30 * powerOf(e) / 100 });
      later(10, () => { if (e.isValid) setPose(e, 0); });
    });
  } });
CELL.abilities.push({ id: "cellit", label: "Instant Transmission", cd: 220, cost: 80, min: 4, max: 40, weight: 3, cond: AG(2, 3),
  run(e, s, t) {  // two fingers to the brow, gone - and behind the foe with a blow
    busy(s, 14); setPose(e, 25); announce(e, "§a§lInstant Transmission");
    later(5, () => {
      if (!e.isValid || !alive(t)) return;
      fx(e.dimension, "flash", V.up(e.location, 1), C.white, 1.6, 0.12);
      teleportNear(e, t, true, 1.4); face(e, aim(t)); setPose(e, 6);
      fx(e.dimension, "flash", V.up(e.location, 1), C.white, 1.6, 0.12);
      deal(e, t, 20 * powerOf(e) / 100); burst2d(t.dimension, aim(t), C.ofa, 1.8); launch(e, t, 1.2);
    });
    later(14, () => { if (e.isValid) setPose(e, 0); });
  } });
CELL.abilities.push({ id: "cellboom", label: "Self-Destruct", cd: 99999, cost: 0, min: 0, max: 12, weight: 9,
  cond: (e, s, c) => AG(2)(e) && c.hp < 0.32 && !s.auCellBoom,
  run(e, s, t) {
    s.auCellBoom = true;
    busy(s, 50); setPose(e, POSE.POWERUP); setExpr(e, 1, 46); announce(e, "§a§lUnforgivable! §7— he swells up to blow the Earth away");
    const dim = e.dimension;
    sound(dim, "random.fuse", e.location, 2, 0.5);
    every(3, 13, (i) => {
      if (!e.isValid) return false;
      sphereFx(dim, V.up(e.location, 1.2), 1.2 + i * 0.22, C.ofa, 18, 0.5);
      burst2d(dim, V.up(e.location, 1.2), C.ofa, 1.4 + i * 0.18);
    });
    later(40, () => {
      if (!e.isValid) return;
      fx(dim, "flash", V.up(e.location, 1), C.white, 10, 0.5); shake(dim, e.location, 1, 1);
      explosion(e, V.up(e.location, 1), { radius: 8, dmg: 70 * powerOf(e) / 100, color: C.ofa, carve: 3, knock: 3, scorch: true });
      const h = health(e);  // the core survives: he regrows from it, stronger
      if (h) try { h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + h.effectiveMax * 0.3)); } catch (err) { /* ignore */ }
      later(6, () => {
        if (!e.isValid || formOf(e) !== 2) return;
        s.formSince = now(); transform(e, s, 3, CELL.forms[3].label, CELL.forms[3].aura, CELL.formSound[3]);
        announce(e, "§6§lI'm back! §7— regrown from the core in his head");
      });
    });
  } });

// ---------------- Piccolo: Multi-Form (he splits into copies of himself), the Eye Laser, and the stretching arm that
// snatches the foe across the field. Not added: Potential Unleashed - it changes nothing about how he looks, and his
// Super Hero power-up already ends in Orange Piccolo.
PICCOLO.abilities.push({ id: "multiform", label: "Multi-Form", cd: 420, cost: 140, min: 0, max: 30, weight: 3,
  run(e, s) {
    busy(s, 14); setPose(e, POSE.POWERUP); announce(e, "§a§lMulti-Form!");
    later(6, () => { if (e.isValid) shadowClones(e, s, 3); });
    later(14, () => { if (e.isValid) setPose(e, 0); });
  } });
PICCOLO.abilities.push({ id: "eyelaser", label: "Eye Laser", cd: 160, cost: 60, min: 0, max: 26, weight: 4,
  run(e, s, t) {
    busy(s, 10); face(e, aim(t)); setExpr(e, 1, 10); announce(e, "§e§lEye Laser");
    if (!alive(t)) return;
    const d = aFlat(e), side = sideOf(d), eye = V.up(e.location, 1.75), to = aim(t);
    sound(e.dimension, "mob.blaze.shoot", eye, 1, 2);
    for (const k of [-1, 1]) rbaShaft(e, V.add(eye, V.mul(side, 0.12 * k)), V.add(to, V.mul(side, 0.2 * k)), { color: C.kiYellow, width: 0.18, hold: 5, dmg: 7 * powerOf(e) / 100, radius: 1.1 });
    later(3, () => { if (alive(t)) burst2d(t.dimension, aim(t), C.kiYellow, 1.4); });
  } });
PICCOLO.abilities.push({ id: "armstretch", label: "Stretching Arm", cd: 200, cost: 70, min: 5, max: 22, weight: 4,
  run(e, s, t) {  // the arm shoots across the field, grabs, and hauls the foe into a punch
    busy(s, 16); face(e, aim(t)); setPose(e, POSE.THRUST); announce(e, "§a§lHe stretches his arm across the field");
    if (!alive(t)) return;
    const from = V.up(e.location, 1.3), to = aim(t);
    rbaShaft(e, from, to, { color: { red: 0.3, green: 0.62, blue: 0.25 }, width: 0.35, hold: 6 });
    later(4, () => {
      if (!e.isValid || !alive(t)) return;
      try { t.teleport(V.add(e.location, V.mul(aFlat(e), 1.6)), { facingLocation: e.location }); } catch (err) { /* ignore */ }
      stunFor(t, 8);
      later(3, () => { if (!e.isValid || !alive(t)) return; setPose(e, 6); deal(e, t, 18 * powerOf(e) / 100); burst2d(t.dimension, aim(t), C.white, 1.6); launch(e, t, 1.4); });
    });
    later(16, () => { if (e.isValid) setPose(e, 0); });
  } });

// ---------------- Vegeta: Dirty Fireworks (Super: one raised hand, and the foe blows up from within) and, in Super
// Saiyan Blue, Forced Spirit Fission (manga, Moro arc: the Yardrat technique that tears stolen and borrowed energy out
// of the foe; here it strips their ki and leaves them stunned).
VEGETA.abilities.push({ id: "dirtyfireworks", label: "Dirty Fireworks", cd: 300, cost: 150, min: 0, max: 22, weight: 4, cond: AG(1, 2, 3, 4, 5),
  run(e, s, t) {
    busy(s, 18); face(e, aim(t)); setPose(e, POSE.FINGER_UP); announce(e, "§e§lDirty Fireworks!");
    if (!alive(t)) return;
    const dim = t.dimension;
    later(2, () => { if (alive(t)) { implode(dim, aim(t), C.kiYellow, 2.2, 16); burst2d(dim, aim(t), C.kiYellow, 1.2); } });
    later(10, () => {
      if (!e.isValid || !alive(t)) return;
      const c = aim(t);
      fx(dim, "flash", c, C.white, 4, 0.25); burst2d(dim, c, C.fire, 3.0); ring2d(dim, t.location, C.kiYellow, 3);
      sound(dim, "random.explode", c, 1.3, 1.1); shake(dim, c, 0.5, 0.4);
      deal(e, t, 36 * powerOf(e) / 100); launch(e, t, 1.6);
    });
    later(16, () => { if (e.isValid) setPose(e, 0); });
  } });
VEGETA.abilities.push({ id: "spiritfission", label: "Forced Spirit Fission", cd: 600, cost: 220, min: 0, max: 8, weight: 4, cond: AG(4),
  run(e, s, t) {
    busy(s, 22); face(e, aim(t)); setPose(e, POSE.PALM); announce(e, "§b§lForced Spirit Fission! §7— a Yardrat technique");
    if (!alive(t)) return;
    teleportNear(e, t, false, 1.4); face(e, aim(t));
    const dim = t.dimension;
    every(2, 8, (i) => {
      if (!e.isValid || !alive(t)) return false;
      fx(dim, "streak", aim(t), C.ssbBlue, 1.4, 0.3, { count: 6, speed: 5 });
      if (i % 2 === 0) burst2d(dim, aim(t), C.ssbBlue, 1.6 + i * 0.1);
    });
    later(16, () => {
      if (!e.isValid || !alive(t)) return;
      if (isFighter(t)) { const ts = state(t); ts.energy = Math.max(0, (ts.energy ?? 0) - 260); }
      stunFor(t, 30); deal(e, t, 24 * powerOf(e) / 100);
      fx(dim, "flash", aim(t), C.white, 3, 0.2); sound(dim, "beacon.deactivate", aim(t), 1.5, 1);
    });
    later(22, () => { if (e.isValid) setPose(e, 0); });
  } });

// A short guard some of these techniques raise (Kakashi's mud wall, Ace's fire fence, Pain's Preta Path): for a few
// seconds the fighter takes only part of each blow.
const AU_GUARD = new Set(["ab:kakashi", "ab:ace", "ab:pain"]);
function auGuard(e, s, ticks, mul, col, skin) { s.auGuardUntil = now() + ticks; s.auGuardMul = mul; s.auGuardCol = col; s.auGuardSkin = skin; }
world.beforeEvents.entityHurt.subscribe((ev) => {
  const v = ev.hurtEntity;
  if (!v || !AU_GUARD.has(v.typeId)) return;
  const s = state(v);
  if (now() >= (s.auGuardUntil ?? 0)) return;
  ev.damage *= s.auGuardMul ?? 0.5;
  const col = s.auGuardCol, skin = s.auGuardSkin;
  system.run(() => { if (v.isValid) burst2d(v.dimension, V.up(v.location, 1), col, 1.6, skin); });
});

// ---------------- Minato: the Reaper Death Seal (Shiki Fujin) - his last card. The Shinigami rises behind him, its arm
// passes through his body and tears out the foe's soul (sure-hit damage, the foe left reeling and drained of chakra);
// the price is Minato's own life force. Once a fight, near the end.
MINATO.abilities.push({ id: "deathseal", label: "Reaper Death Seal", cd: 99999, cost: 0, min: 0, max: 10, weight: 9,
  cond: (e, s, c) => c.hp < 0.25 && !s.auDeathSeal,
  run(e, s, t) {
    s.auDeathSeal = true;
    busy(s, 40); setPose(e, POSE.HANDSIGN); announce(e, "§5§lReaper Death Seal! §7— the Shinigami answers");
    const dim = e.dimension, back = V.add(e.location, V.mul(aFlat(e), -1.4));
    sound(dim, "mob.wither.spawn", e.location, 0.7, 0.6);
    every(3, 8, (i) => {
      if (!e.isValid) return false;
      for (let y = 0; y < 4; y++) fx(dim, "aura", V.up(back, 1 + y * 0.8), C.purple, 1.4, 0.7, { count: 6, speed: 1 });
      burst2d(dim, V.up(back, 3 + i * 0.1), C.black, 2.4, FX2D_SKIN.dark);
    });
    later(18, () => {
      if (!e.isValid || !alive(t)) return;
      teleportNear(e, t, false, 1.4); face(e, aim(t)); setPose(e, POSE.PALM);
      rbaShaft(e, V.up(e.location, 1.2), aim(t), { color: C.purple, skin: FX2D_SKIN.dark, width: 0.4, hold: 16 });
      later(4, () => {
        if (!alive(t)) return;
        stunFor(t, 50); deal(e, t, 70 * powerOf(e) / 100, true);
        if (isFighter(t)) { const ts = state(t); ts.energy = Math.max(0, (ts.energy ?? 0) - 300); }
        fx(dim, "flash", aim(t), C.purple, 3, 0.3); implode(dim, aim(t), C.purple, 2.4, 20);
        sound(dim, "mob.wither.death", aim(t), 0.6, 1.2);
      });
      later(12, () => { const h = health(e); if (h) try { h.setCurrentValue(Math.max(1, h.currentValue * 0.5)); } catch (err) { /* ignore */ } });
    });
    later(40, () => { if (e.isValid) setPose(e, 0); });
  } });

// ---------------- Pain: the other Paths of the Six Paths of Pain (form 1). Human Path pulls the soul out of whoever it
// grabs; Preta Path drinks chakra techniques (a few seconds in which blows lose most of their force, the chakra feeding
// him); Naraka Path's King of Hell mends the Paths once. Not added: Animal Path's summons (giant centipede, rhino, the
// many-headed dog would each need their own creature model).
PAIN.abilities.push({ id: "humanpath", label: "Human Path: Soul Removal", cd: 340, cost: 160, min: 0, max: 10, weight: 5, cond: AG(1),
  run(e, s, t) {
    busy(s, 24); announce(e, "§5§lHuman Path §7— he reads the soul, then tears it out");
    if (!alive(t)) return;
    teleportNear(e, t, false, 1.3); face(e, aim(t)); setPose(e, POSE.PALM); stunFor(t, 24);
    const dim = t.dimension;
    every(3, 6, (i) => {
      if (!alive(t)) return false;
      fx(dim, "aura", t.location, { red: 0.85, green: 0.9, blue: 1 }, 1.1 + i * 0.1, 0.6, { count: 8, speed: 1.5 });
      deal(e, t, 4 * powerOf(e) / 100, true);
    });
    later(18, () => {
      if (!alive(t)) return;
      burst2d(dim, V.up(t.location, 1.6), C.white, 2.2, FX2D_SKIN.white); sound(dim, "mob.vex.death", aim(t), 1, 0.7);
      deal(e, t, 22 * powerOf(e) / 100, true); launch(e, t, 1);
    });
    later(24, () => { if (e.isValid) setPose(e, 0); });
  } });
PAIN.abilities.push({ id: "pretapath", label: "Preta Path: Absorption", cd: 420, cost: 80, min: 0, max: 30, weight: 4,
  cond: (e, s, c) => AG(1)(e) && c.hp < 0.8,
  run(e, s) {
    busy(s, 10); setPose(e, POSE.PALM); announce(e, "§5§lPreta Path §7— your chakra is mine");
    auGuard(e, s, 70, 0.4, C.purple, FX2D_SKIN.purple);
    s.energy = Math.min(PAIN.energy, (s.energy ?? 0) + 120);
    const dim = e.dimension;
    every(5, 14, () => { if (e.isValid && now() < s.auGuardUntil) ring2d(dim, V.up(e.location, 1), C.purple, 1.8); });
    later(10, () => { if (e.isValid) setPose(e, 0); });
  } });
PAIN.abilities.push({ id: "narakapath", label: "Naraka Path: King of Hell", cd: 99999, cost: 150, min: 0, max: 40, weight: 8,
  cond: (e, s, c) => AG(1)(e) && c.hp < 0.35 && !s.auNaraka,
  run(e, s) {
    s.auNaraka = true;
    busy(s, 30); setPose(e, POSE.PRAYER); announce(e, "§5§lNaraka Path §7— the King of Hell mends the Paths");
    const dim = e.dimension, at = V.add(e.location, V.mul(aFlat(e), 1.8));
    sound(dim, "mob.zombie.unfect", at, 1, 0.5);
    every(3, 8, (i) => { burst2d(dim, V.up(at, 1 + i * 0.3), { red: 0.35, green: 0.2, blue: 0.45 }, 2.6, FX2D_SKIN.purple); fx(dim, "aura", at, C.purple, 2, 0.6, { count: 10, speed: 1 }); });
    later(24, () => { const h = health(e); if (h) try { h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + h.effectiveMax * 0.2)); } catch (err) { /* ignore */ } healGlow(e); });
    later(30, () => { if (e.isValid) setPose(e, 0); });
  } });

// ---------------- Itachi: Izanami (vs Kabuto) - the foe is caught in a loop: the same moment again and again until
// they give in, helpless the whole time. Mangekyo forms.
ITACHI.abilities.push({ id: "izanami", label: "Izanami", cd: 900, cost: 300, min: 0, max: 20, weight: 4, cond: AG(1, 2),
  run(e, s, t) {
    busy(s, 20); face(e, aim(t)); setExpr(e, 1, 20); announce(e, "§c§lIzanami §7— the same moment, over and over");
    if (!alive(t)) return;
    const dim = t.dimension, spot = t.location;
    stunFor(t, 70);
    every(14, 5, (i) => {
      if (!alive(t)) return false;
      try { t.teleport(spot); } catch (err) { /* ignore */ }  // back where the loop began
      fx(dim, "flash", aim(t), C.red, 2, 0.2); ring2d(dim, t.location, C.red, 2.4 + i * 0.3);
      deal(e, t, 6 * powerOf(e) / 100, true);
    });
    later(20, () => { if (e.isValid) setExpr(e, 0, 1); });
  } });

// ---------------- Kakashi: Earth Style: Mud Wall (bites the ground, a wall of earth rises and takes the blows) and the
// Thousand Years of Death (the Leaf's most dreaded taijutsu - two fingers up the backside, and away they fly).
KAKASHI.abilities.push({ id: "mudwall", label: "Earth Style: Mud Wall", cd: 380, cost: 100, min: 0, max: 30, weight: 4,
  cond: (e, s, c) => c.hp < 0.85,
  run(e, s, t) {
    busy(s, 10); setPose(e, POSE.GROUND); announce(e, "§6§lEarth Style: Mud Wall!");
    const dim = e.dimension, d = alive(t) ? V.norm({ x: t.location.x - e.location.x, y: 0, z: t.location.z - e.location.z }) : aFlat(e);
    const at = V.add(e.location, V.mul(d, 1.6)), side = sideOf(d), mud = { red: 0.45, green: 0.33, blue: 0.2 };
    auGuard(e, s, 60, 0.35, mud, undefined);
    sound(dim, "dig.gravel", at, 1.5, 0.7); shake(dim, at, 0.3, 0.4);
    for (let k = -2; k <= 2; k++) later(Math.abs(k), () => { const p = V.add(at, V.mul(side, k * 1.1)); for (let y = 0; y < 3; y++) burst2d(dim, V.up(p, 0.6 + y * 0.9), mud, 1.4); mark2d(dim, p, "crack", 1.2); });
    later(10, () => { if (e.isValid) setPose(e, 0); });
  } });
KAKASHI.abilities.push({ id: "thousandyears", label: "Thousand Years of Death", cd: 400, cost: 40, min: 0, max: 8, weight: 2,
  run(e, s, t) {
    busy(s, 14); announce(e, "§6§lLeaf Village Secret Taijutsu... §e§lThousand Years of Death!");
    if (!alive(t)) return;
    teleportNear(e, t, true, 1.2); face(e, aim(t)); setPose(e, POSE.HANDSIGN);
    later(5, () => {
      if (!e.isValid || !alive(t)) return;
      setPose(e, POSE.THRUST); deal(e, t, 8 * powerOf(e) / 100);
      burst2d(t.dimension, t.location, C.white, 1.2); sound(t.dimension, "random.pop", aim(t), 1.5, 0.6);
      try { t.applyKnockback({ x: (t.location.x - e.location.x) * 0.6, z: (t.location.z - e.location.z) * 0.6 }, 1.1); } catch (err) { /* ignore */ }
    });
    later(14, () => { if (e.isValid) setPose(e, 0); });
  } });

// ---------------- Luffy: Gomu Gomu no Storm (base, vs Crocodile: a storm of fists from arms wound up behind him) and
// Gear Third's Grizzly Magnum (vs Lucci: both arms blown up to giant size and driven in together).
LUFFY.abilities.push(SIG.rush("storm", "Gum-Gum Storm", { say: "§c§lGum-Gum... STORM!", color: C.white, hits: 7, dmg: 4, finisher: 16, poses: [5, 6, 5, 6, 5, 6, POSE.PALM], cd: 240, cost: 100, cond: AG(0) }));
LUFFY.abilities.push(SIG.strike("grizzly", "Gum-Gum Grizzly Magnum", { say: "§c§lGum-Gum... GRIZZLY MAGNUM!", color: C.white, blast: true, hits: 1, dmg: 46, launch: 2.2, cd: 320, cost: 170, poses: [POSE.PALM], cond: AG(2) }));

// ---------------- Ace: Kyokaen (Fire Fence) - a wall of flame thrown up between him and the foe; blows through it are
// dulled and whoever stands in it burns.
ACE.abilities.push({ id: "kyokaen", label: "Kyokaen", cd: 300, cost: 110, min: 0, max: 14, weight: 4,
  run(e, s, t) {
    busy(s, 12); setPose(e, POSE.RAISE); announce(e, "§6§lKyokaen! §7— Fire Fence");
    const dim = e.dimension, d = alive(t) ? V.norm({ x: t.location.x - e.location.x, y: 0, z: t.location.z - e.location.z }) : aFlat(e);
    const at = V.add(e.location, V.mul(d, 2)), side = sideOf(d), hit = new Set();
    auGuard(e, s, 50, 0.5, C.fire, FX2D_SKIN.fire);
    sound(dim, "mob.blaze.shoot", at, 1.5, 0.6);
    every(4, 10, (i) => {
      if (!e.isValid) return false;
      for (let k = -2; k <= 2; k++) { const p = V.add(at, V.mul(side, k * 1.2)); burst2d(dim, V.up(p, 0.8 + (i % 2) * 0.6), C.fire, 1.6, FX2D_SKIN.fire); }
      hitSegment(e, V.add(V.up(at, 1), V.mul(side, -3)), V.add(V.up(at, 1), V.mul(side, 3)), 1.4, 5 * powerOf(e) / 100, i % 3 === 0 ? new Set() : hit, { knock: 0.6, lift: 0.3 });
    });
    later(12, () => { if (e.isValid) setPose(e, 0); });
  } });

// ---------------- Whitebeard: Kabutowari (Helmet Splitter - a quake-wrapped blow brought down on the foe's head) and
// Shimayurashi (Island Shaker - he grips the air itself, pulls, and the whole ground tilts and heaves).
WHITEBEARD.abilities.push({ id: "kabutowari", label: "Kabutowari", cd: 260, cost: 140, min: 0, max: 10, weight: 5,
  run(e, s, t) {
    busy(s, 16); announce(e, "§f§lKabutowari!");
    if (!alive(t)) return;
    teleportNear(e, t, false, 1.6); face(e, aim(t)); setPose(e, POSE.CLEAVE);
    later(5, () => {
      if (!e.isValid || !alive(t)) return;
      const dim = t.dimension, c = V.up(t.location, 1.6);
      burst2d(dim, c, C.white, 2.8, FX2D_SKIN.white); fx(dim, "shock", t.location, C.white, 5, 0.4); mark2d(dim, t.location, "crack", 2.4);
      shake(dim, c, 0.8, 0.5); sound(dim, "random.glass", c, 1.4, 0.5); sound(dim, "random.explode", c, 1, 0.7);
      deal(e, t, 38 * powerOf(e) / 100); stunFor(t, 12);
      try { t.applyKnockback({ x: 0, z: 0 }, lowLift(-1.4)); } catch (err) { /* ignore */ }
    });
    later(16, () => { if (e.isValid) setPose(e, 0); });
  } });
WHITEBEARD.abilities.push({ id: "shimayurashi", label: "Shimayurashi", cd: 520, cost: 260, min: 0, max: 22, weight: 4,
  run(e, s, t) {
    busy(s, 30); setPose(e, POSE.RAISE); announce(e, "§f§lShimayurashi! §7— he grabs the air and the island tilts");
    const dim = e.dimension;
    sound(dim, "random.glass", e.location, 2, 0.4);
    later(8, () => { if (e.isValid) { setPose(e, POSE.HAYMAKER); fx(dim, "flash", V.up(e.location, 1.4), C.white, 4, 0.2); } });
    every(4, 5, (i) => {
      if (!e.isValid) return false;
      later(8, () => {
        if (!e.isValid) return;
        ring2d(dim, e.location, C.white, 6 + i * 3, FX2D_SKIN.white); shake(dim, e.location, 0.9, 0.6);
        mark2d(dim, V.add(e.location, V.mul(aFlat(e), 3 + i * 2.5)), "crack", 2.6);
        hitArea(e, V.up(e.location, 1), 7 + i * 3, 9 * powerOf(e) / 100, new Set(), { knock: 1.2, lift: 0.9 });
      });
    });
    later(30, () => { if (e.isValid) setPose(e, 0); });
  } });

// ---------------- Saitama: the Serious Sneeze (manga, vs Garou on Jupiter's moon... a sneeze that blew a galaxy apart).
SAITAMA.abilities.push({ id: "sneeze", label: "Serious Sneeze", cd: 900, cost: 300, min: 0, max: 30, weight: 3, cond: AG(1),
  run(e, s, t) {
    busy(s, 22); face(e, aim(t)); setPose(e, POSE.POWERUP); announce(e, "§e§lAh... ah... §f§lACHOO! §7— Serious Sneeze");
    later(14, () => {
      if (!e.isValid) return;
      setPose(e, POSE.KNOCKED);
      const from = V.up(e.location, 1.6), d = alive(t) ? V.norm(V.sub(aim(t), from)) : aFlat(e), hit = new Set(), dim = e.dimension;
      fx(dim, "flash", from, C.white, 5, 0.3); sound(dim, "random.explode", from, 1.6, 1.4); shake(dim, from, 1, 0.7);
      for (let k = 1; k <= 7; k++) later(k, () => {
        const p = V.add(from, V.mul(d, k * 3));
        ring2d(dim, p, C.white, 1.5 + k * 0.6, FX2D_SKIN.white); burst2d(dim, p, AC.wind, 1.6 + k * 0.4);
        hitArea(e, p, 2 + k * 0.4, 40 * powerOf(e) / 100, hit, { knock: 3, lift: 0.8 });
      });
    });
    later(26, () => { if (e.isValid) setPose(e, 0); });
  } });
// ==== AUDIT-A end ====
// ==== W3 begin ====  combat intelligence, clashes, and how much power a fighter reveals against whom
// Everything here overrides by reassignment (abilityScore, updateFighter, tryTransform, startClash and the clash entry
// points); no ability list, look or power value is touched. W4's Dragon Ball form cap is read through the optional hook
// globalThis.AB_FORM_CAP(e, t) (the highest form index e may use against t); without it there is no cap.

// ---------------- shared reads
const w3Cap = (e, t) => {  // the highest form fighter e may use against t (W4's Dragon Ball rules), 99 without the hook
  try { const v = globalThis.AB_FORM_CAP?.(e, t); return Number.isFinite(v) ? v : 99; } catch (err) { return 99; }
};
// The strongest e can become against t: its best form up to the cap (ego / rage included, like potentialOf).
function w3CapPot(e, t) {
  const def = FIGHTERS[e.typeId];
  if (!def) return powerOf(e);
  const cap = Math.min(def.forms.length - 1, w3Cap(e, t));
  let p = def.forms[0].power;
  for (let i = 1; i <= cap; i++) p = Math.max(p, def.forms[i].power);
  return p * (def.ego && cap >= def.ego ? 1 + (def.egoMax ?? 0.1) : 1);
}
const w3Solo = (e) => !!e && e.isValid && oneOnOne(e.dimension, e.location);  // clashes start one-on-one only
// Personality: the reckless ones stay on the attack whatever their IQ (no saving energy, no waiting for openings).
const W3_BERSERK = new Set(["ab:broly", "ab:kenpachi", "ab:tanjiro_demon", "ab:power", "ab:denji", "ab:naruto_kid", "ab:akaza",
  "ab:sanemi", "ab:kaido", "ab:eren", "ab:gon", "ab:bakugo", "ab:luffy", "ab:yuji", "ab:inosuke"]);
const w3Kit = (e) => (SWORDSMEN.has(e.typeId) ? "blade" : styleOf(e) >= RANGED_STYLE ? "ranged" : styleOf(e) <= MELEE_STYLE ? "brawler" : "hybrid");
const W3_NOT_ATTACK = /domain|shrine|transform|gigant|kaioken|barrier|rct|regen|heal|recover|clone|summon|mode|stance|calm|copy|rinne|sage|gear|bankai|form|aura|ego|rage|cloak|armou?r|rewind/;
const w3Attack = (a) => !!a && !isHealAb(a) && !isGuardAb(a) && !W3_NOT_ATTACK.test(a.id);
const w3Heavy = (a) => w3Attack(a) && a.cost >= 200;
const w3Ult = (a) => w3Attack(a) && (a.cost >= 300 || a.cd >= 600);
const w3Light = (a) => w3Attack(a) && a.cost < 120 && a.cd <= 220;
const W3_BEAMY = /kame|galick|gun|cannon|cero|getsuga|beam|flash|blast|bomb|ball|wave|spear|ray|laser|purple|fuga|blaster|buster|breath|lance|shot/i;
// A technique of the opponent that could be met head-on with a beam or ball: thrown from range, and heavy.
const w3Clashable = (a) => !!a && w3Attack(a) && a.cost >= 150 && (!!a.clash || (isRangedAb(a) && W3_BEAMY.test(a.id + " " + (a.label ?? ""))));

// How open the opponent is right now, read once per beat (stunned, guard broken, knocked down, committed to a
// technique, or in the recovery of a heavy one), and how likely it is to slip a blow.
const W3_READ = new Map();
function w3Read(e, t, tick) {
  const k = e.id + ":" + t.id, c = W3_READ.get(k);
  if (c && c.tick === tick) return c;
  const r = { tick, stun: 0, busy: 0, recover: false, open: false, dodge: 0, tAb: undefined, charging: false };
  if (isFighter(t)) {
    const ts = state(t);
    r.stun = Math.max(0, ts.stunUntil - tick);
    r.busy = Math.max(0, ts.busyUntil - tick);
    const tAb = ts.curAb && tick - (ts.curAbAt ?? -999) < 90 ? abById(t.typeId, ts.curAb) : undefined;
    r.tAb = tAb;
    r.recover = !!tAb && w3Heavy(tAb) && r.busy > 2;  // the tail of a heavy technique: it cannot get away
    r.charging = !!ts.charging && ts.charging.target === e.id && tick < ts.charging.until;
    r.open = r.stun > 3 || r.busy > 8 || r.recover;
    if (!r.open && !inClash(t)) { try { r.dodge = clamp(FIGHTERS[t.typeId].dodge(t, ts) ?? 0, 0, 1); } catch (err) { r.dodge = 0; } }
  }
  if (W3_READ.size > 400) W3_READ.clear();
  W3_READ.set(k, r);
  return r;
}
// The cheapest big technique the fighter could throw in the next few seconds (what it saves its energy for).
function w3Reserve(e, s, ctx, tick) {
  let best;
  for (const a of FIGHTERS[e.typeId].abilities) {
    if (!w3Heavy(a) || (s.cd[a.id] ?? 0) > tick + 80 || (best !== undefined && a.cost >= best)) continue;
    let ok = true;
    try { ok = !a.cond || a.cond(e, s, ctx); } catch (err) { ok = false; }
    if (ok) best = a.cost;
  }
  return best;
}

// ---------------- 1. choosing the technique
// On top of the old reading of the fight (range, openings, finishing, healing): heavy techniques and finishers go where
// they land - into a stunned, guard-broken, knocked-down or committed opponent, a badly hurt one, one in range and not
// about to slip it; light ones keep the pressure on while nothing is open; energy is kept for the big move; an
// ultimate is not thrown at the wrong range or into an obvious dodge; an incoming beam is met with a beam. All of it
// scales with IQ (k: 0 at IQ 3 or less, 1 at IQ 10): the dull and the reckless just throw what they have.
const W3_abilityScore0 = abilityScore;
abilityScore = function (a, e, s, target, ctx, tick) {  // eslint-disable-line no-func-assign
  let sc = W3_abilityScore0(a, e, s, target, ctx, tick);
  try {
    if (!target || !w3Attack(a)) return sc;
    const berserk = W3_BERSERK.has(e.typeId);
    const k = clamp((iqOf(e) - 3) / 7, 0, 1) * (berserk ? 0.45 : 1);
    const r = w3Read(e, target, tick);
    const d = ctx.dist, inRange = d <= a.max && d >= (a.min ?? 0);
    const finish = (ctx.tHp ?? 1) < 0.3;
    let m = 1;
    if (w3Heavy(a)) {
      // a charged beam or ball takes a moment: a stun about to wear off is better used by something quick
      const slow = !!a.clash && r.stun > 0 && r.stun < 10 && r.busy < 10 && !r.recover;
      if (r.open && inRange && !slow) m *= 1 + 0.9 * k;
      if (finish && inRange) m *= 1 + 0.6 * k;
      if (!r.open && !finish && !ctx.follow) m *= 1 - 0.45 * k * clamp(0.45 + r.dodge * 3, 0, 1);  // a free, watchful opponent
      if (w3Ult(a) && !inRange) m *= 1 - 0.6 * k;                                              // wrong range for the trump card
      if (w3Ult(a) && !r.open && r.dodge >= 0.25) m *= 1 - 0.4 * k;                          // into an obvious dodge
      if (berserk && isMeleeAb(a)) m *= 1.25;
    } else if (w3Light(a)) {
      if (!r.open && !finish) m *= 1 + 0.35 * k;  // poke, pressure, build the combo
      // ...without eating into the energy kept for the big move
      if (!berserk && k > 0 && !r.open) {
        const res = w3Reserve(e, s, ctx, tick);
        if (res !== undefined && s.energy >= res && s.energy - a.cost < res) m *= 1 - 0.5 * k;
      }
    } else if (!berserk && k > 0 && !r.open && !finish) {  // a mid technique thrown while nothing is open: same saving
      const res = w3Reserve(e, s, ctx, tick);
      if (res !== undefined && s.energy >= res && s.energy - a.cost < res) m *= 1 - 0.4 * k;
    }
    // the opponent is charging a beam or ball at us: answer it with our own (they meet in a clash)
    if (r.charging && a.clash && w3Solo(e)) m *= 1 + 2.5 * k + 0.5;
    if (berserk && isMeleeAb(a) && d <= 8) m *= 1.2;
    sc *= Math.max(0.05, m);
  } catch (err) { warn("w3 score", err); }
  return sc;
};

// ---------------- 2. reading the fight before the usual brain acts (answers, guards, dodges, punishing, spacing)
// Runs on the same beat, just before the old brain. It only ever acts when the fighter is free, and every action makes
// it busy, so the old brain then simply does its upkeep (energy, aura, Infinity...) and waits.
function w3Answer(e, s, t, m, until, tick) {  // meet the incoming beam / ball with our own: brace, gather, let fly into it
  payAnswer(e, m);
  const left = clamp(until - tick, 4, 40);
  s.charging = { target: t.id, until: tick + left + 10, side: m.side, w3: true };
  busy(s, left + 12);
  face(e, aim(t)); setExpr(e, 1, left + 10);
  chargeOrb(e, t, left, m.side.color, 0.3, Math.min(2, m.side.w), m.side.kind === "beam" ? 2 : 4);
  const cb = COUNTER_BEAM[e.typeId];
  announce(e, m.ab ? `§l${m.ab.label}!` : cb ? cb[0] : "§f§lHaaa!");
  later(left + 11, () => {  // what it braced for never came (or went elsewhere): its own shot goes anyway
    if (!alive(e) || !alive(t) || inClash(e) || !s.charging?.w3) return;
    s.charging = undefined;
    const side = m.side;
    if (side.kind === "beam") beam(e, t, { color: side.color, width: side.w, length: 44, dmg: side.dmg, carve: side.carve, blast: 3, ticks: 7 });
    else {
      const { pos } = handPos(e, t);
      projectile(e, pos, V.norm(V.sub(aim(t), pos)), { speed: 1.3, maxDist: 40, radius: 1.3, size: side.w, color: side.color, trail: true, target: t,
        explode: { radius: 2.6, dmg: side.dmg, color: side.color, knock: 1.6, carve: 0 } });
    }
    later(10, () => { if (e.isValid) setPose(e, 0); });
  });
}
function w3Brace(e, s, ticks) {
  s.braceUntil = now() + ticks; setPose(e, POSE.BLOCK); busy(s, Math.min(ticks, 10));
  later(Math.min(ticks, 12), () => { if (e.isValid && now() >= state(e).busyUntil) setPose(e, 0); });
}
function w3Pre(e, tick) {
  const def = FIGHTERS[e.typeId];
  if (!def || inCountdown()) return;
  const s = state(e);
  if (s.cloneUntil || tick < s.busyUntil || tick < s.stunUntil || inClash(e) || tick < (s.w3ThinkAt ?? 0) || tick < (s.climbAt ?? 0)) return;
  const team = teamOf(e);
  if (!team || !e.isValid) return;
  const t = nearestEnemy(e, team, 40);
  if (!t || !isFighter(t) || !alive(t) || casualVs(e, t)) return;
  if (susLift(e) > 2.5) return;  // floating in a Susanoo's chest: the Susanoo fights
  const ts = state(t), iq = iqOf(e), berserk = W3_BERSERK.has(e.typeId);
  const r = w3Read(e, t, tick), dist = V.dist(e.location, t.location), kit = w3Kit(e);
  const tAb = r.tAb, fresh = tAb && tick - (ts.curAbAt ?? -999) < 40 && r.busy > 3;
  // (a) something big is coming at us: read it once per technique
  if ((r.charging || (fresh && w3Clashable(tAb))) && s.w3ReadAt !== ts.curAbAt) {
    s.w3ReadAt = ts.curAbAt;
    const until = r.charging ? ts.charging.until : tick + Math.max(4, r.busy - 16);
    const solo = w3Solo(e);
    // a beam answered with a beam (rivals and the sharp more often; the berserk just charge their own)
    if (solo && tick >= (s.nextClash ?? 0) && tick >= (ts.nextClash ?? 0) && Math.random() < 0.25 + 0.065 * iq + (areRivals(e, t) ? 0.2 : 0)) {
      const m = clashMoveOf(e);
      const theirs = r.charging ? ts.charging.side : { ...clashSide(t, "beam", { width: 1.4, dmg: (tAb.clash?.o.dmg ?? 60) * powerOf(t) / 100 }), w8: tAb.clash?.o.dmg ?? 60 };
      if (m && w3WorthIt(e, m.side, theirs)) { w3Answer(e, s, t, m, until, tick); return; }
    }
    if (!berserk && Math.random() < 0.08 + 0.075 * iq) {
      if (dist < 6) { w3Brace(e, s, until - tick + 10); return; }  // too close to slip it: guard up
      const at = Math.max(1, until - tick - 1);                      // otherwise slip out of its line as it fires
      s.w3ThinkAt = tick + at + 2;
      later(at, () => { if (alive(e) && alive(t) && !inClash(e) && now() >= state(e).busyUntil - 2 && now() >= state(e).stunUntil) { sidestep(e, t, 4); busy(state(e), 3); } });
      return;
    }
  }
  // (b) a heavy blow winding up right in front of us: guard
  if (fresh && w3Heavy(tAb) && isMeleeAb(tAb) && dist < 5 && s.w3ReadAt !== ts.curAbAt && !berserk && Math.random() < 0.04 + 0.06 * iq) {
    s.w3ReadAt = ts.curAbAt;
    w3Brace(e, s, 16);
    return;
  }
  // (c) punish: stunned, guard broken, knocked down, or stuck in the recovery of a big technique - get in and hit it
  if (kit !== "ranged" && (r.stun >= 6 || (r.recover && r.busy >= 6)) && dist < 14 && tick >= (s.cd.combo ?? 0) && COMBOS[e.typeId] &&
      Math.random() < (berserk ? 0.55 : 0.12 + 0.06 * iq)) {
    s.cd.combo = tick + 40 + Math.floor(Math.random() * 30);
    if (dist > 2.3) dashIn(e, t, 1.6);
    s.lastCombo = now();
    combo(e, s, t);
    return;
  }
  // (d) spacing by kit, while nothing is open: a swordsman keeps to blade reach, a brawler gets inside
  if (!r.open && iq >= 5 && tick >= (s.cd.space ?? 0)) {
    if (kit === "blade" && dist > 4.5 && dist < 16 && Math.random() < 0.03 * iq) {
      s.cd.space = tick + 140 - 6 * iq;
      dashIn(e, t, 2.2); exchange(e, s, t, 1 + (Math.random() < 0.5 ? 1 : 0));
      return;
    }
  }
}
const W3_updateFighter0 = updateFighter;
updateFighter = function (e, tick) {  // eslint-disable-line no-func-assign
  try { w3Pre(e, tick); } catch (err) { warn("w3 brain", err); }
  return W3_updateFighter0(e, tick);
};

// ---------------- 3. clashes
// Who wins: power first, then the weight of the move (its own damage before the power scaling), a little IQ, and very
// little luck. Odds 1 / (1 + e^(-24 * ln(scoreA / scoreB))): a 3% edge wins 67%, 5% 77%, 10% 91%, 20% 99%.
// Within 4% of each other the two attacks can cancel out (a draw): 55% at dead even, fading to 0 at 4%.
const W3_CLASH = { K: 24, DRAW_GAP: 0.04, DRAW_MAX: 0.45, MOVE_EXP: 0.22, IQ: 0.01, REST: 150, MELEE_REST: 110 };
function w3ClashScore(S) {
  const p = Math.max(1, powerOf(S.e));
  const w = Math.max(4, S.w8 ?? (S.dmg / (p / 100)));
  return p * Math.pow(w, W3_CLASH.MOVE_EXP) * (1 + W3_CLASH.IQ * (iqOf(S.e) - 6)) * (isBoss(S.e) ? 1.15 : 1);
}
clashOdds = function (A, B) {  // eslint-disable-line no-func-assign
  const m = Math.log(w3ClashScore(A) / w3ClashScore(B));
  return 1 / (1 + Math.exp(-W3_CLASH.K * m));
};
function w3DrawChance(A, B) {
  const g = Math.abs(Math.log(w3ClashScore(A) / w3ClashScore(B)));
  return g >= W3_CLASH.DRAW_GAP ? 0 : W3_CLASH.DRAW_MAX * (1 - g / W3_CLASH.DRAW_GAP);
}
// The fighter's heaviest beam or ball it could answer with right now (a volley of small balls weighs little), or its
// hand-written signature beam (COUNTER_BEAM) when that is heavier. w8: the move's own weight in the clash.
clashMoveOf = function (d) {  // eslint-disable-line no-func-assign
  const def = FIGHTERS[d.typeId], s = state(d), ctx = CLASH_CTX(d);
  let best, bw = 0;
  for (const a of def.abilities) {
    if (!a.clash || s.energy < a.cost * 0.5) continue;
    let ok;
    try { ok = !a.cond || a.cond(d, s, ctx); } catch (e) { ok = false; }
    const w = (a.clash.o.dmg ?? 30) * Math.sqrt(Math.min(3, a.clash.o.count ?? 1)) / Math.sqrt(a.clash.o.count ?? 1);
    if (ok && w > bw) { best = a; bw = w; }
  }
  const cb = COUNTER_BEAM[d.typeId];
  if (cb && !(d.typeId === "ab:ichigo" && formOf(d) !== 3 && formOf(d) !== 4) && s.energy >= 150 && 50 > bw) {
    return { cost: 150, side: { ...clashSide(d, "beam", { color: cb[1], width: 1.4, dmg: 50 * powerOf(d) / 100, carve: 1 }), w8: 50 } };
  }
  if (best) return { ab: best, side: { ...clashSide(d, best.clash.kind, { ...best.clash.o, dmg: best.clash.o.dmg * powerOf(d) / 100 }), w8: bw } };
  return undefined;
};
// A sharp fighter only takes on a clash it can hope to win (the dull and the berserk take on anything).
function w3WorthIt(d, mine, theirs) {
  if (W3_BERSERK.has(d.typeId)) return true;
  const need = 0.045 * Math.max(0, iqOf(d) - 3);  // IQ 10: at least ~30% odds
  return clashOdds(mine, theirs) >= need;
}
answerChance = function (d, src) {  // eslint-disable-line no-func-assign
  return 0.3 + 0.045 * iqOf(d) + (areRivals(d, src) ? 0.25 : 0) + (isBoss(d) ? 0.15 : 0);
};
// the existing entry points, one-on-one only (in a crowd a fighter locked in a struggle is a free target)
tryBeamClash = function (src, target, o) {  // eslint-disable-line no-func-assign
  if (!w3Solo(src) || (o.width ?? 1) < 0.75 || src.hasTag("ab_clone") || !alive(target) || !alive(src) || !teamOf(src)) return false;
  const ss = state(src);
  if (now() < (ss.nextClash ?? 0)) return false;
  const A = clashSide(src, "beam", o);
  const ob = activeBeams.get(target.id);  // 1) its own beam is already flying at us: the two meet
  if (ob && ob.target === src.id && now() < ob.until && !inClash(target)) { ob.stop(); return startClash(ob.side, A); }
  const ts = state(target), ch = ts.charging;  // 2) it is charging (or answering) at us: it lets fly early, straight into our beam
  if (ch && ch.target === src.id && now() < ch.until && !inClash(target) && now() >= (ts.nextClash ?? 0) && !target.hasTag("ab_clone")) {
    ts.charging = undefined;
    return startClash(A, ch.side);
  }
  if (!clashReady(target) || Math.random() > answerChance(target, src)) return false;  // 3) it answers with its own move
  const m = clashMoveOf(target);
  if (!m || !w3WorthIt(target, m.side, A)) return false;
  payAnswer(target, m);
  return startClash(A, m.side);
};
ballCounter = function (entry, o, dir) {  // eslint-disable-line no-func-assign
  if (!w3Solo(entry.src)) return;
  const t = o.target ?? o.homing ?? guessTarget(entry.src, entry.pos, dir);
  if (t && isFighter(t) && entry.side.w >= 0.8 && clashOn()) {  // it was already gathering its answer (w3Answer)
    const ts = state(t);
    if (ts.charging?.w3 && ts.charging.target === entry.src.id && now() < ts.charging.until && !inClash(t)) {
      const side = ts.charging.side;
      ts.charging = undefined;
      busy(ts, 30); ts.clashUntil = now() + 30;
      face(t, aim(entry.src)); setPose(t, side.kind === "beam" ? 2 : 4);
      entry.counter = { t, side, at: Math.min(8, V.dist(entry.pos, t.location) * 0.45) };
      return;
    }
  }
  if (entry.side.w < 1.1 || !clashOn() || now() < (state(entry.src).nextClash ?? 0)) return;
  if (!t || !isFighter(t) || !clashReady(t) || Math.random() > answerChance(t, entry.src)) return;
  const m = clashMoveOf(t);
  if (!m || !w3WorthIt(t, m.side, entry.side)) return;
  payAnswer(t, m);
  const ts = state(t);
  busy(ts, 30); ts.clashUntil = now() + 30;  // it braces and gathers power while the ball comes on
  face(t, aim(entry.src)); setPose(t, m.side.kind === "beam" ? 2 : 4); setExpr(t, 1, 30);
  entry.counter = { t, side: m.side, at: Math.min(8, V.dist(entry.pos, t.location) * 0.45) };
};
const W3_ballClashStep0 = ballClashStep;
ballClashStep = function (entry, pos, travelled) {  // eslint-disable-line no-func-assign
  if (!entry.counter && !w3Solo(entry.src)) { entry.pos = pos; return false; }
  return W3_ballClashStep0(entry, pos, travelled);
};
const W3_ballOnSegment0 = ballOnSegment;
ballOnSegment = function (src, a, b, width) {  // eslint-disable-line no-func-assign
  return w3Solo(src) ? W3_ballOnSegment0(src, a, b, width) : undefined;
};
// Blows meeting blows. limb: "fist", "kick" or "blade"; w8: the blow's own weight.
const W3_KICK_POSES = new Set([7, 8, 12, 203, 204, 205, 206]);
const w3LimbOf = (e, mv) => (mv?.sword || (SWORDSMEN.has(e.typeId) && mcCat(e.typeId) !== "fist") ? "blade" : mv && W3_KICK_POSES.has(mv.pose) ? "kick" : "fist");
function w3MeleeSide(e, limb, w8, color) {
  return { ...clashSide(e, "fist", { color: color ?? HIT_COLOR[e.typeId] ?? C.white, dmg: w8 * powerOf(e) / 100, blade: limb === "blade", width: 1 }), limb, w8 };
}
tryFistClash = function (e, t, o, force = false) {  // eslint-disable-line no-func-assign
  if (!clashOn() || !isFighter(e) || !t || !isFighter(t) || !alive(t) || !alive(e) || e.hasTag("ab_clone") || t.hasTag("ab_clone")) return false;
  if (inClash(e) || inClash(t) || !teamOf(e) || now() < (state(e).nextClash ?? 0) || V.dist(e.location, t.location) > 16 || !w3Solo(e)) return false;
  if (!force && (!clashReady(t) || Math.random() > answerChance(t, e) * 0.75)) return false;
  if (force && now() < (state(t).nextClash ?? 0)) return false;
  const pe = Math.max(1, powerOf(e) / 100);
  const la = o.blade || SWORDSMEN.has(e.typeId) ? "blade" : "fist", lb = SWORDSMEN.has(t.typeId) && mcCat(t.typeId) !== "fist" ? "blade" : "fist";
  const A = w3MeleeSide(e, la, (o.dmg ?? 22 * pe) / pe, o.color), B = w3MeleeSide(t, lb, 26);
  if (!force && !w3WorthIt(t, B, A)) return false;
  return startClash(A, B);
};
// A strong blow of a combo meets the opponent's own: fist on fist, kick on kick, blade on blade.
function w3MeleeClash(e, t, mv, last) {
  if (!clashOn() || !isFighter(e) || !isFighter(t) || !alive(e) || !alive(t) || e.hasTag("ab_clone") || t.hasTag("ab_clone")) return false;
  const s = state(e), ts = state(t), tick = now();
  if (!teamOf(e) || inClash(e) || inClash(t) || tick < (s.nextClash ?? 0) || tick < (ts.nextClash ?? 0) || tick < ts.stunUntil) return false;
  if (V.dist(e.location, t.location) > 4.5 || !w3Solo(e) || casualVs(e, t) || casualVs(t, e)) return false;
  const engaged = tick - (ts.lastCombo ?? -999) < 30 || tick - (ts.lastStrike ?? -999) < 20 || (tick < ts.busyUntil && MELEE_POSES.has(ts.pose ?? 0));
  const free = tick >= ts.busyUntil;
  let p = engaged ? 0.22 : free ? 0.07 : 0;
  if (!p) return false;
  p *= (0.75 + 0.05 * iqOf(t)) * (areRivals(e, t) ? 1.6 : 1);
  if (Math.random() > p) return false;
  const la = w3LimbOf(e, mv);
  const lb = SWORDSMEN.has(t.typeId) && mcCat(t.typeId) !== "fist" ? "blade" : la === "kick" ? "kick" : "fist";
  const myW = (mv.dmg ?? 14) * (mv.heavy ? 1.2 : 1) * (last ? 1.3 : 1);
  const theirW = ts.pose >= 200 && ts.pose <= 202 ? 34 : 16;  // caught in its own charged heavy strike: a heavy blow too
  return startClash(w3MeleeSide(e, la, myW), w3MeleeSide(t, lb, theirW), { melee: true });
}
const W3_comboStep0 = comboStep;
comboStep = function (e, t, mv, last) {  // eslint-disable-line no-func-assign
  if (e?.isValid && now() < (states.get(e.id)?.w3NoStepUntil ?? 0)) return;  // a clash cut the string short
  try { if (mv && !mv.tp && !mv.stance && (mv.strong || last || mv.heavy) && w3MeleeClash(e, t, mv, last)) return; } catch (err) { warn("w3 melee clash", err); }
  return W3_comboStep0(e, t, mv, last);
};
// Pushed back along the ground (a draw): a short slide with dust, no stun.
function w3Slide(x, from, dist) {
  if (!alive(x)) return;
  const d = V.norm({ x: x.location.x - from.x, y: 0, z: x.location.z - from.z });
  const steps = 6, tri = (steps * (steps + 1)) / 2;
  if (isFighter(x)) { setPose(x, POSE.GUARD_BREAK); later(10, () => { if (x.isValid && now() >= state(x).busyUntil) setPose(x, 0); }); }
  every(1, steps, (i) => {
    if (!alive(x)) return false;
    try { x.tryTeleport(V.add(x.location, V.mul(d, (dist * (steps - i)) / tri)), { checkForBlocks: true, keepVelocity: false }); } catch (err) { return false; }
    fx(x.dimension, "aura", x.location, DUST, 0.9, 0.6, { count: 4 * fxLevel(), speed: 1 });
    if (i % 2 === 0) groundTear(x.dimension, x.location, 0.9);
  });
}
// The struggle. Beams and balls: the knot of energy sways between them, the losing side surges once, the winner drives
// it home and its attack goes through. Blows (fist / kick / blade): a short, readable lock with sparks, then the winner's
// blow lands. A draw: both attacks cancel in one big painted explosion and both fighters are thrown back.
startClash = function (A, B, opt = {}) {  // eslint-disable-line no-func-assign
  const a = A.e, b = B.e;
  if (!alive(a) || !alive(b) || a.dimension.id !== b.dimension.id) return false;
  if (!w3Solo(a)) return false;
  const dim = a.dimension;
  const fist = A.kind === "fist";
  const limbA = A.limb ?? (A.blade ? "blade" : "fist"), limbB = B.limb ?? (B.blade ? "blade" : "fist");
  const blade = fist && (limbA === "blade" || limbB === "blade"), kick = fist && limbA === "kick" && limbB === "kick";
  const sub = fist ? `${limbA}/${limbB}` : `${A.kind}/${B.kind}`;
  if (fist) {  // the two fighters meet face to face
    afterimage(a);
    const d = V.norm({ x: a.location.x - b.location.x, y: 0, z: a.location.z - b.location.z });
    try { a.tryTeleport(V.add(b.location, V.mul(d, blade ? 2.6 : 2.2)), { checkForBlocks: true, facingLocation: aim(b) }); } catch (err) { /* ignore */ }
  }
  const T = opt.ticks ?? (fist ? 14 + Math.floor(Math.random() * 7) : 34 + Math.floor(Math.random() * 12));
  const pA = clashOdds(A, B);
  const draw = Math.random() < w3DrawChance(A, B);
  const W = Math.random() < pA ? A : B, L = W === A ? B : A;
  const sgn = W === A ? 1 : -1;  // the knot moves toward b when A wins
  const gap = w3ClashScore(A) / w3ClashScore(B);
  LAST_CLASH = { at: now(), a: a.typeId, b: b.typeId, kind: `${A.kind}/${B.kind}`, sub, pA, gap: Math.round(gap * 1000) / 1000, pw: Math.round(powerOf(a) / Math.max(1, powerOf(b)) * 1000) / 1000, winner: draw ? null : W.e.typeId, done: false };
  CLASH_COUNT++;
  const rest = fist ? W3_CLASH.MELEE_REST : W3_CLASH.REST;
  for (const S of [A, B]) {
    const s = state(S.e), o = S === A ? b : a;
    s.clashUntil = now() + T + 6; s.nextClash = now() + T + rest; s.charging = undefined;
    if (fist) s.w3NoStepUntil = now() + T + 12;
    busy(s, T + 8); slow(S.e, T + 8, 255);
    face(S.e, aim(o));
    const limb = S === A ? limbA : limbB;
    setPose(S.e, S.kind === "beam" || S.kind === "ball" ? POSE.BEAM_FIRE : limb === "blade" ? POSE.CUT : limb === "kick" ? POSE.KICK_SIDE : 5);
    setExpr(S.e, 1, T + 6);
  }
  const ends = () => {
    if (!fist) return [handPos(a, b).pos, handPos(b, a).pos];
    const d = V.norm(V.sub(aim(b), aim(a)));
    const lo = kick ? -0.35 : 0;  // kicks meet lower
    return [V.up(V.add(aim(a), V.mul(d, 0.8)), lo), V.up(V.sub(aim(b), V.mul(d, 0.8)), lo)];
  };
  let [ha, hb] = ends();
  const knotAt = (k) => V.add(ha, V.mul(V.sub(hb, ha), k));
  let k0 = 0.5;
  if (opt.at) {
    const ab = V.sub(hb, ha), L2 = Math.max(0.01, ab.x * ab.x + ab.y * ab.y + ab.z * ab.z);
    k0 = clamp(((opt.at.x - ha.x) * ab.x + (opt.at.y - ha.y) * ab.y + (opt.at.z - ha.z) * ab.z) / L2, 0.15, 0.85);
  }
  let k = k0, knot = knotAt(k);
  const vf = [A, B].map((S, j) => {
    const h = j ? hb : ha;
    if (S.kind === "beam") return spawnVfx(dim, 0, h, { color: S.color, size: S.w * 0.85, dir: V.norm(V.sub(knot, h)), life: T + 60 });
    if (S.kind === "ball") return spawnVfx(dim, 1, knot, { color: S.color, size: Math.min(S.w, 4) * 0.5, life: T + 60 });
    return undefined;
  });
  const core = undefined;  // the user (2.9.8): no glowing 2D ball where the two attacks meet
  const floorY = Math.min(a.location.y, b.location.y);
  sound(dim, fist ? (blade ? "random.anvil_land" : "ab.impact") : "mob.wither.shoot", knot, 1.6, blade ? 1.4 : 0.6);
  fx(dim, "flash", knot, C.white, fist ? 2.2 : 3, 0.2); fx(dim, "shock_v", knot, C.white, fist ? 2.6 : 4, 0.3);
  // the user (2.9.4): no 2D shapes when two fighters' blows clash (the clash itself stays)
  if (!fist && opt.cinema !== false && Math.random() < 0.75) cinematicAt(dim, knot, T + 16, 9, knot);
  const n = Math.ceil(T / 2), ph = Math.random() * 6;
  const close = 1 - Math.abs(2 * pA - 1);  // 1 = dead even: more back and forth
  const release = () => {
    killVfx(core);
    for (const x of [a, b]) {
      if (!x.isValid) continue;
      const s = state(x);
      s.clashUntil = now();
      busy(s, x === W.e && !draw ? 8 : 4);
      later(8, () => { if (x.isValid && now() >= state(x).busyUntil) setPose(x, 0); });
    }
  };
  every(2, n + 1, (i) => {
    if (!alive(a) || !alive(b)) {
      for (const v of vf) killVfx(v);
      release(); LAST_CLASH.done = true;
      return false;
    }
    [ha, hb] = ends();
    const u = i / n;
    if (i < n) {
      // the knot sways back and forth (more of it the closer the two are), the losing side surges once, then the
      // winner drives it home; a draw stays locked in the middle
      const surge = u > 0.3 && u < 0.55 ? Math.sin(((u - 0.3) / 0.25) * Math.PI) * (0.12 + 0.12 * close) : 0;
      const drive = u < 0.65 ? 0.08 * u : 0.052 + Math.pow((u - 0.65) / 0.35, 2) * (fist ? 0.25 : 0.45);
      const sway = Math.sin(i * 1.1 + ph) * (0.04 + 0.04 * close) * (1 - u) + (Math.random() - 0.5) * 0.03;
      const kNew = clamp(k0 + sgn * (draw ? 0 : drive - surge) + sway, 0.08, 0.92);
      const pushed = kNew > k ? b : a, back = Math.abs(kNew - k);
      if (back > 0.012 && i % 2 === 0) {  // the side losing ground is shoved back, feet ploughing the floor
        const other = pushed === a ? b : a;
        const d = V.norm({ x: pushed.location.x - other.location.x, y: 0, z: pushed.location.z - other.location.z });
        try { pushed.tryTeleport(V.add(pushed.location, V.mul(d, Math.min(fist ? 0.3 : 0.5, 0.1 + back * 3))), { checkForBlocks: true, facingLocation: aim(other) }); } catch (err) { /* ignore */ }
        fx(dim, "aura", pushed.location, DUST, 0.9, 0.6, { count: 5 * fxLevel(), speed: 1 });
      }
      k = kNew; knot = knotAt(k);
      for (let j = 0; j < 2; j++) {
        const S = j ? B : A, v = vf[j], h = j ? hb : ha, limb = j ? limbB : limbA;
        if (S.kind === "beam" && v) {
          orientVfx(v, h, V.norm(V.sub(knot, h))); vset(v, "ab:len", clamp(V.dist(h, knot), 0, 80));
          if (i % 2 === 0) fx(dim, "orb", V.add(h, V.mul(V.sub(knot, h), Math.random())), S.color, S.w * 1.1, 0.25);
        } else if (S.kind === "ball" && v) {
          const away = V.norm(V.sub(h, knot));
          try { v.teleport(V.add(knot, V.mul(away, S.w * 0.35))); } catch (err) { /* ignore */ }
          vset(v, "ab:size", clamp(Math.min(S.w, 4) * 0.5 * VFX_SCALE * (S === W ? 1 + u * 0.3 : 1 - u * 0.25), 0, 40));
        } else if (i % 3 === 0) {  // fists / kicks / blades: the limbs keep driving in, strike after strike
          setPose(S.e, limb === "blade" ? (i % 6 ? POSE.CUT : 28) : limb === "kick" ? (i % 6 ? POSE.KICK_SIDE : POSE.KICK_FRONT) : (i % 6 ? 5 : 6));
        }
      }
      try { if (core && core.isValid) core.teleport(knot); } catch (err) { /* ignore */ }
      if (core) vset(core, "ab:size", clamp((0.5 + u * 1.8) * (1 + Math.sin(i * 2.3) * 0.15) * VFX_SCALE, 0, 40));
      const ca = i % 2 ? A.color : B.color;
      if (fist) {  // sparks at the meeting point: steel on steel, or the shock of two blows
        fx(dim, "flash", knot, C.white, 1.1 + u, 0.12);
        fx(dim, "streak", knot, blade ? C.kiYellow : ca, 1 + u * 0.6, 0.28, { count: Math.ceil((blade ? 9 : 5) * fxLevel()), speed: blade ? 10 : 7 });
        if (i % 2 === 1) sound(dim, blade ? "random.anvil_land" : "ab.impact", knot, 0.5 + u * 0.4, blade ? 1.5 + Math.random() * 0.3 : 0.8 + u * 0.4);
        if (i % 3 === 0) shake(dim, knot, 0.1 + u * 0.15, 0.2);
        return;
      }
      fx(dim, "flash", knot, C.white, 2 + u * 1.4, 0.15);
      fx(dim, "streak", knot, ca, 1.3 + u, 0.3, { count: Math.ceil((5 + u * 6) * fxLevel()), speed: 7 + u * 5 });
      if (i % 3 === 0) fx(dim, "shock_v", knot, ca, 2.5 + u * 2.5, 0.25);
      if (i % 4 === 0) ring(dim, { x: knot.x, y: floorY + 0.15, z: knot.z }, 1 + u * 4, C.white, 12, 0.3);
      if (i % 2 === 0) burst(dim, knot, ca, 6, 4 + u * 4, 0.35, 0.35);
      if (i % 4 === 1) shake(dim, knot, 0.12 + u * 0.3, 0.25);
      if (i % 3 === 0) sound(dim, "mob.blaze.shoot", knot, 0.7 + u, 0.5 + u * 0.7);
      if (i === Math.floor(n * 0.6)) {  // the ground under the knot gives way
        carve(dim, { x: knot.x, y: floorY - 0.5, z: knot.z }, 2.6, 40, Math.max(carvePower(a), carvePower(b)));
        fx(dim, "shock", { x: knot.x, y: floorY + 0.1, z: knot.z }, DUST, 7, 0.5);
      }
      return;
    }
    // ---- the end of the struggle
    LAST_CLASH.done = true;
    if (draw) {  // dead even: both attacks cancel in one big painted explosion, both fighters thrown back
      for (const v of vf) killVfx(v);
      killVfx(core);
      const big = fist ? 1 : 1.7;
      // the user (2.9.8): no 2D at all in a clash; the clash itself (flash, shock, push, sound) stays
      fx(dim, "flash", knot, C.white, 3.5 * big, 0.25); fx(dim, "shock", { x: knot.x, y: floorY + 0.1, z: knot.z }, C.white, 6 * big, 0.5);
      shake(dim, knot, 0.35 * big, 0.5); sound(dim, "random.explode", knot, 1.2 + 0.4 * big, fist ? 1.1 : 0.6);
      if (!fist) carve(dim, { x: knot.x, y: floorY - 0.5, z: knot.z }, 2.4, 40, Math.max(carvePower(a), carvePower(b)));
      // the blast catches both a little (a tenth of the other side's attack), then both are thrown back
      if (!fist) { deal(b, a, B.dmg * 0.1); deal(a, b, A.dmg * 0.1); }
      for (const [x, y] of [[a, b], [b, a]]) { w3Slide(x, y.location, fist ? 3.5 : 6); if (isFighter(x)) { const xs = state(x); xs.stunUntil = Math.max(xs.stunUntil, now() + 6); setExpr(x, 2, 10); } }
      release();
      return false;
    }
    sound(dim, "random.explode", knot, fist ? 0.9 : 1.4, fist ? 1.1 : 0.7); fx(dim, "flash", knot, C.white, fist ? 2.4 : 3.2, 0.2);
    const w = W.e, l = L.e, wi = W === A ? 0 : 1, wv = vf[wi], lv = vf[1 - wi];
    killVfx(lv); burst(dim, knot, L.color, 20, 6, 0.4, 0.5);
    const hw = wi === 0 ? ha : hb;
    if (W.kind === "beam" && wv) {  // the winner's beam surges through to the loser
      every(1, 3, (j) => { if (!alive(l)) return false; orientVfx(wv, hw, V.norm(V.sub(aim(l), hw))); vset(wv, "ab:len", clamp(V.dist(hw, aim(l)) * (j + 1) / 3 + 2, 0, 80)); });
      later(10, () => fadeVfx(wv, W.w * 0.85, 6));
    } else if (W.kind === "ball" && wv) {
      every(1, 4, (j) => { if (!alive(l)) return false; try { wv.teleport(V.add(knot, V.mul(V.sub(aim(l), knot), (j + 1) / 4))); } catch (err) { /* ignore */ } });
      later(5, () => killVfx(wv));
    }
    killVfx(core);
    later(fist ? 1 : 4, () => {
      if (!alive(l) || !w.isValid) return;
      if (W.kind === "fist") {
        const wl = wi === 0 ? limbA : limbB;
        face(w, aim(l)); setPose(w, wl === "blade" ? 28 : wl === "kick" ? POSE.KICK_SIDE : 6);
        impactFrame(w, l); deal(w, l, W.dmg * 1.2);
        fx(dim, "shock", l.location, W.color, 6, 0.5); burst(dim, aim(l), W.color, 24, 5, 0.45, 0.5);
        launch(w, l, 1.1);
      } else {
        explosion(w, aim(l), { radius: 2.5 + W.w * 0.8, dmg: W.dmg * 1.35, color: W.color, knock: 2.4, carve: Math.min(4, (W.carve ?? 1) + 1.5) });
      }
      if (alive(l) && isFighter(l)) { const ls = state(l); ls.stunUntil = Math.max(ls.stunUntil, now() + (fist ? 12 : 16)); setExpr(l, 2, 16); }
      if (w.isValid) setExpr(w, 1, 16);
    });
    release();
    return false;
  });
  return true;
};

// ---------------- 4. how much power a fighter reveals, by opponent
// Measured on what each side can reach against the other (best form up to W4's cap):
// - the WEAKER side (the other can reach 12%+ more) goes to its strongest form early: one step at a time, each one
//   held only for a moment (a gate form like Super Saiyan God a little longer), from the first seconds of the fight;
// - the STRONGER side (12%+ above) ramps up gradually, one form at a time, only when it is pushed: overtaken by the
//   opponent's current power (answered after a beat), or its health past the form's threshold while still not far
//   above the opponent's best. One fight in five it goes all out instead: at the first push it climbs every form;
// - CLOSE powers (within 12%) reveal step by step, back and forth: a side clearly behind in current power (8%+)
//   answers after a few seconds; otherwise a new form comes when the health threshold of the form is passed (held at
//   least ~7 s), or after a long even stalemate. The answer of one side usually puts the other behind, which answers
//   in turn later on, so the forms come out in alternation over the whole fight.
// Every step goes one form at a time (designed branches through nextForm), never above AB_FORM_CAP.
const W3_REVEAL = { EVEN: 1.12, BEHIND: 1.08, ALL_OUT: 0.2, HOLD_UNDER: 12, HOLD_GATE_UNDER: 50, HOLD_EVEN: 110, HOLD_OVER: 120, ANSWER_EVEN: [40, 70], ANSWER_OVER: [10, 30] };
let W3_REVEAL_LOG = null;  // tests: an array to push { t, id, vs, mode, from, to, why } into
function w3RevealMode(e, s, t, tick) {
  const key = t.id + ":" + (s.combatSince ?? 0);
  if (s.w3Rev?.key === key) return s.w3Rev;
  const pMine = w3CapPot(e, t), pTheirs = isFighter(t) ? w3CapPot(t, e) : powerOf(t);
  const rel = pMine / Math.max(1, pTheirs);
  const mode = rel < 1 / W3_REVEAL.EVEN ? "under" : rel > W3_REVEAL.EVEN ? "over" : "even";
  s.w3Rev = { key, mode, rel, pMine, pTheirs, allOut: mode === "over" && Math.random() < W3_REVEAL.ALL_OUT, pushed: false, behindSince: undefined };
  return s.w3Rev;
}
tryTransform = function (e, s, target, tick, defensive = false, stunned = false) {  // eslint-disable-line no-func-assign
  const def = FIGHTERS[e.typeId];
  if (!def) return false;
  const form = formOf(e);
  if (s.cloneUntil || form >= def.forms.length - 1 || def.thresholds[form] === undefined || tick < s.transformUntil ||
      s.busyUntil - tick > 4 || inClash(e) || !alive(target)) return false;
  const next = def.nextForm ? def.nextForm(form) : form + 1;
  if (next <= form || next >= def.forms.length || next > w3Cap(e, target)) return false;
  if (casualVs(e, target)) return false;  // far above everything the opponent can reach: no effort at all
  const R = w3RevealMode(e, s, target, tick);
  const power = powerOf(e), tPower = powerOf(target), hp = hpPct(e);
  const inForm = tick - (s.formSince ?? s.combatSince);
  const age = tick - s.combatSince;
  const thr = def.thresholds[form] + (defensive ? 0.12 : 0);
  const gate = !!def.forms[form]?.gate;
  // behind in CURRENT power: how long it has been so (the answer comes after a beat, not on the same tick)
  const behindBy = tPower / Math.max(1, power);
  if (behindBy > W3_REVEAL.BEHIND) R.behindSince ??= tick; else R.behindSince = undefined;
  const behindFor = R.behindSince === undefined ? 0 : tick - R.behindSince;
  const wait = (lo, hi) => (R.wait ??= lo + Math.floor(Math.random() * (hi - lo + 1)));  // the beat before an answer (drawn once per step)
  let urgent = false, go = false, why = "";
  if (R.mode === "under" || (R.mode === "over" && R.allOut && R.pushed) || behindBy > 1.5) {
    // the weaker side (or a fighter going all out, or one caught several forms behind): climb fast
    urgent = true;
    const hold = gate ? W3_REVEAL.HOLD_GATE_UNDER : W3_REVEAL.HOLD_UNDER;
    if (!defensive && !stunned && inForm < hold && hold - inForm <= 10 && age > 20) { s.climbAt = tick + hold - inForm; return false; }
    go = age > 20 && inForm >= hold;
    why = R.mode === "under" ? "weaker: all out early" : behindBy > 1.5 ? "far behind" : "all out";
  } else if (R.mode === "even") {
    const hold = gate ? Math.max(120, W3_REVEAL.HOLD_EVEN) : W3_REVEAL.HOLD_EVEN;
    if (behindFor > 0 && behindFor >= (behindBy > 1.25 ? Math.min(30, wait(...W3_REVEAL.ANSWER_EVEN)) : wait(...W3_REVEAL.ANSWER_EVEN)) && inForm >= 40) {
      go = true; urgent = behindBy > 1.25 || behindFor > 100; why = "even: answers";
    }
    else if (inForm >= hold && hp < thr && tick >= s.nextTransform) { go = true; why = "even: pushed"; }
    else if (inForm > 300 && tPower >= power * 0.95 && tick >= s.nextTransform) { go = true; why = "even: stalemate"; }
  } else {  // "over": the stronger side reveals only what it is pushed to
    const hold = gate ? 140 : W3_REVEAL.HOLD_OVER;
    const comfortable = power >= R.pTheirs * 1.2;
    if (behindBy > 0.92) R.closeSince ??= tick; else R.closeSince = undefined;  // overtaken, or about to be
    if (behindBy > 1.12 && inForm >= 12) { go = true; urgent = true; why = "stronger: overtaken"; }  // pushed hard: answers at once
    else if (R.closeSince !== undefined && tick - R.closeSince >= wait(...W3_REVEAL.ANSWER_OVER) && inForm >= 30) { go = true; urgent = behindBy > 1; why = "stronger: caught up"; }
    else if (inForm >= hold && hp < thr && (!comfortable || hp < 0.35) && tick >= s.nextTransform) { go = true; why = "stronger: pushed"; }
    if (go && R.allOut) { R.pushed = true; why = "stronger: goes all out"; }
  }
  if (defensive && !go) {  // a big attack coming: a step that is nearly due comes now, the aura takes the blow
    go = R.mode === "under" || behindFor > 20 || hp < thr;
    if (go) why = "defensive";
  }
  if (stunned && !urgent) return false;
  if (!go) {
    if (!defensive) s.wantFormAt = undefined;
    // an answer due in a moment (overtaken, the beat before it almost over): no new technique in between
    const due = R.wait === undefined ? undefined : R.mode === "over" && R.closeSince !== undefined && behindBy > 1 ? R.closeSince + R.wait
      : R.mode === "even" && R.behindSince !== undefined ? R.behindSince + R.wait : undefined;
    if (due !== undefined && due - tick <= 12 && due > tick) s.climbAt = due;
    return false;
  }
  const iq = iqOf(e);
  if (!defensive && !urgent && iq >= 5) {  // wait (a few seconds at most) for a safe moment
    const ts = isFighter(target) ? state(target) : undefined;
    const safe = !ts || tick < ts.stunUntil || ts.busyUntil - tick > 8 || V.dist(e.location, target.location) > 7 || hp < thr - 0.15;
    s.wantFormAt ??= tick;
    if (!safe && tick - s.wantFormAt < 20 + 6 * iq) return false;
  }
  s.wantFormAt = undefined;
  s.formSince = tick;
  R.behindSince = undefined; R.closeSince = undefined; R.wait = undefined;
  if (W3_REVEAL_LOG) W3_REVEAL_LOG.push({ t: tick, id: e.typeId, vs: target.typeId, mode: R.mode, from: form, to: next, why });
  const nf = def.forms[next];
  transform(e, s, next, nf.label, nf.aura ?? C.white, def.formSound[next]);
  return true;
};
globalThis.AB_W3 = { clash: W3_CLASH, reveal: W3_REVEAL, setRevealLog: (a) => { W3_REVEAL_LOG = a; } };
// ==== W3 end ====
// ==== W4 begin ====  Dragon Ball balance (docs/PLAN_NEXT.md section 6): the form cap, power numbers, Vegeta's Super
// Saiyan Blue Evolution, Jiren's full power, and Kestrel (an original Dragon Ball-tier fighter of this add-on)
// ---------------- the form cap
// Against anyone outside Dragon Ball (Rimuru excepted) the Dragon Ball fighters stop at the Super Saiyan God tier:
// Goku and Vegeta at Super Saiyan God, Gohan at Ultimate (no Beast), Gogeta at Super Saiyan (no Blue), Broly at Super
// Saiyan (no Legendary Full Power), Frieza at Golden (no Black), Goku Black before Rose, Jiren before Full Power.
// Against Dragon Ball fighters and against Rimuru they use every form they have. Beerus, Whis, Piccolo and Cell keep
// all their forms (Beerus and Whis are no transformers in that sense; Orange Piccolo and Cell never pass that tier).
// globalThis.AB_FORM_CAP(e, t) -> the highest form index e may use against t (99: no cap). The cap follows the
// current target; a fighter left above it (its Dragon Ball rival fell, a new opponent stepped in) powers down to it.
const W4G = G;  // the form test (named apart so tools/check_script.py reads each fighter's own block only)
const W4_DB = new Set(["ab:goku", "ab:vegeta", "ab:gohan", "ab:gogeta", "ab:broly", "ab:frieza", "ab:goku_black", "ab:jiren",
  "ab:beerus", "ab:whis", "ab:piccolo", "ab:cell", "ab:kestrel"]);
const W4_FULL_VS = new Set(["ab:rimuru_slime", "ab:rimuru_human", "ab:rimuru_demon_lord"]);  // DB fighters go all out against Rimuru
const W4_CAP = { "ab:goku": 4, "ab:vegeta": 3, "ab:gohan": 3, "ab:gogeta": 1, "ab:broly": 2, "ab:frieza": 1, "ab:goku_black": 0,
  "ab:jiren": 0, "ab:kestrel": 1 };
// who a target really is: a shadow clone or a summoned companion counts as the fighter it belongs to
function w4Principal(t) {
  if (!t || !t.isValid) return undefined;
  if (isFighter(t)) {
    const ow = state(t).owner;
    if (ow) { try { const o = world.getEntity(ow); if (o && o.isValid) return o; } catch (err) { /* ignore */ } }
    return t;
  }
  const p = isPet(t) ? PETS.get(t.id) : undefined;
  if (p) { try { const o = world.getEntity(p.ownerId); if (o && o.isValid) return o; } catch (err) { /* ignore */ } }
  return t;
}
const w4Unlocks = (t) => !!t && (W4_DB.has(t.typeId) || W4_FULL_VS.has(t.typeId));
globalThis.AB_FORM_CAP = (e, t) => {
  const cap = e ? W4_CAP[e.typeId] : undefined;
  if (cap === undefined) return 99;
  const p = w4Principal(t);
  if (!p || !isFighter(p)) return 99;   // no opponent, or a player / plain mob: the cap is about the other fighters
  return w4Unlocks(p) ? 99 : cap;
};
const w4CapOf = (e, t) => { try { return globalThis.AB_FORM_CAP?.(e, t) ?? 99; } catch (err) { return 99; } };
// any enemy fighter close by that unlocks the full forms (a Dragon Ball rival or Rimuru still in the fight)
function w4UnlockNear(e) {
  const team = teamOf(e);
  if (!team) return false;
  let list = [];
  try { list = e.dimension.getEntities({ location: e.location, maxDistance: 48, tags: [enemyOf(team)] }); } catch (err) { return false; }
  return list.some((o) => o.id !== e.id && alive(o) && w4Unlocks(w4Principal(o)));
}
// Powering down to the cap: the aura of the higher form fades, the hair/colour goes back, no scream, no crater.
function w4PowerDown(e, s, to) {
  const def = FIGHTERS[e.typeId], dim = e.dimension, from = formOf(e);
  const c = def.forms[to]?.aura ?? C.white;
  try { e.triggerEvent(`ab:form_${to}`); } catch (err) { warn("w4down", err); return; }
  s.formSince = now(); s.nextTransform = now() + (def.transformCd ?? 160); s.transformUntil = now() + 10;
  if (def.ego !== undefined && from === def.ego) s.ego = 0;   // Ultra Ego / Broly's rage: gone with the form
  s.kaiokenUntil = 0;
  fx(dim, "aura", e.location, def.forms[from]?.aura ?? C.white, 1.0, 0.5, { count: 8 * fxLevel(), speed: 0.6 });
  fx(dim, "shock", V.up(e.location, 0.1), c, 4, 0.4);
  sound(dim, "beacon.deactivate", e.location, 0.8, 1.0);
}
// tryTransform: never a step above the cap; a fighter above it (for long enough) comes back down to it
const w4TryTransform = tryTransform;
tryTransform = function (e, s, target, tick, defensive = false, stunned = false) {  // eslint-disable-line no-func-assign
  const def = FIGHTERS[e.typeId];
  if (def && W4_CAP[e.typeId] !== undefined && !(isBoss(e))) {
    const cap = w4CapOf(e, target), form = formOf(e);
    if (form > cap) {
      // above the cap against this target: wait about two seconds (a Dragon Ball rival may only be a step away),
      // then, with no Dragon Ball fighter or Rimuru left in the fight nearby, power down to the cap
      s.w4OverSince ??= tick;
      if (tick - s.w4OverSince >= 40 && tick >= s.busyUntil && !inClash(e) && !s.cloneUntil && !w4UnlockNear(e)) {
        s.w4OverSince = undefined;
        w4PowerDown(e, s, Math.max(0, cap));
        return true;
      }
      return false;
    }
    s.w4OverSince = undefined;
    const next = def.nextForm ? def.nextForm(form) : form + 1;
    if (next > cap) return false;
    // Between Dragon Ball rivals (and against Rimuru): far behind the opponent's CURRENT form (1.25x or more), the climb
    // is quick - each form still flares and is seen for a moment (~1.5 s) - instead of a five-second duel in every form
    // while the stronger one beats it down (base Goku facing Jiren's 480 died before his Super Saiyan God)
    if (w4Unlocks(w4Principal(target)) && alive(target) && next < def.forms.length && !s.cloneUntil && !inClash(e) &&
        tick >= s.transformUntil && s.busyUntil - tick <= 4 && tick - s.combatSince > 20 &&
        tick - (s.formSince ?? s.combatSince) >= 30 && powerOf(target) >= 1.25 * powerOf(e)) {
      s.wantFormAt = undefined; s.formSince = tick;
      const nf = def.forms[next];
      transform(e, s, next, nf.label, nf.aura ?? C.white, def.formSound?.[next]);
      return true;
    }
  }
  return w4TryTransform(e, s, target, tick, defensive, stunned);
};
// transform itself refuses a climb above the cap against the nearest enemy (other paths: a W3 power reveal, scripted
// climbs); the boss of a boss fight is exempt (boss mode is its own challenge)
const w4Transform = transform;
transform = function (e, s, to, label, color, extraSound) {  // eslint-disable-line no-func-assign
  if (e && e.isValid && W4_CAP[e.typeId] !== undefined && to > formOf(e) && !isBoss(e)) {
    const team = teamOf(e);
    const t = team ? nearestEnemy(e, team, 48) : undefined;
    if (to > w4CapOf(e, t)) return;
  }
  return w4Transform(e, s, to, label, color, extraSound);
};
// ---------------- power numbers (the Dragon Ball rules)
// Inside Dragon Ball the order stays: Jiren's Full Power (870) is under Ultra Ego Vegeta (960, up to +10% ego) and
// Ultra Instinct Goku (1100); Beerus (3400) and Whis stay far above everyone. Capped forms still beat every fighter
// outside Dragon Ball (the strongest there: Baryon Naruto 290, Ten-Tails Madara 260; Rimuru does not count), so the two
// Dragon Ball fighters whose capped form sat at that level get more: Goku Black's base (300, a tie with Baryon Naruto)
// and Cell (his Super Perfect form was 290). Goku Black in base form fought Super Saiyan Blue Goku evenly (Future Trunks
// arc): 440 keeps his Rose (630) at about Blue.
GOKU.forms[6].power = 1100;
JIREN.forms[1].power = 870;
GOKU_BLACK.forms[0].power = 440;
for (const [i, p] of [[0, 200], [1, 270], [2, 340], [3, 400]]) if (CELL.forms[i]) CELL.forms[i].power = p;
potentialCache.clear();

// ---------------- Vegeta: Super Saiyan Blue Evolution (Tournament of Power): between Blue and Ultra Ego (index 5;
// Ultra Ego moves to 6). Darker, deeper blue hair, a deep-blue aura crackling with electricity.
C.ssbe = { red: 0.1, green: 0.3, blue: 0.94 };      // the deep royal blue of the Evolution aura
C.ssbeBolt = { red: 0.62, green: 0.86, blue: 1 };   // the pale-blue sparks running through it
SLOT.set(C.ssbe, 5);
if (VEGETA.forms[5]?.label !== "Super Saiyan Blue Evolution") {
  VEGETA.forms.splice(5, 0, { label: "Super Saiyan Blue Evolution", power: 760, aura: C.ssbe });
  VEGETA.thresholds = [0.88, 0.75, 0.6, 0.45, 0.38, 0.3];
  VEGETA.formSound.splice(5, 0, "beacon.power");
  TRANSFORM_LINES["ab:vegeta"].splice(5, 0, "§9§lI'm going past my limits... §1§lSuper Saiyan Blue Evolution! §7— lightning in a deep-blue aura");
  VEGETA.ego = 6;   // the ego that grows with every blow he takes belongs to Ultra Ego (now index 6)
  // every check of a form index in his kit, moved with the new form: Ultra Ego techniques 5 -> 6; Dirty Fireworks (any
  // Super Saiyan form, Ultra Ego too) and Forced Spirit Fission (Blue) take the Evolution as well; the >= 4 checks
  // (Blue and up: Final Galick Cannon, Galaxy Breaker, Final Impact, Gamma Burst Flash) already cover it
  const vf = (id, cond) => { const a = VEGETA.abilities.find((x) => x.id === id); if (a) a.cond = cond; };
  vf("egorush", W4G(6)); vf("hakai", W4G(6)); vf("dirtyfireworks", W4G(1, 2, 3, 4, 5, 6)); vf("spiritfission", W4G(4, 5));
}
VEGETA.forms[6].power = 960;
potentialCache.clear();
// Final Flash at full power (the Evolution's signature in the Tournament of Power, against Toppo's destruction energy):
// a longer charge, arms thrown wide in a storm of blue sparks, then the widest yellow-white beam he has
VEGETA.abilities.push({ id: "finalflashmax", label: "Final Flash (Full Power)", cd: 700, cost: 480, min: 6, max: 50, weight: 6, cond: W4G(5),
  run(e, s, t) {
    busy(s, 80); face(e, aim(t)); setPose(e, 27); announce(e, "§9§lThis is my full power... §e§lFINAL...");
    const dim = e.dimension;
    sound(dim, "beacon.activate", e.location, 2, 0.6);
    chargeOrb(e, t, 52, C.flash, 0.5, 2.6, 27);
    every(4, 12, (i) => {
      if (!e.isValid) return false;
      burst2d(dim, V.up(e.location, 1.1), i % 2 ? C.ssbe : C.ssbeBolt, 1.6 + i * 0.12);
      if (i % 3 === 0) ring2d(dim, e.location, C.ssbe, 2.5 + i * 0.4);
      saiyanLightning(e, C.ssbeBolt); saiyanLightning(e, C.ssbe);
    });
    later(38, () => { if (e.isValid) setPose(e, POSE.FF_FIRE); });
    later(52, () => {
      if (!e.isValid) return;
      if (alive(t)) face(e, aim(t));
      announce(e, "§e§lFLAAASH!!");
      shake(dim, e.location, 0.8, 0.8);
      fx(dim, "flash", V.up(e.location, 1.2), C.white, 5, 0.3);
      beam(e, alive(t) ? t : e, { color: C.flash, width: 4.0, length: 52, dmg: 190 * powerOf(e) / 100, carve: 3, blast: 7, ticks: 12, pitch: 0.5 });
      later(28, () => setPose(e, 0));
    });
  } });

// ---------------- auras: the Evolution's electricity, and Jiren's full-power aura
// Jiren at full power: a real red energy aura (the ab:aura wisps every fighter's aura is made of), thick and burning
// right round his body every tick, with a red glow licking up from the ground, not a colour painted on the model.
C.jirenAura = { red: 0.93, green: 0.11, blue: 0.09 };   // the red-orange of his aura in the anime
C.jirenCore = { red: 1, green: 0.42, blue: 0.24 };      // its brighter heart
const w4Aura = aura;
aura = function (e, s, def) {  // eslint-disable-line no-func-assign
  w4Aura(e, s, def);
  const fNow = formOf(e);
  if (e.typeId === "ab:vegeta" && fNow === 5) {
    if (Math.random() < 0.55) fx(e.dimension, "aura", e.location, C.ssbe, 1.0, 0.5, { count: 2, speed: 1.2 });
    if (Math.random() < 0.5) saiyanLightning(e, C.ssbeBolt);
  }
  if (e.typeId === "ab:jiren" && fNow === 1) {
    fx(e.dimension, "aura", e.location, C.jirenAura, 1.25, 0.6, { count: 3, speed: 1.4 });
    if (Math.random() < 0.5) fx(e.dimension, "aura", e.location, C.jirenCore, 0.9, 0.45, { count: 2, speed: 1.0 });
    if (Math.random() < 0.18) fx(e.dimension, "streak", V.up(e.location, 0.2), C.jirenAura, 0.9, 0.35, { count: 3, speed: 2 });
  }
};
// ---------------- Kestrel, "the Last Marksman" (an original fighter of this add-on; tools/w4_db.py): the last of a
// people of sharpshooters. He keeps his distance and fires ki bullets from his fingertips; his hawk-lens (a golden
// monocle over his left eye) reads a target's ki from across the arena. Dragon Ball power tier: base about base
// Goku/Vegeta's level of fight, Lens Unsealed at the Super Saiyan God tier (his cap against non-Dragon Ball fighters),
// Last Flight above it (only against Dragon Ball fighters and Rimuru).
C.kestrel = { red: 0.16, green: 0.86, blue: 0.78 };   // his teal ki
C.kestrelLens = { red: 1, green: 0.77, blue: 0.19 };   // the lens' gold glare
SLOT.set(C.kestrel, 16);
const KESTREL = {
  name: "Kestrel", color: "§3", energy: 1400, regen: 24, energyName: "§3KI",
  dodge: (e) => [0.14, 0.17, 0.2][formOf(e)] ?? 0.14,
  forms: [{ label: "Marksman", power: 300 }, { label: "Lens Unsealed", power: 470, aura: C.kestrel },
    { label: "Last Flight", power: 760, aura: { red: 0.7, green: 1, blue: 0.95 } }],
  thresholds: [0.8, 0.45], transformCd: 120, formSound: [null, "beacon.power", "mob.wither.spawn"],
  abilities: [
    { id: "hawkshot", label: "Hawk-Lens Shot", cd: 200, cost: 140, min: 8, max: 60, weight: 7,
      run(e, s, t) {  // he stands still, the lens glints gold on the target, then one needle of ki from his fingertip
        busy(s, 24); face(e, aim(t)); setPose(e, POSE.FINGER); announce(e, "§3§lLocked on.");
        const dim = e.dimension;
        fx(dim, "flash", V.up(e.location, 1.7), C.kestrelLens, 0.8, 0.2);
        if (alive(t)) { ring2d(dim, t.location, C.kestrelLens, 1.4); burst2d(dim, aim(t), C.kestrelLens, 0.7); }
        later(12, () => {
          if (!e.isValid) return;
          if (alive(t)) face(e, aim(t));
          const f = formOf(e);
          beam(e, alive(t) ? t : e, { color: C.kestrel, width: 0.45 + 0.15 * f, length: 62, dmg: 70 * powerOf(e) / 100, carve: 0, blast: 1.6, ticks: 3, pitch: 1.8 });
          later(10, () => { if (e.isValid) setPose(e, 0); });
        });
      } },
    { id: "rapidfire", label: "Rapid Ki Bullets", cd: 110, cost: 70, min: 3, max: 40, weight: 6,
      run(e, s, t) {  // finger-gun bullets, one after the other, too fast to count
        busy(s, 22); setPose(e, POSE.VOLLEY); announce(e, "§3§lRapid fire!");
        every(2, 9, () => {
          if (!alive(t) || !e.isValid) return false;
          face(e, aim(t));
          const { pos, dir } = handPos(e, t);
          projectile(e, pos, V.norm(V.add(dir, { x: (Math.random() - 0.5) * 0.08, y: (Math.random() - 0.5) * 0.06, z: (Math.random() - 0.5) * 0.08 })),
            { speed: 2.4, maxDist: 44, radius: 0.8, size: 0.35, color: C.kestrel, core: C.white, explode: { radius: 1.0, dmg: 6 * powerOf(e) / 100, color: C.kestrel, knock: 0.3 } });
          sound(e.dimension, "mob.blaze.shoot", pos, 0.4, 2);
        });
        later(22, () => { if (e.isValid) setPose(e, 0); });
      } },
    { id: "fallback", label: "Fall Back and Fire", cd: 160, cost: 60, min: 0, max: 5, weight: 6,
      run(e, s, t) {  // too close for a marksman: a burst at the feet, a leap back, a shot before he lands
        busy(s, 16); announce(e, "§3§lToo close.");
        const dim = e.dimension;
        burst2d(dim, V.up(e.location, 0.3), C.kestrel, 1.6); ring2d(dim, e.location, C.kestrel, 2.5);
        hitArea(e, V.up(e.location, 0.8), 2.5, 10 * powerOf(e) / 100, new Set(), { knock: 1.6, lift: 0.3 });
        if (alive(t)) { const away = V.norm({ x: e.location.x - t.location.x, y: 0, z: e.location.z - t.location.z }); try { e.applyImpulse({ x: away.x * 1.6, y: 0.5, z: away.z * 1.6 }); } catch (err) { /* ignore */ } }
        later(8, () => {
          if (!e.isValid || !alive(t)) return;
          face(e, aim(t)); setPose(e, POSE.FINGER);
          const { pos, dir } = handPos(e, t);
          projectile(e, pos, dir, { speed: 2.2, maxDist: 40, radius: 1, size: 0.6, color: C.kestrel, core: C.white, explode: { radius: 1.6, dmg: 16 * powerOf(e) / 100, color: C.kestrel, knock: 1 } });
          later(8, () => { if (e.isValid) setPose(e, 0); });
        });
      } },
    SIG.ball("scatter", "Scatter Volley", { say: "§3§lNowhere to hide.", color: C.kestrel, count: 8, size: 0.6, dmg: 9, spread: 5, homing: true, speed: 1.6, charge: 8, cd: 260, cost: 160, pose: POSE.VOLLEY }),
    SIG.beam("lensburst", "Lens Burst Cannon", { cond: W4G(1, 2), say: "§6§lThe lens sees everything... §3§lFIRE!", color: C.kestrel, aura: C.kestrel, width: 1.8, dmg: 110, charge: 14, cd: 420, cost: 300, pose: POSE.FINGER, fire: POSE.FINGER }),
    { id: "lastshot", label: "Last Flight: Final Bullet", cd: 700, cost: 420, min: 6, max: 60, weight: 6, cond: W4G(2),
      run(e, s, t) {  // all that is left of his people's ki in one bullet: a long aim, a gold reticle, then the shot
        busy(s, 44); face(e, aim(t)); setPose(e, POSE.FINGER); announce(e, "§f§lFor all of them... §3§lFINAL BULLET.");
        const dim = e.dimension;
        sound(dim, "beacon.activate", e.location, 1.5, 1.4);
        every(4, 7, (i) => { if (alive(t)) ring2d(dim, t.location, C.kestrelLens, 3 - i * 0.35); if (e.isValid) burst2d(dim, V.up(e.location, 1.6), C.kestrel, 0.6 + i * 0.12); });
        later(30, () => {
          if (!e.isValid) return;
          if (alive(t)) face(e, aim(t));
          shake(dim, e.location, 0.5, 0.4);
          beam(e, alive(t) ? t : e, { color: C.kestrel, width: 1.3, length: 64, dmg: 170 * powerOf(e) / 100, carve: 2, blast: 5, ticks: 4, pitch: 1.5 });
          later(12, () => { if (e.isValid) setPose(e, 0); });
        });
      } },
    SIG.rush("talonrush", "Talon Rush", { cond: W4G(2), say: "§b§lLast Flight!", color: C.kestrel, hits: 6, dmg: 8, finisher: 30, cd: 240, cost: 160, poses: [5, 6, 9, 5, 6, 10] }),
  ],
};
FIGHTERS["ab:kestrel"] = KESTREL;
V21B_EGGS.push("ab:kestrel_spawn_egg");
IQ["ab:kestrel"] = 8;
TRANSFORM_LINES["ab:kestrel"] = [null, "§6§l(the hawk-lens burns gold) §3§lLens... unsealed.", "§f§lThis is the last flight of my people. §7— every drop of his ki burns at once"];
COMBOS["ab:kestrel"] = [["jab_l", "jab_r", "kick_r"], ["jab_r", "kick_l", "rush"], ["kick_r", "jab_l", "upper"]];
HIT_COLOR["ab:kestrel"] = C.kestrel;
VICTORY["ab:kestrel"] = 0;
ENTRANCE["ab:kestrel"] = 21;
ENTRANCE_LINES["ab:kestrel"] = "§3§lI never miss twice. §7— Kestrel, the Last Marksman";
KI_CHARGERS.add("ab:kestrel");
// ==== W4 end ====
// ==== W1 begin ====  hit sparks on every melee blow, new punch / kick combos, the Black Flash rule
// --- 1. Hit sparks (tools/hitfx.py): one entity type per design (P1..P5, P-light, P-heavy, kicks K1..K4 front / side,
// the Black Flash). Each draws like the proven 2D effects (entity_alphatest, int properties, a default that draws with
// no value at all) and plays its own flipbook from query.life_time (one frame = one tick, 50 ms). The script puts it
// on the contact point (the fist, the foot, the blade tip, on the side of the target the blow came from), turns it to
// the nearest player and rolls the directional ones so the blast follows the blow.
const HFX = {};
for (const k of ["p1", "p2", "p3", "p4", "p5", "pl", "ph", "k1f", "k1s", "k2f", "k2s", "k3f", "k3s", "k4f", "k4s", "bf"]) { HFX[k] = "ab:hitfx_" + k; IGNORE_TYPES.add(HFX[k]); }
const HFX_FRAMES = { p1: 6, p2: 6, p3: 6, p4: 6, p5: 7, pl: 5, ph: 7, k1f: 6, k1s: 6, k2f: 7, k2s: 7, k3f: 6, k3s: 6, k4f: 6, k4s: 6, bf: 8 };
const HFX_AIMED = new Set(["p4", "k1f", "k1s", "k2f", "k2s", "k3f", "k3s", "k4f", "k4s"]);  // blast drawn toward +x: rolled along the blow
const HFX_RISE = new Set(["k1s", "k2s", "k3s", "k4s"]);  // drawn rising 30 degrees (a roundhouse up the kick arc)
const HFX_CAP = 28;
const hfxLive = new Map();  // id -> entity
// the attacker's energy colour on the outer layer: 0 white, 1 gold, 2 red, 3 purple, 4 blue (green and black stay white)
function hfxTint(c) {
  if (!c) return 0;
  const r = c.red, g = c.green, b = c.blue, mx = Math.max(r, g, b), mn = Math.min(r, g, b);
  if (mx < 0.3 || mx - mn < 0.2) return 0;
  const d = mx - mn;
  let h = mx === r ? ((g - b) / d) % 6 : mx === g ? (b - r) / d + 2 : (r - g) / d + 4;
  h = (h * 60 + 360) % 360;
  if (h < 18 || h >= 335) return 2;
  if (h < 70) return 1;
  if (h < 170) return 0;
  if (h < 255) return 4;
  return 3;
}
function hfxViewer(dim, at) {
  try { const p = dim.getPlayers({ location: at, maxDistance: 64, closest: 1 })[0]; if (p) return p.getHeadLocation(); } catch (e) { /* ignore */ }
  return undefined;
}
// hitSpark(dim, "p1", contact point, direction of the blow, { color, size })
function hitSpark(dim, kind, at, hitDir, o = {}) {
  const type = HFX[kind];
  if (!type || !dim) return undefined;
  if (hfxLive.size >= HFX_CAP) { for (const [id, v] of hfxLive) { if (!v.isValid) hfxLive.delete(id); } if (hfxLive.size >= HFX_CAP) return undefined; }
  if (kind !== "bf" && fxLevel() < 1 && Math.random() < 0.35) return undefined;
  const h = V.norm(hitDir && V.len(hitDir) > 0.01 ? hitDir : { x: 0, y: 0, z: 1 });
  // on the struck face of the body, where the blow landed (the side facing the attacker), never moved toward a viewer:
  // someone standing behind the target does not see it, the body hides it, as it should. The sprite itself is a
  // billboard turned to each client's own camera (tools/hitfx.py); only its roll comes from here.
  const dir = V.mul(h, -1);
  const pos = V.add(at, V.mul(dir, 0.12 * (o.depth ?? 1) * Math.sqrt(o.size ?? 1)));  // the user: on the body, not floating out
  let roll = Math.random() * 360;
  if (HFX_AIMED.has(kind)) {  // the blow projected on the picture plane: screen right r, screen up u
    const hz = Math.hypot(dir.x, dir.z);
    const r = hz > 0.05 ? { x: dir.z / hz, y: 0, z: -dir.x / hz } : { x: 1, y: 0, z: 0 };
    const u = V.norm({ x: -dir.y * dir.x, y: 1 - dir.y * dir.y, z: -dir.y * dir.z });
    const sx = h.x * r.x + h.z * r.z, sy = h.x * u.x + h.y * u.y + h.z * u.z;
    if (Math.hypot(sx, sy) < 0.2) roll = (Math.random() - 0.5) * 40;
    else {
      const th = (Math.atan2(sy, sx) * 180) / Math.PI;  // counter-clockwise from screen right
      roll = -(HFX_RISE.has(kind) && Math.abs(th) > 90 ? th - 60 : th);  // ab:rl turns clockwise; a rising kick still rises going left
    }
    roll += (Math.random() - 0.5) * 16;
  }
  roll = Math.round(((roll % 360) + 540) % 360 - 180);
  const skin = kind === "bf" ? 0 : hfxTint(o.color);
  const sz = Math.round(clamp((o.size ?? 1) * 7, 3, 400));  // the user: a bit smaller (was x10)
  try {
    const v = dim.spawnEntity(type, pos);
    const put = () => { vset(v, "ab:skin", skin); vset(v, "ab:sz", sz); vset(v, "ab:rl", roll); };
    put();
    try { v.teleport(pos, { rotation: { x: 0, y: 0 } }); } catch (e) { /* ignore */ }
    later(1, put);  // a value set in the very tick an entity appears can be missed
    hfxLive.set(v.id, v);
    later(HFX_FRAMES[kind] + 3, () => { hfxLive.delete(v.id); try { if (v.isValid) v.remove(); } catch (e) { /* ignore */ } });
    return v;
  } catch (e) { warn("hitSpark", e); return undefined; }
}
const hfxScale = (e) => { try { return clamp(e.getComponent("minecraft:scale")?.value ?? 1, 0.4, 6); } catch (err) { return 1; } };
// Where a blow lands on the target: y = height on its body (0 feet .. 1 top of the head), side = which of the
// attacker's limbs (+1 right, -1 left), lift = the blow's own direction (+1 rising, -1 driving down).
function hfxContact(e, t, y = 0.7, side = 0, lift = 0) {
  const tl = t.location, el = e.location;
  let top = 1.9;
  try { top = (t.getHeadLocation().y - tl.y) + 0.25 * hfxScale(t); } catch (err) { /* ignore */ }
  const f = V.norm({ x: el.x - tl.x, y: 0, z: el.z - tl.z });  // from the target toward the attacker
  const right = { x: f.z, y: 0, z: -f.x };  // the attacker's right (he faces -f)
  const ts = hfxScale(t);
  const j = () => (Math.random() - 0.5) * 0.12 * ts;
  const at = V.add(V.add(V.up(tl, top * y + j()), V.mul(f, 0.22 * ts)), V.mul(right, side * 0.08 * ts + j()));
  const hit = V.norm({ x: -f.x, y: lift * 0.9, z: -f.z });
  return { at, hit };
}
// How each pose lands: k = spark kind ("punch" rotates P1-P3), y = height on the target, s = limb side, l = lift.
// Shared strikes (combat_anims), the MOVES-C kicks and heavy strikes, the v2.1 fighters' blows and W1's new combos.
const HIT_INFO = {
  5: { k: "punch", y: 0.78, s: 1 }, 6: { k: "punch", y: 0.78, s: -1 }, 7: { k: "k4f", y: 0.5, s: 1 }, 8: { k: "k4s", y: 0.76, s: 1 },
  9: { k: "p4", y: 0.82, s: 1, l: 1 }, 10: { k: "k2f", y: 0.86, s: 0, l: -1 }, 11: { k: "rush", y: 0.7 }, 12: { k: "k4s", y: 0.76, s: -1 },
  13: { k: "p4", y: 0.7, s: 1 }, 14: { k: "rush", y: 0.7 }, 16: { k: "ph", y: 0.6 }, 17: { k: "k4s", y: 0.7, s: 1 },
  19: { k: "blade", y: 0.7, s: 1 }, 28: { k: "blade", y: 0.7, s: -1 }, 31: { k: "punch", y: 0.8, s: 1 }, 33: { k: "p2", y: 0.6, s: -1 },
  37: { k: "bladeH", y: 0.8, l: -1 }, 38: { k: "blade", y: 0.62, s: 1 }, 40: { k: "p2", y: 0.6, s: -1 }, 41: { k: "p4", y: 0.66, s: 1 },
  43: { k: "blade", y: 0.6, s: 1, l: 1 }, 44: { k: "bladeRush", y: 0.65 }, 45: { k: "blade", y: 0.6, s: 1 }, 57: { k: "pl", y: 0.75, s: 1 },
  58: { k: "pl", y: 0.75, s: -1 }, 60: { k: "bladeH", y: 0.7 }, 61: { k: "bladeH", y: 0.8, l: -1 }, 62: { k: "blade", y: 0.65 },
  65: { k: "p4", y: 0.76, s: 1 }, 70: { k: "p4", y: 0.66, s: 1 }, 71: { k: "blade", y: 0.65 }, 73: { k: "punch", y: 0.75, s: 1 },
  76: { k: "p4", y: 0.7 }, 102: { k: "blade", y: 0.6 }, 103: { k: "blade", y: 0.6 }, 106: { k: "punch", y: 0.75, s: 1 },
  107: { k: "punch", y: 0.75, s: -1 }, 113: { k: "k1s", y: 0.5, s: 1, l: 1 }, 114: { k: "p4", y: 0.85, l: -1 }, 117: { k: "punch", y: 0.75, s: 1 },
  118: { k: "punch", y: 0.75, s: -1 }, 122: { k: "blade", y: 0.6 }, 123: { k: "blade", y: 0.6 }, 126: { k: "blade", y: 0.6 },
  127: { k: "punch", y: 0.75, s: 1 }, 128: { k: "punch", y: 0.75, s: -1 }, 129: { k: "rush", y: 0.7 }, 135: { k: "blade", y: 0.62 },
  136: { k: "blade", y: 0.62 }, 142: { k: "blade", y: 0.65 }, 143: { k: "blade", y: 0.65 },
  200: { k: "ph", y: 0.72, s: 1 }, 201: { k: "bladeH", y: 0.75, s: 1 }, 202: { k: "bladeH", y: 0.8, l: -1 }, 203: { k: "k4f", y: 0.55, s: 1 },
  204: { k: "k2f", y: 0.6, s: 1 }, 205: { k: "k4f", y: 0.55, s: 1 }, 206: { k: "k2f", y: 0.6, s: 1 }, 207: { k: "blade", y: 0.7, s: 1 },
  208: { k: "blade", y: 0.6, l: 1 }, 209: { k: "blade", y: 0.6 }, 210: { k: "blade", y: 0.62 }, 211: { k: "bladeH", y: 0.8, l: -1 },
  212: { k: "bladeRush", y: 0.65 },
};
for (const p of [148, 149, 150, 151, 152, 153, 154, 155, 156, 162, 163]) HIT_INFO[p] = { k: "blade", y: 0.65 };
const W1_KICKERS = new Set();  // fighters who fight with their legs only (every plain blow is a kick)
const W1_AIRKICK = new Set(["ab:deku"]);  // their kicks push the air (K3 rings now and then)
const hfxLastPunch = new Map(), hfxLastRush = new Map();
function hfxKind(e, t, info, strong) {
  let k = info.k;
  if (k === "punch") {
    if (strong) return "p4";
    const prev = hfxLastPunch.get(e.id);
    const pick = ["p1", "p2", "p3"].filter((x) => x !== prev);
    k = pick[Math.floor(Math.random() * pick.length)];
    hfxLastPunch.set(e.id, k);
    return k;
  }
  if (k === "rush" || k === "bladeRush") {  // a rapid flurry: one P5 (three stars) every few blows, light pops between
    const key = e.id + ">" + t.id, last = hfxLastRush.get(key) ?? -99;
    if (now() - last >= 6) { hfxLastRush.set(key, now()); return "p5"; }
    return "pl";
  }
  if (k === "blade") return strong ? "p4" : "p3";
  if (k === "bladeH") return "p4";
  if (k[0] === "k" && W1_AIRKICK.has(e.typeId) && Math.random() < 0.3) return k.endsWith("s") ? "k3s" : "k3f";
  return k;
}
const hfxSize = (kind, t) => Math.sqrt(hfxScale(t)) * (kind === "ph" ? 1.1 : 1);
const hfxMark = new Map();  // "attacker>target" -> tick of the last spark (one spark per blow, whichever hook sees it first)
// The spark of one blow, from the attacker's current pose (or a given kind).
function meleeSpark(e, t, o = {}) {
  if (!e?.isValid || !t?.isValid) return undefined;
  const key = e.id + ">" + t.id;
  if (hfxMark.get(key) === now() && !o.force) return undefined;
  let pose = 0;
  try { pose = e.getProperty("ab:pose") ?? 0; } catch (err) { /* ignore */ }
  let info = o.info ?? HIT_INFO[pose];
  if (!info) {
    const cat = W1_KICKERS.has(e.typeId) ? "kick" : mcCat(e.typeId);
    info = cat === "kick" ? { k: Math.random() < 0.5 ? "k4f" : "k4s", y: 0.6, s: 1 } : cat === "fist" ? { k: "punch", y: 0.76, s: Math.random() < 0.5 ? 1 : -1 } : { k: "blade", y: 0.66, s: 1 };
  }
  if (pose === 1 && !o.info && mcCat(e.typeId) === "fist") return undefined;  // pose 1 is a beam, except the swordsmen's X cut
  const kind = o.kind ?? hfxKind(e, t, info, o.strong);
  const { at, hit } = hfxContact(e, t, info.y, info.s ?? 0, info.l ?? 0);
  hfxMark.set(key, now());
  if (hfxMark.size > 400) hfxMark.clear();
  return hitSpark(t.dimension, kind, at, hit, { color: o.color ?? HIT_COLOR[e.typeId], size: hfxSize(kind, t) * (o.size ?? 1) });
}
// Hook 1: every scripted blow's visual impact (combo strings, casual blows, stretches, heavy strikes).
// The spark is the hit flash now: the old white / colour flash particles and the small painted star are left out.
const _impactPrevW1 = impact;
impact = function (e, t, strong, color, mv) {  // eslint-disable-line no-func-assign
  if (!e?.isValid || !t?.isValid) return _impactPrevW1(e, t, strong, color, mv);
  const dim = t.dimension;
  const heavy = !!(mv?.heavy) || (mv?.ground && strong && !mv?.pose);
  meleeSpark(e, t, { strong: strong && !mv?.hits, color, kind: heavy ? "ph" : undefined, force: true });
  if (w1BfEligible(e) && (mv?.w1last || e.typeId === "ab:yuji_final" || !mv)) w1BlackFlashTry(e, t, mv?.w1last ? "combo" : "hit");
  const c = V.add(aim(t), V.mul(V.norm(V.sub(aim(e), aim(t))), 0.45));
  fx(dim, "streak", c, color, strong ? 1.5 : 0.9, 0.35, { count: Math.ceil((strong ? 12 : 5) * fxLevel()), speed: strong ? 11 : 7 });
  burst(dim, c, color, strong ? 10 : 4, strong ? 5 : 3, 0.22, 0.3);
  if (strong) shake(dim, c, heavy ? 0.3 : 0.18, 0.2);
  if (mv?.ground) {
    // the user (2.9.8): no 2D ring or crack under a heavy blow
    fx(dim, "aura", t.location, { red: 0.4, green: 0.37, blue: 0.33 }, 1.2, 1.0, { count: 14 * fxLevel(), speed: 1 });
  }
  sound(dim, strong ? "random.anvil_land" : "mob.zombie.wood", c, strong ? 0.2 : 0.25, strong ? 2 : 1.6 + Math.random() * 0.3);
};
// the combo finisher is marked so the Black Flash roll knows it (a copy of the move, the table is never changed)
const _comboStepPrevW1 = comboStep;
comboStep = function (e, t, mv, last) {  // eslint-disable-line no-func-assign
  return _comboStepPrevW1(e, t, mv && last && !mv.tp && !mv.stance && !mv.heavy ? { ...mv, w1last: true } : mv, last);
};
// Hook 2: blows that only call deal() (signature rushes and strikes, barrages): a melee deal from a fighter in a
// striking pose, within reach, outside an area / line / explosion hit, gets its spark on the next tick unless the
// impact hook already drew one for that blow.
let w1AreaDepth = 0;
const w1Wrap = (fn) => function (...a) { w1AreaDepth++; try { return fn.apply(this, a); } finally { w1AreaDepth--; } };
hitArea = w1Wrap(hitArea);  // eslint-disable-line no-func-assign
hitSegment = w1Wrap(hitSegment);  // eslint-disable-line no-func-assign
lineHit = w1Wrap(lineHit);  // eslint-disable-line no-func-assign
explosion = w1Wrap(explosion);  // eslint-disable-line no-func-assign
const w1Pending = [];
const _dealPrevW1 = deal;
deal = function (src, v, amount, sureHit = false) {  // eslint-disable-line no-func-assign
  _dealPrevW1(src, v, amount, sureHit);
  if (w1AreaDepth || !src || !v) return;
  try {
    if (!FIGHTERS[src.typeId] || !src.isValid || !v.isValid) return;
    const st = states.get(src.id);
    if (!st || now() - (st.poseAt ?? -99) > 30) return;
    const pose = src.getProperty("ab:pose") ?? 0;
    if (!HIT_INFO[pose]) return;
    if (V.dist(src.location, v.location) > 4.5 * hfxScale(src)) return;
    const key = src.id + ">" + v.id;
    if (hfxMark.get(key) === now() || w1Pending.some((p) => p.key === key)) return;
    w1Pending.push({ key, src, v, at: now(), pos: aim(v) });
    later(1, () => {
      const i = w1Pending.findIndex((p) => p.key === key);
      if (i < 0) return;
      const p = w1Pending.splice(i, 1)[0];
      if (hfxMark.get(key) !== undefined && hfxMark.get(key) >= p.at) return;  // the impact hook drew it
      if (p.src.isValid && p.v.isValid) {
        meleeSpark(p.src, p.v, { strong: amount > 20 });
        if (w1BfEligible(p.src) && p.src.typeId === "ab:yuji_final") w1BlackFlashTry(p.src, p.v, "hit");
      }
    });
  } catch (err) { /* ignore */ }
};
// the small painted star of a melee blow gives way to the spark (big blasts keep theirs)
const _burst2dPrevW1 = burst2d;
burst2d = function (dim, pos, color, size, skin) {  // eslint-disable-line no-func-assign
  if (size < 2.0 && w1Pending.some((p) => p.at === now() && V.dist(p.pos, pos) < 1.6)) return;
  return _burst2dPrevW1(dim, pos, color, size, skin);
};
// barrages (punches()): every blow a spark, a P5 flurry star every few
const _punchesPrevW1 = punches;
punches = function (src, target, count, dmg, color) {  // eslint-disable-line no-func-assign
  every(3, count, () => {
    if (!alive(target) || !src.isValid) return false;
    face(src, aim(target));
    deal(src, target, dmg);
    meleeSpark(src, target, { info: HIT_INFO[11], color, force: true });
    burst(src.dimension, aim(target), color, 5, 3, 0.3, 0.3);
    sound(src.dimension, "random.anvil_land", target.location, 0.4, 1.8);
  });
};
// Hook 3: the plain melee attack every fighter also has (behavior.melee_attack).
world.afterEvents.entityHitEntity.subscribe((ev) => {
  try {
    const a = ev.damagingEntity, t = ev.hitEntity;
    if (!a || !t || !FIGHTERS[a.typeId] || !t.isValid) return;
    meleeSpark(a, t, {});
    if (w1BfEligible(a)) w1BlackFlashTry(a, t, "hit");
  } catch (e) { warn("w1 hit", e); }
});
// In-game check: /scriptevent ab:hittest - every spark in a row in front of you, replayed every second for 10 s
// (white, then the gold / red / purple / blue tints), with the Black Flash at the end.
function hitTest(p) {
  const dim = p.dimension, f = p.getViewDirection(), fwd = V.norm({ x: f.x, y: 0, z: f.z }), side = sideOf(fwd);
  const kinds = Object.keys(HFX);
  const tints = [C.white, C.gold, C.red, C.purple, C.blue];
  every(20, 10, (n) => {
    if (!p.isValid) return false;
    kinds.forEach((k, i) => {
      const at = V.add(V.add(V.up(p.location, 1.4 + (i % 2) * 1.1), V.mul(fwd, 5)), V.mul(side, (i - kinds.length / 2) * 0.75));
      hitSpark(dim, k, at, side, { color: tints[n % tints.length] });
    });
  });
  try { p.sendMessage("§eHit-spark test: §fevery spark in a row in front of you, once a second for 10 s (white, gold, red, purple, blue)."); } catch (e) { /* ignore */ }
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  try {
    if (ev.id !== "ab:hittest") return;
    const p = ev.sourceEntity && ev.sourceEntity.typeId === "minecraft:player" ? ev.sourceEntity : world.getPlayers()[0];
    if (p) hitTest(p);
  } catch (err) { warn("hittest", err); }
});
// --- 3. Black Flash: a blow landed within a millionth of a second of the cursed energy - rare for everyone who can
// land it, except Yuji at Modulo (2086), who lands it at will once every 10 seconds. The chance is per attempt: the
// finisher of a combo string 2.5%, any other melee blow 0.6%, the Black Flash technique itself 5%; after a Black
// Flash the fighter is "in the zone" for 10 s and the chances double. Never twice within 3 s (Modulo: 10 s).
const W1_BF = new Set(["ab:yuji", "ab:yuji_final"]);  // the user's rule: only Yuji lands Black Flash
const W1_BF_CHANCE = { combo: 0.025, hit: 0.006, ability: 0.05 };
const W1_BF_MODULO = 200, W1_BF_GAP = 60, W1_BF_ZONE = 200;
for (const k of Object.keys(BLACK_FLASH)) BLACK_FLASH[k] = 0;  // the old per-combo rolls: replaced below
globalThis.W1_GOJO_BF = 0;  // Gojo's old 10% on plain hits: replaced below
function w1BfEligible(e) { return !!e && W1_BF.has(e.typeId); }
function w1BfReady(e) {
  const s = state(e), last = s.w1bfAt ?? -9999;
  return now() - last >= (e.typeId === "ab:yuji_final" ? W1_BF_MODULO : W1_BF_GAP);
}
function w1BlackFlashTry(e, t, kind) {
  if (!w1BfEligible(e) || !alive(t) || !e.isValid || !w1BfReady(e)) return false;
  const s = state(e);
  if (e.typeId !== "ab:yuji_final") {
    const zone = (s.zoneUntil ?? 0) > now();
    if (Math.random() >= (W1_BF_CHANCE[kind] ?? 0) * (zone ? 2 : 1)) return false;
  }
  w1BlackFlash(e, t);
  return true;
}
// The look (as the anime draws it): the world flashes dark red, black lightning outlined in red tears out of the
// point of impact with red sparks, and space itself warps round the fist (tools/hitfx.py, the "bf" sprite).
function w1BlackFlash(e, t) {
  const s = state(e), dim = t.dimension, pw = powerOf(e) / 100;
  s.w1bfAt = now(); s.zoneUntil = now() + W1_BF_ZONE;
  const { at, hit } = hfxContact(e, t, 0.72, 1, 0);
  hfxMark.set(e.id + ">" + t.id, now());
  hitSpark(dim, "bf", at, hit, { size: Math.sqrt(hfxScale(t)) });
  later(2, () => { if (t.isValid) hitSpark(dim, "p4", at, hit, { color: C.red, size: 1.2 }); });
  deal(e, t, 30 * pw);
  fx(dim, "streak", at, C.red, 1.6, 0.4, { count: Math.ceil(18 * fxLevel()), speed: 12 });
  fx(dim, "streak", at, C.black, 1.5, 0.4, { count: Math.ceil(14 * fxLevel()), speed: 9 });
  fx(dim, "shock_v", at, C.red, 4.5, 0.35);
  shake(dim, at, 0.4, 0.35);
  screenFade(dim, at, 30, 0.02, 0.06, 0.2, [70, 0, 0]);
  sound(dim, "ab.blackflash", at, 2, 0.95 + Math.random() * 0.1);
  setExpr(e, 1, 14);
  announce(e, "§0§l§kX§r §4§lBlack Flash §0§l§kX");
  try { t.applyKnockback({ x: hit.x * 2.0, z: hit.z * 2.0 }, lowLift(0.3)); } catch (err) { /* ignore */ }
  if (isFighter(t)) { const ts = state(t); ts.stunUntil = Math.max(ts.stunUntil, now() + 12); }
  every(5, 40, () => {  // in the zone: black and red sparks crackle round the fighter
    if (!alive(e) || (s.zoneUntil ?? 0) < now()) return false;
    fx(e.dimension, "streak", aim(e), Math.random() < 0.5 ? C.black : C.red, 0.7, 0.25, { count: 3, speed: 4 });
  });
}
// The Black Flash techniques become attempts: the blows land either way, the Black Flash only when it happens.
function w1BfRush(e, s, t, o) {
  const n = o.hits;
  busy(s, n * 4 + 10);
  every(4, n, (i) => {
    if (!alive(t) || !e.isValid) return false;
    if (V.dist(e.location, t.location) > 2.4) { afterimage(e); teleportNear(e, t, i % 2 === 0, 1.3); }
    face(e, aim(t)); setPose(e, o.poses[i % o.poses.length]);
    const last = i === n - 1;
    deal(e, t, (last ? o.finisher : o.dmg) * powerOf(e) / 100);
    meleeSpark(e, t, { strong: last, color: o.color, force: true });
    burst(t.dimension, aim(t), o.color, 6, 3, 0.4, 0.4);
    sound(t.dimension, "random.anvil_land", t.location, 0.3, 1.8);
    w1BlackFlashTry(e, t, "ability");
    if (last) later(6, () => { if (e.isValid) setPose(e, 0); });
  });
}
function w1BfTechnique(e, s, t) {  // Yuji's / Mahito's single all-in blow
  busy(s, 12); setPose(e, POSE.HAYMAKER);
  if (V.dist(e.location, t.location) > 2.2) teleportNear(e, t, false, 1.3);
  later(3, () => {
    if (!alive(t) || !e.isValid) return;
    deal(e, t, 22 * powerOf(e) / 100);
    meleeSpark(e, t, { strong: true, color: HIT_COLOR[e.typeId] ?? C.ce, force: true });
    if (!w1BlackFlashTry(e, t, "ability")) {
      const c = aim(t);
      fx(e.dimension, "streak", c, C.ce, 1.6, 0.35, { count: 10, speed: 10 });
      try { const n = V.norm(V.sub(t.location, e.location)); t.applyKnockback({ x: n.x * 1.6, z: n.z * 1.6 }, lowLift(0.3)); } catch (err) { /* ignore */ }
    }
    setPose(e, 0);
  });
}
function w1BfAbilities() {
  for (const [id, def] of Object.entries(FIGHTERS)) {
    if (!W1_BF.has(id) || !def?.abilities) continue;
    for (const a of def.abilities) {
      if (a.id === "blackflash") a.run = w1BfTechnique;
      if (a.id === "gojobf") { a.label = "Black Flash"; a.run = (e, s, t) => w1BfRush(e, s, t, { hits: 3, dmg: 10, finisher: 20, poses: [5, 6, 5], color: C.blue }); }
      if (a.id === "bfchain") {  // only once he is in the zone (right after a Black Flash), as in Shibuya
        a.cond = (e, s) => (s.zoneUntil ?? 0) > now();
        a.run = (e, s, t) => w1BfRush(e, s, t, { hits: 4, dmg: 12, finisher: 20, poses: [5, 6, 5, 9], color: C.ce });
      }
      if (a.id === "bf7") {  // Modulo: a seven-blow barrage that carries his Black Flash whenever it is ready
        a.label = "Black Flash Barrage";
        a.run = (e, s, t) => w1BfRush(e, s, t, { hits: 7, dmg: 9, finisher: 18, poses: [5, 6, 5, 6, 7, 8, 9], color: C.blood });
      }
    }
  }
}
w1BfAbilities();
// --- 2. New combo strings (tools/w1_moves.py: ab:pose 230..244, their own controller controller.animation.ab.w1).
// Each pose winds up, lands on the tick its blow is dealt (`at`), follows through and settles in the guard.
Object.assign(POSE, { W1_STRAIGHT: 230, W1_HOOK: 231, W1_BODY: 232, W1_LAUNCH: 233, W1_HAMMER: 234, W1_SPINBACK: 235, W1_AXE: 236,
  W1_SWEEP: 237, W1_KNEE: 238, W1_DOUBLE: 239, W1_LAUNCHKICK: 240, W1_AIRKICK: 241, W1_KNEE_2H: 242, W1_SPINBACK_2H: 243, W1_AXE_2H: 244 });
for (let p = 230; p <= 244; p++) MELEE_POSES.add(p);
Object.assign(MOVES, {
  w1_straight: { pose: POSE.W1_STRAIGHT, t: 7, at: 2, dmg: 13, kb: 0.9, arc: "punch" },                         // power cross
  w1_hook: { pose: POSE.W1_HOOK, t: 6, at: 2, dmg: 10, kb: 0.5, arc: "left" },                                   // lead hook
  w1_body: { pose: POSE.W1_BODY, t: 6, at: 2, dmg: 10, kb: 0.3, arc: "punch" },                                  // body blow
  w1_launch: { pose: POSE.W1_LAUNCH, t: 9, at: 3, dmg: 14, kb: 0.3, strong: true, arc: "up", w1air: 0.5 },      // jumping uppercut launcher
  w1_hammer: { pose: POSE.W1_HAMMER, t: 10, at: 4, dmg: 18, kb: 0.4, lift: -0.6, strong: true, arc: "down", ground: true },  // air finisher
  w1_spinback: { pose: POSE.W1_SPINBACK, t: 11, at: 4, dmg: 17, kb: 2.2, lift: 0.2, strong: true, arc: "front" },  // spinning back kick
  w1_axe: { pose: POSE.W1_AXE, t: 11, at: 4, dmg: 18, kb: 0.4, lift: -0.6, strong: true, arc: "down", ground: true },  // axe kick
  w1_sweep: { pose: POSE.W1_SWEEP, t: 9, at: 3, dmg: 11, kb: 0.6, arc: "right", w1trip: true },                // low spinning sweep
  w1_knee: { pose: POSE.W1_KNEE, t: 8, at: 3, dmg: 13, kb: 0.5, lift: 0.2, arc: "up" },                         // rising knee
  w1_double: { pose: POSE.W1_DOUBLE, t: 11, at: 3, hits: 2, dmg: 8, kb: 0.6, arc: "front" },                     // double kick
  w1_launchkick: { pose: POSE.W1_LAUNCHKICK, t: 10, at: 3, dmg: 14, kb: 0.4, strong: true, arc: "up", w1air: 0.5 },  // crescent launcher
  w1_airkick: { pose: POSE.W1_AIRKICK, t: 11, at: 4, dmg: 17, kb: 2.0, strong: true, arc: "down" },              // jumping drive-down kick
  w1_knee_2h: { pose: POSE.W1_KNEE_2H, t: 8, at: 3, dmg: 13, kb: 0.5, lift: 0.2, arc: "up" },
  w1_spinback_2h: { pose: POSE.W1_SPINBACK_2H, t: 11, at: 4, dmg: 17, kb: 2.2, lift: 0.2, strong: true, arc: "front" },
  w1_axe_2h: { pose: POSE.W1_AXE_2H, t: 11, at: 4, dmg: 18, kb: 0.4, lift: -0.6, strong: true, arc: "down", ground: true },
});
Object.assign(HIT_INFO, {
  230: { k: "punch", y: 0.78, s: 1 }, 231: { k: "punch", y: 0.8, s: -1 }, 232: { k: "punch", y: 0.5, s: -1 }, 233: { k: "p4", y: 0.8, s: 1, l: 1 },
  234: { k: "p4", y: 0.88, s: 0, l: -1 }, 235: { k: "k2f", y: 0.6, s: 0 }, 236: { k: "k2f", y: 0.88, s: 1, l: -1 }, 237: { k: "k1f", y: 0.12, s: 1 },
  238: { k: "k1s", y: 0.5, s: 1, l: 1 }, 239: { k: "double", y: 0.5, s: 1 }, 240: { k: "k2s", y: 0.62, s: 1, l: 1 }, 241: { k: "k4f", y: 0.8, s: 1, l: -1 },
  242: { k: "k1s", y: 0.5, s: 1, l: 1 }, 243: { k: "k2f", y: 0.6, s: 0 }, 244: { k: "k2f", y: 0.88, s: 1, l: -1 },
});
// the double kick: a low front snap (K1) then the same leg high (K4 side), one spark each
const hfxDouble = new Map();
const _meleeSparkPrevW1 = meleeSpark;
meleeSpark = function (e, t, o = {}) {  // eslint-disable-line no-func-assign
  let info = o.info;
  if (!info) { try { info = HIT_INFO[e.getProperty("ab:pose") ?? 0]; } catch (err) { info = undefined; } }
  if (info?.k === "double") {
    const second = now() - (hfxDouble.get(e.id) ?? -99) <= 4;
    hfxDouble.set(e.id, second ? -99 : now());
    return _meleeSparkPrevW1(e, t, { ...o, info: second ? { k: "k4s", y: 0.8, s: 1 } : { k: "k1f", y: 0.5, s: 1 } });
  }
  return _meleeSparkPrevW1(e, t, o);
};
// launchers pop the target up for the follow-up in the air; the sweep takes the legs out
const _impactPrevW1b = impact;
impact = function (e, t, strong, color, mv) {  // eslint-disable-line no-func-assign
  _impactPrevW1b(e, t, strong, color, mv);
  if (!mv || !alive(t) || isBoss(t)) return;
  if (mv.w1air) later(1, () => { if (alive(t)) try { t.applyKnockback({ x: 0, z: 0 }, mv.w1air); } catch (err) { /* ignore */ } });
  if (mv.w1trip && isFighter(t)) { const ts = state(t); ts.stunUntil = Math.max(ts.stunUntil, now() + 12); }
};
// The strings, by what each fighter fights with (MOVES-C categories). Puncher: jab-jab-straight, body blow into the
// launcher and the air hammer, hook-straight into the spinning back kick, kick strings ending in a launcher;
// kick fighters get more kicks. One-handed weapon users cut and kick (a free-hand hook / body blow only where the
// character punches); dual wielders cut and kick; two-handed wielders never punch, they cut and kick.
const W1_STRINGS = {
  punch: [["jab_l", "jab_l", "w1_straight"], ["w1_body", "w1_launch", "w1_hammer"], ["jab_l", "w1_hook", "w1_body", "w1_knee"],
    ["w1_hook", "w1_straight", "w1_spinback"]],
  kick: [["kick_f", "w1_spinback", "w1_axe"], ["kick_r", "w1_sweep", "w1_launchkick"], ["w1_double", "w1_knee", "w1_airkick"],
    ["w1_sweep", "w1_launchkick", "w1_airkick"]],
  onePunch: [["cut_r", "w1_hook", "w1_spinback"], ["w1_body", "rising", "w1_axe"]],
  one: [["cut_r", "w1_knee", "w1_launchkick"], ["cut_r", "w1_spinback", "rising"]],
  dual: [["cut_r", "cut_l", "w1_spinback", "cut_x"], ["w1_knee", "cut_r", "w1_axe"]],
  two: [["cut_r", "w1_knee_2h", "rising"], ["w1_spinback_2h", "cleave"], ["cut_r", "w1_axe_2h"]],
};
const W1_KICK_FOCUS = new Set(["ab:deku", "ab:akaza"]);
const W1_NO_STRINGS = new Set(["ab:frieza", "ab:meruem"]);  // the tail fighters keep their own strings
function w1Pick(list, n, seed) {
  const out = [], pool = [...list];
  let h = 0;
  for (const ch of seed) h = (h * 31 + ch.charCodeAt(0)) >>> 0;
  while (out.length < n && pool.length) { h = (h * 1103515245 + 12345) >>> 0; out.push(pool.splice(h % pool.length, 1)[0]); }
  return out;
}
function w1Combos() {
  for (const [id, list] of Object.entries(COMBOS)) {
    if (MC_SKIP.has(id) || W1_NO_STRINGS.has(id) || !FIGHTERS[id] || !Array.isArray(list) || list.w1Done) continue;
    if (typeof POSE_STYLE[id] === "function") continue;  // a style that changes with the form: its own strings only
    const cat = mcCat(id);
    let add;
    if (cat === "fist") add = W1_KICK_FOCUS.has(id) ? [...w1Pick(W1_STRINGS.kick, 3, id), ...w1Pick(W1_STRINGS.punch, 1, id)]
      : [...w1Pick(W1_STRINGS.punch, 2, id), ...w1Pick(W1_STRINGS.kick, 1, id)];
    else if (cat === "one") add = MC_ONE[id] ? [...W1_STRINGS.onePunch, ...w1Pick(W1_STRINGS.one, 1, id)] : W1_STRINGS.one;
    else if (cat === "dual") add = W1_STRINGS.dual;
    else add = w1Pick(W1_STRINGS.two, 2, id);
    const out = [...list, ...add.filter((s) => s.every((k) => MOVES[k])).map((s) => [...s])];
    out.w1Done = true; out.mcDone = true;
    COMBOS[id] = out;
  }
}
system.run(w1Combos);  // after MOVES-C's rewrite (queued before this one)
// ==== LEAD begin ====  the user's rule: Black Flash belongs to Yuji alone (Gojo, Sukuna and Mahito lose their Black Flash moves)
for (const id of ["ab:gojo", "ab:sukuna", "ab:mahito"]) {
  const def = FIGHTERS[id];
  if (def && Array.isArray(def.abilities)) def.abilities = def.abilities.filter((a) => a.id !== "blackflash" && a.id !== "gojobf");
}
// ==== LEAD end ====
// ==== W2 begin ====  2D effects of the abilities: every attack drawn in 2D (tools/fx2d.py), every 2D effect pointing
// from the caster to the target and lying the right way, and smooth motion drawn by the client.
// --- the W2 skins of tools/fx2d.py (SKINS[29..40]) and the Decay ground mark (MARKS[6])
Object.assign(FX2D_SKIN, { amaterasu: 29, blaze: 30, kamui: 31, shinra: 32, quake: 33, hakibolt: 34, dust: 35, ice: 36, whip: 37,
  chain: 38, wood: 39, bloodfire: 40 });
MARK.decay = 6;
// --- 1. Smooth motion. A flying 2D effect used to be teleported once per tick (choppy). Now the script spawns it, faces it
// (yaw by rotation, ab:pt) and gives it a speed (ab:mv, hundredths of a block per tick) and a range (ab:ln): the client
// moves it along its own facing every frame (fx2d.py fly bone). The script keeps its own position for the hits, exactly
// as before; flyTo() is called where the teleport was: it does nothing while the effect is where the client draws it,
// and falls back to placing it (speed 0) if the script's path leaves the straight line (homing, a push).
// Growth (ab:gr, ab:g0) and the shrink at the end (ab:fo, ab:fd) are drawn by the client too.
const W2_BORN = new Map(), W2_FLY = new Map();
const W2STAT = { fly: 0, resync: 0, stop: 0, maxErr: 0 };
{
  const s0 = spawnVfx, f0 = fx2d, k0 = killVfx;
  spawnVfx = function (dim, kind, loc, o) { const v = s0(dim, kind, loc, o); if (v) W2_BORN.set(v.id, now()); return v; };  // eslint-disable-line no-func-assign
  fx2d = function (dim, type, loc, skin, size, life, o = {}) { const v = f0(dim, type, loc, skin, size, life, o); if (v) W2_BORN.set(v.id, now()); return v; };  // eslint-disable-line no-func-assign
  killVfx = function (v) { try { if (v) { W2_BORN.delete(v.id); W2_FLY.delete(v.id); } } catch (e) { /* ignore */ } k0(v); };  // eslint-disable-line no-func-assign
}
const w2Age = (v) => { try { return now() - (W2_BORN.get(v.id) ?? now()); } catch (e) { return 0; } };
function flyVfx(v, from, dir, perTick, maxDist) {
  if (!v || !v.isValid) return;
  const d = V.norm(dir), mv = Math.round(clamp(perTick * 100, 0, 1000));
  const reach = maxDist && perTick > 0 ? Math.ceil(maxDist / perTick - 1e-6) * perTick : maxDist;  // the script ends on the step that passes it
  const ln = reach && reach <= 80 ? reach : 0;
  orientVfx(v, from, d);
  vset(v, "ab:mv", mv); vset(v, "ab:len", ln);
  later(1, () => { vset(v, "ab:mv", mv); vset(v, "ab:len", ln); });  // a value set in the tick it appears can be missed
  W2_FLY.set(v.id, { from, d, per: mv / 100, max: ln || 1e9, t0: W2_BORN.get(v.id) ?? now() });
  W2STAT.fly++;
}
function flyTo(v, p) {
  if (!v || !v.isValid) return;
  const f = W2_FLY.get(v.id);
  if (f) {
    const q = V.add(f.from, V.mul(f.d, Math.min(f.per * (now() - f.t0), f.max))), err = V.dist(q, p);
    if (err < 0.35) { W2STAT.maxErr = Math.max(W2STAT.maxErr, err); return; }
    const rel = V.sub(p, f.from), along = rel.x * f.d.x + rel.y * f.d.y + rel.z * f.d.z;
    if (along >= 0 && along <= 80 && V.dist(rel, V.mul(f.d, along)) < 0.35 && along < V.dist(q, f.from)) {
      f.max = along; vset(v, "ab:len", Math.max(0.1, along)); W2STAT.stop++; return;  // stopped short on its line (a hit): the client stops it there
    }
    W2_FLY.delete(v.id); vset(v, "ab:mv", 0); W2STAT.resync++;
  }
  try { v.teleport(p); } catch (e) { /* ignore */ }
}
function flyStop(v) {  // it broke on a wall: the client stops it where it is
  try {
    const f = v && W2_FLY.get(v.id);
    if (!f) return;
    const d = Math.max(0.1, Math.min(f.per * (now() - f.t0), f.max));
    f.max = d; vset(v, "ab:len", d);
  } catch (e) { /* ignore */ }
}
function beamGrow(v, len, perTick) {  // a beam's shaft grows on the client to `len` at `perTick` blocks a tick
  if (!v) return;
  const mv = Math.round(clamp(perTick * 100, 1, 1000));
  vset(v, "ab:len", len); vset(v, "ab:mv", mv);
  later(1, () => { vset(v, "ab:len", len); vset(v, "ab:mv", mv); });
}
function growVfx(v, ticks, from = 0.15) {  // it swells from `from` of its size to full size over `ticks`
  if (!v) return;
  const g0 = Math.round(clamp(from, 0, 1) * 100), gr = Math.round(clamp(ticks, 1, 400));
  vset(v, "ab:gr", gr); vset(v, "ab:g0", g0);
  later(1, () => { vset(v, "ab:gr", gr); vset(v, "ab:g0", g0); });
}
function w2FadeAt(v, at, fd = 5) {  // it shrinks away from `at` ticks of age, over `fd` ticks (drawn by the client)
  if (!v) return v;
  const fo = Math.round(clamp(at, 1, 2400)), d = Math.round(clamp(fd, 1, 200));
  vset(v, "ab:fd", d); vset(v, "ab:fo", fo);
  later(1, () => { vset(v, "ab:fd", d); vset(v, "ab:fo", fo); });
  return v;
}
// the old stepped shrink (one size change per tick), drawn by the client now
const w2Fade0 = fadeVfx;
fadeVfx = function (v, from, ticks = 5) {  // eslint-disable-line no-func-assign
  if (!v || !v.isValid) return;
  if (!W2_BORN.has(v.id)) { w2Fade0(v, from, ticks); return; }  // its age is unknown: the old stepped shrink
  w2FadeAt(v, Math.max(1, w2Age(v) - 1), ticks);  // the client sees it a tick late: its clock runs a tick behind
  later(ticks, () => killVfx(v));
};
// --- 2. Direction helpers
function w2CutDir(e, c) {  // a cut drawn on the target runs along the blow: from the caster's chest through the target
  try { if (e && e.isValid) { const d = V.sub(c, V.up(e.location, 1.2)); if (V.len(d) > 0.05) return V.norm(d); } } catch (err) { /* ignore */ }
  return V.norm({ x: Math.random() - 0.5, y: 0, z: Math.random() - 0.5 });
}
function w2Flat(e, t) {
  try { if (alive(t) && e.isValid) { const d = { x: t.location.x - e.location.x, y: 0, z: t.location.z - e.location.z }; if (V.len(d) > 0.05) return V.norm(d); } } catch (err) { /* ignore */ }
  try { const d = e.getViewDirection(); return V.norm({ x: d.x, y: 0, z: d.z }); } catch (err) { return { x: 0, y: 0, z: 1 }; }
}
function w2Tilt(e, t, deg) {  // the caster->target direction (flat), tilted: negative degrees up, positive down
  const f = w2Flat(e, t), r = deg * Math.PI / 180;
  return V.norm({ x: f.x * Math.cos(r), y: -Math.sin(r), z: f.z * Math.cos(r) });
}
// crescents round a point, each on the rim and lying along it: a vertical wheel in the plane of the blow
// (Water Wheel, Fire Wheel: roll 90 turns each cut about its own line, then the pitch turns it round the wheel), or a flat one
function w2Wheel(dim, c, fwd, skin, size, n, vertical, life = 5) {
  if (!fwd || Math.hypot(fwd.x, fwd.z) < 0.5) fwd = { x: 0, y: 0, z: 1 };
  const side = sideOf(fwd);
  for (let k = 0; k < n; k++) {
    const a = Math.PI / 4 + (k * 2 * Math.PI) / n;
    const dir = vertical ? V.norm(V.add(V.add(V.mul(fwd, Math.cos(a)), { x: 0, y: Math.sin(a), z: 0 }), V.mul(fwd, 0.04)))
      : V.norm(V.add(V.mul(fwd, Math.cos(a)), V.mul(side, Math.sin(a))));
    const v = slashVfx(dim, V.add(c, V.mul(dir, size * 0.7)), dir, undefined, size, vertical ? 90 : 0, skin);  // round the rim: a ring of arcs
    later(life, () => killVfx(v));
  }
}
// --- 3. The 2D pieces the techniques are drawn with
const W2S = FX2D_SKIN;
const w2Near = (e, t) => { try { return V.add(aim(t), V.mul(V.norm(V.sub(aim(e), aim(t))), 0.45)); } catch (err) { return aim(t); } };
function w2Star() { return undefined; }  // removed with the star (2.9.10)
function w2Ring(dim, p, skin, r) { ring2d(dim, p, undefined, r, skin); }
function w2Mark(dim, p, kind, size, roll) { mark2d(dim, p, kind, size, roll); }
// an upright disc at p facing along dir (a ripple, Kamui's twist, a sharingan ring), shrinking away at the end
function w2Disc(dim, p, dir, skin, size, life, fd = 5) {
  const v = fx2d(dim, "ab:fx2d_wave", p, skin, size, life, { dir });
  if (v) { vset(v, "ab:pitch", 90); later(1, () => vset(v, "ab:pitch", 90)); w2FadeAt(v, life - fd, fd); }
  return v;
}
// a flat ring held at p (a halo, a board of light), not snapped to the ground
function w2Halo(dim, p, skin, size, life) { const v = fx2d(dim, "ab:fx2d_wave", p, skin, size, life); w2FadeAt(v, life - 4, 4); return v; }
function w2Cut(dim, p, dir, skin, size, roll, life = 5) { const v = slashVfx(dim, p, dir, undefined, size, roll, skin); later(life, () => killVfx(v)); return v; }
// a shaft from a to b (a thrust, a whip, a chain, a spike, a bolt) that shoots out in `grow` ticks, stays, shrinks away
function w2Shaft(dim, a, b, skin, width, life, grow = 2) {
  const L = V.dist(a, b);
  if (L < 0.1) return undefined;
  const v = spawnVfx(dim, 0, a, { skin, size: width, dir: V.norm(V.sub(b, a)), life: life + 10 });
  beamGrow(v, Math.min(L, 80), L / Math.max(1, grow));
  w2FadeAt(v, Math.max(1, life - 3), 3);
  later(life, () => killVfx(v));
  return v;
}
// a ball (a flame, a moon, a dome) at p that swells in and shrinks away at the end
function w2Orb(dim, p, skin, size, life, grow = 4, from = 0.2) {
  const v = spawnVfx(dim, 1, p, { skin, size, life: life + 10 });
  growVfx(v, grow, from); w2FadeAt(v, Math.max(1, life - 5), 5);
  later(life, () => killVfx(v));
  return v;
}
// a small ball flying smoothly from p along dir (a mote of light, drained aura)
function w2Mote(dim, p, dir, skin, size, speed, dist) {
  const life = Math.ceil(dist / Math.max(0.05, speed)) + 1;
  const v = spawnVfx(dim, 1, p, { skin, size, life: life + 10 });
  flyVfx(v, p, dir, speed, dist); w2FadeAt(v, Math.max(1, life - 4), 4);
  later(life, () => killVfx(v));
  return v;
}
// effects that cling to a body (Amaterasu): they follow it (placed again only when it moves) and burn out at the end
function w2Cling(dim, t, skin, offsets, size, ticks) {
  const vs = offsets.map((o) => { const v = w2Orb(dim, V.add(t.location, o), skin, size * (0.8 + Math.random() * 0.4), ticks, 6, 0.3); return [v, o]; });
  every(1, ticks, () => {
    if (!alive(t)) { for (const [v] of vs) killVfx(v); return false; }
    for (const [v, o] of vs) { const p = V.add(t.location, o); try { if (v && v.isValid && V.dist(v.location, p) > 0.04) v.teleport(p); } catch (err) { /* ignore */ } }
  });
}
// --- 4. Every technique's 2D effect, hooked onto its ability: pre() before it runs (where the caster stood), cast()
// right after, hit() each time it deals damage (from deal(); per target, once a tick) while the ability lasts.
const W2_ON = new Map(), W2_WRAPPED = new WeakSet(), W2_MISSING = [];
{
  const d0 = deal;
  deal = function (src, v, amount, sureHit = false) {  // eslint-disable-line no-func-assign
    const r = d0(src, v, amount, sureHit);
    try {
      const on = src && W2_ON.get(src.id);
      if (on && now() <= on.until && on.fx.hit && v && v.isValid) {
        const k = `${now()}:${v.id}`;
        if (!on.seen.has(k)) { on.seen.add(k); on.fx.hit(src, v, on.n++, on); }
      }
    } catch (err) { warn("w2hit", err); }
    return r;
  };
}
function w2Wrap(id, abId, fx) {
  const ab = FIGHTERS[id]?.abilities.find((a) => a.id === abId);
  if (!ab) { W2_MISSING.push(`${id} ${abId}`); return; }
  if (W2_WRAPPED.has(ab)) return;
  W2_WRAPPED.add(ab);
  const run = ab.run;
  ab.run = function (e, s, t, ...rest) {
    let pre;
    try { pre = fx.pre?.(e, s, t); } catch (err) { warn("w2pre", err); }
    const on = fx.hit ? { fx, n: 0, seen: new Set(), until: now() + 1, pre } : undefined;
    if (on) W2_ON.set(e.id, on);  // before run(): some techniques deal their blow inside it
    const r = run.call(this, e, s, t, ...rest);
    try {
      if (on) on.until = Math.max(s?.busyUntil ?? 0, now()) + (fx.span ?? 4);
      fx.cast?.(e, s, t, pre);
    } catch (err) { warn("w2fx", err); }
    return r;
  };
}
const W2FX = {};
const w2 = (ids, abId, fx) => { for (const id of ids.split(" ")) (W2FX[`ab:${id}`] ??= {})[abId] = fx; };
const star = (skin, size) => (e, t) => w2Star(t.dimension, w2Near(e, t), skin, size);
const aliveT = (t) => alive(t);
// -- Dragon Ball
w2("goku", "dragonthrow", { cast(e, s, t) { const d = e.dimension; for (const k of [1, 7]) later(k, () => { if (e.isValid) w2Ring(d, e.location, W2S.gold, 2.4); }); },
  hit(e, t) { const d = t.dimension; w2Star(d, w2Near(e, t), W2S.gold, 2); w2Ring(d, t.location, W2S.gold, 2.5); w2Mark(d, t.location, "crack", 1.4); } });
w2("goku", "afterimage", { pre(e) { return V.up(e.location, 1); }, cast(e, s, t, p) { if (p) w2Star(e.dimension, p, W2S.white, 1.2); }, hit: star(W2S.gold, 1.6) });
const solar = { cast(e) {  // Taiyoken: a blinding white-gold flash from his face
  const d = e.dimension, p = V.up(e.location, 1.8);
  w2Star(d, p, W2S.white, 3.2); later(2, () => w2Star(d, p, W2S.gold, 2.4)); w2Ring(d, e.location, W2S.white, 6);
} };
w2("goku cell", "solarflare", solar);
w2("goku", "it", { pre(e) { return V.up(e.location, 1); }, cast(e, s, t, p) { later(6, () => { if (p) w2Star(e.dimension, p, W2S.gold, 1); }); }, hit: star(W2S.gold, 1.1) });
w2("goku", "kaioken", { cast(e) { const d = e.dimension; w2Star(d, V.up(e.location, 1), W2S.red, 2.4); w2Ring(d, e.location, W2S.red, 3); } });
w2("vegeta", "dash", { hit: star(W2S.kame, 1.3) });
w2("goku_black", "teleport", { hit(e, t) { w2Star(t.dimension, w2Near(e, t), W2S.pink, 1.8); } });
w2("gogeta", "itflick", { hit(e, t) { w2Star(t.dimension, w2Near(e, t), W2S.kame, 1.8); w2Ring(t.dimension, t.location, W2S.kame, 2.2); } });
w2("frieza", "telekinesis", { cast(e, s, t) {  // the psychic grip: a pink glow round the lifted body, then the slam
  if (!aliveT(t)) return; const d = t.dimension;
  const o = w2Orb(d, aim(t), W2S.death, 1.6, 14, 4, 0.3);
  every(1, 13, () => { if (!o?.isValid || !alive(t)) return false; try { o.teleport(aim(t)); } catch (err) { return false; } });
  w2Disc(d, aim(t), V.norm(V.sub(aim(t), aim(e))), W2S.death, 1.4, 10);
}, hit(e, t) { const d = t.dimension; w2Star(d, aim(t), W2S.death, 2.4); w2Ring(d, t.location, W2S.death, 3); w2Mark(d, t.location, "crack", 1.6); } });
w2("jiren", "glare", { cast(e, s, t) {  // Power Impact: the air in front of his stare detonates
  later(4, () => { if (!alive(t) || !e.isValid) return; const d = t.dimension; w2Disc(d, aim(t), V.norm(V.sub(aim(t), aim(e))), W2S.red, 1.6, 6); w2Ring(d, t.location, W2S.red, 3); });
}, hit: star(W2S.red, 2.6) });
w2("jiren", "meditate", { span: 40, cast(e) { w2Halo(e.dimension, V.up(e.location, 0.06), W2S.red, 1.4, 40); }, hit(e, t) { w2Star(t.dimension, w2Near(e, t), W2S.red, 2.4); w2Ring(t.dimension, t.location, W2S.red, 2.6); } });
// -- Jujutsu Kaisen
const w2Divergent = { hit(e, t, i) {  // the fist, then the cursed energy arriving a beat late
  const d = t.dimension;
  if (i === 0) { w2Star(d, w2Near(e, t), W2S.blue, 1.3); return; }
  w2Star(d, aim(t), W2S.blue, 2.2); w2Disc(d, aim(t), V.norm(V.sub(aim(t), aim(e))), W2S.blue, 1.6, 8);
} };
w2("yuji yuji_final", "divergent", w2Divergent);
w2("toji", "invspear", { hit(e, t) {  // the spear thrust through: a silver line, and Infinity breaking like glass
  const d = t.dimension, { pos, dir } = handPos(e, t);
  w2Shaft(d, pos, V.add(aim(t), V.mul(dir, 1.2)), W2S.white, 0.3, 5, 1); w2Star(d, w2Near(e, t), W2S.quake, 1.4);
} });
w2("mahito", "idletrans", { hit(e, t) { const d = t.dimension; w2Star(d, w2Near(e, t), W2S.blue, 1.2); w2Disc(d, aim(t), V.norm(V.sub(aim(t), aim(e))), W2S.blue, 1.2, 10); } });
// -- One Piece
{
  const c0 = conqueror;  // Conqueror's Haki (Luffy, Shanks, Whitebeard): black lightning with a red edge splitting the air
  conqueror = function (e, s) {  // eslint-disable-line no-func-assign
    const r = c0(e, s);
    try {
      const d = e.dimension, c = V.up(e.location, 1);
      w2Star(d, c, W2S.hakibolt, 3.2); w2Ring(d, e.location, W2S.hakibolt, 9);
      later(3, () => { if (e.isValid) w2Ring(d, e.location, W2S.dark, 12); });
      every(2, 6, () => {
        if (!e.isValid) return false;
        const a = Math.random() * 6.283, r2 = 2 + Math.random() * 4;
        w2Star(d, V.add(c, { x: Math.cos(a) * r2, y: Math.random() * 1.6, z: Math.sin(a) * r2 }), W2S.hakibolt, 1.4 + Math.random());
      });
      W2_ON.set(e.id, { fx: { hit: star(W2S.hakibolt, 1.4) }, n: 0, seen: new Set(), until: now() + 4 });
    } catch (err) { warn("w2conq", err); }
    return r;
  };
}
w2("luffy", "kongorgan", { hit(e, t, i) {  // a barrage of giant black haki fists
  const d = t.dimension; w2Star(d, w2Near(e, t), W2S.dark, 2.6);
  if (i % 2) w2Ring(d, t.location, W2S.dark, 2.4);
  if (i === 5) w2Mark(d, t.location, "crater", 2);
} });
w2("luffy", "cannonball", { cast(e) { const d = e.dimension; for (const k of [1, 9, 17]) later(k, () => { if (e.isValid) w2Ring(d, e.location, W2S.dark, 2 + k * 0.08); }); },
  hit(e, t) { const d = t.dimension; w2Star(d, w2Near(e, t), W2S.dark, 3.5); later(2, () => w2Star(d, aim(t), W2S.white, 2)); w2Ring(d, t.location, W2S.dark, 5); w2Mark(d, t.location, "crater", 2.6); } });
w2("luffy", "bellybounce", { cast(e) { later(14, () => { if (!e.isValid) return; const d = e.dimension, c = e.location;
  w2Ring(d, c, W2S.dark, 4); later(2, () => w2Ring(d, c, W2S.nika, 6.5)); w2Star(d, V.up(c, 0.4), W2S.nika, 2.4); w2Mark(d, c, "crack", 2.5); }); } });
w2("luffy", "rubber", { cast(e) { const d = e.dimension; w2Ring(d, e.location, W2S.nika, 12); later(3, () => { if (e.isValid) w2Ring(d, e.location, W2S.white, 8); }); w2Star(d, V.up(e.location, 0.4), W2S.nika, 2.6); },
  hit(e, t) { w2Star(t.dimension, V.up(t.location, 0.6), W2S.nika, 1.3); } });
w2("luffy", "gigant", { cast(e) { const d = e.dimension; w2Ring(d, e.location, W2S.nika, 7); w2Star(d, V.up(e.location, 2), W2S.nika, 3); later(2, () => { if (e.isValid) w2Star(d, V.up(e.location, 3.5), W2S.white, 2.4); }); } });
w2("zoro", "kokujo", { cast(e) {  // Black Rope Dragon Twister: a tornado of black-haki and green cuts winding up round him
  const d = e.dimension; w2Ring(d, e.location, W2S.dark, 5);
  every(3, 6, (i) => {
    if (!e.isValid) return false;
    for (let k = 0; k < 2; k++) {
      const a = i * 1.1 + k * Math.PI;
      w2Cut(d, V.add(e.location, { x: Math.cos(a) * 2.2, y: 0.6 + i * 0.5, z: Math.sin(a) * 2.2 }), V.norm({ x: -Math.sin(a), y: 0.25, z: Math.cos(a) }), k ? W2S.dark : W2S.zoro, 1.6 + i * 0.15, 12, 4);
    }
  });
} });
const quakeAt = (e, t) => { const { pos, dir } = handPos(e, alive(t) ? t : e); const f = V.norm({ x: dir.x, y: 0, z: dir.z }); return { crack: V.add(pos, V.mul(f, 0.8)), f }; };
w2("whitebeard", "quakepunch", { cast(e, s, t) {  // he punches the air: it cracks like glass, the shock tears forward
  later(6, () => {
    if (!e.isValid) return;
    const d = e.dimension, { crack, f } = quakeAt(e, t);
    w2Star(d, crack, W2S.quake, 3.2); w2Disc(d, crack, f, W2S.quake, 2.2, 8);
    later(2, () => w2Star(d, crack, W2S.quake, 4.2));
    every(2, 4, (i) => { const p = V.add(crack, V.mul(f, 2.7 + i * 3)); w2Star(d, p, W2S.quake, 2.4 + i * 0.4); w2Mark(d, V.up(p, -1), "crack", 1.6); });
  });
} });
w2("whitebeard", "seaquake", { cast(e, s, t) {  // Kaishin: the quake rolls across the floor, cracking it
  const d = e.dimension, start = e.location, f = w2Flat(e, t);
  later(5, () => {
    w2Star(d, V.up(start, 0.5), W2S.quake, 3);
    every(2, 7, (i) => { const p = V.add(start, V.mul(f, 1.5 + i * 2.8)); w2Ring(d, p, W2S.quake, 2.2); w2Mark(d, p, "crack", 1.8); if (i % 2) w2Star(d, V.up(p, 0.6), W2S.quake, 1.8); });
  });
} });
// -- Naruto
const roarFx = (skin, r) => ({ cast(e) { const d = e.dimension; w2Star(d, V.up(e.location, 1.4), skin, 2.6); w2Ring(d, e.location, skin, r); w2Disc(d, V.up(e.location, 1.4), e.getViewDirection(), skin, 2, 7); } });
w2("naruto_kid", "roar", roarFx(W2S.fire, 4.5));
w2("naruto_teen", "v2roar", roarFx(W2S.blood, 5));
w2("tanjiro_demon", "roar", roarFx(W2S.blood, 4.6));
w2("naruto_kid", "rendan", { hit(e, t, i) { const d = t.dimension; w2Star(d, w2Near(e, t), W2S.white, i ? 2 : 1.4); if (i) { w2Ring(d, t.location, W2S.white, 3); w2Mark(d, t.location, "crack", 1.6); } } });
const rasenBarrage = (big) => ({ hit(e, t) { const d = t.dimension; w2Orb(d, w2Near(e, t), W2S.rasen, big ? 1.8 : 1.2, 6, 2, 0.5); w2Star(d, aim(t), W2S.rasen, big ? 2.2 : 1.6); } });
w2("naruto_teen", "rengan", rasenBarrage(true));
w2("naruto_teen naruto_war naruto_adult", "rendan2", rasenBarrage(false));
w2("naruto_teen naruto_adult", "kumite", { hit(e, t, i) { const d = t.dimension; w2Star(d, w2Near(e, t), W2S.gold, 1.1); if (i === 5) w2Ring(d, t.location, W2S.gold, 2.6); } });
w2("naruto_adult", "baryon", { span: 60, hit(e, t, i) { const d = t.dimension;  // the blows, then the drained life burning away
  if (i < 5) { w2Star(d, w2Near(e, t), W2S.blood, 1.6); return; }
  w2Mote(d, aim(t), V.norm(V.sub(aim(e), aim(t))), W2S.blood, 0.4, 0.6, Math.min(6, V.dist(aim(e), aim(t)))); } });
w2("naruto_adult", "baryonrush", { hit(e, t, i) { const d = t.dimension; w2Star(d, w2Near(e, t), W2S.blood, 1.6); if (i === 5) { w2Ring(d, t.location, W2S.blood, 3); w2Mark(d, t.location, "crack", 1.6); } } });
w2("madara", "deepforest", { cast(e, s, t) {  // trees and thorned roots erupt round the target and close over it
  if (!aliveT(t)) return; const d = e.dimension, c = t.location;
  w2Ring(d, c, W2S.dust, 3); w2Mark(d, c, "crack", 2.4);
  every(2, 5, (i) => {
    for (let k = 0; k < 2; k++) {
      const a = Math.random() * 6.283, r = 1.6 + Math.random() * 0.8, base = V.add(c, { x: Math.cos(a) * r, y: -0.2, z: Math.sin(a) * r });
      w2Shaft(d, base, V.add(c, { x: Math.cos(a) * 0.4, y: 2.4 + Math.random(), z: Math.sin(a) * 0.4 }), W2S.wood, 0.45 + Math.random() * 0.2, 22 - i * 2, 2);
    }
  });
} });
w2("madara", "tsukuyomi", { cast(e) {  // the moon turns red over everything
  const d = e.dimension; w2Orb(d, V.up(e.location, 14), W2S.red, 4, 40, 10, 0.2); w2Ring(d, e.location, W2S.red, 16);
  later(4, () => { if (e.isValid) w2Ring(d, e.location, W2S.dark, 12); });
}, hit(e, t) { w2Disc(t.dimension, V.up(t.location, 1.7), V.norm(V.sub(aim(t), aim(e))), W2S.red, 1, 12); } });
w2("sasuke_kid", "lion", { hit(e, t, i) { const d = t.dimension; w2Star(d, w2Near(e, t), W2S.white, i === 2 ? 2 : 1.2); if (i === 2) { w2Ring(d, t.location, W2S.white, 3); w2Mark(d, t.location, "crack", 1.6); } } });
const nagashi = { cast(e) {  // Chidori Current: lightning pours out of his whole body
  const d = e.dimension, c = V.up(e.location, 1); w2Star(d, c, W2S.bolt, 2.6); w2Ring(d, e.location, W2S.bolt, 4);
  for (let k = 0; k < 4; k++) { const a = k * 1.57 + 0.4; w2Star(d, V.add(c, { x: Math.cos(a) * 1.2, y: (k % 2) * 0.6, z: Math.sin(a) * 1.2 }), W2S.bolt, 1); }
}, hit: star(W2S.bolt, 1.2) };
w2("sasuke sasuke_war", "nagashi", nagashi);
const genjutsu = (big) => ({ cast(e, s, t) {  // the Sharingan's red ring locks on: a red disc over the target's eyes
  if (!aliveT(t)) return; const d = t.dimension, h = V.up(t.location, 1.7), f = V.norm(V.sub(h, V.up(e.location, 1.6)));
  w2Disc(d, h, f, W2S.red, big ? 1.8 : 1.2, big ? 16 : 10); w2Star(d, h, W2S.red, big ? 2 : 1.4);
  if (big) { w2Ring(d, t.location, W2S.red, 3.4); later(3, () => w2Ring(d, t.location, W2S.dark, 2.4)); }
} });
w2("sasuke sasuke_adult itachi", "genjutsu", genjutsu(false));
w2("itachi", "tsukuyomi", genjutsu(true));
const amaterasu = { cast(e, s, t) {  // black flames that cling to the body and never go out
  if (!aliveT(t)) return; const d = t.dimension;
  w2Star(d, aim(t), W2S.amaterasu, 1.8);
  w2Cling(d, t, W2S.amaterasu, [{ x: 0.25, y: 0.5, z: 0 }, { x: -0.3, y: 1.1, z: 0.15 }, { x: 0.05, y: 1.6, z: -0.25 }], 1.1, 96);
} };
w2("sasuke sasuke_war sasuke_adult itachi", "amaterasu", amaterasu);
w2("kakashi", "kamui", { cast(e, s, t) {  // space twists round the target into a spiral and tears it away
  if (!aliveT(t)) return; const d = t.dimension, c = aim(t), f = V.norm(V.sub(c, aim(e)));
  w2Disc(d, c, f, W2S.kamui, 1.5, 26, 10); w2Orb(d, c, W2S.kamui, 0.9, 24, 6, 0.4);
  later(26, () => { if (alive(t)) { w2Star(d, aim(t), W2S.kamui, 2.2); w2Star(d, aim(t), W2S.white, 1.2); } });
} });
w2("pain", "shinra", { cast(e) {  // Almighty Push: a dome of force bursts out of him
  const d = e.dimension, c = V.up(e.location, 1);
  w2Orb(d, c, W2S.shinra, 7, 9, 5, 0.12);
  w2Star(d, c, W2S.white, 2.6); w2Ring(d, e.location, W2S.shinra, 7); later(3, () => { if (e.isValid) w2Ring(d, e.location, W2S.dust, 8); });
}, hit: star(W2S.white, 1.2) });
w2("pain", "bansho", { pre(e, s, t) { return alive(t) ? aim(t) : undefined; }, cast(e, s, t, from) {  // Universal Pull: dragged in, onto a rod
  if (!aliveT(t) || !from) return; const d = t.dimension;
  w2Shaft(d, from, aim(t), W2S.white, 0.5, 4, 1); w2Disc(d, aim(t), V.norm(V.sub(aim(e), aim(t))), W2S.shinra, 1.6, 6);
}, hit: star(W2S.dark, 1.4) });
// -- Demon Slayer
w2("tanjiro_demon", "bite", { hit(e, t) { const d = t.dimension; w2Star(d, w2Near(e, t), W2S.blood, 1.4); w2Mark(d, t.location, "splat", 1.2); } });
const headbutt = { hit(e, t) { const d = t.dimension; w2Star(d, w2Near(e, t), W2S.gold, 1.6); w2Halo(d, V.up(t.location, 2.2), W2S.gold, 0.7, 14); } };
w2("tanjiro_demon tanjiro", "headbutt", headbutt);
w2("tanjiro_demon", "sunrush", { hit(e, t, i) { const d = t.dimension; w2Star(d, w2Near(e, t), W2S.sun, 1.4); w2Cut(d, aim(t), w2CutDir(e, aim(t)), W2S.sun, 1.4, i * 50, 4); } });
w2("tanjiro", "nezuko", { cast(e) {  // Nezuko bursts out of the box: her blood explodes in pink flames
  const d = e.dimension; w2Star(d, V.up(e.location, 1.6), W2S.bloodfire, 2.8); w2Ring(d, e.location, W2S.bloodfire, 4.5);
}, span: 50, hit(e, t) { w2Orb(t.dimension, V.up(t.location, 0.9), W2S.bloodfire, 1, 8, 3, 0.3); } });
w2("tanjiro", "ripple", { hit(e, t) {  // Drop Ripple Thrust: one point, and a ripple ring spreading round it
  const d = t.dimension, { pos, dir } = handPos(e, t);
  w2Shaft(d, pos, V.add(aim(t), V.mul(dir, 0.8)), W2S.water, 0.5, 5, 1); w2Disc(d, w2Near(e, t), dir, W2S.water, 1.4, 8);
} });
w2("tanjiro", "basin", { pre(e, s, t) { return w2Flat(e, t); }, hit(e, t, i, on) {  // Waterfall Basin: straight down from above
  const d = t.dimension, f = on.pre ?? w2Flat(e, t);
  w2Cut(d, aim(t), V.norm(V.add(V.mul(f, 0.3), { x: 0, y: -1, z: 0 })), W2S.water, 2.2, 90, 5);
  w2Ring(d, t.location, W2S.water, 3); w2Star(d, aim(t), W2S.water, 1.6);
} });
w2("tanjiro", "bluesky", { cast(e, s, t) { const d = e.dimension; w2Wheel(d, V.up(e.location, 1), w2Flat(e, t), W2S.sun, 2.2, 4, false, 6); w2Ring(d, e.location, W2S.fire, 3.5); } });
w2("tanjiro", "sunflower", { hit(e, t) { const d = t.dimension, { pos, dir } = handPos(e, t);
  w2Shaft(d, pos, V.add(aim(t), V.mul(dir, 1.4)), W2S.sun, 0.7, 5, 1); w2Star(d, w2Near(e, t), W2S.sun, 2.2); } });
w2("tanjiro", "halo", { hit(e, t, i) {  // Dragon Sun Halo Head Dance: the fire dragon coils round the target as he cuts
  const d = t.dimension, c = aim(t);
  for (let k = 0; k < 3; k++) { const a = i * 0.9 + k * 2.09; w2Cut(d, V.add(c, { x: Math.cos(a) * 1.5, y: (k - 1) * 0.4, z: Math.sin(a) * 1.5 }), V.norm({ x: -Math.sin(a), y: 0.2, z: Math.cos(a) }), W2S.blaze, 1.2, 15, 4); }
  w2Star(d, w2Near(e, t), W2S.sun, 1);
} });
w2("tanjiro", "bones", { cast(e, s, t) { const d = e.dimension, f = w2Flat(e, t);
  w2Wheel(d, V.up(e.location, 1), f, W2S.sun, 2.4, 6, false, 6); later(1, () => { if (e.isValid) w2Wheel(d, V.up(e.location, 1.4), f, W2S.thunder, 1.8, 4, false, 5); });
  w2Ring(d, e.location, W2S.fire, 3.8); } });
w2("rengoku", "unknowing", { pre(e) { return e.location; }, cast(e, s, t, a) {  // Unknowing Fire: a burning dash straight through
  if (!a || !e.isValid) return; const d = e.dimension, b = e.location, f = V.norm({ x: b.x - a.x, y: 0, z: b.z - a.z });
  const L = V.dist(a, b);
  for (let k = 1; k <= 3; k++) w2Orb(d, V.up(V.add(a, V.mul(V.sub(b, a), k / 4)), 0.8), W2S.blaze, 1.2, 8, 2, 0.5);
  if (L > 0.5) w2Cut(d, V.up(V.add(a, V.mul(V.sub(b, a), 0.7)), 1), f, W2S.sun, 2.6, 0, 5);
}, hit: star(W2S.sun, 1.8) });
w2("rengoku", "ninth", { cast(e) {  // Ninth Form: Rengoku - the charge wrapped in a dragon of flame
  const d = e.dimension; later(2, () => { if (e.isValid) w2Ring(d, e.location, W2S.blaze, 3); });
  later(14, () => every(2, 5, (i) => {
    if (!e.isValid) return false;
    for (let k = 0; k < 2; k++) { const a = i * 1.3 + k * Math.PI; w2Orb(d, V.add(V.up(e.location, 1.2), { x: Math.cos(a) * 1.3, y: Math.sin(a) * 1.3, z: 0 }), W2S.blaze, 1.6, 8, 2, 0.4); }
  }));
}, hit(e, t) { const d = t.dimension; w2Star(d, aim(t), W2S.sun, 4); w2Ring(d, t.location, W2S.blaze, 5); w2Mark(d, t.location, "scorch", 2.4); } });
w2("giyu", "deadcalm", { cast(e) {  // Dead Calm: the water round him perfectly still
  const d = e.dimension; const v = fx2d(d, "ab:fx2d_wave", V.up(e.location, 0.06), W2S.water, 2.6, 60); w2FadeAt(v, 52, 8);
  later(4, () => { if (e.isValid) { const v2 = fx2d(d, "ab:fx2d_wave", V.up(e.location, 0.08), W2S.white, 1.6, 54); w2FadeAt(v2, 46, 8); } });
} });
w2("shinobu", "beesting", { span: 80, hit(e, t, i) {  // one blinding thrust, then the wisteria poison working
  const d = t.dimension;
  if (i === 0) { const { pos, dir } = handPos(e, t); w2Shaft(d, pos, V.add(aim(t), V.mul(dir, 1)), W2S.pink, 0.25, 4, 1); w2Star(d, w2Near(e, t), W2S.pink, 1.2); return; }
  w2Star(d, V.up(t.location, 0.6 + Math.random()), W2S.purple, 0.6);
} });
w2("muichiro", "obscuring", { cast(e) { w2Ring(e.dimension, e.location, W2S.white, 2.4); },
  hit(e, t, i) { const d = t.dimension; w2Cut(d, aim(t), w2CutDir(e, aim(t)), W2S.white, 1.8, [20, -50, 0][i % 3], 4); w2Star(d, w2Near(e, t), W2S.white, 0.8); } });
// -- Jujutsu / Chainsaw Man / Bleach / Hunter x Hunter / My Hero / others
w2("muzan", "brambles", { cast(e, s, t) {  // thorned black-red tendrils erupt round the target and bind it
  if (!aliveT(t)) return; const d = t.dimension, c = t.location;
  w2Mark(d, c, "splat", 1.6);
  every(2, 3, (i) => { for (let k = 0; k < 3; k++) { const a = k * 2.09 + i * 0.9;
    w2Shaft(d, V.add(c, { x: Math.cos(a) * 1.5, y: -0.2, z: Math.sin(a) * 1.5 }), V.add(c, { x: Math.cos(a) * 0.2, y: 1.6 + i * 0.4, z: Math.sin(a) * 0.2 }), k % 2 ? W2S.dark : W2S.blood, 0.35, 14 - i * 2, 2); } });
}, hit(e, t) { w2Star(t.dimension, aim(t), W2S.blood, 0.8); } });
w2("muzan", "predator", { hit(e, t) { const d = t.dimension; w2Star(d, w2Near(e, t), W2S.blood, 2.2); w2Star(d, aim(t), W2S.dark, 1.4); w2Mark(d, t.location, "splat", 1.4); } });
w2("muzan", "blood", { span: 90, hit(e, t, i) { const d = t.dimension; if (i === 0) { w2Star(d, w2Near(e, t), W2S.blood, 1.4); w2Mark(d, t.location, "splat", 1.2); } else w2Star(d, V.up(t.location, 0.5 + Math.random()), W2S.blood, 0.6); } });
w2("muzan", "maw", { cast(e) { later(6, () => { if (!e.isValid) return; const d = e.dimension;
  w2Ring(d, e.location, W2S.blood, 6); w2Star(d, V.up(e.location, 1.2), W2S.blood, 3); w2Disc(d, V.up(e.location, 1.2), e.getViewDirection(), W2S.blood, 2, 7); }); } });
w2("muzan", "infant", { cast(e, s, t) { later(22, () => { if (!e.isValid) return; const d = e.dimension, c = alive(t) ? t.location : e.location;
  w2Ring(d, c, W2S.blood, 7); w2Mark(d, c, "crater", 3); w2Star(d, V.up(c, 1), W2S.blood, 3); }); } });
w2("ichigo", "barehand", { hit(e, t) { const d = t.dimension; w2Star(d, w2Near(e, t), W2S.dark, 2.6); later(1, () => w2Star(d, aim(t), W2S.white, 1.6)); w2Ring(d, t.location, W2S.dark, 3); } });
w2("aizen", "kurohitsugi", { cast(e, s, t) {  // Black Coffin: the black walls close round the enemy, then the spears pierce
  if (!aliveT(t)) return; const d = t.dimension;
  w2Ring(d, t.location, W2S.dark, 2);
  every(3, 8, (i) => {
    if (!alive(t)) return false;
    const c = aim(t);
    for (let k = 0; k < 2; k++) { const a = Math.random() * 6.283, from = V.add(c, { x: Math.cos(a) * 2.4, y: Math.random() * 1.8 - 0.6, z: Math.sin(a) * 2.4 }); w2Shaft(d, from, V.add(c, V.mul(V.norm(V.sub(c, from)), 0.6)), W2S.dark, 0.25, 5, 1); }
    if (i === 7) w2Star(d, c, W2S.dark, 3);
  });
} });
w2("makima", "bang", { hit(e, t) { const d = t.dimension; w2Star(d, aim(t), W2S.blood, 2.2); w2Mark(d, t.location, "splat", 1.4); } });
w2("makima", "kneel", { cast(e, s, t) { later(4, () => { if (!alive(t)) return; const d = t.dimension; w2Mark(d, t.location, "crater", 2.2); w2Ring(d, t.location, W2S.dark, 3); w2Star(d, V.up(t.location, 0.3), W2S.dark, 1.8); }); } });
w2("makima", "dominate", { cast(e, s, t) {  // her ringed eyes, and the same rings closing round the enemy's head
  const d = e.dimension, eye = V.up(e.location, 1.65), f = alive(t) ? V.norm(V.sub(aim(t), eye)) : e.getViewDirection();
  w2Disc(d, V.add(eye, V.mul(f, 0.4)), f, W2S.gold, 0.6, 8);
  later(4, () => { if (!alive(t)) return; every(3, 4, (i) => { if (alive(t)) w2Halo(d, V.up(t.location, 1.7), i % 2 ? W2S.red : W2S.gold, 1.6 - i * 0.3, 8); }); });
}, span: 30, hit: star(W2S.gold, 1.2) });
w2("denji", "chainwhip", { cast(e, s, t) { if (!aliveT(t)) return; w2Shaft(e.dimension, V.up(e.location, 1.2), aim(t), W2S.chain, 0.35, 8, 4); }, hit: star(W2S.blood, 1.2) });
w2("aki", "curse", { hit(e, t, i) {  // three stabs of the nail sword, then the Curse Devil crushes what it marked
  const d = t.dimension;
  if (i < 3) { w2Star(d, w2Near(e, t), W2S.purple, 1); w2Cut(d, aim(t), w2CutDir(e, aim(t)), W2S.white, 1, [0, 60, 0][i], 3); return; }
  w2Star(d, aim(t), W2S.dark, 3); w2Ring(d, t.location, W2S.purple, 4); w2Mark(d, t.location, "crack", 2);
}, span: 20 });
w2("aki", "future", { hit(e, t, i) { const d = t.dimension; w2Cut(d, aim(t), w2CutDir(e, aim(t)), W2S.white, i === 2 ? 2 : 1.5, [20, -55, 0][i % 3], 4); w2Star(d, w2Near(e, t), W2S.white, i === 2 ? 1.6 : 0.8); } });
w2("killua", "heart", { hit(e, t) { const d = t.dimension; w2Star(d, w2Near(e, t), W2S.blood, 1.4); w2Mark(d, t.location, "splat", 1.2); } });
w2("killua", "thunderbolt", { cast(e, s, t) { later(6, () => {  // lightning hurled down out of the sky onto the target
  if (!alive(t)) return; const d = t.dimension;
  w2Shaft(d, V.up(t.location, 14), V.up(t.location, 0.2), W2S.bolt, 0.9, 6, 2); w2Star(d, aim(t), W2S.bolt, 3); w2Ring(d, t.location, W2S.bolt, 4); w2Mark(d, t.location, "scorch", 2);
}); } });
w2("deku", "blackwhip", { cast(e, s, t) {  // black tendrils lash out and seize the target
  if (!aliveT(t)) return; const d = e.dimension, { pos } = handPos(e, t), side = sideOf(w2Flat(e, t));
  w2Shaft(d, pos, aim(t), W2S.whip, 0.4, 8, 5); w2Shaft(d, V.add(pos, V.mul(side, 0.3)), V.add(aim(t), { x: 0, y: 0.4, z: 0 }), W2S.whip, 0.28, 8, 6);
}, hit: star(W2S.whip, 1.6) });
const giantFist = (skin) => ({ span: 12, hit(e, t) {  // the giant fist lands
  const d = t.dimension; w2Star(d, w2Near(e, t), skin, 3.4); later(1, () => w2Star(d, aim(t), W2S.white, 2)); w2Ring(d, t.location, skin, 5); w2Mark(d, t.location, "crater", 2.4);
} });
w2("deku", "detroit", giantFist(W2S.ofa));
w2("allmight", "detroit", giantFist(W2S.white));
w2("allmight", "uss", giantFist(W2S.ofa));
w2("gon", "adultrock", giantFist(W2S.gold));
w2("todoroki", "icewall", { cast(e, s, t) {  // a glacier racing along the ground
  const d = e.dimension, from = e.location, f = w2Flat(e, t), side = sideOf(f);
  every(1, 12, (i) => {
    const p = V.add(from, V.mul(f, 2 + i * 1.6));
    for (const sg of [-1, 1]) {
      const base = V.add(p, V.add(V.mul(side, sg * (0.3 + Math.random() * 0.5)), { x: 0, y: -0.3, z: 0 }));
      w2Shaft(d, base, V.add(base, V.add(V.mul(side, sg * 0.6), V.add(V.mul(f, 0.4), { x: 0, y: 2 + Math.random() * 1.5 + i * 0.08, z: 0 }))), W2S.ice, 0.55 + Math.random() * 0.2, 30 - i, 2);
    }
    if (i % 3 === 0) w2Star(d, V.up(p, 0.5), W2S.ice, 1.4);
  });
} });
w2("hisoka", "bungee", { cast(e, s, t) {  // the pink gum stuck between his finger and the enemy, stretching and snapping back
  if (!aliveT(t)) return; const d = e.dimension;
  const a0 = V.up(e.location, 1.2), v = spawnVfx(d, 0, a0, { skin: W2S.pink, size: 0.2, dir: V.norm(V.sub(aim(t), a0)), life: 50 });
  every(1, 40, () => {
    if (!v?.isValid || !alive(t) || !e.isValid) { killVfx(v); return false; }
    const a = V.up(e.location, 1.2), b = aim(t);
    orientVfx(v, a, V.norm(V.sub(b, a))); vset(v, "ab:len", clamp(V.dist(a, b), 0.1, 80));
  });
  later(40, () => killVfx(v));
}, span: 4, hit: star(W2S.pink, 1.6) });
w2("kurapika", "chainjail", { cast(e, s, t) { later(4, () => {  // the chain coils round the enemy
  if (!alive(t)) return; const d = t.dimension, c = t.location;
  let prev = V.add(c, { x: 0.9, y: 0.2, z: 0 });
  for (let k = 1; k <= 8; k++) { const a = k * 1.1, p = V.add(c, { x: Math.cos(a) * 0.9, y: 0.2 + k * 0.22, z: Math.sin(a) * 0.9 }); w2Shaft(d, prev, p, W2S.chain, 0.25, 30, 1); prev = p; }
}); }, hit: star(W2S.white, 1.2) });
w2("kurapika", "judgment", { cast(e, s, t) { later(4, () => { if (!alive(t) || !e.isValid) return; const { pos } = handPos(e, t), b = V.up(t.location, 1.25);
  w2Shaft(e.dimension, pos, b, W2S.chain, 0.25, 24, Math.ceil(Math.max(6, V.dist(pos, b) * 2.2) / 3)); }); }, hit: star(W2S.red, 1.4) });
w2("kurapika", "stealchain", { cast(e, s, t) { later(4, () => { if (!alive(t) || !e.isValid) return; const d = e.dimension, { pos } = handPos(e, t), b = aim(t);
  w2Shaft(d, pos, b, W2S.chain, 0.22, 10, 2);
  for (let k = 0; k < 4; k++) later(2 + k * 2, () => { if (e.isValid) w2Mote(d, b, V.norm(V.sub(pos, b)), W2S.red, 0.35, 0.5, V.dist(pos, b)); });
}); }, hit: star(W2S.red, 1.2) });
w2("beerus", "hakai", { cast(e, s, t) {  // the target glows purple-white, then crumbles into rising motes
  if (!aliveT(t)) return; const d = t.dimension;
  const o = w2Orb(d, aim(t), W2S.hakai, 2.2, 20, 8, 0.2);
  every(1, 18, () => { if (!o?.isValid || !alive(t)) return false; try { if (V.dist(o.location, aim(t)) > 0.04) o.teleport(aim(t)); } catch (err) { return false; } });
  w2Ring(d, t.location, W2S.hakai, 2.4);
}, hit(e, t) {
  const d = t.dimension; w2Star(d, aim(t), W2S.hakai, 3); later(1, () => w2Star(d, aim(t), W2S.white, 2));
  for (let k = 0; k < 8; k++) later(k, () => { if (t.isValid) w2Mote(d, V.add(t.location, { x: (Math.random() - 0.5) * 0.9, y: 0.3 + Math.random() * 1.6, z: (Math.random() - 0.5) * 0.9 }), { x: 0, y: 1, z: 0 }, k % 2 ? W2S.white : W2S.purple, 0.3, 0.18, 3); });
} });
w2("whis", "barrier", { cast(e, s) {  // a clear sphere of light round him
  const d = e.dimension, v = w2Orb(d, V.up(e.location, 1), W2S.shinra, 4.4, 120, 6, 0.3);
  every(1, 118, () => { if (!v?.isValid || !e.isValid) return false; const p = V.up(e.location, 1); try { if (V.dist(v.location, p) > 0.04) v.teleport(p); } catch (err) { return false; } });
} });
w2("netero", "guanyin", { hit(e, t, i) { const d = t.dimension; w2Star(d, V.up(t.location, 1 + Math.random()), W2S.gold, 2.2); if (i % 2) w2Ring(d, t.location, W2S.gold, 2.2); }, span: 30 });
w2("akaza", "afterglow", { cast(e) {  // a storm of blows in every direction, blue-silver light everywhere
  const d = e.dimension;
  every(2, 12, (i) => {
    if (!e.isValid) return false;
    for (let k = 0; k < 2; k++) { const a = Math.random() * 6.283, r = 1.5 + Math.random() * 4; w2Star(d, V.add(e.location, { x: Math.cos(a) * r, y: 0.4 + Math.random() * 2.2, z: Math.sin(a) * r }), k ? W2S.white : W2S.kame, 1); }
    if (i % 4 === 0) w2Ring(d, e.location, W2S.kame, 2 + i * 0.4);
  });
} });
w2("shigaraki", "decay", { cast(e) {  // all five fingers on the ground: the decay spreads through the earth
  const d = e.dimension, c = e.location;
  const g = groundUnder(d, V.up(c, 0.3));
  if (g !== undefined) { const v = fx2d(d, "ab:fx2d_mark", { x: c.x, y: g + 0.03, z: c.z }, MARK.decay, 11.5, 100, { roll: Math.random() * 360 }); growVfx(v, 24, 0.1); }
  every(3, 8, (i) => { w2Ring(d, c, W2S.dust, 1.5 + i * 1.3); const a = Math.random() * 6.283, r = 1 + i; w2Star(d, V.add(c, { x: Math.cos(a) * r, y: 0.3, z: Math.sin(a) * r }), W2S.dust, 1.2); });
} });
w2("meruem", "kingspeed", { hit(e, t, i) { const d = t.dimension; w2Star(d, w2Near(e, t), W2S.purple, i === 6 ? 3 : 1.2); if (i === 6) w2Ring(d, t.location, W2S.purple, 3); } });
w2("meruem", "en", { cast(e) { const d = e.dimension; for (let k = 0; k < 5; k++) later(k * 2, () => { if (e.isValid) w2Ring(d, e.location, W2S.purple, 3 + k * 2.4); }); w2Star(d, V.up(e.location, 1), W2S.purple, 2); } });
w2("meruem", "synthesis", { cast(e, s, t) {  // he drinks the enemy's aura: violet motes stream into him
  const d = e.dimension;
  every(3, 6, () => { if (!alive(t) || !e.isValid) return false; const a = aim(t), b = V.up(e.location, 1.3);
    for (let k = 0; k < 2; k++) w2Mote(d, V.add(a, { x: (Math.random() - 0.5) * 0.6, y: (Math.random() - 0.5) * 0.6, z: (Math.random() - 0.5) * 0.6 }), V.norm(V.sub(b, a)), W2S.purple, 0.35, 0.45, V.dist(a, b)); });
}, span: 20, hit: star(W2S.purple, 0.8) });
w2("meruem", "gungi", { cast(e, s, t) { if (alive(t)) w2Halo(t.dimension, V.up(t.location, 0.1), W2S.gold, 2.2, 14); }, hit(e, t) { w2Star(t.dimension, w2Near(e, t), W2S.gold, 1.6); } });
w2("saitama", "sidehops", { hit(e, t) { const d = t.dimension; w2Star(d, w2Near(e, t), W2S.white, 3); w2Ring(d, t.location, W2S.white, 4); } });
w2("saitama", "tableflip", { cast(e, s, t) {  // the ground flipped like a table: a wave of earth rolling forward
  const d = e.dimension, o = e.location, f = w2Flat(e, t), yaw = (Math.atan2(-f.x, f.z) * 180) / Math.PI + 90;
  every(2, 8, (i) => { if (!e.isValid) return false; const p = V.add(o, V.mul(f, 2 + i * 1.8)); w2Ring(d, p, W2S.dust, 2.4); w2Star(d, V.up(p, 0.6), W2S.dust, 1.6); if (i % 2 === 0) w2Mark(d, p, "gash", 2, yaw); });
} });
w2("jinwoo", "authority", { cast(e, s, t) { if (!aliveT(t)) return; w2Star(t.dimension, aim(t), W2S.purple, 1.2); },
  hit(e, t) { const d = t.dimension; w2Star(d, aim(t), W2S.hakai, 2.6); w2Ring(d, t.location, W2S.hakai, 3); w2Mark(d, t.location, "crater", 2); } });
w2("jinwoo", "exchange", { pre(e) { return V.up(e.location, 1); }, cast(e, s, t, p) { if (p) w2Star(e.dimension, p, W2S.hakai, 1.2); }, hit: star(W2S.purple, 1.4) });
// guards: the shield itself drawn in 2D
w2("aizen", "danku", { cast(e, s, t) {  // Danku: a clear pane of kido between him and the enemy
  const f = flatDir(e.location, alive(t) ? t.location : V.add(e.location, e.getViewDirection()));
  w2Disc(e.dimension, V.add(V.up(e.location, 1.2), V.mul(f, 1.4)), f, W2S.shinra, 2.6, 60, 8);
} });
w2("jiren", "barrier", { cast(e) { const d = e.dimension; w2Disc(d, V.up(e.location, 1.1), e.getViewDirection(), W2S.red, 1.8, 34, 6); w2Ring(d, e.location, W2S.red, 2.4); } });
w2("kenpachi", "barehand", { cast(e) { w2Halo(e.dimension, V.up(e.location, 0.06), W2S.gold, 1.6, 40); } });
// the user (2.9.4): the per-technique 2D drawings above are not from the anime; they are switched off (kept here, unused)
// for (const [id, abs] of Object.entries(W2FX)) for (const [abId, fx] of Object.entries(abs)) w2Wrap(id, abId, fx);
if (W2_MISSING.length) warn("w2missing", W2_MISSING.join(", "));
system.runInterval(() => {  // forget effects removed elsewhere (the TTL sweep) and finished techniques
  try {
    const t = now();
    for (const [k, b] of W2_BORN) if (t - b > 2400) { W2_BORN.delete(k); W2_FLY.delete(k); }
    for (const [k, on] of W2_ON) if (on.until < t - 20) W2_ON.delete(k);
  } catch (err) { warn("w2prune", err); }
}, 200);
globalThis.AB_W2 = { W2STAT, W2FX };
// ==== W2 end ====
// ==== R2 begin ====  power balance back to the 2.8.1 scale, the Dragon Ball reveal rule; beams grow along their length
// ---------------- 1. power numbers: back to the 2.8.1 scale (W4 had raised Ultra Instinct, Cell and Goku Black's base)
// Inside Dragon Ball the order stays: Jiren's Full Power (800) under Ultra Ego Vegeta (820, up to +10% ego) under Ultra
// Instinct Goku (1000); Beerus and Whis far above. Gohan's top form is Ultimate (Mystic), close to Vegeta's Blue.
GOKU.forms[6].power = 1000;
JIREN.forms[1].power = 800;
GOKU_BLACK.forms[0].power = 300;
for (const [i, p] of [[0, 150], [1, 200], [2, 250], [3, 290]]) if (CELL.forms[i]) CELL.forms[i].power = p;
if (VEGETA.forms[5]?.label === "Super Saiyan Blue Evolution") VEGETA.forms[5].power = 700;
VEGETA.forms[6].power = 820;
// Gohan: no Beast form (the user: Gohan has the Ultimate form, not Beast); Ultimate (Mystic) is his top form. Beast's
// own techniques go with it (the Beast Kamehameha); the Special Beam Cannon he learned from Piccolo stays, in Ultimate.
const R2G = G;  // the form test (named apart so tools/check_script.py reads each fighter's own block only)
if (GOHAN.forms[4]?.label === "Beast") {
  GOHAN.forms.length = 4;
  GOHAN.thresholds = GOHAN.thresholds.slice(0, 3);
  GOHAN.formSound = GOHAN.formSound.slice(0, 4);
  GOHAN.forms[3].power = 600;
  GOHAN.abilities = GOHAN.abilities.filter((a) => a.id !== "beastkame");
  for (const a of GOHAN.abilities) {
    if (a.id === "sbc") a.cond = R2G(3);
    if (a.id === "ultrush") a.cond = R2G(3);
    if (a.id === "rage") a.cond = R2G(1, 2, 3);
  }
  ARENA_BREAK["ab:gohan"] = (ARENA_BREAK["ab:gohan"] ?? []).filter((x) => x !== "beastkame");
  if (TRANSFORM_LINES["ab:gohan"]) TRANSFORM_LINES["ab:gohan"].length = Math.min(TRANSFORM_LINES["ab:gohan"].length, 4);
}
// Saitama: as strong as Rimuru at his peak (the user). He still only gets serious when he has to: his everyday self
// (Caped Baldy) is already far above every fighter outside Dragon Ball, so against them he never needs more.
SAITAMA.forms[0].power = 420;
SAITAMA.forms[1].power = 760;
potentialCache.clear();

// ---------------- the Dragon Ball reveal rule (replaces W4's "God red hair vs non-Dragon Ball / full forms vs Rimuru")
// Against anyone outside Dragon Ball (Rimuru and Saitama included) a Dragon Ball fighter transforms only as far as the
// opponent needs (W3's "stronger side" reveal: lowest form that is enough, one step at a time as the fight demands, never
// the "goes all out" roll), and never above: Goku and Vegeta Super Saiyan Blue (no Ultra Instinct, Blue Evolution or
// Ultra Ego), Gohan Ultimate, Gogeta Super Saiyan, Broly Super Saiyan (not the Legendary Full Power), Frieza Golden
// (not Black), Goku Black Rose, Jiren his base (never Full Power), Kestrel Lens Unsealed, Beerus and Whis their first
// form. Against Dragon Ball fighters every form is open, as the fight needs it.
W4_FULL_VS.clear();
Object.assign(W4_CAP, { "ab:goku": 5, "ab:vegeta": 4, "ab:gohan": 3, "ab:gogeta": 1, "ab:broly": 2, "ab:frieza": 1, "ab:goku_black": 1,
  "ab:jiren": 0, "ab:kestrel": 1, "ab:beerus": 0, "ab:whis": 0 });
const r2TryTransform = tryTransform;
tryTransform = function (e, s, target, tick, defensive = false, stunned = false) {  // eslint-disable-line no-func-assign
  try {
    if (e && W4_DB.has(e.typeId) && alive(target) && !isBoss(e)) {
      const p = w4Principal(target);
      if (p && isFighter(p) && !W4_DB.has(p.typeId)) {
        const R = w3RevealMode(e, s, target, tick);
        if (R) R.allOut = false;   // only what this opponent needs, never all out against them
      }
    }
  } catch (err) { warn("r2reveal", err); }
  return r2TryTransform(e, s, target, tick, defensive, stunned);
};
// ---------------- 2. beams grow along their LENGTH (the user: "like a progress bar from 1% to 100%")
// The painted shaft keeps its width from the first frame; the client draws the tip travelling out from the hands at the
// script's speed (tools/fx2d.py type_beam, ab:mv), and the hits follow that tip tick by tick (beam(): hitSegment from the
// last reach to the new one), so nothing is struck before the tip gets there. The tip used to cross the whole arena in
// 7-8 ticks (a flash: the eye only saw the width); now it travels out over about a second for a big beam.
function r2BeamTicks(len, width, ticks) {
  const speed = (width ?? 1) < 0.7 ? 5 : 2.4;   // blocks a tick: finger beams (Death Beam, Hawk-Lens Shot) stay quick
  return Math.max(ticks ?? 8, Math.ceil((len ?? 45) / speed));
}
const r2Beam0 = beam;
beam = function (src, target, o) {  // eslint-disable-line no-func-assign
  const ticks = r2BeamTicks(o.length ?? 45, o.width, o.ticks ?? 8);
  try {
    if (isFighter(src) && src.isValid) {  // the caster holds the firing pose until the tip has gone all the way out
      const st = state(src);
      st.r2BeamUntil = now() + ticks + 2;
      st.busyUntil = Math.max(st.busyUntil ?? 0, now() + ticks + 2);
    }
  } catch (err) { warn("r2beam", err); }
  return r2Beam0(src, target, { ...o, ticks });
};
const r2SetPose0 = setPose;
setPose = function (e, pose) {  // eslint-disable-line no-func-assign
  try {
    const st = pose === 0 && e && e.isValid ? states.get(e.id) : undefined;
    if (st && (st.r2BeamUntil ?? 0) > now()) {  // "back to guard" while the beam is still going out: after it
      const p0 = st.pose;
      later(st.r2BeamUntil - now(), () => { if (e.isValid && st.pose === p0) r2SetPose0(e, 0); });
      return;
    }
  } catch (err) { /* ignore */ }
  return r2SetPose0(e, pose);
};
// ---------------- 3. the big signature techniques as 2D + 3D at once (tools/fx2d.py: the core bones, ab:c3)
// Their beam or ball gets a solid core - an octagonal rod with a round voxel head, a rounded voxel ball - in the
// technique's own colours (the white-hot heart on top, the body colour below), and the painted 2D layer (outline,
// glow, streaks, swirl) stays round it. Only these techniques, only their own energy (no new drawing, nothing on the
// ground, no star), never in a clash (the core is switched off the moment its caster is locked in one).
const R2_CORE = new Set([
  "ab:goku|kame", "ab:goku|godkame", "ab:goku|superkame", "ab:goku|uikame", "ab:goku|itkame", "ab:goku|spiritbomb",
  "ab:gohan|kame", "ab:gohan|masenko", "ab:gohan|fatherson",
  "ab:vegeta|galick", "ab:vegeta|finalflash", "ab:vegeta|finalflashmax", "ab:vegeta|bigbang",
  "ab:cell|cellkame", "ab:cell|solarkame", "ab:goku_black|blackkame", "ab:gogeta|bbkame", "ab:frieza|deathball",
  "ab:naruto_kid|rasengan", "ab:naruto_teen|rasengan", "ab:naruto_teen|odama", "ab:naruto_adult|rasengan",
  "ab:naruto_adult|odama", "ab:minato|minatorasen",
  "ab:gojo|red", "ab:gojo|blue", "ab:gojo|maxred", "ab:gojo|maxblue", "ab:gojo|purple", "ab:gojo|purple200"]);
let R2_CTX = null;     // the caster whose signature technique is spawning its energy right now
const R2_CORED = new Map();   // effect id -> { v, src }
function r2CoreOf(src) {
  try {
    if (!src || !src.isValid || !isFighter(src)) return false;
    const s = state(src);
    return !!s.curAb && now() - (s.curAbAt ?? -999) < 200 && R2_CORE.has(src.typeId + "|" + s.curAb) && !inClash(src);
  } catch (err) { return false; }
}
function r2With(src, fn) {
  const prev = R2_CTX;
  R2_CTX = r2CoreOf(src) ? src : null;
  try { return fn(); } finally { R2_CTX = prev; }
}
{
  const sp0 = spawnVfx;
  spawnVfx = function (dim, kind, loc, o) {  // eslint-disable-line no-func-assign
    const v = sp0(dim, kind, loc, o);
    const src = R2_CTX;
    if (v && src && (kind === 0 || kind === 1)) {
      R2_CORED.set(v.id, { v, src });
      // a tick later (and once more): a value set in the tick it appears can be missed; a clash started by this very
      // call (beam met beam) has locked the caster by then, and its shapes get no core
      later(1, () => { if (v.isValid && !inClash(src)) vset(v, "ab:c3", 1); });
      later(2, () => { if (v.isValid && !inClash(src)) vset(v, "ab:c3", 1); });
    }
    return v;
  };
  const b0 = beam, p0 = projectile, c0 = chargeOrb;
  beam = function (src, target, o) { return r2With(src, () => b0(src, target, o)); };  // eslint-disable-line no-func-assign
  projectile = function (src, start, dir, o) { return r2With(src, () => p0(src, start, dir, o)); };  // eslint-disable-line no-func-assign
  chargeOrb = function (src, target, ticks, color, fromSize, toSize, pose) { return r2With(src, () => c0(src, target, ticks, color, fromSize, toSize, pose)); };  // eslint-disable-line no-func-assign
  // techniques that spawn their ball themselves (the Spirit Bomb overhead, the Death Ball on a finger, Gojo's orbs)
  for (const key of R2_CORE) {
    const [tid, aid] = key.split("|");
    const a = FIGHTERS[tid]?.abilities.find((x) => x.id === aid);
    if (!a || a.r2Core) continue;
    const run0 = a.run;
    a.run = function (e, s, t) { return r2With(e, () => run0.call(this, e, s, t)); };
    a.r2Core = true;
  }
}
{  // Rasengan against Chidori is a clash of its own: no core in it
  const rc0 = rasenganVsChidori;
  rasenganVsChidori = function (n, sk, o) { const p = R2_CTX; R2_CTX = null; try { return rc0(n, sk, o); } finally { R2_CTX = p; } };  // eslint-disable-line no-func-assign
}
system.runInterval(() => {  // the core goes the moment its caster is locked in a clash; forget the effects that are gone
  try {
    for (const [id, c] of R2_CORED) {
      if (!c.v.isValid) { R2_CORED.delete(id); continue; }
      if (inClash(c.src)) { vset(c.v, "ab:c3", 0); R2_CORED.delete(id); }
    }
  } catch (err) { warn("r2core", err); }
}, 2);
// ==== R2 end ====
// ==== R1 begin ====
// R1 (after 2.9.9): the Ten Shadows rise out of the shadow on the ground, canon fusions (Divine Dog: Totality,
// Sukuna's Merged Beast Agito) and Jinwoo's shadows returning on his mana.
// --- every shikigami rises out of a pool of shadow ON THE GROUND (never out of the sky): the spot is dropped onto the
// floor under it (Nue too: it climbs from there)
const _shadowShikiR1 = shadowShiki;
shadowShiki = function (e, type, at, look, life, o = {}) {  // eslint-disable-line no-func-assign
  const g = groundUnder(e.dimension, V.up(at, 2.5));
  return _shadowShikiR1(e, type, g === undefined ? at : { ...at, y: g }, look, life, o);
};
// Nue rises from Megumi's shadow beside him, then climbs and dives on the enemy
MEGUMI_SHIKI.nue.run = function (e, s, t) {
  busy(s, 16); setPose(e, 21); announce(e, "§b§lNue!");
  const dir = flatDir(e.location, t.location), at = V.add(e.location, V.mul({ x: -dir.z, y: 0, z: dir.x }, 1.8));
  const v = shadowShiki(e, CR.nue, at, t.location, 0);
  petOpen(v, t, 3, 18);   // out of the shadow first (its rise: 0.9 s)
  later(14, () => { if (e.isValid) setPose(e, 0); });
};
// Max Elephant rises out of a pool of shadow in front of the enemy, rears and stamps (the ground shakes under the
// enemy), then floods it from its trunk
MEGUMI_SHIKI.elephant.run = function (e, s, t) {
  busy(s, 18); setPose(e, 21); announce(e, "§9§lMax Elephant!");
  const dim = e.dimension, dir = flatDir(e.location, t.location);
  const at = V.add(t.location, V.mul(dir, -5));
  const v = shadowShiki(e, CR.elephant, at, V.add(at, V.mul(dir, 6)), 96);
  later(18, () => { if (v?.isValid) creaturePose(v, 3); });          // risen: the stomp (0.85 s to the crash)
  later(35, () => {
    if (!v?.isValid || !e.isValid) return;
    const c = V.add(v.location, V.mul(dir, 3));
    if (alive(t) && V.dist(t.location, c) < 6) {
      explosion(e, t.location, { radius: 4, dmg: 22 * powerOf(e) / 100, color: DUST, knock: 1.6 });
      stunFor(t, 10);
    }
    shake(dim, c, 0.6, 0.5); sound(dim, "random.explode", c, 0.6, 0.6);
  });
  later(44, () => { if (v?.isValid && e.isValid) elephantFlood(e, v, t); });
  later(16, () => { if (e.isValid) setPose(e, 0); });
};
// Mahoraga rises out of the summoner's shadow behind him (the shikigami's appear: tools/mahoraga.py)
summonMahoraga = function (e, t) {  // eslint-disable-line no-func-assign
  for (const p of petsOf(e)) if (p.type !== CR.mahoraga && p.type !== CR.agito) petGone(p);  // the others make way (Agito fights beside it)
  const dir = alive(t) ? flatDir(e.location, t.location) : flatDir({ x: 0, y: 0, z: 0 }, e.getViewDirection());
  let at = V.add(e.location, V.mul(dir, -3));
  const g = groundUnder(e.dimension, V.up(at, 2.5));
  if (g !== undefined) at = { ...at, y: g };
  const p = summonPet(e, CR.mahoraga, at, V.add(at, V.mul(dir, 10)), { wait: 22 });  // nothing until it has risen
  shadowPool(e.dimension, at, 16);
  return p;
};

// --- Divine Dog: Totality, as in the manga: when one of the Divine Dogs is destroyed, its twin inherits its power and
// becomes Totality. The fallen one can never be summoned again (no more pair of dogs for that summoner).
function r1DogFallen(p) {
  const o = p.owner;
  if (!o?.isValid) return;
  state(o).dogFallen = true;
  const twin = petsOf(o).find((q) => (q.type === CR.dogBlack || q.type === CR.dogWhite) && q.id !== p.id);
  if (!twin) return;
  later(10, () => {
    if (!petOk(twin) || !alive(o) || petsOf(o, CR.dogTotality).length) return;
    const at = { ...twin.v.location }, t = nearestEnemy(o, teamOf(o), 40);
    petGone(twin);   // it sinks into the shadow ...
    const v = shadowShiki(o, CR.dogTotality, at, t ? t.location : V.add(at, { x: 0, y: 0, z: 1 }), 0, { fallback: CR.dogBlack });  // ... and rises as Totality
    if (v && t) petOpen(v, t, 4, 18);   // its howl
  });
}
for (const ab of MEGUMI.abilities) {
  if (ab.id === "dogs") { const c0 = ab.cond; ab.cond = (e, s, c) => !state(e).dogFallen && (c0 ? c0(e, s, c) : true); }
  if (ab.id === "totality") {   // only once a Divine Dog has fallen (and its twin did not already become Totality)
    ab.cond = (e) => !!state(e).dogFallen && !petsOf(e, CR.dogTotality).length && !petsOf(e, CR.dogBlack).length &&
      !petsOf(e, CR.dogWhite).length && petRoom(e, 2);
  }
}

// --- Sung Jinwoo's shadows: a destroyed shadow re-forms out of his shadow after a while, as long as he has the mana for
// it; keeping the army out drains mana; with little mana left they stop coming back.
const R1_JW_RETURN = { [CR.shadowSoldier]: [100, 60], [CR.igris]: [160, 140], [CR.beru]: [160, 140], [CR.tank]: [160, 120] };  // [delay ticks, mana]
const R1_JW_UPKEEP = { [CR.shadowSoldier]: 0.5, [CR.igris]: 1.2, [CR.beru]: 1.2, [CR.tank]: 1.0 };   // mana per 5 ticks each
function r1ShadowReturn(p) {
  const o = p.owner, rt = R1_JW_RETURN[p.type];
  if (!rt || !o?.isValid || o.typeId !== "ab:jinwoo") return;
  later(rt[0], () => {
    if (!alive(o)) return;
    const s = state(o);
    if (s.energy - rt[1] < JINWOO.energy * 0.25) return;            // not enough mana: it stays in his shadow
    const t = nearestEnemy(o, teamOf(o), 48);
    if (!t) return;
    const elite = p.type !== CR.shadowSoldier;
    if (elite ? !petRoom(o, 1, p.type) : !petRoom(o, 1)) return;
    s.energy -= rt[1];
    const dir = flatDir(o.location, t.location), side = { x: -dir.z, y: 0, z: dir.x };
    let at = V.add(V.add(o.location, V.mul(dir, -1.5)), V.mul(side, (Math.random() - 0.5) * 4));
    const g = groundUnder(o.dimension, V.up(at, 2.5));
    if (g !== undefined) at = { ...at, y: g };
    const v = ariseShadow(o, p.type, at, t.location);
    if (v) petOpen(v, t, 3, PET_RISE);
  });
}
system.runInterval(() => {   // the upkeep of the shadow army
  try {
    const cost = new Map();
    for (const p of PETS.values()) {
      if (p.gone || !p.def.jw || !R1_JW_UPKEEP[p.type]) continue;
      cost.set(p.ownerId, (cost.get(p.ownerId) ?? 0) + R1_JW_UPKEEP[p.type]);
    }
    for (const p of PETS.values()) {
      const c = cost.get(p.ownerId);
      if (c === undefined || !p.owner?.isValid) continue;
      cost.delete(p.ownerId);
      const s = state(p.owner);
      s.energy = Math.max(0, s.energy - c);
    }
  } catch (err) { warn("jwUpkeep", err); }
}, 5);

const _petGoneR1 = petGone;
petGone = function (p, killed = false) {  // eslint-disable-line no-func-assign
  const was = !!p && !p.gone;
  _petGoneR1(p, killed);
  if (!was || !killed) return;
  try {
    if (p.type === CR.dogBlack || p.type === CR.dogWhite) r1DogFallen(p);
    if (p.def?.jw) r1ShadowReturn(p);
  } catch (err) { warn("petGoneR1", err); }
};

// --- Nue: Totality - Merged Beast Agito (Sukuna, in Megumi's body, vs Gojo: ch. 233-234): Nue merged with the Great
// Serpent, Tiger Funeral and Round Deer (tools/agito.py). It fights beside Mahoraga: it grabs and rakes with Nue's claws,
// throws electrified punches, runs Nue's current between its palms, and regenerates with Round Deer's reverse cursed
// technique.
PET_CAP["ab:sukuna"] = 5;   // Mahoraga (3) and Agito (2) together, as against Gojo
function agitoPunch(p, t, m) {
  later(m.hit - 3, () => { if (petOk(p)) fx(p.v.dimension, "flash", V.up(p.v.location, 3.2), C.nue, 1.2, 0.15); });
  later(m.hit, () => {
    if (!petOk(p) || !alive(t) || petDist(p.v, t) > p.def.reach + 1.6) return;
    pinkArc(t.dimension, V.up(p.v.location, 3.4), aim(t));
    sound(t.dimension, "ambient.weather.lightning.impact", aim(t), 0.25, 1.8);
    petHit(p, t, m.dmg, { big: true, launch: 0.6 });
    stunFor(t, 6);
  });
}
function agitoCurrent(p, t, m) {
  every(4, Math.floor((m.hit - 6) / 4), () => {
    if (!petOk(p)) return false;
    const f = flatDir(p.v.location, alive(t) ? t.location : V.add(p.v.location, { x: 0, y: 0, z: 1 }));
    fx(p.v.dimension, "flash", V.add(V.up(p.v.location, 3.6), V.mul(f, 1.6)), C.nue, 1.0, 0.12);
  });
  sound(p.v.dimension, "ambient.weather.lightning.impact", p.v.location, 0.2, 1.9);
  later(m.hit, () => {
    if (!petOk(p) || !alive(t)) return;
    pinkArc(t.dimension, V.up(p.v.location, 3.6), aim(t));
    fx(t.dimension, "flash", aim(t), C.nue, 1.8, 0.15);
    petHit(p, t, m.dmg, { big: true });
    stunFor(t, 10);
  });
}
PET[CR.agito] = { life: 640, speed: 0.34, reach: 3.0, gap: 14, slots: 2, col: C.nue, heavy: true, moves: [
  { pose: 1, hit: 12, len: 20, dmg: 9, w: 3 },                                   // the grab, then the claws rake across
  { pose: 2, hit: 10, len: 20, dmg: 12, w: 3, run: agitoPunch },                  // the electrified punch
  { pose: 3, hit: 26, len: 36, dmg: 14, w: 2, max: 12, cd: 120, run: agitoCurrent }] };  // the current between its palms
const _petHurtR1 = petHurt;
petHurt = function (ev, p, src, cause) {  // eslint-disable-line no-func-assign
  _petHurtR1(ev, p, src, cause);
  if (p.type !== CR.agito || ev.cancel || p.gone || now() < p.busyUntil || ev.damage < 4) return;
  p.busyUntil = now() + 10; p.nextAt = Math.max(p.nextAt, now() + 10);
  system.run(() => { if (petOk(p)) { setMove(p, false); creaturePose(p.v, 4); } });
  later(14, () => { if (petOk(p) && now() >= p.busyUntil) creaturePose(p.v, 0); });
};
system.runInterval(() => {   // Round Deer's reverse cursed technique: Agito's wounds close
  try {
    for (const p of PETS.values()) {
      if (p.gone || p.type !== CR.agito || !p.v.isValid) continue;
      const h = health(p.v);
      if (!h || h.currentValue >= h.effectiveMax) continue;
      h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + h.effectiveMax * 0.02));
      fx(p.v.dimension, "aura", V.up(p.v.location, 2.5), C.heal, 0.8, 0.4, { count: 4, speed: 0.6 });
      petTag(p);
    }
  } catch (err) { warn("agitoHeal", err); }
}, 20);
SUKUNA.abilities.push({ id: "agito", label: "Ten Shadows: Nue: Totality - Merged Beast Agito", cd: 900, cost: 420, min: 0, max: 30, weight: 6,
  cond: (e, s, c) => formOf(e) === 1 && c.hp < 0.6 && !petsOf(e, CR.agito).length && petRoom(e, 2),
  run(e, s, t) {  // Nue, the Great Serpent, Tiger Funeral and Round Deer merged into one: it rises out of his shadow
    busy(s, 20); setPose(e, 21); announce(e, "§5§lNue: Totality — Merged Beast Agito");
    for (const p of [...petsOf(e, CR.deer), ...petsOf(e, CR.nue), ...petsOf(e, CR.tigerFuneral)]) petGone(p);   // merged into it
    const dir = alive(t) ? flatDir(e.location, t.location) : { x: 0, y: 0, z: 1 };
    const at = V.add(e.location, V.mul({ x: -dir.z, y: 0, z: dir.x }, -3));
    const v = shadowShiki(e, CR.agito, at, alive(t) ? t.location : V.add(at, dir), 0, { wait: 22 });
    if (v && alive(t)) petOpen(v, t, 1, 22);
    later(16, () => { if (e.isValid) setPose(e, 0); });
  } });
// --- Job 4, canon abilities (docs/rebuild/r1/CANON_ABILITIES.md): nothing a character does not have in the anime/manga.
// Mahoraga never throws its cuts through the air (it fights with the blade in hand and adapts): the flying
// "Severing Slash" goes; the Sword of Extermination, its barrage and the wheel stay.
{ const i = MAHORAGA_GEN.abilities.findIndex((a) => a.id === "swordwave"); if (i >= 0) MAHORAGA_GEN.abilities.splice(i, 1); }
// The charged heavy strike keeps its wind-up for everyone, but the energy gathering on the fist / blade only shows on
// fighters who have an energy to show (ki, chakra, cursed energy, reiatsu, Nen, haki, mana...). These have none:
// Toji (no cursed energy at all), Saitama (plain strength), Eren in human form, the Chainsaw Man devil hunters and
// fiends, and the Demon Slayer swordsmen (Breathing is no glowing aura).
const R1_NO_AURA = new Set(["ab:toji", "ab:saitama", "ab:denji", "ab:power", "ab:aki", "ab:reze", "ab:makima",
  "ab:tanjiro", "ab:giyu", "ab:shinobu", "ab:rengoku", "ab:tengen", "ab:mitsuri", "ab:muichiro", "ab:gyomei",
  "ab:obanai", "ab:sanemi", "ab:yoriichi"]);
const _mcHandGlowR1 = mcHandGlow;
mcHandGlow = function (e, kind) {  // eslint-disable-line no-func-assign
  if (R1_NO_AURA.has(e.typeId) || (e.typeId === "ab:eren" && formOf(e) === 0)) return [];
  return _mcHandGlowR1(e, kind);
};
// ==== R1 end ====
