"""Tiny numpy signed-distance-field (SDF) toolkit used to "sculpt" Arthur.

Every shape is a function f(p) -> distance, where p is an (N, 3) float array.
Negative = inside the clay, positive = outside. Shapes are combined with
smooth unions (smin) so pieces fuse like pressed plasticine.

Formulas follow Inigo Quilez's public SDF reference (iquilezles.org).
"""
import numpy as np


def _v(a):
    return np.asarray(a, dtype=np.float64)


def length(v):
    return np.sqrt((v * v).sum(-1))


# ---------------------------------------------------------------- primitives
def sphere(c, r):
    c = _v(c)
    return lambda p: length(p - c) - r


def ellipsoid(c, radii, R=None):
    """Approximate ellipsoid SDF. R: optional 3x3 matrix whose ROWS are the
    local x/y/z axes expressed in world space."""
    c, radii = _v(c), _v(radii)
    R = np.eye(3) if R is None else _v(R)

    def f(p):
        q = (p - c) @ R.T
        k0 = length(q / radii)
        k1 = length(q / (radii * radii))
        return k0 * (k0 - 1.0) / np.maximum(k1, 1e-9)
    return f


def round_cone(a, b, r1, r2):
    """Capsule from a (radius r1) to b (radius r2)."""
    a, b = _v(a), _v(b)
    ba = b - a
    l2 = ba @ ba
    rr = r1 - r2
    a2 = l2 - rr * rr
    il2 = 1.0 / l2

    def f(p):
        pa = p - a
        y = pa @ ba
        z = y - l2
        xv = pa * l2 - y[:, None] * ba
        x2 = (xv * xv).sum(-1)
        y2 = y * y * l2
        z2 = z * z * l2
        k = np.sign(rr) * rr * rr * x2
        d3 = (np.sqrt(np.maximum(x2 * a2 * il2, 0)) + y * rr) * il2 - r1
        d2 = np.sqrt(x2 + y2) * il2 - r1
        d1 = np.sqrt(x2 + z2) * il2 - r2
        return np.where(np.sign(z) * a2 * z2 > k, d1,
                        np.where(np.sign(y) * a2 * y2 < k, d2, d3))
    return f


def tube(points, radii, k=0.0):
    """Poly-line of round cones (a bendy sausage)."""
    segs = [round_cone(points[i], points[i + 1], radii[i], radii[i + 1])
            for i in range(len(points) - 1)]
    return union(*segs, k=k)


def round_box(c, half, r, R=None):
    c, half = _v(c), _v(half)
    R = np.eye(3) if R is None else _v(R)

    def f(p):
        q = np.abs((p - c) @ R.T) - half
        return length(np.maximum(q, 0)) + np.minimum(q.max(-1), 0) - r
    return f


def torus(c, R_major, r_minor, axis=(0, 0, 1)):
    c = _v(c)
    ax = _v(axis) / np.linalg.norm(axis)

    def f(p):
        d = p - c
        h = d @ ax
        radial = length(d - h[:, None] * ax)
        return np.sqrt((radial - R_major) ** 2 + h * h) - r_minor
    return f


def plane(point, normal):
    """Half-space: negative on the side the normal points AWAY from."""
    point = _v(point)
    n = _v(normal) / np.linalg.norm(normal)
    return lambda p: (p - point) @ n


# ---------------------------------------------------------------- operators
def smin(a, b, k):
    if k <= 0:
        return np.minimum(a, b)
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b * (1 - h) + a * h - k * h * (1.0 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def union(*fs, k=0.0):
    def f(p):
        d = fs[0](p)
        for g in fs[1:]:
            d = smin(d, g(p), k)
        return d
    return f


def subtract(base, cut, k=0.0):
    return lambda p: smax(base(p), -cut(p), k)


def intersect(a, b, k=0.0):
    return lambda p: smax(a(p), b(p), k)


def offset(f, amount):
    return lambda p: f(p) - amount


def mirror_x(pt):
    return (-pt[0], pt[1], pt[2])


def frame(origin, U, V, W):
    """Return a mapper from local (u, v, w) coords to world coords."""
    o = _v(origin)
    M = np.stack([_v(U), _v(V), _v(W)])  # rows

    def to_world(q):
        return tuple(o + _v(q) @ M)
    return to_world


def norm(v):
    v = _v(v)
    return v / np.linalg.norm(v)


# ---------------------------------------------------------------- value noise
class Noise3:
    """Cheap smooth 3D value noise for hand-made unevenness in the SDF."""

    def __init__(self, seed=0, n=64):
        rng = np.random.default_rng(seed)
        self.n = n
        self.t = rng.random((n, n, n)) * 2 - 1

    def __call__(self, p, scale):
        q = p * scale
        i = np.floor(q).astype(np.int64)
        f = q - i
        f = f * f * (3 - 2 * f)
        n, t = self.n, self.t
        out = 0
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    w = ((f[:, 0] if dx else 1 - f[:, 0]) *
                         (f[:, 1] if dy else 1 - f[:, 1]) *
                         (f[:, 2] if dz else 1 - f[:, 2]))
                    out = out + w * t[(i[:, 0] + dx) % n, (i[:, 1] + dy) % n, (i[:, 2] + dz) % n]
        return out

    def fbm(self, p, scale, octaves=3):
        s, a, tot = scale, 1.0, 0.0
        for _ in range(octaves):
            tot = tot + a * self(p, s)
            s *= 2.03
            a *= 0.5
        return tot


def catmull(points, n_per=8):
    """Catmull-Rom resample of a 3D polyline (numpy)."""
    P = [np.asarray(p, float) for p in points]
    P = [P[0]] + P + [P[-1]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n_per):
            t = k / n_per
            out.append(0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2])
    return np.array(out)


def surface_along(f, origin, direction, t_max=0.6, iters=40):
    """First crossing of surface f along a ray (assumes origin is outside)."""
    o = np.asarray(origin, float)
    d = np.asarray(direction, float)
    d = d / np.linalg.norm(d)
    ts = np.linspace(0, t_max, 600)
    vals = f(o + ts[:, None] * d)
    idx = np.argmax(vals < 0)
    if vals[idx] >= 0:
        raise ValueError(f"ray from {origin} missed the surface")
    a, b = ts[max(idx - 1, 0)], ts[idx]
    for _ in range(iters):
        m = 0.5 * (a + b)
        if f((o + m * d)[None])[0] > 0:
            a = m
        else:
            b = m
    return o + 0.5 * (a + b) * d


def gradient(f, p, e=1e-4):
    p = np.asarray(p, float)
    g = np.array([(f((p + dv)[None])[0] - f((p - dv)[None])[0]) / (2 * e)
                  for dv in np.eye(3) * e])
    return g / (np.linalg.norm(g) + 1e-12)


class Local:
    """A shape that only matters inside an axis-aligned box. Used to evaluate
    many small details (hair strands, creases) without touching the whole grid."""

    def __init__(self, op, f, lo, hi, k=0.0):
        self.op, self.f, self.k = op, f, k
        self.lo, self.hi = np.asarray(lo, float), np.asarray(hi, float)

    @staticmethod
    def tube(op, points, radii, k=0.0, pad=0.0):
        P = np.asarray(points, float)
        r = max(radii)
        return Local(op, tube(P, radii), P.min(0) - r - k - pad, P.max(0) + r + k + pad, k)


def lumpy(f, noise, scale, amp, octaves=2):
    """Perturb a surface with low-frequency noise (thumb-pushed clay)."""
    return lambda p: f(p) + amp * noise.fbm(p, scale, octaves)
