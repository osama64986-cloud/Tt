// Posed preview: bone hierarchy + Bedrock animations evaluated at a time, per-bone materials.
// usage: node pose.cjs <RP dir> <spec.json> <out.png>
// spec: [{label, geo, tex, anims: [[name, t]], ck, life, blend: ["sus"], unlit: true, hide: ["kur"], views: 3}]
const fs = require("fs");
const path = require("path");
const { chromium } = require("playwright");
const [RP, SPEC, OUT] = process.argv.slice(2);
const specs = JSON.parse(fs.readFileSync(SPEC, "utf8"));
const animFile = Object.assign({}, ...fs.readdirSync(path.join(RP, "animations")).filter((f) => f.endsWith(".json")).sort().map((f) => JSON.parse(fs.readFileSync(path.join(RP, "animations", f), "utf8")).animations));  // every animation file (Mahoraga's are in their own)
const M = { sin: (d) => Math.sin(d * Math.PI / 180), cos: (d) => Math.cos(d * Math.PI / 180), abs: Math.abs, min: Math.min, max: Math.max,
  clamp: (v, a, b) => Math.min(b, Math.max(a, v)), lerp: (a, b, t) => a + (b - a) * t, pow: Math.pow, sqrt: Math.sqrt, floor: Math.floor, mod: (a, b) => a % b, pi: Math.PI };
const molang = (x, env) => {
  if (typeof x === "number") return x;
  const js = String(x).replace(/variable\./g, "V.").replace(/query\./g, "Q.").replace(/math\./g, "M.").replace(/;\s*$/, "");
  return Function("V", "Q", "M", `return (${js});`)(env.V, env.Q, M);
};
const vec = (v, env) => (Array.isArray(v) ? v : [v, v, v]).map((c) => molang(c, env));
function channel(ch, t, env, anim) {
  if (Array.isArray(ch) || typeof ch !== "object") return vec(ch, env);
  const keys = Object.keys(ch).map(Number).sort((a, b) => a - b);
  const len = anim.animation_length ?? keys[keys.length - 1];
  if (anim.loop === true && len > 0) t = t % len;
  const val = (k) => { const v = ch[Object.keys(ch).find((s) => Number(s) === k)]; return vec(v.post ?? v.pre ?? v, env); };
  if (t <= keys[0]) return val(keys[0]);
  for (let i = 0; i < keys.length - 1; i++) if (t <= keys[i + 1]) {
    const a = val(keys[i]), b = val(keys[i + 1]), f = (t - keys[i]) / (keys[i + 1] - keys[i]);
    return a.map((c, j) => c + (b[j] - c) * f);
  }
  return val(keys[keys.length - 1]);
}
const models = specs.map((s) => {
  const geo = JSON.parse(fs.readFileSync(path.join(RP, "models/entity", s.geo + ".geo.json")))["minecraft:geometry"][0];
  const pose = {};
  for (const [name, t] of s.anims ?? []) {
    const a = animFile["animation." + name]; if (!a) throw new Error("no animation " + name);
    const env = { V: { ck: s.ck ?? 1, cv: 1, attack_time: 0, ...(s.vars ?? {}) }, Q: { life_time: s.life ?? t, anim_time: t, modified_move_speed: 0, modified_distance_moved: 0, delta_time: 0.05, is_on_ground: 1, property: (n) => (s.props ?? {})[n] ?? 0, ...(s.q ?? {}) } };  // spec vars / q / props: variables, queries and properties
    for (const [bone, chs] of Object.entries(a.bones ?? {})) {
      const p = pose[bone] ??= { rotation: [0, 0, 0], position: [0, 0, 0], scale: [1, 1, 1] };
      if (chs.rotation) channel(chs.rotation, t, env, a).forEach((v, i) => { p.rotation[i] += v; });
      if (chs.position) channel(chs.position, t, env, a).forEach((v, i) => { p.position[i] += v; });
      if (chs.scale) channel(chs.scale, t, env, a).forEach((v, i) => { p.scale[i] *= v; });
    }
  }
  const out = { ...s, geo, pose, tex: "data:image/png;base64," + fs.readFileSync(path.join(RP, "textures/entity", s.tex + ".png")).toString("base64") };
  if (s.glow) {  // a second, unlit model with the same bones (the creatures' glowing eyes and trims), posed the same
    out.glowGeo = JSON.parse(fs.readFileSync(path.join(RP, "models/entity", s.glow[0] + ".geo.json")))["minecraft:geometry"][0];
    out.glowTex = "data:image/png;base64," + fs.readFileSync(path.join(RP, "textures/entity", s.glow[1] + ".png")).toString("base64");
  }
  return out;
});
const three = fs.readFileSync(path.join(__dirname, "node_modules/three/build/three.module.js"), "utf8");
const W = Number(process.env.W ?? 360), H = Number(process.env.H ?? 420), ROWS = Number(process.env.ROWS ?? 3);
const html = `<!doctype html><html><body style="margin:0;background:#9cc3e6">
<script type="module">
${three.replace(/export \{[\s\S]*?\};\s*$/m, "")}
const models = ${JSON.stringify(models)}; const W = ${W}, H = ${H}, ROWS = ${ROWS};
const renderer = new WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setSize(W * models.length, H * ROWS); renderer.setScissorTest(true);
document.body.appendChild(renderer.domElement);
const PF_KEY = { px: "east", nx: "west", py: "up", ny: "down", pz: "south", nz: "north" };
const order = ["px", "nx", "py", "ny", "pz", "nz"];
const faceRects = (u, v, s) => { const [w, h, d] = s; return { px: [u, v + d, d, h], nx: [u + d + w, v + d, d, h], py: [u + d, v, w, d], ny: [u + d + w, v, w, d], pz: [u + 2 * d + w, v + d, w, h], nz: [u + d, v + d, w, h] }; };
const cubeRects = (c) => { if (Array.isArray(c.uv)) return faceRects(c.uv[0], c.uv[1], c.size); const r = {};
  for (const [k, f] of Object.entries(PF_KEY)) { const fd = c.uv[f]; if (!fd) { r[k] = null; continue; }
    let [x, y] = fd.uv, [w, h] = fd.uv_size; if (w < 0) { x += w; w = -w; } if (h < 0) { y += h; h = -h; } r[k] = [x, y, w, h]; } return r; };
const D2 = Math.PI / 180;
const loader = new TextureLoader();
let pending = models.length;
const loadTex = (src) => new Promise((ok) => (src ? loader.load(src, ok) : ok(null)));
models.forEach((m, i) => Promise.all([loadTex(m.tex), loadTex(m.glowTex)]).then(([tex, gtex]) => {
  const root = new Group();
  buildModel(m, m.geo, tex, root, false);
  if (gtex) buildModel(m, m.glowGeo, gtex, root, true);
  draw(m, i, root);
}));
function buildModel(m, geo, tex, root, unlit) {
  tex.magFilter = NearestFilter; tex.minFilter = NearestFilter; tex.colorSpace = SRGBColorSpace;
  const TW = geo.description.texture_width, TH = geo.description.texture_height;
  const solid = new (unlit ? MeshBasicMaterial : MeshLambertMaterial)({ map: tex, alphaTest: 0.5, side: DoubleSide });
  const blend = new (m.unlit ? MeshBasicMaterial : MeshLambertMaterial)({ map: tex, transparent: true, alphaTest: 0.02, depthWrite: false, side: DoubleSide });
  const matFor = (name) => (m.blendAll || (m.blend ?? []).some((p) => name.startsWith(p))) ? blend : solid;
  const G = {}, piv = {};
  for (const b of geo.bones) { piv[b.name] = [-b.pivot[0], b.pivot[1], b.pivot[2]]; }
  for (const b of geo.bones) {
    if ((m.hide ?? []).some((p) => b.name.startsWith(p))) continue;
    const g = new Group(); g.rotation.order = "ZYX"; G[b.name] = g;
    const p = m.pose[b.name] ?? { rotation: [0, 0, 0], position: [0, 0, 0], scale: [1, 1, 1] };
    const r = (b.rotation ?? [0, 0, 0]).map((v, k) => v + p.rotation[k]);
    g.rotation.set(-r[0] * D2, -r[1] * D2, r[2] * D2);
    g.scale.set(...p.scale);
    g.userData = { b, p };
    const mat = matFor(b.name);
    for (const c of b.cubes ?? []) {
      const inf = c.inflate ?? 0;
      const geom = new BoxGeometry(c.size[0] + 2 * inf, c.size[1] + 2 * inf, c.size[2] + 2 * inf);
      const uv = geom.attributes.uv; const rr = cubeRects(c);
      order.forEach((f, fi) => { const q0 = rr[f] ?? [0, 0, 0, 0]; const [x, y, w, h] = q0;
        const u0 = x / TW, u1 = (x + w) / TW, vt = 1 - y / TH, vb = 1 - (y + h) / TH;
        [[u0, vt], [u1, vt], [u0, vb], [u1, vb]].forEach((q, k) => uv.setXY(fi * 4 + k, q[0], q[1])); });
      const mesh = new Mesh(geom, mat);
      const from = [-(c.origin[0] + c.size[0]), c.origin[1], c.origin[2]];
      const center = [from[0] + c.size[0] / 2, from[1] + c.size[1] / 2, from[2] + c.size[2] / 2];
      const bp = piv[b.name];
      if (c.rotation) {
        const pv = [-c.pivot[0], c.pivot[1], c.pivot[2]];
        const pg = new Group(); pg.position.set(pv[0] - bp[0], pv[1] - bp[1], pv[2] - bp[2]); pg.rotation.order = "ZYX";
        pg.rotation.set(-c.rotation[0] * D2, -c.rotation[1] * D2, c.rotation[2] * D2);
        mesh.position.set(center[0] - pv[0], center[1] - pv[1], center[2] - pv[2]); pg.add(mesh); g.add(pg);
      } else { mesh.position.set(center[0] - bp[0], center[1] - bp[1], center[2] - bp[2]); g.add(mesh); }
    }
  }
  for (const [name, g] of Object.entries(G)) {
    const { b, p } = g.userData; const parent = b.parent && G[b.parent] ? b.parent : null;
    const pp = parent ? piv[parent] : [0, 0, 0], bp = piv[name];
    g.position.set(bp[0] - pp[0] - p.position[0], bp[1] - pp[1] + p.position[1], bp[2] - pp[2] + p.position[2]);
    (parent ? G[parent] : root).add(g);
  }
}
function draw(m, i, root) {
  root.updateMatrixWorld(true);
  const box = new Box3().setFromObject(root); const size = box.getSize(new Vector3()); const ctr = box.getCenter(new Vector3());
  const reach = m.reach ?? Math.max(size.x, size.y, size.z, 34);  // spec.reach / spec.cy: a fixed frame (to see it rise)
  if (m.cy !== undefined) ctr.y = m.cy;
  const views = [[0, 0.0], [1, Math.PI / 2], [2, Math.PI * 0.8]].slice(0, ROWS);
  for (const [row, angle] of views) {
    const scene = new Scene(); scene.background = new Color([0x9cc3e6, 0x8fb7da, 0x7fa8cc][row]);
    scene.add(new AmbientLight(0xffffff, 1.6)); const sun = new DirectionalLight(0xffffff, 1.4); sun.position.set(20, 40, -30); scene.add(sun);
    const grid = new GridHelper(reach * 2, Math.round(reach * 2 / 16), 0x335533, 0x557755); scene.add(grid);  // one cell = one block
    const holder = new Group(); holder.add(root.clone()); holder.rotation.y = angle; scene.add(holder);
    const cam = new PerspectiveCamera(35, W / H, 1, 4000);
    const dist = reach * 1.9;
    cam.position.set(0, ctr.y + reach * 0.15, -dist); cam.lookAt(0, ctr.y, 0);
    const y = (ROWS - 1 - row) * H;
    renderer.setViewport(i * W, y, W, H); renderer.setScissor(i * W, y, W, H); renderer.render(scene, cam);
  }
  if (--pending === 0) document.title = "done";
}
</script></body></html>`;
const file = path.join(__dirname, "pose.html");
fs.writeFileSync(file, html);
(async () => {
  const browser = await chromium.launch({ args: ["--use-gl=swiftshader", "--enable-unsafe-swiftshader"] });
  const page = await browser.newPage({ viewport: { width: W * models.length, height: H * ROWS } });
  page.on("pageerror", (e) => console.log("pageerror:", e.message));
  await page.goto("file://" + file);
  await page.waitForFunction(() => document.title === "done", null, { timeout: 120000 });
  await page.screenshot({ path: OUT });
  await browser.close();
  console.log("saved", OUT, models.map((m) => m.label).join(" | "));
})();
