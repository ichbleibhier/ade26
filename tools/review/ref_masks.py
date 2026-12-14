"""Segment the figure from each reference crop (dark backdrop) into a binary mask.

  python tools/review/ref_masks.py [--overlay]

Writes renders/arthur/refcrops/masks/mask_<view>.png (white = figure, same pixel size as
the ref_<view>.png crop) and, with --overlay, masks/check_<view>.png (the reference with the
mask outline in cyan) so the segmentation can be checked by eye. The reference is a dark
figure on a dark backdrop, so each view has hand-tuned parameters (PARAMS) and optional
manual 'carve' polygons that remove backdrop the colour test wrongly keeps / 'add'
polygons that restore dark boots or hair the test wrongly drops. Re-check after edits.
"""
import argparse
import os

import numpy as np
from PIL import Image, ImageDraw
from skimage import color, morphology, measure, filters, segmentation
from scipy import ndimage as ndi

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CROPS = os.path.join(ROOT, "renders", "arthur", "refcrops")
OUT = os.path.join(CROPS, "masks")
UP = 4   # work at 4x so the outline is smooth

# thr: Lab distance from the local backdrop estimate. close/open: morphology radii (at UP x).
PARAMS = {
    "front": dict(thr=12, close=5, open=2, carve=[], add=[],
               hint=[[(70,213),(88,213),(88,232),(92,240),(93,250),(99,262),(101,275),(101,291),(60,293),(44,291),(42,278),(48,264),(58,250),(66,242),(68,232)],[(112,213),(137,213),(138,232),(142,240),(142,252),(160,260),(170,270),(171,284),(168,291),(104,292),(102,275),(103,258),(106,245),(108,232)]]),
    "threeq": dict(thr=12, close=5, open=2, carve=[], add=[],
               hint=[[(80,215),(102,215),(104,232),(106,240),(108,250),(120,258),(135,262),(141,270),(142,280),(142,288),(120,291),(80,292),(34,292),(33,280),(36,262),(38,246),(42,238),(46,232),(64,236),(78,232)]]),
    "side": dict(thr=12, close=5, open=2, carve=[], add=[],
               hint=[[(35,214),(60,214),(60,232),(68,240),(70,248),(82,250),(98,258),(107,264),(110,278),(110,290),(70,293),(27,291),(25,276),(27,262),(27,244),(28,232),(33,226)]]),
    "back": dict(thr=12, close=5, open=2, carve=[], add=[],
               hint=[[(60,216),(82,216),(83,232),(88,240),(91,248),(91,262),(90,282),(90,290),(60,291),(40,290),(34,282),(36,266),(46,256),(52,250),(58,242),(60,232)],[(98,216),(126,216),(128,232),(130,242),(132,256),(140,260),(144,270),(144,282),(142,290),(100,291),(99,260),(99,242),(99,232)]]),
    "backq": dict(thr=12, close=5, open=2, carve=[], add=[],
               hint=[[(52,230),(64,225),(92,228),(96,240),(98,250),(100,265),(100,282),(99,291),(60,291),(12,290),(10,278),(16,266),(30,260),(44,250),(50,240)]]),
}


def backdrop_model(lab):
    """Smooth backdrop estimate: median of the image border pixels per row, blended
    left-right, plus a vertical trend. Good enough for a dark soft-lit studio backdrop."""
    h, w, _ = lab.shape
    k = max(6, w // 25)
    left = np.median(lab[:, :k], axis=1)      # h x 3
    right = np.median(lab[:, -k:], axis=1)
    t = np.linspace(0, 1, w)[None, :, None]
    bg = left[:, None, :] * (1 - t) + right[:, None, :] * t
    return ndi.gaussian_filter(bg, (h / 30, 0, 0))


def refine_grabcut(big, m, p):
    """The colour test finds the light clay and sweater but drops dark shorts, boots and
    hair roots. GrabCut: sure-foreground = strong colour difference; probable-foreground =
    a heavy closing of it (fills the dark garments between the hands, legs and sweater);
    sure-background = far from that hull. Needs opencv-python."""
    import cv2
    img = cv2.cvtColor(np.asarray(big), cv2.COLOR_RGB2BGR)
    img = (255 * (img / 255.0) ** p.get("gamma", 0.45)).astype(np.uint8)
    sure = ndi.binary_erosion(m, morphology.disk(3))
    hull = ndi.binary_closing(m, morphology.disk(p.get("hull", 40)))
    hull = ndi.binary_fill_holes(hull)
    for poly in p.get("hint", []):          # hand-drawn loose polygons: probable foreground
        im = Image.new("L", big.size, 0)
        ImageDraw.Draw(im).polygon([(x * UP, y * UP) for x, y in poly], fill=255)
        hull |= np.asarray(im) > 0
    near = ndi.binary_dilation(hull, morphology.disk(p.get("margin", 14)))
    gc = np.full(m.shape, cv2.GC_BGD, np.uint8)
    gc[near] = cv2.GC_PR_BGD
    gc[hull] = cv2.GC_PR_FGD
    gc[sure] = cv2.GC_FGD
    bgd, fgd = np.zeros((1, 65)), np.zeros((1, 65))
    cv2.grabCut(img, gc, None, bgd, fgd, p.get("iters", 6), cv2.GC_INIT_WITH_MASK)
    return (gc == cv2.GC_FGD) | (gc == cv2.GC_PR_FGD)


def segment(view, p):
    rgb = Image.open(os.path.join(CROPS, f"ref_{view}.png")).convert("RGB")
    big = rgb.resize((rgb.width * UP, rgb.height * UP), Image.LANCZOS)
    a = np.asarray(big).astype(float) / 255
    a = ndi.gaussian_filter(a, (1.5, 1.5, 0)) ** p.get("gamma", 0.45)   # lift the shadows
    lab = color.rgb2lab(a)
    bg = backdrop_model(lab)
    d = np.sqrt(((lab - bg) ** 2).sum(-1))
    m = d > p["thr"]
    m = ndi.binary_closing(m, morphology.disk(p["close"]))
    m = ndi.binary_fill_holes(m)
    m = ndi.binary_opening(m, morphology.disk(p["open"]))
    if p.get("grabcut", True):
        m = refine_grabcut(big, m, p)
    for poly in p["add"]:
        im = Image.new("L", big.size, 0)
        ImageDraw.Draw(im).polygon([(x * UP, y * UP) for x, y in poly], fill=255)
        m |= np.asarray(im) > 0
    for poly in p["carve"]:
        im = Image.new("L", big.size, 0)
        ImageDraw.Draw(im).polygon([(x * UP, y * UP) for x, y in poly], fill=255)
        m &= ~(np.asarray(im) > 0)
    lbl = measure.label(m)
    if lbl.max() > 1:
        sizes = np.bincount(lbl.ravel())
        sizes[0] = 0
        m = lbl == sizes.argmax()
    m = ndi.binary_fill_holes(m)
    return rgb, big, m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--overlay", action="store_true")
    ap.add_argument("--views", default=",".join(PARAMS))
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    for view in a.views.split(","):
        rgb, big, m = segment(view, PARAMS[view])
        mask = Image.fromarray((m * 255).astype(np.uint8)).resize(rgb.size, Image.LANCZOS)
        mask.save(os.path.join(OUT, f"mask_{view}.png"))
        if a.overlay:
            edge = m ^ ndi.binary_erosion(m, morphology.disk(2))
            o = np.asarray(big).copy()
            o[edge] = (0, 255, 255)
            Image.fromarray(o).save(os.path.join(OUT, f"check_{view}.png"))
        print("mask", view, "area px:", int(np.asarray(mask).astype(bool).sum()))


if __name__ == "__main__":
    main()
