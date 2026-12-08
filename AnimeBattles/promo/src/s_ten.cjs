const { css, sky, title } = require("./common.cjs");
const P = Math.PI;
const A = (m, pos, ry, s = 1, pose) => ({ m, pos, ry: P + ry, s, pose });
const actors = [
  A("megumi_shadows", [0, 0, 60], 0, 1, "two_fingers"),
  A("creature_divine_dog_white", [-26, 0, 66], 0.35),
  A("creature_divine_dog_black", [26, 0, 66], -0.35),
  A("creature_nue", [-50, 52, 10], 0.5, 1.1),
  A("creature_toad", [-70, 0, 40], 0.5),
  A("creature_max_elephant", [-110, 0, -40], 0.5, 1.1),
  A("creature_round_deer", [-50, 0, -30], 0.3),
  A("creature_great_serpent", [70, 0, -50], -0.4, 1.3),
  A("creature_piercing_ox", [70, 0, 40], -0.5),
  A("creature_tiger_funeral", [112, 0, -10], -0.6),
  A("creature_rabbit_escape", [-14, 0, 86], 0.2), A("creature_rabbit_escape", [12, 0, 90], -0.3), A("creature_rabbit_escape", [-40, 0, 84], 0.6), A("creature_rabbit_escape", [40, 0, 82], -0.6), A("creature_rabbit_escape", [2, 0, 100], 0),
  { m: "creature_mahoraga", pose: "mahoraga.base", pos: [0, 0, -170], ry: P, s: 1.35 },
];
module.exports = {
  W: 1920, H: 1080, css,
  bg: sky("#020208", "#141030", "#2a1a4a", "120,100,200", [50, 60, 900, "#4a2a8a"]),
  floor: { base: "#14121c", tone: "160,140,255", tiles: 26, line: "rgba(0,0,0,.6)", ring: "rgba(140,90,255,.35)", size: 900 },
  actors,
  light: { keyPos: [60, 160, 220], keyI: 2.4, amb: 0.9, sky: 0x9080ff, rimPos: [-200, 120, -200], rim: 0x8a50ff, rimI: 4, rim2: 0x40a0ff, rim2Pos: [200, 120, -200], rim2I: 3.5, shadowBox: 260,
    points: [{ c: 0xffffff, i: 1.4, p: [0, 60, 220], d: 0 }] },
  camera: { pos: [0, 20, 300], look: [0, 62, 0], fov: 34 },
  fx(sc, f) {
    // shadow pools under every shikigami
    for (const p of [[0, 60], [-26, 66], [26, 66], [-70, 40], [-110, -40], [-50, -30], [70, -50], [70, 40], [112, -10], [0, -170]]) for (let i = 0; i < 14; i++) f.glowAt(sc, [p[0] + (f.rnd() - 0.5) * 22, 1 + f.rnd() * 10, p[1] + (f.rnd() - 0.5) * 22], 0x7a40ff, 8 + f.rnd() * 8, 0.25, 2.2);
    f.aura(sc, [0, 0, 60], 0x6a30ff, 40, 8, 40, 6);
    for (let i = 0; i < 120; i++) f.glowAt(sc, [(f.rnd() - 0.5) * 500, f.rnd() * 200, -150 + f.rnd() * 250], i % 2 ? 0x8a60ff : 0x4090ff, 1.5 + f.rnd() * 2.5, 0.8);
  },
  overlay: `<div class="vig"></div>` + title(["TEN SHADOWS"], 960, 36, 130, { center: true }) +
    `<div class="tag" style="left:0;right:0;text-align:center;top:176px;font-size:36px">MEGUMI FUSHIGURO &bull; SUMMON HIS SHIKIGAMI &bull; <span style="color:#c9a0ff">MAHORAGA</span></div>
     <div class="tag" style="left:60px;bottom:44px;font-size:34px;font-family:Anton,sans-serif;letter-spacing:2px">ANIME MULTIVERSE CLASH</div>
     <div class="badge" style="right:60px;bottom:40px;font-size:44px">v2.0</div>`,
};
