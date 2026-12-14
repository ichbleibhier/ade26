"""Comparison sheet: the bedside benchmark renders next to the owner's physical-miniature
references and the approved concept room (docs/reference/page04_img0.png).

  python tools/review/bench_compare.py RENDER_DIR OUT.png

The miniature refs live in docs/reference/miniature_refs/ (git-ignored, internal only), so the
sheet is a review artefact, not something to publish.
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def font(size):
    for f in ("C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def fit(im, w, h):
    """Cover-crop to w x h."""
    s = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))


def main():
    rd, outp = sys.argv[1], sys.argv[2]
    refs = [("Physical miniature ref: bed scene", "docs/reference/miniature_refs/ref_bed_scene.jpg"),
            ("Physical miniature ref: study", "docs/reference/miniature_refs/ref_miniature_study.jpg"),
            ("Physical miniature ref: room set", "docs/reference/miniature_refs/ref_red_room_set.jpg"),
            ("Approved concept: Arthur's room", "docs/reference/page04_img0.png")]
    ours = [("Benchmark: cinematic", "cine.png"), ("Benchmark: neutral light", "cine_neutral.png"),
            ("Close-up: mug", "macro_mug.png"), ("Close-up: table edge", "macro_table.png")]
    W, H, P, T = 760, 428, 16, 34
    sheet = Image.new("RGB", (P + 4 * (W + P), 70 + 2 * (H + T + P)), (24, 22, 20))
    d = ImageDraw.Draw(sheet)
    d.text((P, 18), "Bedside benchmark vs. physical miniature references (top) — renders (bottom)", font=font(28),
           fill=(230, 222, 205))
    for row, items, base in ((0, refs, ROOT), (1, ours, rd)):
        for i, (label, f) in enumerate(items):
            p = os.path.join(base, f)
            x, y = P + i * (W + P), 70 + row * (H + T + P)
            d.text((x, y), label, font=font(20), fill=(200, 190, 170))
            if os.path.exists(p):
                sheet.paste(fit(Image.open(p).convert("RGB"), W, H), (x, y + T))
            else:
                d.rectangle((x, y + T, x + W, y + T + H), outline=(90, 80, 70))
                d.text((x + 20, y + T + 20), "missing: " + f, font=font(18), fill=(160, 80, 60))
    sheet.save(outp)
    print("wrote", outp)


if __name__ == "__main__":
    main()
