"""V3 benchmark textures (seamless, deterministic), written to assets/textures/bench_v3/.

  python tools/set/make_bench_v3_textures.py

* knit_height.png / knit_color.png: stockinette knit, every stitch two leaning loops of
  twisted 2-ply yarn. The height map drives real geometric displacement on the throw, so the
  stitches are modelled rather than painted. Colour is a striped, heathered hand-knit
  (tobacco / muted mustard / dusty cream), with uneven per-stitch tension and yarn colour.
* rain_height.png: drops and running streaks on the window glass. It drives a normal map,
  so the glass refracts.
* book_covers.png: an atlas of individually designed book covers and spines (Arthur's titles).
* jar_label.png: a hand-written paper label for the pebble jar.
* matchbox.png: the matchbox wedged under the short table leg.
"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "assets", "textures", "bench_v3")
RNG = np.random.default_rng(2626)


def font(names, size):
    for n in names:
        p = os.path.join("C:/Windows/Fonts", n)
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def seg_dist(px, py, ax, ay, bx, by):
    """Distance from points to segment a-b and the position t along it."""
    vx, vy = bx - ax, by - ay
    L2 = vx * vx + vy * vy
    t = np.clip(((px - ax) * vx + (py - ay) * vy) / L2, 0.0, 1.0)
    dx, dy = px - (ax + t * vx), py - (ay + t * vy)
    return np.sqrt(dx * dx + dy * dy), t


def knit(res=2048, nx=16, ny=20):
    """Stockinette. The tile holds nx x ny stitches. Each stitch cell is [0,1)^2 with its V
    opening upward; the loops overlap into the neighbouring rows, as real knitting does."""
    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32)
    U = xx / res * nx
    V = yy / res * ny
    ci, cj = np.floor(U).astype(int), np.floor(V).astype(int)
    h = np.zeros((res, res), np.float32)
    tension = RNG.normal(0, 1, (ny, nx)).astype(np.float32)      # per-stitch irregularity, periodic
    lean = RNG.normal(0, 1, (ny, nx)).astype(np.float32)
    shade = np.zeros((res, res), np.float32)
    r = 0.27
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            si, sj = (ci + di) % nx, (cj + dj) % ny
            ox, oy = ci + di, cj + dj
            ten = tension[sj, si] * 0.03
            ln = lean[sj, si] * 0.03
            for side in (-1, 1):
                # a loop: from the bottom of the V up to the top corner, leaning outwards
                ax, ay = ox + 0.5 + side * 0.06, oy + 1.05 + ten
                bx, by = ox + 0.5 + side * (0.36 + ln), oy - 0.12 - ten
                d, t = seg_dist(U, V, ax, ay, bx, by)
                prof = np.sqrt(np.clip(1.0 - (d / r) ** 2, 0, 1))
                # 2-ply twist: diagonal striations along the yarn
                ang = (t * 5.0 + side * d / r * 0.7) * 2 * math.pi
                prof = prof * (0.92 + 0.08 * np.cos(ang))
                # the loop dives under the row above at its top end
                prof = prof * (0.55 + 0.45 * np.clip(t * 1.6, 0, 1))
                mask = prof > h
                h = np.where(mask, prof, h)
                shade = np.where(mask, (sj * 131 + si * 17 + side) % 97 / 97.0, shade)
    # fibre fuzz
    fz = RNG.normal(0, 1, (res, res)).astype(np.float32)
    fz = np.array(Image.fromarray(((fz * 0.5 + 0.5).clip(0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8)),
                  np.float32) / 255
    h = np.clip(h * 0.94 + (fz - 0.5) * 0.08, 0, 1)
    Image.fromarray((h * 65535).astype(np.uint16)).save(os.path.join(OUT, "knit_height.png"))
    # colour: stripes by row, heathered yarn, per-stitch tone
    rows = cj % ny
    pal = np.array([[92, 62, 38], [150, 116, 54], [176, 160, 128]], np.float32) / 255   # tobacco, mustard, cream
    band = np.select([rows < 8, rows < 13, rows < 16], [0, 1, 2], 0)
    base = pal[band]
    heather = (RNG.random((res, res)) < 0.12)[..., None]
    base = np.where(heather, base * 0.72, base)
    base = base * (0.9 + 0.2 * shade[..., None])
    ao = (0.35 + 0.65 * h)[..., None]
    col = np.clip(base * ao, 0, 1)
    Image.fromarray((col ** (1 / 1.0) * 255).astype(np.uint8)).save(os.path.join(OUT, "knit_color.png"))


def rain(res=1024):
    """Static drops plus a few running streaks with a trail of beads (seamless-ish, used once)."""
    h = np.zeros((res, res), np.float32)
    yy, xx = np.mgrid[0:res, 0:res].astype(np.float32)
    rr = np.random.default_rng(7)
    for _ in range(520):                                 # small beads
        cx, cy, r = rr.uniform(0, res), rr.uniform(0, res), rr.uniform(2.0, 7.0)
        x0, x1, y0, y1 = int(max(cx - r - 2, 0)), int(min(cx + r + 2, res)), int(max(cy - r * 1.3 - 2, 0)), int(min(cy + r * 1.3 + 2, res))
        d = ((xx[y0:y1, x0:x1] - cx) / r) ** 2 + ((yy[y0:y1, x0:x1] - cy) / (r * 1.2)) ** 2
        h[y0:y1, x0:x1] = np.maximum(h[y0:y1, x0:x1], np.sqrt(np.clip(1 - d, 0, 1)))
    for _ in range(14):                                  # running streaks
        x = rr.uniform(0, res)
        y = rr.uniform(-200, res * 0.4)
        w = rr.uniform(2.0, 4.0)
        while y < res:
            x += rr.normal(0, 0.8)
            y0, y1 = int(max(y, 0)), int(min(y + 3, res))
            x0, x1 = int(max(x - w - 1, 0)), int(min(x + w + 1, res))
            if y1 > y0 and x1 > x0:
                d = np.abs(xx[y0:y1, x0:x1] - x) / w
                h[y0:y1, x0:x1] = np.maximum(h[y0:y1, x0:x1], 0.6 * np.sqrt(np.clip(1 - d * d, 0, 1)))
            if rr.random() < 0.02:                       # a bead left behind
                r = w * 1.6
                ys, xs = int(y), int(x)
                yb0, yb1, xb0, xb1 = max(ys - 8, 0), min(ys + 8, res), max(xs - 8, 0), min(xs + 8, res)
                d = ((xx[yb0:yb1, xb0:xb1] - x) / r) ** 2 + ((yy[yb0:yb1, xb0:xb1] - y) / r) ** 2
                h[yb0:yb1, xb0:xb1] = np.maximum(h[yb0:yb1, xb0:xb1], np.sqrt(np.clip(1 - d, 0, 1)))
            y += 3
    Image.fromarray((h * 65535).astype(np.uint16)).save(os.path.join(OUT, "rain_height.png"))


BOOKS = [  # (title, sub, cover rgb, ink rgb, style)
    ("IRON WILL", "a manual of patience", (58, 40, 30), (196, 170, 110), "serif"),
    ("THE STRONG MAN'S\nHANDBOOK", "vol. II", (54, 58, 46), (200, 186, 150), "slab"),
    ("COLLECTING\nSMALL THINGS", "", (110, 84, 48), (40, 30, 20), "serif"),
    ("ATLAS METHOD", "15 minutes a day", (36, 40, 46), (170, 160, 130), "sans"),
    ("DIARY", "1987 —", (96, 34, 26), (200, 170, 100), "script"),
    ("SMALL\nIMPROVEMENTS", "", (150, 132, 96), (60, 44, 30), "slab"),
    ("ON PERSISTENCE", "", (70, 50, 36), (190, 160, 100), "serif"),
    ("FERROUS\nMETALS", "an introduction", (60, 66, 70), (200, 196, 176), "sans"),
]


def book_atlas():
    """Each book gets a 512 x 768 cover and a 128 x 768 spine, laid out in one atlas row
    (spine | cover) per book: 640 x 768 per book, 4 x 2 grid -> 2560 x 1536."""
    W, H, SP = 512, 768, 128
    atlas = Image.new("RGB", (4 * (W + SP), 2 * H))
    fonts = {"serif": ["georgiab.ttf", "timesbd.ttf"], "slab": ["rockb.ttf", "georgiab.ttf"], "sans": ["arialbd.ttf"],
             "script": ["Gabriola.ttf", "segoesc.ttf"]}
    rr = np.random.default_rng(11)
    for k, (title, sub, cov, ink, style) in enumerate(BOOKS):
        tile = Image.new("RGB", (W + SP, H), cov)
        px = np.array(tile, np.float32)
        # cloth weave + fading + handling grime toward the edges where fingers hold it
        n = rr.normal(0, 1, (H, W + SP)).astype(np.float32)
        weave = (np.sin(np.arange(W + SP) * 2.1)[None, :] * np.sin(np.arange(H) * 2.1)[:, None]) * 5
        yy, xx = np.mgrid[0:H, 0:W + SP].astype(np.float32)
        fade = 1.0 + 0.10 * np.exp(-((xx - (SP + W * 0.3)) ** 2 + (yy - H * 0.3) ** 2) / (2 * 220 ** 2))   # sun-faded patch
        edge = np.minimum.reduce([xx - SP, W + SP - 1 - xx, yy, H - 1 - yy])
        grime = np.clip(1 - edge / 60, 0, 1) * 0.35
        spine_wear = np.clip(1 - np.abs(xx - SP) / 10, 0, 1) * 0.25          # hinge rubbed pale
        px = px * fade[..., None] * (1 - grime[..., None]) + n[..., None] * 4 + weave[..., None]
        px = px + spine_wear[..., None] * 90
        tile = Image.fromarray(np.clip(px, 0, 255).astype(np.uint8))
        d = ImageDraw.Draw(tile)
        size = 60
        while True:                                     # shrink until the title fits the cover
            f = font(fonts[style], size)
            bb = d.multiline_textbbox((0, 0), title, font=f, align="center")
            if bb[2] - bb[0] < W - 110 or size < 24:
                break
            size -= 4
        fs = font(fonts[style], 30)
        # cover: title block, a rule, a small device
        tw = d.multiline_textbbox((0, 0), title, font=f, align="center")
        cx = SP + W // 2
        d.multiline_text((cx - (tw[2] - tw[0]) // 2, 150), title, font=f, fill=ink, align="center", spacing=8)
        d.line([(SP + 90, 130), (SP + W - 90, 130)], fill=ink, width=3)
        if sub:
            sw = d.textbbox((0, 0), sub, font=fs)
            d.text((cx - (sw[2] - sw[0]) // 2, 150 + (tw[3] - tw[1]) + 30), sub, font=fs, fill=ink)
        d.ellipse([cx - 26, 560, cx + 26, 612], outline=ink, width=3)
        # spine: title rotated, two bands
        sp = Image.new("RGBA", (H, SP), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sp)
        st = title.replace("\n", " ")
        size = 44
        while True:
            ff = font(fonts[style], size)
            bw = sd.textbbox((0, 0), st, font=ff)
            if bw[2] - bw[0] < H - 160 or size < 18:
                break
            size -= 2
        sd.text(((H - (bw[2] - bw[0])) // 2, (SP - (bw[3] - bw[1])) // 2 - 6), st, font=ff, fill=ink + (255,))
        sp = sp.rotate(90, expand=True)
        tile.paste(sp, (0, 0), sp)
        d.line([(8, 60), (SP - 8, 60)], fill=ink, width=4)
        d.line([(8, H - 60), (SP - 8, H - 60)], fill=ink, width=4)
        # ink worn off where rubbed
        a = np.array(tile, np.float32)
        wear = rr.random((H, W + SP)) < 0.06
        a[wear] = a[wear] * 0.6 + np.array(cov, np.float32) * 0.4
        tile = Image.fromarray(a.astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6))
        atlas.paste(tile, ((k % 4) * (W + SP), (k // 4) * H))
    atlas.save(os.path.join(OUT, "book_covers.png"))


def jar_label():
    im = Image.new("RGB", (512, 256), (198, 182, 140))
    d = ImageDraw.Draw(im)
    f = font(["Inkfree.ttf", "segoepr.ttf"], 70)
    d.rectangle([10, 10, 501, 245], outline=(120, 96, 60), width=4)
    d.text((40, 40), "IRON  No.3", font=f, fill=(40, 34, 30))
    d.text((60, 140), "1986 - 87", font=font(["Inkfree.ttf"], 52), fill=(60, 50, 40))
    a = np.array(im, np.float32) * (0.92 + 0.08 * np.random.default_rng(3).random((256, 512, 1)))
    Image.fromarray(a.astype(np.uint8)).save(os.path.join(OUT, "jar_label.png"))


def matchbox():
    im = Image.new("RGB", (512, 320), (150, 40, 30))
    d = ImageDraw.Draw(im)
    d.rectangle([20, 20, 491, 299], outline=(220, 190, 120), width=6)
    d.text((70, 90), "SAFETY", font=font(["arialbd.ttf"], 80), fill=(230, 200, 120))
    d.text((70, 190), "MATCHES", font=font(["arialbd.ttf"], 64), fill=(30, 26, 22))
    im.save(os.path.join(OUT, "matchbox.png"))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    knit()
    rain()
    book_atlas()
    jar_label()
    matchbox()
    print("wrote", OUT)
