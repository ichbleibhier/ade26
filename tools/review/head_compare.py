"""Head-only review sheets against the approved reference (owner's head/hair cycle).

Renders the current head meshes as neutral Workbench clay (one Blender job, under the
machine-wide render lock) and lays them next to matching crops of the approved
turnaround (docs/reference/arthur_turnaround_crop.png = page01_img0.png at 2x).

The reference turnaround shows Arthur's 3/4 and side views turned to image-right, the
preview cameras show him turned to image-left, so those renders are MIRRORED for
comparison (labelled). Nothing is scored; the sheets are for eyes.

    python tools/review/head_compare.py OUT_DIR [--eyes DIR]

Writes OUT_DIR/01_front.png, 02_threeq.png, 03_side.png (hair / no hair / reference),
04_head_silhouette.png, 05_profile.png (numeric profile vs reference landmarks).
"""
import argparse
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
M = os.path.join(ROOT, "assets", "meshes", "arthur")
TURN = os.path.join(ROOT, "docs", "reference", "arthur_turnaround_crop.png")
CLOSE = os.path.join(ROOT, "docs", "reference", "arthur_closeup_crop.png")
# reference head boxes in the turnaround crop (x0, y0, x1, y1)
REF_BOX = {"front": (285, 25, 555, 205), "threeq": (635, 25, 905, 205), "side": (955, 25, 1205, 205)}
MIRROR = {"front": False, "threeq": True, "side": True}
FONT = ImageFont.load_default()


def _sphere_ply(path, c, r, h=0.0005):
    from arthur_sculpt import write_ply
    from skimage.measure import marching_cubes
    n = int(2 * r / h) + 6
    ax = np.arange(n) * h - n * h / 2
    X, Y, Z = np.meshgrid(ax, ax, ax, indexing="ij")
    verts, faces, _, _ = marching_cubes(np.sqrt(X ** 2 + Y ** 2 + Z ** 2) - r, 0, spacing=(h, h, h))
    write_ply(path, (verts - n * h / 2 + c).astype(np.float32), faces.astype(np.int32))
    return path


def eye_beads(out_dir):
    """White eyeballs plus dark pupils aimed along the neutral gaze (as the beads in
    Blender), so the eye opening and gaze read in clay previews."""
    sys.path.insert(0, os.path.join(ROOT, "tools", "sculpt"))
    from arthur_sculpt import EYE_C, EYE_R, HEAD_OFFSET, EXPR, HEAD_SCALE, head_to_world
    g = np.array(EXPR["gaze"], float)
    g = g / np.linalg.norm(g)
    paths = []
    for side, c in EYE_C.items():
        c = head_to_world(c)
        S = HEAD_SCALE
        paths.append(_sphere_ply(os.path.join(out_dir, f"eye_{side}.ply"), c, EYE_R * S) + "@0.86,0.83,0.76")
        # near-flush painted pupil: a sphere (r 16 mm, smaller than the eye) breaking the eye
        # surface by 1.8 mm, which shows as a ~15 mm disc standing 1.8 mm proud
        paths.append(_sphere_ply(os.path.join(out_dir, f"pupil_{side}.ply"), c + g * S * (EYE_R - 0.016 + 0.0018), 0.016 * S)
                     + "@0.04,0.03,0.03")
    return paths


def render(prefix, plys, views, centre="0,-0.09,0.855", dist="1.05", res="900", elev="-12"):
    # the reference camera sits below the head looking up (nostrils and the underside of the
    # nose show), so the comparison camera does too
    cmd = [sys.executable, os.path.join(ROOT, "tools", "review", "clay_preview.py"), prefix, centre,
           dist, "85", res] + plys + ["--views", ",".join(views), "--elev", elev]
    subprocess.run(cmd, check=True)


def fit(im, h):
    return im.resize((max(1, int(im.width * h / im.height)), h), Image.LANCZOS)


def labelled_row(items, h, out):
    ims = [fit(im, h) for im, _ in items]
    W = sum(i.width for i in ims) + 8 * (len(ims) - 1)
    sheet = Image.new("RGB", (W, h + 26), (22, 20, 18))
    x = 0
    d = ImageDraw.Draw(sheet)
    for im, (_, lab) in zip(ims, items):
        sheet.paste(im, (x, 26))
        d.text((x + 6, 6), lab, fill=(235, 225, 205), font=FONT)
        x += im.width + 8
    sheet.save(out)


def silhouette(im, dark_bg):
    g = np.asarray(im.convert("L"), float)
    return g > 60 if dark_bg else np.abs(g - np.median(g[:5, :])) > 14


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    a = ap.parse_args()
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    eyes = eye_beads(out)
    views = ["front", "threeq", "side"]
    skin = "@0.62,0.47,0.37"
    render(os.path.join(out, "hair"), [os.path.join(M, "head.ply") + skin, os.path.join(M, "hair.ply") + "@0.3,0.2,0.15",
                                       os.path.join(M, "sweater.ply") + "@0.55,0.4,0.18"] + eyes, views)
    render(os.path.join(out, "bald"), [os.path.join(M, "head.ply") + skin] + eyes, views)
    turn = Image.open(TURN).convert("RGB")
    for i, v in enumerate(views, 1):
        ref = turn.crop(REF_BOX[v])
        hair = Image.open(os.path.join(out, f"hair_{v}.png")).convert("RGB")
        bald = Image.open(os.path.join(out, f"bald_{v}.png")).convert("RGB")
        tag = " (mirrored)" if MIRROR[v] else ""
        if MIRROR[v]:
            hair, bald = ImageOps.mirror(hair), ImageOps.mirror(bald)
        labelled_row([(ref, f"REFERENCE {v}"), (hair, f"render {v}, with hair{tag}"),
                      (bald, f"render {v}, no hair{tag}")], 620, os.path.join(out, f"0{i}_{v}.png"))
    print("sheets in", out)


if __name__ == "__main__":
    main()
