"""Side-by-side + overlay comparison of the approved reference and a Blender render.

  python tools/review/compare.py REF.png RENDER.png OUT.png [--ref-box x0,y0,x1,y1]
         [--render-box x0,y0,x1,y1] [--label "text"]

Both images are cropped to the figure's bounding box (sole to hair tips) and scaled to
the same height, so proportions compare in normalized units (H = 1.0). Guide lines are
drawn at the reference landmark heights measured in docs/ARTHUR_REFERENCE_ANALYSIS.md.
"""
import argparse

import numpy as np
from PIL import Image, ImageDraw, ImageFont

# normalized heights from the top of the hair (0) to the boot sole (1)
GUIDES = {
    "crown": 0.06, "eyes": 0.13, "mouth": 0.22, "chin": 0.256, "shorts top": 0.44,
    "cuff": 0.5, "shorts hem": 0.74, "fingertips": 0.845, "boot top": 0.84,
}


def auto_box(im, bg_tol=0.1):
    """Bounding box of everything that differs from the corner background colour."""
    a = np.asarray(im.convert("RGB")).astype(float) / 255
    bg = np.median(np.concatenate([a[:8, :8].reshape(-1, 3), a[:8, -8:].reshape(-1, 3)]), 0)
    diff = np.abs(a - bg).max(-1)
    ys, xs = np.nonzero(diff > bg_tol)
    return xs.min(), ys.min(), xs.max(), ys.max()


def fit(im, box, h):
    c = im.crop(box)
    w = int(c.width * h / c.height)
    return c.resize((w, h), Image.LANCZOS)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ref")
    ap.add_argument("render")
    ap.add_argument("out")
    ap.add_argument("--ref-box")
    ap.add_argument("--render-box")
    ap.add_argument("--label", default="")
    ap.add_argument("--height", type=int, default=900)
    ap.add_argument("--guides", action="store_true")
    a = ap.parse_args()
    ref, ren = Image.open(a.ref).convert("RGB"), Image.open(a.render).convert("RGB")
    rb = tuple(map(int, a.ref_box.split(","))) if a.ref_box else auto_box(ref)
    nb = tuple(map(int, a.render_box.split(","))) if a.render_box else auto_box(ren)
    H = a.height
    r1, r2 = fit(ref, rb, H), fit(ren, nb, H)
    W = max(r1.width, r2.width)
    pad = 30
    sheet = Image.new("RGB", (W * 3 + pad * 4, H + 90), (24, 22, 20))
    d = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("arial.ttf", 22)
    except OSError:
        font = ImageFont.load_default()
    xs = [pad, pad * 2 + W, pad * 3 + 2 * W]
    sheet.paste(r1, (xs[0] + (W - r1.width) // 2, 60))
    sheet.paste(r2, (xs[1] + (W - r2.width) // 2, 60))
    a1 = Image.new("RGB", (W, H), (0, 0, 0))
    a1.paste(r1, ((W - r1.width) // 2, 0))
    a2 = Image.new("RGB", (W, H), (0, 0, 0))
    a2.paste(r2, ((W - r2.width) // 2, 0))
    sheet.paste(Image.blend(a1, a2, 0.5), (xs[2], 60))
    for x, t in zip(xs, ("APPROVED REFERENCE", "BLENDER RENDER", "50/50 OVERLAY")):
        d.text((x, 18), t, fill=(230, 220, 200), font=font)
    if a.guides:
        for name, y in GUIDES.items():
            yy = 60 + int(y * H)
            for x in xs:
                d.line([(x, yy), (x + W, yy)], fill=(120, 200, 255), width=1)
            d.text((xs[2] + W - 130, yy - 18), name, fill=(120, 200, 255), font=font)
    if a.label:
        d.text((pad, H + 62), a.label, fill=(200, 190, 170), font=font)
    sheet.save(a.out)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
