"""Full-figure review sheets against the approved turnaround (owner: bring the whole body
into the review loop).

    python tools/review/body_compare.py OUT_DIR

Renders every Arthur part as neutral Workbench clay with flat per-material colours (one
Blender job per view set, under the machine-wide render lock) and lays the renders next to
the matching reference crops (renders/arthur/refcrops/ref_<view>.png, cut from
docs/reference/page01_img0.png). 3/4 and side renders are mirrored to face the same way
as the reference (labelled). Writes:
  11_body_front.png 12_body_threeq.png 13_body_side.png 14_body_back.png
  15_body_overlay.png   front silhouette: reference mask vs render, scaled by height
  16_hands.png 17_boots.png 18_clothing.png   close-ups next to reference crops
Nothing is scored.
"""
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "review"))
import head_compare  # noqa: E402

M = os.path.join(ROOT, "assets", "meshes", "arthur")
CROPS = os.path.join(ROOT, "renders", "arthur", "refcrops")
PREVIEW = os.path.join(ROOT, "tools", "review", "clay_preview.py")
FONT = ImageFont.load_default()
COL = {"body_skin": "0.62,0.47,0.37", "head": "0.62,0.47,0.37", "sweater": "0.62,0.46,0.2",
       "shorts": "0.24,0.19,0.15", "socks": "0.86,0.83,0.76", "boots": "0.14,0.1,0.08", "hair": "0.3,0.2,0.15",
       "suspenders": "0.16,0.12,0.09"}
MIRROR = {"front": False, "threeq": True, "side": True, "back": False}


def preview(prefix, plys, views, centre, dist, res, elev=-3, flat=False):
    subprocess.run([sys.executable, PREVIEW, prefix, ",".join(map(str, centre)), str(dist), "85", str(res)] +
                   plys + ["--views", ",".join(views), "--elev", str(elev)] + (["--flat"] if flat else []),
                   check=True)


def labelled(items, h, out, title=None):
    ims = [im.resize((max(1, int(im.width * h / im.height)), h), Image.LANCZOS) for im, _ in items]
    W = sum(i.width for i in ims) + 10 * (len(ims) - 1)
    top = 26 + (22 if title else 0)
    sheet = Image.new("RGB", (W, h + top), (22, 20, 18))
    d = ImageDraw.Draw(sheet)
    if title:
        d.text((6, 6), title, fill=(255, 240, 200), font=FONT)
    x = 0
    for im, (_, lab) in zip(ims, items):
        sheet.paste(im, (x, top))
        d.text((x + 6, top - 20), lab, fill=(235, 225, 205), font=FONT)
        x += im.width + 10
    sheet.save(out)


def trim(im, bg_thresh=30):
    """Crop a render to the figure's bounding box (plus a margin)."""
    a = np.asarray(im.convert("RGB"), float)
    bg = a[2, 2]
    m = np.abs(a - bg).sum(2) > bg_thresh
    ys, xs = np.nonzero(m)
    pad = 20
    return im.crop((max(xs.min() - pad, 0), max(ys.min() - pad, 0),
                    min(xs.max() + pad, im.width), min(ys.max() + pad, im.height))), m


def main():
    out = os.path.abspath(sys.argv[1])
    os.makedirs(out, exist_ok=True)
    eyes = head_compare.eye_beads(out)
    parts = [os.path.join(M, f"{n}.ply") + "@" + c for n, c in COL.items()]
    plys = parts + eyes
    views = ["front", "threeq", "side", "back"]
    preview(os.path.join(out, "body"), plys, views, (0, 0, 0.5), 2.9, 1400)
    for i, v in enumerate(views, 11):
        ref = Image.open(os.path.join(CROPS, f"ref_{v}.png")).convert("RGB")
        r, _ = trim(Image.open(os.path.join(out, f"body_{v}.png")).convert("RGB"))
        tag = " (mirrored)" if MIRROR[v] else ""
        if MIRROR[v]:
            r = ImageOps.mirror(r)
        labelled([(ref, f"REFERENCE {v}"), (r, f"render {v}{tag}")], 1000, os.path.join(out, f"{i}_body_{v}.png"),
                 f"Full figure, {v}: untextured clay, flat colours per material")

    # 15: front silhouette overlay, both scaled to the same figure height, feet aligned
    preview(os.path.join(out, "bodyid"), [p.split("@")[0] + "@1,1,1" for p in parts] +
            [e.split("@")[0] + "@1,1,1" for e in eyes], ["front"], (0, 0, 0.5), 2.9, 1400, flat=True)
    _, mm = trim(Image.open(os.path.join(out, "bodyid_front.png")).convert("RGB"))
    rm = np.asarray(Image.open(os.path.join(CROPS, "masks", "mask_front.png")).convert("L")) > 127

    def norm_mask(m, H=1100):
        ys, xs = np.nonzero(m)
        c = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        s = H / c.shape[0]
        im = Image.fromarray((c * 255).astype(np.uint8)).resize((max(1, int(c.shape[1] * s)), H), Image.NEAREST)
        return np.asarray(im) > 127
    a, b = norm_mask(rm), norm_mask(mm)
    W = max(a.shape[1], b.shape[1]) + 40
    canvas = np.zeros((1100, W, 3), np.uint8) + 25
    ox_a, ox_b = (W - a.shape[1]) // 2, (W - b.shape[1]) // 2
    A = np.zeros((1100, W), bool); A[:, ox_a:ox_a + a.shape[1]] = a
    B = np.zeros((1100, W), bool); B[:, ox_b:ox_b + b.shape[1]] = b
    canvas[A & ~B] = (40, 170, 200)
    canvas[B & ~A] = (200, 50, 160)
    canvas[A & B] = (200, 200, 200)
    labelled([(Image.fromarray(canvas), "front silhouette, same height, centred: grey both, cyan ref only, magenta render only")],
             1000, os.path.join(out, "15_body_overlay.png"),
             "Body silhouette, front (scaled so the figures are the same height; feet and crown aligned)")

    # 16-18: close-ups (reference crops upscaled from the 200 px turnaround)
    ref_f = Image.open(os.path.join(CROPS, "ref_front.png")).convert("RGB")
    ref_s = Image.open(os.path.join(CROPS, "ref_side.png")).convert("RGB")
    preview(os.path.join(out, "hands"), plys, ["front", "threeq"], (0, -0.05, 0.42), 1.25, 1200)
    labelled([(ref_f.crop((20, 160, 190, 235)), "REFERENCE front, hands"),
              (Image.open(os.path.join(out, "hands_front.png")).convert("RGB").crop((0, 300, 1200, 900)), "render front"),
              (ImageOps.mirror(Image.open(os.path.join(out, "hands_threeq.png")).convert("RGB")).crop((0, 300, 1200, 900)),
               "render 3/4 (mirrored)")], 600, os.path.join(out, "16_hands.png"), "Hands and arms")
    preview(os.path.join(out, "boots"), plys, ["front", "side"], (0, -0.02, 0.1), 0.9, 1200)
    labelled([(ref_f.crop((40, 235, 170, 294)), "REFERENCE front, boots"),
              (Image.open(os.path.join(out, "boots_front.png")).convert("RGB").crop((0, 250, 1200, 950)), "render front"),
              (ref_s.crop((10, 235, 140, 294)), "REFERENCE side"),
              (ImageOps.mirror(Image.open(os.path.join(out, "boots_side.png")).convert("RGB")).crop((0, 250, 1200, 950)),
               "render side (mirrored)")], 520, os.path.join(out, "17_boots.png"), "Boots and socks")
    preview(os.path.join(out, "cloth"), plys, ["front", "back"], (0, 0, 0.56), 1.3, 1200)
    ref_b = Image.open(os.path.join(CROPS, "ref_back.png")).convert("RGB")
    labelled([(ref_f.crop((30, 70, 180, 245)), "REFERENCE front, clothing"),
              (Image.open(os.path.join(out, "cloth_front.png")).convert("RGB"), "render front"),
              (ref_b.crop((20, 70, 170, 245)), "REFERENCE back"),
              (Image.open(os.path.join(out, "cloth_back.png")).convert("RGB"), "render back")],
             700, os.path.join(out, "18_clothing.png"), "Sweater, suspenders, shorts")
    print("body sheets in", out)


if __name__ == "__main__":
    main()
