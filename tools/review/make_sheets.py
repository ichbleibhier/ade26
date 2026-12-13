"""Compose labelled review sheets from renders.

  python tools/review/make_sheets.py SRC_DIR OUT_DIR

Builds whichever sheets have their source renders present:
  turnaround.png  (turn_front, turn_threeq, turn_side, turn_backq, turn_back)
  face_sheet.png  (face_front, face_threeq, face_side, eye, nose, mouth, ear, hair)
  material_sheet.png (mat_*)
  expression_sheet.png (expr_<name>.png)
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

BG = (22, 20, 18)
FG = (232, 222, 204)


def font(size):
    for f in ("georgia.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    return ImageFont.load_default()


def sheet(items, cols, cell_h, title, out):
    ims = []
    for path, label in items:
        im = Image.open(path).convert("RGB")
        w = int(im.width * cell_h / im.height)
        ims.append((im.resize((w, cell_h), Image.LANCZOS), label))
    rows = [ims[i:i + cols] for i in range(0, len(ims), cols)]
    pad, top, lab = 24, 90, 40
    W = max(sum(i.width for i, _ in r) + pad * (len(r) + 1) for r in rows)
    H = top + len(rows) * (cell_h + lab + pad) + pad
    S = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(S)
    d.text((pad, 26), title, fill=FG, font=font(40))
    y = top
    for r in rows:
        x = pad
        for im, label in r:
            S.paste(im, (x, y))
            d.text((x, y + cell_h + 6), label, fill=FG, font=font(24))
            x += im.width + pad
        y += cell_h + lab + pad
    S.save(out)
    print("wrote", out)


def main():
    src, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)

    def have(names):
        return [(os.path.join(src, n + ".png"), lab) for n, lab in names
                if os.path.exists(os.path.join(src, n + ".png"))]
    t = have([("turn_front", "Front"), ("turn_threeq", "Front three-quarter"), ("turn_side", "Side"),
              ("turn_backq", "Rear three-quarter"), ("turn_back", "Back")])
    if t:
        sheet(t, 5, 900, "ARTHUR — turnaround (neutral technical lighting, same camera)",
              os.path.join(out, "turnaround.png"))
    f = have([("face_front", "Front portrait"), ("face_threeq", "Three-quarter portrait"),
              ("face_side", "Side portrait"), ("eye", "Eye"), ("nose", "Nose"), ("mouth", "Mouth"),
              ("ear", "Ear"), ("hair", "Hair")])
    if f:
        sheet(f, 4, 520, "ARTHUR — facial detail", os.path.join(out, "face_sheet.png"))
    m = have([("mat_skin", "Clay skin"), ("mat_prints", "Fingerprints"), ("mat_hands", "Hands"),
              ("mat_sweater", "Sweater"), ("mat_suspender", "Suspenders"), ("mat_shorts", "Shorts"),
              ("mat_socks", "Socks"), ("mat_boots", "Boots")])
    if m:
        sheet(m, 4, 520, "ARTHUR — material detail", os.path.join(out, "material_sheet.png"))
    names = ["neutral", "determined", "exertion", "disappointed", "confused", "frustrated",
             "realization", "satisfied", "smile"]
    labels = ["1 Neutral exhaustion", "2 Quiet determination", "3 Physical exertion",
              "4 Disappointment", "5 Confusion", "6 Mild frustration", "7 Unexpected realization",
              "8 Restrained satisfaction", "9 Subtle genuine smile"]
    e = have([(f"expr_{n}", lab) for n, lab in zip(names, labels)])
    if e:
        sheet(e, 3, 560, "ARTHUR — expression library (replacement faces, same head)",
              os.path.join(out, "expression_sheet.png"))


if __name__ == "__main__":
    main()
