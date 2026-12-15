"""Fit a camera (yaw, elevation, focal length, distance, roll, shift) to each reference view.

    python tools/review/calibrate_refs.py [--views front,threeq,...] [--out renders/arthur/r10_calibration]

Subject: the archived round-9 character in its rest pose (assets/blender/archive/arthur_r9.blend),
head and hair hidden. Only the body below the collar row is scored (the head is known to differ).
Reference masks: renders/arthur/refcrops/masks/mask_<view>.png (hand-checked, cut from
docs/reference/page01_img0.png, which holds all five figures with their soles; the higher
resolution arthur_turnaround_crop.png has only four figures and its boots are cut off at the
frame edge, so it has no sole line to align by).
Per view: stage 1 coarse grid (yaw x elevation x focal), stage 2 local refinement, one Blender
batch process per stage under the render lock (Workbench, flat silhouettes). Roll, scale and
shift are fitted in image space per candidate (sole line aligned) and then converted into the
camera (roll, distance, lens shift). Writes docs/reference/ref_cameras.json and overlays.
Inside Blender this file is the batch renderer (detects bpy).
"""
import json
import math
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:
    import bpy
except ImportError:
    bpy = None

BLEND = os.path.join(ROOT, "assets", "blender", "archive", "arthur_r9.blend")
BLENDER = os.environ.get("BLENDER", os.path.join(os.path.expanduser("~"), "Blender", "blender-5.3.1-windows-x64", "blender.exe"))
BOXES = {"front": (432, 12, 632, 306), "threeq": (632, 12, 800, 306), "side": (800, 12, 925, 306),
         "back": (925, 12, 1112, 306), "backq": (1112, 12, 1245, 306)}
COLLAR_ROW = {"front": 80, "threeq": 80, "side": 84, "back": 72, "backq": 76}    # crop px: top of the sweater collar
UPS = 1.4            # render px per crop px
H = 412              # render height
K = 400.0            # nominal px per unit at the look-at plane
SENSOR = 36.0
LOOK = (0.0, 0.0, 0.5)
YAW = {"front": (-10, 10), "threeq": (-65, -15), "side": (-100, -80), "back": (-200, -160), "backq": (-330, -100)}
ELEV = (-10, 15)
FOCALS = (35, 50, 70, 100, 150)


def frame_px(view):
    b = BOXES[view]
    return (int(round((b[2] - b[0]) * UPS)), H)


def dist_for(focal, scale=1.0):
    return focal * H / (SENSOR * K) / scale


# ------------------------------------------------------------------ Blender batch
def blender_batch():
    import numpy as np
    from mathutils import Vector
    a = sys.argv[sys.argv.index("--") + 1:]
    jobs = json.load(open(a[0]))
    outp = a[1]
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    sc = bpy.context.scene
    for o in bpy.data.objects:
        if o.type == "MESH":
            if o.name in ("Arthur_head", "Arthur_hair") or "eye" in o.name or "pupil" in o.name:
                o.hide_render = True
            o.color = (1, 1, 1, 1)
    sc.render.engine = "BLENDER_WORKBENCH"
    sh = sc.display.shading
    sh.light, sh.color_type, sh.show_cavity, sh.show_shadows = "FLAT", "OBJECT", False, False
    sc.view_settings.view_transform = "Standard"
    sc.world.color = (0, 0, 0)
    sc.render.film_transparent = False
    sc.render.resolution_percentage = 100
    sc.frame_set(1)
    cd = bpy.data.cameras.new("c")
    cd.sensor_fit, cd.sensor_height = "VERTICAL", SENSOR
    cam = bpy.data.objects.new("c", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    res = []
    tmp = outp + ".tmp.png"
    sc.render.image_settings.file_format = "PNG"
    for j in jobs:
        w, h = j["frame"]
        sc.render.resolution_x, sc.render.resolution_y = w, h
        cd.lens = j["focal"]
        cd.shift_x = cd.shift_y = 0.0
        y, e = math.radians(j["yaw"]), math.radians(j["elev"])
        ctr = Vector(LOOK)
        cam.location = ctr + Vector((math.sin(y) * math.cos(e), -math.cos(y) * math.cos(e), math.sin(e))) * j["dist"]
        cam.rotation_euler = (ctr - cam.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(tmp, check_existing=False)
        buf = np.empty(w * h * 4, np.float32)
        img.pixels.foreach_get(buf)
        bpy.data.images.remove(img)
        res.append((buf.reshape(h, w, 4)[::-1, :, 0] > 0.5))
    np.savez_compressed(outp, masks=np.array(res))
    print("batch done", len(res))


# ------------------------------------------------------------------ analysis (system python)
def run_batch(jobs, tag, work):
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    from render_lock import render_lock
    jf = os.path.join(work, f"jobs_{tag}.json")
    of = os.path.join(work, f"masks_{tag}.npz")
    if os.path.exists(jf) and os.path.exists(of) and json.load(open(jf)) == json.loads(json.dumps(jobs)):
        import numpy as np
        return np.load(of)["masks"]           # identical batch already rendered
    json.dump(jobs, open(jf, "w"))
    with render_lock("calibrate_refs " + tag):
        r = subprocess.run([BLENDER, "-b", "--factory-startup", "-P", os.path.abspath(__file__), "--", jf, of],
                           capture_output=True, text=True, timeout=3600)
    if "batch done" not in r.stdout:
        print(r.stdout[-2000:], r.stderr[-2000:])
        raise SystemExit("batch failed")
    import numpy as np
    return np.load(of)["masks"]


def load_ref(view):
    import cv2
    import numpy as np
    m = cv2.imread(os.path.join(ROOT, "renders", "arthur", "refcrops", "masks", f"mask_{view}.png"), 0)
    w, h = frame_px(view)
    return cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA) > 127


def fit_image(ref, rend, view, rolls=(-3, -1.5, 0, 1.5, 3), scales=None):
    """Best (iou, roll, scale, tx, ty) aligning a render silhouette to the reference below the collar."""
    import cv2
    import numpy as np
    scales = scales if scales is not None else np.arange(0.90, 1.101, 0.02)
    h, w = ref.shape
    row = int(COLLAR_ROW[view] * UPS)
    rw = ref[row:]
    ys = np.nonzero(ref.any(1))[0]
    ref_bottom = ys.max()
    cx_ref = np.nonzero(rw)[1].mean()
    best = (-1, 0, 1, 0, 0)
    src = rend.astype(np.uint8) * 255
    for roll in rolls:
        for s in scales:
            M = cv2.getRotationMatrix2D((w / 2, h / 2), roll, s)
            wm = cv2.warpAffine(src, M, (w, h), flags=cv2.INTER_LINEAR) > 127
            yy = np.nonzero(wm.any(1))[0]
            if not len(yy):
                continue
            ty = ref_bottom - yy.max()
            sh = np.roll(wm, ty, 0) if abs(ty) < h else wm
            if ty > 0:
                sh[:ty] = False
            elif ty < 0:
                sh[ty:] = False
            ww = sh[row:]
            if not ww.any():
                continue
            tx0 = int(round(cx_ref - np.nonzero(ww)[1].mean()))
            for dx in range(-6, 7, 2):
                tx = tx0 + dx
                t = np.roll(ww, tx, 1)
                if tx > 0:
                    t[:, :tx] = False
                elif tx < 0:
                    t[:, tx:] = False
                iou = (t & rw).sum() / max((t | rw).sum(), 1)
                if iou > best[0]:
                    best = (float(iou), roll, float(s), tx, int(ty))
    return best


def grid(view):
    lo, hi = YAW[view]
    yaws = list(range(lo, hi + 1, 5))
    elevs = list(range(ELEV[0], ELEV[1] + 1, 5))
    return yaws, elevs, list(FOCALS)


def stage(view, cands, tag, work):
    frame = frame_px(view)
    jobs = [dict(yaw=c[0], elev=c[1], focal=c[2], dist=dist_for(c[2]), frame=frame) for c in cands]
    masks = run_batch(jobs, tag, work)
    ref = load_ref(view)
    out = []
    for c, m in zip(cands, masks):
        out.append((fit_image(ref, m, view),) + tuple(c))
    return out


def calibrate(view, work):
    import numpy as np
    yaws, elevs, foc = grid(view)
    cands = [(y, e, f) for y in yaws for e in elevs for f in foc]
    coarse = stage(view, cands, view + "_coarse", work)
    coarse.sort(key=lambda r: -r[0][0])
    b = coarse[0]
    print(view, "coarse best", b[0][0], b[1:], flush=True)
    # refine around the best
    by, be, bf = b[1:]
    fcands = [(by + dy, be + de, min(150, max(35, int(round(bf * m))))) for dy in (-3, -1.5, 0, 1.5, 3) for de in (-2.5, -1.25, 0, 1.25, 2.5)
              for m in (0.8, 0.9, 1.0, 1.12, 1.25)]
    fine = stage(view, fcands, view + "_fine", work)
    fine.sort(key=lambda r: -r[0][0])
    return coarse, fine


CONS_YAW = {"front": (-10, 10), "threeq": (-50, -30), "side": (-100, -80), "back": (-200, -170), "backq": (-270, -200)}


def consensus(work, step=5):
    """One camera (elevation, focal, distance) for all five views; yaw free per view inside CONS_YAW.
    Roll is 0 (turntable); scale is shared; each view keeps only a sole-aligned shift."""
    import numpy as np
    views = list(BOXES)
    elevs = [-10, -7.5, -5, -2.5, 0, 2.5, 5]
    focs = [70, 85, 100, 120, 150]
    refs = {v: load_ref(v) for v in views}
    table = {}          # (elev, focal) -> {view: (iou, yaw, s)}
    for v in views:
        lo, hi = CONS_YAW[v]
        yaws = list(range(lo, hi + 1, step))
        cands = [(y, e, f) for y in yaws for e in elevs for f in focs]
        frame = frame_px(v)
        masks = run_batch([dict(yaw=c[0], elev=c[1], focal=c[2], dist=dist_for(c[2]), frame=frame) for c in cands],
                          v + "_cons", work)
        for c, m in zip(cands, masks):
            r = fit_image(refs[v], m, v, rolls=(0,))
            cur = table.setdefault((c[1], c[2]), {}).get(v)
            if cur is None or r[0] > cur[0]:
                table[(c[1], c[2])][v] = (r[0], c[0], r[2])
        print("consensus stage", v, flush=True)
    best = max(table, key=lambda k: sum(x[0] for x in table[k].values()))
    sums = {k: round(sum(x[0] for x in table[k].values()), 4) for k in table}
    e, f = best
    s_common = float(np.exp(np.mean([np.log(x[2]) for x in table[best].values()])))
    # refine yaw per view at the chosen camera with the shared scale
    out = {}
    for v in views:
        y0 = table[best][v][1]
        yaws = [y0 + d for d in (-4, -3, -2, -1, 0, 1, 2, 3, 4)]
        frame = frame_px(v)
        masks = run_batch([dict(yaw=y, elev=e, focal=f, dist=dist_for(f, s_common), frame=frame) for y in yaws], v + "_consfine", work)
        res = [(fit_image(refs[v], m, v, rolls=(0,), scales=[1.0]), y) for m, y in zip(masks, yaws)]
        (iou, roll, s1, tx, ty), yaw = max(res, key=lambda r: r[0][0])
        h = frame[1]
        out[v] = dict(yaw_deg=yaw, roll_deg=0, shift_x=round(-tx / h, 5), shift_y=round(ty / h, 5), fit_iou=round(iou, 4),
                      iou_at_yaw_5deg_grid=round(table[best][v][0], 4),
                      iou_by_yaw={str(y): round(r[0], 4) for r, y in res})
    return dict(elevation_deg=e, focal_mm=f, distance=round(dist_for(f, s_common), 4), image_scale=round(s_common, 3),
                look_at=list(LOOK), yaw_windows=CONS_YAW, sum_iou=sums[best], views=out,
                sum_iou_by_elev_focal={f"{k[0]}/{k[1]}": v for k, v in sorted(sums.items())},
                per_view_best_yaw_at_consensus_5deg_grid={v: table[best][v][1] for v in views},
                backq_iou_by_yaw_5deg=None)


def main_consensus():
    import numpy as np
    outdir = os.path.join(ROOT, "renders", "arthur", "r10_calibration")
    os.makedirs(outdir, exist_ok=True)
    jpath = os.path.join(ROOT, "docs", "reference", "ref_cameras.json")
    data = json.load(open(jpath))
    data["consensus"] = consensus(outdir)
    json.dump(data, open(jpath, "w"), indent=1)
    c = data["consensus"]
    print("CONSENSUS elev", c["elevation_deg"], "focal", c["focal_mm"], "dist", c["distance"], "scale", c["image_scale"])
    for v, x in c["views"].items():
        print(" ", v, x["yaw_deg"], x["fit_iou"])


def main():
    if "--consensus" in sys.argv:
        return main_consensus()
    import cv2
    import numpy as np
    args = sys.argv[1:]
    views = list(BOXES)
    outdir = os.path.join(ROOT, "renders", "arthur", "r10_calibration")
    if "--views" in args:
        i = args.index("--views"); views = args[i + 1].split(","); del args[i:i + 2]
    if "--out" in args:
        i = args.index("--out"); outdir = os.path.abspath(args[i + 1])
    os.makedirs(outdir, exist_ok=True)
    jpath = os.path.join(ROOT, "docs", "reference", "ref_cameras.json")
    data = json.load(open(jpath)) if os.path.exists(jpath) else {"free_fit": {}}
    for view in views:
        coarse, fine = calibrate(view, outdir)
        (iou, roll, s, tx, ty), yaw, elev, focal = fine[0]
        w, h = frame_px(view)
        dist = dist_for(focal, s)
        # image-space shift -> lens shift (VERTICAL fit: shift unit = frame height); tx/ty move content right/down
        shift_x, shift_y = -tx / h, ty / h
        # sharpness diagnostics from the coarse grid (best IoU per parameter value, others free)
        def prof(idx):
            d = {}
            for r in coarse:
                d[r[idx]] = max(d.get(r[idx], 0), r[0][0])
            return {str(k): round(v, 3) for k, v in sorted(d.items())}
        data["free_fit"][view] = dict(
            yaw_deg=yaw, elevation_deg=elev, focal_mm=focal, distance=round(dist, 4), roll_deg=roll,
            look_at=list(LOOK), shift_x=round(shift_x, 5), shift_y=round(shift_y, 5), image_scale=round(s, 3),
            crop_box_page01=list(BOXES[view]), crop_box_turnaround_crop="not present (crop has 4 figures, no soles)",
            frame_px=[w, h], collar_row_crop_px=COLLAR_ROW[view], best_iou_diagnostic=round(iou, 4),
            iou_profile_yaw=prof(1), iou_profile_elev=prof(2), iou_profile_focal=prof(3),
            top5_coarse=[dict(iou=round(r[0][0], 4), yaw=r[1], elev=r[2], focal=r[3]) for r in coarse[:5]])
        json.dump(data, open(jpath, "w"), indent=1)
        print(view, "FINAL", data["free_fit"][view]["yaw_deg"], data["free_fit"][view]["elevation_deg"], focal, iou, flush=True)
    print("wrote", jpath)


if bpy is not None:
    blender_batch()
elif __name__ == "__main__":
    main()
