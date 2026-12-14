"""Arthur's hands (owned by the hands lane; see docs/PRODUCTION_PLAN.md).

v3 resculpt (iteration 2): the hand is modelled like a pressed plasticine puppet hand,
not a box with sticks. Everything is built in a local hand frame at the wrist:

  u  thumb side (front-inward when hanging)
  v  palm normal (palm faces back-inward toward the thigh; -v is the back of the hand)
  w  down the hand, toward the fingertips

* palm: blended ellipsoids (wrist, domed back, palm pad, thenar and hypothenar pads,
  knuckle ridge) smooth-unioned with a wide radius, so there are no flat faces or edges;
* fingers: each one a smooth Catmull-Rom curve through its joints, swept as a chain of
  short round cones with a tapering radius profile, curled toward the palm (relaxed hang);
  they fuse into the palm with a soft web and are separated further out by pressed grooves;
* details: knuckle bumps (MCP and PIP), dorsal joint creases (not full rings), nail plates
  with a pressed rim, a short thick thumb lying forward against the index finger.
"""
import numpy as np

from sdf import *  # noqa: F401,F403  (numpy SDF toolkit)
from arthur_dims import *  # noqa: F401,F403  (shared landmarks)


HAND_SCALE = 0.86     # round 4: reviewer measured the hands ~15% too long, ~12% too wide
HAND_JOINTS = {}     # filled by hand(): finger joint positions for the rig (landmarks.json)


# ----------------------------------------------------------------- local helpers
def _bounded(fn, lo, hi, pad=0.02):
    """Evaluate fn only inside its (padded) AABB; outside return a conservative lower
    bound (>= pad), which is exact enough for smooth unions with k < pad."""
    lo = np.asarray(lo, float) - pad
    hi = np.asarray(hi, float) + pad

    def g(p):
        q = np.maximum(np.maximum(lo - p, p - hi), 0.0)
        out = np.maximum(np.sqrt((q * q).sum(-1)), pad)
        inside = ~(q > 0).any(-1)
        if inside.any():
            out[inside] = fn(p[inside])
        return out
    return g


def _sausage(points, radii, k=0.0, n_per=3):
    """Smoothly curved tapering tube through control points (world space)."""
    P = catmull(points, n_per=n_per)
    s_ctrl = np.linspace(0.0, 1.0, len(points))
    s = np.linspace(0.0, 1.0, len(P))
    R = np.interp(s, s_ctrl, radii)
    segs = [round_cone(P[i], P[i + 1], R[i], R[i + 1]) for i in range(len(P) - 1)]
    f = union(*segs, k=k)
    rmax = max(radii)
    return _bounded(f, P.min(0) - rmax, P.max(0) + rmax), P, R


def _smoothstep(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def hand(side, var):
    """Huge, heavy, soft hand hanging beside the thigh, back of the hand facing out-front."""
    out = -1 if side == "R" else 1
    lft = side == "L"
    W = np.array(WRIST[side], float)
    Wd = norm((-0.17 * out, -0.10, -1.0))                  # down the hand
    V = np.array((-out * 0.42, 0.91, 0.0))                  # palm faces mostly back: the broad back of the hand shows from the front (reference)
    V = norm(V - Wd * (V @ Wd))
    U = norm(np.cross(V, Wd))
    if U[1] > 0:                                           # +u = thumb side = front
        U = -U
    to = frame(W, U, V, Wd)
    M = np.stack([U, V, Wd])

    def tw(q):                                             # local -> world (array)
        return np.asarray(to(q))

    def R_of(a, b, c):                                     # local axes -> world rotation rows
        return np.stack([np.asarray(a) @ M, np.asarray(b) @ M, np.asarray(c) @ M])

    A = 1.0 if not lft else 1.03                           # small L/R size asymmetry

    # ------------------------------------------------------------------ palm mass
    wrist = round_cone(tw((0, 0.0, -0.05)), tw((0, 0.002, 0.02)), 0.05, 0.052)
    # forearm flare: blends the forearm (radius 0.047 at the wrist) up to the palm (no pinch)
    # lead r3: short flare only (the long one ran up past the cuff along the tilted hand
    # axis and made a slab beside the forearm, clipped flat by the grid)
    flare = round_cone(tw((0, 0.0, -0.045)), tw((0, 0.004, 0.035)), 0.048, 0.064)
    wrist_e = ellipsoid(tw((0.0, 0.003, 0.022)), (0.062, 0.048, 0.046), M)
    dome = ellipsoid(tw((0.002, -0.006, 0.105)), np.array((0.110, 0.041, 0.091)) * A, M)
    pad = ellipsoid(tw((-0.004, 0.016, 0.120)), np.array((0.108, 0.034, 0.071)) * A, M)
    th_R = R_of(norm((0.95, 0.0, -0.3)), (0, 1, 0), norm((0.3, 0.0, 0.95)))
    thenar = ellipsoid(tw((0.070, 0.028, 0.058)), (0.048, 0.036, 0.054), th_R)
    heel = ellipsoid(tw((-0.006, 0.030, 0.048)), np.array((0.091, 0.033, 0.046)) * A, M)  # palm heel
    hypo = ellipsoid(tw((-0.079, 0.022, 0.101)), (0.038, 0.030, 0.071), M)

    # ------------------------------------------------------------------ fingers
    # fat, short sausages pressed side by side; curl grows slightly from index to pinky
    #        u0      w0     v0      r       L1     L2     L3    flex (MCP, PIP, DIP)  splay
    # round 5: fingers touch along their first half, free part 15% shorter and 10% thicker,
    # palm lengthened by the same amount (w0 moved forward), ~20 deg more curl
    # round 8: palm and fingers 20% wider (u spacing and radius x1.2); all four fingers share nearly
    # the same total curl so the tips end together (the old pinky over-curled and stuck backward)
    spec = [(0.0858, 0.134, 0.000, 0.0284, 0.0526, 0.0406, 0.0324, (0.24, 0.36, 0.30), 0.004),
            (0.0282, 0.141, -0.002, 0.0298, 0.0564, 0.0436, 0.0346, (0.24, 0.36, 0.30), 0.0),
            (-0.030, 0.137, -0.001, 0.0284, 0.0534, 0.0414, 0.0324, (0.24, 0.36, 0.30), -0.004),
            (-0.0846, 0.124, 0.002, 0.0258, 0.0459, 0.0353, 0.0286, (0.24, 0.36, 0.30), -0.010)]
    # per-hand variation: the left hand curls a little more, fingers differ slightly
    jit = {"R": [(0.0, 0.0), (0.0, 0.0), (0.0, 0.0), (0.0, 0.0)],
           "L": [(0.02, 0.0), (0.02, 0.0), (0.02, 0.0), (0.02, 0.0)]}[side]

    # round 6: the curl direction is tilted in u so the curled fingers point straight back
    # (world -x/+x component of the palm normal cancelled) instead of sideways at the leg
    a_t = float(np.clip(-V[0] / U[0], -0.9, 0.9)) if abs(U[0]) > 0.1 else 0.0
    vhat = np.array((a_t, 1.0, 0.0))
    vhat = vhat / np.linalg.norm(vhat)
    fingers, details, creases, nail_rims = [], [], [], []
    joints = {"fingers": [], "finger_dips": []}
    knuckle_pts = []
    tip_pts, tip_rs = [], []
    for i, (u0, w0, v0, r, L1, L2, L3, flex, spl) in enumerate(spec):
        dc, dsp = jit[i]
        f1, f2, f3 = flex[0] + dc + var * 0.5, flex[1] + dc + var, flex[2] + var * 0.6
        spl = spl + dsp
        d0 = np.array((np.sin(spl), 0.0, np.cos(spl)))

        def dirn(phi, d0=d0):
            return np.cos(phi) * d0 + np.sin(phi) * vhat

        def dors(phi, d0=d0):
            return np.sin(phi) * d0 - np.cos(phi) * vhat

        P0 = np.array((u0, v0, w0))
        Pin = P0 - d0 * 0.045 + vhat * 0.004                 # metacarpal, buried in the palm
        P1 = P0 + dirn(f1) * L1                              # PIP
        P2 = P1 + dirn(f1 + f2) * L2                         # DIP
        tip_r = r * 1.12
        P3 = P2 + dirn(f1 + f2 + f3) * max(L3 - tip_r * 0.05, 0.01)   # tip end (cap adds the rest)
        Pm = 0.5 * (P0 + P1) + vhat * 0.0                    # mid proximal
        ctrl = [Pin, P0, Pm, P1, P2, P3]
        radii = [r * 1.12, r * 1.06, r * 0.98, r * 1.0, r * 1.10, tip_r]
        fn, _, _ = _sausage([tw(q) for q in ctrl], radii, k=0.0)
        # flat rounded pad instead of a ball tip: cut the cap with a plane, round the edge
        n_t = dirn(f1 + f2 + f3) @ M
        c_t = tw(P3 + dirn(f1 + f2 + f3) * tip_r * 0.55)
        n_d = dors(f1 + f2 + f3 * 0.8) @ M
        c_d = tw(P2 + dors(f1 + f2 + f3 * 0.8) * tip_r * 0.72)
        o_d = tw(P2 + dirn(f1 + f2) * 0.0)

        def pad(p, fn=fn, n_t=n_t, c_t=c_t, n_d=n_d, c_d=c_d, o_d=o_d, ax=dirn(f1 + f2 + f3) @ M):
            d = smax(fn(p), (p - c_t) @ n_t, 0.009)
            wgt = _smoothstep(((p - o_d) @ ax + 0.004) / 0.012)         # only past the DIP
            return smax(d, (p - c_d) @ n_d - (1 - wgt) * 0.1, 0.008)   # flatter nail side
        fn = pad
        fingers.append(fn)
        tip_pts.append(tw(P3 - dirn(f1 + f2 + f3) * tip_r * 0.15))
        tip_rs.append(tip_r * 0.90)
        knuckle_pts.append(P0 + dors(f1 * 0.5) * 0.004)

        # knuckle bumps: MCP (broad, on the back of the hand) and PIP (on the bent joint)
        details.append(sphere(tw(P0 + dors(f1 * 0.5) * r * 0.40), r * 0.55))
        ph = f1 + f2 * 0.5
        details.append(sphere(tw(P1 + dors(ph) * r * 0.40), r * 0.52))

        # dorsal joint creases at PIP (two or three short pressed lines) and DIP (one)
        for off, rr, ang in ((-0.005, 1.01, ph), (0.005, 1.02, ph)):
            c = P1 + dirn(ph) * off
            creases.append((tw(c), dirn(ph) @ M, dors(ph) @ M, r * rr * 1.02, 0.0014))
        pd = f1 + f2 + f3 * 0.5
        creases.append((tw(P2 + dirn(pd) * 0.001), dirn(pd) @ M, dors(pd) @ M, r * 0.95, 0.0012))

        # nail plate on the distal segment, slightly proud, with a pressed rim
        pn = f1 + f2 + f3 * 0.8
        rl = r * 0.76
        nc = P2 + dirn(f1 + f2 + f3) * (L3 * 0.5) + dors(pn) * (rl - 0.0006)
        across = np.cross(dirn(pn), dors(pn))
        nR = R_of(across, dirn(pn), dors(pn))
        nrad = np.array((rl * 0.66, L3 * 0.36, 0.0024))
        details.append(ellipsoid(tw(nc), nrad, nR))
        nail_rims.append((tw(nc), nrad + (0.0011, 0.0011, 0.0016), nR))

        joints["fingers"].append([np.round(tw(q), 5).tolist() for q in (P0, P1, P3)])
        joints["finger_dips"].append(np.round(tw(P2), 5).tolist())

    tip_bar = tube(tip_pts, tip_rs, k=0.008)      # joins the curled tips into one wavy mitten edge
    knuckle_ridge = tube([tw(q) for q in knuckle_pts], [0.025, 0.026, 0.025, 0.023], k=0.01)

    # ------------------------------------------------------------------ thumb
    # short and thick, rooted in the thenar pad, lying forward against the index finger
    tv = 0.004 if lft else 0.0
    T0 = np.array((0.066, 0.016, 0.030))
    T1 = np.array((0.108, -0.002, 0.074))
    T2 = np.array((0.128, -0.020 + tv, 0.128))
    T3 = np.array((0.134, -0.030 + tv, 0.178))
    th_fn, _, _ = _sausage([tw(q) for q in (T0, T1, T2, T3)], [0.039, 0.037, 0.034, 0.030], k=0.0)
    t_dir = norm(T3 - T2)
    t_dors = norm(np.array((0.35, -0.94, 0.0)) - t_dir * (np.array((0.35, -0.94, 0.0)) @ t_dir))
    t_ac = np.cross(t_dir, t_dors)
    tnR = R_of(t_ac, t_dir, t_dors)
    tnc = T2 + t_dir * 0.038 + t_dors * 0.0305
    tnrad = np.array((0.020, 0.018, 0.0042))
    th_axis = T2 + t_dir * 0.038
    th_mask = ellipsoid(tw(th_axis + t_dors * 0.030), (0.019, 0.019, 0.012), tnR)
    th_n = t_dors @ M
    th_c = tw(th_axis + t_dors * 0.0275)
    details.append(sphere(tw(T1 + t_dors * 0.016), 0.026))           # thumb MCP knuckle
    joints["thumb"] = [np.round(tw(q), 5).tolist() for q in (T0, T1, T3)]
    joints["thumb_ip"] = np.round(tw(T2), 5).tolist()
    joints["palm_end"] = np.round(tw((0.0, 0.0, 0.135)), 5).tolist()
    HAND_JOINTS[side] = joints

    # ------------------------------------------------------------------ assemble
    pts_local = np.array([[a, b, c] for a in (-0.14, 0.2) for b in (-0.09, 0.13)
                          for c in (-0.14, 0.33)])
    corners = W + pts_local @ M
    lo, hi = corners.min(0) - 0.02, corners.max(0) + 0.02

    def f(p):
        lw = (p - W) @ Wd                                   # distance down the hand
        palm = smin(wrist(p), wrist_e(p), 0.02)
        palm = smin(palm, flare(p), 0.03)
        palm = smin(palm, dome(p), 0.03)
        palm = smin(palm, pad(p), 0.025)
        palm = smin(palm, thenar(p), 0.02)
        palm = smin(palm, hypo(p), 0.02)
        palm = smin(palm, heel(p), 0.025)
        palm = smin(palm, knuckle_ridge(p), 0.018)

        fd = [g(p) for g in fingers]
        fing = fd[0]
        for g in fd[1:]:
            fing = smin(fing, g, 0.006)                      # pressed together, soft valleys
        fing = smin(fing, tip_bar(p), 0.016)
        d = smin(palm, fing, 0.016)                          # organic web into the palm
        d = smin(d, th_fn(p), 0.014)

        for g in details:
            d = smin(d, g(p), 0.006)

        # thumb nail: one smooth flat oval bed pressed into the thumb (no proud rim)
        m = np.clip(1 - th_mask(p) / 0.012, 0, 1)
        d = smax(d, (p - th_c) @ th_n - (1 - m) * 0.1, 0.008)

        # surface details only matter within a few mm of the surface
        idx = np.nonzero(np.abs(d) < 0.006)[0]
        if len(idx):
            ps, ds = p[idx], d[idx]
            near = np.clip(1 - np.abs(ds) / 0.004, 0, 1)
            add = np.zeros(len(idx))
            for c, ax, dv, rad, depth in creases:
                q = ps - c
                h_ = q @ ax
                radial = q - h_[:, None] * ax
                rl_ = np.sqrt((radial * radial).sum(-1))
                dring = np.sqrt((rl_ - rad) ** 2 + h_ * h_)
                dorsal = np.clip((radial @ dv) / (rl_ + 1e-9) - 0.15, 0, 1)   # back half only
                add += depth * np.clip(1 - dring / 0.0055, 0, 1) ** 2 * dorsal
            for c, rad, R in nail_rims:
                e = ellipsoid(c, rad, R)(ps)
                add += 0.0011 * np.clip(1 - np.abs(e) / 0.0013, 0, 1) ** 2
            d[idx] = ds + add * near
        return d

    # round 4: the whole hand is scaled by HAND_SCALE about the wrist point W
    S = HAND_SCALE
    g = _bounded(f, lo, hi, pad=0.02)
    lo2, hi2 = W + (lo - W) * S, W + (hi - W) * S

    def fs(p):
        return S * g(W + (p - W) / S)

    def _sc(x):
        if isinstance(x, dict):
            return {k_: _sc(v) for k_, v in x.items()}
        if isinstance(x, list) and x and isinstance(x[0], (int, float)):
            return np.round(W + (np.array(x) - W) * S, 5).tolist()
        if isinstance(x, list):
            return [_sc(v) for v in x]
        return x
    HAND_JOINTS[side] = _sc(HAND_JOINTS[side])
    return Local("union", _bounded(fs, lo2, hi2, pad=0.02), lo2, hi2, k=0.02)
