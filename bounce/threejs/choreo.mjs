// three.js choreographer for the bounce engine.
//
//   node bounce/threejs/choreo.mjs <request.json> <answer.json>
//
// The Python stager (bounce/tools/plan_story.py, verb "dance") sends one request per story segment. three.js does
// the animation work: every dance move (moves.mjs) becomes an AnimationClip of NumberKeyframeTracks whose time is
// measured in BEATS; an AnimationMixer per dancer plays the moves on the music's beat grid (tempo changes included),
// crossfades between them, mirrors and copies other dancers (the monster copies Leo), and the answer is every
// dancer's channel curves sampled at `fps`. The Python engine keys those curves, runs its springs (the house
// bounce) and bakes the frames that Blender renders. three.js also directs the camera for dance breaks: a shot
// list cut on the beat, with punch-ins on the downbeats.
//
// Request:
//   { "fps": 60, "t0": <abs s>, "t1": <abs s>, "beats": [abs beat times...], "downbeat": <index of a bar start>,
//     "dancers": { "<name>": { "base": [x, y, yaw], "scale": 1, "plan": [
//          {"move": "chicken", "t0": abs, "t1": abs, "mirror": false, "amp": 1, "xf": 0.25, "face": null},
//          {"copy": "leo", "delay": 1, "mirror": true, "t0": abs, "t1": abs} ] } },
//     "direct": {"t0": abs, "t1": abs, "subjects": ["leo", "monster"], "every": 2, "seed": 3}   (optional) }
// Answer:
//   { "t": [abs times], "dancers": { "<name>": { "ch": {"root.x": [...], ...}, "springs": [[t, spec]],
//     "faces": [[t, name]], "events": [[t, "step"|"land", {...}]], "effects": [[t, "dust", {...}]] } },
//     "shots": [{"t", "on", "size", "height", "az", "move", "punch"}] }
import * as THREE from "three";
import fs from "node:fs";
import { MOVES } from "./moves.mjs";

// engine channels driven by a dance; root offsets are local (dx right, dy forward, dyaw) and become root.x/y/yaw
export const POSE_CH = ["dx", "dy", "dyaw", "z",
  "torso.pitch", "torso.roll", "torso.twist", "head.nod", "head.turn", "head.tilt",
  "larm.swing", "larm.raise", "larm.twist", "rarm.swing", "rarm.raise", "rarm.twist",
  "lleg.swing", "lleg.raise", "lleg.twist", "rleg.swing", "rleg.raise", "rleg.twist"];
const prop = (c) => c.replace(".", "_");          // three.js PropertyBinding: ".larm_swing" on the dancer proxy

// ------------------------------------------------------------------ beat grid (tempo map)

export class BeatGrid {
  constructor(beats, downbeat = 0) {
    if (!beats || beats.length < 2) throw new Error("choreo: the beat grid needs at least 2 beats");
    this.b = beats;
    this.down = downbeat;
  }
  // fractional beat index at time t (extrapolates with the first/last beat length)
  beatAt(t) {
    const b = this.b, n = b.length;
    if (t <= b[0]) return (t - b[0]) / (b[1] - b[0]);
    if (t >= b[n - 1]) return n - 1 + (t - b[n - 1]) / (b[n - 1] - b[n - 2]);
    let lo = 0, hi = n - 1;
    while (hi - lo > 1) { const m = (lo + hi) >> 1; if (b[m] <= t) lo = m; else hi = m; }
    return lo + (t - b[lo]) / (b[hi] - b[lo]);
  }
  timeOf(beat) {
    const b = this.b, n = b.length;
    if (beat <= 0) return b[0] + beat * (b[1] - b[0]);
    if (beat >= n - 1) return b[n - 1] + (beat - n + 1) * (b[n - 1] - b[n - 2]);
    const i = Math.floor(beat);
    return b[i] + (beat - i) * (b[i + 1] - b[i]);
  }
  // the bar-aligned anchor at or before beat index `b0` for a loop of `len` beats
  anchor(b0, len) {
    if (Math.abs(len - Math.round(len)) > 1e-6 || ![1, 2, 4, 8].includes(Math.round(len))) return b0;
    const L = Math.round(len);
    return b0 - (((b0 - this.down) % L) + L) % L;
  }
}

// ------------------------------------------------------------------ poses -> clips

function expand(pose) {
  const out = {};
  for (const [k, v] of Object.entries(pose)) {
    const [g, c] = k.split(".");
    const pair = { arms: ["larm", "rarm"], legs: ["lleg", "rleg"] }[g];
    if (pair) {
      const [l, r] = Array.isArray(v) ? v : [v, v];
      out[`${pair[0]}.${c}`] = l;
      out[`${pair[1]}.${c}`] = r;
    } else out[k] = v;
  }
  return out;
}

const NEG_ON_MIRROR = new Set(["dx", "dyaw", "torso.roll", "torso.twist", "head.turn", "head.tilt"]);
export function mirrorPose(p) {
  const out = {};
  for (const [k, v] of Object.entries(p)) {
    let key = k;
    if (k.startsWith("larm.")) key = "rarm." + k.slice(5);
    else if (k.startsWith("rarm.")) key = "larm." + k.slice(5);
    else if (k.startsWith("lleg.")) key = "rleg." + k.slice(5);
    else if (k.startsWith("rleg.")) key = "lleg." + k.slice(5);
    out[key] = NEG_ON_MIRROR.has(k) ? -v : v;
  }
  return out;
}

function fullPose(p, legComp) {
  const out = {};
  for (const c of POSE_CH) out[c] = 0;
  Object.assign(out, expand(p));
  if (legComp) {
    // R6: the legs hang off the torso, so counter-rotate them against torso pitch / roll to keep the feet planted
    out["lleg.swing"] += out["torso.pitch"];
    out["rleg.swing"] += out["torso.pitch"];
    out["lleg.raise"] -= out["torso.roll"];
    out["rleg.raise"] += out["torso.roll"];
  }
  return out;
}

const clipCache = new Map();
export function clipFor(name, mirror = false, amp = 1) {
  const key = `${name}|${mirror}|${amp}`;
  if (clipCache.has(key)) return clipCache.get(key);
  const mv = MOVES[name];
  if (!mv) throw new Error(`choreo: unknown dance move "${name}" (have: ${Object.keys(MOVES).join(", ")})`);
  const legComp = mv.legComp !== false;
  // key list in beats: snap moves hold each pose, then travel fast so the pose lands ON its beat
  let keys = mv.keys.map(([b, p, tr]) => [b, fullPose(mirror ? mirrorPose(expand(p)) : p, legComp), tr]);
  if (amp !== 1) {
    for (const k of keys) for (const c of POSE_CH) if (c !== "dyaw") k[1][c] *= amp;
  }
  if (mv.yawPerLoop) for (const k of keys) k[1].dyaw = 0;   // spins: the turn is added in Dancer.spinYaw
  const times = [], values = Object.fromEntries(POSE_CH.map((c) => [c, []]));
  const push = (t, p) => { times.push(t); for (const c of POSE_CH) values[c].push(p[c]); };
  const wrapped = mv.noWrap ? keys : [...keys, [mv.len, keys[0][1], keys[0][2]]];
  if (mv.interp === "snap") {
    for (let i = 0; i < wrapped.length; i++) {
      const [b, p, tr] = wrapped[i];
      const travel = Math.min(tr ?? mv.travel ?? 0.14, i > 0 ? (b - wrapped[i - 1][0]) * 0.9 : 1);
      if (i > 0) push(b - travel, wrapped[i - 1][1]);      // hold the previous pose until the travel starts
      push(b, p);
    }
  } else {
    for (const [b, p] of wrapped) push(b, p);
  }
  const interp = mv.interp === "smooth" ? THREE.InterpolateSmooth : THREE.InterpolateLinear;
  const tracks = POSE_CH.map((c) => {
    const tr = new THREE.NumberKeyframeTrack("." + prop(c), times, values[c]);
    tr.setInterpolation(interp);
    return tr;
  });
  const clip = new THREE.AnimationClip(key, mv.len, tracks);
  clipCache.set(key, clip);
  return clip;
}

// ------------------------------------------------------------------ dancers

const smooth01 = (u) => (u <= 0 ? 0 : u >= 1 ? 1 : u * u * (3 - 2 * u));

class Dancer {
  constructor(name, spec, grid, crew) {
    this.name = name;
    this.base = spec.base || [0, 0, 0];
    this.scale = spec.scale || 1;
    this.grid = grid;
    this.crew = crew;                                  // all dancers (copies read their leader)
    this.proxy = new THREE.Object3D();
    this.proxy.name = name;
    for (const c of POSE_CH) this.proxy[prop(c)] = 0;
    this.mixer = new THREE.AnimationMixer(this.proxy);
    this.items = (spec.plan || []).map((it) => this._item(it));
    this.items.sort((a, b) => a.b0 - b.b0);
  }

  _item(it) {
    const g = this.grid;
    const out = { ...it, xf: it.xf ?? 0.25 };
    out.b0 = Math.round(g.beatAt(it.t0));
    out.b1 = Math.max(out.b0 + 1, Math.round(g.beatAt(it.t1)));
    if (it.move) {
      const mv = MOVES[it.move];
      if (!mv) throw new Error(`choreo: unknown dance move "${it.move}"`);
      out.mv = mv;
      out.len = mv.len;
      out.anchor = mv.once || mv.yawPerLoop ? out.b0 : g.anchor(out.b0, mv.len);
      if (mv.yawPerLoop) {                             // spins start on their beat and end on a whole turn
        out.loops = Math.max(1, Math.round((out.b1 - out.b0) / mv.len));
        out.b1 = out.b0 + out.loops * mv.len;
      }
      out.action = this.mixer.clipAction(clipFor(it.move, !!it.mirror, it.amp ?? 1));
      out.action.setLoop(mv.once ? THREE.LoopOnce : THREE.LoopRepeat, Infinity);
      out.action.clampWhenFinished = true;
      out.action.enabled = true;
      out.action.setEffectiveWeight(0);
      out.action.play();
    }
    return out;
  }

  // the first move has nothing to fade in from and the last one holds after its end (Python blends the edges)
  weightOf(it, b, first, last) {
    const h = it.xf / 2;
    const fin = first ? 1 : smooth01((b - (it.b0 - h)) / Math.max(1e-6, it.xf));
    const fout = last ? 1 : 1 - smooth01((b - (it.b1 - h)) / Math.max(1e-6, it.xf));
    return Math.max(0, Math.min(fin, fout));
  }

  // how far the spins have turned the dancer by beat b: a steady ramp while spinning, kept afterwards (no unwinding).
  // Never weighted by the crossfades: an angle blended toward zero would spin the dancer backwards.
  spinYaw(b) {
    let y = 0;
    for (const it of this.items) {
      if (!(it.mv && it.mv.yawPerLoop)) continue;
      const turns = Math.min(Math.max((b - it.b0) / it.len, 0), it.loops);
      const sm = turns - Math.floor(turns);
      y += it.mv.yawPerLoop * (Math.floor(turns) + sm);
    }
    return y;
  }

  // raw local pose at time t: {channel: value} (dx/dy/z already scaled for this dancer's size)
  pose(t, depth = 0) {
    const b = this.grid.beatAt(t);
    const n = this.items.length;
    const out = Object.fromEntries(POSE_CH.map((c) => [c, 0]));
    if (!n) return out;
    let copyW = 0;
    const copies = [];
    this.items.forEach((it, i) => {
      // hold the first move before it starts and the last one after it ends: no snapping to rest at the edges
      const w = this.weightOf(it, b, i === 0, i === n - 1);
      if (it.action) {
        let phase = b - it.anchor;
        if (it.mv.once) phase = Math.max(0, Math.min(it.len - 1e-6, phase));
        else phase = ((phase % it.len) + it.len) % it.len;
        it.action.time = phase;
        it.action.setEffectiveWeight(w);
      } else if (it.copy && w > 0 && depth < 3) {
        copyW += w;
        copies.push([it, w]);
      }
    });
    this.mixer.update(0);                              // three.js blends every active move into the proxy
    for (const c of POSE_CH) out[c] += this.proxy[prop(c)];
    for (const [it, w] of copies) {                    // copy another dancer, `delay` beats later
      const lead = this.crew[it.copy];
      if (!lead) throw new Error(`choreo: ${this.name} copies unknown dancer "${it.copy}"`);
      let p = lead.pose(this.grid.timeOf(b - (it.delay ?? 1)), depth + 1);
      p = { ...p };
      for (const c of ["dx", "dy", "z"]) p[c] /= lead.scale;
      if (it.mirror) p = mirrorPose(p);
      for (const c of POSE_CH) out[c] += w * p[c];
    }
    out.dyaw += this.spinYaw(b);
    for (const c of ["dx", "dy", "z"]) out[c] *= this.scale;
    return out;
  }

  // engine channels at time t: absolute root.x / root.y / root.yaw / root.z + body channels
  channels(t) {
    const p = this.pose(t);
    const [bx, by, byaw] = this.base;
    const yr = (byaw * Math.PI) / 180;
    const out = {};
    out["root.x"] = bx + p.dx * Math.cos(yr) - p.dy * Math.sin(yr);
    out["root.y"] = by + p.dx * Math.sin(yr) + p.dy * Math.cos(yr);
    out["root.yaw"] = byaw + p.dyaw;
    out["root.z"] = p.z;
    for (const c of POSE_CH.slice(4)) out[c] = p[c];
    return out;
  }

  // the move (or copied move) leading at beat b
  leadAt(b) {
    let best = null, bw = 0;
    const n = this.items.length;
    this.items.forEach((it, i) => {
      const w = this.weightOf(it, b, i === 0, i === n - 1);
      if (w >= bw && w > 0) { bw = w; best = it; }
    });
    if (best && best.copy && this.crew[best.copy]) {
      const lead = this.crew[best.copy].leadAt(b - (best.delay ?? 1));
      return lead ? { ...lead, copied: best } : null;
    }
    return best;
  }
}

// ------------------------------------------------------------------ timing marks: faces, springs, steps

function marks(d, grid, t0, t1) {
  const faces = [], springs = [], events = [], effects = [];
  const items = d.items;
  for (const it of items) {
    const tStart = Math.max(t0, grid.timeOf(it.b0 - it.xf / 2));
    if (tStart > t1) continue;
    const src = it.copy ? null : it;
    const mvName = src ? it.move : null;
    if (src) {
      const face = it.face ?? it.mv.face;
      if (face) faces.push([tStart, face]);
      springs.push([tStart, it.mv.spring ?? "std"]);
    }
    if (it.copy) springs.push([tStart, "std"]);
    // foot contacts and stomps over every loop of the item inside the window
    const mv = src ? it.mv : null;
    if (mv) {
      for (let a = it.anchor; a < it.b1; a += mv.len) {
        for (const [sb, leg] of mv.steps || []) {
          const bb = a + sb;
          if (bb < it.b0 || bb >= it.b1) continue;
          const tt = grid.timeOf(bb);
          if (tt >= t0 && tt < t1) events.push([tt, "step", { gait: "walk", leg: it.mirror ? (leg === "l" ? "r" : "l") : leg }]);
        }
        for (const sb of mv.stomps || []) {
          const bb = a + sb;
          if (bb < it.b0 || bb >= it.b1) continue;
          const tt = grid.timeOf(bb);
          if (tt >= t0 && tt < t1) {
            events.push([tt, "land", { heavy: Math.min(3, 1.2 * d.scale) }]);
            effects.push([tt, "stomp", { scale: d.scale }]);
          }
        }
        if (mv.once) break;
      }
    }
  }
  // copies: the follower's faces come from the copied moves, and its steps follow the leader's
  for (const it of items.filter((x) => x.copy)) {
    const lead = d.crew[it.copy];
    if (!lead) continue;
    for (let bb = it.b0; bb < it.b1; bb += 1) {
      const lm = lead.leadAt(bb + 0.25 - (it.delay ?? 1));
      const tt = grid.timeOf(bb);
      if (lm && lm.mv && tt >= t0 - 1e-6 && tt < t1) {
        const face = it.face ?? lm.mv.face;
        if (face && (!faces.length || faces[faces.length - 1][1] !== face)) faces.push([tt, face]);
      }
    }
  }
  faces.sort((a, b) => a[0] - b[0]);
  springs.sort((a, b) => a[0] - b[0]);
  events.sort((a, b) => a[0] - b[0]);
  return { faces, springs, events, effects };
}

// ------------------------------------------------------------------ directing: a camera plan cut on the beat

const SHOTS = [   // (size, height, az): wide low hero, punchy mediums, close-ups; az relative to the subject
  ["wide", "ground", -25], ["medium", "chest", 20], ["close", "chest", -15], ["medium", "high", 30],
  ["wide", "high", 25], ["close", "chest", 15], ["medium", "ground", -30], ["wide", "high", -20],
];

function direct(req, grid, crew) {
  const dr = req.direct;
  const every = dr.every ?? 2;
  const b0 = Math.ceil(grid.beatAt(dr.t0) - 1e-6), b1 = Math.floor(grid.beatAt(dr.t1) + 1e-6);
  const subjects = dr.subjects || Object.keys(crew);
  const shots = [];
  let k = dr.seed ?? 0;
  const first = grid.beatAt(dr.t0);
  const cuts = [dr.t0];
  // cut on the first beat of each group of `every` beats (bar-aligned), at least 0.6 s apart
  for (let b = b0; b <= b1; b++) {
    if (((b - grid.down) % every + every) % every !== 0) continue;
    const t = grid.timeOf(b);
    if (t - cuts[cuts.length - 1] >= 0.6 && dr.t1 - t >= 0.5) cuts.push(t);
  }
  for (let i = 0; i < cuts.length; i++) {
    const t = cuts[i];
    const b = grid.beatAt(t);
    // who to look at: rotate through the subjects, the big monster gets the wide shots
    const subj = subjects[(k + i) % subjects.length];
    let [size, height, az] = SHOTS[(k * 3 + i) % SHOTS.length];
    const d = crew[subj];
    if (d && d.scale > 1.5 && size === "close") size = "medium";
    // a big crowd: mediums and wides on people from above, so nobody in the crowd blocks the lens
    if (Object.keys(crew).length > 6 && size === "wide" && !(d && d.scale > 1.5)) height = "high";
    const lead = d ? d.leadAt(b + 0.5) : null;
    if (lead && lead.mv && lead.mv.stomps && d.scale > 1.5) { size = "medium"; height = "ground"; }
    // punch in on the next downbeat inside the shot
    const nextDown = Math.ceil(b + 0.01);
    const tp = grid.timeOf(nextDown);
    const tEnd = i + 1 < cuts.length ? cuts[i + 1] : dr.t1;
    shots.push({ t: t, on: subj, size, height, az, move: i % 3 === 2 ? "orbit" : "push",
      punch: tp < tEnd - 0.15 && tp > t + 0.15 ? tp : null });
  }
  return shots;
}

// ------------------------------------------------------------------ main

export function choreograph(req) {
  const grid = new BeatGrid(req.beats, req.downbeat ?? 0);
  const crew = {};
  for (const [name, spec] of Object.entries(req.dancers || {})) crew[name] = new Dancer(name, spec, grid, crew);
  const fps = req.fps ?? 60;
  const n = Math.max(2, Math.round((req.t1 - req.t0) * fps) + 1);
  const ts = Array.from({ length: n }, (_, i) => req.t0 + i / fps);
  const ans = { t: ts.map((t) => +t.toFixed(5)), dancers: {} };
  for (const [name, d] of Object.entries(crew)) {
    const ch = {};
    for (const t of ts) {
      const c = d.channels(t);
      for (const [k, v] of Object.entries(c)) (ch[k] ||= []).push(+v.toFixed(4));
    }
    ans.dancers[name] = { ch, ...marks(d, grid, req.t0, req.t1) };
  }
  if (req.direct) ans.shots = direct(req, grid, crew);
  return ans;
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const [inp, outp] = process.argv.slice(2);
  if (!inp || !outp) {
    console.error("usage: node choreo.mjs <request.json> <answer.json>");
    process.exit(2);
  }
  const req = JSON.parse(fs.readFileSync(inp, "utf8"));
  fs.writeFileSync(outp, JSON.stringify(choreograph(req)));
}
