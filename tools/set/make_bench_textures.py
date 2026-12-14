"""Printed-paper textures for the bedside craftsmanship benchmark (system Python + PIL).

  python tools/set/make_bench_textures.py

Writes assets/textures/bench/: wallpaper.png (seamless small-repeat print, faded olive/mustard,
slightly mis-registered like cheap rotary printing), note.png (handwritten workout note on
ruled paper), book_labels.png (paper spine labels, hand-lettered). All original, deterministic.
"""
import math
import os
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "assets", "textures", "bench")
R = random.Random(26)
HAND = "C:/Windows/Fonts/Inkfree.ttf"
SERIF = "C:/Windows/Fonts/Gabriola.ttf"


def font(path, px):
    try:
        return ImageFont.truetype(path, px)
    except OSError:
        return ImageFont.load_default()


def sprig(d, cx, cy, s, col, rot):
    """A small stylised leaf sprig: stem + 4 leaves + a berry (the repeat motif)."""
    ca, sa = math.cos(rot), math.sin(rot)

    def P(x, y):
        return (cx + (x * ca - y * sa) * s, cy + (x * sa + y * ca) * s)
    d.line([P(0, 0.9), P(0, -0.9)], fill=col, width=max(1, int(s * 0.09)))
    for y, side in ((0.45, 1), (0.0, -1), (-0.4, 1), (0.3, -1)):
        pts = [P(0, y), P(side * 0.35, y - 0.32), P(side * 0.62, y - 0.18), P(side * 0.3, y + 0.05)]
        d.polygon(pts, fill=col)
    d.ellipse([P(-0.13, -1.05)[0], P(-0.13, -1.05)[1], P(0.13, -0.8)[0], P(0.13, -0.8)[1]], fill=col)


def wallpaper(size=1024):
    ground = (118, 112, 80)
    img = Image.new("RGB", (size, size), ground)
    # fine vertical stripe in the ground (printed)
    d = ImageDraw.Draw(img)
    for x in range(0, size, 16):
        d.line([(x, 0), (x, size)], fill=(108, 102, 72), width=3)
    # two print plates, slightly mis-registered
    plate_a = Image.new("L", (size, size), 0)
    plate_b = Image.new("L", (size, size), 0)
    da, db = ImageDraw.Draw(plate_a), ImageDraw.Draw(plate_b)
    step = size // 4
    for j in range(4):
        for i in range(4):
            off = step // 2 if j % 2 else 0
            for dx in (-size, 0, size):
                cx, cy = i * step + off + dx, j * step + step // 2
                sprig(da, cx, cy, step * 0.24, 255, 0.3 if (i + j) % 2 else -0.3)
                db.ellipse([cx + step * 0.42 - 7, cy - step * 0.42 - 7, cx + step * 0.42 + 7, cy - step * 0.42 + 7], fill=255)
    plate_a = plate_a.filter(ImageFilter.GaussianBlur(0.8))
    ink_a = Image.new("RGB", (size, size), (70, 74, 50))
    ink_b = Image.new("RGB", (size, size), (150, 112, 52))
    # uneven ink coverage: print pressure varies
    press = Image.effect_noise((size // 8, size // 8), 40).resize((size, size), Image.BICUBIC)
    press = press.point(lambda v: int(min(255, max(0, (v - 60) * 1.6))))
    ma = ImageChops.multiply(plate_a, press.point(lambda v: 120 + v // 2))
    mb = ImageChops.multiply(ImageChops.offset(plate_b, 3, 2), press.point(lambda v: 110 + v // 2))
    img = Image.composite(ink_a, img, ma)
    img = Image.composite(ink_b, img, mb)
    # paper fibre speckle
    grain = Image.effect_noise((size, size), 18).convert("RGB")
    img = Image.blend(img, ImageChops.multiply(img, grain.point(lambda v: 200 + v // 4)), 0.35)
    return img


def note():
    W, H = 768, 1024
    img = Image.new("RGB", (W, H), (214, 204, 172))
    d = ImageDraw.Draw(img)
    for y in range(150, H - 40, 52):
        d.line([(30, y), (W - 30, y)], fill=(150, 160, 170), width=2)
    d.line([(110, 0), (110, H)], fill=(178, 120, 110), width=2)
    f = font(HAND, 46)
    f2 = font(HAND, 40)
    lines = [("WEEK 3", f), ("Mon  curls 3x5  (arm hurt)", f2), ("Tue  rest", f2), ("Wed  curls 3x5  push-up x2", f2),
             ("Thu  -", f2), ("Fri  curls 3x6 !", f2), ("Sat  bench? too heavy", f2), ("Sun  1 pebble", f2),
             ("", f2), ("keep going", f)]
    y = 98
    for t, ff in lines:
        x = 130 + R.randint(-6, 6)
        d.text((x, y + R.randint(-3, 3)), t, font=ff, fill=(58, 56, 64))
        y += 52
    d.line([(140, y - 2), (400, y - 7)], fill=(58, 56, 64), width=3)   # underline "keep going"
    # coffee ring
    for r in range(60, 66):
        d.ellipse([520 - r, 760 - r, 520 + r, 760 + r], outline=(160, 120, 76))
    img = img.filter(ImageFilter.GaussianBlur(0.6))
    return img


def labels():
    W, H = 1024, 256
    img = Image.new("RGB", (W, H), (200, 188, 152))
    d = ImageDraw.Draw(img)
    f = font(SERIF, 64)
    for i, t in enumerate(["Strength", "Iron Will", "Atlas Method", "Diary 1987"]):
        x0 = i * 256
        d.rectangle([x0 + 6, 6, x0 + 250, 250], outline=(90, 70, 50), width=4)
        d.text((x0 + 22, 92), t, font=f, fill=(60, 44, 32))
    return img.filter(ImageFilter.GaussianBlur(0.5))


def main():
    os.makedirs(OUT, exist_ok=True)
    wallpaper().save(os.path.join(OUT, "wallpaper.png"))
    note().save(os.path.join(OUT, "note.png"))
    labels().save(os.path.join(OUT, "book_labels.png"))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
