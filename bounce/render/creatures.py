"""Bug creatures for the cooties story (2026-11-19): chunky Roblox-style bugs built from bevelled parts.

Styles (all face +y at yaw 0, base at z = 0, kid-sized so `scale` sets the size the same way turkeys do):
  beetle      a kid turned into a beetle: green shell, big cartoon eyes      ("beetle:#ef4444" adds a cap in that colour)
  ladybug     red shell with black dots                                       ("ladybug:sash" adds the mayor's sash)
  firefly     dark body, glowing yellow tail, flapping wings (fly it with "z")
  cootie      the small cootie bug that spreads it (green, big eyes); scale 0.3-0.5 for swarms
  queen       the Cootie Queen: crowned, angry face, purple-spotted, big wings; use scale 3.5-4.5
  dog         a friendly brown dog with floppy ears and a red collar (scale 0.8)
  gatekeeper  the maze's stone giant ("gatekeeper[:reach|:wide][:red]"); use scale 3.5-4.5
  lizard      Pip, a tiny cute green lizard (scale 0.45 = hamster-sized); "lizard:glow" lit up green and gold
  dragon      Pip grown into a dragon: horns, gold spikes, slow-beating bat wings, glowing eyes; about 6.6 tall at
              scale 1 (scale 5.5 = 36 studs, taller than the Gatekeeper at 3.5); "dragon:roar" opens the jaw
  fire        a breath of flame pointing +y from its back end (scale 0.2 = a sneeze spark, 10-14 = dragon fire)

Wing pivots are empties named "bugwing_L/R"; sets.prop() keyframes their flap along the prop's path.
Used through the turkey/creature system: plan beat "turkeys": [{"id": "q", "style": "queen", "scale": 4, ...}].
"""
import math

import proplib

STYLES = ("beetle", "ladybug", "firefly", "cootie", "queen", "dog", "gatekeeper", "lizard", "dragon", "fire")


def _eyes(k, x0, y, z, r=0.32, angry=False):
    for sx in (-1, 1):
        k.sphere(r, (sx * x0, y, z), "#ffffff", scale=(1, 0.55, 1.15), rough=0.3)
        k.sphere(r * 0.48, (sx * x0 * 0.92, y + r * 0.42, z - r * 0.15), "#111111", scale=(1, 0.5, 1), rough=0.2)
        k.sphere(r * 0.14, (sx * x0 * 0.86, y + r * 0.62, z), "#ffffff", rough=0.2)           # catch-light
        if angry:
            k.box((r * 2.2, 0.18, 0.2), (sx * x0, y + 0.05, z + r * 1.25), "#111111", rot=(0, sx * 22, 0), bevel=0.05)


def _legs(k, color, n=3, half_w=1.1, ys=(0.9, 0.0, -0.9), z=0.75, thick=0.22, reach=0.9):
    for sx in (-1, 1):
        for y in ys[:n]:
            k.box((reach, thick, thick), (sx * (half_w + reach / 2 - 0.1), y, z), color, rot=(0, sx * -20, 0), bevel=0.06)
            k.box((thick, thick, z + 0.1), (sx * (half_w + reach - 0.15), y, (z + 0.1) / 2), color, bevel=0.06)


def _antennae(k, x0, y, z, color, tip, length=1.1):
    for sx in (-1, 1):
        k.box((0.1, 0.1, length), (sx * x0, y + 0.25, z + length / 2), color, rot=(-25, sx * 20, 0), bevel=0.03)
        k.sphere(0.16, (sx * (x0 + 0.2), y + 0.55, z + length * 0.95), tip)


def _wings(k, x0, y, z, L, W, color="#dff6ff", emit=0.35, tilt=20):
    """Two wing pivots (bugwing_L / bugwing_R) at the back; each holds a translucent-looking pane + a vein."""
    import bpy
    for sx, nm in ((-1, "L"), (1, "R")):
        piv = bpy.data.objects.new("bugwing_" + nm, None)
        bpy.context.scene.collection.objects.link(piv)
        piv.parent = k.root
        piv.location = (sx * x0, y, z)
        piv["side"] = sx
        w = k.sphere(1.0, (0, 0, 0), color, scale=(L / 2, W / 2, 0.05), emit=emit, rough=0.2)   # oval wing
        v = k.box((L * 0.85, 0.08, 0.07), (0, 0, 0), "#7dd3fc", bevel=0.02)                     # vein
        for o in (w, v):
            o.parent = piv
            o.location = (sx * L / 2, -W * 0.3, 0.0 if o is w else 0.05)
            o.rotation_euler = (0, 0, math.radians(sx * -tilt))


def beetle(k, cap=None, shell="#2fa84f", dots=None):
    dark = "#14532d" if not dots else "#111111"
    k.box((2.3, 3.0, 0.6), (0, -0.1, 0.75), "#1f2937", bevel=0.2)                          # belly
    k.sphere(1.45, (0, -0.25, 1.35), shell, scale=(0.95, 1.2, 0.62), rough=0.25)           # shell
    k.box((0.09, 3.2, 0.12), (0, -0.25, 2.25), dark, rot=(0, 0, 0), bevel=0.02)             # wing-case split
    if dots:
        for (x, y) in ((-0.7, 0.4), (0.7, 0.4), (-0.85, -0.7), (0.85, -0.7), (-0.4, -1.5), (0.4, -1.5), (0, 0.9)):
            k.sphere(0.28, (x, y - 0.25, 2.0 - 0.15 * abs(x)), "#111111", scale=(1, 1, 0.45), rough=0.3)
    k.box((1.5, 1.2, 1.15), (0, 1.7, 1.3), "#1f2937", bevel=0.3)                            # head
    _eyes(k, 0.42, 2.25, 1.55, r=0.3)
    k.box((0.5, 0.1, 0.12), (0, 2.32, 0.95), "#111111", bevel=0.03)                         # mouth
    _antennae(k, 0.35, 1.9, 1.85, "#111111", "#111111")
    _legs(k, "#111111", half_w=1.0, ys=(0.8, -0.1, -1.0), z=0.7)
    if cap:                                                                                 # the kid's cap
        k.box((1.3, 1.2, 0.45), (0, 1.65, 2.05), cap, bevel=0.15)
        k.box((1.2, 0.8, 0.12), (0, 2.4, 1.86), cap, bevel=0.04)


def ladybug(k, sash=False):
    beetle(k, shell="#e11d2e", dots=True)
    if sash:
        k.box((0.35, 0.12, 2.6), (0, 0.5, 1.75), "#facc15", rot=(55, 0, 90), bevel=0.04)


def firefly(k):
    k.box((1.3, 1.4, 1.1), (0, 0.4, 1.5), "#3f2a1d", bevel=0.3)                             # thorax
    k.box((1.15, 1.8, 1.0), (0, -1.1, 1.35), "#fde047", emit=3.0, bevel=0.35)               # glowing tail
    k.box((1.1, 1.0, 1.0), (0, 1.5, 1.6), "#1f2937", bevel=0.3)                             # head
    k.box((1.25, 0.5, 0.25), (0, 1.3, 2.15), "#ef4444", bevel=0.08)                         # red head shield
    _eyes(k, 0.32, 2.0, 1.65, r=0.26)
    _antennae(k, 0.25, 1.6, 2.0, "#111111", "#111111", length=1.0)
    _legs(k, "#111111", half_w=0.6, ys=(0.7, 0.2, -0.3), z=0.85, thick=0.16, reach=0.6)
    _wings(k, 0.35, 0.2, 2.1, 2.3, 1.3)


def cootie(k):
    k.sphere(1.0, (0, -0.1, 1.15), "#5fd13f", scale=(1.0, 1.2, 0.85), rough=0.4)            # round body
    for (x, y, z) in ((-0.55, -0.6, 1.7), (0.6, -0.2, 1.8), (0.0, -1.1, 1.3), (0.7, -0.9, 1.1)):
        k.sphere(0.22, (x, y, z), "#3c9a2a", scale=(1, 1, 0.5), rough=0.4)
    k.sphere(0.75, (0, 1.05, 1.4), "#7ee05a", rough=0.4)                                     # head
    _eyes(k, 0.3, 1.62, 1.55, r=0.3)
    k.box((0.45, 0.1, 0.1), (0, 1.78, 1.05), "#14532d", bevel=0.03)
    _antennae(k, 0.3, 1.05, 2.0, "#14532d", "#a3e635", length=0.9)
    _legs(k, "#14532d", half_w=0.85, ys=(0.6, -0.1, -0.8), z=0.6, thick=0.17, reach=0.7)


def queen(k):
    body, spot, dark = "#4fbf35", "#7c3aed", "#14532d"
    k.sphere(1.3, (0, -1.4, 1.5), body, scale=(1.0, 1.35, 0.8), rough=0.35)                 # abdomen
    k.box((2.1, 1.6, 1.6), (0, 0.4, 1.7), body, bevel=0.4)                                   # thorax
    for (x, y, z) in ((-0.7, -1.2, 2.3), (0.75, -1.8, 2.1), (0.1, -2.5, 1.8), (-0.9, -2.2, 1.3), (0.9, -0.7, 2.2)):
        k.sphere(0.3, (x, y, z), spot, scale=(1, 1, 0.5), rough=0.3)
    k.box((2.0, 1.7, 1.7), (0, 1.75, 2.35), "#5fd13f", bevel=0.45)                           # big head
    _eyes(k, 0.48, 2.6, 2.55, r=0.38, angry=True)
    k.box((1.0, 0.12, 0.2), (0, 2.66, 1.85), "#111111", bevel=0.04)                          # frown
    for sx in (-1, 1):                                                                       # mandibles
        k.box((0.25, 0.8, 0.25), (sx * 0.45, 2.75, 1.55), dark, rot=(0, 0, sx * 25), bevel=0.08)
    gold = "#facc15"
    k.box((1.5, 1.2, 0.3), (0, 1.75, 3.35), gold, bevel=0.08)                                # crown band
    for i, x in enumerate((-0.55, 0.0, 0.55)):
        k.cyl(0.22, 0.6, (x, 1.75 + (0.35 if i == 1 else 0.0), 3.75), gold, r2=0.02, sides=4, bevel=0.0)
        k.sphere(0.1, (x, 2.3, 3.4), ("#ef4444", "#3b82f6", "#ef4444")[i])
    _antennae(k, 0.55, 1.75, 3.3, dark, "#a3e635", length=1.3)
    _legs(k, dark, half_w=1.0, ys=(0.9, 0.0, -0.9), z=1.0, thick=0.3, reach=1.2)
    _wings(k, 0.6, -0.2, 2.6, 3.2, 1.8, color="#e9d5ff", emit=0.4, tilt=25)


def dog(k, coat="#c58a50"):
    k.box((1.3, 2.6, 1.2), (0, 0, 1.55), coat, bevel=0.3)                                  # body
    k.box((1.15, 1.1, 1.05), (0, 1.55, 2.35), coat, bevel=0.3)                             # head
    k.box((0.7, 0.7, 0.5), (0, 2.25, 2.15), "#e8c79c", bevel=0.18)                         # snout
    k.sphere(0.16, (0, 2.62, 2.3), "#111111", rough=0.3)                                   # nose
    k.box((0.4, 0.04, 0.12), (0, 2.6, 1.98), "#7f1d1d", bevel=0.03)                        # mouth
    k.box((0.3, 0.15, 0.32), (0, 2.5, 1.8), "#f472b6", bevel=0.08)                         # tongue
    for sx in (-1, 1):
        k.sphere(0.13, (sx * 0.3, 2.1, 2.6), "#111111", rough=0.2)                         # eyes
        k.sphere(0.04, (sx * 0.27, 2.21, 2.65), "#ffffff", rough=0.2)
        k.box((0.3, 0.45, 0.7), (sx * 0.62, 1.4, 2.5), "#7c4a24", rot=(0, sx * -15, 0), bevel=0.1)   # floppy ears
        for y in (0.9, -0.9):
            k.box((0.38, 0.38, 1.0), (sx * 0.4, y, 0.5), coat, bevel=0.1)                  # legs
            k.box((0.42, 0.5, 0.18), (sx * 0.4, y + 0.08, 0.09), "#e8c79c", bevel=0.06)    # paws
    k.box((0.22, 0.9, 0.22), (0, -1.6, 2.2), coat, rot=(-40, 0, 0), bevel=0.08)            # tail
    k.box((1.2, 0.2, 0.25), (0, 1.0, 2.0), "#ef4444", bevel=0.06)                          # collar


def gatekeeper(k, pose="down", red=False):
    """The maze's Gatekeeper (2026-11-20): a hunched stone giant, mossy, heavy brow, glowing eyes (cyan, or red when
    it hunts), a big nose (it sniffs) and arms so long the fists hang by its ankles. Kid-sized like the other
    creatures: about 7.3 tall at scale 1, so scale 3.5-4.5 makes it 26-33 studs (the maze walls are 36).
    pose: "down" (arms hanging), "reach" (both arms straight forward, hands open), "wide" (arms out to the sides,
    wall to wall). Build variants and swap them with show/hide to change pose or eye colour."""
    import bpy
    st, st2, moss = "#a2a6aa", "#b3b6b8", "#4f9a3f"
    eye = "#ff2a2a" if red else "#5ef2ff"
    dark = eye                                                         # cracks glow with the eyes (reads at night)
    for sx in (-1, 1):                                                                    # legs + feet
        k.box((1.2, 1.3, 2.4), (sx * 0.8, -0.1, 1.3), st, rough=0.9, bevel=0.12)
        k.box((1.5, 1.9, 0.6), (sx * 0.8, 0.15, 0.3), st2, rough=0.9, bevel=0.12)
        k.box((0.7, 0.12, 0.07), (sx * 0.8, 0.56, 1.6), dark, emit=2.5, rough=0.9, bevel=0.0)       # knee crack
    k.box((2.9, 1.5, 0.9), (0, -0.1, 2.9), st2, rough=0.9, bevel=0.15)                   # hips
    k.box((3.8, 2.1, 2.9), (0, 0.1, 4.7), st, rot=(10, 0, 0), rough=0.9, bevel=0.2)       # hunched torso
    k.box((1.6, 0.12, 0.08), (0.6, 1.2, 4.2), dark, rot=(10, 0, 20), emit=2.5, rough=0.9, bevel=0.0)    # cracks
    k.box((0.08, 0.12, 1.0), (-0.9, 1.2, 5.2), dark, rot=(10, 12, 0), emit=2.5, rough=0.9, bevel=0.0)
    for sx in (-1, 1):                                                                    # mossy shoulders
        k.box((1.5, 1.9, 0.5), (sx * 1.6, 0.0, 6.25), moss, rough=0.95, bevel=0.15)
    k.box((2.2, 2.0, 1.8), (0, 0.75, 6.8), st2, rough=0.9, bevel=0.2)                     # head
    k.box((2.4, 0.7, 0.55), (0, 1.75, 7.35), st, rough=0.9, bevel=0.12)                   # heavy brow
    for sx in (-1, 1):
        k.box((0.6, 0.12, 0.3), (sx * 0.5, 1.78, 6.95), eye, emit=9.0, rough=0.4, bevel=0.03)   # glowing eyes
    k.box((0.55, 0.7, 0.75), (0, 1.95, 6.55), st, rough=0.9, bevel=0.12)                  # big nose
    k.box((1.3, 0.12, 0.14), (0, 1.77, 6.0), "#2b2f36", rough=0.9, bevel=0.0)                  # stone mouth slit
    k.box((1.2, 1.4, 0.4), (0.2, 0.6, 7.85), moss, rough=0.95, bevel=0.12)                # moss on its head
    for sx, nm in ((-1, "L"), (1, "R")):                                                  # long arms on pivots
        piv = bpy.data.objects.new("gk_arm_" + nm, None)
        bpy.context.scene.collection.objects.link(piv)
        piv.parent = k.root
        piv.location = (sx * 2.35, 0.2, 6.0)
        parts = [k.box((1.1, 1.1, 2.8), (0, 0, -1.4), st, rough=0.9, bevel=0.12),        # upper arm
                 k.box((1.2, 1.2, 2.6), (0, 0.05, -4.0), st2, rough=0.9, bevel=0.12),     # forearm
                 k.box((1.6, 1.4, 1.3), (0, 0.1, -5.9), st, rough=0.9, bevel=0.15),       # big hand
                 k.box((0.35, 0.4, 0.8), (-0.5, 0.55, -6.7), st2, rough=0.9, bevel=0.06),  # fingers
                 k.box((0.35, 0.4, 0.8), (0.0, 0.6, -6.75), st2, rough=0.9, bevel=0.06),
                 k.box((0.35, 0.4, 0.8), (0.5, 0.55, -6.7), st2, rough=0.9, bevel=0.06),
                 k.box((0.6, 0.12, 0.07), (0.1, 0.6, -2.6), dark, emit=2.5, rough=0.9, bevel=0.0)]    # elbow crack
        for o in parts:
            loc = o.location.copy()
            o.parent = piv
            o.location = loc
        if pose == "reach":
            piv.rotation_euler = (math.radians(95), 0, math.radians(sx * 6))
        elif pose == "wide":
            piv.rotation_euler = (math.radians(-15), math.radians(sx * 95), 0)
        else:
            piv.rotation_euler = (math.radians(6), math.radians(sx * 6), 0)


# ------------------------------------------------------------------ Pip: lizard -> dragon, and fire (2026-12-15)

def _aim(p0, p1):
    """(centre, length, rot in degrees) for a part whose local z runs from p0 to p1 (Euler XYZ: X, then Y)."""
    d = [p1[i] - p0[i] for i in range(3)]
    L = math.sqrt(sum(v * v for v in d)) or 1e-6
    dx, dy, dz = (v / L for v in d)
    rot = (-math.degrees(math.asin(max(-1.0, min(1.0, dy)))), math.degrees(math.atan2(dx, dz)), 0.0)
    return tuple((p0[i] + p1[i]) / 2 for i in range(3)), L, rot


def _bone(k, p0, p1, r0, r1, color, sides=10, rough=0.5, emit=0.0, ext=0.0):
    """Cylinder / cone from p0 (radius r0) to p1 (radius r1): horns, claws, spikes, wing fingers."""
    c, L, rot = _aim(p0, p1)
    return k.cyl(r0, L + ext, c, color, rot=rot, r2=r1, sides=sides, rough=rough, emit=emit, bevel=0.0)


def _slab(k, p0, p1, w, t, color, rough=0.5, emit=0.0, bevel=0.1, ext=0.0):
    """Bevelled box running from p0 to p1 (w wide, t thick, `ext` longer so joints overlap): necks, tails."""
    c, L, rot = _aim(p0, p1)
    return k.box((w, t, L + ext), c, color, rot=rot, rough=rough, emit=emit, bevel=bevel)


def _membrane(k, pts, sx, color, thick=0.08, rough=0.6, emit=0.0):
    """A flat wing skin: polygon pts [(x, y)] in the z = 0 plane (x mirrored by sx), given a little thickness."""
    import bmesh
    bm = bmesh.new()
    vs = [bm.verts.new((sx * x, y, 0.0)) for (x, y) in pts]
    f = bm.faces.new(vs if sx > 0 else vs[::-1])
    bmesh.ops.solidify(bm, geom=[f], thickness=thick)
    return k._ob(bm, color, (0, 0, 0), (0, 0, 0), rough, emit, 0.0, False)


def _twinkle(k, loc, s, color="#fff6b0", emit=9.0):
    """A little 3-D star (three crossed sticks): reads as a sparkle from any angle."""
    for size in ((2.4 * s, 0.3 * s, 0.3 * s), (0.3 * s, 2.4 * s, 0.3 * s), (0.3 * s, 0.3 * s, 2.4 * s)):
        k.box(size, loc, color, emit=emit, bevel=0.0)


PIP = dict(body="#3cc45a", dark="#23893c", belly="#cdec6e")      # one palette, so the dragon is clearly Pip


def lizard(k, glow=False):
    """Pip, the weakest monster: a tiny cute green cartoon lizard. Long low body, a big head with huge eyes, 4 short
    legs, a long tail that curls to his left (+x), a light yellow-green belly. About 1.9 tall and 4.9 long at
    scale 1 (nose y 2.25, tail tip y -2.65): scale 0.45 is hamster-sized next to a kid.
    glow=True: the same lizard lit up bright green and gold, glowing back bumps, gold sparkles and a gold ring on
    the ground (the moment he starts to glow and grow)."""
    body, dark, belly = PIP["body"], PIP["dark"], PIP["belly"]
    eb = ed = el = 0.0
    if glow:
        body, dark, belly = "#46f065", "#fff27a", "#ffe45c"
        eb, ed, el = 1.1, 7.0, 2.5
    k.box((1.15, 1.7, 0.75), (0, 0.0, 0.8), body, emit=eb, bevel=0.3)                          # body
    k.box((0.95, 1.55, 0.3), (0, 0.05, 0.42), belly, emit=el, bevel=0.12)                       # belly
    k.box((1.3, 1.15, 0.95), (0, 1.25, 1.02), body, emit=eb, bevel=0.38)                        # big head
    k.box((1.0, 0.6, 0.55), (0, 1.95, 0.82), body, emit=eb, bevel=0.22)                         # snout
    k.box((0.9, 0.95, 0.22), (0, 1.7, 0.56), belly, emit=el, bevel=0.09)                        # chin
    for sx in (-1, 1):
        k.sphere(0.33, (sx * 0.36, 1.6, 1.5), body, emit=eb)                                    # eye bumps
        k.sphere(0.05, (sx * 0.2, 2.24, 1.0), "#14532d")                                       # nostrils
        k.sphere(0.15, (sx * 0.62, 1.55, 0.92), "#ff9eb5", scale=(0.35, 1.0, 0.75), rough=0.6)  # blush
        k.box((0.16, 0.05, 0.05), (sx * 0.3, 2.24, 0.74), "#14532d", rot=(0, -sx * 35, 0), bevel=0.0)   # smile ends
    _eyes(k, 0.36, 1.84, 1.45, r=0.36)
    k.box((0.48, 0.05, 0.05), (0, 2.25, 0.7), "#14532d", bevel=0.0)                            # smile
    for sx in (-1, 1):                                                                         # 4 short legs
        for y in (0.55, -0.5):
            k.box((0.5, 0.36, 0.32), (sx * 0.68, y, 0.55), body, emit=eb, rot=(0, sx * 30, 0), bevel=0.12)
            k.box((0.3, 0.3, 0.42), (sx * 0.88, y, 0.25), body, emit=eb, bevel=0.1)
            k.box((0.42, 0.48, 0.12), (sx * 0.92, y + 0.08, 0.06), belly, emit=el, bevel=0.05)
            for dx in (-0.13, 0.0, 0.13):
                k.sphere(0.075, (sx * 0.92 + dx, y + 0.33, 0.08), body, emit=eb)                 # toes
    tail = [(0, -0.7, 0.8), (0.0, -1.3, 0.68), (0.12, -1.85, 0.57), (0.42, -2.28, 0.5), (0.85, -2.5, 0.5),
            (1.22, -2.42, 0.6)]
    for i, w in enumerate((0.8, 0.62, 0.47, 0.34, 0.23)):
        _slab(k, tail[i], tail[i + 1], w, w * 0.78, body, emit=eb, bevel=w * 0.3, ext=w * 0.45)
    k.sphere(0.12, tail[-1], body, emit=eb)
    bumps = [((0, 1.15, 1.52), 0.11), ((0, 0.55, 1.2), 0.12), ((0, 0.1, 1.2), 0.12), ((0, -0.35, 1.19), 0.11),
             ((0, -0.75, 1.13), 0.1), ((0.02, -1.3, 0.98), 0.09), ((0.12, -1.85, 0.8), 0.08), ((0.42, -2.28, 0.68), 0.06)]
    for (p, r) in bumps:                                                                       # soft back ridge
        k.sphere(r, p, dark, scale=(1.0, 1.0, 0.7), emit=ed)
    for sx in (-1, 1):
        for (y, z) in ((0.35, 0.95), (-0.35, 0.88)):
            k.sphere(0.13, (sx * 0.55, y, z), dark, scale=(0.4, 1.0, 0.75), emit=ed)              # side spots
    if glow:
        k.torus(1.9, 0.07, (0, -0.15, 0.06), "#ffe45c", emit=7.0)                              # power-up ring
        for (x, y, z, s) in ((-1.5, 1.2, 1.7, 0.15), (1.6, 0.7, 2.1, 0.13), (-1.2, -1.3, 2.3, 0.12),
                             (1.35, -1.5, 1.3, 0.14), (0.25, 2.6, 2.3, 0.12), (-0.4, -0.2, 2.7, 0.14),
                             (1.9, 1.8, 0.9, 0.1), (-1.9, 0.1, 0.8, 0.11)):
            _twinkle(k, (x, y, z), s)


def dragon(k, roar=False):
    """Pip grown into a dragon: Pip's green and yellow-green, gold spikes from head to tail, ivory horns and claws,
    glowing gold eyes, a spade-tipped tail curling to his left (+x), bat wings on pivots bugwing_L/R that beat
    slowly (sets.prop reads the pivots' flap/flap_base/flap_amp/flap_sweep: 1.3 beats a second, 8-52 deg up,
    swept 22 deg forward so they show from the front). At scale 1: head top 6.8, horn tips 7.9, wing tips up to
    9.1; 3.9 wide at the hips, wings 12-16 across; nose at y 4.75, tail back to y -5.1 (curling out to x 4.2).
    roar=True: the jaw drops open on its hinge, showing teeth, tongue and a glowing throat. Mouth (fire origin):
    y 4.35, z 5.05 per unit of scale, straight ahead."""
    import bpy
    body, dark, belly = PIP["body"], PIP["dark"], PIP["belly"]
    gold, ivory, memb = "#f6c445", "#f4ecd0", "#2c8f47"
    for sx in (-1, 1):
        k.box((1.15, 1.75, 1.95), (sx * 1.35, -1.0, 1.9), body, bevel=0.45)                    # hind thigh
        k.box((1.0, 1.02, 1.3), (sx * 1.42, -0.72, 0.7), body, bevel=0.28)                     # shin
        k.box((1.08, 1.4, 0.38), (sx * 1.42, -0.42, 0.19), dark, bevel=0.12)                   # foot
        for dx in (-0.34, 0.0, 0.34):
            _bone(k, (sx * 1.42 + dx, 0.2, 0.17), (sx * 1.42 + dx * 1.15, 0.68, 0.06), 0.12, 0.02, ivory, sides=6)
        k.box((0.98, 1.05, 1.55), (sx * 1.22, 1.02, 1.95), body, rot=(12, 0, 0), bevel=0.3)     # upper arm
        k.box((0.86, 0.88, 1.3), (sx * 1.27, 1.3, 0.74), body, bevel=0.25)                     # forearm
        k.box((1.0, 1.08, 0.34), (sx * 1.27, 1.52, 0.17), dark, bevel=0.1)                     # front paw
        for dx in (-0.28, 0.0, 0.28):
            _bone(k, (sx * 1.25 + dx, 1.95, 0.15), (sx * 1.25 + dx * 1.15, 2.38, 0.05), 0.1, 0.015, ivory, sides=6)
    k.box((2.85, 3.6, 2.35), (0, -0.2, 2.95), body, rot=(12, 0, 0), bevel=0.6)                # chunky body
    k.box((1.9, 2.9, 0.45), (0, -0.1, 1.78), belly, rot=(12, 0, 0), bevel=0.18)               # belly
    for i, z in enumerate((2.45, 2.95, 3.45)):                                                 # chest plates
        k.box((1.75 - 0.15 * i, 0.3, 0.42), (0, 1.62 + 0.1 * i, z), belly, rot=(12, 0, 0), bevel=0.12)
    _slab(k, (0, 0.8, 3.4), (0, 1.6, 4.7), 1.65, 1.5, body, bevel=0.42, ext=0.6)               # neck
    _slab(k, (0, 1.5, 4.5), (0, 2.25, 5.6), 1.3, 1.25, body, bevel=0.38, ext=0.5)
    _slab(k, (0, 1.42, 3.05), (0, 2.18, 4.3), 0.95, 0.3, belly, bevel=0.1, ext=0.3)            # neck plates
    _slab(k, (0, 2.0, 4.2), (0, 2.68, 5.2), 0.85, 0.3, belly, bevel=0.1, ext=0.2)
    k.box((1.75, 1.7, 1.4), (0, 2.75, 5.95), body, bevel=0.42)                                # head
    k.box((1.4, 1.5, 0.75), (0, 4.0, 5.8), body, bevel=0.3)                                   # snout / upper jaw
    k.box((1.0, 1.3, 0.18), (0, 3.95, 6.2), dark, bevel=0.08)                                 # snout ridge
    k.box((1.15, 1.35, 0.06), (0, 3.95, 5.42), "#6b1a1a", bevel=0.0)                          # roof of the mouth
    k.box((0.9, 0.2, 0.4), (0, 3.2, 5.3), "#ff7a1a", emit=6.0, bevel=0.0)                     # glowing throat
    for sx in (-1, 1):
        k.sphere(0.06, (sx * 0.22, 4.7, 6.12), "#1d6b33", scale=(1.3, 0.7, 0.8))               # nostrils
        k.box((0.48, 0.36, 0.3), (sx * 0.6, 3.66, 6.42), "#ffd84a", emit=8.0, bevel=0.06)      # glowing eyes,
        k.box((0.08, 0.05, 0.27), (sx * 0.58, 3.85, 6.42), "#111111", bevel=0.0)               # above the snout
        k.box((0.7, 0.48, 0.2), (sx * 0.6, 3.66, 6.68), dark, rot=(0, -sx * 18, 0), bevel=0.06)   # brows
        _bone(k, (sx * 0.55, 2.3, 6.45), (sx * 0.78, 1.65, 7.3), 0.27, 0.18, ivory)             # horns
        _bone(k, (sx * 0.78, 1.65, 7.3), (sx * 0.9, 0.9, 7.75), 0.18, 0.03, ivory)
        _bone(k, (sx * 0.85, 2.45, 5.55), (sx * 1.4, 1.85, 5.8), 0.15, 0.02, gold, sides=4)    # cheek spikes
        _bone(k, (sx * 0.85, 2.15, 5.95), (sx * 1.3, 1.6, 6.35), 0.13, 0.02, gold, sides=4)
        for y in (4.45, 3.85):                                                                 # fangs
            _bone(k, (sx * 0.62, y, 5.5), (sx * 0.62, y, 5.12), 0.09, 0.015, ivory, sides=6)
    jaw = bpy.data.objects.new("dragon_jaw", None)                                             # lower jaw hinge
    bpy.context.scene.collection.objects.link(jaw)
    jaw.parent = k.root
    jaw.location = (0, 3.0, 5.4)
    parts = [k.box((1.25, 1.65, 0.42), (0, 0.85, -0.16), body, bevel=0.15),
             k.box((1.0, 1.4, 0.12), (0, 0.8, -0.38), belly, bevel=0.04),
             k.box((0.75, 1.1, 0.1), (0, 0.7, 0.07), "#e0475a", bevel=0.03)]                   # tongue
    for sx in (-1, 1):
        for y in (1.45, 0.95):
            parts.append(_bone(k, (sx * 0.45, y, 0.03), (sx * 0.45, y, 0.28), 0.07, 0.01, ivory, sides=6))
    for o in parts:
        o.parent = jaw
    jaw.rotation_euler = (math.radians(-34 if roar else 0), 0, 0)
    spikes = [((0, 2.45, 6.62), 0.42, 0.2), ((0, 1.62, 5.6), 0.45, 0.2), ((0, 1.22, 5.12), 0.5, 0.22),
              ((0, 0.8, 4.6), 0.55, 0.24), ((0, 0.4, 4.25), 0.6, 0.26), ((0, -0.05, 4.18), 0.72, 0.3),
              ((0, -0.65, 4.04), 0.72, 0.3), ((0, -1.25, 3.9), 0.64, 0.28), ((0, -1.8, 3.76), 0.56, 0.25)]
    tail = [(0, -1.6, 3.0), (0, -2.7, 2.45), (0.25, -3.7, 1.7), (0.9, -4.45, 1.05), (1.9, -4.75, 0.6),
            (2.9, -4.55, 0.45), (3.6, -3.9, 0.45)]
    widths = (1.55, 1.25, 0.95, 0.72, 0.52, 0.36)
    for i, w in enumerate(widths):
        _slab(k, tail[i], tail[i + 1], w, w * 0.85, body, bevel=w * 0.3, ext=w * 0.6)
        if i:
            m = tuple((tail[i][j] + tail[i + 1][j]) / 2 for j in range(3))
            spikes.append(((m[0], m[1], m[2] + w * 0.38), 0.38 * w + 0.12, 0.18 * w + 0.05))
    for (p, h, r) in spikes:                                                                   # gold back spikes
        _bone(k, p, (p[0], p[1] - h * 0.42, p[2] + h), r, 0.02, gold, sides=4)
    dx, dy = tail[-1][0] - tail[-2][0], tail[-1][1] - tail[-2][1]
    n = math.hypot(dx, dy)
    tip = (tail[-1][0] + dx / n * 0.3, tail[-1][1] + dy / n * 0.3, tail[-1][2])
    k.box((0.8, 0.8, 0.14), tip, gold, rot=(0, 0, math.degrees(math.atan2(dy, dx)) + 45), bevel=0.05)   # spade
    wing = [(x * 1.25, y * 1.25) for (x, y) in ((0, 0), (1.5, 0.45), (2.7, 0.25), (4.9, -0.5), (3.95, -1.15),
                                                (4.25, -2.05), (3.2, -2.05), (2.85, -3.0), (1.65, -2.35), (0.15, -1.75))]
    for sx, nm in ((-1, "L"), (1, "R")):                                                       # bat wings
        piv = bpy.data.objects.new("bugwing_" + nm, None)
        bpy.context.scene.collection.objects.link(piv)
        piv.parent = k.root
        piv.location = (sx * 1.1, 0.45, 4.15)
        piv["side"], piv["flap"], piv["flap_base"], piv["flap_amp"], piv["flap_sweep"] = sx, 1.3, 30.0, 22.0, 22.0
        P = lambda i, z=0.0: (sx * wing[i][0], wing[i][1], z)                                  # noqa: E731
        parts = [_membrane(k, wing, sx, memb, thick=0.1),
                 _bone(k, P(0), P(1), 0.26, 0.21, body, ext=0.2), _bone(k, P(1), P(2), 0.21, 0.16, body, ext=0.15),
                 _bone(k, P(2), P(3), 0.14, 0.05, gold), _bone(k, P(2), P(5), 0.13, 0.05, gold),
                 _bone(k, P(2), P(7), 0.12, 0.04, gold),
                 _bone(k, P(2), (sx * 3.7, 1.0, 0.1), 0.12, 0.01, ivory, sides=6),             # thumb claw
                 k.sphere(0.24, P(2), body)]
        for o in parts:
            o.parent = piv


def fire(k):
    """Fire: a breath of flame pointing +y, its back end at the origin (put that at a mouth or nose), 1.5 long at
    scale 1: white-yellow at the mouth, orange, then red at the far end, with licks and flying sparks. Scale ~0.2
    is a sneeze spark at Pip's nose; 10-14 is the dragon's fire (grow it with scale_keys). Every part flickers
    (sets.prop keys a per-frame wobble on parts with a "flicker" property), and the line-of-sight rule never
    hides it (root "noblock")."""
    import random
    rnd = random.Random(7)
    parts = []
    for (y, x, z, r, st, col, em) in ((0.1, 0.0, 0.0, 0.08, 1.8, "#fffbe6", 14.0),
                                      (0.27, 0.0, 0.0, 0.13, 1.7, "#fff3b0", 11.0),
                                      (0.47, 0.02, 0.01, 0.18, 1.6, "#ffe066", 8.0),
                                      (0.7, -0.03, 0.02, 0.23, 1.5, "#ffb52e", 5.5),
                                      (0.94, 0.04, -0.02, 0.28, 1.4, "#ff8c1a", 4.0),
                                      (1.16, -0.05, 0.04, 0.3, 1.3, "#ff6a14", 3.2),
                                      (1.36, 0.05, -0.03, 0.25, 1.2, "#f0441c", 2.8)):
        parts.append(k.sphere(r, (x, y, z), col, scale=(1.0, st, 1.0), emit=em))
    for i in range(7):                                                                         # flame licks
        a = 2 * math.pi * i / 7 + 0.4
        y0 = 0.45 + 0.12 * (i % 3)
        r0 = 0.12 + 0.13 * y0
        p0 = (r0 * 0.5 * math.cos(a), y0, r0 * 0.5 * math.sin(a))
        p1 = ((r0 + 0.22) * math.cos(a), y0 + 0.55 + 0.1 * (i % 2), (r0 + 0.22) * math.sin(a))
        parts.append(_bone(k, p0, p1, 0.09 + 0.02 * (i % 2), 0.015, ("#ffa21f", "#ff6a14", "#f0441c")[i % 3],
                           sides=6, emit=3.5))
    for i in range(9):                                                                         # flying sparks
        a = rnd.uniform(0, 2 * math.pi)
        d = rnd.uniform(0.15, 0.42)
        s = rnd.uniform(0.035, 0.065)
        parts.append(k.box((s, s, s), (d * math.cos(a), rnd.uniform(1.35, 1.75), d * math.sin(a)),
                           ("#fff3b0", "#ffd84a", "#ffb020")[i % 3], rot=(45, 45, 0), emit=10.0, bevel=0.0))
    for o in parts:
        o["flicker"] = rnd.random()
    k.root["noblock"] = True


def build(style_spec, loc=(0, 0, 0), yaw=0.0, scale=1.0):
    style, _, arg = str(style_spec).partition(":")
    k = proplib.Kit("bug_" + style)
    if style == "beetle":
        beetle(k, cap=arg or None)
    elif style == "ladybug":
        ladybug(k, sash=(arg == "sash"))
    elif style == "firefly":
        firefly(k)
    elif style == "cootie":
        cootie(k)
    elif style == "queen":
        queen(k)
    elif style == "dog":
        dog(k)
    elif style == "gatekeeper":                      # "gatekeeper", "gatekeeper:reach", "gatekeeper:wide:red"
        opts = arg.split(":") if arg else []
        gatekeeper(k, pose=next((o for o in opts if o in ("down", "reach", "wide")), "down"), red="red" in opts)
    elif style == "lizard":                          # "lizard", "lizard:glow"
        lizard(k, glow=(arg == "glow"))
    elif style == "dragon":                          # "dragon", "dragon:roar"
        dragon(k, roar=(arg == "roar"))
    elif style == "fire":
        fire(k)
    else:
        raise ValueError("unknown creature style %r" % style_spec)
    k.root.location = loc
    k.root.rotation_euler = (0, 0, math.radians(yaw))
    k.root.scale = (scale, scale, scale)
    return k.root


def is_bug(style_spec):
    return str(style_spec).partition(":")[0] in STYLES
