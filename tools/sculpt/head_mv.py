"""Round 10, candidate D: Arthur's head from the multi-view guide (head_mv.ply).

    python tools/sculpt/head_mv.py [--out DIR] [--cache DIR] [--stage raw|full] [--tilt]

head_mv (Hunyuan multi-view: front, right and back of the turnaround) has the real profile,
skull back, ears and hair mass; its face is rougher than head_closeup's. Steps:

1. Register by landmarks into candidate C's build frame (tools/sculpt/head_from_guide.py):
   mirror symmetry, a nose-down levelling pitch, scale from nose tip to chin, nose tip on
   candC's nose tip; so candD is level and sits where candC sits on the round-9 body.
   (A trimmed ICP onto candC's face was tried first: it fell into a small, still-tilted fit.) `--stage raw` writes head_mv registered and nothing else (the
   guide-vs-candD comparison).
2. SDF of the registered bust on a 1 mm grid (bottom capped by the grid).
3. Hair: separated from the scalp by the guide's own geometry. A morphological opening of the
   solid (erode / dilate by HAIR_OPEN) removes everything thinner than about 2*HAIR_OPEN, i.e.
   the strands, and keeps the scalp; in the hair zone the head is the opened, lightly smoothed
   scalp, and the hair mesh is whatever of the guide lies outside the scalp (strands rooted
   HAIR_ROOT into it), cleaned of crumbs and lightly smoothed.
4. Face: per feature (lids, nose, mouth/chin, cheeks), either head_mv's own surface or
   head_closeup's (candC's field) blended in with a soft mask (FACE_FROM).
5. Eyes: eyeballs seated in the guide lids (candidate C's aperture cut); brows: the guide's
   (skin coloured ridges) are kept on the head and thin dark clay brows added (candC's brows()).
6. Neck: below a jaw line sloping up toward the ears the guide (collar, shoulders) is replaced
   by a neck stump that ends inside the round-9 collar.
7. Outputs are grown about candC's pivot exactly as candC (same placement on the body).
   `--tilt` also writes head_tilt.ply / hair_tilt.ply with the turnaround's upward tilt kept.
"""
import argparse
import json
import os
import sys
import time

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
from skimage.measure import marching_cubes

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "sculpt"))
import head_from_guide as H  # noqa: E402
from head_from_guide import Grid, smin, smax, smoothstep, write_ply, grow  # noqa: E402
from mesh_clean import _read_ply, remove_crumbs, taubin  # noqa: E402

MV = os.path.join(ROOT, "assets", "external", "hunyuan_guides", "head_mv.ply")
CANDC = os.path.join(ROOT, "assets", "meshes", "arthur_r10", "candC")
OUT = os.path.join(ROOT, "assets", "meshes", "arthur_r10", "candD")
NY = H.NY
BOXD = ((-0.26, NY - 0.05, 0.60), (0.26, 0.27, 1.13))

# registration (landmarks, see register())
MV_PITCH = 20.0               # nose-down levelling of the turnaround's upward tilt (deg)
MV_SCALE = 0.23              # cheek width = candC's (the guide's lower face is long, as in the
                             # reference profile; matching nose-to-chin made the head 1.4x too big)
MV_CHIN_Z = 0.740            # chin front height (candC's: the chin just above the collar)

# hair
HAIR_OPEN = 0.0065            # opening radius: strands are ~2.5-4 mm thick, the scalp is solid
HAIR_ROOT = 0.0020            # strands kept this far into the scalp
SCALP_SIGMA = 0.0070          # low-pass of the scalp in the hair zone (the back hair is a solid
                              # mass with strand bumps: the skull under it is smooth)
SCALP_INSET = 0.0012          # the smoothed scalp is pushed this far in under the hair
HAIR_CRUMB = 800
HAIR_FLOOR = 0.810            # nothing of the guide below this is hair (its collar / shoulders)
# back of the skull: the guide's back is its hair mass hanging as a wall down to the nape; the
# scalp there is bounded by a rounded cranium (centre y - nose tip, z; radii) and the rest of
# the mass becomes hair
CRANIUM = ((0.12, 0.878), (0.125, 0.115, 0.125))
HEAD_SOFT = 0.0008            # light global low-pass (the guide's surface ripple)
# pass 2 -----------------------------------------------------------------------------------
LEVEL_FIX = 7.0               # the 20 deg levelling over-corrects: the finished head is turned back
                              # nose-up by this (ear centre ~ nose-tip height, as in the Neutral face
                              # and the turnaround front); total levelling = MV_PITCH - LEVEL_FIX
LEVEL_PIVOT = (0.0, 0.14, 0.76)   # (x, y - nose tip, z): the neck
BACK_Y = (0.16, 0.20)         # behind this (y - nose tip) the guide's back hair wall is dropped
BACK_TOP = (0.955, 0.975)     # ...below this height (the crown fan above stays the guide's)
BACK_STRANDS = 34             # lying clay strands on the rounded back of the skull (the guide has a
                              # solid mass there, no separable strands)
HAIR_THIN = (0.0011, 0.0009)  # strand SDF shrink at the root / extra toward the tips (~1/3 radius)
HAIR_THICK_OPEN = 0.0032      # parts thicker than ~2x this (tip balls, dense clumps) shrink more
HAIR_THICK_THIN = 0.0018
HAIR_SOFT = 0.0008            # rolled clay, not crust
FACE_SIGMA = 0.0036           # feature-masked smoothing of cheeks / forehead
LID_CLEAN = False             # an opening at the aperture made the shards worse (p3)
LID_LO = -34.0                # lower-lid edge elevation (candC's -42 left a ragged gap)
LID_SIGMA = 0.0013            # the lids get a light low-pass only (the guide's lid 'brain' ripple)
FOREHEAD_SIGMA = 0.0060
TOP_OPEN = 0.0040             # opening of the forehead / scalp above the brows: strand stubs go
BAG = 0.0024                  # soft lower-lid bags: the guide surface pushed out by this
LID_HEAVY = 0.0018            # upper lids pushed out (heavier) by this
NOSE_WIDEN = 0.70             # nose base / wings stretched sideways by this (0 at the bridge)
EAR_NARROW = 0.86             # ears pulled in toward the head (x beyond the root scaled by this)

# face: which source wins per feature ("mv" = head_mv, "cu" = head_closeup via candC)
FACE_FROM = {"lids": "mv", "nose": "mv", "mouth": "mv", "cheeks": "mv"}
FACE_MASKS = {   # centre (x, y - nose tip, z), radii, |x| mirrored (candD build frame)
    "lids": ((0.056, 0.055, 0.868), (0.036, 0.040, 0.028)),
    "nose": ((0.0, 0.020, 0.832), (0.036, 0.045, 0.045)),
    "mouth": ((0.0, 0.045, 0.775), (0.052, 0.040, 0.030)),
    "cheeks": ((0.078, 0.060, 0.808), (0.035, 0.050, 0.040)),
}
# head_closeup (candC) -> candD landmarks: eyeball centres R, L, nose tip, mouth centre, chin front
CU_LM = [(-0.0461, -0.1013, 0.9060), (0.0471, -0.0993, 0.9085), (0.0, NY, 0.862), (0.0, NY + 0.040, 0.790), (0.0, NY + 0.050, 0.722)]
MV_LM_REST = [(0.0, NY, 0.810), (0.0, NY + 0.030, 0.783), (0.0, NY + 0.035, 0.740)]   # eyes come from eye_centres

# eyes: lid-blob centres of head_mv (front surface x, z after registration); candC's eye
# machinery (head_from_guide.eye_centres / eyes_edit) is reused with these values
EYE_XZ = {"R": (-0.056, 0.865), "L": (0.058, 0.868)}
EYE_R = 0.030
EYE_BULGE = -0.004            # eyeballs seated deeper than candC's (the guide's lids are thinner)
# brows: thin worried dark clay rolls laid along the guide's own brow ridges
# (x offset outward from the eye, z above the eye's front centre), inner end high
BROW_CP = [(-0.032, 0.058), (-0.012, 0.058), (0.012, 0.052), (0.030, 0.040)]
BROW_R = (0.0050, 0.0034)

# mouth: one incised down-turned line in the guide's lip crease
MOUTH_Z, MOUTH_W, MOUTH_DROOP, MOUTH_R = 0.783, 0.036, 0.006, 0.0021

# ear outline seen from the side (centre y - nose tip, z; radii), measured on the registered guide
EAR_YZ = ((0.155, 0.830), (0.058, 0.078))
EAR_RZ_HAIR = 0.064           # for the hair split: the crust right above the ear tops is hair
EAR_RZ_LOW = 0.050            # pass 2: was 0.066, which kept a collar plate under the lobes

# jaw / neck (build frame)
CHIN_Z = 0.718
JAW_SLOPE = 0.90
NECK_C = (0.086, 0.078, 0.140)   # half-width, half-depth, centre y - nose tip (short, thick)
NECK_BOTTOM = 0.655


def candc_build_verts():
    v, f, _ = _read_ply(os.path.join(CANDC, "head.ply"))
    return H.GROW_PIVOT + (v - H.GROW_PIVOT) / H.GROW, f


def candc_eyes():
    L = json.load(open(os.path.join(CANDC, "eyes.json")))
    return {k: H.GROW_PIVOT + (np.array(c) - H.GROW_PIVOT) / H.GROW for k, c in L["eyes"].items()}


def register(v):
    """head_mv (Y-up, +Z front) -> candC build frame (Z-up, -Y front), levelled.

    Yaw/roll/x from mirror symmetry of the head (head_from_guide.symmetry_fit). The turnaround
    head is tilted up (profile: brow-to-chin line ~20 deg chin-forward); it is turned nose-down
    by MV_PITCH. Scale MV_SCALE (cheek width = candC's); the chin front goes to candC's chin
    height, the nose tip to candC's nose-tip depth (NY)."""
    w = np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1).astype(np.float64)
    head = w[w[:, 2] > -0.35]
    yaw, roll, x0 = H.symmetry_fit(head[head[:, 2] > -0.1])
    Rm = Rotation.from_euler("zy", [yaw, roll], degrees=True).as_matrix()
    w = w @ Rm.T
    w[:, 0] -= x0
    Rp = Rotation.from_euler("x", MV_PITCH, degrees=True).as_matrix()
    w = w @ Rp.T
    mid = np.abs(w[:, 0]) < 0.03
    nz = mid & (w[:, 2] > -0.10)
    tip = w[nz][np.argmin(w[nz][:, 1])]
    # chin front: the most forward midline point well below the nose (the chin bulge)
    cz = mid & (w[:, 2] < tip[2] - 0.30) & (w[:, 2] > tip[2] - 0.55)
    chin = w[cz][np.argmin(w[cz][:, 1] + 0.0 * w[cz][:, 2])]
    s = MV_SCALE
    out = (w - tip) * s + np.array((0.0, NY, MV_CHIN_Z + (tip[2] - chin[2]) * s))
    print(f"register: yaw {yaw:.2f} roll {roll:.2f} x0 {x0:.4f} pitch {MV_PITCH}, scale {s:.4f}, "
          f"nose tip z {MV_CHIN_Z + (tip[2] - chin[2]) * s:.3f}, chin y-NY {(chin[1] - tip[1]) * s:.3f}", flush=True)
    return out, MV_PITCH


def close_holes(v, f):
    """Fan-fill the guide's few small open boundary loops (146 edges on head_mv), so the
    inside/outside fill cannot leak."""
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    key = np.sort(e, 1)
    u, inv, cnt = np.unique(key, axis=0, return_inverse=True, return_counts=True)
    be = e[cnt[inv.ravel()] == 1]                       # directed boundary edges
    nxt = {a: b for a, b in be}
    seen, newv, newf = set(), [], []
    for a0 in list(nxt):
        if a0 in seen:
            continue
        loop, a = [], a0
        while a not in seen and a in nxt:
            seen.add(a)
            loop.append(a)
            a = nxt[a]
        if len(loop) < 3:
            continue
        ci = len(v) + len(newv)
        newv.append(v[loop].mean(0))
        for i in range(len(loop)):
            newf.append((loop[(i + 1) % len(loop)], loop[i], ci))   # opposite winding to the boundary
    if newv:
        v = np.concatenate([v, np.array(newv)])
        f = np.concatenate([f, np.array(newf)])
    print(f"close_holes: {len(newv)} loops filled", flush=True)
    return v, f


def mesh_sdf(G, v, f):
    """Signed distance of a closed mesh that may extend beyond the grid (the bust): inside is
    classified on a coarse grid covering the whole mesh, the fine grid takes its sign from that
    and exact distances near the surface (sign from the surface normals)."""
    pts, nrm = H.surface_samples(v, f, G.h * 0.45)
    hc = 0.002
    Gc = Grid(v.min(0) - 3 * hc, v.max(0) + 3 * hc, hc)
    ic = np.round((pts - Gc.lo) / hc).astype(int)
    shc = np.zeros(Gc.n, bool)
    shc[tuple(ic.T)] = True
    shc = ndimage.binary_dilation(shc, iterations=1)
    insc = ndimage.binary_fill_holes(shc)
    print(f"sdf: coarse inside {insc.sum()} of {insc.size}", flush=True)
    X, Y, Z = G.xyz()
    idx = [np.clip(np.round((G.axes[i] - Gc.lo[i]) / hc).astype(int), 0, Gc.n[i] - 1) for i in range(3)]
    inside = insc[np.ix_(*idx)]
    F = ndimage.distance_transform_edt(~inside).astype(np.float32)
    F -= ndimage.distance_transform_edt(inside).astype(np.float32)
    F *= G.h
    ok = np.all((pts >= G.lo - 0.01) & (pts <= G.lo + G.h * (G.n - 1) + 0.01), 1)
    bi = np.nonzero(np.abs(F) < 5 * G.h)
    q = np.stack([G.axes[i][bi[i]] for i in range(3)], 1)
    d, j = cKDTree(pts[ok]).query(q, workers=-1)
    sgn = np.sign(np.einsum("ij,ij->i", q - pts[ok][j], nrm[ok][j]))
    sgn[sgn == 0] = 1
    F[bi] = (d * sgn).astype(np.float32)
    return F


def ear_mask(G, x0=0.112, rz_top=None):
    """1 on the ears: beside the head (|x| beyond x0) inside the ear's outline seen from the
    side (an ellipse in y, z: EAR_YZ). Everything else beside the jaw is the guide's collar."""
    X, Y, Z = G.xyz()
    (cy, cz), (ry, rz) = EAR_YZ
    rzz = np.where(Z < cz, EAR_RZ_LOW, rz if rz_top is None else rz_top)                    # the lobe ends above the collar
    e = np.sqrt(((Y - (NY + cy)) / ry) ** 2 + ((Z - cz) / rzz) ** 2)
    low = smoothstep(cz - 0.035, cz - 0.050, Z)                 # lower lobe: only the ear itself,
    xin = x0 + low * 0.030                                       # not the collar where it meets the head
    return (smoothstep(xin, xin + 0.012, np.abs(X)) * (1 - smoothstep(0.92, 1.0, e))).astype(np.float32)


def hair_zone(G):
    """1 where hair may be: above the brows/temples and over the back of the skull, never on
    the face or the ears."""
    X, Y, Z = G.xyz()
    front = smoothstep(NY + 0.085, NY + 0.115, Y)            # 0 on the face
    top = smoothstep(0.940, 0.955, Z)                          # above the brow ridges everywhere
    back = smoothstep(NY + 0.15, NY + 0.19, Y) * smoothstep(0.748, 0.768, Z)
    top = np.maximum(top, smoothstep(0.928, 0.940, Z) * smoothstep(NY + 0.06, NY + 0.08, Y))  # hairline stubs
    side = smoothstep(0.878, 0.908, Z) * front                   # temples above the ears
    z = np.clip(np.maximum(np.maximum(top, back), side), 0, 1)
    return (z * (1 - ear_mask(G, 0.100, EAR_RZ_HAIR))).astype(np.float32)


def split_hair(G, F):
    occ = F < 0
    core = F < -HAIR_OPEN
    D = ndimage.distance_transform_edt(~core).astype(np.float32) * G.h
    S = np.where(core, F + HAIR_OPEN, D) - HAIR_OPEN          # opened solid (approximate SDF)
    S = np.maximum(S, F)                                       # never larger than the guide
    S = ndimage.gaussian_filter(S, SCALP_SIGMA / G.h) + SCALP_INSET
    X, Y, Z = G.xyz()
    (cy, cz), (rx, ry, rz) = CRANIUM
    E = (np.sqrt((X / rx) ** 2 + ((Y - (NY + cy)) / ry) ** 2 + ((Z - cz) / rz) ** 2) - 1) * min(rx, ry, rz)
    wb = (smoothstep(NY + 0.15, NY + 0.19, Y) * (1 - ear_mask(G, 0.100))).astype(np.float32)
    S = S + wb * (np.maximum(S, E) - S)
    # the back: a rounded skull (no hair wall), from the crown down to the nape
    wE = (smoothstep(NY + BACK_Y[0] - 0.02, NY + BACK_Y[1], Y) * (1 - smoothstep(*BACK_TOP, Z))
          * (1 - ear_mask(G, 0.100))).astype(np.float32)
    S = S + wE * (E - S)
    z = hair_zone(G)
    head = F + z * (S - F)
    hairF = np.where(z > 0.5, np.maximum(F, -(S + HAIR_ROOT)), 1.0).astype(np.float32)
    hairF = np.maximum(hairF, (HAIR_FLOOR - Z).astype(np.float32))      # no collar in the hair
    back = (smoothstep(NY + BACK_Y[0], NY + BACK_Y[1], Y) * (1 - smoothstep(*BACK_TOP, Z))).astype(np.float32)
    hairF = hairF + back * 0.02                                          # the guide's back wall goes
    # thinner hand-rolled strands: shrink the strand SDF (more toward the tips, i.e. away from
    # the scalp), and more where the guide is thick (round tip balls, dense crown clumps)
    hocc = hairF < 0
    thick = hairF < -HAIR_THICK_OPEN
    thick = ndimage.binary_dilation(thick, iterations=int(round(HAIR_THICK_OPEN / G.h)) + 1) & hocc
    thick = ndimage.gaussian_filter(thick.astype(np.float32), 1.0)
    tip = np.clip(S / 0.05, 0, 1).astype(np.float32)
    hairF = hairF + HAIR_THIN[0] + HAIR_THIN[1] * tip + HAIR_THICK_THIN * thick
    print(f"hair split: guide solid {occ.sum()} vox, scalp {int((S < 0).sum())}, hair {int((hairF < 0).sum())}", flush=True)
    return head.astype(np.float32), hairF


def blend_face(G, F, Fc):
    X, Y, Z = G.xyz()
    for feat, src in FACE_FROM.items():
        if src != "cu":
            continue
        (cx, cy, cz), (rx, ry, rz) = FACE_MASKS[feat]
        r = np.sqrt(((np.abs(X) - cx) / rx) ** 2 + ((Y - (NY + cy)) / ry) ** 2 + ((Z - cz) / rz) ** 2)
        w = (1 - smoothstep(0.6, 1.0, r)).astype(np.float32)
        F = F + w * (Fc - F)
    return F


def brows(G, F, S, eyes):
    rng = np.random.default_rng(31)
    for side, c in eyes.items():
        sgn = -1.0 if side == "R" else 1.0
        x0, z0 = EYE_XZ[side]
        pts2 = np.array([(x0 + sgn * dx, z0 + dz) for dx, dz in BROW_CP])
        for dz, (r0, r1), sh in ((0.0, BROW_R, (0.0, 1.0)), (0.0025, (BROW_R[1], BROW_R[1] * 0.8), (0.1, 0.7))):
            q = pts2.copy()
            q[:, 1] += dz + rng.normal(0, 0.0010, len(q))
            curve = H.bezier(*q, 30)[int(sh[0] * 29): int(sh[1] * 29) + 1]
            P = np.array([p for p in (H.project_front(G, F, x, z, 0.0) for x, z in curve) if p is not None])
            nrm = np.array([H.normal_at(G, F, p) for p in P])
            S.add(P + nrm * (r0 * 0.5), r0, r1, lump=0.12)


def mouth(G, F):
    xs = np.linspace(-MOUTH_W, MOUTH_W, 41)
    zs = MOUTH_Z - MOUTH_DROOP * (xs / MOUTH_W) ** 2 + 0.0008 * (xs / MOUTH_W)
    pts = np.array([p for p in (H.project_front(G, F, x, z, 0.0014) for x, z in zip(xs, zs)) if p is not None])
    lo = np.floor((pts.min(0) - 0.01 - G.lo) / G.h).astype(int)
    hi = np.ceil((pts.max(0) + 0.01 - G.lo) / G.h).astype(int)
    sl = tuple(slice(lo[i], hi[i]) for i in range(3))
    q = np.stack(np.meshgrid(*[G.axes[i][sl[i]] for i in range(3)], indexing="ij"), -1).reshape(-1, 3)
    d, j = cKDTree(pts).query(q)
    taper = MOUTH_R * (0.6 + 0.4 * np.cos(np.linspace(-1.2, 1.2, len(pts))) ** 0.5)
    groove = (d - taper[j]).reshape(F[sl].shape).astype(np.float32)
    F[sl] = smax(F[sl], -groove, 0.0010)
    return F


def _box(G, lo, hi):
    i0 = np.floor((np.array(lo) - G.lo) / G.h).astype(int).clip(0)
    i1 = np.ceil((np.array(hi) - G.lo) / G.h).astype(int)
    sl = tuple(slice(i0[i], i1[i]) for i in range(3))
    return sl, G.axes[0][sl[0]][:, None, None], G.axes[1][sl[1]][None, :, None], G.axes[2][sl[2]][None, None, :]


def face_edits(G, F):
    """Feature-masked smoothing of cheeks/forehead (nose, lids, mouth, brow ridges and ears left
    alone), soft lower-lid bags and heavier upper lids (the guide surface pushed out), a pear
    nose (the guide nose stretched sideways toward its base) and slightly narrower ears.
    All local (sub-boxes of the grid)."""
    F = F.copy()
    # --- face smoothing, bags, lids
    sl, X, Y, Z = _box(G, (-0.13, NY - 0.02, 0.72), (0.13, NY + 0.15, 0.99))
    ax = np.abs(X)

    def ell(c, r, mirror=True):
        cx, cy, cz = c
        xx = (ax - cx) if mirror else X - cx
        return np.sqrt((xx / r[0]) ** 2 + ((Y - (NY + cy)) / r[1]) ** 2 + ((Z - cz) / r[2]) ** 2)
    face = ((1 - smoothstep(NY + 0.10, NY + 0.13, Y)) * smoothstep(0.73, 0.75, Z) * (1 - smoothstep(0.95, 0.97, Z))
            * (1 - smoothstep(0.105, 0.12, ax)))
    keep = np.maximum.reduce([1 - smoothstep(0.7, 1.0, ell((0.0, 0.02, 0.832), (0.042, 0.06, 0.052), False)),
                              1 - smoothstep(0.7, 1.0, ell((0.057, 0.045, 0.866), (0.036, 0.05, 0.026))),
                              1 - smoothstep(0.7, 1.0, ell((0.0, 0.04, 0.783), (0.046, 0.05, 0.016), False))])
    w = (face * (1 - keep)).astype(np.float32)
    sub = F[sl]
    sub = sub + w * (ndimage.gaussian_filter(sub, FACE_SIGMA / G.h) - sub)
    # forehead: the guide's brow crust (two horn-like lumps) smoothed away; the brows are rebuilt
    wf = (smoothstep(0.892, 0.905, Z) * (1 - smoothstep(0.095, 0.115, ax))
          * (1 - smoothstep(NY + 0.11, NY + 0.14, Y))).astype(np.float32)
    sub = sub + wf * (ndimage.gaussian_filter(sub, FOREHEAD_SIGMA / G.h) - sub)
    wl = (1 - smoothstep(0.7, 1.0, ell((0.057, 0.045, 0.866), (0.036, 0.05, 0.026)))).astype(np.float32)
    sub = sub + wl * (ndimage.gaussian_filter(sub, LID_SIGMA / G.h) - sub)
    for (cx, cz) in (EYE_XZ["R"], EYE_XZ["L"]):
        xx = X - cx
        bag = 1 - smoothstep(0.5, 1.0, np.sqrt((xx / 0.030) ** 2 + ((Y - (NY + 0.05)) / 0.05) ** 2 + ((Z - (cz - 0.026)) / 0.009) ** 2))
        lid = 1 - smoothstep(0.5, 1.0, np.sqrt((xx / 0.032) ** 2 + ((Y - (NY + 0.05)) / 0.05) ** 2 + ((Z - (cz + 0.014)) / 0.010) ** 2))
        sub = sub - (BAG * bag + LID_HEAVY * lid).astype(np.float32)
    F[sl] = sub
    # --- pear nose: stretch x toward the base
    c = np.array((0.0, NY + 0.02, 0.832))
    sl, X, Y, Z = _box(G, c - (0.07, 0.06, 0.07), c + (0.07, 0.06, 0.07))
    r = np.sqrt((X / 0.048) ** 2 + ((Y - c[1]) / 0.06) ** 2 + ((Z - c[2]) / 0.056) ** 2)
    wn = 1 - smoothstep(0.6, 1.0, r)
    sx = 1 + wn * NOSE_WIDEN * smoothstep(0.865, 0.810, Z)
    src = np.stack(np.broadcast_arrays(X / sx, Y + 0 * X, Z + 0 * X), 0)
    idx = (src - G.lo[:, None, None, None]) / G.h
    F[sl] = ndimage.map_coordinates(F, idx.reshape(3, -1), order=1, mode="nearest").reshape(wn.shape)
    # --- narrower ears: x beyond the root pulled in
    x0 = 0.115
    for sgn in (-1, 1):
        lo = (min(sgn * x0, sgn * 0.26), NY + 0.04, 0.72)
        hi = (max(sgn * x0, sgn * 0.26), NY + 0.26, 0.95)
        sl, X, Y, Z = _box(G, lo, hi)
        (cy, cz), (ry, rz) = EAR_YZ
        e = np.sqrt(((Y - (NY + cy)) / ry) ** 2 + ((Z - cz) / rz) ** 2)
        em = (smoothstep(0.100, 0.112, np.abs(X)) * (1 - smoothstep(1.0, 1.15, e))).astype(np.float32)
        ax = np.abs(X)
        sxv = np.where(ax > x0, x0 + (ax - x0) / EAR_NARROW, ax) * sgn
        src = np.stack(np.broadcast_arrays(sxv, Y + 0 * X, Z + 0 * X), 0)
        idx = (src - G.lo[:, None, None, None]) / G.h
        Fe = ndimage.map_coordinates(F, idx.reshape(3, -1), order=1, mode="nearest").reshape(em.shape)
        F[sl] = F[sl] + em * (Fe - F[sl])
    return F


def top_open(G, F):
    """Morphological opening of the head above the brows (not the ears): removes the stubs of
    hair the split leaves on the forehead and scalp, keeps the skull's shape."""
    sl, X, Y, Z = _box(G, (-0.16, NY - 0.02, 0.895), (0.16, NY + 0.30, 1.10))
    sub = F[sl]
    core = sub < -TOP_OPEN
    D = ndimage.distance_transform_edt(~core).astype(np.float32) * G.h
    op = np.maximum(np.where(core, sub + TOP_OPEN, D) - TOP_OPEN, sub)
    op = ndimage.gaussian_filter(op, 0.0012 / G.h)
    w = (smoothstep(0.905, 0.925, Z) * (1 - smoothstep(0.112, 0.13, np.abs(X)) * (1 - smoothstep(0.93, 0.96, Z)))).astype(np.float32)
    F[sl] = sub + w * (op - sub)
    # temples above / behind the ears: the guide's hair crust left on the head goes too
    sl, X, Y, Z = _box(G, (-0.18, NY + 0.06, 0.82), (0.18, NY + 0.30, 0.97))
    sub = F[sl]
    core = sub < -TOP_OPEN
    D = ndimage.distance_transform_edt(~core).astype(np.float32) * G.h
    op = np.maximum(np.where(core, sub + TOP_OPEN, D) - TOP_OPEN, sub)
    op = ndimage.gaussian_filter(op, 0.0025 / G.h)
    Xf, Yf, Zf = (np.broadcast_to(a_, sub.shape) for a_ in (X, Y, Z))
    (cy, cz), (ry, rz) = EAR_YZ
    e = np.sqrt(((Yf - (NY + cy)) / (ry + 0.012)) ** 2 + ((Zf - cz) / (rz + 0.012)) ** 2)
    ear_zone = smoothstep(0.100, 0.112, np.abs(Xf)) * (1 - smoothstep(0.95, 1.05, e))
    w = (smoothstep(0.085, 0.10, np.abs(Xf)) * smoothstep(NY + 0.09, NY + 0.12, Yf) * smoothstep(0.835, 0.85, Zf)
         * (1 - ear_zone)).astype(np.float32)
    F[sl] = sub + w * (op - sub)
    return F


def lid_clean(G, F, eyes):
    """Remove the thin lid shards the aperture cut leaves at the inner corners: a small opening
    (erode / dilate 1.5 mm) inside each eye region only."""
    X, Y, Z = G.xyz()
    for c in eyes.values():
        lo = np.floor((c - 0.05 - G.lo) / G.h).astype(int).clip(0)
        hi = np.ceil((c + 0.05 - G.lo) / G.h).astype(int)
        sl = tuple(slice(lo[i], hi[i]) for i in range(3))
        sub = F[sl]
        core = sub < -0.0025
        D = ndimage.distance_transform_edt(~core).astype(np.float32) * G.h
        op = np.where(core, sub + 0.0025, D) - 0.0025
        op = np.maximum(op, sub)
        rr = np.sqrt((X[sl[0], :, :] - c[0]) ** 2 + (Y[:, sl[1], :] - c[1]) ** 2 + (Z[:, :, sl[2]] - c[2]) ** 2)
        w = (1 - smoothstep(H.EYE_R + 0.010, H.EYE_R + 0.018, rr)).astype(np.float32)
        F[sl] = sub + w * (op - sub)
    return F


def back_strands(G, F, S):
    """Clay strands on the rounded back of the skull (the guide has a solid mass there): rooted
    over the back from the crown down, each lies on the skull for a while, then its end lifts
    off and splays backward/outward; the ends finish raggedly at about ear level (reference
    side and back views)."""
    rng = np.random.default_rng(77)
    (cy, cz), (rx, ry, rz) = CRANIUM
    C = np.array((0.0, NY + cy, cz))

    def surf(th, ph):
        d = np.array((np.sin(th) * np.sin(ph), np.sin(th) * np.cos(ph), np.cos(th)))
        ts = np.linspace(0.25, 0.0, 400)
        vals = G.sample(F, C + ts[:, None] * d)
        if not (vals < 0).any():
            return None, None
        p = C + ts[int(np.argmax(vals < 0))] * d
        return p, H.normal_at(G, F, p)
    n = 0
    for i in range(BACK_STRANDS):
        ph0 = np.radians(rng.uniform(-58, 58))
        th0 = np.radians(rng.uniform(18, 72))
        th1 = np.radians(rng.uniform(84, 104))                  # ragged ends ~ ear level
        th1 = max(th1, th0 + np.radians(22))
        ph1 = np.clip(ph0 * rng.uniform(1.0, 1.2) + np.radians(rng.normal(0, 14)), -1.13, 1.13)
        lie = rng.uniform(0.2, 0.55)                            # fraction lying on the skull
        lift = rng.uniform(0.014, 0.034)
        P = []
        for t in np.linspace(0, 1, 30):
            p, nrm = surf(th0 + (th1 - th0) * t, ph0 + (ph1 - ph0) * t)
            if p is None:
                break
            u = max(0.0, (t - lie) / (1 - lie))
            P.append(p + nrm * (0.0018 + lift * u ** 1.5))
        if len(P) < 10:
            continue
        P = np.array(P)
        P = P + np.cumsum(rng.normal(0, 0.0009, P.shape), 0) * np.linspace(0, 1, len(P))[:, None]
        r = rng.uniform(0.0019, 0.0027)
        S.add(P, r, r * 0.85, lump=0.3)
        n += 1
    print(f"back strands: {n}", flush=True)


def relevel(p):
    Rm = Rotation.from_euler("x", -LEVEL_FIX, degrees=True).as_matrix()      # nose up
    piv = np.array((LEVEL_PIVOT[0], NY + LEVEL_PIVOT[1], LEVEL_PIVOT[2]))
    return (np.asarray(p) - piv) @ Rm.T + piv


def neck(G, F):
    X, Y, Z = G.xyz()
    jaw = (CHIN_Z + JAW_SLOPE * np.maximum(Y - (NY + 0.07), 0)) - Z      # > 0 below the jaw line
    em = ear_mask(G)
    jaw = jaw - em * 0.2                                                  # never cut the ears
    # beside the jaw below the ears: the guide's collar flaps go
    side = smoothstep(0.122, 0.132, np.abs(X)) * (1 - smoothstep(0.818, 0.838, Z)) * (1 - em)
    jaw = np.maximum(jaw, side * 0.05 - 0.025)
    above = smax(F, jaw.astype(np.float32), 0.012)
    rx, ry, cy = NECK_C
    ell = (np.sqrt((X / rx) ** 2 + ((Y - (NY + cy)) / ry) ** 2) - 1) * min(rx, ry)
    ell = np.maximum(ell, Z - (CHIN_Z + 0.06))
    out = smin(above, ell.astype(np.float32), 0.040)
    return smax(out, (NECK_BOTTOM - Z).astype(np.float32), 0.004)


def mc(G, F, crumbs=None):
    v, f, _, _ = marching_cubes(F, 0.0, spacing=(G.h,) * 3)
    v = v + G.lo
    if crumbs is None:
        v, f, _, _ = remove_crumbs(v, f)
    else:
        v, f = keep_big(v, f, crumbs)
    return v, f


def keep_big(v, f, min_faces):
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    n = len(v)
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]]])
    g = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n))
    _, lab = connected_components(g, directed=False)
    fl = lab[f[:, 0]]
    cnt = np.bincount(fl)
    keep = cnt[fl] >= min_faces
    f = f[keep]
    used = np.unique(f)
    remap = -np.ones(n, int)
    remap[used] = np.arange(len(used))
    return v[used], remap[f]


def tilt(p, pitch):
    """Undo the levelling: the turnaround's upward tilt about the neck (pitch from register)."""
    Rm = Rotation.from_euler("x", -pitch, degrees=True).as_matrix()
    piv = np.array((0.0, NY + NECK_C[2], 0.74))
    return (p - piv) @ Rm.T + piv


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--guide", default=MV)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--cache", default=os.environ.get("HEAD_MV_CACHE", "E:/tools3d/tmp/candd"))
    ap.add_argument("--stage", default="full")
    ap.add_argument("--reuse", action="store_true")
    ap.add_argument("--tilt", action="store_true")
    ap.add_argument("--face", default="", help="e.g. nose=cu,mouth=cu (default: FACE_FROM)")
    a = ap.parse_args()
    for kv in filter(None, a.face.split(",")):
        k, v_ = kv.split("=")
        FACE_FROM[k] = v_
    t0 = time.time()
    os.makedirs(a.out, exist_ok=True)
    os.makedirs(a.cache, exist_ok=True)
    G = Grid(*BOXD, 0.001)
    cache = os.path.join(a.cache, "head_mv_fields.npz")
    if a.reuse and os.path.exists(cache):
        z = np.load(cache)
        F0, Fc, pitch = z["F0"], z["Fc"], float(z["pitch"])
    else:
        v, f, _ = _read_ply(a.guide)
        w, pitch = register(v)
        if a.stage == "raw":
            keep = np.all((w > np.array(BOXD[0])) & (w < np.array(BOXD[1])), 1)
            fk = f[keep[f].all(1)]
            used = np.unique(fk)
            remap = -np.ones(len(w), int)
            remap[used] = np.arange(len(used))
            write_ply(os.path.join(a.out, "head.ply"), grow(w[used]), remap[fk])
            write_ply(os.path.join(a.out, "hair.ply"), grow(np.array([[0, -0.12, 0.85], [0.001, -0.12, 0.85], [0, -0.12, 0.851]])),
                      np.array([[0, 1, 2]]))
            L = json.load(open(H.R9_LANDMARKS))
            L["eyes"] = {"R": [0.0, -0.08, 0.86], "L": [0.0, -0.08, 0.86]}
            L["eye_radius"], L["head_scale"] = 0.001, 0.01
            L["source"] = "head_mv.py --stage raw: head_mv registered (levelled), no other edits"
            json.dump(L, open(os.path.join(a.out, "eyes.json"), "w"), indent=1)
            print("raw written", flush=True)
            return
        w, f = close_holes(w, f)
        F0 = mesh_sdf(G, w, f)
        cv, cf = candc_build_verts()
        H.EYE_XZ, H.EYE_R, H.EYE_BULGE = EYE_XZ, EYE_R, EYE_BULGE
        e = H.eye_centres(G, F0)
        dst = np.array([e["R"], e["L"]] + MV_LM_REST)
        src = np.array(CU_LM)
        ms, md = src.mean(0), dst.mean(0)
        U, Sv, Vt = np.linalg.svd((dst - md).T @ (src - ms) / len(src))
        D = np.eye(3)
        D[2, 2] = np.sign(np.linalg.det(U @ Vt))
        Rc = U @ D @ Vt
        sc = (Sv * np.diag(D)).sum() / ((src - ms) ** 2).sum(1).mean()
        cv = sc * (cv - ms) @ Rc.T + md
        print(f"closeup face -> candD: scale {sc:.3f}, landmark rms "
              f"{np.sqrt(((sc * (src - ms) @ Rc.T + md - dst) ** 2).sum(1).mean()) * 1000:.1f} mm", flush=True)
        Fc = mesh_sdf(G, cv, cf)
        np.savez(cache, F0=F0, Fc=Fc, pitch=pitch)
        print(f"fields {time.time() - t0:.0f}s", flush=True)
    F, hairF = split_hair(G, F0)
    F = ndimage.gaussian_filter(F, HEAD_SOFT / G.h)
    F = blend_face(G, F, Fc)
    F = neck(G, F)
    F = top_open(G, F)
    F = face_edits(G, F)
    F = mouth(G, F)
    H.LID_UP = 5.0                               # heavier, lower upper lids
    H.LID_LO = LID_LO                            # lower lid edge higher (less white below)
    H.LID_CUT = 0.022                            # the cut goes through the guide's bulky lower lid
    H.EYE_XZ, H.EYE_R, H.EYE_FILL, H.EYE_BULGE = EYE_XZ, EYE_R, "sdf", EYE_BULGE
    eyes = H.eye_centres(G, F)
    F = H.eyes_edit(G, F, eyes)
    if LID_CLEAN:
        F = lid_clean(G, F, eyes)
    v, f = mc(G, F)
    v = taubin(v, f, iterations=4)
    hv, hf = mc(G, ndimage.gaussian_filter(hairF, HAIR_SOFT / G.h), crumbs=HAIR_CRUMB)
    hv = taubin(hv, hf, iterations=4)
    S = H.Strands(26)
    brows(G, F, S, eyes)
    back_strands(G, F, S)
    bv, bf = S.mesh()
    hv2 = np.concatenate([hv, bv])
    hf2 = np.concatenate([hf, bf + len(hv)])
    pitch = pitch - LEVEL_FIX
    v, hv2 = relevel(v), relevel(hv2)
    eyes = {k: relevel(c[None])[0] for k, c in eyes.items()}
    write_ply(os.path.join(a.out, "head.ply"), grow(v), f)
    write_ply(os.path.join(a.out, "hair.ply"), grow(hv2), hf2)
    print(f"head {len(v)} verts, hair {len(hv2)} verts", flush=True)
    L = json.load(open(H.R9_LANDMARKS))
    L["eyes"] = {s: [round(float(x), 5) for x in grow(c)] for s, c in eyes.items()}
    L["eye_radius"] = round(H.EYE_R * H.GROW, 5)
    L["head_scale"] = round(0.40 * H.EYE_R * H.GROW / 0.016, 4)
    L["gaze"] = list(H.GAZE)
    L["source"] = "head_mv.py (round 10 candidate D); eyes/eye_radius/gaze replaced, rest = round 9"
    json.dump(L, open(os.path.join(a.out, "eyes.json"), "w"), indent=1)
    if a.tilt:
        write_ply(os.path.join(a.out, "head_tilt.ply"), grow(tilt(v, pitch)), f)
        write_ply(os.path.join(a.out, "hair_tilt.ply"), grow(tilt(hv2, pitch)), hf2)
        Lt = dict(L)
        Lt["eyes"] = {s: [round(float(x), 5) for x in grow(tilt(c[None], pitch)[0])] for s, c in eyes.items()}
        json.dump(Lt, open(os.path.join(a.out, "eyes_tilt.json"), "w"), indent=1)
    print(f"done {time.time() - t0:.0f}s, eyes {L['eyes']}, tilt pitch {pitch:.1f}", flush=True)


if __name__ == "__main__":
    main()
