"""Milestone 1e: review renders of the separated, remeshed parts.

    E:/tools3d/venv/Scripts/python.exe tools/genmodel/make_sheets.py [--tag full_mv] [--head gen|candD|both]
                                                                    [--src DIR] [--jobs full,parts,close,wire,labels]

Writes into renders/arthur/r10_genmodel/:
* m1_full_<head>.png       reference | clay render (reference-like part colours), front/threeq/side/back,
                           calibrated cameras
* m1_parts_<head>.png      parts in distinct colours (same cameras), and the hidden body alone
* m1_close_<head>.png      head (front, threeq, side) and hands close-ups beside reference crops
* m1_wire.png              wireframes: head, hand, sweater/shorts, body, boots
* m1_labels.png            the vertex label map on the registered generated mesh
"""
import argparse
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import render as R  # noqa: E402

BODY_PARTS = ["body", "hands", "socks", "boots", "shorts", "sweater", "suspenders"]
DISTINCT = {"body": (0.80, 0.55, 0.50), "hands": (0.95, 0.70, 0.55), "head": (0.95, 0.75, 0.60), "hair": (0.70, 0.10, 0.60),
            "sweater": (0.95, 0.75, 0.05), "shorts": (0.40, 0.22, 0.10), "suspenders": (0.20, 0.45, 0.95),
            "socks": (0.95, 0.95, 0.95), "boots": (0.12, 0.12, 0.12), "eye": (0.95, 0.95, 0.92), "pupil": (0.02, 0.02, 0.02)}
VIEWS4 = ["front", "threeq", "side", "back"]


def eye_plys(eyes_json, d):
    """Eyeballs + pupils as PLY spheres (from an eyes.json: eyes, eye_radius, gaze)."""
    trimesh = C.tlib()
    E = json.load(open(eyes_json))
    r = E["eye_radius"]
    g = np.array(E["gaze"], float)
    g /= np.linalg.norm(g)
    out = []
    for side, c in E["eyes"].items():
        s = trimesh.creation.icosphere(4, r)
        s.apply_translation(c)
        p = os.path.join(d, f"eye_{side}.ply")
        s.export(p)
        out.append((p, "eye"))
        pr = 0.38 * r
        q = trimesh.creation.icosphere(3, pr)
        q.apply_scale([1, 1, 1])
        q.apply_translation(np.array(c) + g * (r - pr * 0.55))
        p = os.path.join(d, f"pupil_{side}.ply")
        q.export(p)
        out.append((p, "pupil"))
    return out


def objects(src, head, colours, parts=None, wire=False):
    objs = []
    names = (parts or BODY_PARTS + ["head", "hair"])
    for p in names:
        if p in ("head", "hair"):
            path = os.path.join(src, "candD", f"{p}.ply") if head == "candD" else os.path.join(src, f"{p}.ply")
        else:
            path = os.path.join(src, f"{p}.ply")
        if os.path.exists(path):
            objs.append(dict(path=path, rgb=colours.get(p, (0.6, 0.6, 0.6)), wire=wire))
    if head == "candD" and (parts is None or "head" in parts):
        for path, kind in eye_plys(os.path.join(src, "candD", "eyes.json"), os.path.join(C.SCRATCH)):
            objs.append(dict(path=path, rgb=DISTINCT[kind] if colours is DISTINCT else ((0.86, 0.83, 0.76) if kind == "eye" else (0.03, 0.02, 0.02))))
    return objs


def head_box(src, head):
    path = os.path.join(src, "candD", "head.ply") if head == "candD" else os.path.join(src, "head.ply")
    v, _ = C.load_mesh(path)
    return v.min(0), v.max(0)


def ref_close_tiles(h):
    """Reference head close-ups: the page01 turnaround heads (front, threeq, side) and the close-up."""
    page = cv2.imread(C.PAGE)
    tiles = []
    for vw in ("front", "threeq", "side"):
        x0, y0, x1, y1 = C.BOXES[vw]
        crop = page[y0:y0 + 95, x0:x1]
        tiles.append(cv2.resize(crop, (int(crop.shape[1] * h / crop.shape[0]), h), interpolation=cv2.INTER_CUBIC))
    cu = cv2.imread(os.path.join(C.ROOT, "docs", "reference", "arthur_closeup_crop.png"))
    tiles.append(cv2.resize(cu, (int(cu.shape[1] * h / cu.shape[0]), h), interpolation=cv2.INTER_AREA))
    return tiles


def row(images, h, gap=10):
    out = []
    for im in images:
        out.append(cv2.resize(im, (int(im.shape[1] * h / im.shape[0]), h), interpolation=cv2.INTER_AREA))
        out.append(np.full((h, gap, 3), 40, np.uint8))
    return np.concatenate(out[:-1], 1)


def label(img, text):
    cv2.putText(img, text, (10, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="full_mv")
    ap.add_argument("--head", default="both")
    ap.add_argument("--src", default=None, help="parts dir (default OUT/<tag>)")
    ap.add_argument("--jobs", default="full,parts,close,wire")
    ap.add_argument("--suffix", default="")
    a = ap.parse_args()
    src = a.src or os.path.join(C.OUT, a.tag)
    jobs = a.jobs.split(",")
    heads = ["gen", "candD"] if a.head == "both" else [a.head]
    tmp = os.path.join(C.SCRATCH, "sheets")
    sfx = a.suffix
    for head in heads:
        if "full" in jobs or "parts" in jobs:
            shots = []
            objs_clay = objects(src, head, C.PART_RGB)
            d = os.path.join(tmp, f"full_{head}")
            R.render_job(dict(out=d, objects=objs_clay, shots=[dict(name=v, view=v, scale=3) for v in VIEWS4]))
            R.sheet(os.path.join(C.REN, f"m1_full_{head}{sfx}.png"), VIEWS4, d, height=640)
        if "parts" in jobs:
            d = os.path.join(tmp, f"parts_{head}")
            R.render_job(dict(out=d, objects=objects(src, head, DISTINCT), shots=[dict(name=v, view=v, scale=3) for v in VIEWS4]))
            db = os.path.join(tmp, f"body_{head}")
            R.render_job(dict(out=db, objects=objects(src, head, DISTINCT, parts=["body", "hands", "head", "boots"]),
                              shots=[dict(name=v, view=v, scale=3) for v in ("front", "side", "back")]))
            ims = [label(cv2.imread(os.path.join(d, f"{v}.png")), v) for v in VIEWS4]
            ims += [label(cv2.imread(os.path.join(db, f"{v}.png")), f"hidden body {v}") for v in ("front", "side", "back")]
            cv2.imwrite(os.path.join(C.REN, f"m1_parts_{head}{sfx}.png"), row(ims, 640))
        if "close" in jobs:
            lo, hi = head_box(src, head)
            c = (lo + hi) / 2
            c[2] = lo[2] + 0.62 * (hi[2] - lo[2])
            S = json.load(open(os.path.join(C.OUT, a.tag, "skeleton.json")))
            shots = [dict(name="head_front", yaw=-8, elev=-5, look=c.tolist(), dist=1.6, focal=120, res=(700, 760)),
                     dict(name="head_threeq", yaw=-40, elev=-5, look=c.tolist(), dist=1.6, focal=120, res=(700, 760)),
                     dict(name="head_side", yaw=-100, elev=-5, look=c.tolist(), dist=1.6, focal=120, res=(700, 760))]
            for side, yaw in (("R", -25), ("L", 25)):
                hc = np.array(S[f"hand_{side}"])
                shots.append(dict(name=f"hand_{side}", yaw=yaw, elev=0, look=hc.tolist(), dist=1.6, focal=110, res=(640, 760)))
            hc = np.array(S["hand_R"])
            shots.append(dict(name="hand_R_side", yaw=-95, elev=0, look=hc.tolist(), dist=1.6, focal=110, res=(640, 760)))
            d = os.path.join(tmp, f"close_{head}")
            R.render_job(dict(out=d, objects=objects(src, head, C.PART_RGB), shots=shots))
            refs = ref_close_tiles(760)
            top = row(refs[:3] + [cv2.imread(os.path.join(d, f"head_{k}.png")) for k in ("front", "threeq", "side")], 520)
            page = cv2.imread(C.PAGE)
            x0, y0, x1, y1 = C.BOXES["front"]
            rh = page[y0 + 120:y0 + 230, x0:x1]
            x0, y0, x1, y1 = C.BOXES["side"]
            rs = page[y0 + 110:y0 + 250, x0:x1]
            bot = row([rh, rs] + [cv2.imread(os.path.join(d, f"{k}.png")) for k in ("hand_R", "hand_L", "hand_R_side")], 520)
            W = max(top.shape[1], bot.shape[1])
            pad = lambda im: np.pad(im, ((0, 0), (0, W - im.shape[1]), (0, 0)), constant_values=40)
            cv2.imwrite(os.path.join(C.REN, f"m1_close_{head}{sfx}.png"), np.concatenate([pad(top), np.full((10, W, 3), 40, np.uint8), pad(bot)], 0))
    if "wire" in jobs:
        S = json.load(open(os.path.join(C.OUT, a.tag, "skeleton.json")))
        lo, hi = head_box(src, "gen")
        c = ((lo + hi) / 2).tolist()
        items = [("head", dict(name="w_head", yaw=-30, elev=0, look=c, dist=1.6, focal=110, res=(700, 700)), ["head"]),
                 ("hands", dict(name="w_hand", yaw=-30, elev=0, look=S["hand_R"], dist=1.6, focal=110, res=(700, 700)), ["hands"]),
                 ("cloth", dict(name="w_cloth", yaw=-30, elev=0, look=[0, 0, 0.55], dist=2.4, focal=85, res=(700, 900)), ["sweater", "shorts", "suspenders"]),
                 ("body", dict(name="w_body", yaw=-30, elev=0, look=[0, 0, 0.45], dist=2.4, focal=70, res=(700, 900)), ["body"]),
                 ("boots", dict(name="w_boots", yaw=-30, elev=10, look=[0, -0.03, 0.09], dist=1.6, focal=85, res=(700, 600)), ["boots", "socks"])]
        ims = []
        for nm, shot, parts in items:
            d = os.path.join(tmp, f"wire_{nm}")
            R.render_job(dict(out=d, objects=objects(src, "gen", C.PART_RGB, parts=parts, wire=True), shots=[shot]))
            ims.append(label(cv2.imread(os.path.join(d, shot["name"] + ".png")), nm))
        cv2.imwrite(os.path.join(C.REN, f"m1_wire{sfx}.png"), row(ims, 700))
    print("sheets done")


if __name__ == "__main__":
    main()
