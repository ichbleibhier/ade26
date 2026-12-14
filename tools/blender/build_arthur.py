"""Assemble Arthur (v2) in Blender from the sculpted PLY parts, light him, render sheets.

Run from the repo root:
  blender -b --factory-startup -P tools/blender/build_arthur.py -- [options]

Options:
  --render VIEWS     comma list of view names (see VIEWS below) or a group:
                     turnaround | face | material | all
  --light L          technical (neutral grey card, default) | cinematic (dark, motivated)
  --expr NAME        use replacement face meshes from assets/meshes/arthur/expr_NAME
  --samples N        Cycles samples (default 192)
  --res-pct P        resolution percentage (default 100)
  --no-disp          bump only, no true displacement (fast previews)
  --adaptive         add Cycles adaptive subdivision on top of true displacement.
                     OFF by default: on 2026-12-13 a 180 mm macro with 5 levels at 1 px
                     dicing hard-froze the render PC (RTX 3060 12 GB, also drives the
                     display). Only use it on full-figure views, with --max-subdiv <= 2,
                     and watch nvidia-smi; see docs/HANDOFF.md "Render safety".
  --max-subdiv N     adaptive subdivision level cap (default 2)
  --dice PX          adaptive dicing rate in pixels (default 2.0; lower = finer = more memory)
  --out DIR          render folder under renders/ (default arthur/v2)
  --rig              build the armature, skin every part, run the rig self-test
  --faces            also load every sculpted expression face (head + hair) for the
                     replacement-face swap (head bone property "face"); implies --rig
  --pose NAME        pose for the cinematic tests (see poses.py); implies --rig
  --pose-check N,..  pose without props/camera/render and print deformation numbers; implies --rig
  --save             save assets/blender/arthur_character.blend (packed, editable)
  --light refmatch   (validation) approximate the reference sheet's lighting: dark warm backdrop
  --clay             (validation) one neutral matte clay material everywhere, no displacement
  --alpha            (validation) transparent film, backdrop invisible to the camera
  --idmask           (validation) flat emission colour per part, for exact garment masks
  --landmarks        (validation) write <view>_lm.json with projected 3D landmarks per view
  views "match_*"    (validation) cameras fitted to the reference crops; group "match"
"""
import json
import math
import os
import sys

import bpy
import bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import clay_materials as CM  # noqa: E402
import rig_arthur as RIG  # noqa: E402
import validation_extras as VE  # noqa: E402  (validation lane: clay/idmask/refmatch light/matched cameras)

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
MESH_DIR = os.path.join(ROOT, "assets", "meshes", "arthur")
BLEND_OUT = os.path.join(ROOT, "assets", "blender", "arthur_character.blend")
HEAD_OFFSET = (0.0, -0.048, -0.012)   # keep in sync with tools/sculpt/arthur_sculpt.py

EXPR_NAME = ["neutral"]
PARTS = (("head", "skin"), ("hair", "hair"), ("body_skin", "skin"), ("sweater", "sweater"),
         ("shorts", "shorts"), ("socks", "socks"), ("boots", "boots"))


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    a = {"render": "", "light": "technical", "expr": "neutral", "samples": 192, "res_pct": 100,
         "disp": True, "adaptive": False, "dice": 2.0, "max_subdiv": 2, "out": "arthur/v2", "save": False,
         "rig": False, "faces": False, "pose": "", "pose-check": "",
         "clay": False, "alpha": False, "idmask": False, "landmarks": False}
    i = 0
    while i < len(argv):
        k = argv[i]
        if k in ("--render", "--light", "--expr", "--out", "--pose", "--pose-check"):
            a[k[2:]] = argv[i + 1]; i += 1
        elif k == "--samples":
            a["samples"] = int(argv[i + 1]); i += 1
        elif k == "--res-pct":
            a["res_pct"] = int(argv[i + 1]); i += 1
        elif k == "--no-disp":
            a["disp"] = False
        elif k == "--adaptive":
            a["adaptive"] = True
        elif k == "--max-subdiv":
            a["max_subdiv"] = int(argv[i + 1]); i += 1
        elif k == "--dice":
            a["dice"] = float(argv[i + 1]); i += 1
        elif k == "--save":
            a["save"] = True
        elif k == "--rig":
            a["rig"] = True
        elif k == "--faces":
            a["faces"] = a["rig"] = True
        elif k in ("--clay", "--alpha", "--idmask", "--landmarks"):
            a[k[2:]] = True
        i += 1
    return a


# ---------------------------------------------------------------- helpers
def link_obj(obj, coll):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    coll.objects.link(obj)


def smooth_all(me):
    for p in me.polygons:
        p.use_smooth = True


ADAPTIVE = [False]


def add_adaptive(obj, enabled):
    """True displacement runs on the dense sculpted vertices (~0.3 mm real spacing);
    Cycles adaptive subdivision dices them further where the camera is close, so dents,
    prints and knit change the silhouette. Opt-in (--adaptive): it ran out of memory on
    the 8 GB laptop and froze the 12 GB desktop on a macro view at 5 levels / 1 px."""
    if not (enabled and ADAPTIVE[0]):
        return
    m = obj.modifiers.new("clay_displacement", "SUBSURF")
    m.levels = 0
    m.render_levels = 2
    m.use_adaptive_subdivision = True
    m.adaptive_space = "PIXEL"
    m.adaptive_pixel_size = 2.0


def import_part(path, name, mat, coll, root, disp):
    bpy.ops.wm.ply_import(filepath=path, import_colors="LINEAR")
    obj = bpy.context.selected_objects[0]
    obj.name = obj.data.name = f"Arthur_{name}"
    me = obj.data
    if me.color_attributes:
        me.color_attributes[0].name = "mask"
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    smooth_all(me)
    me.materials.append(mat)
    link_obj(obj, coll)
    obj.parent = root
    add_adaptive(obj, disp)
    return obj


def mesh_obj(name, verts, faces, mat, coll, root):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    smooth_all(me)
    me.materials.append(mat)
    obj = bpy.data.objects.new(name, me)
    coll.objects.link(obj)
    obj.parent = root
    return obj


def bvh_of(objs):
    bm = bmesh.new()
    for o in objs:
        tmp = o.data.copy()
        tmp.transform(o.matrix_world)
        bm.from_mesh(tmp)
        bpy.data.meshes.remove(tmp)
    t = BVHTree.FromBMesh(bm)
    bm.free()
    return t


# ---------------------------------------------------------------- eyes
def add_eyes(L, mat, coll, root):
    r = L["eye_radius"]
    gx, _, gz = L["gaze"]
    d = Vector((gx * 0.3, -1.0, gz - 0.9)).normalized()
    out = []
    for side, c in L["eyes"].items():
        bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=r, location=c)
        e = bpy.context.active_object
        e.name = f"Arthur_eye_{side}"
        smooth_all(e.data)
        e.data.materials.append(mat)
        e.rotation_mode = "QUATERNION"
        e.rotation_quaternion = (-d).to_track_quat("Y", "Z")
        link_obj(e, coll)
        e.parent = root
        out.append(e)
    return out


# ---------------------------------------------------------------- suspenders
def add_suspenders(L, bvh, mats, coll, root, disp):
    rng_w = [1.0, 0.97, 1.03, 0.99, 1.04, 0.96, 1.02]
    pieces = []
    for side, path in L["straps"].items():
        pts, nrms = [], []
        for q in path:
            loc, nrm, _, _ = bvh.find_nearest(Vector(q))
            pts.append(loc + nrm * 0.0078)   # iter2: clear the knit displacement (iter1 sank)
            nrms.append(nrm)
        verts, faces = [], []
        half = 0.022                         # iter2: wide straps like the reference
        for i, (p, n) in enumerate(zip(pts, nrms)):
            t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            sv = n.cross(t).normalized()
            w = half * rng_w[i % len(rng_w)]
            # 3 verts across: slightly domed strap with uneven, hand-cut edges
            verts += [p + sv * w - n * 0.0008, p + n * 0.0006, p - sv * w * 1.01 - n * 0.0008]
            if i:
                a = 3 * (i - 1)
                faces += [(a, a + 1, a + 4, a + 3), (a + 1, a + 2, a + 5, a + 4)]
        o = mesh_obj(f"Arthur_suspender_{side}", verts, faces, mats["suspender"], coll, root)
        sol = o.modifiers.new("thickness", "SOLIDIFY")
        sol.thickness = 0.0065
        sol.offset = -0.2
        sub = o.modifiers.new("round", "SUBSURF")
        sub.levels = 1
        sub.render_levels = 2
        add_adaptive(o, disp)
        pieces.append(o)

        def frame_at(i):
            t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            n = nrms[i]
            sv = n.cross(t).normalized()
            M = Matrix((sv, t, n)).transposed().to_4x4()
            M.translation = pts[i]
            return M
        # adjuster buckle on the chest, leather tab + button at the waist, buttons at the back
        ib = min(range(len(pts) // 2), key=lambda i: abs(pts[i].z - 0.632))
        bpy.ops.mesh.primitive_torus_add(major_segments=4, minor_segments=8, major_radius=0.019,
                                         minor_radius=0.0026)
        b = bpy.context.active_object
        b.name = f"Arthur_buckle_{side}"
        b.matrix_world = frame_at(ib) @ Matrix.Translation((0, 0, 0.004)) @ \
            Matrix.Rotation(math.radians(45), 4, "Z") @ Matrix.Diagonal((1.0, 0.82, 1.0, 1.0)).to_4x4()
        b.data.materials.append(mats["brass"])
        bev = b.modifiers.new("soft", "SUBSURF")
        bev.levels = bev.render_levels = 1
        pieces.append(b)
        for idx, kind in ((1, "tab"), (len(pts) - 2, "button")):
            M = frame_at(idx)
            if kind == "tab":
                bpy.ops.mesh.primitive_cube_add(size=1)
                tab = bpy.context.active_object
                tab.name = f"Arthur_strap_tab_{side}"
                tab.matrix_world = M @ Matrix.Translation((0, 0.012, 0.0045)) @ \
                    Matrix.Diagonal((0.03, 0.042, 0.005, 1.0)).to_4x4()
                bv = tab.modifiers.new("bevel", "BEVEL")
                bv.width = 0.003
                bv.segments = 3
                tab.data.materials.append(mats["suspender"])
                pieces.append(tab)
                M = M @ Matrix.Translation((0, 0.004, 0.0075))
            bpy.ops.mesh.primitive_cylinder_add(radius=0.0085, depth=0.0045, vertices=32)
            bt = bpy.context.active_object
            bt.name = f"Arthur_strap_button_{side}_{kind}"
            bt.matrix_world = M @ Matrix.Translation((0, 0, 0.003))
            bv = bt.modifiers.new("bevel", "BEVEL")
            bv.width = 0.0016
            bv.segments = 3
            bt.data.materials.append(mats["brass"] if kind == "tab" else mats["button"])
            pieces.append(bt)
    for o in pieces:
        if o.parent is None:
            link_obj(o, coll)
            o.parent = root
        if o.type == "MESH":
            smooth_all(o.data)
    # waistband buttons on the shorts (front, for the other strap ends)
    return pieces


# ---------------------------------------------------------------- set, lights, cameras
def add_sweep(mat, coll):
    prof = [(-6.0, 0.0)] + [(1.0 + math.sin(i / 24 * math.pi / 2) * 1.0,
                              1.0 - math.cos(i / 24 * math.pi / 2) * 1.0) for i in range(25)] + [(2.0, 5.0)]
    verts = [(x, y, z) for x in (-6.0, 6.0) for (y, z) in prof]
    n = len(prof)
    faces = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]
    me = bpy.data.meshes.new("sweep")
    me.from_pydata(verts, [], faces)
    smooth_all(me)
    me.materials.append(mat)
    o = bpy.data.objects.new("Backdrop_sweep", me)
    coll.objects.link(o)
    return o


def area(name, loc, target, power, color, size, coll, shape="RECTANGLE", spread=180):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy, ld.color, ld.shape, ld.size = power, color, shape, size
    if shape == "RECTANGLE":
        ld.size_y = size * 0.75
    ld.spread = math.radians(spread)
    o = bpy.data.objects.new(name, ld)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler()
    coll.objects.link(o)
    return o


def world(color, strength=1.0):
    w = bpy.data.worlds.new("World")
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = color
    bg.inputs["Strength"].default_value = strength
    bpy.context.scene.world = w


def light_technical(coll, mats):
    """Neutral evaluation light: soft key, broad fill, top, gentle back. No coloured rims."""
    add_sweep(mats["backdrop_grey"], coll)
    area("Tech_key", (-1.3, -1.9, 1.9), (0, 0, 0.55), 200, (1.0, 0.97, 0.93), 1.4, coll)
    area("Tech_fill", (1.9, -1.5, 0.9), (0, 0, 0.5), 70, (0.96, 0.98, 1.0), 2.2, coll)
    area("Tech_top", (0.0, 0.2, 2.7), (0, 0, 0.6), 60, (1.0, 1.0, 1.0), 1.6, coll)
    area("Tech_back", (0.3, 2.2, 1.3), (0, 0, 0.6), 45, (1.0, 1.0, 1.0), 2.0, coll)
    world((0.05, 0.05, 0.05, 1.0))


def light_cinematic(coll, mats):
    """Low-key apartment mood: a small warm practical, cool desaturated window light,
    a weak warm bounce. Shadows stay deep but readable."""
    add_sweep(mats["backdrop_dark"], coll)
    lamp = bpy.data.lights.new("Practical_lamp", "POINT")
    lamp.energy, lamp.color, lamp.shadow_soft_size = 18.0, (1.0, 0.66, 0.38), 0.06
    lo = bpy.data.objects.new("Practical_lamp", lamp)
    lo.location = (-0.75, -0.55, 1.05)
    coll.objects.link(lo)
    area("Window_cool", (1.1, 0.6, 1.3), (0, 0, 0.6), 55, (0.62, 0.72, 0.9), 1.0, coll)
    area("Bounce_warm", (0.4, -2.0, 0.35), (0, 0, 0.5), 9, (1.0, 0.82, 0.66), 2.5, coll)
    area("Ceiling_spill", (-0.2, -0.4, 2.4), (0, 0, 0.5), 12, (1.0, 0.8, 0.6), 1.2, coll)
    world((0.004, 0.0042, 0.005, 1.0))


def camera(name, loc, target, lens, coll, fstop=None, focus=None):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.sensor_width = 36
    cd.clip_start = 0.01
    o = bpy.data.objects.new(name, cd)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler()
    if fstop:
        cd.dof.use_dof = True
        cd.dof.aperture_fstop = fstop
        cd.dof.focus_distance = (Vector(focus or target) - Vector(loc)).length
        cd.dof.aperture_blades = 7
    coll.objects.link(o)
    return o


# Blender f-stop = real f-stop / 4 (scene is 4x the real puppet), see docs/LOOKDEV.md
TURN = dict(loc=(0, -2.65, 0.52), target=(0, 0, 0.52), lens=85, res=(1100, 1800), fstop=2.8,
            focus=(0, -0.05, 0.55))
VIEWS = {
    # name: dict(rot=root z-rotation deg, loc, target, lens, res, fstop, focus)
    "turn_front": dict(TURN, rot=0),
    "turn_threeq": dict(TURN, rot=35),
    "turn_side": dict(TURN, rot=90),
    "turn_backq": dict(TURN, rot=215),
    "turn_back": dict(TURN, rot=180),
    "face_front": dict(rot=0, loc=(0, -1.25, 0.86), target=(0, -0.05, 0.84), lens=100, res=(1400, 1400),
                       fstop=1.6, focus=(0, -0.14, 0.86)),
    "face_threeq": dict(rot=32, loc=(0, -1.25, 0.86), target=(0, -0.05, 0.84), lens=100, res=(1400, 1400),
                        fstop=1.6, focus=(0.04, -0.13, 0.86)),
    "face_side": dict(rot=90, loc=(0, -1.25, 0.86), target=(0, -0.02, 0.84), lens=100, res=(1400, 1400),
                      fstop=1.6, focus=(0.0, -0.05, 0.86)),
    "expr": dict(rot=14, loc=(0, -1.25, 0.86), target=(0, -0.05, 0.84), lens=110, res=(1200, 1200),
                 fstop=1.8, focus=(0.0, -0.14, 0.86)),
    "eye": dict(rot=18, loc=(-0.05, -0.55, 0.9), target=(-0.035, -0.11, 0.866), lens=135, res=(1400, 1000),
                fstop=1.4, focus=(-0.044, -0.132, 0.866)),
    "nose": dict(rot=-30, loc=(-0.05, -0.6, 0.84), target=(0.0, -0.15, 0.818), lens=135, res=(1400, 1000),
                 fstop=1.4, focus=(0.0, -0.17, 0.82)),
    "mouth": dict(rot=12, loc=(0.0, -0.6, 0.77), target=(0.0, -0.12, 0.775), lens=135, res=(1400, 1000),
                  fstop=1.4, focus=(0.0, -0.12, 0.775)),
    "ear": dict(rot=60, loc=(-0.05, -0.62, 0.84), target=(-0.15, -0.02, 0.82), lens=135, res=(1400, 1000),
                fstop=1.4, focus=(-0.15, -0.03, 0.82)),
    "hair": dict(rot=25, loc=(0.0, -0.95, 1.15), target=(0.0, -0.02, 0.95), lens=100, res=(1400, 1000),
                 fstop=1.6, focus=(0.0, -0.06, 0.95)),
    "mat_skin": dict(rot=-20, loc=(-0.1, -0.5, 0.82), target=(-0.07, -0.1, 0.79), lens=180, res=(1000, 1000),
                     fstop=1.4, focus=(-0.075, -0.115, 0.79)),
    "mat_prints": dict(rot=-60, loc=(-0.2, -0.55, 0.86), target=(-0.1, -0.06, 0.86), lens=180, res=(1000, 1000),
                       fstop=1.4, focus=(-0.1, -0.08, 0.86)),
    "mat_hands": dict(rot=-25, loc=(-0.55, -1.15, 0.38), target=(-0.26, -0.08, 0.3), lens=100, res=(1200, 1200),
                      fstop=1.4, focus=(-0.27, -0.12, 0.3)),
    "mat_sweater": dict(rot=10, loc=(0.05, -0.75, 0.66), target=(0.02, -0.12, 0.64), lens=135, res=(1000, 1000),
                        fstop=1.4, focus=(0.02, -0.14, 0.64)),
    "mat_suspender": dict(rot=10, loc=(-0.2, -0.7, 0.66), target=(-0.1, -0.13, 0.63), lens=180, res=(1000, 1000),
                          fstop=1.4, focus=(-0.1, -0.135, 0.63)),
    "mat_shorts": dict(rot=15, loc=(0.05, -0.8, 0.42), target=(0.02, -0.14, 0.42), lens=135, res=(1000, 1000),
                       fstop=1.4, focus=(0.02, -0.16, 0.42)),
    "mat_socks": dict(rot=20, loc=(-0.1, -0.7, 0.24), target=(-0.08, -0.03, 0.19), lens=180, res=(1000, 1000),
                      fstop=1.4, focus=(-0.1, -0.04, 0.19)),
    "mat_boots": dict(rot=-30, loc=(-0.35, -0.95, 0.3), target=(-0.08, -0.04, 0.08), lens=120, res=(1200, 1000),
                      fstop=1.6, focus=(-0.1, -0.1, 0.08)),
}
def _match(rot, w, bbox, lens=85, hc=0.55):
    """Camera fitted to a reference crop (renders/arthur/refcrops/ref_*.png, 294 px tall): the
    render uses the crop's aspect ratio and the figure's projected bounding box is placed where
    the reference figure mask's bounding box sits in the crop (tools/review/ref_masks.py)."""
    y0, y1, cx = bbox
    return dict(rot=rot, lens=lens, hc=hc, res=(w * 5, 294 * 5),
                fit=dict(top=y0 / 294.0, bottom=y1 / 294.0, uc=cx / float(w)))


VIEWS.update({
    "match_front": _match(0, 200, (7, 293, 101.0)),
    "match_threeq": _match(35, 168, (4, 293, 79.5)),
    "match_side": _match(90, 125, (5, 293, 62.5)),
    "match_back": _match(180, 187, (7, 289, 92.5)),
    "match_backq": _match(215, 133, (8, 293, 59.0)),
    # head close-up fitted to the landmark points in docs/reference/ref_landmarks.json
    "match_closeup": dict(rot=20, lens=85, hc=0.80, res=(750, 1525), fit_pts="closeup"),
})
GROUPS = {
    "turnaround": ["turn_front", "turn_threeq", "turn_side", "turn_backq", "turn_back"],
    "face": ["face_front", "face_threeq", "face_side", "eye", "nose", "mouth", "ear", "hair"],
    "material": ["mat_skin", "mat_prints", "mat_hands", "mat_sweater", "mat_suspender",
                 "mat_shorts", "mat_socks", "mat_boots"],
}
GROUPS["all"] = GROUPS["turnaround"] + GROUPS["face"] + GROUPS["material"]
GROUPS["match"] = ["match_front", "match_threeq", "match_side", "match_back", "match_backq", "match_closeup"]

OPTS = {}   # validation flags for render_view (set in main)


def setup_render(samples, res_pct, dice=2.0, max_subdiv=2):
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
    sc.cycles.samples = samples
    # the sculpted meshes are already ~0.3 mm (real) per edge, so true displacement works
    # without adaptive subdivision. If --adaptive is used, keep the level cap low: each
    # level multiplies triangles by 4 and the dicing happens in system RAM first.
    sc.cycles.max_subdivisions = max_subdiv
    sc.cycles.dicing_rate = dice
    sc.cycles.offscreen_dicing_scale = 8.0
    sc.cycles.adaptive_threshold = 0.01
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 8
    sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False
    sc.render.resolution_percentage = res_pct
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_depth = "8"
    sc.view_settings.view_transform = "AgX"
    sc.render.fps = 24


def render_view(name, root, cam_coll, out_dir, light):
    v = dict(VIEWS[name])
    if name in GROUPS["face"] or name in ("mat_skin", "mat_prints", "expr"):
        # head detail cameras follow the head-forward offset used by the sculpt
        off = Vector(HEAD_OFFSET)
        for k in ("loc", "target", "focus"):
            v[k] = tuple(Vector(v[k]) + off)
    root.rotation_euler = (0, 0, math.radians(v["rot"]))
    bpy.context.view_layer.update()
    sc = bpy.context.scene
    if "fit" in v or "fit_pts" in v:
        cam = camera(f"Cam_{name}", (0, -2.5, v["hc"]), (0, 0, v["hc"]), v["lens"], cam_coll)
        if "fit" in v:
            f = v["fit"]
            VE.fit_camera(cam.data, cam, VE.arthur_meshes(), v["res"], v["lens"], v["hc"],
                          f["top"], f["bottom"], f["uc"])
        else:
            ref = json.load(open(os.path.join(ROOT, "docs", "reference", "ref_landmarks.json")))[v["fit_pts"]]
            W, H = ref["size"]
            names = [n for n in ("eye_R", "eye_L", "nose_tip", "ear_R_top", "ear_L_top")
                     if n in VE.LM3D and n in ref["points"]]
            pts = [root.matrix_world @ VE.LM3D[n] for n in names]
            VE.fit_camera_pts(cam.data, cam, pts, [(ref["points"][n][0] / W, ref["points"][n][1] / H)
                                                   for n in names], v["res"], v["lens"], v["hc"])
    else:
        cam = camera(f"Cam_{name}", v["loc"], v["target"], v["lens"], cam_coll, v.get("fstop"), v.get("focus"))
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = v["res"]
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Base Contrast" if light == "technical" else "AgX - Medium High Contrast"
    sc.view_settings.exposure = -0.8 if light == "technical" else 0.0
    os.makedirs(out_dir, exist_ok=True)
    fname = f"expr_{EXPR_NAME[0]}" if name == "expr" else name
    sc.render.filepath = os.path.join(out_dir, f"{fname}.png")
    if OPTS.get("idmask"):
        sc.view_settings.view_transform = "Standard"
        sc.view_settings.look = "None"
        sc.view_settings.exposure = 0.0
    bpy.ops.render.render(write_still=True)
    print("rendered", sc.render.filepath, flush=True)
    if OPTS.get("landmarks"):
        VE.dump_landmarks(sc, cam, root, os.path.join(out_dir, f"{fname}_lm.json"), v["res"])


# ---------------------------------------------------------------- build
def build(expr="neutral", light="technical", disp=True, rig=False, faces=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    expr_dir = MESH_DIR if expr == "neutral" else os.path.join(MESH_DIR, f"expr_{expr}")
    with open(os.path.join(expr_dir, "landmarks.json")) as fh:
        L = json.load(fh)
    mats = CM.build_all()
    if not disp:
        for m in mats.values():
            m.displacement_method = "BUMP"
    sc = bpy.context.scene
    ch = bpy.data.collections.new("Arthur")
    setc = bpy.data.collections.new("Set_" + light)
    camc = bpy.data.collections.new("Cameras")
    for c in (ch, setc, camc):
        sc.collection.children.link(c)
    root = bpy.data.objects.new("Arthur_root", None)
    root.empty_display_type = "ARROWS"
    root.empty_display_size = 0.3
    ch.objects.link(root)
    objs = {}
    for name, mat in PARTS:
        d = expr_dir if name in ("head", "hair") and expr != "neutral" else MESH_DIR
        objs[name] = import_part(os.path.join(d, f"{name}.ply"), name, mats[mat], ch, root, disp)
    eyes = add_eyes(L, mats["eye"], ch, root)
    straps = add_suspenders(L, bvh_of([objs["sweater"], objs["shorts"]]), mats, ch, root, disp)
    if light == "refmatch":
        VE.light_refmatch(sys.modules[__name__], setc, mats)
    else:
        (light_technical if light == "technical" else light_cinematic)(setc, mats)
    if rig:
        bpy.context.view_layer.update()
        face_objs = {expr: [objs["head"], objs["hair"]]}
        if faces:
            for e in RIG.FACES:
                d = os.path.join(MESH_DIR, f"expr_{e}") if e != "neutral" else MESH_DIR
                if e == expr or not os.path.exists(os.path.join(d, "head.ply")):
                    continue
                face_objs[e] = [import_part(os.path.join(d, f"{n}.ply"), f"{n}_{e}", mats[m], ch, root, disp)
                                for n, m in (("head", "skin"), ("hair", "hair"))]
        parts = {k: v for k, v in objs.items() if k not in ("head", "hair")}
        parts["head"] = [o for v in face_objs.values() for o in v if o.name.startswith("Arthur_head")]
        parts["hair"] = [o for v in face_objs.values() for o in v if o.name.startswith("Arthur_hair")]
        parts["suspender"] = [o for o in straps if o.name.startswith("Arthur_suspender_")]
        extras = [o for o in straps if not o.name.startswith("Arthur_suspender_")]
        r = RIG.build_rig(L, root, parts, extras, eyes, ch)
        RIG.add_face_swap(r, face_objs)
        r.pose.bones["head"]["face"] = RIG.FACES.index(expr)
        fails = RIG.test_rig(r, [o for v in parts.values() for o in (v if isinstance(v, list) else [v])])
        if fails:
            print("RIG TEST FAILED")
        return root, camc, r
    return root, camc, None


def main():
    a = parse_args()
    EXPR_NAME[0] = a["expr"]
    ADAPTIVE[0] = a["adaptive"]
    if a["pose"] or a["pose-check"]:
        a["rig"] = True
    root, camc, rig = build(a["expr"], a["light"], a["disp"], a["rig"], a["faces"])
    if a["pose-check"]:
        import poses
        ok = poses.check_all(a["pose-check"].split(","), rig)
        print("pose check:", "PASS" if ok else "FAIL")
        return
    setup_render(a["samples"], a["res_pct"], a["dice"], a["max_subdiv"])
    OPTS.update(idmask=a["idmask"], landmarks=a["landmarks"])
    if a["landmarks"] or any(n.startswith("match_closeup") for n in a["render"].split(",")) or "match" in a["render"]:
        with open(os.path.join(MESH_DIR, "landmarks.json")) as fh:
            VE.landmarks3d(json.load(fh), bvh_of)
    if a["clay"]:
        VE.apply_clay()
    if a["alpha"] or a["idmask"]:
        bpy.context.scene.render.film_transparent = True
        VE.hide_backdrop_from_camera()
    if a["idmask"]:
        VE.apply_idmask()
        a["samples"] = 4
        bpy.context.scene.cycles.samples = 4
    if a["pose"]:
        import poses
        poses.apply(a["pose"], rig, root, camc, CM, sys.modules[__name__])
    if a["save"]:
        os.makedirs(os.path.dirname(BLEND_OUT), exist_ok=True)
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT, compress=True)
        print("saved", BLEND_OUT)
    if a["render"]:
        names = []
        for tok in a["render"].split(","):
            names += GROUPS.get(tok, [tok])
        out_dir = os.path.join(ROOT, "renders", *a["out"].split("/"))
        for n in names:
            render_view(n, root, camc, out_dir, a["light"])


if __name__ == "__main__":
    main()
