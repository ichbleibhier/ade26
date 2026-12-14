"""Draw object labels (from tools/blender/label_views.py) onto set renders.

  python tools/review/draw_labels.py LABELS_DIR RENDER.png OUT.png [--view NAME] [--title TEXT]

Each label gets a dot on the object, a leader line and a tag coloured by the area of the set
it belongs to; overlapping tags are pushed to free space. A legend strip is added below.
"""
import argparse
import json
import os

from PIL import Image, ImageDraw, ImageFont

AREA_COL = {
    "Room shell": (150, 150, 150), "Door": (190, 140, 90), "Window": (110, 160, 230), "Bed corner": (220, 120, 120),
    "Desk corner": (230, 190, 90), "Collection shelf": (120, 210, 130), "Wall dressing": (200, 130, 220),
    "Lights": (255, 230, 120), "Foreground": (100, 210, 210), "Character marks": (255, 255, 255),
}


def font(px):
    for f in ("C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, px)
    return ImageFont.load_default()


def overlaps(r, boxes, pad=3):
    return any(not (r[2] + pad < b[0] or b[2] + pad < r[0] or r[3] + pad < b[1] or b[3] + pad < r[1]) for b in boxes)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("labels_dir")
    ap.add_argument("render")
    ap.add_argument("out")
    ap.add_argument("--view")
    ap.add_argument("--title", default="")
    a = ap.parse_args()
    view = a.view or os.path.splitext(os.path.basename(a.render))[0]
    data = json.load(open(os.path.join(a.labels_dir, f"{view}_labels.json"), encoding="utf-8"))
    im = Image.open(a.render).convert("RGB")
    W, H = im.size
    fs = max(12, int(W * 0.0105))
    f, fb = font(fs), font(int(fs * 1.25))
    legend_h = int(fs * 3.4)
    canvas = Image.new("RGB", (W, H + legend_h), (16, 16, 16))
    canvas.paste(im, (0, 0))
    over = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(over)
    items = sorted(data["items"], key=lambda it: (it["y"], it["x"]))
    boxes = []
    pts = [(it["x"] * W, it["y"] * H) for it in items]
    for (px, py) in pts:                       # keep tags off the object dots themselves
        boxes.append((px - 4, py - 4, px + 4, py + 4))
    placed = []
    for it, (px, py) in zip(items, pts):
        text = it["label"]
        tw = d.textlength(text, font=f)
        bw, bh = tw + fs * 0.9, fs * 1.45
        best = None
        for dist in (fs * 1.6, fs * 2.8, fs * 4.2, fs * 6.0, fs * 8.5, fs * 12):
            for ang in ((1, -1), (-1, -1), (1, 1), (-1, 1), (0, -1), (0, 1), (1, 0), (-1, 0)):
                cx = px + ang[0] * dist + (0 if ang[0] >= 0 else -bw) - (bw / 2 if ang[0] == 0 else 0)
                cy = py + ang[1] * dist * 0.7 - bh / 2
                r = (cx, cy, cx + bw, cy + bh)
                if r[0] < 2 or r[1] < 2 or r[2] > W - 2 or r[3] > H - 2:
                    continue
                if not overlaps(r, boxes):
                    best = r
                    break
            if best:
                break
        if best is None:  # crowded: accept the nearest in-frame spot
            cx = min(max(px + fs, 2), W - bw - 2)
            cy = min(max(py - bh - fs, 2), H - bh - 2)
            best = (cx, cy, cx + bw, cy + bh)
        boxes.append(best)
        placed.append((it, (px, py), best))
    for it, (px, py), r in placed:
        col = AREA_COL.get(it["area"], (255, 255, 255))
        ex = min(max(px, r[0]), r[2])
        ey = min(max(py, r[1]), r[3])
        d.line([(px, py), (ex, ey)], fill=col + (230,), width=max(1, fs // 9))
        d.ellipse([px - fs * 0.28, py - fs * 0.28, px + fs * 0.28, py + fs * 0.28], fill=col + (255,), outline=(0, 0, 0, 255))
    for it, (px, py), r in placed:
        col = AREA_COL.get(it["area"], (255, 255, 255))
        d.rectangle(r, fill=(12, 12, 12, 205), outline=col + (255,), width=1)
        d.rectangle((r[0], r[1], r[0] + fs * 0.25, r[3]), fill=col + (255,))
        d.text((r[0] + fs * 0.5, r[1] + fs * 0.18), it["label"], font=f, fill=(240, 240, 240, 255))
    # legend
    y0 = H + fs * 0.4
    title = a.title or f"{view}  ({data['camera']})"
    d.text((fs * 0.6, y0), title, font=fb, fill=(240, 240, 240, 255))
    x = fs * 0.6
    y1 = y0 + fs * 1.6
    for area in [k for k in AREA_COL if any(it["area"] == k for it in items)]:
        col = AREA_COL[area]
        d.rectangle((x, y1 + fs * 0.2, x + fs * 0.9, y1 + fs * 1.1), fill=col + (255,))
        d.text((x + fs * 1.2, y1), area, font=f, fill=(220, 220, 220, 255))
        x += fs * 1.2 + d.textlength(area, font=f) + fs * 1.6
    canvas = Image.alpha_composite(canvas.convert("RGBA"), over).convert("RGB")
    canvas.save(a.out)
    print(a.out, len(items))


if __name__ == "__main__":
    main()
