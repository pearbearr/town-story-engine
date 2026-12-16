"""clock_room: inside the clock tower, behind the giant dial (saved set; metadata in clock_room.json).

Built for "never_be_late" (2026-12-16). The camera comes from +y; actors stand on the plank floor around the
origin (keep x -9..9, y -10..9 clear).

    room             x -16..16, y -16..14, plank floor at z 0, brick walls (all cutaways; eaves at z 24), an open timber
                     roof above (rafters, ridge along y at z 30; a cutaway when the camera rises above z 23).
    back wall y -16  the BACK of the giant dial: a round frosted-glass window centred (0, -15.6, 12), radius 9
                     (glass front at y -15.6), glowing with daylight (warm) or moonlight (cool blue-white in night
                     looks); a dark iron ring, 12 iron spokes (between the hours), an inner ring, mirrored Roman
                     numerals (seen from behind: 3 o'clock is on screen-LEFT = +x) and a small hub at the centre
                     (front y -15.05). No hands (props).
    bell beam        a heavy timber along x at y -5, z 21 (x -16..16, 1.2 x 1.2, underside z 20.4) on posts with
                     knee braces at the side walls, an iron plate under it at x 4. The bell prop hangs from it
                     above (4, -5): x 1..7 under the beam is left empty.
    stairwell        opening in the floor x 9..15, y -4..8 (screen-left), a switchback stair coming up from below:
                     upper flight y -4..2 rising toward -x, top tread x 9..10.5 at z -0.05 (step out onto the floor
                     around (10, -2)), then treads 1 long / 1 high going down toward +x (x 10.5..11.5 at z -1.05,
                     11.5..12.5 at -2.05, ... 14.5..15.5 at -5.05: z = -0.05 - ceil(x - 10.5)), a hidden landing
                     under the floor (z -6.05) and the lower flight y 2..8 going on down toward -x. Rails only along
                     x 9 (y 2..8) and y -4 (x 10.5..14.5): never on the stage.
                     NOTE: blender_render.py draws a pit (dark hole + rubble) round any actor whose root stays below
                     z -0.08 for 0.4 s or more, so an actor standing on the lower treads gets one; the top tread
                     stays above it.
    keep free        back wall x -15..-10 and 10..15 below z 14 (rotating gear props) and the floor in front of it.
    dressing         static gears high on the side walls and on the back wall above z 16 (outside x -9..9), a
                     workbench with tools on the -x wall (screen-right), crates, oil cans, lanterns.

Looks: room (default: warm daylight through the dial) and hall_night (moonlit: the glass glows cool blue-white,
the lanterns low). The plain "night" look brings a strong sun: not for this interior.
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

X0, X1, Y0, Y1 = -16.0, 16.0, -16.0, 14.0          # inner faces of the walls
H, RIDGE = 24.0, 30.0
WALL_TOP = 40.0                                      # walls run on above the roof (high cameras: no sky)
WIN = (0.0, -15.6, 12.0)                             # dial window centre, glass front at y -15.6
WIN_R = 9.0
BEAM_Y, BEAM_Z = -5.0, 21.0
SX0, SX1, SY0, SY1 = 9.0, 15.0, -4.0, 8.0            # stairwell opening
BOT = -14.0                                          # bottom of the shaft
TOP = -0.05                                          # top tread height; tread k below it: TOP - k


def _crate(B, x, y, z, s, yaw, wood, slat):
    B.box((x, y, z + s / 2), (s, s, s), wood, yaw)
    c, sn = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    for (u, v) in ((-1, -1), (1, -1), (1, 1), (-1, 1)):                     # corner posts
        px, py = x + (u * c - v * sn) * (s / 2 - 0.12), y + (u * sn + v * c) * (s / 2 - 0.12)
        B.box((px, py, z + s / 2), (0.3, 0.3, s + 0.02), slat, yaw)
    for zz in (z + 0.14, z + s - 0.14):                                     # top and bottom bands
        B.box((x, y, zz), (s + 0.04, s + 0.04, 0.26), slat, yaw)


def _lantern(B, x, y, z, frame, glass, hang=0.0):
    """Small iron lantern (emissive glass); hang > 0 adds a chain up to z + hang."""
    B.box((x, y, z), (0.7, 0.7, 0.9), glass)
    B.box((x, y, z + 0.55), (0.9, 0.9, 0.2), frame)
    B.box((x, y, z - 0.5), (0.8, 0.8, 0.12), frame)
    B.cone((x, y, z + 0.65), 0.5, 0.05, 0.4, frame, sides=4, rot=math.pi / 4)
    for dx, dy in ((0.33, 0.33), (-0.33, 0.33), (0.33, -0.33), (-0.33, -0.33)):
        B.box((x + dx, y + dy, z), (0.08, 0.08, 0.95), frame)
    if hang > 0:
        B.box((x, y, z + 1.05 + hang / 2), (0.06, 0.06, hang), frame)


def build(rng, lk):
    name = lk.get("name")
    night = bool(lk.get("night")) or name in ("night", "hall_night")
    lk_lights = lk.get("lights", 1.0)

    floor_m = Q._plank_mat("cr_floor", "#9a6438", "#83532d", "#4a2f1a", width=1.0, axis="x")
    roof_m = Q._plank_mat("cr_roofboards", "#7d5233", "#6c4529", "#3a2414", width=0.9, axis="x")
    brick = _brick_mat("cr_brick", "#8e4a35", "#7b3f2c", "#cbb9a5", scale=0.55)
    brick_d = _brick_mat("cr_brick_d", "#6e3828", "#5f3022", "#9c8b7a", scale=0.55)
    timber = mat("cr_timber", "#5b3920", 0.7)
    timber_l = mat("cr_timber_l", "#7a4e2d", 0.65)
    iron = mat("cr_iron", "#25272c", 0.45)
    brass = mat("cr_brass", "#c99a45", 0.35, spec=0.7)
    stone = mat("cr_stone", "#cdbfa5", 0.85)
    if night:
        glass = emit_mat("cr_glass_night", "#d3e4ff", 1.5)
        sky = emit_mat("cr_sky_night", "#2f4c8f", 0.9)
    else:
        glass = emit_mat("cr_glass_day", "#ffdca0", 1.8)
        sky = emit_mat("cr_sky_day", "#bfe3ff", 1.4)
    lamp_glass = emit_mat("cr_lamp_glass", "#ffcf7a", 5.0 if night else 3.5)

    # ---------------------------------------------------------- floor with the stairwell hole
    # (runs on past the walls: a camera standing outside a cut-away wall still sees floor under the room)
    F = Batch("cr_floor")
    for (a, b, c, d) in ((-120.0, -60.0, SX0, 160.0), (SX0, -60.0, SX1, SY0), (SX0, SY1, SX1, 160.0),
                         (SX1, -60.0, 120.0, 160.0)):
        F.box(((a + c) / 2, (b + d) / 2, -0.25), (c - a, d - b, 0.5), floor_m)
    F.build()
    Tr = Batch("cr_trim")                                                   # dark edging round the opening
    Tr.box((SX0 - 0.2, 5.0, 0.03), (0.4, 6.4, 0.06), timber)               # x 9 edge beside the lower flight
    Tr.box(((SX0 + SX1) / 2, SY1 + 0.2, 0.03), (SX1 - SX0 + 0.8, 0.4, 0.06), timber)
    Tr.box(((10.5 + SX1) / 2, SY0 - 0.2, 0.03), (SX1 - 10.5 + 0.4, 0.4, 0.06), timber)
    Tr.build()

    # ---------------------------------------------------------- the stair coming up through the floor
    St = Batch("cr_stairs")

    def step(xa, xb, ya, yb, ztop, nose):
        St.box(((xa + xb) / 2, (ya + yb) / 2, (ztop - 0.16 + BOT) / 2), (xb - xa, yb - ya, ztop - 0.16 - BOT),
               timber)
        St.box(((xa + xb) / 2 + nose * 0.08, (ya + yb) / 2, ztop - 0.08), (xb - xa + 0.16, yb - ya, 0.16),
               timber_l)

    # top tread x 9..10.5 at z -0.05: just under the floor, above the renderer's pit threshold (an actor whose
    # root goes below z -0.08 gets a dark pit drawn round its feet, see blender_render.py HOLES)
    step(SX0, 10.5, SY0, 2.0, TOP, 1)
    for k in range(5):                                                      # upper flight, down toward +x
        step(10.5 + k, 11.5 + k, SY0, 2.0, TOP - 1.0 - k, 1)
    step(15.5, 17.0, SY0, SY1, TOP - 6.0, 0)                                # landing (under the floor)
    for k in range(5):                                                      # lower flight, down toward -x
        step(14.5 - k, 15.5 - k, 2.0, SY1, TOP - 7.0 - k, -1)
    step(SX0, 10.5, 2.0, SY1, TOP - 12.0, -1)
    St.build()
    Sh = Batch("cr_shaft")                                                  # shaft walls going down
    Sh.box((SX0 - 0.25, (SY0 + SY1) / 2, BOT / 2), (0.5, SY1 - SY0 + 1.0, -BOT), brick_d)
    Sh.box((13.0, SY0 - 0.25, BOT / 2), (8.5, 0.5, -BOT), brick_d)
    Sh.box((13.0, SY1 + 0.25, BOT / 2), (8.5, 0.5, -BOT), brick_d)
    Sh.box((17.25, (SY0 + SY1) / 2, BOT / 2), (0.5, SY1 - SY0 + 1.0, -BOT), brick_d)
    Sh.box((13.0, (SY0 + SY1) / 2, BOT - 0.1), (8.5, SY1 - SY0 + 1.0, 0.2), stone)
    _lantern(Sh, 12.0, SY1 - 0.45, -3.6, iron, lamp_glass)                 # lantern on the shaft wall
    Sh.box((12.0, SY1 - 0.15, -3.6), (0.3, 0.3, 0.3), iron)
    Sh.build()
    S.point((12.0, 6.4, -3.0), "#ffb45c", 140.0 * max(0.5, lk_lights), 0.5)
    # rails: along x 9 beside the lower flight's drop, and behind the upper flight (never on the stage)
    rail = timber
    for (name_, pts, axis) in (("cr_rail_x", [(SX0 - 0.25, y) for y in (2.3, 5.1, 7.9)], "y"),
                               ("cr_rail_y", [(x, SY0 - 0.25) for x in (10.8, 12.6, 14.4)], "x")):
        Rl = Batch(name_)
        for (px, py) in pts:
            Rl.box((px, py, 1.75), (0.32, 0.32, 3.5), rail)
            Rl.box((px, py, 3.62), (0.44, 0.44, 0.25), rail)
        (ax, ay), (bx, by) = pts[0], pts[-1]
        for z in (3.35, 1.8):
            if axis == "y":
                Rl.box((ax, (ay + by) / 2, z), (0.24, by - ay + 0.3, 0.22), rail)
            else:
                Rl.box(((ax + bx) / 2, ay, z), (bx - ax + 0.3, 0.24, 0.22), rail)
        S.occluder(Rl.build(), pad=0.1)

    # ---------------------------------------------------------- walls (cutaways), windows
    def sky_window(B, axis, c, w_face, zb, hw, zs, face):
        if axis == "x":
            Q._arch_fill_x(B, sky, c, w_face, zb, hw, zs, depth=0.1, face=face)
            B.box((w_face + face * 0.3, c, zb - 0.2), (0.7, 2 * hw + 0.6, 0.35), stone)
            for yy in (c - hw / 3, c + hw / 3):
                B.box((w_face + face * 0.06, yy, (zb + zs + hw) / 2), (0.08, 0.1, zs + hw - zb), iron)
            B.box((w_face + face * 0.06, c, (zb + zs) / 2), (0.08, 2 * hw, 0.1), iron)
        else:
            Q._arch_fill_y(B, sky, c, w_face, zb, hw, zs, depth=0.1)
            B.box((c, w_face + face * 0.3, zb - 0.2), (2 * hw + 0.6, 0.7, 0.35), stone)
            for xx in (c - hw / 3, c + hw / 3):
                B.box((xx, w_face + face * 0.06, (zb + zs + hw) / 2), (0.1, 0.08, zs + hw - zb), iron)
            B.box((c, w_face + face * 0.06, (zb + zs) / 2), (2 * hw, 0.08, 0.1), iron)

    def timber_frame_y(B, y, face):
        """Posts, a wall plate and a skirting board on a wall along x (inner face at y)."""
        B.box((0, y + face * 0.2, H - 0.35), (X1 - X0, 0.4, 0.7), timber)
        B.box((0, y + face * 0.1, 0.35), (X1 - X0, 0.2, 0.7), timber)
        for x in (X0 + 0.35, X1 - 0.35):
            B.box((x, y + face * 0.25, H / 2), (0.7, 0.5, H), timber)

    def timber_frame_x(B, x, face):
        B.box((x + face * 0.2, (Y0 + Y1) / 2, H - 0.35), (0.4, Y1 - Y0, 0.7), timber)
        B.box((x + face * 0.1, (Y0 + Y1) / 2, 0.35), (0.2, Y1 - Y0, 0.7), timber)

    # back wall (y -16) with the round dial window
    Bk = Batch("cr_back")
    Q._arch_wall_y(Bk, brick, X0 - 1.5, X1 + 1.5, Y0 - 1.5, Y0, 0.0, WALL_TOP,
                   [(WIN[0], 0.0, WIN_R, WIN[2], "circle")], dz=0.25)
    timber_frame_y(Bk, Y0, 1)
    wx, wy, wz = WIN
    Q._disc_y(Bk, glass, wx, wz, wy, WIN_R + 0.1, 0.3, n=72)                # frosted glass (front y -15.6)
    Q._ring_y(Bk, iron, wx, wz, wy + 0.4, WIN_R - 0.4, WIN_R + 0.55, 0.45, n=72)   # outer iron ring
    Q._ring_y(Bk, iron, wx, wz, wy + 0.25, 5.4, 5.75, 0.25, n=60)           # inner ring
    for k in range(12):                                                     # spokes between the hours
        a = math.radians(15 + 30 * k)
        ca, sa = math.cos(a), math.sin(a)
        r0, r1, w = 0.9, WIN_R - 0.3, 0.13
        poly = [(r0 * sa - w * ca, r0 * ca + w * sa), (r1 * sa - w * ca, r1 * ca + w * sa),
                (r1 * sa + w * ca, r1 * ca - w * sa), (r0 * sa + w * ca, r0 * ca - w * sa)]
        Q._extrude(Bk, iron, poly, Q._y_plane(wx, wz), wy - 0.05, wy + 0.18)
    for k in range(60):                                                     # minute marks on the inner ring edge
        if k % 5 == 0:
            continue
        a = math.radians(6 * k)
        Bk.box((wx + 8.25 * math.sin(a), wy + 0.06, wz + 8.25 * math.cos(a)), (0.12, 0.08, 0.12), iron)
    Q._disc_y(Bk, iron, wx, wz, wy + 0.4, 0.9, 0.5, n=24)                   # hub (the hands' arbor)
    Q._disc_y(Bk, brass, wx, wz, wy + 0.55, 0.45, 0.15, n=20)
    # static gears high on the back wall, outside the window and above the keep-free corners
    for sx in (-1, 1):
        Q._gear(Bk, brass, iron, (sx * 12.8, Y0 + 0.25, 18.6), "y", 2.0, 14, 0.4, spokes=5)
        Q._gear(Bk, timber_l, iron, (sx * 10.5, Y0 + 0.3, 22.0), "y", 1.0, 9, 0.35, spokes=4)
    nums = Q._numeral_texts(wx, wy + 0.08, wz, 7.05, 1.45, "#1d1d21", mirror=True)
    back = Bk.build()
    for ob in back:                                  # the glass lets the window light through; iron throws shadows
        if ob.data.materials and ob.data.materials[0] == glass:
            ob.visible_shadow = False
    cutaway(back + nums, (0.0, Y0, 0.0), (0.0, 1.0, 0.0))

    # side walls (x -16 and x 16), each with one small arched window and gears high up
    for sx in (-1, 1):
        xf = X0 if sx < 0 else X1
        Sw = Batch("cr_side%d" % (sx + 1))
        xa, xb = (xf - 1.5, xf) if sx < 0 else (xf, xf + 1.5)
        Q._arch_wall_x(Sw, brick, Y0 - 1.5, Y1 + 1.5, xa, xb, 0.0, WALL_TOP, [(6.0, 9.0, 1.4, 13.0, "arch")],
                       dz=0.5)
        sky_window(Sw, "x", 6.0, xf + (-0.75 if sx < 0 else 0.75), 9.0, 1.4, 13.0, -sx)
        timber_frame_x(Sw, xf, -sx)
        Q._gear(Sw, brass, iron, (xf - sx * 0.25, -9.0, 17.6), "x", 2.5, 16, 0.4, spokes=6)
        Q._gear(Sw, timber_l, iron, (xf - sx * 0.3, -12.6, 21.3), "x", 1.25, 10, 0.35, spokes=4)
        Q._gear(Sw, brass, iron, (xf - sx * 0.25, 1.2, 18.8), "x", 1.8, 12, 0.4, spokes=5)
        cutaway(Sw.build(), (xf, 0.0, 0.0), (-float(sx), 0.0, 0.0))

    # front wall (y 14, behind the camera): a closed door and a window, seen only in reverse shots
    Fw = Batch("cr_front")
    Q._arch_wall_y(Fw, brick, X0 - 1.5, X1 + 1.5, Y1, Y1 + 1.5, 0.0, WALL_TOP,
                   [(-7.5, 0.0, 2.3, 6.8, "arch"), (7.5, 9.0, 1.4, 13.0, "arch")], dz=0.5)
    Q._arch_fill_y(Fw, timber_l, -7.5, Y1 + 0.75, 0.0, 2.3, 6.8, depth=0.4)
    for z in (1.6, 5.2):
        Fw.box((-7.5, Y1 + 0.5, z), (4.4, 0.12, 0.3), iron)
    Fw.box((-6.0, Y1 + 0.5, 3.6), (0.3, 0.2, 0.3), brass)
    sky_window(Fw, "y", 7.5, Y1 + 0.75, 9.0, 1.4, 13.0, -1)
    timber_frame_y(Fw, Y1, -1)
    cutaway(Fw.build(), (0.0, Y1, 0.0), (0.0, -1.0, 0.0))

    # ---------------------------------------------------------- open timber roof (cutaway above z 23)
    R = Batch("cr_roof")
    y = Y0 - 0.9
    while y <= Y1 + 1.0:                                                    # rafters every 2.4 along y
        for sx in (-1, 1):
            Q._extrude(R, timber, [(sx * 17.6, H), (0.0, RIDGE), (0.0, RIDGE + 0.8), (sx * 17.6, H + 0.8)],
                       Q._y_plane(0.0, 0.0), y - 0.28, y + 0.28)
        y += 2.4
    for sx in (-1, 1):                                                      # roof boards over the rafters
        Q._extrude(R, roof_m, [(sx * 18.4, H + 0.55), (0.0, RIDGE + 0.85), (0.0, RIDGE + 1.3), (sx * 18.4, H + 1.0)],
                   Q._y_plane(0.0, 0.0), Y0 - 2.0, Y1 + 2.0)
        for f in (0.35, 0.68):                                              # purlins
            R.box((sx * 17.6 * (1 - f), (Y0 + Y1) / 2, H + (RIDGE - H) * f - 0.2), (0.6, Y1 - Y0 + 3.0, 0.6), timber)
    R.box((0.0, (Y0 + Y1) / 2, RIDGE + 0.3), (0.9, Y1 - Y0 + 3.0, 1.0), timber)   # ridge beam
    for ty in (-11.0, 1.5, 9.5):                                            # tie beams + king posts
        R.box((0.0, ty, H + 0.1), (X1 - X0 + 2.0, 0.8, 0.8), timber)
        R.box((0.0, ty, (H + RIDGE) / 2 + 0.2), (0.6, 0.6, RIDGE - H), timber)
        for sx in (-1, 1):
            Q._extrude(R, timber, [(sx * 0.3, 25.1), (sx * 0.3, 25.9), (sx * 5.6, 28.1), (sx * 5.6, 27.3)],
                       Q._y_plane(0.0, 0.0), ty - 0.22, ty + 0.22)
    cutaway(R.build(shadows=False), (0.0, 0.0, H - 0.5), (0.0, 0.0, -1.0))

    # ---------------------------------------------------------- the bell beam (always shown: the bell hangs on it)
    Bm = Batch("cr_beam")
    Bm.box((0.0, BEAM_Y, BEAM_Z), (X1 - X0, 1.2, 1.2), timber)
    for sx in (-1, 1):
        Bm.box((sx * 15.4, BEAM_Y, (BEAM_Z - 0.6) / 2), (1.2, 1.2, BEAM_Z - 0.6), timber)
        Bm.box((sx * 15.4, BEAM_Y, 0.25), (1.6, 1.6, 0.5), stone)
        Q._extrude(Bm, timber, [(sx * 14.8, 16.3), (sx * 14.8, 17.4), (sx * 12.2, BEAM_Z - 0.6),
                                (sx * 13.4, BEAM_Z - 0.6)], Q._y_plane(0.0, 0.0), BEAM_Y - 0.3, BEAM_Y + 0.3)
        for xx in (sx * 13.0, sx * 8.0):                                    # iron straps
            Bm.box((xx, BEAM_Y, BEAM_Z), (0.25, 1.3, 1.3), iron)
    Bm.box((4.0, BEAM_Y, BEAM_Z - 0.68), (1.8, 1.4, 0.16), iron)            # plate where the bell's yoke hangs
    for dx in (-0.7, 0.7):
        Bm.box((4.0 + dx, BEAM_Y, BEAM_Z), (0.2, 1.3, 1.3), iron)
    Bm.build()

    # ---------------------------------------------------------- workbench on the -x wall (screen-right)
    Wb = Batch("cr_workbench")
    Wb.box((-14.7, 3.0, 3.0), (2.6, 8.0, 0.3), timber_l)                    # top x -16..-13.4, y -1..7
    for (lx, ly) in ((-13.65, -0.75), (-13.65, 6.75), (-15.75, -0.75), (-15.75, 6.75)):
        Wb.box((lx, ly, 1.43), (0.4, 0.4, 2.85), timber)
    Wb.box((-14.7, 3.0, 0.9), (2.4, 7.6, 0.2), timber)                      # shelf
    Wb.box((-15.88, 3.0, 6.3), (0.12, 7.4, 4.6), mat("cr_pegboard", "#c8a676", 0.8))
    steel = mat("cr_steel", "#9aa3ad", 0.3, spec=0.6)
    red, blue, yel = mat("cr_red", "#c0392b", 0.5), mat("cr_blue", "#2f6fb3", 0.5), mat("cr_yel", "#e1b12c", 0.5)
    for k, yy in enumerate((0.0, 0.7, 1.4)):                                # wrenches
        Wb.box((-15.78, yy, 6.4 - 0.25 * k), (0.08, 0.22, 1.6 + 0.3 * k), steel)
        Wb.box((-15.78, yy, 7.35 - 0.1 * k), (0.08, 0.62, 0.3), steel)
    Wb.box((-15.78, 2.6, 6.2), (0.1, 0.24, 1.8), timber_l)                  # hammer
    Wb.box((-15.78, 2.6, 7.1), (0.12, 0.95, 0.36), iron)
    Wb.box((-15.8, 4.3, 7.4), (0.06, 2.4, 0.8), steel)                      # saw
    Wb.box((-15.78, 5.65, 7.4), (0.1, 0.5, 0.7), red)
    for k, (yy, c) in enumerate(((4.0, red), (4.5, blue), (5.0, yel), (5.5, red))):   # screwdrivers
        Wb.box((-15.78, yy, 5.6), (0.08, 0.1, 0.9), steel)
        Wb.box((-15.78, yy, 5.0), (0.12, 0.2, 0.6), c)
    Wb.box((-13.75, 5.8, 3.45), (0.5, 0.9, 0.6), iron)                      # vise
    Wb.box((-13.45, 5.8, 3.45), (0.2, 0.9, 0.5), iron)
    Wb.box((-13.3, 5.8, 3.45), (0.1, 0.12, 1.2), steel)
    Q._gear(Wb, brass, iron, (-14.9, 0.4, 3.95), "x", 0.7, 10, 0.18, spokes=4)   # clock parts on the bench
    Q._gear(Wb, brass, iron, (-14.6, 1.6, 3.7), "x", 0.48, 8, 0.16, spokes=3)
    Wb.box((-14.8, 3.4, 3.85), (1.0, 1.4, 1.4), timber)                     # little clock being mended
    Q._extrude(Wb, mat("cr_cream", "#f6ecd2", 0.5), Q._circle(0.46, 20), Q._x_plane(3.4, 4.0), -14.31, -14.25)
    Wb.box((-14.22, 3.4, 4.12), (0.04, 0.06, 0.32), iron)
    Wb.box((-14.22, 3.52, 4.0), (0.04, 0.26, 0.05), iron)
    _lantern(Wb, -14.9, 6.2, 3.65, iron, lamp_glass)
    for (ox, oy, c) in ((-12.9, -2.2, red), (-12.3, -1.6, yel), (-15.2, 1.2, red)):   # oil cans
        z0 = 0.0 if ox > -14 else 1.0
        Wb.cone((ox, oy, z0), 0.36, 0.3, 0.9, c, sides=12)
        Wb.cone((ox, oy, z0 + 0.9), 0.3, 0.1, 0.25, steel, sides=10)
        Wb.box((ox + 0.32, oy, z0 + 0.75), (0.5, 0.08, 0.08), steel)
    Wb.build()
    Sl = Batch("cr_stool")                                                  # stool by the bench
    Sl.cone((-12.0, 3.2, 2.2), 0.8, 0.8, 0.2, timber_l, sides=14)
    for k in range(3):
        a = 2 * math.pi * k / 3
        Sl.box((-12.0 + 0.5 * math.cos(a), 3.2 + 0.5 * math.sin(a), 1.1), (0.16, 0.16, 2.2), timber)
    S.occluder(Sl.build(), pad=0.1)

    # ---------------------------------------------------------- crates, sacks (front corners, occluders)
    crate_w, crate_s = mat("cr_crate", "#b98a55", 0.75), mat("cr_crate_s", "#8a5f34", 0.7)
    for (cx, cy, s, yaw, stack) in ((-13.7, 10.6, 2.6, 0.0, True), (-10.9, 12.4, 2.0, 14.0, False)):
        Cr = Batch("cr_crate%d" % int(cx))
        _crate(Cr, cx, cy, 0.0, s, yaw, crate_w, crate_s)
        if stack:
            _crate(Cr, cx + 0.2, cy + 0.1, s, s * 0.8, 12.0, crate_w, crate_s)
        S.occluder(Cr.build(), pad=0.1)

    # ---------------------------------------------------------- lanterns + lights
    Ln = Batch("cr_lanterns")
    lamps = [(-15.45, -3.4, 9.8), (15.45, -2.0, 9.8)]
    for (lx, ly, lz) in lamps:
        _lantern(Ln, lx, ly, lz, iron, lamp_glass)
        Ln.box((lx + (0.4 if lx < 0 else -0.4), ly, lz + 0.9), (0.9, 0.15, 0.15), iron)
    hangs = [(-9.0, BEAM_Y, 15.6), (10.5, BEAM_Y, 15.6)]
    for (lx, ly, lz) in hangs:
        _lantern(Ln, lx, ly, lz, iron, lamp_glass, hang=BEAM_Z - 0.6 - lz - 1.05)
    Ln.build()
    k = lk_lights
    for (lx, ly, lz) in lamps:
        S.point((lx + (0.9 if lx < 0 else -0.9), ly, lz), "#ffb85c", 160.0 * max(0.45, k), 0.4)
    for (lx, ly, lz) in hangs:
        S.point((lx, ly, lz - 0.2), "#ffb85c", 220.0 * max(0.45, k), 0.4)
    S.point((-14.6, 6.2, 4.6), "#ffb85c", 90.0 * max(0.45, k), 0.3)        # bench lantern
    # light through the dial: an area light behind the back wall shining in through the (shadowless) glass, so
    # the spokes and numerals throw their pattern into the room
    if night:
        K.area_light((wx, Y0 - 2.2, wz), (18.0, 18.0), 1500.0, "#bcd2ff", shadow=True,
                     rot=(math.radians(90), 0.0, 0.0), square=True)
        K.area_light((0.0, 6.0, H - 1.0), (22.0, 16.0), 160.0, "#8fa6e6", shadow=False)
    else:
        K.area_light((wx, Y0 - 2.2, wz), (18.0, 18.0), 3400.0, "#ffe0b0", shadow=True,
                     rot=(math.radians(90), 0.0, 0.0), square=True)
        K.area_light((0.0, 6.0, H - 1.0), (22.0, 16.0), 420.0, "#ffe9cc", shadow=False)
    S.point((0.0, 12.0, 8.0), "#ffe6c8" if not night else "#c8d4ff", 120.0, 1.5)   # soft front fill
