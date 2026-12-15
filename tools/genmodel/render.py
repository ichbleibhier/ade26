"""Workbench review renders for the genmodel lane (Blender side + Python driver).

    from render import render_job
    render_job(dict(out=DIR, objects=[dict(path=PLY, rgb=(r,g,b)) | dict(path=PLY, vcol=True),
                                      ...], shots=[...]))

objects: PLY parts; rgb = flat object colour, vcol = use the PLY's vertex colours, wire = also draw
the edges (Wireframe modifier copy, thin dark lines over the clay).
shots: dict(name=..., view="front"|"threeq"|"side"|"back"|"backq"  (calibrated reference camera,
rendered at scale x the page01 crop height of 294 px), scale=4)  or
dict(name=..., yaw=deg, elev=deg, look=(x,y,z), dist=m, focal=mm, res=(w,h))  (orbit camera, same
convention as ref_camera: loc = look + d*(sin y cos e, -cos y cos e, sin e)).
Studio light + cavity, no shadows; Workbench only (render safety). The machine-wide render lock is
held by common.blender_run.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
try:
    import bpy
except ImportError:
    bpy = None


def lin(c):
    """sRGB (as picked by eye) -> linear, which Workbench object colours are."""
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def blender_main():
    from mathutils import Matrix, Vector
    job = json.load(open(sys.argv[sys.argv.index("--") + 1]))
    sys.path.insert(0, os.path.join(ROOT, "tools", "review"))
    import ref_camera
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    objs = []
    for spec in job["objects"]:
        bpy.ops.wm.ply_import(filepath=spec["path"])
        o = bpy.context.selected_objects[0]
        for p in o.data.polygons:
            p.use_smooth = not spec.get("flat", False)
        o.color = tuple(lin(c) for c in spec.get("rgb", (0.7, 0.7, 0.7))) + (1.0,)
        objs.append((o, spec))
        if spec.get("wire"):
            w = o.copy()
            w.data = o.data
            sc.collection.objects.link(w)
            m = w.modifiers.new("wire", "WIREFRAME")
            m.thickness = spec.get("wire_thickness", 0.0008)
            m.use_replace = True
            m.use_even_offset = False
            w.color = (0.05, 0.05, 0.06, 1.0)
            objs.append((w, dict(rgb=(0.05, 0.05, 0.06))))
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.view_settings.view_transform = "Standard"
    sc.world = bpy.data.worlds.new("w")
    sc.world.color = (0.08, 0.08, 0.08)
    sc.render.image_settings.file_format = "PNG"
    sc.render.film_transparent = False
    sh = sc.display.shading
    sh.light, sh.show_cavity, sh.cavity_type, sh.show_shadows = "STUDIO", True, "BOTH", False
    sh.cavity_ridge_factor, sh.cavity_valley_factor = 1.0, 1.0
    vcol = any(s.get("vcol") for _, s in objs)
    sh.color_type = "VERTEX" if vcol else "OBJECT"
    if vcol:
        # objects without vertex colours: give them a flat colour attribute
        for o, s in objs:
            if not s.get("vcol") and o.type == "MESH" and not o.modifiers:
                me = o.data
                a = me.color_attributes.new("Col", "BYTE_COLOR", "POINT")
                c = tuple(lin(x) for x in s.get("rgb", (0.7, 0.7, 0.7))) + (1.0,)
                for d in a.data:
                    d.color = c
                me.color_attributes.active_color = a
    for shot in job["shots"]:
        if "view" in shot:
            cam = ref_camera.make_camera(shot["view"])
            fw, fh = ref_camera.params(shot["view"])["frame_px"]
            sc.render.resolution_y = int(294 * shot.get("scale", 4))
            sc.render.resolution_x = int(round(sc.render.resolution_y * fw / fh))
        else:
            cd = bpy.data.cameras.new(shot["name"])
            cd.lens = shot.get("focal", 85)
            cd.sensor_fit = "VERTICAL"
            cd.sensor_height = 36
            cam = bpy.data.objects.new(shot["name"], cd)
            sc.collection.objects.link(cam)
            y, e = math.radians(shot["yaw"]), math.radians(shot.get("elev", 0))
            ctr = Vector(shot["look"])
            cam.location = ctr + Vector((math.sin(y) * math.cos(e), -math.cos(y) * math.cos(e), math.sin(e))) * shot["dist"]
            cam.rotation_euler = (ctr - cam.location).to_track_quat("-Z", "Y").to_euler()
            sc.render.resolution_x, sc.render.resolution_y = shot.get("res", (800, 800))
        sc.render.resolution_percentage = 100
        sc.camera = cam
        sc.render.filepath = os.path.join(job["out"], shot["name"] + ".png")
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(cam)
    print("genmodel renders done")


def render_job(job, owner="genmodel render"):
    sys.path.insert(0, HERE)
    import common as C
    os.makedirs(job["out"], exist_ok=True)
    jf = os.path.join(C.SCRATCH, f"_job_{os.getpid()}.json")
    os.makedirs(C.SCRATCH, exist_ok=True)
    json.dump(job, open(jf, "w"))
    C.blender_run(os.path.abspath(__file__), [jf], owner=owner, check_token="genmodel renders done")
    os.remove(jf)


def sheet(out_png, ref_views, render_dir, prefix="", height=700, labels=True):
    """Reference crop | render, per calibrated view, side by side in one row."""
    import cv2
    import numpy as np
    sys.path.insert(0, HERE)
    import common as C
    tiles = []
    for vw in ref_views:
        r = cv2.imread(os.path.join(render_dir, f"{prefix}{vw}.png"))
        ref = C.ref_image(vw, r.shape[0] / C.CROP_H)
        ref = cv2.resize(ref, (r.shape[1], r.shape[0]))
        t = np.concatenate([ref, np.zeros((r.shape[0], 6, 3), np.uint8), r], 1)
        t = cv2.resize(t, (int(t.shape[1] * height / t.shape[0]), height), interpolation=cv2.INTER_AREA)
        if labels:
            cv2.putText(t, f"reference {vw}", (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
            cv2.putText(t, "render", (t.shape[1] // 2 + 8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
        tiles.append(t)
        tiles.append(np.full((height, 14, 3), 40, np.uint8))
    cv2.imwrite(out_png, np.concatenate(tiles[:-1], 1))


if bpy is not None:
    blender_main()
