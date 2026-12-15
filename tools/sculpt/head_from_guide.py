"""Round 10, candidate C: Arthur's head rebuilt from an AI guide mesh (Hunyuan3D-2 mini).

    python tools/sculpt/head_from_guide.py [GUIDE.ply] [--out DIR] [--voxel 0.001] [--stage base|full]

Input: the guide generated from the tilted-up close-up
(assets/external/hunyuan_guides/head_closeup.ply, Y-up, face toward +Z, ~2 units wide).
Output (default assets/meshes/arthur_r10/candC/):
  head.ply   watertight clay head (skin), Z-up, faces -Y, sits on the round-9 body/collar
  hair.ply   brows + hand-rolled hair strands (one mesh, dark clay)
  eyes.json  landmarks.json format (a copy of the round-9 landmarks with eyes / eye_radius /
             gaze replaced), for tools/review/r10_sheets.py --landmarks and the rig

Method (deterministic, no hand edits):
 1. Orient: Y-up -> Z-up, face -> -Y. Yaw/roll come from a mirror-symmetry fit of the face
    (nearest-neighbour distance between the face and its mirror image); pitch was chosen by
    render comparison with the Neutral expression and the front turnaround (PITCH_DEG).
    Uniform scale + translation put it on the round-9 body (SCALE, NOSE_TIP_WORLD).
 2. The guide is a thin closed shell (only the face side is real; the back of the head is
    missing). It becomes a signed distance field on a voxel grid: surface samples ->
    nearest-sample distance (KD tree), sign from the sample normals near the surface and from
    a flood fill far from it.
 3. Clay edits are SDF operations on that field:
    * a cranium core (superellipsoid) fills the hollow mask and closes the open back of the
      head; it is kept behind the guide's front surface so it never touches the face;
    * the crusty hair/brow shell above the brow line is replaced by a low-passed copy of the
      same field pulled in by the crust thickness (keeps the skull shape, loses the crust);
    * the ragged neck cut is replaced by the jowl outline at chin height extruded straight
      down into the collar (the reference has no jaw underside);
    * eyes: the lidded blobs become lid shells around real eyeballs: a shell of radius
      r + lid thickness is fused on, a lower bag roll is added, then an almond aperture
      (spherical-angle limits, upper edge drooping to the outer corner) is cut through to the
      eyeball, so the lids wrap the ball;
    * light Taubin smoothing of the final mesh only.
 4. Brows and hair are tapered, slightly lumpy tube meshes swept along curves rooted on the
    scalp (found by marching the final SDF), like hand-rolled clay strands.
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

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
from mesh_clean import _read_ply, remove_crumbs, taubin  # noqa: E402

GUIDE = os.path.join(ROOT, "assets", "external", "hunyuan_guides", "head_closeup.ply")
OUT = os.path.join(ROOT, "assets", "meshes", "arthur_r10", "candC")
R9_LANDMARKS = os.path.join(ROOT, "assets", "meshes", "arthur", "landmarks.json")

# ------------------------------------------------------------------ placement
PITCH_DEG = 33.0                        # nose-down rotation about +X (the guide is tilted back)
SCALE = 0.20                            # guide units -> world (H = 1.0 figure)
NOSE_TIP_WORLD = np.array((0.0, -0.192, 0.862))   # stump inside the round-9 collar
# The guide's depth is wrong in one way: its brow/eye block sits ~4 cm in front of the mouth
# (the reference profile has the forehead well behind the lips). A y-shear about the nose tip
# changes only the profile, never the front view, so the front proportions chosen by PITCH_DEG
# stay exactly as they are.
SHEAR = 0.45                            # y += SHEAR * (z - z_nose_tip)
BOX = ((-0.215, -0.228, 0.64), (0.215, 0.135, 1.04))   # working grid (world)

# ------------------------------------------------------------------ clay edits (world units)
# cranium core: a loft of superellipse slices (z, half-width, front depth, back depth) about
# y = CORE_Y. Measured against the guide (forehead above the brows, temple width without the
# crust) and the reference profile (back of the skull ~0.87 of a head height behind the nose
# tip, ear in the back half). It only shows above the brows and behind the ears.
NY = float(NOSE_TIP_WORLD[1])                # everything front/back is relative to the nose tip
CORE_Y = NY + 0.155
CORE_TABLE = np.array([
    # z      half-w  front   back
    (0.640, 0.068, 0.085, 0.050),
    (0.720, 0.074, 0.088, 0.054),
    (0.765, 0.100, 0.100, 0.056),
    (0.800, 0.108, 0.100, 0.082),
    (0.840, 0.108, 0.100, 0.104),
    (0.875, 0.102, 0.098, 0.118),
    (0.905, 0.094, 0.094, 0.124),
    (0.925, 0.090, 0.088, 0.122)])
# above DOME_Z0 the skull is a broad, slightly flattened dome (superellipse profile) only
# DOME_H tall: in the Neutral face the skull top is ~0.17 of the brow-to-chin height above the
# brows; the hair, not the skull, gives the height.
DOME_Z0, DOME_H, DOME_P = 0.935, 0.052, 2.1
_dz = np.linspace(0, DOME_H, 9)[1:]
_k = (1 - (_dz / DOME_H) ** DOME_P) ** (1 / DOME_P)
# forehead: from the brow shelf it slopes back ~20-25 deg into the crown (front depth shrinks
# faster than the dome alone would make it); the back stays full into the occipital bulge
_kf = _k * (1 - 0.30 * _dz / DOME_H)
CORE_TABLE = np.vstack([CORE_TABLE, [0.935, 0.088, 0.084, 0.120],
                        np.stack([DOME_Z0 + _dz, np.maximum(0.088 * _k, 0.003),
                                  np.maximum(0.084 * _kf, 0.002), np.maximum(0.120 * _k, 0.002)], 1)])
CORE_P = 2.4
CORE_BEHIND = 0.0015                        # below the brows the core stays behind the guide face
TOP_Z_FRONT = (0.926, 0.946) 
CHEEK_Y = (0.04, 0.115)                     # band in front of the ears where the guide width is read
CORE_FIT_Z = (0.88, 0.97)                   # core follows the guide width below, the table above
               # above this the forehead/crown is the core (front)
TOP_Z_SIDE = (0.880, 0.940) 
SIDE_Y = (0.165, 0.195)                     # behind the cheeks (y - nose tip) the core takes over
                # ... and above this at the temples/back
MOUTH_BOX = (0.690, 0.836)                  # z range of the lower-face low-pass
MOUTH_SIGMA = 0.0035
MOUTH_Z = 0.790                             # mouth line (build frame), ~half way nose -> chin
MOUTH_W = 0.042                             # half width: about the nose width (reference)
MOUTH_DROOP = 0.0060                        # corners turned down
MOUTH_R = 0.0023
JAW_SLICE_Z = 0.768                         # the jowl outline is read here (widest lower face) ...
JAW_Z = 0.772                               # (core width fit lower limit)
CHIN_Z = 0.730                              # ... and extruded down to a rounded jaw underside here
JAW_R = 0.022                               # radius of the rounded jaw edge (curves back under)
JAW_SLOPE = 0.32
NECK_C = (0.082, 0.078, 0.128)              # thick neck: half-width x, half-depth y, centre y - nose tip at the chin
NECK_LEAN = 0.30                            # neck centre moves back this much per unit drop (sloping front)
SIDE_FROM = (0.10, 0.125)                   # beside the head, guide junk is replaced only behind the cheeks
WIDEN = 0.0                                # lower-face widening beyond |x| > WIDEN_X0 (fraction)
WIDEN_X0 = 0.035
WIDEN_Z = (0.885, 0.805)                    # none at the eyes, full at the jowls
# nose: the guide's own nose, reshaped by smooth warps of its field (no primitives):
NOSE_C = (0.022, 0.858)                     # centre of the nose region (y - nose tip, z)
NOSE_REG = (0.050, 0.055, 0.052)            # its radii x, y, z (warp fades out at the edge)
NOSE_WIDEN = (0.0, 0.0)                   # x stretch at the bridge top / at the base (pear)
NOSE_BASE_Z = (0.885, 0.835)                # stretch ramps from the bridge value to the base value
NOSE_LIFT = 0.0                           # the whole nose moves up this much (closer to the eyes)
NOSE_SIGMA = 0.0030                         # low-pass inside the nose region (guide terracing)
NOSE_FULL = 0.0015                          # soft inflation of the tip/bulb
EARS = {  # procedural clay ears: attach (x, y - nose tip, z), turned forward (deg), size scale
    -1: dict(a=(0.097, 0.128, 0.850), turn=50.0, s=1.14),
    1: dict(a=(0.097, 0.132, 0.846), turn=46.0, s=1.17)}
GUIDE_EARS = True                           # True: the guide's own ears (owner direction, round 4)
EAR_SHIFT = (0.003, 0.010, -0.040)          # guide ears down and slightly back
EAR_YAW = 0.0
EAR_X = 0.13                                # only the guide's ears reach beyond this |x|
EAR_MARGIN = 0.012
EAR_THICK = 0.0030                          # thin guide ear sheets thickened by this
EAR_SOFT = 0.0012                           # light low-pass on the ears (rim noise)
EAR_RU, EAR_RV, EAR_U0 = 0.054, 0.060, 0.046
EAR_H, EAR_RE = 0.0098, 0.0090             # half thickness, rim roundness: a soft thick disc
SOFT_SIGMA = 0.0010                          # global low-pass (terracing only)
SIDE_SIGMA = 0.0055                          # low-pass on the temple/cheek sides behind the face
                       # stump reaches the round-9 neck size here
NECK_BOTTOM = 0.655                          # stump end, inside the sweater
EYE_XZ = {"R": (-0.051, 0.906), "L": (0.052, 0.908)}
EYE_R = 0.037                               # big bulging eyeballs (Gate A: ~1.5x the visible eye)
EYE_BULGE = 0.002                           # ball pushed this far in front of the guide surface
LID_T = 0.006                              # lid thickness at the aperture edge
EYE_OUT = 0.12                              # eyes look slightly outward (rad)
LID_UP = 9.0                                # upper lid edge elevation at the centre (deg)
LID_DROOP = 0.15                            # extra droop per degree toward the outer corner
LID_LO = -42.0                              # lower lid edge elevation at the centre (deg)
LID_AZ = 62.0                               # corner azimuth (deg)
LID_CUT = 0.01                              # the aperture cut reaches this far beyond the lid skin
GAZE = (0.3, -1.0, 0.12)
EYE_FILL = True                             # fill the (hollow) guide lid blob around the ball
GUIDE_LIDS = True                           # True: no added lid shell/bags/creases (guide's own lids)
HAIR_R = 0.0036                             # strand radius (round 2: 0.0029; round 3 balls removed)
HAIR_HALF_W = 0.175                         # front fan stays within about the outer ear edges
BACK_SWEEP = 0.35                           # hair leans back (reference side view)
LID_ROLL = (0.0042, 0.0028)                 # rounded upper / lower lid margins (tube radius)


# Everything above is tuned in the "build" frame; the outputs are finally scaled by GROW about
# GROW_PIVOT (the jaw at the collar line), because the calibrated front/three-quarter reference
# views show the whole head (face width, ears) ~10 % larger than the build size.
GROW = 1.10
GROW_PIVOT = np.array((0.0, -0.12, 0.745))


def grow(p):
    return GROW_PIVOT + GROW * (np.asarray(p, float) - GROW_PIVOT)


# ------------------------------------------------------------------ io
def write_ply(path, verts, faces):
    nv, nf = len(verts), len(faces)
    head = (f"ply\nformat binary_little_endian 1.0\nelement vertex {nv}\nproperty float x\n"
            f"property float y\nproperty float z\nelement face {nf}\n"
            "property list uchar int vertex_indices\nend_header\n")
    fa = np.empty(nf, dtype=[("n", "u1"), ("i", "<i4", 3)])
    fa["n"] = 3
    fa["i"] = faces
    with open(path, "wb") as fh:
        fh.write(head.encode("ascii"))
        fh.write(np.ascontiguousarray(verts, dtype="<f4").tobytes())
        fh.write(fa.tobytes())


# ------------------------------------------------------------------ sdf helpers
def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ 1. orientation
def symmetry_fit(w):
    """Yaw (about Z), roll (about Y) and x offset that make the face mirror-symmetric."""
    from scipy.optimize import minimize
    rng = np.random.default_rng(0)
    sub = w[rng.choice(len(w), min(30000, len(w)), replace=False)]
    face = sub[sub[:, 1] < np.percentile(sub[:, 1], 50)]

    def cost(p):
        Rm = Rotation.from_euler("zy", p[:2], degrees=True).as_matrix()
        q = face @ Rm.T
        q[:, 0] -= p[2]
        m = q.copy()
        m[:, 0] *= -1
        d, _ = cKDTree(q).query(m)
        return np.mean(np.minimum(d, 0.1))
    best = min((minimize(cost, [a, b, 0.0], method="Nelder-Mead", options=dict(xatol=0.05, fatol=1e-6))
                for a in (-6, 0, 6) for b in (-6, 0, 6)), key=lambda r: r.fun)
    return best.x


def orient(v):
    w = np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1).astype(np.float64)   # Y-up/+Z front -> Z-up/-Y front
    yaw, roll, x0 = symmetry_fit(w)
    Rm = Rotation.from_euler("zy", [yaw, roll], degrees=True).as_matrix()
    w = w @ Rm.T
    w[:, 0] -= x0
    w = w @ Rotation.from_euler("x", PITCH_DEG, degrees=True).as_matrix().T
    strip = np.abs(w[:, 0]) < 0.08                 # nose tip = most forward point near the midline
    tip = w[strip][np.argmin(w[strip, 1])]
    w = (w - tip) * SCALE
    w[:, 1] += SHEAR * w[:, 2]
    w = w + NOSE_TIP_WORLD
    print(f"orient: yaw {yaw:.2f} roll {roll:.2f} x0 {x0:.4f} pitch {PITCH_DEG}", flush=True)
    return w


# ------------------------------------------------------------------ 2. SDF of the guide
class Grid:
    def __init__(self, lo, hi, h):
        self.h = h
        self.lo = np.asarray(lo, float)
        self.n = np.ceil((np.asarray(hi) - self.lo) / h).astype(int) + 1
        self.axes = [(self.lo[i] + h * np.arange(self.n[i])).astype(np.float32) for i in range(3)]

    def xyz(self):
        return np.meshgrid(*self.axes, indexing="ij", sparse=True)

    def sample(self, F, p, order=1):
        idx = (np.atleast_2d(p) - self.lo) / self.h
        return ndimage.map_coordinates(F, idx.T, order=order, mode="nearest")


def surface_samples(v, f, spacing):
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    n = np.cross(b - a, c - a)
    area = 0.5 * np.linalg.norm(n, axis=1)
    n = n / (2 * area[:, None] + 1e-20)
    k = np.clip(np.ceil(area / spacing ** 2 * 2), 1, 64).astype(int)
    tri = np.repeat(np.arange(len(f)), k)
    rng = np.random.default_rng(7)
    r1, r2 = rng.random(len(tri)), rng.random(len(tri))
    s = np.sqrt(r1)
    u, w_ = 1 - s, s * (1 - r2)
    p = u[:, None] * a[tri] + w_[:, None] * b[tri] + (1 - u - w_)[:, None] * c[tri]
    vn = np.zeros_like(v)
    for j in range(3):
        np.add.at(vn, f[:, j], n * area[:, None])
    vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-20
    return np.concatenate([p, v]), np.concatenate([n[tri], vn])


def guide_sdf(G, v, f):
    pts, nrm = surface_samples(v, f, G.h * 0.45)
    print(f"sdf: {len(pts)} surface samples, grid {tuple(int(x) for x in G.n)}", flush=True)
    idx = np.round((pts - G.lo) / G.h).astype(int)
    shell = np.zeros(G.n, bool)
    ok = np.all((idx >= 0) & (idx < G.n), 1)
    shell[tuple(idx[ok].T)] = True
    shell = ndimage.binary_dilation(shell, iterations=1)
    inside = ndimage.binary_fill_holes(shell)
    F = ndimage.distance_transform_edt(~inside).astype(np.float32)
    F -= ndimage.distance_transform_edt(inside).astype(np.float32)
    F *= G.h
    bi = np.nonzero(np.abs(F) < 5 * G.h)
    q = np.stack([G.axes[i][bi[i]] for i in range(3)], 1).astype(np.float64)
    d, j = cKDTree(pts).query(q, k=1, workers=-1)
    sgn = np.sign(np.einsum("ij,ij->i", q - pts[j], nrm[j]))
    sgn[sgn == 0] = 1
    F[bi] = (d * sgn).astype(np.float32)
    return F


def front_surface_y(G, F):
    """y of the first surface hit looking along +Y, per (x, z) column (+inf where none)."""
    ins = F < 0
    has = ins.any(1)
    yf = G.axes[1][np.argmax(ins, 1)]
    return np.where(has, yf, np.inf).astype(np.float32)      # shape (nx, nz)


# ------------------------------------------------------------------ 3. clay edits
def guide_halfwidth(G, F):
    """Half-width of the guide's cheeks/temples per height, measured in front of the ears
    (y - nose tip in CHEEK_Y), smoothed; NaN where the guide has nothing there."""
    j0, j1 = (int(round((NY + c - G.lo[1]) / G.h)) for c in CHEEK_Y)
    band = (F[:, j0:j1, :] < 0).any(1)                          # (nx, nz)
    x = np.abs(G.axes[0])[:, None]
    hw = np.where(band, x, 0).max(0)
    hw = np.where((hw > 0.03) & (hw < 0.135), hw, np.nan)       # beyond: ear stalks / flaps
    ok = np.isfinite(hw)
    hw = np.interp(np.arange(len(hw)), np.nonzero(ok)[0], hw[ok])
    return ndimage.gaussian_filter1d(hw, 10.0)


def core_field(G, hw=None):
    """Cranium core. Below CORE_FIT_Z its half-width follows the guide's own cheek/temple
    width (so the core and the guide sides meet flush, no rim); above it the designed table
    narrows the skull toward the crown (the guide there is all crust)."""
    from scipy.interpolate import PchipInterpolator
    X, Y, Z = G.xyz()
    z = G.axes[2]
    t = CORE_TABLE
    rx, rf, rb = (PchipInterpolator(t[:, 0], t[:, i])(np.clip(z, t[0, 0], t[-1, 0])) for i in (1, 2, 3))
    if hw is not None:
        a = smoothstep(CORE_FIT_Z[1], CORE_FIT_Z[0], z) * smoothstep(JAW_Z - 0.03, JAW_Z, z)
        rx = rx + a * (hw - 0.001 - rx)
    rx, rf, rb = (np.maximum(r, 1e-4).astype(np.float32)[None, None, :] for r in (rx, rf, rb))
    dy = Y - CORE_Y
    ry = np.where(dy < 0, rf, rb)
    q = ((np.abs(X) / rx) ** CORE_P + (np.abs(dy) / ry) ** CORE_P) ** (1 / CORE_P)
    d = (q - 1) * np.minimum(rx, ry)
    return np.maximum(d, (Z - t[-1, 0])).astype(np.float32)


def add_core(G, F, yfront):
    """Fill the hollow guide mask with the cranium core (kept behind the face below the
    brows), and replace the crusty hair/brow shell above the brows by the core itself."""
    X, Y, Z = G.xyz()
    core = core_field(G, guide_halfwidth(G, F))
    behind = (yfront[:, None, :] + CORE_BEHIND) - Y          # > 0 in front of the guide face
    hidden = np.maximum(core, np.where(np.isfinite(behind), behind, -1.0))
    F = smin(F, hidden, 0.004)
    front = smoothstep(NY + 0.10, NY + 0.075, Y)               # 1 on the face, 0 at temples/back
    w = front * smoothstep(*TOP_Z_FRONT, Z) + (1 - front) * smoothstep(*TOP_Z_SIDE, Z)
    w = np.maximum(w, smoothstep(NY + SIDE_Y[0], NY + SIDE_Y[1], Y) * smoothstep(NECK_BOTTOM, NECK_BOTTOM + 0.03, Z))
    # beside the head (beyond the cheek/temple width) everything except the ears themselves is
    # guide junk (mask rim, flaps from the ragged cut): the core replaces it there
    side = smoothstep(0.112, 0.128, np.abs(X)) * smoothstep(NY + SIDE_FROM[0], NY + SIDE_FROM[1], Y)
    w = np.maximum(w, side)
    if GUIDE_EARS:
        w = w * (1 - ear_weight(G, F))
    w = w.astype(np.float32)
    return F + w * (core - F)


def widen_lower_face(G, F):
    """The guide's lower face is too narrow for the reference (face width at the cheeks about
    equal to the brow-to-chin height): stretch everything beyond |x| > WIDEN_X0 outward, fully
    at the jowls and not at all at the eyes, so the lower face becomes a broad, slightly
    bottom-heavy slab. The middle (nose, mouth) is untouched."""
    X, Y, Z = G.xyz()
    a = (WIDEN * smoothstep(WIDEN_Z[0], WIDEN_Z[1], G.axes[2])).astype(np.float32)
    out = F.copy()
    for k in np.nonzero(a > 1e-4)[0]:
        ax = np.abs(G.axes[0])
        src = np.where(ax > WIDEN_X0, WIDEN_X0 + (ax - WIDEN_X0) / (1 + a[k]), ax) * np.sign(G.axes[0])
        fi = (src - G.lo[0]) / G.h
        i0 = np.clip(np.floor(fi).astype(int), 0, G.n[0] - 2)
        t = (fi - i0)[:, None]
        out[:, :, k] = F[i0, :, k] * (1 - t) + F[i0 + 1, :, k] * t
    return out


def shift_ears(G, F):
    """The guide's ears came out ~one eye too high (the guide was made from a tilted-up view):
    move each ear down/back (and optionally turn it about its root), blended in where the
    stalk meets the head."""
    X, Y, Z = G.xyz()
    out = F.copy()
    for s in (-1.0, 1.0):
        piv = np.array((s * 0.10, NY + 0.17, 0.885))
        th = np.radians(s * EAR_YAW)
        c, sn = np.cos(th), np.sin(th)
        w = (smoothstep(0.098, 0.116, s * X) * smoothstep(0.76, 0.79, Z) * (1 - smoothstep(1.0, 1.03, Z))
             * smoothstep(NY + 0.07, NY + 0.09, Y)).astype(np.float32)
        idx = np.nonzero(w > 0)
        px = G.axes[0][idx[0]] - piv[0] - s * EAR_SHIFT[0]
        py = G.axes[1][idx[1]] - piv[1] - EAR_SHIFT[1]
        pz = G.axes[2][idx[2]] - EAR_SHIFT[2]
        qx, qy = c * px + sn * py + piv[0], -sn * px + c * py + piv[1]       # inverse rotation
        src = np.stack([(qx - G.lo[0]) / G.h, (qy - G.lo[1]) / G.h, (pz - G.lo[2]) / G.h])
        val = ndimage.map_coordinates(F, src, order=1, mode="nearest")
        ww = w[idx]
        out[idx] = F[idx] + ww * (val - F[idx])
    return out


def ear_boxes(G, F):
    """Per side: centre and half-extents (y, z) of the ear, read from the guide where it
    reaches beyond EAR_X (only the ear does)."""
    out = {}
    for sgn in (-1, 1):
        i0, i1 = ((np.searchsorted(G.axes[0], EAR_X), len(G.axes[0])) if sgn > 0
                  else (0, np.searchsorted(G.axes[0], -EAR_X)))
        m = F[i0:i1] < 0
        ys = G.axes[1][np.nonzero(m.any((0, 2)))[0]]
        zs = G.axes[2][np.nonzero(m.any((0, 1)))[0]]
        out[sgn] = ((ys.min() + ys.max()) / 2, (zs.min() + zs.max()) / 2,
                    (ys.max() - ys.min()) / 2 + EAR_MARGIN, (zs.max() - zs.min()) / 2 + EAR_MARGIN)
    return out


def ear_weight(G, F, inner=0.082):
    """1 inside each guide ear's (y, z) ellipse for |x| beyond `inner` (the ear and its stalk)."""
    X, Y, Z = G.xyz()
    w = 0
    for sgn, (cy, cz, ry, rz) in ear_boxes(G, F).items():
        e = np.sqrt(((Y - cy) / ry) ** 2 + ((Z - cz) / rz) ** 2)
        w = w + (1 - smoothstep(0.85, 1.0, e)) * smoothstep(inner, inner + 0.008, sgn * X)
    return np.clip(w, 0, 1)


def thicken_ears(G, F):
    """The guide's ears are thin sheets (2-3 mm); clay ears need a thick soft rim: offset the
    ear region outward by EAR_THICK, then a light low-pass on the ears only (rim noise)."""
    w = ear_weight(G, F, inner=0.108).astype(np.float32)
    F = F - w * EAR_THICK
    Fs = ndimage.gaussian_filter(F, EAR_SOFT / G.h)
    return F + w * (Fs - F)


def ears(G, F):
    """Clay ears as soft, thick, slightly D-shaped discs (the guide's ears were paper-thin
    side-facing cups): a puffy rounded edge that blends into a shallow bowl, one soft inner
    fold near the root, turned 45-50 deg forward from the side plane so the bowl shows in the
    front view, spanning about eye level to mouth level. Slight left/right difference."""
    for sgn, e in EARS.items():
        sc = e["s"]
        A = np.array((sgn * e["a"][0], NY + e["a"][1], e["a"][2]))
        th = np.radians(e["turn"])
        n = np.array((sgn * np.cos(th), -np.sin(th), 0.0))          # bowl faces out and forward
        t = np.array((sgn * np.sin(th), np.cos(th), 0.0))           # disc runs out and back
        lo = np.floor((np.minimum(A, A + t * 0.14) - 0.03 - G.lo) / G.h).astype(int).clip(0)
        hi = np.ceil((np.maximum(A, A + t * 0.14) + 0.03 - G.lo) / G.h).astype(int)
        lo[2] = int((A[2] - 0.09 - G.lo[2]) / G.h)
        hi[2] = int((A[2] + 0.09 - G.lo[2]) / G.h)
        sl = tuple(slice(lo[i], hi[i]) for i in range(3))
        px = G.axes[0][sl[0]][:, None, None] - A[0]
        py = G.axes[1][sl[1]][None, :, None] - A[1]
        pz = G.axes[2][sl[2]][None, None, :] - A[2]
        u = px * t[0] + py * t[1]
        w = px * n[0] + py * n[1]
        v = pz
        Ru, Rv, u0 = EAR_RU * sc, EAR_RV * sc, EAR_U0 * sc
        Rvv = np.where(v > 0, Rv, Rv * 0.92)                       # lobe a little smaller: D shape
        Ruu = Ru * (1 - 0.12 * smoothstep(0, -Rv, v))
        e2 = (np.sqrt(((u - u0) / Ruu) ** 2 + (v / Rvv) ** 2) - 1) * np.minimum(Ruu, Rvv)
        # puffy disc: thicker toward the rim, a little thinner in the middle (soft, not a ring)
        hh = EAR_H * (1.0 + 0.15 * smoothstep(-0.03, 0.0, e2))
        q0 = e2 + EAR_RE
        q1 = np.abs(w) - hh + EAR_RE
        disc = (np.sqrt(np.maximum(q0, 0) ** 2 + np.maximum(q1, 0) ** 2)
                + np.minimum(np.maximum(q0, q1), 0) - EAR_RE)
        # shallow bowl in the front face, blended softly into the rim
        bu, bv, bw = (u - (u0 + 0.004 * sc)) / (Ru * 0.70), (v - 0.003) / (Rv * 0.72), (w - (EAR_H + 0.0016)) / 0.0120
        bowl = (np.sqrt(bu ** 2 + bv ** 2 + bw ** 2) - 1) * 0.0120
        ear = smax(disc, -bowl, 0.007)
        # one soft inner fold (antihelix/concha ridge) near the root
        fu, fv, fw = (u - (0.020 * sc)) / 0.012, (v + 0.004) / 0.028, (w - (EAR_H - 0.0050)) / 0.0058
        fold = (np.sqrt(fu ** 2 + fv ** 2 + fw ** 2) - 1) * 0.0058
        ear = smin(ear, fold, 0.005)
        F[sl] = smin(F[sl], ear.astype(np.float32), 0.008)
    return F


def neck(G, F):
    """Jaw and neck. The whole head cross-section at mouth height is extruded down to a
    rounded jaw underside (bottom at CHIN_Z, rising toward the back). A thick neck (about half
    a head height deep) whose front leans back as it drops joins it with a wide fillet, so
    chin, jaw underside and neck front read as one sloping curve, not a tube."""
    X, Y, Z = G.xyz()
    k = int(round((JAW_SLICE_Z - G.lo[2]) / G.h))
    s2 = F[:, :, k][:, :, None]          # unfiltered: a filtered slice sits ~2.5 mm proud of the face
    q0 = s2 + JAW_R
    # the jaw underside rises toward the back (chin lowest, jaw line sloping up past the ear)
    q1 = (CHIN_Z + JAW_SLOPE * np.maximum(Y - (NY + 0.075), 0) + JAW_R) - Z
    slab = (np.sqrt(np.maximum(q0, 0) ** 2 + np.maximum(q1, 0) ** 2)
            + np.minimum(np.maximum(q0, q1), 0) - JAW_R)
    rx, ry, cy = NECK_C
    cyz = NY + cy + NECK_LEAN * np.maximum(CHIN_Z - Z, 0)
    ell = (np.sqrt((X / rx) ** 2 + ((Y - cyz) / ry) ** 2) - 1) * min(rx, ry)
    low = smin(slab, ell, 0.035)
    w = smoothstep(JAW_SLICE_Z + 0.004, JAW_SLICE_Z - 0.022, Z).astype(np.float32)
    F = F + w * (low.astype(np.float32) - F)
    return smax(F, (NECK_BOTTOM - Z).astype(np.float32), 0.004)


def nose(G, F):
    """The guide's own nose, reshaped by smooth warps of its field into the reference pear
    (turnaround / close-up): stretched sideways more at the base than at the bridge (broad,
    flat-ish base and wings, narrowing up into a broad bridge), lifted a little toward the
    eyes, low-passed (guide terracing) and softly inflated at the tip. The warp fades out at
    the edge of the nose region, so it blends into the face with no seam."""
    X, Y, Z = G.xyz()
    cy, cz = NY + NOSE_C[0], NOSE_C[1]
    lo = np.floor((np.array((-0.075, cy - 0.075, cz - 0.07)) - G.lo) / G.h).astype(int).clip(0)
    hi = np.ceil((np.array((0.075, cy + 0.075, cz + 0.08)) - G.lo) / G.h).astype(int)
    sl = tuple(slice(lo[i], hi[i]) for i in range(3))
    px, py, pz = X[sl[0], :, :], Y[:, sl[1], :], Z[:, :, sl[2]]
    # the guide nose is a hollow shell: fill it (per horizontal slice) so warping and
    # smoothing cannot perforate it
    blk = F[sl].copy()
    occ = blk < 0
    for k in range(blk.shape[2]):
        filled = ndimage.binary_fill_holes(occ[:, :, k])
        hol = filled & ~occ[:, :, k]
        blk[:, :, k][hol] = -G.h
    F = F.copy()
    F[sl] = blk
    rx, ry, rz = NOSE_REG
    r = np.sqrt((px / rx) ** 2 + ((py - cy) / ry) ** 2 + ((pz - cz) / rz) ** 2)
    w = (1 - smoothstep(0.55, 1.0, r)).astype(np.float32)
    # x stretch: bridge value at the top, base value at the bottom (pear)
    a = NOSE_WIDEN[0] + (NOSE_WIDEN[1] - NOSE_WIDEN[0]) * smoothstep(NOSE_BASE_Z[0], NOSE_BASE_Z[1], pz)
    sx = 1 + w * a
    src = np.stack(np.broadcast_arrays(px / sx, py + 0 * pz, pz - w * NOSE_LIFT), 0)
    idx = (src - G.lo[:, None, None, None]) / G.h
    sub = ndimage.map_coordinates(F, idx.reshape(3, -1), order=1, mode="nearest").reshape(w.shape).astype(np.float32)
    # low-pass and a soft inflation, strongest on the bulb
    Fs = ndimage.gaussian_filter(sub, NOSE_SIGMA / G.h)
    wb = (1 - smoothstep(0.45, 0.95, r)).astype(np.float32)
    sub = sub + wb * (Fs - sub) - wb * NOSE_FULL
    F[sl] = sub
    return F


def forehead(G, F):
    """Gate A: the guide's forehead wrinkles read as a scowl; smooth the forehead and
    glabella (the brows and lids are added on top afterwards)."""
    X, Y, Z = G.xyz()
    w = ((1 - smoothstep(0.06, 0.085, np.abs(X))) * smoothstep(0.905, 0.925, Z)
         + (1 - smoothstep(0.012, 0.024, np.abs(X))) * smoothstep(0.872, 0.888, Z) * (1 - smoothstep(0.905, 0.925, Z))
         * (1 - smoothstep(0.975, 0.99, Z)) * (1 - smoothstep(NY + 0.10, NY + 0.12, Y)))
    Fs = ndimage.gaussian_filter(F, 0.005 / G.h)
    return F + w.astype(np.float32) * (Fs - F)


def soften(G, F):
    """Light clean-up only: a sub-millimetre low-pass everywhere (the guide's marching-cubes
    terracing), and a stronger one on the sides of the head behind the cheeks, where the
    guide's mask rim meets the core (patchy seam). Face features and ears are untouched by
    the stronger pass."""
    X, Y, Z = G.xyz()
    F = ndimage.gaussian_filter(F, SOFT_SIGMA / G.h)
    w = (smoothstep(0.060, 0.080, np.abs(X)) * smoothstep(NY + 0.05, NY + 0.08, Y)
         * (1 - smoothstep(0.100, 0.112, np.abs(X)) * smoothstep(NY + 0.11, NY + 0.125, Y) * (1 - smoothstep(0.95, 0.975, Z))))
    Fs = ndimage.gaussian_filter(F, SIDE_SIGMA / G.h)
    return F + w.astype(np.float32) * (Fs - F)


def mouth(G, F):
    """Lower face: the guide's soft wide pout and its cut-edge pits are low-passed into one
    flat plane (the reference has no muzzle), then a crisp, short, down-turned mouth line is
    carved along the guide's own lip crease."""
    X, Y, Z = G.xyz()
    w = ((1 - smoothstep(0.065, 0.09, np.abs(X))) * smoothstep(MOUTH_BOX[0], MOUTH_BOX[0] + 0.012, Z)
         * (1 - smoothstep(MOUTH_BOX[1] - 0.022, MOUTH_BOX[1], Z)) * (1 - smoothstep(NY + 0.07, NY + 0.09, Y)))
    w = w * (1 - (1 - smoothstep(0.032, 0.048, np.abs(X))) * smoothstep(0.819, 0.827, Z))      # leave the nose alone
    Fs = ndimage.gaussian_filter(F, MOUTH_SIGMA / G.h)
    F = F + w.astype(np.float32) * (Fs - F)
    # mouth line: corners down, centre slightly up; on the surface, pushed in a little
    xs = np.linspace(-MOUTH_W, MOUTH_W, 41)
    zs = MOUTH_Z - MOUTH_DROOP * (xs / MOUTH_W) ** 2 + 0.0008 * (xs / MOUTH_W)   # a touch of asymmetry
    pts = np.array([project_front(G, F, x, z, 0.0016) for x, z in zip(xs, zs)])
    lo = np.floor((pts.min(0) - 0.01 - G.lo) / G.h).astype(int)
    hi = np.ceil((pts.max(0) + 0.01 - G.lo) / G.h).astype(int)
    sl = tuple(slice(lo[i], hi[i]) for i in range(3))
    q = np.stack(np.meshgrid(*[G.axes[i][sl[i]] for i in range(3)], indexing="ij"), -1).reshape(-1, 3)
    d, j = cKDTree(pts).query(q)
    taper = MOUTH_R * (0.6 + 0.4 * np.cos(np.linspace(-1.2, 1.2, len(pts))) ** 0.5)
    groove = (d - taper[j]).reshape(F[sl].shape).astype(np.float32)
    # the groove is cut into the guide's own lip crease (no added lip pad: the guide's lower
    # lip is kept as it is)
    F[sl] = smax(F[sl], -groove, 0.0010)
    return F


def eye_frame(side):
    s = -1.0 if side == "R" else 1.0
    fwd = np.array((s * np.sin(EYE_OUT), -np.cos(EYE_OUT), 0.0))
    up = np.array((0.0, 0.0, 1.0))
    out = np.array((s * np.cos(EYE_OUT), np.sin(EYE_OUT), 0.0))     # toward the outer corner
    return fwd, up, out


def eye_centres(G, F):
    eyes = {}
    for side, (x, z) in EYE_XZ.items():
        ys = G.axes[1]
        col = G.sample(F, np.stack([np.full_like(ys, x), ys, np.full_like(ys, z)], 1))
        y0 = ys[np.argmax(col < 0)]
        fwd, _, _ = eye_frame(side)
        eyes[side] = np.array((x, y0, z)) - fwd * (EYE_R + LID_T - EYE_BULGE)
    return eyes


def eyes_edit(G, F, eyes):
    X, Y, Z = G.xyz()
    for side, c in eyes.items():
        fwd, up, out = eye_frame(side)
        # work in a local box around the eye only
        lo = np.floor((c - 0.06 - G.lo) / G.h).astype(int).clip(0)
        hi = np.ceil((c + 0.06 - G.lo) / G.h).astype(int)
        sl = tuple(slice(lo[i], hi[i]) for i in range(3))
        px, py, pz = X[sl[0], :, :] - c[0], Y[:, sl[1], :] - c[1], Z[:, :, sl[2]] - c[2]
        rho = np.sqrt(px ** 2 + py ** 2 + pz ** 2) + 1e-9
        pf = px * fwd[0] + py * fwd[1] + pz * fwd[2]
        pu = px * up[0] + py * up[1] + pz * up[2]
        po = px * out[0] + py * out[1] + pz * out[2]
        el = np.degrees(np.arcsin(np.clip(pu / rho, -1, 1)))
        az = np.degrees(np.arctan2(po, pf))                    # + toward the outer corner
        sub = F[sl]
        # lid shell around the ball, then a bag roll under the lower lid
        shell = rho - (EYE_R + LID_T)
        if not GUIDE_LIDS:
            sub = smin(sub, shell.astype(np.float32), 0.004)
        else:   # fill the guide's (hollow) lid blob around the ball so the cut never opens a hole
            if EYE_FILL == "sdf":    # true distance: a smooth lid skin over the ball (candD)
                sub = smin(sub, (rho - (EYE_R + 0.0025)).astype(np.float32), 0.003)
            elif EYE_FILL:
                sub = np.where(rho < EYE_R + 0.002, np.minimum(sub, -0.001), sub).astype(np.float32)
        el_up = LID_UP - 0.004 * az ** 2 - LID_DROOP * np.maximum(az, 0)
        el_lo = LID_LO + 0.010 * az ** 2
        bag_el = el_lo - 11.0
        bag = np.sqrt((rho - (EYE_R + LID_T + 0.0008)) ** 2 + (np.radians(el - bag_el) * rho) ** 2) - 0.0062
        bag = np.maximum(bag, (np.abs(az) - 55) * np.radians(1) * rho)
        bag = np.where(pf > 0, bag, 1.0)
        if not GUIDE_LIDS:
            sub = smin(sub, bag.astype(np.float32), 0.004)
        bag2 = np.sqrt((rho - (EYE_R + LID_T - 0.002)) ** 2 + (np.radians(el - (bag_el - 13)) * rho) ** 2) - 0.0050
        bag2 = np.maximum(bag2, (np.abs(az) - 45) * np.radians(1) * rho)
        bag2 = np.where(pf > 0, bag2, 1.0)
        if not GUIDE_LIDS:
            sub = smin(sub, bag2.astype(np.float32), 0.004)
        # almond aperture through the lids down to the eyeball
        ang = np.maximum.reduce([el_lo - el, el - el_up, np.abs(az) - LID_AZ]) * np.radians(1) * rho
        cut = np.maximum.reduce([ang, rho - (EYE_R + LID_T + LID_CUT), EYE_R * 0.6 - rho, -pf])
        sub = smax(sub, -cut.astype(np.float32), 0.0012)
        # rounded lid margins: thick rolls along the aperture edges, touching the eyeball
        for edge, rad in ((lambda a: LID_UP - 0.004 * a ** 2 - LID_DROOP * np.maximum(a, 0), LID_ROLL[0]),
                          (lambda a: LID_LO + 0.010 * a ** 2, LID_ROLL[1])):
            azs = np.linspace(-56, 52, 90)
            els = np.radians(edge(azs))
            azr = np.radians(azs)
            rr = EYE_R + rad * 0.95
            d = (np.cos(els)[:, None] * (np.cos(azr)[:, None] * fwd + np.sin(azr)[:, None] * out)
                 + np.sin(els)[:, None] * up)
            pts = c + rr * d
            taper = rad * (0.55 + 0.45 * np.cos(np.radians(azs) * 1.5) ** 0.5)
            ii = np.nonzero(sub < 0.02)
            q = np.stack([X[sl[0], :, :][ii[0], 0, 0], Y[:, sl[1], :][0, ii[1], 0], Z[:, :, sl[2]][0, 0, ii[2]]], 1)
            dist, j = cKDTree(pts).query(q)
            roll = np.full(sub.shape, 1.0, np.float32)
            roll[ii] = dist - taper[j]
            sub = smin(sub, roll, 0.0026)
        # heavy folded upper lid: a crease cut above the lid roll, and a soft fold of clay
        # above the crease (two creases, the upper one shorter), so the lid is folded clay,
        # not a smooth dome
        ii = np.nonzero(sub < 0.02)
        q = np.stack([X[sl[0], :, :][ii[0], 0, 0], Y[:, sl[1], :][0, ii[1], 0], Z[:, :, sl[2]][0, 0, ii[2]]], 1)
        for d_el, rad_c, rad_f, span_ in (() if GUIDE_LIDS else ((17.0, 0.0012, 0.0030, (-50, 55)), (30.0, 0.0010, 0.0024, (-35, 40)))):
            azs = np.linspace(span_[0], span_[1], 80)
            els = np.radians(LID_UP - 0.004 * azs ** 2 - LID_DROOP * np.maximum(azs, 0) + d_el)
            azr = np.radians(azs)
            d = (np.cos(els)[:, None] * (np.cos(azr)[:, None] * fwd + np.sin(azr)[:, None] * out)
                 + np.sin(els)[:, None] * up)
            taper = 0.5 + 0.5 * np.cos(np.linspace(-1.4, 1.4, len(azs)))
            for rr, rad, mode in ((EYE_R + LID_T + 0.0008, rad_c, "cut"), (EYE_R + LID_T + 0.0005, rad_f, "fold")):
                pts = c + rr * d
                if mode == "fold":
                    pts = c + rr * (d + 0.06 * up)            # fold sits just above the crease
                dist, j = cKDTree(pts).query(q)
                fld = np.full(sub.shape, 1.0, np.float32)
                fld[ii] = dist - rad * taper[j]
                sub = smax(sub, -fld, 0.0008) if mode == "cut" else smin(sub, fld, 0.003)
        F[sl] = sub
    return F


# ------------------------------------------------------------------ 4. tube strands
def tube_mesh(pts, radii, m=10, cap=4):
    """Swept tube with rotation-minimising frames and rounded ends."""
    P = np.asarray(pts, float)
    r = np.asarray(radii, float)
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    n0 = np.cross(T[0], (0.3, 0.5, 0.8))
    n0 /= np.linalg.norm(n0)
    N = [n0]
    for i in range(1, len(P)):
        n = N[-1] - T[i] * N[-1].dot(T[i])
        N.append(n / np.linalg.norm(n))
    N = np.array(N)
    B = np.cross(T, N)
    # rounded caps: extra rings shrinking along the tangent
    rings_c, rings_r = [], []
    for k in range(cap - 1, 0, -1):
        a = k / cap * np.pi / 2
        rings_c.append(P[0] - T[0] * r[0] * np.sin(a))
        rings_r.append((r[0] * np.cos(a), 0))
    for i in range(len(P)):
        rings_c.append(P[i])
        rings_r.append((r[i], i))
    for k in range(1, cap):
        a = k / cap * np.pi / 2
        rings_c.append(P[-1] + T[-1] * r[-1] * np.sin(a))
        rings_r.append((r[-1] * np.cos(a), len(P) - 1))
    th = np.linspace(0, 2 * np.pi, m, endpoint=False)
    V = []
    for c, (rr, i) in zip(rings_c, rings_r):
        V.append(c + rr * (np.cos(th)[:, None] * N[i] + np.sin(th)[:, None] * B[i]))
    V = np.concatenate(V)
    nr = len(rings_c)
    Fc = []
    for i in range(nr - 1):
        for j in range(m):
            a, b = i * m + j, i * m + (j + 1) % m
            c, d = a + m, b + m
            Fc += [(a, c, b), (b, c, d)]
    # close the cap tips (collapsed rings stay, tiny fans close them)
    V = np.concatenate([V, (P[0] - T[0] * r[0])[None], (P[-1] + T[-1] * r[-1])[None]])
    s0, s1 = len(V) - 2, len(V) - 1
    for j in range(m):
        Fc.append((s0, j, (j + 1) % m))
        a, b = (nr - 1) * m + j, (nr - 1) * m + (j + 1) % m
        Fc.append((s1, b, a))
    return V, np.array(Fc)


def bezier(p0, p1, p2, p3, n):
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3


class Strands:
    def __init__(self, seed):
        self.V, self.F, self.nv = [], [], 0
        self.rng = np.random.default_rng(seed)

    def add(self, pts, r0, r1, lump=0.12):
        n = len(pts)
        t = np.linspace(0, 1, n)
        ph = self.rng.random() * 6.28
        r = (r0 + (r1 - r0) * t) * (1 + lump * np.sin(t * self.rng.uniform(9, 16) + ph))
        v, f = tube_mesh(pts, r)
        self.V.append(v)
        self.F.append(f + self.nv)
        self.nv += len(v)

    def mesh(self):
        return np.concatenate(self.V), np.concatenate(self.F)


def project_front(G, F, x, z, inset):
    """Point on the head surface seen from the front at (x, z), pushed `inset` into it."""
    ys = G.axes[1]
    col = G.sample(F, np.stack([np.full_like(ys, x), ys, np.full_like(ys, z)], 1))
    i = int(np.argmax(col < 0))
    if i == 0:
        return None                               # no surface along this line
    y0 = ys[i - 1] + G.h * col[i - 1] / max(col[i - 1] - col[i], 1e-6)
    return np.array((x, y0 + inset, z))


def normal_at(G, F, p):
    e = G.h
    g = np.array([G.sample(F, p + d)[0] - G.sample(F, p - d)[0] for d in np.eye(3) * e])
    return g / (np.linalg.norm(g) + 1e-12)


def brows(G, F, S, eyes):
    """Sad brows as thick clay sausage rolls sitting directly on the upper lids: inner ends
    high near the midline, arching over each eye and sloping down past the outer corner.
    Laid along the lid crease of each eyeball (so they always sit on the lids), as two
    overlapping irregular rolls per side."""
    rng = np.random.default_rng(31)
    for side, c in eyes.items():
        s = -1.0 if side == "R" else 1.0
        R0 = EYE_R + LID_T + 0.003
        # (x offset from the eye centre toward the outside, height above the eye centre)
        cp = [(-0.034, R0 - 0.002), (-0.010, R0 - 0.010), (0.020, R0 - 0.017), (0.037, R0 - 0.031)]
        pts2 = np.array([(c[0] + s * dx, c[2] + dz) for dx, dz in cp])
        for dz, r0, r1, sh in ((0.0, 0.0095, 0.0060, (0.0, 1.0)), (0.0035, 0.0055, 0.0040, (0.08, 0.75))):
            q = pts2.copy()
            q[:, 1] += dz + rng.normal(0, 0.0012, len(q))
            curve = bezier(*q, 30)
            curve = curve[int(sh[0] * 29): int(sh[1] * 29) + 1]
            P = [project_front(G, F, x, z, 0.0) for x, z in curve]
            P = np.array([p for p in P if p is not None])
            nrm = np.array([normal_at(G, F, p) for p in P])
            S.add(P + nrm * (r0 * 0.55), r0, r1, lump=0.09)


def hair(G, F, S):
    """Hand-rolled clay hair (reference front: roughly 40-60 visible strands): thin-to-medium,
    irregular, kinked strands gathered loosely in clumps of 2-4, only slight swellings at the
    tips, rising and splaying in a wide, low fan about as wide as the outer ear edges; a short
    fringe toward the forehead, the temples reached, and the back of the head covered down to
    ear level with strands lying on the scalp and sweeping back."""
    rng = np.random.default_rng(2626)
    C = np.array((0.0, CORE_Y + 0.02, 0.90))
    up = np.array((0.0, 0.0, 1.0))
    back = np.array((0.0, 1.0, 0.0))
    whorl = np.array((0.0, CORE_Y + 0.03, DOME_Z0 + DOME_H))
    stats = {"strands": 0, "rejected": 0}

    def root(phi, theta):
        ph, th = np.radians(phi), np.radians(theta)
        d = np.array((np.sin(th) * np.sin(ph), -np.sin(th) * np.cos(ph), np.cos(th)))
        ts = np.linspace(0.22, 0.0, 440)
        vals = G.sample(F, C + ts[:, None] * d)
        if not (vals < 0).any():
            return None, None
        i = int(np.argmax(vals < 0))
        p = C + ts[i] * d
        return p, normal_at(G, F, p)

    def finish(pts, r, zmin=0.958):
        if ((pts[:, 1] < NY + 0.10) & (pts[:, 2] < zmin)).any() or ((pts[:, 1] < NY + 0.13) & (pts[:, 2] < 0.915)).any():
            stats["rejected"] += 1
            return
        if np.abs(pts[:, 0]).max() > HAIR_HALF_W:                   # front fan within the ears' width
            stats["rejected"] += 1
            return
        # hand-rolled: uneven thickness along the strand, a slight swelling near the tip
        S.add(pts, r, r * 0.85, lump=0.22)
        stats["strands"] += 1

    def kinked(p0, p1, p2, p3, L):
        pts = bezier(p0, p1, p2, p3, max(16, int(L / 0.0028)))
        tt = np.linspace(0, 1, len(pts))[:, None]
        pts += np.cumsum(rng.normal(0, 0.0007, pts.shape), 0) * tt
        for k in range(rng.integers(1, 4)):                           # a few sharp-ish bends
            c = rng.uniform(0.3, 0.85)
            pts += rng.normal(0, 0.005, 3) * np.clip((tt - c) * 6, 0, 1)
        return pts

    def clump(phi, theta, L, el, k, r0=HAIR_R, droop=0.3, sweep=BACK_SWEEP, spread=5.0, zmin=0.958, fwd=False):
        pm, nm = root(phi, theta)
        if pm is None:
            return
        h = pm - whorl
        h[2] = 0
        h = h / np.linalg.norm(h) if np.linalg.norm(h) > 0.012 else np.array((nm[0], nm[1], 0.0))
        h = h / (np.linalg.norm(h) + 1e-9)
        if fwd:
            h = np.array((h[0] * 0.6, -1.0, 0.0))
            h /= np.linalg.norm(h)
        e = np.radians(el)
        dm = h * np.cos(e) + up * np.sin(e) + back * sweep
        dm /= np.linalg.norm(dm)
        meet = pm + nm * 0.008 + dm * 0.3 * L + rng.normal(0, 0.003, 3)
        for j in range(k):
            p, n = root(phi + rng.normal(0, spread), theta + rng.normal(0, spread * 0.6))
            if p is None:
                continue
            Lj = L * rng.uniform(0.7, 1.15)
            d = dm + rng.normal(0, 0.2, 3)
            d /= np.linalg.norm(d)
            pts = kinked(p - n * 0.003, p + n * 0.009 + dm * 0.1 * Lj, meet + d * 0.25 * Lj + rng.normal(0, 0.05 * Lj, 3),
                         p + d * Lj - up * droop * Lj * max(np.cos(e), 0.25) + rng.normal(0, 0.08 * Lj, 3), Lj)
            finish(pts, r0 * rng.uniform(0.8, 1.2), zmin)

    def lying(phi0, th0, phi1, th1, r=HAIR_R, lift_end=0.014):
        n_s = 26
        P = []
        for t in np.linspace(0, 1, n_s):
            p, n = root(phi0 + (phi1 - phi0) * t, th0 + (th1 - th0) * t)
            if p is None:
                return
            P.append(p + n * (r * 0.7 + lift_end * max(0.0, (t - 0.65) / 0.35) ** 2))
        pts = np.array(P) + np.cumsum(rng.normal(0, 0.0005, (n_s, 3)), 0) * np.linspace(0, 1, n_s)[:, None]
        finish(pts, r * rng.uniform(0.85, 1.15), zmin=0.0)

    # crown: clumps rising and splaying outward in a wide, low fan
    for i in range(9):
        clump(rng.uniform(-180, 180), rng.uniform(0, 25), rng.uniform(0.07, 0.10), rng.uniform(20, 50), rng.integers(2, 4))
    for side in (-1, 1):
        for i in range(6):
            clump(side * rng.uniform(30, 140), rng.uniform(18, 48), rng.uniform(0.08, 0.11), rng.uniform(0, 28),
                  rng.integers(2, 4), droop=0.32)
    # fringe toward the forehead, ending above the brows
    for phi in (-32, -12, 8, 28):
        clump(phi + rng.normal(0, 4), rng.uniform(28, 38), rng.uniform(0.035, 0.05), rng.uniform(0, 20), 2,
              droop=0.35, sweep=0.0, zmin=0.963, fwd=True)
    # temples: lying down toward the brows
    for side in (-1, 1):
        for ph, th in ((50, 58), (66, 63)):
            lying(side * (ph - 20), 25, side * ph, th + rng.normal(0, 2))
    # back: lying down to ear level, ends lifting back; plus clumps sweeping back off the crown
    for phi in np.linspace(120, 240, 9):
        ph = phi + rng.normal(0, 5)
        lying(ph * 0.9 + rng.normal(0, 5), rng.uniform(10, 25), ph, rng.uniform(88, 98), lift_end=0.02)
    for i in range(5):
        clump(rng.uniform(135, 225), rng.uniform(25, 60), rng.uniform(0.07, 0.10), rng.uniform(0, 25), rng.integers(2, 4),
              droop=0.2, sweep=0.5)
    print(f"hair: {stats['strands']} strands ({stats['rejected']} rejected)", flush=True)


def measure(G, F):
    """Proportion check printed every build (build frame, before the ears): face width at the
    cheeks vs brow-to-chin height (reference Neutral: about 1.0) and skull top above the brows
    as a fraction of brow-to-chin (reference: about 0.17)."""
    ins = F < 0
    zs = G.axes[2]
    front = G.axes[1] < NY + 0.056                # chin front (the sloping neck front is further back)
    chin = zs[np.nonzero(ins[:, front, :].any((0, 1)))[0].min()]
    top = zs[np.nonzero(ins.any((0, 1)))[0].max()]
    brow = 0.950
    bc = brow - chin
    widths = [2 * np.abs(G.axes[0][np.nonzero(ins[:, :, k].any(1))[0]]).max() for k in
              range(int((0.80 - G.lo[2]) / G.h), int((0.86 - G.lo[2]) / G.h))]
    print(f"proportions: chin z {chin:.3f}, top z {top:.3f}, brow-chin {bc:.3f}, "
          f"cheek width {max(widths):.3f} -> width/brow-chin {max(widths) / bc:.2f}, "
          f"top above brow / brow-chin {(top - brow) / bc:.2f}", flush=True)


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("guide", nargs="?", default=GUIDE)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--voxel", type=float, default=0.001)
    ap.add_argument("--stage", default="full")
    import tempfile
    ap.add_argument("--cache", default=os.environ.get("HEAD_FROM_GUIDE_CACHE", tempfile.gettempdir()),
                    help="folder for the ~200 MB field cache (default: system temp)")
    ap.add_argument("--reuse", action="store_true", help="reuse the cached head field (hair-only edits)")
    a = ap.parse_args()
    t0 = time.time()
    os.makedirs(a.out, exist_ok=True)
    G = Grid(*BOX, a.voxel)
    cache = os.path.join(a.cache, "head_from_guide_field_cache.npz")   # never in the repo
    if a.reuse and os.path.exists(cache):
        z = np.load(cache)
        F, eyes = z["F"], {"R": z["eR"], "L": z["eL"]}
        print("reusing cached head field", flush=True)
    else:
        v, f, _ = _read_ply(a.guide)
        w = orient(v)
        if a.stage == "raw":
            write_ply(os.path.join(a.out, "head.ply"), grow(w), f)
            write_ply(os.path.join(a.out, "hair.ply"), grow(np.array([[0, -0.12, 0.85], [0.001, -0.12, 0.85], [0, -0.12, 0.851]])),
                      np.array([[0, 1, 2]]))
            L = json.load(open(R9_LANDMARKS))
            L["eyes"] = {"R": [0.0, -0.08, 0.86], "L": [0.0, -0.08, 0.86]}     # hidden inside the head
            L["eye_radius"], L["head_scale"] = 0.001, 0.01
            L["source"] = "head_from_guide.py --stage raw: the guide re-posed upright, no other edits"
            json.dump(L, open(os.path.join(a.out, "eyes.json"), "w"), indent=1)
            print("raw guide written", flush=True)
            return
        print("guide world bounds", w.min(0).round(3), w.max(0).round(3), flush=True)
        F = guide_sdf(G, w, f)
        if a.stage != "base":
            if GUIDE_EARS:
                F = shift_ears(G, F)
            F = widen_lower_face(G, F)
    if a.stage != "base" and not (a.reuse and os.path.exists(cache)):
        yfront = front_surface_y(G, F)
        eyes = eye_centres(G, F)
        F = add_core(G, F, yfront)
        F = neck(G, F)
        if GUIDE_EARS:
            F = thicken_ears(G, F)
        F = soften(G, F)
        F = forehead(G, F)
        F = nose(G, F)
        F = mouth(G, F)
        F = eyes_edit(G, F, eyes)
        measure(G, F)
        if not GUIDE_EARS:
            F = ears(G, F)
        print(f"edits done {time.time() - t0:.0f}s", flush=True)
        np.savez(cache, F=F, eR=eyes["R"], eL=eyes["L"])
    verts, faces, _, _ = marching_cubes(F, 0.0, spacing=(G.h,) * 3)
    verts = verts + G.lo
    verts, faces, _, dropped = remove_crumbs(verts, faces)
    verts = taubin(verts, faces, iterations=6)
    # the nose tip shows faint concentric meshing terraces under cavity shading: extra
    # smoothing of the mesh there only (weighted, so the nose shape is kept)
    c = np.array((0.0, NY + NOSE_C[0], NOSE_C[1] + NOSE_LIFT))
    r = np.sqrt((((verts - c) / np.array((0.042, 0.040, 0.036))) ** 2).sum(1))
    wn = (1 - smoothstep(0.8, 1.15, r))[:, None]
    verts = verts + wn * (taubin(verts, faces, iterations=30) - verts)
    write_ply(os.path.join(a.out, "head.ply"), grow(verts), faces)
    print(f"head: {len(verts)} verts ({dropped} crumb faces dropped)", flush=True)
    if a.stage == "base":
        return
    S = Strands(26)
    brows(G, F, S, eyes)
    hair(G, F, S)
    hv, hf = S.mesh()
    write_ply(os.path.join(a.out, "hair.ply"), grow(hv), hf)
    print(f"hair: {len(hv)} verts", flush=True)
    L = json.load(open(R9_LANDMARKS))
    L["eyes"] = {s: [round(float(x), 5) for x in grow(c)] for s, c in eyes.items()}
    L["eye_radius"] = round(EYE_R * GROW, 5)
    L["head_scale"] = round(0.40 * EYE_R * GROW / 0.016, 4)      # pupil radius = 0.4 eye radius
    L["gaze"] = list(GAZE)
    L["source"] = "head_from_guide.py (round 10 candidate C); eyes/eye_radius/gaze replaced, rest = round 9"
    json.dump(L, open(os.path.join(a.out, "eyes.json"), "w"), indent=1)
    print(f"done {time.time() - t0:.0f}s, eyes {L['eyes']}")


if __name__ == "__main__":
    main()
