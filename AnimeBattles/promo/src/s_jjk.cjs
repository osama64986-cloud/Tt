const { css, sky, title } = require("./common.cjs");
const P = Math.PI;
module.exports = {
  W: 1920, H: 1080, css,
  bg: sky("#05020c", "#3a0612", "#8a1a1a", "255,90,80", [80, 55, 700, "#ff3a2a"]) + `<div style="position:absolute;left:0;top:0;width:50%;height:100%;background:radial-gradient(ellipse at 30% 50%,rgba(60,120,255,.45),rgba(0,0,0,0) 60%)"></div>`,
  floor: { base: "#2a1c22", tone: "255,180,180", tiles: 24, line: "rgba(0,0,0,.5)", size: 900 },
  actors: [
    { m: "gojo_eyes", pose: "finger_up", t: 1.0, pos: [-52, 0, 10], ry: -P / 2 - 1.05 },
    { m: "sukuna_megumi", pose: "slash", t: 0.25, pos: [44, 0, 10], ry: P / 2 + 0.9 },
    { m: "creature_mahoraga", pose: "mahoraga.base", pos: [92, 0, -60], ry: P / 2 + 0.75, s: 0.72 },
  ],
  light: { keyPos: [-60, 140, 180], keyI: 2.3, amb: 0.8, sky: 0xffb0b0, rimPos: [200, 100, -150], rim: 0xff3020, rimI: 4, rim2: 0x4080ff, rim2Pos: [-200, 100, -150], rim2I: 4, shadowBox: 220,
    points: [{ c: 0x9a50ff, i: 3, p: [-20, 34, 40], d: 160 }, { c: 0xffffff, i: 1.6, p: [0, 40, 160], d: 0 }] },
  camera: { pos: [0, 12, 205], look: [8, 42, 0], fov: 32 },
  fx(sc, f) {
    // Hollow Purple charging in front of Gojo
    f.ball(sc, [-22, 30, 24], 0xa040ff, 7); f.ball(sc, [-22, 30, 24], 0xffffff, 4);
    f.ball(sc, [-34, 40, 14], 0x3070ff, 3.5); f.ball(sc, [-36, 22, 20], 0xff2020, 3.5);
    f.sparks(sc, [-22, 30, 24], 0xc080ff, 14, 60, 1.6);
    for (let r of [9, 11]) for (let i = 0; i < 30; i++) { const a = i / 30 * 6.283; f.glowAt(sc, [-52 + Math.cos(a) * r, 20 + Math.sin(a * 2) * 2, 10 + Math.sin(a) * r], 0x5aa0ff, 2.2, 0.7); }
    // Sukuna's slashes
    for (let k = 0; k < 7; k++) { const x = -5 + f.rnd() * 20, y = 18 + f.rnd() * 40; const a = (f.rnd() - 0.5) * 1.4; f.bolt(sc, [x - Math.cos(a) * 14, y - Math.sin(a) * 14, 20], [x + Math.cos(a) * 14, y + Math.sin(a) * 14, 20], 0xffd0d0, 2, 0.4, 0.3); }
    f.aura(sc, [44, 0, 10], 0xff2a2a, 40, 9, 50, 6);
    for (let i = 0; i < 80; i++) f.glowAt(sc, [(f.rnd() - 0.5) * 400, f.rnd() * 140, -100 + f.rnd() * 160], i % 3 ? 0xff4030 : 0x6090ff, 1.5 + f.rnd() * 2, 0.8);
  },
  overlay: `<div class="vig"></div>` + title(["ANIME MULTIVERSE CLASH"], 960, 34, 92, { center: true }) +
    `<div class="tag" style="left:0;right:0;text-align:center;top:140px;font-size:36px">GOJO <span style="color:#a06bff">VS</span> SUKUNA <span style="color:#ff5040">+</span> MAHORAGA</div>
     <div class="tag" style="left:60px;bottom:50px;font-size:28px">Mahoraga adapts to every hit &mdash; Hollow Purple, Domain Expansion, Malevolent Shrine</div>
     <div class="badge" style="right:60px;bottom:40px;font-size:44px">v2.0</div>`,
};
