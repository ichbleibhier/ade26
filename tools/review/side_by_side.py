"""Side-by-side of a reference and a render, scaled to the same height, with labels.

  python tools/review/side_by_side.py REF RENDER OUT [--label TEXT] [--ref-label TEXT]
"""
import argparse

from PIL import Image, ImageDraw, ImageFont


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ref")
    ap.add_argument("render")
    ap.add_argument("out")
    ap.add_argument("--label", default="render")
    ap.add_argument("--ref-label", default="reference")
    ap.add_argument("--height", type=int, default=640)
    a = ap.parse_args()
    ims = []
    for p in (a.ref, a.render):
        im = Image.open(p).convert("RGB")
        w = round(im.width * a.height / im.height)
        ims.append(im.resize((w, a.height), Image.LANCZOS))
    bar, gap = 28, 8
    W = ims[0].width + ims[1].width + gap
    sheet = Image.new("RGB", (W, a.height + bar), (20, 20, 20))
    try:
        font = ImageFont.truetype("arial.ttf", 16)
    except OSError:
        font = ImageFont.load_default()
    d = ImageDraw.Draw(sheet)
    x = 0
    for im, lab in zip(ims, (a.ref_label, a.label)):
        sheet.paste(im, (x, bar))
        d.text((x + 8, 5), lab, fill=(230, 230, 230), font=font)
        x += im.width + gap
    sheet.save(a.out)
    print("wrote", a.out, sheet.size)


if __name__ == "__main__":
    main()
