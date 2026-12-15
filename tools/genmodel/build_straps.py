"""Milestone 1c: suspenders as clean new geometry (straps, buckles, tabs, buttons).

    E:/tools3d/venv/Scripts/python.exe tools/genmodel/build_straps.py [--tag full_mv]

The generator's straps are 2-3 mm ridges fused into the knit, too faint and lumpy to cut out.
They are rebuilt along the centre lines found in segment.py (straps.json: the reference straps
traced in the front/back input images, snapped to the surface, joined over each shoulder):
* centre line resampled every 4 mm and low-passed, laid on the sweater's outer surface
  (raw/sweater.ply) and lifted LIFT off it along the surface normal;
* strap = rounded-rectangle section WIDTH x THICK swept along it; the last FRONT_TAB / BACK_TAB
  metres at each end are the narrower leather tab;
* front: a metal buckle frame (two rectangular loops) where the strap meets the tab; tab ends
  (front and back) carry a round button on the shorts waistband.
Writes OUT/<tag>/raw/suspenders.ply (and suspenders.ply directly: it is already clean).
"""
import argparse
import json
import os
import sys

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

WIDTH, THICK, LIFT = 0.020, 0.0035, 0.0015
TAB_W = 0.013
FRONT_TAB, BACK_TAB = 0.050, 0.035
BUCKLE = (0.024, 0.018, 0.0024)       # outer width, height, bar radius*2
BUTTON_R, BUTTON_T = 0.0055, 0.0030
NSEC = 10
OUTER = 0.0035


def resample(L, step=0.004):
    seg = np.linalg.norm(np.diff(L, axis=0), axis=1)
    s = np.r_[0, np.cumsum(seg)]
    n = max(int(s[-1] / step), 4)
    t = np.linspace(0, s[-1], n)
    return np.stack([np.interp(t, s, L[:, i]) for i in range(3)], 1), t


def section(w, h, n=NSEC):
    """Rounded rectangle section points (u across, v normal), counter-clockwise."""
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    c, s = np.cos(a), np.sin(a)
    p = 4.0                                  # superellipse exponent: flat faces, round edges
    u = np.sign(c) * np.abs(c) ** (2 / p) * w / 2
    v = np.sign(s) * np.abs(s) ** (2 / p) * h / 2
    return np.stack([u, v], 1)


def sweep(C3, U, Nn, widths, h):
    secs = []
    for i in range(len(C3)):
        sec = section(widths[i], h)
        secs.append(C3[i] + sec[:, :1] * U[i] + (sec[:, 1:] + h / 2) * Nn[i])
    V = np.concatenate(secs)
    n = NSEC
    F = []
    for i in range(len(C3) - 1):
        for k in range(n):
            a, b = i * n + k, i * n + (k + 1) % n
            c, d = a + n, b + n
            F += [(a, b, d), (a, d, c)]
    # caps
    base = len(V)
    V = np.vstack([V, C3[0] + Nn[0] * h / 2, C3[-1] + Nn[-1] * h / 2])
    last = (len(C3) - 1) * n
    for k in range(n):
        F.append((base, (k + 1) % n, k))
        F.append((base + 1, last + k, last + (k + 1) % n))
    return V, np.array(F)


def ring_box(center, U, Nn, T, w, hgt, r):
    """Rectangular wire loop (buckle frame) in the plane of U (across) and T (along)."""
    pts = []
    for (x, y) in [(-w / 2, -hgt / 2), (w / 2, -hgt / 2), (w / 2, hgt / 2), (-w / 2, hgt / 2)]:
        pts.append(center + x * U + y * T)
    pts.append(pts[0])
    P = np.array(pts)
    D, _ = resample(P, 0.0015)
    # tube around the closed path
    Vs, Fs = [], []
    m = 8
    ang = np.linspace(0, 2 * np.pi, m, endpoint=False)
    for i in range(len(D)):
        t = D[(i + 1) % len(D)] - D[i - 1]
        t /= np.linalg.norm(t) + 1e-12
        a = np.cross(t, Nn)
        a /= np.linalg.norm(a) + 1e-12
        for q in ang:
            Vs.append(D[i] + r * (np.cos(q) * a + np.sin(q) * Nn) + Nn * (r + 0.0005))
    n = len(D)
    for i in range(n - 1):
        for k in range(m):
            a0, b0 = i * m + k, i * m + (k + 1) % m
            Fs += [(a0, a0 + m, b0 + m), (a0, b0 + m, b0)]
    return np.array(Vs), np.array(Fs)


def button(center, Nn, r=BUTTON_R, t=BUTTON_T):
    a = np.cross(Nn, [0, 0, 1.0])
    if np.linalg.norm(a) < 1e-6:
        a = np.array([1.0, 0, 0])
    a /= np.linalg.norm(a)
    b = np.cross(Nn, a)
    m = 20
    ang = np.linspace(0, 2 * np.pi, m, endpoint=False)
    V = []
    for lvl, rr in ((0.0, r), (t * 0.75, r), (t, r * 0.8)):
        for q in ang:
            V.append(center + Nn * lvl + rr * (np.cos(q) * a + np.sin(q) * b))
    V += [center, center + Nn * t]
    V = np.array(V)
    F = []
    for L in range(2):
        for k in range(m):
            p0, p1 = L * m + k, L * m + (k + 1) % m
            F += [(p0, p1, p1 + m), (p0, p1 + m, p0 + m)]
    c0, c1 = 3 * m, 3 * m + 1
    for k in range(m):
        F.append((c0, (k + 1) % m, k))
        F.append((c1, 2 * m + k, 2 * m + (k + 1) % m))
    return V, np.array(F)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="full_mv")
    a = ap.parse_args()
    out = os.path.join(C.OUT, a.tag)
    trimesh = C.tlib()
    sw = trimesh.load(os.path.join(out, "raw", "sweater.ply"), process=False)
    sh = trimesh.load(os.path.join(out, "raw", "shorts.ply"), process=False)
    surf = trimesh.util.concatenate([sw, sh])
    SV, SN = np.asarray(surf.vertices), np.asarray(surf.vertex_normals)
    # outer walls only (within OUTER of the registered surface; the inner walls are 5-8 mm in)
    rv, _ = C.load_mesh(os.path.join(out, "registered.ply"))
    dd, _ = cKDTree(rv).query(SV, workers=-1)
    outer = dd < OUTER
    SV, SN = SV[outer], SN[outer]
    tree = cKDTree(SV)
    lines = json.load(open(os.path.join(out, "straps.json")))
    Vall, Fall = [], []

    def add(V, F):
        Fall.append(F + sum(len(x) for x in Vall))
        Vall.append(V)

    for side, L in lines.items():
        L = np.array(L)
        keep = np.r_[True, np.linalg.norm(np.diff(L, axis=0), axis=1) > 1e-4]
        L = L[keep]
        P, s = resample(L)
        P = gaussian_filter1d(P, 2.0, axis=0, mode="nearest")
        # lay on the sweater's outer surface: nearest surface point (the shells' outward
        # normals), centre line low-passed between projections so it runs straight like a strap
        # under tension instead of following every lump
        for it in range(4):
            d, j = tree.query(P)
            Nn = SN[j] / (np.linalg.norm(SN[j], axis=1, keepdims=True) + 1e-12)
            P = SV[j] + Nn * LIFT
            P = gaussian_filter1d(P, 5.0, axis=0, mode="nearest")
        d, j = tree.query(P)
        Nn = gaussian_filter1d(SN[j], 4.0, axis=0, mode="nearest")
        Nn /= np.linalg.norm(Nn, axis=1, keepdims=True)
        P = SV[j] + Nn * LIFT
        P = gaussian_filter1d(P, 2.0, axis=0, mode="nearest")
        T = np.gradient(P, axis=0)
        T /= np.linalg.norm(T, axis=1, keepdims=True)
        U = np.cross(T, Nn)
        U /= np.linalg.norm(U, axis=1, keepdims=True)
        Nn = np.cross(U, T)
        sl = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        total = sl[-1]
        # P runs front tab end -> shoulder -> back tab end
        w = np.full(len(P), WIDTH)
        front_tab = sl < FRONT_TAB
        back_tab = sl > total - BACK_TAB
        w[front_tab | back_tab] = TAB_W
        # smooth width transition
        w = gaussian_filter1d(w, 1.0, mode="nearest")
        V, F = sweep(P, U, Nn, w, THICK)
        add(V, F)
        # buckle at the strap / tab junction (front)
        i = int(np.searchsorted(sl, FRONT_TAB))
        bv, bf = ring_box(P[i] + Nn[i] * THICK * 0.6, U[i], Nn[i], T[i], BUCKLE[0], BUCKLE[1], BUCKLE[2] / 2)
        add(bv, bf)
        bv, bf = ring_box(P[i] + Nn[i] * THICK * 0.6, U[i], Nn[i], T[i], BUCKLE[0] * 0.62, BUCKLE[1] * 0.5, BUCKLE[2] / 2.4)
        add(bv, bf)
        # buttons at both tab ends
        for j in (2, len(P) - 3):
            cv, cf = button(P[j] + Nn[j] * THICK, Nn[j])
            add(cv, cf)
    V = np.concatenate(Vall)
    F = np.concatenate(Fall)
    C.save_mesh(os.path.join(out, "raw", "suspenders.ply"), V, F)
    C.save_mesh(os.path.join(out, "suspenders.ply"), V, F)
    print("suspenders", len(V), "verts", len(F), "faces")


if __name__ == "__main__":
    main()
