"""Hand-painted Roblox clothing for the "Never Be LATE" cast, and the characters built from it.

    python tools/draw_outfits.py draw              paint the templates -> assets/generated/outfits/<name>_shirt/_pants.png
    python tools/draw_outfits.py build [names]     draw, build each character (new_character.py), recolour hair/hats
    python tools/draw_outfits.py recolour [names]  only recolour the built characters' accessory textures
    python tools/draw_outfits.py views [names]     front / side / back renders -> bounce/out/thumbs/outfit_views/

The templates are classic Roblox shirt/pants pictures (585x559), painted at 4x and scaled down, with soft shading,
fabric texture, seams and folds. Building copies the accessory textures into assets/avatars_classic/<name>/, so the
hair/hat colours are changed AFTER every build (the recolour step), on that character's own copy only.
"""
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "generated", "outfits")
BUILT = os.path.join(ROOT, "assets", "avatars_classic")
FONT = os.path.join(ROOT, "assets", "fonts", "Fredoka-var.ttf")

S = 4                      # supersampling
W, H = 585, 559
HAND = 16                  # px of bare hand at the bottom of a long sleeve

# face boxes (x, y, w, h) in template pixels. Strips wrap left->right around the part.
TORSO = {"up": (231, 8, 128, 64), "right": (165, 74, 64, 128), "front": (231, 74, 128, 128),
         "left": (361, 74, 64, 128), "back": (427, 74, 128, 128), "down": (231, 204, 128, 64)}
RARM = {"up": (217, 289, 64, 64), "in": (19, 355, 64, 128), "back": (85, 355, 64, 128),
        "out": (151, 355, 64, 128), "front": (217, 355, 64, 128), "down": (217, 485, 64, 64)}
LARM = {"up": (308, 289, 64, 64), "front": (308, 355, 64, 128), "out": (374, 355, 64, 128),
        "back": (440, 355, 64, 128), "in": (506, 355, 64, 128), "down": (308, 485, 64, 64)}
TSTRIP = ("right", "front", "left", "back")
SIDES = ("in", "back", "out", "front")
LIMBS = (RARM, LARM)


def rgb(c):
    if isinstance(c, str):
        c = c.lstrip("#")
        return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    return tuple(int(v) for v in c)


def mix(a, b, k):
    a, b = rgb(a), rgb(b)
    return tuple(int(round(a[i] + (b[i] - a[i]) * k)) for i in range(3))


def shade(c, k):
    """k < 0 darker, k > 0 lighter."""
    return mix(c, (0, 0, 0), -k) if k < 0 else mix(c, (255, 255, 255), k)


class Tpl:
    """One template, painted at S x the template size. Coordinates are template pixels (floats ok)."""

    def __init__(self):
        self.im = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)
        self.mult = np.ones((H * S, W * S), np.float32)        # shading, applied at save
        self.grain = np.zeros((H, W), np.float32)              # fabric noise amplitude per final pixel
        self.twill = np.zeros((H, W), np.float32)              # denim diagonal weave amplitude

    # ------------------------------------------------------------- drawing in face-local coordinates
    def _p(self, box, pts):
        x0, y0 = box[0], box[1]
        return [((x0 + x) * S, (y0 + y) * S) for x, y in pts]

    def _paint(self, fn, bbox, alpha):
        """Opaque paint goes straight in; see-through paint (alpha < 255) is blended over what is there (PIL's
        ImageDraw would replace the pixels, punching see-through holes into the cloth)."""
        if alpha >= 255:
            fn(self.d, 0, 0)
            return
        pad = 3
        x0, y0 = max(0, int(bbox[0]) - pad), max(0, int(bbox[1]) - pad)
        x1, y1 = min(W * S, int(bbox[2]) + pad), min(H * S, int(bbox[3]) + pad)
        if x1 <= x0 or y1 <= y0:
            return
        lay = Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0))
        fn(ImageDraw.Draw(lay), -x0, -y0)
        self.im.alpha_composite(lay, dest=(x0, y0))

    def rect(self, box, x0, y0, x1, y1, color, alpha=255):
        bx, by = box[0], box[1]
        r = [(bx + x0) * S, (by + y0) * S, (bx + x1) * S - 1, (by + y1) * S - 1]
        c = rgb(color) + (alpha,)
        self._paint(lambda d, ox, oy: d.rectangle([r[0] + ox, r[1] + oy, r[2] + ox, r[3] + oy], fill=c), r, alpha)

    def fill(self, box, color, alpha=255):
        self.rect(box, 0, 0, box[2], box[3], color, alpha)

    def clear(self, box, x0, y0, x1, y1):
        bx, by = box[0], box[1]
        self.d.rectangle([(bx + x0) * S, (by + y0) * S, (bx + x1) * S - 1, (by + y1) * S - 1], fill=(0, 0, 0, 0))

    def poly(self, box, pts, color, alpha=255, outline=None, width=1.0):
        q = self._p(box, pts)
        bb = (min(p[0] for p in q), min(p[1] for p in q), max(p[0] for p in q), max(p[1] for p in q))
        if color is not None:
            c = rgb(color) + (alpha,)
            self._paint(lambda d, ox, oy: d.polygon([(x + ox, y + oy) for x, y in q], fill=c), bb, alpha)
        if outline is not None:
            self.d.line(q + [q[0]], fill=rgb(outline) + (255,), width=max(1, int(width * S)), joint="curve")

    def line(self, box, pts, color, width=1.0, alpha=255):
        q = self._p(box, pts)
        wd = max(1, int(round(width * S)))
        bb = (min(p[0] for p in q) - wd, min(p[1] for p in q) - wd, max(p[0] for p in q) + wd,
              max(p[1] for p in q) + wd)
        c = rgb(color) + (alpha,)
        self._paint(lambda d, ox, oy: d.line([(x + ox, y + oy) for x, y in q], fill=c, width=wd, joint="curve"),
                    bb, alpha)

    def ellipse(self, box, cx, cy, rx, ry, color=None, outline=None, width=1.0, alpha=255):
        bx, by = box[0], box[1]
        bb = [(bx + cx - rx) * S, (by + cy - ry) * S, (bx + cx + rx) * S, (by + cy + ry) * S]
        fill = rgb(color) + (alpha,) if color is not None else None
        ol = rgb(outline) + (255,) if outline is not None else None
        wd = max(1, int(round(width * S))) if outline is not None else 0
        self._paint(lambda d, ox, oy: d.ellipse([bb[0] + ox, bb[1] + oy, bb[2] + ox, bb[3] + oy], fill=fill,
                                                outline=ol, width=wd), bb, alpha if color is not None else 255)

    def arc(self, box, cx, cy, rx, ry, a0, a1, color, width=1.0):
        bx, by = box[0], box[1]
        bb = [(bx + cx - rx) * S, (by + cy - ry) * S, (bx + cx + rx) * S, (by + cy + ry) * S]
        self.d.arc(bb, a0, a1, fill=rgb(color) + (255,), width=max(1, int(round(width * S))))

    def dashes(self, box, pts, color, dash=3.0, gap=2.5, width=0.8):
        """Stitching along a polyline."""
        q = [np.array(p, float) for p in pts]
        on, left = True, dash
        for a, b in zip(q[:-1], q[1:]):
            seg = np.linalg.norm(b - a)
            pos = 0.0
            while pos < seg - 1e-6:
                step = min(left, seg - pos)
                if on:
                    p0 = a + (b - a) * (pos / seg)
                    p1 = a + (b - a) * ((pos + step) / seg)
                    self.line(box, [tuple(p0), tuple(p1)], color, width)
                pos += step
                left -= step
                if left <= 1e-6:
                    on = not on
                    left = dash if on else gap

    def text(self, box, cx, cy, s, size, color, weight=700, outline=None):
        f = ImageFont.truetype(FONT, int(size * S))
        try:
            f.set_variation_by_axes([weight])
        except Exception:
            pass
        bx, by = box[0], box[1]
        kw = dict(stroke_width=int(1.2 * S), stroke_fill=rgb(outline) + (255,)) if outline else {}
        self.d.text(((bx + cx) * S, (by + cy) * S), s, font=f, fill=rgb(color) + (255,), anchor="mm", **kw)

    # ------------------------------------------------------------- shading (multiplier field)
    def grad(self, box, top=0.06, bottom=-0.08, sides=-0.10, power=2.2, x0=0, x1=None, y0=0, y1=None):
        """Soft light: lighter top, darker bottom, darker vertical edges (a rounded body under cloth)."""
        x1 = box[2] if x1 is None else x1
        y1 = box[3] if y1 is None else y1
        X0, Y0 = int((box[0] + x0) * S), int((box[1] + y0) * S)
        X1, Y1 = int((box[0] + x1) * S), int((box[1] + y1) * S)
        h, w = Y1 - Y0, X1 - X0
        v = np.linspace(0, 1, h, dtype=np.float32)[:, None]
        u = np.linspace(-1, 1, w, dtype=np.float32)[None, :]
        f = 1 + top + (bottom - top) * v + sides * np.abs(u) ** power
        self.mult[Y0:Y1, X0:X1] *= f

    def tone(self, box, k, x0=0, y0=0, x1=None, y1=None):
        x1 = box[2] if x1 is None else x1
        y1 = box[3] if y1 is None else y1
        self.mult[int((box[1] + y0) * S):int((box[1] + y1) * S), int((box[0] + x0) * S):int((box[0] + x1) * S)] *= 1 + k

    def soft(self, box, pts, k=-0.18, width=2.0, blur=1.6, closed=False, fill=False):
        """A soft fold / shadow (k < 0) or highlight (k > 0) along a polyline (or a filled soft shape)."""
        lay = Image.new("L", (W * S, H * S), 0)
        dd = ImageDraw.Draw(lay)
        q = self._p(box, pts)
        if fill:
            dd.polygon(q, fill=255)
        else:
            dd.line(q + ([q[0]] if closed else []), fill=255, width=max(1, int(width * S)), joint="curve")
        lay = lay.filter(ImageFilter.GaussianBlur(blur * S))
        m = np.asarray(lay, np.float32) / 255.0
        self.mult *= 1 + k * m

    def glow(self, box, cx, cy, rx, ry, k=0.08, blur=6.0):
        lay = Image.new("L", (W * S, H * S), 0)
        dd = ImageDraw.Draw(lay)
        bx, by = box[0], box[1]
        dd.ellipse([(bx + cx - rx) * S, (by + cy - ry) * S, (bx + cx + rx) * S, (by + cy + ry) * S], fill=255)
        lay = lay.filter(ImageFilter.GaussianBlur(blur * S))
        self.mult *= 1 + k * np.asarray(lay, np.float32) / 255.0

    def texture(self, box, grain=0.0, twill=0.0, x0=0, y0=0, x1=None, y1=None):
        x1 = box[2] if x1 is None else x1
        y1 = box[3] if y1 is None else y1
        sl = (slice(box[1] + y0, box[1] + y1), slice(box[0] + x0, box[0] + x1))
        self.grain[sl] = grain
        self.twill[sl] = twill

    # ------------------------------------------------------------- save
    def save(self, path, seed=1):
        a = np.asarray(self.im, np.float32)
        a[..., :3] *= self.mult[..., None]
        a = np.clip(a, 0, 255).astype(np.uint8)
        im = Image.fromarray(a, "RGBA")
        # premultiplied downscale so transparent pixels never bleed dark fringes into the cloth
        pm = np.asarray(im, np.float32)
        pm[..., :3] *= pm[..., 3:4] / 255.0
        small = np.stack([np.asarray(Image.fromarray(pm[..., c].astype(np.float32), "F").resize((W, H), Image.LANCZOS))
                          for c in range(4)], -1)
        al = np.clip(small[..., 3:4], 1e-3, 255)
        out = small.copy()
        out[..., :3] = np.where(small[..., 3:4] > 0.5, small[..., :3] * 255.0 / al, 0)
        rng = np.random.default_rng(seed)
        n = rng.normal(0, 1, (H, W)).astype(np.float32)
        n = (n + np.roll(n, 1, 0) * 0.35 + np.roll(n, 1, 1) * 0.35) / 1.25
        yy, xx = np.mgrid[0:H, 0:W]
        tw = ((xx + yy) % 3 == 0).astype(np.float32) - 0.33
        k = 1 + self.grain * n * 0.045 + self.twill * (tw * 0.07 + n * 0.03)
        out[..., :3] *= k[..., None]
        out = np.clip(out, 0, 255).astype(np.uint8)
        out[..., 3] = np.where(out[..., 3] < 8, 0, out[..., 3])
        # bleed each face's edge 3 px into the gaps around it: the compositor samples bilinearly, so empty gaps
        # would show as thin skin-coloured seams along the edges of the cloth
        inside = np.zeros((H, W), bool)
        for faces in (TORSO, RARM, LARM):
            for (x, y, w, h) in faces.values():
                inside[y:y + h, x:x + w] = True
        filled = inside.copy()
        for _ in range(3):
            for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                new = (~filled) & np.roll(filled, (dy, dx), (0, 1))
                out[new] = np.roll(out, (dy, dx), (0, 1))[new]
                filled |= new
        os.makedirs(os.path.dirname(path), exist_ok=True)
        Image.fromarray(out, "RGBA").save(path)


# ================================================================= garment building blocks

def torso_all(t, color, grain=1.0):
    for k, box in TORSO.items():
        t.fill(box, color)
        t.texture(box, grain=grain)


def torso_light(t, front_top=0.06, side=-0.06):
    """Standard light on the torso faces."""
    for k in ("front", "back"):
        t.grad(TORSO[k], top=front_top, bottom=-0.08, sides=-0.12)
    for k in ("left", "right"):
        t.grad(TORSO[k], top=front_top + side, bottom=-0.10 + side, sides=-0.10)
    t.grad(TORSO["up"], top=0.04, bottom=0.08, sides=-0.08)
    t.tone(TORSO["down"], -0.16)


def sleeves(t, color, length=128 - HAND, grain=1.0):
    """Paint both sleeves down to `length` px of the 128 px arm side (rest = bare skin)."""
    for limb in LIMBS:
        t.fill(limb["up"], color)
        t.texture(limb["up"], grain=grain)
        for k in SIDES:
            t.rect(limb[k], 0, 0, 64, length, color)
            t.texture(limb[k], grain=grain, y1=int(length))


def limb_light(t, y1=128, top=0.05, bottom=-0.10):
    for limb in LIMBS:
        for k in SIDES:
            extra = {"in": -0.10, "back": -0.05, "out": 0.02, "front": 0.0}[k]
            t.grad(limb[k], top=top + extra, bottom=bottom + extra, sides=-0.12, y1=y1)
        t.grad(limb["up"], top=0.05, bottom=0.05, sides=-0.06)
        t.tone(limb["down"], -0.18)


def band(t, faces, y0, y1, color, ribs=0.0, rib_gap=3.0, hi=True):
    """A horizontal band (cuff, waistband) across face boxes, optional vertical ribbing."""
    for box in faces:
        t.rect(box, 0, y0, box[2], y1, color)
        if ribs:
            x = 1.5
            while x < box[2]:
                t.soft(box, [(x, y0 + 0.5), (x, y1 - 0.5)], k=-ribs, width=0.7, blur=0.25)
                x += rib_gap
        if hi:
            t.soft(box, [(0, y0 + 0.6), (box[2], y0 + 0.6)], k=0.10, width=0.8, blur=0.4)
            t.soft(box, [(0, y1 - 0.4), (box[2], y1 - 0.4)], k=-0.14, width=0.9, blur=0.5)


def sleeve_folds(t, y_elbow=64, k=-0.16):
    """Diagonal wrinkles around the elbow and the armpit on every sleeve."""
    for limb in LIMBS:
        for side in ("front", "in", "back"):
            b = limb[side]
            for dy, x0, x1, kk in ((-6, 6, 40, k), (2, 22, 58, k * 0.8), (10, 10, 34, k * 0.6)):
                t.soft(b, [(x0, y_elbow + dy + 6), ((x0 + x1) / 2, y_elbow + dy - 1), (x1, y_elbow + dy + 4)],
                       k=kk, width=1.6, blur=1.2)
                t.soft(b, [(x0, y_elbow + dy + 8), ((x0 + x1) / 2, y_elbow + dy + 1.5), (x1, y_elbow + dy + 6)],
                       k=0.06, width=1.0, blur=0.8)
        t.soft(limb["in"], [(8, 4), (30, 18), (54, 8)], k=k * 0.8, width=1.5, blur=1.4)


def torso_folds(t, y=100, k=-0.14):
    """Small creases at the waist and from the armpits."""
    f = TORSO["front"]
    for x0, x1, dy in ((10, 44, 0), (84, 118, 2), (40, 88, 8)):
        t.soft(f, [(x0, y + dy + 4), ((x0 + x1) / 2, y + dy), (x1, y + dy + 4)], k=k, width=1.4, blur=1.2)
    t.soft(f, [(2, 18), (16, 34), (22, 52)], k=k * 0.9, width=1.4, blur=1.6)
    t.soft(f, [(126, 18), (112, 34), (106, 52)], k=k * 0.9, width=1.4, blur=1.6)
    b = TORSO["back"]
    t.soft(b, [(14, 30), (64, 40), (114, 30)], k=k * 0.6, width=1.6, blur=2.0)


def side_seams(t, k=-0.12):
    for box in (TORSO["left"], TORSO["right"]):
        t.soft(box, [(32, 2), (32, 126)], k=k, width=0.8, blur=0.5)


def shoulder_seams(t, y=3.0, k=-0.12):
    for limb in LIMBS:
        for s in SIDES:
            t.soft(limb[s], [(0, y), (64, y)], k=k, width=0.9, blur=0.5)


def pants_base(t, color, y1, grain=1.0, twill=0.0):
    torso_all(t, color, grain)
    for b in TORSO.values():
        t.texture(b, grain=grain, twill=twill)
    for limb in LIMBS:
        t.fill(limb["up"], color)
        t.texture(limb["up"], grain=grain, twill=twill)
        for k in SIDES:
            t.rect(limb[k], 0, 0, 64, y1, color)
            t.texture(limb[k], grain=grain, twill=twill, y1=int(y1))


def leg_light(t, y1):
    for limb in LIMBS:
        for k in SIDES:
            extra = {"in": -0.10, "back": -0.06, "out": 0.02, "front": 0.0}[k]
            t.grad(limb[k], top=0.02 + extra, bottom=-0.10 + extra, sides=-0.12, y1=y1)
        t.tone(limb["down"], -0.2)
    torso_light(t, front_top=0.0)


def leg_folds(t, y_knee=58, k=-0.13):
    for limb in LIMBS:
        for side in ("front", "back"):
            b = limb[side]
            t.soft(b, [(8, y_knee + 4), (32, y_knee - 2), (56, y_knee + 3)], k=k, width=1.5, blur=1.3)
            t.soft(b, [(14, y_knee + 12), (34, y_knee + 8), (52, y_knee + 13)], k=k * 0.7, width=1.2, blur=1.1)
        t.soft(limb["in"], [(10, 10), (34, 22), (54, 14)], k=k * 0.7, width=1.4, blur=1.4)
        t.soft(limb["front"], [(20, 2), (24, 30)], k=k * 0.5, width=1.2, blur=1.6)


def shoe_sides(limb):
    return [limb[k] for k in SIDES]


def sneakers(t, upper, sole="#f2f2f2", toe="#f2f2f2", lace="#ffffff", y0=104, accent=None, untied=False):
    """Low sneakers on both legs: upper, rubber sole band, toe cap and laces on the front."""
    for li, limb in enumerate(LIMBS):
        for k in SIDES:
            b = limb[k]
            t.rect(b, 0, y0, 64, 128, upper)
            t.texture(b, grain=0.7, y0=y0)
            t.rect(b, 0, 120, 64, 128, sole)
            t.soft(b, [(0, 120.3), (64, 120.3)], k=-0.25, width=0.8, blur=0.4)
            t.soft(b, [(0, y0 + 0.5), (64, y0 + 0.5)], k=-0.25, width=1.2, blur=0.7)
            t.grad(b, top=0.06, bottom=-0.04, sides=-0.14, y0=y0, y1=120)
            if accent and k == "out":
                t.poly(b, [(10, 117), (26, 108), (40, 106), (54, 110), (40, 112), (26, 116)], accent)
        f = limb["front"]
        t.poly(f, [(6, 128), (6, 118), (14, 113), (32, 111), (50, 113), (58, 118), (58, 128)], toe)
        t.soft(f, [(8, 117), (20, 112.5), (32, 111.5), (44, 112.5), (56, 117)], k=-0.18, width=0.9, blur=0.5)
        for j in range(3):
            yy = y0 + 2 + j * 3.2
            t.line(f, [(24, yy), (40, yy + 2.2)], lace, 1.3)
            t.line(f, [(40, yy), (24, yy + 2.2)], lace, 1.3)
        if untied and li == 0:              # one shoelace flopped out (he's always in a hurry)
            t.line(f, [(34, y0 + 9), (42, y0 + 12), (46, y0 + 17), (41, 121), (47, 126)], lace, 1.4)
            t.ellipse(f, 47.5, 126.4, 1.3, 1.3, "#bdbdbd")
        t.fill(limb["down"], sole)
        for j in range(6):
            t.line(limb["down"], [(6, 8 + j * 9), (58, 8 + j * 9)], shade(sole, -0.18), 1.0)


def dress_shoes(t, color="#121214", y0=110, sole="#1d1d1f", shine=0.35):
    for limb in LIMBS:
        for k in SIDES:
            b = limb[k]
            t.rect(b, 0, y0, 64, 128, color)
            t.rect(b, 0, 124, 64, 128, sole)
            t.soft(b, [(0, y0 + 0.4), (64, y0 + 0.4)], k=-0.3, width=1.0, blur=0.6)
            t.texture(b, grain=0.3, y0=y0)
        f = limb["front"]
        t.soft(f, [(18, y0 + 9), (32, y0 + 6), (46, y0 + 9)], k=shine * 4, width=1.6, blur=1.2)
        t.soft(limb["out"], [(10, y0 + 8), (48, y0 + 6)], k=shine * 3, width=1.4, blur=1.2)
        t.fill(limb["down"], sole)


def boots(t, color, y0, sole, lace):
    for limb in LIMBS:
        for k in SIDES:
            b = limb[k]
            t.rect(b, 0, y0, 64, 128, color)
            t.texture(b, grain=1.0, y0=y0)
            t.rect(b, 0, 122, 64, 128, sole)
            t.soft(b, [(0, y0 + 0.5), (64, y0 + 0.5)], k=-0.25, width=1.2, blur=0.6)
            t.soft(b, [(0, y0 + 4), (64, y0 + 4)], k=-0.12, width=0.8, blur=0.4)
            t.grad(b, top=0.04, bottom=-0.06, sides=-0.14, y0=y0, y1=122)
        f = limb["front"]
        t.ellipse(f, 32, 121, 22, 7, shade(color, -0.12))
        t.glow(f, 30, 116, 10, 3, k=0.18, blur=2.0)
        for j in range(4):
            yy = y0 + 3 + j * 3.5
            t.line(f, [(25, yy), (39, yy + 2.4)], lace, 1.2)
            t.line(f, [(39, yy), (25, yy + 2.4)], lace, 1.2)
        t.fill(limb["down"], sole)


def tartan(t, box, x0, y0, x1, y1, base, bands, lines):
    """Plaid: base + translucent wide bands both ways + thin lines both ways, tile 24 px."""
    t.rect(box, x0, y0, x1, y1, base)
    for (c, off, wdt, al) in bands:
        x = x0 + off
        while x < x1:
            t.rect(box, x, y0, min(x1, x + wdt), y1, c, al)
            x += 24
        y = y0 + off
        while y < y1:
            t.rect(box, x0, y, x1, min(y1, y + wdt), c, al)
            y += 24
    for (c, off, al) in lines:
        x = x0 + off
        while x < x1:
            t.rect(box, x, y0, x + 1, y1, c, al)
            x += 24
        y = y0 + off
        while y < y1:
            t.rect(box, x0, y, x1, y + 1, c, al)
            y += 24


def lace_pattern(t, box, x0, y0, x1, y1, color, alpha=255, step=9.0, r=2.2, seed=0):
    """Little lace flowers on a grid (offset rows)."""
    j = 0
    y = y0 + step / 2
    while y < y1:
        x = x0 + (step / 2 if j % 2 else step)
        while x < x1:
            for a in range(5):
                ang = 2 * np.pi * a / 5 + 0.3 * j
                t.ellipse(box, x + np.cos(ang) * r * 0.9, y + np.sin(ang) * r * 0.9, r * 0.55, r * 0.55,
                          None, color, 0.45)
            t.ellipse(box, x, y, r * 0.35, r * 0.35, color, alpha=alpha)
            x += step
        y += step * 0.86
        j += 1


def scallops(t, box, y, color, r=3.2, x0=0, x1=64, outline=None):
    x = x0 + r
    while x < x1 + r:
        t.ellipse(box, x, y, r, r, color)
        if outline:
            t.arc(box, x, y, r, r, 0, 180, outline, 0.7)
        x += 2 * r


# ================================================================= the outfits

def finn():
    teal, dark, lite = "#1aa8a2", "#0f7a76", "#5fd0c9"
    sh = Tpl()
    torso_all(sh, teal)
    sleeves(sh, teal)
    f, bk, up = TORSO["front"], TORSO["back"], TORSO["up"]
    # hood lining around the neck + the hood bulk on the back and top
    sh.ellipse(f, 64, -2, 33, 21, dark)
    sh.ellipse(f, 64, -4, 22, 13, "#0b5f5c")
    sh.soft(f, [(31, 2), (40, 14), (64, 20), (88, 14), (97, 2)], k=0.12, width=1.0, blur=0.6)
    sh.rect(up, 0, 0, 128, 40, dark)
    sh.ellipse(up, 64, 46, 30, 16, "#0b5f5c")
    sh.soft(up, [(4, 38), (64, 41), (124, 38)], k=-0.2, width=2.0, blur=1.4)
    sh.poly(bk, [(18, 0), (110, 0), (106, 26), (92, 44), (64, 50), (36, 44), (22, 26)], dark)
    sh.soft(bk, [(18, 0), (22, 26), (36, 44), (64, 50), (92, 44), (106, 26), (110, 0)], k=-0.22, width=1.6, blur=1.0)
    sh.soft(bk, [(64, 0), (64, 49)], k=-0.18, width=0.9, blur=0.5)
    sh.soft(bk, [(30, 12), (40, 34), (64, 42)], k=0.10, width=2.0, blur=2.0)
    # drawstrings
    for x, sway in ((54, -2), (74, 2)):
        sh.line(f, [(x, 14), (x + sway * 0.5, 26), (x + sway, 38)], "#f6f7f2", 1.6)
        sh.rect(f, x + sway - 1.1, 37, x + sway + 1.1, 42, "#c8ccd0")
    # alarm-clock emblem on the chest
    cx, cy, r = 64, 46, 12.5
    for ang in (-48, 48):                                   # bells + hammer
        a = np.radians(ang - 90)
        sh.ellipse(f, cx + np.cos(a) * (r + 1.5), cy + np.sin(a) * (r + 1.5), 5.4, 4.6, "#f7fbfa")
    sh.line(f, [(cx, cy - r - 2), (cx, cy - r - 5.5)], "#f7fbfa", 1.6)
    sh.ellipse(f, cx, cy - r - 6, 2.0, 1.4, "#f7fbfa")
    for ang in (-140, 140):                                 # little feet
        a = np.radians(ang - 90)
        sh.line(f, [(cx + np.cos(a) * r * 0.8, cy + np.sin(a) * r * 0.8), (cx + np.cos(a) * (r + 4), cy + np.sin(a) * (r + 4))],
                "#f7fbfa", 2.2)
    sh.ellipse(f, cx, cy, r, r, "#f7fbfa")
    sh.ellipse(f, cx, cy, r - 2.6, r - 2.6, "#e9f6f5")
    for k in range(12):                                     # hour ticks
        a = np.radians(k * 30)
        r0 = r - 4.6 if k % 3 == 0 else r - 3.8
        sh.line(f, [(cx + np.sin(a) * r0, cy - np.cos(a) * r0), (cx + np.sin(a) * (r - 3.0), cy - np.cos(a) * (r - 3.0))],
                dark, 0.9 if k % 3 else 1.3)
    sh.line(f, [(cx, cy), (cx - 4.6, cy - 3.4)], "#0b5f5c", 1.6)      # 10:10, the late-kid time
    sh.line(f, [(cx, cy), (cx + 6.2, cy - 4.4)], "#0b5f5c", 1.2)
    sh.ellipse(f, cx, cy, 1.4, 1.4, "#e5484d")
    # kangaroo pocket
    sh.poly(f, [(28, 76), (100, 76), (110, 112), (18, 112)], shade(teal, -0.04))
    sh.soft(f, [(28, 76), (100, 76)], k=-0.25, width=1.2, blur=0.6)
    sh.soft(f, [(28, 77.5), (100, 77.5)], k=0.10, width=0.8, blur=0.4)
    for side in (-1, 1):
        x_top, x_bot = (64 + side * 36, 64 + side * 46)
        sh.soft(f, [(x_top, 78), (x_top + side * 2, 92), (x_bot, 111)], k=-0.28, width=1.4, blur=0.7)
        sh.soft(f, [(x_top - side * 1.5, 79), (x_top + side * 0.5, 92), (x_bot - side * 1.5, 110)], k=0.08,
                width=0.8, blur=0.5)
    sh.dashes(f, [(30, 79.5), (98, 79.5)], shade(teal, -0.25), 2.2, 1.8, 0.6)
    # waistband + cuffs (ribbed)
    band(sh, [TORSO[k] for k in TSTRIP], 114, 128, dark, ribs=0.18)
    for limb in LIMBS:
        band(sh, [limb[k] for k in SIDES], 98, 112, dark, ribs=0.2)
    side_seams(sh)
    shoulder_seams(sh)
    torso_folds(sh, y=96)
    sleeve_folds(sh)
    torso_light(sh)
    limb_light(sh, y1=112)
    sh.glow(f, 64, 46, 22, 18, k=0.05, blur=6)

    pa = Tpl()
    denim, lite_d, stitch = "#2e4a74", "#4f6f9d", "#c98a3d"
    pants_base(pa, denim, 104, grain=0.6, twill=1.0)
    for limb in LIMBS:
        pa.glow(limb["front"], 32, 34, 22, 26, k=0.22, blur=7)          # worn fade on the thighs
        pa.glow(limb["front"], 32, 66, 16, 8, k=0.12, blur=4)
        pa.glow(limb["out"], 32, 40, 20, 26, k=0.10, blur=7)
        pa.dashes(limb["out"], [(5, 2), (5, 100)], stitch, 2.2, 1.6, 0.7)
        pa.dashes(limb["in"], [(59, 2), (59, 100)], stitch, 2.2, 1.6, 0.7)
        band(pa, [limb[k] for k in SIDES], 96, 104, shade(denim, -0.08), hi=True)      # rolled hem
        pa.dashes(limb["front"], [(2, 97.5), (62, 97.5)], stitch, 2.0, 1.6, 0.6)
    leg_folds(pa)
    leg_light(pa, 104)
    tf = TORSO["front"]                                       # jeans top: belt loops + fly (mostly under the hoodie)
    pa.rect(tf, 0, 100, 128, 108, shade(denim, -0.12))
    pa.dashes(tf, [(64, 108), (64, 128)], stitch, 2.0, 1.4, 0.6)
    sneakers(pa, "#d7323e", accent="#ffffff", untied=True)
    return sh, pa


def nia():
    navy, navy_d, gold = "#283a75", "#1c2a57", "#e7b53c"
    sh = Tpl()
    torso_all(sh, navy)
    sleeves(sh, navy, length=100)
    f, bk, up = TORSO["front"], TORSO["back"], TORSO["up"]
    # white shirt in the V, collar points, red bow
    sh.poly(f, [(36, 0), (92, 0), (64, 46)], "#f6f7fb")
    sh.soft(f, [(36, 0), (64, 46), (92, 0)], k=-0.22, width=1.6, blur=1.0)
    sh.poly(f, [(40, 0), (62, 0), (56, 14), (46, 18)], "#ffffff", outline="#c9cfdc", width=0.6)
    sh.poly(f, [(66, 0), (88, 0), (82, 18), (72, 14)], "#ffffff", outline="#c9cfdc", width=0.6)
    sh.poly(f, [(64, 9), (53, 4), (53, 15)], "#d62839")
    sh.poly(f, [(64, 9), (75, 4), (75, 15)], "#d62839")
    sh.poly(f, [(62, 11), (58, 22), (61, 23), (64, 14)], "#b81f2f")
    sh.poly(f, [(66, 11), (70, 22), (67, 23), (64, 14)], "#b81f2f")
    sh.ellipse(f, 64, 9.5, 2.6, 2.6, "#e33a4a")
    # cardigan button band along the V and down the middle
    sh.line(f, [(36, 0), (62, 44), (62, 128)], navy_d, 3.2)
    sh.line(f, [(92, 0), (66, 44), (66, 128)], navy_d, 3.2)
    for y in (56, 74, 92, 110):
        sh.ellipse(f, 64, y, 3.0, 3.0, gold)
        sh.ellipse(f, 63.2, y - 0.8, 1.0, 1.0, "#fff1c2")
    # star badge on her left chest (viewer's right)
    cx, cy = 96, 36
    pts = []
    for k in range(10):
        rr = 7.0 if k % 2 == 0 else 3.0
        a = np.radians(-90 + 36 * k)
        pts.append((cx + np.cos(a) * rr, cy + np.sin(a) * rr))
    sh.ellipse(f, cx, cy, 9, 9, "#8f1d2c")
    sh.poly(f, pts, gold, outline="#a5782a", width=0.6)
    # pocket flaps
    for x0 in (14, 82):
        sh.rect(f, x0, 90, x0 + 32, 96, shade(navy, -0.08))
        sh.soft(f, [(x0, 96), (x0 + 32, 96)], k=-0.25, width=0.8, blur=0.5)
    band(sh, [TORSO[k] for k in TSTRIP], 116, 128, navy_d, ribs=0.16)
    sh.soft(bk, [(64, 0), (64, 116)], k=-0.10, width=0.8, blur=0.5)
    sh.rect(up, 40, 46, 88, 64, "#f6f7fb")                    # shirt collar at the neck
    sh.ellipse(up, 64, 64, 18, 12, "#f6f7fb")
    # white shirt cuffs, then hands; her watch on the left wrist
    for limb in LIMBS:
        band(sh, [limb[k] for k in SIDES], 100, 107, "#f4f6fb", hi=True)
    L = LARM
    for k in SIDES:
        sh.rect(L[k], 0, 108.5, 64, 113.5, "#e2557a")
        sh.soft(L[k], [(0, 108.8), (64, 108.8)], k=0.15, width=0.6, blur=0.3)
    sh.ellipse(L["out"], 32, 111, 5.6, 5.6, "#d4a537")
    sh.ellipse(L["out"], 32, 111, 4.2, 4.2, "#ffffff")
    sh.line(L["out"], [(32, 111), (32, 108.2)], "#333333", 0.7)
    sh.line(L["out"], [(32, 111), (34.2, 111.6)], "#333333", 0.7)
    side_seams(sh)
    shoulder_seams(sh)
    torso_folds(sh, y=98)
    sleeve_folds(sh)
    torso_light(sh)
    limb_light(sh, y1=107)

    pa = Tpl()
    red, nv = "#b8283a", "#283a75"
    torso_all(pa, red)
    bands = [(nv, 2, 7, 150), ("#1b2244", 14, 3, 120)]
    lines = [("#f4f4f4", 11, 150), ("#f2c94c", 20, 130)]
    for b in TORSO.values():
        tartan(pa, b, 0, 0, b[2], b[3], red, bands, lines)
    for limb in LIMBS:
        tartan(pa, limb["up"], 0, 0, 64, 64, red, bands, lines)
        for k in SIDES:
            b = limb[k]
            tartan(pa, b, 0, 0, 64, 48, red, bands, lines)
            pa.texture(b, grain=0.6, y1=48)
            for x in (8, 24, 40, 56):                                       # pleats
                pa.soft(b, [(x, 2), (x, 48)], k=-0.22, width=0.9, blur=0.6)
                pa.soft(b, [(x + 1.6, 2), (x + 1.6, 48)], k=0.08, width=0.6, blur=0.4)
            pa.soft(b, [(0, 47.2), (64, 47.2)], k=-0.3, width=1.0, blur=0.5)
            # knee socks
            pa.rect(b, 0, 70, 64, 110, "#f7f7f5")
            pa.texture(b, grain=0.5, y0=70, y1=110)
            pa.rect(b, 0, 70, 64, 75, "#e9e9e6")
            pa.rect(b, 0, 72, 64, 73.4, nv)
            for x in range(2, 64, 3):
                pa.soft(b, [(x, 75), (x, 108)], k=-0.04, width=0.5, blur=0.3)
            pa.grad(b, top=0.0, bottom=-0.06, sides=-0.14, y0=70, y1=110)
        pa.grad(limb["front"], top=0.04, bottom=-0.06, sides=-0.1, y1=48)
    dress_shoes(pa, "#141416", y0=110, sole="#262628", shine=0.3)
    for limb in LIMBS:                                                       # Mary Jane strap
        pa.rect(limb["front"], 6, 113, 58, 115.4, "#2a2a2d")
        pa.ellipse(limb["front"], 46, 114.2, 1.6, 1.6, "#c9c9c9")
        pa.rect(limb["out"], 0, 113, 40, 115.4, "#2a2a2d")
        pa.rect(limb["in"], 24, 113, 64, 115.4, "#2a2a2d")
    torso_light(pa, front_top=0.0)
    for limb in LIMBS:
        for k in SIDES:
            pa.grad(limb[k], top=0.04, bottom=-0.08, sides=-0.12, y1=48)
    return sh, pa


def gus():
    blue, stripe = "#c4daec", "#7fa7cf"
    leather, leather_d, stitch = "#8b5a2b", "#5f3b1b", "#d9b07a"
    sh = Tpl()
    torso_all(sh, blue, 0.8)
    sleeves(sh, blue, length=60, grain=0.8)
    for b in list(TORSO.values()) + [l[k] for l in LIMBS for k in SIDES] + [l["up"] for l in LIMBS]:
        x = 3.0
        while x < b[2]:
            ylim = b[3] if b in TORSO.values() or b[3] == 64 else 60
            sh.rect(b, x, 0, x + 1.4, ylim, stripe)
            x += 7.0
    f, bk, up = TORSO["front"], TORSO["back"], TORSO["up"]
    # rolled sleeves: a thick folded cuff, then bare forearms
    for limb in LIMBS:
        for k in SIDES:
            b = limb[k]
            sh.rect(b, 0, 50, 64, 61, shade(blue, 0.04))
            x = 2.0
            while x < 64:
                sh.rect(b, x, 50, x + 1.4, 61, stripe)
                x += 7.0
            sh.soft(b, [(0, 50.6), (64, 50.6)], k=-0.2, width=1.0, blur=0.6)
            sh.soft(b, [(0, 55.5), (64, 55.5)], k=-0.12, width=0.8, blur=0.5)
            sh.soft(b, [(0, 60.4), (64, 60.4)], k=-0.28, width=1.0, blur=0.5)
            sh.soft(b, [(0, 52.5), (64, 52.5)], k=0.12, width=0.8, blur=0.5)
    # shirt collar
    sh.poly(f, [(42, 0), (62, 0), (56, 12), (46, 15)], "#dbe8f4", outline="#9ab5cf", width=0.6)
    sh.poly(f, [(66, 0), (86, 0), (82, 15), (72, 12)], "#dbe8f4", outline="#9ab5cf", width=0.6)
    sh.ellipse(f, 64, 6, 1.6, 1.6, "#ffffff")
    # leather apron: bib + body, straps over the shoulders, crossing on the back
    bib = [(30, 26), (98, 26), (100, 52), (118, 66), (118, 128), (10, 128), (10, 66), (28, 52)]
    sh.poly(f, bib, leather)
    sh.texture(f, grain=1.4, y0=26)
    sh.soft(f, bib, k=-0.3, width=1.6, blur=0.9, closed=True)
    sh.dashes(f, [(33, 29), (95, 29), (97, 51.5), (115, 64.5), (115, 127)], stitch, 2.2, 1.7, 0.7)
    sh.dashes(f, [(33, 29), (31, 51.5), (13, 64.5), (13, 127)], stitch, 2.2, 1.7, 0.7)
    for x in (32, 88):
        sh.rect(f, x, 0, x + 8, 27, leather_d)
        sh.ellipse(f, x + 4, 27, 3.2, 3.2, "#c9a24a")
        sh.ellipse(f, x + 4, 27, 1.6, 1.6, "#8a6d2c")
        sh.rect(up, x, 0, x + 8, 64, leather_d)
        sh.texture(up, grain=1.2, x0=x, x1=x + 8)
    for x0, x1 in ((32, 96), (96, 32)):
        sh.line(bk, [(x0 + 4, 0), (x1 + 4, 74)], leather_d, 8)
    for k in ("left", "right"):
        sh.rect(TORSO[k], 0, 70, 64, 76, leather_d)
    sh.rect(bk, 0, 70, 128, 76, leather_d)
    sh.poly(bk, [(64, 73), (52, 66), (52, 80)], leather_d)
    sh.poly(bk, [(64, 73), (76, 66), (76, 80)], leather_d)
    sh.line(bk, [(62, 75), (56, 96)], leather_d, 2.6)
    sh.line(bk, [(66, 75), (72, 96)], leather_d, 2.6)
    sh.ellipse(bk, 64, 73, 3.2, 3.2, shade(leather_d, -0.1))
    # pocket with tools and the big brass key
    sh.rect(f, 20, 76, 108, 104, shade(leather, -0.06))
    sh.soft(f, [(20, 76), (108, 76), (108, 104), (20, 104)], k=-0.28, width=1.2, blur=0.6, closed=True)
    sh.dashes(f, [(22, 78.5), (106, 78.5)], stitch, 2.0, 1.6, 0.6)
    for x in (50, 78):
        sh.dashes(f, [(x, 77), (x, 103)], stitch, 2.0, 1.6, 0.6)
    sh.rect(f, 31, 58, 38, 77, "#f2c230")                         # screwdriver handle + shaft
    sh.ellipse(f, 34.5, 58, 3.5, 2.2, "#f7d65c")
    sh.rect(f, 33.6, 52, 35.4, 58, "#b8bec6")
    sh.soft(f, [(32, 60), (32, 76)], k=0.25, width=0.8, blur=0.4)
    sh.rect(f, 61, 54, 66, 77, "#9aa3ad")                         # wrench
    sh.ellipse(f, 63.5, 53, 5.0, 4.6, "#9aa3ad")
    sh.rect(f, 61.8, 48.5, 65.2, 53, shade(leather, -0.06))
    sh.soft(f, [(62, 56), (62, 76)], k=0.25, width=0.8, blur=0.4)
    sh.rect(f, 88, 64, 91, 77, "#e8a33c")                         # pencil
    sh.poly(f, [(88, 64), (91, 64), (89.5, 59)], "#f0d9b0")
    sh.ellipse(f, 96, 102, 5.4, 5.4, None, "#e0b13e", 1.8)       # brass key on a ring
    sh.line(f, [(96, 107), (96, 124)], "#e0b13e", 2.6)
    sh.rect(f, 96, 116, 101, 118.5, "#e0b13e")
    sh.rect(f, 96, 120.5, 100, 123, "#e0b13e")
    sh.ellipse(f, 94.5, 101, 1.6, 1.2, "#fff0b8")
    side_seams(sh)
    shoulder_seams(sh)
    torso_folds(sh, y=100, k=-0.08)
    torso_light(sh)
    limb_light(sh, y1=61)

    pa = Tpl()
    brown = "#4a3426"
    pants_base(pa, brown, 100, grain=0.8)
    for b in [l[k] for l in LIMBS for k in SIDES]:
        x = 1.5
        while x < 64:
            pa.soft(b, [(x, 1), (x, 99)], k=-0.10, width=0.7, blur=0.3)
            x += 3.0
    for limb in LIMBS:                                               # the apron hangs over the thighs
        fr = limb["front"]
        pa.poly(fr, [(0, 0), (64, 0), (64, 40), (58, 46), (6, 46), (0, 40)], leather)
        pa.texture(fr, grain=1.4, y1=46)
        pa.soft(fr, [(0, 40), (6, 46), (58, 46), (64, 40)], k=-0.32, width=1.4, blur=0.7)
        pa.dashes(fr, [(3, 39), (8, 43), (56, 43), (61, 39)], stitch, 2.0, 1.6, 0.6)
        for side, b in (("in", limb["in"]), ("out", limb["out"])):
            if side == "out":
                pa.poly(b, [(52, 0), (64, 0), (64, 40), (60, 40)], leather)
            else:
                pa.poly(b, [(0, 0), (12, 0), (4, 40), (0, 40)], leather)
    leg_folds(pa, k=-0.10)
    leg_light(pa, 100)
    boots(pa, "#5c3a1e", 100, "#2a1d14", "#d2b48c")
    return sh, pa


def tock():
    black, pin, satin = "#1c1c24", "#3c3c4a", "#3a3a4c"
    vest, gold = "#7a1424", "#e2b53f"
    sh = Tpl()
    torso_all(sh, black, 0.5)
    sleeves(sh, black, length=106, grain=0.5)
    for b in list(TORSO.values()) + [l[k] for l in LIMBS for k in SIDES] + [l["up"] for l in LIMBS]:
        x = 3.0
        ylim = 106 if b[3] == 128 and b not in TORSO.values() else b[3]
        while x < b[2]:
            sh.rect(b, x, 0, x + 0.7, ylim, pin)
            x += 6.5
    f, bk, up = TORSO["front"], TORSO["back"], TORSO["up"]
    # vest under the open coat
    sh.poly(f, [(40, 8), (88, 8), (90, 104), (78, 112), (64, 104), (50, 112), (38, 104)], vest)
    sh.texture(f, grain=1.0, x0=38, x1=90)
    for y in (42, 58, 74, 90):
        sh.ellipse(f, 64, y, 2.4, 2.4, gold)
        sh.ellipse(f, 63.4, y - 0.6, 0.8, 0.8, "#fff0b8")
    sh.soft(f, [(64, 34), (64, 104)], k=-0.18, width=0.9, blur=0.5)
    # white shirt + wing collar + bow tie
    sh.poly(f, [(44, 0), (84, 0), (64, 34)], "#f4f4f2")
    sh.poly(f, [(46, 0), (58, 0), (60, 9), (51, 11)], "#ffffff", outline="#bdbdc4", width=0.5)
    sh.poly(f, [(70, 0), (82, 0), (77, 11), (68, 9)], "#ffffff", outline="#bdbdc4", width=0.5)
    sh.poly(f, [(64, 12), (53, 7), (53, 17)], "#0e0e12")
    sh.poly(f, [(64, 12), (75, 7), (75, 17)], "#0e0e12")
    sh.ellipse(f, 64, 12, 2.4, 2.6, "#26262e")
    sh.poly(f, [(44, 8), (64, 34), (84, 8), (88, 10), (64, 40), (40, 10)], vest)     # vest neckline
    # pocket watch chain from a button into the vest pocket, the watch peeking out
    sh.line(f, [(64, 58), (70, 63), (77, 65), (84, 62)], gold, 1.3)
    sh.ellipse(f, 86, 61, 4.2, 4.2, gold)
    sh.ellipse(f, 86, 61, 2.8, 2.8, "#f7f1dc")
    sh.rect(f, 78, 63, 94, 65, shade(vest, -0.25))
    # lapels + the coat's cut-away front edges
    for s in (-1, 1):
        lap = [(64 + s * 30, 0), (64 + s * 40, 0), (64 + s * 44, 22), (64 + s * 34, 28), (64 + s * 40, 30),
               (64 + s * 26, 62), (64 + s * 22, 58)]
        sh.poly(f, lap, satin)
        sh.soft(f, lap, k=0.20, width=0.9, blur=0.6, closed=True)
        sh.poly(f, [(64 + s * 26, 62), (64 + s * 22, 58), (64 + s * 26, 96), (64 + s * 34, 128), (64 + s * 64, 128),
                    (64 + s * 64, 0), (64 + s * 40, 0), (64 + s * 44, 22), (64 + s * 34, 28), (64 + s * 40, 30)],
                black)
        x = 3.0
        while x < 128:
            if (s < 0 and x < 40) or (s > 0 and x > 88):
                sh.rect(f, x, 0, x + 0.7, 128, pin)
            x += 6.5
        sh.soft(f, [(64 + s * 22, 58), (64 + s * 26, 96), (64 + s * 34, 128)], k=-0.35, width=1.4, blur=0.8)
        sh.ellipse(f, 64 + s * 30, 92, 2.3, 2.3, "#2a2a32")
    sh.ellipse(f, 98, 40, 4.0, 1.2, "#3a3a46")                      # a crisp breast-pocket edge
    # coat back: seams, waist buttons, the split of the tails
    sh.soft(bk, [(40, 0), (44, 100)], k=-0.18, width=0.9, blur=0.5)
    sh.soft(bk, [(88, 0), (84, 100)], k=-0.18, width=0.9, blur=0.5)
    for x in (50, 78):
        sh.ellipse(bk, x, 100, 2.6, 2.6, "#33333d")
    sh.line(bk, [(64, 100), (64, 128)], "#0b0b0f", 1.6)
    sh.rect(up, 44, 44, 84, 64, "#f4f4f2")
    # shirt cuffs with gold cufflinks, then pale hands
    for limb in LIMBS:
        band(sh, [limb[k] for k in SIDES], 106, 112, "#f4f4f2", hi=True)
        sh.ellipse(limb["out"], 32, 109, 1.6, 1.6, gold)
    side_seams(sh, k=-0.2)
    shoulder_seams(sh, k=-0.2)
    sleeve_folds(sh, k=-0.25)
    torso_light(sh, front_top=0.10)
    limb_light(sh, y1=112, top=0.10)

    pa = Tpl()
    char, pin2 = "#34343e", "#55555f"
    pants_base(pa, char, 106, grain=0.5)
    for b in [l[k] for l in LIMBS for k in SIDES] + list(TORSO.values()):
        x = 3.0
        while x < b[2]:
            pa.rect(b, x, 0, x + 0.7, min(b[3], 106), pin2)
            x += 6.5
    for limb, back_side in ((RARM, "left"), (LARM, "right")):      # coat tails hang over the backs of the legs
        bk_ = limb["back"]
        pa.poly(bk_, [(0, 0), (64, 0), (64, 64), (40, 76), (0, 70)], black)
        pa.soft(bk_, [(64, 64), (40, 76), (0, 70)], k=-0.35, width=1.4, blur=0.8)
        o = limb["out"]
        if back_side == "left":
            pa.poly(o, [(0, 0), (30, 0), (22, 62), (0, 70)], black)
            pa.soft(o, [(30, 0), (22, 62), (0, 70)], k=-0.35, width=1.2, blur=0.7)
        else:
            pa.poly(o, [(34, 0), (64, 0), (64, 70), (42, 62)], black)
            pa.soft(o, [(34, 0), (42, 62), (64, 70)], k=-0.35, width=1.2, blur=0.7)
        pa.soft(limb["front"], [(32, 2), (32, 104)], k=0.10, width=1.0, blur=0.8)       # pressed crease
    leg_folds(pa, k=-0.12)
    leg_light(pa, 106)
    dress_shoes(pa, "#0f0f12", y0=106, sole="#1b1b1e", shine=0.45)
    return sh, pa


def dash():
    green, dark = "#2c9e4f", "#1d7438"
    sh = Tpl()
    torso_all(sh, green, 1.3)
    sleeves(sh, green, length=50, grain=1.3)
    f, bk, up = TORSO["front"], TORSO["back"], TORSO["up"]
    sh.poly(f, [(40, 0), (63, 0), (58, 16), (46, 20)], dark)       # polo collar + placket
    sh.poly(f, [(65, 0), (88, 0), (82, 20), (70, 16)], dark)
    sh.soft(f, [(46, 20), (58, 16), (63, 0)], k=0.15, width=0.8, blur=0.5)
    sh.rect(f, 59, 6, 69, 38, shade(green, -0.05))
    sh.soft(f, [(59, 6), (59, 38), (69, 38), (69, 6)], k=-0.2, width=0.8, blur=0.5)
    for y in (14, 24, 33):
        sh.ellipse(f, 64, y, 1.8, 1.8, "#f4f4ef")
    def slice_logo(box, cx, cy, s):
        box_r = 11 * s
        t = sh
        t.ellipse(box, cx, cy, box_r, box_r, "#ffffff")
        t.poly(box, [(cx - 7 * s, cy - 5 * s), (cx + 7 * s, cy - 5 * s), (cx, cy + 8 * s)], "#f7c843")
        t.poly(box, [(cx - 7.6 * s, cy - 7.4 * s), (cx + 7.6 * s, cy - 7.4 * s), (cx + 7 * s, cy - 4.2 * s),
                     (cx - 7 * s, cy - 4.2 * s)], "#c7843d")
        for dx, dy in ((-3, -2), (2.6, -1.4), (0, 3)):
            t.ellipse(box, cx + dx * s, cy + dy * s, 1.6 * s, 1.6 * s, "#d43a2f")
    slice_logo(f, 94, 34, 0.9)
    sh.text(bk, 64, 44, "PIZZA", 26, "#ffffff", outline="#1d7438")
    slice_logo(bk, 64, 80, 1.3)
    sh.rect(up, 0, 0, 128, 18, dark)
    sh.soft(up, [(0, 18), (128, 18)], k=-0.2, width=1.0, blur=0.6)
    for limb in LIMBS:
        band(sh, [limb[k] for k in SIDES], 44, 50, dark, ribs=0.15)
    band(sh, [TORSO[k] for k in TSTRIP], 122, 128, shade(green, -0.06), hi=True)
    side_seams(sh)
    shoulder_seams(sh)
    torso_folds(sh, y=104)
    torso_light(sh)
    limb_light(sh, y1=50)

    pa = Tpl()
    khaki = "#c8b07a"
    pants_base(pa, khaki, 106, grain=0.6)
    for limb in LIMBS:
        pa.soft(limb["front"], [(10, 2), (24, 18)], k=-0.22, width=1.0, blur=0.6)      # slant pockets
        pa.soft(limb["front"], [(54, 2), (40, 18)], k=-0.22, width=1.0, blur=0.6)
        pa.soft(limb["front"], [(32, 2), (32, 104)], k=0.08, width=1.2, blur=1.0)
        pa.dashes(limb["out"], [(32, 2), (32, 104)], shade(khaki, -0.25), 2.0, 1.6, 0.6)
    leg_folds(pa, k=-0.15)
    leg_light(pa, 106)
    sneakers(pa, "#f4f4f1", sole="#cfcfcb", toe="#ffffff", lace="#bdbdb8", y0=106, accent="#2c9e4f")
    return sh, pa


def groom():
    black, satin = "#16161c", "#34343f"
    sh = Tpl()
    torso_all(sh, black, 0.4)
    sleeves(sh, black, length=104, grain=0.4)
    f, bk, up = TORSO["front"], TORSO["back"], TORSO["up"]
    sh.poly(f, [(40, 0), (88, 0), (64, 62)], "#f6f6f3")
    for y in (24, 36, 48):
        sh.ellipse(f, 64, y, 1.4, 1.4, "#111114")
    sh.soft(f, [(64, 16), (64, 60)], k=-0.08, width=3.0, blur=2.0)
    sh.poly(f, [(64, 11), (53, 6), (53, 16)], "#0d0d10")
    sh.poly(f, [(64, 11), (75, 6), (75, 16)], "#0d0d10")
    sh.ellipse(f, 64, 11, 2.3, 2.5, "#24242c")
    for s in (-1, 1):                                               # shawl lapels
        sh.line(f, [(64 + s * 25, 0), (64 + s * 12, 34), (64 + s * 3, 62)], satin, 7.5)
        sh.soft(f, [(64 + s * 28, 0), (64 + s * 15.5, 34), (64 + s * 6, 62)], k=0.18, width=0.9, blur=0.6)
    sh.ellipse(f, 64, 70, 2.5, 2.5, "#2a2a32")
    for x0 in (14, 84):
        sh.rect(f, x0, 92, x0 + 30, 96, shade(black, 0.12))
    cx, cy = 90, 24                                                 # red rose + leaf on his left lapel
    sh.poly(f, [(cx - 2, cy + 3), (cx - 9, cy + 9), (cx - 3, cy + 7)], "#3f8f3a")
    sh.ellipse(f, cx, cy, 5.6, 5.2, "#c81e3a")
    sh.ellipse(f, cx + 0.6, cy - 0.4, 3.6, 3.4, "#e0314d")
    sh.arc(f, cx, cy, 3.2, 3.0, 180, 420, "#9c1028", 0.8)
    sh.arc(f, cx + 0.5, cy, 1.6, 1.5, 0, 300, "#9c1028", 0.7)
    sh.soft(bk, [(64, 96), (64, 128)], k=-0.35, width=1.0, blur=0.5)
    sh.rect(up, 46, 44, 82, 64, "#f6f6f3")
    for limb in LIMBS:
        band(sh, [limb[k] for k in SIDES], 104, 110, "#f6f6f3", hi=True)
    side_seams(sh, k=-0.2)
    shoulder_seams(sh, k=-0.2)
    sleeve_folds(sh, k=-0.25)
    torso_folds(sh, y=102, k=-0.2)
    torso_light(sh, front_top=0.12)
    limb_light(sh, y1=110, top=0.12)

    pa = Tpl()
    pants_base(pa, "#18181e", 110, grain=0.4)
    for limb in LIMBS:
        pa.rect(limb["out"], 29, 0, 35, 110, "#2e2e3a")
        pa.soft(limb["out"], [(29, 0), (29, 110)], k=0.2, width=0.6, blur=0.4)
        pa.soft(limb["front"], [(32, 2), (32, 108)], k=0.12, width=1.0, blur=0.8)
    leg_folds(pa, k=-0.2)
    leg_light(pa, 110)
    dress_shoes(pa, "#0e0e11", y0=110, sole="#19191c", shine=0.5)
    return sh, pa


def bride():
    white, shadow_c, lace_c, sash = "#f8f6f2", "#e4dfd8", "#d9d2ca", "#e7c3ad"
    sh = Tpl()
    for k, box in TORSO.items():
        sh.fill(box, white)
        sh.texture(box, grain=0.6)
    f, bk, up = TORSO["front"], TORSO["back"], TORSO["up"]
    # sweetheart neckline: sheer lace above it, the satin bodice below
    neck = [(0, 16), (20, 12), (40, 13), (56, 18), (64, 24), (72, 18), (88, 13), (108, 12), (128, 16)]
    sh.clear(f, 0, 0, 128, 25)
    sh.poly(f, neck + [(128, 25), (0, 25)], white)                        # bodice up to the neckline
    for b in (TORSO["left"], TORSO["right"], bk):
        sh.clear(b, 0, 0, b[2], 14)
    sh.clear(up, 0, 0, 128, 64)
    sh.poly(f, [(0, 0), (128, 0)] + neck[::-1], white, alpha=120)        # sheer lace above it (skin shows)
    lace_pattern(sh, f, 0, 0, 128, 20, lace_c, alpha=200, step=8.0, r=2.0)
    for b in (TORSO["left"], TORSO["right"], bk, up):
        y1 = 14 if b is not up else 64
        sh.rect(b, 0, 0, b[2], y1, white, alpha=120)
        lace_pattern(sh, b, 0, 0, b[2], y1, lace_c, alpha=200, step=8.0, r=2.0)
    sh.soft(f, neck, k=-0.12, width=1.2, blur=0.8)
    sh.line(f, neck, "#efe9e1", 1.4)
    lace_pattern(sh, f, 6, 28, 122, 92, lace_c, step=10.0, r=2.4)
    for b in (TORSO["left"], TORSO["right"], bk):
        lace_pattern(sh, b, 2, 18, b[2] - 2, 92, lace_c, step=10.0, r=2.4)
    for x in (34, 94):
        sh.soft(f, [(x, 20), (x + (64 - x) * 0.15, 60), (x, 96)], k=-0.08, width=1.2, blur=1.0)
    # satin sash with a bow at the back
    band(sh, [TORSO[k] for k in TSTRIP], 94, 104, sash, hi=True)
    sh.poly(bk, [(64, 99), (46, 90), (46, 108)], shade(sash, -0.05))
    sh.poly(bk, [(64, 99), (82, 90), (82, 108)], shade(sash, -0.05))
    sh.line(bk, [(62, 101), (56, 124)], shade(sash, -0.08), 3.0)
    sh.line(bk, [(66, 101), (72, 124)], shade(sash, -0.08), 3.0)
    sh.ellipse(bk, 64, 99, 3.2, 3.6, shade(sash, -0.12))
    sh.rect(f, 0, 104, 128, 128, white)
    sh.soft(f, [(20, 106), (24, 128)], k=-0.06, width=2.0, blur=1.6)
    sh.soft(f, [(100, 106), (104, 128)], k=-0.06, width=2.0, blur=1.6)
    # sheer lace sleeves with a scalloped wrist
    for limb in LIMBS:
        sh.rect(limb["up"], 0, 0, 64, 64, white, alpha=130)
        lace_pattern(sh, limb["up"], 0, 0, 64, 64, lace_c, alpha=200, step=8.0, r=2.0)
        for k in SIDES:
            b = limb[k]
            sh.rect(b, 0, 0, 64, 104, white, alpha=125)
            lace_pattern(sh, b, 0, 0, 64, 104, lace_c, alpha=210, step=8.0, r=2.0, seed=hash(k) % 7)
            scallops(sh, b, 104, white, r=2.6, outline=lace_c)
    torso_light(sh, front_top=0.04)
    sh.tone(TORSO["down"], 0.06)
    for limb in LIMBS:
        for k in SIDES:
            sh.grad(limb[k], top=0.02, bottom=-0.05, sides=-0.08, y1=106)

    pa = Tpl()
    for b in list(TORSO.values()) + [l["up"] for l in LIMBS]:
        pa.fill(b, white)
        pa.texture(b, grain=0.5)
    for limb in LIMBS:
        for k in SIDES:
            b = limb[k]
            pa.rect(b, 0, 0, 64, 124, white)
            pa.texture(b, grain=0.5, y1=124)
            for x, kk in ((10, -0.07), (24, 0.05), (36, -0.06), (50, 0.04), (58, -0.05)):    # soft skirt folds
                pa.soft(b, [(x, 0), (x + 2, 60), (x - 1, 122)], k=kk, width=4.0, blur=3.0)
            pa.rect(b, 0, 106, 64, 118, "#f3efe9")
            lace_pattern(pa, b, 0, 106, 64, 118, lace_c, step=7.0, r=1.8)
            scallops(pa, b, 118, "#f3efe9", r=2.6, outline=lace_c)
            pa.rect(b, 0, 121, 64, 128, "#efe6d8")
            pa.soft(b, [(0, 121), (64, 121)], k=-0.12, width=0.8, blur=0.5)
            pa.grad(b, top=0.03, bottom=-0.06, sides=-0.10, y1=124)
        pa.fill(limb["down"], "#e6dccd")
    torso_light(pa, front_top=0.0)
    return sh, pa


OUTFITS = dict(finn=finn, nia=nia, gus=gus, tock=tock, dash=dash, groom=groom, bride=bride)

# character recipes: outfit, base character, skin, height, role, accessories (cached ids), recolours
CHARS = {
    "finn": dict(outfit="finn", like="ben", skin="#F5CDB0", height=1.0,
                 role="Finn, the kid who is always late (never_be_late narrator)",
                 acc=[10376960504], recolour={10376960504: dict(color="#d9692f", gamma=0.9)}),
    "nia": dict(outfit="nia", like="zoe", skin="#8D5B3E", height=1.0,
                role="Nia, best friend who is always early (never_be_late)",
                acc=[82563746282309], recolour={82563746282309: dict(color="#2b1c15", gamma=1.0)}),
    "gus": dict(outfit="gus", like="dad", skin="#E8B996", height=1.1,
                role="Grandpa Gus, the clock keeper (never_be_late)",
                acc=[15280099803, 86095903432829, 82104552249669],
                recolour={15280099803: dict(color="#e9e6e1", gamma=0.6, skin="#E8B996"),
                          86095903432829: dict(color="#f1efea", gamma=0.5)}),
    "tock": dict(outfit="tock", like="mayor", skin="#E3CDBB", height=1.25,
                 role="Mr. Tock, the mean new clock keeper (never_be_late villain)",
                 acc=[90827338006970, 129917196677493],
                 recolour={90827338006970: dict(band="#8e1426"), 129917196677493: dict(color="#141214", gamma=1.0)}),
    "tock_nohat": dict(outfit="tock", like="mayor", skin="#E3CDBB", height=1.25,
                       role="Mr. Tock without his top hat (it is on Grandpa)",
                       acc=[15280099803, 129917196677493],
                       recolour={15280099803: dict(color="#16151a", gamma=0.8, skin="#E3CDBB"),
                                 129917196677493: dict(color="#141214", gamma=1.0)}),
    "dash": dict(outfit="dash", like="pizza_guy", skin="#C68E63", height=1.1,
                 role="Dash, the pizza delivery guy (frozen on the porch)",
                 acc=[15280099803, 95848089772705],
                 recolour={15280099803: dict(color="#2e1f16", gamma=0.8, skin="#C68E63"),
                           95848089772705: dict(color="#25984c", gamma=1.0)}),
    "groom": dict(outfit="groom", like="principal", skin="#D9A27A", height=1.1,
                  role="the groom, frozen at the altar for twelve years",
                  acc=[63690008], recolour={63690008: dict(color="#3a2416", gamma=0.8)}),
    "bride": dict(outfit="bride", like="rosa", skin="#F2CFB6", height=1.05,
                  role="the bride, still waiting at the altar",
                  acc=[112754742554681], recolour={112754742554681: dict(color="#6e4428", gamma=0.7)}),
}


def draw(names=None):
    done = set()
    for n in names or CHARS:
        o = CHARS[n]["outfit"]
        if o in done:
            continue
        sh, pa = OUTFITS[o]()
        sh.save(os.path.join(OUT, o + "_shirt.png"), seed=hash(o + "s") % 1000)
        pa.save(os.path.join(OUT, o + "_pants.png"), seed=hash(o + "p") % 1000)
        done.add(o)
        print("painted", o)


# ================================================================= hair / hat recolouring

def _lum(a):
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def recolour_texture(path, color=None, gamma=1.0, skin=None, band=None):
    """Colourize a texture by its luminance (keeps the strands/shading). skin: textures that carry a skin-coloured
    background (the buzz cut) get that part re-skinned instead. band: swap the saturated (non-black) part of a
    two-tone texture (the top hat's band) to this colour."""
    im = Image.open(path).convert("RGBA")
    a = np.asarray(im, np.float32) / 255.0
    rgb_, al = a[..., :3], a[..., 3:]
    L = _lum(rgb_)
    mx, mn = rgb_.max(-1), rgb_.min(-1)
    sat = (mx - mn) / np.maximum(mx, 1e-4)
    out = rgb_.copy()
    if band is not None:
        sel = (sat > 0.35) & (mx > 0.25)
        c = np.array(rgb(band), np.float32) / 255.0
        ref = np.median(L[sel]) if sel.any() else 1.0
        s = np.clip(L / max(ref, 1e-4), 0, 2)[..., None]
        out = np.where(sel[..., None], np.clip(c * s, 0, 1), out)
    if color is not None:
        sel = np.ones(L.shape, bool)
        if skin is not None:                     # hair = dark, low-saturation stubble; the rest is the skin ground
            hair = (L < 0.22) | ((sat < 0.35) & (L < 0.5))
            sk = ~hair
            c_s = np.array(rgb(skin), np.float32) / 255.0
            ref_s = np.median(L[sk]) if sk.any() else 1.0
            s2 = np.clip(L / max(ref_s, 1e-4), 0.6, 1.3)[..., None]
            out = np.where(sk[..., None], np.clip(c_s * s2, 0, 1), out)
            sel = hair
        c = np.array(rgb(color), np.float32) / 255.0
        ref = np.median(L[sel]) if sel.any() else 1.0
        s = np.clip(L / max(ref, 1e-4), 0, 4) ** gamma
        tgt = np.clip(c[None, None, :] * s[..., None], 0, 1)
        if skin is not None:                     # soft blend at the hairline so the stubble edge stays fuzzy
            w = np.clip((0.5 - L) / 0.3, 0, 1)[..., None] * sel[..., None]
            out = out * (1 - w) + tgt * w
        else:
            out = np.where(sel[..., None], tgt, out)
    res = np.concatenate([out, al], -1)
    Image.fromarray((np.clip(res, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save(path)


def recolour(names=None):
    for n in names or CHARS:
        for aid, kw in CHARS[n].get("recolour", {}).items():
            p = os.path.join(BUILT, n, "acc_%d.png" % aid)
            if os.path.exists(p):
                recolour_texture(p, **kw)
                print("recoloured", n, aid)
            else:
                print("  ! missing", p)


# ================================================================= build + look

def build(names=None):
    names = names or list(CHARS)
    draw(names)
    py = sys.executable
    for n in names:
        c = CHARS[n]
        cmd = [py, os.path.join(ROOT, "new_character.py"), n, "--like", c["like"],
               "--shirt", os.path.join(OUT, c["outfit"] + "_shirt.png"),
               "--pants", os.path.join(OUT, c["outfit"] + "_pants.png"),
               "--bald", "--skin", c["skin"], "--height", str(c["height"]), "--role", c["role"]]
        for aid in c["acc"]:
            cmd += ["--hair", str(aid)]
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        print(r.stdout.strip().splitlines()[-1] if r.stdout.strip() else "", r.stderr.strip()[-400:])
        if r.returncode:
            sys.exit("build failed for " + n)
    recolour(names)


def views(names=None):
    """Front, three-quarter, side and back of each character (EEVEE, quick)."""
    sys.path.insert(0, os.path.join(ROOT, "bounce", "tools"))
    import thumb
    names = names or list(CHARS)
    out = os.path.join(ROOT, "bounce", "out", "thumbs", "outfit_views")
    specs = {}
    for n in names:
        for tag, yaw in (("front", 0), ("q", 40), ("side", 90), ("back", 180)):
            specs["%s_%s" % (n, tag)] = dict(avatar=n, pose="rest", yaw=yaw)
    st, order = thumb.bake(specs)
    thumb.run_blender(dict(mode="render", chars=st, joint_order=order, out=out, res=700, samples=16,
                           engine="eevee"))
    tiles = []
    for n in names:
        row = [Image.open(os.path.join(out, "%s_%s_full.png" % (n, tag))).convert("RGBA")
               for tag in ("front", "q", "side", "back")]
        tiles.append(row)
    tw, th = tiles[0][0].size
    sheet = Image.new("RGB", (tw * 4, th * len(tiles)), (205, 205, 205))
    for r, row in enumerate(tiles):
        for c, im in enumerate(row):
            sheet.paste(im, (c * tw, r * th), im)
    p = os.path.join(out, "views_%s.jpg" % "_".join(names))
    sheet.convert("RGB").save(p, quality=88)
    print("views ->", p)


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "draw"
    sel = sys.argv[2:] or None
    {"draw": draw, "build": build, "recolour": recolour, "views": views}[mode](sel)
