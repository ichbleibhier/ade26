"""Build Arthur's full character scene and save it as a packed .blend (archive / hand-off).

    blender -b --factory-startup -P tools/blender/save_character.py -- OUT.blend

Same build as tools/review/pose_compare.py: every assets/meshes/arthur/*.ply part (incl.
suspenders.ply), bead eyes + pupils from landmarks.json, the rig with its skinning, the
"rest" pose (applied and stored as the action "arthur_rest" on frame 1), flat stand-in
materials per part, and the review cameras CAM_front / CAM_threeq / CAM_side / CAM_back.
Deterministic; Workbench settings only (no Cycles).
"""
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import poses  # noqa: E402
import rig_arthur as RIG  # noqa: E402

M = os.path.join(ROOT, "assets", "meshes", "arthur")
COL = {"body_skin": (0.62, 0.47, 0.37), "head": (0.62, 0.47, 0.37), "sweater": (0.62, 0.46, 0.2),
       "shorts": (0.24, 0.19, 0.15), "socks": (0.86, 0.83, 0.76), "boots": (0.14, 0.1, 0.08),
       "hair": (0.3, 0.2, 0.15), "suspenders": (0.16, 0.12, 0.09)}
RIG_KEY = {"suspenders": "suspender"}
ANG = {"front": 0, "threeq": 35, "side": 90, "back": 180}


def flat_material(name, rgb):
    m = bpy.data.materials.new(name)
    m.diffuse_color = tuple(rgb) + (1.0,)       # Workbench / viewport colour
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = tuple(rgb) + (1.0,)
        bsdf.inputs["Roughness"].default_value = 0.9
    return m


def main():
    out = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.name = "Arthur"
    L = json.load(open(os.path.join(M, "landmarks.json")))
    coll = bpy.data.collections.new("Arthur")
    sc.collection.children.link(coll)
    root = bpy.data.objects.new("Arthur_root", None)
    coll.objects.link(root)

    parts = {}
    for name, rgb in COL.items():
        path = os.path.join(M, f"{name}.ply")
        if not os.path.exists(path):
            print("save_character: MISSING", path)
            continue
        bpy.ops.wm.ply_import(filepath=path)
        o = bpy.context.selected_objects[0]
        o.name = o.data.name = f"Arthur_{name}"
        for c in list(o.users_collection):
            c.objects.unlink(o)
        coll.objects.link(o)
        o.parent = root
        for f in o.data.polygons:
            f.use_smooth = True
        o.color = tuple(rgb) + (1.0,)
        o.data.materials.append(flat_material(f"mat_{name}", rgb))
        parts[RIG_KEY.get(name, name)] = o

    eyes = []
    r, S = L["eye_radius"], L["head_scale"]
    g = Vector(L["gaze"]).normalized()
    off = S * (r / S - 0.016 + 0.0018)
    for side, c in L["eyes"].items():
        for kind, rad, d, rgb in (("eye", r, Vector((0, 0, 0)), (0.86, 0.83, 0.76)),
                                  ("pupil", 0.016 * S, g * off, (0.04, 0.03, 0.03))):
            bm = bmesh.new()
            bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=rad)
            bmesh.ops.translate(bm, vec=d, verts=bm.verts)
            me = bpy.data.meshes.new(f"{kind}_{side}")
            bm.to_mesh(me)
            bm.free()
            e = bpy.data.objects.new(f"Arthur_{kind}_{side}", me)
            coll.objects.link(e)
            e.location = c
            e.parent = root
            e.color = tuple(rgb) + (1.0,)
            me.materials.append(flat_material(f"mat_{kind}", rgb))
            for f in me.polygons:
                f.use_smooth = True
            eyes.append(e)
    bpy.context.view_layer.update()

    rig = RIG.build_rig(L, root, parts, [], [], coll)
    for e in eyes:
        RIG.bone_parent(e, rig, "head")
    RIG.reset_pose(rig)
    poses.POSES["rest"][0](rig)
    rig.update_tag()
    bpy.context.view_layer.update()

    # store the rest pose as an action (every bone's location + quaternion on frame 1)
    rig.animation_data_create()
    act = bpy.data.actions.new("arthur_rest")
    rig.animation_data.action = act
    for pb in rig.pose.bones:
        pb.keyframe_insert("location", frame=1)
        pb.keyframe_insert("rotation_quaternion", frame=1)
    sc.frame_set(1)

    # Workbench flat review setup + the four review cameras
    sc.render.engine = "BLENDER_WORKBENCH"
    sh = sc.display.shading
    sh.light, sh.color_type, sh.show_cavity, sh.show_shadows = "FLAT", "OBJECT", False, False
    sc.view_settings.view_transform = "Standard"
    sc.world = bpy.data.worlds.new("w")
    sc.world.color = (0.08, 0.08, 0.08)
    sc.render.resolution_x = sc.render.resolution_y = 1400
    ctr, dist, elev = Vector((0, 0, 0.5)), 2.9, math.radians(-3)
    cams = bpy.data.collections.new("Cameras")
    sc.collection.children.link(cams)
    for name, deg in ANG.items():
        rr = math.radians(deg)
        cam = bpy.data.objects.new(f"CAM_{name}", bpy.data.cameras.new(f"CAM_{name}"))
        cam.data.lens = 85
        cam.location = ctr + Vector((math.sin(rr) * math.cos(elev) * dist, -math.cos(rr) * math.cos(elev) * dist,
                                     math.sin(elev) * dist))
        cam.rotation_euler = (ctr - cam.location).to_track_quat("-Z", "Y").to_euler()
        cams.objects.link(cam)
        if name == "front":
            sc.camera = cam

    bpy.ops.file.pack_all()
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    print("save_character: saved", out, os.path.getsize(out), "bytes")


main()
