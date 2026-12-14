"""Per-iteration defect check for the head and hair (run after EVERY sculpt, before any
likeness review). Looks for construction faults that full-head sheets are too small to
show, with numbers and with close-up renders that always include the eyeballs.

    python tools/review/defect_check.py OUT_DIR

Checks (printed and written to OUT_DIR/defects.md):
  * crumbs      - loose connected pieces left in each mesh (should be 0 after mesh_clean)
  * eye gap     - socket wall standing off the eyeball: head surface 1.5-4 mm outside the
                  eye sphere, in front of the eye, facing the eye. A count well above 0 means
                  a visible dark ring (the "eye separated from the face" fault, cycle 1)
  * spikes      - sharp protrusions: vertices that stick out of their neighbourhood far
                  more than clay does (umbrella-operator height vs edge length), clustered
                  and listed with positions, so hooks/fins/needles get found
Close-ups (OUT_DIR/defects_closeups.png): both eyes front and 3/4, both ears, back and top
of the head, the mouth. Look at every panel; the numbers only point at where to look.
"""
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import sparse
from scipy.sparse.csgraph import connected_components

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "sculpt"))
sys.path.insert(0, os.path.join(ROOT, "tools", "review"))
from arthur_sculpt import EYE_C, EYE_R, HEAD_OFFSET, HEAD_SCALE, head_to_world  # noqa: E402
from mesh_clean import _read_ply, _adjacency  # noqa: E402
import head_compare  # noqa: E402

M = os.path.join(ROOT, "assets", "meshes", "arthur")
PREVIEW = os.path.join(ROOT, "tools", "review", "clay_preview.py")
FONT = ImageFont.load_default()


def crumbs(f, n):
    _, lab = connected_components(_adjacency(n, f), directed=False)
    counts = np.bincount(lab[f[:, 0]])
    counts = counts[counts > 0]
    return len(counts) - 1, int(counts.sum() - counts.max())


def vertex_normals(v, f):
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    vn = np.zeros_like(v)
    for k in range(3):
        np.add.at(vn, f[:, k], fn)
    return vn / np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)


def eye_gap(v, f):
    """Socket wall standing off the eyeball: head surface 1.5-4 mm outside the eye sphere,
    in front of the eye, whose normal faces the eye (a concave wall you can see into).
    Lid edges are excluded because their faces point up/down, not at the eye."""
    vn = vertex_normals(v, f)
    out = {}
    for side, c in EYE_C.items():
        c = head_to_world(c)
        r = v - c
        dist = np.linalg.norm(r, axis=1)
        d = (dist - EYE_R * HEAD_SCALE) / HEAD_SCALE   # in sculpt mm
        toward = -(vn * r).sum(1) / np.maximum(dist, 1e-9)
        front = (v[:, 1] - c[1]) < -0.004
        sel = front & (d > 0.0015) & (d < 0.004) & (toward > 0.7)
        out[side] = int(sel.sum())
    return out


def spikes(v, f, top=12):
    n = len(v)
    A = _adjacency(n, f)
    deg = np.asarray(A.sum(1)).ravel()
    deg[deg == 0] = 1
    mean_nb = (A @ v) / deg[:, None]
    # vertex normals
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    vn = np.zeros_like(v)
    for k in range(3):
        np.add.at(vn, f[:, k], fn)
    vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
    e = np.linalg.norm(v[f[:, 0]] - v[f[:, 1]], axis=1).mean()
    h = ((v - mean_nb) * vn).sum(1) / e          # umbrella height in edge lengths
    idx = np.where(h > 0.9)[0]                   # clay rarely bulges this sharply per vertex
    if len(idx) == 0:
        return [], e
    # cluster within 4 mm
    pts = v[idx]
    order = np.argsort(-h[idx])
    taken = np.zeros(len(idx), bool)
    clusters = []
    for o in order:
        if taken[o]:
            continue
        near = np.linalg.norm(pts - pts[o], axis=1) < 0.004
        taken |= near
        clusters.append((float(h[idx][o]), pts[o].round(4).tolist(), int(near.sum())))
        if len(clusters) >= top:
            break
    return clusters, e


def preview(prefix, plys, views, centre, dist, res=900, elev=-6):
    subprocess.run([sys.executable, PREVIEW, prefix, ",".join(map(str, centre)), str(dist), "85", str(res)] +
                   plys + ["--views", ",".join(views), "--elev", str(elev)], check=True)


def main():
    out = os.path.abspath(sys.argv[1])
    os.makedirs(out, exist_ok=True)
    lines = ["# Defect check", ""]
    vh, fh, _ = _read_ply(os.path.join(M, "head.ply"))
    vr, fr, _ = _read_ply(os.path.join(M, "hair.ply"))
    for name, (v, f) in (("head", (vh, fh)), ("hair", (vr, fr))):
        k, nf = crumbs(f, len(v))
        lines.append(f"* crumbs {name}: {k} loose pieces ({nf} faces)")
    g = eye_gap(vh, fh)
    lines.append(f"* eye gap (socket-wall verts 1.5-4 mm off the eyeball, facing it): R {g['R']}, L {g['L']}")
    for name, (v, f) in (("head", (vh, fh)), ("hair", (vr, fr))):
        cl, e = spikes(v, f)
        lines.append(f"* spikes {name} (mean edge {e * 1000:.2f} mm): {len(cl)} clusters"
                     + ("" if not cl else " - strongest: " +
                        "; ".join(f"h={c[0]:.2f} at {c[1]} ({c[2]} v)" for c in cl[:6])))
    eyes = head_compare.eye_beads(out)
    skin, hc = "@0.62,0.47,0.37", "@0.3,0.2,0.15"
    plys = [os.path.join(M, "head.ply") + skin, os.path.join(M, "hair.ply") + hc] + eyes
    o = np.array(HEAD_OFFSET)
    ec = {s: head_to_world(c) for s, c in EYE_C.items()}
    jobs = [("eyeR", ec["R"] + (0, -0.03, 0), ["front", "left"]), ("eyeL", ec["L"] + (0, -0.03, 0), ["front", "side"]),
            ("earR", (-0.16, -0.06, 0.805), ["left", "front"]), ("earL", (0.16, -0.06, 0.805), ["side", "front"]),
            ("back", (0, -0.03, 0.9), ["back", "backq"]), ("mouth", (0, -0.16, 0.765), ["front", "threeq"])]
    panels = []
    for tag, c, views in jobs:
        dist = 0.3 if tag.startswith(("eye", "mouth")) else 0.5
        preview(os.path.join(out, "d_" + tag), plys, views, tuple(np.round(c, 4)), dist)
        for vw in views:
            panels.append((Image.open(os.path.join(out, f"d_{tag}_{vw}.png")).convert("RGB"), f"{tag} {vw}"))
    cols, size = 4, 450
    rows = (len(panels) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * size, rows * (size + 20)), (22, 20, 18))
    d = ImageDraw.Draw(sheet)
    for i, (im, lab) in enumerate(panels):
        x, y = (i % cols) * size, (i // cols) * (size + 20)
        sheet.paste(im.resize((size, size), Image.LANCZOS), (x, y + 20))
        d.text((x + 6, y + 4), lab, fill=(235, 225, 205), font=FONT)
    sheet.save(os.path.join(out, "defects_closeups.png"))
    lines += ["", "Close-ups: defects_closeups.png (eyeballs in). Look at every panel."]
    open(os.path.join(out, "defects.md"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
