"""Milestone 1a: register a Hunyuan3D full-figure mesh to the character's world frame.

    E:/tools3d/venv/Scripts/python.exe tools/genmodel/register.py [--input PATH] [--tag NAME]

Input (default assets/external/hunyuan_guides/full_mv.ply) is Y-up, +Z front, ~2 units tall.
Output frame = assets/meshes/arthur: Z-up, face toward -Y, boot soles on z=0, metres.

1. Axis swap (x, -z, y).
2. Repair: keep the largest connected component (floaters dropped), fill open boundary loops.
3. Level: the boot soles (lowest 6 mm of each foot) are fitted with a plane, which is turned
   to horizontal; feet then put on z=0.
4. Scale, yaw, x/y position and a bounded width/depth correction (the generator's profile is
   deeper than the reference side view) fitted to the reference silhouettes through the calibrated
   consensus cameras (all five turnaround views, IoU of the filled silhouette), so the figure
   stands where the round-9 body stood when the cameras were calibrated. The result's height is
   compared with assets/meshes/arthur (r9) in the log.
Writes OUT/<tag>/registered.ply and registration.json (all parameters and the per-view IoU).
"""
import argparse
import json
import os
import sys
import time

import numpy as np
from scipy.optimize import minimize
from scipy.spatial.transform import Rotation

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402


ANISO = 0.12          # width/depth corrections allowed (free within +-12 %)


def repair(v, f):
    trimesh = C.tlib()
    m = trimesh.Trimesh(v, f, process=True)
    parts = m.split(only_watertight=False)
    n_parts = len(parts)
    if n_parts > 1:
        m = max(parts, key=lambda p: len(p.faces))
    holes_before = not m.is_watertight
    if holes_before:
        trimesh.repair.fill_holes(m)
    trimesh.repair.fix_normals(m)
    info = dict(components_in=n_parts, dropped_components=n_parts - 1, had_holes=bool(holes_before),
                watertight=bool(m.is_watertight), verts=len(m.vertices), faces=len(m.faces))
    return np.asarray(m.vertices), np.asarray(m.faces), info


def level_soles(v):
    z0 = v[:, 2].min()
    sole = v[v[:, 2] < z0 + 0.012 * (np.ptp(v[:, 2]) / 1.0)]
    # plane z = a x + b y + c through the sole points, least squares
    A = np.c_[sole[:, 0], sole[:, 1], np.ones(len(sole))]
    a, b, c = np.linalg.lstsq(A, sole[:, 2], rcond=None)[0]
    n = np.array([-a, -b, 1.0])
    n /= np.linalg.norm(n)
    R, _ = Rotation.align_vectors([[0, 0, 1]], [n])
    return R.as_matrix(), float(np.degrees(np.arccos(n[2])))


def decimate(v, f, target=60000):
    import pymeshlab
    ms = pymeshlab.MeshSet()
    ms.add_mesh(pymeshlab.Mesh(v, f))
    ms.meshing_decimation_quadric_edge_collapse(targetfacenum=target, preservenormal=True)
    m = ms.current_mesh()
    return m.vertex_matrix(), m.face_matrix()


def place(v, s, yaw, tx, ty, kx=1.0, ky=1.0):
    R = Rotation.from_euler("z", yaw, degrees=True).as_matrix()
    c = np.array([np.median(v[:, 0]), np.median(v[:, 1]), 0.0])
    w = (v - c) @ R.T * s
    w[:, 0] *= kx         # width / depth corrections (the generator bloats the profile)
    w[:, 1] *= ky
    w[:, 2] -= w[:, 2].min()
    w[:, 0] += tx
    w[:, 1] += ty
    return w


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default=os.path.join(C.GUIDES, "full_mv.ply"))
    ap.add_argument("--tag", default=None)
    a = ap.parse_args()
    tag = a.tag or os.path.splitext(os.path.basename(a.input))[0]
    out = os.path.join(C.OUT, tag)
    os.makedirs(out, exist_ok=True)
    t0 = time.time()
    v, f = C.load_mesh(a.input)
    w = np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1)
    w, f, rep = repair(w, f)
    print("repair", rep, flush=True)
    Rl, tilt = level_soles(w)
    w = w @ Rl.T
    print(f"level: sole plane tilt {tilt:.2f} deg removed", flush=True)
    # coarse scale to r9 height so the optimiser starts close
    r9_top = max(C.load_mesh(os.path.join(C.OLD, p))[0][:, 2].max() for p in ("hair.ply", "head.ply"))
    s0 = r9_top / np.ptp(w[:, 2])
    dv, df = decimate(w, f)
    refs = {vw: C.ref_mask(vw, 2) for vw in C.VIEWS}

    def ious(x):
        s, yaw, tx, ty, kx, ky = x
        p = place(dv, s0 * s, yaw, tx, ty, kx, ky)
        r = {}
        for vw in C.VIEWS:
            m = C.raster_mask(vw, p, df, 2)
            r[vw] = (m & refs[vw]).sum() / max((m | refs[vw]).sum(), 1)
        return r

    def cost(x):
        pen = 4.0 * (max(0, abs(x[4] - 1) - ANISO) + max(0, abs(x[5] - 1) - ANISO))
        return -sum(ious(x).values()) + pen

    best = None
    for yaw0 in (-6, 0, 6):
        for s in (0.94, 1.0, 1.06):
            c = cost([s, yaw0, 0, 0, 1, 1])
            if best is None or c < best[0]:
                best = (c, [s, yaw0, 0.0, 0.0, 1.0, 1.0])
    res = minimize(cost, best[1], method="Nelder-Mead",
                   options=dict(initial_simplex=np.array(best[1]) + np.vstack([np.zeros(6), np.diag([0.03, 3, 0.02, 0.02, 0.04, 0.04])]),
                                xatol=1e-3, fatol=1e-4, maxiter=400))
    s, yaw, tx, ty, kx, ky = res.x
    iou = ious(res.x)
    print("fit", dict(scale=s0 * s, yaw=yaw, tx=tx, ty=ty, kx=kx, ky=ky), {k: round(float(x), 4) for k, x in iou.items()}, flush=True)
    W = place(w, s0 * s, yaw, tx, ty, kx, ky)
    # also report at the r9 height for comparison
    C.save_mesh(os.path.join(out, "registered.ply"), W, f)
    info = dict(input=os.path.relpath(a.input, C.ROOT), repair=rep, sole_tilt_deg=tilt, scale=float(s0 * s),
                yaw_deg=float(yaw), tx=float(tx), ty=float(ty), width_k=float(kx), depth_k=float(ky), height=float(W[:, 2].max()), r9_top=float(r9_top),
                bounds=[W.min(0).round(4).tolist(), W.max(0).round(4).tolist()],
                iou=dict((k, round(float(x), 4)) for k, x in iou.items()),
                transform="w=(x,-z,y); repair; level R; centre on median xy; rotate yaw about z; scale; x*=width_k, y*=depth_k; z-=min; +tx,ty")
    json.dump(info, open(os.path.join(out, "registration.json"), "w"), indent=1)
    print(json.dumps(info, indent=1))
    print(f"done in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
