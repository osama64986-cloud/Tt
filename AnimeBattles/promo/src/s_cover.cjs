const { css, sky, title } = require("./common.cjs");
const P = Math.PI;
const row = [
  ["ichigo_bankai", "cool_idle"], ["tanjiro_hinokami", "stance"], ["meruem_king", "arms_crossed"], ["sasuke_war_rinnegan", "cool_idle"],
  ["naruto_war_kcm", "stance"], ["goku_ui", "cool_idle"], ["luffy_g5", "arms_wide"], ["gojo_eyes", "finger_up"],
  ["vegeta_ssb", "arms_crossed"], ["sukuna_heian", "cool_idle"], ["frieza_black", "arms_crossed"], ["megumi_shadows", "cool_idle"],
];
const n = row.length;
const actors = row.map(([m, pose], i) => { const k = i - (n - 1) / 2; return { m, pose, pos: [k * 22, 0, 40 - Math.abs(k) * 6], ry: P - k * 0.07 }; });
actors.push({ m: "sasuke_war_perfect", pose: "sus_idle", pos: [-160, 156 * 0.62, -260], ry: P + 0.4, s: 0.62, construct: 1, glowBones: ["sus"], hide: ["body", "head", "hair", "rightArm", "leftArm", "rightLeg", "leftLeg", "hat", "jaw", "shroud*"] });
actors.push({ m: "naruto_war_kurama", pose: "kur_idle", pos: [170, 0, -200], ry: P - 0.45, s: 0.75, construct: 1, hide: ["body", "head", "hair", "rightArm", "leftArm", "rightLeg", "leftLeg", "hat", "jaw", "shroud*", "cape", "orbs"] });
actors.push({ m: "creature_mahoraga", pose: "mahoraga.base", pos: [0, 0, -420], ry: P, s: 1.7 });
module.exports = {
  W: 1920, H: 1080, css,
  bg: sky("#0d0626", "#7a2a6a", "#ff9a4a", "255,170,150", [50, 74, 900, "#ffcf80"]),
  floor: { base: "#3d3340", tone: "255,210,190", tiles: 24, ring: "rgba(255,190,120,.35)", size: 1100 },
  actors,
  light: { keyPos: [80, 160, 220], keyI: 2.8, rimPos: [-200, 120, -260], rim: 0xff70c0, rimI: 3, rim2: 0x70b0ff, rim2Pos: [220, 120, -260], rim2I: 3, shadowBox: 320, amb: 1.0 },
  camera: { pos: [0, 8, 270], look: [0, 54, 0], fov: 36 },
  fx(sc, f) {
    f.aura(sc, [-11, 0, 37], 0xd8e6ff, 44, 9, 50, 6);
    f.aura(sc, [22 * 2.5, 0, 40 - 2.5 * 6], 0x50a0ff, 40, 9, 40, 6);
    f.aura(sc, [-22 * 1.5, 0, 40 - 1.5 * 6], 0xffb030, 40, 9, 40, 6);
    f.glowAt(sc, [-150, 90, -240], 0xa060ff, 260, 0.35);
    f.glowAt(sc, [160, 90, -200], 0xff8030, 240, 0.3);
    for (let i = 0; i < 90; i++) f.glowAt(sc, [(f.rnd() - 0.5) * 700, f.rnd() * 220, -120 + (f.rnd() - 0.5) * 300], [0xffc060, 0xb080ff, 0x80c0ff][i % 3], 2 + f.rnd() * 3, 0.8);
  },
  overlay: `<div class="vig"></div>` + title(["ANIME MULTIVERSE CLASH"], 960, 34, 150, { center: true }) +
    `<div class="tag" style="left:0;right:0;text-align:center;top:205px;font-size:40px">70+ ANIME FIGHTERS &bull; TRANSFORMATIONS &bull; GIANT SUMMONS &bull; ARENA BATTLES</div>
     <div class="badge" style="right:70px;top:60px;font-size:54px">v2.0</div>
     <div class="tag" style="left:0;right:0;bottom:30px;text-align:center;font-size:26px;white-space:nowrap;opacity:.95">Minecraft Bedrock Add-On &mdash; Dragon Ball &bull; Naruto &bull; One Piece &bull; Jujutsu Kaisen &bull; Bleach &bull; Demon Slayer &bull; MHA &bull; HxH &bull; Chainsaw Man</div>`,
};
