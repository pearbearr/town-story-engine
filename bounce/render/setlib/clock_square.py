"""clock_square: the town square under the clock tower (saved set; metadata in clock_square.json).

Built for "never_be_late" (2026-12-16). Actors on the cobblestone plaza around the origin (keep x -13..13,
y -12..11 clear). The camera comes from +y.

    behind the actors (-y)   the road (asphalt, y -25..-15, centre line y -20) with sidewalks, a zebra crossing at
                             x 0, the BUS STOP (shelter x 10.5..15.5, y -13.8..-12, bench facing +y, sign pole at
                             (16.6, -12.6)), then across the road the CLOCK TOWER: shaft x -6..6, y -42..-30 (front
                             face y -30), a wider clock stage (x -9.4..9.4, z 26.5..45, brick face y -30) carrying
                             the dial centred at (0, -29.6, 36),
                             radius 7.5 (front of the dial at y -29.6), facing +y; open belfry z 45..53 (empty: the
                             bell hangs at (0, -36, 49)); copper spire + weather vane on top (~z 74).
                             The dial's 3 o'clock is screen-right = -x (the default camera looks toward -y).
                             Shops and a town hall line the far side of the road left and right of the tower.
    screen-right (-x)        the SCHOOL: facade at x -20 facing +x, y -14..10, two storeys, steps x -20..-17 up to a
                             big open doorway centred at y -2 (6 wide, 8 tall, sill at z 1.5) with a lit hallway
                             behind it, "SCHOOL" above. No door leaves (props).
    screen-left (+x)         shop row, facades at x +20 facing -x: CLOCKS (y -14..-6), BAKERY (-6..2), FLOWERS
                             (2..10); a fountain at (15.6, 6.5).
    behind the camera (+y)   the plaza runs on to y 22, then a sidewalk, a back street (y 24.5..31) and a row of
                             town houses (fronts at y 34), trees beyond: a wide camera from +y stands in the open.

Looks: day (default), dusk, night (the dial, windows and lamps glow; moon fills keep faces readable).
The helpers at the top (_mesh, _disc_y, _ring_y, _gear, _arch_wall_*, _cobble_mat, ...) are shared with
clock_room.py and clock_stairs.py.
"""
import math

import sets as S
import sets_school as K
from sets import Batch, mat, emit_mat, plane, _brick_mat, hexcol

# ------------------------------------------------------------------ shared geometry helpers


def _mesh(B, material, verts, faces):
    """Append raw geometry to a Batch (merged with everything else in that material)."""
    vs, fs = B.parts.setdefault(material, ([], []))
    o = len(vs)
    vs.extend(verts)
    fs.extend(tuple(o + i for i in f) for f in faces)


def _extrude(B, material, poly, to_world, w0, w1):
    """Extrude a 2D polygon (list of (u, v)) from w0 to w1; to_world(u, v, w) -> (x, y, z). Faces point outward
    whatever the winding of `poly` or the handedness of the (u, v, w) frame."""
    if w1 < w0:
        w0, w1 = w1, w0
    o = to_world(0.0, 0.0, 0.0)
    du = [a - b for a, b in zip(to_world(1.0, 0.0, 0.0), o)]
    dv = [a - b for a, b in zip(to_world(0.0, 1.0, 0.0), o)]
    dw = [a - b for a, b in zip(to_world(0.0, 0.0, 1.0), o)]
    det = (du[1] * dv[2] - du[2] * dv[1]) * dw[0] + (du[2] * dv[0] - du[0] * dv[2]) * dw[1] + \
        (du[0] * dv[1] - du[1] * dv[0]) * dw[2]
    area = sum(poly[k][0] * poly[(k + 1) % len(poly)][1] - poly[(k + 1) % len(poly)][0] * poly[k][1]
               for k in range(len(poly)))
    if (area > 0) != (det > 0):
        poly = list(reversed(poly))
    n = len(poly)
    verts = [to_world(u, v, w0) for (u, v) in poly] + [to_world(u, v, w1) for (u, v) in poly]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    for k in range(n):
        k2 = (k + 1) % n
        faces.append((k, k2, n + k2, n + k))
    _mesh(B, material, verts, faces)


def _y_plane(cx, cz):
    """(u, v, w) -> world for something facing +y: u = world x, v = world z (offset by the centre), w = world y."""
    return lambda u, v, w: (cx + u, w, cz + v)


def _x_plane(cy, cz, face=1):
    """Something facing +x (face 1) or -x (face -1): u runs along y, v = z, w = world x."""
    return lambda u, v, w: (w, cy + face * u, cz + v)


def _circle(r, n, a0=0.0):
    return [(r * math.cos(a0 + 2 * math.pi * k / n), r * math.sin(a0 + 2 * math.pi * k / n)) for k in range(n)]


def _disc_y(B, material, cx, cz, y_front, r, depth, n=48):
    """A disc (cylinder along y) facing +y, front face at y_front."""
    _extrude(B, material, _circle(r, n), _y_plane(cx, cz), y_front - depth, y_front)


def _ring_y(B, material, cx, cz, y_front, r_in, r_out, depth, n=48):
    """An annulus facing +y (front at y_front), built from n quads around the circle."""
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        poly = [(r_in * math.cos(a0), r_in * math.sin(a0)), (r_out * math.cos(a0), r_out * math.sin(a0)),
                (r_out * math.cos(a1), r_out * math.sin(a1)), (r_in * math.cos(a1), r_in * math.sin(a1))]
        _extrude(B, material, poly, _y_plane(cx, cz), y_front - depth, y_front)


def _gear_poly(r, teeth, tooth=0.18):
    """Gear outline: `teeth` square-ish teeth of height r*tooth around a disc of radius r."""
    pts = []
    rt = r * (1 + tooth)
    for k in range(teeth):
        a = 2 * math.pi * k / teeth
        da = 2 * math.pi / teeth
        for (f, rr) in ((0.0, r), (0.18, r), (0.25, rt), (0.55, rt), (0.62, r)):
            pts.append((rr * math.cos(a + f * da), rr * math.sin(a + f * da)))
    return pts


def _gear(B, material, hub_mat, center, axis, r, teeth, depth, spokes=5):
    """Static decorative gear: toothed rim + spokes + hub. axis 'y' (faces +y) or 'x' (faces +x)."""
    cx, cy, cz = center
    if axis == "y":
        tw = _y_plane(cx, cz)
        w0, w1 = cy - depth / 2, cy + depth / 2
    else:
        tw = _x_plane(cy, cz)
        w0, w1 = cx - depth / 2, cx + depth / 2
    outer = _gear_poly(r, teeth)
    inner_r = r * 0.78
    n = len(outer)
    # rim: outer toothed outline down to an inner circle (quads between the two loops)
    inner = [(inner_r * math.cos(math.atan2(v, u)), inner_r * math.sin(math.atan2(v, u))) for (u, v) in outer]
    for k in range(n):
        k2 = (k + 1) % n
        _extrude(B, material, [inner[k], outer[k], outer[k2], inner[k2]], tw, w0, w1)
    for s in range(spokes):
        a = 2 * math.pi * s / spokes
        ca, sa = math.cos(a), math.sin(a)
        wdt = r * 0.09
        poly = [(-wdt * sa, wdt * ca), (inner_r * ca - wdt * sa, inner_r * sa + wdt * ca),
                (inner_r * ca + wdt * sa, inner_r * sa - wdt * ca), (wdt * sa, -wdt * ca)]
        _extrude(B, material, poly, tw, w0 + depth * 0.2, w1 - depth * 0.2)
    _extrude(B, hub_mat, _circle(r * 0.18, 16), tw, w0 - depth * 0.3, w1 + depth * 0.3)


def _arch_wall_y(B, material, x0, x1, y0, y1, z0, z1, holes, dz=0.5):
    """A wall slab along x (x0..x1, thickness y0..y1, z0..z1) with round-topped / round holes, built in
    horizontal rows. holes: (cx, z_bottom, half_width, z_spring, kind) with kind 'arch' (rectangle below z_spring,
    semicircle of radius half_width above it) or 'circle' (z_spring = centre z, half_width = radius)."""
    z = z0
    while z < z1 - 1e-6:
        zt = min(z1, z + dz)
        zm = (z + zt) / 2
        cuts = []
        for (cx, zb, hw, zs, kind) in holes:
            if kind == "arch":
                if zb <= zm <= zs:
                    cuts.append((cx - hw, cx + hw))
                elif zs < zm < zs + hw:
                    h = math.sqrt(max(0.0, hw * hw - (zm - zs) ** 2))
                    cuts.append((cx - h, cx + h))
            else:
                if abs(zm - zs) < hw:
                    h = math.sqrt(max(0.0, hw * hw - (zm - zs) ** 2))
                    cuts.append((cx - h, cx + h))
        cuts.sort()
        x = x0
        for (a, b) in cuts:
            if a > x + 1e-6:
                B.box(((x + a) / 2, (y0 + y1) / 2, (z + zt) / 2), (a - x, y1 - y0, zt - z), material)
            x = max(x, b)
        if x < x1 - 1e-6:
            B.box(((x + x1) / 2, (y0 + y1) / 2, (z + zt) / 2), (x1 - x, y1 - y0, zt - z), material)
        z = zt


def _arch_wall_x(B, material, y0, y1, x0, x1, z0, z1, holes, dz=0.5):
    """Same as _arch_wall_y for a wall running along y (thickness x0..x1); hole centres are y values."""
    z = z0
    while z < z1 - 1e-6:
        zt = min(z1, z + dz)
        zm = (z + zt) / 2
        cuts = []
        for (cy, zb, hw, zs, kind) in holes:
            if kind == "arch":
                if zb <= zm <= zs:
                    cuts.append((cy - hw, cy + hw))
                elif zs < zm < zs + hw:
                    h = math.sqrt(max(0.0, hw * hw - (zm - zs) ** 2))
                    cuts.append((cy - h, cy + h))
            else:
                if abs(zm - zs) < hw:
                    h = math.sqrt(max(0.0, hw * hw - (zm - zs) ** 2))
                    cuts.append((cy - h, cy + h))
        cuts.sort()
        y = y0
        for (a, b) in cuts:
            if a > y + 1e-6:
                B.box(((x0 + x1) / 2, (y + a) / 2, (z + zt) / 2), (x1 - x0, a - y, zt - z), material)
            y = max(y, b)
        if y < y1 - 1e-6:
            B.box(((x0 + x1) / 2, (y + y1) / 2, (z + zt) / 2), (x1 - x0, y1 - y, zt - z), material)
        z = zt


def _arch_fill_y(B, material, cx, y, zb, hw, zs, depth=0.2):
    """Fill a round-topped opening (glass, door) facing +y: rectangle + half disc."""
    B.box((cx, y, (zb + zs) / 2), (2 * hw, depth, zs - zb), material)
    half = [(hw * math.cos(math.pi * k / 16), hw * math.sin(math.pi * k / 16)) for k in range(17)]
    _extrude(B, material, half, _y_plane(cx, zs), y - depth / 2, y + depth / 2)


def _arch_fill_x(B, material, cy, x, zb, hw, zs, depth=0.2, face=1):
    B.box((x, cy, (zb + zs) / 2), (depth, 2 * hw, zs - zb), material)
    half = [(hw * math.cos(math.pi * k / 16), hw * math.sin(math.pi * k / 16)) for k in range(17)]
    _extrude(B, material, half, _x_plane(cy, zs, face), x - depth / 2, x + depth / 2)


def _pyramid(B, material, cx, cy, z0, half, h, sides=4, rot=math.pi / 4):
    """Square spire / pyramid roof (sides 4) or any n-sided cone."""
    B.cone((cx, cy, z0), half * math.sqrt(2) if sides == 4 else half, 0.0, h, material, sides=sides, rot=rot)


def _cobble_mat(name, c1="#b9ab97", c2="#d8cab2", mortar="#857a6c", scale=0.78, rough=0.85):
    """Cobblestones: Voronoi cells (per-stone tint) with dark mortar joints and a bevel bump. Object space, so a
    plane at the origin gets world-aligned stones about 1/scale studs across."""
    import bpy
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    try:
        b.inputs["Specular IOR Level"].default_value = 0.3
    except KeyError:
        pass
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale, scale * 1.25, scale)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    v1 = nt.nodes.new("ShaderNodeTexVoronoi")
    v1.voronoi_dimensions = "2D"
    v1.feature = "F1"
    v1.inputs["Randomness"].default_value = 0.75
    nt.links.new(mp.outputs["Vector"], v1.inputs["Vector"])
    v2 = nt.nodes.new("ShaderNodeTexVoronoi")
    v2.voronoi_dimensions = "2D"
    v2.feature = "DISTANCE_TO_EDGE"
    v2.inputs["Randomness"].default_value = 0.75
    nt.links.new(mp.outputs["Vector"], v2.inputs["Vector"])
    sc = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(v1.outputs["Color"], sc.inputs[0])
    tint = nt.nodes.new("ShaderNodeValToRGB")
    tint.color_ramp.elements[0].position = 0.0
    tint.color_ramp.elements[0].color = hexcol(c1)
    tint.color_ramp.elements[1].position = 1.0
    tint.color_ramp.elements[1].color = hexcol(c2)
    nt.links.new(sc.outputs[0], tint.inputs[0])
    joint = nt.nodes.new("ShaderNodeValToRGB")
    joint.color_ramp.elements[0].position = 0.035
    joint.color_ramp.elements[0].color = (0, 0, 0, 1)
    joint.color_ramp.elements[1].position = 0.07
    joint.color_ramp.elements[1].color = (1, 1, 1, 1)
    nt.links.new(v2.outputs["Distance"], joint.inputs[0])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    nt.links.new(joint.outputs[0], mix.inputs[0])
    mix.inputs[6].default_value = hexcol(mortar)
    nt.links.new(tint.outputs[0], mix.inputs[7])
    nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    bump_r = nt.nodes.new("ShaderNodeMapRange")
    bump_r.inputs["From Min"].default_value = 0.0
    bump_r.inputs["From Max"].default_value = 0.18
    nt.links.new(v2.outputs["Distance"], bump_r.inputs["Value"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.45
    bp.inputs["Distance"].default_value = 0.05
    nt.links.new(bump_r.outputs["Result"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def _plank_mat(name, c1="#9a6438", c2="#83532d", seam="#4a2f1a", width=1.0, axis="x"):
    """Wooden planks: long boards along `axis`, board-to-board tint variation, dark seams, a little grain."""
    import bpy
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.62
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    across = sep.outputs["Y"] if axis == "x" else sep.outputs["X"]
    along = sep.outputs["X"] if axis == "x" else sep.outputs["Y"]
    dv = nt.nodes.new("ShaderNodeMath")
    dv.operation = "DIVIDE"
    nt.links.new(across, dv.inputs[0])
    dv.inputs[1].default_value = width
    fl = nt.nodes.new("ShaderNodeMath")
    fl.operation = "FLOOR"
    nt.links.new(dv.outputs[0], fl.inputs[0])
    fr = nt.nodes.new("ShaderNodeMath")
    fr.operation = "FRACT"
    nt.links.new(dv.outputs[0], fr.inputs[0])
    # board tint: white noise per board index
    wn = nt.nodes.new("ShaderNodeTexWhiteNoise")
    wn.noise_dimensions = "1D"
    nt.links.new(fl.outputs[0], wn.inputs["W"])
    tint = nt.nodes.new("ShaderNodeValToRGB")
    tint.color_ramp.elements[0].color = hexcol(c1)
    tint.color_ramp.elements[1].color = hexcol(c2)
    nt.links.new(wn.outputs["Value"], tint.inputs[0])
    # grain: stretched noise along the board
    cmb = nt.nodes.new("ShaderNodeCombineXYZ")
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    nt.links.new(along, mul.inputs[0])
    mul.inputs[1].default_value = 0.15
    nt.links.new(mul.outputs[0], cmb.inputs["X"])
    mul2 = nt.nodes.new("ShaderNodeMath")
    mul2.operation = "MULTIPLY"
    nt.links.new(across, mul2.inputs[0])
    mul2.inputs[1].default_value = 6.0
    nt.links.new(mul2.outputs[0], cmb.inputs["Y"])
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 3.0
    nz.inputs["Detail"].default_value = 3.0
    nt.links.new(cmb.outputs[0], nz.inputs["Vector"])
    grain = nt.nodes.new("ShaderNodeMix")
    grain.data_type = "RGBA"
    grain.blend_type = "MULTIPLY"
    gr = nt.nodes.new("ShaderNodeMapRange")
    gr.inputs["From Min"].default_value = 0.3
    gr.inputs["From Max"].default_value = 0.7
    gr.inputs["To Min"].default_value = 0.0
    gr.inputs["To Max"].default_value = 0.35
    nt.links.new(nz.outputs["Fac"], gr.inputs["Value"])
    nt.links.new(gr.outputs["Result"], grain.inputs[0])
    nt.links.new(tint.outputs[0], grain.inputs[6])
    grain.inputs[7].default_value = hexcol("#5a3a20")
    # seams near the board edges
    sm = nt.nodes.new("ShaderNodeValToRGB")
    sm.color_ramp.elements[0].position = 0.0
    sm.color_ramp.elements[0].color = (0, 0, 0, 1)
    sm.color_ramp.elements[1].position = 0.06
    sm.color_ramp.elements[1].color = (1, 1, 1, 1)
    nt.links.new(fr.outputs[0], sm.inputs[0])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    nt.links.new(sm.outputs[0], mix.inputs[0])
    mix.inputs[6].default_value = hexcol(seam)
    nt.links.new(grain.outputs[2], mix.inputs[7])
    nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    return m


def _lights(points, color=(1.0, 0.8, 0.5), soft=0.8, shadow=True):
    """Point lights: [(x, y, z, energy)]."""
    import bpy
    out = []
    for (x, y, z, e) in points:
        L = bpy.data.lights.new("cq_light", "POINT")
        L.energy = e
        L.color = color
        L.shadow_soft_size = soft
        L.use_shadow = shadow
        ob = bpy.data.objects.new("cq_light", L)
        bpy.context.scene.collection.objects.link(ob)
        ob.location = (x, y, z)
        out.append(ob)
    return out


def _spot(loc, target, energy, color=(1.0, 0.85, 0.6), angle=40.0, soft=0.4):
    import bpy
    from mathutils import Vector
    L = bpy.data.lights.new("cq_spot", "SPOT")
    L.energy = energy
    L.color = color
    L.spot_size = math.radians(angle)
    L.spot_blend = 0.6
    L.shadow_soft_size = soft
    ob = bpy.data.objects.new("cq_spot", L)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    d = Vector(target) - Vector(loc)
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = d.to_track_quat("-Z", "Y")
    return ob


def _numeral_texts(cx, cy, cz, r, size, color, mirror=False, emit=0.0, roman=True):
    """12 hour numerals on a dial centred (cx, cy, cz) facing +y (mirror=True: seen from behind, facing -y).
    Hour h sits at screen angle 30h deg clockwise from the top; the camera at +y sees +x on its LEFT, so the
    3 o'clock numeral is at -x (front) / +x (back, mirrored)."""
    names = ("XII", "I", "II", "III", "IIII", "V", "VI", "VII", "VIII", "IX", "X", "XI") if roman else \
        tuple(str(h) for h in (12, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11))
    obs = []
    for h in range(12):
        a = math.radians(30 * h)
        sx, sz = math.sin(a), math.cos(a)
        if not mirror:
            loc = (cx - r * sx, cy, cz + r * sz)
            rot = (math.radians(90), 0, math.radians(180))
        else:
            loc = (cx + r * sx, cy, cz + r * sz)
            rot = (math.radians(90), 0, 0)                      # facing -y
        ob = K.text(names[h], loc, size * (0.82 if len(names[h]) >= 4 else 1.0), color, rot=rot, extrude=0.04,
                    emit=emit)
        obs.append(ob)                                          # mirror: reads backwards from +y, as from behind
    return obs


# ------------------------------------------------------------------ the set

TOWER_X, TOWER_Y0, TOWER_Y1 = 6.0, -42.0, -30.0     # shaft footprint x -6..6, y -42..-30 (front face y -30)
DIAL = (0.0, -29.6, 36.0)                           # dial centre (front surface y), radius 7.5, facing +y
DIAL_R = 7.5
BELL = (0.0, -36.0, 49.0)                           # where the bell prop hangs (left empty)
DOOR_Y = -2.0                                       # school doorway centre (y), sill z 1.5


def _house(B, x0, x1, y_front, depth, h, body, roof, trim, win, door_m, rng, face=-1, roof_kind="gable"):
    """Town house along x (x0..x1) with its front at y_front facing `face` (-1: toward -y)."""
    w = x1 - x0
    cx = (x0 + x1) / 2
    yb = y_front - face * depth / 2
    B.box((cx, yb, h / 2), (w, depth, h), body)
    B.box((cx, y_front + face * 0.05, 0.4), (w + 0.1, 0.3, 0.8), trim)                 # plinth
    B.box((cx, y_front + face * 0.1, h - 0.3), (w + 0.3, 0.5, 0.6), trim)              # cornice
    if roof_kind == "gable":
        steps = 4
        for k in range(steps):
            B.box((cx, yb, h + 0.6 + 1.2 * k), (w + 0.8 - k * (w / (steps + 1)), depth + 0.8, 1.2), roof)
    else:                                                                                # flat with parapet
        B.box((cx, yb, h + 0.6), (w + 0.4, depth + 0.4, 1.2), roof)
    B.box((cx + rng.uniform(-w / 4, w / 4), yb - face * depth / 4, h + 4.5), (1.4, 1.4, 4.0), trim)   # chimney
    n = max(1, int(w // 3.6))
    for row, z in enumerate((3.2, h * 0.68)):
        for k in range(n):
            x = x0 + (k + 0.5) * w / n
            if row == 0 and k == n // 2:
                B.box((x, y_front + face * 0.12, 2.0), (1.8, 0.2, 4.0), door_m)          # door
                B.box((x, y_front + face * 0.05, 4.25), (2.4, 0.3, 0.4), trim)
                continue
            B.box((x, y_front + face * 0.06, z), (2.0, 0.2, 2.4), trim)
            B.box((x, y_front + face * 0.14, z), (1.6, 0.12, 2.0), win)
            B.box((x, y_front + face * 0.25, z - 1.35), (2.3, 0.5, 0.3), trim)          # sill
            if row == 1 and rng.random() < 0.6:                                          # flower box
                B.box((x, y_front + face * 0.45, z - 1.75), (2.0, 0.7, 0.5), roof)


def _shopfront_x(B, y0, y1, x, h, body, trim, win, door_m, awn1, awn2, sign_m, upper_win):
    """A shop along y (y0..y1) whose facade is the plane x, facing -x (toward the plaza on the right side)."""
    cy = (y0 + y1) / 2
    w = y1 - y0
    B.box((x + 6.0, cy, h / 2), (12.0, w, h), body)
    B.box((x - 0.15, cy, h - 0.3), (0.6, w + 0.3, 0.6), trim)
    B.box((x - 0.1, cy, 0.4), (0.4, w + 0.1, 0.8), trim)
    B.box((x - 0.08, cy + w * 0.12, 3.0), (0.2, w * 0.55, 3.6), trim)                  # shop window frame
    B.box((x - 0.16, cy + w * 0.12, 3.0), (0.12, w * 0.5, 3.2), win)
    B.box((x - 0.12, cy - w * 0.33, 2.2), (0.2, 1.9, 4.4), door_m)                      # door
    for k in range(6):                                                                  # striped awning
        yy = y0 + 0.4 + (w - 0.8) * (k + 0.5) / 6
        B.box((x - 1.0, yy, 5.9), (2.2, (w - 0.8) / 6, 0.35), awn1 if k % 2 else awn2)
    B.box((x - 2.05, cy, 5.55), (0.15, w - 0.8, 0.5), awn2)
    B.box((x - 0.12, cy, 7.6), (0.25, w - 1.6, 1.6), sign_m)                            # sign board
    for k in range(2):                                                                  # upper windows
        yy = y0 + w * (0.28 + 0.44 * k)
        B.box((x - 0.06, yy, h - 4.2), (0.2, 2.2, 2.8), trim)
        B.box((x - 0.14, yy, h - 4.2), (0.12, 1.8, 2.4), upper_win)


def _shopfront_y(B, x0, x1, y, h, body, trim, win, door_m, awn1, awn2, sign_m, upper_win, depth=14.0):
    """A shop along x (x0..x1) with its facade at y facing +y (the far side of the road)."""
    cx = (x0 + x1) / 2
    w = x1 - x0
    B.box((cx, y - depth / 2, h / 2), (w, depth, h), body)
    B.box((cx, y + 0.15, h - 0.3), (w + 0.3, 0.6, 0.6), trim)
    B.box((cx, y + 0.1, 0.4), (w + 0.1, 0.4, 0.8), trim)
    B.box((cx - w * 0.12, y + 0.08, 3.0), (w * 0.55, 0.2, 3.6), trim)
    B.box((cx - w * 0.12, y + 0.16, 3.0), (w * 0.5, 0.12, 3.2), win)
    B.box((cx + w * 0.33, y + 0.12, 2.2), (1.9, 0.2, 4.4), door_m)
    for k in range(6):
        xx = x0 + 0.4 + (w - 0.8) * (k + 0.5) / 6
        B.box((xx, y + 1.0, 5.9), ((w - 0.8) / 6, 2.2, 0.35), awn1 if k % 2 else awn2)
    B.box((cx, y + 2.05, 5.55), (w - 0.8, 0.15, 0.5), awn2)
    B.box((cx, y + 0.12, 7.6), (w - 1.6, 0.25, 1.6), sign_m)
    rows = max(1, int((h - 9.0) // 4.5))
    for r in range(rows):
        for k in range(2):
            xx = x0 + w * (0.28 + 0.44 * k)
            zz = 10.5 + r * 4.5
            B.box((xx, y + 0.06, zz), (2.2, 0.2, 2.8), trim)
            B.box((xx, y + 0.14, zz), (1.8, 0.12, 2.4), upper_win)


def _lamp_post(B, x, y, pole, glass, base_h=0.0):
    """Victorian street lamp: fluted base, thin pole, crossbar, lantern head (emissive glass)."""
    B.box((x, y, base_h + 0.6), (0.9, 0.9, 1.2), pole)
    B.cone((x, y, base_h + 1.2), 0.32, 0.2, 7.0, pole, sides=8)
    B.box((x, y, base_h + 8.1), (0.5, 0.5, 0.4), pole)
    B.box((x, y, base_h + 8.9), (1.1, 1.1, 1.3), glass)
    B.box((x, y, base_h + 9.65), (1.4, 1.4, 0.25), pole)
    B.cone((x, y, base_h + 9.75), 0.7, 0.05, 0.7, pole, sides=4, rot=math.pi / 4)
    for dx, dy in ((0.55, 0.55), (-0.55, 0.55), (0.55, -0.55), (-0.55, -0.55)):
        B.box((x + dx, y + dy, base_h + 8.9), (0.1, 0.1, 1.3), pole)


def _bench(B, x, y, yaw, wood, iron):
    """Park bench; the sitter faces yaw (actor convention: yaw 0 faces +y, forward = (-sin yaw, cos yaw))."""
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

    def P(u, v):                       # local (u along the seat, v = forward) -> world
        return x + u * c - v * s, y + u * s + v * c

    for u in (-1.9, 1.9):                                   # iron legs / arm rests
        px, py = P(u, -0.1)
        B.box((px, py, 0.8), (0.25, 1.4, 1.6), iron, yaw)
        px, py = P(u, -0.9)
        B.box((px, py, 1.9), (0.25, 0.25, 2.2), iron, yaw)
    px, py = P(0, 0.0)
    B.box((px, py, 1.55), (4.4, 1.4, 0.22), wood, yaw)     # seat
    px, py = P(0, -0.85)
    B.box((px, py, 2.4), (4.4, 0.2, 0.5), wood, yaw)       # back slats
    B.box((px, py, 3.05), (4.4, 0.2, 0.5), wood, yaw)


def _tree(B, x, y, s, leaf, leaf2, trunk, rng):
    """Round blocky tree (two-tone canopy)."""
    B.cone((x, y, 0), 0.45 * s, 0.35 * s, 3.4 * s, trunk, 6)
    for k in range(3):
        ox, oy = rng.uniform(-0.9, 0.9) * s, rng.uniform(-0.9, 0.9) * s
        z = (3.0 + k * 1.25) * s
        r = (2.6 - k * 0.5) * s
        m = leaf if k % 2 == 0 else leaf2
        B.cone((x + ox, y + oy, z), r, r * 0.92, 1.35 * s, m, 9, rng.uniform(0, 1))
        B.cone((x + ox, y + oy, z + 1.35 * s), r * 0.92, r * 0.35, 1.1 * s, m, 9, rng.uniform(0, 1))


def _bunting(B, p0, p1, sag, cols, rope, n=None):
    """A string of triangular pennants from p0 to p1 (x, y, z), sagging in the middle."""
    x0, y0, z0 = p0
    x1, y1, z1 = p1
    L = math.dist((x0, y0), (x1, y1))
    n = n or max(4, int(L / 1.3))
    yaw = math.degrees(math.atan2(y1 - y0, x1 - x0))
    for k in range(n + 1):
        u = k / n
        x, y = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
        z = z0 + (z1 - z0) * u - sag * 4 * u * (1 - u)
        B.box((x, y, z), (L / n + 0.05, 0.08, 0.08), rope, yaw)
        if 0 < k < n:
            c = cols[k % len(cols)]
            # pennant: a thin downward-pointing wedge (3 stacked boxes getting narrower)
            for j, (wd, dz) in enumerate(((0.75, 0.2), (0.5, 0.55), (0.25, 0.85))):
                B.box((x, y, z - dz), (wd, 0.05, 0.36), c, yaw)


def build(rng, lk):
    name = lk.get("name")
    night = name == "night" or bool(lk.get("night"))
    dusk = name == "dusk"

    # ---------------------------------------------------------- ground
    plane("cq_grass", -800, -800, 800, 800, 0.0, S.grass_mat("cq_grass"))
    cob = _cobble_mat("cq_cobble", "#968b7d", "#b0a491", "#655c52") if night else _cobble_mat("cq_cobble")
    cob_dark = _cobble_mat("cq_cobble_b", "#a59684", "#bfae97", "#776c5f", scale=0.9)
    concrete = S.concrete_mat("cq_walk", "#d6d0c8")
    asphalt = S.asphalt_mat("cq_road")
    curb = mat("cq_curb", "#d9d4cc", 0.8)
    yellow, white = mat("cq_yline", "#f2c230", 0.6), mat("cq_wline", "#f4f4f2", 0.55)
    G = Batch("cq_ground")
    G.box((0, 4.75, 0.06), (40.0, 34.5, 0.12), cob)                     # plaza x -20..20, y -12.5..22
    G.box((0, -28.0, 0.06), (16.0, 4.0, 0.12), cob_dark)                 # tower forecourt
    G.box((0, -13.75, 0.1), (600.0, 2.5, 0.2), concrete)                 # near sidewalk y -15..-12.5
    G.box((0, -15.05, 0.12), (600.0, 0.3, 0.24), curb)
    G.box((0, -20.0, 0.03), (600.0, 10.0, 0.06), asphalt)                # road y -25..-15
    G.box((0, -19.85, 0.07), (600.0, 0.22, 0.02), yellow)
    G.box((0, -20.15, 0.07), (600.0, 0.22, 0.02), yellow)
    for k in range(-30, 31):
        if abs(k * 8.0) > 5:
            G.box((k * 8.0, -15.9, 0.07), (3.6, 0.22, 0.02), white)
            G.box((k * 8.0, -24.1, 0.07), (3.6, 0.22, 0.02), white)
    for k in range(7):                                                   # zebra crossing to the tower
        G.box((-3.6 + k * 1.2, -20.0, 0.075), (0.7, 9.0, 0.02), white)
    G.box((0, -26.25, 0.1), (600.0, 2.5, 0.2), concrete)                 # far sidewalk y -27.5..-25
    G.box((0, -24.95, 0.12), (600.0, 0.3, 0.24), curb)
    joint = mat("cq_joint", "#aaa49b", 0.9)
    for k in range(-75, 76):                                             # sidewalk joints
        G.box((k * 4.0, -13.75, 0.205), (0.1, 2.5, 0.01), joint)
        G.box((k * 4.0, -26.25, 0.205), (0.1, 2.5, 0.01), joint)
        G.box((k * 4.0, 23.25, 0.205), (0.1, 2.5, 0.01), joint)
        G.box((k * 4.0, 32.5, 0.205), (0.1, 3.0, 0.01), joint)
    # behind the camera: sidewalk y 22..24.5, a back street y 24.5..31, sidewalk y 31..34, houses from y 34
    # (a wide camera from +y sits around y 25..30: open street, never inside a house)
    G.box((0, 23.25, 0.1), (600.0, 2.5, 0.2), concrete)
    G.box((0, 24.55, 0.12), (600.0, 0.3, 0.24), curb)
    G.box((0, 27.75, 0.03), (600.0, 6.5, 0.06), asphalt)
    for k in range(-30, 31):
        G.box((k * 8.0, 27.75, 0.07), (3.6, 0.22, 0.02), white)
    G.box((0, 32.5, 0.1), (600.0, 3.0, 0.2), concrete)
    G.box((0, 30.95, 0.12), (600.0, 0.3, 0.24), curb)
    G.build(shadows=False)

    # ---------------------------------------------------------- materials
    brick = _brick_mat("cq_brick", "#b5583f", "#a34c35", "#e6d6c6", scale=0.55)
    stone = mat("cq_stone", "#eadfc8", 0.8)
    stone2 = mat("cq_stone2", "#cfc1a3", 0.85)
    copper = mat("cq_copper", "#56a493", 0.5)
    copper_d = mat("cq_copper_d", "#3f8273", 0.55)
    iron = mat("cq_iron", "#2c2f35", 0.45)
    brass = mat("cq_brass", "#d1a64c", 0.32, spec=0.7)
    wood = mat("cq_door", "#7a4a2b", 0.6)
    gold = mat("cq_gold", "#e7b93e", 0.35, spec=0.7)
    if night:
        win = emit_mat("cq_win_night", "#ffd98a", 2.6)
        win_cool = emit_mat("cq_win_night2", "#ffe2a8", 2.0)
    elif dusk:
        win = emit_mat("cq_win_dusk", "#ffd08a", 1.3)
        win_cool = emit_mat("cq_win_dusk2", "#ffe0b0", 0.9)
    else:
        win = mat("cq_win", "#8ec3e6", 0.12, emit=0.25, spec=0.8)
        win_cool = mat("cq_win2", "#a9d3ee", 0.12, emit=0.2, spec=0.8)

    # ---------------------------------------------------------- the clock tower (across the road)
    T = Batch("cq_tower")
    x0, x1, y0, y1 = -TOWER_X, TOWER_X, TOWER_Y0, TOWER_Y1
    cy = (y0 + y1) / 2
    T.box((0, cy, 0.8), (13.2, 13.2, 1.6), stone2)                       # plinth
    # shaft z 1.6..26 with the arched door and windows on the front, plain sides
    _arch_wall_y(T, brick, x0, x1, y1 - 1.2, y1, 1.6, 26.0,
                 [(0.0, 1.6, 2.2, 6.2, "arch"), (0.0, 10.0, 1.0, 13.0, "arch"), (0.0, 17.0, 1.0, 20.0, "arch")])
    T.box((0, cy - 0.6, 13.8), (12.0, 10.8, 24.4), brick)                # body behind the front slab
    _arch_fill_y(T, wood, 0.0, y1 - 0.75, 1.6, 2.2, 6.2, depth=0.4)      # tower door (closed)
    T.box((0, y1 - 0.5, 4.5), (0.12, 0.2, 5.6), iron)
    for zb, zs in ((10.0, 13.0), (17.0, 20.0)):
        _arch_fill_y(T, win_cool if not night else win, 0.0, y1 - 0.9, zb, 1.0, zs, depth=0.2)
        T.box((0, y1 + 0.15, zb - 0.25), (3.0, 0.6, 0.4), stone)
    for sx in (-1, 1):                                                   # corner quoins
        for k in range(12):
            z = 2.4 + k * 2.0
            w = 1.5 if k % 2 else 1.0
            T.box((sx * (TOWER_X - w / 2 + 0.06), y1 + 0.06, z), (w + 0.12, 0.3, 0.9), stone)
            T.box((sx * (TOWER_X + 0.06), y1 - w / 2, z), (0.3, w + 0.12, 0.9), stone)
    for z in (9.0, 16.0):                                                # string courses
        T.box((0, cy, z), (12.5, 12.5, 0.45), stone)
    T.box((0, cy, 26.0), (13.0, 13.0, 0.8), stone)                       # cornice under the clock stage
    for sx in (-1, 1):                                                   # corbels carrying the wider clock stage
        for k in range(4):
            T.box((sx * (6.4 + 0.75 * k), y1 + 0.2, 26.3 + 0.3 * k), (0.9, 0.9, 0.5), stone)
            T.box((sx * (6.4 + 0.75 * k), cy, 26.3 + 0.3 * k), (0.9, 12.4, 0.5), stone)
    # clock stage z 26.5..45: wider than the shaft (x +-9.4), brick face at y -30.0, the dial standing in front
    CS = 9.4
    T.box((0, -36.15, 35.75), (2 * CS, 12.3, 18.5), brick)
    for sx in (-1, 1):                                                   # stone pilasters at the corners
        T.box((sx * (CS - 0.35), -29.8, 35.75), (0.7, 0.5, 18.5), stone)
    T.box((0, cy, 27.0), (2 * CS + 0.6, 13.2, 1.0), stone)
    T.box((0, cy, 45.0), (2 * CS + 0.8, 13.4, 1.0), stone)               # cornice over the clock stage
    for sx in (-1, 1):                                                   # side dials (plain) on the side faces
        _extrude(T, stone, _circle(5.6, 32), _x_plane(cy, 35.6, sx), sx * CS - 0.05, sx * CS + sx * 0.3)
    # belfry z 45.5..53.5: four corner piers, arches on every side, empty inside
    for sx in (-1, 1):
        for sy in (-1, 1):
            T.box((sx * 5.2, cy + sy * 5.2, 49.5), (2.4, 2.4, 8.0), brick)
            T.box((sx * 5.2, cy + sy * 5.2, 49.5), (2.6, 2.6, 0.35), stone)
    T.box((0, cy, 45.75), (13.0, 13.0, 0.5), stone2)                     # belfry floor / sills
    for face in (-1, 1):                                                 # arch tops (front/back)
        _arch_wall_y(T, brick, -4.0, 4.0, cy + face * 6.2 - 0.6, cy + face * 6.2 + 0.6, 50.5, 53.5,
                     [(0.0, 45.0, 3.8, 50.2, "arch")], dz=0.35)
        _arch_wall_x(T, brick, cy - 4.0, cy + 4.0, face * 6.2 - 0.6, face * 6.2 + 0.6, 50.5, 53.5,
                     [(cy, 45.0, 3.8, 50.2, "arch")], dz=0.35)
        T.box((0, cy + face * 6.25, 46.6), (8.0, 1.0, 1.2), stone)       # parapet rails between the piers
        T.box((face * 6.25, cy, 46.6), (1.0, 8.0, 1.2), stone)
    T.box((0, cy, 53.9), (13.6, 13.6, 0.8), stone)                       # belfry cornice
    T.box((0, cy, 54.6), (12.4, 12.4, 0.6), copper_d)
    for sx in (-1, 1):                                                   # little corner pinnacles
        for sy in (-1, 1):
            T.cone((sx * 5.8, cy + sy * 5.8, 54.9), 0.7, 0.0, 3.2, copper, sides=4, rot=math.pi / 4)
    _pyramid(T, copper, 0.0, cy, 54.9, 5.9, 12.5)                        # spire
    T.box((0, cy, 67.6), (1.6, 1.6, 1.0), copper_d)
    T.box((0, cy, 69.6), (0.18, 0.18, 4.0), iron)                        # weather vane
    T.box((0, cy, 70.6), (3.2, 0.12, 0.12), iron)
    T.box((0, cy, 70.6), (0.12, 3.2, 0.12), iron)
    T.box((0.6, cy, 72.4), (2.8, 0.1, 0.5), gold)                        # arrow + rooster-ish flag
    T.cone((2.0, cy, 72.15), 0.45, 0.0, 0.5, gold, sides=3)
    T.box((-0.9, cy, 72.55), (0.9, 0.1, 1.0), gold)
    T.box((0, cy, 71.6), (0.35, 0.35, 0.35), gold)
    # lanterns either side of the tower door
    for sx in (-1, 1):
        T.box((sx * 3.4, y1 + 0.45, 5.4), (0.7, 0.7, 1.0), win)
        T.box((sx * 3.4, y1 + 0.45, 6.05), (0.9, 0.9, 0.25), iron)
    T.build()

    # ---------------------------------------------------------- the dial (front of the clock stage)
    dial_m = mat("cq_dial", "#fbf2d8", 0.45, emit=(1.0 if night else (0.45 if dusk else 0.12)))
    if night or dusk:
        dial_m["no_haze"] = True
    ink = mat("cq_ink", "#231d19", 0.55)
    D = Batch("cq_dial")
    dx, dy, dz = DIAL
    _disc_y(D, dial_m, dx, dz, dy, DIAL_R, 0.5, n=64)                   # front surface at y -29.6 (back in the wall)
    _ring_y(D, brass, dx, dz, dy + 0.3, DIAL_R - 0.05, DIAL_R + 0.75, 0.55, n=64)
    _ring_y(D, ink, dx, dz, dy + 0.04, 6.55, 6.75, 0.08, n=64)          # inner chapter ring
    for k in range(60):                                                  # minute ticks (between the rings)
        a = math.radians(6 * k)
        big = k % 5 == 0
        r0, r1 = (6.75, 7.35) if big else (6.95, 7.3)
        w = 0.26 if big else 0.1
        rm = (r0 + r1) / 2
        x, z = dx - rm * math.sin(a), dz + rm * math.cos(a)
        poly = [(-w / 2, -(r1 - r0) / 2), (w / 2, -(r1 - r0) / 2), (w / 2, (r1 - r0) / 2), (-w / 2, (r1 - r0) / 2)]
        ca, sa = math.cos(-a), math.sin(-a)
        rp = [(u * ca - v * sa, u * sa + v * ca) for (u, v) in poly]
        _extrude(D, ink, rp, _y_plane(x, z), dy, dy + 0.06)
    D.build()
    _numeral_texts(dx, dy + 0.06, dz, 5.4, 1.55, "#231d19")

    # ---------------------------------------------------------- buildings beside the tower (far side of the road)
    F = Batch("cq_farside")
    palette = [("#f2d7a7", "#7a3b2e"), ("#cfe0ef", "#2f4f7a"), ("#f3b8a2", "#5b3a29"), ("#d9e8c8", "#3f6b3a"),
               ("#efe4f5", "#5d3a7a"), ("#fde68a", "#8a4b1f")]
    trim = mat("cq_trim", "#fbf7ef", 0.6)
    door_m = mat("cq_doors", "#5a3420", 0.55)
    signs = []
    # town hall left of the tower (columns, pediment)
    hall = mat("cq_hall", "#e9e2d2", 0.75)
    F.box((-19.0, -38.0, 9.0), (22.0, 14.0, 18.0), hall)
    F.box((-19.0, -31.0, 18.6), (23.0, 0.8, 1.2), trim)
    for k in range(6):
        F.cone((-28.0 + k * 3.6, -30.6, 1.0), 0.75, 0.65, 13.5, trim, sides=10)
        F.box((-28.0 + k * 3.6, -30.6, 0.5), (1.9, 1.9, 1.0), trim)
        F.box((-28.0 + k * 3.6, -30.6, 15.0), (1.9, 1.9, 0.8), trim)
    F.box((-19.0, -30.6, 15.8), (21.0, 2.2, 0.9), trim)
    for k in range(5):                                                   # stepped pediment
        F.box((-19.0, -30.8, 16.7 + k * 0.7), (20.0 - k * 4.2, 1.6, 0.7), hall)
    F.box((-19.0, -31.05, 0.6), (21.0, 3.0, 1.2), stone2)                # steps
    F.box((-19.0, -32.2, 6.0), (3.6, 0.3, 7.0), door_m)
    for k in (-2, -1, 1, 2):
        F.box((-19.0 + k * 3.6, -31.1, 7.5), (1.8, 0.2, 4.0), win)
    signs.append(("TOWN HALL", (-19.0, -30.45, 15.8), 1.1, "#3b3326", 0))
    # shop row to the right of the tower, more buildings beyond
    shop_specs = [(8.5, 17.5, 15.0, 0), (18.0, 27.0, 17.5, 1), (27.5, 36.5, 14.0, 2), (37.0, 48.0, 19.0, 3),
                  (-41.0, -31.0, 16.0, 4), (-52.0, -41.5, 13.5, 5), (48.5, 60.0, 15.0, 1), (-63.0, -52.5, 18.0, 2)]
    shop_names = {0: "CAFE", 1: "BOOKS", 2: "TOYS", 3: "HOTEL", 4: "BANK", 5: "PIZZA"}
    for (a, b, h, ci) in shop_specs:
        body_c, accent = palette[ci % len(palette)]
        body = mat("cq_fs_body%d" % ci, body_c, 0.8)
        acc = mat("cq_fs_acc%d" % ci, accent, 0.6)
        awn = mat("cq_awn_w", "#ffffff", 0.7)
        _shopfront_y(F, a, b, -31.0, h, body, trim, win, door_m, acc, awn, acc, win_cool)
        F.box(((a + b) / 2, -38.0, h + 0.5), (b - a + 0.4, 14.4, 1.0), acc)
        if ci in shop_names and abs((a + b) / 2) < 50:
            signs.append((shop_names[ci], ((a + b) / 2, -30.7, 7.6), 0.9, "#ffffff", 0))
    F.build()

    # ---------------------------------------------------------- the school (screen-right, facade at x -20 facing +x)
    SC = Batch("cq_school")
    sch = mat("cq_school", "#f3e1b0", 0.8)
    sch_trim = mat("cq_school_trim", "#ffffff", 0.55)
    sch_blue = mat("cq_school_blue", "#2f5fb3", 0.55)
    XF = -20.0
    SY0, SY1, SH = -14.0, 10.0, 21.0
    _arch_wall_x(SC, sch, SY0, SY1, XF - 1.0, XF, 0.0, SH,
                 [(DOOR_Y, 1.5, 3.0, 9.5, "arch")] +
                 [(y, 4.0, 1.25, 7.0, "arch") for y in (-11.0, -7.5, 3.5, 7.0)] +
                 [(y, 12.5, 1.25, 16.0, "arch") for y in (-11.0, -7.5, -3.8, -0.2, 3.5, 7.0)], dz=0.5)
    SC.box((XF - 13.0, (SY0 + SY1) / 2, SH / 2), (24.0, SY1 - SY0, SH), sch)          # building body behind
    SC.box((XF + 0.2, (SY0 + SY1) / 2, SH + 0.4), (1.4, SY1 - SY0 + 1.0, 0.8), sch_trim)
    SC.box((XF + 0.15, (SY0 + SY1) / 2, 11.0), (0.5, SY1 - SY0, 0.5), sch_trim)        # floor band
    SC.box((XF + 0.1, (SY0 + SY1) / 2, 0.5), (0.4, SY1 - SY0, 1.0), sch_trim)
    for (y, zb, zs) in [(y, 4.0, 7.0) for y in (-11.0, -7.5, 3.5, 7.0)] + \
            [(y, 12.5, 16.0) for y in (-11.0, -7.5, -3.8, -0.2, 3.5, 7.0)]:
        _arch_fill_x(SC, win, y, XF - 0.7, zb, 1.25, zs, depth=0.15)
        SC.box((XF + 0.25, y, zb - 0.25), (0.6, 3.0, 0.4), sch_trim)
    # doorway frame (no leaves), steps, the lit hallway behind
    SC.box((XF + 0.15, DOOR_Y - 3.4, 5.5), (0.5, 0.8, 8.0), sch_trim)
    SC.box((XF + 0.15, DOOR_Y + 3.4, 5.5), (0.5, 0.8, 8.0), sch_trim)
    for k in range(3):                                                   # steps x -20..-17 up to the sill (1.5)
        SC.box((XF + 2.5 - k * 1.0, DOOR_Y, 0.25 + 0.25 * k), (1.0, 9.0, 0.5 + 0.5 * k), stone2)
    SC.box((XF - 0.5, DOOR_Y, 0.75), (1.0, 6.0, 1.5), stone2)
    hallf = mat("cq_hall_floor", "#d9e4f0", 0.25)
    SC.box((XF - 4.0, DOOR_Y, 1.45), (7.0, 10.0, 0.1), hallf)
    SC.box((XF - 7.6, DOOR_Y, 6.0), (0.3, 10.0, 9.0), mat("cq_hall_wall", "#bfe3d6", 0.8))
    lock = mat("cq_lockers", "#3b82c4", 0.5)
    for k in range(5):
        SC.box((XF - 7.2, DOOR_Y - 3.2 + k * 1.6, 4.6), (0.6, 1.45, 5.6), lock)
    SC.box((XF - 7.3, DOOR_Y, 9.0), (0.2, 6.0, 1.2), mat("cq_banner", "#f97316", 0.6))
    SC.box((XF - 4.0, DOOR_Y, 10.4), (7.0, 10.0, 0.3), mat("cq_hall_ceil", "#f2f2f0", 0.8))
    SC.box((XF - 4.0, DOOR_Y, 10.2), (3.0, 0.8, 0.1), emit_mat("cq_hall_lamp", "#fff6e0", 3.0))
    # side wall toward the camera (y = 10) with windows, and the roof
    for k in range(4):
        for z in (5.5, 14.2):
            SC.box((XF - 4.0 - k * 5.5, SY1 + 0.08, z), (2.6, 0.2, 3.2), sch_trim)
            SC.box((XF - 4.0 - k * 5.5, SY1 + 0.15, z), (2.2, 0.12, 2.8), win)
    SC.box((XF - 13.0, (SY0 + SY1) / 2, SH + 1.0), (25.0, SY1 - SY0 + 1.0, 1.2), sch_blue)
    SC.box((XF - 6.0, DOOR_Y, SH + 3.0), (5.0, 5.0, 4.0), sch_trim)                   # little bell cupola
    SC.cone((XF - 6.0, DOOR_Y, SH + 5.0), 3.6, 0.0, 3.2, sch_blue, sides=4, rot=math.pi / 4)
    SC.box((XF + 0.35, DOOR_Y, 11.8), (0.3, 11.0, 1.8), sch_blue)                      # SCHOOL sign board
    SC.build()
    signs.append(("SCHOOL", (XF + 0.55, DOOR_Y, 11.8), 1.25, "#ffffff", 90))
    # point light in the hallway so the doorway reads as a lit room, never a void
    _lights([(XF - 3.5, DOOR_Y, 7.5, 260.0 if not night else 420.0)], color=(1.0, 0.95, 0.85), soft=1.5)

    # ---------------------------------------------------------- the shops (screen-left, facades at x +20 facing -x)
    SH_ = Batch("cq_shops")
    shops = [(-14.0, -6.0, 15.5, "#c7d2fe", "#3730a3", "CLOCKS"), (-6.0, 2.0, 13.5, "#fde2c4", "#b45309", "BAKERY"),
             (2.0, 10.0, 16.5, "#fbcfe8", "#be185d", "FLOWERS")]
    awn_w = mat("cq_awn_white", "#ffffff", 0.7)
    for (a, b, h, bc, ac, label) in shops:
        body = mat("cq_shop_" + bc, bc, 0.8)
        acc = mat("cq_shopacc_" + ac, ac, 0.6)
        _shopfront_x(SH_, a, b, 20.0, h, body, trim, win, door_m, acc, awn_w, acc, win_cool)
        SH_.box((26.0, (a + b) / 2, h + 0.5), (12.4, b - a + 0.4, 1.0), acc)
        if label:
            signs.append((label, (19.75, (a + b) / 2, 7.6), 0.85, "#ffffff", -90))
    for k in range(2):                                                   # flower shop side wall (y 10, faces +y)
        for z in (4.0, 11.5):
            SH_.box((23.5 + k * 5.0, 10.08, z), (2.6, 0.2, 3.0), trim)
            SH_.box((23.5 + k * 5.0, 10.15, z), (2.2, 0.12, 2.6), win)
    # a big clock hanging outside the clock shop (bracket + small dial)
    SH_.box((18.6, -12.6, 9.6), (2.8, 0.25, 0.25), iron)
    _extrude(SH_, brass, _circle(1.05, 24), _x_plane(-12.6, 8.4, -1), 17.35, 17.55)
    _extrude(SH_, dial_m, _circle(0.85, 24), _x_plane(-12.6, 8.4, -1), 17.25, 17.36)
    SH_.box((17.22, -12.6, 8.65), (0.05, 0.1, 0.55), ink)
    SH_.box((17.22, -12.4, 8.4), (0.05, 0.45, 0.08), ink)
    SH_.build()

    # ---------------------------------------------------------- houses behind the camera (fronts at y 34 facing -y)
    Hh = Batch("cq_houses")
    hcols = ["#f4d58d", "#9fd3e6", "#f2a7a0", "#c9e4a6", "#e8d1f2", "#ffd6a5", "#bde0fe", "#ffffff"]
    rcols = ["#b5452f", "#3f5f8a", "#6b4a2f", "#2f6b4a", "#8a3b5e"]
    x = -70.0
    k = 0
    while x < 70.0:
        w = rng.uniform(8.0, 12.0)
        h = rng.uniform(11.0, 16.0)
        body = mat("cq_house%d" % (k % len(hcols)), hcols[k % len(hcols)], 0.8)
        roof = mat("cq_roof%d" % (k % len(rcols)), rcols[(k * 3) % len(rcols)], 0.7)
        _house(Hh, x, x + w, 34.0, 11.0, h, body, roof, trim, win, door_m, rng, face=-1,
               roof_kind="gable" if k % 3 else "flat")
        x += w + 0.4
        k += 1
    # side streets: houses along the far left and right, beyond the school and the shops
    for (yy0, yy1, side) in ((-14.0, 14.0, -1), (-14.0, 14.0, 1)):
        y = yy0
        while y < yy1:
            w = rng.uniform(8.0, 11.0)
            h = rng.uniform(12.0, 17.0)
            body = mat("cq_house_s%d" % (k % len(hcols)), hcols[k % len(hcols)], 0.8)
            xx = side * 52.0
            Hh.box((xx, y + w / 2, h / 2), (12.0, w, h), body)
            Hh.box((xx, y + w / 2, h + 0.6), (12.8, w + 0.4, 1.2), mat("cq_roof_s", rcols[k % len(rcols)], 0.7))
            y += w + 0.5
            k += 1
    Hh.build()

    # ---------------------------------------------------------- plaza dressing (outside x -13..13, y -12..11)
    # Free-standing pieces near the stage are each their own occluder: hidden on any frame where they would stand
    # between the camera and the actors (or hold the camera inside them).
    Dd = Batch("cq_dressing")
    pole = mat("cq_pole", "#20352d", 0.45)
    lamp_glass = emit_mat("cq_lamp_glass", "#ffe7a6", 6.0 if night else (3.0 if dusk else 0.9))
    lamps = [(-16.2, -11.6), (16.9, -7.0), (-16.2, 12.0), (16.2, 12.6), (-30.0, -27.1), (30.0, -27.1),
             (-8.5, -27.1), (8.5, -27.1), (-24.0, 23.9), (24.0, 23.9)]   # lanes y -14.6, -25.9, 16.6 stay free
    for i, (lx, ly) in enumerate(lamps):
        if i < 4:
            L = Batch("cq_lamp%d" % i)
            _lamp_post(L, lx, ly, pole, lamp_glass, base_h=0.12)
            S.occluder(L.build(), pad=0.1)
        else:
            _lamp_post(Dd, lx, ly, pole, lamp_glass, base_h=0.12)
    bench_wood = mat("cq_bench_wood", "#a86a3c", 0.6)
    for i, (bx, by) in enumerate(((-17.6, 6.2), (-17.6, -9.0))):    # by the school, the sitter faces +x
        Bn = Batch("cq_bench%d" % i)
        _bench(Bn, bx, by, -90, bench_wood, pole)
        S.occluder(Bn.build(), pad=0.1)
    planter = mat("cq_planter", "#8a7a66", 0.8)
    soil = mat("cq_soil", "#4b3826", 0.95)
    flowers = [mat("cq_fl%d" % i, c, 0.7) for i, c in enumerate(("#ff5d8f", "#ffd23f", "#b388ff", "#ff8c42",
                                                                     "#ffffff"))]
    leaf, leaf2 = mat("cq_leaf", "#3e9b44", 0.85), mat("cq_leaf2", "#57b947", 0.85)
    trunk = mat("cq_trunk", "#76492b", 0.85)
    for i, (px, py, tree) in enumerate(((-18.2, 13.8, True), (18.4, 13.8, True), (-15.0, 14.6, False),
                                        (14.6, 14.8, False), (17.5, 1.0, False), (-17.0, 19.5, True),
                                        (17.0, 19.5, True))):
        Pl = Batch("cq_planter%d" % i)
        if tree:
            Pl.box((px, py, 0.6), (3.2, 3.2, 1.2), planter)
            Pl.box((px, py, 1.25), (2.8, 2.8, 0.1), soil)
            _tree(Pl, px, py, 1.2, leaf, leaf2, trunk, rng)
        else:
            Pl.box((px, py, 0.55), (2.6, 1.4, 1.1), planter)
            for j in range(7):
                Pl.box((px - 1.0 + j * 0.33, py + rng.uniform(-0.4, 0.4), 1.25), (0.3, 0.3, 0.3), rng.choice(flowers))
                Pl.box((px - 1.0 + j * 0.33, py + rng.uniform(-0.4, 0.4), 1.05), (0.35, 0.35, 0.25), leaf)
        S.occluder(Pl.build(), pad=0.1)
    # fountain (screen-left, in front of the flower shop)
    fx, fy = 15.6, 6.5
    Fo = Batch("cq_fountain")
    basin = mat("cq_basin", "#d8cfc0", 0.7)
    water = mat("cq_water", "#4fb3e8", 0.05, emit=0.08, spec=0.9)
    Fo.cone((fx, fy, 0.1), 2.6, 2.6, 1.1, basin, sides=20)
    Fo.cone((fx, fy, 0.1), 2.25, 2.25, 1.0, water, sides=20)
    Fo.cone((fx, fy, 1.0), 0.45, 0.4, 2.0, basin, sides=10)
    Fo.cone((fx, fy, 2.9), 1.2, 1.3, 0.4, basin, sides=14)
    Fo.cone((fx, fy, 3.0), 1.0, 1.0, 0.32, water, sides=14)
    Fo.cone((fx, fy, 3.3), 0.25, 0.15, 0.9, water, sides=8)
    spray = mat("cq_spray", "#dff3ff", 0.1, emit=0.25)
    for j in range(8):
        a = 2 * math.pi * j / 8
        Fo.box((fx + 1.4 * math.cos(a), fy + 1.4 * math.sin(a), 2.2), (0.12, 0.12, 1.6), spray)
    S.occluder(Fo.build(), pad=0.1)
    # bus stop (plaza side, shelter x 10.5..15.5, y -13.8..-12, open toward +y; not an occluder: people sit in it)
    glass_m = mat("cq_shelter", "#3a7fbf", 0.4)
    Dd.box((10.6, -13.75, 3.9), (0.22, 0.22, 7.6), pole)
    Dd.box((15.4, -13.75, 3.9), (0.22, 0.22, 7.6), pole)
    Dd.box((10.6, -12.2, 3.9), (0.22, 0.22, 7.6), pole)
    Dd.box((15.4, -12.2, 3.9), (0.22, 0.22, 7.6), pole)
    Dd.box((13.0, -13.05, 7.8), (5.6, 2.6, 0.35), glass_m)                 # roof
    Dd.box((13.0, -13.75, 6.2), (4.8, 0.12, 0.25), pole)                   # back rails (the road stays visible)
    Dd.box((13.0, -13.75, 2.9), (4.8, 0.12, 0.25), pole)
    Dd.box((15.4, -13.05, 4.2), (0.12, 1.6, 4.2), mat("cq_ad", "#f97316", 0.6))   # side ad panel
    Dd.box((15.32, -13.05, 4.2), (0.05, 1.3, 3.8), emit_mat("cq_ad_glow", "#fff3c4", 0.8 if not night else 2.0))
    Dd.box((13.0, -13.0, 1.55), (4.0, 1.0, 0.22), bench_wood)              # bench facing +y
    Dd.box((11.6, -13.0, 0.8), (0.25, 0.8, 1.5), pole)
    Dd.box((14.4, -13.0, 0.8), (0.25, 0.8, 1.5), pole)
    Dd.box((13.0, -13.55, 2.3), (4.0, 0.15, 1.2), bench_wood)
    Dd.box((16.6, -12.6, 4.2), (0.2, 0.2, 8.4), mat("cq_stop_pole", "#9aa6b2", 0.3))
    Dd.box((16.6, -12.6, 7.6), (1.8, 0.12, 1.4), mat("cq_stop_sign", "#1d4ed8", 0.5))
    Dd.box((16.6, -12.66, 7.6), (1.5, 0.05, 1.1), mat("cq_stop_sign2", "#ffffff", 0.5))
    # trees: the grass corners beside the school and the shops, the far sidewalk ends, and a far ring
    for (tx, ty, s) in ((-26.0, -27.0, 1.2), (26.0, -27.6, 1.15), (-44.0, -27.2, 1.3), (44.0, -27.0, 1.2),
                        (-34.0, 14.2, 1.3), (36.0, 13.6, 1.2), (-46.0, 14.0, 1.4), (46.0, 14.0, 1.3),
                        (-28.0, 19.5, 1.2), (30.0, 19.8, 1.3), (-58.0, 19.0, 1.4), (58.0, 19.5, 1.3)):
        _tree(Dd, tx, ty, s, leaf, leaf2, trunk, rng)
    for i in range(80):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(80, 260)
        tx, ty = math.cos(a) * r, math.sin(a) * r
        if ty < -30 and abs(tx) < 70:
            continue
        _tree(Dd, tx, ty, rng.uniform(1.6, 2.6), leaf, leaf2, trunk, rng)
    # bunting: festoons from the school and the shops out to the lamp posts (nothing crosses the tower view)
    bcols = [mat("cq_bunt%d" % i, c, 0.7) for i, c in enumerate(("#ef4444", "#facc15", "#3b82f6", "#22c55e",
                                                                   "#ffffff", "#f97316"))]
    rope = mat("cq_rope", "#f5f0e6", 0.8)
    _bunting(Dd, (-20.0, 8.0, 12.0), (-16.2, 12.0, 9.0), 0.6, bcols, rope)
    _bunting(Dd, (-20.0, -9.0, 12.0), (-16.2, -11.6, 9.0), 0.5, bcols, rope)
    _bunting(Dd, (19.8, 9.0, 12.0), (16.2, 12.6, 9.0), 0.5, bcols, rope)
    _bunting(Dd, (19.8, -9.0, 12.0), (16.9, -7.0, 9.0), 0.5, bcols, rope)
    Dd.build()

    # ---------------------------------------------------------- signs (text)
    for (body, loc, size, color, yaw) in signs:
        if yaw == 0:
            rot = (math.radians(90), 0, math.radians(180))
        elif yaw == 90:
            rot = (math.radians(90), 0, math.radians(90))
        else:
            rot = (math.radians(90), 0, math.radians(-90))
        K.text(body, loc, size, color, rot=rot, extrude=0.05)
    K.text("BUS STOP", (16.6, -12.72, 7.6), 0.32, "#1d4ed8", rot=(math.radians(90), 0, math.radians(180)),
           extrude=0.02)

    # ---------------------------------------------------------- lights for dusk / night
    if night or dusk:
        lamp_e = 650.0 if night else 260.0
        _lights([(lx, ly, 8.6, lamp_e) for (lx, ly) in lamps[:6]], color=(1.0, 0.85, 0.6), soft=0.9)
        _lights([(sx * 3.4, TOWER_Y1 + 1.6, 5.6, 140.0 if night else 70.0) for sx in (-1, 1)], color=(1.0, 0.8, 0.5))
        # floodlights washing the tower and the dial from the far sidewalk
        for sx in (-1, 1):
            _spot((sx * 10.0, -24.0, 2.5), (0.0, -30.0, 30.0), 9000.0 if night else 3500.0,
                  color=(1.0, 0.86, 0.65), angle=34.0)
        _lights([(0.0, -27.0, 36.0, 1600.0 if night else 500.0)], color=(1.0, 0.92, 0.75), soft=4.0, shadow=False)
    if night:
        # soft shadowless moon fills over the plaza so faces read
        _lights([(-9.0, 6.0, 13.0, 330.0), (9.0, 6.0, 13.0, 330.0), (0.0, -7.0, 11.0, 170.0)],
                color=(0.72, 0.8, 1.0), soft=6.0, shadow=False)
