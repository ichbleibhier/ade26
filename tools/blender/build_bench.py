"""Bedside craftsmanship benchmark (owner review 2026-12-13, docs/SET_REVIEW_2026-12-13.md).

One hero corner of Arthur's room built to final quality, the way a miniature artist would:
individual basswood floor strips (own width, cupping, twist, nails), an uneven plaster wall
under separate printed-paper wallpaper strips (thickness, seams, a peel, a tear), a milk-painted
bedside table built from separate boards, a hand-thrown glazed mug, cloth-bound books with page
blocks, a pleated fabric lamp shade, a CC0 alarm clock, a glass jar with cast-iron fragments,
a handwritten workout note, and the corner of Arthur's iron bed with a draped blanket.

  blender -b --factory-startup -P tools/blender/build_bench.py -- [--render VIEWS] [--light cinematic|neutral]
        [--res-pct N] [--samples N] [--out DIR] [--save]
  views: cine, macro_mug, macro_table, macro_floor, macro_wall, macro_books, macro_clock, macro_jar,
         macro_shade, or 'all' / 'macros'

Scale: 1 BU ~ 25 cm of real miniature (MM = 0.004 BU per real mm). Arthur is 1.0 BU tall; his
hand is ~0.28 BU long, so props are sized for those hands. Deterministic (seeded).
"""
import math
import os
import random
import sys
import time

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils import noise as mn

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from clay_materials import G, MM, fingerprints, set_input, srgb  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
EXT = os.path.join(ROOT, "assets", "external", "polyhaven")
TEX = os.path.join(ROOT, "assets", "textures", "bench")
R = random.Random(2626)
COLL = {}


# ============================================================== geometry helpers
def nz(p, f=1.0, seed=0.0):
    return mn.noise(Vector((p[0] * f + seed, p[1] * f + seed * 1.7, p[2] * f + seed * 0.3)))


def fbm(p, f, oct=3, seed=0.0):
    s, a, tot = 0.0, 1.0, 0.0
    for i in range(oct):
        s += a * nz(p, f * (2 ** i), seed + i * 11.3)
        tot += a
        a *= 0.5
    return s / tot


def box_mesh(name, sx, sy, sz, nx, ny, nz_, deform=None):
    """Closed box centred at origin, every face a grid (so it can be bent, cupped, chipped)."""
    bm = bmesh.new()
    hx, hy, hz = sx / 2, sy / 2, sz / 2

    def grid(origin, u, v, nu, nv):
        vs = []
        for j in range(nv + 1):
            row = []
            for i in range(nu + 1):
                row.append(bm.verts.new(origin + u * (i / nu) + v * (j / nv)))
            vs.append(row)
        for j in range(nv):
            for i in range(nu):
                bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
    V = Vector
    grid(V((-hx, -hy, hz)), V((sx, 0, 0)), V((0, sy, 0)), nx, ny)            # top
    grid(V((-hx, hy, -hz)), V((sx, 0, 0)), V((0, -sy, 0)), nx, ny)           # bottom
    grid(V((-hx, -hy, -hz)), V((sx, 0, 0)), V((0, 0, sz)), nx, nz_)          # front (-Y)
    grid(V((hx, hy, -hz)), V((-sx, 0, 0)), V((0, 0, sz)), nx, nz_)           # back
    grid(V((-hx, hy, -hz)), V((0, -sy, 0)), V((0, 0, sz)), ny, nz_)          # left
    grid(V((hx, -hy, -hz)), V((0, sy, 0)), V((0, 0, sz)), ny, nz_)           # right
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if deform:
        for v in bm.verts:
            v.co = deform(v.co.copy())
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return me


def lathe_mesh(name, prof, segs=64, deform=None):
    """prof: list of (r, z) from the axis round to the axis (closed solid)."""
    bm = bmesh.new()
    rings = []
    for (r, z) in prof:
        ring = []
        for k in range(segs):
            a = 2 * math.pi * k / segs
            ring.append(bm.verts.new((max(r, 0.0) * math.cos(a), max(r, 0.0) * math.sin(a), z)))
        rings.append(ring)
    for i in range(len(rings) - 1):
        for k in range(segs):
            k2 = (k + 1) % segs
            try:
                bm.faces.new((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]))
            except ValueError:
                pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    # collapsed axis rings leave degenerate faces: dissolve them
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if deform:
        for v in bm.verts:
            v.co = deform(v.co.copy())
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return me


def tube_mesh(name, pts, r, segs=16, rscale=None):
    bm = bmesh.new()
    rings = []
    for i, p in enumerate(pts):
        p = Vector(p)
        t = (Vector(pts[min(i + 1, len(pts) - 1)]) - Vector(pts[max(i - 1, 0)])).normalized()
        a = t.orthogonal().normalized()
        b = t.cross(a)
        rr = r * (rscale(i / (len(pts) - 1)) if rscale else 1.0)
        rings.append([bm.verts.new(p + (a * math.cos(2 * math.pi * k / segs) + b * math.sin(2 * math.pi * k / segs)) * rr)
                      for k in range(segs)])
    for i in range(len(rings) - 1):
        for k in range(segs):
            bm.faces.new((rings[i][k], rings[i][(k + 1) % segs], rings[i + 1][(k + 1) % segs], rings[i + 1][k]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return me


def obj(name, me, mat, coll="BENCH", loc=(0, 0, 0), rot=(0, 0, 0), smooth=True, parent=None):
    o = bpy.data.objects.new(name, me)
    if mat is not None:
        for m in (mat if isinstance(mat, (list, tuple)) else [mat]):
            me.materials.append(m)
    o.location, o.rotation_euler = loc, rot
    COLL[coll].objects.link(o)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    if parent is not None:
        o.parent = parent
    return o


def bevel(o, w, seg=2, angle=35):
    m = o.modifiers.new("bevel", "BEVEL")
    m.width, m.segments, m.limit_method, m.angle_limit = w, seg, "ANGLE", math.radians(angle)
    m.harden_normals = False
    return m


def subsurf(o, lv=1, rl=None):
    m = o.modifiers.new("subsurf", "SUBSURF")
    m.levels, m.render_levels = lv, (rl if rl is not None else lv)
    return m


def solidify(o, t, offset=-1.0):
    m = o.modifiers.new("solidify", "SOLIDIFY")
    m.thickness, m.offset = t, offset
    return m


def empty(name, loc=(0, 0, 0), rot=(0, 0, 0), coll="BENCH"):
    e = bpy.data.objects.new(name, None)
    e.location, e.rotation_euler = loc, rot
    e.empty_display_size = 0.05
    COLL[coll].objects.link(e)
    return e


# ============================================================== material helpers
def g_new(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    return mat, G(mat)


def img(path, noncolor=False):
    if not os.path.exists(path):
        return None
    i = bpy.data.images.load(path, check_existing=True)
    if noncolor:
        i.colorspace_settings.name = "Non-Color"
    return i


def scan_tex(g, tid, kind, vec, noncolor):
    im = img(os.path.join(EXT, tid, f"{tid}_{kind}.jpg"), noncolor)
    if im is None:
        return None
    t = g.node("ShaderNodeTexImage", image=im, interpolation="Linear", projection="BOX", extension="REPEAT")
    t.projection_blend = 0.3
    g.link(vec, t.inputs["Vector"])
    return t.outputs["Color"]


def lum(g, col):
    n = g.node("ShaderNodeRGBToBW")
    g.link(col, n.inputs[0])
    return n.outputs[0]


def rand_vec(g, scale=17.0):
    oi = g.node("ShaderNodeObjectInfo")
    v = g.node("ShaderNodeCombineXYZ")
    g.link(g.mul(oi.outputs["Random"], scale), v.inputs[0])
    g.link(g.mul(oi.outputs["Random"], scale * 0.61), v.inputs[1])
    g.link(g.mul(oi.outputs["Random"], scale * 0.37), v.inputs[2])
    return v.outputs[0], oi.outputs["Random"]


def edge_mask(g, radius, lo=0.03, hi=0.2):
    """Worn edges/corners: where the bevel-rounded normal departs from the true normal."""
    bv = g.node("ShaderNodeBevel")
    bv.inputs["Radius"].default_value = radius
    bv.samples = 8
    geo = g.node("ShaderNodeNewGeometry")
    d = g.vmath("DOT_PRODUCT", bv.outputs["Normal"], geo.outputs["Normal"]).outputs["Value"]
    return g.smooth(lo, hi, g.math("SUBTRACT", 1.0, d))


def ao_mask(g, dist, lo=0.05, hi=0.7):
    ao = g.node("ShaderNodeAmbientOcclusion")
    ao.inputs["Distance"].default_value = dist
    ao.samples = 8
    return g.smooth(lo, hi, g.math("SUBTRACT", 1.0, ao.outputs["AO"]))


def principled(g, color, rough, metallic=0.0, normal=None, spec=0.5, **extra):
    b = g.node("ShaderNodeBsdfPrincipled")
    g._sock(b.inputs["Base Color"], color)
    g._sock(b.inputs["Roughness"], rough)
    b.inputs["Metallic"].default_value = metallic
    set_input(b, "Specular IOR Level", spec)
    for k, v in extra.items():
        if k in b.inputs:
            g._sock(b.inputs[k], v)
    if normal is not None:
        g.link(normal, b.inputs["Normal"])
    return b


def bump(g, h, strength, dist, normal=None):
    b = g.node("ShaderNodeBump")
    b.inputs["Strength"].default_value = strength
    b.inputs["Distance"].default_value = dist
    g.link(h, b.inputs["Height"])
    if normal is not None:
        g.link(normal, b.inputs["Normal"])
    return b.outputs["Normal"]


def nmap(g, col, strength):
    n = g.node("ShaderNodeNormalMap")
    n.inputs["Strength"].default_value = strength
    g.link(col, n.inputs["Color"])
    return n.outputs["Normal"]


def out(g, shader, volume=None, disp=None):
    o = g.node("ShaderNodeOutputMaterial")
    g.link(shader, o.inputs["Surface"])
    if volume is not None:
        g.link(volume, o.inputs["Volume"])
    if disp is not None:
        g.link(disp, o.inputs["Displacement"])
    return o


def mix_shader(g, fac, a, b):
    a = a.outputs[0] if hasattr(a, "outputs") else a
    b = b.outputs[0] if hasattr(b, "outputs") else b
    m = g.node("ShaderNodeMixShader")
    g._sock(m.inputs[0], fac)
    g.link(a, m.inputs[1])
    g.link(b, m.inputs[2])
    return m.outputs[0]


# ============================================================== materials
def m_wood(name, tint, tile=0.07, stain=0.45, paint=None, paint_rough=0.62, along="Y", edge_r=0.004, ring=None,
           hand_wear=None):
    """Miniature basswood/pine: scanned grain at miniature scale, unique per piece (object random),
    wiped stain, scratches, dirt packed into joints, worn edges; optional milk paint chipped to wood."""
    mat, g = g_new(name)
    co = g.node("ShaderNodeTexCoord").outputs["Object"]
    rv, rnd = rand_vec(g)
    rot = (0.0, 0.0, 0.0) if along == "Y" else (0.0, 0.0, math.pi / 2)
    vec = g.mapping(g.vmath("ADD", co, rv).outputs[0], scale=(1 / tile, 1 / tile, 1 / tile), rot=rot)
    d = scan_tex(g, "fine_grained_wood", "diffuse", vec, False)
    n = scan_tex(g, "fine_grained_wood", "nor_gl", vec, True)
    rr = scan_tex(g, "fine_grained_wood", "rough", vec, True)
    grain = g.math("DIVIDE", lum(g, d), 0.09) if d is not None else 1.0
    v = g.add(g.mul(g.math("SUBTRACT", grain, 1.0), 1.1), 1.0)
    v = g.mul(v, g.remap(rnd, 0.0, 1.0, 0.6, 1.25))                         # each piece its own tone
    wipe = g.remap(g.noise(g.mapping(co, scale=(9.0, 2.0, 9.0) if along == "Y" else (2.0, 9.0, 9.0)), 1.0, 3.0), 0.3, 0.7,
                   1.0 - stain, 1.0)
    col = g.hsv(srgb(*tint), g.remap(rnd, 0, 1, 0.48, 0.53), 1.0, g.mul(v, wipe))
    # scratches: fine stretched voronoi edges, lighter, only in places
    scr = g.voronoi(g.mapping(co, scale=(260.0, 18.0, 260.0) if along == "Y" else (18.0, 260.0, 260.0), rot=(0, 0, 0.25)), 1.0,
                    feature="DISTANCE_TO_EDGE")
    scr = g.mul(g.math("SUBTRACT", 1.0, g.smooth(0.0, 0.02, scr)), g.smooth(0.55, 0.65, g.noise(co, 7.0, 2.0)))
    col = g.mix(g.mul(scr, 0.35), col, g.hsv(srgb(*tint), 0.5, 0.8, 1.7))
    edge = edge_mask(g, edge_r * 2.0)
    dirt = ao_mask(g, 0.012, 0.1, 0.8)
    rough = g.add(g.mul(rr, 0.35) if rr is not None else 0.35, 0.35)
    rough = g.add(rough, g.mul(scr, -0.1))
    nrm = nmap(g, n, 0.5) if n is not None else None
    if paint is not None:
        pv = g.remap(g.noise(co, 25.0, 3.0), 0.3, 0.7, 0.88, 1.06)
        pcol = g.hsv(srgb(*paint), 0.5, 1.0, pv)
        brush = g.noise(g.mapping(co, scale=(420.0, 30.0, 30.0) if along == "X" else (30.0, 420.0, 30.0)), 1.0, 2.0)
        chips = g.smooth(0.68, 0.71, g.noise(g.mapping(co, scale=(1.0, 1.0, 3.0)), 30.0, 5.0, 0.7))
        rub = g.smooth(0.35, 0.55, g.noise(co, 14.0, 3.0))           # edges rubbed through only in places
        worn = g.math("MAXIMUM", g.mul(g.mul(edge, 2.5), rub), chips, clamp=True)
        if hand_wear is not None:                     # where hands touch every day: paint rubbed thin
            hw = g.smooth(hand_wear[1], 0.0, g.vmath("DISTANCE", co, hand_wear[0]).outputs["Value"])
            worn = g.math("MAXIMUM", worn, g.mul(hw, g.smooth(0.35, 0.6, g.noise(co, 60.0, 3.0))), clamp=True)
        col = g.mix(g.math("SUBTRACT", 1.0, worn), col, pcol)
        rough = g.mix(g.math("SUBTRACT", 1.0, worn), rough, g.add(paint_rough, g.mul(brush, 0.08)))
        nrm = bump(g, g.add(g.mul(brush, 0.6), g.mul(g.math("SUBTRACT", 1.0, worn), 0.5)), 0.6, 0.3 * MM, nrm)
    else:
        col = g.mix(g.mul(edge, 0.5), col, g.hsv(srgb(*tint), 0.5, 0.85, 1.5))
    geo = g.node("ShaderNodeNewGeometry")
    up = g.node("ShaderNodeSeparateXYZ")
    g.link(geo.outputs["Normal"], up.inputs[0])
    dust = g.mul(g.mul(g.smooth(0.7, 0.95, up.outputs["Z"]), g.smooth(0.5, 0.75, g.noise(co, 40.0, 3.0))), 0.15)
    col = g.mix(dust, col, srgb(118, 108, 94))
    rough = g.add(rough, g.mul(dust, 0.2))
    if ring is not None:                              # old mug ring, soaked into the finish
        dd = g.vmath("DISTANCE", co, ring[0]).outputs["Value"]
        rg = g.mul(g.smooth(ring[1] - 0.004, ring[1], dd), g.smooth(ring[1] + 0.004, ring[1], dd))
        col = g.mix(g.mul(rg, 0.55), col, srgb(52, 36, 22))
    col = g.mix(g.mul(dirt, 0.75), col, srgb(26, 20, 15))
    b = principled(g, col, g.math("ADD", rough, 0.0, clamp=True), normal=nrm, spec=0.45)
    out(g, b.outputs[0])
    return mat


def m_iron(name, oxide=0.55, base=(0.22, 0.21, 0.2, 1.0), seed=0.0, edge_r=0.0025):
    """Cast iron: metallic 1 where bare (worn bright on high points), metallic 0 oxide/scale in crevices.
    Metallic is a switch, so it is two shaders mixed, not a metallic slider."""
    mat, g = g_new(name)
    co = g.node("ShaderNodeTexCoord").outputs["Object"]
    rv, _ = rand_vec(g, 9.0)
    co = g.vmath("ADD", co, rv).outputs[0]
    pits = g.math("SUBTRACT", 1.0, g.smooth(0.0, 0.25, g.voronoi(co, 900.0)))
    pits = g.mul(pits, g.smooth(0.4, 0.6, g.noise(co, 140.0, 2.0)))
    h = g.add(g.mul(g.noise(co, 380.0, 4.0, 0.6), 0.5), g.mul(pits, -0.8))
    nrm = bump(g, h, 0.5, 0.12 * MM)
    crev = ao_mask(g, 0.006, 0.05, 0.6)
    patch = g.smooth(0.5, 0.7, g.noise(co, 120.0, 4.0, 0.6))
    ox = g.math("MULTIPLY", g.add(g.mul(crev, 1.2), g.mul(patch, oxide)), 1.0, clamp=True)
    edge = edge_mask(g, edge_r, 0.05, 0.3)
    bright = g.mul(edge, g.math("SUBTRACT", 1.0, ox))
    metal = principled(g, g.mix(bright, base, (0.45, 0.44, 0.42, 1.0)), g.remap(bright, 0, 1, 0.48, 0.25), metallic=1.0,
                       normal=nrm)
    ocol = g.mix(g.math("MULTIPLY", ox, 1.2, clamp=True), srgb(26, 24, 22), g.mix(g.noise(co, 200.0, 3.0), srgb(84, 42, 18), srgb(46, 26, 14)))
    oxs = principled(g, ocol, 0.85, normal=nrm, spec=0.3)
    # mostly dull mill scale and rust (dielectric); bare metal only where worn bright
    out(g, mix_shader(g, g.math("SUBTRACT", 1.0, g.mul(bright, 1.6), clamp=True), metal, oxs))
    return mat


def m_painted_iron(name, paint=(22, 21, 20)):
    mat, g = g_new(name)
    co = g.node("ShaderNodeTexCoord").outputs["Object"]
    edge = edge_mask(g, 0.003, 0.02, 0.18)
    handled = g.smooth(0.55, 0.7, g.noise(co, 30.0, 3.0))
    wear = g.math("MAXIMUM", g.mul(edge, 1.2), g.mul(handled, 0.6), clamp=True)
    rust = g.mul(ao_mask(g, 0.006, 0.1, 0.7), g.smooth(0.5, 0.62, g.noise(co, 80.0, 3.0)))
    nrm = bump(g, g.add(g.noise(co, 500.0, 3.0), g.mul(g.noise(co, 60.0, 2.0), 0.6)), 0.25, 0.08 * MM)
    pnt = principled(g, g.mix(rust, srgb(*paint), srgb(70, 38, 22)), g.remap(rust, 0, 1, 0.42, 0.8), normal=nrm, spec=0.5)
    steel = principled(g, (0.55, 0.54, 0.52, 1.0), 0.3, metallic=1.0, normal=nrm)
    out(g, mix_shader(g, g.math("MULTIPLY", wear, g.math("SUBTRACT", 1.0, rust), clamp=True), pnt, steel))
    return mat


def m_brass(name):
    mat, g = g_new(name)
    co = g.node("ShaderNodeTexCoord").outputs["Object"]
    tarn = g.mul(ao_mask(g, 0.004, 0.05, 0.6), 0.9)
    c = g.mix(tarn, (0.75, 0.56, 0.3, 1.0), (0.2, 0.15, 0.09, 1.0))
    b = principled(g, c, g.remap(tarn, 0, 1, 0.3, 0.6), metallic=1.0, normal=bump(g, g.noise(co, 600.0, 3.0), 0.2, 0.05 * MM))
    out(g, b.outputs[0])
    return mat


def m_wallpaper(name):
    """Printed paper (thin, slightly translucent), aged: streaks from the scan, damp tide marks,
    yellowing, dirt along seams; the back of the paper is plain with glue."""
    mat, g = g_new(name)
    co = g.node("ShaderNodeTexCoord").outputs["Object"]
    vec = g.mapping(co, scale=(1 / 0.15, 1 / 0.15, 1 / 0.15), rot=(-math.pi / 2, 0, 0))   # wall plane XZ -> image UV
    pi = img(os.path.join(TEX, "wallpaper.png"))
    t = g.node("ShaderNodeTexImage", image=pi, interpolation="Cubic")
    g.link(vec, t.inputs["Vector"])
    col = t.outputs["Color"]
    wv = g.mapping(co, scale=(1 / 0.6, 1 / 0.6, 1 / 0.6))
    age = scan_tex(g, "decrepit_wallpaper", "diffuse", wv, False)
    if age is not None:
        a = g.math("DIVIDE", lum(g, age), 0.42)
        cc = g.node("ShaderNodeCombineColor")
        av = g.add(g.mul(g.math("SUBTRACT", a, 1.0), 0.6), 1.0)
        for i in range(3):
            g.link(av, cc.inputs[i])
        col = g.mix(1.0, col, cc.outputs[0], "MULTIPLY")
    sep = g.node("ShaderNodeSeparateXYZ")
    g.link(co, sep.inputs[0])
    tide = g.smooth(0.02, 0.0, g.math("ABSOLUTE", g.math("SUBTRACT", g.add(sep.outputs["Z"],
                                                                          g.mul(g.noise(co, 9.0, 3.0), 0.05)), 0.16)))
    damp = g.smooth(0.18, 0.06, g.add(sep.outputs["Z"], g.mul(g.noise(co, 12.0, 3.0), 0.05)))
    col = g.mix(g.mul(damp, 0.45), col, srgb(70, 60, 40))
    col = g.mix(g.mul(tide, 0.6), col, srgb(84, 66, 40))
    col = g.mix(0.5, col, srgb(150, 126, 86), "MULTIPLY")
    grime = g.smooth(0.42, 0.75, g.noise(co, 5.0, 4.0, 0.65))
    col = g.mix(g.mul(grime, 0.45), col, srgb(46, 40, 30))
    geo = g.node("ShaderNodeNewGeometry")
    back = principled(g, g.mix(g.smooth(0.4, 0.7, g.noise(co, 40.0, 3.0)), srgb(120, 112, 94), srgb(96, 80, 56)), 0.9)
    fib = g.add(g.noise(co, 1400.0, 2.0), g.mul(g.noise(co, 50.0, 3.0), 0.8))   # fibres + glue bubbles
    front = principled(g, col, g.remap(g.noise(co, 30.0, 2.0), 0.3, 0.7, 0.62, 0.8), normal=bump(g, fib, 0.3, 0.05 * MM),
                       spec=0.35)
    tr = g.node("ShaderNodeBsdfTranslucent")
    g._sock(tr.inputs["Color"], srgb(120, 108, 80))
    front = mix_shader(g, 0.06, front.outputs[0], tr.outputs[0])
    out(g, mix_shader(g, geo.outputs["Backfacing"], front, back.outputs[0]))
    return mat


def m_plaster(name, base=(112, 102, 84)):
    mat, g = g_new(name)
    co = g.node("ShaderNodeTexCoord").outputs["Object"]
    vec = g.mapping(co, scale=(1 / 0.5, 1 / 0.5, 1 / 0.5))
    n = scan_tex(g, "worn_cracked_plaster", "nor_gl", vec, True)
    d = scan_tex(g, "worn_cracked_plaster", "diffuse", vec, False)
    v = g.add(g.mul(g.math("SUBTRACT", g.math("DIVIDE", lum(g, d), 0.35), 1.0), 0.35), 1.0) if d is not None else 1.0
    col = g.hsv(srgb(*base), 0.5, 1.0, g.mul(v, g.remap(g.noise(co, 6.0, 3.0), 0.3, 0.7, 0.8, 1.05)))
    brush = g.noise(g.mapping(co, scale=(40.0, 40.0, 300.0)), 1.0, 2.0)
    glue = g.mul(g.smooth(0.4, 0.7, g.noise(co, 22.0, 4.0)), 0.8)           # old wallpaper paste stains
    col = g.mix(glue, col, srgb(118, 90, 50))
    scraps = g.smooth(0.7, 0.74, g.noise(co, 30.0, 4.0))                      # paper scraps left behind
    col = g.mix(scraps, col, srgb(108, 104, 72))
    col = g.mix(g.mul(ao_mask(g, 0.02, 0.1, 0.8), 0.6), col, srgb(40, 34, 26))
    nrm = bump(g, g.add(g.mul(brush, 0.6), g.mul(scraps, 0.6)), 0.3, 0.2 * MM, nmap(g, n, 0.6) if n is not None else None)
    b = principled(g, col, 0.88, normal=nrm, spec=0.3)
    out(g, b.outputs[0])
    return mat


def m_glaze_clay(name, glaze=(150, 112, 52), clay=(150, 98, 70), glaze_top=0.012, rough=0.22, fp=True):
    """Hand-thrown ceramic: satin glaze pooling darker in hollows, thinner and paler on edges, drips
    stopping short of the raw clay foot, faint crazing; raw clay matte with fingerprints."""
    mat, g = g_new(name)
    co = g.node("ShaderNodeTexCoord").outputs["Object"]
    sep = g.node("ShaderNodeSeparateXYZ")
    g.link(co, sep.inputs[0])
    drip = g.mul(g.smooth(0.45, 0.75, g.noise(g.mapping(co, scale=(60.0, 60.0, 4.0)), 1.0, 3.0)), 0.016)
    glazed = g.smooth(glaze_top, glaze_top + 0.004, g.add(sep.outputs["Z"], drip))
    edge = edge_mask(g, 0.003, 0.02, 0.2)
    pool = ao_mask(g, 0.008, 0.05, 0.6)
    gc = g.hsv(srgb(*glaze), 0.5, 1.0, g.remap(g.noise(co, 30.0, 3.0), 0.3, 0.7, 0.85, 1.1))
    gc = g.mix(g.mul(edge, 0.6), gc, g.hsv(srgb(*glaze), 0.5, 0.7, 1.45))
    gc = g.mix(g.mul(pool, 0.7), gc, g.hsv(srgb(*glaze), 0.5, 1.2, 0.55))
    craze = g.math("SUBTRACT", 1.0, g.smooth(0.0, 0.03, g.voronoi(co, 380.0, feature="DISTANCE_TO_EDGE")))
    craze = g.mul(craze, g.smooth(0.45, 0.6, g.noise(co, 20.0, 2.0)))
    gc = g.mix(g.mul(craze, 0.18), gc, srgb(60, 44, 24))
    speck = g.smooth(0.72, 0.76, g.noise(co, 700.0, 1.0))       # iron specks in the clay body show through
    gc = g.mix(g.mul(speck, 0.7), gc, srgb(50, 30, 18))
    cc = g.hsv(srgb(*clay), 0.5, 1.0, g.remap(g.noise(co, 50.0, 3.0), 0.3, 0.7, 0.85, 1.1))
    ch = g.mul(fingerprints(g, co, 0.8), 0.5) if fp else g.noise(co, 300.0, 2.0)
    nrm_c = bump(g, g.add(ch, g.mul(g.noise(co, 500.0, 3.0), 0.4)), 0.8, 0.25 * MM)
    nrm_g = bump(g, g.add(g.mul(g.noise(co, 25.0, 2.0), 0.6), g.mul(craze, -0.2), g.mul(g.noise(co, 220.0, 3.0), 0.25)), 0.3, 0.3 * MM)
    gl = principled(g, gc, g.add(rough, g.mul(craze, 0.1)), normal=nrm_g, spec=0.55)
    cl = principled(g, cc, 0.86, normal=nrm_c, spec=0.3)
    out(g, mix_shader(g, glazed, cl.outputs[0], gl.outputs[0]))
    return mat


def m_glass(name, tint=(0.62, 0.78, 0.66, 1.0), density=6.0):
    mat, g = g_new(name)
    co = g.node("ShaderNodeTexCoord").outputs["Object"]
    smudge = g.smooth(0.55, 0.75, g.noise(g.mapping(co, scale=(1, 1, 1)), 45.0, 3.0, 0.6, distortion=1.2))
    prints = g.mul(fingerprints(g, co, 0.9), 0.5)
    r = g.add(0.015, g.mul(smudge, 0.12), g.mul(g.math("ABSOLUTE", prints), 0.08))
    b = principled(g, (0.97, 0.98, 0.97, 1.0), r, normal=bump(g, g.noise(co, 30.0, 2.0), 0.08, 0.3 * MM), spec=0.5,
                   **{"Transmission Weight": 1.0, "IOR": 1.5})
    va = g.node("ShaderNodeVolumeAbsorption")
    va.inputs["Color"].default_value = tint
    va.inputs["Density"].default_value = density
    # caustics are off, so let shadow rays through as tinted transparency (else what's inside goes black)
    lp = g.node("ShaderNodeLightPath")
    tr = g.node("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (0.86, 0.9, 0.86, 1.0)
    out(g, mix_shader(g, lp.outputs["Is Shadow Ray"], b.outputs[0], tr.outputs[0]), volume=va.outputs[0])
    return mat


def m_cloth(name, base, tile=0.03, sheen=0.4, stain=None, translucent=0.0, edge_wear=False, tid="rough_linen",
            heather=None):
    """Woven or knitted fabric at miniature thread scale (scan normal), fibre sheen, heathered yarn."""
    mat, g = g_new(name)
    co = g.node("ShaderNodeTexCoord").outputs["Object"]
    rv, _ = rand_vec(g, 5.0)
    vec = g.mapping(g.vmath("ADD", co, rv).outputs[0], scale=(1 / tile, 1 / tile, 1 / tile))
    n = scan_tex(g, tid, "nor_gl", vec, True)
    d = scan_tex(g, tid, "diffuse", vec, False)
    v = g.add(g.mul(g.math("SUBTRACT", g.math("DIVIDE", lum(g, d), 0.45 if tid == "rough_linen" else 0.25), 1.0), 0.6), 1.0) \
        if d is not None else 1.0
    col = g.hsv(srgb(*base), 0.5, 1.0, g.mul(v, g.remap(g.noise(co, 8.0, 3.0), 0.3, 0.7, 0.82, 1.08)))
    if heather is not None:                        # yarn spun from two colours
        col = g.mix(g.smooth(0.55, 0.62, g.noise(co, 700.0, 2.0)), col, srgb(*heather))
    if stain is not None:
        col = g.mix(g.mul(g.smooth(0.6, 0.75, g.noise(co, 10.0, 4.0, 0.6)), 0.5), col, srgb(*stain))
    if edge_wear:                                  # book corners/edges: cloth rubbed to pale board and fraying
        ew = g.mul(edge_mask(g, 0.0025, 0.02, 0.2), g.smooth(0.35, 0.6, g.noise(co, 90.0, 3.0)))
        col = g.mix(g.math("MULTIPLY", ew, 1.4, clamp=True), col, srgb(150, 128, 96))
    col = g.mix(g.mul(ao_mask(g, 0.01, 0.1, 0.8), 0.5), col, srgb(30, 24, 18))
    fuzz = g.noise(co, 2500.0, 2.0)
    nrm = bump(g, fuzz, 0.2, 0.03 * MM, nmap(g, n, 0.8) if n is not None else None)
    b = principled(g, col, 0.9, normal=nrm, spec=0.25, **{"Sheen Weight": sheen, "Sheen Roughness": 0.5})
    shader = b.outputs[0]
    if translucent > 0:
        tr = g.node("ShaderNodeBsdfTranslucent")
        g._sock(tr.inputs["Color"], g.hsv(col, 0.5, 1.1, 1.3))
        shader = mix_shader(g, translucent, shader, tr.outputs[0])
    out(g, shader)
    return mat


def m_paper_img(name, image, yellow=0.3, translucent=0.08):
    mat, g = g_new(name)
    co = g.node("ShaderNodeTexCoord").outputs["Object"]
    uv = g.node("ShaderNodeTexCoord").outputs["UV"]
    t = g.node("ShaderNodeTexImage", image=img(os.path.join(TEX, image)), interpolation="Cubic", extension="EXTEND")
    g.link(uv, t.inputs["Vector"])
    col = g.mix(yellow, t.outputs["Color"], srgb(190, 160, 110), "MULTIPLY")
    sep = g.node("ShaderNodeSeparateXYZ")
    g.link(uv, sep.inputs[0])
    ex = g.math("MINIMUM", g.math("MINIMUM", sep.outputs["X"], g.math("SUBTRACT", 1.0, sep.outputs["X"])),
                g.math("MINIMUM", sep.outputs["Y"], g.math("SUBTRACT", 1.0, sep.outputs["Y"])))
    col = g.mix(g.mul(g.smooth(0.06, 0.0, ex), 0.5), col, srgb(120, 96, 60))
    fib = g.add(g.noise(co, 1800.0, 2.0), g.mul(g.noise(co, 120.0, 3.0), 0.5))
    b = principled(g, col, 0.82, normal=bump(g, fib, 0.25, 0.03 * MM), spec=0.3)
    tr = g.node("ShaderNodeBsdfTranslucent")
    g._sock(tr.inputs["Color"], col)
    out(g, mix_shader(g, translucent, b.outputs[0], tr.outputs[0]))
    return mat


def m_pages(name):
    mat, g = g_new(name)
    co = g.node("ShaderNodeTexCoord").outputs["Object"]
    lines = g.noise(g.mapping(co, scale=(40.0, 40.0, 3000.0)), 1.0, 1.0)
    col = g.hsv(srgb(196, 180, 140), 0.5, 1.0, g.remap(lines, 0.3, 0.7, 0.78, 1.05))
    fox = g.mul(g.smooth(0.62, 0.7, g.noise(co, 60.0, 3.0)), 0.6)
    col = g.mix(fox, col, srgb(150, 110, 60))
    col = g.mix(g.mul(ao_mask(g, 0.004, 0.1, 0.7), 0.6), col, srgb(80, 64, 40))
    b = principled(g, col, 0.85, normal=bump(g, lines, 0.4, 0.05 * MM), spec=0.2)
    out(g, b.outputs[0])
    return mat


def m_emit(name, color, strength):
    mat, g = g_new(name)
    e = g.node("ShaderNodeEmission")
    e.inputs["Color"].default_value = color
    e.inputs["Strength"].default_value = strength
    out(g, e.outputs[0])
    return mat


def m_simple(name, color, rough=0.8, metallic=0.0):
    mat, g = g_new(name)
    out(g, principled(g, srgb(*color), rough, metallic=metallic).outputs[0])
    return mat


# ============================================================== set pieces
def build_floor(M):
    """Individual hand-cut strips: own width, length joints, cupping, twist, height, nails."""
    x, boards = -1.5, 0
    while x < 0.9:
        w = R.uniform(0.05, 0.13)
        y = -0.55
        while y < 0.5:
            ln = R.uniform(0.45, 1.1)
            ln = min(ln, 0.5 - y) if 0.5 - y > 0.12 else 0.5 - y
            cup, twist, lift = R.uniform(0.0006, 0.0016), R.uniform(-0.005, 0.005), R.uniform(-0.002, 0.002)
            sd = R.uniform(0, 100)

            def deform(p, w=w, ln=ln, cup=cup, twist=twist, lift=lift, sd=sd):
                u = p.y / ln
                q = p.copy()
                if p.z > 0:
                    q.z += cup * (2 * p.x / w) ** 2 + 0.0006 * fbm(p, 9.0, 2, sd)
                q.z += lift + twist * u * (p.x / w) + 0.0015 * math.sin(u * math.pi + sd)
                if abs(p.y) > ln / 2 - 0.003 and p.z > 0:      # hand-cut ends: slightly rounded off
                    q.z -= 0.0008
                return q
            me = box_mesh(f"board_{boards}", w - 0.0022, ln - 0.002, 0.012, 6, max(8, int(ln * 60)), 1, deform)
            o = obj(f"Floor_board_{boards:02d}", me, M["floor"], loc=(x + w / 2, y + ln / 2, -0.006))
            bevel(o, 0.0012, 2)
            for yy in (y + 0.012, y + ln - 0.012):            # two nails at each board end
                for xx in (x + w * 0.25, x + w * 0.75):
                    nm = lathe_mesh("nail", [(0, 0.0012), (0.0022, 0.0008), (0.0026, 0.0), (0, -0.001)], 12)
                    obj("Nail", nm, M["iron_nail"], loc=(xx + R.uniform(-0.002, 0.002), yy, 0.0005))
            y += ln
            boards += 1
        x += w
    me = box_mesh("under", 2.0, 2.0, 0.01, 1, 1, 1)
    obj("Underfloor", me, M["dark"], loc=(0, 0, -0.02), smooth=False)


def build_wall(M):
    """Plaster shell with uneven curvature, skirting, then separate wallpaper strips on top."""
    W0, W1, H = -2.0, 0.9, 0.95
    Y = 0.46

    def wall_y(x, z):
        return Y + 0.004 * fbm((x, 0, z), 2.0, 3, 5.0) + 0.0015 * fbm((x, 0, z), 9.0, 2, 6.0) + z * 0.02   # leans back

    me = bpy.data.meshes.new("plaster")
    bm = bmesh.new()
    nu, nv = 210, 100
    vs = [[bm.verts.new((W0 + (W1 - W0) * i / nu, 0, H * j / nv)) for i in range(nu + 1)] for j in range(nv + 1)]
    for j in range(nv + 1):
        for i in range(nu + 1):
            v = vs[j][i]
            v.co.y = wall_y(v.co.x, v.co.z)
    for j in range(nv):
        for i in range(nu):
            bm.faces.new((vs[j][i], vs[j + 1][i], vs[j + 1][i + 1], vs[j][i + 1]))
    bm.to_mesh(me)
    bm.free()
    o = obj("Wall_plaster", me, M["plaster"])
    solidify(o, 0.02, 1.0)
    # skirting: painted board, wavy where it follows the wall
    sk = box_mesh("skirting", 1.6, 0.012, 0.05, 160, 1, 3,
                  lambda p: Vector((p.x, p.y + 0.0015 * fbm((p.x, 0, 0), 6.0, 2, 3.0), p.z + 0.001 * fbm((p.x, 0, 1), 4.0, 2, 4.0))))
    o = obj("Skirting", sk, M["skirting"], loc=(0, Y - 0.007, 0.025))
    bevel(o, 0.002, 2)
    # wallpaper strips: each with its own pattern offset, slight tilt, overlapping seams
    x = W0
    k = 0
    while x < W1:
        w = 0.2
        sd = R.uniform(0, 50)
        nu, nv = 90, 200
        bm = bmesh.new()
        z0, z1 = 0.05, H
        vs = [[bm.verts.new((w * i / nu, 0, z0 + (z1 - z0) * j / nv)) for i in range(nu + 1)] for j in range(nv + 1)]
        for j in range(nv):
            for i in range(nu):
                bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
        tilt = R.uniform(-0.006, 0.006)
        peel = x <= -0.12 < x + w     # the strip behind the lamp: top-left corner lifting
        tear = x <= 0.3 < x + w       # the strip right of the table: torn at the bottom
        dead = []
        for row in vs:
            for v in row:
                lx, lz = v.co.x, v.co.z
                if tear:
                    edge = 0.16 + 0.05 * (lx / w) + 0.02 * fbm((lx, 0, 0), 25.0, 4, 9.0) + 0.006 * fbm((lx, 0, 0), 140.0, 2, 3.0)
                    lz = edge + (lz - z0) / (z1 - z0) * (z1 - edge)
                wx = x + lx + tilt * (lz - 0.5)
                py = wall_y(wx, lz) - 0.0012 - 0.00025 * max(0.0, fbm((wx, 0, lz), 40.0, 2, sd))   # glue bubbles
                v.co = Vector((wx, py, lz))
                if peel:
                    # corner region: distance into the corner along the diagonal
                    t = (lx / w) * 0.9 + ((z1 - lz) / 0.18)
                    if t < 1.0:
                        c = (1.0 - t) ** 1.6
                        v.co.y -= 0.06 * c
                        v.co.z -= 0.012 * c
                if tear and lz < 0.24:                  # the torn lip lifts off the wall a little
                    v.co.y -= 0.004 * max(0.0, 1.0 - (lz - 0.12) / 0.12) ** 2
        if dead:
            bmesh.ops.delete(bm, geom=list(set(dead)), context="VERTS")
        me = bpy.data.meshes.new(f"wallpaper_{k}")
        bm.to_mesh(me)
        bm.free()
        # each strip prints from its own place on the roll: the object origin shifts the pattern
        off = Vector((x, 0.0, R.uniform(0.0, 0.15)))
        me.transform(Matrix.Translation(-off))
        o = obj(f"Wallpaper_strip_{k}", me, M["wallpaper"], loc=tuple(off))
        solidify(o, 0.0005, 1.0)
        o["pattern_offset"] = sd
        x += w - 0.0015
        k += 1


def build_table(M):
    """Bedside table from separate pieces of wood: warped top with uneven overhang, aprons, four legs
    of slightly different length and lean, a drawer with a brass knob, a lower shelf; nails."""
    T = empty("Bedside_table", (0.0, 0.29, 0.0), (0, 0, math.radians(-2.0)))
    top_z = 0.315
    sd = 3.0

    def warp(a):
        def f(p):
            q = p.copy()
            q.z += a * (p.x * p.x * 6 - p.y * p.y * 3) + 0.0007 * fbm(p, 30.0, 2, sd)
            if p.z > 0 and abs(p.x) > 0.17 and p.y < -0.11:        # a chipped front corner
                q.z -= 0.003 * max(0.0, (abs(p.x) - 0.17) / 0.012) * max(0.0, (-0.11 - p.y) / 0.012)
            return q
        return f
    wf = warp(0.012)
    for bi, (yo, bw, dz) in enumerate(((-0.0835, 0.083, -0.0006), (0.0, 0.0835, 0.0004), (0.0835, 0.083, 0.0))):
        me = box_mesh(f"top_{bi}", 0.37, bw - 0.0018, 0.016, 40, 10, 2)     # three glued boards, small gaps
        for v in me.vertices:
            p = v.co.copy()
            p.y += yo
            q = wf(p)
            q.z += dz + 0.0012 * (p.y - yo) / bw * (1 if bi != 1 else -1)    # each board cups its own way
            v.co = q
        me.update()
        top = obj(f"Table_top_board_{bi}", me, M["table"], loc=(0.004, -0.004, top_z),
                  rot=(math.radians(0.5), math.radians(-0.4), 0), parent=T)
        bevel(top, 0.002, 2)
    for i, (lx, ly, dl, lean) in enumerate(((-0.155, -0.095, 0.0, 1.0), (0.155, -0.095, 0.003, -0.6), (-0.155, 0.095, -0.002, 0.4),
                                            (0.155, 0.095, 0.001, -0.9))):
        h = top_z - 0.008 + dl

        def leg_def(p, h=h, i=i):
            q = p.copy()
            t = (p.z + h / 2) / h
            q.x *= 0.82 + 0.18 * t
            q.y *= 0.82 + 0.18 * t
            q.x += 0.0008 * fbm(p, 40.0, 2, i * 3.1)
            return q
        lg = obj(f"Table_leg_{i}", box_mesh("leg", 0.024, 0.024, h, 2, 2, 30, leg_def), M["table_x"],
                 loc=(lx, ly, h / 2 - 0.004), rot=(math.radians(lean * 0.6), math.radians(lean), 0), parent=T)
        bevel(lg, 0.002, 2)
    for i, (ax, ay, sx, sy) in enumerate(((0, -0.096, 0.29, 0.012), (0, 0.096, 0.29, 0.012), (-0.156, 0, 0.012, 0.17),
                                          (0.156, 0, 0.012, 0.17))):
        ap = obj(f"Table_apron_{i}", box_mesh("apron", sx, sy, 0.055, 20, 3, 4), M["table_x"], loc=(ax, ay, top_z - 0.036),
                 parent=T)
        bevel(ap, 0.0015, 2)
    dr = obj("Table_drawer_front", box_mesh("drawer", 0.2, 0.012, 0.042, 20, 2, 4,
                                            lambda p: Vector((p.x, p.y + 0.0006 * fbm(p, 20.0, 2, 8.0), p.z))),
             M["table_x"], loc=(0.0, -0.104, top_z - 0.036), rot=(0, math.radians(0.8), 0), parent=T)
    bevel(dr, 0.0018, 2)
    obj("Table_drawer_gap", box_mesh("gap", 0.206, 0.004, 0.047, 1, 1, 1), M["dark"], loc=(0.0, -0.1005, top_z - 0.036),
        smooth=False, parent=T)
    kn = lathe_mesh("knob", [(0, 0.0), (0.004, 0.0), (0.0035, 0.004), (0.007, 0.008), (0.0065, 0.012), (0, 0.0125)], 24)
    obj("Table_knob", kn, M["brass"], loc=(0.0, -0.11, top_z - 0.036), rot=(math.radians(90), 0, 0), parent=T)
    sh = obj("Table_shelf", box_mesh("shelf", 0.29, 0.18, 0.011, 20, 14, 1, warp(0.006)), M["table"], loc=(0, 0, 0.075),
             rot=(0, math.radians(0.7), 0), parent=T)
    bevel(sh, 0.0015, 2)
    for (nx_, ny_) in ((-0.155, -0.095), (0.155, -0.095), (-0.155, 0.095), (0.155, 0.095), (0, -0.096), (0, 0.096)):
        nm = lathe_mesh("nail", [(0, 0.0011), (0.0021, 0.0007), (0.0024, 0.0), (0, -0.001)], 12)
        obj("Table_nail", nm, M["iron_nail"], loc=(nx_ + R.uniform(-0.003, 0.003), ny_ + R.uniform(-0.003, 0.003), top_z + 0.0085),
            parent=T)
    return T, top_z + 0.008


def build_mug(M, loc, rot_z):
    """Hand-thrown: wobbly rim, uneven wall, slight lean, a chip, a pulled handle."""
    sd = 11.0

    def dfm(p):
        a = math.atan2(p.y, p.x)
        r = math.hypot(p.x, p.y)
        z = p.z
        k = 1.0 + 0.035 * math.sin(a * 2 + 0.6) + 0.02 * math.sin(a * 3 + 1.9) + 0.03 * fbm((math.cos(a), math.sin(a), z * 6), 1.3, 2, sd)
        k *= 1.0 + 0.022 * math.sin(z * 2 * math.pi / 0.011 + 0.7 * math.sin(a * 2)) * (1 if 0.01 < z < 0.08 else 0)
        q = Vector((p.x * k, p.y * k, z))
        if z > 0.08:                                      # wobbly rim
            q.z += 0.0025 * math.sin(a * 3 + 0.4) + 0.0015 * fbm((math.cos(a), math.sin(a), 0), 3.0, 2, sd + 1)
            if abs(((a - 0.8) + math.pi) % (2 * math.pi) - math.pi) < 0.18:   # chip
                q.z -= 0.004 * (1 - abs(((a - 0.8) + math.pi) % (2 * math.pi) - math.pi) / 0.18)
        q.x += z * 0.03                                   # leans a little
        return q
    prof = [(0, 0.0), (0.028, 0.0), (0.033, 0.003), (0.036, 0.012), (0.038, 0.04), (0.0385, 0.07), (0.037, 0.086),
            (0.034, 0.088), (0.0335, 0.086), (0.0345, 0.07), (0.034, 0.04), (0.032, 0.014), (0.026, 0.01), (0, 0.01)]
    me = lathe_mesh("mug", prof, 96, dfm)
    pts = []
    for i in range(30):                                   # a pulled D-shaped loop, thumb-pressed at the top
        t = i / 29
        a = -0.12 + t * (math.pi + 0.24)
        pts.append((0.042 + 0.02 * math.sin(a) * (1.0 + 0.12 * math.cos(a)) + 0.0012 * math.sin(t * 7), 0.0,
                    0.046 + 0.026 * math.cos(a)))
    pts = [(0.035, 0.0, pts[0][2] + 0.001)] + pts + [(0.035, 0.0, pts[-1][2] - 0.001)]   # roots pressed into the wall
    hm = tube_mesh("handle", pts, 0.0046, 18, lambda t: 1.15 - 0.2 * t)
    for v in hm.vertices:
        v.co.y *= 1.35                                    # a flat pulled strap, not a round sausage
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.from_mesh(hm)
    bm.to_mesh(me)
    bm.free()
    bpy.data.meshes.remove(hm)
    o = obj("Mug_clay", me, M["mug"], loc=loc, rot=(0, 0, rot_z))
    o.scale = (0.88, 0.88, 0.88)
    rm = o.modifiers.new("fuse_handle", "REMESH")         # one piece of clay: the handle blends into the wall
    rm.mode, rm.voxel_size, rm.use_smooth_shade = "VOXEL", 0.0005, True
    sm = o.modifiers.new("soften", "SMOOTH")
    sm.factor, sm.iterations = 0.5, 3
    # dried coffee inside
    cf = lathe_mesh("coffee", [(0, 0.012), (0.03, 0.012), (0, 0.0122)], 48)
    obj("Mug_coffee_dregs", cf, M["coffee"], parent=o)
    return o


def build_jar(M, loc):
    sd = 21.0

    def dfm(p):
        a = math.atan2(p.y, p.x)
        k = 1.0 + 0.03 * math.sin(a * 2 + 1) + 0.025 * fbm((p.x * 30, p.y * 30, p.z * 20), 1.0, 2, sd) - 0.04 * p.z
        q = Vector((p.x * k, p.y * k, p.z))
        if p.z > 0.1:
            q.z += 0.0012 * math.sin(a * 2 + 0.3)
        return q
    prof = [(0, 0.0), (0.03, 0.0), (0.036, 0.004), (0.038, 0.02), (0.038, 0.085), (0.031, 0.097), (0.029, 0.1), (0.031, 0.104),
            (0.032, 0.109), (0.029, 0.112), (0.0265, 0.11), (0.0265, 0.1), (0.035, 0.085), (0.0355, 0.02), (0.031, 0.008),
            (0, 0.007)]
    o = obj("Jar_first", lathe_mesh("jar", prof, 96, dfm), M["glass"], loc=loc)
    subsurf(o, 1, 1)
    peb = pebble_library(M)
    rp = random.Random(5)
    for i in range(15):                                  # a jar half full of collected iron fragments
        layer = i // 6
        a, rr_ = rp.uniform(0, 2 * math.pi), rp.uniform(0.0, 0.017 if layer < 2 else 0.012)
        p = obj(f"Pebble_in_jar_{i}", peb[i % len(peb)], M["iron"],
                loc=(rr_ * math.cos(a), rr_ * math.sin(a), 0.02 + layer * 0.011 + rp.uniform(0, 0.003)),
                rot=(rp.uniform(0, 3), rp.uniform(0, 3), rp.uniform(0, 3)), parent=o)
        p.scale = (1.15, 1.15, 1.15)
    return o, peb


def pebble_library(M, n=6):
    """Irregular cast-iron fragments: convex hulls of random points, cut, smoothed and pitted."""
    if "PEBBLES" in M:
        return M["PEBBLES"]
    lib = []
    rr = random.Random(77)
    for k in range(n):
        bm = bmesh.new()
        pts = []
        for _ in range(14):
            v = Vector((rr.gauss(0, 1), rr.gauss(0, 1), rr.gauss(0, 1))).normalized()
            pts.append(Vector((v.x * 0.012, v.y * 0.009, v.z * 0.0075)) * rr.uniform(0.75, 1.05))
        for p in pts:
            bm.verts.new(p)
        res = bmesh.ops.convex_hull(bm, input=bm.verts)
        bmesh.ops.delete(bm, geom=[g for g in res.get("geom_interior", []) if isinstance(g, bmesh.types.BMVert)], context="VERTS")
        bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=3, use_grid_fill=True)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        for v in bm.verts:
            v.co += v.normal * 0.0012 * fbm(v.co, 300.0, 3, k * 5.0)
        bmesh.ops.smooth_vert(bm, verts=bm.verts, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
        me = bpy.data.meshes.new(f"pebble_shape_{k}")
        bm.to_mesh(me)
        bm.free()
        for p in me.polygons:
            p.use_smooth = True
        lib.append(me)
    M["PEBBLES"] = lib
    return lib


def build_book(M, name, loc, rot, size, cover, parent=None, label=None):
    """Cloth-covered boards, rounded spine, inset page block with a concave fore-edge, worn corners."""
    L, Wd, T = size
    B = empty(name, loc, rot)
    if parent is not None:
        B.parent = parent
    bt = 0.0022
    sd = R.uniform(0, 30)

    def board_def(p, s=1):
        q = p.copy()
        if abs(p.x) > L / 2 - 0.004 and abs(p.y) > Wd / 2 - 0.004:     # bumped, rounded corners
            q.z -= 0.0008 * s
            q.x *= 0.997
        q.z += 0.0004 * fbm(p, 50.0, 2, sd)
        return q
    for s, zz in ((1, T / 2 - bt / 2), (-1, -T / 2 + bt / 2)):
        o = obj(f"{name}_board", box_mesh("board", L, Wd, bt, 14, 10, 1, lambda p, s=s: board_def(p, s)), M[cover],
                loc=(0, 0, zz), parent=B)
        bevel(o, 0.0007, 2)
    prof = []
    for i in range(13):                                   # spine: half round along -Y edge
        a = math.pi / 2 + math.pi * i / 12
        prof.append(Vector((0, -Wd / 2 + 0.0015 * math.cos(a) * 1.4, (T / 2) * math.sin(a))))
    bm = bmesh.new()
    rows = []
    for xi in range(11):
        x = -L / 2 + L * xi / 10
        rows.append([bm.verts.new((x, p.y - 0.0015, p.z)) for p in prof])
    for xi in range(10):
        for i in range(12):
            bm.faces.new((rows[xi][i], rows[xi + 1][i], rows[xi + 1][i + 1], rows[xi][i + 1]))
    me = bpy.data.meshes.new("spine")
    bm.to_mesh(me)
    bm.free()
    sp = obj(f"{name}_spine", me, M[cover], parent=B)
    solidify(sp, bt * 0.8, 1.0)

    def pages_def(p):
        q = p.copy()
        if p.y > 0:
            q.y -= 0.0012 * (1 - (2 * p.z / (T - 2 * bt)) ** 2)        # concave fore-edge
        return q
    pg = obj(f"{name}_pages", box_mesh("pages", L - 0.004, Wd - 0.003, T - 2 * bt, 6, 6, 6, pages_def), M["pages"],
             loc=(0, 0.0005, 0), parent=B)
    bevel(pg, 0.0006, 1)
    return B


def build_lamp(M, loc):
    """Clay vase base, brass fittings, pleated fabric shade (glows through its weave), bulb, cord."""
    L = empty("Bedside_lamp", loc, (math.radians(1.5), math.radians(-2.5), 0))
    sd = 31.0

    def dfm(p):
        a = math.atan2(p.y, p.x)
        k = 1.0 + 0.04 * fbm((math.cos(a), math.sin(a), p.z * 15), 1.2, 2, sd)
        return Vector((p.x * k, p.y * k, p.z))
    prof = [(0, 0), (0.036, 0), (0.04, 0.006), (0.046, 0.03), (0.042, 0.06), (0.026, 0.085), (0.014, 0.1), (0.016, 0.106),
            (0, 0.107)]
    b = obj("Lamp_base_clay", lathe_mesh("lamp_base", prof, 96, dfm), M["lamp_clay"], parent=L)
    subsurf(b, 1, 1)
    st = lathe_mesh("stem", [(0, 0.1), (0.005, 0.1), (0.004, 0.16), (0.008, 0.165), (0, 0.168)], 24)
    obj("Lamp_fitting", st, M["brass"], parent=L)
    bulb = lathe_mesh("bulb", [(0, 0.16), (0.009, 0.165), (0.016, 0.18), (0.017, 0.19), (0.01, 0.2), (0, 0.202)], 32)
    obj("Lamp_bulb", bulb, M["bulb"], parent=L)
    # pleated shade: frustum with pleats, slightly crooked, hand-sewn
    nseg, rows = 192, 40
    bm = bmesh.new()
    vs = []
    for j in range(rows + 1):
        t = j / rows
        z = 0.14 + 0.095 * t
        r0 = 0.078 * (1 - t) + 0.048 * t
        row = []
        for k in range(nseg):
            a = 2 * math.pi * k / nseg
            pleat = 0.0045 * abs(math.sin(a * 24)) + 0.0006 * fbm((math.cos(a), math.sin(a), t), 4.0, 2, sd)
            r = r0 + pleat
            row.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z + 0.002 * math.sin(a + 1.0) * (1 - t))))
        vs.append(row)
    for j in range(rows):
        for k in range(nseg):
            bm.faces.new((vs[j][k], vs[j][(k + 1) % nseg], vs[j + 1][(k + 1) % nseg], vs[j + 1][k]))
    me = bpy.data.meshes.new("shade")
    bm.to_mesh(me)
    bm.free()
    sh = obj("Lamp_shade_fabric", me, M["shade"], parent=L)
    solidify(sh, 0.0012, 0.0)
    for zz, rr_ in ((0.14, 0.079), (0.235, 0.049)):          # braided trim bands
        tr = lathe_mesh("trim", [(rr_ + 0.001, zz - 0.002), (rr_ + 0.0035, zz), (rr_ + 0.001, zz + 0.002), (rr_ - 0.001, zz)], 96)
        obj("Lamp_shade_trim", tr, M["trim"], parent=L)
    lt = bpy.data.lights.new("Light_bedside_lamp", "POINT")
    lt.energy, lt.color, lt.shadow_soft_size = 40.0, (1.0, 0.62, 0.32), 0.01
    lo = bpy.data.objects.new("Light_bedside_lamp", lt)
    lo.location = (0, 0, 0.185)
    lo.parent = L
    COLL["LIGHTS"].objects.link(lo)
    lo["on"] = 1.0
    cord = tube_mesh("cord", [(0.02, 0.03, 0.004), (0.05, 0.05, 0.001), (0.09, 0.06, -0.02), (0.13, 0.05, -0.12),
                              (0.14, 0.04, -0.25), (0.16, 0.02, -0.305), (0.22, -0.01, -0.31)], 0.0022, 10)
    obj("Lamp_cord", cord, M["cord"], parent=L)
    pl = obj("Lamp_plug", box_mesh("plug", 0.02, 0.013, 0.011, 3, 2, 2), M["bakelite"], loc=(0.228, -0.012, -0.305),
             rot=(0, 0, math.radians(-25)), parent=L)
    bevel(pl, 0.002, 2)
    return L


def build_clock(M, loc, rot_z):
    p = os.path.join(EXT, "alarm_clock_01", "alarm_clock_01.gltf")
    if not os.path.exists(p):
        return None
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=p)
    new = [o for o in bpy.data.objects if o not in before]
    E = empty("Alarm_clock", loc, (math.radians(-1.5), math.radians(2.0), rot_z))   # sits a little crooked
    meshes = [o for o in new if o.type == "MESH"]
    zmin = min((o.matrix_world @ Vector(c)).z for o in meshes for c in o.bound_box)
    zmax = max((o.matrix_world @ Vector(c)).z for o in meshes for c in o.bound_box)
    s = 0.088 / (zmax - zmin)
    for o in new:
        for c in o.users_collection:
            c.objects.unlink(o)
        COLL["BENCH"].objects.link(o)
        if o.parent is None:
            o.parent = E
            o.location = (o.location.x * s, o.location.y * s, (o.location.z - zmin) * s)
            o.scale = tuple(v * s for v in o.scale)
    for o in new:
        if o.type != "MESH":
            continue
        for m in o.data.materials:
            if m is None or m.get("bench_tinted"):
                continue
            if "Glass" in m.name:
                o.data.materials[list(o.data.materials).index(m)] = M["clock_glass"]
                continue
            b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if b is None:
                continue
            nt = m.node_tree
            mx = nt.nodes.new("ShaderNodeHueSaturation")        # mint enamel -> faded rain-grey blue, aged
            mx.inputs["Hue"].default_value = 0.53
            mx.inputs["Saturation"].default_value = 0.22
            mx.inputs["Value"].default_value = 0.5
            if b.inputs["Base Color"].links:
                nt.links.new(b.inputs["Base Color"].links[0].from_socket, mx.inputs["Color"])
            else:
                mx.inputs["Color"].default_value = b.inputs["Base Color"].default_value
            nt.links.new(mx.outputs[0], b.inputs["Base Color"])
            rr = b.inputs["Roughness"]
            if not rr.links:
                rr.default_value = max(rr.default_value, 0.45)
            m["bench_tinted"] = 1
    return E


def build_note(M, loc, rot_z):
    bm = bmesh.new()
    bm.loops.layers.uv.new()
    bmesh.ops.create_grid(bm, x_segments=40, y_segments=50, size=0.5, calc_uvs=True)
    for v in bm.verts:
        x, y = v.co.x * 0.11, v.co.y * 0.145
        z = 0.0
        cx = max(0.0, (x - 0.025)) / 0.03
        cy = max(0.0, (-y - 0.045)) / 0.03
        z += 0.008 * (cx * cy) ** 1.5                     # curled corner
        z += 0.0006 * fbm((x, y, 0), 40.0, 2, 4.0)          # handled, slightly crumpled
        z += 0.0012 * max(0.0, 1 - abs(y - 0.01) / 0.004) * 0.5   # old fold
        v.co = Vector((x, y, z))
    me = bpy.data.meshes.new("note")
    bm.to_mesh(me)
    bm.free()
    o = obj("Workout_note", me, M["note"], loc=loc, rot=(0, 0, rot_z))
    solidify(o, 0.0004, 1.0)
    return o


def build_bed_corner(M):
    """Corner of Arthur's iron bed: post with knob, rails, a sagging mattress, a draped blanket."""
    HY, XR, XL, PH = 0.41, -0.25, -0.87, 0.48
    xc, xr = (XR + XL) / 2, (XR - XL) / 2

    def arch_z(x):                                        # the arched top rail, a little lopsided (hand-bent)
        t = (x - xc) / xr
        return 0.43 + 0.17 * math.sqrt(max(0.0, 1 - t * t)) + 0.008 * t

    def braze(x, z, rot=(0, 0, 0)):
        b = lathe_mesh("braze", [(0, -0.0045), (0.0085, -0.002), (0.0095, 0.001), (0.006, 0.004), (0, 0.0045)], 14,
                       lambda p: p + Vector((0, 0, 0.0008 * fbm(p, 900.0, 1, x * 10))))
        obj("Bed_braze", b, M["bed_iron"], loc=(x, HY, z), rot=rot)
    for px in (XR, XL):
        post = obj("Bed_post", tube_mesh("post", [(0, 0, 0), (0, 0, PH)], 0.0085, 20), M["bed_iron"], loc=(px, HY, 0))
        bevel(post, 0.0015, 2)
        kn = lathe_mesh("knob", [(0, 0), (0.008, 0), (0.012, 0.006), (0.016, 0.016), (0.012, 0.027), (0, 0.03)], 32)
        obj("Bed_post_knob", kn, M["brass"], loc=(px, HY, PH - 0.002))
    arch = [(XR - 0.004, HY, 0.43)] + [(x, HY, arch_z(x)) for x in [XR - (XR - XL) * i / 40 for i in range(1, 40)]] + \
        [(XL + 0.004, HY, 0.43)]
    obj("Bed_arch", tube_mesh("arch", arch, 0.0055, 14), M["bed_iron"])
    for zz in (0.2, 0.3):
        obj("Bed_crossbar", tube_mesh("bar", [(XR, HY, zz), (XL, HY, zz)], 0.005, 12), M["bed_iron"])
        braze(XR - 0.006, zz, (0, math.radians(90), 0))
        braze(XL + 0.006, zz, (0, math.radians(90), 0))
    n = 9
    for i in range(1, n + 1):                             # spindles, not quite evenly spaced
        x = XR - (XR - XL) * i / (n + 1) + R.uniform(-0.004, 0.004)
        top_ = arch_z(x)
        obj("Bed_spindle", tube_mesh("spindle", [(x, HY, 0.2), (x + R.uniform(-0.002, 0.002), HY, top_)], 0.0032, 10),
            M["bed_iron"])
        braze(x, 0.3)
        braze(x, top_ - 0.002)
    rail = tube_mesh("siderail", [(0, 0, 0), (0, -0.9, 0)], 0.0055, 12)
    obj("Bed_siderail", rail, M["bed_iron"], loc=(XR, HY, 0.19))

    def sag(p):
        q = p.copy()
        if p.z > 0:
            q.z -= 0.012 * math.exp(-((p.x + 0.2) ** 2 + (p.y + 0.3) ** 2) / 0.05)    # where Arthur sits
            q.z += 0.002 * fbm(p, 12.0, 2, 41.0)
        return q
    mt = obj("Bed_mattress", box_mesh("mattress", 0.6, 1.0, 0.085, 30, 50, 4, sag), M["ticking"], loc=(-0.56, -0.09, 0.245))
    bevel(mt, 0.02, 4, angle=30)
    # blanket: cloth simulation over the mattress corner, settles over the edge
    bm = bmesh.new()
    bm.loops.layers.uv.new()
    bmesh.ops.create_grid(bm, x_segments=70, y_segments=90, size=0.5, calc_uvs=True)
    for v in bm.verts:
        v.co = Vector((v.co.x * 0.72, v.co.y * 0.75, 0.0))
        v.co.z = 0.04 * fbm(v.co, 6.0, 3, 61.0)               # thrown on, not laid flat
    me = bpy.data.meshes.new("blanket")
    bm.to_mesh(me)
    bm.free()
    bl = obj("Bed_blanket", me, M["blanket"], loc=(-0.55, -0.12, 0.345), rot=(0, 0, math.radians(9)))
    col_m = mt.modifiers.new("collision", "COLLISION")
    cl = bl.modifiers.new("cloth", "CLOTH")
    cs = cl.settings
    cs.quality, cs.mass = 8, 0.6
    cs.tension_stiffness = cs.compression_stiffness = 40
    cs.bending_stiffness = 0.6
    cs.air_damping = 2.0
    cl.collision_settings.distance_min = 0.0035
    cs.use_pressure = False
    cl.collision_settings.use_self_collision = False
    mt.collision.thickness_outer = 0.003
    mt.collision.cloth_friction = 80
    cl.point_cache.frame_end = 70
    sc = bpy.context.scene
    for f in range(1, 71):
        sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    newme = bpy.data.meshes.new_from_object(bl.evaluated_get(dg))
    bl.modifiers.remove(cl)
    old = bl.data
    bl.data = newme
    bpy.data.meshes.remove(old)
    bl.data.materials.clear()
    bl.data.materials.append(M["blanket"])
    for p in bl.data.polygons:
        p.use_smooth = True
    sc.frame_set(1)
    mt.modifiers.remove(col_m)
    solidify(bl, 0.006, -1.0)
    subsurf(bl, 1, 1)
    # pillow tucked against the headboard
    pl = obj("Bed_pillow", box_mesh("pillow", 0.26, 0.17, 0.06, 20, 14, 6,
                                    lambda p: Vector((p.x, p.y, p.z * (1 - 0.7 * ((2 * p.x / 0.26) ** 4 + (2 * p.y / 0.17) ** 4))
                                                      - 0.012 * math.exp(-(p.x ** 2 + p.y ** 2) / 0.004)))),
             M["pillow"], loc=(-0.42, 0.33, 0.315), rot=(math.radians(6), 0, math.radians(-8)))
    subsurf(pl, 2, 2)



def build_wall_sheet(M, name, mat, cx, cz, w, h, curl, tilt):
    """A printed sheet pinned to the wall with two tacks: paper thickness, a curling lower corner."""
    bm = bmesh.new()
    bm.loops.layers.uv.new()
    bmesh.ops.create_grid(bm, x_segments=30, y_segments=40, size=0.5, calc_uvs=True)
    for v in bm.verts:
        x, y = v.co.x * w, v.co.y * h
        c = max(0.0, (x / w + 0.5 - 0.6)) * max(0.0, (0.5 - y / h - 0.6)) / 0.16
        v.co = Vector((x, y, curl * c ** 1.5 + 0.0005 * fbm((x, y, 0), 60.0, 2, cx)))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    y = 0.46 + 0.02 * cz - 0.0045
    o = obj(name, me, mat, loc=(cx, y, cz), rot=(math.radians(90), math.radians(tilt), 0))
    solidify(o, 0.0004, 1.0)
    for dx in (-0.36, 0.36):
        t = lathe_mesh("tack", [(0, 0), (0.0045, 0.0), (0.004, 0.0015), (0, 0.002)], 16)
        a = math.radians(tilt)
        obj(name + "_tack", t, M["brass"], loc=(cx + dx * w * math.cos(a), y - 0.0008, cz + 0.42 * h + dx * w * math.sin(a)),
            rot=(math.radians(90), 0, 0))
    return o


def build_dressing(M, top):
    """Arthur's things: training poster and calendar on the wall, a pencil on the note, a home-cast dumbbell."""
    build_wall_sheet(M, "Poster_strongman", M["poster"], 0.33, 0.62, 0.15, 0.21, 0.012, -2.5)
    build_wall_sheet(M, "Calendar", M["calendar"], 0.52, 0.55, 0.11, 0.15, 0.006, 1.5)
    pm = tube_mesh("pencil", [(0, 0, 0), (0.07, 0, 0)], 0.0034, 6)
    obj("Pencil", pm, M["pencil"], loc=(-0.06, 0.15, top + 0.0045), rot=(0, 0, math.radians(32)), smooth=False)
    tip = lathe_mesh("tip", [(0, 0), (0.0034, 0), (0.001, 0.011), (0, 0.012)], 12)
    a = math.radians(32)
    obj("Pencil_tip", tip, M["graphite"], loc=(-0.06 + 0.07 * math.cos(a), 0.15 + 0.07 * math.sin(a), top + 0.0045),
        rot=(0, math.radians(90), a))
    # home-cast dumbbell on the floor, foreground: lumpy iron weights on a bar
    D = empty("Dumbbell", (0.24, 0.03, 0.022), (0, 0, math.radians(62)))
    obj("Dumbbell_bar", tube_mesh("bar", [(-0.075, 0, 0), (0.075, 0, 0)], 0.0055, 14), M["iron"], parent=D)
    for sx in (-1, 1):
        wm = lathe_mesh("weight", [(0, -0.012), (0.018, -0.012), (0.022, -0.008), (0.022, 0.008), (0.018, 0.012), (0, 0.012)],
                        40, lambda p, sx=sx: p * (1.0 + 0.06 * fbm(p, 70.0, 2, sx * 3.0)))
        w_ = obj("Dumbbell_weight", wm, M["iron"], loc=(sx * 0.055, 0, 0), rot=(0, math.radians(90), 0), parent=D)
        subsurf(w_, 1, 1)

# ============================================================== scene
def materials():
    M = {}
    M["floor"] = m_wood("bn_floor", (104, 74, 48), tile=0.09, stain=0.45, edge_r=0.003)
    M["table"] = m_wood("bn_table", (92, 64, 40), tile=0.06, paint=(44, 42, 36), edge_r=0.008, along="X", ring=((-0.025, -0.05, 0.008), 0.03),
                        hand_wear=((0.1, -0.08, 0.008), 0.09))
    M["table_x"] = m_wood("bn_table_x", (92, 64, 40), tile=0.06, paint=(44, 42, 36), along="Y", edge_r=0.008)
    M["skirting"] = m_wood("bn_skirting", (90, 66, 44), tile=0.06, paint=(52, 50, 40), along="X")
    M["iron_nail"] = m_iron("bn_nail", oxide=1.0, edge_r=0.0006)
    M["iron"] = m_iron("bn_iron_pebble", oxide=0.65, edge_r=0.0009)
    M["bed_iron"] = m_painted_iron("bn_bed_iron")
    M["brass"] = m_brass("bn_brass")
    M["wallpaper"] = m_wallpaper("bn_wallpaper")
    M["plaster"] = m_plaster("bn_plaster")
    M["mug"] = m_glaze_clay("bn_mug", glaze=(142, 108, 50), clay=(150, 104, 78), glaze_top=0.012, rough=0.32)
    M["lamp_clay"] = m_glaze_clay("bn_lamp_clay", glaze=(70, 76, 62), clay=(150, 100, 72), glaze_top=0.008, rough=0.3)
    M["coffee"] = m_simple("bn_coffee", (30, 18, 10), 0.4)
    M["glass"] = m_glass("bn_glass")
    M["clock_glass"] = m_glass("bn_clock_glass", tint=(0.9, 0.9, 0.85, 1.0), density=1.0)
    M["shade"] = m_cloth("bn_shade", (168, 154, 124), tile=0.02, sheen=0.2, stain=(120, 92, 56), translucent=0.3)
    M["trim"] = m_cloth("bn_trim", (120, 90, 50), tile=0.01)
    M["cord"] = m_cloth("bn_cord", (62, 48, 36), tile=0.01)
    M["bulb"] = m_emit("bn_bulb", (1.0, 0.72, 0.42, 1.0), 24.0)
    M["ticking"] = m_cloth("bn_ticking", (128, 118, 96), tile=0.03, stain=(120, 100, 66))
    M["pillow"] = m_cloth("bn_pillow", (150, 140, 116), tile=0.03, stain=(130, 110, 74))
    M["blanket"] = m_cloth("bn_blanket", (112, 84, 46), tile=0.16, sheen=0.35, tid="knitted_fleece", heather=(70, 58, 40))
    for k, c in (("book_a", (62, 38, 28)), ("book_b", (56, 60, 44)), ("book_c", (38, 40, 44)), ("book_d", (104, 80, 46))):
        M[k] = m_cloth("bn_" + k, c, tile=0.02, sheen=0.1, stain=(90, 70, 46), edge_wear=True)
    M["pages"] = m_pages("bn_pages")
    M["note"] = m_paper_img("bn_note", "note.png")
    M["dark"] = m_simple("bn_dark", (8, 7, 6), 1.0)
    M["bakelite"] = m_simple("bn_bakelite", (34, 26, 20), 0.35)
    M["pencil"] = m_simple("bn_pencil", (150, 112, 42), 0.55)
    M["graphite"] = m_simple("bn_graphite", (30, 30, 32), 0.4)
    M["poster"] = m_paper_img("bn_poster", os.path.join(ROOT, "assets", "textures", "apartment", "poster_strongman.png"), 0.45)
    M["calendar"] = m_paper_img("bn_calendar", os.path.join(ROOT, "assets", "textures", "apartment", "calendar_x.png"), 0.4)
    return M


def lights(mode):
    sc = bpy.context.scene
    w = bpy.data.worlds.new("World")
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    sc.world = w

    def area(name, loc, target, energy, color, size, size_y=None):
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy, ld.color = energy, color
        ld.shape = "RECTANGLE"
        ld.size, ld.size_y = size, size_y or size
        o = bpy.data.objects.new(name, ld)
        o.location = loc
        o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        COLL["LIGHTS"].objects.link(o)
        return o
    if mode == "neutral":
        bg.inputs["Color"].default_value = (0.5, 0.5, 0.5, 1.0)
        bg.inputs["Strength"].default_value = 0.6
        area("Neutral_key", (0.7, -0.9, 1.2), (0, 0.25, 0.25), 60.0, (1, 1, 1), 1.2)
        area("Neutral_fill", (-0.9, -0.8, 0.6), (0, 0.25, 0.25), 25.0, (1, 1, 1), 1.5)
        for o in bpy.data.objects:
            if o.name.startswith("Light_bedside_lamp"):
                o.data.energy = 0.0
        bpy.data.materials["bn_bulb"].node_tree.nodes["Emission"].inputs["Strength"].default_value = 0.0
    else:
        bg.inputs["Color"].default_value = (0.018, 0.022, 0.03, 1.0)   # faint night ambience
        bg.inputs["Strength"].default_value = 1.0
        # cold rain-grey window light from the right, large and soft
        area("Window_cool", (0.95, 0.1, 0.6), (-0.05, 0.35, 0.28), 70.0, (0.58, 0.68, 0.86), 0.3, 0.55)
        # the room's warm bulb from above-front, far away (motivated: Arthur's ceiling bulb)
        pt = bpy.data.lights.new("Ceiling_bulb_far", "POINT")
        pt.energy, pt.color, pt.shadow_soft_size = 3.0, (1.0, 0.66, 0.36), 0.02
        po = bpy.data.objects.new("Ceiling_bulb_far", pt)
        po.location = (0.25, -0.9, 1.35)
        COLL["LIGHTS"].objects.link(po)
        # soft fill from camera side: shadows stay readable, never black holes hiding the modelling
        area("Fill_front", (0.3, -1.2, 0.5), (0.0, 0.3, 0.25), 1.5, (0.85, 0.85, 0.9), 1.0)
        # bounce from the floor and the bed (keeps shadows readable)
        area("Bounce_warm", (0.0, -0.7, 0.05), (0.0, 0.3, 0.3), 1.2, (1.0, 0.8, 0.6), 1.2)


VIEWS = {
    "cine": ((0.6, -0.5, 0.47), (-0.1, 0.33, 0.29), 30, 2.8, (0.07, 0.205, 0.36), (1920, 1080)),
    "macro_mug": ((0.2, -0.14, 0.4), (0.07, 0.2, 0.36), 100, 8.0, (0.075, 0.185, 0.36), (1600, 1200)),
    "macro_table": ((0.33, 0.03, 0.4), (0.16, 0.19, 0.31), 85, 8.0, (0.18, 0.17, 0.322), (1600, 1200)),
    "macro_floor": ((0.36, -0.1, 0.11), (0.13, 0.2, 0.0), 70, 8.0, (0.18, 0.13, 0.0), (1600, 1200)),
    "macro_wall": ((0.15, 0.1, 0.25), (0.3, 0.46, 0.17), 60, 8.0, (0.3, 0.44, 0.18), (1600, 1200)),
    "macro_books": ((0.22, -0.05, 0.12), (0.03, 0.28, 0.1), 85, 8.0, (0.07, 0.24, 0.1), (1600, 1200)),
    "macro_clock": ((0.28, 0.0, 0.42), (0.11, 0.27, 0.36), 100, 8.0, (0.11, 0.28, 0.36), (1600, 1200)),
    "macro_jar": ((0.4, 0.14, 0.42), (0.14, 0.36, 0.35), 120, 8.0, (0.14, 0.36, 0.34), (1600, 1200)),
    "macro_shade": ((-0.25, 0.05, 0.6), (-0.1, 0.37, 0.53), 90, 8.0, (-0.12, 0.33, 0.53), (1600, 1200)),
    "macro_note": ((0.03, 0.04, 0.47), (-0.03, 0.2, 0.325), 85, 8.0, (-0.03, 0.2, 0.325), (1600, 1200)),
}


def cameras():
    for name, (loc, tgt, lens, fstop, focus, res) in VIEWS.items():
        cd = bpy.data.cameras.new("Cam_" + name)
        cd.lens, cd.sensor_width, cd.clip_start = lens, 36, 0.005
        cd.dof.use_dof, cd.dof.aperture_fstop = True, fstop
        cd.dof.focus_distance = (Vector(focus) - Vector(loc)).length
        cd.dof.aperture_blades = 7
        o = bpy.data.objects.new("Cam_" + name, cd)
        o.location = loc
        o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        COLL["CAMERAS"].objects.link(o)


def render_setup(samples, res_pct, mode):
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
    cy.use_adaptive_sampling, cy.adaptive_threshold = True, 0.015
    cy.use_denoising = True
    cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces = 16, 6, 6
    cy.transmission_bounces, cy.transparent_max_bounces, cy.volume_bounces = 24, 16, 2
    cy.caustics_reflective = cy.caustics_refractive = False
    cy.sample_clamp_indirect = 8.0
    sc.render.resolution_percentage = res_pct
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Base Contrast"
    except TypeError:
        pass


EXPO = {"cine": 0.1}


def parse():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    a = {"render": "", "light": "cinematic", "res_pct": 100, "samples": 128, "out": "set/benchmark/preview", "save": False}
    i = 0
    while i < len(argv):
        k = argv[i]
        if k in ("--render", "--light", "--out"):
            a[k[2:]] = argv[i + 1]; i += 1
        elif k in ("--res-pct", "--samples"):
            a[k[2:].replace("-", "_")] = int(argv[i + 1]); i += 1
        elif k == "--save":
            a["save"] = True
        i += 1
    return a


def main():
    a = parse()
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    for n in ("BENCH", "LIGHTS", "CAMERAS"):
        COLL[n] = bpy.data.collections.new(n)
        sc.collection.children.link(COLL[n])
    sc.frame_start, sc.frame_end = 1, 70
    M = materials()
    build_floor(M)
    build_wall(M)
    T, top = build_table(M)
    build_lamp(M, (-0.085, 0.335, top))
    build_mug(M, (0.075, 0.21, top + 0.0012), math.radians(-30))
    build_note(M, (-0.035, 0.2, top + 0.0004), math.radians(14))
    build_dressing(M, top)
    build_clock(M, (0.115, 0.3, top), math.radians(-25))
    jar, peb = build_jar(M, (0.14, 0.36, top))
    for i, (px, py) in enumerate(((0.035, 0.27), (0.05, 0.255), (0.165, 0.22), (0.152, 0.205))):
        p = obj(f"Pebble_table_{i}", peb[(i + 2) % len(peb)], M["iron"], loc=(px, py, top + 0.0055),
                rot=(0.4 * i, 1.1, 0.7 * i))
        p.scale = (1.2, 1.2, 1.2)
    for i, (z, c, rz) in enumerate(((0.0, "book_a", 4), (1, "book_c", -7), (2, "book_b", 9))):
        build_book(M, f"Book_shelf_{i}", (0.0 + i * 0.004, 0.29, 0.087 + 0.0115 + i * 0.023), (0, 0, math.radians(rz)),
                   (0.15 - i * 0.012, 0.11 - i * 0.006, 0.022), c)
    z = 0.0
    for i, (c, rz, sz) in enumerate((("book_d", 20, (0.17, 0.12, 0.026)), ("book_a", 31, (0.15, 0.105, 0.022)),
                                      ("book_c", 8, (0.16, 0.11, 0.03)), ("book_b", 40, (0.13, 0.095, 0.02)),
                                      ("book_a", 15, (0.14, 0.1, 0.018)))):
        z += sz[2] / 2
        build_book(M, f"Book_floor_{i}", (0.3 + 0.006 * math.sin(i * 2.1), 0.17 + 0.006 * math.cos(i * 1.7), z + 0.0005),
                   (math.radians(1.2 * (-1) ** i), 0, math.radians(rz)), sz, c)
        z += sz[2] / 2
    build_bed_corner(M)
    lights(a["light"])
    cameras()
    render_setup(a["samples"], a["res_pct"], a["light"])
    print(f"built bench in {time.time() - t0:.0f}s, {len(bpy.data.objects)} objects", flush=True)
    names = []
    for v in [v.strip() for v in a["render"].split(",") if v.strip()]:
        names += list(VIEWS) if v == "all" else ([k for k in VIEWS if k.startswith("macro_")] if v == "macros" else [v])
    od = a["out"] if os.path.isabs(a["out"]) else os.path.join(ROOT, "renders", a["out"])
    os.makedirs(od, exist_ok=True)
    for n in names:
        sc.camera = bpy.data.objects["Cam_" + n]
        sc.render.resolution_x, sc.render.resolution_y = VIEWS[n][5]
        sc.view_settings.exposure = EXPO.get(n, 0.7) if a["light"] != "neutral" else 0.0
        suffix = "_neutral" if a["light"] == "neutral" else ""
        sc.render.filepath = os.path.join(od, f"{n}{suffix}.png")
        t1 = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"rendered {sc.render.filepath} in {time.time() - t1:.0f}s", flush=True)
    if a["save"]:
        p = os.path.join(ROOT, "assets", "blender", "bedside_benchmark.blend")
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=p)
        print("saved", p, flush=True)


if __name__ == "__main__":
    main()
