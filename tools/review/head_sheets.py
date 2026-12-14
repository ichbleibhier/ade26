"""Head/hair submission sheets (owner's head-and-hair correction cycle, items 4-10).

    python tools/review/head_sheets.py OUT_DIR

Run tools/review/head_compare.py OUT_DIR first (items 1-3, it also writes the eye beads
used here). This script renders, one Blender job at a time under the machine-wide render
lock:
  * a flat ID render of the front view (skin / hair / sweater / eyes / pupils in pure
    colours) with the SAME camera as head_compare, to get exact region masks;
  * large neutral clay renders (front, 3/4, side) with and without hair;
  * close-ups of the eyes and of the mouth/jaw/chin.
and writes:
  04_head_silhouette.png   head without hair: reference face+ears vs render, outlines
  05_landmarks.png         facial landmarks: reference vs render, after a similarity fit
  06_hair_silhouette.png   hair only: reference hair region vs render hair region
  07_neutral_no_hair.png   08_neutral_with_hair.png
  09_eyes_closeup.png      10_mouth_jaw_chin_closeup.png
  landmarks.json           the numbers behind 05 (pixel residuals in reference-crop px)

How the comparison is normalised: the render's projected landmarks are fitted to the
reference landmarks (docs/reference/ref_landmarks.json, front view) with one similarity
transform (scale, rotation, shift) using the eyes, nose, mouth and chin only. The render
is warped with that transform, so head size and framing cancel and what remains is shape.
Brows and ears are NOT used in the fit; their residuals are reported separately. The
reference points were placed by eye (about +-2 px on a 200 px crop). Nothing is scored.
"""
import json
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
from skimage import color, measure, morphology

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "sculpt"))
from arthur_sculpt import EYE_C, EYE_R, HEAD_OFFSET, EXPR, HEAD_PIVOT, HEAD_SCALE, world_to_offset  # noqa: E402

M = os.path.join(ROOT, "assets", "meshes", "arthur")
CROPS = os.path.join(ROOT, "renders", "arthur", "refcrops")
LMK = json.load(open(os.path.join(ROOT, "docs", "reference", "ref_landmarks.json")))
FONT = ImageFont.load_default()
PREVIEW = os.path.join(ROOT, "tools", "review", "clay_preview.py")

# camera of head_compare's front view (keep in step with head_compare.render)
CAM = dict(centre=(0.0, -0.09, 0.855), dist=1.05, lens=85.0, res=900, elev=-12.0)
ID = {"skin": (1.0, 0.0, 0.0), "hair": (0.0, 0.0, 1.0), "sweater": (0.0, 1.0, 0.0),
      "eye": (1.0, 1.0, 0.0), "pupil": (1.0, 0.0, 1.0)}
FIT = ["eye_R", "eye_L", "nose_tip", "mouth_corner_R", "mouth_centre", "mouth_corner_L", "chin"]
UP = 4      # reference crop is 200 px wide: work at 4x


def load_ply(p):
    b = open(p, "rb").read()
    i = b.index(b"end_header\n") + 11
    h = b[:i].decode()
    nv = int(h.split("element vertex ")[1].split()[0])
    dt = [("x", "<f4"), ("y", "<f4"), ("z", "<f4")]
    if "property uchar red" in h:
        dt += [("r", "u1"), ("g", "u1"), ("b", "u1")]
    a = np.frombuffer(b, dtype=dt, count=nv, offset=i)
    return np.stack([a["x"], a["y"], a["z"]], 1).astype(float)


def preview(prefix, plys, views, centre, dist, res, elev, flat=False):
    cmd = [sys.executable, PREVIEW, prefix, ",".join(map(str, centre)), str(dist), "85", str(res)] + plys + \
          ["--views", ",".join(views), "--elev", str(elev)] + (["--flat"] if flat else [])
    subprocess.run(cmd, check=True)


def project(P):
    """World points -> pixel coords of the clay_preview front camera."""
    c = np.array(CAM["centre"])
    e = math.radians(CAM["elev"])
    loc = c + CAM["dist"] * np.array((0.0, -math.cos(e), math.sin(e)))
    f = (c - loc) / np.linalg.norm(c - loc)
    r = np.cross(f, (0, 0, 1.0)); r /= np.linalg.norm(r)
    u = np.cross(r, f)
    fpx = CAM["lens"] / 36.0 * CAM["res"]
    d = np.atleast_2d(P) - loc
    z = d @ f
    return np.stack([CAM["res"] / 2 + fpx * (d @ r) / z, CAM["res"] / 2 - fpx * (d @ u) / z], 1)


def model_landmarks():
    """3D landmarks of the current sculpt (world space), measured on the meshes."""
    # measured in head-local+offset space (the head is scaled about a neck pivot in world)
    head = world_to_offset(load_ply(os.path.join(M, "head.ply")))
    hair = world_to_offset(load_ply(os.path.join(M, "hair.ply")))
    g = np.array(EXPR["gaze"], float); g /= np.linalg.norm(g)
    off = np.array(HEAD_OFFSET)
    L = {}

    def front_at(V, x, z, tol=0.002):
        s = V[(np.abs(V[:, 0] - x) < tol) & (np.abs(V[:, 2] - z) < tol)]
        return s[np.argmin(s[:, 1])]

    for side, c in EYE_C.items():
        c = np.add(c, off)
        L[f"eye_{side}"] = c
        L[f"pupil_{side}"] = c + g * EYE_R
    face = head[(np.abs(head[:, 0]) < 0.03) & (head[:, 2] > 0.78 + off[2]) & (head[:, 2] < 0.88 + off[2])]
    L["nose_tip"] = face[np.argmin(face[:, 1])]
    from parts_head import MOUTH_Z
    mz = MOUTH_Z + off[2]   # was hard-coded 0.784: the mouth landmark never followed the sculpt
    from parts_head import CORNER_LIFT
    cz = (EXPR["corner"] - 0.0015 + CORNER_LIFT) * 1.1
    hw = 0.05 * EXPR["width"]
    L["mouth_corner_R"] = front_at(head, -hw, mz + cz)
    L["mouth_corner_L"] = front_at(head, hw, mz + cz)
    L["mouth_centre"] = front_at(head, 0.0, mz + 0.0012)
    # chin: lowest point well forward of the neck (head-local y < -0.12; the neck front is ~-0.09)
    chin = head[(np.abs(head[:, 0]) < 0.006) & (head[:, 1] < off[1] - 0.12) & (head[:, 2] > off[2] + 0.70)]
    L["chin"] = chin[np.argmin(chin[:, 2])]
    for side, sgn in (("R", -1), ("L", 1)):
        ear = head[(head[:, 0] * sgn > 0.125)]
        L[f"ear_{side}_top"] = ear[np.argmax(ear[:, 2])]
        L[f"ear_{side}_bottom"] = ear[np.argmin(ear[:, 2])]
    # brow ends (parts_head.BROWS; hair_parts scales x by 0.9; head-local z)
    from parts_head import BROWS
    for side, sgn in (("R", -1), ("L", 1)):
        (xi, zi), (xo, zo) = BROWS[side][0], BROWS[side][-1]
        L[f"brow_{side}_inner"] = front_at(hair, sgn * xi * 0.9, zi + off[2], 0.003)
        L[f"brow_{side}_outer"] = front_at(hair, sgn * xo * 0.9, zo + off[2], 0.003)
    from arthur_sculpt import HEAD_LIFT
    return {k: HEAD_PIVOT + HEAD_SCALE * (np.asarray(v) - HEAD_PIVOT) + HEAD_LIFT for k, v in L.items()}


def similarity(src, dst):
    """Least-squares similarity (Umeyama) mapping src -> dst, both (n,2)."""
    ms, md = src.mean(0), dst.mean(0)
    a, b = src - ms, dst - md
    U, S, Vt = np.linalg.svd(b.T @ a)
    D = np.diag([1, np.sign(np.linalg.det(U @ Vt))])
    R = U @ D @ Vt
    s = np.trace(np.diag(S) @ D) / (a ** 2).sum()
    t = md - s * R @ ms
    return s, R, t


def warp(im, s, R, t, size, resample=Image.NEAREST):
    """Warp a render into reference-crop pixels (x UP) with dst = s R src + t."""
    A = s * R * UP
    T = t * UP
    Ai = np.linalg.inv(A)
    ti = -Ai @ T
    return im.transform(size, Image.AFFINE, (Ai[0, 0], Ai[0, 1], ti[0], Ai[1, 0], Ai[1, 1], ti[1]),
                        resample=resample)


def outline(mask):
    return mask & ~morphology.binary_erosion(mask, morphology.disk(2))


def region(idimg, key):
    a = np.asarray(idimg.convert("RGB"), float) / 255
    return np.linalg.norm(a - np.array(ID[key]), axis=2) < 0.35


def labelled(items, h, out, title=None):
    ims = [im.resize((max(1, int(im.width * h / im.height)), h), Image.LANCZOS) for im, _ in items]
    W = sum(i.width for i in ims) + 10 * (len(ims) - 1)
    top = 26 + (22 if title else 0)
    sheet = Image.new("RGB", (W, h + top), (22, 20, 18))
    d = ImageDraw.Draw(sheet)
    if title:
        d.text((6, 6), title, fill=(255, 240, 200), font=FONT)
    x = 0
    for im, (_, lab) in zip(ims, items):
        sheet.paste(im, (x, top))
        d.text((x + 6, top - 20), lab, fill=(235, 225, 205), font=FONT)
        x += im.width + 10
    sheet.save(out)


def main():
    out = os.path.abspath(sys.argv[1])
    os.makedirs(out, exist_ok=True)
    eyes_w = [os.path.join(out, f"eye_{s}.ply") for s in ("R", "L")]
    pupils = [os.path.join(out, f"pupil_{s}.ply") for s in ("R", "L")]
    if not all(map(os.path.exists, eyes_w + pupils)):
        sys.exit("run tools/review/head_compare.py %s first (it writes the eye beads)" % out)
    head, hair, sweater = (os.path.join(M, f"{n}.ply") for n in ("head", "hair", "sweater"))
    col = lambda k: "@" + ",".join(map(str, ID[k]))   # noqa: E731
    beads = [p + col("eye") for p in eyes_w] + [p + col("pupil") for p in pupils]

    # --- 1. flat ID render, front camera identical to head_compare
    preview(os.path.join(out, "id"), [head + col("skin"), hair + col("hair"), sweater + col("sweater")] + beads,
            ["front"], CAM["centre"], CAM["dist"], CAM["res"], CAM["elev"], flat=True)
    idimg = Image.open(os.path.join(out, "id_front.png")).convert("RGB")

    # --- 2. landmarks and the similarity fit
    L3 = model_landmarks()
    names = list(LMK["front"]["points"].keys())
    ref = np.array([LMK["front"]["points"][n] for n in names], float)
    mod = project(np.array([L3[n] for n in names]))
    fi = [names.index(n) for n in FIT]
    s, R, t = similarity(mod[fi], ref[fi])
    fitted = (s * (R @ mod.T)).T + t
    res = {n: (fitted[i] - ref[i]).round(2).tolist() for i, n in enumerate(names)}
    eye_dist = np.linalg.norm(ref[names.index("eye_L")] - ref[names.index("eye_R")])
    json.dump({"note": "render landmark minus reference landmark, in reference-crop pixels "
                       "(front crop 200 px wide; reference points +-2 px). Fit used: " + ", ".join(FIT),
               "reference_eye_distance_px": round(float(eye_dist), 2),
               "residual_px": res}, open(os.path.join(out, "landmarks.json"), "w"), indent=1)

    refim = Image.open(os.path.join(CROPS, "ref_front.png")).convert("RGB")
    W, H = refim.width * UP, refim.height * UP
    refbig = refim.resize((W, H), Image.LANCZOS)
    # crop window around the head, in reference-crop px
    x0, y0, x1, y1 = 40, 0, 170, 100
    box = (x0 * UP, y0 * UP, x1 * UP, y1 * UP)
    chin_y = ref[names.index("chin")][1] + 3

    # --- 05 landmarks
    rend = Image.open(os.path.join(out, "hair_front.png")).convert("RGB")
    wr = warp(rend, s, R, t, (W, H), Image.BICUBIC)
    panels = []
    for base, lab in ((refbig.copy(), "REFERENCE front: green = reference, orange = render (fitted)"),
                      (wr.copy(), "RENDER front, warped by the fit: same points")):
        d = ImageDraw.Draw(base)
        for i, n in enumerate(names):
            (rx, ry), (mx, my) = ref[i] * UP, fitted[i] * UP
            d.line((rx, ry, mx, my), fill=(255, 255, 255), width=2)
            d.ellipse((rx - 6, ry - 6, rx + 6, ry + 6), outline=(60, 255, 90), width=3)
            d.ellipse((mx - 6, my - 6, mx + 6, my + 6), outline=(255, 150, 30), width=3)
        panels.append((base.crop(box), lab))
    labelled(panels, 700, os.path.join(out, "05_landmarks.png"),
             "Facial landmarks, front. Fit on eyes, nose, mouth, chin (not brows/ears). "
             "Residuals in landmarks.json; reference points placed by eye, +-2 px of a 200 px crop.")

    # --- region masks in reference-crop space (x UP)
    wid = warp(idimg, s, R, t, (W, H))
    m_skin = region(wid, "skin") | region(wid, "eye") | region(wid, "pupil")
    m_hair = region(wid, "hair")
    refmask = np.asarray(Image.open(os.path.join(CROPS, "masks", "mask_front.png")).convert("L")
                         .resize((W, H), Image.NEAREST)) > 127
    lab = color.rgb2lab(np.asarray(refbig, float) / 255)
    # reference hair (and brows): the dark brown inside the figure, above the eyes' lower edge
    eye_low = (max(ref[names.index("eye_R")][1], ref[names.index("eye_L")][1]) + 6) * UP
    rows = np.arange(H)[:, None]
    r_hair = refmask & (lab[..., 0] < 34) & (rows < eye_low)
    r_hair = morphology.remove_small_objects(morphology.binary_opening(r_hair, morphology.disk(1)), 30)
    cut = rows < chin_y * UP
    r_head = refmask & ~r_hair & cut
    # drop the sweater from the reference head mask: keep the component holding the face
    lbl = measure.label(r_head)
    fid = lbl[int(ref[names.index("nose_tip")][1] * UP), int(ref[names.index("nose_tip")][0] * UP)]
    if fid:
        r_head = lbl == fid
    m_head = m_skin & cut

    def overlay(rmask, mmask, title):
        im = refbig.copy()
        a = np.asarray(im).copy()
        a[outline(rmask)] = (40, 230, 255)
        a[outline(mmask)] = (255, 60, 200)
        both = Image.fromarray(a)
        fill = np.zeros((H, W, 3), np.uint8) + 30
        fill[rmask & ~mmask] = (40, 170, 200)
        fill[mmask & ~rmask] = (200, 50, 160)
        fill[rmask & mmask] = (200, 200, 200)
        return [(both.crop(box), title + ": cyan = reference, magenta = render"),
                (Image.fromarray(fill).crop(box), "grey = both, cyan = reference only, magenta = render only")]

    labelled(overlay(r_head, m_head, "Head without hair (face + ears, cut at the chin)"), 700,
             os.path.join(out, "04_head_silhouette.png"),
             "Head-only silhouette, front, normalised by the landmark fit (not by the outline itself).")
    labelled(overlay(r_hair, m_hair, "Hair only (brows included)"), 700,
             os.path.join(out, "06_hair_silhouette.png"),
             "Hair-only silhouette, front. Reference hair = dark brown pixels inside the figure mask above "
             "the eyes (automatic, approximate).")

    # --- 07 / 08 large neutral clay renders
    skin, hc = "@0.62,0.47,0.37", "@0.3,0.2,0.15"
    nb = [p + "@0.86,0.83,0.76" for p in eyes_w] + [p + "@0.04,0.03,0.03" for p in pupils]
    v3 = ["front", "threeq", "side"]
    preview(os.path.join(out, "big_bald"), [head + skin] + nb, v3, (0, -0.06, 0.865), 0.95, 1400, -6)
    preview(os.path.join(out, "big_hair"), [head + skin, hair + hc] + nb, v3, (0, -0.06, 0.875), 1.05, 1400, -6)
    for tag, n, title in (("bald", "07_neutral_no_hair.png", "Neutral clay sculpt, no hair"),
                          ("hair", "08_neutral_with_hair.png", "Neutral clay sculpt, with hair")):
        labelled([(Image.open(os.path.join(out, f"big_{tag}_{v}.png")).convert("RGB"), v) for v in v3],
                 900, os.path.join(out, n), title + " (Workbench clay, studio light, camera 6 deg below)")

    # --- 09 / 10 close-ups next to the reference close-up crop
    close = Image.open(os.path.join(CROPS, "ref_closeup.png")).convert("RGB")
    preview(os.path.join(out, "cu_eyes"), [head + skin, hair + hc] + nb, ["front", "threeq"],
            (0, -0.14, 0.872), 0.42, 1200, -6)
    preview(os.path.join(out, "cu_mouth"), [head + skin] + nb, ["front", "threeq"],
            (0, -0.15, 0.768), 0.42, 1200, -6)
    labelled([(close.crop((80, 30, 300, 160)), "REFERENCE close-up (head tilted up)"),
              (Image.open(os.path.join(out, "cu_eyes_front.png")), "render front"),
              (ImageOps.mirror(Image.open(os.path.join(out, "cu_eyes_threeq.png"))), "render 3/4 (mirrored)")],
             700, os.path.join(out, "09_eyes_closeup.png"), "Eyes and eyelids")
    labelled([(close.crop((120, 140, 300, 300)), "REFERENCE close-up (head tilted up)"),
              (Image.open(os.path.join(out, "cu_mouth_front.png")), "render front"),
              (ImageOps.mirror(Image.open(os.path.join(out, "cu_mouth_threeq.png"))), "render 3/4 (mirrored)")],
             700, os.path.join(out, "10_mouth_jaw_chin_closeup.png"), "Mouth, jaw and chin")
    print("sheets in", out)


if __name__ == "__main__":
    main()
