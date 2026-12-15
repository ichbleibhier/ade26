"""Arthur's apartment: a procedural clay-miniature set (lane 2a). Spec: docs/SET_APARTMENT.md

  blender -b --factory-startup -P tools/blender/build_apartment.py -- [options]
  python tools/blender/safe_render.py --script build_apartment.py -- --render wide --res-pct 50

Options:
  --render VIEWS   comma list of wide,s02,s08,s09,s11 or all (no render if omitted)
  --res-pct N      resolution percentage (default 100)
  --samples N      Cycles samples (default 128)
  --out DIR        output dir; relative paths are under renders/ (default set/apartment/preview)
  --frame N        frame to render (rain and the s08 dolly follow the frame; default 1, s08 default 60)
  --haze           add a very light world volume for the lamp glow (slow)
  --no-disp        bump only (fast previews)
  --save           pack images and write assets/blender/apartment_set.blend

Everything is generated from code with seeded randomness (random.Random(26)); all material
patterns are object-space, rain is driven by the frame number, so nothing flickers.
Axes: +Z up, camera looks along +Y at the back wall, 1 BU ~ 25 cm of miniature.
"""
import math
import os
import random
import sys
import time

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector
from mathutils import noise as mnoise

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import set_materials as SM  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
BLEND_OUT = os.path.join(ROOT, "assets", "blender", "apartment_set.blend")

TAN2, TAN3 = math.tan(math.radians(2.0)), math.tan(math.radians(3.0))
RNG = random.Random(26)
M = {}            # materials
C = {}            # collections


# ---------------------------------------------------------------- room geometry functions
def back_y(z):
    return 1.45 + z * TAN2


def left_x(y, z):
    return -1.45 - 0.25 * (1.45 - y) / 3.05 - z * TAN3


def right_x(y, z):
    return 1.45 + 0.20 * (1.45 - y) / 3.05 + z * TAN2


def ceil_z(x, y):
    return 1.60 + 0.08 * (1.45 - y) / 3.05 + 0.012 * x


def wobble(p, amp, freq, seed=0.0):
    return amp * mnoise.noise(Vector((p[0], p[1], p[2])) * freq + Vector((seed, seed * 1.7, seed * 0.3)))


# ---------------------------------------------------------------- mesh helpers
def X(loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    S = Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
    return Matrix.Translation(loc) @ Euler(rot).to_matrix().to_4x4() @ S


def box(bm, c, s, rot=(0, 0, 0), mi=0):
    n0 = len(bm.faces)
    bmesh.ops.create_cube(bm, size=1.0, matrix=X(c, rot, s))
    bm.faces.ensure_lookup_table()
    for f in bm.faces[n0:]:
        f.material_index = mi


def cyl(bm, c, r, h, r2=None, rot=(0, 0, 0), segs=16, mi=0, caps=True):
    n0 = len(bm.faces)
    bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=segs, radius1=r,
                          radius2=r if r2 is None else r2, depth=h, matrix=X(c, rot))
    bm.faces.ensure_lookup_table()
    for f in bm.faces[n0:]:
        f.material_index = mi


def sph(bm, c, r, scale=(1, 1, 1), segs=(16, 10), rot=(0, 0, 0), mi=0):
    n0 = len(bm.faces)
    bmesh.ops.create_uvsphere(bm, u_segments=segs[0], v_segments=segs[1], radius=r, matrix=X(c, rot, scale))
    bm.faces.ensure_lookup_table()
    for f in bm.faces[n0:]:
        f.material_index = mi


def psurf(bm, nu, nv, f, facing=None, wrap_u=False):
    """Parametric surface: f(u, v) -> Vector with u, v in 0..1 (u wraps if wrap_u)."""
    cols = nu if wrap_u else nu + 1
    vs = [[bm.verts.new(f(i / nu, j / nv)) for i in range(cols)] for j in range(nv + 1)]
    uvl = bm.loops.layers.uv.verify()
    fs = []
    for j in range(nv):
        for i in range(nu):
            i2 = (i + 1) % cols if wrap_u else i + 1
            try:
                q = bm.faces.new((vs[j][i], vs[j][i2], vs[j + 1][i2], vs[j + 1][i]))
            except ValueError:
                continue
            fs.append(q)
            for lp, (uu, vv) in zip(q.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                lp[uvl].uv = (uu / nu, vv / nv)
    if facing is not None and fs:
        bm.normal_update()
        s = Vector()
        for q in fs:
            s += q.normal
        if s.dot(Vector(facing)) < 0:
            bmesh.ops.reverse_faces(bm, faces=fs)
    return fs


def lathe(bm, prof, segs=24, M4=None, closed=True, jitter=0.0, mi=0):
    """Surface of revolution about Z from a (r, z) profile."""
    n = len(prof) - 1
    v0 = len(bm.verts)
    jr = random.Random(len(bm.verts) + int(prof[-1][1] * 1000))
    ph = [jr.uniform(-1, 1) for _ in range(8)]

    def f(u, v):
        r, z = prof[round(v * n)]
        a = 2 * math.pi * u
        if jitter and r > 0:
            r *= 1 + jitter * (ph[0] * math.sin(3 * a + ph[1] * 3) + ph[2] * math.sin(5 * a + ph[3] * 3))
        return Vector((r * math.cos(a), r * math.sin(a), z))
    fs = psurf(bm, segs, n, f, wrap_u=True)
    bm.verts.ensure_lookup_table()
    vv = list(bm.verts)[v0:]
    if M4 is not None:
        bmesh.ops.transform(bm, matrix=M4, verts=vv)
    bmesh.ops.remove_doubles(bm, verts=[v for v in vv if v.is_valid], dist=1e-6)
    bm.faces.ensure_lookup_table()
    fl = [q for q in fs if q.is_valid]
    if closed:
        bmesh.ops.recalc_face_normals(bm, faces=fl)
    for q in fl:
        q.material_index = mi


def tube(bm, pts, r, segs=6, caps=True, flat=1.0, mi=0):
    """Swept circle along a polyline. r: float or callable(t). flat squashes the local up axis."""
    pts = [Vector(p) for p in pts]
    n = len(pts)
    rings = []
    up = Vector((0, 0, 1))
    prev_n = None
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        a = up.cross(t)
        if a.length < 1e-4:
            a = Vector((1, 0, 0)).cross(t)
        a.normalize()
        b = t.cross(a).normalized()
        rr = r(i / max(n - 1, 1)) if callable(r) else r
        ring = [bm.verts.new(p + a * (math.cos(2 * math.pi * k / segs) * rr)
                             + b * (math.sin(2 * math.pi * k / segs) * rr * flat)) for k in range(segs)]
        rings.append(ring)
    fs = []
    for i in range(n - 1):
        for k in range(segs):
            k2 = (k + 1) % segs
            fs.append(bm.faces.new((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k])))
    if caps:
        fs.append(bm.faces.new(rings[0][::-1]))
        fs.append(bm.faces.new(rings[-1]))
    bmesh.ops.recalc_face_normals(bm, faces=fs)
    for q in fs:
        q.material_index = mi


def subdivide(bm, cuts):
    bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=cuts, use_grid_fill=True)


def new_bm():
    return bmesh.new()


def mk(name, bm, mats, coll, loc=(0, 0, 0), rot=(0, 0, 0), smooth=False, parent=None):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for k in (mats if isinstance(mats, (list, tuple)) else [mats]):
        me.materials.append(M[k])
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    ob.location, ob.rotation_euler = loc, rot
    C[coll].objects.link(ob)
    if parent is not None:
        ob.parent = parent
    return ob


def mod_bevel(o, w=0.004, seg=2):
    m = o.modifiers.new("Bevel", "BEVEL")
    m.width, m.segments, m.limit_method = w, seg, "ANGLE"
    m.angle_limit = math.radians(35)
    return o


def mod_sub(o, lv=1):
    m = o.modifiers.new("Sub", "SUBSURF")
    m.levels = m.render_levels = lv
    return o


def mod_disp(o, strength, scale, depth=2, mid=0.5):
    t = bpy.data.textures.new(f"tex_{o.name}_{len(o.modifiers)}", "CLOUDS")
    t.noise_scale, t.noise_depth = scale, depth
    m = o.modifiers.new("Disp", "DISPLACE")
    m.texture, m.strength, m.mid_level = t, strength, mid
    return o


def mod_solid(o, th):
    m = o.modifiers.new("Solid", "SOLIDIFY")
    m.thickness = th
    return o


def hide_shadow(o):
    o.visible_shadow = False
    return o


def empty(name, loc, coll, rot=(0, 0, 0), kind="ARROWS", size=0.15):
    o = bpy.data.objects.new(name, None)
    o.empty_display_type, o.empty_display_size = kind, size
    o.location, o.rotation_euler = loc, rot
    C[coll].objects.link(o)
    return o


# ---------------------------------------------------------------- lights
def make_light(name, kind, loc, color, energy, radius=0.03, target=None, on=True, spot=None, size=None):
    ld = bpy.data.lights.new(name, kind)
    ld.color = color
    ld.energy = energy
    if kind in ("POINT", "SPOT"):
        ld.shadow_soft_size = radius
    if kind == "SPOT":
        ld.spot_size = math.radians(spot or 110)
        ld.spot_blend = 0.8
    if kind == "AREA":
        ld.shape = "RECTANGLE"
        ld.size, ld.size_y = size
    o = bpy.data.objects.new(name, ld)
    o.location = loc
    if target is not None:
        o.rotation_euler = (Vector(target) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler()
    C["LIGHTS"].objects.link(o)
    o["on"] = 1.0 if on else 0.0
    SM.drive_prop(ld, "energy", o, "on", f"var * {energy}")
    return o


# ---------------------------------------------------------------- v2 overrides of the room functions
def ceil_z(x, y):
    """Lower, oppressive ceiling sloping down toward the camera, tilted across X."""
    return 1.56 - 0.10 * (1.45 - y) / 3.05 + 0.012 * x


def removable(ob):
    """Every wall / the ceiling is its own object; `camera_visible` (0/1) drives ray visibility
    (shadows are kept, so a shot can remove a wall from view without changing the light)."""
    ob["camera_visible"] = 1.0
    SM.drive_prop(ob, "visible_camera", ob, "camera_visible", "var > 0.5")
    return ob


WIN = dict(x0=0.33, x1=0.78, z0=0.55, z1=1.46)       # disproportionately tall, narrow
DOOR = dict(y0=-1.45, y1=-0.9, h=1.15)               # irregular door, left wall foreground
Y_FRONT = -1.7


def side_panel(name, sign, y0, y1, z0, z1, mat):
    """Left (sign -1) or right (+1) wall panel between y0 (back) and y1 (front)."""
    bm = new_bm()
    xf = left_x if sign < 0 else right_x
    seed = 7.0 if sign < 0 else 9.0

    def f(u, v):
        y = y0 + (y1 - y0) * u
        zt = ceil_z(xf(y, 1.0), y)
        z = z0 + ((z1 if z1 is not None else zt) - z0) * v
        p = Vector((xf(y, z), y, z))
        p.x += sign * 0 + wobble(p, 0.012, 0.9, seed) + wobble(p, 0.003, 6.0, 8.0)
        return p
    psurf(bm, max(3, int(abs(y1 - y0) / 0.05)), max(3, int(((z1 or 1.6) - z0) / 0.05)), f, facing=(-sign, 0, 0))
    return removable(mk(name, bm, mat, "SET_walls_removable"))


def build_architecture():
    A, W = "SET_architecture", "SET_walls_removable"
    top = ceil_z
    # dark underfloor + hand-cut floor strips (uneven heights, gaps, slight warp)
    bm = new_bm()
    box(bm, (0, -0.5, -0.03), (3.7, 4.4, 0.04))
    mk("Underfloor", bm, "dark", A)
    bm = new_bm()
    x = -1.75
    while x < 1.75:
        w = RNG.choice((0.10, 0.11, 0.115, 0.12))
        y = -2.7
        while y < 1.6:
            y1 = min(y + RNG.uniform(0.6, 1.5), 1.6)
            h = 0.014 + RNG.uniform(-0.005, 0.005) + 0.004 * math.sin(x * 1.3 + y * 0.8)
            box(bm, (x + w / 2, (y + y1) / 2, h / 2 - 0.02), (w - 0.005, y1 - y - 0.003, h + 0.04))
            y = y1
        x += w
    fl = mk("Floor_planks", bm, "floor", A)
    mod_bevel(fl, 0.0025, 2)

    # back wall: panels around the tall window, leaning back ~2 degrees
    def wall_back(name, x0, x1, z0, z1):
        bm = new_bm()

        def f(u, v):
            x = x0 + (x1 - x0) * u
            zt = z1 if z1 is not None else top(x, 1.45)
            z = z0 + (zt - z0) * v
            p = Vector((x, back_y(z), z))
            p.y += wobble(p, 0.012, 1.1, 2.0) + wobble(p, 0.003, 6.0, 5.0)
            p.z += wobble(p, 0.004, 2.0, 1.0)
            return p
        psurf(bm, max(2, int((x1 - x0) / 0.05)), max(2, int(((z1 or 1.6) - z0) / 0.05)), f, facing=(0, -1, 0))
        return removable(mk(name, bm, "wall_back", W))
    wall_back("Wall_back_L", -1.9, WIN["x0"], 0.0, None)
    wall_back("Wall_back_R", WIN["x1"], 1.95, 0.0, None)
    wall_back("Wall_back_below_window", WIN["x0"], WIN["x1"], 0.0, WIN["z0"])
    wall_back("Wall_back_above_window", WIN["x0"], WIN["x1"], WIN["z1"], None)
    # window reveal (~0.08 deep recess), painted plaster
    bm = new_bm()
    for (p0, p1, fc) in (((WIN["x0"], WIN["z0"]), (WIN["x0"], WIN["z1"]), (1, 0, 0)),
                         ((WIN["x1"], WIN["z0"]), (WIN["x1"], WIN["z1"]), (-1, 0, 0)),
                         ((WIN["x0"], WIN["z1"]), (WIN["x1"], WIN["z1"]), (0, 0, -1)),
                         ((WIN["x0"], WIN["z0"]), (WIN["x1"], WIN["z0"]), (0, 0, 1))):
        def f(u, v, p0=p0, p1=p1):
            xx = p0[0] + (p1[0] - p0[0]) * u
            zz = p0[1] + (p1[1] - p0[1]) * u
            return Vector((xx, back_y(zz) + 0.08 * v, zz))
        psurf(bm, 6, 3, f, facing=fc)
    removable(mk("Wall_back_window_reveal", bm, "wall_back", W))

    # left wall with the irregular door opening (foreground), right wall, ceiling
    D = DOOR
    side_panel("Wall_left_main", -1, 1.65, D["y1"], 0.0, None, "wall_side")
    side_panel("Wall_left_above_door", -1, D["y1"], D["y0"], D["h"], None, "wall_side")
    side_panel("Wall_left_front", -1, D["y0"], Y_FRONT, 0.0, None, "wall_side")
    side_panel("Wall_right", +1, 1.65, Y_FRONT, 0.0, None, "wall_side")
    bm = new_bm()

    def fc(u, v):
        x = -1.95 + 3.9 * u
        y = 1.65 + (Y_FRONT - 1.65) * v
        p = Vector((x, y, ceil_z(x, y)))
        p.z += wobble(p, 0.008, 1.2, 4.0)
        return p
    psurf(bm, 40, 40, fc, facing=(0, 0, -1))
    removable(mk("Ceiling", bm, "ceiling", W))
    # exposed beams along X (painted dark, chipped), hand-cut so slightly wavy
    for i, (by, bw) in enumerate(((-1.0, 0.15), (0.0, 0.17), (1.0, 0.14))):
        bm = new_bm()
        box(bm, (0, 0, 0), (3.6, bw, 0.12))
        subdivide(bm, 10)
        for v in bm.verts:
            v.co += Vector((0, wobble(v.co, 0.008, 2.0, i), wobble(v.co, 0.008, 2.5, i + 3)))
        o = mk(f"Beam_{i + 1}", bm, "painted_dark", W, loc=(0.0, by, ceil_z(0, by) - 0.06 + 0.003 * i),
               rot=(0, math.radians(0.7), 0))
        mod_bevel(o, 0.004, 2)
        removable(o)

    # door frame (out of square), door ajar onto a dark hall
    wx = lambda y, z: left_x(y, z) + 0.015
    skew = 0.02
    bm = new_bm()
    for y, sk in ((D["y1"], skew), (D["y0"], -skew * 0.5)):
        n0 = len(bm.verts)
        box(bm, (wx(y, 0.5), y, D["h"] / 2), (0.05, 0.05, D["h"] + 0.05))
        bm.verts.ensure_lookup_table()
        for v in list(bm.verts)[n0:]:
            v.co.y += sk * v.co.z / D["h"]
    ln = (D["y1"] - D["y0"]) + 0.06
    box(bm, (wx((D["y0"] + D["y1"]) / 2, D["h"]), (D["y0"] + D["y1"]) / 2, D["h"] + 0.02), (0.05, ln, 0.05), rot=(0.025, 0, 0))
    mod_bevel(mk("Door_frame", bm, "painted_cream", A), 0.004, 2)
    bm = new_bm()
    box(bm, (0, -0.255, 0.55), (0.03, 0.51, 1.1))
    box(bm, (-0.017, -0.255, 0.55), (0.012, 0.36, 0.8), mi=0)
    d = mk("Door", bm, "painted_cream", A, loc=(wx(D["y1"], 0.5) + 0.0, D["y1"] - 0.0, 0.0), rot=(0, 0, math.radians(32)))
    mod_bevel(d, 0.003, 1)
    bm = new_bm()
    box(bm, (left_x(-1.17, 0.5) - 0.18, -1.17, 0.58), (0.3, 0.6, 1.2))
    mk("Hall_dark", bm, "dark", A)

    # skirting boards (painted), chipped
    bm = new_bm()
    box(bm, (-0.3, back_y(0.05) - 0.012, 0.05), (3.3, 0.03, 0.1))
    mod_bevel(mk("Skirting_back", bm, "painted_cream", A), 0.004, 2)
    for nm, sgn, fx in (("Skirting_left", -1, left_x), ("Skirting_right", 1, right_x)):
        bm = new_bm()
        box(bm, (0, 0, 0.05), (0.03, 2.9, 0.1))
        slope = math.atan2(0.25 if sgn < 0 else 0.2, 3.05) * (-1 if sgn < 0 else 1)
        o = mk(nm, bm, "painted_cream", A, loc=(fx(0.1, 0.05) - sgn * -0.018, 0.1, 0.0), rot=(0, 0, slope))
        mod_bevel(o, 0.004, 2)
    # vertical timber post near the left corner
    bm = new_bm()
    box(bm, (0, 0, 0.7), (0.07, 0.07, 1.4))
    mk("Post_left", bm, "painted_dark", A, loc=(left_x(1.38, 0.7) + 0.04, 1.38, 0.0))

    # window: wooden frame, 2 x 3 panes, deep sill, rain glass, night backdrop
    wy = back_y(1.0) + 0.045
    wx0, wx1, wz0, wz1 = WIN["x0"], WIN["x1"], WIN["z0"], WIN["z1"]
    cxw, cw, chh = (wx0 + wx1) / 2, wx1 - wx0, wz1 - wz0
    bm = new_bm()
    t = 0.03
    box(bm, (cxw, wy, wz0 + 0.01), (cw + 0.01, 0.06, t))
    box(bm, (cxw, wy, wz1 - 0.01), (cw + 0.01, 0.06, t))
    box(bm, (wx0 + 0.012, wy, (wz0 + wz1) / 2), (t, 0.06, chh), rot=(0, 0.004, 0))
    box(bm, (wx1 - 0.012, wy, (wz0 + wz1) / 2), (t, 0.06, chh), rot=(0, -0.003, 0))
    box(bm, (cxw, wy, (wz0 + wz1) / 2), (0.02, 0.05, chh))
    for k in (1, 2):
        box(bm, (cxw, wy, wz0 + chh * k / 3 + 0.004 * k), (cw, 0.05, 0.018))
    mod_bevel(mk("Window_frame", bm, "painted_cream", A), 0.003, 2)
    bm = new_bm()
    box(bm, (cxw, back_y(wz0) - 0.03, wz0 - 0.005), (cw + 0.12, 0.17, 0.028))
    mod_bevel(mk("Window_sill", bm, "painted_cream", A), 0.005, 2)
    bm = new_bm()
    psurf(bm, 2, 2, lambda u, v: Vector((wx0 + 0.01 + (cw - 0.02) * u, wy + 0.004, wz0 + 0.01 + (chh - 0.02) * v)), facing=(0, -1, 0))
    hide_shadow(mk("Window_glass", bm, "glass_rain", A))
    bm = new_bm()
    psurf(bm, 2, 2, lambda u, v: Vector((-1.2 + 3.6 * u, 2.75, -0.3 + 3.0 * v)), facing=(0, -1, 0))
    mk("Window_backdrop_sky", bm, "sky", A)
    bm = new_bm()
    box(bm, (0.2, 2.62, 0.25), (3.2, 0.2, 0.9))
    for (cx, w, h) in ((0.35, 0.08, 0.5), (0.62, 0.07, 0.62), (0.95, 0.1, 0.45), (0.1, 0.06, 0.4)):
        box(bm, (cx, 2.6, 0.7 + h / 2 - 0.1), (w, 0.06, h))
        cyl(bm, (cx - w * 0.2, 2.6, 0.7 + h - 0.08 + 0.1), w * 0.45, 0.12, r2=w * 0.35, segs=10)
        cyl(bm, (cx + w * 0.2, 2.6, 0.7 + h), w * 0.38, 0.14, r2=w * 0.3, segs=10)
    mk("Window_silhouettes", bm, "silhouette", A, smooth=True)
    # olive curtains: pleated, hung from a rod, gathered to the sides
    rod_z = wz1 + 0.04
    bm = new_bm()
    tube(bm, [(cxw - 0.3, back_y(rod_z) - 0.05, rod_z), (cxw + 0.3, back_y(rod_z) - 0.05, rod_z)], 0.004, 6)
    sph(bm, (cxw - 0.3, back_y(rod_z) - 0.05, rod_z), 0.01)
    sph(bm, (cxw + 0.3, back_y(rod_z) - 0.05, rod_z), 0.01)
    mk("Curtain_rod", bm, "brass", A, smooth=True)
    for nm, x_in, x_out in (("Curtain_L", cxw - 0.13, cxw - 0.33), ("Curtain_R", cxw + 0.14, cxw + 0.32)):
        bm = new_bm()

        def f(u, v, x_in=x_in, x_out=x_out):
            x = x_in + (x_out - x_in) * u
            z = rod_z - (rod_z - 0.46) * v
            fold = 0.02 * math.sin(u * 26.0 + v * 0.8 + x_in * 9) * (0.5 + 0.5 * v) + 0.015 * math.sin(u * 9 + 1.0)
            gather = 0.02 * math.sin(v * 3.1) * u
            return Vector((x, back_y(z) - 0.06 - fold - gather * 0.0, z - 0.03 * u * u))
        psurf(bm, 32, 22, f, facing=(0, -1, 0))
        o = mk(nm, bm, "curtain", A, smooth=True)
        mod_solid(o, 0.002)




# ---------------------------------------------------------------- jars and pebbles (v2)
PEBBLES = []     # (verts ndarray, faces ndarray, mesh)
OPT = {"fill": "partial", "realize": False}


def pebble_meshes(n=6):
    import numpy as np
    for k in range(n):
        bm = new_bm()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.012)
        sx, sy, sz = RNG.uniform(0.85, 1.2), RNG.uniform(0.8, 1.1), RNG.uniform(0.7, 1.0)
        for v in bm.verts:
            p = v.co.copy()
            d = 1 + 0.2 * mnoise.noise(p * 130.0 + Vector((k * 5.1, k * 1.3, k * 2.7)))
            d += 0.06 * mnoise.noise(p * 320.0 + Vector((k, 2 * k, 3.3)))
            v.co = Vector((p.x * sx, p.y * sy, p.z * sz)) * d
        bm.verts.ensure_lookup_table()
        bm.faces.ensure_lookup_table()
        V = np.array([tuple(v.co) for v in bm.verts], np.float32)
        F = np.array([[v.index for v in f.verts] for f in bm.faces], np.int32)
        me = bpy.data.meshes.new(f"pebble_base_{k}")
        bm.to_mesh(me)
        bm.free()
        for p in me.polygons:
            p.use_smooth = True
        me.materials.append(M["pebble"])
        PEBBLES.append((V, F, me))


def merged_pebbles(name, items, parent):
    """One mesh holding every pebble of a jar (cheap to render, one object per jar)."""
    import numpy as np
    vs, fs, off = [], [], 0
    for (px, py, pz, bi, s, R) in items:
        V, F, _ = PEBBLES[bi]
        vs.append((V * s) @ R.T + np.array([px, py, pz], np.float32))
        fs.append(F + off)
        off += len(V)
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.concatenate(vs).tolist(), [], np.concatenate(fs).tolist())
    me.update()
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    me.materials.append(M["pebble"])
    ob = bpy.data.objects.new(name, me)
    ob.parent = parent
    C["SET_jars"].objects.link(ob)
    return ob


def jar(tag, loc, r, h, fill, lid=None, rot=0.0, tilt=0.0):
    """Clear glass jar: thin wall, thicker base, wobbly rim. One object with `fill`; the pebbles
    are one merged child mesh per jar (or real objects with --realize-pebbles)."""
    import numpy as np
    t, bt = 0.0045, 0.02
    ro = r * 0.84
    prof = [(0, 0), (r * 0.93, 0), (r, 0.025 * h), (r, 0.84 * h), (ro, 0.93 * h), (ro, h),
            (ro - t, h), (ro - t, 0.93 * h), (r - t, 0.84 * h), (r - t, bt), (0, bt)]
    bm = new_bm()
    lathe(bm, prof, segs=32, jitter=0.02)
    o = mk(f"Jar_{tag}", bm, "glass_jar", "SET_jars", loc=loc, rot=(0, tilt, rot), smooth=True)
    hide_shadow(o)
    o["fill"] = float(fill)
    o["jar_radius"], o["jar_height"] = float(r), float(h)
    if lid:
        bm = new_bm()
        cyl(bm, (0, 0, h + 0.006), ro + 0.008, 0.012, segs=24)
        cyl(bm, (0, 0, h + 0.014), ro - 0.006, 0.005, segs=24)
        mk(f"JarLid_{tag}", bm, "tin_mustard" if lid == "clay" else "tin_dark", "SET_jars", parent=o)
    pr_lo, pr_hi = 0.0100, 0.0130
    top_z = bt + fill * (0.84 * h - bt)
    items = []
    if fill > 0.02:
        z = bt + pr_hi * 0.9
        lay = 0
        rad = r - t - pr_hi * 1.05
        sp = 0.0215
        while z < top_z:
            off = (lay % 2) * 0.5 * sp
            ny = int(rad / sp) + 1
            for i in range(-ny, ny + 1):
                for j in range(-ny, ny + 1):
                    px, py = i * sp + off, j * sp * 0.87
                    if math.hypot(px, py) > rad:
                        continue
                    if z + 0.016 >= top_z and RNG.random() < 0.4:
                        continue
                    px += RNG.uniform(-0.15, 0.15) * sp
                    py += RNG.uniform(-0.15, 0.15) * sp
                    s = RNG.uniform(pr_lo, pr_hi) / 0.012
                    R = Euler((RNG.uniform(0, 6.28), RNG.uniform(0, 6.28), RNG.uniform(0, 6.28))).to_matrix()
                    items.append((px, py, z + RNG.uniform(-0.1, 0.2) * pr_hi, RNG.randrange(len(PEBBLES)), s,
                                  np.array(R, np.float32)))
            z += 0.0165
            lay += 1
    o["pebble_count"] = len(items)
    if items:
        if OPT["realize"]:
            for n, (px, py, pz, bi, s, R) in enumerate(items):
                ob = bpy.data.objects.new(f"Pebble_{tag}_{n:03d}", PEBBLES[bi][2])
                ob.location = (px, py, pz)
                ob.scale = (s, s, s)
                ob.rotation_euler = Matrix(R.tolist()).to_euler()
                ob.parent = o
                C["SET_jars"].objects.link(ob)
        else:
            merged_pebbles(f"Pebbles_{tag}", items, o)
    return o


# ---------------------------------------------------------------- bed: iron frame + cloth-simulated blanket
def drape_cloth(name, x0, x1, y0, y1, z, res, mat, collide, frames=70):
    """A subdivided sheet dropped onto the bed with a cloth simulation that is baked at build time."""
    sc = bpy.context.scene
    bm = new_bm()
    nx, ny = res
    psurf(bm, nx, ny, lambda u, v: Vector((x0 + (x1 - x0) * u, y0 + (y1 - y0) * v, z)), facing=(0, 0, 1))
    o = mk(name, bm, mat, "SET_furniture", smooth=True)
    for c in collide:
        if not any(m.type == "COLLISION" for m in c.modifiers):
            c.modifiers.new("Col", "COLLISION")
            c.collision.thickness_outer = 0.004
            c.collision.cloth_friction = 40.0
    cl = o.modifiers.new("Cloth", "CLOTH")
    s = cl.settings
    s.quality, s.mass = 8, 0.35
    s.tension_stiffness = s.compression_stiffness = 90
    s.shear_stiffness, s.bending_stiffness = 40, 14
    s.air_damping = 1.2
    cs = cl.collision_settings
    cs.use_collision, cs.distance_min = True, 0.007
    cs.use_self_collision, cs.self_distance_min = True, 0.006
    cs.collision_quality = 4
    sc.frame_start, sc.frame_end = 1, max(sc.frame_end, frames)
    for f in range(1, frames + 1):
        sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    me2 = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    o.modifiers.remove(cl)
    old = o.data
    o.data = me2
    me2.materials.clear()
    me2.materials.append(M[mat])
    for p in me2.polygons:
        p.use_smooth = True
    bpy.data.meshes.remove(old)
    sc.frame_set(1)
    for c in collide:
        for m in [m for m in c.modifiers if m.type == "COLLISION"]:
            c.modifiers.remove(m)
    mod_sub(o, 1)
    mod_solid(o, 0.012)
    zs = [v.co.z for v in me2.vertices]
    ok = len(zs) and max(zs) < 0.9 and min(zs) > -0.05
    return o, ok


def build_bed():
    F = "SET_furniture"
    cx, y_head, y_foot = -1.12, 1.24, -0.33
    ex, ez, ez0 = 0.30, 0.30, 0.46
    bm = new_bm()
    arc = [(cx + ex * math.cos(math.pi - math.pi * t / 20), ez0 + ez * math.sin(math.pi * t / 20)) for t in range(21)]
    tube(bm, [(x, y_head, z) for x, z in arc], 0.0075, 6, caps=False)
    for x in (cx - ex, cx + ex):
        tube(bm, [(x, y_head, 0.0), (x, y_head, ez0)], 0.011, 6)
        sph(bm, (x, y_head, ez0 + 0.012), 0.022)
    for k in range(-5, 6):
        x = cx + k * ex / 5.4
        zt = ez0 + ez * math.sqrt(max(0, 1 - ((x - cx) / ex) ** 2))
        tube(bm, [(x, y_head, 0.2), (x, y_head, zt)], 0.0045, 5)
    for z in (0.30, 0.22):
        tube(bm, [(cx - ex, y_head, z), (cx + ex, y_head, z)], 0.007, 6)
    for x in (cx - ex, cx + ex):
        tube(bm, [(x, y_foot, 0.0), (x, y_foot, 0.50)], 0.011, 6)
        sph(bm, (x, y_foot, 0.512), 0.02)
    tube(bm, [(cx - ex, y_foot, 0.46), (cx + ex, y_foot, 0.46)], 0.008, 6)
    tube(bm, [(cx - ex, y_foot, 0.24), (cx + ex, y_foot, 0.24)], 0.008, 6)
    for k in range(-4, 5):
        x = cx + k * ex / 4.4
        tube(bm, [(x, y_foot, 0.24), (x, y_foot, 0.46)], 0.0045, 5)
    for x in (cx - ex, cx + ex):
        tube(bm, [(x, y_head, 0.22), (x, y_foot, 0.22)], 0.009, 6)
    frame = mk("Bed_frame", bm, "paint_iron", F, smooth=True)

    bm = new_bm()
    box(bm, (cx, 0.46, 0.23), (0.58, 1.56, 0.04))
    mk("Bed_springs", bm, "paint_iron", F)
    bm = new_bm()
    box(bm, (cx, 0.46, 0.30), (0.58, 1.54, 0.12))
    subdivide(bm, 6)
    mat_ = mk("Bed_mattress", bm, "mattress", F, smooth=True)
    mod_bevel(mat_, 0.02, 3)
    mod_sub(mat_, 1)
    pillows = []
    for nm, dx, dy, rz in (("Pillow_L", -0.15, 1.02, 0.1), ("Pillow_R", 0.15, 1.06, -0.12)):
        bm = new_bm()
        sph(bm, (0, 0, 0), 1.0, (0.15, 0.115, 0.045), segs=(28, 16))
        o = mk(nm, bm, "linen", F, loc=(cx + dx, dy, 0.385), rot=(0.05 * (1 if dx < 0 else -1), 0.0, rz), smooth=True)
        # sag in the middle: a dented pillow, not noise
        for v in o.data.vertices:
            r2 = (v.co.x / 0.15) ** 2 + (v.co.y / 0.115) ** 2
            if v.co.z > 0:
                v.co.z -= 0.012 * max(0.0, 1 - r2 * 1.4)
        pillows.append(o)
    # heavy knitted blanket: cloth simulation dropped on the bed and baked
    bpy.context.view_layer.update()
    blanket, ok = drape_cloth("Bed_blanket", cx - 0.29, cx + 0.46, -0.50, 0.78, 0.52, (40, 64), "blanket",
                              [mat_, frame] + pillows + [bpy.data.objects["Underfloor"]])
    if not ok:
        print("WARNING blanket sim out of range, check", flush=True)
    # rolled knit cuff where the blanket is folded back near the pillows
    bm = new_bm()
    tube(bm, [(cx - 0.29, 0.775, 0.395), (cx, 0.775, 0.405), (cx + 0.3, 0.775, 0.395)], 0.02, 8, flat=0.8)
    mk("Bed_blanket_cuff", bm, "blanket", F, smooth=True)
    # turned-down sheet at the head with a stitched hem
    bm = new_bm()
    tube(bm, [(cx - 0.29, 0.84, 0.395), (cx, 0.84, 0.405), (cx + 0.29, 0.84, 0.395)], 0.016, 8, flat=0.7)
    mk("Bed_sheet_fold", bm, "linen", F, smooth=True)
    bm = new_bm()
    for k in range(26):
        box(bm, (cx - 0.27 + k * 0.0215, 0.815, 0.415), (0.006, 0.0015, 0.0015), rot=(0, 0, 0.2))
    mk("Bed_sheet_stitches", bm, "book_d", F)

    # bedside table + lamp (practical) + battered alarm clock
    bm = new_bm()
    tx, ty, tz = -0.62, 1.22, 0.36
    box(bm, (tx, ty, tz - 0.012), (0.34, 0.30, 0.026))
    for sx in (-1, 1):
        for sy in (-1, 1):
            box(bm, (tx + sx * 0.145, ty + sy * 0.125, (tz - 0.025) / 2), (0.028, 0.028, tz - 0.025))
    box(bm, (tx, ty, 0.14), (0.31, 0.27, 0.018))
    box(bm, (tx, ty - 0.13, 0.27), (0.27, 0.025, 0.07))
    box(bm, (tx, ty - 0.146, 0.27), (0.04, 0.012, 0.02))
    mod_bevel(mk("Bedside_table", bm, "wood", F, rot=(0, 0, 0.015)), 0.003, 2)
    lamp_light = make_light("Light_table_lamp", "POINT", (tx, ty, tz + 0.2), (1.0, 0.64, 0.34), 6.0, 0.035)
    bm = new_bm()
    lathe(bm, [(0, 0), (0.04, 0), (0.042, 0.012), (0.02, 0.022), (0.016, 0.05), (0.03, 0.075), (0.034, 0.11),
               (0.028, 0.145), (0.012, 0.16), (0.008, 0.2), (0, 0.2)], segs=20)
    mk("TableLamp_base", bm, "ceramic", "SET_props", loc=(tx, ty, tz), smooth=True)
    M["shade_table"] = SM.shade_fabric("set_shade_table", SM.srgb(176, 140, 90), lamp_light, 2.6)
    bm = new_bm()

    def f(u, v):
        a = 2 * math.pi * u
        rr = (0.105 - 0.05 * v) * (1 + 0.04 * math.cos(22 * a))
        return Vector((rr * math.cos(a), rr * math.sin(a), 0.14 + v * 0.115))
    psurf(bm, 44, 3, f, wrap_u=True)
    sh = mk("TableLamp_shade", bm, "shade_table", "SET_props", loc=(tx, ty, tz + 0.06), smooth=True)
    mod_solid(sh, 0.003)
    hide_shadow(sh)
    M["bulb_table"] = SM.emissive("set_bulb_table", (1.0, 0.68, 0.36, 1.0), 25.0, lamp_light)
    bm = new_bm()
    cyl(bm, (0, 0, 0.0), 0.012, 0.03, r2=0.01, segs=10)
    sph(bm, (0, 0, 0.04), 0.017)
    mk("TableLamp_bulb", bm, "bulb_table", "SET_props", loc=(tx, ty, tz + 0.18), smooth=True)
    jar("bedside", (tx + 0.1, ty - 0.06, tz), 0.04, 0.085, 0.6, lid="metal")
    # alarm clock: dented tin body, two bells, paper dial, hands
    bm = new_bm()
    Mx = X((0, 0, 0), (math.pi / 2, 0, 0))
    lathe(bm, [(0, -0.016), (0.034, -0.016), (0.037, -0.01), (0.037, 0.012), (0.034, 0.017), (0, 0.017)], 24, M4=Mx)
    for sx in (-1, 1):
        sph(bm, (sx * 0.022, 0, 0.04), 0.014, (1, 1, 0.6), segs=(12, 8))
        cyl(bm, (sx * 0.026, 0, -0.03), 0.004, 0.012, segs=6)
    tube(bm, [(0, 0, 0.035), (0, 0, 0.05)], 0.002, 5)
    clock = mk("AlarmClock", bm, "tin_mustard", "SET_props", loc=(tx - 0.11, ty + 0.1, tz + 0.04), rot=(0, 0.05, 0.4), smooth=True)
    bm = new_bm()
    cyl(bm, (0, -0.019, 0), 0.029, 0.002, rot=(math.pi / 2, 0, 0), segs=24)
    box(bm, (0.006, -0.021, 0.011), (0.003, 0.001, 0.022), rot=(0, 0.5, 0))
    box(bm, (-0.007, -0.021, 0.004), (0.003, 0.001, 0.016), rot=(0, -1.2, 0))
    mk("AlarmClock_dial", bm, ["paper"], "SET_props", loc=clock.location, rot=clock.rotation_euler)
    return lamp_light


def build_rug_and_floor_props():
    P = "SET_props"
    bm = new_bm()
    a, b = 0.425, 0.275
    turns, per = 11, 56
    pts = []
    for i in range(turns * per + 1):
        th = 2 * math.pi * i / per
        s = i / (turns * per)
        k = 0.06 + 0.94 * s
        pts.append((a * k * math.cos(th), b * k * math.sin(th), 0.0))
    tube(bm, pts, 0.0145, 6, caps=True, flat=0.55)
    mk("Rug_braided", bm, "rug", P, loc=(0.05, -0.25, 0.012), smooth=True)

    def dumbbell(name, loc, rz):
        bm = new_bm()
        Mx = X(rot=(0, math.pi / 2, 0))
        lathe(bm, [(0, -0.2), (0.012, -0.2), (0.014, -0.15), (0.014, 0.15), (0.012, 0.2), (0, 0.2)], 14, M4=Mx)
        for sx in (-1, 1):
            for (xo, rr, th) in ((0.125, 0.085, 0.028), (0.16, 0.07, 0.024)):
                lathe(bm, [(0, -th / 2), (rr * 0.96, -th / 2), (rr, -th * 0.3), (rr, th * 0.3), (rr * 0.96, th / 2), (0, th / 2)],
                      28, M4=X((sx * xo, 0, 0), (0, math.pi / 2, 0)))
            lathe(bm, [(0, -0.01), (0.026, -0.01), (0.026, 0.01), (0, 0.01)], 14, M4=X((sx * 0.185, 0, 0), (0, math.pi / 2, 0)))
        mk(name, bm, "cast_iron", P, loc=loc, rot=(0, 0, rz), smooth=True)
    dumbbell("Dumbbell_1", (-0.52, -0.42, 0.085), 0.15)
    dumbbell("Dumbbell_2", (-0.6, -0.64, 0.085), -0.1)
    # worn exercise mat, one end rolled
    bm = new_bm()
    box(bm, (0, 0, 0.007), (0.28, 0.62, 0.014))
    cyl(bm, (0, 0.31, 0.02), 0.022, 0.28, rot=(0, math.pi / 2, 0), segs=14)
    o = mk("Exercise_mat", bm, "rubber", P, loc=(-0.58, 0.25, 0.0), rot=(0, 0, 0.03))
    mod_bevel(o, 0.004, 2)
    # bucket (shot 14), boots by the door
    bm = new_bm()
    lathe(bm, [(0, 0), (0.085, 0), (0.088, 0.008), (0.115, 0.2), (0.118, 0.206), (0.112, 0.206), (0.108, 0.196),
               (0.082, 0.014), (0, 0.014)], 26, jitter=0.01)
    tube(bm, [(0.117 * math.cos(t), 0.0, 0.2 + 0.15 * math.sin(t)) for t in [math.pi * k / 12 for k in range(13)]], 0.004, 5)
    mk("Bucket", bm, "bucket", P, loc=(1.2, -0.55, 0.0), rot=(0, 0, 0.5), smooth=True)
    for i, (bx, by, rz) in enumerate(((-1.3, -1.25, 0.5), (-1.2, -1.32, 0.15))):
        bm = new_bm()
        box(bm, (0, 0.02, 0.012), (0.075, 0.2, 0.026))
        cyl(bm, (0, -0.045, 0.09), 0.04, 0.14, r2=0.043, segs=14)
        sph(bm, (0, 0.06, 0.05), 1.0, (0.04, 0.06, 0.04), segs=(14, 10))
        mk(f"Boot_{'LR'[i]}", bm, "leather", P, loc=(bx, by, 0.01), rot=(0, 0, rz), smooth=True)


def build_shelving():
    """The collection shelf: prominent, tall, narrow, 8 separate boards, leaning slightly."""
    F = "SET_furniture"
    xc, depth = 1.30, 0.24
    y0, y1 = -0.38, 0.12
    n_b = 8
    zs = [0.05 + k * 0.185 for k in range(n_b)]
    lean = math.radians(1.5)       # tilts toward the room (-X) with height, pivot at the floor
    sl, cl_ = math.sin(lean), math.cos(lean)

    def lp(dx, z):
        return xc + dx * cl_ - z * sl, dx * sl + z * cl_
    empty("Collection_shelf", (xc, 0, 0), F, rot=(0, -lean, 0), size=0.1)
    bm = new_bm()
    for y in (y0 + 0.012, y1 - 0.012):
        box(bm, (0, y, 0.72), (depth, 0.024, 1.44))
    box(bm, (depth / 2 - 0.006, (y0 + y1) / 2, 0.72), (0.012, y1 - y0, 1.44))
    up = mk("Shelving_uprights", bm, "painted_dark", F, loc=(xc, 0, 0), rot=(0, -lean, 0))
    mod_bevel(up, 0.003, 2)
    for i, z in enumerate(zs):
        bm = new_bm()
        box(bm, (0, (y0 + y1) / 2 + RNG.uniform(-0.004, 0.004), z - 0.01), (depth - 0.01, y1 - y0, 0.02))
        o = mk(f"Shelf_board_{i + 1}", bm, "wood", F, loc=(xc, 0, 0), rot=(0, -lean, 0))
        mod_bevel(o, 0.003, 2)
    st = OPT["fill"]
    slots = [y0 + 0.085 + k * 0.165 for k in range(3)]
    for si, z in enumerate(zs):
        for ki, y in enumerate(slots):
            if si == 3 and ki == 0:
                bx, bz = lp(0.0, z + 0.01)
                books_standing(f"shelving_{si}", (bx, y - 0.07, bz), 5, along=(0, 1), h0=0.15)
                continue
            if st == "empty":
                fill = 0.18 if (si == 0 and ki == 2) else 0.0
            elif st == "overloaded":
                fill = min(0.97, 0.9 + RNG.uniform(0, 0.07))
            else:
                fill = min(0.95, max(0.0, 1.25 - 0.17 * si + 0.09 * ki + RNG.uniform(-0.1, 0.1)))
            r = RNG.uniform(0.058, 0.07)
            h = RNG.uniform(0.13, 0.155)
            jx, jz = lp(RNG.uniform(-0.01, 0.01), z)
            jar(f"shelving_{si + 1}_{ki + 1}", (jx, y, jz + 0.001), r, h, fill,
                lid=RNG.choice((None, None, "metal", "clay")), rot=RNG.uniform(0, 6), tilt=-lean)
    if st == "overloaded":
        for k in range(3):
            jar(f"floor_{k + 1}", (1.12, -0.3 + k * 0.2, 0.014), 0.07, 0.15, 0.95, rot=RNG.uniform(0, 6))


def book_stack(tag, loc, n, w=0.16, d=0.12, rot=0.0, coll="SET_props", flat=True):
    z = 0.0
    keys = ("book_a", "book_b", "book_c", "book_d")
    for i in range(n):
        h = RNG.uniform(0.022, 0.04)
        bw, bd = w * RNG.uniform(0.85, 1.1), d * RNG.uniform(0.85, 1.1)
        bm = new_bm()
        box(bm, (0, 0, h / 2), (bw, bd, h))
        box(bm, (0, bd * 0.02, h / 2), (bw * 0.96, bd * 1.0, h * 0.8), mi=1)
        o = mk(f"Book_{tag}_{i}", bm, [RNG.choice(keys), "pages"], coll,
               loc=(loc[0] + RNG.uniform(-0.01, 0.01), loc[1] + RNG.uniform(-0.01, 0.01), loc[2] + z),
               rot=(0, 0, rot + RNG.uniform(-0.15, 0.15)))
        mod_bevel(o, 0.002, 1)
        z += h


def books_standing(tag, loc, n, along=(1, 0), h0=0.15, coll="SET_props"):
    keys = ("book_a", "book_b", "book_c", "book_d")
    pos = 0.0
    for i in range(n):
        th = RNG.uniform(0.02, 0.04)
        h = h0 * RNG.uniform(0.8, 1.15)
        bm = new_bm()
        box(bm, (0, 0, h / 2), (th, 0.11, h))
        box(bm, (0, -0.006, h / 2), (th * 0.9, 0.105, h * 0.94), mi=1)
        lean = RNG.uniform(-0.08, 0.08) if i == n - 1 else RNG.uniform(-0.02, 0.02)
        mk(f"Book_{tag}_{i}", bm, [RNG.choice(keys), "pages"], coll,
           loc=(loc[0] + along[0] * pos, loc[1] + along[1] * pos, loc[2]), rot=(0, lean, 0 if along[0] else math.pi / 2))
        pos += th + 0.002


def build_bulb():
    P = "SET_props"
    bx, by, bz = 0.0, 0.75, 1.12
    lt = make_light("Light_bulb", "POINT", (bx, by, bz), (1.0, 0.64, 0.34), 30.0, 0.03)
    cz = ceil_z(bx, by)
    pts = [(bx + 0.004 * math.cos(k * 1.1), by + 0.004 * math.sin(k * 1.1), cz - k * (cz - 1.225) / 28) for k in range(29)]
    bm = new_bm()
    tube(bm, pts, 0.0055, 6)
    mk("Bulb_cord", bm, "book_d", P, smooth=True)
    bm = new_bm()
    cyl(bm, (bx, by, 1.232), 0.026, 0.02, segs=14)
    lathe(bm, [(0.013, 1.227), (0.025, 1.221), (0.026, 1.2), (0.022, 1.177), (0.02, 1.165)], 16, M4=X((bx, by, 0.0)), closed=False)
    mk("Bulb_holder", bm, "ceramic", P, smooth=True)
    bm = new_bm()
    lathe(bm, [(0.017, 1.165), (0.032, 1.147), (0.044, 1.117), (0.045, 1.098), (0.038, 1.077), (0.02, 1.065), (0, 1.06)], 22,
          M4=X((bx, by, 0.0)), closed=False)
    g = mk("Bulb_glass", bm, "glass_bulb", P, smooth=True)
    mod_solid(g, 0.0015)
    hide_shadow(g)
    M["filament"] = SM.emissive("set_filament", (1.0, 0.7, 0.36, 1.0), 120.0, lt)
    bm = new_bm()
    sph(bm, (bx, by, bz - 0.004), 0.021, segs=(14, 10))
    mk("Bulb_glow", bm, "filament", P, smooth=True)
    bm = new_bm()
    pts = [(bx + 0.007 * math.cos(k * 1.2), by + 0.007 * math.sin(k * 1.2), bz - 0.028 + 0.05 * k / 40) for k in range(41)]
    tube(bm, pts, 0.0016, 4)
    mk("Bulb_filament", bm, "filament", P)
    return lt


def build_wall_dressing():
    P = "SET_props"
    # poster
    pw, ph = 0.30, 0.39
    pz0 = 0.80
    bm = new_bm()

    def f(u, v):
        x = -0.05 + pw * (u - 0.5)
        z = pz0 + ph * v
        curl = 0.0
        for (cu, cv) in ((0, 0), (1, 0), (0, 1), (1, 1)):
            d = math.hypot(u - cu, (v - cv) * 0.77)
            curl += 0.022 * max(0.0, 1 - d / 0.2) ** 2 * (1.0 if cv == 0 else 1.4)
        return Vector((x, back_y(z) - 0.024 - curl, z + wobble(Vector((x, 0, z)), 0.002, 10.0)))
    psurf(bm, 12, 12, f, facing=(0, -1, 0))
    mk("Poster_strongman", bm, "poster", P, smooth=True)
    # calendar with X's, pinned
    cw, ch = 0.25, 0.20
    bm = new_bm()

    def fc(u, v):
        x = -0.48 + cw * (u - 0.5)
        z = 0.86 + ch * (v - 0.5)
        return Vector((x, back_y(z) - 0.022 - 0.004 * math.sin(u * 3 + v * 2), z))
    psurf(bm, 8, 8, fc, facing=(0, -1, 0))
    mk("Calendar", bm, "calendar", P, smooth=True)
    bm = new_bm()
    sph(bm, (-0.48, back_y(0.955) - 0.03, 0.955), 0.01)
    mk("Calendar_pin", bm, "brass", P, smooth=True)

    # upper wall shelf on brackets: jars, a bottle, a small stack of books
    bm = new_bm()
    sy = back_y(1.18)
    box(bm, (-0.55, sy - 0.07, 1.18), (0.60, 0.14, 0.025))
    for bx in (-0.78, -0.32):
        box(bm, (bx, sy - 0.07, 1.145), (0.02, 0.13, 0.04))
        box(bm, (bx, sy - 0.015, 1.115), (0.02, 0.02, 0.11))
    o = mk("Shelf_upper_wall", bm, "wood", "SET_furniture")
    mod_bevel(o, 0.003, 2)
    sz = 1.1925
    jar("shelf_a", (-0.76, sy - 0.07, sz), 0.04, 0.10, 0.5, lid="clay")
    jar("shelf_b", (-0.66, sy - 0.07, sz), 0.03, 0.075, 0.0)
    bm = new_bm()
    lathe(bm, [(0, 0), (0.026, 0), (0.028, 0.01), (0.028, 0.08), (0.015, 0.11), (0.011, 0.15), (0.012, 0.17), (0.009, 0.172), (0, 0.172)], 16)
    b = mk("Bottle_shelf", bm, "glass_jar", P, loc=(-0.44, sy - 0.07, sz), smooth=True)
    hide_shadow(b)
    book_stack("upper_shelf", (-0.32, sy - 0.07, sz), 4, 0.16, 0.11, 0.1)

    # left wall shelf above the bed head: books and a box
    bm = new_bm()
    ly = 0.85
    lx = left_x(ly, 1.2)
    box(bm, (0.13, 0, 0), (0.28, 0.9, 0.025))
    for yy in (-0.32, 0.32):
        box(bm, (0.01, yy, -0.05), (0.02, 0.02, 0.1))
    o = mk("Shelf_left_wall", bm, "wood", "SET_furniture", loc=(lx, ly, 1.2), rot=(0, 0, math.atan2(0.25, 3.05) * -1))
    mod_bevel(o, 0.003, 2)
    books_standing("left_shelf", (lx + 0.07, ly - 0.38, 1.2125), 6, along=(0, 1), h0=0.15)
    bm = new_bm()
    box(bm, (0, 0, 0.04), (0.14, 0.2, 0.08))
    box(bm, (0, 0, 0.085), (0.15, 0.21, 0.012))
    mk("Box_left_shelf", bm, "wood_pale", P, loc=(lx + 0.12, ly + 0.25, 1.2125), rot=(0, 0, 0.1))


def build_low_table_and_jars():
    F = "SET_furniture"
    tx0, tx1, ty0, ty1, tz = 0.2, 0.85, 1.1, 1.4, 0.34
    bm = new_bm()
    box(bm, ((tx0 + tx1) / 2, (ty0 + ty1) / 2, tz - 0.013), (tx1 - tx0, ty1 - ty0, 0.028))
    for x in (tx0 + 0.02, tx1 - 0.02):
        for y in (ty0 + 0.02, ty1 - 0.02):
            box(bm, (x, y, (tz - 0.028) / 2), (0.03, 0.03, tz - 0.028))
    box(bm, ((tx0 + tx1) / 2, (ty0 + ty1) / 2, 0.11), (tx1 - tx0 - 0.04, ty1 - ty0 - 0.04, 0.018))
    o = mk("Table_low_window", bm, "wood_dark", F)
    mod_bevel(o, 0.003, 2)
    book_stack("table_low_a", (0.34, 1.25, 0.119), 5, 0.17, 0.12, 0.1)
    books_standing("table_low_b", (0.5, 1.25, 0.119), 6, along=(1, 0), h0=0.14)
    book_stack("table_floor_front", (0.5, 0.92, 0.0), 5, 0.2, 0.14, -0.1)
    book_stack("table_floor_front2", (0.74, 0.95, 0.0), 4, 0.18, 0.12, 0.3)
    specs = ((0.26, 1.30, 0.075, 0.20, 0.7), (0.37, 1.18, 0.06, 0.15, 0.55), (0.49, 1.29, 0.085, 0.21, 0.8),
             (0.60, 1.17, 0.06, 0.16, 0.35), (0.69, 1.29, 0.07, 0.19, 0.65), (0.79, 1.19, 0.05, 0.13, 0.9))
    for i, (x, y, r, h, fl) in enumerate(specs):
        jar(f"table_{i + 1}", (x, y, tz), r, h, fl, lid=("metal" if i in (1, 4) else ("clay" if i == 5 else None)),
            rot=RNG.uniform(0, 6))


def build_chair():
    F = "SET_furniture"
    bm = new_bm()
    # local: seat centred, front toward -Y
    sx, sy, sz = 0.34, 0.34, 0.20
    box(bm, (0, 0, sz), (sx, sy, 0.025))
    for (x, y, tx_, ty_) in ((-1, -1, -0.02, -0.025), (1, -1, 0.02, -0.025), (-1, 1, -0.02, 0.025), (1, 1, 0.02, 0.025)):
        tube(bm, [(x * 0.14, y * 0.14, sz - 0.01), (x * 0.14 + tx_, y * 0.14 + ty_, 0.0)], 0.014, 7)
    for (x, y) in ((-1, 1), (1, 1)):
        tube(bm, [(x * 0.14, y * 0.14, sz), (x * 0.14, y * 0.15 + 0.03, 0.62)], 0.012, 7)
    for k in range(-2, 3):
        x = k * 0.05
        tube(bm, [(x, 0.158, sz + 0.012), (x, 0.17, 0.55)], 0.0065, 5)
    box(bm, (0, 0.17, 0.585), (0.32, 0.02, 0.05))
    box(bm, (0, 0.165, 0.46), (0.30, 0.012, 0.02))
    for x in (-0.14, 0.14):
        tube(bm, [(x, -0.14, 0.09), (x, 0.14, 0.09)], 0.007, 5)
    o = mk("Chair", bm, "wood", F, loc=(0.82, 0.35, 0.0), rot=(0, 0, math.radians(-35)), smooth=True)
    mod_disp(o, 0.004, 0.05)


def build_desk(on_light_color=(1.0, 0.66, 0.36)):
    F, P = "SET_furniture", "SET_props"
    x0, x1, y0, y1, tz = 0.98, 1.47, 0.30, 1.15, 0.47
    bm = new_bm()
    box(bm, ((x0 + x1) / 2, (y0 + y1) / 2, tz - 0.015), (x1 - x0, y1 - y0, 0.03))
    for x in (x0 + 0.02, x1 - 0.02):
        for y in (y0 + 0.02, y1 - 0.02):
            box(bm, (x, y, (tz - 0.03) / 2), (0.035, 0.035, tz - 0.03))
    box(bm, (x0 + 0.1, y0 + 0.2, tz - 0.075), (0.18, 0.3, 0.09))      # drawer housing
    box(bm, (x0 + 0.095, y0 + 0.2, tz - 0.075), (0.01, 0.26, 0.07))   # drawer front
    sph(bm, (x0 + 0.075, y0 + 0.2, tz - 0.075), 0.011)
    box(bm, ((x0 + x1) / 2, y0 + 0.02, 0.24), (x1 - x0 - 0.05, 0.015, 0.012))
    o = mk("Desk", bm, "wood", F)
    mod_bevel(o, 0.003, 2)
    # papers and a pencil
    for i, (px, py, rz) in enumerate(((1.15, 0.52, 0.2), (1.12, 0.6, -0.1), (1.22, 0.72, 0.5))):
        bm = new_bm()
        box(bm, (0, 0, 0.001), (0.15, 0.2, 0.002 + i * 0.0008))
        mk(f"Paper_{i + 1}", bm, "paper", P, loc=(px, py, tz + 0.002 + i * 0.002), rot=(0, 0, rz))
    bm = new_bm()
    cyl(bm, (0, 0, 0), 0.004, 0.14, rot=(0, math.pi / 2, 0), segs=6)
    mk("Pencil", bm, "tin_mustard", P, loc=(1.12, 0.57, tz + 0.012), rot=(0, 0, 0.8))
    # gooseneck lamp
    bx, by = 1.33, 1.02
    lt = make_light("Light_desk_lamp", "SPOT", (1.14, 0.74, 0.87), on_light_color, 20.0, 0.025, target=(1.12, 0.58, tz), spot=100)
    bm = new_bm()
    lathe(bm, [(0, 0), (0.05, 0), (0.052, 0.01), (0.03, 0.02), (0.012, 0.03), (0, 0.03)], 20, M4=X((bx, by, tz)))
    pts = []
    for k in range(25):
        t = k / 24
        pts.append((bx + (1.17 - bx) * t * t, by + (0.76 - by) * t * t * (3 - 2 * t) * 0.9, tz + 0.03 + 0.36 * math.sin(t * 1.35 * 1.2) ** 0.8 * (1 - 0.15 * t)))
    tube(bm, pts, 0.006, 6)
    mk("DeskLamp_arm", bm, "lamp_metal", P, smooth=True)
    sc = Vector(pts[-1])
    bm = new_bm()
    lathe(bm, [(0.012, 0.06), (0.03, 0.055), (0.065, 0.025), (0.085, -0.025), (0.082, -0.028), (0.06, -0.015),
               (0.028, 0.03), (0.0, 0.05)], 26)
    aim = (Vector((1.12, 0.58, tz)) - Vector((1.16, 0.75, 0.86)))
    rot = aim.normalized().to_track_quat("-Z", "Y").to_euler()
    shade = mk("DeskLamp_shade", bm, "lamp_metal", P, loc=(1.16, 0.76, 0.86), rot=rot, smooth=True)
    M["bulb_desk"] = SM.emissive("set_bulb_desk", (1.0, 0.68, 0.34, 1.0), 40.0, lt)
    bm = new_bm()
    sph(bm, (0, 0, 0), 0.022)
    mk("DeskLamp_bulb", bm, "bulb_desk", P, loc=(1.16, 0.76, 0.86), rot=rot, smooth=True)
    return lt


def build_foreground():
    F, P = "SET_furniture", "SET_props"
    # chest of drawers (foreground left) with a stack of books/crates on and around it
    cx, cy = -1.32, -1.0
    bm = new_bm()
    box(bm, (0, 0, 0.29), (0.46, 0.66, 0.54))
    for i in range(3):
        box(bm, (0.235, 0, 0.12 + i * 0.165), (0.012, 0.6, 0.145))
    for i in range(3):
        for yy in (-0.15, 0.15):
            sph(bm, (0.248, yy, 0.12 + i * 0.165), 0.012)
    o = mk("Chest_of_drawers", bm, "wood_dark", F, loc=(cx, cy, 0.0), rot=(0, 0, math.radians(-4)))
    mod_bevel(o, 0.004, 2)
    book_stack("chest_top", (cx - 0.02, cy - 0.05, 0.54), 6, 0.2, 0.15, 0.2)
    # crate (foreground right) with a jar on it
    kx, ky = 1.05, -0.98
    bm = new_bm()
    for (sx, sy) in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        box(bm, (sx * 0.15, sy * 0.15, 0.1), (0.03, 0.03, 0.2))
    for z in (0.04, 0.10, 0.16):
        for sx in (-1, 1):
            box(bm, (sx * 0.15, 0, z), (0.025, 0.3, 0.05))
            box(bm, (0, sx * 0.15, z), (0.3, 0.025, 0.05))
    box(bm, (0, 0, 0.012), (0.3, 0.3, 0.02))
    o = mk("Crate_right", bm, "wood_pale", F, loc=(kx, ky, 0.0), rot=(0, 0, 0.2))
    mod_bevel(o, 0.003, 1)
    jar("crate", (kx, ky, 0.2), 0.07, 0.17, 0.75, lid="metal")
    bm = new_bm()
    box(bm, (0, 0, 0.09), (0.26, 0.26, 0.18))
    mod_bevel(mk("Crate_left", bm, "wood_pale", F, loc=(-1.3, -1.2, 0.0), rot=(0, 0, 0.5)), 0.003, 1)




# ---------------------------------------------------------------- storytelling props (v2)
def build_storytelling():
    P = "SET_props"
    # struggling houseplant on the sill: clay pot, wire stems, a few drooping browned paper leaves
    sx, sy, sz = 0.47, back_y(0.56) - 0.035, WIN["z0"] + 0.009
    bm = new_bm()
    lathe(bm, [(0, 0), (0.028, 0), (0.034, 0.012), (0.042, 0.055), (0.045, 0.06), (0.04, 0.06), (0.038, 0.052), (0, 0.05)], 22)
    mk("Plant_pot", bm, "pot", P, loc=(sx, sy, sz), smooth=True)
    bm = new_bm()
    cyl(bm, (0, 0, 0.0), 0.034, 0.006, segs=16)
    mk("Plant_soil", bm, "dark", P, loc=(sx, sy, sz + 0.055))
    leaves = []
    for k, (ang, ln, droop) in enumerate(((0.3, 0.12, 0.9), (1.7, 0.10, 1.2), (2.9, 0.13, 0.6), (4.2, 0.09, 1.4), (5.3, 0.11, 1.0))):
        d = Vector((math.cos(ang), math.sin(ang), 0))
        pts = []
        for i in range(8):
            t = i / 7
            pts.append((sx + d.x * ln * t * 0.7, sy + d.y * ln * t * 0.7, sz + 0.055 + ln * math.sin(t * 1.2) * (1 - droop * t * 0.4)))
        bm = new_bm()
        tube(bm, pts, 0.0015, 4)
        mk(f"Plant_stem_{k + 1}", bm, "brass", P)
        e = Vector(pts[-1])
        bm = new_bm()

        def f(u, v, e=e, d=d, droop=droop):
            w = 0.018 * math.sin(math.pi * v) ** 0.8 * (u * 2 - 1)
            L = 0.055 * v
            nrm = Vector((-d.y, d.x, 0))
            return Vector(e + d * L * 0.7 + nrm * w + Vector((0, 0, -L * droop * 0.7 - 0.01 * u)))
        psurf(bm, 3, 6, f, facing=(0, 0, 1))
        o = mk(f"Plant_leaf_{k + 1}", bm, "leaf", P, smooth=True)
        mod_solid(o, 0.0008)
    # two old framed photographs on the back wall (right of the poster)
    for k, (px, pz, w, h, m_, rz) in enumerate(((1.02, 1.10, 0.10, 0.13, "photo_a", 0.03), (1.25, 1.04, 0.09, 0.115, "photo_b", -0.04))):
        by = back_y(pz) - 0.012
        bm = new_bm()
        box(bm, (0, 0, 0), (w + 0.026, 0.014, h + 0.026))
        o = mk(f"Photo_frame_{k + 1}", bm, "wood_dark", P, loc=(px, by, pz), rot=(0, rz, 0))
        mod_bevel(o, 0.002, 1)
        bm = new_bm()
        psurf(bm, 2, 2, lambda u, v, w=w, h=h: Vector(((u - 0.5) * w, -0.0085, (v - 0.5) * h)), facing=(0, -1, 0))
        mk(f"Photo_{k + 1}", bm, m_, P, loc=(px, by, pz), rot=(0, rz, 0))
    # the only mug: hand-sculpted clay, on the desk
    bm = new_bm()
    lathe(bm, [(0, 0), (0.03, 0), (0.034, 0.006), (0.034, 0.07), (0.03, 0.07), (0.03, 0.01), (0, 0.01)], 20)
    tube(bm, [(0.034 + 0.018 * math.sin(t), 0, 0.058 - 0.044 * t / math.pi * 1.0) for t in [math.pi * k / 8 for k in range(9)]], 0.006, 6)
    mk("Mug_clay", bm, "mug", P, loc=(1.2, 0.9, 0.47), rot=(0, 0, 0.6), smooth=True)


def look(loc, target):
    return (Vector(target) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler()


def make_camera(name, loc, target, lens, fstop=None, focus=None):
    cd = bpy.data.cameras.new(name)
    cd.lens, cd.sensor_width, cd.clip_start = lens, 36, 0.01
    o = bpy.data.objects.new(name, cd)
    o.location, o.rotation_euler = loc, look(loc, target)
    if fstop:
        cd.dof.use_dof = True
        cd.dof.aperture_fstop = fstop          # Blender f-stop = real f-stop / 4
        cd.dof.focus_distance = (Vector(focus or target) - Vector(loc)).length
        cd.dof.aperture_blades = 7
    C["CAMERAS"].objects.link(o)
    return o


def lights_and_cameras(args):
    # cold blue-grey window light is the room's key: large area behind the glass (hidden from rays)
    # lead look-dev v3: desaturated rain-grey-blue window key, restrained tungsten practicals
    wl = make_light("Light_window_cool", "AREA", (0.55, 2.0, 1.0), (0.56, 0.66, 0.84), 2600.0, target=(0.0, -0.6, 0.0), size=(1.2, 1.8))
    wl.visible_camera = wl.visible_transmission = wl.visible_glossy = False
    for nm, e, col in (("Light_bulb", 22.0, (1.0, 0.62, 0.32)), ("Light_table_lamp", 5.0, (1.0, 0.6, 0.3)),
                       ("Light_desk_lamp", 26.0, (1.0, 0.63, 0.33))):
        ob = bpy.data.objects.get(nm)
        if ob is not None:
            ob.data.energy, ob.data.color = e, col
    # motivated bounce: the desk lamp's pool on the desk top spills onto the collection shelf's jars
    make_light("Light_desk_bounce", "AREA", (1.0, 0.45, 0.55), (1.0, 0.7, 0.45), 6.0, target=(1.35, -0.3, 0.6), size=(0.35, 0.25))
    if args["light"] == "neutral":
        for ob in list(C["LIGHTS"].objects):
            if ob.name != "Light_window_cool":
                ob["on"] = 0.0
        wl["on"] = 0.0
        make_light("Light_neutral_top", "AREA", (0.0, 0.0, 2.6), (1, 1, 1), 380.0, target=(0, 0, 0), size=(3.5, 3.5))
        make_light("Light_neutral_front", "AREA", (0.0, -3.4, 1.4), (1, 1, 1), 220.0, target=(0, 0, 0.5), size=(3.0, 2.0))
    make_camera("Cam_wide_establishing", (0.08, -2.5, 0.5), (0.08, 1.45, 0.64), 24, fstop=2.8, focus=(0.05, 0.9, 0.6))
    make_camera("Cam_s02_medium_bed", (0.2, -0.75, 0.62), (-0.95, 0.15, 0.5), 32, fstop=1.4, focus=(-0.9, 0.1, 0.5))
    dolly = make_camera("Cam_s08_shelf_dolly", (0.5, -0.65, 0.62), (1.4, -0.65, 0.58), 30, fstop=1.2, focus=(1.4, -0.3, 0.6))
    try:
        bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    except Exception:
        pass
    for fr, y in ((1, -0.65), (120, 0.2)):
        dolly.location = (0.5, y, 0.62)
        dolly.keyframe_insert("location", frame=fr)
    dolly.location = (0.5, -0.65, 0.62)
    make_camera("Cam_s09_calendar", (-0.45, 0.35, 0.88), (-0.48, 1.45, 0.86), 45, fstop=1.4, focus=(-0.48, 1.45, 0.86))
    make_camera("Cam_s11_shelf_macro", (0.95, -0.13, 0.5), (1.4, -0.13, 0.5), 60, fstop=4.0, focus=(1.31, -0.13, 0.5))
    make_camera("Cam_overview", (1.3, -3.7, 2.5), (-0.1, 0.2, 0.55), 20)
    mats = {"floor": ((-0.3, -0.5, 0.28), (-0.3, 0.05, 0.0), 50), "wallpaper": ((-0.3, 0.95, 0.58), (-0.42, 1.45, 0.6), 50),
            "plaster": ((-0.3, 0.85, 1.22), (-0.32, 1.45, 1.3), 50), "blanket": ((-0.45, 0.1, 0.62), (-1.0, 0.2, 0.38), 60),
            "jar": ((0.53, 0.78, 0.46), (0.49, 1.29, 0.42), 85), "poster": ((-0.05, 0.5, 1.0), (-0.05, 1.45, 1.0), 50),
            "desk": ((0.75, 0.9, 0.78), (1.2, 0.7, 0.47), 50), "mug": ((0.97, 0.55, 0.62), (1.2, 0.9, 0.5), 85)}
    for k, (l, t, ln) in mats.items():
        make_camera(f"Cam_mat_{k}", l, t, ln, fstop=2.0, focus=t)
        VIEWS[f"mat_{k}"] = f"Cam_mat_{k}"
        RES[f"mat_{k}"] = (1280, 960)
    empty("Mark_arthur_bed_edge", (-0.75, 0.15, 0.34), "MARKS", rot=(0, 0, math.radians(-90)), size=0.2)
    empty("Mark_arthur_standing", (-0.1, -0.55, 0.0), "MARKS", size=0.2)
    empty("Mark_arthur_desk", (0.72, 0.62, 0.0), "MARKS", rot=(0, 0, math.radians(90)), size=0.2)


VIEWS = {"wide": "Cam_wide_establishing", "s02": "Cam_s02_medium_bed", "s08": "Cam_s08_shelf_dolly",
         "s09": "Cam_s09_calendar", "s11": "Cam_s11_shelf_macro", "overview": "Cam_overview"}
RES = {"wide": (1920, 864), "s02": (1920, 1080), "s08": (1920, 1080), "s09": (1920, 1080), "s11": (1920, 1080),
       "overview": (1920, 1080)}


def setup_render(samples, res_pct, haze, light):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
            if any(d.type == kind for d in prefs.devices):
                for d in prefs.devices:
                    d.use = d.type == kind
                sc.cycles.device = "GPU"
                break
        except TypeError:
            continue
    cy = sc.cycles
    cy.samples = samples
    cy.use_adaptive_sampling, cy.adaptive_threshold = True, 0.02
    cy.use_denoising = True
    cy.max_bounces, cy.transmission_bounces, cy.glossy_bounces, cy.transparent_max_bounces = 12, 12, 4, 12
    cy.diffuse_bounces, cy.volume_bounces = 4, 1
    cy.caustics_reflective = cy.caustics_refractive = False
    cy.sample_clamp_indirect = 6.0
    sc.render.resolution_percentage = res_pct
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_depth = "8"
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast" if light != "neutral" else "AgX - Base Contrast"
    except TypeError:
        pass
    sc.view_settings.exposure = 0.0
    sc.render.fps = 24
    sc.frame_start, sc.frame_end = 1, 120
    w = bpy.data.worlds.new("World")
    w.use_nodes = True
    bgn = w.node_tree.nodes["Background"]
    bgn.inputs["Color"].default_value = (0.006, 0.008, 0.012, 1.0) if light != "neutral" else (0.3, 0.3, 0.3, 1.0)
    if haze:
        nt = w.node_tree
        vs = nt.nodes.new("ShaderNodeVolumeScatter")
        vs.inputs["Density"].default_value = 0.015
        vs.inputs["Anisotropy"].default_value = 0.4
        nt.links.new(vs.outputs[0], nt.nodes["World Output"].inputs["Volume"])
    sc.world = w


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    a = {"render": "", "res_pct": 100, "samples": 128, "haze": False, "save": False, "out": "set/apartment/preview",
         "frame": None, "disp": True, "light": "cinematic", "fill": "partial", "realize_pebbles": False, "no_sim": False}
    i = 0
    while i < len(argv):
        k = argv[i]
        if k in ("--render", "--out", "--light", "--fill"):
            a[k[2:]] = argv[i + 1]; i += 1
        elif k in ("--samples", "--res-pct", "--frame"):
            a[k[2:].replace("-", "_")] = int(argv[i + 1]); i += 1
        elif k in ("--haze", "--save", "--realize-pebbles", "--no-sim"):
            a[k[2:].replace("-", "_")] = True
        elif k == "--no-disp":
            a["disp"] = False
        i += 1
    return a


EXT = os.path.join(ROOT, "assets", "external", "polyhaven")


def place_prop(root, loc, rot_z_deg, tilt=True):
    """(Re)place an imported prop: scale about its base centre, hand-made 0.5-2 degree lean and tiny non-uniform scale."""
    rr = random.Random(hash(root.name) & 0xFFFF)
    s = root["_s"]
    sc = Vector((s * rr.uniform(0.985, 1.015), s * rr.uniform(0.985, 1.015), s * rr.uniform(0.985, 1.015)))
    t = [math.radians(rr.choice((-1, 1)) * rr.uniform(0.5, 2.0)) if tilt else 0.0 for _ in range(2)]
    rot = Euler((t[0], t[1], math.radians(rot_z_deg)))
    o = Vector(root["_o"])
    root.scale, root.rotation_euler = sc, rot
    root.location = Vector(loc) - rot.to_matrix() @ Vector((sc[i] * o[i] for i in range(3)))


def import_gltf(asset_id, loc, rot_z, height, coll, tilt=True):
    """Import assets/external/polyhaven/<id>/<id>.gltf under one empty `Prop_<id>`, scaled to `height` BU.
    Returns (root, meshes, model-space bbox) or None if the file is missing (caller keeps the procedural prop)."""
    path = os.path.join(EXT, asset_id, asset_id + ".gltf")
    if not os.path.exists(path):
        print(f"asset {asset_id} missing, keeping procedural prop", flush=True)
        return None
    before = set(bpy.data.objects)
    try:
        bpy.ops.import_scene.gltf(filepath=path)
    except Exception as e:  # noqa: BLE001
        print("gltf import failed", asset_id, e, flush=True)
        return None
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == "MESH"]
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    mn = Vector(min(p[i] for p in pts) for i in range(3))
    mx = Vector(max(p[i] for p in pts) for i in range(3))
    root = bpy.data.objects.new(f"Prop_{asset_id}", None)
    root.empty_display_size = 0.05
    C[coll].objects.link(root)
    root["ext_asset"] = asset_id
    root["_s"] = height / (mx.z - mn.z)
    root["_o"] = ((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z)
    for o in new:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        C[coll].objects.link(o)
        o["ext_asset"] = asset_id
        if o.parent is None:
            o.parent = root
    place_prop(root, loc, rot_z, tilt)
    bpy.context.view_layer.update()
    return root, meshes, (mn, mx)


def drop(*names):
    for n in names:
        o = bpy.data.objects.get(n)
        if o is not None:
            bpy.data.objects.remove(o, do_unlink=True)


def swap_models():
    """Replace procedural props by CC0 Poly Haven models where they read better (see assets/external/LICENSES.md)."""
    P, F = "SET_props", "SET_furniture"
    # desk lamp: the model replaces arm + shade; the existing light and emissive bulb move to the new head
    tz = 0.47
    r = import_gltf("desk_lamp_arm_01", (1.33, 1.0, tz), 0, 0.42, P)
    if r:
        root, meshes, (mn, mx) = r
        cx, cy = (mn.x + mx.x) / 2, (mn.y + mx.y) / 2
        allp = [o.matrix_world @ v.co for o in meshes for v in o.data.vertices]
        dmax = max(math.hypot(p.x - cx, p.y - cy) for p in allp)
        head = [p for p in allp if math.hypot(p.x - cx, p.y - cy) > 0.8 * dmax]     # the shade is the far end of the arm
        hc = sum(head, Vector()) / max(1, len(head))
        hdir = math.atan2(hc.y - cy, hc.x - cx)
        want = math.atan2(0.62 - 1.0, 1.12 - 1.33)            # head leans toward the desk centre
        place_prop(root, (1.33, 1.0, tz), math.degrees(want - hdir), tilt=False)
        bpy.context.view_layer.update()
        hw = root.matrix_world @ hc
        lt = bpy.data.objects["Light_desk_lamp"]
        lt.location = hw + Vector((0, 0, -0.03))
        lt.rotation_euler = look(lt.location, (1.12, 0.6, tz))
        bl = bpy.data.objects.get("DeskLamp_bulb")
        if bl:
            bl.location, bl.rotation_euler = lt.location, (0, 0, 0)
            bl.scale = (0.8, 0.8, 0.8)
        drop("DeskLamp_arm", "DeskLamp_shade")
    # alarm clock on the bedside table
    r = import_gltf("alarm_clock_01", (-0.73, 1.32, 0.36), 200, 0.07, P)
    if r:
        drop("AlarmClock", "AlarmClock_dial")
    # chest of drawers (front faces +X, into the room)
    r = import_gltf("vintage_wooden_drawer_01", (-1.32, -1.0, 0.0), 90, 0.55, F)
    if r:
        drop("Chest_of_drawers")
    # foreground crate
    r = import_gltf("wooden_crate_01", (1.05, -0.98, 0.0), 12, 0.2, F)
    if r:
        drop("Crate_right")
    # picture frames (photos stay as planes just in front of the frame)
    for k, (px, pz, rz) in enumerate(((1.02, 1.10, 0.03), (1.25, 1.04, -0.04))):
        by = back_y(pz) - 0.012
        r = import_gltf("hanging_picture_frame_01", (px, by, pz - 0.075), 0, 0.15, P, tilt=False)
        if r:
            root = r[0]
            root.rotation_euler = (0, rz, 0)
            drop(f"Photo_frame_{k + 1}")
            ph = bpy.data.objects.get(f"Photo_{k + 1}")
            if ph:
                ph.location.y -= 0.004
                ph.scale = (0.85, 1, 0.85)
    # potted plant on the sill, kept small and leaning (a struggling plant)
    r = import_gltf("potted_plant_02", (0.47, back_y(0.56) - 0.04, WIN["z0"] + 0.009), 20, 0.11, P)
    if r:
        for nm in list(bpy.data.objects.keys()):
            if nm.startswith("Plant_"):
                drop(nm)
        r[0].rotation_euler.x += math.radians(5)


def peeling_flap():
    """A corner of wallpaper peeling off the wall near the bed head."""
    bm = new_bm()
    x0, z0, w, h = -0.34, 0.52, 0.13, 0.15

    def f(u, v):
        x, z = x0 + w * u, z0 + h * v
        d = max(0.0, (u + v - 1.0))                # peel from the top-right corner
        curl = 0.05 * d * d * 3.0
        return Vector((x - 0.02 * d, back_y(z) - 0.004 - curl, z - 0.03 * d))
    psurf(bm, 10, 10, f, facing=(0, -1, 0))
    mk("Wallpaper_peel", bm, "wall_back", "SET_props", smooth=True)
    bm = new_bm()
    box(bm, (x0 + w * 0.62, back_y(z0 + h * 0.62) - 0.0015, z0 + h * 0.62), (w * 0.8, 0.0015, h * 0.8), mi=0)
    mk("Wallpaper_peel_bare", bm, "paper", "SET_props")


def build(args):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    for n in ("SET_architecture", "SET_walls_removable", "SET_furniture", "SET_props", "SET_jars", "LIGHTS", "CAMERAS", "MARKS"):
        C[n] = bpy.data.collections.new(n)
        sc.collection.children.link(C[n])
    OPT["fill"], OPT["realize"] = args["fill"], args["realize_pebbles"]
    M.update(SM.build_all())
    if not args["disp"]:
        for m in bpy.data.materials:
            m.displacement_method = "BUMP"
    pebble_meshes(6)
    build_architecture()
    build_bed()
    build_rug_and_floor_props()
    build_bulb()
    build_wall_dressing()
    build_low_table_and_jars()
    build_chair()
    build_desk()
    build_shelving()
    build_foreground()
    build_storytelling()
    peeling_flap()
    swap_models()
    lights_and_cameras(args)
    setup_render(args["samples"], args["res_pct"], args["haze"], args["light"])


def render(args):
    sc = bpy.context.scene
    names = []
    for v in [v.strip() for v in args["render"].split(",") if v.strip()]:
        names += list(VIEWS) if v == "all" else ([k for k in VIEWS if k.startswith("mat_")] if v == "mat" else [v])
    out_dir = args["out"] if os.path.isabs(args["out"]) else os.path.join(ROOT, "renders", args["out"])
    os.makedirs(out_dir, exist_ok=True)
    for n in names:
        sc.camera = bpy.data.objects[VIEWS[n]]
        sc.render.resolution_x, sc.render.resolution_y = RES[n]
        if n == "overview":
            for nm in ("Ceiling", "Wall_right", "Beam_1", "Beam_2", "Beam_3"):
                bpy.data.objects[nm]["camera_visible"] = 0.0
            for nm in ("Window_backdrop_sky", "Window_silhouettes"):
                bpy.data.objects[nm].visible_camera = False
        else:
            for nm in ("Ceiling", "Wall_right", "Beam_1", "Beam_2", "Beam_3"):
                bpy.data.objects[nm]["camera_visible"] = 1.0
            for nm in ("Window_backdrop_sky", "Window_silhouettes"):
                bpy.data.objects[nm].visible_camera = True
        sc.view_settings.exposure = EXPO.get(n, 0.8 if n.startswith("mat_") else 0.0) + (EXPO.get("neutral", 0.0) if args["light"] == "neutral" else 0.0)
        sc.frame_set(args["frame"] if args["frame"] is not None else (60 if n == "s08" else 1))
        sc.render.filepath = os.path.join(out_dir, f"{n}.png")
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"rendered {sc.render.filepath} in {time.time() - t0:.0f}s", flush=True)


EXPO = {"s11": 1.3, "s08": 0.9, "s02": 0.8, "s09": 0.5, "overview": 0.0, "wide": 1.0}


def main():
    args = parse_args()
    t0 = time.time()
    build(args)
    print(f"built set in {time.time() - t0:.0f}s: {len(bpy.data.objects)} objects, {len(bpy.data.materials)} materials", flush=True)
    if args["render"]:
        render(args)
    if args["save"]:
        os.makedirs(os.path.dirname(BLEND_OUT), exist_ok=True)
        bpy.context.scene.frame_set(1)
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
        print("saved", BLEND_OUT, flush=True)


main()
