"""One command that produces the owner's full validation package for an Arthur iteration.

  python tools/review/validate.py ITER_NAME [--samples 64] [--res-pct 50] [--sheets-only]

Writes renders/arthur/<ITER_NAME>/validation/ (git-ignored when ITER_NAME starts with "iter"):
  raw/<kind>/match_*.png   the renders (kind = tex, clay, refmatch, id) + *_lm.json landmarks
  01..08 *.png             review sheets (see index.md, written last)
  index.md                 lists every sheet and which validation item it answers
  discrepancies.md         empty discrepancy table for the lead to fill in

The renders are produced through tools/blender/safe_render.py (shared render lock, watchdog),
four sequential Blender runs: textured technical light, clay (no textures), reference-matched
light, and flat id colours (exact silhouettes and garment masks). Nothing here computes a
similarity score; the sheets are for people to read.
"""
import argparse
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CROPS = os.path.join(ROOT, "renders", "arthur", "refcrops")
MASKS = os.path.join(CROPS, "masks")
REFLM = os.path.join(ROOT, "docs", "reference", "ref_landmarks.json")
VIEWS = ["front", "threeq", "side", "back", "backq"]
VIEW_LABEL = {"front": "Front", "threeq": "Three-quarter", "side": "Side", "back": "Back",
              "backq": "Rear three-quarter", "closeup": "Close-up"}
BG, FG = (22, 20, 18), (232, 222, 204)
REF_C, REN_C = (0, 230, 255), (255, 60, 200)        # reference outline cyan, render outline magenta
ID_COLOURS = {"skin": (255, 0, 0), "hair": (0, 255, 0), "sweater": (0, 0, 255), "shorts": (255, 255, 0),
              "socks": (0, 255, 255), "boots": (255, 0, 255), "straps": (255, 128, 0), "eye": (255, 255, 255)}

RUNS = [  # kind, extra blender args, samples override
    ("tex", ["--light", "technical", "--landmarks"], None),
    ("clay", ["--light", "technical", "--clay"], None),
    ("refmatch", ["--light", "refmatch"], None),
    ("id", ["--idmask", "--landmarks"], 4),
]


def font(size):
    for f in ("arial.ttf", "georgia.ttf"):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    return ImageFont.load_default()


# ------------------------------------------------------------------ rendering
def run_renders(it, samples, pct):
    for kind, extra, smp in RUNS:
        out = f"arthur/{it}/validation/raw/{kind}"
        cmd = [sys.executable, os.path.join(ROOT, "tools", "blender", "safe_render.py"), "--",
               "--render", "match", "--out", out, "--samples", str(smp or samples),
               "--res-pct", str(pct)] + extra
        print("== blender run:", kind, flush=True)
        r = subprocess.run(cmd, cwd=ROOT)
        if r.returncode != 0:
            sys.exit(f"render run '{kind}' failed (exit {r.returncode})")


# ------------------------------------------------------------------ helpers
def raw(it, kind, view, ext="png"):
    return os.path.join(ROOT, "renders", "arthur", it, "validation", "raw", kind, f"match_{view}.{ext}")


def ref_img(view):
    return Image.open(os.path.join(CROPS, f"ref_{view}.png")).convert("RGB")


def ref_mask(view, size):
    m = Image.open(os.path.join(MASKS, f"mask_{view}.png")).convert("L").resize(size, Image.BICUBIC)
    return np.asarray(m) > 127


def over_bg(path, size=None, bg=(30, 28, 26)):
    im = Image.open(path).convert("RGBA")
    b = Image.new("RGBA", im.size, bg + (255,))
    out = Image.alpha_composite(b, im).convert("RGB")
    return out.resize(size, Image.LANCZOS) if size else out


def render_masks(it, view):
    """(silhouette mask, {part: mask}) from the id render (alpha + exact colours)."""
    a = np.asarray(Image.open(raw(it, "id", view)).convert("RGBA"))
    sil = a[..., 3] > 127
    parts = {}
    rgb = a[..., :3].astype(int)
    for k, c in ID_COLOURS.items():
        parts[k] = sil & (np.abs(rgb - np.array(c)).sum(-1) < 90)
    return sil, parts


def edge(m, w=2):
    return m & ~ndi.binary_erosion(m, iterations=w)


def paint(im, mask, colour):
    a = np.asarray(im).copy()
    a[mask] = colour
    return Image.fromarray(a)


def label(im, text, size=22, h=34):
    out = Image.new("RGB", (im.width, im.height + h), BG)
    out.paste(im, (0, h))
    ImageDraw.Draw(out).text((6, 5), text, fill=FG, font=font(size))
    return out


def hstack(ims, pad=14, title=None, bg=BG):
    H = max(i.height for i in ims)
    W = sum(i.width for i in ims) + pad * (len(ims) + 1)
    top = 70 if title else 0
    S = Image.new("RGB", (W, H + top + pad), bg)
    if title:
        ImageDraw.Draw(S).text((pad, 18), title, fill=FG, font=font(32))
    x = pad
    for i in ims:
        S.paste(i, (x, top))
        x += i.width + pad
    return S


def vstack(ims, pad=14, title=None):
    W = max(i.width for i in ims) + pad * 2
    top = 70 if title else 0
    S = Image.new("RGB", (W, sum(i.height for i in ims) + pad * (len(ims) + 1) + top), BG)
    if title:
        ImageDraw.Draw(S).text((pad, 18), title, fill=FG, font=font(32))
    y = top + pad
    for i in ims:
        S.paste(i, (pad, y))
        y += i.height + pad
    return S


def save(S, path, sheets):
    S.save(path)
    sheets.append(os.path.basename(path))
    print("wrote", path, flush=True)


# ------------------------------------------------------------------ sheets
GUIDES = {"crown": 0.06, "eyes": 0.13, "chin": 0.256, "shorts top": 0.44, "shorts hem": 0.74,
          "boot top": 0.84}   # fraction of figure height from the hair tips (docs/ARTHUR_REFERENCE_ANALYSIS.md)


def sheet_framing(it, V, out, sheets):
    cols = []
    for v in VIEWS:
        r = over_bg(raw(it, "tex", v))
        ref = ref_img(v).resize(r.size, Image.LANCZOS)
        ov = Image.blend(ref, r, 0.5)
        for im in (ref, r, ov):
            d = ImageDraw.Draw(im)
            for y in GUIDES.values():
                yy = int(im.height * (7 / 294 + y * 286 / 294))
                d.line([(0, yy), (im.width, yy)], fill=(120, 200, 255), width=1)
        cols.append(vstack([label(ref, f"{VIEW_LABEL[v]}: reference"), label(r, "render (textured, technical light)"),
                            label(ov, "50/50 overlay + guide lines")], pad=6))
    S = hstack(cols, title="01 Matched cameras and framing  (blue lines = reference landmark heights, fractions of figure height)")
    save(S, os.path.join(out, "01_cameras_framing.png"), sheets)


def sheet_silhouettes(it, out, sheets):
    cols = []
    for v in VIEWS:
        sil, _ = render_masks(it, v)
        size = (sil.shape[1], sil.shape[0])
        rm = ref_mask(v, size)
        r = over_bg(raw(it, "tex", v))
        ref = ref_img(v).resize(size, Image.LANCZOS)
        both = lambda im: paint(paint(im, edge(rm, 2), REF_C), edge(sil, 2), REN_C)  # noqa: E731
        xor = np.zeros(sil.shape + (3,), np.uint8)
        xor[rm & sil] = (70, 70, 70)
        xor[rm & ~sil] = (0, 200, 235)        # reference only
        xor[sil & ~rm] = (255, 60, 200)       # render only
        cols.append(vstack([label(both(ref), f"{VIEW_LABEL[v]}: on reference"), label(both(r), "on render"),
                            label(Image.fromarray(xor), "difference (cyan: reference only, magenta: render only)")], pad=6))
    S = hstack(cols, title="02 Silhouettes  (cyan outline = reference figure, magenta outline = render; reference masks are hand-tuned, see renders/arthur/refcrops/masks/check_*.png)")
    save(S, os.path.join(out, "02_silhouettes.png"), sheets)


def pts_img(im, pts, size_src, colour, r=4, names=True):
    d = ImageDraw.Draw(im)
    sx, sy = im.width / size_src[0], im.height / size_src[1]
    for k, (x, y) in pts.items():
        X, Y = x * sx, y * sy
        d.ellipse([X - r, Y - r, X + r, Y + r], outline=colour, width=2)
        if names:
            d.text((X + r + 2, Y - 8), k.replace("mouth_", "m_").replace("brow_", "b_"), fill=colour, font=font(11))
    return im


def sheet_face(it, out, sheets):
    ref_lm = json.load(open(REFLM))
    rows = []
    for key, view, box in (("closeup", "closeup", None), ("front", "front", (30, 12, 175, 100))):
        r = over_bg(raw(it, "tex", view))
        ref = ref_img(view)
        W, H = ref.size
        r_small = r.resize((W, H), Image.LANCZOS)
        try:
            lm = json.load(open(raw(it, "tex", view, "json").replace(f"match_{view}.json", f"match_{view}_lm.json")))
        except OSError:
            lm = {"res": [1, 1], "points": {}}
        rpts = {k: (p[0] * W, p[1] * H) for k, p in lm["points"].items() if k in ref_lm[key]["points"]}
        epts = {k: tuple(v) for k, v in ref_lm[key]["points"].items()}
        scale = 3.0 if key == "front" else 1.6
        crop = box or (0, 0, W, H)
        def prep(im):  # noqa: E306
            c = im.crop(crop)
            return c.resize((int(c.width * scale), int(c.height * scale)), Image.LANCZOS)
        shift = lambda p: {k: ((x - crop[0]) , (y - crop[1])) for k, (x, y) in p.items()}  # noqa: E731
        sz = (crop[2] - crop[0], crop[3] - crop[1])
        a = pts_img(prep(ref), shift(epts), sz, (0, 230, 255))
        b = pts_img(prep(r_small), shift(rpts), sz, (255, 60, 200))
        o = Image.blend(prep(ref), prep(r_small), 0.5)
        o = pts_img(pts_img(o, shift(epts), sz, (0, 230, 255), names=False), shift(rpts), sz, (255, 60, 200), names=False)
        d = ImageDraw.Draw(o)
        sx = o.width / sz[0]
        for k in rpts:
            if k in epts:
                d.line([(shift(epts)[k][0] * sx, shift(epts)[k][1] * sx), (shift(rpts)[k][0] * sx, shift(rpts)[k][1] * sx)],
                       fill=(255, 255, 80), width=1)
        rows.append(hstack([label(a, f"{VIEW_LABEL[view]}: reference + reference landmarks (cyan)"),
                            label(b, "render + projected render landmarks (magenta)"),
                            label(o, "50/50 overlay, yellow lines join matching landmarks")], pad=8))
    S = vstack(rows, title="03 Face close-up overlays  (reference points placed by eye, docs/reference/ref_landmarks.json; render points projected from the mesh)")
    save(S, os.path.join(out, "03_face_landmarks.png"), sheets)


def hand_crop(im, cx, cy, half):
    return im.crop((int(cx - half), int(cy - half), int(cx + half), int(cy + half)))


def sheet_hands(it, out, sheets):
    ref_lm = json.load(open(REFLM))["hands"]
    rows = []
    for v in ["front", "threeq", "side", "back", "backq"]:
        ref = ref_img(v)
        W, H = ref.size
        lm = json.load(open(raw(it, "tex", v, "json").replace(f"match_{v}.json", f"match_{v}_lm.json")))["points"]
        cand = {s: lm[f"hand_{s}"] for s in ("R", "L") if f"hand_{s}" in lm}
        rp = [(k, (p[0] * W, p[1] * H, p[2])) for k, p in cand.items()]
        n = len(ref_lm[v])
        if n == 1:
            rp = [min(rp, key=lambda t: t[1][2])]          # nearest hand to the camera
        rp = sorted(rp, key=lambda t: t[1][0])
        er = sorted(ref_lm[v], key=lambda p: p[0])
        tex, clay = over_bg(raw(it, "tex", v), (W, H)), over_bg(raw(it, "clay", v), (W, H))
        half = 0.19 * 286
        for (k, (rx, ry, _)), (ex, ey) in zip(rp, er):
            z = 2.6
            cells = []
            for tag, im, cx, cy in (("reference", ref, ex, ey), ("clay (no texture)", clay, rx, ry),
                                    ("textured", tex, rx, ry)):
                c = hand_crop(im, cx, cy, half)
                cells.append(label(c.resize((int(c.width * z), int(c.height * z)), Image.LANCZOS),
                                   f"{VIEW_LABEL[v]}, hand {k}: {tag}", 18))
            rows.append(hstack(cells, pad=8))
    S = vstack(rows, title="04 Hands compared separately  (render crops centred on the projected hand landmark; reference crops centred by eye)")
    save(S, os.path.join(out, "04_hands.png"), sheets)


BANDS = {"sweater": (0.20, 0.56, "sweater"), "shorts": (0.40, 0.80, "shorts"), "boots": (0.78, 1.0, "boots")}


def sheet_clothing(it, out, sheets):
    for name, (v0, v1, part) in BANDS.items():
        rows = []
        for v in ["front", "threeq", "side", "back"]:
            ref = ref_img(v)
            W, H = ref.size
            tex = over_bg(raw(it, "tex", v), (W, H))
            sil, parts = render_masks(it, v)
            pm = np.asarray(Image.fromarray((parts[part] * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)) > 127
            if part == "boots":
                pm |= np.asarray(Image.fromarray((parts["socks"] * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)) > 127
            box = (0, int(H * v0), W, int(H * v1))
            z = 2.6
            up = lambda im: im.crop(box).resize((int(W * z), int((box[3] - box[1]) * z)), Image.LANCZOS)  # noqa: E731
            ref_o = paint(ref.copy(), edge(pm, 1), REN_C)
            cells = [label(up(ref), f"{VIEW_LABEL[v]}: reference", 18), label(up(tex), "render (textured)", 18),
                     label(up(ref_o), f"reference + render {part} outline (magenta)", 18)]
            rows.append(hstack(cells, pad=8))
        S = vstack(rows, title=f"05 Clothing: {name}  (garment outline = visible region of the render's {part}, exact from the id pass)")
        save(S, os.path.join(out, f"05_clothing_{name}.png"), sheets)


def turnaround(it, kind, title, fname, out, sheets, extra=True):
    ims = []
    for v in VIEWS + (["closeup"] if extra else []):
        ims.append(label(over_bg(raw(it, kind, v)), VIEW_LABEL[v], 20))
    save(hstack(ims, pad=10, title=title), os.path.join(out, fname), sheets)


def sheet_cinematic(it, out, sheets):
    cols = []
    for v in VIEWS + ["closeup"]:
        r = over_bg(raw(it, "refmatch", v))
        ref = ref_img(v).resize(r.size, Image.LANCZOS)
        cols.append(vstack([label(ref, f"{VIEW_LABEL[v]}: reference", 20), label(r, "render, refmatch light", 20)], pad=6))
    save(hstack(cols, pad=10, title="08 Cinematic render with reference-matched lighting (top: reference, bottom: render)"),
         os.path.join(out, "08_refmatch_light_vs_reference.png"), sheets)


# ------------------------------------------------------------------ docs
SHEET_NOTES = {
    "01_cameras_framing.png": "1  Matched camera angles / framing: reference, render and 50/50 overlay with landmark-height guide lines.",
    "02_silhouettes.png": "2  Silhouette comparison against the approved reference (both outlines on both images, plus difference image).",
    "03_face_landmarks.png": "3  Facial landmark close-up overlays (close-up and front head): landmark dots, 50/50 overlay, correspondence lines.",
    "04_hands.png": "4  Hands compared separately: reference / clay / textured crops per hand and view.",
    "05_clothing_sweater.png": "5  Clothing silhouettes: sweater (reference, render, reference with render garment outline).",
    "05_clothing_shorts.png": "5  Clothing silhouettes: shorts.",
    "05_clothing_boots.png": "5  Clothing silhouettes: boots and socks.",
    "06_clay_turnaround.png": "6  Neutral untextured clay renders (geometry only), matched cameras.",
    "07_textured_turnaround.png": "7  Fully textured neutral renders (technical light), matched cameras.",
    "08_refmatch_light_vs_reference.png": "8  Cinematic render under the reference-matched light rig, with the reference above each view.",
}

AREAS = ["Overall proportions and posture", "Head shape and size", "Eyes and lids", "Brows", "Nose", "Mouth and chin",
         "Ears", "Hair", "Neck / turtleneck", "Sweater shape and cuffs", "Sweater material", "Suspenders",
         "Shorts shape", "Shorts material", "Arms", "Hands (shape, size, fingers)", "Hand/skin material",
         "Legs and socks", "Boots (shape, laces, soles)", "Boot material", "Clay finish (grain, specks, fingerprints)",
         "Light and colour match", "Anything else"]


def write_docs(it, out, sheets, args):
    lines = [f"# Validation index: {it}", "",
             f"Generated by `python tools/review/validate.py {it} --samples {args.samples} --res-pct {args.res_pct}`.",
             "Nothing here is a score: every sheet is for a person to read against the approved reference "
             "(`docs/reference/page01_img0.png`, crops in `renders/arthur/refcrops/`).", "",
             "| Sheet | What it answers |", "|---|---|"]
    for s in sheets:
        lines.append(f"| [{s}]({s}) | {SHEET_NOTES.get(s, '')} |")
    lines += ["", "Other files: `discrepancies.md` (fill in while reviewing), `raw/` (renders, `*_lm.json` projected landmarks).", "",
              "## Notes on method", "",
              "* Cameras are level, 85 mm, 0.55 m high (close-up: 0.80 m). Distance and lens shift are solved so the figure's "
              "bounding box lands where the reference figure's bounding box sits in its crop. Anything that still differs "
              "(width, hand size, limb length) is a real proportion difference, not framing.",
              "* Reference silhouettes are hand-tuned segmentations (colour distance + GrabCut + hand-drawn hints for the dark "
              "boots). Check `renders/arthur/refcrops/masks/check_*.png` before trusting an outline difference of a few pixels.",
              "* Reference landmark points were placed by eye (about 2 to 4 px of the crop); render landmarks come from the mesh "
              "(eyes/pupils from `landmarks.json`, nose tip / chin / ear extremes from head vertices, brows and mouth corners from "
              "sculpt-intent coordinates snapped onto the surface). Treat dots as aids, not measurements.",
              "* Garment outlines come from a flat-colour id render of the same camera, so they are the visible part of each "
              "garment (occlusion by hands/arms included).",
              "* Clay renders drop displacement and all textures; silhouettes come from the id render (also without displacement), "
              "so knit and hair displacement are not in the outline."]
    open(os.path.join(out, "index.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    d = [f"# Discrepancy list: {it}", "",
         "Fill in while reading the sheets in `index.md`. Severity: blocker (not Arthur), major (clearly different), minor (polish).", "",
         "| Area | What the reference shows | What the render shows | Severity | Sheet |", "|---|---|---|---|---|"]
    d += [f"| {a} |  |  |  |  |" for a in AREAS]
    open(os.path.join(out, "discrepancies.md"), "w", encoding="utf-8").write("\n".join(d) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("iter")
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--res-pct", type=int, default=50)
    ap.add_argument("--sheets-only", action="store_true", help="skip Blender, rebuild sheets from existing raw renders")
    a = ap.parse_args()
    if not os.path.exists(os.path.join(MASKS, "mask_front.png")):
        subprocess.run([sys.executable, os.path.join(ROOT, "tools", "review", "ref_masks.py")], check=True)
    out = os.path.join(ROOT, "renders", "arthur", a.iter, "validation")
    os.makedirs(out, exist_ok=True)
    if not a.sheets_only:
        run_renders(a.iter, a.samples, a.res_pct)
    sheets = []
    sheet_framing(a.iter, VIEWS, out, sheets)
    sheet_silhouettes(a.iter, out, sheets)
    sheet_face(a.iter, out, sheets)
    sheet_hands(a.iter, out, sheets)
    sheet_clothing(a.iter, out, sheets)
    turnaround(a.iter, "clay", "06 Neutral clay turnaround (no textures, geometry only)", "06_clay_turnaround.png", out, sheets)
    turnaround(a.iter, "tex", "07 Fully textured neutral turnaround (technical light)", "07_textured_turnaround.png", out, sheets)
    sheet_cinematic(a.iter, out, sheets)
    write_docs(a.iter, out, sheets, a)
    print("done:", os.path.join(out, "index.md"))


if __name__ == "__main__":
    main()
