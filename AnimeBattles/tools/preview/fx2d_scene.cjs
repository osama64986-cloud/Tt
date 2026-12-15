// Scene preview for the 2D effects (tools/fx2d.py): several entities placed in one frame (a fighter and the painted
// effects round it), each posed by its animations at a time with its properties (ab:skin picks the texture as the
// render controller's array does). usage: node fx2d_scene.cjs <RP dir> <spec.json> <out.png>
// spec: [{label, cam: [x, y, z], look: [x, y, z], objs: [{geo, tex, anims: [[name, t]], props, pos: [x, y, z] (blocks),
//         yaw (degrees, 0 = facing -z), blend: true | blendBones: ["glow", "ring*"], unlit: true}]}]  (W, H, COLS env)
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

const posed = (s) => {
  const geo = JSON.parse(fs.readFileSync(path.join(RP, "models/entity", s.geo + ".geo.json")))["minecraft:geometry"][0];
  const pose = {};
  for (const [name, t] of s.anims ?? []) {
    const a = animFile["animation." + name]; if (!a) throw new Error("no animation " + name);
    const env = { V: { ck: 1, cv: 1, attack_time: 0 }, Q: { life_time: s.life ?? t, anim_time: t, modified_move_speed: 0, modified_distance_moved: 0, delta_time: 0.05, is_on_ground: 1, property: (n) => (s.props ?? {})[n] ?? 0 } };
    for (const [bone, chs] of Object.entries(a.bones ?? {})) {
      const p = pose[bone] ??= { rotation: [0, 0, 0], position: [0, 0, 0], scale: [1, 1, 1] };
      if (chs.rotation) channel(chs.rotation, t, env, a).forEach((v, i) => { p.rotation[i] += v; });
      if (chs.position) channel(chs.position, t, env, a).forEach((v, i) => { p.position[i] += v; });
      if (chs.scale) channel(chs.scale, t, env, a).forEach((v, i) => { p.scale[i] *= v; });
    }
  }
  return { ...s, geo, pose, tex: "data:image/png;base64," + fs.readFileSync(path.join(RP, "textures/entity", s.tex + ".png")).toString("base64") };
};
const scenes = specs.map((sc) => ({ ...sc, objs: sc.objs.map(posed) }));
const three = fs.readFileSync(path.join(__dirname, "node_modules/three/build/three.module.js"), "utf8");
const W = Number(process.env.W ?? 420), H = Number(process.env.H ?? 300), COLS = Number(process.env.COLS ?? scenes.length);
const ROWS = Math.ceil(scenes.length / COLS);
const html = `<!doctype html><html><body style="margin:0;background:#9cc3e6">
<script type="module">
${three.replace(/export \{[\s\S]*?\};\s*$/m, "")}
const scenes = ${JSON.stringify(scenes)}; const W = ${W}, H = ${H}, COLS = ${COLS}, ROWS = ${ROWS};
const renderer = new WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setSize(W * COLS, H * ROWS); renderer.setScissorTest(true);
document.body.appendChild(renderer.domElement);
const PF_KEY = { px: "east", nx: "west", py: "up", ny: "down", pz: "south", nz: "north" };
const order = ["px", "nx", "py", "ny", "pz", "nz"];
const faceRects = (u, v, s) => { const [w, h, d] = s; return { px: [u, v + d, d, h], nx: [u + d + w, v + d, d, h], py: [u + d, v, w, d], ny: [u + d + w, v, w, d], pz: [u + 2 * d + w, v + d, w, h], nz: [u + d, v + d, w, h] }; };
const cubeRects = (c) => { if (Array.isArray(c.uv)) return faceRects(c.uv[0], c.uv[1], c.size); const r = {};
  for (const [k, f] of Object.entries(PF_KEY)) { const fd = c.uv[f]; if (!fd) { r[k] = null; continue; }
    let [x, y] = fd.uv, [w, h] = fd.uv_size; if (w < 0) { x += w; w = -w; } if (h < 0) { y += h; h = -h; } r[k] = [x, y, w, h]; } return r; };
const D2 = Math.PI / 180;
const loader = new TextureLoader();
const loadTex = (src) => new Promise((ok) => loader.load(src, ok));
function buildModel(m, geo, tex) {
  const root = new Group();
  tex.magFilter = NearestFilter; tex.minFilter = NearestFilter; tex.colorSpace = SRGBColorSpace;
  const TW = geo.description.texture_width, TH = geo.description.texture_height;
  const blendMat = new MeshBasicMaterial({ map: tex, transparent: true, alphaTest: 0.02, depthWrite: false, side: DoubleSide });
  const solidMat = m.unlit ? new MeshBasicMaterial({ map: tex, alphaTest: 0.5, side: DoubleSide }) : new MeshLambertMaterial({ map: tex, alphaTest: 0.5, side: DoubleSide });
  // blendBones: the render controller's per-bone glow material (patterns with a trailing *), the rest solid
  const isBlend = (name) => m.blend || (m.blendBones ?? []).some((pat) => (pat.endsWith("*") ? name.startsWith(pat.slice(0, -1)) : name === pat));
  const G = {}, piv = {};
  for (const b of geo.bones) piv[b.name] = [-b.pivot[0], b.pivot[1], b.pivot[2]];
  for (const b of geo.bones) {
    const g = new Group(); g.rotation.order = "ZYX"; G[b.name] = g;
    const p = m.pose[b.name] ?? { rotation: [0, 0, 0], position: [0, 0, 0], scale: [1, 1, 1] };
    const r = (b.rotation ?? [0, 0, 0]).map((v, k) => v + p.rotation[k]);
    g.rotation.set(-r[0] * D2, -r[1] * D2, r[2] * D2); g.scale.set(...p.scale.map((v) => Math.max(v, 1e-4))); g.userData = { b, p };
    for (const c of b.cubes ?? []) {
      const inf = c.inflate ?? 0;
      const geom = new BoxGeometry(Math.max(c.size[0] + 2 * inf, 0.001), Math.max(c.size[1] + 2 * inf, 0.001), Math.max(c.size[2] + 2 * inf, 0.001));
      const uv = geom.attributes.uv; const rr = cubeRects(c);
      order.forEach((f, fi) => { const [x, y, w, h] = rr[f] ?? [0, 0, 0, 0];
        const u0 = x / TW, u1 = (x + w) / TW, vt = 1 - y / TH, vb = 1 - (y + h) / TH;
        [[u0, vt], [u1, vt], [u0, vb], [u1, vb]].forEach((q, k) => uv.setXY(fi * 4 + k, q[0], q[1])); });
      const mesh = new Mesh(geom, isBlend(b.name) ? blendMat : solidMat);
      if (isBlend(b.name)) mesh.renderOrder = 1;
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
  return root;
}
let pending = scenes.length;
scenes.forEach(async (sc, i) => {
  const scene = new Scene(); scene.background = new Color(0x9cc3e6);
  scene.add(new AmbientLight(0xffffff, 1.6)); const sun = new DirectionalLight(0xffffff, 1.4); sun.position.set(20, 40, -30); scene.add(sun);
  const floor = new Mesh(new PlaneGeometry(400, 400), new MeshLambertMaterial({ color: 0x8a8478 })); floor.rotation.x = -Math.PI / 2; floor.position.y = -0.01; scene.add(floor);
  scene.add(new GridHelper(400, 400 / 16, 0x6f6a60, 0x7d776c));
  for (const m of sc.objs) {
    const tex = await loadTex(m.tex);
    const holder = new Group(); holder.add(buildModel(m, m.geo, tex));
    holder.position.set(-m.pos[0] * 16, m.pos[1] * 16, m.pos[2] * 16); holder.rotation.y = -(m.yaw ?? 0) * D2;
    if (m.blend) holder.renderOrder = 1;
    scene.add(holder);
  }
  const cam = new PerspectiveCamera(45, W / H, 1, 8000);
  const c = sc.cam ?? [10, 4, 4], l = sc.look ?? [0, 1, -6];
  cam.position.set(-c[0] * 16, c[1] * 16, c[2] * 16); cam.lookAt(-l[0] * 16, l[1] * 16, l[2] * 16);
  const x = (i % COLS) * W, y = (ROWS - 1 - Math.floor(i / COLS)) * H;
  renderer.setViewport(x, y, W, H); renderer.setScissor(x, y, W, H); renderer.render(scene, cam);
  if (--pending === 0) document.title = "done";
});
</script></body></html>`;
const file = path.join(__dirname, "fx2d_scene.html");
fs.writeFileSync(file, html);
(async () => {
  const browser = await chromium.launch({ args: ["--use-gl=swiftshader", "--enable-unsafe-swiftshader"] });
  const page = await browser.newPage({ viewport: { width: W * COLS, height: H * ROWS } });
  page.on("pageerror", (e) => console.log("pageerror:", e.message));
  await page.goto("file://" + file);
  await page.waitForFunction(() => document.title === "done", null, { timeout: 180000 });
  await page.screenshot({ path: OUT });
  await browser.close();
  console.log("saved", OUT, scenes.map((s) => s.label).join(" | "));
})();
