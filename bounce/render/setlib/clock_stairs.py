"""clock_stairs: the stair shaft inside the clock tower, for profile climbing shots (saved set; metadata in
clock_stairs.json).

Built for "never_be_late" (2026-12-16). The camera comes from +y and sees the climb side-on.

    stair            one straight wooden flight rising along +x, 14 steps, each 2 long (x) and 1 high, walking width
                     y -3..3 (the blocks run back to the wall at y -4). The steps sit half a step later than a naive
                     x -14..14 split, so the feet line z = 0.5 * (x + 14) (clamped 0..14) always crosses the middle of
                     a tread and never sinks more than 0.5 into one:
                         step k (1..14): top z = k over x 2k-15 .. 2k-13   (step 1: x -13..-11, step 13: x 11..13)
                         stone floor z 0 for x < -13; the landing (z 14) from x 13 on (step 14 is the landing).
                     Nothing in front of the stair (open toward +y, no railing): legs and feet always show.
    back wall y -4   brick (on up past the z 42 ceiling), a handrail on the wall along the slope (behind the climbers), lanterns climbing
                     with the stair, a small round window high up, a big static gear, a door on the landing
                     (x 19..23, sill z 14) and two clock weights hanging on chains at the ends.
    the rest         stone floor round the foot of the stair (x -30..-13), side walls at x -30 / 30, a front wall at
                     y 14 and a ceiling at z 42: all cutaways, so wide cameras from +y stand outside in the open.

Looks: room (default, warm lanterns) and hall_night (moonlight through the round window, lanterns low).
"""
import importlib.util
import math
import os

import sets as S
import sets_school as K
from sets import Batch, mat, emit_mat, cutaway, _brick_mat

_spec = importlib.util.spec_from_file_location(
    "setlib_clock_kit", os.path.join(os.path.dirname(os.path.abspath(__file__)), "clock_square.py"))
Q = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(Q)

X0, X1, YB, YF = -30.0, 30.0, -4.0, 14.0             # side walls, back wall (inner face), front wall
H = 42.0                                             # ceiling
WALL_TOP = 72.0                                      # walls run on above the ceiling (high cameras: no sky)
STEPS = 14


def feet_z(x):
    """The parent's climbing line: feet height at x (0 below the stair, 14 on the landing)."""
    return max(0.0, min(14.0, 0.5 * (x + 14.0)))


def _lantern(B, x, y, z, frame, glass):
    B.box((x, y, z), (0.8, 0.8, 1.0), glass)
    B.box((x, y, z + 0.6), (1.0, 1.0, 0.22), frame)
    B.box((x, y, z - 0.55), (0.9, 0.9, 0.14), frame)
    B.cone((x, y, z + 0.7), 0.55, 0.05, 0.45, frame, sides=4, rot=math.pi / 4)
    for dx, dy in ((0.38, 0.38), (-0.38, 0.38), (0.38, -0.38), (-0.38, -0.38)):
        B.box((x + dx, y + dy, z), (0.09, 0.09, 1.05), frame)
    B.box((x, y - 0.55, z + 0.9), (0.15, 0.9, 0.15), frame)                 # bracket to the wall


def build(rng, lk):
    name = lk.get("name")
    night = bool(lk.get("night")) or name in ("night", "hall_night")
    lk_lights = lk.get("lights", 1.0)

    brick = _brick_mat("cs_brick", "#8e4a35", "#7b3f2c", "#cbb9a5", scale=0.55)
    stone_floor = Q._cobble_mat("cs_flags", "#8f8a82", "#a7a197", "#5e5a54", scale=0.32)
    tread = Q._plank_mat("cs_tread", "#9a6438", "#87562f", "#4a2f1a", width=0.7, axis="x")
    side = Q._plank_mat("cs_side", "#b07a46", "#9c6a3b", "#5a3a20", width=0.5, axis="x")
    riser = mat("cs_riser", "#5a3820", 0.7)
    timber = mat("cs_timber", "#5b3920", 0.7)
    iron = mat("cs_iron", "#25272c", 0.45)
    brass = mat("cs_brass", "#c99a45", 0.35, spec=0.7)
    stone = mat("cs_stone", "#cdbfa5", 0.85)
    lamp_glass = emit_mat("cs_lamp_glass", "#ffcf7a", 5.0 if night else 3.5)
    if night:
        win_glass = emit_mat("cs_win_night", "#c6d8ff", 1.6)
    else:
        win_glass = emit_mat("cs_win_day", "#fff0cf", 2.2)

    # ---------------------------------------------------------- floor (runs on past the walls for wide cameras)
    Fl = Batch("cs_floor")
    Fl.box((0.0, 60.0, -0.25), (300.0, 260.0, 0.5), stone_floor)          # x -150..150, y -70..190
    Fl.build()

    # ---------------------------------------------------------- the stair: solid blocks, treads with nosings
    St = Batch("cs_stair")
    ys0, ys1 = YB, 3.0                                                      # blocks run back to the wall
    for k in range(1, STEPS):
        xa, xb = 2 * k - 15.0, 2 * k - 13.0
        St.box(((xa + xb) / 2, (ys0 + ys1) / 2, (k - 0.12) / 2), (xb - xa, ys1 - ys0, k - 0.12), side)
        St.box(((xa + xb) / 2 - 0.08, (ys0 + ys1) / 2 + 0.06, k - 0.06), (xb - xa + 0.16, ys1 - ys0 + 0.12, 0.12),
               tread)                                                       # tread + nosing toward -x
        St.box(((xa + xb) / 2, ys1 + 0.04, k - 0.34), (xb - xa, 0.08, 0.44), riser)    # stringer edge under the tread
        St.box((xa + 0.04, ys1 + 0.04, k - 0.6), (0.08, 0.08, 1.0), riser)             # riser line
    # landing (z 14) from x 13 to the end wall, same depth as the stair
    St.box((21.5, (ys0 + ys1) / 2, 6.94), (17.0, ys1 - ys0, 13.88), side)
    St.box((21.5, ys1 + 0.04, 13.66), (17.0, 0.08, 0.44), riser)
    for x in (16.0, 21.0, 26.0):                                            # posts under the landing edge
        St.box((x, ys1 + 0.1, 6.8), (0.6, 0.2, 13.6), riser)
    for x in (-10.0, -6.0, -2.0, 2.0, 6.0, 10.0):                           # battens: panels on the stair side
        top = math.floor((x + 15.0) / 2.0) - 0.6
        St.box((x, ys1 + 0.08, top / 2), (0.4, 0.16, top), riser)
    St.box((0.0, ys1 + 0.08, 0.3), (26.0, 0.16, 0.6), riser)                # base board x -13..13
    St.box((21.5 - 0.08, (ys0 + ys1) / 2 + 0.06, 13.94), (17.16, ys1 - ys0 + 0.12, 0.12), tread)
    St.build()

    # ---------------------------------------------------------- back wall (y -4) with everything on it
    Bk = Batch("cs_back")
    Q._arch_wall_y(Bk, brick, X0 - 1.5, X1 + 1.5, YB - 1.5, YB, 0.0, WALL_TOP,
                   [(4.0, 0.0, 2.4, 24.5, "circle"), (21.0, 14.0, 2.0, 19.5, "arch")], dz=0.25)
    Q._disc_y(Bk, win_glass, 4.0, 24.5, YB - 0.6, 2.5, 0.2, n=40)            # round window (glass)
    Q._ring_y(Bk, stone, 4.0, 24.5, YB + 0.25, 2.3, 2.95, 0.4, n=40)
    for a in (0.0, math.pi / 2):                                            # window cross bars
        Bk.box((4.0, YB - 0.4, 24.5), (4.8 if a == 0.0 else 0.18, 0.12, 0.18 if a == 0.0 else 4.8), iron)
    Q._arch_fill_y(Bk, mat("cs_door", "#6e4526", 0.6), 21.0, YB - 0.7, 14.0, 2.0, 19.5, depth=0.4)   # door
    for z in (15.3, 19.0):
        Bk.box((21.0, YB - 0.4, z), (3.8, 0.12, 0.3), iron)
    Bk.box((22.4, YB - 0.4, 17.2), (0.3, 0.2, 0.3), brass)
    for j in range(12):                                                     # stone arch over the door
        a0, a1 = math.pi * j / 12, math.pi * (j + 1) / 12
        Q._extrude(Bk, stone, [(2.0 * math.cos(a0), 2.0 * math.sin(a0)), (2.6 * math.cos(a0), 2.6 * math.sin(a0)),
                               (2.6 * math.cos(a1), 2.6 * math.sin(a1)), (2.0 * math.cos(a1), 2.0 * math.sin(a1))],
                   Q._y_plane(21.0, 19.5), YB - 0.1, YB + 0.2)
    for sx in (-1, 1):
        Bk.box((21.0 + sx * 2.3, YB + 0.05, 16.75), (0.6, 0.3, 5.5), stone)
    # wall handrail along the slope (behind the climbers), on iron brackets
    hr = 3.3
    for x in (-13.0, -6.0, 1.0, 8.0):
        Bk.box((x, YB + 0.35, feet_z(x) + hr - 0.25), (0.15, 0.7, 0.15), iron)
    ang = math.atan2(13.0, 26.0)
    ca, sa = math.cos(ang), math.sin(ang)
    w = 0.14
    rail_poly = [(-13.0 + sa * w, feet_z(-13.0) + hr - ca * w), (13.0 + sa * w, feet_z(13.0) + hr - ca * w),
                 (13.0 - sa * w, feet_z(13.0) + hr + ca * w), (-13.0 - sa * w, feet_z(-13.0) + hr + ca * w)]
    Q._extrude(Bk, timber, rail_poly, Q._y_plane(0.0, 0.0), YB + 0.6, YB + 0.85)
    # skirting along the stair line (a dark board where the steps meet the wall)
    for k in range(1, STEPS):
        xa = 2 * k - 15.0
        Bk.box((xa + 1.0, YB + 0.08, k + 0.25), (2.0, 0.16, 0.5), timber)
    # a big static gear high up, a smaller one meshing, timber posts
    Q._gear(Bk, brass, iron, (-11.0, YB + 0.25, 24.0), "y", 4.0, 22, 0.45, spokes=6)
    Q._gear(Bk, timber, iron, (-4.6, YB + 0.3, 28.0), "y", 2.2, 13, 0.4, spokes=5)
    Q._gear(Bk, brass, iron, (16.5, YB + 0.25, 31.0), "y", 2.8, 16, 0.4, spokes=5)
    for x in (-24.0, 0.0, 26.0):
        Bk.box((x, YB + 0.25, WALL_TOP / 2), (0.8, 0.5, WALL_TOP), timber)
    Bk.box((0.0, YB + 0.2, 34.0), (X1 - X0, 0.4, 0.6), timber)
    Bk.box((0.0, YB + 0.15, 0.35), (X1 - X0, 0.3, 0.7), timber)
    # lanterns climbing with the stair (above head height of a climber)
    Ln = Batch("cs_lanterns")
    lamps = [(-22.0, 7.5), (-9.0, 10.0), (3.0, 16.0), (15.0, 22.0), (25.0, 22.0)]
    for (lx, lz) in lamps:
        _lantern(Ln, lx, YB + 0.9, lz, iron, lamp_glass)
    # clock weights on chains: one over the stone floor, one over the landing (both near the wall)
    for (wx, wz0, wz1) in ((-25.5, 9.0, H), (27.0, 25.0, H)):
        Ln.box((wx, YB + 1.4, (wz0 + 4.0 + wz1) / 2), (0.12, 0.12, wz1 - wz0 - 4.0), iron)
        Ln.cone((wx, YB + 1.4, wz0), 0.95, 0.95, 4.0, iron, sides=16)
        Ln.cone((wx, YB + 1.4, wz0 + 4.0), 0.95, 0.4, 0.5, iron, sides=16)
        Ln.box((wx, YB + 1.4, wz0 - 0.1), (1.2, 1.2, 0.25), brass)
    back = Bk.build()
    for ob in back:                                  # the window glass lets the window light through
        if ob.data.materials and ob.data.materials[0] == win_glass:
            ob.visible_shadow = False
    cutaway(back + Ln.build(), (0.0, YB, 0.0), (0.0, 1.0, 0.0))

    # ---------------------------------------------------------- side walls, front wall, ceiling (cutaways)
    for sx in (-1, 1):
        xf = X0 if sx < 0 else X1
        Sw = Batch("cs_side%d" % (sx + 1))
        xa, xb = (xf - 1.5, xf) if sx < 0 else (xf, xf + 1.5)
        Q._arch_wall_x(Sw, brick, YB - 1.5, YF + 1.5, xa, xb, 0.0, WALL_TOP,
                       [(5.0, 0.0, 2.6, 7.5, "arch")] if sx < 0 else [], dz=0.5)
        if sx < 0:                                                          # a closed door at the foot
            Q._arch_fill_x(Sw, mat("cs_door2", "#6e4526", 0.6), 5.0, xf - 0.7, 0.0, 2.6, 7.5, depth=0.4)
        Sw.box((xf - sx * 0.2, (YB + YF) / 2, 0.35), (0.4, YF - YB, 0.7), timber)
        cutaway(Sw.build(), (xf, 0.0, 0.0), (-float(sx), 0.0, 0.0))
    Fw = Batch("cs_front")
    Q._arch_wall_y(Fw, brick, X0 - 1.5, X1 + 1.5, YF, YF + 1.5, 0.0, WALL_TOP, [], dz=WALL_TOP)
    cutaway(Fw.build(), (0.0, YF, 0.0), (0.0, -1.0, 0.0))
    C = Batch("cs_ceiling")
    # the ceiling runs far out toward +y: a camera pulled right back for a group wide still sees beams, not sky
    C.box((0.0, 55.0, H + 0.4), (220.0, 124.0, 0.8), timber)
    for x in range(-27, 30, 6):
        C.box((float(x), (YB + YF) / 2, H - 0.4), (0.8, YF - YB, 0.8), timber)
    cutaway(C.build(shadows=False), (0.0, 0.0, H - 0.5), (0.0, 0.0, -1.0))

    # ---------------------------------------------------------- lights
    k = max(0.45, lk_lights)
    for (lx, lz) in lamps:
        S.point((lx, YB + 2.0, lz), "#ffb85c", 260.0 * k, 0.5)
    if night:
        K.area_light((4.0, YB - 2.2, 24.5), (5.0, 5.0), 500.0, "#bcd2ff", shadow=True,
                     rot=(math.radians(90), 0.0, 0.0), square=True)
        K.area_light((0.0, 8.0, 30.0), (40.0, 12.0), 220.0, "#8fa6e6", shadow=False)
    else:
        K.area_light((4.0, YB - 2.2, 24.5), (5.0, 5.0), 900.0, "#ffe0b0", shadow=True,
                     rot=(math.radians(90), 0.0, 0.0), square=True)
        K.area_light((0.0, 8.0, 30.0), (40.0, 12.0), 650.0, "#ffe9cc", shadow=False)
    for x in (-18.0, -6.0, 6.0, 18.0):                                      # soft fills from the camera side
        S.point((x, 11.0, feet_z(x) + 3.0), "#ffe6c8" if not night else "#c8d4ff", 230.0 if not night else 160.0,
                2.0)
