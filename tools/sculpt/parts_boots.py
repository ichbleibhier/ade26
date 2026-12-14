"""Arthur's socks and boots (owned by the boots lane; see docs/PRODUCTION_PLAN.md).

Iteration 2: chunky ankle-high work boots resculpted from a footprint plan. Everything is
built in a boot-local frame (x = across, y = toward the toe, z = up) so the heel, welt, toe
cap, tongue, collar and lace hardware can be reasoned about directly, then moved into the
world with a rigid transform (so distances stay true).
"""
import numpy as np

from sdf import *  # noqa: F401,F403  (numpy SDF toolkit)
from arthur_dims import *  # noqa: F401,F403  (shared landmarks)

SOLE_UP = 0.004      # the upper sits this much higher on the thicker sole
BT = BOOT_TOP - 0.008 - SOLE_UP   # collar drops 0.008 so about twice as much sock shows   # shaft top in upper-local coordinates (boot is a touch shorter)

ANKLE_Y = -0.006          # boot-local y of the ankle / shin axis (shin axis is world y ~ +0.006)


def socks_parts():
    """Plain ribbed tube with a distinct folded-down rolled band (~1/4 of the visible sock), top at z~0.178."""
    parts = []
    for side in ("R", "L"):
        x = FOOT_X[side]
        ax = (0, 0, 1)
        parts.append(round_cone((x, 0.006, 0.168), (x, 0.0, 0.10), 0.0455, 0.0445))    # sock tube into the boot
        parts.append(round_cone((x, 0.006, 0.172), (x, 0.006, 0.142), 0.0475, 0.0475))  # slouched upper tube over the collar
        parts.append(torus((x, 0.006, 0.1705), 0.0505, 0.0078, ax))                     # folded-down roll, proud of the tube
        parts.append(torus((x, 0.006, 0.1625), 0.0498, 0.0035, ax))                     # crease line under the roll
        for zr in (0.151, 0.1555):                                                      # two ribs on the tube below the fold
            parts.append(torus((x, 0.006, zr), 0.0488, 0.0022, ax))
    s = union(*parts, k=0.004)
    return s, [], [], None, ((-0.18, -0.08, 0.06), (0.18, 0.08, 0.26))


# ------------------------------------------------------------ local-frame helpers
def _ell2(cx, cy, rx, ry):
    """2D ellipse distance (x, y of boot-local q)."""
    def f(q):
        x = (q[:, 0] - cx) / rx
        y = (q[:, 1] - cy) / ry
        k0 = np.sqrt(x * x + y * y)
        k1 = np.sqrt((x / rx) ** 2 + (y / ry) ** 2)
        return k0 * (k0 - 1.0) / np.maximum(k1, 1e-9)
    return f


def _plan(seed, wob=0.0026):
    """Irregular footprint: bulbous toe, waist, round heel, hand-pushed outline."""
    toe = _ell2(0.0, 0.114, 0.0595, 0.088)
    mid = _ell2(0.0, 0.03, 0.0615, 0.082)
    heel = _ell2(0.0, -0.046, 0.057, 0.056)
    off = np.array((seed * 7.31, seed * 3.17, seed * 1.9))

    def f(q):
        d = smin(smin(toe(q), mid(q), 0.045), heel(q), 0.03)
        return d + wob * NZ.fbm(q + off, 11.0, 2)
    return f


def _slab(plan, zc, h, r, inset=0.0, lift=None):
    """Footprint extruded between zc-h and zc+h with rounded edges of radius r."""
    def f(q):
        z = q[:, 2] if lift is None else q[:, 2] - lift(q)
        dxy = plan(q) + inset + r
        dz = np.abs(z - zc) - h + r
        a = np.stack([dxy, dz], -1)
        return np.sqrt((np.maximum(a, 0) ** 2).sum(-1)) + np.minimum(a.max(-1), 0) - r
    return f


def _ell3(c, radii):
    return ellipsoid(c, radii)


def _smooth01(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def _boot_local(seed):
    """Boot SDF in boot-local coordinates, plus handy sub-fields for detailing."""
    plan = _plan(seed)

    def lift(q):  # toe spring: sole lifts a few mm toward the toe
        return 0.010 * _smooth01((q[:, 1] - 0.03) / 0.16)

    # ---- sole (~1/7 of the boot height, straight sides): outsole + proud welt + a separate set-back heel block
    pl = lambda q: plan(q) - 0.0005 * NZ.fbm(q + seed * 4.0, 12.0, 1)
    outsole = _slab(pl, 0.0085, 0.0085, 0.003, 0.0015, lift)                         # z 0 .. 0.017 (forepart)
    outsole = intersect(outsole, lambda q: -(q[:, 1] + 0.012), k=0.003)              # forepart only; the heel is a block
    heel_plan = _ell2(0.0, -0.047, 0.0575, 0.056)
    heelblk = _slab(heel_plan, 0.0095, 0.0095, 0.003, 0.0050)                        # z 0 .. 0.019, set back 5 mm
    welt = _slab(pl, 0.0200, 0.0042, 0.003, 0.0, lift)                               # z 0.0158 .. 0.0242, proud edge
    arch = _ell3((0.0, 0.0, -0.012), (0.056, 0.044, 0.0125))
    outsole = subtract(outsole, arch, k=0.004)
    sole = union(outsole, heelblk, welt, k=0.0012)

    # ---- leather upper
    base = _slab(plan, 0.046, 0.028, 0.022, 0.008)                    # vertical walls, rounded top
    toebox = _ell3((0.0, 0.118, 0.040), (0.0575, 0.082, 0.034))                    # low, long, round
    ramp = round_cone((0.0, -0.006, 0.112), (0.0, 0.108, 0.046), 0.050, 0.040)     # long instep ramp
    counter = _ell3((0.0, -0.05, 0.066), (0.053, 0.051, 0.050))
    shaft = round_cone((0.0, ANKLE_Y - 0.0045, 0.05), (0.0, ANKLE_Y, BT), 0.0535, 0.0515)
    tongue = round_cone((0.0, 0.072, 0.100), (0.0, 0.044, 0.150), 0.0145, 0.0135)
    upper = union(base, toebox, ramp, counter, k=0.016)
    upper = union(upper, shaft, k=0.022)
    upper = union(upper, tongue, k=0.010)
    # heel-counter panel: a separate piece of leather with a stepped top edge
    panel = intersect(intersect(_ell3((0.0, -0.05, 0.062), (0.0572, 0.0545, 0.056)),
                                lambda q: q[:, 2] - 0.088, k=0.002),
                      lambda q: q[:, 1] + 0.012, k=0.002)
    upper = union(upper, panel, k=0.0022)
    # toe-cap: a thicker piece of leather stitched over the toe box (real step at the seam)
    cap = intersect(_ell3((0.0, 0.118, 0.047), (0.0605, 0.0855, 0.0455)),
                    lambda q: 0.094 - q[:, 1], k=0.002)
    upper = union(upper, cap, k=0.0025)
    upper = intersect(upper, lambda q: 0.018 - q[:, 2], k=0.004)
    upper = intersect(upper, lambda q: q[:, 2] - (BT + 0.002), k=0.004)
    opening = round_cone((0.0, ANKLE_Y, 0.097), (0.0, ANKLE_Y, 0.26), 0.0425, 0.0425)
    upper = subtract(upper, opening, k=0.004)
    collar = torus((0.0, ANKLE_Y, BT - 0.001), 0.0515, 0.0100, (0, 0.05, 1))
    lump_rng = np.random.default_rng(int(seed * 10))      # padded, lumpy collar
    lumps = []
    for a in np.linspace(0, 2 * np.pi, 11, endpoint=False):
        a += lump_rng.uniform(-0.2, 0.2)
        rr = 0.0525 + lump_rng.uniform(-0.002, 0.003)
        lumps.append(sphere((rr * np.cos(a), ANKLE_Y + rr * np.sin(a), BT - 0.003 + lump_rng.uniform(-0.003, 0.002)),
                            lump_rng.uniform(0.0075, 0.0095)))
    collar2 = torus((0.0, ANKLE_Y, BT - 0.014), 0.0485, 0.0085, (0, 0.05, 1))   # backs up the thin wall
    upper = union(upper, collar, collar2, *lumps, k=0.008)

    # hand-pushed unevenness: broad lumps plus a few dents, thumb-sized
    off = np.array((seed * 5.1, seed * 2.3, seed * 9.7))
    def bodyf2(q):
        q = q - np.array((0.0, 0.0, SOLE_UP))
        amp = 0.0034 * (1.0 - 0.45 * _smooth01((q[:, 2] - 0.085) / 0.05))   # keep the shaft wall intact
        # no hand-pushed noise under the lacing strip, so the laces sit on a clean surface
        m = (np.clip((0.040 - np.abs(q[:, 0])) / 0.012, 0, 1) * np.clip((q[:, 1] - 0.025) / 0.015, 0, 1)
             * np.clip((0.112 - q[:, 1]) / 0.015, 0, 1))
        return upper(q) + amp * (1.0 - m) * NZ.fbm(q + off, 9.0, 2)

    def full_local(q):
        return np.minimum(bodyf2(q), sole(q))
    return full_local


def boot(side):
    out = -1 if side == "R" else 1
    seed = 1.0 if side == "R" else 2.3
    ang = np.radians(11) * out
    SC = 1.15           # boots ~15% longer/wider (xy only; soles stay on z=0)
    SCW = SC * 1.13     # round 3: foot a further 13% wider, easing back to SC at the shaft (leg/sock fit)

    TOE = 0.80          # toe ~10% shorter: local y beyond Y0 is compressed

    Y0 = 0.02

    def ymap(y):
        y = np.asarray(y, float)
        return np.where(y <= Y0, y / SC, Y0 / SC + (y - Y0) / (SC * TOE))

    def sx(z):
        z = np.asarray(z, float)
        return SCW + (SC - SCW) * np.clip((z - 0.025) / 0.12, 0, 1)
    ca, sa = np.cos(ang), np.sin(ang)
    Xl = np.array((ca, sa, 0.0))
    Yl = np.array((sa, -ca, 0.0))       # toward the toe
    Zl = np.array((0, 0, 1.0))
    R = np.stack([Xl, Yl, Zl])
    o = np.array((FOOT_X[side], 0.0, 0.0))
    to = frame(o, Xl, Yl, Zl)
    fl = _boot_local(seed)

    def full(p):
        q = (p - o) @ R.T
        q = np.stack([q[:, 0] / sx(q[:, 2]), ymap(q[:, 1]), q[:, 2]], -1)
        return fl(q)

    def L(x, y, z):
        yw = y * SC if y <= Y0 / SC else Y0 + (y - Y0 / SC) * SC * TOE
        return np.array(to((x * float(sx(z)), yw, z)))

    def normal(p):
        return gradient(full, p)

    loc = []

    def from_above(x, y):
        return surface_along(full, L(x, y, 0.3), -Zl, t_max=0.5)

    def fold(pts, r=0.0035, up=0.0026, taper=(0.55, 1.0, 1.0, 0.55), k=0.003):
        """Broad shallow leather fold: ~4 mm wide, ~1 mm deep, soft falloff."""
        P, R = [], []
        n = len(pts)
        for i, p0 in enumerate(pts):
            t = i / (n - 1)
            f = np.interp(t, np.linspace(0, 1, len(taper)), taper)
            P.append(p0 + normal(p0) * up)
            R.append(r * f)
        loc.append(Local.tube("subtract", P, R, k=k))

    # ---- toe-cap seam (sunken line along the cap edge) with a row of stitches
    SEAM = 0.094
    seam = [from_above(0.040 * (i / 8 * 2 - 1), SEAM) + Zl * 0.0004 for i in range(9)]
    loc.append(Local.tube("subtract", seam, [0.0026] * len(seam), k=0.0015))
    for i in range(1, 17):
        x = 0.040 * ((i / 17) * 2 - 1)
        p = from_above(x, SEAM + 0.0075)
        loc.append(Local("union", sphere(p - Zl * 0.0003, 0.0013), p - 0.006, p + 0.006, k=0.0008))

    # ---- creases: broad soft folds across the vamp flex line
    for yy, sl in ((0.083, 0.004), (0.066, -0.003)):
        pts = [from_above(x, yy + sl * (x / 0.045) + 0.004 * np.cos(x * 40))
               for x in np.linspace(-0.036, 0.036, 7)]
        fold(pts, taper=(0.4, 0.9, 1.0, 1.0, 0.9, 0.4))
    # ankle folds on the flanks
    for sgn in (-1, 1):
        for k, (zz, sl, ln, y0) in enumerate(((0.072, 0.010, 0.028, 0.006), (0.090, -0.008, 0.024, 0.016),
                                              (0.106, 0.010, 0.018, 0.010))):
            pts = []
            for t in np.linspace(-1, 1, 6):
                dy = y0 + ln * t
                zt = zz + SOLE_UP + sl * t + 0.005 * t * t
                p0 = surface_along(full, L(sgn * 0.12, dy, zt), -sgn * Xl, t_max=0.3)
                pts.append(p0)
            fold(pts, r=0.0038, taper=(0.5, 1.0, 1.0, 1.0, 0.5))
    # back: panel seam step lives in the sculpt; add a sagging fold above it and a seam groove
    back = lambda x, z: surface_along(full, L(x, -0.2, z), Yl, t_max=0.3)  # noqa: E731
    pts = [back(x, 0.118 + SOLE_UP - 0.014 - 0.012 * np.cos(x / 0.045 * 1.4)) for x in np.linspace(-0.042, 0.042, 7)]
    fold(pts, r=0.0042, up=0.0030, taper=(0.4, 1.0, 1.0, 1.0, 1.0, 1.0, 0.4))
    # ---- lace stations running down the instep: (y, z, ray tilt from horizontal in degrees)
    stations = [(0.040, 0.153, 82), (0.049, 0.1446, 74), (0.0576, 0.1347, 67), (0.0662, 0.1251, 60),
                (0.0748, 0.1146, 53), (0.0834, 0.1049, 48), (0.092, 0.096, 44), (0.098, 0.090, 42)]

    def st(f):
        i = int(np.clip(np.floor(f), 0, len(stations) - 2))
        t = np.clip(f - i, 0, 1) if f <= len(stations) - 1 else f - i
        a, b2 = np.array(stations[i], float), np.array(stations[i + 1], float)
        return a + (b2 - a) * t

    def hit(x, f):
        y, z, tilt = st(f)
        tl = np.radians(tilt)
        n = Yl * np.cos(tl) + Zl * np.sin(tl)
        P = L(x, y, z)
        return surface_along(full, P + n * 0.15, -n, t_max=0.3)

    ex = 0.0225
    rows = [1, 2, 3, 4, 5, 6]
    eye = {}
    lace_r = 0.0027
    for i in rows:
        for sgn in (-1, 1):
            p0 = hit(sgn * ex, i)
            n0 = normal(p0)
            eye[(i, sgn)] = p0
            c = p0 + n0 * 0.0006          # flat eyelet ring (no hooks: they read as spikes)
            loc.append(Local("union", sphere(c, 0.0027), c - 0.011, c + 0.011, k=0.0008))

    def lace_path(xa, fa, xb, fb, over, steps=9):
        pts = []
        for s_ in range(steps):
            t = s_ / (steps - 1)
            p0 = hit(xa + (xb - xa) * t, fa + (fb - fa) * t)
            n0 = normal(p0)
            pts.append(p0 + n0 * 0.0013)      # lace pressed into the leather: top ~0.004 proud
        return pts
    for i in rows[:-1]:
        for sgn in (-1, 1):
            pts = lace_path(sgn * ex, i, -sgn * ex, i + 1, 1.0 if sgn > 0 else 0.0)
            loc.append(Local.tube("union", pts, [lace_r] * len(pts), k=0.0012))
    pts = lace_path(-ex, rows[-1], ex, rows[-1], 0.0, 5)       # bottom rung
    loc.append(Local.tube("union", pts, [lace_r] * len(pts), k=0.0012))
    # knot at the top, between the hooks' row and the collar
    kp = hit(0.0, 0.8)
    kn = normal(kp)
    knot = kp + kn * 0.0008
    loc.append(Local("union", ellipsoid(knot, (0.0042, 0.0042, 0.0028)), knot - 0.012, knot + 0.012, k=0.001))
    for sgn in (-1, 1):
        a0 = eye[(1, sgn)]
        pts = lace_path(sgn * ex, 1, sgn * 0.004, 0.8, 0.0, 4)
        loc.append(Local.tube("union", pts, [lace_r] * len(pts), k=0.0012))
    # short flat bow: two small loops lying on the leather
    bow = {-1: [(0, .8, 0.0), (.008, .66, .001), (.018, .72, .0015), (.020, 1.0, .0015), (.012, 1.12, .001), (0, .8, .0005)],
           1: [(0, .8, 0.0), (.008, .66, .001), (.018, .72, .0015), (.020, 1.0, .0015), (.012, 1.12, .001), (0, .8, .0005)]}
    for sgn, spec in bow.items():
        pts = []
        for x, f, lf in spec:
            p0 = hit(sgn * x, f)
            pts.append(p0 + normal(p0) * 0.0013)
        pts = [tuple(v) for v in catmull(pts, 5)]
        loc.append(Local.tube("union", pts, [0.0027] * len(pts), k=0.0012))
    return full, loc


def boots_parts():
    bR, locR = boot("R")
    bL, locL = boot("L")

    def masks(p):
        sole = np.clip((0.032 - p[:, 2]) / 0.010, 0, 1)
        toes = np.clip((-p[:, 1] - 0.08) / 0.06, 0, 1) * 0.6
        # extra wear on the very toe tip and the heel back edge
        z = np.zeros(len(p))
        return np.stack([sole, toes, z], -1)
    noise = [(14.0, 0.0022, 3), (40.0, 0.0007, 2)]
    return (lambda p: np.minimum(bR(p), bL(p))), locR + locL, noise, masks, \
        ((-0.28, -0.30, -0.014), (0.28, 0.19, 0.215))
