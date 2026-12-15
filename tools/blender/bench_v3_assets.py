"""V3 hero-asset builders for the bedside benchmark (imported by build_bench_v3.py).

Each builder models the object the way a miniature prop maker would build it, and gives it a
material that follows from that construction:
  iron fragments   broken cast-iron chunks: lumpy sand-cast skin plus flat fracture faces, mill
                   scale, bare metal on worn high points, rust packed into pits and crevices
  knitted throw    cloth-settled coarse mesh, subdivided, then DISPLACED by a real stockinette
                   stitch height map (modelled stitches), plus knotted fringe strands
  books            boards / curved spine / separated page block, UV-mapped to a designed cover atlas
  glass jar        hand-blown: wavy wall, rolled rim, thick base with punt, trapped bubbles
  lamp shade       pleats of uneven width, glued seam, tilt, stains, mended patch
  houseplant       terracotta pot, wire stems, cut-paper leaves (some brown, one fallen)
Deterministic: every builder takes a seed.
"""
import math
import os
import random

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils import noise as mn

import build_bench as bb
from clay_materials import MM, srgb

ROOT = bb.ROOT
TEX3 = os.path.join(ROOT, "assets", "textures", "bench_v3")


def lerp(g, f, a, b):
    """Scalar lerp (G.mix is colour-only)."""
    return g.add(a, g.mul(f, g.math("SUBTRACT", b, a)))


# ============================================================== iron fragments
def make_iron_fragment(name, seed, size, mat, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    rr = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0)
    sx, sy, sz = rr.uniform(0.85, 1.15), rr.uniform(0.6, 0.9), rr.uniform(0.45, 0.7)
    off = Vector((rr.uniform(-50, 50), rr.uniform(-50, 50), rr.uniform(-50, 50)))
    for v in bm.verts:
        p = v.co.copy()
        lump = 0.22 * mn.noise(p * 1.4 + off) + 0.08 * mn.noise(p * 3.5 + off * 1.3)
        v.co = Vector((p.x * sx, p.y * sy, p.z * sz)) * (1.0 + lump)
    planes = []
    for k in range(rr.choice((1, 2, 2))):
        n = Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), rr.uniform(-0.6, 0.6))).normalized()
        d = rr.uniform(0.12, 0.42)
        planes.append((n, d))
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        res = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=n * d, plane_no=n, clear_outer=True)
        cut_edges = [e for e in res["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
        if cut_edges:
            f = bmesh.ops.holes_fill(bm, edges=cut_edges, sides=0)
            bmesh.ops.triangulate(bm, faces=f["faces"])
    # densify everything a little so the fracture relief and bevels have geometry to work with
    bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > 0.12], cuts=2, use_grid_fill=False)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.normal_update()

    def on_plane(p):
        return any(abs(p.dot(n) - d) < 0.02 for n, d in planes)
    flags = []
    for v in bm.verts:
        fr = on_plane(v.co)
        flags.append(1.0 if fr else 0.0)
        if fr:   # granular, crystalline broken surface
            v.co += v.normal * 0.02 * mn.noise(v.co * 22.0 + off) + v.normal * 0.01 * mn.noise(v.co * 60.0 + off)
        else:    # sand-cast skin: small pits
            v.co += v.normal * 0.012 * mn.noise(v.co * 14.0 + off)
    for v in bm.verts:
        v.co *= size / 2
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    at = me.attributes.new("frac", "FLOAT", "POINT")
    at.data.foreach_set("value", flags)
    o = bb.obj(name, me, mat, loc=loc, rot=rot, parent=parent)
    bv = o.modifiers.new("chip", "BEVEL")
    bv.width, bv.segments, bv.limit_method, bv.angle_limit = size * 0.02, 2, "ANGLE", math.radians(40)
    return o


def m_cast_iron(name):
    """Cast iron at miniature scale. Metallic stays a switch: a metallic shader (bare iron:
    worn highs and fracture faces) mixed with a dielectric one (mill scale and rust)."""
    mat, g = bb.g_new(name)
    co = g.node("ShaderNodeTexCoord").outputs["Object"]
    rv, rnd = bb.rand_vec(g, 11.0)
    co = g.vmath("ADD", co, rv).outputs[0]
    at = g.node("ShaderNodeAttribute")
    at.attribute_name = "frac"
    frac = g.smooth(0.3, 0.7, at.outputs["Fac"])
    # sand-cast pitting and grain
    pits = g.math("SUBTRACT", 1.0, g.smooth(0.0, 0.3, g.voronoi(co, 1400.0)))
    pits = g.mul(pits, g.smooth(0.35, 0.65, g.noise(co, 220.0, 3.0)))
    grain = g.noise(co, 2600.0, 2.0)
    h = g.add(g.mul(grain, 0.35), g.mul(pits, -1.0), g.mul(g.noise(co, 500.0, 4.0, 0.6), 0.4))
    crystal = g.voronoi(co, 3000.0, feature="F1")                       # broken grain sparkles
    h_frac = g.add(g.mul(crystal, 0.8), g.mul(grain, 0.3))
    nrm = bb.bump(g, g.mix(frac, h, h_frac), 0.7, 0.08 * MM)
    crev = bb.ao_mask(g, 0.004, 0.05, 0.55)
    edge = bb.edge_mask(g, 0.0012, 0.05, 0.3)
    # rust lives in pits and crevices and in a few blooms; never on fresh fracture faces
    bloom = g.smooth(0.58, 0.72, g.noise(co, 90.0, 4.0, 0.6))
    rust = g.math("MULTIPLY", g.add(g.mul(crev, 1.1), g.mul(pits, 0.5), g.mul(bloom, 0.7)), 1.0, clamp=True)
    rust = g.mul(rust, g.math("SUBTRACT", 1.0, g.mul(frac, 0.85)))
    edge = g.smooth(0.35, 0.8, edge)                                       # only real high points wear bright
    bare = g.math("MAXIMUM", g.mul(edge, g.smooth(0.4, 0.65, g.noise(co, 60.0, 2.0))), g.mul(frac, 0.85), clamp=True)
    bare = g.mul(bare, g.math("SUBTRACT", 1.0, rust))
    metal_col = g.mix(frac, (0.24, 0.235, 0.23, 1.0), (0.44, 0.43, 0.41, 1.0))
    metal = bb.principled(g, metal_col, lerp(g, frac, 0.34, g.remap(crystal, 0, 1, 0.22, 0.42)), metallic=1.0, normal=nrm)
    scale_col = g.mix(g.noise(co, 140.0, 3.0), srgb(26, 26, 27), srgb(40, 38, 36))       # mill scale, blue-black
    rust_col = g.mix(g.noise(co, 300.0, 3.0), srgb(96, 46, 20), srgb(58, 30, 16))
    diel = bb.principled(g, g.mix(rust, scale_col, rust_col), lerp(g, rust, 0.52, 0.9), normal=nrm, spec=0.45)
    # a little metallic sheen even in the scale: mix 30% bare-ish where not rusty
    fac = bare
    bb.out(g, bb.mix_shader(g, fac, diel, metal))
    return mat


# ============================================================== knitted throw
def m_knit(name, tile_stitches=(16, 20), stitch=0.011):
    """Image-mapped knit: colour + fine bump from the same height map used for displacement."""
    mat, g = bb.g_new(name)
    uv = g.node("ShaderNodeUVMap")
    uv.uv_map = "UVMap"
    hi = bb.img(os.path.join(TEX3, "knit_height.png"), True)
    ci = bb.img(os.path.join(TEX3, "knit_color.png"))
    th = g.node("ShaderNodeTexImage", image=hi, interpolation="Cubic")
    tc = g.node("ShaderNodeTexImage", image=ci, interpolation="Cubic")
    g.link(uv.outputs["UV"], th.inputs["Vector"])
    g.link(uv.outputs["UV"], tc.inputs["Vector"])
    co = g.node("ShaderNodeTexCoord").outputs["Object"]
    col = g.hsv(tc.outputs["Color"], 0.5, 0.95, g.remap(g.noise(co, 9.0, 3.0), 0.3, 0.7, 0.85, 1.05))
    col = g.mix(g.mul(g.smooth(0.6, 0.78, g.noise(co, 14.0, 4.0)), 0.35), col, srgb(70, 56, 40))    # wear and old stains
    fuzz = g.noise(co, 9000.0, 2.0)
    nrm = bb.bump(g, g.add(th.outputs["Color"], g.mul(fuzz, 0.15)), 0.9, 0.35 * MM)
    b = bb.principled(g, col, 0.95, normal=nrm, spec=0.2,
                      **{"Sheen Weight": 0.35, "Sheen Roughness": 0.5, "Sheen Tint": g.hsv(col, 0.5, 0.6, 1.6)})
    bb.out(g, b.outputs[0])
    return mat


def knit_uv_scale(me, width, height, stitch=0.011, tile=(16, 20)):
    """Scale the grid's 0..1 UVs so one texture tile covers tile[0] stitches across."""
    su = width / (stitch * tile[0])
    sv = height / (stitch * 0.8 * tile[1])
    uvl = me.uv_layers.active.data
    for d in uvl:
        d.uv = (d.uv[0] * su, d.uv[1] * sv)


def displace_knit(o, strength=0.0034, levels=4):
    """Modelled stitches: subdivide the settled throw and displace it by the stitch height map."""
    ss = o.modifiers.new("subdiv", "SUBSURF")
    ss.levels = ss.render_levels = levels
    ss.uv_smooth = "PRESERVE_BOUNDARIES"
    tex = bpy.data.textures.new(o.name + "_knit", "IMAGE")
    tex.image = bb.img(os.path.join(TEX3, "knit_height.png"), True)
    tex.extension = "REPEAT"
    d = o.modifiers.new("stitches", "DISPLACE")
    d.texture, d.texture_coords, d.uv_layer = tex, "UV", "UVMap"
    d.strength, d.mid_level = strength, 0.35
    return d


def add_fringe(o, mat, side_verts, length=0.03, rr=None, name="Throw_fringe"):
    """Knotted tassels hanging from the throw's end: pairs of twisted yarn strands per knot,
    drooping under gravity from the evaluated edge."""
    rr = rr or random.Random(5)
    dg = bpy.context.evaluated_depsgraph_get()
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    mw = o.matrix_world
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = 0.0011
    curve.bevel_resolution = 2
    for (vi, vin) in side_verts:
        p0 = mw @ me.vertices[vi].co
        pin = mw @ me.vertices[vin].co
        out_dir = (p0 - pin).normalized()
        L = length * rr.uniform(0.75, 1.15)
        for s in range(3):                                 # three strands per knot
            sp = curve.splines.new("POLY")
            n = 9
            sp.points.add(n - 1)
            jitter = Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), 0)) * 0.002
            for k in range(n):
                t = k / (n - 1)
                p = p0 + out_dir * L * t * 0.35 + Vector((0, 0, -L * t)) + jitter * t * 3
                p += Vector((math.sin(t * 9 + s * 2.1), math.cos(t * 9 + s * 2.1), 0)) * 0.0011
                sp.points[k].co = (p.x, p.y, p.z, 1.0)
    ev.to_mesh_clear()
    fo = bpy.data.objects.new(name, curve)
    curve.materials.append(mat)
    bb.COLL["BENCH"].objects.link(fo)
    return fo


# ============================================================== books (designed covers)
BOOK_TILE = (640, 768, 128)        # atlas tile w, h, spine width (px); atlas 4 x 2 tiles


def m_book_cover(name, k):
    """Cover cloth from the atlas tile k (UV-mapped) with rubbed corners via the bevel mask."""
    mat, g = bb.g_new(name)
    uv = g.node("ShaderNodeUVMap")
    uv.uv_map = "UVMap"
    t = g.node("ShaderNodeTexImage", image=bb.img(os.path.join(TEX3, "book_covers.png")), interpolation="Cubic",
               extension="EXTEND")
    g.link(uv.outputs["UV"], t.inputs["Vector"])
    co = g.node("ShaderNodeTexCoord").outputs["Object"]
    ew = g.mul(bb.edge_mask(g, 0.0018, 0.03, 0.22), g.smooth(0.3, 0.55, g.noise(co, 160.0, 3.0)))
    col = g.mix(g.math("MULTIPLY", ew, 1.3, clamp=True), t.outputs["Color"], srgb(152, 132, 100))   # board shows through
    weave = g.noise(g.mapping(co, scale=(1.0, 1.0, 1.0)), 4000.0, 1.0)
    b = bb.principled(g, col, g.add(0.78, g.mul(ew, 0.15)), normal=bb.bump(g, weave, 0.25, 0.02 * MM), spec=0.3,
                      **{"Sheen Weight": 0.15})
    bb.out(g, b.outputs[0])
    return mat


def make_book(name, k, size, M, loc, rot, parent=None, open_gap=0.0, seed=0):
    """Hard-cover book. L along X, W along Y (spine at -Y), T along Z. Boards overhang the page
    block; the spine is curved; the page block is several slightly offset signatures."""
    L, W, T = size
    rr = random.Random(seed)
    E = bb.empty(name, loc, rot)
    if parent is not None:
        E.parent = parent
    bt = 0.0019
    over = 0.0022
    tw, th, sw = BOOK_TILE
    AW, AH = 4 * tw, 2 * th
    u0, v0 = (k % 4) * tw / AW, 1.0 - ((k // 4) + 1) * th / AH
    us, uc = sw / AW, (tw - sw) / AW
    vh = th / AH

    def board(zc, top):
        me = bb.box_mesh("board", L, W, bt, 12, 10, 1,
                         lambda p: p + Vector((0, 0, (0.0006 if top else -0.0006) * ((2 * p.x / L) ** 2) * (1 if top else 1))))
        # UV: project the cover face to the cover part of the tile, everything else to the spine strip
        me.uv_layers.new(name="UVMap")
        uvl = me.uv_layers.active.data
        for poly in me.polygons:
            for li in poly.loop_indices:
                v = me.vertices[me.loops[li].vertex_index].co
                if abs(poly.normal.z) > 0.7:
                    uu = (v.y + W / 2) / W
                    vv = (v.x + L / 2) / L
                    if not top:
                        uu = 1 - uu
                    uvl[li].uv = (u0 + us + uu * uc, v0 + vv * vh)
                else:
                    uvl[li].uv = (u0 + us * 0.5, v0 + (v.x + L / 2) / L * vh)
        # bumped corners: the far (fore-edge) corners droop and round off
        for v in me.vertices:
            cx = max(0.0, abs(v.co.x) - (L / 2 - 0.006)) / 0.006
            cy = max(0.0, v.co.y - (W / 2 - 0.006)) / 0.006
            c = cx * cy
            if c > 0:
                v.co.z += (-0.0012 if top else 0.0012) * c * rr.uniform(0.5, 1.2)
                v.co.x *= 1 - 0.01 * c
        o = bb.obj(name + "_board", me, M["bookcover_%d" % k], loc=(0, 0, zc), parent=E)
        bb.bevel(o, 0.0007, 2)
        return o
    board(T / 2 - bt / 2 + open_gap, True)
    board(-T / 2 + bt / 2, False)
    # spine: a curved strip from the top board to the bottom board, UV on the spine column
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    rows = []
    nseg = 12
    for xi in range(9):
        x = -L / 2 + L * xi / 8
        row = []
        for i in range(nseg + 1):
            a = math.pi / 2 + math.pi * i / nseg
            row.append(bm.verts.new((x, -W / 2 - 0.0005 + 0.0028 * math.cos(a), (T / 2 + open_gap / 2) * math.sin(a))))
        rows.append(row)
    for xi in range(8):
        for i in range(nseg):
            f = bm.faces.new((rows[xi][i], rows[xi + 1][i], rows[xi + 1][i + 1], rows[xi][i + 1]))
            for lp in f.loops:
                x, z = lp.vert.co.x, lp.vert.co.z
                lp[uvl].uv = (u0 + (1 - (z + T / 2) / T) * us, v0 + (x + L / 2) / L * vh)
    me = bpy.data.meshes.new("spine")
    bm.to_mesh(me)
    bm.free()
    so = bb.obj(name + "_spine", me, M["bookcover_%d" % k], parent=E)
    bb.solidify(so, bt * 0.9, 1.0)
    # page block: three signatures, each a little offset, fore-edge slightly concave, page lines
    nsig = 3
    ph = (T - 2 * bt) / nsig
    for s in range(nsig):
        zc = -T / 2 + bt + ph * (s + 0.5)
        dx, dy = rr.uniform(-0.0008, 0.0008), rr.uniform(-0.0006, 0.0004)

        def pdef(p, s=s):
            q = p.copy()
            if p.y > 0:
                q.y -= 0.0011 * (1 - ((s + 0.5) / nsig * 2 - 1) ** 2)
            return q
        po = bb.obj(name + "_pages", bb.box_mesh("pages", L - 2 * over, W - over - 0.002, ph * 0.985, 6, 6, 2, pdef),
                    M["pages"], loc=(dx, 0.0006 + dy, zc), parent=E)
        bb.bevel(po, 0.0004, 1)
    return E


# ============================================================== glass jar
def make_jar(name, M, loc, height=0.115, radius=0.038, seed=0, label=False, lid=None):
    """Hand-blown jar: wall thickness 1.6-2.2 mm (miniature), wavy wall, rolled rim, thick
    base with a punt, trapped seed bubbles."""
    rr = random.Random(seed)
    off = rr.uniform(0, 100)
    H, Rr = height, radius
    wt = 0.0028
    prof = [(0, 0.0), (Rr * 0.86, 0.0), (Rr * 0.97, 0.004), (Rr, 0.02), (Rr * 1.0, H * 0.72), (Rr * 0.86, H * 0.84),
            (Rr * 0.8, H * 0.88), (Rr * 0.84, H * 0.93), (Rr * 0.85, H * 0.97), (Rr * 0.8, H),          # rolled rim
            (Rr * 0.76, H * 0.985), (Rr * 0.76, H * 0.89), (Rr * 0.95 - wt, H * 0.72), (Rr - wt, 0.022),
            (Rr * 0.9 - wt, 0.011), (Rr * 0.3, 0.0105), (0, 0.016)]                                  # thick base, punt

    def dfm(p):
        a = math.atan2(p.y, p.x)
        z = p.z
        k = 1.0 + 0.018 * math.sin(a * 2 + off) + 0.012 * bb.fbm((math.cos(a) * 2, math.sin(a) * 2, z * 40), 1.0, 2, off) \
            + 0.006 * math.sin(z * 380 + a * 3)                                      # blown ripples in the wall
        q = Vector((p.x * k, p.y * k, z))
        q.x += z * 0.02
        if z > H * 0.95:
            q.z += 0.0015 * math.sin(a * 2 + off)
        return q
    o = bb.obj(name, bb.lathe_mesh(name, prof, 128, dfm), M["glass3"], loc=loc)
    bb.subsurf(o, 1, 1)
    for i in range(26):                                   # seed bubbles trapped in the wall and base
        a = rr.uniform(0, 2 * math.pi)
        if i < 8:
            z, r = rr.uniform(0.004, 0.009), rr.uniform(0, Rr * 0.7)
        else:
            z, r = rr.uniform(0.03, H * 0.7), Rr - wt * 0.5
        b = bpy.data.meshes.new("bubble")
        bmb = bmesh.new()
        bmesh.ops.create_icosphere(bmb, subdivisions=1, radius=rr.uniform(0.00025, 0.0007))
        bmb.to_mesh(b)
        bmb.free()
        bo = bb.obj(name + "_bubble", b, M["bubble"], loc=(r * math.cos(a), r * math.sin(a), z), parent=o)
        bo.scale = (1, 1, rr.uniform(1.0, 2.0))
    if label:
        bm = bmesh.new()
        uvl = bm.loops.layers.uv.new("UVMap")
        n, m_ = 40, 4
        a0, a1 = -0.95, 0.95
        rows = [[bm.verts.new(((Rr + 0.0006) * math.cos(a0 + (a1 - a0) * i / n), (Rr + 0.0006) * math.sin(a0 + (a1 - a0) * i / n),
                               0.03 + 0.032 * j / m_)) for i in range(n + 1)] for j in range(m_ + 1)]
        for j in range(m_):
            for i in range(n):
                f = bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
                for lp, (ii, jj) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                    lp[uvl].uv = (ii / n, jj / m_)
        for v in bm.verts:                                # a corner lifting off the glass
            if v.co.z > 0.058 and math.atan2(v.co.y, v.co.x) > 0.75:
                v.co.x *= 1.04
                v.co.y *= 1.04
        me = bpy.data.meshes.new("label")
        bm.to_mesh(me)
        bm.free()
        lo = bb.obj(name + "_label", me, M["jar_label"], parent=o, rot=(0, 0, math.radians(-100)))
        bb.solidify(lo, 0.0003, 1.0)
    if lid:
        lprof = [(0, H + 0.0005), (Rr * 0.88, H + 0.0005), (Rr * 0.9, H - 0.012), (Rr * 0.86, H - 0.012), (Rr * 0.84, H - 0.002),
                 (0, H - 0.002)]
        def ribs(p):                                       # pressed screw ribs on the skirt
            if p.z < H - 0.004:
                a = math.atan2(p.y, p.x)
                return Vector((p.x * (1 + 0.012 * math.sin(a * 60)), p.y * (1 + 0.012 * math.sin(a * 60)), p.z))
            return p
        lo = bb.obj(name + "_lid", bb.lathe_mesh("lid", lprof, 120, ribs), M["tin"], parent=o,
                    rot=(math.radians(rr.uniform(-2, 2)), 0, 0))
        lo.location.z = 0.001
        bb.bevel(lo, 0.0006, 2)
    return o


def m_glass3(name):
    """Thick miniature glass: faint green body tint, rippled surface, handling smudges."""
    mat, g = bb.g_new(name)
    co = g.node("ShaderNodeTexCoord").outputs["Object"]
    smudge = g.smooth(0.55, 0.75, g.noise(co, 40.0, 3.0, 0.6, distortion=1.2))
    prints = g.mul(bb.fingerprints(g, co, 0.9), 0.6) if hasattr(bb, "fingerprints") else 0.0
    rough = g.add(0.01, g.mul(smudge, 0.18))
    nrm = bb.bump(g, g.add(g.noise(co, 25.0, 2.0), g.mul(g.noise(co, 300.0, 2.0), 0.2)), 0.15, 0.4 * MM)
    b = bb.principled(g, (0.98, 0.99, 0.98, 1.0), rough, normal=nrm, spec=0.5, **{"Transmission Weight": 1.0, "IOR": 1.52})
    va = g.node("ShaderNodeVolumeAbsorption")
    va.inputs["Color"].default_value = (0.7, 0.86, 0.74, 1.0)
    va.inputs["Density"].default_value = 18.0
    lp = g.node("ShaderNodeLightPath")
    tr = g.node("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (0.84, 0.9, 0.85, 1.0)
    bb.out(g, bb.mix_shader(g, lp.outputs["Is Shadow Ray"], b, tr), volume=va.outputs[0])
    return mat


def m_bubble(name):
    mat, g = bb.g_new(name)
    b = bb.principled(g, (1, 1, 1, 1), 0.0, spec=0.5, **{"Transmission Weight": 1.0, "IOR": 0.66})
    bb.out(g, b.outputs[0])
    return mat


# ============================================================== lamp shade (uneven pleats)
def make_shade(name, M, parent, z0=0.14, z1=0.235, r0=0.078, r1=0.048, seed=0):
    rr = random.Random(seed)
    n = 26
    widths = [rr.uniform(0.7, 1.35) for _ in range(n)]          # hand-folded: every pleat a bit different
    tot = sum(widths)
    edges = [0.0]
    for w in widths:
        edges.append(edges[-1] + w / tot * 2 * math.pi)
    nseg, rows = 260, 36
    tilt = rr.uniform(0.02, 0.05)
    bm = bmesh.new()
    vs = []
    for j in range(rows + 1):
        t = j / rows
        z = z0 + (z1 - z0) * t
        r_ = r0 * (1 - t) + r1 * t
        row = []
        for k in range(nseg):
            a = 2 * math.pi * k / nseg
            i = max(0, min(n - 1, next(ii for ii in range(n) if edges[ii + 1] >= a)))
            u = (a - edges[i]) / (edges[i + 1] - edges[i])
            amp = 0.0045 * widths[i] * (0.85 + 0.15 * t)
            pleat = amp * (1 - abs(2 * u - 1))                      # sharp creases, flat faces
            pleat += 0.0006 * bb.fbm((math.cos(a), math.sin(a), t), 5.0, 2, seed)
            if i == 0 and u < 0.15:                                # glued seam: an overlapping flap
                pleat += 0.0012
            rr_ = r_ + pleat
            row.append(bm.verts.new((rr_ * math.cos(a), rr_ * math.sin(a), z + tilt * 0.05 * math.cos(a) * (1 - t * 0.3))))
        vs.append(row)
    for j in range(rows):
        for k in range(nseg):
            bm.faces.new((vs[j][k], vs[j][(k + 1) % nseg], vs[j + 1][(k + 1) % nseg], vs[j + 1][k]))
    me = bpy.data.meshes.new("shade")
    bm.to_mesh(me)
    bm.free()
    sh = bb.obj(name, me, M["shade3"], parent=parent)
    bb.solidify(sh, 0.0011, 0.0)
    sh.rotation_euler = (tilt * 0.6, -tilt * 0.3, 0)
    for zz, r_ in ((z0, r0), (z1, r1)):
        tr = bb.lathe_mesh("trim", [(r_ + 0.006, zz - 0.0025), (r_ + 0.0092, zz), (r_ + 0.006, zz + 0.0025), (r_ + 0.004, zz)], 128)
        to = bb.obj(name + "_trim", tr, M["trim"], parent=parent)
        to.rotation_euler = sh.rotation_euler
    return sh


def m_shade3(name):
    """Aged pleated fabric over paper: translucent, darker along creases, tea-coloured stains,
    a mended patch."""
    mat, g = bb.g_new(name)
    co = g.node("ShaderNodeTexCoord").outputs["Object"]
    vec = g.mapping(co, scale=(1 / 0.02, 1 / 0.02, 1 / 0.02))
    n = bb.scan_tex(g, "rough_linen", "nor_gl", vec, True)
    col = g.hsv(srgb(186, 168, 132), 0.5, 1.0, g.remap(g.noise(co, 25.0, 3.0), 0.3, 0.7, 0.85, 1.05))
    stain = g.smooth(0.6, 0.66, g.noise(co, 18.0, 4.0, 0.6))
    ring = g.mul(g.smooth(0.6, 0.62, g.noise(co, 18.0, 4.0, 0.6)), g.smooth(0.66, 0.64, g.noise(co, 18.0, 4.0, 0.6)))
    col = g.mix(g.mul(stain, 0.35), col, srgb(150, 110, 60))
    col = g.mix(g.mul(ring, 0.6), col, srgb(110, 76, 40))
    sep = g.node("ShaderNodeSeparateXYZ")
    g.link(co, sep.inputs[0])
    top = g.smooth(0.2, 0.235, sep.outputs["Z"])                              # heat-browned near the top
    col = g.mix(g.mul(top, 0.45), col, srgb(130, 96, 56))
    b = bb.principled(g, col, 0.88, normal=bb.nmap(g, n, 0.7) if n is not None else None, spec=0.25)
    tr = g.node("ShaderNodeBsdfTranslucent")
    g._sock(tr.inputs["Color"], g.hsv(col, 0.5, 1.1, 1.0))
    bb.out(g, bb.mix_shader(g, 0.5, b, tr))
    return mat


# ============================================================== houseplant
def make_plant(name, M, loc, seed=0):
    """A struggling plant: chipped terracotta pot, wire stems, cut-paper leaves drooping, two
    browned, one fallen."""
    rr = random.Random(seed)
    E = bb.empty(name, loc, (0, 0, rr.uniform(0, 6)))
    prof = [(0, 0), (0.022, 0), (0.024, 0.004), (0.03, 0.045), (0.034, 0.047), (0.034, 0.054), (0.03, 0.055),
            (0.028, 0.05), (0.021, 0.008), (0, 0.008)]
    pot = bb.obj(name + "_pot", bb.lathe_mesh("pot", prof, 64, lambda p: p * (1 + 0.03 * bb.fbm(p, 60.0, 2, seed))),
                 M["terracotta"], parent=E)
    bb.subsurf(pot, 1, 1)
    soil = bb.lathe_mesh("soil", [(0, 0.046), (0.028, 0.045), (0, 0.0465)], 32,
                         lambda p: p + Vector((0, 0, 0.002 * bb.fbm(p, 200.0, 2, seed))))
    bb.obj(name + "_soil", soil, M["soil"], parent=E)
    for s in range(5):
        a = s / 5 * 2 * math.pi + rr.uniform(-0.3, 0.3)
        lean = rr.uniform(0.35, 0.9)
        pts = []
        L = rr.uniform(0.06, 0.1)
        for k in range(10):
            t = k / 9
            droop = lean * t * t * 1.4
            pts.append((math.cos(a) * L * t * lean, math.sin(a) * L * t * lean, 0.046 + L * t * (1 - droop * 0.55)))
        bb.obj(name + "_stem", bb.tube_mesh("stem", pts, 0.0011, 6), M["stem"], parent=E)
        for li in range(rr.choice((1, 2, 2))):
            t = rr.uniform(0.55, 1.0)
            p = Vector(pts[int(t * 9)])
            lm = leaf_mesh(rr)
            mk = "leaf_brown" if rr.random() < 0.3 else "leaf"
            lo = bb.obj(name + "_leaf", lm, M[mk], loc=p, rot=(rr.uniform(-1.3, -0.3), rr.uniform(-0.4, 0.4), a + rr.uniform(-0.6, 0.6)),
                        parent=E)
            bb.solidify(lo, 0.0003, 0.0)
    return E


def leaf_mesh(rr):
    bm = bmesh.new()
    n = 10
    L, W = rr.uniform(0.02, 0.03), rr.uniform(0.008, 0.012)
    left, right = [], []
    for i in range(n + 1):
        t = i / n
        w = W * math.sin(math.pi * t) ** 0.8 * (1 + 0.1 * math.sin(t * 17))       # scissor-cut edge
        curl = -0.004 * t * t
        left.append(bm.verts.new((-w / 2, L * t, curl - 0.0015 * (w / W))))
        right.append(bm.verts.new((w / 2, L * t, curl - 0.0015 * (w / W))))
    mid = [bm.verts.new((0, L * i / n, -0.004 * (i / n) ** 2 + 0.0008)) for i in range(n + 1)]
    for i in range(n):
        for a_, b_ in ((left, mid), (mid, right)):
            try:
                bm.faces.new((a_[i], b_[i], b_[i + 1], a_[i + 1]))
            except ValueError:
                pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    me = bpy.data.meshes.new("leaf")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return me


# ============================================================== photographs
def make_photo(name, M, img_key, loc, rot, w=0.05, h=0.065, curl=0.004, parent=None):
    bm = bmesh.new()
    bm.loops.layers.uv.new()
    bmesh.ops.create_grid(bm, x_segments=16, y_segments=20, size=0.5, calc_uvs=True)
    for v in bm.verts:
        x, y = v.co.x * w, v.co.y * h
        v.co = Vector((x, y, curl * (2 * v.co.x) ** 2 + 0.0004 * bb.fbm((x, y, 0), 80.0, 2, 3.0)))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bb.obj(name, me, M[img_key], loc=loc, rot=rot, parent=parent)
    bb.solidify(o, 0.0003, 1.0)
    return o
