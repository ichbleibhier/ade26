"""Hero-asset test bench for V3: iron fragments, knitted throw, books, jar, shade, plant, each
rendered sharp and evenly lit so the technique, not the mood, is judged.

  python tools/blender/safe_render.py --script test_bench_v3_assets.py --timeout-min 20 -- [--views a,b] [--res-pct N]
views: iron, knit, books, jar, shade, plant, all
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_bench as bb  # noqa: E402
import bench_v3_assets as va  # noqa: E402
from clay_materials import srgb  # noqa: E402


def args():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    o = {"views": "all", "res_pct": 60, "samples": 96, "out": "set/benchmark/v3_tests"}
    for i, k in enumerate(a):
        if k == "--views":
            o["views"] = a[i + 1]
        if k == "--res-pct":
            o["res_pct"] = int(a[i + 1])
        if k == "--samples":
            o["samples"] = int(a[i + 1])
        if k == "--out":
            o["out"] = a[i + 1]
    return o


def materials():
    M = bb.materials()
    M["iron3"] = va.m_cast_iron("v3_cast_iron")
    M["knit"] = va.m_knit("v3_knit")
    for k in range(8):
        M["bookcover_%d" % k] = va.m_book_cover("v3_book_%d" % k, k)
    M["glass3"] = va.m_glass3("v3_glass")
    M["bubble"] = va.m_bubble("v3_bubble")
    M["jar_label"] = bb.m_paper_img("v3_jar_label", os.path.join(va.TEX3, "jar_label.png"), 0.3)
    M["tin"] = bb.m_painted_iron("v3_tin", paint=(70, 64, 50))
    M["shade3"] = va.m_shade3("v3_shade")
    M["terracotta"] = bb.m_glaze_clay("v3_terracotta", glaze=(150, 90, 60), clay=(150, 86, 58), glaze_top=1.0, rough=0.8)
    M["soil"] = bb.m_simple("v3_soil", (34, 26, 20), 0.95)
    M["stem"] = bb.m_simple("v3_stem", (70, 72, 40), 0.7)
    M["leaf"] = bb.m_cloth("v3_leaf", (78, 92, 44), tile=0.02, sheen=0.05, translucent=0.25)
    M["leaf_brown"] = bb.m_cloth("v3_leaf_brown", (120, 88, 44), tile=0.02, sheen=0.05, translucent=0.2)
    return M


def ground(M):
    me = bb.box_mesh("ground", 1.2, 1.2, 0.02, 1, 1, 1)
    o = bb.obj("Ground", me, M["table"], loc=(0, 0, -0.01), smooth=False)
    o.modifiers.new("collision", "COLLISION")


def throw(M, collider):
    """Settle a coarse throw over a box (a stand-in mattress), then model the stitches."""
    W, Hh = 0.5, 0.42
    bm = bmesh.new()
    bm.loops.layers.uv.new()
    bmesh.ops.create_grid(bm, x_segments=60, y_segments=50, size=0.5, calc_uvs=True)
    for v in bm.verts:
        v.co = Vector((v.co.x * W, v.co.y * Hh, 0.03 * bb.fbm(v.co, 5.0, 3, 9.0)))
    me = bpy.data.meshes.new("throw")
    bm.to_mesh(me)
    bm.free()
    va.knit_uv_scale(me, W, Hh)
    o = bb.obj("Throw", me, M["knit"], loc=(0.05, 0.0, 0.2), rot=(0, 0, math.radians(15)))
    cm = collider.modifiers.new("collision", "COLLISION")
    cl = o.modifiers.new("cloth", "CLOTH")
    cs = cl.settings
    cs.quality, cs.mass = 8, 0.5
    cs.tension_stiffness = cs.compression_stiffness = 25
    cs.bending_stiffness = 0.8
    cs.air_damping = 2.0
    cl.collision_settings.distance_min = 0.004
    cl.collision_settings.use_self_collision = True
    cl.collision_settings.self_distance_min = 0.003
    collider.collision.thickness_outer = 0.003
    collider.collision.cloth_friction = 60
    cl.point_cache.frame_end = 60
    sc = bpy.context.scene
    for f in range(1, 61):
        sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    newme = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    o.modifiers.remove(cl)
    old = o.data
    o.data = newme
    bpy.data.meshes.remove(old)
    o.data.materials.clear()
    o.data.materials.append(M["knit"])
    for p in o.data.polygons:
        p.use_smooth = True
    sc.frame_set(1)
    collider.modifiers.remove(cm)
    bb.solidify(o, 0.004, -1.0)
    va.displace_knit(o)
    # fringe along the short edge (x = -W/2 row of the grid): vertex index layout of create_grid
    nx = 61
    side = [(j * nx, j * nx + 1) for j in range(0, 51, 3)]
    va.add_fringe(o, M["knit"], side, length=0.028)
    return o


def build(M):
    ground(M)
    # iron fragments: a loose group
    for i in range(7):
        va.make_iron_fragment(f"Iron_{i}", 100 + i, 0.022 + 0.012 * ((i * 37) % 7) / 7, M["iron3"],
                              loc=(-0.35 + (i % 4) * 0.035, -0.3 + (i // 4) * 0.04, 0.008), rot=(i * 0.7, i * 1.3, i * 2.1))
    # throw over a mattress stand-in
    box = bb.obj("Mattress", bb.box_mesh("m", 0.3, 0.3, 0.12, 10, 10, 4), M["ticking"], loc=(0.25, 0.15, 0.06))
    bb.bevel(box, 0.02, 3)
    throw(M, box)
    # books
    for i, k in enumerate((0, 3, 4, 1)):
        va.make_book(f"Book_{i}", k, (0.13 + 0.01 * i, 0.09 + 0.004 * i, 0.018 + 0.003 * (i % 2)), M,
                     (-0.1 + 0.002 * i, -0.25, 0.012 + i * 0.022), (0, 0, math.radians(8 * (-1) ** i)), seed=i)
    va.make_book("Book_open", 5, (0.14, 0.1, 0.02), M, (-0.32, -0.12, 0.012), (0, 0, math.radians(-20)), open_gap=0.003)
    # jar with fragments
    jar = va.make_jar("Jar", M, (0.12, -0.22, 0.0), seed=3, label=True, lid=True)
    for i in range(9):
        a = i * 2.4
        va.make_iron_fragment(f"Jar_iron_{i}", 200 + i, 0.022, M["iron3"], loc=(0.012 * math.cos(a), 0.012 * math.sin(a),
                              0.022 + (i // 4) * 0.014), rot=(i, i * 2, i * 3), parent=jar)
    # shade on a stand
    E = bb.empty("Lamp", (-0.25, 0.15, 0.0))
    va.make_shade("Shade", M, E, seed=4)
    # plant
    va.make_plant("Plant", M, (-0.05, 0.12, 0.0), seed=7)


VIEWS = {
    "iron": ((-0.24, -0.42, 0.12), (-0.3, -0.27, 0.01), 100, (-0.29, -0.29, 0.012)),
    "knit": ((0.05, -0.2, 0.3), (0.2, 0.1, 0.12), 70, (0.16, 0.04, 0.13)),
    "books": ((-0.02, -0.45, 0.12), (-0.15, -0.22, 0.05), 85, (-0.12, -0.26, 0.05)),
    "jar": ((0.14, -0.48, 0.1), (0.12, -0.22, 0.05), 100, (0.12, -0.26, 0.05)),
    "shade": ((-0.15, -0.1, 0.3), (-0.25, 0.15, 0.19), 85, (-0.24, 0.1, 0.19)),
    "plant": ((0.03, -0.12, 0.15), (-0.05, 0.12, 0.07), 85, (-0.05, 0.1, 0.07)),
}


def main():
    a = args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    for n in ("BENCH", "LIGHTS", "CAMERAS"):
        bb.COLL[n] = bpy.data.collections.new(n)
        sc.collection.children.link(bb.COLL[n])
    sc.frame_start, sc.frame_end = 1, 60
    M = materials()
    build(M)
    w = bpy.data.worlds.new("W")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.35, 0.36, 0.38, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.5
    sc.world = w
    for nm, loc, e, size in (("Key", (0.6, -0.8, 0.9), 60.0, 0.6), ("Fill", (-0.8, -0.6, 0.5), 15.0, 1.0)):
        ld = bpy.data.lights.new(nm, "AREA")
        ld.energy, ld.size = e, size
        lo = bpy.data.objects.new(nm, ld)
        lo.location = loc
        lo.rotation_euler = (Vector((0, 0, 0.05)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        bb.COLL["LIGHTS"].objects.link(lo)
    lt = bpy.data.lights.new("bulb", "POINT")
    lt.energy = 3.0
    lo = bpy.data.objects.new("bulb", lt)
    lo.location = (-0.25, 0.15, 0.18)
    bb.COLL["LIGHTS"].objects.link(lo)
    bb.render_setup(a["samples"], a["res_pct"], "neutral")
    names = list(VIEWS) if a["views"] == "all" else a["views"].split(",")
    od = os.path.join(bb.ROOT, "renders", a["out"])
    os.makedirs(od, exist_ok=True)
    for n in names:
        loc, tgt, lens, focus = VIEWS[n]
        cd = bpy.data.cameras.new(n)
        cd.lens, cd.clip_start = lens, 0.005
        cd.dof.use_dof, cd.dof.aperture_fstop = True, 8.0
        cd.dof.focus_distance = (Vector(focus) - Vector(loc)).length
        co = bpy.data.objects.new("Cam_" + n, cd)
        co.location = loc
        co.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        bb.COLL["CAMERAS"].objects.link(co)
        sc.camera = co
        sc.render.resolution_x, sc.render.resolution_y = 1600, 1200
        sc.render.filepath = os.path.join(od, n + ".png")
        bpy.ops.render.render(write_still=True)
        print("rendered", n, flush=True)


main()
