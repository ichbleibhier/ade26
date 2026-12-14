"""Sculpt Arthur (v2) as signed-distance fields and export one PLY mesh per clay part.

Usage:  python tools/sculpt/arthur_sculpt.py [--res-scale 1.0] [--parts head,hair,...]
        python tools/sculpt/arthur_sculpt.py --expression determined --parts head,hair

Proportions are measured from the approved turnaround (docs/ARTHUR_REFERENCE_ANALYSIS.md):
total height H = 1.0 Blender unit from boot sole to hair tips (1 BU ~ 25 cm of real puppet).
Axes: +Z up, Arthur faces -Y, his RIGHT side is -X.

Outputs (assets/meshes/arthur/, or assets/meshes/arthur/expr_<name>/ for expressions):
  <part>.ply      triangle mesh; vertex colours are paint masks (see each part's masks())
  landmarks.json  points the Blender scripts need (eyes, strap paths, joints)
"""
import argparse
import json
import os
import sys
import time

import numpy as np
from skimage.measure import marching_cubes
import mesh_clean

sys.path.insert(0, os.path.dirname(__file__))
from sdf import (Local, Noise3, catmull, ellipsoid, frame, gradient, intersect,  # noqa: E402
                 length, norm, round_box, round_cone, smax, smin, sphere,
                 subtract, surface_along, torus, tube, union)

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
from arthur_dims import *  # noqa: E402,F401,F403  (landmarks shared with the part modules)
from parts_boots import boots_parts, socks_parts  # noqa: E402
from parts_hands import HAND_JOINTS, hand  # noqa: E402

# ============================================================= expressions
# Replacement-style faces: each expression re-sculpts the head + brows with these knobs.
EXPRESSIONS = {
    #  lid: drop for R/L lids (more negative = heavier); brow_in/out: lift of the brow ends;
    #  corner/centre: mouth shape; width: mouth width scale; open: mouth opening; gaze target
    "neutral":      dict(lid=(-0.0085, -0.0074), brow_in=0.0, brow_out=0.0, corner=-0.0045,
                         centre=0.0, width=1.0, open=0.0, gaze=(0.38, -1.0, 0.42)),   # pupils just under the lid, up-right
    "determined":   dict(lid=(-0.0036, -0.0031), brow_in=-0.008, brow_out=0.002, corner=-0.002,
                         centre=-0.001, width=0.9, open=0.0, gaze=(0.0, -1.0, 0.95)),
    "exertion":     dict(lid=(-0.0001, -0.0021), brow_in=-0.006, brow_out=-0.004, corner=0.002,
                         centre=0.0, width=1.25, open=0.006, gaze=(0.1, -1.0, 1.1)),
    "disappointed": dict(lid=(-0.0086, -0.0081), brow_in=0.006, brow_out=-0.004, corner=-0.007,
                         centre=0.001, width=0.95, open=0.0, gaze=(0.0, -1.0, 0.55)),
    "confused":     dict(lid=(-0.0021, -0.0066), brow_in=0.004, brow_out=0.006, corner=-0.003,
                         centre=0.0, width=0.85, open=0.002, gaze=(-0.5, -1.0, 0.95)),
    "frustrated":   dict(lid=(-0.0059, -0.0059), brow_in=-0.009, brow_out=0.0, corner=-0.006,
                         centre=0.002, width=1.05, open=0.0, gaze=(0.3, -1.0, 0.85)),
    "realization":  dict(lid=(0.0004, 0.0009), brow_in=0.009, brow_out=0.006, corner=-0.001,
                         centre=0.0, width=0.8, open=0.004, gaze=(0.0, -1.0, 0.9)),
    "satisfied":    dict(lid=(-0.0076, -0.0069), brow_in=0.002, brow_out=0.001, corner=0.0015,
                         centre=0.0, width=1.05, open=0.0, gaze=(-0.2, -1.0, 0.85)),
    "smile":        dict(lid=(-0.0073, -0.0063), brow_in=0.003, brow_out=0.002, corner=0.0035,
                         centre=0.0005, width=1.1, open=0.0, gaze=(-0.15, -1.0, 0.9)),
}
EXPR = dict(EXPRESSIONS["neutral"])


# iter3: head and hair were rebuilt from measured reference landmarks in parts_head.py
import parts_head as PH  # noqa: E402

head_base = PH.head_base
front_pt = PH.front_pt


def head_parts():
    return PH.head_parts(EXPR)


def hair_parts():
    return PH.hair_parts(EXPR)


def body_skin_parts():
    pieces = []
    loc = []
    for side, var in (("R", 0.0), ("L", 0.07)):
        out = -1 if side == "R" else 1
        pieces.append(round_cone(ELBOW[side], WRIST[side], 0.058, 0.05))   # r4: thick forearm fills the cuff
        pieces.append(round_cone(np.add(SHOULDER[side], (0, 0, -0.05)), ELBOW[side], 0.05, 0.058))   # r3: upper arm inside the sleeve
        pieces.append(round_cone((HIP_X * out, 0.0, 0.3), (FOOT_X[side], 0.006, 0.17), 0.043, 0.038))
        loc.append(hand(side, var))
    skin = union(*pieces)

    def masks(p):
        red = np.zeros(len(p))
        for side in ("R", "L"):
            dz = WRIST[side][2] - p[:, 2]
            near = np.abs(p[:, 0] - WRIST[side][0]) < 0.16
            red = np.maximum(red, np.clip((dz - 0.17) / 0.08, 0, 1) * 0.6 * near)
        z = np.zeros(len(p))
        return np.stack([red, z, z], -1)
    noise = [(9.0, 0.0024, 3), (28.0, 0.0008, 2)]
    return skin, loc, noise, masks, ((-0.43, -0.3, 0.13), (0.43, 0.15, 0.7))


# ============================================================= SWEATER
HEM_Z = 0.567           # r3: sweater hem; bunches ~0.015 over the raised waistband
WB_LO, WB_TOP = 0.502, 0.592   # r3: waistband raised 0.017 (hem unchanged)
STRAP_X = 0.125         # suspender straps run straight and vertical at this |x|
WAIST_C = (0.0, -0.022)
WAIST_R = (0.155, 0.122)


def sleeve_shoulder(side):
    return np.array(SHOULDER[side], float)


COLLAR_TILT = 0.69
COLLAR_AX = (0, -COLLAR_TILT, 1)


def collar_c(y):
    """Height of the collar-ring centre plane (tilted: front dips under the chin, back rises)."""
    return 0.791 + COLLAR_TILT * (y + 0.06)


def collar_limit(p):
    """Top of the sweater: the collar plane at the neck, one 28-30 degree slope out to the shoulder."""
    ax = np.abs(p[:, 0])
    return collar_c(p[:, 1]) - 0.019 - 0.42 * np.maximum(ax - 0.075, 0)


def sweater_body(sleeves=True):
    """r3: soft round barrel (widest mid chest), one straight slope from collar to a low round
    shoulder point, hem bunched over the raised waistband (round all the way round)."""
    L_ = float(HEAD_LIFT[2])
    barrel = ellipsoid((0, -0.02, 0.66), (0.222, 0.15, 0.105))
    belly = ellipsoid((0, -0.022, 0.612), (0.21, 0.165, 0.075))
    top = ellipsoid((0, 0.0, 0.74 + L_), (0.16, 0.1, 0.05))
    hump = ellipsoid((0, 0.05, 0.75 + L_), (0.13, 0.07, 0.06))
    # skirt: thin blouse edge ~0.012 proud of the waistband, a little more at the hips, none at front centre
    def skirt_f(p):
        d = np.sqrt(((p[:, 0]) / 0.192) ** 2 + ((p[:, 1] + 0.022) / 0.142) ** 2)
        return (d - 1.0) * 0.14
    skirt = intersect(skirt_f, lambda p: np.maximum(p[:, 2] - 0.62, 0.50 - p[:, 2]), k=0.02)
    s = union(barrel, belly, k=0.05)
    s = union(s, skirt, k=0.035)
    s = union(s, top, k=0.07)
    s = union(s, hump, k=0.08)
    # neck sleeve: fills the sweater up to the tilted collar plane so the roll sits on a closed tube
    def neck_f(p):
        r = np.sqrt(p[:, 0] ** 2 + (p[:, 1] + 0.06) ** 2) - 0.082
        top = p[:, 2] - (collar_c(p[:, 1]) - 0.014)
        return np.maximum(np.maximum(r, top), 0.66 - p[:, 2])
    s = union(s, neck_f, k=0.03)
    # hem cut first (torso only), then the sleeves are added so the arms are not trimmed
    hz = lambda p: HEM_Z - 0.012 * np.clip(np.abs(p[:, 1] + 0.022) / 0.1, 0, 1) ** 2 \
        + 0.002 * np.sin(19 * p[:, 0] + 7 * p[:, 1]) + 0.0015 * np.sin(31 * p[:, 1] - 11 * p[:, 0])
    s = intersect(s, lambda p: hz(p) - p[:, 2], k=0.006)
    if sleeves:
        for side in ("R", "L"):
            out = -1 if side == "R" else 1
            S = sleeve_shoulder(side)
            cap = sphere(S, 0.068)
            arm = round_cone(S, ELBOW[side], 0.068, 0.066)
            fill = round_cone((out * 0.085, -0.01, 0.745 + L_ - 0.045), S, 0.05, 0.068)   # collar-to-shoulder slope
            s = union(s, union(cap, arm, fill, k=0.03), k=0.05)
        s = intersect(s, lambda p: p[:, 2] - collar_limit(p), k=0.03)
    return s


def waist_field(p):
    """Elliptic-cylinder waistband (shared by shorts and suspender tabs)."""
    d = np.sqrt(((p[:, 0] - WAIST_C[0]) / WAIST_R[0]) ** 2 + ((p[:, 1] - WAIST_C[1]) / WAIST_R[1]) ** 2)
    return (d - 1.0) * min(WAIST_R)


def strap_body():
    """Surface the straps lie on: sweater plus the waistband it overhangs."""
    sw = sweater_body()
    wb = intersect(waist_field, lambda p: np.maximum(p[:, 2] - WB_TOP, WB_LO - p[:, 2]), k=0.0)
    return lambda p: np.minimum(sw(p), wb(p))


def strap_paths():
    """Suspender centre-lines on the surface: straight and vertical front, over the shoulder,
    parallel straight down the back (no X). Shared with the Blender build."""
    F = strap_body()
    paths = {}
    for side in ("R", "L"):
        s = -1 if side == "R" else 1
        x = STRAP_X * s
        fr = [surface_along(F, (x, -0.5, z), (0, 1, 0)) for z in (0.56, 0.6, 0.64, 0.675, 0.7)]
        c = np.array((x, 0.0, 0.68))
        arc = []
        for phi in np.radians(np.linspace(50, 130, 7)):
            d = np.array((0, -np.cos(phi), np.sin(phi)))
            arc.append(surface_along(F, c + d * 0.45, -d))
        bk = [surface_along(F, (x, 0.5, z), (0, -1, 0)) for z in (0.79, 0.72, 0.66, 0.6, 0.567)]
        paths[side] = catmull(fr + arc + bk, 6)
    return paths


def sweater_parts():
    s = sweater_body()
    loc = []
    for side in ("R", "L"):
        axis = norm(np.subtract(WRIST[side], ELBOW[side]))
        E = np.array(ELBOW[side])
        # r3: clean rolled cuff band ~0.06 tall, lower edge z ~0.495 (about 0.015 clear of the
        # hand), wrapping the forearm skin; the sleeve stops at the cuff and nothing reaches the hand
        L = 0.06
        c0 = E
        cuff = intersect(round_cone(c0 - axis * 0.05, c0 + axis * 0.12, 0.073, 0.073),
                         lambda p, c0=c0, axis=axis: np.maximum(-((p - c0) @ axis), (p - c0) @ axis - L),
                         k=0.012)
        s = union(s, cuff, k=0.012)
        loc.append(Local("subtract", torus(c0 + axis * (L * 0.5), 0.075, 0.004, axis), c0 - 0.12, c0 + 0.12, k=0.006))
        # trim everything of the sleeve past the cuff end (the rounded elbow end would hang lower)
        cut = c0 + axis * L
        sg = -1.0 if side == "R" else 1.0
        s = intersect(s, lambda p, cut=cut, axis=axis, sg=sg: np.where(
            (sg * p[:, 0] > 0.17) & (p[:, 2] < 0.6), (p - cut) @ axis, -1.0), k=0.006)
        lip = torus(cut - axis * 0.008, 0.062, 0.012, axis)
        loc.append(Local("union", lip, cut - 0.1, cut + 0.1, k=0.008))
    # collar: a distinct rolled tube ~0.022 tall, ~0.016 proud, with a crease where it meets the sweater
    cc = np.array((0, -0.06, float(collar_c(-0.06))))
    ax = np.array(COLLAR_AX, float)
    axn = ax / np.linalg.norm(ax)
    box = ((-0.16, -0.22, 0.68), (0.16, 0.1, 0.95))
    # thick lumpy mock-turtleneck roll: two overlapping tubes (~0.047 tall, ~0.025 thick)
    for dz in (-0.0105, 0.0105):
        loc.append(Local("union", torus(cc + axn * dz, 0.085, 0.0125, ax), box[0], box[1], k=0.012))
    for k_ in range(10):                               # soft lumps round the roll
        a_ = 2 * np.pi * (k_ + 0.37 * np.sin(k_ * 2.1)) / 10
        u = np.array((np.cos(a_), np.sin(a_), 0.0))
        yo = 0.085 * u[1] / np.sqrt(1 + COLLAR_TILT ** 2)     # horizontal y offset of a point on the tilted ring
        c_ = cc + np.array((0.085 * u[0], yo, COLLAR_TILT * yo)) + axn * (0.006 * np.sin(k_ * 3.3))
        loc.append(Local("union", sphere(c_, 0.0135), c_ - 0.03, c_ + 0.03, k=0.01))
    noise = [(6.0, 0.0045, 3), (17.0, 0.0014, 2)]
    return s, loc, noise, None, ((-0.42, -0.24, 0.32), (0.42, 0.2, 0.95))


# ============================================================= SUSPENDERS
def suspenders_parts():
    """Two separate dark leather straps (front, over the shoulder, back), each with a metal
    slide buckle on the chest and button tabs at the waistband front and back."""
    F = strap_body()
    paths = strap_paths()
    loc = []
    HALF = 0.0135
    for side, P in paths.items():
        s = -1 if side == "R" else 1
        # shell: surface-in-0.003 .. proud 0.0105 -> |F - 0.0037| < 0.0068
        shell = lambda p: np.abs(F(p) - 0.0037) - 0.0042
        Pn = P + np.array([gradient(F, q) for q in P]) * 0.0035
        tb = tube(Pn, [HALF] * len(P))
        strap = lambda p, tb=tb, shell=shell: smax(shell(p), tb(p), 0.002)
        loc.append(Local("union", strap, P.min(0) - 0.03, P.max(0) + 0.03, k=0.0))
        # slide buckle on the front strap
        q = surface_along(F, (STRAP_X * s, -0.5, 0.655), (0, 1, 0))
        n = gradient(F, q)
        W = norm(np.array((0, 0, 1.0)) - n * n[2])
        U = norm(np.cross(W, n))
        R = np.array([U, n, W])
        c = q + n * 0.0075
        outer = round_box(c, (0.0185, 0.0036, 0.0135), 0.003, R)
        inner = round_box(c, (0.0112, 0.02, 0.0072), 0.0015, R)
        bar = round_box(c + W * 0.002, (0.0185, 0.0045, 0.0022), 0.0015, R)
        buckle = union(subtract(outer, inner, k=0.0), bar, k=0.002)
        loc.append(Local("union", buckle, c - 0.04, c + 0.04, k=0.002))
        # button tabs at the waistband, front and back
        for yd, y0 in ((1, -0.5), (-1, 0.5)):
            q = surface_along(F, (STRAP_X * s, y0, 0.545), (0, yd, 0))
            n = gradient(F, q)
            W = norm(np.array((0, 0, 1.0)) - n * n[2])
            U = norm(np.cross(W, n))
            R = np.array([U, n, W])
            c = q + n * 0.0038 + W * 0.0
            tab = round_box(c, (0.0142, 0.0035, 0.02), 0.0028, R)
            loc.append(Local("union", tab, c - 0.05, c + 0.05, k=0.0))
            cb = q + n * 0.0085 - W * 0.006
            btn = round_box(cb, (0.0048, 0.0018, 0.0048), 0.0018, R)
            loc.append(Local("union", btn, cb - 0.03, cb + 0.03, k=0.002))
    base = lambda p: np.ones(len(p))
    noise = [(14.0, 0.0006, 2)]
    return base, loc, noise, None, ((-0.17, -0.2, 0.49), (0.17, 0.17, 0.9))


# ============================================================= SHORTS
def shorts_parts():
    """Soft baggy shorts: fitted waistband closed against the sweater hem, belt loops, front
    button, fly, seat seam, two wide separate leg tubes, lowered crotch, soft folds."""
    wb = intersect(waist_field, lambda p: np.maximum(p[:, 2] - WB_TOP, WB_LO - p[:, 2]), k=0.008)
    hips = ellipsoid((0, -0.015, 0.45), (0.165, 0.135, 0.12))
    s = union(wb, hips, k=0.045)
    for sx in (-1, 1):                       # soft baggy thigh bags: two distinct legs
        s = union(s, ellipsoid((0.108 * sx, -0.01, 0.385), (0.088, 0.128, 0.115)), k=0.04)
    for side in ("R", "L"):
        out = -1 if side == "R" else 1
        leg = round_cone((0.105 * out, 0.0, 0.40), (0.112 * out, -0.004, SHORTS_HEM + 0.01), 0.09, 0.085)
        s = union(s, leg, k=0.03)
    s = subtract(s, ellipsoid((0, 0.0, 0.17), (0.03, 0.3, 0.12)), k=0.03)
    s = intersect(s, lambda p: SHORTS_HEM + 0.004 * np.sin(41 * p[:, 0] + 13 * p[:, 1]) + 0.003 * np.sin(27 * p[:, 1] - 19 * p[:, 0]) - p[:, 2], k=0.003)
    loc = []

    def surf(x, z, y0=-0.5, yd=1):
        return surface_along(s, (x, y0, z), (0, yd, 0))

    def side_surf(y, z, x0):
        return surface_along(s, (x0, y, z), (-np.sign(x0), 0, 0))
    # belt loops: front x+-0.075, sides, back centre; run under the sweater hem roll
    loops = []
    for x in (-0.075, 0.075):
        loops.append([surf(x, z) for z in (0.522, 0.55, 0.575)])
    for x0 in (-0.5, 0.5):
        loops.append([side_surf(-0.02, z, x0) for z in (0.522, 0.55, 0.575)])
    loops.append([surf(0.0, z, 0.5, -1) for z in (0.522, 0.55, 0.575)])
    for pts in loops:
        pts = np.array(pts)
        n = np.array([gradient(s, q) for q in pts])
        pts = pts + n * 0.003
        loc.append(Local.tube("union", pts, [0.0058] * len(pts), k=0.003))
    # front button and fly
    qb = surf(0.0, 0.543)
    nb = gradient(s, qb)
    loc.append(Local("union", sphere(qb + nb * 0.002, 0.0095), qb - 0.03, qb + 0.03, k=0.004))
    fly = [surf(0.004, 0.48) , surf(0.008, 0.44), surf(0.0, 0.40)]
    fly = [surf(0.0, 0.525), surf(0.004, 0.45), surf(0.012, 0.40), surf(0.02, 0.36)]
    loc.append(Local.tube("subtract", [q + (0, -0.003, 0) for q in fly], [0.004] * len(fly), k=0.004))
    # vertical seat seam at the back
    seat = [surf(0.0, z, 0.5, -1) for z in (0.5, 0.43, 0.38, 0.34)]
    loc.append(Local.tube("subtract", [q + (0, 0.003, 0) for q in seat], [0.0035] * len(seat), k=0.004))
    # soft hanging folds over the thighs (wide, shallow)
    for sx in (-1, 1):
        for x, zs in ((0.125, (0.47, 0.42, 0.37)),):
            try:
                pts = [surf(sx * (x - 0.01 * i), z) + (0, -0.0065, 0) for i, z in enumerate(zs)]
            except ValueError:
                continue
            loc.append(Local.tube("subtract", pts, [0.012] * len(pts), k=0.03))
    noise = [(5.0, 0.0055, 3), (14.0, 0.0018, 2)]

    def masks(p):
        wear = np.clip((np.abs(p[:, 2] - SHORTS_HEM) < 0.012) * 1.0 + (p[:, 2] > 0.55), 0, 1)
        z = np.zeros(len(p))
        return np.stack([wear, z, z], -1)
    return s, loc, noise, masks, ((-0.25, -0.22, 0.245), (0.25, 0.22, 0.62))


# ============================================================= mesher / export
def grid_axes(lo, hi, h):
    n = np.ceil((hi - lo) / h).astype(int) + 1
    return [lo[i] + np.arange(n[i]) * h for i in range(3)], n


def eval_block(f, xs, ys, zs, chunk=1_500_000):
    nx, ny, nz = len(xs), len(ys), len(zs)
    out = np.empty((nx, ny, nz), dtype=np.float32)
    per_x = max(1, chunk // max(1, ny * nz))
    Y, Z = np.meshgrid(ys, zs, indexing="ij")
    for i0 in range(0, nx, per_x):
        xi = xs[i0:i0 + per_x]
        P = np.stack([np.repeat(xi, ny * nz), np.tile(Y.ravel(), len(xi)),
                      np.tile(Z.ravel(), len(xi))], -1)
        out[i0:i0 + len(xi)] = f(P).reshape(len(xi), ny, nz)
    return out


def evaluate(base, locs, noise, lo, hi, h):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    (xs, ys, zs), n = grid_axes(lo, hi, h)
    vol = eval_block(base, xs, ys, zs)
    for L in locs:
        i0 = np.clip(np.floor((L.lo - L.k - lo) / h).astype(int) - 1, 0, n - 1)
        i1 = np.clip(np.ceil((L.hi + L.k - lo) / h).astype(int) + 2, 0, n)
        if np.any(i1 <= i0):
            continue
        blk = vol[i0[0]:i1[0], i0[1]:i1[1], i0[2]:i1[2]]
        d = eval_block(L.f, xs[i0[0]:i1[0]], ys[i0[1]:i1[1]], zs[i0[2]:i1[2]])
        if L.op == "union":
            blk[...] = smin(blk, d, L.k)
        else:
            blk[...] = smax(blk, -d, L.k)
    for entry in noise:
        scale, amp, octv = entry[:3]
        idx = np.nonzero(np.abs(vol) < 0.02)       # only near the surface matters
        P = np.stack([xs[idx[0]], ys[idx[1]], zs[idx[2]]], -1)
        w = entry[3](P) if len(entry) > 3 else 1.0  # optional mask: keep noise off fine features
        vol[idx] += (amp * w * NZ.fbm(P, scale, octv)).astype(np.float32)
    return vol, lo


def write_ply(path, verts, faces, colors=None):
    nv, nf = len(verts), len(faces)
    header = ["ply", "format binary_little_endian 1.0", f"element vertex {nv}",
              "property float x", "property float y", "property float z"]
    if colors is not None:
        header += ["property uchar red", "property uchar green", "property uchar blue"]
    header += [f"element face {nf}", "property list uchar int vertex_indices", "end_header"]
    vdt = [("x", "<f4"), ("y", "<f4"), ("z", "<f4")]
    if colors is not None:
        vdt += [("r", "u1"), ("g", "u1"), ("b", "u1")]
    va = np.empty(nv, dtype=vdt)
    va["x"], va["y"], va["z"] = verts[:, 0], verts[:, 1], verts[:, 2]
    if colors is not None:
        c = np.clip(colors * 255 + 0.5, 0, 255).astype(np.uint8)
        va["r"], va["g"], va["b"] = c[:, 0], c[:, 1], c[:, 2]
    fa = np.empty(nf, dtype=[("n", "u1"), ("i", "<i4", 3)])
    fa["n"] = 3
    fa["i"] = faces
    with open(path, "wb") as fh:
        fh.write(("\n".join(header) + "\n").encode("ascii"))
        fh.write(va.tobytes())
        fh.write(fa.tobytes())


PARTS = {
    "head": (head_parts, 0.0013),
    "hair": (hair_parts, 0.0009),   # fine grid for the thinner strands
    "body_skin": (body_skin_parts, 0.0017),
    "sweater": (sweater_parts, 0.0022),
    "shorts": (shorts_parts, 0.0022),
    "suspenders": (suspenders_parts, 0.0012),
    "socks": (socks_parts, 0.0016),
    "boots": (boots_parts, 0.0015),
}


def shift_part(f, locs, masks, lo, hi, off):
    """Translate a whole part (used to push the head forward without re-measuring it)."""
    g = (lambda p, f=f: f(p - off))
    new = [Local(L.op, (lambda p, ff=L.f: ff(p - off)), L.lo + off, L.hi + off, L.k) for L in locs]
    m = (lambda p, mm=masks: mm(p - off)) if masks else None
    return g, new, m, np.add(lo, off), np.add(hi, off)


def landmarks():
    straps = strap_paths()
    if not HAND_JOINTS:
        for side, var in (("R", 0.0), ("L", 0.07)):
            hand(side, var)
    return {
        "height": 1.0, "eye_radius": EYE_R * HEAD_SCALE, "head_scale": HEAD_SCALE,
        "eyes": {k: head_to_world(v).round(5).tolist() for k, v in EYE_C.items()}, "gaze": EXPR["gaze"],
        "shoulder": SHOULDER, "elbow": ELBOW, "wrist": WRIST,
        "hip_x": HIP_X, "foot_x": FOOT_X, "shorts_top": SHORTS_TOP, "boot_top": BOOT_TOP,
        "straps": {k: v.round(5).tolist() for k, v in straps.items()},
        "hands": HAND_JOINTS,   # finger joints [knuckle, middle, tip] index..pinky, thumb, palm end
        "expressions": list(EXPRESSIONS),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--res-scale", type=float, default=1.0, help=">1 coarser/faster preview")
    ap.add_argument("--parts", default=",".join(PARTS))
    ap.add_argument("--expression", default="neutral", choices=list(EXPRESSIONS))
    ap.add_argument("--no-clean", action="store_true",
                    help="skip the clean-up pass (crumb removal + Taubin smoothing, mesh_clean.py)")
    args = ap.parse_args()
    EXPR.update(EXPRESSIONS[args.expression])
    out_dir = os.path.join(ROOT, "assets", "meshes", "arthur")
    if args.expression != "neutral":
        out_dir = os.path.join(out_dir, f"expr_{args.expression}")
    os.makedirs(out_dir, exist_ok=True)
    for name in args.parts.split(","):
        t0 = time.time()
        build, h = PARTS[name]
        f, locs, noise, masks, (lo, hi) = build()
        if name in ("head", "hair"):
            f, locs, masks, lo, hi = shift_part(f, locs, masks, lo, hi, HEAD_OFFSET)
            noise = [e if len(e) == 3 else (*e[:3], (lambda p, m=e[3]: m(p - HEAD_OFFSET))) for e in noise]
        h *= args.res_scale
        vol, origin = evaluate(f, locs, noise, lo, hi, h)
        if not (vol.min() < 0 < vol.max()):
            raise SystemExit(f"{name}: surface not inside bounds")
        faces6 = [vol[0], vol[-1], vol[:, 0], vol[:, -1], vol[:, :, 0], vol[:, :, -1]]
        clipped = [k for k, v in zip(("x-", "x+", "y-", "y+", "z-", "z+"), faces6) if v.min() < 0]
        if clipped:
            print(f"  note {name}: clay touches bounds {clipped}")
        verts, faces, _, _ = marching_cubes(vol, 0.0, spacing=(h, h, h), gradient_direction="ascent")
        verts = verts + origin
        note = ""
        if not args.no_clean:      # remove grid terracing and loose crumbs (see mesh_clean.py)
            verts, faces, _, dropped = mesh_clean.clean(verts, faces)
            note = f"  cleaned ({dropped} crumb faces)"
        cols = masks(verts) if masks else None
        if name in ("head", "hair"):   # review r5: head ~1/7 too big; scale about the neck pivot
            verts = HEAD_PIVOT + HEAD_SCALE * (verts - HEAD_PIVOT) + HEAD_LIFT
        # write then rename, so a Blender job reading the folder never sees a half-written PLY
        dst = os.path.join(out_dir, f"{name}.ply")
        write_ply(dst + ".tmp", verts.astype(np.float32), faces.astype(np.int32), cols)
        os.replace(dst + ".tmp", dst)
        print(f"{name:10s} grid {tuple(vol.shape)} -> {len(verts):7d} verts  {time.time() - t0:6.1f}s{note}",
              flush=True)
    with open(os.path.join(out_dir, "landmarks.json"), "w") as fh:
        json.dump(landmarks(), fh, indent=1)


if __name__ == "__main__":
    main()
