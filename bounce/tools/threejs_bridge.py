"""Bridge to the three.js choreographer (bounce/threejs/choreo.mjs): plan.json "dance" verbs and beat-cut shots.

plan.json, inside a beat's "do" list:
    {"who": "leo", "do": "dance", "move": "chicken", "at": "w2", "until": "w9"}        a move from threejs/moves.mjs
    {"who": ["d1", "d2", "d3"], "do": "dance", "move": "bounce", "mirror": [false, true, false]}   a whole crowd
    {"who": "monster", "do": "dance", "copy": "leo", "delay": 1, "mirror": true}       copies Leo one beat later
    optional: "amp" (size of the moves, 1 = normal), "face" (override), "xf" (crossfade in beats, default 0.25)
A dancer's verbs run one after another (three.js crossfades them on the beat). "until" defaults to the next dance
verb of that dancer or the end of the beat; any other verb on that dancer (fall, walk, poof...) ends the dance.
Beat shots: "shots": "beat" (or {"beat": {"subjects": ["leo", "monster"], "every": 2, "seed": 1}}) lets three.js
cut the camera on the beat with punch-ins on the downbeats.

The beat grid is <clip>/audio/beats.json ({"beats": [abs seconds...], "downbeat": i}), made with the music
(tools/beat_music.py). Without it: 120 bpm from 0 s.
Answers are cached in <clip>/.choreo/ (same request -> same answer, no node call).
"""
import hashlib
import json
import math
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
B = os.path.dirname(HERE)
CHOREO = os.path.join(B, "threejs", "choreo.mjs")
ROOT = os.path.dirname(B)
F = 1 / 30.0
GROUPS = ("torso", "head", "larm", "rarm", "lleg", "rleg", "root.z", "root.yaw")
BODY = ["root.x", "root.y", "root.z", "root.yaw", "torso.pitch", "torso.roll", "torso.twist", "head.nod", "head.turn",
        "head.tilt", "larm.swing", "larm.raise", "larm.twist", "rarm.swing", "rarm.raise", "rarm.twist",
        "lleg.swing", "lleg.raise", "lleg.twist", "rleg.swing", "rleg.raise", "rleg.twist"]
# verbs that take over a dancer's body (the dance stops there); face/sfx/hold/look don't
NOT_INTERRUPT = {"dance", "face", "sfx", "hold", "look", "alive"}
EARLY = {"fall": 5 * F, "drop": 0.75}             # verbs whose motion starts before their "at"

_grid_cache = {}


def beat_grid(clip):
    p = os.path.join(clip, "audio", "beats.json")
    if os.path.exists(p):
        st = os.path.getmtime(p)
        if _grid_cache.get(p, (None,))[0] != st:
            d = json.load(open(p))
            _grid_cache[p] = (st, d["beats"], d.get("downbeat", 0))
        return _grid_cache[p][1], _grid_cache[p][2]
    return [i * 0.5 for i in range(2400)], 0


def node_exe():
    return os.environ.get("NODE", "node")


def choreograph(clip, req):
    """Run choreo.mjs on the request (cached by content). Returns the answer dict."""
    key = hashlib.sha1((json.dumps(req, sort_keys=True) + _version()).encode()).hexdigest()[:16]
    cdir = os.path.join(clip, ".choreo")
    os.makedirs(cdir, exist_ok=True)
    out = os.path.join(cdir, key + ".json")
    if not os.path.exists(out):
        inp = os.path.join(cdir, key + ".req.json")
        json.dump(req, open(inp, "w"))
        r = subprocess.run([node_exe(), CHOREO, inp, out], capture_output=True, text=True)
        if r.returncode != 0 or not os.path.exists(out):
            raise RuntimeError("three.js choreographer failed (is Node.js installed? run: npm install in "
                               "bounce/threejs):\n" + r.stderr[-2000:])
        os.remove(inp)
    return json.load(open(out))


def _version():
    """Cache key part: the choreographer's own files (a changed move re-runs every dance)."""
    h = hashlib.sha1()
    for f in ("choreo.mjs", "moves.mjs"):
        p = os.path.join(B, "threejs", f)
        h.update(open(p, "rb").read() if os.path.exists(p) else b"")
    return h.hexdigest()


def _names(who):
    return who if isinstance(who, list) else [who]


def dance_plan(b, at, dur, T0, verbs, actors):
    """Per dancer: the list of choreo plan items (absolute times) from this beat's dance verbs, cut short by the
    dancer's next non-dance verb."""
    stops = {}
    for d in verbs:
        if d.get("do") in NOT_INTERRUPT or "who" not in d:
            continue
        for n in _names(d["who"]):
            t = at(d.get("at", 0.0)) - EARLY.get(d["do"], 0.05)
            stops.setdefault(n, []).append(t)
    plan = {}
    for d in verbs:
        if d.get("do") != "dance":
            continue
        names = _names(d["who"])
        mirrors = d.get("mirror", False)
        for k, n in enumerate(names):
            if n not in actors:
                raise ValueError("dance: unknown dancer %r" % n)
            t0 = at(d.get("at", 0.0))
            t1 = at(d["until"]) if d.get("until") not in (None, "end") else dur
            item = {"t0": T0 + t0, "t1": T0 + t1, "xf": d.get("xf", 0.25)}
            if d.get("copy"):
                item.update(copy=d["copy"], delay=d.get("delay", 1))
            else:
                item["move"] = d["move"]
            m = mirrors[k % len(mirrors)] if isinstance(mirrors, list) else mirrors
            if m:
                item["mirror"] = True
            amp = d.get("amp", 1.0)
            amp = amp[k % len(amp)] if isinstance(amp, list) else amp
            if amp != 1.0:
                item["amp"] = amp
            if d.get("face"):
                item["face"] = d["face"]
            plan.setdefault(n, []).append(item)
    for n, items in plan.items():
        items.sort(key=lambda it: it["t0"])
        for j, it in enumerate(items):                 # a dance runs until the next one starts
            if j + 1 < len(items):
                it["t1"] = min(it["t1"], items[j + 1]["t0"])
        cut = min([s for s in stops.get(n, []) if s > items[0]["t0"] - T0 + 1e-3] or [1e9])
        if cut < 1e9:
            for it in items:
                it["t1"] = min(it["t1"], T0 + cut)
        plan[n] = [it for it in items if it["t1"] > it["t0"] + 0.05]
    return {n: v for n, v in plan.items() if v}


def apply(S, clip, b, at, T0, actors, verbs):
    """Stage every dance verb of this beat through three.js and key the answer into the actors.
    Returns the set of dancer names and the answer (for beat shots)."""
    dur = S.duration
    plan = dance_plan(b, at, dur, T0, verbs, actors)
    copies = {it["copy"] for items in plan.values() for it in items if it.get("copy")}
    if not plan:
        return set(), None
    beats, down = beat_grid(clip)
    dancers = {}
    for n in set(plan) | copies:
        a = actors[n]
        dancers[n] = dict(base=[a.ch["root.x"].default, a.ch["root.y"].default, a.ch["root.yaw"].default],
                          scale=getattr(a, "scale", 1.0), plan=plan.get(n, []))
    req = dict(fps=60, t0=T0, t1=T0 + dur, beats=beats, downbeat=down, dancers=dancers)
    cfg = beat_cfg(b)
    if cfg is not None:                                # three.js cuts the camera on the beat (from "from" on)
        t_from = at(cfg["from"]) if "from" in cfg else 0.0
        req["direct"] = dict(t0=T0 + t_from, t1=T0 + dur, subjects=cfg.get("subjects") or sorted(plan),
                             every=cfg.get("every", 2), seed=cfg.get("seed", 0))
    ans = choreograph(clip, req)
    ts = [t - T0 for t in ans["t"]]
    for n, items in plan.items():
        a = actors[n]
        dn = ans["dancers"][n]
        w0 = max(0.0, items[0]["t0"] - T0)
        w1 = min(dur, max(it["t1"] for it in items) - T0)
        _key_window(a, ts, dn["ch"], w0, w1, blend=0.0 if w0 < 1e-3 else 0.18)
        for t, spec in dn["springs"]:
            tl = max(0.0, t - T0)
            if tl < w1:
                _spring(a, max(tl, w0), spec)
        if w1 < dur - 1e-3:
            _spring(a, w1, "default")
        for t, face in dn["faces"]:
            if w0 - 1e-3 <= t - T0 < w1:
                a.face(max(0.0, t - T0), face)
        for t, name, data in dn["events"]:
            if w0 <= t - T0 < w1:
                a.event(t - T0, name, **data)
        for t, kind, data in dn["effects"]:
            tl = t - T0
            if kind == "stomp" and w0 <= tl < w1:
                x, y = a.value("root.x", tl), a.value("root.y", tl)
                k = data.get("scale", 1.0)
                S.effect(tl, "dust", pos=(x, y, 0.0), n=int(6 + 3 * k), spread=1.2 * k, size=0.35 * k)
                S.effect(tl, "sfx", name="thud", gain=min(1.0, 0.35 * k))
                S.stomps = getattr(S, "stomps", []) + [tl]
    return set(plan), ans


def beat_cfg(b):
    """The beat-shot settings of a beat: "shots": "beat" | {"beat": {...}} | [..., {"beat": {"from": "w9"}}]."""
    sh = b.get("shots")
    if sh == "beat":
        return {}
    if isinstance(sh, dict) and "beat" in sh:
        return sh["beat"] or {}
    if isinstance(sh, list):
        for e in sh:
            if isinstance(e, dict) and "beat" in e:
                return e["beat"] or {}
    return None


def _key_window(a, ts, ch, w0, w1, blend):
    """Replace the actor's keys inside [w0, w1] with the three.js curves (dense linear keys). The dance blends in
    over `blend` seconds from whatever the body was doing; keys after w1 stay (later verbs continue from there)."""
    import anim
    for c in BODY:
        if c not in ch:
            continue
        chan = a.ch[c]
        pre = chan.sample(w0)
        lin = anim.E.get("linear")
        keys = [k for k in chan.keys if k[0] < w0 - 1e-6 or k[0] > w1 + 1e-6]
        keys.append((w0, pre, anim.E.get("smooth")))
        vals = ch[c]
        for t, v in zip(ts, vals):
            if t <= w0 + 1e-6 or t > w1 + 1e-6:
                continue
            if blend > 0 and t < w0 + blend:
                u = (t - w0) / blend
                u = u * u * (3 - 2 * u)
                v = pre + (v - pre) * u
            keys.append((t, float(v), lin))
        keys.sort(key=lambda k: k[0])
        chan.keys = keys


def _spring(a, t, spec):
    import anim
    for g in GROUPS:
        if spec == "default":
            sp = anim.SPRING_DEFAULT.get(g, anim.SPRING_DEFAULT.get(g.split(".")[0]))
        elif spec == "none":
            sp = None
        elif isinstance(spec, list):
            sp = tuple(spec)
        else:
            sp = spec
        a.spring_at(t, g, sp)


def _cam_clear(S, t0, t1, subj, others, blocked):
    """No cast member blocks the lens, the camera is inside nobody, and the subject's face is toward the lens
    (unless they're spinning), at the start, middle and end of the shot."""
    import shot_check as SC                            # the checker's own line-of-sight test
    for tt in (t0 + 0.1, t0 + 0.15, (t0 + t1) / 2, max(t0 + 0.1, t1 - 0.1)):
        cam = S.camera_at(tt).sample(tt)
        p, head = list(cam["pos"]), list(subj.bounds(tt)["head"])
        for o in others:
            if not o.visible_at(tt):
                continue
            ob = o.bounds(tt, hair=0.0)
            lo, hi = [v + 0.15 for v in ob["min"]], [v - 0.15 for v in ob["max"]]
            u = SC._seg_box(p, head, lo, hi)
            if (u is not None and 0.02 < u < 0.9) or SC._inside(p, lo, hi):
                return False
    for tt in (t0 + 0.15, (t0 + t1) / 2):
        w0, w1 = subj.world(max(0.0, tt - 0.1)), subj.world(tt + 0.1)
        if abs(w1["yaw"] - w0["yaw"]) > math.radians(30):
            continue                                   # mid-spin: showing the back is the move
        bb = subj.bounds(tt)
        if (bb["max"][2] - bb["min"][2]) < 3.0:
            continue                                   # lying down
        p = S.camera_at(tt).sample(tt)["pos"]
        h = bb["head"]
        yaw = subj.world(tt)["yaw"]
        f = (-math.sin(yaw), math.cos(yaw))
        v = (p[0] - h[0], p[1] - h[1])
        n = math.hypot(*v) or 1e-9
        if math.degrees(math.acos(max(-1.0, min(1.0, (f[0] * v[0] + f[1] * v[1]) / n)))) > 62:
            return False
    for tt in (t0 + 0.05, (t0 + t1) / 2, max(t0 + 0.05, t1 - 0.05)):
        p = S.camera_at(tt).sample(tt)["pos"]
        for o in others:
            if not o.visible_at(tt):
                continue
            bb = o.bounds(tt, hair=0.0)
            if all(bb["min"][k] - 0.6 <= p[k] <= bb["max"][k] + 0.6 for k in range(3)):
                return False
    return True


def beat_shots(S, ans, at_local, actors, C, blocked):
    """Execute the three.js shot list (cut on the beat, punch on the downbeat), turning each shot until nobody
    blocks the lens and the camera stands inside nobody."""
    T0 = at_local
    shots = ans.get("shots", [])
    for k, sh in enumerate(shots):
        t = max(0.0, sh["t"] - T0)
        t = 0.0 if t < 0.06 else t
        t_end = min(S.duration, (shots[k + 1]["t"] - T0) if k + 1 < len(shots) else S.duration)
        subj = actors.get(sh["on"])
        if subj is None:
            continue
        others = [x for x in actors.values() if x is not subj and not getattr(x, "extra", False)]
        c = None
        tries = [(sh["height"], sh["size"], daz) for daz in (0, 30, -30, 60, -60, 90, -90)]
        tries += [("high", "medium" if sh["size"] == "close" else sh["size"], daz) for daz in (0, 30, -30, 60, -60)]
        tries += [("high", "wide", daz) for daz in (0, 40, -40)]
        for height, size, daz in tries:
            c = C.shot(S, t, subj, size=size, height=height, az=sh["az"] + daz,
                       move=sh.get("move", "push"), amount=0.25)
            if _cam_clear(S, t, t_end, subj, others, blocked):
                break
            S.cuts.pop()
            c = None
        if c is None:
            c = C.shot(S, t, subj, size=sh["size"], height=sh["height"], az=sh["az"], move=sh.get("move", "push"),
                       amount=0.25)
        if sh.get("punch") is not None:
            C.punch(c, sh["punch"] - T0, 0.11)


def stomp_shakes(S, C):
    """Camera shake on the monster's stomps (whatever camera is live then)."""
    for t in getattr(S, "stomps", []):
        cam = S.camera_at(t)
        try:
            C.shake(cam, t, min(S.duration, t + 0.25), seed=int(t * 100) % 97)
        except Exception:
            pass


def avatar_scale(avatar):
    """avatar.json "scale" (the giant monster); 1.0 for everyone else."""
    for base in ("avatars_classic", "avatars"):
        p = os.path.join(ROOT, "assets", base, avatar, "avatar.json")
        if os.path.exists(p):
            with open(p) as f:
                head = f.read(400)
            if '"scale"' not in head:
                return 1.0
            return float(json.load(open(p)).get("scale", 1.0))
    return 1.0
