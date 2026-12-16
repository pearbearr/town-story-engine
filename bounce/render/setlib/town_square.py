"""town_square: the town square at noon with the Boogie Monster's hole (saved set; metadata in town_square.json).

Actors dance on the plaza around the origin. The monster's hole is behind them: HOLE = (0, -20), radius 7.5, a real
opening in the ground with a 24-stud pit that glows purple at the bottom (he leaps out of it and falls back in;
setinfo "pits" tells the renderer not to add a second hole around him). A DJ booth with big speakers stands on
screen-right behind the actors, lampposts with string lights ring the plaza (LAMPS; the disco-ball principal hangs
from the first one), colourful shops all around, and a clock tower at noon behind the hole.
"""
import math

import bmesh
import bpy

import proplib
import sets as S
import sets_school as K
from sets import Batch, mat, emit_mat, _noise_mat

HOLE = (0.0, -20.0, 7.5)
LAMPS = [(-17.0, -8.0, 0), (17.0, 4.0, 180), (-17.0, 10.0, 0), (6.0, 14.0, 180), (-6.0, -30.0, 0), (22.0, -26.0, 180)]
SHOP_COLS = ("#f9a8d4", "#93c5fd", "#fde68a", "#86efac", "#c4b5fd", "#fdba74", "#99f6e4", "#fca5a5")


def _link(me, name, material):
    me.materials.append(material)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def _ground(material):
    """The plaza: a huge disc with the hole cut out of it (rings, so the stone texture has room to vary)."""
    hx, hy, r = HOLE
    bm = bmesh.new()
    n = 96
    radii = (r, r + 2.0, 16.0, 40.0, 120.0, 900.0)
    rings = []
    for R in radii:
        rings.append([bm.verts.new((hx + R * math.cos(2 * math.pi * k / n), hy + R * math.sin(2 * math.pi * k / n), 0.0))
                      for k in range(n)])
    for a, b in zip(rings, rings[1:]):
        for k in range(n):
            bm.faces.new((a[k], b[k], b[(k + 1) % n], a[(k + 1) % n]))
    bm.normal_update()
    me = bpy.data.meshes.new("ts_ground")
    bm.to_mesh(me)
    bm.free()
    if me.polygons[0].normal.z < 0:
        for p in me.polygons:
            p.flip()
    return _link(me, "ts_ground", material)


def _pit(wall, deep, glow):
    """The pit: an open cylinder (normals inward) in two bands, and a glowing floor."""
    hx, hy, r = HOLE
    for (z0, z1, m) in ((0.0, -4.0, wall), (-4.0, -24.0, deep)):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=False, cap_tris=False, segments=64, radius1=r, radius2=r, depth=z0 - z1)
        bmesh.ops.translate(bm, vec=(hx, hy, (z0 + z1) / 2), verts=bm.verts)
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
        me = bpy.data.meshes.new("ts_pit")
        bm.to_mesh(me)
        bm.free()
        _link(me, "ts_pit", m)
    B = Batch("ts_pit_floor")
    B.cone((hx, hy, -24.0), r, r, 0.2, glow, sides=40)
    B.build(shadows=False)
    glow_light = S.point((hx, hy, -9.0), "#c084fc", 4000.0, 2.0)
    glow_light.data.use_shadow = False                # it's underground: its shadows are never seen (and cost a lot)


def _rim(B, rng, stone1, stone2, crack):
    hx, hy, r = HOLE
    n = 30
    for k in range(n):                                   # a ring of chunky stones around the opening
        a = 2 * math.pi * (k + 0.5) / n
        rr = r + 0.65
        B.box((hx + rr * math.cos(a), hy + rr * math.sin(a), 0.22 + rng.uniform(0, 0.12)),
              (1.25, 1.45, 0.45 + rng.uniform(0, 0.25)), stone1 if k % 2 else stone2, yaw=math.degrees(a) + 90)
    for k in range(11):                                  # cracks running out into the plaza
        a = rng.uniform(0, 2 * math.pi)
        L = rng.uniform(2.5, 6.0)
        rr = r + 1.4 + L / 2
        B.box((hx + rr * math.cos(a), hy + rr * math.sin(a), 0.03), (L, 0.16, 0.04), crack, yaw=math.degrees(a))
    for k in range(40):                                  # a ring of darker cobbles
        a = 2 * math.pi * k / 40
        rr = r + 2.6
        B.box((hx + rr * math.cos(a), hy + rr * math.sin(a), 0.02), (1.5, 0.9, 0.04), stone2, yaw=math.degrees(a) + 90)


def _shop(B, x, y, yaw, w, h, body, name, rng, awning):
    """A shop front facing local +y: walls, a big lit window, door, striped awning and a sign."""
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    def at(lx, ly, lz):
        return (x + lx * c - ly * s, y + lx * s + ly * c, lz)
    d = 10.0
    B.box(at(0, -d / 2, h / 2), (w, d, h), body, yaw=yaw)
    trim = mat("ts_trim", "#fffaf0", 0.6)
    B.box(at(0, 0.1, h - 0.4), (w + 0.4, 0.5, 0.8), trim, yaw=yaw)
    glass = emit_mat("ts_window", "#ffe8b0", 0.9)
    B.box(at(-w * 0.18, 0.12, 3.4), (w * 0.42, 0.2, 3.6), glass, yaw=yaw)
    B.box(at(-w * 0.18, 0.18, 3.4), (w * 0.42 + 0.4, 0.12, 0.3), trim, yaw=yaw)
    B.box(at(w * 0.27, 0.12, 2.2), (2.4, 0.25, 4.4), mat("ts_door", "#7a4a2c", 0.6), yaw=yaw)
    for k in range(6):                                   # striped awning
        col = awning if k % 2 else trim
        B.box(at(-w * 0.18 - w * 0.21 + (k + 0.5) * w * 0.07, 1.0, 6.0), (w * 0.07, 2.0, 0.25), col, yaw=yaw)
    for row in range(int((h - 9) // 3.5)):              # upstairs windows
        for col in (-0.3, 0.0, 0.3):
            B.box(at(col * w, 0.1, 9.0 + row * 3.6), (1.8, 0.2, 2.2), mat("ts_win2", "#cfe8ff", 0.2), yaw=yaw)
    K.text(name, at(0, 0.45, h - 0.4), 1.25, "#3b0764", rot=(math.radians(90), 0, math.radians(yaw + 180)))


def _lamp(B, x, y, face, pole, lantern):
    """Lamppost: pole, an arm reaching toward +x (face 0) or -x (face 180), a lantern hanging from it."""
    sx = 1 if face == 0 else -1
    B.cone((x, y, 0.0), 0.45, 0.4, 0.5, pole, 10)
    B.box((x, y, 4.6), (0.3, 0.3, 9.2), pole)
    B.box((x + sx * 0.9, y, 9.1), (2.0, 0.22, 0.22), pole)
    B.box((x + sx * 1.8, y, 8.5), (0.7, 0.7, 0.9), lantern)
    return (x + sx * 1.8, y)


def build(rng, lk):
    stone = K.checker_mat("ts_plaza", "#e9dcc4", "#dccdb2", 4.0, rough=0.8)
    _ground(stone)
    wall = _noise_mat("ts_pit_wall", "#5b5168", "#4a4256", scale=6.0, rough=0.9, bump=0.2)
    deep = _noise_mat("ts_pit_deep", "#2a2235", "#1e1828", scale=5.0, rough=0.95, bump=0.15)
    glow = emit_mat("ts_pit_glow", "#a855f7", 3.0)
    _pit(wall, deep, glow)
    G = Batch("ts_ground_detail")
    stone1, stone2 = mat("ts_rim1", "#8b8597", 0.85), mat("ts_rim2", "#77708a", 0.85)
    _rim(G, rng, stone1, stone2, mat("ts_crack", "#3a3344", 0.9))
    G.box((0.0, 6.0, 0.015), (30.0, 18.0, 0.03), mat("ts_inlay", "#d8c4a4", 0.8))       # the dance floor inlay
    for k in range(-7, 8):
        G.box((k * 2.0, 6.0, 0.035), (0.12, 18.0, 0.03), mat("ts_inlay_line", "#c9b391", 0.8))
    G.build()
    # shops: back row behind the hole, both sides, and the far side (reverse shots)
    B = Batch("ts_shops")
    names = ["BAKERY", "RECORDS", "CAFE", "FLOWERS", "TOYS", "PIZZA", "BOOKS", "GROCERY", "ICE CREAM", "BARBER"]
    k = 0
    for i, x in enumerate((-56.0, -38.0, 38.0, 56.0)):
        _shop(B, x, -40.0, 0, 16.5, 15 + 4 * (i % 2), mat("ts_shop%d" % k, SHOP_COLS[k % 8], 0.8), names[k % 10], rng,
              mat("ts_awn%d" % k, rng.choice(("#ef4444", "#3b82f6", "#22c55e", "#a855f7")), 0.7))
        k += 1
    for side, yaw in ((-1, -90), (1, 90)):
        for y in (-26.0, -8.0, 10.0, 28.0):
            _shop(B, side * 44.0, y, yaw, 16.5, 14 + 5 * ((k + 1) % 2), mat("ts_shop%d" % k, SHOP_COLS[k % 8], 0.8),
                  names[k % 10], rng, mat("ts_awn%d" % k, rng.choice(("#ef4444", "#3b82f6", "#22c55e", "#a855f7")), 0.7))
            k += 1
    for x in (-40.0, -20.0, 0.0, 20.0, 40.0):
        _shop(B, x, 52.0, 180, 18.5, 16 + 4 * (int(x) // 20 % 2), mat("ts_shop%d" % k, SHOP_COLS[k % 8], 0.8),
              names[k % 10], rng, mat("ts_awn%d" % k, "#f59e0b", 0.7))
        k += 1
    # town hall with the clock tower behind the hole (it's noon: both hands straight up)
    hall = mat("ts_hall", "#e7e5e4", 0.8)
    roof = mat("ts_roof", "#7c2d12", 0.75)
    B.box((0.0, -50.0, 9.0), (26.0, 12.0, 18.0), hall)
    for x in (-9.0, -3.0, 3.0, 9.0):
        B.box((x, -43.7, 6.0), (1.6, 0.6, 12.0), mat("ts_column", "#fafaf9", 0.6))
    B.box((0.0, -52.0, 30.0), (9.0, 9.0, 24.0), hall)
    for kk in range(3):
        B.box((0.0, -52.0, 42.6 + kk * 1.6), (10.0 - kk * 3.0, 10.0 - kk * 3.0, 1.6), roof)
    B.box((0.0, -47.45, 33.0), (7.2, 0.2, 7.2), mat("ts_clock_rim", "#a16207", 0.5))
    B.box((0.0, -47.35, 33.0), (6.4, 0.2, 6.4), mat("ts_clock", "#fffdf5", 0.4))
    for kk in range(12):                                 # hour marks
        a = 2 * math.pi * kk / 12
        B.box((2.6 * math.sin(a), -47.25, 33.0 + 2.6 * math.cos(a)), (0.35, 0.1, 0.35), mat("ts_hand", "#1f1f1f", 0.5))
    B.box((0.0, -47.2, 34.3), (0.35, 0.1, 2.6), mat("ts_hand", "#1f1f1f", 0.5))     # noon: both hands up
    B.box((0.0, -47.15, 33.8), (0.45, 0.1, 1.6), mat("ts_hand", "#1f1f1f", 0.5))
    B.build()
    K.text("TOWN HALL", (0.0, -43.6, 16.0), 1.6, "#3b0764")
    # DJ booth with speakers (screen-right, behind the dancers)
    D = Batch("ts_dj")
    D.box((17.0, -11.0, 0.06), (12.0, 7.0, 0.12), mat("ts_rug", "#312e81", 0.9))
    D.box((17.0, -10.6, 1.0), (5.0, 1.8, 2.0), mat("ts_booth", "#111827", 0.5))
    D.box((17.0, -9.66, 1.0), (4.8, 0.08, 1.2), emit_mat("ts_booth_light", "#a855f7", 1.1))
    for dx in (-1.2, 1.2):
        D.cone((17.0 + dx, -10.8, 2.0), 0.75, 0.75, 0.1, mat("ts_deck", "#1f2937", 0.4), sides=24)
        D.cone((17.0 + dx, -10.8, 2.1), 0.65, 0.65, 0.06, mat("ts_vinyl", "#0b0b0f", 0.3), sides=24)
    D.box((17.0, -13.5, 7.5), (13.0, 0.4, 0.4), mat("ts_truss", "#9ca3af", 0.4))
    for dx in (-6.3, 6.3):
        D.box((17.0 + dx, -13.5, 3.75), (0.4, 0.4, 7.5), mat("ts_truss", "#9ca3af", 0.4))
    D.box((17.0, -13.4, 6.3), (9.0, 0.15, 1.8), mat("ts_banner", "#facc15", 0.6))
    D.build()
    K.text("FRIDAY DANCE", (17.0, -13.25, 6.3), 1.0, "#7c3aed")
    for x in (10.5, 23.5):
        r = proplib.build("speaker")
        r.location = (x, -10.5, 0.0)
        r.rotation_euler = (0, 0, math.radians(-10 if x < 17 else 10))
        r.scale = (1.3, 1.3, 1.3)
        S.occluder([r])
    # lampposts with string lights between them
    pole, lantern = mat("ts_pole", "#1f2937", 0.4), emit_mat("ts_lantern", "#fff1c1", 1.6)
    for i, (x, y, f) in enumerate(LAMPS):              # each lamppost hides when it would block the shot
        LP = Batch("ts_lamp%d" % i)
        _lamp(LP, x, y, f, pole, lantern)
        S.occluder(LP.build())
    L = Batch("ts_lights")
    bulbs = [emit_mat("ts_bulb%d" % i, c, 3.0) for i, c in enumerate(("#fde047", "#f472b6", "#60a5fa", "#4ade80"))]
    wire = mat("ts_wire", "#111111", 0.5)
    for (x0, y0, _), (x1, y1, _) in ((LAMPS[0], LAMPS[1]), (LAMPS[2], LAMPS[3]), (LAMPS[4], LAMPS[5])):
        nseg = 18
        for j in range(nseg + 1):
            u = j / nseg
            x, y = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
            z = 9.0 - 2.2 * math.sin(math.pi * u)
            L.box((x, y, z), (0.12, 0.12, 0.12), wire)
            L.cone((x, y, z - 0.45), 0.2, 0.05, 0.4, bulbs[j % 4], 6)
    L.build(shadows=False)
    # trees in planters, benches
    leaf, leaf2 = mat("ts_leaf", "#3fa548", 0.8), mat("ts_leaf2", "#5cc24a", 0.8)
    trunk, planter = mat("ts_trunk", "#7a4a2c", 0.9), mat("ts_planter", "#a8a29e", 0.8)
    soil = mat("ts_soil", "#5b3a29", 0.95)
    for i, (x, y) in enumerate(((-28.0, -14.0), (28.0, -18.0), (-30.0, 16.0), (30.0, 20.0), (-24.0, 34.0), (24.0, 36.0))):
        T = Batch("ts_tree%d" % i)                    # each tree hides when it would block the shot
        T.box((x, y, 0.6), (3.6, 3.6, 1.2), planter)
        T.box((x, y, 1.22), (3.0, 3.0, 0.06), soil)
        K._round_tree(T, x, y, rng.uniform(1.1, 1.4), rng.choice((leaf, leaf2)), trunk, rng)
        S.occluder(T.build())
    for (x, y, yaw) in ((-30.0, 2.0, 90), (30.0, 6.0, -90)):
        K.place("park_bench", (x, y, 0.0), yaw=yaw, occ=True)
