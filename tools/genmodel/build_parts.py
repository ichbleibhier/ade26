"""Milestone 1c: separate the labelled generated mesh into part meshes (raw, before remeshing).

    E:/tools3d/venv/Scripts/python.exe tools/genmodel/build_parts.py [--tag full_mv] [--h 0.002]

Volumetric construction on a regular grid (h, default 2 mm; the head on a 1 mm sub-grid):

1. Signed distance F of the registered mesh: inside = flood fill of the voxelised surface; near
   the surface |F| = distance to dense surface samples (vertices, edge midpoints, face centres)
   with the sign from the nearest sample's normal; elsewhere the Euclidean distance transform.
2. Label field: every voxel takes the part label of its nearest surface sample.
3. Skeleton (SKEL: torso, neck, arms, legs; ankles from the boot collars, wrists from the hand
   tops) gives an owner per voxel. Where an arm/hand touches the torso, shorts or thigh below the
   armpit, a slab of ARM_GAP is carved along the owner boundary, so arms and hands become
   separate volumes that can move (the generator fused them).
4. AI-noise removal: F is low-passed with a per-label sigma (knit and shorts SMOOTH_CLOTH, skin,
   boots...), a feature-preserving compromise (forms kept, lumps of a few mm gone).
5. Parts, each a level set extracted with marching cubes:
   * sweater: shell between F=0 and F=-T_SWEATER over the sweater (+ under the straps) region,
     continued T_TUCK under the shorts' waistband (tucked in);
   * shorts: shell of T_SHORTS; socks: shell T_SOCKS on the sock band;
   * boots: solid; hands: solid skin volume of the arm owners below the cuff + a wrist stub that
     runs up inside the sleeve;
   * body (hidden under the clothes, visible as the shins): the figure eroded by clothing
     thickness + clearance in the torso/arm regions, joined with leg capsules from hip to ankle
     (the generator's shorts are baggy, so legs are rebuilt as limbs inside them) and a neck;
   * head / hair (1 mm sub-grid): the skin + hair volume above the chin; the scalp is the
     morphological opening of it (strands thinner than ~2*HAIR_OPEN vanish), hair = the rest in
     the hair-labelled zone (crumbs removed); the head gets a neck stump down into the collar.
   Region masks are smoothed (sigma REGION_SIGMA) so the openings (neck, cuffs, waist, hems) are
   clean curves, not voxel stairs.
Writes OUT/<tag>/raw/<part>.ply and skeleton.json.
"""
import argparse
import json
import os
import sys
import time

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
from segment import HEIGHTS  # noqa: E402

PI = {p: i for i, p in enumerate(C.PARTS)}
T_SWEATER, T_SHORTS, T_SOCKS, T_TUCK = 0.008, 0.005, 0.004, 0.035
CLEAR = 0.003               # body below the inner side of the clothes
ARM_GAP = 0.004             # carved slab between arm/hand and torso/legs
SMOOTH = {"skin": 0.0012, "sweater": 0.0034, "shorts": 0.0036, "suspenders": 0.0028, "socks": 0.002,
          "boots": 0.0016, "hair": 0.0008}
REGION_SIGMA = 0.0025
HAIR_OPEN = 0.0055
HAIR_LAYER = 0.006          # back hair mass thickness over the scalp
SOCK_H = 0.032              # visible sock band above each boot collar
HEAD_H = 0.001
# skeleton at the registered scale (figure height ~1.065 m); x relative to the body midline xm
SKEL = {
    "pelvis": (0.0, 0.010, 0.40), "chest": (0.0, 0.0, 0.66), "neck": (0.0, -0.01, 0.76),
    "head": (0.02, 0.0, 0.88),
    "shoulder": (0.155, 0.0, 0.70), "elbow": (0.245, -0.005, 0.54), "wrist": (0.258, -0.02, 0.455),
    "hand": (0.235, -0.035, 0.31),
    "hip": (0.075, 0.01, 0.47), "knee": (0.072, 0.0, 0.31),
}
RAD = {"torso": 0.15, "neck": 0.07, "head": 0.13, "upper": 0.055, "fore": 0.05, "hand": 0.07, "thigh": 0.06, "shin": 0.045}
LEG_R = (0.052, 0.043, 0.034)      # body leg capsule radii at hip, knee, ankle
ARM_R = (0.050, 0.040, 0.030)      # arm capsule radii at shoulder, elbow, wrist (inside sleeves)


class Grid:
    def __init__(self, lo, hi, h):
        self.lo = np.asarray(lo, float)
        self.h = h
        self.shape = tuple(int(np.ceil((hi[i] - lo[i]) / h)) + 1 for i in range(3))

    def coords(self, idx):
        return self.lo + np.asarray(idx) * self.h

    def axes(self):
        return [self.lo[i] + np.arange(self.shape[i]) * self.h for i in range(3)]


def surface_samples(v, f):
    trimesh = C.tlib()
    m = trimesh.Trimesh(v, f, process=False)
    vn = np.asarray(m.vertex_normals)
    fn = np.asarray(m.face_normals)
    e = np.unique(np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1), axis=0)
    en = vn[e[:, 0]] + vn[e[:, 1]]
    en /= np.linalg.norm(en, axis=1, keepdims=True) + 1e-12
    P = np.concatenate([v, v[f].mean(1), v[e].mean(1)])
    N = np.concatenate([vn, fn, en])
    src = np.concatenate([np.arange(len(v)), f[:, 0], e[:, 0]])     # a vertex for the label lookup
    return P, N, src


def build_sdf(G, P, N, band=0.006):
    t0 = time.time()
    idx = np.floor((P - G.lo) / G.h + 0.5).astype(int)
    ok = np.all((idx >= 0) & (idx < np.array(G.shape)), 1)
    shell = np.zeros(G.shape, bool)
    shell[tuple(idx[ok].T)] = True
    solid = ndimage.binary_fill_holes(shell)
    din = ndimage.distance_transform_edt(solid) * G.h
    dout = ndimage.distance_transform_edt(~solid) * G.h
    F = np.where(solid, -din, dout).astype(np.float32)
    nb = np.nonzero(np.abs(F) < band + G.h)
    X = G.coords(np.stack(nb, 1))
    tree = cKDTree(P)
    d, j = tree.query(X, workers=-1)
    sgn = np.sign(((X - P[j]) * N[j]).sum(1))
    sgn[sgn == 0] = 1
    F[nb] = (sgn * d).astype(np.float32)
    print(f"  sdf {G.shape} in {time.time() - t0:.0f}s", flush=True)
    return F, tree


def label_field(G, F, tree, lab_s, depth=0.06):
    L = np.full(G.shape, -1, np.int8)
    nb = np.nonzero(F < 0.004)
    X = G.coords(np.stack(nb, 1))
    _, j = tree.query(X, workers=-1)
    L[nb] = lab_s[j]
    return L


def seg_dist(X, a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    ab = b - a
    t = np.clip(((X - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(X - (a + t[:, None] * ab), axis=1), t


def capsule_sdf(X, pts, radii):
    """Tapered capsule chain through pts with radii (linear along each segment)."""
    d = np.full(len(X), np.inf, np.float32)
    for i in range(len(pts) - 1):
        dd, t = seg_dist(X, pts[i], pts[i + 1])
        r = radii[i] * (1 - t) + radii[i + 1] * t
        d = np.minimum(d, dd - r)
    return d


def skeleton(v, lab):
    Hm = v[:, 2].max()
    s = Hm / 1.065
    xm = float(np.median(v[:, 0]))
    z = v[:, 2] / Hm
    S = {}
    for k, p in SKEL.items():
        S[k] = (xm + p[0] * s, p[1] * s, p[2] * s)
    for side, sg in (("R", -1), ("L", 1)):
        for k in ("shoulder", "elbow", "wrist", "hand", "hip", "knee"):
            p = SKEL[k]
            S[f"{k}_{side}"] = (xm + sg * p[0] * s, p[1] * s, p[2] * s)
        # wrist from the top of the hand's skin
        hand = (lab == PI["skin"]) & (z < 0.45) & (z > 0.15) & (np.sign(v[:, 0] - xm) == sg) & (np.abs(v[:, 0] - xm) > 0.12 * s)
        hv = v[hand]
        top = hv[hv[:, 2] > hv[:, 2].max() - 0.03 * s]
        S[f"wrist_{side}"] = tuple(top.mean(0) - np.array([0, 0, 0.01 * s]))
        S[f"hand_{side}"] = tuple(hv.mean(0))
        # ankle: boot-collar ring centre
        ring = (z > HEIGHTS["boot_top"] - 0.02) & (z < HEIGHTS["boot_top"]) & (np.sign(v[:, 0] - xm) == sg) & (np.abs(v[:, 0] - xm) < 0.14 * s)
        c = np.median(v[ring], 0)
        S[f"ankle_{side}"] = (float(c[0]), float(c[1]), float(HEIGHTS["boot_top"] * Hm))
        S[f"toe_{side}"] = (float(c[0]), float(c[1] - 0.09 * s), 0.03 * s)
    for k in [k for k in S if k in ("shoulder", "elbow", "wrist", "hand", "hip", "knee")]:
        del S[k]
    return {k: [float(x) for x in p] for k, p in S.items()}


def owners(X, S):
    """Owner index per point: 0 torso/neck/head, 1 arm R, 2 arm L, 3 leg R, 4 leg L."""
    d = []
    d.append(np.minimum(seg_dist(X, S["pelvis"], S["chest"])[0] - RAD["torso"],
                        seg_dist(X, S["chest"], S["head"])[0] - RAD["neck"]))
    for side in ("R", "L"):
        d.append(np.minimum.reduce([seg_dist(X, S[f"shoulder_{side}"], S[f"elbow_{side}"])[0] - RAD["upper"],
                                    seg_dist(X, S[f"elbow_{side}"], S[f"wrist_{side}"])[0] - RAD["fore"],
                                    seg_dist(X, S[f"wrist_{side}"], S[f"hand_{side}"])[0] - RAD["hand"]]))
    for side in ("R", "L"):
        d.append(np.minimum(seg_dist(X, S[f"hip_{side}"], S[f"knee_{side}"])[0] - RAD["thigh"],
                            seg_dist(X, S[f"knee_{side}"], S[f"ankle_{side}"])[0] - RAD["shin"]))
    d = np.stack(d, 1)
    return d


def extract(G, field, path, level=0.0, keep_largest=False, min_faces=200, keep_n=None):
    if field.min() >= level or field.max() <= level:
        print("  EMPTY", path)
        return None
    vv, ff, _, _ = marching_cubes(field, level, spacing=(G.h,) * 3)
    vv = vv + G.lo
    trimesh = C.tlib()
    m = trimesh.Trimesh(vv, ff, process=True)
    parts = m.split(only_watertight=False)
    if keep_largest:
        m = max(parts, key=lambda p: len(p.faces))
    elif keep_n:
        parts = sorted(parts, key=lambda p: -len(p.faces))[:keep_n]
        m = trimesh.util.concatenate(parts)
    else:
        parts = [p for p in parts if len(p.faces) >= min_faces]
        m = trimesh.util.concatenate(parts)
    C.save_mesh(path, np.asarray(m.vertices), np.asarray(m.faces))
    print(f"  wrote {os.path.basename(path)}: {len(m.vertices)} verts, {len(parts) if not keep_largest else 1} pieces", flush=True)
    return m


VALID = {}


def smooth_region(mask, G, sigma=REGION_SIGMA):
    """Gaussian-smoothed region indicator, normalised by the labelled (valid) voxels, so a
    region touching the surface stays ~1 at the surface instead of fading with the empty
    outside."""
    num = ndimage.gaussian_filter(mask.astype(np.float32), sigma / G.h)
    va = VALID.get(id(G))
    if va is None:
        return num
    den = ndimage.gaussian_filter(va.astype(np.float32), sigma / G.h)
    return np.where(den > 0.05, num / np.maximum(den, 1e-3), 0.0).astype(np.float32)


def region_sdf(m, G):
    """Soft mask -> approximate distance field (negative inside the region)."""
    return (0.5 - m) * (2.5 * REGION_SIGMA * 2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="full_mv")
    ap.add_argument("--h", type=float, default=0.002)
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    out = os.path.join(C.OUT, a.tag)
    raw = os.path.join(out, "raw")
    os.makedirs(raw, exist_ok=True)
    only = set(a.only.split(",")) if a.only else None
    v, f = C.load_mesh(os.path.join(out, "registered.ply"))
    lab = np.load(os.path.join(out, "labels.npy"))
    Hm = v[:, 2].max()
    S = skeleton(v, lab)
    json.dump(S, open(os.path.join(out, "skeleton.json"), "w"), indent=1)
    P, N, src = surface_samples(v, f)
    lab_s = lab[src].astype(np.int8)
    lo = v.min(0) - 0.012
    hi = v.max(0) + 0.012
    G = Grid(lo, hi, a.h)
    print("grid", G.shape, flush=True)
    F, tree = build_sdf(G, P, N)
    L = label_field(G, F, tree, lab_s)
    VALID[id(G)] = L >= 0
    ax = G.axes()
    # ---- owners and the arm gap, on the voxels near/inside the figure
    nb = np.nonzero(F < 0.01)
    X = G.coords(np.stack(nb, 1))
    D = owners(X, S)
    own = D.argmin(1)
    arm = np.isin(own, [1, 2])
    d_arm = np.where(own == 1, D[:, 1], D[:, 2])
    d_arm = np.minimum(D[:, 1], D[:, 2])
    d_rest = np.minimum.reduce([D[:, 0], D[:, 3], D[:, 4]])
    delta = d_rest - d_arm                      # >0 arm territory
    below = X[:, 2] < (S["shoulder_R"][2] - 0.07 * Hm / 1.065)
    carve = np.zeros(G.shape, np.float32) - 1.0
    cv = np.where(below, ARM_GAP / 2 - np.abs(delta), -1.0)
    carve[nb] = cv
    OWN = np.full(G.shape, -1, np.int8)
    OWN[nb] = own
    # torso/leg-owned voxels that took a skin label from a fused hand get the nearest garment
    # label instead (so the carved contact face is shorts / sweater, not a hole)
    zz = X[:, 2]
    fix = np.isin(own, [0, 3, 4]) & (L[nb] == PI["skin"]) & (zz > (HEIGHTS["hem"] + 0.01) * Hm) & (zz < (HEIGHTS["chin"] - 0.01) * Hm)
    garm = np.isin(lab_s, [PI["sweater"], PI["shorts"]])
    gtree = cKDTree(P[garm])
    _, jj = gtree.query(X[fix], workers=-1)
    Lnb = L[nb]
    Lnb[fix] = lab_s[garm][jj]
    L[nb] = Lnb
    print("  relabelled", int(fix.sum()), "torso voxels from skin to garment", flush=True)
    # ---- per-label smoothing of F
    Fs = np.zeros_like(F)
    wsum = np.zeros_like(F)
    for p, sg in SMOOTH.items():
        m = smooth_region(L == PI[p], G, 0.004)
        if m.max() < 1e-3:
            continue
        Fs += m * ndimage.gaussian_filter(F, sg / G.h)
        wsum += m
    Fs = np.where(wsum > 1e-3, Fs / np.maximum(wsum, 1e-3), F)
    Fs = np.maximum(Fs, carve)                    # arms separated from torso / legs
    del wsum
    Xg = None
    z_idx = lambda zz: int(round((zz - G.lo[2]) / G.h))
    Z = ax[2][None, None, :]
    zf = Z / Hm

    def want(n):
        return only is None or n in only

    # ---- region masks (soft)
    Lc = L.copy()
    sweater_r = smooth_region(np.isin(Lc, [PI["sweater"], PI["suspenders"]]), G)
    shorts_r = smooth_region((Lc == PI["shorts"]) & ~(np.isin(OWN, [1, 2]) & (zf < HEIGHTS["cuff"] - 0.012)), G)
    # socks: a band SOCK_H above each leg's boot collar (top of the boot voxels near the leg
    # axis), on the leg owners; the colour label alone loses the sock in shadow
    Xa, Ya = ax[0][:, None, None], ax[1][None, :, None]
    sock_m = np.zeros(G.shape, bool)
    for side, oi in (("R", 3), ("L", 4)):
        an = S[f"ankle_{side}"]
        near = ((Xa - an[0]) ** 2 + (Ya - an[1]) ** 2) < 0.06 ** 2
        bz = np.nonzero(((Lc == PI["boots"]) & near & (Z < (HEIGHTS["sock_top"] + 0.03) * Hm)).any((0, 1)))[0]
        btop = ax[2][bz.max()] if len(bz) else an[2]
        btop = min(btop, (HEIGHTS["boot_top"] + 0.012) * Hm)
        sock_m |= near & (Z > btop - 0.012) & (Z < btop + SOCK_H) & (OWN == oi) & (Lc != PI["shorts"])
    socks_r = smooth_region(sock_m, G, 0.0015)
    boots_r = smooth_region((Lc == PI["boots"]) & ~(sock_m & (Lc != PI["boots"])), G)
    skin_r = smooth_region(Lc == PI["skin"], G)
    armown = smooth_region(np.isin(OWN, [1, 2]), G, 0.002)
    # sweater continues under the shorts waistband (tucked in)
    waist = HEIGHTS["waist_top"] * Hm
    tuck = (shorts_r > 0.5) & (Z > waist - T_TUCK) & (Z < waist + 0.02)
    if want("sweater"):
        reg = np.maximum(sweater_r, smooth_region(tuck, G))
        inner_off = np.where(tuck & (sweater_r < 0.5), T_SHORTS + 0.001, 0.0)
        Fsw = np.maximum.reduce([Fs + inner_off, -(Fs + inner_off + T_SWEATER), region_sdf(reg, G)])
        extract(G, Fsw, os.path.join(raw, "sweater.ply"), min_faces=2000)
        del Fsw
    if want("shorts"):
        Fsh = np.maximum.reduce([Fs, -(Fs + T_SHORTS), region_sdf(shorts_r, G)])
        extract(G, Fsh, os.path.join(raw, "shorts.ply"), keep_largest=True)
        del Fsh
    if want("socks"):
        Fso = np.maximum.reduce([Fs, -(Fs + T_SOCKS), region_sdf(socks_r, G)])
        extract(G, Fso, os.path.join(raw, "socks.ply"), keep_n=2)
        del Fso
    if want("boots"):
        Fb = np.maximum(Fs, region_sdf(boots_r, G))
        extract(G, Fb, os.path.join(raw, "boots.ply"), keep_n=2)
        del Fb
    # ---- hands: skin of the arm owners below the cuff, plus a wrist stub into the sleeve
    nbx = np.nonzero(F < 0.03)
    Xn = G.coords(np.stack(nbx, 1))
    if want("hands"):
        # the hand = everything the arm owns below the cuff (whatever its colour label: the back
        # of the hand is in shadow in the back views), plus skin of the arm up to the cuff
        handreg = np.maximum(armown * (zf < HEIGHTS["cuff"] - 0.012), np.minimum(skin_r, armown) * (zf < HEIGHTS["cuff"] + 0.03))
        Fh = np.maximum(Fs, region_sdf(handreg, G))
        stub = np.full(G.shape, 1.0, np.float32)
        sv = np.full(len(Xn), np.inf, np.float32)
        for side in ("R", "L"):
            w, e = np.array(S[f"wrist_{side}"]), np.array(S[f"elbow_{side}"])
            sv = np.minimum(sv, capsule_sdf(Xn, [w - (e - w) * 0.25, w + (e - w) * 0.45], [ARM_R[2] * 1.05, ARM_R[2]]))
        stub[nbx] = sv
        Fh = np.minimum(Fh, np.maximum(stub, Fs + T_SWEATER + CLEAR))
        extract(G, Fh, os.path.join(raw, "hands.ply"), keep_n=2)
        del Fh, stub
    # ---- body: eroded figure in the torso / arm regions + leg capsules + visible shins
    if want("body"):
        legc = np.full(G.shape, 1.0, np.float32)
        lv = np.full(len(Xn), np.inf, np.float32)
        armc = np.full(len(Xn), np.inf, np.float32)
        for side in ("R", "L"):
            lv = np.minimum(lv, capsule_sdf(Xn, [S[f"hip_{side}"], S[f"knee_{side}"], S[f"ankle_{side}"],
                                                 np.array(S[f"ankle_{side}"]) - [0, 0, 0.06]], [LEG_R[0], LEG_R[1], LEG_R[2], LEG_R[2]]))
            armc = np.minimum(armc, capsule_sdf(Xn, [S[f"shoulder_{side}"], S[f"elbow_{side}"], S[f"wrist_{side}"]], ARM_R))
        legc[nbx] = lv
        armC = np.full(G.shape, 1.0, np.float32)
        armC[nbx] = armc
        cloth_t = np.where(shorts_r > 0.5, T_SHORTS, T_SWEATER) + CLEAR
        upper = np.maximum(Fs + cloth_t, (Z - (S["hip_R"][2] - 0.02)) * -1.0)     # torso above the hips
        visible_shin = np.maximum(Fs, region_sdf(skin_r * (1 - armown) * (zf < HEIGHTS["hem"] + 0.01) * (zf > HEIGHTS["boot_top"] - 0.03), G))
        legs = np.minimum(np.maximum(legc, Fs + T_SHORTS + CLEAR), visible_shin)
        Fbody = np.minimum.reduce([upper, legs, np.maximum(armC, Fs + T_SWEATER + CLEAR)])
        Fbody = np.maximum(Fbody, Z - (HEIGHTS["chin"] * Hm + 0.0))      # body stops below the chin (head part)
        extract(G, Fbody, os.path.join(raw, "body.ply"), keep_largest=True)
        del Fbody, legc, armC
    del Fs, F, L
    # ---- head + hair on a fine sub-grid
    if want("head") or want("hair"):
        build_head(v, f, lab, S, raw, Hm)
    print("build_parts done")


def build_head(v, f, lab, S, raw, Hm):
    zc = HEIGHTS["chin"] * Hm - 0.065
    sel = v[:, 2] > zc - 0.02
    fi = np.all(sel[f], 1)
    P, N, src = surface_samples(v, f)
    keep = P[:, 2] > zc - 0.01
    P, N, src = P[keep], N[keep], src[keep]
    lo = np.array([v[sel, 0].min(), v[sel, 1].min(), zc]) - 0.008
    hi = v[sel].max(0) + 0.008
    G = Grid(lo, hi, HEAD_H)
    print("head grid", G.shape, flush=True)
    F, tree = build_sdf(G, P, N, band=0.004)
    L = label_field(G, F, tree, lab[src].astype(np.int8))
    VALID[id(G)] = L >= 0
    Z = G.axes()[2][None, None, :]
    solid = F < 0
    hair_l = smooth_region(L == PI["hair"], G, 0.003) > 0.5
    # scalp = opening of the solid (strands vanish), lightly low-passed
    r = int(round(HAIR_OPEN / G.h))
    st = ndimage.generate_binary_structure(3, 1)
    er = ndimage.binary_erosion(solid, st, iterations=r)
    op = ndimage.binary_dilation(er, st, iterations=r) & solid
    din = ndimage.distance_transform_edt(op) * G.h
    dout = ndimage.distance_transform_edt(~op) * G.h
    Fo = ndimage.gaussian_filter(np.where(op, -din, dout).astype(np.float32), 0.0025 / G.h)
    # back of the skull: the generator made the back hair a solid mass that survives the
    # opening; there the scalp is at least HAIR_LAYER under the surface, so the hair is a layer
    Yg = G.axes()[1][None, :, None]
    cy = S["head"][1]
    back = ndimage.gaussian_filter(((Yg > cy + 0.02) & np.ones(G.shape, bool)).astype(np.float32), 0.006 / G.h)
    Fo = np.maximum(Fo, (Fsk_pre := ndimage.gaussian_filter(F, 0.003 / G.h)) + HAIR_LAYER * back)
    Fsk = ndimage.gaussian_filter(F, SMOOTH["skin"] / G.h)
    hz = smooth_region(hair_l, G, 0.008)     # wide blend: no ledge at the hairline
    # head = original surface outside the hair zone, the opened scalp (pushed in 1 mm) inside it
    Fhead = (1 - hz) * Fsk + hz * (Fo + 0.001)
    # neck stump: cut the generated collar off below the chin line, close with a cylinder into
    # the body
    chin = HEIGHTS["chin"] * Hm
    nb = np.nonzero(Fhead < 0.02)
    Fhead = np.maximum(Fhead, -(Z - (chin - 0.012)))
    ax = G.axes()
    XX, YY = np.meshgrid(ax[0], ax[1], indexing="ij")
    nx, ny = S["neck"][0], S["neck"][1] + 0.01
    neck = np.sqrt(((XX - nx) / 1.25) ** 2 + (YY - ny) ** 2)[:, :, None] - 0.072
    neck = np.maximum(neck, -(Z - (chin - 0.05)))
    neck = np.maximum(neck, Z - (chin + 0.04))
    k = 0.01
    hh = np.clip(0.5 + 0.5 * (neck - Fhead) / k, 0, 1)
    Fhead = neck * (1 - hh) + Fhead * hh - k * hh * (1 - hh)
    extract(G, Fhead, os.path.join(raw, "head.ply"), keep_largest=True)
    # hair: the solid outside the scalp in the hair zone, rooted 1.5 mm into it
    Fhair = np.maximum.reduce([ndimage.gaussian_filter(F, SMOOTH["hair"] / G.h), -(Fo + 0.0015),
                               region_sdf(hz, G)])
    extract(G, Fhair, os.path.join(raw, "hair.ply"), min_faces=150)


if __name__ == "__main__":
    main()
