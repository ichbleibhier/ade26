"""Reference | render sheets and silhouette overlays through the calibrated consensus cameras.

    python tools/review/r10_sheets.py OUT_DIR [PART.ply[@r,g,b] ...] [--landmarks FILE.json]
           [--mode full|head|both] [--views front,threeq,side,back,backq] [--pose rest]
           [--camera consensus|free]

* PLYs: any set of parts (default: every part in assets/meshes/arthur). A bare name stem decides
  the default colour (head, hair, body_skin, sweater, shorts, socks, boots, suspenders); add
  @r,g,b to override. Any head candidate can be dropped in this way.
* --landmarks: json with "eyes", "eye_radius", "head_scale", "gaze" (landmarks.json format);
  builds the eyeballs and nearly flush pupils like head_compare.py. Default: the repo's
  landmarks.json when no --landmarks is given (pass --landmarks none to skip eyes).
* --pose rest: builds the rig on the PLYs that are present and applies the rest pose, the same
  as the calibration subject (the cameras were fitted to the posed round-9 body). Without
  --pose the meshes are rendered as they are (unposed).
* Cameras: docs/reference/ref_cameras.json via ref_camera.make_camera (turntable consensus).
* full mode: framing = the reference crop from docs/reference/page01_img0.png, at 4x (the pixels
  of renders/arthur/refcrops/masks). head mode: a window around the reference head (collar row
  plus margin), 6x.
Writes per view: sheet_<mode>_<view>.png (reference | clay render, Workbench studio light +
cavity, as the head sheets), overlay_<mode>_<view>.png (cyan reference only, magenta render
only, grey both), and sheets_montage_<mode>.png. Diagnostic only, nothing is scored.
Inside Blender this file is the renderer (detects bpy).
"""
import json
import math
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
M = os.path.join(ROOT, "assets", "meshes", "arthur")
BLENDER = os.environ.get("BLENDER", os.path.join(os.path.expanduser("~"), "Blender", "blender-5.3.1-windows-x64", "blender.exe"))
try:
    import bpy
except ImportError:
    bpy = None
VIEWS = ["front", "threeq", "side", "back", "backq"]
COL = {"body_skin": (0.62, 0.47, 0.37), "head": (0.62, 0.47, 0.37), "sweater": (0.62, 0.46, 0.2),
       "shorts": (0.24, 0.19, 0.15), "socks": (0.86, 0.83, 0.76), "boots": (0.14, 0.1, 0.08), "hair": (0.3, 0.2, 0.15),
       "suspenders": (0.16, 0.12, 0.09)}
RIG_KEY = {"suspenders": "suspender"}
S6 = 6          # render scale relative to the crop's 294 px height (full mode downsamples to 4x)
CROP_H = 294


# ------------------------------------------------------------------ Blender
def blender_main():
    import bmesh
    from mathutils import Vector
    job = json.load(open(sys.argv[sys.argv.index("--") + 1]))
    sys.path.insert(0, os.path.join(ROOT, "tools", "review"))
    sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
    import ref_camera
    import poses
    import rig_arthur as RIG
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    coll = bpy.data.collections.new("A")
    sc.collection.children.link(coll)
    root = bpy.data.objects.new("Arthur_root", None)
    coll.objects.link(root)
    parts, objs, colors = {}, [], {}
    for p in job["plys"]:
        stem = os.path.splitext(os.path.basename(p["path"]))[0]
        bpy.ops.wm.ply_import(filepath=p["path"])
        o = bpy.context.selected_objects[0]
        o.name = o.data.name = f"Arthur_{stem}"
        for c in list(o.users_collection):
            c.objects.unlink(o)
        coll.objects.link(o)
        o.parent = root
        for f in o.data.polygons:
            f.use_smooth = True
        colors[o.name] = tuple(p["rgb"])
        parts.setdefault(RIG_KEY.get(stem, stem) if stem in COL else stem, o)
        objs.append(o)
    eyes = []
    if job.get("landmarks"):
        L = json.load(open(job["landmarks"]))
        r, S = L["eye_radius"], L["head_scale"]
        g = Vector(L["gaze"]).normalized()
        off = S * (r / S - 0.016 + 0.0018)
        for side, c in L["eyes"].items():
            for kind, rad, d, rgb in (("eye", r, Vector((0, 0, 0)), (0.86, 0.83, 0.76)), ("pupil", 0.016 * S, g * off, (0.04, 0.03, 0.03))):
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
                for f in me.polygons:
                    f.use_smooth = True
                colors[e.name] = rgb
                eyes.append(e)
                objs.append(e)
        bpy.context.view_layer.update()
    if job.get("pose"):
        rig = RIG.build_rig(json.load(open(job["landmarks"] or os.path.join(M, "landmarks.json"))), root,
                            {k: v for k, v in parts.items() if k in RIG.PART_BONES}, [], [], coll)
        for e in eyes:
            RIG.bone_parent(e, rig, "head")
        RIG.reset_pose(rig)
        poses.POSES[job["pose"]][0](rig)
        rig.update_tag()
        bpy.context.view_layer.update()
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.view_settings.view_transform = "Standard"
    sc.world = bpy.data.worlds.new("w")
    sc.render.image_settings.file_format = "PNG"
    sh = sc.display.shading
    for v in job["views"]:
        cam = ref_camera.make_camera(v, mode=job["camera"])
        fw, fh = ref_camera.params(v, job["camera"])["frame_px"]
        asp = fw / fh
        sc.render.resolution_y = CROP_H * S6
        sc.render.resolution_x = int(round(CROP_H * S6 * asp))
        for kind in ("studio", "flat"):
            if kind == "studio":
                sh.light, sh.color_type, sh.show_cavity, sh.cavity_type, sh.show_shadows = "STUDIO", "OBJECT", True, "BOTH", False
                sc.world.color = (0.08, 0.08, 0.08)
                for o in objs:
                    o.color = colors[o.name] + (1.0,)
            else:
                sh.light, sh.color_type, sh.show_cavity, sh.show_shadows = "FLAT", "OBJECT", False, False
                sc.world.color = (0, 0, 0)
                for o in objs:
                    o.color = (1, 1, 1, 1)
            sc.render.filepath = os.path.join(job["out"], f"_{kind}_{v}.png")
            bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(cam)
    print("sheets renders done")


# ------------------------------------------------------------------ driver
def main():
    import cv2
    import numpy as np
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    sys.path.insert(0, os.path.join(ROOT, "tools", "review"))
    from render_lock import render_lock
    import calibrate_refs as C
    args = sys.argv[1:]

    def opt(name, default):
        if name in args:
            i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
        return default
    mode = opt("--mode", "both")
    views = opt("--views", ",".join(VIEWS)).split(",")
    pose = opt("--pose", "")
    camera = opt("--camera", "consensus")
    lm = opt("--landmarks", os.path.join(M, "landmarks.json"))
    out = os.path.abspath(args[0])
    os.makedirs(out, exist_ok=True)
    plys = []
    for a in args[1:]:
        path, _, rgb = a.partition("@")
        stem = os.path.splitext(os.path.basename(path))[0]
        plys.append(dict(path=os.path.abspath(path), rgb=[float(x) for x in rgb.split(",")] if rgb else list(COL.get(stem, (0.62, 0.47, 0.37)))))
    if not plys:
        plys = [dict(path=os.path.join(M, f"{n}.ply"), rgb=list(c)) for n, c in COL.items() if os.path.exists(os.path.join(M, f"{n}.ply"))]
    job = dict(out=out, plys=plys, landmarks=None if lm == "none" else os.path.abspath(lm), pose=pose, views=views, camera=camera)
    jf = os.path.join(out, "_job.json")
    json.dump(job, open(jf, "w"))
    with render_lock("r10_sheets"):
        r = subprocess.run([BLENDER, "-b", "--factory-startup", "-P", os.path.abspath(__file__), "--", jf],
                           capture_output=True, text=True, timeout=3600)
    if "sheets renders done" not in r.stdout:
        print(r.stdout[-2500:], r.stderr[-2500:]); raise SystemExit(1)
    os.remove(jf)
    sheet = cv2.imread(os.path.join(ROOT, "docs", "reference", "page01_img0.png"))
    modes = ["full", "head"] if mode == "both" else [mode]
    for md in modes:
        tiles = []
        for v in views:
            x0, y0, x1, y1 = C.BOXES[v]
            studio = cv2.imread(os.path.join(out, f"_studio_{v}.png"))
            flat = cv2.imread(os.path.join(out, f"_flat_{v}.png"), 0) > 127
            H6, W6 = studio.shape[:2]
            ref_img = cv2.resize(sheet[y0:y1, x0:x1], (W6, H6), interpolation=cv2.INTER_CUBIC)
            ref_mask = cv2.resize(C.load_ref(v).astype(np.uint8) * 255, (W6, H6), interpolation=cv2.INTER_AREA) > 127
            collar = int(C.COLLAR_ROW[v] / CROP_H * H6)
            if md == "full":
                f = 4 / S6
                size = (int(round(W6 * f)), int(round(H6 * f)))
                win = (0, 0, W6, H6)
            else:
                ys, xs = np.nonzero(ref_mask[:collar + int(12 * S6)])
                pad = 6 * S6
                win = (max(xs.min() - pad, 0), max(ys.min() - pad, 0), min(xs.max() + pad, W6), min(collar + 12 * S6, H6))
                size = None
            wx0, wy0, wx1, wy1 = win
            crop = lambda a: a[wy0:wy1, wx0:wx1]
            sr, rr, sm, fm = crop(studio), crop(ref_img), crop(ref_mask), crop(flat)
            if size:
                rs = lambda a, interp: cv2.resize(a, size, interpolation=interp)
                sr, rr = rs(sr, cv2.INTER_AREA), rs(rr, cv2.INTER_AREA)
                sm = rs(sm.astype(np.uint8), cv2.INTER_NEAREST) > 0
                fm = rs(fm.astype(np.uint8), cv2.INTER_NEAREST) > 0
            ov = np.zeros(sr.shape, np.uint8) + 20
            ov[sm & ~fm] = (200, 200, 40)
            ov[fm & ~sm] = (200, 40, 200)
            ov[sm & fm] = (170, 170, 170)
            row = int(round((collar - wy0) * (size[1] / (wy1 - wy0) if size else 1)))
            if 0 < row < ov.shape[0]:
                cv2.line(ov, (0, row), (ov.shape[1], row), (0, 220, 255), 1)
            iou = (sm & fm).sum() / max((sm | fm).sum(), 1)
            if md == "full":
                below = slice(row, None)
                iou = (sm[below] & fm[below]).sum() / max((sm[below] | fm[below]).sum(), 1)
            lab = f"{v} {md}, IoU{' below collar' if md == 'full' else ' (head window)'} {iou:.3f}"
            cv2.putText(ov, lab, (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
            side = np.concatenate([rr, np.zeros((rr.shape[0], 8, 3), np.uint8), sr], 1)
            cv2.putText(side, f"REFERENCE {v}", (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
            cv2.putText(side, f"render {v} (camera {camera})", (rr.shape[1] + 16, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
            cv2.imwrite(os.path.join(out, f"sheet_{md}_{v}.png"), side)
            cv2.imwrite(os.path.join(out, f"overlay_{md}_{v}.png"), ov)
            tiles.append(np.concatenate([side, np.zeros((side.shape[0], 8, 3), np.uint8), ov], 1))
            print(v, md, round(float(iou), 4))
        hh = min(min(t.shape[0] for t in tiles), 500)
        tiles = [cv2.resize(t, (int(t.shape[1] * hh / t.shape[0]), hh), interpolation=cv2.INTER_AREA) for t in tiles]
        mont = np.concatenate(sum(([t, np.zeros((hh, 10, 3), np.uint8)] for t in tiles), [])[:-1], 1)
        cv2.imwrite(os.path.join(out, f"sheets_montage_{md}.png"), mont)
    for v in views:
        for k in ("studio", "flat"):
            os.remove(os.path.join(out, f"_{k}_{v}.png"))
    print("sheets in", out)


if bpy is not None:
    blender_main()
elif __name__ == "__main__":
    main()
