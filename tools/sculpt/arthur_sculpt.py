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

sys.path.insert(0, os.path.dirname(__file__))
from sdf import (Local, Noise3, catmull, ellipsoid, frame, gradient, intersect,  # noqa: E402
                 length, norm, round_box, round_cone, smax, smin, sphere,
                 subtract, surface_along, torus, tube, union)

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
NZ = Noise3(seed=26)
RNG_SEED = 2626

# ============================================================= landmarks (H = 1.0)
EYE_R = 0.033
EYE_C = {"R": (-0.045, -0.104, 0.866), "L": (0.048, -0.102, 0.871)}
# the whole head (and hair) is pushed forward and down: hunched, head-forward posture
HEAD_OFFSET = np.array((0.0, -0.032, -0.012))
SHOULDER = {"R": (-0.206, 0.006, 0.688), "L": (0.21, 0.004, 0.685)}
ELBOW = {"R": (-0.27, -0.01, 0.508), "L": (0.275, -0.006, 0.503)}
WRIST = {"R": (-0.276, -0.046, 0.43), "L": (0.281, -0.04, 0.426)}
HIP_X = 0.097
FOOT_X = {"R": -0.104, "L": 0.107}
SWEATER_BOTTOM = 0.53
SHORTS_TOP = 0.57
SHORTS_HEM = 0.262
BOOT_TOP = 0.162

# ============================================================= expressions
# Replacement-style faces: each expression re-sculpts the head + brows with these knobs.
EXPRESSIONS = {
    #  lid: drop for R/L lids (more negative = heavier); brow_in/out: lift of the brow ends;
    #  corner/centre: mouth shape; width: mouth width scale; open: mouth opening; gaze target
    "neutral":      dict(lid=(-0.0159, -0.0148), brow_in=0.0, brow_out=0.0, corner=-0.0045,
                         centre=0.0, width=1.0, open=0.0, gaze=(-0.35, -1.0, 1.05)),
    "determined":   dict(lid=(-0.0110, -0.0105), brow_in=-0.008, brow_out=0.002, corner=-0.002,
                         centre=-0.001, width=0.9, open=0.0, gaze=(0.0, -1.0, 0.95)),
    "exertion":     dict(lid=(-0.0075, -0.0095), brow_in=-0.006, brow_out=-0.004, corner=0.002,
                         centre=0.0, width=1.25, open=0.006, gaze=(0.1, -1.0, 1.1)),
    "disappointed": dict(lid=(-0.0160, -0.0155), brow_in=0.006, brow_out=-0.004, corner=-0.007,
                         centre=0.001, width=0.95, open=0.0, gaze=(0.0, -1.0, 0.55)),
    "confused":     dict(lid=(-0.0095, -0.0140), brow_in=0.004, brow_out=0.006, corner=-0.003,
                         centre=0.0, width=0.85, open=0.002, gaze=(-0.5, -1.0, 0.95)),
    "frustrated":   dict(lid=(-0.0133, -0.0133), brow_in=-0.009, brow_out=0.0, corner=-0.006,
                         centre=0.002, width=1.05, open=0.0, gaze=(0.3, -1.0, 0.85)),
    "realization":  dict(lid=(-0.0070, -0.0065), brow_in=0.009, brow_out=0.006, corner=-0.001,
                         centre=0.0, width=0.8, open=0.004, gaze=(0.0, -1.0, 0.9)),
    "satisfied":    dict(lid=(-0.0150, -0.0143), brow_in=0.002, brow_out=0.001, corner=0.0015,
                         centre=0.0, width=1.05, open=0.0, gaze=(-0.2, -1.0, 0.85)),
    "smile":        dict(lid=(-0.0147, -0.0137), brow_in=0.003, brow_out=0.002, corner=0.0035,
                         centre=0.0005, width=1.1, open=0.0, gaze=(-0.15, -1.0, 0.9)),
}
EXPR = dict(EXPRESSIONS["neutral"])


def head_base():
    cranium = ellipsoid((0, -0.034, 0.877), (0.097, 0.1, 0.072))
    face = ellipsoid((0, -0.05, 0.815), (0.108, 0.092, 0.08))
    back = sphere((0, 0.006, 0.852), 0.082)
    jowl_r = sphere((-0.067, -0.087, 0.79), 0.047)
    jowl_l = sphere((0.071, -0.085, 0.787), 0.05)
    jaw = ellipsoid((0.003, -0.088, 0.766), (0.079, 0.05, 0.032))
    temple_r = sphere((-0.074, -0.075, 0.885), 0.04)   # slightly lumpy, pressed-on forehead
    neck = round_cone((0, -0.02, 0.79), (0, 0.0, 0.7), 0.07, 0.076)
    b = union(cranium, face, k=0.045)
    b = union(b, back, k=0.04)
    b = union(b, jowl_r, jowl_l, k=0.03)
    b = union(b, jaw, k=0.03)
    b = union(b, temple_r, k=0.03)
    b = union(b, neck, k=0.03)
    return b


def front_pt(f, x, z, inset=0.0):
    p = surface_along(f, (x, -0.5, z), (0, 1, 0))
    return p + np.array((0, inset, 0))


# ============================================================= HEAD
def head_parts():
    E = EXPR
    base = head_base()

    # --- eye sockets: the eyes are separate glossy beads added in Blender
    def sockets(p):
        d = np.full(len(p), 1e3)
        for c in EYE_C.values():
            d = np.minimum(d, length(p - np.array(c)) - (EYE_R + 0.0012))
        return d
    head = subtract(base, sockets, k=0.004)

    # --- heavy upper lids (two stacked folds), lower lids and bags: pressed-on clay pieces
    lids = []
    for i, side in enumerate(("R", "L")):
        c = np.array(EYE_C[side])
        out = -1 if side == "R" else 1
        n = norm((0.3 * out, 0.5, 1.0))
        lid = intersect(sphere(c, EYE_R + 0.0112),   # thick, heavy upper lid
                        lambda p, c=c, n=n, d=E["lid"][i]: -((p - c) @ n - d), k=0.003)
        fold = intersect(sphere(c + (0, 0.0, 0.003), EYE_R + 0.0172),
                         lambda p, c=c, n=n, d=E["lid"][i]: -((p - c) @ n - (d + 0.0105)), k=0.004)
        lids += [lid, fold]
        lower = tube([c + (-0.026 * out, -0.006, -0.012), c + (0, -0.016, -0.027),
                      c + (0.025 * out, -0.008, -0.014)], [0.0045, 0.0062, 0.0045], k=0.003)
        bag = tube([c + (-0.022 * out, -0.006, -0.03), c + (0, -0.012, -0.038),
                    c + (0.024 * out, -0.006, -0.03)], [0.004, 0.0065, 0.004], k=0.003)
        lids += [lower, bag]
    head = union(head, *lids, k=0.0035)

    # --- terracotta bulb nose, slightly crooked
    nx = 0.006
    bridge = round_cone((0.002, -0.122, 0.879), (nx, -0.148, 0.84), 0.0155, 0.025)
    bulb = ellipsoid((nx + 0.002, -0.153, 0.824), (0.037, 0.033, 0.034))
    tip_lump = sphere((nx + 0.006, -0.172, 0.819), 0.016)
    wing_r = sphere((nx - 0.026, -0.133, 0.807), 0.017)
    wing_l = sphere((nx + 0.028, -0.134, 0.809), 0.0165)
    nose = union(bridge, bulb, k=0.02)
    nose = union(nose, tip_lump, k=0.012)
    nose = union(nose, wing_r, wing_l, k=0.01)

    def nostrils(p):
        return np.minimum(length(p - np.array((nx - 0.013, -0.152, 0.794))) - 0.0062,
                          length(p - np.array((nx + 0.015, -0.153, 0.795))) - 0.006)
    nose_f = subtract(nose, nostrils, k=0.0035)
    head = union(head, nose_f, k=0.012)

    # --- mouth region: long upper lip, small understated frown
    w = E["width"]
    upper_lip = round_cone((-0.034 * w, -0.117, 0.781), (0.035 * w, -0.117, 0.782), 0.0085, 0.0085)
    lower_lip = round_cone((-0.022 * w, -0.118, 0.762), (0.024 * w, -0.118, 0.763), 0.0075, 0.0075)
    head = union(head, upper_lip, lower_lip, k=0.009)

    cz, cc = E["corner"], E["centre"]
    mouth_x = np.array((-0.042, -0.021, 0.0, 0.021, 0.043)) * w
    mouth_z = 0.771 + np.array((cz, cz * 0.35 + cc, cc + 0.0012, cz * 0.35 + cc, cz * 1.05))
    mouth_pts = [front_pt(head, x + 0.001, z, 0.0012) for x, z in zip(mouth_x, mouth_z)]
    groove_r = [0.0018, 0.003, 0.0032 + E["open"] * 0.5, 0.003, 0.0017]
    head = subtract(head, tube(mouth_pts, groove_r), k=0.004)
    if E["open"] > 0:
        head = subtract(head, ellipsoid(front_pt(head, 0.0, 0.770, 0.004),
                                        (0.016 * w, 0.01, E["open"])), k=0.003)

    # --- sculpted creases: nasolabial folds, chin, crow's feet
    def crease(xz, radii, inset=0.0009):
        return tube([front_pt(head, x, z, inset) for x, z in xz], radii)
    creases = [
        crease([(-0.038, 0.812), (-0.046, 0.795), (-0.044, 0.777), (-0.036, 0.762)],
               [0.0014, 0.0024, 0.0022, 0.0012]),
        crease([(0.05, 0.814), (0.058, 0.796), (0.056, 0.778), (0.047, 0.763)],
               [0.0014, 0.0024, 0.0022, 0.0012]),
        crease([(-0.016, 0.75), (0.002, 0.7475), (0.02, 0.75)], [0.001, 0.0018, 0.001]),
        crease([(-0.085, 0.876), (-0.093, 0.866)], [0.0008, 0.0012]),
        crease([(-0.083, 0.862), (-0.09, 0.853)], [0.0008, 0.0011]),
        crease([(0.089, 0.88), (0.097, 0.87)], [0.0008, 0.0012]),
    ]
    head = subtract(head, union(*creases), k=0.0014)
    head = union(head, sphere(front_pt(head, -0.062, 0.8, 0.014), 0.02),
                 sphere(front_pt(head, 0.071, 0.798, 0.015), 0.021), k=0.016)

    # --- chunky cupped ears that face forward and out
    def ear(side, s, yaw, tilt):
        out = -1 if side == "R" else 1
        c = np.array((0.158 * out, -0.006, 0.8))
        n = norm((out * np.sin(np.radians(yaw)), -np.cos(np.radians(yaw)), 0.0))
        up = norm((0.0, np.sin(np.radians(tilt)), 1.0))
        t = norm(np.cross(up, n))
        up = norm(np.cross(n, t))
        R = np.stack([n, t, up])
        shell = ellipsoid(c, (0.024, 0.056 * s, 0.06 * s), R)
        bowl = ellipsoid(c + n * 0.017 + t * 0.004 * out, (0.017, 0.041 * s, 0.045 * s), R)
        e = subtract(shell, bowl, k=0.007)
        cc_ = c + n * 0.007 + t * 0.006 * out
        ang = np.radians(np.linspace(70, 255, 7))
        arc = [cc_ + (np.cos(a) * t * out + np.sin(a) * up) * 0.025 * s for a in ang]
        e = union(e, tube(arc, [0.004, 0.0055, 0.006, 0.0062, 0.006, 0.0052, 0.004], k=0.003), k=0.004)
        concha = sphere(cc_ - t * 0.004 * out - up * 0.004 + n * 0.002, 0.0085)
        e = subtract(e, concha, k=0.004)
        stem = round_cone((0.092 * out, 0.004, 0.81), c - n * 0.008 - t * 0.012 * out, 0.032, 0.022)
        e = union(e, stem, k=0.014)
        return e
    ears = union(ear("R", 1.0, 35, 6), ear("L", 1.05, 30, 10))
    head = union(head, ears, k=0.01)

    def masks(p):
        red = np.clip(1 - (nose_f(p) + 0.003) / 0.022, 0, 1)
        ear_r = np.clip((np.abs(p[:, 0]) - 0.125) / 0.04, 0, 1) * 0.45
        lips = np.clip(1 - (np.minimum(upper_lip(p), lower_lip(p)) + 0.001) / 0.008, 0, 1) * 0.5
        red = np.maximum(np.maximum(red, ear_r), lips)
        scalp = np.clip((p[:, 2] - 0.915) / 0.02, 0, 1)
        bags = np.zeros(len(p))
        for c in EYE_C.values():
            bags = np.maximum(bags, np.clip(1 - length(p - (np.array(c) + (0, -0.012, -0.03))) / 0.022, 0, 1))
        cheeks = np.clip(1 - np.minimum(length(p - np.array((-0.064, -0.12, 0.795))),
                                        length(p - np.array((0.07, -0.118, 0.793)))) / 0.03, 0, 1)
        flush = np.maximum(bags * 0.7, cheeks * 0.5)
        return np.stack([red, scalp, flush], -1)

    noise = [(8.0, 0.0024, 3), (26.0, 0.0008, 2)]
    return head, [], noise, masks, ((-0.215, -0.205, 0.69), (0.215, 0.12, 0.96))


# ============================================================= HAIR (+ brows)
def hair_parts():
    """Matted cap + ~86 hand-rolled strands + dark brow rolls, one clay mesh."""
    rng = np.random.default_rng(RNG_SEED)
    E = EXPR
    hb = head_base()
    cap_c = np.array((0, -0.034, 0.877))
    cap = intersect(lambda p: hb(p) - 0.0026, lambda p: 0.918 - p[:, 2] + 0.014 * NZ(p, 40.0), k=0.003)
    cap = intersect(cap, lambda p: -(NZ.fbm(p, 60.0, 2) + 0.1) * 0.02, k=0.002)
    cap = intersect(cap, lambda p: -(p[:, 1] + 0.105 - 0.4 * (p[:, 2] - 0.9)), k=0.006)  # hairline
    locals_ = []
    n_strands = 0
    while n_strands < 112:
        th = np.radians(rng.uniform(0, 78))
        ph = rng.uniform(-np.pi, np.pi)
        front = -np.sin(ph)      # +1 toward camera (-Y)
        if th > np.radians(48) and front > 0.4:
            continue
        d0 = np.array((np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.cos(th)))
        try:
            root = surface_along(hb, cap_c + d0 * 0.25, -d0)
        except ValueError:
            continue
        if root[2] < 0.885:
            continue
        nrm = gradient(hb, root)
        ln = rng.uniform(0.055, 0.125) * (0.65 if th < np.radians(30) else 1.0)
        lateral = np.array((nrm[0], nrm[1], 0.0))
        # splay: mostly sideways and up out of the crown, less swept back
        out = norm(nrm * 0.7 + lateral * 2.2 + np.array((0, 0.35, rng.uniform(0.0, 0.45))) + rng.normal(0, 0.35, 3))
        flop = front > 0.3 and th > np.radians(28) and rng.random() < 0.55
        pts = [root - nrm * 0.006, root + nrm * 0.004]
        p = root + nrm * 0.004
        d = out
        seg = 7
        for i in range(seg):
            d = norm(d + rng.normal(0, 0.42, 3) * 0.6 + np.array((0, 0, -0.5 if flop else -0.1)) * (i / seg))
            p = p + d * ln / seg
            pts.append(p.copy())
        # thin hand-rolled strands (reference: spaghetti-thin, not dreadlock-thick)
        r0 = rng.uniform(0.0029, 0.0043)
        radii = [r0 * 1.8, r0 * 1.3] + [r0 * (1.0 - 0.4 * i / seg) * rng.uniform(0.85, 1.15)
                                         for i in range(seg)]
        radii[-1] = max(radii[-1], 0.0021)          # blunt, imperfect ends
        locals_.append(Local.tube("union", pts, radii, k=0.0035))
        n_strands += 1

    # brows: dark irregular rolls pressed into the forehead
    bi, bo = E["brow_in"], E["brow_out"]
    for side in ("R", "L"):
        out = -1 if side == "R" else 1
        xs = np.array((0.012, 0.033, 0.056, 0.078)) * out + (0.001 if side == "L" else 0)
        zs = np.array((0.906 + bi, 0.909 + 0.6 * bi + 0.3 * bo, 0.903 + bo, 0.89 + bo * 1.2)) \
            + (0.002 if side == "L" else 0)
        pts = [front_pt(hb, x, z, -0.0035) + np.array((0, -0.006, 0)) for x, z in zip(xs, zs)]
        locals_.append(Local.tube("union", pts, [0.0062, 0.0076, 0.0068, 0.0046], k=0.002))

    def masks(p):
        z = np.zeros(len(p))
        tips = np.clip((length(p - cap_c) - 0.13) / 0.05, 0, 1)   # dusty lighter tips
        return np.stack([tips, z, z], -1)

    noise = [(55.0, 0.0011, 2)]
    return cap, locals_, noise, masks, ((-0.26, -0.26, 0.83), (0.26, 0.22, 1.12))


# ============================================================= HANDS + LIMB SKIN
HAND_JOINTS = {}     # filled by hand(): finger joint positions for the rig (landmarks.json)


def hand(side, var):
    """Huge, heavy hand hanging beside the thigh, palm facing back-inward."""
    out = -1 if side == "R" else 1
    W = np.array(WRIST[side])
    Wd = norm((0.03 * out, -0.16, -1.0))                 # down the fingers
    V = np.array((-out * 0.62, 0.78, 0.0))                 # palm faces back-inward
    V = norm(V - Wd * (V @ Wd))
    U = norm(np.cross(V, Wd))
    if U[1] > 0:                                          # +u = thumb side = front
        U = -U
    to = frame(W, U, V, Wd)
    M = np.stack([U, V, Wd])

    palm = round_box(to((0.004, 0.0, 0.078)), (0.064, 0.018, 0.052), 0.023, R=M)
    dorsal = ellipsoid(to((0.0, -0.012, 0.085)), (0.068, 0.03, 0.062), M)
    heel = ellipsoid(to((0.032, 0.022, 0.05)), (0.036, 0.026, 0.046), M)      # thenar pad
    hyp = ellipsoid(to((-0.042, 0.02, 0.07)), (0.026, 0.02, 0.05), M)
    wrist = round_cone(to((0, 0, -0.03)), to((0, 0, 0.035)), 0.05, 0.058)
    base = union(palm, dorsal, k=0.02)
    base = union(base, heel, hyp, k=0.02)
    base = union(base, wrist, k=0.025)

    fingers, nails, joint_creases = [], [], []
    spec = [  # u, radius, proximal, distal, curl, splay
        (0.074, 0.0265, 0.062, 0.055, 0.2 + var, 0.2),
        (0.025, 0.0285, 0.069, 0.06, 0.26, 0.06),
        (-0.025, 0.027, 0.064, 0.055, 0.34 - var, -0.08),
        (-0.072, 0.023, 0.052, 0.046, 0.42, -0.22),
    ]
    for u, r, l1, l2, curl, spl in spec:
        b = np.array((u, -0.004, 0.122))
        d1 = norm((spl, curl * 0.55, 1.0))
        d2 = norm((spl * 0.5, curl * 1.7, 1.0))
        m = b + d1 * l1
        t = m + d2 * l2
        f = tube([to(b), to(m), to(t)], [r * 1.04, r * 0.98, r * 0.9], k=0.006)
        knuckle = sphere(to(b + np.array((0, -0.014, -0.006))), r * 1.02)
        fingers.append(union(f, knuckle, k=0.012))
        dors = norm((0.0, -d2[2], d2[1]))
        nc = t + dors * r * 0.78 - d2 * 0.004
        nR = np.stack([norm(np.cross(dors, d2)) @ M, d2 @ M, dors @ M])
        nails.append(ellipsoid(to(nc), (r * 0.6, r * 0.72, 0.0022), nR))
        joint_creases.append(torus(to(m - dors * 0.0), r * 1.0, 0.0011, (d1 + d2) @ M))
        HAND_JOINTS.setdefault(side, {}).setdefault("fingers", []).append(
            [np.round(to(q), 5).tolist() for q in (b, m, t)])
    thumb = tube([to((0.062, 0.03, 0.03)), to((0.097, 0.048, 0.083)), to((0.1, 0.07, 0.128))],
                 [0.034, 0.031, 0.027], k=0.008)
    HAND_JOINTS[side]["thumb"] = [np.round(to(q), 5).tolist() for q in
                                  ((0.062, 0.03, 0.03), (0.097, 0.048, 0.083), (0.1, 0.07, 0.128))]
    HAND_JOINTS[side]["palm_end"] = np.round(to((0.0, 0.0, 0.118)), 5).tolist()
    thumb_d = norm((0.003, 0.022, 0.045))
    thumb_dors = norm((1.0, -0.4, 0.0))
    nails.append(ellipsoid(to(np.array((0.1, 0.07, 0.128)) + thumb_dors * 0.022),
                           (0.016, 0.018, 0.0034),
                           np.stack([norm(np.cross(thumb_dors, thumb_d)) @ M, thumb_d @ M, thumb_dors @ M])))

    def f(p):
        b = base(p)
        d = smin(b, thumb(p), 0.018)
        fd = [smin(b, g(p), 0.014) for g in fingers]
        for g in fd:
            d = np.minimum(d, g)
        # pressed grooves between neighbouring fingers: where two fingers are about
        # equally close, push the surface in (a clay tool line), but only past the
        # knuckles so the back of the hand stays one fused lump
        along = (p - W) @ Wd
        past = np.clip((along - 0.128) / 0.02, 0, 1)
        for a_, b_ in zip(fd[:-1], fd[1:]):
            gap = np.abs(a_ - b_)
            near = np.clip(1 - np.minimum(a_, b_) / 0.012, 0, 1)
            d = d + 0.0075 * np.clip(1 - gap / 0.0065, 0, 1) ** 2 * near * past
        for c in joint_creases:
            d = smax(d, -c(p), 0.0025)
        for nl in nails:
            d = smin(d, nl(p), 0.003)
        return d
    lo = W - 0.2
    hi = W + 0.2
    lo[2] = W[2] - 0.32
    hi[2] = W[2] + 0.06
    return Local("union", f, lo, hi, k=0.02)


def body_skin_parts():
    pieces = []
    loc = []
    for side, var in (("R", 0.0), ("L", 0.07)):
        out = -1 if side == "R" else 1
        pieces.append(round_cone(ELBOW[side], WRIST[side], 0.057, 0.05))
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
    return skin, loc, noise, masks, ((-0.43, -0.3, 0.13), (0.43, 0.15, 0.58))


# ============================================================= SWEATER
def sweater_body(sleeves=True):
    torso = ellipsoid((0, 0.0, 0.645), (0.198, 0.114, 0.125))
    shoulders = ellipsoid((0, 0.012, 0.706), (0.214, 0.104, 0.058))
    belly = ellipsoid((0, -0.03, 0.6), (0.175, 0.112, 0.085))
    hump = ellipsoid((0, 0.055, 0.712), (0.13, 0.07, 0.07))
    s = union(torso, shoulders, k=0.055)
    s = union(s, belly, hump, k=0.05)
    if sleeves:
        for side in ("R", "L"):
            s = union(s, round_cone(SHOULDER[side], ELBOW[side], 0.075, 0.068), k=0.05)
    return s


def strap_paths():
    """Suspender centre-lines lying on the sweater (shared with Blender)."""
    sw = sweater_body(sleeves=False)
    paths = {}
    for side in ("R", "L"):
        s = -1 if side == "R" else 1
        fr = [surface_along(sw, (x * s, -0.5, z), (0, 1, 0)) for x, z in
              ((0.094, 0.555), (0.099, 0.615), (0.107, 0.675), (0.118, 0.725))]
        top = [surface_along(sw, (0.128 * s, 0.03, 1.0), (0, 0, -1))]
        bk = [surface_along(sw, (x * s, 0.5, z), (0, -1, 0)) for x, z in
              ((0.112, 0.715), (0.078, 0.655), (0.02, 0.6), (-0.052, 0.555))]
        paths[side] = catmull(fr + top + bk, 10)
    return paths


def sweater_parts():
    s = sweater_body()
    loc = []
    for side in ("R", "L"):
        axis = norm(np.subtract(WRIST[side], ELBOW[side]))
        wob = norm(axis + np.array((0.08, -0.06, 0.05)) * (1 if side == "R" else -1))
        c = np.add(ELBOW[side], axis * 0.012)
        loc.append(Local("union", torus(c, 0.068, 0.029, wob), c - 0.1, c + 0.1, k=0.008))
        c2 = np.add(c, -axis * 0.03)
        loc.append(Local("union", torus(c2, 0.069, 0.024, axis), c2 - 0.1, c2 + 0.1, k=0.008))
    collar = torus((0, -0.04, 0.752), 0.09, 0.032, (0.03, -0.32, 1))
    collar2 = torus((0.002, -0.05, 0.776), 0.079, 0.022, (-0.02, -0.36, 1))
    loc.append(Local("union", collar, (-0.13, -0.15, 0.7), (0.13, 0.1, 0.81), k=0.02))
    loc.append(Local("union", collar2, (-0.12, -0.15, 0.74), (0.12, 0.1, 0.82), k=0.008))
    loc.append(Local("subtract", round_cone((0, -0.045, 0.73), (0, -0.06, 0.85), 0.06, 0.06),
                     (-0.1, -0.12, 0.68), (0.1, 0.06, 0.92), k=0.006))
    # compression under the suspenders
    sw = sweater_body(sleeves=False)
    for side, P in strap_paths().items():
        nrm = np.array([gradient(sw, q) for q in P])
        C = P + nrm * 0.025
        loc.append(Local.tube("subtract", C[::2], [0.0285] * len(C[::2]), k=0.004))
    # a few irregular sag folds (belly, armpits)
    folds = [((-0.12, 0.6), (-0.05, 0.585), (0.03, 0.588), (0.1, 0.6)),
             ((-0.15, 0.665), (-0.165, 0.64)), ((0.155, 0.668), (0.17, 0.642))]
    for f in folds:
        pts = [surface_along(sw, (x, -0.5, z), (0, 1, 0)) + (0, -0.0045, 0) for x, z in f]
        loc.append(Local.tube("subtract", pts, [0.0072] * len(pts), k=0.006))
    s = intersect(s, lambda p: SWEATER_BOTTOM - p[:, 2], k=0.0)
    noise = [(6.0, 0.0035, 3), (17.0, 0.0012, 2)]
    return s, loc, noise, None, ((-0.37, -0.22, 0.4), (0.37, 0.2, 0.83))


# ============================================================= SHORTS
def shorts_parts():
    sw = sweater_body(sleeves=False)
    hips = ellipsoid((0, -0.006, 0.47), (0.214, 0.138, 0.122))
    upper = intersect(lambda p: sw(p) - 0.011, lambda p: p[:, 2] - SHORTS_TOP)
    s = union(hips, upper, k=0.02)
    band = intersect(lambda p: sw(p) - 0.016,
                     lambda p: np.maximum(p[:, 2] - SHORTS_TOP, 0.535 - p[:, 2]))
    s = union(s, band, k=0.003)
    for side in ("R", "L"):
        out = -1 if side == "R" else 1
        leg = round_cone((HIP_X * out, 0.006, 0.43), (0.106 * out, -0.004, SHORTS_HEM + 0.01), 0.108, 0.095)
        s = union(s, leg, k=0.03)
        hem = torus((0.106 * out, -0.004, SHORTS_HEM + 0.008), 0.095, 0.0085, (0.03 * out, 0.02, 1))
        s = union(s, hem, k=0.005)
    s = subtract(s, ellipsoid((0, 0.0, 0.25), (0.02, 0.25, 0.08)), k=0.025)
    s = intersect(s, lambda p: p[:, 2] - SHORTS_TOP, k=0.004)
    s = intersect(s, lambda p: SHORTS_HEM - p[:, 2], k=0.0)
    loc = []
    seam_specs = [[(0.0, 0.535), (0.003, 0.49), (0.0, 0.43)],                    # fly seam
                  [(-0.13, 0.4), (-0.07, 0.37), (-0.04, 0.33)],                   # crotch folds
                  [(0.13, 0.405), (0.075, 0.372), (0.045, 0.335)],
                  [(-0.14, 0.31), (-0.1, 0.3), (-0.06, 0.305)],
                  [(0.06, 0.3), (0.105, 0.296), (0.145, 0.305)],
                  [(-0.17, 0.52), (-0.1, 0.533), (0.0, 0.537), (0.1, 0.533), (0.17, 0.52)]]  # band edge
    for sp in seam_specs:
        pts = []
        for x, z in sp:
            try:
                pts.append(surface_along(s, (x, -0.5, z), (0, 1, 0)) + (0, -0.0028, 0))
            except ValueError:
                pass
        if len(pts) > 1:
            loc.append(Local.tube("subtract", pts, [0.0045] * len(pts), k=0.005))
    noise = [(7.0, 0.003, 3), (20.0, 0.001, 2)]

    def masks(p):
        wear = np.clip((np.abs(p[:, 2] - SHORTS_HEM) < 0.012) * 1.0 + (p[:, 2] > SHORTS_TOP - 0.008), 0, 1)
        z = np.zeros(len(p))
        return np.stack([wear, z, z], -1)
    return s, loc, noise, masks, ((-0.25, -0.22, 0.245), (0.25, 0.22, 0.585))


# ============================================================= SOCKS + BOOTS
def socks_parts():
    parts = []
    for side in ("R", "L"):
        out = -1 if side == "R" else 1
        x = FOOT_X[side]
        parts.append(round_cone((x, 0.006, 0.212), (x, 0.0, 0.13), 0.042, 0.046))
        parts.append(torus((x, 0.006, 0.2), 0.043, 0.0145, (0.06 * out, 0.1, 1)))
        parts.append(ellipsoid((x + 0.004 * out, -0.006, 0.178), (0.05, 0.048, 0.022)))
    s = union(*parts, k=0.006)
    return s, [], [(22.0, 0.0022, 2)], None, ((-0.18, -0.08, 0.06), (0.18, 0.08, 0.26))


def boot(side):
    out = -1 if side == "R" else 1
    ang = np.radians(8) * out
    ca, sa = np.cos(ang), np.sin(ang)
    Xl = np.array((ca, sa, 0.0))
    Yl = np.array((sa, -ca, 0.0))       # toward the toe
    Zl = np.array((0, 0, 1.0))
    to = frame((FOOT_X[side], 0.0, 0.0), Xl, Yl, Zl)
    R = np.stack([Xl, Yl, Zl])
    sole = round_box(to((0, 0.022, 0.016)), (0.06, 0.128, 0.0085), 0.014, R=R)     # thick chunky sole
    heel = round_box(to((0, -0.084, 0.016)), (0.06, 0.038, 0.014), 0.008, R=R)
    toe = ellipsoid(to((0, 0.09, 0.062)), (0.071, 0.076, 0.056), R)                # big rounded toe
    vamp = ellipsoid(to((0, 0.02, 0.076)), (0.068, 0.094, 0.066), R)
    shaft = round_cone(to((0, -0.05, 0.055)), to((0, -0.028, BOOT_TOP)), 0.064, 0.056)
    upper = union(toe, vamp, k=0.03)
    upper = union(upper, shaft, k=0.03)
    upper = intersect(upper, lambda p: 0.028 - p[:, 2])
    upper = intersect(upper, lambda p: p[:, 2] - (BOOT_TOP + 0.002), k=0.004)
    collar = torus(to((0, -0.028, BOOT_TOP)), 0.056, 0.0095, (0, 0, 1))
    body = union(upper, collar, k=0.005)

    def full(p):
        return np.minimum(np.minimum(body(p), sole(p)), heel(p))

    loc = []

    def on_upper(lp_list, inset):
        pts = []
        for lp in lp_list:
            o = np.array(to(lp))
            pts.append(surface_along(full, o + Zl * 0.15, -Zl, t_max=0.2) + Zl * inset)
        return pts
    # toe-cap seam and flex creases across the vamp
    loc.append(Local.tube("subtract", on_upper([(-0.05, 0.07, 0), (-0.032, 0.095, 0), (0, 0.105, 0),
                                                (0.032, 0.095, 0), (0.05, 0.07, 0)], 0.0004),
                          [0.0017] * 5, k=0.0015))
    for yy in (0.045, 0.03):
        loc.append(Local.tube("subtract", on_upper([(-0.04, yy - 0.004, 0), (0, yy + 0.006, 0),
                                                    (0.04, yy - 0.002, 0)], 0.0011), [0.002] * 3, k=0.002))
    # laces criss-crossing up the front, eyelets, a loose bow
    lace_pts = []
    for i in range(5):
        lz = 0.078 + i * 0.016
        o = np.array(to((0, -0.02, lz)))
        lace_pts.append(surface_along(full, o + Yl * 0.2, -Yl, t_max=0.3))
    for i in range(4):
        a, b = lace_pts[i], lace_pts[i + 1]
        for sgn in (-1, 1):
            p0 = a + Xl * 0.016 * sgn - Yl * 0.0005
            p1 = b - Xl * 0.016 * sgn - Yl * 0.0005
            loc.append(Local.tube("union", [p0, (p0 + p1) / 2 + Yl * 0.003, p1],
                                  [0.0032, 0.0036, 0.0032], k=0.001))
        for sgn in (-1, 1):
            e = a + Xl * 0.018 * sgn
            loc.append(Local("union", sphere(e, 0.0042), e - 0.01, e + 0.01, k=0.001))
    top = lace_pts[-1] + Yl * 0.004
    bow = [top, top + Xl * 0.018 * out + Yl * 0.014 - Zl * 0.008,
           top + Xl * 0.03 * out + Yl * 0.006 - Zl * 0.025,
           top + Xl * 0.012 * out + Yl * 0.008 - Zl * 0.012, top]
    loc.append(Local.tube("union", bow, [0.003, 0.0033, 0.003, 0.0033, 0.003], k=0.001))
    tail = [top, top - Xl * 0.01 * out + Yl * 0.01 - Zl * 0.02,
            top - Xl * 0.004 * out + Yl * 0.014 - Zl * 0.04]
    loc.append(Local.tube("union", tail, [0.003, 0.003, 0.0028], k=0.001))
    return full, loc


def boots_parts():
    bR, locR = boot("R")
    bL, locL = boot("L")

    def masks(p):
        sole = np.clip((0.034 - p[:, 2]) / 0.012, 0, 1)
        toes = np.clip((-p[:, 1] - 0.08) / 0.06, 0, 1) * 0.6
        z = np.zeros(len(p))
        return np.stack([sole, toes, z], -1)
    noise = [(14.0, 0.0022, 3), (40.0, 0.0007, 2)]
    return (lambda p: np.minimum(bR(p), bL(p))), locR + locL, noise, masks, \
        ((-0.27, -0.21, -0.012), (0.27, 0.16, 0.19))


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
    for scale, amp, octv in noise:
        idx = np.nonzero(np.abs(vol) < 0.02)       # only near the surface matters
        P = np.stack([xs[idx[0]], ys[idx[1]], zs[idx[2]]], -1)
        vol[idx] += (amp * NZ.fbm(P, scale, octv)).astype(np.float32)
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
        "height": 1.0, "eye_radius": EYE_R,
        "eyes": {k: (np.add(v, HEAD_OFFSET)).round(5).tolist() for k, v in EYE_C.items()}, "gaze": EXPR["gaze"],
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
        cols = masks(verts) if masks else None
        write_ply(os.path.join(out_dir, f"{name}.ply"), verts.astype(np.float32),
                  faces.astype(np.int32), cols)
        print(f"{name:10s} grid {tuple(vol.shape)} -> {len(verts):7d} verts  {time.time() - t0:6.1f}s",
              flush=True)
    with open(os.path.join(out_dir, "landmarks.json"), "w") as fh:
        json.dump(landmarks(), fh, indent=1)


if __name__ == "__main__":
    main()
