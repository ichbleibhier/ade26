"""Milestone 1b: label every vertex of the registered mesh with a part.

    E:/tools3d/venv/Scripts/python.exe tools/genmodel/segment.py [--tag full_mv] [--inputs full_mv]

Labels (common.PARTS): skin, sweater, shorts, suspenders, socks, boots, hair.

1. Colour model: four colour classes are learnt (Gaussian in CIE Lab) from seed boxes in the
   Hunyuan front input image: ochre knit, skin, pale socks, dark (shorts / boots / hair / straps
   are all dark brown and are separated by position, step 4).
2. Every view (3 Hunyuan input images as fitted orthographic views, 5 calibrated page01 crops)
   gives a per-pixel colour-class probability inside the figure's mask (2D label maps are written
   for review).
3. Each vertex collects the probabilities of the pixels it projects to in the views where it is
   visible (splatted depth buffer, facing weight cos^2, input images weighted 1, page crops 0.5);
   unseen vertices get theirs by diffusion over the mesh.
4. Rules turn colour classes into parts, using heights read off the reference (HEIGHTS, as a
   fraction of figure height) and the geometry:
   dark -> hair above the collar, boots below the boot top, suspenders above the waistband on the
   torso, shorts otherwise; pale -> socks only in the sock band (skin elsewhere); skin on the torso
   between waistband and collar -> sweater (stray highlights); sweater below the sleeve cuffs on
   the hands -> skin; nothing but boots below the sole band.
5. Clean-up on the mesh: majority filter over the vertex ring, then small connected islands are
   merged into their surroundings.
Writes OUT/<tag>/labels.npy, labels_colour.ply (label map colours) and REN/labels_2d_*.png.
"""
import argparse
import json
import os
import sys

import cv2
import numpy as np
from scipy import sparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

# seed boxes (x0, y0, x1, y1) in the 1024 px Hunyuan front input image
SEEDS = {
    "sweater": [(480, 335, 590, 400), (270, 400, 330, 440), (700, 390, 750, 430), (470, 300, 560, 320)],
    "skin": [(505, 255, 560, 290), (300, 610, 360, 680), (700, 640, 760, 700), (440, 740, 460, 770), (590, 750, 610, 770)],
    "socks": [(425, 785, 470, 805), (600, 795, 650, 815)],
    "dark": [(520, 560, 590, 640), (370, 890, 440, 930), (560, 880, 620, 920), (410, 300, 422, 400), (450, 100, 520, 125),
             (650, 300, 662, 400)],
}
COLOR_CLASSES = ["sweater", "skin", "socks", "dark"]
# heights as fraction of figure height (feet z=0 .. top of the mesh), read off the front input
HEIGHTS = dict(sole=0.012, boot_top=0.164, sock_top=0.202, hem=0.257, cuff=0.442, waist_top=0.556,
               collar=0.73, chin=0.72)
INPUT_W, CROP_W = 1.0, 0.5
HAIRLINE = 0.895          # z fraction: dark above this on the crown is hair
HAIR_BACK = 0.03          # (m, at the registered scale) behind the head centre dark is hair
HAND_X = 0.155            # (unused) |x| fraction formerly taken as the hands
HAND_CORE = 0.065         # m: radius around the hand axis forced to skin...
HAND_MEDIAL = 0.035       # ...except closer than this to the body midline than the axis (shorts side)
SHIN_X = 0.13
CUFF_X = 0.17
SHORTS_X = 0.09
SEED_SEEN, SEED_CONF, SEED_ISLAND = 0.25, 0.70, 150
EAR_X, EAR_TOP, EAR_LOW = 0.125, 0.875, 0.745   # back hair mass reaches the collar (reference back)
SOCK_H = 0.032             # m: visible sock band above each boot collar
EAR_BACK = 0.055           # m: ears end this far behind the head centre (strands behind them are hair)
LEG_R = 0.055              # m: shin / sock radius around the leg axis (above the boot collar)
STRAP_HALF = 0.0085        # m: half-width of a suspender strap (reference: ~1.7 cm wide)
# suspender centre lines in the Hunyuan input images (1024 px): shoulder -> waistband tab
STRAPS_2D = {
    "front": [[(400, 292), (402, 320), (408, 360), (415, 400), (420, 440), (424, 488)],
              [(640, 296), (644, 330), (648, 365), (651, 400), (645, 445), (650, 492)]],
    "back": [[(420, 302), (426, 340), (433, 400), (438, 470), (440, 486)],
             [(620, 302), (620, 340), (620, 400), (626, 480), (628, 488)]],
}
CREASE_S = 0.02           # concave curvature (1/m) -> edge weight exp(-S*|k|)


def colour_model(img_bgr, mask):
    lab = cv2.cvtColor(img_bgr.astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
    model = {}
    for c in COLOR_CLASSES:
        px = np.concatenate([lab[y0:y1, x0:x1][mask[y0:y1, x0:x1]] for x0, y0, x1, y1 in SEEDS[c]])
        mu = px.mean(0)
        cov = np.cov(px.T) + np.eye(3) * 4.0
        model[c] = (mu, np.linalg.inv(cov), np.log(np.linalg.det(cov)))
    return model


def class_probs(img_bgr, mask, model):
    lab = cv2.cvtColor(img_bgr.astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
    lab = cv2.GaussianBlur(lab, (0, 0), max(img_bgr.shape[0] / 600, 0.6))
    ll = []
    for c in COLOR_CLASSES:
        mu, icov, ld = model[c]
        d = lab - mu
        ll.append(-0.5 * (np.einsum("...i,ij,...j->...", d, icov, d) + ld))
    ll = np.stack(ll, -1)
    ll -= ll.max(-1, keepdims=True)
    p = np.exp(ll)
    p /= p.sum(-1, keepdims=True)
    p[~mask] = 0
    return p


def adjacency(n, f):
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    A = sparse.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)).tocsr()
    A = ((A + A.T) > 0).astype(np.float32)
    return A


def diffuse(A, vals, known, iters=200):
    """Fill unknown rows by repeated neighbour averaging (known rows fixed)."""
    deg = np.asarray(A.sum(1)).ravel()
    deg[deg == 0] = 1
    x = vals.copy()
    for _ in range(iters):
        nx = (A @ x) / deg[:, None]
        x[~known] = nx[~known]
    return x


def majority(A, lab, k, iters):
    n = len(lab)
    for _ in range(iters):
        oh = sparse.csr_matrix((np.ones(n), (np.arange(n), lab)), shape=(n, k))
        cnt = (A @ oh).toarray() + oh.toarray() * 1.5
        lab = cnt.argmax(1)
    return lab


def merge_islands(A, lab, min_size):
    from scipy.sparse.csgraph import connected_components
    n = len(lab)
    for _ in range(4):
        coo = A.tocoo()
        same = lab[coo.row] == lab[coo.col]
        G = sparse.coo_matrix((np.ones(same.sum()), (coo.row[same], coo.col[same])), shape=(n, n))
        nc, comp = connected_components(G, directed=False)
        size = np.bincount(comp)
        small = size[comp] < min_size
        if not small.any():
            break
        # relabel small islands with the majority label of their boundary neighbours
        k = lab.max() + 1
        oh = sparse.csr_matrix((np.ones((~small).sum()), (np.nonzero(~small)[0], lab[~small])), shape=(n, k))
        for _ in range(30):
            cnt = (A @ oh).toarray()
            upd = small & (cnt.sum(1) > 0)
            lab = lab.copy()
            lab[upd] = cnt[upd].argmax(1)
            oh = sparse.csr_matrix((np.ones(n), (np.arange(n), lab)), shape=(n, k))
            oh = oh.multiply((~small | upd)[:, None]).tocsr()
            small = small & ~upd
            if not small.any():
                break
    return lab


def vote(v, f, nrm, projs, model):
    dbg = os.path.join(C.REN, "debug")
    os.makedirs(dbg, exist_ok=True)
    acc = np.zeros((len(v), len(COLOR_CLASSES)))
    wsum = np.zeros(len(v))
    pal = np.array([C.LABEL_RGB[c] for c in ("sweater", "skin", "socks", "boots")])[:, ::-1] * 255
    tiles = []
    for P, wv in projs:
        prob = class_probs(P.image, P.mask, model)
        lm = (pal[prob.argmax(-1)] * (prob.sum(-1) > 0)[..., None]).astype(np.uint8)
        lm[~P.mask] = (60, 60, 60)
        t = np.concatenate([P.image, lm], 1)
        t = cv2.resize(t, (int(t.shape[1] * 400 / t.shape[0]), 400), interpolation=cv2.INTER_AREA)
        tiles.append(t)
        vis, uv, cosang = C.visibility(P, v, f, nrm)
        xi = np.clip(uv[:, 0].astype(int), 0, P.W - 1)
        yi = np.clip(uv[:, 1].astype(int), 0, P.H - 1)
        w = wv * vis * np.clip(cosang, 0, 1) ** 2 * P.mask[yi, xi]
        acc += w[:, None] * prob[yi, xi]
        wsum += w
        print(P.name, "visible", int(vis.sum()), flush=True)
    cv2.imwrite(os.path.join(C.REN, "labels_2d_inputs.png"), np.concatenate(tiles[:3], 1))
    cv2.imwrite(os.path.join(C.REN, "labels_2d_refcrops.png"), np.concatenate(tiles[3:], 1))
    known = wsum > 0.05
    pc = np.zeros_like(acc)
    pc[known] = acc[known] / wsum[known, None]
    return pc, wsum


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="full_mv")
    ap.add_argument("--inputs", default="full_mv")
    ap.add_argument("--reuse", action="store_true", help="reuse the cached colour votes")
    a = ap.parse_args()
    out = os.path.join(C.OUT, a.tag)
    trimesh = C.tlib()
    v, f = C.load_mesh(os.path.join(out, "registered.ply"))
    mesh = trimesh.Trimesh(v, f, process=False)
    nrm = np.asarray(mesh.vertex_normals)
    views = json.load(open(os.path.join(out, "views.json")))
    front_img, front_mask = C.input_image(os.path.join(C.ROOT, views["front"]["image"]))
    model = colour_model(front_img, front_mask)
    projs = []
    for name, o in views.items():
        img, mask = C.input_image(os.path.join(C.ROOT, o["image"]))
        projs.append((C.Projector(name, "ortho", img, mask, ortho=o), INPUT_W))
    for vw in C.VIEWS:
        projs.append((C.cam_projector(vw, 4), CROP_W))
    cache = os.path.join(out, "colour_votes.npz")
    if a.reuse and os.path.exists(cache):
        z_ = np.load(cache)
        pc, wsum = z_["pc"], z_["wsum"]
    else:
        pc, wsum = vote(v, f, nrm, projs, model)
        np.savez_compressed(cache, pc=pc, wsum=wsum)
    A = adjacency(len(v), f)
    known = wsum > 0.05
    pc = diffuse(A, pc, known)
    print("unseen vertices", int((~known).sum()), "of", len(v), flush=True)
    col = pc.argmax(1)      # 0 sweater 1 skin 2 socks 3 dark
    conf = pc.max(1)
    np.save(os.path.join(out, "colour_class.npy"), col)
    lab, strong = rules(v, nrm, col, A)
    k = len(C.PARTS)
    # seeds: well-seen, confident vertices plus the strong geometric rules; small seed islands
    # (dirt spots, lid shadows) are dropped so they cannot claim a region
    seed = ((wsum > SEED_SEEN) & (conf > SEED_CONF)) | strong
    seed &= ~small_islands(A, lab, seed, SEED_ISLAND) | strong
    lab = crease_propagate(v, nrm, f, lab, seed, k)
    lab = majority(A, lab, k, 4)
    lab = merge_islands(A, lab, 400)
    lab = rules_final(v, lab)
    lines = strap_lines(v, f, nrm, views, lab)
    json.dump({k2: np.asarray(l).round(5).tolist() for k2, l in lines.items()},
              open(os.path.join(out, "straps.json"), "w"), indent=1)
    lab = straps_label(v, lab, lines)
    np.save(os.path.join(out, "labels.npy"), lab)
    rgb = (np.array([C.LABEL_RGB[p] for p in C.PARTS])[lab] * 255).astype(np.uint8)
    C.save_mesh(os.path.join(out, "labels_colour.ply"), v, f, np.c_[rgb, np.full(len(v), 255, np.uint8)])
    for i, p in enumerate(C.PARTS):
        print(f"  {p:11s} {int((lab == i).sum()):7d} verts")


def strap_lines(v, f, nrm, views, lab):
    """3D suspender centre lines: the 2D lines of the front and back input images snapped to
    the visible surface, joined over each shoulder along the top surface."""
    from scipy.spatial import cKDTree
    pts = {}
    for name in ("front", "back"):
        o = views[name]
        img, mask = C.input_image(os.path.join(C.ROOT, o["image"]))
        P = C.Projector(name, "ortho", img, mask, ortho=o)
        vis, uv, _ = C.visibility(P, v, f, nrm)
        idx = np.nonzero(vis)[0]
        tree = cKDTree(uv[idx])
        for line in STRAPS_2D[name]:
            d, j = tree.query(np.array(line, float))
            p3 = v[idx[j]]
            side = "R" if np.median(p3[:, 0]) < np.median(v[:, 0]) else "L"
            pts[(name, side)] = p3
    PIx = {p: i for i, p in enumerate(C.PARTS)}
    cand = np.nonzero(np.isin(lab, [PIx["sweater"], PIx["suspenders"]]))[0]
    vtree = cKDTree(v[cand, :2])
    lines = {}
    for side in ("R", "L"):
        fr, bk = pts[("front", side)], pts[("back", side)]
        a, b = fr[0], bk[0]
        arc = []
        for t in np.linspace(0, 1, 24)[1:-1]:
            q = a * (1 - t) + b * t
            near = vtree.query_ball_point(q[:2], 0.012)
            if near:
                near = cand[near]
                arc.append(v[near][np.argmax(v[near][:, 2])])
        lines[side] = np.vstack([fr[::-1], np.array(arc), bk])
    return lines


def straps_label(v, lab, lines):
    """Suspenders = within STRAP_HALF of the centre lines (on the sweater / waistband); colour
    detections of 'suspenders' elsewhere go back to the sweater."""
    from scipy.spatial import cKDTree
    PI = {p: i for i, p in enumerate(C.PARTS)}
    lab = lab.copy()
    lab[lab == PI["suspenders"]] = PI["sweater"]
    for side, L in lines.items():
        dense = np.vstack([np.linspace(L[i], L[i + 1], 12) for i in range(len(L) - 1)])
        d, _ = cKDTree(dense).query(v)
        on = (d < STRAP_HALF) & np.isin(lab, [PI["sweater"], PI["shorts"]])
        lab[on] = PI["suspenders"]
    return lab


def small_islands(A, lab, mask, min_size):
    """True for seed vertices in same-label seed components smaller than min_size."""
    from scipy.sparse.csgraph import connected_components
    n = len(lab)
    coo = A.tocoo()
    ok = (lab[coo.row] == lab[coo.col]) & mask[coo.row] & mask[coo.col]
    G = sparse.coo_matrix((np.ones(ok.sum()), (coo.row[ok], coo.col[ok])), shape=(n, n))
    nc, comp = connected_components(G, directed=False)
    return mask & (np.bincount(comp)[comp] < min_size)


def crease_propagate(v, nrm, f, lab, seed, k, iters=400):
    """Label diffusion from seeds with edge weights that nearly cut concave creases (where the
    hand meets the shorts, cuff over hand, sock in boot): the label boundary falls into the crease
    instead of halfway between seeds."""
    e = np.unique(np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1), axis=0)
    d = v[e[:, 1]] - v[e[:, 0]]
    l2 = (d * d).sum(1) + 1e-12
    kappa = ((nrm[e[:, 1]] - nrm[e[:, 0]]) * d).sum(1) / l2       # >0 convex, <0 concave (1/m)
    w = np.exp(-np.clip(-kappa, 0, None) * CREASE_S)
    n = len(v)
    W = sparse.coo_matrix((np.r_[w, w], (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(n, n)).tocsr()
    deg = np.asarray(W.sum(1)).ravel() + 1e-9
    X = np.zeros((n, k), np.float32)
    X[np.arange(n), lab] = 1
    S0 = X[seed].copy()
    X[~seed] = 1.0 / k
    for _ in range(iters):
        X = (W @ X) / deg[:, None]
        X[seed] = S0
    out = lab.copy()
    out[~seed] = X[~seed].argmax(1)
    return out


def zfrac(v):
    return v[:, 2] / v[:, 2].max()


def hand_core(v, col, z, H, Hm):
    """The inner core of each hanging hand: within HAND_CORE of an axis wrist -> palm -> finger
    tips fitted to the skin-coloured vertices beside the shorts. Only this core is forced to skin;
    the rest of the hand surface is reached by the crease-aware propagation, so the shorts' sides
    next to the hands keep their own label."""
    xm = np.median(v[:, 0])
    s = Hm / 1.065
    m = np.zeros(len(v), bool)
    for sg in (-1, 1):
        hs = (col == 1) & (z < H["cuff"]) & (z > 0.13) & (np.sign(v[:, 0] - xm) == sg) & (np.abs(v[:, 0] - xm) > 0.15 * s)
        hv = v[hs]
        top = hv[hv[:, 2] > hv[:, 2].max() - 0.03 * s].mean(0)
        bot = hv[hv[:, 2] < hv[:, 2].min() + 0.04 * s].mean(0)
        mid = hv.mean(0)
        pts = [top, mid, bot]
        d = np.full(len(v), np.inf)
        for i in range(2):
            a, b = pts[i], pts[i + 1]
            ab = b - a
            t = np.clip(((v - a) @ ab) / (ab @ ab), 0, 1)
            d = np.minimum(d, np.linalg.norm(v - (a + t[:, None] * ab), axis=1))
        ax_x = np.abs(mid[0] - xm)
        lateral = np.abs(v[:, 0] - xm) > ax_x - HAND_MEDIAL * s     # not on the body side of the hand
        m |= (d < HAND_CORE * s) & lateral & (z < H["cuff"] - 0.02)
    return m


def rules(v, nrm, col, A):
    """Colour class -> part by position. Returns labels and a 'strong' mask (geometric
    certainties used as propagation seeds whatever the colour says)."""
    H = HEIGHTS
    Hm = v[:, 2].max()
    z = zfrac(v)
    PI = {p: i for i, p in enumerate(C.PARTS)}
    lab = np.full(len(v), PI["skin"])
    lab[col == 0] = PI["sweater"]
    dark = col == 3
    xa = np.abs(v[:, 0] - np.median(v[:, 0]))
    torso_w = np.interp(z, [0.45, 0.6, 0.75], [0.17, 0.19, 0.17]) * Hm
    torso = xa < torso_w
    lab[dark & (z >= H["collar"])] = PI["hair"]
    lab[dark & (z < H["boot_top"])] = PI["boots"]
    mid = dark & (z >= H["boot_top"]) & (z < H["collar"])
    lab[mid] = PI["shorts"]
    lab[mid & (z >= H["waist_top"]) & torso] = PI["suspenders"]
    lab[mid & (z >= H["waist_top"]) & ~torso] = PI["sweater"]
    pale = col == 2
    band = (z > H["boot_top"] - 0.03) & (z < H["sock_top"] + 0.01)
    lab[pale & band] = PI["socks"]
    lab[pale & ~band] = PI["skin"]
    sk = lab == PI["skin"]
    lab[sk & (z > H["waist_top"]) & (z < H["chin"] - 0.01) & torso] = PI["sweater"]
    lab[(z < H["boot_top"] - 0.02) & (lab != PI["socks"])] = PI["boots"]
    # head: dark on the face (brows, lid creases, pupils, mouth) is skin; hair only on the crown
    # and behind the ears
    head = z >= H["chin"]
    cy = np.median(v[head, 1])
    face_dark = head & (lab == PI["hair"]) & (z < HAIRLINE) & (v[:, 1] < cy + HAIR_BACK)
    lab[face_dark] = PI["skin"]
    # skin-coloured patches on the knit anywhere between cuff and chin, off the hands -> sweater
    hand_zone = hand_core(v, col, z, H, Hm)
    lab[(lab == PI["skin"]) & (z > H["cuff"] + 0.01) & (z < H["chin"] - 0.01)] = PI["sweater"]
    # shins: knit-coloured shadow between sock and hem on the legs -> skin
    shin = (z > H["sock_top"]) & (z < H["hem"]) & (xa < SHIN_X * Hm)
    lab[shin & (lab == PI["sweater"])] = PI["skin"]
    strong = np.zeros(len(v), bool)
    lab[hand_zone] = PI["skin"]
    strong |= hand_zone
    cuff_dirt = (z > H["cuff"]) & (z < H["waist_top"] + 0.02) & (xa > CUFF_X * Hm)
    lab[cuff_dirt & (lab == PI["shorts"])] = PI["sweater"]
    core_shorts = (z > H["hem"] + 0.03) & (z < H["waist_top"] - 0.03) & (xa < SHORTS_X * Hm) & (v[:, 1] > np.median(v[:, 1]) - 0.02 * Hm)
    lab[core_shorts & (lab != PI["suspenders"])] = PI["shorts"]
    strong |= core_shorts
    strong |= (z < H["boot_top"] - 0.03)
    # sock band on the legs: whatever is not boot-dark is sock (one leg's sock is in shadow)
    legs = near_legs(v, z, H)
    sb = legs & (z > H["boot_top"] + 0.004) & (z < H["sock_top"] - 0.004)
    lab[sb] = PI["socks"]
    strong |= sb
    # hair: the crown above the hairline and the back of the skull, whatever its colour (the
    # strands are lit beige in places); not the ears
    ears = head & (xa > EAR_X * Hm) & (z < EAR_TOP) & (v[:, 1] < cy + EAR_BACK)
    crown = head & ~ears & ((z > HAIRLINE + 0.01) | ((v[:, 1] > cy + HAIR_BACK) & (z > EAR_LOW)))
    lab[crown] = PI["hair"]
    strong |= crown
    return lab, strong


def near_legs(v, z, H):
    """Vertices within LEG_R (xy) of each leg axis; the axes are the centres of the boot collar
    ring (just below the boot top), one per side."""
    ring = (z > H["boot_top"] - 0.02) & (z < H["boot_top"])
    xm = np.median(v[:, 0])
    m = np.zeros(len(v), bool)
    for sgn in (-1, 1):
        r = ring & (np.sign(v[:, 0] - xm) == sgn)
        c = np.median(v[r, :2], 0)
        m |= ((v[:, :2] - c) ** 2).sum(1) < LEG_R ** 2
    return m


def rules_final(v, lab):
    H = HEIGHTS
    z = zfrac(v)
    PI = {p: i for i, p in enumerate(C.PARTS)}
    lab = lab.copy()
    lab[(lab == PI["shorts"]) & (z < H["hem"] - 0.015)] = PI["skin"]
    legs = near_legs(v, z, H)
    lab[(lab == PI["socks"]) & ~legs] = PI["skin"]
    # sock band: SOCK_H above each leg's own boot collar (highest boot vertex on the leg axis)
    xm = np.median(v[:, 0])
    for sgn in (-1, 1):
        leg = legs & (np.sign(v[:, 0] - xm) == sgn)
        bt = v[leg & (lab == PI["boots"]) & (z < H["sock_top"] + 0.02), 2].max()
        bt = min(bt, (H["boot_top"] + 0.012) * v[:, 2].max())
        band = leg & (v[:, 2] > bt - 0.004) & (v[:, 2] < bt + SOCK_H) & (lab != PI["shorts"])
        lab[band & (v[:, 2] >= bt)] = PI["socks"]
    lab[z < H["sole"]] = PI["boots"]
    lab[(lab == PI["hair"]) & (z < H["chin"])] = PI["sweater"]
    lab[(lab == PI["hair"]) & (z < EAR_LOW)] = PI["sweater"]    # below the hair: the collar
    lab[(lab == PI["boots"]) & (z > H["sock_top"] + 0.02)] = PI["shorts"]
    return lab


if __name__ == "__main__":
    main()
