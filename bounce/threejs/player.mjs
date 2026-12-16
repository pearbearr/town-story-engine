// The three.js preview player: plays a whole clip's animation in the browser (real-time, before Blender renders).
// make_preview.py bundles this file with three.js (esbuild) into <clip>/preview.html together with the baked
// animation, the characters' meshes and textures, the captions and the sound. Blender axes (z up) are kept for all
// data; the world group turns them into three.js's y-up.
import * as THREE from "three";

const D = window.PREVIEW;
const b64 = (s, T) => {
  const bin = atob(s);
  const u8 = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) u8[i] = bin.charCodeAt(i);
  return new T(u8.buffer);
};
const ORDER = { XYZ: "ZYX", XZY: "YZX" };          // Blender euler mode -> three.js order (same matrix)

// ------------------------------------------------------------------ renderer, world, light

const canvas = document.getElementById("view");
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
const scene = new THREE.Scene();
scene.background = new THREE.Color("#8ec5ff");
scene.fog = new THREE.Fog("#cfe6f4", 90, 260);
const world = new THREE.Group();
world.rotation.x = -Math.PI / 2;                   // z up -> y up
scene.add(world);
scene.add(new THREE.HemisphereLight("#e9f1ff", "#b7a58a", 1.6));
const sun = new THREE.DirectionalLight("#fff1dc", 2.2);
sun.position.set(-40, 80, 40);
scene.add(sun);
const camera = new THREE.PerspectiveCamera(50, 9 / 16, 0.1, 2000);

// ------------------------------------------------------------------ the set (a light stand-in for the Blender set)

function box(w, d, h, color, x, y, z, parent = world, emissive = null) {
  const m = new THREE.Mesh(new THREE.BoxGeometry(w, d, h),
    new THREE.MeshLambertMaterial({ color, emissive: emissive || "#000000" }));
  m.position.set(x, y, z + h / 2);
  parent.add(m);
  return m;
}
function buildSet() {
  const [hx, hy, hr] = D.set.hole || [0, -20, 7.5];
  const floor = new THREE.Mesh(new THREE.RingGeometry(hr, 400, 64, 1),
    new THREE.MeshLambertMaterial({ color: "#e6d8bf" }));
  floor.position.set(hx, hy, 0);
  world.add(floor);
  const pit = new THREE.Mesh(new THREE.CylinderGeometry(hr, hr, 24, 48, 1, true),
    new THREE.MeshLambertMaterial({ color: "#3a3046", side: THREE.BackSide }));
  pit.rotation.x = Math.PI / 2;
  pit.position.set(hx, hy, -12);
  world.add(pit);
  const glow = new THREE.Mesh(new THREE.CircleGeometry(hr, 40), new THREE.MeshBasicMaterial({ color: "#a855f7" }));
  glow.position.set(hx, hy, -23.9);
  world.add(glow);
  const rim = new THREE.Mesh(new THREE.TorusGeometry(hr + 0.6, 0.45, 8, 48), new THREE.MeshLambertMaterial({ color: "#837c93" }));
  rim.position.set(hx, hy, 0.2);
  world.add(rim);
  for (const b of D.set.boxes || []) box(...b.size, b.color, ...b.pos, world, b.emissive);
}

// ------------------------------------------------------------------ characters

const texCache = new Map();
function tex(url, flip = true) {
  if (!texCache.has(url)) {
    const t = new THREE.TextureLoader().load(url);
    t.flipY = flip;
    t.colorSpace = THREE.SRGBColorSpace;
    texCache.set(url, t);
  }
  return texCache.get(url);
}
function faceTexture(avatar, name) {
  // the face decal over the skin colour, like Roblox (and blender's head material)
  const key = avatar.name + "|" + name;
  if (texCache.has(key)) return texCache.get(key);
  const c = document.createElement("canvas");
  c.width = c.height = 256;
  const g = c.getContext("2d");
  g.fillStyle = avatar.skin;
  g.fillRect(0, 0, 256, 256);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  const url = (avatar.faces && avatar.faces[name]) || D.faces[name] || avatar.face;
  const img = new Image();
  img.onload = () => { g.drawImage(img, 0, 0, 256, 256); t.needsUpdate = true; };
  img.src = url;
  texCache.set(key, t);
  return t;
}
const geoCache = new Map();
function geometry(key, g) {
  if (geoCache.has(key)) return geoCache.get(key);
  const geo = new THREE.BufferGeometry();
  const pos = b64(g.pos, Float32Array), uv = b64(g.uv, Float32Array);
  const idx = g.idx32 ? b64(g.idx32, Uint32Array) : b64(g.idx, Uint16Array);
  geo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
  geo.setAttribute("uv", new THREE.BufferAttribute(uv, 2));
  geo.setIndex(new THREE.BufferAttribute(idx, 1));
  geo.computeVertexNormals();
  geoCache.set(key, geo);
  return geo;
}

function makeRig(avName) {
  const av = D.avatars[avName];
  const root = new THREE.Object3D();
  root.scale.setScalar(av.scale || 1);
  const bodyMat = new THREE.MeshLambertMaterial({ map: tex(av.body) });
  const joints = {}, parts = {};
  let headMat = null;
  for (const pname of av.order) {
    const p = av.parts[pname];
    const joint = new THREE.Object3D();
    let mat = bodyMat;
    if (p.tex === "face") {
      headMat = new THREE.MeshLambertMaterial({ map: faceTexture(av, "_default") });
      mat = headMat;
    }
    const mesh = new THREE.Mesh(geometry(avName + pname, p), mat);
    if (!p.parent) {
      joint.position.set(p.center[0], p.center[1], p.center[2] + 3.0);
      root.add(joint);
    } else {
      joint.position.set(...p.pivot);
      parts[p.parent].add(joint);
      mesh.position.set(p.center[0] - p.pivot[0], p.center[1] - p.pivot[1], p.center[2] - p.pivot[2]);
    }
    joint.add(mesh);
    joints[pname] = joint;
    parts[pname] = mesh;
  }
  (av.acc || []).forEach((a, k) => {
    const mat = new THREE.MeshLambertMaterial({ color: new THREE.Color(...a.tint), map: a.tex ? tex(a.tex) : null });
    const m = new THREE.Mesh(geometry(avName + "acc" + k, a), mat);
    parts[a.part].add(m);
  });
  return { root, joints, headMat, av };
}

// ------------------------------------------------------------------ segments: actors, props, camera

const FPS = D.fps, CFPS = D.cam_fps;
const segs = D.segments.map((s) => {
  const g = new THREE.Group();
  g.visible = false;
  world.add(g);
  const rigs = s.actors.map((a) => {
    const r = makeRig(a.avatar);
    g.add(r.root);
    return r;
  });
  const props = (s.props || []).map((p) => {
    let o;
    if (p.kind === "disco_ball") {
      o = new THREE.Mesh(new THREE.IcosahedronGeometry(0.62 * (p.scale || 1), 2),
        new THREE.MeshPhongMaterial({ color: "#e3e7ef", specular: "#ffffff", shininess: 90, flatShading: true, emissive: "#3a3550" }));
      o.position.z = 0.62 * (p.scale || 1);
      const holder = new THREE.Object3D();
      holder.add(o);
      o = holder;
    } else {
      o = new THREE.Mesh(new THREE.BoxGeometry(...p.size), new THREE.MeshLambertMaterial({ color: p.color || "#666" }));
      o.geometry.translate(0, 0, p.size[2] / 2);
    }
    o.position.set(...p.pos);
    o.rotation.z = THREE.MathUtils.degToRad(p.yaw || 0);
    g.add(o);
    return { o, p };
  });
  return { ...s, g, rigs, props, A: b64(s.frames, Float32Array), C: b64(s.cam, Float32Array) };
});
const STRIDE = 4 + 3 * 6 + 1;                      // loc(3) yaw(1) joints(6x3) vis(1)
const PARTS = ["Torso", "Head", "Left Arm", "Right Arm", "Left Leg", "Right Leg"];

function propAt(p, t) {
  const path = p.path;
  if (!path || !path.length) return null;
  if (t <= path[0][0]) return path[0];
  for (let i = 1; i < path.length; i++) {
    if (t <= path[i][0]) {
      const a = path[i - 1], b = path[i], u = (t - a[0]) / Math.max(1e-6, b[0] - a[0]);
      return a.map((v, k) => v + (b[k] - v) * u);
    }
  }
  return path[path.length - 1];
}
function visAt(vis, t) {
  if (!vis) return true;
  let v = true;
  for (const [tt, on] of vis) if (tt <= t) v = on;
  return v;
}

let current = null;
function show(t) {
  const k = segs.findIndex((s) => t >= s.t0 && t < s.t1);
  const s = segs[k < 0 ? segs.length - 1 : k];
  if (current !== s) {
    if (current) current.g.visible = false;
    s.g.visible = true;
    current = s;
  }
  const tl = Math.max(0, t - s.t0);
  // actors: 12 fps samples, linear in between
  const n = s.n;
  const f = Math.min(n - 1, tl * FPS), f0 = Math.floor(f), f1 = Math.min(n - 1, f0 + 1), u = f - f0;
  s.rigs.forEach((r, ai) => {
    const o0 = (f0 * s.actors.length + ai) * STRIDE, o1 = (f1 * s.actors.length + ai) * STRIDE;
    const L = (j) => s.A[o0 + j] + (s.A[o1 + j] - s.A[o0 + j]) * u;
    r.root.position.set(L(0), L(1), L(2));
    let dy = s.A[o1 + 3] - s.A[o0 + 3];
    r.root.rotation.z = s.A[o0 + 3] + dy * u;
    PARTS.forEach((pn, j) => {
      const jo = r.joints[pn];
      if (!jo) return;
      jo.rotation.order = ORDER[D.joint_order[pn] || "XYZ"];
      jo.rotation.set(L(4 + j * 3), L(5 + j * 3), L(6 + j * 3));
    });
    r.root.visible = s.A[o0 + STRIDE - 1] > 0.5;
    const fe = s.actors[ai].faces;            // face swaps [[t, name]]
    let face = "_default";
    for (const [ft, fn] of fe) if (ft <= tl) face = fn || "_default";
    if (r.headMat && r.face !== face) {
      r.face = face;
      r.headMat.map = faceTexture(r.av, face);
      r.headMat.needsUpdate = true;
    }
  });
  s.props.forEach(({ o, p }) => {
    const k = propAt(p, tl);
    if (k) {
      o.position.set(k[1], k[2], k.length > 4 ? k[4] : p.pos[2]);
      o.rotation.set(THREE.MathUtils.degToRad(k.length > 5 ? k[5] : 0), 0, THREE.MathUtils.degToRad(k[3]));
    }
    o.visible = visAt(p.vis, tl);
  });
  // camera: 24 fps, no blending across a cut
  const nc = s.C.length / 9;
  const cf = Math.min(nc - 1, tl * CFPS), c0 = Math.floor(cf), c1 = Math.min(nc - 1, c0 + 1);
  const cu = s.C[c0 * 9 + 8] === s.C[c1 * 9 + 8] ? cf - c0 : 0;
  const C = (j) => s.C[c0 * 9 + j] + (s.C[c1 * 9 + j] - s.C[c0 * 9 + j]) * cu;
  camera.position.set(C(0), C(2), -C(1));
  camera.up.set(0, 1, 0);
  camera.lookAt(C(3), C(5), -C(4));
  camera.rotateZ(THREE.MathUtils.degToRad(C(6)));
  camera.fov = C(7);
  camera.updateProjectionMatrix();
}

// ------------------------------------------------------------------ captions, sound, controls

const cap = document.getElementById("cap");
const audio = document.getElementById("audio");
const playBtn = document.getElementById("play");
const bar = document.getElementById("bar");
const clock = document.getElementById("time");
audio.src = D.audio;
let lastWord = null;
function caption(t) {
  const c = D.captions.find(([a, b]) => t >= a && t < b);
  const w = c ? c[2] : "";
  if (w !== lastWord) {
    lastWord = w;
    cap.textContent = w;
    cap.classList.remove("pop");
    void cap.offsetWidth;
    if (w) cap.classList.add("pop");
  }
}
playBtn.onclick = () => (audio.paused ? audio.play() : audio.pause());
audio.onplay = () => (playBtn.textContent = "❚❚");
audio.onpause = () => (playBtn.textContent = "▶");
bar.max = D.duration;
bar.oninput = () => { audio.currentTime = +bar.value; };
canvas.onclick = () => playBtn.onclick();

function resize() {
  const H = window.innerHeight - 64, W = Math.min(window.innerWidth, H * 9 / 16);
  renderer.setSize(W, W * 16 / 9);
  document.getElementById("stage").style.width = W + "px";
}
window.onresize = resize;
resize();
buildSet();
function frame() {
  const t = audio.currentTime || 0;
  show(Math.min(t, D.duration - 1e-3));
  caption(t);
  if (document.activeElement !== bar) bar.value = t;
  clock.textContent = `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, "0")}`;
  renderer.render(scene, camera);
  requestAnimationFrame(frame);
}
frame();
