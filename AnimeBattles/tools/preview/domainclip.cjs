// Domain prototype clip: renders the ab:domain_void entity (its geometry and its open / hold / collapse animations,
// evaluated per frame) around posed fighters, frame by frame, into OUT_DIR/f0000.png ...
// usage: node domainclip.cjs <RP dir> <OUT_DIR> [fps] [only-frame-list]
const fs = require("fs");
const path = require("path");
const { chromium } = require("playwright");
const [RP, OUT, FPS = "24", ONLY] = process.argv.slice(2);
const anims = Object.assign({}, ...fs.readdirSync(path.join(RP, "animations")).filter((f) => f.endsWith(".json")).map((f) => JSON.parse(fs.readFileSync(path.join(RP, "animations", f), "utf8")).animations))  // ab_NN.animation.json parts;
const b64 = (p) => "data:image/png;base64," + fs.readFileSync(p).toString("base64");
const geo = (id) => JSON.parse(fs.readFileSync(path.join(RP, "models/entity", id + ".geo.json")))["minecraft:geometry"][0];
const staticPose = (name, t = 0.6) => {  // a fighter's pose: numeric keyframes of one animation at time t
  const a = anims[`animation.ab.${name}`]; const out = {};
  if (!a) return out;
  for (const [b, ch] of Object.entries(a.bones ?? {})) {
    const pick = (c) => { if (!c) return null; if (Array.isArray(c)) return c.map((x) => (typeof x === "number" ? x : 0));
      const ks = Object.keys(c).map(Number).sort((x, y) => x - y); let k = ks[0]; for (const q of ks) if (q <= t) k = q;
      const v = c[Object.keys(c).find((s) => Number(s) === k)]; const vv = v.post ?? v.pre ?? v; return (Array.isArray(vv) ? vv : [vv, vv, vv]).map((x) => (typeof x === "number" ? x : 0)); };
    out[b] = { rotation: pick(ch.rotation) ?? [0, 0, 0], position: pick(ch.position) ?? [0, 0, 0], scale: pick(ch.scale) ?? [1, 1, 1] };
  }
  return out;
};
const data = {
  dom: { geo: geo("domain_void"), tex: b64(path.join(RP, "textures/entity/vfx/domain_void.png")),
    open: anims["animation.ab.domain_void.open"], hold: anims["animation.ab.domain_void.hold"], collapse: anims["animation.ab.domain_void.collapse"] },
  gojo: { geo: geo("gojo_eyes"), tex: b64(path.join(RP, "textures/entity/gojo/eyes.png")), pose: staticPose("void_sign") },
  sukuna: { geo: geo("sukuna_heian"), tex: b64(path.join(RP, "textures/entity/sukuna/heian.png")), pose: staticPose("idle") },
};
const three = fs.readFileSync(path.join(__dirname, "node_modules/three/build/three.module.js"), "utf8");
const W = Number(process.env.W ?? 960), H = Number(process.env.H ?? 540);
const html = `<!doctype html><html><body style="margin:0;background:#000">
<script type="module">
${three.replace(/export \{[\s\S]*?\};\s*$/m, "")}
const D = ${JSON.stringify(data)}; const W = ${W}, H = ${H};
const renderer = new WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setSize(W, H); document.body.appendChild(renderer.domElement);
const D2 = Math.PI / 180;
const M = { sin: (d) => Math.sin(d * D2), cos: (d) => Math.cos(d * D2), mod: (a, b) => a % b, abs: Math.abs, min: Math.min, max: Math.max };
const mol = (x, lt) => typeof x === "number" ? x : Function("Q", "M", "return (" + String(x).replace(/query\\./g, "Q.").replace(/math\\./g, "M.") + ");")({ life_time: lt }, M);
const vec = (v, lt) => (Array.isArray(v) ? v : [v, v, v]).map((c) => mol(c, lt));
function chan(ch, t, lt, anim) {
  if (Array.isArray(ch) || typeof ch !== "object") return vec(ch, lt);
  const ks = Object.keys(ch).map(Number).sort((a, b) => a - b);
  if (anim.loop === "hold_on_last_frame" || anim.loop === undefined) t = Math.min(t, ks[ks.length - 1]);
  const val = (k) => vec(ch[Object.keys(ch).find((s) => Number(s) === k)], lt);
  if (t <= ks[0]) return val(ks[0]);
  for (let i = 0; i < ks.length - 1; i++) if (t <= ks[i + 1]) { const a = val(ks[i]), b = val(ks[i + 1]), f = (t - ks[i]) / (ks[i + 1] - ks[i]); return a.map((c, j) => c + (b[j] - c) * f); }
  return val(ks[ks.length - 1]);
}
const PF = { px: "east", nx: "west", py: "up", ny: "down", pz: "south", nz: "north" }; const order = ["px", "nx", "py", "ny", "pz", "nz"];
const faceRects = (u, v, s) => { const [w, h, d] = s; return { px: [u, v + d, d, h], nx: [u + d + w, v + d, d, h], py: [u + d, v, w, d], ny: [u + d + w, v, w, d], pz: [u + 2 * d + w, v + d, w, h], nz: [u + d, v + d, w, h] }; };
const rects = (c) => { if (Array.isArray(c.uv)) return faceRects(c.uv[0], c.uv[1], c.size); const r = {};
  for (const [k, f] of Object.entries(PF)) { const fd = c.uv[f]; if (!fd) { r[k] = null; continue; } let [x, y] = fd.uv, [w, h] = fd.uv_size; if (w < 0) { x += w; w = -w; } if (h < 0) { y += h; h = -h; } r[k] = [x, y, w, h]; } return r; };
function build(m, tex, matFor) {
  const TW = m.geo.description.texture_width, TH = m.geo.description.texture_height;
  const root = new Group(), G = {}, piv = {};
  for (const b of m.geo.bones) piv[b.name] = [-b.pivot[0], b.pivot[1], b.pivot[2]];
  for (const b of m.geo.bones) {
    const g = new Group(); g.rotation.order = "ZYX"; G[b.name] = g; g.userData.b = b;
    const mat = matFor(b.name);
    for (const c of b.cubes ?? []) {
      const inf = c.inflate ?? 0;
      const gm = new BoxGeometry(c.size[0] + 2 * inf || 0.01, c.size[1] + 2 * inf || 0.01, c.size[2] + 2 * inf || 0.01);
      const uv = gm.attributes.uv, rr = rects(c);
      order.forEach((f, fi) => { const [x, y, w, h] = rr[f] ?? [0, 0, 0, 0]; const u0 = x / TW, u1 = (x + w) / TW, vt = 1 - y / TH, vb = 1 - (y + h) / TH;
        [[u0, vt], [u1, vt], [u0, vb], [u1, vb]].forEach((q, k) => uv.setXY(fi * 4 + k, q[0], q[1])); });
      const mesh = new Mesh(gm, mat);
      const from = [-(c.origin[0] + c.size[0]), c.origin[1], c.origin[2]];
      const ctr = [from[0] + c.size[0] / 2, from[1] + c.size[1] / 2, from[2] + c.size[2] / 2], bp = piv[b.name];
      if (c.rotation) { const pv = [-c.pivot[0], c.pivot[1], c.pivot[2]]; const pg = new Group(); pg.rotation.order = "ZYX";
        pg.position.set(pv[0] - bp[0], pv[1] - bp[1], pv[2] - bp[2]); pg.rotation.set(-c.rotation[0] * D2, -c.rotation[1] * D2, c.rotation[2] * D2);
        mesh.position.set(ctr[0] - pv[0], ctr[1] - pv[1], ctr[2] - pv[2]); pg.add(mesh); g.add(pg);
      } else { mesh.position.set(ctr[0] - bp[0], ctr[1] - bp[1], ctr[2] - bp[2]); g.add(mesh); }
    }
  }
  for (const [n, g] of Object.entries(G)) { const b = g.userData.b; const par = b.parent && G[b.parent] ? b.parent : null; (par ? G[par] : root).add(g); }
  const apply = (pose) => {
    for (const [n, g] of Object.entries(G)) {
      const b = g.userData.b, p = pose[n] ?? { rotation: [0, 0, 0], position: [0, 0, 0], scale: [1, 1, 1] };
      const par = b.parent && G[b.parent] ? b.parent : null; const pp = par ? piv[par] : [0, 0, 0], bp = piv[n];
      const r = (b.rotation ?? [0, 0, 0]).map((v, k) => v + p.rotation[k]);
      g.rotation.set(-r[0] * D2, -r[1] * D2, r[2] * D2);
      g.scale.set(...p.scale.map((s) => (Math.abs(s) < 1e-4 ? 1e-4 : s)));
      g.position.set(bp[0] - pp[0] - p.position[0], bp[1] - pp[1] + p.position[1], bp[2] - pp[2] + p.position[2]);
    }
  };
  return { root, apply };
}
const load = (src) => new Promise((res) => new TextureLoader().load(src, (t) => { t.magFilter = NearestFilter; t.minFilter = NearestFilter; t.colorSpace = SRGBColorSpace; res(t); }));
const scene = new Scene(); scene.background = new Color(0x9cc3e6);
scene.add(new AmbientLight(0xffffff, 1.7)); const sun = new DirectionalLight(0xffffff, 1.3); sun.position.set(30, 60, -40); scene.add(sun);
const arena = new Mesh(new BoxGeometry(1600, 8, 1600), new MeshLambertMaterial({ color: 0x7c7466 })); arena.position.y = -4; scene.add(arena);
const grid = new GridHelper(1600, 100, 0x5c5446, 0x6a6254); grid.position.y = 0.05; scene.add(grid);
const [tD, tG, tS] = await Promise.all([load(D.dom.tex), load(D.gojo.tex), load(D.sukuna.tex)]);
const solid = (t) => new MeshLambertMaterial({ map: t, alphaTest: 0.5, side: DoubleSide });
const unlitSolid = new MeshBasicMaterial({ map: tD, alphaTest: 0.5, side: DoubleSide });
const unlitGlow = new MeshBasicMaterial({ map: tD, transparent: true, depthWrite: false, side: DoubleSide, blending: AdditiveBlending });
const dom = build(D.dom, tD, (n) => (n.startsWith("ring") || n === "pulse" ? unlitGlow : unlitSolid)); scene.add(dom.root);
const gojo = build(D.gojo, tG, () => solid(tG)); gojo.apply(D.gojo.pose); scene.add(gojo.root);
const suk = build(D.sukuna, tS, () => solid(tS)); suk.apply(D.sukuna.pose); suk.root.position.set(0, 0, 7 * 16); suk.root.rotation.y = Math.PI; scene.add(suk.root);
gojo.root.rotation.y = 0;
const cam = new PerspectiveCamera(58, W / H, 1, 6000);
// timeline (seconds of video): open 0-2.6 seen from outside; inside 2.6-7.0; collapse from 7.0, the camera pulling out
const TC = 7.0;
const mix = (a, b, f) => a + (b - a) * f, ease = (f) => f * f * (3 - 2 * f);
window.renderAt = (v) => {
  const pose = {};
  const add = (anim, t, lt) => { for (const [b, ch] of Object.entries(anim.bones)) { const p = pose[b] ??= { rotation: [0, 0, 0], position: [0, 0, 0], scale: [1, 1, 1] };
    if (ch.rotation) chan(ch.rotation, t, lt, anim).forEach((x, i) => { p.rotation[i] += x; });
    if (ch.position) chan(ch.position, t, lt, anim).forEach((x, i) => { p.position[i] += x; });
    if (ch.scale) chan(ch.scale, t, lt, anim).forEach((x, i) => { p.scale[i] *= x; }); } };
  add(D.dom.open, v, v); add(D.dom.hold, v, v);
  if (v >= TC) add(D.dom.collapse, v - TC, v);
  dom.apply(pose);
  let eye, look;
  if (v < 2.3) {  // outside, near enough to see the seed swell out of his hands, drifting back as the dome grows
    const f = ease(v / 2.3); const a = mix(-0.55, -0.3, f), d = mix(14, 34, f) * 16;
    eye = [Math.sin(a) * d, mix(3, 11, f) * 16, -Math.cos(a) * d]; look = [0, mix(1.5, 6, f) * 16, 0];
  } else if (v < TC + 0.7) {  // (cut) inside: orbit slowly round the two fighters, tilting up to the sky and the core
    const f = Math.min((v - 2.3) / (TC + 0.7 - 2.3), 1); const a = mix(-0.32, 0.9, f), d = mix(9, 10, f) * 16;
    eye = [Math.sin(a) * d, mix(3, 2.2, f) * 16, -Math.cos(a) * d + 2 * 16]; look = [0, mix(4, 8.5, Math.sin(Math.min(f * 1.15, 1) * Math.PI * 0.85)) * 16, 3.5 * 16];
  } else {  // (cut) outside again: the strips falling away
    const f = ease(Math.min((v - TC - 0.7) / 1.4, 1)); const a = 0.6 + f * 0.15, d = mix(30, 36, f) * 16;
    eye = [Math.sin(a) * d, mix(9, 11, f) * 16, -Math.cos(a) * d]; look = [0, 4 * 16, 0];
  }
  cam.position.set(...eye); cam.lookAt(...look);
  renderer.render(scene, cam);
};
document.title = "ready";
</script></body></html>`;
const file = path.join(__dirname, "domainclip.html");
fs.writeFileSync(file, html);
(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const browser = await chromium.launch({ args: ["--use-gl=swiftshader", "--enable-unsafe-swiftshader"] });
  const page = await browser.newPage({ viewport: { width: W, height: H } });
  page.on("pageerror", (e) => console.log("pageerror:", e.message));
  page.on("console", (m) => { if (m.type() === "error") console.log("console:", m.text()); });
  await page.goto("file://" + file);
  await page.waitForFunction(() => document.title === "ready", null, { timeout: 120000 });
  const fps = Number(FPS), total = 9.2;
  const frames = ONLY ? ONLY.split(",").map(Number) : [...Array(Math.round(total * fps)).keys()];
  for (const i of frames) {
    await page.evaluate((v) => window.renderAt(v), i / fps);
    await page.screenshot({ path: path.join(OUT, `f${String(i).padStart(4, "0")}.png`) });
  }
  await browser.close();
  console.log("frames", frames.length, OUT);
})();
