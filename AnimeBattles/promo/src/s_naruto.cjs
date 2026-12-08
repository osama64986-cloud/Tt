const { css, sky, title } = require("./common.cjs");
const P = Math.PI;
const BODY = ["body", "head", "hair", "rightArm", "leftArm", "rightLeg", "leftLeg", "hat", "jaw", "shroud*"];
module.exports = {
  W: 1920, H: 1080, css,
  bg: sky("#02030f", "#1b1f4a", "#5a3a6a", "160,170,230", [72, 22, 260, "#dfe8ff"]),
  floor: { base: "#2e3a2c", tone: "200,230,190", tiles: 28, size: 1600 },
  actors: [
    { m: "sasuke_war_perfect", pose: "sus_swing", t: 0.42, construct: 1, glowBones: ["sus"], hide: BODY, pos: [-140, 156 * 0.62 + 14, 0], ry: -P / 2 - 0.6, s: 0.62 },
    { m: "naruto_war_kurama", pose: ["kur_aim"], construct: 1, pos: [150, 0, -10], ry: P / 2 + 0.8, s: 1.0 },
  ],
  light: { keyPos: [100, 200, 260], keyI: 2.2, sky: 0x8090ff, amb: 0.9, rimPos: [300, 150, -300], rim: 0xff9a40, rimI: 3.5, rim2: 0xb070ff, rim2Pos: [-300, 150, -300], rim2I: 3.5, shadowBox: 400,
    points: [{ c: 0xb060ff, i: 2.5, p: [-150, 120, 80], d: 500 }, { c: 0xff8a30, i: 2.5, p: [170, 100, 80], d: 500 }] },
  camera: { pos: [0, 30, 680], look: [0, 112, 0], fov: 33 },
  fx(sc, f) {
    f.aura(sc, [-150, 0, 0], 0xa050ff, 220, 70, 90, 26);
    f.aura(sc, [175, 0, -60], 0xff8a20, 200, 70, 90, 26);
    f.ball(sc, [10, 120, 30], 0xffffff, 10);
    f.ball(sc, [10, 120, 30], 0xc070ff, 14);
    f.sparks(sc, [10, 120, 30], 0xffd0ff, 45, 90, 5);
    for (let i = 0; i < 6; i++) f.bolt(sc, [10, 120, 30], [10 + (f.rnd() - 0.5) * 160, 120 + (f.rnd() - 0.5) * 120, 30], i % 2 ? 0x9fd0ff : 0xd090ff, 9, 9, 0.9);
    for (let i = 0; i < 120; i++) f.glowAt(sc, [(f.rnd() - 0.5) * 900, f.rnd() * 300, -200 + f.rnd() * 300], i % 2 ? 0xffa040 : 0xb070ff, 3 + f.rnd() * 4, 0.8);
  },
  overlay: `<div class="vig"></div>` + title(["ANIME MULTIVERSE CLASH"], 60, 40, 84, {}) +
    `<div class="tag" style="left:64px;top:132px;font-size:34px">PERFECT SUSANOO <span style="color:#ffb030">VS</span> NARUTO &amp; KURAMA</div>
     <div class="tag" style="right:60px;bottom:50px;font-size:30px;text-align:right;opacity:.95">Giant constructs that fight beside you &mdash; the Susanoo shatters when broken</div>
     <div class="badge" style="right:60px;top:52px;font-size:46px">v2.0</div>`,
};
