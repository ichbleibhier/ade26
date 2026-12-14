"""Validation-only additions for build_arthur.py (kept in their own module so the other
lanes' code in build_arthur.py stays untouched). Imported by build_arthur.py.

* light_refmatch  - rig that approximates the reference sheet's lighting
* apply_clay      - one neutral matte clay material on everything (geometry-only renders)
* apply_idmask    - flat emission colour per garment/part (exact visible-region masks)
* fit_camera      - matched camera: level camera at height `hc`, lens `lens`; distance and lens
                    shift are solved so the figure's projected bounding box lands on the same
                    place in the frame as the reference crop's figure mask
* fit_camera_pts  - same idea, fitted to named 3D landmarks (face close-up)
* landmarks3d / dump_landmarks - 3D facial/hand landmarks projected through the camera
"""
import json
import math
import os

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

# sRGB colours written to the id-mask renders (Standard view transform, 1 sample, no AA).
ID_COLOURS = {
    "skin": (255, 0, 0), "hair": (0, 255, 0), "sweater": (0, 0, 255), "shorts": (255, 255, 0),
    "socks": (0, 255, 255), "boots": (255, 0, 255), "straps": (255, 128, 0), "eye": (255, 255, 255),
}
PART_KIND = (("head", "skin"), ("body_skin", "skin"), ("hair", "hair"), ("sweater", "sweater"),
             ("shorts", "shorts"), ("socks", "socks"), ("boots", "boots"), ("eye", "eye"),
             ("suspender", "straps"), ("buckle", "straps"), ("strap", "straps"))
LM3D = {}


def _lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def arthur_meshes():
    return [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("Arthur_")]


def kind_of(obj):
    n = obj.name.lower()
    for key, kind in PART_KIND:
        if key in n:
            return kind
    return None


# ---------------------------------------------------------------- materials
def _principled(name, base, rough, extra=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*base, 1.0)
    b.inputs["Roughness"].default_value = rough
    for k, v in (extra or {}).items():
        if k in b.inputs:
            b.inputs[k].default_value = v
    return m


def apply_clay():
    """Geometry-only look: one matte clay for everything, eyes plain off-white."""
    clay = _principled("val_clay", (0.55, 0.45, 0.38), 0.8)
    eye = _principled("val_eye", (0.85, 0.83, 0.76), 0.45)
    for o in arthur_meshes():
        mat = eye if kind_of(o) == "eye" else clay
        o.data.materials.clear()
        o.data.materials.append(mat)
        o.active_material_index = 0
        for mod in o.modifiers:
            if mod.type == "DISPLACE":
                mod.show_render = False


def apply_idmask(hide_names=("Backdrop",)):
    mats = {}
    for kind, rgb in ID_COLOURS.items():
        m = bpy.data.materials.new("id_" + kind)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (*[_lin(c) for c in rgb], 1.0)
        em.inputs["Strength"].default_value = 1.0
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(em.outputs[0], out.inputs[0])
        mats[kind] = m
    for o in bpy.data.objects:
        if o.type != "MESH":
            continue
        if o.name.startswith("Arthur_"):
            k = kind_of(o) or "skin"
            o.data.materials.clear()
            o.data.materials.append(mats[k])
        elif any(h in o.name for h in hide_names):
            o.hide_render = True
    sc = bpy.context.scene
    sc.render.film_transparent = True
    sc.cycles.use_denoising = False
    sc.cycles.filter_width = 0.01          # hard edges: exact class per pixel
    sc.cycles.samples = 4
    sc.cycles.max_bounces = 0


def hide_backdrop_from_camera():
    for o in bpy.data.objects:
        if o.name.startswith("Backdrop"):
            o.visible_camera = False


# ---------------------------------------------------------------- lighting
def light_refmatch(B, coll, mats):
    """Approximation of the character-sheet turnaround lighting (docs/reference/page01_img0.png):
    near-black warm brown backdrop, soft warm key from front-left and above, weak fill from the
    right, a subtle warm rim from behind, low-key overall. Tuned by eye against renders/arthur/
    refcrops/ref_*.png; see docs/LOOKDEV.md."""
    bd = _principled("val_backdrop_brown", (0.016, 0.010, 0.007), 0.95)
    B.add_sweep(bd, coll)
    B.area("Ref_key", (-1.5, -2.1, 2.2), (0, 0, 0.62), 105, (1.0, 0.80, 0.60), 1.7, coll)
    B.area("Ref_fill", (2.0, -1.8, 0.9), (0, 0, 0.5), 6, (0.95, 0.80, 0.68), 2.6, coll)
    B.area("Ref_rim", (0.9, 2.0, 1.5), (0, 0, 0.7), 45, (1.0, 0.78, 0.58), 1.0, coll)
    B.area("Ref_rim2", (-1.2, 1.8, 1.3), (0, 0, 0.7), 14, (1.0, 0.78, 0.6), 1.0, coll)
    B.area("Ref_floor_bounce", (0.0, -1.6, 0.1), (0, 0, 0.35), 4, (1.0, 0.8, 0.6), 2.0, coll)
    B.world((0.006, 0.0045, 0.0035, 1.0))


# ---------------------------------------------------------------- camera fitting
def _verts_world(objs):
    chunks = []
    for o in objs:
        me = o.data
        n = len(me.vertices)
        co = np.empty(n * 3, dtype=np.float64)
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        M = np.array(o.matrix_world)
        chunks.append(co @ M[:3, :3].T + M[:3, 3])
    return np.concatenate(chunks) if chunks else np.zeros((0, 3))


def _project(P, d, hc, lens, aspect, sx=0.0, sy=0.0, sensor=36.0):
    """Pinhole projection for a camera at (0,-d,hc) looking along +Y (level).
    Returns (u, v) as image fractions (v from the top). Portrait/landscape follow Blender's
    AUTO sensor fit: the sensor width applies to the larger dimension."""
    depth = P[:, 1] + d
    f = sensor / lens
    if aspect <= 1.0:                      # portrait: sensor spans the height
        vs = f
        us = f * aspect
    else:
        us = f
        vs = f / aspect
    u = 0.5 + P[:, 0] / (depth * us) - sx * (1.0 if aspect > 1 else 1 / aspect)
    v = 0.5 - (P[:, 2] - hc) / (depth * vs) + sy * (1.0 if aspect <= 1 else aspect)
    return u, v


def fit_camera(cam_data, cam_obj, objs, res, lens, hc, top, bottom, ucentre):
    """Place a level camera so the projected bbox spans v in [top, bottom] and is centred at
    u = ucentre (fractions of the frame, from the top-left)."""
    P = _verts_world(objs)
    aspect = res[0] / res[1]
    d = 2.5
    for _ in range(12):
        u, v = _project(P, d, hc, lens, aspect)
        ext = v.max() - v.min()
        d *= ext / (bottom - top)
    u, v = _project(P, d, hc, lens, aspect)
    cu = 0.5 * (u.min() + u.max())
    sy = top - v.min()
    sx = cu - ucentre
    cam_data.lens = lens
    cam_data.sensor_width = 36
    cam_data.sensor_fit = "AUTO"
    # Blender lens shift is in units of the larger frame dimension; a positive shift moves the
    # subject left/down in the image.
    if aspect <= 1.0:
        cam_data.shift_y, cam_data.shift_x = sy, sx * aspect
    else:
        cam_data.shift_y, cam_data.shift_x = sy / aspect, sx
    cam_obj.location = (0.0, -d, hc)
    cam_obj.rotation_euler = (math.pi / 2, 0.0, 0.0)
    return d


def fit_camera_pts(cam_data, cam_obj, pts3d, targets, res, lens, hc):
    """Least-squares fit of distance and shift so the 3D points land on the target (u, v)."""
    P = np.array(pts3d, float)
    T = np.array(targets, float)
    aspect = res[0] / res[1]
    best = None
    for d in np.linspace(0.3, 3.0, 541):
        u, v = _project(P, d, hc, lens, aspect)
        su, sv = (T[:, 0] - u).mean(), (T[:, 1] - v).mean()
        err = ((u + su - T[:, 0]) ** 2 + (v + sv - T[:, 1]) ** 2).sum()
        if best is None or err < best[0]:
            best = (err, d, su, sv)
    _, d, su, sv = best
    cam_data.lens = lens
    cam_data.sensor_width = 36
    cam_data.sensor_fit = "AUTO"
    # u' = u - sx*(1/aspect if portrait)  ->  shift_x = -su * aspect (portrait)
    cam_data.shift_x = -su * (aspect if aspect <= 1 else 1.0)
    cam_data.shift_y = sv * (1.0 if aspect <= 1 else 1.0 / aspect)
    cam_obj.location = (0.0, -d, hc)
    cam_obj.rotation_euler = (math.pi / 2, 0.0, 0.0)
    return d


# ---------------------------------------------------------------- landmarks
# Sculpt-intent positions (x, z) in character space after the head offset; y is found by a ray
# onto the head/hair mesh. Source: constants in tools/sculpt/arthur_sculpt.py (mouth, brows).
OFFSET = Vector((0.0, -0.032, -0.012))
RAY_POINTS = {
    "mouth_corner_R": ("head", -0.042, 0.7545), "mouth_corner_L": ("head", 0.043, 0.7545),
    "mouth_centre": ("head", 0.0, 0.7585),
    "brow_R_inner": ("hair", -0.012, 0.894), "brow_R_outer": ("hair", -0.078, 0.878),
    "brow_L_inner": ("hair", 0.014, 0.896), "brow_L_outer": ("hair", 0.078, 0.880),
}


def landmarks3d(L, bvh_of):
    """3D landmark dictionary in character space (root unrotated). Mesh-derived points are
    found from the actual head mesh so they follow the sculpt; see docs for the heuristics."""
    bpy.context.view_layer.update()
    out = {}
    head = bpy.data.objects.get("Arthur_head")
    hair = bpy.data.objects.get("Arthur_hair")
    r = L["eye_radius"]
    gx, _, gz = L["gaze"]
    d = Vector((gx * 0.3, -1.0, gz - 0.9)).normalized()
    for side, c in L["eyes"].items():
        out[f"eye_{side}"] = Vector(c)
        out[f"pupil_{side}"] = Vector(c) + d * r
    if head is not None:
        V = _verts_world([head])
        sel = (np.abs(V[:, 0]) < 0.05) & (V[:, 2] > 0.78) & (V[:, 2] < 0.87)
        if sel.any():
            i = np.argmin(np.where(sel, V[:, 1], 9))
            out["nose_tip"] = Vector(V[i])
        sel = (np.abs(V[:, 0]) < 0.05) & (V[:, 2] > 0.69) & (V[:, 2] < 0.77)
        if sel.any():
            i = np.argmin(np.where(sel, V[:, 1], 9))
            out["chin"] = Vector(V[i])
        for side, sgn in (("R", -1), ("L", 1)):
            ear = V[(V[:, 0] * sgn) > 0.115]
            ear = ear[(ear[:, 2] > 0.7) & (ear[:, 2] < 0.95)]
            if len(ear):
                out[f"ear_{side}_top"] = Vector(ear[np.argmax(ear[:, 2])])
                out[f"ear_{side}_bottom"] = Vector(ear[np.argmin(ear[:, 2])])
                out[f"ear_{side}_outer"] = Vector(ear[np.argmax(ear[:, 0] * sgn)])
        trees = {"head": bvh_of([head])}
        if hair is not None:
            trees["hair"] = bvh_of([hair])
        for name, (which, x, z) in RAY_POINTS.items():
            t = trees.get(which)
            if t is None:
                continue
            hit = t.ray_cast(Vector((x, -1.0, z)), Vector((0, 1, 0)))
            if hit[0] is not None:
                out[name] = hit[0]
    for side in ("R", "L"):
        h = L.get("hands", {}).get(side)
        w = L["wrist"][side]
        if h:
            tips = np.array([f[-1] for f in h["fingers"]]).mean(0)
            out[f"hand_{side}"] = Vector(w) * 0.3 + Vector(tips) * 0.7
        out[f"wrist_{side}"] = Vector(w)
    LM3D.clear()
    LM3D.update(out)
    return out


def dump_landmarks(scene, cam, root, path, res):
    pts = {}
    for k, p in LM3D.items():
        w = root.matrix_world @ p
        c = world_to_camera_view(scene, cam, w)
        pts[k] = [round(c.x, 5), round(1 - c.y, 5), round(c.z, 4)]
    with open(path, "w") as fh:
        json.dump({"res": list(res), "points": pts}, fh, indent=1)
