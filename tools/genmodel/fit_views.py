"""Milestone 1b, step 1: fit the views used to colour the mesh.

    E:/tools3d/venv/Scripts/python.exe tools/genmodel/fit_views.py [--tag full_mv] [--inputs PREFIX]

The Hunyuan input images (assets/external/hunyuan_guides/<PREFIX>_input_{front,right,back}.png,
1024 px, RGBA with the figure's alpha) are the pictures the mesh was generated from; they are
higher resolution than the page01 crops and line up with the mesh almost exactly. Each is fitted
as an orthographic view of the registered mesh (orbit yaw near 0 / -90 / 180, scale, offsets)
by silhouette IoU against its alpha. The calibrated reference cameras (threeq, backq, and the
page01 front/side/back) are used as they are.
Writes OUT/<tag>/views.json.
"""
import argparse
import json
import os
import sys

import numpy as np
from scipy.optimize import minimize

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
from register import decimate  # noqa: E402

NOMINAL = {"front": 0.0, "right": -90.0, "back": 180.0}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="full_mv")
    ap.add_argument("--inputs", default="full_mv")
    a = ap.parse_args()
    out = os.path.join(C.OUT, a.tag)
    v, f = C.load_mesh(os.path.join(out, "registered.ply"))
    dv, df = decimate(v, f, 80000)
    res = {}
    for name, y0 in NOMINAL.items():
        path = os.path.join(C.GUIDES, f"{a.inputs}_input_{name}.png")
        img, mask = C.input_image(path)
        import cv2
        h = 512
        sm = cv2.resize(mask.astype(np.uint8), (h, h), interpolation=cv2.INTER_AREA) > 0
        ys, xs = np.nonzero(sm)
        a0 = (ys.max() - ys.min()) / np.ptp(v[:, 2])

        def mk(x):
            yaw, sc, bu, bv = x
            return C.Projector(name, "ortho", None, sm, ortho=dict(yaw=yaw, a=a0 * sc, bu=bu, bv=bv))

        def iou(x):
            m = C.raster(mk(x), dv, df)
            return (m & sm).sum() / max((m | sm).sum(), 1)

        P = mk([y0, 1, 0, ys.max()])
        uv, _ = P.project(dv)
        bu0 = xs.mean() - uv[:, 0].mean()
        best = None
        for dy in (-10, -5, 0, 5, 10):
            x = [y0 + dy, 1.0, bu0, float(ys.max())]
            c = iou(x)
            if best is None or c > best[0]:
                best = (c, x)
        r = minimize(lambda x: -iou(x), best[1], method="Nelder-Mead",
                     options=dict(initial_simplex=np.array(best[1]) + np.vstack([np.zeros(4), np.diag([3, 0.03, 6, 6])]),
                                  xatol=1e-3, fatol=1e-5, maxiter=300))
        yaw, sc, bu, bv = r.x
        k = mask.shape[0] / h
        res[name] = dict(kind="ortho", image=os.path.relpath(path, C.ROOT), yaw=float(yaw), a=float(a0 * sc * k),
                         bu=float(bu * k), bv=float(bv * k), iou=float(-r.fun))
        print(name, {kk: round(vv, 4) if isinstance(vv, float) else vv for kk, vv in res[name].items()}, flush=True)
        # overlay for checking
        Pf = C.Projector(name, "ortho", img, mask, ortho=res[name])
        m = C.raster(Pf, v, f)
        ov = img.copy()
        ov[m & ~mask] = (200, 40, 200)
        ov[mask & ~m] = (200, 200, 40)
        edge = cv2.Canny(m.astype(np.uint8) * 255, 50, 150) > 0
        ov[edge] = (0, 255, 0)
        os.makedirs(os.path.join(C.REN, "debug"), exist_ok=True)
        cv2.imwrite(os.path.join(C.REN, "debug", f"viewfit_{name}.png"), cv2.resize(ov, (512, 512), interpolation=cv2.INTER_AREA))
    json.dump(res, open(os.path.join(out, "views.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
