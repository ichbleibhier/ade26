"""Shared helpers for the generated-model character lane (tools/genmodel/).

Run the genmodel scripts with the E:/tools3d venv python (numpy, scipy, trimesh, pymeshlab,
cv2, skimage). Blender is used only for review renders and remeshing (see blender_run()).

* Paths: ROOT, OUT (assets/meshes/arthur_r10/genmodel), REN (renders/arthur/r10_genmodel),
  SCRATCH (E:/tools3d/tmp/genmodel; never C:).
* Cameras: numpy re-implementation of tools/review/ref_camera.make_camera (consensus turntable
  cameras, docs/reference/ref_cameras.json). project(view, P, S) returns pixel coordinates in
  the reference crop (page01 crop box of that view) at S x crop resolution, plus depth.
* Reference: ref_image(view, S) (crop of page01, upsampled), ref_mask(view, S).
"""
import json
import math
import os
import subprocess
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "assets", "meshes", "arthur_r10", "genmodel")
REN = os.path.join(ROOT, "renders", "arthur", "r10_genmodel")
SCRATCH = os.environ.get("GENMODEL_SCRATCH", r"E:\tools3d\tmp\genmodel")
GUIDES = os.path.join(ROOT, "assets", "external", "hunyuan_guides")
OLD = os.path.join(ROOT, "assets", "meshes", "arthur")
BLENDER = os.environ.get("BLENDER", os.path.join(os.path.expanduser("~"), "Blender", "blender-5.3.1-windows-x64", "blender.exe"))
CAMS = os.path.join(ROOT, "docs", "reference", "ref_cameras.json")
PAGE = os.path.join(ROOT, "docs", "reference", "page01_img0.png")
MASKS = os.path.join(ROOT, "renders", "arthur", "refcrops", "masks")
BOXES = {"front": (432, 12, 632, 306), "threeq": (632, 12, 800, 306), "side": (800, 12, 925, 306),
         "back": (925, 12, 1112, 306), "backq": (1112, 12, 1245, 306)}
VIEWS = ["front", "threeq", "side", "back", "backq"]
CROP_H = 294
SENSOR = 36.0

# part labels (index = label id)
PARTS = ["skin", "sweater", "shorts", "suspenders", "socks", "boots", "hair"]
PART_RGB = {"skin": (0.58, 0.40, 0.30), "sweater": (0.55, 0.36, 0.10), "shorts": (0.17, 0.12, 0.09),
            "suspenders": (0.20, 0.15, 0.12), "socks": (0.74, 0.69, 0.60), "boots": (0.11, 0.08, 0.06),
            "hair": (0.24, 0.15, 0.10), "body": (0.58, 0.40, 0.30), "head": (0.58, 0.40, 0.30),
            "hands": (0.58, 0.40, 0.30), "legs": (0.58, 0.40, 0.30)}
# label-map colours (distinct, for diagnostics only)
LABEL_RGB = {"skin": (0.95, 0.70, 0.55), "sweater": (0.95, 0.75, 0.05), "shorts": (0.35, 0.20, 0.10),
             "suspenders": (0.20, 0.45, 0.95), "socks": (0.95, 0.95, 0.95), "boots": (0.10, 0.10, 0.10),
             "hair": (0.70, 0.10, 0.60)}


def tlib():
    import trimesh
    return trimesh


def load_mesh(path):
    trimesh = tlib()
    m = trimesh.load(path, process=False)
    return np.asarray(m.vertices, np.float64), np.asarray(m.faces, np.int64)


def save_mesh(path, v, f, colors=None):
    trimesh = tlib()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    m = trimesh.Trimesh(v, f, process=False)
    if colors is not None:
        m.visual.vertex_colors = colors
    m.export(path)


# ------------------------------------------------------------------ cameras
def cam_params(view):
    d = json.load(open(CAMS))
    c = d["consensus"]
    v = c["views"][view]
    fw, fh = d["free_fit"][view]["frame_px"]
    return dict(yaw=v["yaw_deg"], elev=c["elevation_deg"], focal=c["focal_mm"], dist=c["distance"],
                roll=v["roll_deg"], look=np.array(c["look_at"], float), sx=v["shift_x"], sy=v["shift_y"],
                frame=(fw, fh))


def cam_frame(view):
    """Camera location and orthonormal basis (right, up, forward), as Blender's
    to_track_quat('-Z','Y') with roll 0 (all consensus views have roll 0)."""
    p = cam_params(view)
    y, e = math.radians(p["yaw"]), math.radians(p["elev"])
    loc = p["look"] + p["dist"] * np.array([math.sin(y) * math.cos(e), -math.cos(y) * math.cos(e), math.sin(e)])
    fwd = p["look"] - loc
    fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, [0, 0, 1.0])
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    if abs(p["roll"]) > 1e-6:
        r = math.radians(p["roll"])
        right, up = right * math.cos(r) + up * math.sin(r), -right * math.sin(r) + up * math.cos(r)
    return loc, right, up, fwd, p


def crop_size(view, S=1):
    b = BOXES[view]
    return int(round((b[2] - b[0]) * S)), int(round((b[3] - b[1]) * S))


def project(view, P, S=1.0):
    """World points -> (u, v) pixels in the view's reference crop at S x, and depth."""
    loc, right, up, fwd, p = cam_frame(view)
    d = P - loc
    xc, yc, zc = d @ right, d @ up, d @ fwd
    fw, fh = p["frame"]
    # Blender frame (fw x fh px, vertical sensor fit; shift in units of frame height)
    k = p["focal"] / SENSOR * fh
    u = fw / 2 + k * xc / zc - p["sx"] * fh       # lens shift moves the window, not the scene
    v = fh / 2 - k * yc / zc + p["sy"] * fh
    W, H = crop_size(view, S)
    return np.stack([u * W / fw, v * H / fh], 1), zc


def view_dir(view):
    loc, right, up, fwd, p = cam_frame(view)
    return fwd, loc


def ref_image(view, S=1, interp=None):
    import cv2
    sheet = cv2.imread(PAGE)
    x0, y0, x1, y1 = BOXES[view]
    im = sheet[y0:y1, x0:x1]
    if S != 1:
        im = cv2.resize(im, crop_size(view, S), interpolation=interp or cv2.INTER_CUBIC)
    return im


def ref_mask(view, S=1):
    import cv2
    m = cv2.imread(os.path.join(MASKS, f"mask_{view}.png"), 0)
    if S != 1:
        m = cv2.resize(m, crop_size(view, S), interpolation=cv2.INTER_LINEAR)
    return m > 127


def raster_mask(view, v, f, S=1.0):
    """Filled silhouette of a triangle mesh in the crop frame (cv2.fillPoly, no depth)."""
    import cv2
    uv, _ = project(view, v, S)
    W, H = crop_size(view, S)
    img = np.zeros((H, W), np.uint8)
    tri = np.round(uv[f] * 8).astype(np.int32)        # 3 bits subpixel
    cv2.fillPoly(img, list(tri), 255, lineType=cv2.LINE_8, shift=3)
    return img > 0


def zbuffer_visible(view, v, f, S=4.0, eps=0.004, normals=None):
    """Per-vertex visibility in a view: a depth buffer from densely splatted triangle samples,
    vertex visible if its depth is within eps of the buffer. Also returns uv."""
    uv, z = project(view, v, S)
    W, H = crop_size(view, S)
    # samples: vertices + face centroids + edge midpoints (dense meshes: enough coverage)
    pts_uv = [uv, uv[f].mean(1), (uv[f[:, 0]] + uv[f[:, 1]]) / 2, (uv[f[:, 1]] + uv[f[:, 2]]) / 2,
              (uv[f[:, 2]] + uv[f[:, 0]]) / 2]
    pts_z = [z, z[f].mean(1), (z[f[:, 0]] + z[f[:, 1]]) / 2, (z[f[:, 1]] + z[f[:, 2]]) / 2, (z[f[:, 2]] + z[f[:, 0]]) / 2]
    U = np.concatenate(pts_uv)
    Z = np.concatenate(pts_z)
    zb = np.full(H * W, np.inf)
    xi = np.clip(np.floor(U[:, 0]).astype(int), 0, W - 1)
    yi = np.clip(np.floor(U[:, 1]).astype(int), 0, H - 1)
    np.minimum.at(zb, yi * W + xi, Z)
    zb = zb.reshape(H, W)
    # close small holes: 3x3 min filter on finite values
    from scipy import ndimage
    zf = np.where(np.isfinite(zb), zb, 1e9)
    zb2 = ndimage.minimum_filter(zf, size=3)
    vx = np.clip(np.floor(uv[:, 0]).astype(int), 0, W - 1)
    vy = np.clip(np.floor(uv[:, 1]).astype(int), 0, H - 1)
    vis = z <= zb2[vy, vx] + eps
    if normals is not None:
        fwd, _ = view_dir(view)
        vis &= (normals @ fwd) < -0.05
    return vis, uv, zb2


# ------------------------------------------------------------------ Blender
def blender_run(script, args, owner="genmodel", timeout=3600, check_token=None):
    """Run Blender headless on `script` with the machine-wide render lock held."""
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    from render_lock import render_lock
    cmd = [BLENDER, "-b", "--factory-startup", "-P", script, "--"] + [str(a) for a in args]
    with render_lock(owner):
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if check_token and check_token not in r.stdout:
        print(r.stdout[-4000:], r.stderr[-3000:])
        raise SystemExit(f"blender run failed: {script}")
    return r


# ------------------------------------------------------------------ generic projectors
class Projector:
    """A view = image + mask + a world->pixel projection.
    kind 'cam': calibrated reference camera on the page01 crop (S x upsampled).
    kind 'ortho': orthographic view of a Hunyuan input image (orbit yaw y, scale a px/unit,
    offsets bu, bv; u = a*(P.right) + bu, v = -a*P.z + bv)."""

    def __init__(self, name, kind, image, mask, S=1.0, ortho=None):
        self.name, self.kind, self.image, self.mask, self.S = name, kind, image, mask, S
        self.ortho = ortho
        self.H, self.W = mask.shape

    def basis(self):
        if self.kind == "cam":
            loc, right, up, fwd, p = cam_frame(self.name)
            return right, fwd
        y = math.radians(self.ortho["yaw"])
        fwd = np.array([-math.sin(y), math.cos(y), 0.0])
        return np.array([math.cos(y), math.sin(y), 0.0]), fwd

    def project(self, P):
        if self.kind == "cam":
            return project(self.name, P, self.S)
        o = self.ortho
        right, fwd = self.basis()
        return np.stack([o["a"] * (P @ right) + o["bu"], -o["a"] * P[:, 2] + o["bv"]], 1), P @ fwd

    def fwd_at(self, P):
        """Viewing direction per point (unit), for facing tests."""
        if self.kind == "cam":
            loc = cam_frame(self.name)[0]
            d = P - loc
            return d / np.linalg.norm(d, axis=1, keepdims=True)
        return np.broadcast_to(self.basis()[1], P.shape)


def cam_projector(view, S=4):
    import cv2
    return Projector(view, "cam", ref_image(view, S), ref_mask(view, S), S)


def input_image(path):
    """Hunyuan input RGBA -> BGR image, alpha mask."""
    import cv2
    a = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    return a[..., :3].copy(), a[..., 3] > 127


def raster(proj, v, f):
    import cv2
    uv, _ = proj.project(v)
    img = np.zeros((proj.H, proj.W), np.uint8)
    tri = np.round(uv[f] * 8).astype(np.int32)
    cv2.fillPoly(img, list(tri), 255, lineType=cv2.LINE_8, shift=3)
    return img > 0


def visibility(proj, v, f, normals, eps=0.004, facing=0.05):
    """Per-vertex visibility (splatted depth buffer) and pixel coordinates in a projector."""
    from scipy import ndimage
    uv, z = proj.project(v)
    W, H = proj.W, proj.H
    U = np.concatenate([uv, uv[f].mean(1), (uv[f[:, 0]] + uv[f[:, 1]]) / 2, (uv[f[:, 1]] + uv[f[:, 2]]) / 2,
                        (uv[f[:, 2]] + uv[f[:, 0]]) / 2])
    Z = np.concatenate([z, z[f].mean(1), (z[f[:, 0]] + z[f[:, 1]]) / 2, (z[f[:, 1]] + z[f[:, 2]]) / 2,
                        (z[f[:, 2]] + z[f[:, 0]]) / 2])
    zb = np.full(H * W, 1e9)
    xi = np.clip(np.floor(U[:, 0]).astype(int), 0, W - 1)
    yi = np.clip(np.floor(U[:, 1]).astype(int), 0, H - 1)
    np.minimum.at(zb, yi * W + xi, Z)
    zb = ndimage.minimum_filter(zb.reshape(H, W), size=3)
    vx = np.clip(np.floor(uv[:, 0]).astype(int), 0, W - 1)
    vy = np.clip(np.floor(uv[:, 1]).astype(int), 0, H - 1)
    cosang = -(normals * proj.fwd_at(v)).sum(1)
    vis = (z <= zb[vy, vx] + eps) & (cosang > facing)
    inside = (uv[:, 0] >= 0) & (uv[:, 0] < W) & (uv[:, 1] >= 0) & (uv[:, 1] < H)
    return vis & inside, uv, cosang
