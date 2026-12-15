"""Milestone 1d (head option): place the candidate-D head (assets/meshes/arthur_r10/candD,
built from head_mv, with eyes) on the generated body, in place of the generated model's own head.

    E:/tools3d/venv/Scripts/python.exe tools/genmodel/align_head.py [--tag full_mv]

Trimmed similarity ICP (rotation, uniform scale, translation) of candD's face + ears onto the
registered generated mesh's skin above the chin, started from the nose tips and the ear-to-ear
width. The rotation is free, so candD takes the generated head's upward tilt (the turnaround's).
Writes OUT/<tag>/candD/head.ply, hair.ply, eyes.json (eye centres / radius transformed) and
align.json.
"""
import argparse
import json
import os
import sys

import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
from segment import HEIGHTS  # noqa: E402

CAND = os.path.join(C.ROOT, "assets", "meshes", "arthur_r10", "candD")


def umeyama(A, B):
    """Similarity (s, R, t) minimising |s R A + t - B|."""
    ma, mb = A.mean(0), B.mean(0)
    a, b = A - ma, B - mb
    U, S, Vt = np.linalg.svd(b.T @ a / len(A))
    D = np.eye(3)
    D[2, 2] = np.sign(np.linalg.det(U @ Vt))
    R = U @ D @ Vt
    s = np.trace(np.diag(S) @ D) / ((a ** 2).sum() / len(A))
    return s, R, mb - s * R @ ma


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="full_mv")
    a = ap.parse_args()
    out = os.path.join(C.OUT, a.tag)
    v, f = C.load_mesh(os.path.join(out, "registered.ply"))
    lab = np.load(os.path.join(out, "labels.npy"))
    Hm = v[:, 2].max()
    tgt = v[(lab == C.PARTS.index("skin")) & (v[:, 2] > HEIGHTS["chin"] * Hm + 0.01)]
    hv, hf = C.load_mesh(os.path.join(CAND, "head.ply"))
    src_all = hv
    src = hv[hv[:, 2] > 0.74]
    rng = np.random.default_rng(0)
    src = src[rng.choice(len(src), min(40000, len(src)), replace=False)]
    tgt = tgt[rng.choice(len(tgt), min(60000, len(tgt)), replace=False)]
    tip_s = src[np.argmin(src[:, 1] + 10 * (src[:, 2] < 0.8))]
    hd = v[v[:, 2] > 0.74 * Hm]
    tip_t = hd[np.argmin(hd[:, 1])]
    s0 = np.ptp(tgt[:, 0]) / np.ptp(src[:, 0])
    s, R, t = s0, np.eye(3), tip_t - s0 * tip_s
    tree = cKDTree(tgt)
    for it in range(60):
        P = s * src @ R.T + t
        d, j = tree.query(P)
        keep = d < np.quantile(d, 0.7)
        s, R, t = umeyama(src[keep], tgt[j[keep]])
    P = s * src @ R.T + t
    d, _ = tree.query(P)
    ang = np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1)))
    print(f"ICP: scale {s:.4f}, rotation {ang:.1f} deg, median residual {np.median(d) * 1000:.1f} mm")
    od = os.path.join(out, "candD")
    os.makedirs(od, exist_ok=True)
    tf = lambda X: s * np.asarray(X) @ R.T + t
    C.save_mesh(os.path.join(od, "head.ply"), tf(src_all), hf)
    rv, rf = C.load_mesh(os.path.join(CAND, "hair.ply"))
    C.save_mesh(os.path.join(od, "hair.ply"), tf(rv), rf)
    E = json.load(open(os.path.join(CAND, "eyes.json")))
    eyes = {k: tf(c).tolist() for k, c in E["eyes"].items()}
    gaze = (R @ np.array(E["gaze"])).tolist()
    json.dump(dict(eyes=eyes, eye_radius=E["eye_radius"] * s, head_scale=E["head_scale"] * s, gaze=gaze),
              open(os.path.join(od, "eyes.json"), "w"), indent=1)
    json.dump(dict(scale=s, R=R.tolist(), t=t.tolist(), rotation_deg=ang, median_residual_mm=float(np.median(d) * 1000)),
              open(os.path.join(od, "align.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
