"""Generate the apartment set's painted paper textures (original artwork, no copyrighted images).

  python tools/set/make_set_textures.py      (system Python 3.12 with Pillow + numpy)

Writes assets/textures/apartment/poster_strongman.png and calendar_x.png.
Deterministic (seeded).
"""
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "assets", "textures", "apartment")
INK = (52, 36, 26)
FONTS = "C:/Windows/Fonts/"


def font(names, size):
    for n in names:
        try:
            return ImageFont.truetype(FONTS + n, size)
        except OSError:
            continue
    return ImageFont.load_default()


def paper(w, h, rng, base=(214, 196, 150)):
    n = np.random.default_rng(26)
    a = n.normal(0, 1, (h // 8 + 1, w // 8 + 1)).astype(np.float32)
    big = np.array(Image.fromarray(((a - a.min()) / (np.ptp(a)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC),
                   dtype=np.float32) / 255.0
    fine = n.normal(0, 1, (h, w)).astype(np.float32) * 0.03
    img = np.zeros((h, w, 3), np.float32)
    for i in range(3):
        img[..., i] = base[i] * (0.86 + 0.22 * big + fine)
    # darker, browner edges (foxing)
    yy, xx = np.mgrid[0:h, 0:w]
    edge = np.minimum.reduce([xx, w - 1 - xx, yy, h - 1 - yy]).astype(np.float32) / (0.12 * min(w, h))
    edge = np.clip(1 - edge, 0, 1) ** 2
    img *= (1 - 0.35 * edge)[..., None] * np.array([1.0, 0.94, 0.82])[None, None, :] ** edge[..., None]
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


def halftone(tone, cell=7, angle=35, ink=INK, base=None):
    """tone: float array 0 (paper) .. 1 (full ink). Returns an RGB image printed as a rotated dot screen."""
    h, w = tone.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    a = math.radians(angle)
    u = (xx * math.cos(a) + yy * math.sin(a)) / cell
    v = (-xx * math.sin(a) + yy * math.cos(a)) / cell
    d = np.hypot(u - np.round(u), v - np.round(v)) * 2.0          # 0 centre .. ~1 corner
    dots = np.clip((np.sqrt(tone) * 0.95 - d) * 6.0 + 0.5, 0, 1)   # dot radius grows with tone
    return dots


def poster():
    W, H = 600, 780
    rng = random.Random(26)
    im = paper(W, H, rng)
    d = ImageDraw.Draw(im)
    d.rectangle((18, 18, W - 18, H - 18), outline=INK, width=5)
    d.rectangle((30, 30, W - 30, H - 30), outline=INK, width=2)
    # title band
    d.rectangle((30, 30, W - 30, 150), fill=INK)
    f1 = font(["impact.ttf", "arialbd.ttf"], 66)
    f2 = font(["georgiab.ttf", "timesbd.ttf"], 26)
    d.text((W // 2, 80), "IRON & WILL", font=f1, fill=(222, 204, 160), anchor="mm")
    d.text((W // 2, 126), "BUILD THE MAN WITHIN", font=f2, fill=(222, 204, 160), anchor="mm")
    # strongman silhouette: double biceps pose, bold simple shapes
    s = Image.new("L", (W * 2, H * 2), 0)
    m = ImageDraw.Draw(s)
    cx, k = W, 2

    def P(x, y):
        return (cx + x * k, y * k)

    def ell(x0, y0, x1, y1):
        m.ellipse((cx + x0 * k, y0 * k, cx + x1 * k, y1 * k), fill=255)

    def poly(pts):
        m.polygon([P(*p) for p in pts], fill=255)

    def limb(p0, p1, w0, w1):
        a0, a1 = P(*p0), P(*p1)
        ang = math.atan2(a1[1] - a0[1], a1[0] - a0[0]) + math.pi / 2
        c, sn = math.cos(ang), math.sin(ang)
        m.polygon([(a0[0] + c * w0 * k, a0[1] + sn * w0 * k), (a1[0] + c * w1 * k, a1[1] + sn * w1 * k),
                   (a1[0] - c * w1 * k, a1[1] - sn * w1 * k), (a0[0] - c * w0 * k, a0[1] - sn * w0 * k)], fill=255)
        for p, w in ((a0, w0), (a1, w1)):
            m.ellipse((p[0] - w * k, p[1] - w * k, p[0] + w * k, p[1] + w * k), fill=255)

    ell(-34, 190, 34, 268)                                   # head
    poly([(-24, 255), (24, 255), (34, 305), (-34, 305)])     # neck
    poly([(-128, 296), (128, 296), (92, 460), (46, 560), (-46, 560), (-92, 460)])   # chest + waist (V)
    ell(-160, 270, -86, 336)                                 # deltoids
    ell(86, 270, 160, 336)
    limb((-130, 305), (-196, 345), 38, 30)                   # upper arms out
    limb((130, 305), (196, 345), 38, 30)
    ell(-236, 318, -156, 382)                                # biceps peaks
    ell(156, 318, 236, 382)
    limb((-196, 345), (-190, 245), 28, 24)                   # forearms up
    limb((196, 345), (190, 245), 28, 24)
    ell(-214, 200, -166, 262)                                # fists
    ell(166, 200, 214, 262)
    limb((-34, 548), (-60, 630), 52, 34)                     # legs
    limb((34, 548), (60, 630), 52, 34)
    limb((-60, 630), (-66, 690), 30, 22)
    limb((60, 630), (66, 690), 30, 22)
    poly([(-112, 686), (-30, 686), (-30, 702), (-112, 702)])
    poly([(30, 686), (112, 686), (112, 702), (30, 702)])
    s = s.resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.8))
    # printed look: figure tone = shading gradient + muscle lines, rendered as a halftone dot screen
    sil = np.array(s, np.float32) / 255.0
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    light = np.clip(0.55 + 0.45 * ((xx - W * 0.35) / W) + 0.25 * ((yy - H * 0.3) / H), 0.35, 1.0)   # lit from upper left
    shade = Image.new("L", (W, H), 0)
    dd = ImageDraw.Draw(shade)
    for (x0, y0, x1, y1) in ((-30, 330, -4, 372), (30, 330, 4, 372), (-4, 380, -4, 520), (4, 380, 4, 520),
                             (-52, 410, -8, 420), (52, 410, 8, 420), (-48, 450, -8, 460), (48, 450, 8, 460),
                             (-200, 330, -178, 352), (200, 330, 178, 352)):
        dd.line((W // 2 + x0, y0, W // 2 + x1, y1), fill=170, width=5)
    sh = np.array(shade.filter(ImageFilter.GaussianBlur(1.5)), np.float32) / 255.0
    tone = np.clip(sil * (0.45 + 0.55 * light) - sh * 0.6, 0, 1)
    dots = halftone(tone, cell=6.0, angle=40)
    dots = np.maximum(dots * (sil > 0.02), 0)
    base = np.array(im, np.float32)
    inkc = np.array(INK, np.float32)
    # slight misregistration of a second, warm ink under the key ink
    warm = halftone(np.roll(tone * 0.8, (2, 3), (0, 1)), cell=6.0, angle=15)
    base = base * (1 - 0.35 * warm[..., None] * (sil[..., None] > 0.02)) + (np.array([150, 70, 40], np.float32) - base) * 0.0
    out = base * (1 - dots[..., None]) + inkc * dots[..., None]
    im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    f3 = font(["georgiab.ttf", "timesbd.ttf"], 24)
    d.text((W // 2, H - 52), "STRONGER EVERY DAY", font=f3, fill=INK, anchor="mm")
    # tear and stain marks
    st = Image.new("L", (W, H), 0)
    sd = ImageDraw.Draw(st)
    for _ in range(9):
        x, y, r = rng.randint(40, W - 40), rng.randint(60, H - 60), rng.randint(20, 80)
        sd.ellipse((x - r, y - r, x + r, y + r), fill=rng.randint(15, 45))
    st = st.filter(ImageFilter.GaussianBlur(24))
    a = np.array(im, np.float32) * (1 - np.array(st, np.float32)[..., None] / 255.0 * np.array([0.5, 0.8, 1.2]))
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(os.path.join(OUT, "poster_strongman.png"))


def calendar():
    W, H = 800, 640
    rng = random.Random(9)
    im = paper(W, H, rng, base=(226, 214, 184))
    d = ImageDraw.Draw(im)
    f1 = font(["georgiab.ttf", "timesbd.ttf"], 40)
    f2 = font(["segoepr.ttf", "arial.ttf"], 22)
    d.text((W // 2, 40), "MARCH", font=f1, fill=INK, anchor="mm")
    x0, y0, cw, ch = 40, 100, 102, 90
    for i, n in enumerate("MTWTFSS"):
        d.text((x0 + i * cw + cw // 2, y0 - 14), n, font=f2, fill=INK, anchor="mm")
    for r in range(6):
        for c in range(7):
            n = r * 7 + c - 2     # month starts on a Wednesday
            x, y = x0 + c * cw, y0 + r * ch
            if r < 5 or c < 1:
                d.rectangle((x, y, x + cw, y + ch), outline=INK, width=2)
            if 1 <= n <= 31:
                d.text((x + 8, y + 5), str(n), font=f2, fill=INK)
                if n <= 24:   # hand-drawn X, slightly different every time
                    j = lambda: rng.randint(-5, 5)
                    p = 14
                    d.line((x + p + j(), y + 28 + j(), x + cw - p + j(), y + ch - 8 + j()), fill=(88, 86, 84), width=4)
                    d.line((x + cw - p + j(), y + 28 + j(), x + p + j(), y + ch - 8 + j()), fill=(88, 86, 84), width=4)
    Image.fromarray(np.clip(np.array(im), 0, 255).astype(np.uint8)).save(os.path.join(OUT, "calendar_x.png"))


def photo(name, kind):
    W, H = 480, 600
    rng = random.Random(len(name))
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    bg = 0.55 + 0.25 * (yy / H) + 0.1 * np.sin(xx / 40.0)
    im = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(im)
    d.ellipse((150, 130, 330, 330), fill=255)
    d.polygon([(40, H), (110, 400), (370, 400), (440, H)], fill=255)
    if kind == "b":
        d.ellipse((160, 90, 320, 250), fill=255)
        d.pieslice((120, 60, 360, 280), 180, 360, fill=255)   # hair / hat
    sil = np.array(im.filter(ImageFilter.GaussianBlur(5)), np.float32) / 255.0
    tone = np.clip(0.32 * bg * (1 - sil) + (0.62 + 0.25 * np.sin(yy / 30.0)) * sil * 0.9, 0, 1)
    dots = halftone(1 - tone, cell=3.5, angle=45)
    paper_im = np.array(paper(W, H, rng, base=(222, 204, 160)), np.float32)
    out = paper_im * (1 - dots[..., None]) + np.array([60, 44, 34], np.float32) * dots[..., None]
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(os.path.join(OUT, name))


if __name__ == "__main__":
    photo("photo_a.png", "a")
    photo("photo_b.png", "b")
    os.makedirs(OUT, exist_ok=True)
    poster()
    calendar()
    print("wrote", OUT)
