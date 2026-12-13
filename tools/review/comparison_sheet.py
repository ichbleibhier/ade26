"""Deliverable A: reference vs rejected v1 vs current model, matched framing, annotated.

  python tools/review/comparison_sheet.py OUT.png REF_FRONT REF_SIDE V1_FRONT V2_FRONT V2_SIDE
         --notes docs/comparison_notes.txt
"""
import argparse

from PIL import Image, ImageDraw, ImageFont

from compare import auto_box, fit

BG, FG, DIM = (22, 20, 18), (232, 222, 204), (170, 160, 145)


def font(n):
    for f in ("arial.ttf", "georgia.ttf"):
        try:
            return ImageFont.truetype(f, n)
        except OSError:
            pass
    return ImageFont.load_default()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("ref_front")
    ap.add_argument("ref_side")
    ap.add_argument("v1_front")
    ap.add_argument("v2_front")
    ap.add_argument("v2_side")
    ap.add_argument("--ref-front-box", default="50,25,540,880")
    ap.add_argument("--ref-side-box", default="120,15,420,880")
    ap.add_argument("--notes")
    a = ap.parse_args()
    H = 820
    box = lambda s: tuple(map(int, s.split(",")))  # noqa: E731
    cols = [
        ("Approved reference — front", fit(Image.open(a.ref_front).convert("RGB"), box(a.ref_front_box), H)),
        ("Rejected v1 — front", None),
        ("New v2 — front", None),
        ("Approved reference — side", fit(Image.open(a.ref_side).convert("RGB"), box(a.ref_side_box), H)),
        ("New v2 — side", None),
    ]
    for i, p in ((1, a.v1_front), (2, a.v2_front), (4, a.v2_side)):
        im = Image.open(p).convert("RGB")
        cols[i] = (cols[i][0], fit(im, auto_box(im), H))
    notes = open(a.notes, encoding="utf-8").read().splitlines() if a.notes else []
    pad = 26
    W = sum(c[1].width for c in cols) + pad * (len(cols) + 1)
    note_h = 34 * (len(notes) + 1)
    S = Image.new("RGB", (W, 110 + H + 60 + note_h), BG)
    d = ImageDraw.Draw(S)
    d.text((pad, 24), "ARTHUR — reference comparison (figures normalized to the same height)", fill=FG, font=font(38))
    x = pad
    for label, im in cols:
        S.paste(im, (x, 100))
        d.text((x, 100 + H + 10), label, fill=FG, font=font(24))
        x += im.width + pad
    y = 100 + H + 60
    for line in notes:
        d.text((pad, y), line, fill=DIM if line.startswith("  ") else FG, font=font(24))
        y += 34
    S.save(a.out)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
