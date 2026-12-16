"""Simple background townsfolk (tf01, tf02, ...): plain, readable Roblox clothes in many colours, different skin and
hair, kids and grown-ups. Background extras (`life`, statues, crowds) are picked from these, so the background never
looks like the story's own cast. They are meant to be simple: nothing here needs fine detail.

    python tools/make_townsfolk.py build [names]   paint the clothes, build each one, recolour the hair
    python tools/make_townsfolk.py draw [names]    only paint the clothes -> assets/generated/outfits/tfNN_*.png
    python tools/make_townsfolk.py sheet           a picture of all of them -> bounce/out/thumbs/townsfolk.jpg

Uses the painting helpers in tools/draw_outfits.py. Add a person by adding a line to PEOPLE.
"""
import os
import subprocess
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import draw_outfits as D  # noqa: E402
from draw_outfits import (LIMBS, SIDES, TORSO, TSTRIP, Tpl, band, boots, dress_shoes, leg_folds, leg_light,  # noqa
                          limb_light, pants_base, shade, shoulder_seams, side_seams, sleeve_folds, sleeves, sneakers,
                          tartan, torso_all, torso_folds, torso_light)

ROOT = D.ROOT
OUT = D.OUT
BUILT = D.BUILT

# hair pieces that are saved on this computer (ids from the bundled cast), by look
HAIR = dict(wavy=119537025570923, twists=78195816190825, long_bangs=76933646020995, spiky=14603381296,
            afro=15069727041, long=6794704014, medium=11111488248, long_part=10154313766, pal=63690008,
            buzz=15280099803, bob=14770789212, grey_spiky=14921100234)

# name: (kid?, height, skin, base character (face), top, pants, shoes, hair, hair colour)
#   top   = (style, colour, second colour)     style: tee stripes hoodie jacket sweater blazer flannel cardigan
#                                                     overalls dress longsleeve
#   pants = (style, colour, second colour)     style: jeans trousers shorts skirt joggers long_skirt
#   shoes = (style, colour)                    style: sneakers dress boots
PEOPLE = {
    "tf01": (True, 1.0, "#F1C27D", "ben", ("tee", "#d9443a", "#ffffff"), ("jeans", "#3a5f9a", None),
             ("sneakers", "#f4f4f1"), "wavy", "#3b2416"),
    "tf02": (True, 1.0, "#8D5524", "kai", ("hoodie", "#f2b632", None), ("joggers", "#4a4a52", "#ffffff"),
             ("sneakers", "#232326"), "twists", None),
    "tf03": (True, 1.0, "#FFDBAC", "lily", ("stripes", "#7b4bc4", "#efe6ff"), ("skirt", "#2b2b3a", None),
             ("sneakers", "#d94f7a"), "long", "#a0522d"),
    "tf04": (True, 1.0, "#E0AC69", "jax", ("stripes", "#5aa63c", "#f4f4e8"), ("shorts", "#c9b37e", None),
             ("sneakers", "#e84b3c"), "spiky", "#6b4423"),
    "tf05": (True, 1.0, "#5C3A21", "milo", ("tee", "#f07f2d", "#ffd35c"), ("shorts", "#5f84b8", None),
             ("sneakers", "#f4f4f1"), "afro", None),
    "tf06": (True, 1.0, "#F5D0B5", "mia", ("hoodie", "#e86fa5", None), ("jeans", "#2f4f7f", None),
             ("sneakers", "#f4f4f1"), "long", "#e3c06f"),
    "tf07": (True, 1.0, "#C68642", "doctor", ("jacket", "#c0392b", "#f0f0f0"), ("joggers", "#202024", "#c0392b"),
             ("sneakers", "#f4f4f1"), "medium", None),
    "tf08": (True, 1.0, "#A0673C", "nora", ("dress", "#ffb347", "#ffffff"), ("skirt", "#ffb347", None),
             ("dress", "#6b3e26"), "long_part", "#1c1410"),
    "tf09": (False, 1.15, "#EAC086", "dad", ("blazer", "#2d3a6b", "#d4a017"), ("trousers", "#5a5a62", None),
             ("dress", "#141416"), "pal", "#d8b25a"),
    "tf10": (False, 1.15, "#D1A17A", "principal", ("sweater", "#8e2b3c", "#e8d9b5"), ("trousers", "#5b4636", None),
             ("boots", "#4a3020"), "buzz", "#8d8d8d"),
    "tf11": (False, 1.1, "#7A4A2A", "mom", ("cardigan", "#e07a5f", "#f4efe4"), ("long_skirt", "#3d405b", None),
             ("dress", "#2a2a2a"), "bob", "#141010"),
    "tf12": (False, 1.2, "#F0C8A0", "teacher", ("flannel", "#b8332e", "#1f1f1f"), ("jeans", "#34507d", None),
             ("boots", "#6b4a2b"), "grey_spiky", None),
    "tf13": (False, 1.1, "#E8B48A", "nora", ("jacket", "#d9a72b", "#2b2b2b"), ("jeans", "#28344f", None),
             ("sneakers", "#f2f2f2"), "long_part", None),
    "tf14": (False, 1.05, "#F3D3BD", "grandma", ("longsleeve", "#b39ddb", "#ffffff"), ("trousers", "#ece6da", None),
             ("dress", "#7a5c45"), "bob", "#cfcfcf"),
    "tf15": (False, 1.1, "#9C6644", "jax", ("hoodie", "#9aa0a6", None), ("joggers", "#1f2a44", "#e74c3c"),
             ("sneakers", "#e74c3c"), "spiky", "#1a1a1a"),
    "tf16": (False, 1.15, "#FFE0BD", "ben", ("overalls", "#f5c542", "#3f6fb5"), ("jeans", "#3f6fb5", None),
             ("boots", "#5b3a1e"), "wavy", "#b5482a"),
    "tf17": (True, 1.0, "#8D5524", "milo", ("hoodie", "#2e8b57", None), ("jeans", "#33507a", None),
             ("sneakers", "#f4f4f1"), "afro", "#3b2a20"),
    "tf18": (True, 1.0, "#F1C27D", "ben", ("tee", "#ffd23f", "#222222"), ("shorts", "#333338", None),
             ("sneakers", "#2b6cd4"), "wavy", "#151515"),
    "tf19": (True, 1.0, "#FFDBAC", "nora", ("stripes", "#e4572e", "#ffffff"), ("jeans", "#3d5f94", None),
             ("sneakers", "#f4f4f1"), "bob", "#5a3825"),
    "tf20": (True, 1.0, "#E0AC69", "jax", ("jacket", "#6a4c93", "#ffffff"), ("joggers", "#5d5d66", "#ffffff"),
             ("sneakers", "#232326"), "spiky", "#e0b04a"),
    "tf21": (True, 1.0, "#C68642", "mia", ("dress", "#ef476f", "#ffffff"), ("skirt", "#ef476f", None),
             ("dress", "#3a2a22"), "long", "#2b1b14"),
    "tf22": (True, 1.0, "#5C3A21", "kai", ("longsleeve", "#7cb518", "#ffffff"), ("trousers", "#c2a878", None),
             ("sneakers", "#f4f4f1"), "twists", "#4a2f1d"),
    "tf23": (False, 1.2, "#C68642", "dad", ("blazer", "#4a4a4a", "#b22222"), ("trousers", "#2f2f35", None),
             ("dress", "#141416"), "pal", "#1e1e1e"),
    "tf24": (False, 1.15, "#E8B48A", "doctor", ("sweater", "#264653", "#e9c46a"), ("jeans", "#34507d", None),
             ("boots", "#4a3020"), "medium", "#7a7a7a"),
    "tf25": (False, 1.1, "#FFE0BD", "nora", ("cardigan", "#f4a261", "#f6efe2"), ("long_skirt", "#6d597a", None),
             ("dress", "#3a2a22"), "long_part", "#b03a22"),
    "tf26": (False, 1.2, "#7A4A2A", "principal", ("tee", "#1d3557", "#e63946"), ("jeans", "#2c4a70", None),
             ("boots", "#5b3a1e"), "buzz", "#2b1d14"),
    "tf27": (False, 1.15, "#D1A17A", "teacher", ("flannel", "#2d6a4f", "#0b2a1f"), ("trousers", "#a68a64", None),
             ("boots", "#4a3020"), "grey_spiky", None),
    "tf28": (False, 1.1, "#F3D3BD", "mia", ("hoodie", "#d62828", None), ("joggers", "#003049", "#ffffff"),
             ("sneakers", "#f4f4f1"), "long", "#e8c07d"),
}


def _cuffs(t, y0, y1, color, ribs=0.12):
    for limb in LIMBS:
        band(t, [limb[k] for k in SIDES], y0, y1, color, ribs=ribs)


def _crew_neck(t, c):
    f, bk = TORSO["front"], TORSO["back"]
    t.arc(f, 64, -4, 17, 11, 0, 180, shade(c, -0.28), 2.2)
    t.arc(bk, 64, -6, 17, 7, 0, 180, shade(c, -0.22), 1.8)


def _finish_top(t, sleeve_len):
    side_seams(t)
    shoulder_seams(t)
    torso_folds(t, y=104)
    if sleeve_len > 80:
        sleeve_folds(t)
    torso_light(t)
    limb_light(t, y1=sleeve_len)


def top(style, c, c2):
    t = Tpl()
    f, bk = TORSO["front"], TORSO["back"]
    long_ = style in ("hoodie", "jacket", "sweater", "blazer", "flannel", "cardigan", "longsleeve")
    L = 112 if long_ else 50
    torso_all(t, c, 1.2)
    sleeves(t, c, length=L, grain=1.2)
    if style == "tee":
        if c2:                                                    # one chest stripe all the way round
            for k in TSTRIP:
                t.rect(TORSO[k], 0, 44, TORSO[k][2], 58, c2)
            for limb in LIMBS:
                for k in SIDES:
                    t.rect(limb[k], 0, 30, 64, 38, c2)
        _crew_neck(t, c)
        _cuffs(t, L - 5, L, shade(c, -0.10))
    elif style == "stripes":
        for y in range(6, 128, 20):
            for k in TSTRIP:
                t.rect(TORSO[k], 0, y, TORSO[k][2], y + 9, c2)
        for limb in LIMBS:
            for k in SIDES:
                for y in range(6, L - 6, 20):
                    t.rect(limb[k], 0, y, 64, y + 9, c2)
        _crew_neck(t, c)
        _cuffs(t, L - 5, L, shade(c, -0.15))
    elif style == "hoodie":
        dk = shade(c, -0.12)
        t.poly(bk, [(18, 0), (110, 0), (98, 30), (64, 42), (30, 30)], dk)                 # hood lying on the back
        t.soft(bk, [(18, 0), (30, 30), (64, 42), (98, 30), (110, 0)], k=-0.2, width=1.2, blur=0.8)
        t.poly(f, [(30, 78), (98, 78), (108, 118), (20, 118)], shade(c, -0.05))           # front pocket
        t.soft(f, [(20, 118), (30, 78), (98, 78), (108, 118)], k=-0.22, width=1.0, blur=0.6)
        t.arc(f, 64, -2, 20, 14, 0, 180, dk, 4.0)
        for x0, x1 in ((54, 52), (74, 76)):                                                # drawstrings
            t.line(f, [(x0, 8), (x1, 34)], "#f1f1ee", 1.5)
        _cuffs(t, L - 8, L, dk, 0.15)
        band(t, [TORSO[k] for k in TSTRIP], 120, 128, dk, ribs=0.15)
    elif style == "jacket":                                       # open zip jacket over a tee
        t.rect(f, 50, 0, 78, 128, c2)
        t.texture(f, grain=0.8, x0=50, x1=78)
        for x in (50, 78):
            t.rect(f, x - 1.5, 0, x + 1.5, 128, shade(c, -0.25))
        t.poly(f, [(40, 0), (50, 0), (50, 22)], shade(c, -0.15))
        t.poly(f, [(88, 0), (78, 0), (78, 22)], shade(c, -0.15))
        _cuffs(t, L - 7, L, shade(c, -0.2), 0.1)
        band(t, [TORSO[k] for k in TSTRIP], 121, 128, shade(c, -0.2), ribs=0.1)
    elif style == "sweater":
        for k in TSTRIP:                                          # a knit band with little diamonds
            b = TORSO[k]
            t.rect(b, 0, 34, b[2], 50, c2)
            x = 4
            while x < b[2]:
                t.poly(b, [(x, 42), (x + 4, 37), (x + 8, 42), (x + 4, 47)], c)
                x += 12
        _crew_neck(t, c)
        _cuffs(t, L - 9, L, shade(c, -0.12), 0.2)
        band(t, [TORSO[k] for k in TSTRIP], 118, 128, shade(c, -0.12), ribs=0.2)
    elif style == "blazer":
        t.poly(f, [(44, 0), (84, 0), (64, 58)], "#f5f5f2")       # shirt V
        t.poly(f, [(61, 5), (67, 5), (70, 44), (64, 54), (58, 44)], c2)                    # tie
        t.poly(f, [(60, 0), (68, 0), (67, 6), (61, 6)], shade(c2, -0.2))
        for s in (-1, 1):
            t.line(f, [(64 + s * 22, 0), (64 + s * 10, 34), (64 + s * 2, 60)], shade(c, 0.12), 3.0)
        for y in (74, 92):
            t.ellipse(f, 64, y, 1.8, 1.8, shade(c, -0.35))
        t.soft(bk, [(64, 100), (64, 128)], k=-0.3, width=1.0, blur=0.5)
        _cuffs(t, L - 6, L, "#f5f5f2", 0.0)
    elif style == "flannel":
        bands = [(c2, 4, 7, 170), (shade(c, -0.35), 14, 3, 200)]
        lines = [("#f2e8d0", 20, 110)]
        for k in TORSO:
            b = TORSO[k]
            tartan(t, b, 0, 0, b[2], b[3], c, bands, lines)
        for limb in LIMBS:
            for k in SIDES:
                tartan(t, limb[k], 0, 0, 64, L, c, bands, lines)
            tartan(t, limb["up"], 0, 0, 64, 64, c, bands, lines)
        t.rect(f, 61, 0, 67, 128, shade(c, -0.1))
        for y in (16, 40, 64, 88, 112):
            t.ellipse(f, 64, y, 1.7, 1.7, "#efe8dc")
        _cuffs(t, L - 6, L, shade(c, -0.2), 0.0)
    elif style == "cardigan":
        t.poly(f, [(48, 0), (80, 0), (64, 34)], c2)
        t.soft(f, [(48, 0), (64, 34), (80, 0)], k=-0.2, width=1.0, blur=0.6)
        t.soft(f, [(64, 34), (64, 128)], k=-0.25, width=1.0, blur=0.5)
        for y in (46, 66, 86, 106):
            t.ellipse(f, 67, y, 2.0, 2.0, shade(c, -0.3))
        _cuffs(t, L - 8, L, shade(c, -0.1), 0.18)
        band(t, [TORSO[k] for k in TSTRIP], 118, 128, shade(c, -0.1), ribs=0.18)
    elif style == "overalls":                                     # a tee with a denim bib and straps
        _crew_neck(t, c)
        t.rect(f, 30, 44, 98, 128, c2)
        t.texture(f, grain=1.0, twill=1.0, x0=30, x1=98, y0=44)
        t.rect(f, 50, 60, 78, 80, shade(c2, -0.08))
        t.soft(f, [(50, 60), (78, 60), (78, 80), (50, 80), (50, 60)], k=-0.2, width=0.9, blur=0.5)
        for s in (-1, 1):
            t.line(f, [(64 + s * 30, 46), (64 + s * 34, 0)], c2, 9.0)
            t.ellipse(f, 64 + s * 30, 47, 3.0, 3.0, "#d8b04a")
        t.line(bk, [(30, 0), (82, 72)], c2, 9.0)
        t.line(bk, [(98, 0), (46, 72)], c2, 9.0)
        t.rect(bk, 26, 72, 102, 128, c2)
        for k in ("left", "right"):
            t.rect(TORSO[k], 0, 72, 64, 128, c2)
        _cuffs(t, L - 5, L, shade(c, -0.1))
    elif style == "dress":
        for k in TSTRIP:
            b = TORSO[k]
            t.rect(b, 0, 64, b[2], 72, c2)
            t.grad(b, top=0.0, bottom=-0.12, sides=-0.18, y0=72)
        _crew_neck(t, c)
        _cuffs(t, L - 5, L, c2, 0.0)
    elif style == "longsleeve":
        _crew_neck(t, c)
        t.rect(f, 82, 22, 102, 42, shade(c, -0.06))              # chest pocket
        t.soft(f, [(82, 22), (82, 42), (102, 42), (102, 22)], k=-0.22, width=0.9, blur=0.5)
        _cuffs(t, L - 7, L, shade(c, -0.12), 0.15)
    else:
        raise ValueError("unknown top style " + style)
    _finish_top(t, L)
    return t


def bottom(style, c, c2, shoes):
    t = Tpl()
    shoe, sc = shoes
    y_shoe = {"sneakers": 106, "dress": 110, "boots": 98}[shoe]
    if style in ("jeans", "trousers", "joggers"):
        pants_base(t, c, y_shoe, grain=0.8, twill=1.0 if style == "jeans" else 0.0)
        for limb in LIMBS:
            if style == "jeans":
                t.soft(limb["front"], [(8, 2), (22, 16)], k=-0.25, width=1.0, blur=0.6)
                t.dashes(limb["out"], [(32, 2), (32, y_shoe - 2)], shade(c, 0.35), 2.0, 1.6, 0.6)
            elif style == "trousers":
                t.soft(limb["front"], [(32, 2), (32, y_shoe - 2)], k=0.12, width=1.1, blur=0.8)
            else:
                band(t, [limb[k] for k in SIDES], y_shoe - 8, y_shoe, shade(c, -0.12), ribs=0.15)
                if c2:
                    t.rect(limb["out"], 28, 0, 36, y_shoe - 8, c2)
        leg_folds(t)
        leg_light(t, y_shoe)
    elif style == "shorts":
        pants_base(t, c, 46, grain=0.8, twill=0.6)
        for limb in LIMBS:
            band(t, [limb[k] for k in SIDES], 40, 46, shade(c, -0.12), hi=True)
            band(t, [limb[k] for k in SIDES], y_shoe - 10, y_shoe, "#f4f4f2", ribs=0.1)       # socks
        leg_light(t, 46)
    elif style in ("skirt", "long_skirt"):
        y1 = 40 if style == "skirt" else y_shoe - 4
        pants_base(t, c, y1, grain=0.6)
        for limb in LIMBS:
            for k in SIDES:
                t.grad(limb[k], top=0.04, bottom=-0.16, sides=-0.10, y1=y1)
            if style == "skirt":
                band(t, [limb[k] for k in SIDES], y_shoe - 22, y_shoe, "#f4f4f2", ribs=0.08)  # knee socks
        torso_light(t, front_top=0.0)
    else:
        raise ValueError("unknown pants style " + style)
    if shoe == "sneakers":
        sneakers(t, sc, sole="#e9e9e6", toe="#f6f6f4" if sc != "#f4f4f1" else "#ffffff",
                 lace="#ffffff" if sc not in ("#f4f4f1", "#f2f2f2") else "#c9c9c5", y0=y_shoe)
    elif shoe == "dress":
        dress_shoes(t, sc, y0=y_shoe, sole=shade(sc, -0.3), shine=0.35)
    else:
        boots(t, sc, y_shoe, shade(sc, -0.4), shade(sc, 0.35))
    return t


def draw(names=None):
    for n in names or PEOPLE:
        kid, h, skin, like, tp, pa, shoes, hair, hc = PEOPLE[n]
        top(*tp).save(os.path.join(OUT, n + "_shirt.png"), seed=sum(map(ord, n + "s")))
        bottom(pa[0], pa[1], pa[2], shoes).save(os.path.join(OUT, n + "_pants.png"), seed=sum(map(ord, n + "p")))
        print("painted", n)


def build(names=None):
    names = names or list(PEOPLE)
    draw(names)
    for n in names:
        kid, h, skin, like, tp, pa, shoes, hair, hc = PEOPLE[n]
        role = "townsfolk %s (background extra)" % ("kid" if kid else "grown-up")
        cmd = [sys.executable, os.path.join(ROOT, "new_character.py"), n, "--like", like,
               "--shirt", os.path.join(OUT, n + "_shirt.png"), "--pants", os.path.join(OUT, n + "_pants.png"),
               "--bald", "--skin", skin, "--height", str(h), "--role", role, "--hair", str(HAIR[hair])]
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        if r.returncode:
            print(r.stdout[-600:], r.stderr[-600:])
            sys.exit("build failed for " + n)
        print("built", n)
        if hc:
            p = os.path.join(BUILT, n, "acc_%d.png" % HAIR[hair])
            if os.path.exists(p):
                kw = dict(color=hc, gamma=0.8)
                if hair == "buzz":
                    kw["skin"] = skin
                D.recolour_texture(p, **kw)
            else:
                print("  ! no hair texture", p)


def sheet(names=None):
    """All townsfolk, front and three-quarter view, in one picture."""
    sys.path.insert(0, os.path.join(ROOT, "bounce", "tools"))
    import thumb
    names = names or list(PEOPLE)
    out = os.path.join(ROOT, "bounce", "out", "thumbs", "townsfolk")
    specs = {}
    for n in names:
        specs["%s_front" % n] = dict(avatar=n, pose="rest", yaw=0)
        specs["%s_q" % n] = dict(avatar=n, pose="rest", yaw=140)
    st, order = thumb.bake(specs)
    thumb.run_blender(dict(mode="render", chars=st, joint_order=order, out=out, res=420, samples=12, engine="eevee"))
    ims = [[Image.open(os.path.join(out, "%s_%s_full.png" % (n, v))).convert("RGBA") for v in ("front", "q")]
           for n in names]
    tw, th = ims[0][0].size
    cols = 8
    rows = (len(names) + cols - 1) // cols
    sh = Image.new("RGB", (tw * cols, th * 2 * rows), (205, 205, 205))
    for i, (a, b) in enumerate(ims):
        x, y = (i % cols) * tw, (i // cols) * th * 2
        sh.paste(a, (x, y), a)
        sh.paste(b, (x, y + th), b)
    p = os.path.join(ROOT, "bounce", "out", "thumbs", "townsfolk.jpg")
    sh.save(p, quality=86)
    print("sheet ->", p)


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "build"
    sel = sys.argv[2:] or None
    {"draw": draw, "build": build, "sheet": sheet}[mode](sel)
