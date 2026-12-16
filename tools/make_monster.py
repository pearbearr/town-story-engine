"""Build the Boogie Monster: a giant, original R6 monster for the town story videos.

    python tools/make_monster.py            -> assets/avatars_classic/monster/ (+ avatars_classic/monster.json)

No Roblox install needed: the body is the standard R6 rig of a bundled character, the fur is painted straight into
the body atlas by "3D painting" (every texel finds where it sits on the body: fur, lime spots, a lime belly patch,
claws), the faces are drawn with PIL (his own set in monster/faces/, used instead of the shared faces), and the
horns and a fuzzy tuft are generated meshes. avatar.json carries "scale": the renderer and the engine (anim.Actor
.scale) draw and frame him ~2.8x the size of a kid.
"""
import json
import math
import os
import shutil

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "avatars_classic", "monster")
BASE = os.path.join(ROOT, "assets", "avatars_classic", "ben")      # standard R6 meshes
SCALE = 2.8

FUR = np.array([124, 58, 237]) / 255.0         # violet
FUR_DARK = np.array([88, 28, 190]) / 255.0
FUR_LIGHT = np.array([150, 96, 250]) / 255.0
SPOT = np.array([163, 230, 53]) / 255.0         # lime
BELLY = np.array([190, 242, 100]) / 255.0
CLAW = np.array([255, 247, 214]) / 255.0
HEAD = "#7C3AED"
HORN = (1.0, 0.86, 0.45)                        # tint (sRGB 0..1)
TUFT = (0.42, 0.16, 0.85)


# ------------------------------------------------------------------ noise

def _hash3(ix, iy, iz):
    h = (ix * 374761393 + iy * 668265263 + iz * 2147483647) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return (h & 0xFFFF) / 65535.0


def vnoise(p, freq):
    """Smooth 3D value noise (numpy, p: (N, 3))."""
    q = p * freq
    i = np.floor(q).astype(np.int64)
    f = q - i
    f = f * f * (3 - 2 * f)
    out = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                out = out + w * _hash3(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz)
    return out


# ------------------------------------------------------------------ the fur shader

rng = np.random.RandomState(11)
SPOTS = {}


def spots_for(part, half):
    """Random spot centres on the part's box surface (Roblox space, part-local)."""
    if part not in SPOTS:
        pts = []
        n = {"Torso": 9, "Left Arm": 4, "Right Arm": 4, "Left Leg": 4, "Right Leg": 4}[part]
        while len(pts) < n:
            face = rng.randint(6)
            ax, sgn = face // 2, 1 if face % 2 else -1
            c = rng.uniform(-1, 1, 3) * np.array(half)
            c[ax] = sgn * half[ax]
            if part == "Torso" and ax == 2 and sgn < 0 and abs(c[0]) < 0.75 and c[1] < 0.6:
                continue                               # keep the belly patch clean
            if part != "Torso" and c[1] < -0.65:
                continue                               # not on the hands / feet
            pts.append((c, rng.uniform(0.12, 0.24)))
        SPOTS[part] = pts
    return SPOTS[part]


def shade(part, P, N):
    """Colour (N, 3) for texels at part-local positions P with normals N (Roblox space: x right, y up, -z front)."""
    half = {"Torso": (1.0, 1.0, 0.5)}.get(part, (0.5, 1.0, 0.5))
    # fur: streaky noise (long along y) + fine speckle
    streak = vnoise(P * np.array([1.0, 0.18, 1.0]) + 3.1, 9.0)
    fine = vnoise(P + 7.7, 26.0)
    k = np.clip(0.55 * streak + 0.45 * fine, 0, 1)[:, None]
    col = FUR_DARK * (1 - k) + FUR_LIGHT * k
    col = 0.55 * col + 0.45 * FUR
    # lime spots with a darker rim
    for c, r in spots_for(part, half):
        d = np.linalg.norm(P - c, axis=1)
        rim = (d < r + 0.035) & (d >= r)
        col[rim] = col[rim] * 0.6
        inside = d < r
        tone = (0.85 + 0.15 * fine[inside])[:, None]
        col[inside] = SPOT * tone
    front = N[:, 2] < -0.5
    if part == "Torso":                                # belly patch: an oval on the front
        e = (P[:, 0] / 0.66) ** 2 + ((P[:, 1] + 0.18) / 0.74) ** 2
        belly = front & (e < 1.0)
        edge = front & (e >= 1.0) & (e < 1.16)
        col[edge] = col[edge] * 0.55
        tone = (0.88 + 0.12 * streak[belly])[:, None]
        col[belly] = BELLY * tone
    else:                                              # hands and feet: darker, with three claws on the front
        low = P[:, 1] < -0.7
        col[low] = col[low] * 0.72
        bottom = P[:, 1] < -0.98
        col[bottom] = FUR_DARK * 0.6
        for cx in (-0.28, 0.0, 0.28):
            u = (P[:, 1] + 1.0) / 0.26                 # 0 at the bottom edge, 1 at the claw root
            w = 0.11 * np.clip(u, 0, 1)
            claw = front & (u >= 0) & (u <= 1) & (np.abs(P[:, 0] - cx) < w)
            col[claw] = CLAW
    return np.clip(col, 0, 1)


def paint_atlas(parts, W=2048, H=1024):
    img = np.zeros((H, W, 3), np.float32)
    mask = np.zeros((H, W), bool)
    for name, p in parts.items():
        if p["texture"] != "body.png":
            continue
        V = np.array(p["verts"], float)
        UV = np.array(p["uvs"], float)
        for tri in p["faces"]:
            a, b, c = tri[:3]
            pa, pb, pc = UV[a] * [W, H], UV[b] * [W, H], UV[c] * [W, H]
            x0, x1 = int(max(0, math.floor(min(pa[0], pb[0], pc[0]) - 2))), int(min(W - 1, math.ceil(max(pa[0], pb[0], pc[0]) + 2)))
            y0, y1 = int(max(0, math.floor(min(pa[1], pb[1], pc[1]) - 2))), int(min(H - 1, math.ceil(max(pa[1], pb[1], pc[1]) + 2)))
            if x1 < x0 or y1 < y0:
                continue
            xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            d = (pb[1] - pc[1]) * (pa[0] - pc[0]) + (pc[0] - pb[0]) * (pa[1] - pc[1])
            if abs(d) < 1e-9:
                continue
            l1 = ((pb[1] - pc[1]) * (xs - pc[0]) + (pc[0] - pb[0]) * (ys - pc[1])) / d
            l2 = ((pc[1] - pa[1]) * (xs - pc[0]) + (pa[0] - pc[0]) * (ys - pc[1])) / d
            l3 = 1 - l1 - l2
            eps = -0.04
            inside = (l1 >= eps) & (l2 >= eps) & (l3 >= eps)
            if not inside.any():
                continue
            P = (l1[inside, None] * V[a] + l2[inside, None] * V[b] + l3[inside, None] * V[c])
            n = np.cross(V[b] - V[a], V[c] - V[a])
            n = n / (np.linalg.norm(n) + 1e-9)
            if np.dot(n, np.mean([V[a], V[b], V[c]], axis=0)) < 0:
                n = -n                                 # outward
            N = np.repeat(n[None], len(P), axis=0)
            iy, ix = np.nonzero(inside)
            img[iy + y0, ix + x0] = shade(name, P, N)
            mask[iy + y0, ix + x0] = True
    # dilate painted texels into the gaps so seams never show the background
    out = Image.fromarray((img * 255).astype(np.uint8))
    m = Image.fromarray((mask * 255).astype(np.uint8))
    for _ in range(6):
        grown = out.filter(ImageFilter.MaxFilter(3))
        mg = m.filter(ImageFilter.MaxFilter(3))
        out = Image.composite(out, grown, m)
        m = mg
    return out.convert("RGBA")


# ------------------------------------------------------------------ faces

INK = (40, 6, 64, 255)
MOUTH = (76, 5, 25, 255)
TOOTH = (255, 252, 240, 255)
TONGUE = (244, 114, 182, 255)
WHITE = (255, 255, 255, 255)


def _eye(d, cx, cy, r=118, look=(0, 0), pupil=46, lid=None, tiny=False):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 250, 205, 255), outline=INK, width=16)
    pr = 18 if tiny else pupil
    px, py = cx + look[0] * (r - pr - 22), cy + look[1] * (r - pr - 22)
    d.ellipse((px - pr, py - pr, px + pr, py + pr), fill=INK)
    d.ellipse((px - pr * 0.35 + 12, py - pr * 0.6, px + pr * 0.35 + 12, py - pr * 0.05), fill=WHITE)
    if lid:                                            # eyelid: cover the top of the eye down to `lid` (0..1)
        y = cy - r + 2 * r * lid
        d.chord((cx - r, cy - r, cx + r, cy + r), 180, 360, fill=(124, 58, 237, 255)) if lid >= 0.5 else None
        d.rectangle((cx - r - 4, cy - r - 4, cx + r + 4, y), fill=(124, 58, 237, 255))
        d.line((cx - r + 6, y, cx + r - 6, y), fill=INK, width=16)


def _brows(d, kind):
    if kind == "up":                                   # worried: inner ends up
        d.line((250, 240, 420, 200), fill=INK, width=28)
        d.line((604, 200, 774, 240), fill=INK, width=28)
    elif kind == "angry":
        d.line((250, 190, 430, 250), fill=INK, width=30)
        d.line((594, 250, 774, 190), fill=INK, width=30)
    else:
        d.arc((250, 170, 430, 270), 200, 340, fill=INK, width=26)
        d.arc((594, 170, 774, 270), 200, 340, fill=INK, width=26)


def _grin(d, x0=230, x1=794, y0=600, y1=820, tongue=True, fangs=True):
    d.chord((x0, y0 - (y1 - y0), x1, y1), 0, 180, fill=MOUTH, outline=INK, width=14)
    if tongue:
        d.ellipse(((x0 + x1) / 2 - 110, y1 - 90, (x0 + x1) / 2 + 110, y1 + 30), fill=TONGUE)
        d.chord((x0, y0 - (y1 - y0), x1, y1), 0, 180, outline=INK, width=14)
    n = 7
    for k in range(n):                                 # top teeth: blocky triangles
        a = x0 + 40 + k * (x1 - x0 - 80) / n
        b = a + (x1 - x0 - 80) / n
        d.polygon([(a + 4, y0 + 2), (b - 4, y0 + 2), ((a + b) / 2, y0 + 62)], fill=TOOTH)
    if fangs:
        for fx in (x0 + 70, x1 - 70):
            d.polygon([(fx - 26, y0 + 2), (fx + 26, y0 + 2), (fx, y0 + 110)], fill=TOOTH, outline=INK)


def face(name):
    im = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    L, R, Y = 340, 684, 400
    if name in ("grin", "happy", "neutral", "talk", "love", "blushing"):
        _brows(d, "normal")
        _eye(d, L, Y, look=(0.15, 0.1))
        _eye(d, R, Y, look=(-0.15, 0.1))
        _grin(d, tongue=name != "neutral")
    elif name in ("joy", "grin_big"):
        for cx in (L, R):                              # happy closed eyes ^ ^
            d.arc((cx - 110, Y - 60, cx + 110, Y + 130), 200, 340, fill=INK, width=30)
        _grin(d, 200, 824, 560, 880)
    elif name == "smug":
        _brows(d, "normal")
        _eye(d, L, Y, look=(0.6, 0.2), lid=0.45)
        _eye(d, R, Y, look=(0.6, 0.2), lid=0.45)
        d.chord((300, 520, 800, 800), 10, 150, fill=MOUTH, outline=INK, width=14)
        for k in range(5):
            a = 380 + k * 70
            d.polygon([(a, 690), (a + 60, 690), (a + 30, 740)], fill=TOOTH)
    elif name in ("shock", "scream", "terror"):
        _brows(d, "up")
        _eye(d, L, Y - 10, r=132, tiny=True)
        _eye(d, R, Y - 10, r=132, tiny=True)
        d.ellipse((400, 590, 624, 860), fill=MOUTH, outline=INK, width=14)
        d.polygon([(430, 640), (594, 640), (512, 700)], fill=TOOTH)
        d.ellipse((450, 770, 574, 850), fill=TONGUE)
    elif name == "dizzy":
        for cx in (L, R):                              # spiral eyes
            d.ellipse((cx - 118, Y - 118, cx + 118, Y + 118), fill=(255, 250, 205, 255), outline=INK, width=16)
            pts = [(cx + (6 + 3.4 * a) * math.cos(a), Y + (6 + 3.4 * a) * math.sin(a)) for a in np.linspace(0, 9 * math.pi, 160)]
            pts = [(x, y) for x, y in pts if math.dist((x, y), (cx, Y)) < 100]
            d.line(pts, fill=INK, width=14)
        wav = [(260 + i * 18, 690 + 22 * math.sin(i * 0.9)) for i in range(29)]
        d.line(wav, fill=INK, width=20)
        d.ellipse((560, 680, 680, 800), fill=TONGUE, outline=INK, width=10)
    elif name in ("evil", "angry", "furious"):
        _brows(d, "angry")
        _eye(d, L, Y + 10, look=(0.2, 0.2), lid=0.4)
        _eye(d, R, Y + 10, look=(-0.2, 0.2), lid=0.4)
        _grin(d, 200, 824, 600, 800, tongue=False)
    elif name in ("worried", "sad", "teary", "cry", "sob"):
        _brows(d, "up")
        _eye(d, L, Y, look=(0.1, 0.35), pupil=36)
        _eye(d, R, Y, look=(-0.1, 0.35), pupil=36)
        wav = [(300 + i * 16, 720 + 18 * math.sin(i * 0.7)) for i in range(28)]
        d.line(wav, fill=INK, width=22)
    elif name == "pain":
        for cx, s in ((L, 1), (R, -1)):                # > <
            d.line([(cx - 90 * s, Y - 70), (cx + 80 * s, Y), (cx - 90 * s, Y + 70)], fill=INK, width=30)
        d.rounded_rectangle((280, 620, 744, 760), 40, fill=TOOTH, outline=INK, width=14)
        for x in range(338, 744, 58):
            d.line((x, 624, x, 756), fill=INK, width=8)
    elif name == "sleep":
        for cx in (L, R):
            d.arc((cx - 100, Y - 40, cx + 100, Y + 80), 20, 160, fill=INK, width=26)
        d.ellipse((470, 680, 554, 760), fill=MOUTH, outline=INK, width=10)
    else:                                              # blank / sus / anything else
        _eye(d, L, Y, look=(0, 0))
        _eye(d, R, Y, look=(0, 0))
        d.line((330, 700, 694, 700), fill=INK, width=24)
    # a giant seen from far away: features 1.35x bigger than a kid's face, centred on the face
    k = 1.35
    big = im.resize((int(1024 * k), int(1024 * k)), Image.LANCZOS)
    ox, oy = int(512 * k - 512), int(540 * k - 540)
    return big.crop((ox, oy, ox + 1024, oy + 1024))


# ------------------------------------------------------------------ horns and tuft

def tube(path, radii, sides=10):
    """Tapered tube along a polyline (Roblox space, head-local). Returns an avatar.json mesh dict."""
    verts, normals, faces, uvs = [], [], [], []
    P = [np.array(p, float) for p in path]
    for i, (p, r) in enumerate(zip(P, radii)):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)])
        t /= np.linalg.norm(t) + 1e-9
        a = np.array([0, 0, 1.0]) if abs(t[2]) < 0.9 else np.array([1.0, 0, 0])
        u = np.cross(t, a); u /= np.linalg.norm(u)
        v = np.cross(t, u)
        for k in range(sides):
            ang = 2 * math.pi * k / sides
            n = math.cos(ang) * u + math.sin(ang) * v
            verts.append((p + r * n).tolist())
            normals.append(n.tolist())
            uvs.append([k / sides, i / (len(P) - 1)])
    for i in range(len(P) - 1):
        for k in range(sides):
            a, b = i * sides + k, i * sides + (k + 1) % sides
            c, d = a + sides, b + sides
            faces += [[a, c, b], [b, c, d]]
    tip = len(verts)
    verts.append((P[-1] + (P[-1] - P[-2]) * 0.25).tolist())
    normals.append(((P[-1] - P[-2]) / (np.linalg.norm(P[-1] - P[-2]) + 1e-9)).tolist())
    uvs.append([0.5, 1.0])
    base = (len(P) - 1) * sides
    for k in range(sides):
        faces.append([base + k, tip, base + (k + 1) % sides])
    return dict(verts=verts, normals=normals, faces=faces, uvs=uvs)


def horns_and_tuft():
    acc = []
    for s, name in ((-1, "left horn"), (1, "right horn")):
        path = [(s * (0.36 + 0.22 * q + 0.12 * q * q), 0.42 + 0.62 * q - 0.18 * q * q, 0.05 - 0.05 * q) for q in np.linspace(0, 1, 8)]
        radii = [0.17 * (1 - q) + 0.025 for q in np.linspace(0, 1, 8)]
        acc.append(dict(id=900001 + (s > 0), name=name, part="Head", texture=None, tint=list(HORN), **tube(path, radii)))
    for k, (x, lean) in enumerate(((-0.12, -0.35), (0.0, 0.0), (0.13, 0.4))):   # fuzzy tuft on top
        path = [(x + lean * 0.3 * q, 0.55 + 0.38 * q, -0.05 + 0.08 * q * q) for q in np.linspace(0, 1, 5)]
        radii = [0.09 * (1 - q) + 0.015 for q in np.linspace(0, 1, 5)]
        acc.append(dict(id=900010 + k, name="tuft %d" % k, part="Head", texture=None, tint=list(TUFT), **tube(path, radii, 8)))
    return acc


# ------------------------------------------------------------------ main

def main():
    base = json.load(open(os.path.join(BASE, "avatar.json")))
    parts = base["parts"]
    parts["Head"]["color"] = [int(HEAD[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    os.makedirs(os.path.join(OUT, "faces"), exist_ok=True)
    paint_atlas(parts).save(os.path.join(OUT, "body.png"))
    names = ["grin", "happy", "joy", "smug", "shock", "scream", "terror", "dizzy", "evil", "angry", "furious",
             "worried", "sad", "teary", "cry", "sob", "pain", "sleep", "blank", "sus", "neutral", "talk", "love",
             "blushing"]
    for n in names:
        face(n).save(os.path.join(OUT, "faces", n + ".png"))
    shutil.copyfile(os.path.join(OUT, "faces", "grin.png"), os.path.join(OUT, "face.png"))
    data = dict(name="monster", rig="R6", scale=SCALE, height=SCALE, parts=parts, accessories=horns_and_tuft())
    with open(os.path.join(OUT, "avatar.json"), "w") as f:
        json.dump(data, f)
    spec = dict(name="monster", role="the Boogie Monster (giant, original; built by tools/make_monster.py)",
                height=SCALE, built_by="tools/make_monster.py")
    json.dump(spec, open(os.path.join(ROOT, "avatars_classic", "monster.json"), "w"), indent=2)
    print("built the Boogie Monster ->", OUT)


if __name__ == "__main__":
    main()
