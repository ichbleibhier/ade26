"""Arthur's head and hair, iteration 3: rebuilt from measured reference landmarks.

Owner review (2026-12-13): the iter2 head was "too wide, compressed, spherical", with
"almost no lower face", a receding muzzle in profile, near-closed eyes, a button nose,
a pinched mouth, perfectly round ears and noodle hair. This module replaces it.

Method (reference-guided, not eyeballed):
* Landmarks were read off a pixel grid on docs/reference/arthur_turnaround_crop.png,
  which is page01_img0.png at exactly 2x; there the figure is 572 px tall, so 1 px =
  1/572 H. Front view sets heights and widths (the owner's priority view), the side view
  sets depths. The values are in docs/HEAD_LANDMARKS.md.
* The face is a LOFT: a superellipse cross-section whose half-width, front and back are
  tabulated against height straight from those measurements. That makes the front and
  side silhouettes match by construction instead of by a pile of balls.
* Features follow the scenario-labs `scenario-blender-sculpting` skill rules (inspected,
  not installed): a square chin block and mouth mound in front of the jaw, cheekbone
  masses with a lower plane instead of round cheeks, sockets 1.1x the eye, thin lid
  shells clipped at the eye centre plane, upper lid margin well above the eye centre
  (the skill measured 14 deg as reading "sleepy"), hair starting at the hairline on a
  thin skull-following base.

Coordinates: head-local (the sculpt adds HEAD_OFFSET afterwards). +Z up, Arthur faces -Y,
his right is -X. H = 1.0 from boot sole to hair tip.
"""
import numpy as np
from scipy.interpolate import PchipInterpolator

from sdf import (Local, Noise3, ellipsoid, gradient, intersect, length, norm, round_box,
                 round_cone, smax, sphere, subtract, surface_along, tube, union)
from arthur_dims import EYE_C, EYE_R, RNG_SEED

NZH = Noise3(seed=RNG_SEED + 11)

# ------------------------------------------------------------------ measured profiles
# head-local z (world z = local - 0.012). Columns: half-width, front (-Y), back (+Y).
# Front view: face half-width 0.079 at the brows widening to 0.10 at the mouth; side view:
# chin front 0.152 H ahead of the ear centre, almost level with the nose tip (0.157).
PROFILE = np.array([
    # z      half-w  front   back
    (0.736, 0.050, -0.146, -0.064),
    (0.746, 0.070, -0.158, -0.040),   # r8: one flat plane from nose base to chin (no scoop,
    (0.760, 0.087, -0.158, -0.012),   #     no lip mass jutting ahead of the chin)
    (0.780, 0.092, -0.156, 0.018),
    (0.800, 0.093, -0.150, 0.038),
    (0.822, 0.098, -0.142, 0.052),   # r9: cheeks carried forward into the lower face (the
    (0.846, 0.095, -0.133, 0.058),   #     2 cm step back above the mouth read as a muzzle groove)
    (0.872, 0.091, -0.119, 0.062),
    (0.898, 0.087, -0.114, 0.064),
    (0.930, 0.092, -0.108, 0.063),
    (0.962, 0.086, -0.096, 0.058),
    (0.998, 0.066, -0.076, 0.046),
    (1.024, 0.034, -0.040, 0.020),
])
SE_N = 2.3          # superellipse exponent: >2 gives the broad, flat face plane in front

LID_BASE = 0.021   # r2: lid edge ~1/10 eye higher, pupils 2/3 visible   # added to EXPRESSIONS[...]["lid"]; neutral lid covers ~40% of the eye (review r1)


def face_loft(asym=True):
    zt, wt, ft, bt = PROFILE.T
    # smooth (monotone cubic) interpolation: linear interpolation left a crease at every
    # table row, seen as hard horizontal bands across the face (review round 1)
    iW, iF, iB = (PchipInterpolator(zt, col, extrapolate=True) for col in (wt, ft, bt))

    def f(p):
        z = p[:, 2]
        zc = np.clip(z, zt[0], zt[-1])
        W, F, B = iW(zc), iF(zc), iB(zc)
        if asym:
            # slightly fuller left jaw, slightly fuller right temple (owner: subtle asymmetry)
            lowz = np.clip((0.83 - z) / 0.07, 0, 1)
            highz = np.clip((z - 0.88) / 0.06, 0, 1)
            W = W * (1 + 0.03 * (p[:, 0] > 0) * lowz + 0.022 * (p[:, 0] < 0) * highz)
        yc = 0.5 * (F + B)
        D = 0.5 * (B - F)
        n = np.interp(z, (0.74, 0.78, 0.84, 0.88, 0.93), (2.0, 2.08, 2.7, 3.3, 2.6))   # r8: no corner folds beside the mouth
        r = ((np.abs(p[:, 0]) / W) ** n + (np.abs(p[:, 1] - yc) / D) ** n) ** (1.0 / n)
        dxy = (r - 1.0) * np.minimum(W, D)
        dz = np.maximum(zt[0] - z, z - zt[-1])
        return smax(dxy, dz, 0.012)
    return f


def head_base():
    face = face_loft()
    cranium = ellipsoid((0, -0.002, 0.926), (0.086, 0.08, 0.088))   # round tall dome (reviews r1, r2)
    occiput = ellipsoid((0.002, 0.022, 0.884), (0.078, 0.06, 0.058))
    # (no brow-bone shelf: review round 1 found it made him a troll; the forehead is smooth)
    # cheekbones: low masses on the ear-to-cheek line with a lower plane, not balloons
    cheeks = []
    for out in (-1, 1):
        cheeks.append(ellipsoid((0.068 * out, -0.08, 0.838), (0.02, 0.024, 0.021)))
    # mouth mound and square chin block sit in front of the jaw (skill: jaw BEHIND the mound)
    # measured order of projection (ahead of the ear centre): nose 0.157 > chin 0.152 >
    # mouth 0.145 > upper lip 0.136 -- the lower face projects, but never past the nose
    mound = ellipsoid((0.002, -0.118, 0.788), (0.078, 0.015, 0.034))   # r6: wider, its edges made marionette folds
    # r8: the chin block sat at LIP height (it was the jutting 'lip' mass and, hanging below
    # the jaw, the knob under the chin); now low, inside the jaw line, still forward (owner)
    chin = ellipsoid((0.005, -0.150, 0.745), (0.05, 0.016, 0.011))
    neck = round_cone((0, -0.012, 0.79), (0, -0.012, 0.66), 0.076, 0.076)   # r4: straight column ~80% of the jaw
    temple = sphere((-0.074, -0.066, 0.908), 0.034)          # a pressed-on lump, right side
    b = union(face, cranium, k=0.04)
    b = union(b, occiput, k=0.03)
    # r5: cheek pads removed (their blend edges read as folds and a diagonal crease)
    b = union(b, mound, k=0.05)
    b = union(b, chin, k=0.035)
    b = union(b, neck, k=0.04)
    return b


def front_pt(f, x, z, inset=0.0):
    p = surface_along(f, (x, -0.5, z), (0, 1, 0))
    return p + np.array((0, inset, 0))


def _arc_on_plane(centre, e1, e2, rr, a0, a1, n=7):
    ang = np.radians(np.linspace(a0, a1, n))
    return [centre + rr * (np.sin(a) * e1 + np.cos(a) * e2) for a in ang]


MOUTH_Z = 0.752   # mouth-centre line height (head-local); the review landmarks read this too
CORNER_LIFT = 0.0082   # r4: corners stay put while the centre drops (flatter frown, measured)
MOUTH_C = np.array((0.0, -0.142, 0.766))     # head-local centre of the mouth area


def _mouth_calm(p):
    """Noise weight: 0 on the lips, fading to 1 within ~2 cm (head-local points)."""
    q = (p - MOUTH_C) / np.array((0.075, 0.05, 0.03))
    return np.clip(np.sqrt((q * q).sum(-1)) - 1.0, 0.0, 1.0)


def head_parts(E):
    base = head_base()

    # --- sockets: just 0.8 mm bigger than the eye bead. The skill's 1.1x left a dark ring
    # round each eye that read as the eye sitting apart from the face (owner, cycle 1).
    def sockets(p):
        d = np.full(len(p), 1e3)
        for c in EYE_C.values():
            d = np.minimum(d, length(p - np.array(c)) - (EYE_R + 0.0008))   # hug the eyeball: no visible gap
        return d
    head = subtract(base, sockets, k=0.006)   # softer socket rim

    # --- eyelids: thick plasticine shells wrapped round the eyeball, clipped at the eye
    # centre plane; upper margin about 35 deg above centre in the neutral (open, heavy)
    lids = []
    for i, side in enumerate(("R", "L")):
        c = np.array(EYE_C[side])
        out = -1 if side == "R" else 1
        n = norm((0.3 * out, 0.25, 1.0))   # outer end lower: tired, not angry
        d = E["lid"][i] + LID_BASE
        R1 = EYE_R + 0.0105   # r3: fat rolled clay lid (~1/4-1/3 eye with the rim)
        front_half = lambda p, c=c: (p[:, 1] - (c[1] + 0.012))        # noqa: E731  runs back into the head: no slit
        lid = intersect(sphere(c, R1), lambda p, c=c, n=n, d=d: -((p - c) @ n - d), k=0.004)   # r6: clean lower edge
        lid = intersect(lid, front_half, k=0.008)   # r5: no notch where the lid meets the eye
        # rolled margin: the lid edge is a thick sausage, slightly thicker at the outer end
        e1 = norm(np.cross(n, (0, 0, 1)))
        e2 = norm(np.cross(n, e1))
        if e2[1] > 0:
            e2 = -e2
        rr = np.sqrt(max((R1 - 0.003) ** 2 - d * d, 1e-8))
        # r3: the rim runs the full lid edge (the short arc left a notch at the outer end)
        rim_pts = _arc_on_plane(c + n * (d + 0.0005), e1, e2, rr, -104, 104, n=11)
        # r4: round roll carried to both corners, then tapering into the temple (no flap)
        rim_r = np.array([0.0035, 0.0072, 0.0092, 0.0104, 0.011, 0.0112, 0.011, 0.0104, 0.0092, 0.0072, 0.0035])
        if out < 0:
            rim_r = rim_r[::-1]
        rim_r = np.array([0.004, 0.008, 0.0098, 0.0105, 0.0108, 0.011, 0.0108, 0.0105, 0.0098, 0.008, 0.004])
        rim = tube(rim_pts, list(rim_r), k=0.008)   # r6: constant cross-section, no beads
        # crease fold: a second, larger shell above the lid (the "hooded" look)
        fold = intersect(sphere(c + (0, 0.002, 0.003), EYE_R + 0.0145),
                         lambda p, c=c, n=n, d=d: -((p - c) @ n - (d + 0.012)), k=0.004)
        fold = intersect(fold, front_half, k=0.004)
        lids += [lid, rim]
        # helper: a point on a sphere round the eye (azimuth, elevation in degrees)
        def on_eye(az, el, rad):
            a, e = np.radians(az), np.radians(el)
            return c + rad * np.array((np.sin(a) * np.cos(e) * out, -np.cos(a) * np.cos(e), np.sin(e)))
        # lower lid: a plasticine shell wrapped round the bottom of the eyeball (like the
        # upper lid), margin ~30 deg below centre, with a small rolled edge on the shell's own
        # rim. A free-standing tube here stood out at its ends as hooks.
        n2 = norm((0.08 * out, 0.28, -1.0))
        d2 = EYE_R * 0.5
        R2 = EYE_R + 0.0058
        low = intersect(sphere(c, R2), lambda p, c=c, n2=n2, d2=d2: -((p - c) @ n2 - d2), k=0.002)
        low = intersect(low, front_half, k=0.003)
        f1 = norm(np.cross(n2, (0, 0, 1)))
        f2 = norm(np.cross(n2, f1))
        if f2[1] > 0:
            f2 = -f2
        rr2 = np.sqrt(max((R2 - 0.0025) ** 2 - d2 * d2, 1e-8))
        low_rim = tube(_arc_on_plane(c + n2 * (d2 + 0.0004), f1, f2, rr2, -74, 74),
                       [0.0018, 0.003, 0.0037, 0.004, 0.0037, 0.003, 0.0018])
        lids += [low]   # r6: no separate rim tube under the lower lid (it read as a ladder rung)
        bag1 = [on_eye(az, el, EYE_R + 0.006) for az, el in ((-40, -46), (0, -56), (38, -47))]
        bag2 = [c + (-0.02 * out, -0.02, -0.043), c + (0.002 * out, -0.025, -0.048),
                c + (0.022 * out, -0.019, -0.043)]
        # r6: ONE soft bag roll (the second roll and the lower-lid rim stacked into a ladder)
        bag_roll = [on_eye(az, el, EYE_R + 0.004) for az, el in ((-58, -42), (-20, -52), (20, -52), (58, -42))]
        lids.append(tube(bag_roll, [0.004, 0.0075, 0.0075, 0.004], k=0.006))
    head = union(head, *lids, k=0.009)

    # --- nose: long, heavy, drooping; a bridge from between the eyes into a big bulb that
    # hangs to nose-bottom 0.823, tip ~0.174 forward, slightly crooked to his left
    nx = 0.006
    bridge = round_cone((0.002, -0.118, 0.902), (nx, -0.142, 0.872), 0.016, 0.026)
    bulb = ellipsoid((nx + 0.001, -0.148, 0.846), (0.05, 0.04, 0.047))
    tip = sphere((nx + 0.005, -0.166, 0.84), 0.024)
    droop = sphere((nx + 0.002, -0.152, 0.826), 0.026)
    wing_r = sphere((nx - 0.026, -0.124, 0.836), 0.0155)
    wing_l = sphere((nx + 0.028, -0.126, 0.837), 0.015)
    nose = union(bridge, bulb, k=0.018)
    nose = union(nose, tip, droop, k=0.012)
    nose = union(nose, wing_r, wing_l, k=0.02)
    nose = union(nose, sphere((nx + 0.017, -0.15, 0.87), 0.012), k=0.012)  # a lump on one side

    def nostrils(p):
        return np.minimum(length(p - np.array((nx - 0.012, -0.142, 0.818))) - 0.0058,
                          length(p - np.array((nx + 0.015, -0.143, 0.819))) - 0.0055)
    nose_f = nose   # no nostril detail (review r1: read as nubs; reference shows none)
    head = union(head, nose_f, k=0.012)

    # --- mouth: wide (half-width ~0.05), restrained, slightly down-turned, no fat lips;
    # sits ~40% of the way from nose-bottom to chin-bottom
    w = E["width"]
    mz = MOUTH_Z
    hw = 0.05 * w
    cz, cc = E["corner"] - 0.0015 + CORNER_LIFT, E["centre"]
    xs = np.array((-1.0, -0.62, -0.25, 0.0, 0.25, 0.62, 1.0)) * hw
    zs = mz + np.array((cz * 1.1, cz * 0.45 + cc, cc + 0.0008, cc + 0.0012, cc + 0.0008,
                        cz * 0.45 + cc, cz))
    # Premium mouth (cycle 1): built from lip FORMS, not a thin cut. A soft upper-lip roll
    # overhangs a lower-lip pad; the line is the shadowed crease between them, cut with a
    # groove at least ~5 voxels wide so the grid resolves it cleanly, finished at each end
    # with a pressed corner dimple. Surface noise is masked off round the mouth (MOUTH_C)
    # so the crease depth cannot flicker along its length (that made it look jagged).
    xf = np.linspace(xs[0], xs[-1], 17)
    zf = np.interp(xf, xs, zs) + 0.0065 * (1 - (xf / hw) ** 2)   # r9: arched frown, corners kept
    ll = ellipsoid(front_pt(base, 0.0, mz - 0.0062, 0.0004), (hw * 0.55, 0.0022, 0.0026))   # r6: ~1/6 eye, pulled back
    ul = ellipsoid(front_pt(base, 0.0, mz + 0.0045, 0.006), (hw * 0.62, 0.006, 0.005))   # mask only
    ll = ellipsoid(front_pt(base, 0.0, mz - 0.0055, 0.0022), (hw * 0.7, 0.004, 0.0045))   # ~2 mm proud
    head = union(head, ll, k=0.025) if E["open"] > 0 else head   # r9: any swell read as a pad/pout; neutral is a line only
    roll = np.sin(np.linspace(0.12, np.pi - 0.12, 17))
    # wide shallow crease: a fat tube centred OUTSIDE the surface cuts ~1.5-2 mm deep and
    # ~7 mm wide, so it is smooth (resolvable) without reading as an incised groove
    ins = 0.0006 - 0.0024 * (1 - roll)   # ends fade out (no corner notch)   # r9: centre inside the surface (steep walls), ends shallow
    pts = [front_pt(head, x, z + 0.0008, i) for x, z, i in zip(xf, zf, ins)]
    groove = tube(pts, list(0.0016 + 0.0010 * roll + E["open"] * 0.5 * roll), k=0.004)   # r9: one incised line
    head = subtract(head, groove, k=0.0012)   # r9: small k (a large one raised rims)
    # shallow philtrum crease from the nose to the upper lip (reference close-up)
    # starts below the nose, ends above the lip
    phil = tube([front_pt(head, 0.004, 0.79, -0.0006), front_pt(head, 0.003, mz + 0.024, -0.0006)],   # r6: stops ~1/8 eye above the lip
                [0.0010, 0.0010])   # r8: constant fine line
    head = subtract(head, phil, k=0.0012)   # r8: a big k raised a bead at the end
    if E["open"] > 0:
        head = subtract(head, ellipsoid(front_pt(head, 0.0, mz, 0.004), (0.02 * w, 0.01, E["open"])),
                        k=0.003)

    # --- soft creases: nasolabial folds, chin crease, a couple of forehead lines
    def crease(xz, radii, inset=0.001):
        return tube([front_pt(head, x, z, inset) for x, z in xz], radii)


    # --- ears: wide, flat, irregular ovals (horizontal axis > vertical), thick uneven rim,
    # shallow folds; mid-face (eye level to mouth level), facing ~45 deg forward-out
    def ear(side, s, yaw, tilt, seed):
        rng = np.random.default_rng(RNG_SEED + seed)
        out = -1 if side == "R" else 1
        c = np.array((0.147 * out, -0.016, 0.836))   # r3: top kept, lower half shorter
        nrm = norm((out * np.sin(np.radians(yaw)), -np.cos(np.radians(yaw)), 0.0))
        up = norm((0.0, np.sin(np.radians(tilt)), 1.0))
        t = norm(np.cross(up, nrm))
        up = norm(np.cross(nrm, t))
        R = np.stack([nrm, t, up])
        a_h, a_v = 0.07 * s, 0.054 * s   # rounder, still a little wider than tall (owner: horizontal)
        # (cycle-1 close-ups: the old rim was lumpy, a V-shaped antihelix tube read as a
        # chevron and two pressed lumps looked like growths; the reference ear is a flat dish
        # with one smooth thick rim, a deep bowl and a soft C-shaped inner fold)
        shell = ellipsoid(c, (0.023, a_h, a_v), R)   # thicker disc
        bowl = ellipsoid(c + nrm * 0.02 + t * 0.005 * out, (0.012, a_h * 0.74, a_v * 0.72), R)
        e = subtract(shell, bowl, k=0.006)
        # one smooth thick rim (helix) round the top, back and bottom, slowly varying radius
        ang = np.radians(np.linspace(-25, 255, 15))
        rim = [c + nrm * 0.008 + (np.cos(a) * t * out * a_h + np.sin(a) * up * a_v) * 0.86 for a in ang]
        ph = rng.uniform(0, 2 * np.pi)
        rr = [0.0085 + 0.0006 * np.sin(1.3 * a + ph) for a in ang]
        rr[0] *= 0.55
        rr[-1] *= 0.6
        e = union(e, tube(rim, rr), k=0.004)
        # soft C-shaped inner fold, concentric with the rim, and a shallow concha
        anti = [c + nrm * 0.009 + (np.cos(a) * t * out * a_h + np.sin(a) * up * a_v) * 0.55
                for a in np.radians(np.linspace(35, 205, 9))]
        e = union(e, tube(anti, [0.002, 0.003, 0.0034, 0.0036, 0.0036, 0.0034, 0.003, 0.0026, 0.0018]), k=0.006)
        e = subtract(e, sphere(c + nrm * 0.017 - t * 0.012 * out - up * 0.006, 0.0085), k=0.008)
        # attachment: a thick root into the side of the head
        stem = round_cone((0.085 * out, 0.0, 0.83), c - nrm * 0.008 - t * 0.03 * out, 0.032, 0.024)
        return union(e, stem, k=0.014)
    ears = union(ear("R", 1.04, 26, 6, 1), ear("L", 1.02, 28, 10, 2))   # cupped forward
    head = union(head, ears, k=0.01)

    def masks(p):
        red = np.clip(1 - (nose_f(p) + 0.003) / 0.022, 0, 1)
        ear_r = np.clip((np.abs(p[:, 0]) - 0.12) / 0.04, 0, 1) * 0.45
        lips = np.clip(1 - (np.minimum(ul(p), ll(p)) + 0.001) / 0.007, 0, 1) * 0.4
        red = np.maximum(np.maximum(red, ear_r), lips)
        scalp = np.clip((p[:, 2] - 0.952) / 0.016, 0, 1)
        bags = np.zeros(len(p))
        for c in EYE_C.values():
            bags = np.maximum(bags, np.clip(1 - length(p - (np.array(c) + (0, -0.02, -0.036))) / 0.024, 0, 1))
        cheeks = np.clip(1 - np.minimum(length(p - np.array((-0.068, -0.118, 0.832))),
                                        length(p - np.array((0.072, -0.118, 0.83)))) / 0.03, 0, 1)
        flush = np.maximum(bags * 0.7, cheeks * 0.45)
        return np.stack([red, scalp, flush], -1)

    noise = [(8.0, 0.002, 3, _mouth_calm), (26.0, 0.0008, 2, _mouth_calm)]
    return head, [], noise, masks, ((-0.28, -0.22, 0.66), (0.28, 0.12, 1.05))


# ================================================================== HAIR (+ brows)
CAP_C = np.array((0.0, 0.0, 0.9))


# Brow centre lines (x, head-local z), his right (R) and left (L). Measured on the front
# and close-up: R climbs toward the centre (worried), L nearly level with a soft arch.
# Raised 0.014 after the normalised landmark overlay showed them 5-9 px low.
# r2: back up to the reference landmark heights (front crop: inner ends ~0.7 ED above the
# eye centre, his right outer end low, his left nearly level), 1.5x thicker
BROWS = {"R": ((0.01, 0.975), (0.03, 0.973), (0.05, 0.967), (0.07, 0.956), (0.088, 0.943)),
         "L": ((0.012, 0.971), (0.031, 0.975), (0.051, 0.976), (0.07, 0.972), (0.086, 0.965))}


def hairline_z(p):
    """Hairline height as a function of azimuth (skill: never one tilted cut): front
    0.972, over the ears ~0.917, nape ~0.862."""
    phi = np.arctan2(p[:, 0], -p[:, 1])
    return 0.972 - 0.075 * (1 - np.cos(phi))   # r5: back hair reaches down toward the collar


def _strand(rng, root, nrm, direction, L, r0, segs, kinks, droop, wobble=0.12):
    """One hand-rolled strand: straight runs with a few uneven bends and the odd sharp
    kink, tapering, with an irregular blunt tip. Returns (points, radii)."""
    pts = [root - nrm * 0.006, root + nrm * 0.003]
    p = root + nrm * 0.003
    d = norm(direction)
    kink_at = set(rng.choice(np.arange(1, segs), size=min(kinks, segs - 1), replace=False)) if kinks else set()
    for i in range(segs):
        d = norm(d + rng.normal(0, wobble, 3) + np.array((0, 0, -droop)) * (i / segs) ** 1.5)
        if i in kink_at:
            k = norm(np.cross(d, rng.normal(0, 1, 3)))
            ang = np.radians(rng.uniform(16, 34))
            d = norm(d * np.cos(ang) + k * np.sin(ang))
        p = p + d * L / segs * rng.uniform(0.8, 1.2)
        pts.append(p.copy())
    taper = rng.uniform(0.5, 0.72)
    radii = [r0 * 1.5, r0 * 1.15] + [r0 * (1 - (1 - taper) * (i + 1) / segs) * rng.uniform(0.85, 1.15)
                                     for i in range(segs)]
    return pts, radii


def hair_parts(E):
    """Thin matted base on the skull from the hairline back, then art-directed groups of
    thick hand-rolled strands: a tall crown tuft, long lateral strands (more on his right),
    short front strands kept off the brows, a full back, and short fillers, with gaps."""
    rng = np.random.default_rng(RNG_SEED + 3)
    hb = head_base()
    # thickness fades to ~0 at the hairline so the base never ends in a ledge (cycle-1 close-up)
    cap = lambda p: hb(p) - 0.0026 * np.clip((p[:, 2] - hairline_z(p)) / 0.03, 0.02, 1.0)  # noqa: E731  thin root base, hidden
    cap = intersect(cap, lambda p: hairline_z(p) - p[:, 2] + 0.006 * NZH(p, 45.0), k=0.008)
    locals_ = []

    def root_at(phi_deg, theta_deg):
        ph, th = np.radians(phi_deg), np.radians(theta_deg)
        d0 = np.array((np.sin(th) * np.sin(ph), -np.sin(th) * np.cos(ph), np.cos(th)))
        r = surface_along(hb, CAP_C + d0 * 0.3, -d0)
        return r, gradient(hb, r), d0

    def add(phi, theta, dir_fn, L, r0, segs, kinks, droop, flat=None):
        try:
            root, nrm, d0 = root_at(phi, theta)
        except ValueError:
            return
        if root[2] < hairline_z(root[None])[0] - 0.002:
            return
        direction = dir_fn(nrm, d0)
        pts, radii = _strand(rng, root, nrm, direction, L, r0, segs, kinks, droop)
        flat = rng.random() < 0.35 if flat is None else flat
        if flat:      # a pressed, flattened strand: two overlapping rolls side by side
            side = norm(np.cross(np.subtract(pts[-1], pts[1]), nrm)) * r0 * 0.38
            for sgn in (-1, 1):
                locals_.append(Local.tube("union", [q + sgn * side for q in pts],
                                          [r * 0.78 for r in radii], k=0.003))
        else:
            locals_.append(Local.tube("union", pts, radii, k=0.0032))
        if rng.random() < 0.2:     # a pinched tip, slightly flattened
            locals_.append(Local.tube("union", [pts[-2], pts[-1]], [radii[-2] * 0.85, radii[-1] * 1.12], k=0.002))

    def radial(nrm, d0):
        h = np.array((d0[0], d0[1], 0.0))
        return norm(h) if np.linalg.norm(h) > 1e-6 else np.array((0, 0, 1.0))
    up = np.array((0, 0, 1.0))

    # Strand tips are aimed at the reference's measured hair envelope (front: top ~1.0 H,
    # laterals out to ~0.17-0.18 H at brow height; side: swept back ~0.13 H behind the ear).
    # Roots cover the scalp from the hairline back; a few gaps and asymmetric clusters.
    # head-local: world hair top 0.997 -> local 1.009; laterals reach ~0.18 at brow height
    env_c = np.array((0.0, 0.03, 0.94))
    env_r_front, env_r_back = 0.12, 0.13   # r3/r4: rear mass behind the skull, no long tail

    def envelope_hit(root, d):
        # ray root + t d against an ellipsoid with different front/back depth
        for t in np.linspace(0.005, 0.3, 300):
            q = root + t * d - env_c
            ry = env_r_back if q[1] > 0 else env_r_front
            rz = 0.16 if q[2] > 0 else (0.1 if q[1] > 0 else 0.06)
            if (q[0] / 0.195) ** 2 + (q[1] / ry) ** 2 + (q[2] / rz) ** 2 >= 1.0:
                return t
        return 0.08

    def aimed(phi, th, lean, L_scale, r0, kinks, droop):
        try:
            root, nrm, d0 = root_at(phi, th)
        except ValueError:
            return
        if root[2] < hairline_z(root[None])[0] - 0.002:
            return
        h = np.array((d0[0], d0[1], 0.0))
        h = norm(h) if np.linalg.norm(h) > 1e-6 else np.array((0, 1.0, 0))
        d = norm(nrm * 0.35 + h * lean * 1.4 + up * (1.0 - lean) + rng.normal(0, 0.12, 3))
        L = envelope_hit(root, d) * L_scale
        pts, radii = _strand(rng, root, nrm, d, L, r0, 5 if L > 0.06 else 4, kinks, droop, wobble=0.05)
        if rng.random() < 0.3:
            side = norm(np.cross(np.subtract(pts[-1], pts[1]), nrm)) * r0 * 0.38
            for sgn in (-1, 1):
                locals_.append(Local.tube("union", [q + sgn * side for q in pts],
                                          [r * 0.78 for r in radii], k=0.003))
        else:
            locals_.append(Local.tube("union", pts, radii, k=0.003))

    # Reference read: ~60 long, fairly straight strands fanning out from a crown whorl like
    # an umbrella (front), sweeping back and up into a rear mass (side); few short ones.
    # Each strand's TIP is placed on the measured envelope; the strand leaves the scalp
    # along its normal and arcs to the tip (a quadratic curve), with small irregular bends.
    def env_point(phi, el, scale):
        ph, e = np.radians(phi), np.radians(el)
        ry = env_r_back if np.cos(ph) < 0 else env_r_front
        rz = 0.16 if e > 0 else (0.1 if np.cos(ph) < 0 else 0.06)
        return env_c + scale * np.array((0.195 * np.cos(e) * np.sin(ph), -ry * np.cos(e) * np.cos(ph),
                                         rz * np.sin(e)))

    def to_tip(phi, th, tip_phi, tip_el, scale, r0, kinks, sib=True):
        r_in = r0
        try:
            root, nrm, d0 = root_at(phi, th)
        except ValueError:
            return
        if root[2] < hairline_z(root[None])[0] - 0.002:
            return
        tip = env_point(tip_phi, tip_el, scale)
        if hb(tip[None])[0] < 0.006:      # a tip inside the skull leaves only a cut stub
            return
        D = np.linalg.norm(tip - root)
        ctrl = root + nrm * rng.uniform(0.12, 0.26) * D + (tip - root) * 0.5   # gentle single curve
        segs = 8 if D > 0.07 else 5   # more joints: lumpy, hand-rolled
        ts = np.linspace(0, 1, segs + 1)
        curve = [(1 - t) ** 2 * root + 2 * (1 - t) * t * ctrl + t ** 2 * tip for t in ts]
        pts = [root - nrm * 0.006] + [q + rng.normal(0, 0.0012, 3) * (k > 0) for k, q in enumerate(curve)]
        for _ in range(kinks):      # an occasional sharp change of direction
            k = rng.integers(2, len(pts) - 1)
            pts[k] = pts[k] + norm(rng.normal(0, 1, 3)) * D * rng.uniform(0.03, 0.07)
        # thick hand-rolled clay rope: even thickness, slight taper, rounded blob tip, never
        # forked (review round 1: forks and twig taper read as dead branches)
        r0 = r0 * 1.5 * rng.uniform(0.82, 1.2)   # r3/r5: thicker, varied clay ropes
        taper = rng.uniform(0.8, 0.95)
        n = len(pts)
        radii = [r0 * 1.35] + [r0 * (1 - (1 - taper) * k / (n - 2)) * rng.uniform(0.86, 1.14) for k in range(n - 1)]
        radii[-1] = min(radii[-1], radii[-2] * 0.72)   # blunt taper, never a ball (r6)
        locals_.append(Local.tube("union", pts, radii, k=0.0015))
        if sib and rng.random() < 0.4:   # r5: clumps of 2-3 touching at the root
            to_tip(phi + rng.uniform(-4, 4), th + rng.uniform(-2.5, 2.5), tip_phi + rng.uniform(-3, 3),
                   tip_el + rng.uniform(-3, 3), scale * rng.uniform(0.9, 1.04), r_in, 0, sib=rng.random() < 0.3)

    # crown: tall, mostly straight spikes
    for k in range(16):   # r5: no bare crown
        ph = rng.uniform(-180, 180)
        to_tip(ph, rng.uniform(0, 22), ph + rng.uniform(-35, 35), rng.uniform(50, 88), rng.uniform(0.85, 1.06),
               rng.uniform(0.0034, 0.0042), 0)
    # umbrella: from high on the crown out over the sides, ending around brow height
    # (fuller and longer on his right, as in the front reference)
    for k in range(20):
        side = -1 if k % 2 else 1   # r3: balanced left/right
        ph = side * rng.uniform(38, 150)
        if -30 < ph < -20:
            continue
        to_tip(ph, rng.uniform(10, 40), ph + side * rng.uniform(-20, 25), rng.uniform(-12, 48),
               rng.uniform(0.9, 1.12), rng.uniform(0.0032, 0.0041),
               rng.integers(0, 2))
    # front: up and out from the hairline, never over the brows
    for k in range(14):
        ph = rng.uniform(-50, 50)
        to_tip(ph, rng.uniform(12, 52), ph * 1.7, rng.uniform(45, 72), rng.uniform(0.78, 0.95),
               rng.uniform(0.0031, 0.0039), rng.integers(0, 2))
    # back: swept back and up into the rear mass
    for k in range(28):
        ph = rng.uniform(110, 250)
        to_tip(ph, rng.uniform(16, 58), ph + rng.uniform(-28, 28), rng.uniform(10, 55), rng.uniform(0.9, 1.12),
               rng.uniform(0.0032, 0.0042), rng.integers(0, 2))
    # back, lower layer covering the occiput
    # r6: back-centre strip (bare scalp showed there)
    for k in range(5):
        ph = 180 + rng.uniform(-14, 14)
        to_tip(ph, rng.uniform(30, 95), ph + rng.uniform(-8, 8), rng.uniform(-55, -10), rng.uniform(1.0, 1.25),
               rng.uniform(0.0032, 0.004), 0)
    # r4: middle staggered row so no bald band shows between the fan and the low row
    for k in range(26):
        ph = rng.uniform(100, 260)
        to_tip(ph, rng.uniform(38, 72), ph + rng.uniform(-15, 15), rng.uniform(-35, 5), rng.uniform(1.0, 1.25),
               rng.uniform(0.0032, 0.004), rng.integers(0, 2))
    for k in range(40):
        ph = rng.uniform(105, 255)
        to_tip(ph, rng.uniform(55, 122), ph + rng.uniform(-12, 12), rng.uniform(-70, -35), rng.uniform(1.05, 1.35),
               rng.uniform(0.0032, 0.004), rng.integers(0, 2))
    # a few short fillers so the scalp never shows as a bald plate
    for k in range(0):
        phi = rng.uniform(-180, 180)
        th = rng.uniform(5, 80)
        if abs(phi) < 55 and th > 34:
            continue
        aimed(phi, th, 0.6, rng.uniform(0.45, 0.6), rng.uniform(0.003, 0.0038), 0, 0.08)

    # brows: long arched rolls with irregular edges, inner ends raised (quiet concern),
    # sitting under the hairline and clear of the upper lids
    bi, bo = E["brow_in"], E["brow_out"]
    # measured (front + close-up): his right brow climbs toward the centre (worried), his
    # left is nearly level with a soft arch; both thick dark rolls under the hairline
    shapes = BROWS
    for side in ("R", "L"):
        out = -1 if side == "R" else 1
        xz = shapes[side]
        n = len(xz)
        zs = [z + bi * (1 - j / (n - 1)) + bo * (j / (n - 1)) for j, (_, z) in enumerate(xz)]
        pts = [front_pt(hb, x * out * 0.9, z, 0.0012) for (x, _), z in zip(xz, zs)]
        rad = [0.0078, 0.0102, 0.011, 0.0099, 0.0069]
        locals_.append(Local.tube("union", pts, rad, k=0.002))
        locals_.append(Local.tube("union", [pts[2] + np.array((0.004 * out, -0.0008, 0.0025)), pts[3]],
                                  [0.0044, 0.004], k=0.003))

    def masks(p):
        z = np.zeros(len(p))
        tips = np.clip((length(p - CAP_C) - 0.12) / 0.05, 0, 1)
        return np.stack([tips, z, z], -1)

    noise = [(50.0, 0.00045, 2), (14.0, 0.0004, 2)]   # small: thin strands must not erode
    # r2: no visible cap; the strands root straight into the scalp (the cap showed as a
    # brown patch with a hard edge from every view)
    empty = lambda p: np.full(len(p), 1.0)  # noqa: E731
    # r9: hair-coloured scalp mat (~1/10 eye) under the strands: crown, sides and back.
    # It starts ~1.2 cm behind the front hairline (hidden under the front strands, so the
    # forehead keeps its clean edge) and fades in over 2.5 cm, so it never ends in a ledge.
    def mat(p):
        phi = np.arctan2(p[:, 0], -p[:, 1])
        zone = p[:, 2] - (hairline_z(p) + 0.012 * np.clip(np.cos(phi), 0, 1))
        t = 0.0055 * np.clip(zone / 0.025, 0.0, 1.0)
        return smax(hb(p) - t + 0.0004, -zone - 0.004 + 0.004 * NZH(p, 40.0), 0.006)
    # r8: crown patch (pale scalp showed inside the crown hair, review r7)
    # (own generator, so the approved strands after this keep their random draws)
    rc = np.random.default_rng(RNG_SEED + 808)
    for k in range(6):
        ph = 180 + rc.uniform(-40, 40)
        to_tip(ph, rc.uniform(8, 26), ph + rc.uniform(-10, 10), rc.uniform(30, 60), rc.uniform(1.0, 1.2),
               rc.uniform(0.0032, 0.004), 0)
    return mat, locals_, noise, masks, ((-0.33, -0.28, 0.8), (0.33, 0.27, 1.13))
