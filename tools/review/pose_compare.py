"""Posed full-figure review sheets: Arthur's rig in the "rest" pose against the turnaround.

    python tools/review/pose_compare.py OUT_DIR [--pose rest] [--close]

Builds the armature on the current assets/meshes/arthur/*.ply (Blender, Workbench only, under
the machine-wide render lock), applies the pose and renders flat-colour views with the same
framing and colours as body_compare.py. Writes
  19_pose_front.png 20_pose_threeq.png 21_pose_side.png 22_pose_back.png
(reference crop left, posed render right; threeq and side mirrored). With --close it also
writes close-ups of the shoulders/arms/hips for skinning checks (pose_close_*.png).
Nothing is scored.

Inside Blender this same file is the scene script (it detects `bpy`).
"""
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
M = os.path.join(ROOT, "assets", "meshes", "arthur")
CROPS = os.path.join(ROOT, "renders", "arthur", "refcrops")
BLENDER = os.environ.get("BLENDER", os.path.join(os.path.expanduser("~"), "Blender",
                                                 "blender-5.3.1-windows-x64", "blender.exe"))
COL = {"body_skin": "0.62,0.47,0.37", "head": "0.62,0.47,0.37", "sweater": "0.62,0.46,0.2",
       "shorts": "0.24,0.19,0.15", "socks": "0.86,0.83,0.76", "boots": "0.14,0.1,0.08", "hair": "0.3,0.2,0.15",
       "suspenders": "0.16,0.12,0.09"}
RIG_KEY = {"suspenders": "suspender"}      # PART_BONES key for each ply
ANG = {"front": 0, "threeq": 35, "side": 90, "back": 180}
MIRROR = {"front": False, "threeq": True, "side": True, "back": False}
CLOSE = {"shoulders": ((0, -0.02, 0.62), 0.8), "hips": ((0, -0.02, 0.42), 0.8), "legs": ((0, -0.02, 0.2), 0.8),
         "head": ((0, -0.08, 0.82), 0.7),
         "hands": ((0, -0.05, 0.38), 0.9)}

try:
    import bpy
except ImportError:
    bpy = None


# ------------------------------------------------------------------ inside Blender
def blender_main():
    import json
    import numpy as np
    from mathutils import Vector
    a = sys.argv[sys.argv.index("--") + 1:]
    out, pose, res, close = a[0], a[1], int(a[2]), a[3] == "1"
    sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
    import poses
    import rig_arthur as RIG

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    L = json.load(open(os.path.join(M, "landmarks.json")))
    coll = bpy.data.collections.new("Arthur")
    sc.collection.children.link(coll)
    root = bpy.data.objects.new("Arthur_root", None)
    coll.objects.link(root)

    def colour(o, rgb):
        o.color = tuple(map(float, rgb.split(","))) + (1.0,)

    parts = {}
    for name, rgb in COL.items():
        path = os.path.join(M, f"{name}.ply")
        if not os.path.exists(path):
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
        colour(o, rgb)
        parts[RIG_KEY.get(name, name)] = o

    # eyes exactly as head_compare.eye_beads: eyeball at landmarks "eyes" (already world) with
    # "eye_radius"; pupil sphere r 0.016*S sat nearly flush along the gaze, at S*(EYE_R-0.016+0.0018)
    import bmesh
    eyes = []
    r = L["eye_radius"]
    S = L["head_scale"]
    g = Vector(L["gaze"]).normalized()
    off = S * (r / S - 0.016 + 0.0018)
    for side, c in L["eyes"].items():
        for kind, rad, d, rgb in (("eye", r, Vector((0, 0, 0)), (0.86, 0.83, 0.76, 1.0)),
                                  ("pupil", 0.016 * S, g * off, (0.04, 0.03, 0.03, 1.0))):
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
            e.color = rgb
            for f in me.polygons:
                f.use_smooth = True
            eyes.append(e)
    bpy.context.view_layer.update()

    rig = RIG.build_rig(L, root, parts, [], [], coll)
    for e in eyes:      # follow the head bone; no aim constraint, the gaze is baked into the pupil offset
        RIG.bone_parent(e, rig, "head")
    poses.POSES[pose][0]  # KeyError early if unknown
    RIG.reset_pose(rig)
    poses.POSES[pose][0](rig)
    rig.update_tag()
    bpy.context.view_layer.update()

    sc.render.engine = "BLENDER_WORKBENCH"
    sh = sc.display.shading
    sh.light = "FLAT"
    sh.color_type = "OBJECT"
    sh.show_cavity = False
    sh.show_shadows = False
    sc.view_settings.view_transform = "Standard"
    sc.world = bpy.data.worlds.new("w")
    sc.world.color = (0.08, 0.08, 0.08)
    sc.render.resolution_x = sc.render.resolution_y = res
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    cam.data.lens = 85
    sc.camera = cam
    elev = math.radians(-3)

    def shoot(prefix, name, centre, dist, deg, elev=elev):
        rr = math.radians(deg)
        ctr = Vector(centre)
        loc = ctr + Vector((math.sin(rr) * math.cos(elev) * dist, -math.cos(rr) * math.cos(elev) * dist,
                            math.sin(elev) * dist))
        cam.location = loc
        cam.rotation_euler = (ctr - loc).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = f"{prefix}_{name}.png"
        bpy.ops.render.render(write_still=True)
        print("rendered", sc.render.filepath, flush=True)

    for v, deg in ANG.items():
        shoot(os.path.join(out, "pose"), v, (0, 0, 0.5), 2.9, deg)
    if close:             # close-ups use studio light + cavity so intersections and tears read
        sh.light = "STUDIO"
        sh.show_cavity = True
        sh.cavity_type = "BOTH"
        for k, (c, d) in CLOSE.items():
            shoot(os.path.join(out, "pose_close"), k + "_front", c, d, 0)
            shoot(os.path.join(out, "pose_close"), k + "_threeq", c, d, 35)
            shoot(os.path.join(out, "pose_close"), k + "_side", c, d, 90)
        shoot(os.path.join(out, "pose_close"), "elbows_back", (0, 0.0, 0.5), 0.9, 180)
        shoot(os.path.join(out, "pose_close"), "elbows_threeq_back", (0, 0.0, 0.5), 0.9, 215)
    # numbers for the log
    dg = bpy.context.evaluated_depsgraph_get()
    for o in bpy.data.objects:
        if o.name.startswith("Arthur_boots"):
            c = poses._coords(o, dg)
            print(f"POSE boots zmin {c[:, 2].min():.4f}")
            for sd, sel in (("L", c[:, 0] > 0), ("R", c[:, 0] < 0)):
                q = c[sel][:, :2] - c[sel][:, :2].mean(0)
                ev, evec = np.linalg.eigh(q.T @ q)
                d = evec[:, 1]
                d = d if d[1] < 0 else -d          # toward -y (forward)
                print(f"POSE boot.{sd} long axis turned {math.degrees(math.atan2(d[0], -d[1])):+.1f} deg from -y (L out is +, R out is -)")


# ------------------------------------------------------------------ driver
def driver():
    import subprocess
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    sys.path.insert(0, os.path.join(ROOT, "tools", "review"))
    from PIL import Image, ImageOps
    from render_lock import render_lock
    import body_compare as BC

    args = sys.argv[1:]
    pose, close = "rest", False
    if "--pose" in args:
        i = args.index("--pose"); pose = args[i + 1]; del args[i:i + 2]
    if "--close" in args:
        args.remove("--close"); close = True
    out = os.path.abspath(args[0])
    os.makedirs(out, exist_ok=True)
    with render_lock("pose_compare " + out):
        r = subprocess.run([BLENDER, "-b", "--factory-startup", "-P", os.path.abspath(__file__), "--",
                            out, pose, "1400", "1" if close else "0"],
                           capture_output=True, text=True, timeout=1800)
    for line in r.stdout.splitlines():
        if any(k in line for k in ("rendered", "Error", "Traceback", "rig", "POSE", "RIG")):
            print(line)
    if r.returncode:
        print(r.stderr[-3000:])
        sys.exit(r.returncode)
    for i, v in enumerate(["front", "threeq", "side", "back"], 19):
        ref = Image.open(os.path.join(CROPS, f"ref_{v}.png")).convert("RGB")
        im, _ = BC.trim(Image.open(os.path.join(out, f"pose_{v}.png")).convert("RGB"))
        if MIRROR[v]:
            im = ImageOps.mirror(im)
        tag = " (mirrored)" if MIRROR[v] else ""
        BC.labelled([(ref, f"REFERENCE {v}"), (im, f"posed '{pose}' {v}{tag}")], 1000,
                    os.path.join(out, f"{i}_pose_{v}.png"), f"Posed figure ({pose}), {v}: flat colours per material")
    print("pose sheets in", out)


if bpy is not None:
    blender_main()
elif __name__ == "__main__":
    driver()
