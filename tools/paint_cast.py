"""Make characters with PAINTED outfits. Works on any computer: no Roblox install, no account, no internet.

    python tools/paint_cast.py leo nova          build these from their recipes (avatars_classic/<name>.json)
    python tools/paint_cast.py --all             build every painted recipe
    python tools/paint_cast.py --new             (re)write the recipes for the Boogie Monster cast, then build them

A recipe (avatars_classic/<name>.json) with "paint" instead of catalog shirts/pants:

    {"name": "leo", "role": "...", "height": 1.0, "skin": "#E0AC86",
     "paint": {"top": {"style": "graphic_tee", "color": "#F97316", "graphic": "bolt", "ink": "#FFFFFF"},
               "bottom": {"style": "shorts", "color": "#2563EB", "shoes": "#FFFFFF", "sole": "#EF4444",
                          "socks": ["#EF4444", "#22C55E"]}},
     "hair_from": [["red", 1]],          accessories borrowed from bundled characters: [character, index]
     "face": "assets/generated/faces_classic/neutral.png",
     "built_by": "tools/paint_cast.py"}

Top styles: the house ones from rbx/outfit.py (sweater, hoodie, tee, stripes, jacket, shirt_tie, suit, dress, santa)
plus graphic_tee (graphic: bolt | star | heart | note | flame | text:<letters>), track (zip jacket, stripes down
the sleeves), varsity (contrast sleeves "sleeve", striped cuffs, snaps, chest letter "patch"), polo, uniform (button
shirt, pocket, shoulder patch), chef (double-breasted, neckerchief).
Bottom styles: jeans, slacks, shorts, skirt (house) plus track (stripes down the legs), joggers (cuffed ankles).
Extras: "ripped": true (knee rips), "socks": [left, right] (with shorts and skirts).

The body shapes come from a bundled character (the standard R6 rig), the outfit is painted straight into the body
texture with the house shading (rbx/outfit.py), and hair, hats, glasses and beards are borrowed from the bundled cast.
"""
import json
import math
import os
import shutil
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from rbx import outfit as O  # noqa: E402

SPECS = os.path.join(ROOT, "avatars_classic")
BUILT = os.path.join(ROOT, "assets", "avatars_classic")
BASE = "ben"                                         # whose standard R6 body meshes we paint on
PART_KEY = {"Torso": "torso", "Left Arm": "left_arm", "Right Arm": "right_arm", "Left Leg": "left_leg",
            "Right Leg": "right_leg"}
HOUSE_TOPS = {"sweater", "hoodie", "tee", "stripes", "jacket", "shirt_tie", "suit", "dress", "santa"}
HOUSE_BOTTOMS = {"jeans", "slacks", "shorts", "skirt"}
FONT = os.path.join(ROOT, "assets", "fonts", "Fredoka-var.ttf")
rgb = O.rgb
shade = O.shade


# ------------------------------------------------------------------ chest graphics (drawn once, sampled per texel)

_decals = {}


def decal(kind, ink, size=256):
    """RGBA picture of a chest graphic, drawn with PIL."""
    key = (kind, ink)
    if key in _decals:
        return _decals[key]
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = tuple(int(v * 255) for v in rgb(ink)) + (255,)
    s = size / 256.0
    P = lambda pts: [(x * s, y * s) for x, y in pts]  # noqa: E731
    if kind == "bolt":
        d.polygon(P([(150, 8), (62, 140), (118, 140), (92, 248), (196, 96), (138, 96), (176, 8)]), fill=c)
    elif kind == "star":
        pts = []
        for k in range(10):
            r = 120 if k % 2 == 0 else 50
            a = -math.pi / 2 + k * math.pi / 5
            pts.append((128 + r * math.cos(a), 132 + r * math.sin(a)))
        d.polygon(P(pts), fill=c)
    elif kind == "heart":
        d.ellipse(P([(28, 40), (132, 144)]), fill=c)
        d.ellipse(P([(124, 40), (228, 144)]), fill=c)
        d.polygon(P([(34, 110), (222, 110), (128, 232)]), fill=c)
    elif kind == "note":
        d.ellipse(P([(48, 160), (128, 222)]), fill=c)
        d.rectangle(P([(112, 40), (130, 196)]), fill=c)
        d.polygon(P([(130, 40), (206, 74), (206, 110), (130, 82)]), fill=c)
    elif kind == "flame":
        d.polygon(P([(128, 8), (176, 84), (210, 60), (214, 150), (180, 236), (76, 236), (42, 150), (60, 92),
                     (92, 120)]), fill=c)
        inner = tuple(int(v * 255) for v in shade(rgb(ink), 0.55)) + (255,)
        d.polygon(P([(128, 100), (160, 160), (150, 226), (106, 226), (96, 168)]), fill=inner)
    elif kind.startswith("text:"):
        txt = kind[5:]
        font = ImageFont.truetype(FONT, int(size * (0.8 if len(txt) <= 1 else 1.4 / max(2, len(txt)))))
        try:
            font.set_variation_by_axes([700])
        except Exception:
            pass
        bb = d.textbbox((0, 0), txt, font=font, stroke_width=int(10 * s))
        w, h = bb[2] - bb[0], bb[3] - bb[1]
        d.text(((size - w) / 2 - bb[0], (size - h) / 2 - bb[1]), txt, font=font, fill=c,
               stroke_width=int(10 * s), stroke_fill=(255, 255, 255, 255) if sum(rgb(ink)) < 1.5 else (20, 20, 20, 255))
    arr = np.asarray(im).astype(float) / 255.0
    _decals[key] = arr
    return arr


def stamp(out, mask, x, y, box, art, front=True):
    """Paint decal `art` into texels (x, y) inside box (x0, x1, y0, y1) on a face. On the front (-z) the viewer
    sees +x on the left, so the picture's left edge maps to x1."""
    x0, x1, y0, y1 = box
    inside = mask & (x >= x0) & (x <= x1) & (y >= y0) & (y <= y1)
    if not inside.any():
        return
    u = (x1 - x[inside]) / (x1 - x0) if front else (x[inside] - x0) / (x1 - x0)
    v = (y1 - y[inside]) / (y1 - y0)
    H, W = art.shape[:2]
    px = np.clip((u * W).astype(int), 0, W - 1)
    py = np.clip((v * H).astype(int), 0, H - 1)
    a = art[py, px, 3:4]
    idx = np.nonzero(inside)[0]
    out[idx] = out[idx] * (1 - a) + art[py, px, :3] * a


# ------------------------------------------------------------------ the extra styles (on top of rbx/outfit.py)

def top_color(part, P, N, S):
    t = S["top"]
    style = t.get("style", "sweater")
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    nx, ny, nz = N[:, 0], N[:, 1], N[:, 2]
    house = dict(t, style={"graphic_tee": "tee", "track": "sweater", "varsity": "sweater", "polo": "tee",
                           "uniform": "tee", "chef": "sweater"}.get(style, style))
    out = O._top(part, x, y, z, nz, ny, dict(S, top=house))
    base = rgb(t["color"])
    trim = rgb(t["trim"]) if t.get("trim") else shade(base, -0.22)
    front, back = nz < -0.5, nz > 0.5
    skin = rgb(S.get("skin", "#F5CDB0"))
    long_sleeve = style in ("track", "varsity", "chef") or t.get("sleeves") == "long"
    cut = -0.60 if long_sleeve else 0.30
    if part == "torso":
        scoop = 0.80 - 0.16 * (1 - np.clip(np.abs(x) / 0.5, 0, 1) ** 2)
        body = ~(front & (np.abs(x) < 0.5) & (y > scoop))
        if style == "graphic_tee" and t.get("graphic"):
            stamp(out, front & body, x, y, (-0.62, 0.62, -0.62, 0.5), decal(t["graphic"], t.get("ink", "#FFFFFF")))
        if style in ("track", "varsity"):
            zip_ = front & (np.abs(x) < 0.03) & (y < scoop - 0.06)
            out[zip_] = shade(base, -0.4) if style == "track" else np.array([0.92, 0.92, 0.92])
            if style == "track":                     # collar band
                out[front & (np.abs(x) < 0.62) & (y > scoop - 0.13) & (y <= scoop - 0.04)] = trim
            if style == "varsity":                   # snaps, striped hem, chest letter
                for yy in (0.45, 0.1, -0.25, -0.6):
                    out[front & (np.abs(x) < 0.06) & (np.abs(y - yy) < 0.05)] = np.array([0.95, 0.95, 0.95])
                band = (y < -0.8) & (np.abs(ny) < 0.5)
                out[band] = rgb(t.get("sleeve", "#FFFFFF"))
                out[band & (np.abs(y + 0.88) < 0.025)] = base
                if t.get("patch"):
                    stamp(out, front, x, y, (-0.85, -0.3, -0.05, 0.5), decal("text:" + t["patch"], t.get("ink", "#FFFFFF")))
        if style == "polo":                          # folded collar + placket with two buttons
            col = rgb(t.get("collar", t["color"]))
            for sgn in (-1, 1):
                tri = front & (sgn * x > 0) & (np.abs(x) < 0.55) & (y > 0.58 + 0.25 * np.abs(x)) & (y < scoop + 0.02)
                out[tri] = shade(col, -0.08)
            plk = front & (np.abs(x) < 0.08) & (y > 0.3) & (y < scoop)
            out[plk] = shade(base, -0.12)
            for yy in (0.62, 0.42):
                out[front & (np.abs(x) < 0.035) & (np.abs(y - yy) < 0.035)] = np.array([0.95, 0.95, 0.95])
        if style == "uniform":
            out[front & (np.abs(x) < 0.025) & (y < scoop)] = shade(base, -0.3)          # button line
            for yy in (0.55, 0.2, -0.15, -0.5):
                out[front & (np.abs(x - 0.06) < 0.03) & (np.abs(y - yy) < 0.03)] = np.array([0.96, 0.96, 0.96])
            pocket = front & (x > -0.8) & (x < -0.32) & (y > -0.05) & (y < 0.42)
            out[pocket] = shade(base, -0.08)
            out[pocket & (y > 0.32)] = shade(base, -0.25)                              # flap
            col = rgb(t.get("collar", "#1E3A8A"))
            out[(y > scoop - 0.12) & (np.abs(x) < 0.62) & front & body] = col
            if t.get("tag"):
                stamp(out, front, x, y, (0.3, 0.85, 0.1, 0.4), decal("text:" + t["tag"], t.get("ink", "#1E3A8A")))
        if style == "chef":
            for xx in (-0.35, 0.35):
                for yy in (0.4, 0.05, -0.3, -0.65):
                    out[front & (np.abs(x - xx) < 0.05) & (np.abs(y - yy) < 0.05)] = np.array([0.15, 0.15, 0.2])
            out[front & (np.abs(x) < 0.55) & (y > scoop - 0.14) & (y <= scoop - 0.02)] = rgb(t.get("scarf", "#DC2626"))
    else:
        sleeve = y > cut
        if style == "varsity":
            out[sleeve & ~((y <= cut + 0.10))] = rgb(t.get("sleeve", "#FFFFFF"))
            cuff = (y <= cut + 0.12) & (y > cut)
            out[cuff] = base
            out[cuff & (np.abs(y - (cut + 0.06)) < 0.02)] = rgb(t.get("sleeve", "#FFFFFF"))
        outer = (nx < -0.5) if part == "left_arm" else (nx > 0.5)
        if style == "track":
            st = rgb(t.get("stripe", "#FFFFFF"))
            out[outer & sleeve & ((np.abs(z + 0.12) < 0.05) | (np.abs(z - 0.12) < 0.05))] = st
        if style == "uniform" and part == "left_arm":
            d = np.hypot(z - 0.0, y - 0.62)
            out[outer & (d < 0.22)] = rgb(t.get("collar", "#1E3A8A"))
            out[outer & (d < 0.14)] = np.array([0.98, 0.85, 0.3])
        out[ny > 0.5] = base if style != "varsity" else rgb(t.get("sleeve", "#FFFFFF"))
    return out


def bottom_color(part, P, N, S):
    b = S["bottom"]
    style = b.get("style", "jeans")
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    nx, ny, nz = N[:, 0], N[:, 1], N[:, 2]
    house = dict(b, style={"track": "slacks", "joggers": "slacks"}.get(style, style))
    out = O._bottom(part, x, y, z, nz, ny, dict(S, bottom=house))
    base = rgb(b["color"])
    front = nz < -0.5
    outer = (nx < -0.5) if part == "left_leg" else (nx > 0.5)
    if style == "track" or b.get("stripe"):
        st = rgb(b.get("stripe", "#FFFFFF"))
        sel = outer & (y > -0.70) & ((np.abs(z + 0.12) < 0.05) | (np.abs(z - 0.12) < 0.05))
        if style != "track":
            sel = outer & (y > -0.70) & (np.abs(z) < 0.06)
        out[sel] = st
    if style == "joggers":
        out[(y < -0.58) & (y >= -0.74) & (np.abs(ny) < 0.5)] = shade(base, -0.18)
    if b.get("ripped"):
        rip = front & (np.abs(y - 0.0) < 0.1) & (np.abs(x - (0.1 if part == "left_leg" else -0.08)) < 0.18)
        out[rip] = rgb(S.get("skin", "#F5CDB0"))
        out[front & (np.abs(np.abs(y) - 0.1) < 0.025) & (np.abs(x) < 0.3) & ~rip] = np.array([0.93, 0.93, 0.95])
    socks = b.get("socks")
    if socks and style in ("shorts", "skirt"):
        c = rgb(socks[0] if part == "left_leg" else socks[-1])
        out[(y < -0.42) & (y >= -0.74) & (np.abs(ny) < 0.5)] = c
        out[(y < -0.42) & (y >= -0.48) & (np.abs(ny) < 0.5)] = shade(c, 0.4)
    return out


# ------------------------------------------------------------------ painting

def paint(parts, S, W=2048, H=1024):
    img = np.zeros((H, W, 3))
    filled = np.zeros((H, W), bool)
    rnd = np.random.RandomState(7)
    for pname, p in parts.items():
        if p.get("texture") != "body.png":
            continue
        key = PART_KEY[pname]
        fn = top_color if key in ("torso", "left_arm", "right_arm") else bottom_color
        V, Nv, T = np.array(p["verts"], float), np.array(p["normals"], float), np.array(p["uvs"], float)
        Pp = T * np.array([W, H])
        for f in p["faces"]:
            (x0, y0), (x1, y1), (x2, y2) = Pp[f[0]], Pp[f[1]], Pp[f[2]]
            area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
            if abs(area) < 1e-9:
                continue
            xa, xb = max(int(np.floor(min(x0, x1, x2))) - 1, 0), min(int(np.ceil(max(x0, x1, x2))) + 1, W)
            ya, yb = max(int(np.floor(min(y0, y1, y2))) - 1, 0), min(int(np.ceil(max(y0, y1, y2))) + 1, H)
            gx, gy = np.meshgrid(np.arange(xa, xb) + 0.5, np.arange(ya, yb) + 0.5)
            w1 = ((gx - x0) * (y2 - y0) - (x2 - x0) * (gy - y0)) / area
            w2 = ((x1 - x0) * (gy - y0) - (gx - x0) * (y1 - y0)) / area
            w0 = 1 - w1 - w2
            mask = (w0 >= -0.02) & (w1 >= -0.02) & (w2 >= -0.02)
            if not mask.any():
                continue
            b0, b1, b2 = w0[mask][:, None], w1[mask][:, None], w2[mask][:, None]
            pos = b0 * V[f[0]] + b1 * V[f[1]] + b2 * V[f[2]]
            n = Nv[f[0]] + Nv[f[1]] + Nv[f[2]]
            n = n / (np.linalg.norm(n) + 1e-9)
            nrm = np.repeat(n[None], len(pos), axis=0)
            col = fn(key, pos, nrm, S)
            k = 1.0 - 0.10 * (1 - (pos[:, 1] + 1) / 2) - (0.05 if abs(n[0]) > 0.5 else 0.0)
            col = col * k[:, None]
            yy, xx = np.nonzero(mask)
            img[yy + ya, xx + xa] = col
            filled[yy + ya, xx + xa] = True
    img += rnd.normal(0, 0.006, img.shape[:2])[:, :, None] * filled[:, :, None]
    for _ in range(8):
        if filled.all():
            break
        acc, cnt = np.zeros_like(img), np.zeros(filled.shape)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            sh = np.roll(filled, (dy, dx), (0, 1))
            acc += np.roll(img, (dy, dx), (0, 1)) * sh[:, :, None]
            cnt += sh
        new = (~filled) & (cnt > 0)
        img[new] = acc[new] / cnt[new][:, None]
        filled |= new
    return Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB").convert("RGBA")


def build(name):
    spec = json.load(open(os.path.join(SPECS, name + ".json"), encoding="utf8"))
    if "paint" not in spec:
        sys.exit("%s has no \"paint\" outfit in its recipe (use new_character.py for catalog clothes)" % name)
    out = os.path.join(BUILT, name)
    os.makedirs(out, exist_ok=True)
    base = json.load(open(os.path.join(BUILT, spec.get("body_from", BASE), "avatar.json")))
    parts = base["parts"]
    skin = spec.get("skin", "#F5CDB0")
    parts["Head"]["color"] = [int(skin[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    S = dict(spec["paint"], skin=skin)
    paint(parts, S).save(os.path.join(out, "body.png"))
    face = spec.get("face", "assets/generated/faces_classic/neutral.png")
    shutil.copyfile(os.path.join(ROOT, face), os.path.join(out, "face.png"))
    acc = []
    for src, idx in spec.get("hair_from", []):
        sd = json.load(open(os.path.join(BUILT, src, "avatar.json")))
        a = dict(sd["accessories"][idx])
        if a.get("texture"):
            shutil.copyfile(os.path.join(BUILT, src, a["texture"]), os.path.join(out, a["texture"]))
        acc.append(a)
    data = dict(name=name, rig="R6", height=spec.get("height", 1.0), parts=parts, accessories=acc)
    with open(os.path.join(out, "avatar.json"), "w") as f:
        json.dump(data, f)
    print("built %-14s %s" % (name, spec.get("role", "")))


# ------------------------------------------------------------------ the Boogie Monster cast

NEUTRAL = "assets/generated/faces_classic/neutral.png"
CAST = {
    "leo": dict(role="Leo, the worst dancer in town (narrator)", height=1.0, skin="#E0AC86",
                paint=dict(top=dict(style="graphic_tee", color="#F97316", graphic="bolt", ink="#FFF7D6"),
                           bottom=dict(style="shorts", color="#2563EB", shoes="#FFFFFF", sole="#EF4444",
                                       socks=["#EF4444", "#22C55E"])),
                hair_from=[["red", 1]]),
    "nova": dict(role="Nova, Leo's best friend and the best dancer in town", height=1.0, skin="#8D5A3B",
                 paint=dict(top=dict(style="track", color="#14B8A6", trim="#0F766E", stripe="#FFFFFF"),
                            bottom=dict(style="joggers", color="#111827", stripe="#F472B6", shoes="#FFFFFF",
                                        sole="#F472B6")),
                 hair_from=[["zoe", 0]]),
    "blaze": dict(role="Blaze, the show-off (rival)", height=1.02, skin="#F1C27D",
                  paint=dict(top=dict(style="varsity", color="#DC2626", sleeve="#FFFFFF", patch="B", ink="#DC2626"),
                             bottom=dict(style="jeans", color="#1F2937", shoes="#DC2626", sole="#FFFFFF")),
                  hair_from=[["kai", 0], ["skye", 1]]),
    "leo_dad": dict(role="Leo's dad (backflip)", height=1.15, skin="#E0AC86",
                    paint=dict(top=dict(style="polo", color="#1D4ED8", collar="#FFFFFF"),
                               bottom=dict(style="slacks", color="#C8A97E", shoes="#6B4423", sole="#3F2A14")),
                    hair_from=[["doctor", 0], ["pizza_guy", 1]]),
    "leo_grandma": dict(role="Leo's grandma (does the worm)", height=1.05, skin="#F2C6A8",
                        paint=dict(top=dict(style="track", color="#EC4899", trim="#BE185D", stripe="#FFFFFF"),
                                   bottom=dict(style="track", color="#EC4899", stripe="#FFFFFF", shoes="#FFFFFF",
                                               sole="#9CA3AF")),
                        hair_from=[["grandma", 0], ["mrsclaus", 1]]),
    "mailman": dict(role="the mailman (his shoe flies off)", height=1.15, skin="#A0704B",
                    paint=dict(top=dict(style="uniform", color="#93C5FD", collar="#1E3A8A"),
                               bottom=dict(style="shorts", color="#1E3A8A", shoes="#111111", sole="#111111",
                                           socks=["#FFFFFF", "#FFFFFF"])),
                    hair_from=[["fogg", 0], ["principal", 1]]),
    "mr_plum": dict(role="Principal Plum", height=1.15, skin="#F5CDB0",
                    paint=dict(top=dict(style="suit", color="#6B2D5C", tie="#FACC15", inner="#FFFFFF"),
                               bottom=dict(style="slacks", color="#4A1D40", shoes="#111111", sole="#111111")),
                    hair_from=[["principal", 1], ["teacher", 1]]),
    "dj_ray": dict(role="DJ Ray, plays the music in the square", height=1.1, skin="#6B4430",
                   paint=dict(top=dict(style="graphic_tee", color="#111827", graphic="note", ink="#FACC15"),
                              bottom=dict(style="jeans", color="#6B7280", shoes="#FACC15", sole="#FFFFFF")),
                   hair_from=[["pizza_guy", 0], ["skye", 1]]),
    "chef_rosie": dict(role="Rosie the cafe chef (townsfolk)", height=1.1, skin="#F1C27D",
                       paint=dict(top=dict(style="chef", color="#F8FAFC", scarf="#DC2626"),
                                  bottom=dict(style="slacks", color="#111827", shoes="#111111", sole="#111111")),
                       hair_from=[["lunchlady", 0]]),
    "skater_kim": dict(role="Kim the skater (townsfolk)", height=1.0, skin="#F5CDB0",
                       paint=dict(top=dict(style="hoodie", color="#FACC15", trim="#CA8A04"),
                                  bottom=dict(style="jeans", color="#60A5FA", ripped=True, shoes="#111111",
                                              sole="#FFFFFF")),
                       hair_from=[["tess", 0]]),
}


def write_recipes():
    for n, c in CAST.items():
        spec = dict(name=n, **c, face=NEUTRAL, built_by="tools/paint_cast.py")
        json.dump(spec, open(os.path.join(SPECS, n + ".json"), "w", encoding="utf8"), indent=2)


def main():
    args = sys.argv[1:]
    if "--new" in args:
        write_recipes()
        args = list(CAST)
    elif "--all" in args:
        args = sorted(f[:-5] for f in os.listdir(SPECS) if f.endswith(".json") and
                      "paint" in json.load(open(os.path.join(SPECS, f), encoding="utf8")))
    if not args:
        sys.exit(__doc__)
    for n in args:
        build(n)


if __name__ == "__main__":
    main()
