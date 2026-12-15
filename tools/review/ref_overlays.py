"""Overlays of the round-9 character through the calibrated reference cameras.

    python tools/review/ref_overlays.py [OUT_DIR] [--blend FILE.blend]

Uses ref_camera.make_camera for every view, renders flat silhouettes (head+hair shown and also
hidden), and writes OUT_DIR/overlay_<view>.png (cyan = reference only, magenta = render only,
grey = both; the collar row where the fit stops is the yellow line; the IoU printed is
below the collar only) plus a montage. Diagnostic only. Inside Blender this file is the renderer.
"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:
    import bpy
except ImportError:
    bpy = None
VIEWS = ["front", "threeq", "side", "back", "backq"]
BLENDER = os.environ.get("BLENDER", os.path.join(os.path.expanduser("~"), "Blender", "blender-5.3.1-windows-x64", "blender.exe"))


def blender_main():
    import numpy as np
    sys.path.insert(0, os.path.join(ROOT, "tools", "review"))
    import ref_camera
    a = sys.argv[sys.argv.index("--") + 1:]
    outdir, blend, mode = a[0], a[1], a[2]
    bpy.ops.wm.open_mainfile(filepath=blend)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sh = sc.display.shading
    sh.light, sh.color_type, sh.show_cavity, sh.show_shadows = "FLAT", "OBJECT", False, False
    sc.view_settings.view_transform = "Standard"
    sc.world.color = (0, 0, 0)
    sc.render.image_settings.file_format = "PNG"
    for o in bpy.data.objects:
        if o.type == "MESH":
            o.color = (1, 1, 1, 1)
    sc.frame_set(1)
    for v in VIEWS:
        for o in bpy.data.objects:
            o.hide_render = False if o.type == "MESH" else o.hide_render
        for tag, hide in (("full", False), ("body", True)):
            for o in bpy.data.objects:
                if o.type == "MESH" and (o.name in ("Arthur_head", "Arthur_hair") or "eye" in o.name or "pupil" in o.name):
                    o.hide_render = hide
            cam = ref_camera.make_camera(v, name=f"REF_{v}_{tag}", mode=mode)
            sc.render.filepath = os.path.join(outdir, f"sil_{mode}_{v}_{tag}.png")
            bpy.ops.render.render(write_still=True)
            bpy.data.objects.remove(cam)
    print("overlay renders done")


def main():
    import cv2
    import numpy as np
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    sys.path.insert(0, os.path.join(ROOT, "tools", "review"))
    from render_lock import render_lock
    import calibrate_refs as C
    args = sys.argv[1:]
    blend = C.BLEND
    if "--blend" in args:
        i = args.index("--blend"); blend = os.path.abspath(args[i + 1]); del args[i:i + 2]
    mode = "consensus"
    if "--mode" in args:
        i = args.index("--mode"); mode = args[i + 1]; del args[i:i + 2]
    out = os.path.abspath(args[0]) if args else os.path.join(ROOT, "renders", "arthur", "r10_calibration")
    os.makedirs(out, exist_ok=True)
    with render_lock("ref_overlays"):
        r = subprocess.run([BLENDER, "-b", "--factory-startup", "-P", os.path.abspath(__file__), "--", out, blend, mode],
                           capture_output=True, text=True, timeout=1800)
    if "overlay renders done" not in r.stdout:
        print(r.stdout[-1500:], r.stderr[-1500:]); raise SystemExit(1)
    tiles = []
    for v in VIEWS:
        ref = C.load_ref(v)
        h, w = ref.shape
        row = int(C.COLLAR_ROW[v] * C.UPS)
        full = cv2.imread(os.path.join(out, f"sil_{mode}_{v}_full.png"), 0) > 127
        body = cv2.imread(os.path.join(out, f"sil_{mode}_{v}_body.png"), 0) > 127
        rb, bb = ref[row:], body[row:]
        iou = (rb & bb).sum() / max((rb | bb).sum(), 1)
        img = np.zeros((h, w, 3), np.uint8) + 20
        img[ref & ~full] = (200, 200, 40)        # BGR: cyan = reference only
        img[full & ~ref] = (200, 40, 200)        # magenta = render only
        img[ref & full] = (170, 170, 170)
        cv2.line(img, (0, row), (w, row), (0, 220, 255), 1)
        cv2.putText(img, f"{v} IoU(below collar) {iou:.3f}", (6, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1)
        cv2.imwrite(os.path.join(out, f"overlay_{mode}_{v}.png"), img)
        tiles.append(img)
        print(v, "IoU below collar", round(float(iou), 4))
    W = sum(t.shape[1] for t in tiles) + 8 * (len(tiles) - 1)
    m = np.zeros((tiles[0].shape[0], W, 3), np.uint8)
    x = 0
    for t in tiles:
        m[:, x:x + t.shape[1]] = t; x += t.shape[1] + 8
    cv2.imwrite(os.path.join(out, f"overlay_montage_{mode}.png"), m)


if bpy is not None:
    blender_main()
elif __name__ == "__main__":
    main()
