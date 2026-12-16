"""A three.js preview of a whole clip: <clip>/preview.html (one file: open it in any browser, works offline).

    python bounce/threejs/make_preview.py bounce/clips/<name>

It bakes every segment of the story (the same frames Blender will render), packs the characters' real meshes and
textures, the faces, the props (disco balls, ...), the camera with its cuts, the captions and the sound, and bundles
player.mjs with three.js (esbuild). Blender takes hours on a computer without a graphics card; this plays at once.
"""
import base64
import importlib.util
import io
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
B = os.path.dirname(HERE)
ROOT = os.path.dirname(B)
sys.path[:0] = [os.path.join(B, "core"), os.path.join(B, "tools")]
PARTS = ["Torso", "Head", "Left Arm", "Right Arm", "Left Leg", "Right Leg"]
AFPS, CFPS = 12, 24


def b64(arr):
    return base64.b64encode(np.ascontiguousarray(arr).tobytes()).decode()


def img_url(path, size=None, fmt="PNG", quality=85):
    im = Image.open(path)
    if size:
        im = im.resize(size, Image.LANCZOS)
    if fmt == "JPEG":
        im = im.convert("RGB")
    buf = io.BytesIO()
    im.save(buf, fmt, quality=quality)
    return "data:image/%s;base64,%s" % (fmt.lower(), base64.b64encode(buf.getvalue()).decode())


def conv(v):                     # Roblox space -> Blender space (blender/rbx_import.py conv)
    v = np.asarray(v, float).reshape(-1, 3)
    return np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1)


def mesh(g):
    pos = conv(g["verts"]).astype(np.float32)
    uv = np.asarray(g["uvs"], np.float32).reshape(-1, 2).copy()
    uv[:, 1] = 1.0 - uv[:, 1]
    idx = np.asarray(g["faces"], np.int64).reshape(-1)
    out = dict(pos=b64(pos), uv=b64(uv))
    if idx.max() < 65535:
        out["idx"] = b64(idx.astype(np.uint16))
    else:
        out["idx32"] = b64(idx.astype(np.uint32))
    return out


def avatar(name, faces_used):
    base = os.path.join(ROOT, "assets", "avatars_classic", name)
    if not os.path.isdir(base):
        base = os.path.join(ROOT, "assets", "avatars", name)
    d = json.load(open(os.path.join(base, "avatar.json")))
    parts, order = {}, sorted(d["parts"], key=lambda k: d["parts"][k]["parent"] is not None)
    for pn in order:
        p = d["parts"][pn]
        q = mesh(p)
        q.update(center=conv(p["center"])[0].round(4).tolist(), pivot=conv(p["pivot"])[0].round(4).tolist(),
                 parent=p["parent"], tex="face" if p["texture"] == "face.png" else "body")
        parts[pn] = q
    col = d["parts"]["Head"].get("color") or [0.96, 0.8, 0.69]
    skin = "#%02x%02x%02x" % tuple(int(round(c * 255)) for c in col[:3])
    acc = []
    for a in d.get("accessories", []):
        q = mesh(a)
        q.update(part=a["part"], tint=list(a.get("tint", (1, 1, 1)))[:3],
                 tex=img_url(os.path.join(base, a["texture"]), (256, 256)) if a.get("texture") else None)
        acc.append(q)
    own = {}
    for f in faces_used:
        p = os.path.join(base, "faces", f + ".png")
        if os.path.exists(p):
            own[f] = img_url(p, (192, 192))
    return dict(name=name, scale=float(d.get("scale", 1.0)), order=order, parts=parts, skin=skin, acc=acc,
                body=img_url(os.path.join(base, "body.png"), (512, 256), "JPEG", 82),
                face=img_url(os.path.join(base, "face.png"), (192, 192)), faces=own)


SET_BOXES = {   # a light stand-in for each set in the browser (the real set is built in Blender)
    "town_square": dict(hole=[0.0, -20.0, 7.5], boxes=(
        [dict(size=[16.5, 10, 16 + 4 * (i % 2)], pos=[x, -45.0, 0], color=c)
         for i, (x, c) in enumerate(((-56, "#f9a8d4"), (-38, "#93c5fd"), (38, "#fde68a"), (56, "#86efac")))] +
        [dict(size=[10, 16.5, 16], pos=[s * 49.0, y, 0], color=c)
         for s in (-1, 1) for y, c in ((-26, "#c4b5fd"), (-8, "#fdba74"), (10, "#99f6e4"), (28, "#fca5a5"))] +
        [dict(size=[18.5, 10, 18], pos=[x, 57.0, 0], color="#fbcfe8") for x in (-40, -20, 0, 20, 40)] +
        [dict(size=[26, 12, 18], pos=[0, -50, 0], color="#e7e5e4"), dict(size=[9, 9, 24], pos=[0, -52, 18], color="#e7e5e4"),
         dict(size=[6.4, 0.3, 6.4], pos=[0, -47.4, 29.8], color="#fffdf5"),
         dict(size=[5, 1.8, 2.8], pos=[17, -10.6, 0], color="#111827", emissive="#2e1065"),
         dict(size=[3.1, 2.6, 5.5], pos=[10.5, -10.5, 0], color="#16161d"), dict(size=[3.1, 2.6, 5.5], pos=[23.5, -10.5, 0], color="#16161d"),
         dict(size=[9, 0.2, 1.8], pos=[17, -13.4, 5.4], color="#facc15")] +
        [dict(size=[0.3, 0.3, 9.2], pos=[x, y, 0], color="#1f2937") for x, y in
         ((-17, -8), (17, 4), (-17, 10), (6, 14), (-6, -30), (22, -26))] +
        [dict(size=[3.6, 3.6, 1.2], pos=[x, y, 0], color="#a8a29e") for x, y in
         ((-28, -14), (28, -18), (-30, 16), (30, 20), (-24, 34), (24, 36))] +
        [dict(size=[3.2, 3.2, 4.5], pos=[x, y, 1.2], color="#4caf50") for x, y in
         ((-28, -14), (28, -18), (-30, 16), (30, 20), (-24, 34), (24, 36))])),
}


def load_story(clip):
    spec = importlib.util.spec_from_file_location("story_preview", os.path.join(clip, "story.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def bundle():
    out = os.path.join(HERE, "player.bundle.js")
    src = os.path.join(HERE, "player.mjs")
    if not os.path.exists(out) or os.path.getmtime(out) < os.path.getmtime(src):
        exe = os.path.join(HERE, "node_modules", ".bin", "esbuild")
        if not os.path.exists(exe):
            import shutil
            subprocess.run([shutil.which("npm") or "npm", "install", "--no-audit", "--no-fund"], cwd=HERE, check=True)
        subprocess.run([exe, src, "--bundle", "--minify", "--format=iife", "--outfile=" + out], cwd=HERE, check=True)
    return open(out, encoding="utf8").read()


def sound(clip):
    """The mixed sound as an mp3 data url (the render's final mix if there is one, else a fresh one)."""
    a = os.path.join(clip, "audio")
    fin = os.path.join(a, "final_audio.wav")
    if not os.path.exists(fin):
        tm = json.load(open(os.path.join(clip, "timings.json")))
        subprocess.run([sys.executable, os.path.join(ROOT, "audio_tools", "mix.py"), "%.3f" % tm["duration"]],
                       cwd=clip, check=True, capture_output=True)
    mp3 = os.path.join(a, "_preview.mp3")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", fin, "-ac", "1", "-b:a", "80k", mp3], check=True)
    return "data:audio/mpeg;base64," + base64.b64encode(open(mp3, "rb").read()).decode()


def main(clip):
    clip = os.path.abspath(clip)
    st = load_story(clip)
    segs, used, faces_used = [], set(), set()
    joint_order = None
    for i, (name, t0, t1, set_name, _fn) in enumerate(st.SEGMENTS):
        os.environ["SEG"] = str(i)
        S = st.build(i)
        data = S.bake(CFPS)
        joint_order = data["joint_order"]
        f0, f1 = st.frames_of(t0, t1)
        names = list(data["actors"])
        fr = data["frames"]
        A = []
        for k in range(0, len(fr), CFPS // AFPS):
            for n in names:
                a = fr[k]["actors"][n]
                row = list(a["loc"]) + [a["yaw"]]
                for pn in PARTS:
                    row += list(a["joints"].get(pn, (0, 0, 0)))
                row.append(1.0 if a.get("vis", True) else 0.0)
                A.append(row)
        C = []
        for f in fr:
            c = f["cam"]
            C.append(list(c["pos"]) + list(c["target"]) + [c["roll"], c["fov"], float(f.get("cut", 0))])
        actors = []
        for n in names:
            faces, last = [], None
            for k, f in enumerate(fr):
                fn = f["actors"][n].get("face")
                if fn != last:
                    faces.append([round(k / CFPS, 3), fn])
                    last = fn
                    if fn:
                        faces_used.add(fn)
            actors.append(dict(name=n, avatar=data["actors"][n], faces=faces))
            used.add(data["actors"][n])
        props = []
        for p in data.get("props", []):
            kind = p.get("kind")
            if kind == "lib" and p.get("prop") == "disco_ball":
                q = dict(kind="disco_ball", pos=list(p["pos"]), yaw=p.get("yaw", 0), scale=p.get("scale", 1.0))
            elif kind in ("lib", "box"):
                q = dict(kind="box", pos=list(p["pos"]), size=list(p.get("size", (1, 1, 1))), yaw=p.get("yaw", 0),
                         color={"shoe": "#111111", "speaker": "#16161d"}.get(p.get("prop"), p.get("color", "#9ca3af")))
            else:
                continue
            if p.get("path"):
                q["path"] = [list(k) for k in p["path"]]
            if p.get("vis"):
                q["vis"] = p["vis"]
            props.append(q)
        segs.append(dict(t0=f0 / CFPS, t1=f1 / CFPS, n=len(range(0, len(fr), CFPS // AFPS)), actors=actors,
                         props=props, set=set_name, frames=b64(np.asarray(A, np.float32)),
                         cam=b64(np.asarray(C, np.float32))))
        print("segment %d/%d baked" % (i + 1, len(st.SEGMENTS)), flush=True)
    shared = {}
    for f in faces_used:
        p = os.path.join(ROOT, "assets", "generated", "faces", f + ".png")
        if os.path.exists(p):
            shared[f] = img_url(p, (192, 192))
    tm = json.load(open(os.path.join(clip, "timings.json")))
    words, times = tm["words"], tm["times"]
    caps = []
    for k, w in enumerate(words):
        t1 = times[k + 1][0] if k + 1 < len(words) else tm["duration"]
        txt = w.strip('".,!?;:').lower()
        if txt:
            caps.append([times[k][0], min(t1, times[k][1] + 0.35), txt])
    set_name = segs[0]["set"]
    D = dict(fps=AFPS, cam_fps=CFPS, duration=segs[-1]["t1"], joint_order=joint_order, segments=segs,
             avatars={a: avatar(a, faces_used) for a in sorted(used)}, faces=shared, captions=caps,
             set=SET_BOXES.get(set_name, dict(hole=[0, -999, 0.01], boxes=[])), audio=sound(clip))
    title = os.path.basename(clip).replace("_", " ").title()
    html = TEMPLATE.replace("__TITLE__", title).replace("__DATA__", json.dumps(D, separators=(",", ":"))) \
                   .replace("__PLAYER__", bundle())
    out = os.path.join(clip, "preview.html")
    open(out, "w", encoding="utf8").write(html)
    print("preview -> %s (%.1f MB)" % (out, os.path.getsize(out) / 1e6))


TEMPLATE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__ (three.js preview)</title>
<style>
html,body{margin:0;height:100%;background:#0f0b1a;color:#fff;font-family:system-ui,-apple-system,Segoe UI,sans-serif}
#stage{position:relative;margin:0 auto}
#view{display:block;width:100%;border-radius:12px}
#cap{position:absolute;left:0;right:0;top:61%;text-align:center;font-weight:800;font-size:9vh;letter-spacing:.02em;
 color:#fff;-webkit-text-stroke:.22vh #000;paint-order:stroke fill;text-shadow:0 .5vh .8vh rgba(0,0,0,.45);
 pointer-events:none;transform:translateY(-50%)}
#cap.pop{animation:pop .16s ease-out}
@keyframes pop{from{transform:translateY(-50%) scale(.6)}to{transform:translateY(-50%) scale(1)}}
#bar-row{display:flex;gap:10px;align-items:center;justify-content:center;height:56px;max-width:640px;margin:0 auto}
#play{width:44px;height:44px;border-radius:50%;border:0;background:#a855f7;color:#fff;font-size:18px;cursor:pointer}
#bar{flex:1;accent-color:#a855f7}#time{width:44px;font-variant-numeric:tabular-nums;opacity:.8}
#note{position:absolute;top:8px;left:8px;font-size:11px;opacity:.55;background:#0008;padding:3px 6px;border-radius:6px}
</style></head><body>
<div id="stage"><canvas id="view"></canvas><div id="cap"></div><div id="note">three.js preview: blocky stand-in set,
the real look comes from Blender</div></div>
<div id="bar-row"><button id="play">&#9654;</button><input id="bar" type="range" min="0" step="0.01" value="0">
<span id="time">0:00</span></div>
<audio id="audio" preload="auto"></audio>
<script>window.PREVIEW = __DATA__;</script>
<script>__PLAYER__</script>
</body></html>
"""

if __name__ == "__main__":
    main(sys.argv[1])
