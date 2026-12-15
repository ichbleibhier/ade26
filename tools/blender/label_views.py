"""Export object labels for every set camera: which objects are visible where in each render.

Run after the set build, in the same Blender process (renders nothing):
  blender -b --factory-startup -P tools/blender/build_apartment.py -P tools/blender/label_views.py -- --labels-out DIR

For each camera in build_apartment.VIEWS it samples points on every labelled object, projects
them into the frame and ray-casts from the camera, so a label is only placed where the object
is really visible (glass is see-through; walls removed for a view are ignored). Writes
DIR/<view>_labels.json with normalised image positions; tools/review/draw_labels.py draws them.
"""
import json
import math
import os
import re
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

# (name regex, label, area of the set). First match wins; objects are matched by their own
# name and then their parents' names, so pebbles inherit their jar and model parts their prop.
RULES = [
    (r"^Wall_back", "Back wall: wallpaper + plaster (removable)", "Room shell"),
    (r"^Wall_left", "Left wall (removable)", "Room shell"),
    (r"^Wall_right", "Right wall (removable)", "Room shell"),
    (r"^Ceiling", "Low sloping ceiling (removable)", "Room shell"),
    (r"^Beam", "Ceiling beams", "Room shell"),
    (r"^Floor_planks", "Worn floorboards", "Room shell"),
    (r"^Skirting", "Skirting boards", "Room shell"),
    (r"^Post_left", "Corner post", "Room shell"),
    (r"^Door_frame", "Crooked door frame", "Door"),
    (r"^Door$", "Door (ajar)", "Door"),
    (r"^Hall_dark", "Dark hallway", "Door"),
    (r"^Boot", "Old boots", "Door"),
    (r"^Window_frame", "Tall window frame", "Window"),
    (r"^Window_glass", "Rain-streaked glass", "Window"),
    (r"^Window_sill", "Window sill", "Window"),
    (r"^Window_backdrop_sky", "Night sky backdrop", "Window"),
    (r"^Window_silhouettes", "Rooftop silhouettes", "Window"),
    (r"^Curtain_rod", "Curtain rod", "Window"),
    (r"^Curtain", "Curtains", "Window"),
    (r"^Prop_potted_plant", "Struggling houseplant (CC0 model)", "Window"),
    (r"^Table_low_window", "Low table under window", "Window"),
    (r"^Jar_table", "Pebble jars", "Window"),
    (r"^Book_table_low", "Books", "Window"),
    (r"^Bed_frame", "Iron bed frame", "Bed corner"),
    (r"^Bed_mattress", "Mattress", "Bed corner"),
    (r"^Bed_blanket", "Knitted blanket", "Bed corner"),
    (r"^Bed_sheet", "Sheet", "Bed corner"),
    (r"^Bed_springs", "Bed springs", "Bed corner"),
    (r"^Pillow", "Pillows", "Bed corner"),
    (r"^Bedside_table", "Bedside table", "Bed corner"),
    (r"^TableLamp", "Bedside lamp", "Bed corner"),
    (r"^Prop_alarm_clock", "Alarm clock (CC0 model)", "Bed corner"),
    (r"^Jar_bedside", "Jar", "Bed corner"),
    (r"^Dumbbell", "Dumbbells", "Bed corner"),
    (r"^Exercise_mat", "Exercise mat", "Bed corner"),
    (r"^Desk$", "Desk", "Desk corner"),
    (r"^Chair", "Chair", "Desk corner"),
    (r"^(Prop_desk_lamp|DeskLamp)", "Desk lamp (CC0 model)", "Desk corner"),
    (r"^Mug", "Clay mug", "Desk corner"),
    (r"^Paper", "Workout notes", "Desk corner"),
    (r"^Pencil", "Pencil", "Desk corner"),
    (r"^(Collection_shelf|Shelf_board|Shelving_uprights)", "Collection shelf (8 separate boards)", "Collection shelf"),
    (r"^Jar_shelving", "Pebble jars", "Collection shelf"),
    (r"^Book_shelving", "Books", "Collection shelf"),
    (r"^Bucket", "Bucket", "Collection shelf"),
    (r"^Poster", "Strongman poster", "Wall dressing"),
    (r"^Calendar", "Workout calendar", "Wall dressing"),
    (r"^(Photo|Prop_hanging_picture_frame)", "Old photographs (CC0 frames)", "Wall dressing"),
    (r"^Shelf_upper_wall", "Wall shelf", "Wall dressing"),
    (r"^Jar_shelf_", "Jars", "Wall dressing"),
    (r"^Book_upper_shelf", "Books", "Wall dressing"),
    (r"^Bottle_shelf", "Bottle", "Wall dressing"),
    (r"^Shelf_left_wall", "Left wall shelf", "Wall dressing"),
    (r"^Book_left_shelf", "Books", "Wall dressing"),
    (r"^Box_left_shelf", "Box", "Wall dressing"),
    (r"^Wallpaper_peel", "Peeling wallpaper", "Wall dressing"),
    (r"^Bulb", "Bare hanging bulb", "Lights"),
    (r"^Prop_vintage_wooden_drawer", "Chest of drawers (CC0 model)", "Foreground"),
    (r"^Book_chest_top", "Books", "Foreground"),
    (r"^(Crate_left|Prop_wooden_crate)", "Crate", "Foreground"),
    (r"^Jar_crate", "Jar", "Foreground"),
    (r"^Rug", "Braided rug", "Foreground"),
    (r"^Book_table_floor", "Book stack", "Foreground"),
]
VIEWS = {"wide": "Cam_wide_establishing", "s02": "Cam_s02_medium_bed", "s08": "Cam_s08_shelf_dolly",
         "s09": "Cam_s09_calendar", "s11": "Cam_s11_shelf_macro", "overview": "Cam_overview",
         **{f"mat_{k}": f"Cam_mat_{k}" for k in ("floor", "wallpaper", "plaster", "blanket", "jar", "poster", "desk", "mug")}}
HIDDEN_FOR = {"overview": re.compile(r"^(Ceiling|Wall_right|Beam|Window_backdrop_sky|Window_silhouettes)")}
MARKS = {"Mark_arthur_bed_edge": "Arthur's mark: sits on bed edge", "Mark_arthur_standing": "Arthur's mark: standing",
         "Mark_arthur_desk": "Arthur's mark: at the desk"}


def rule_for(ob):
    o = ob
    while o is not None:
        for pat, label, area in RULES:
            if re.match(pat, o.name):
                return label, area, o.name
        o = o.parent
    return None


def samples(ob, n=48):
    if ob.type != "MESH":
        return []
    me = ob.data
    vs = me.vertices
    if not len(vs):
        return []
    step = max(1, len(vs) // n)
    mw = ob.matrix_world
    pts = [mw @ vs[i].co for i in range(0, len(vs), step)]
    c = sum((mw @ Vector(b) for b in ob.bound_box), Vector()) / 8.0
    return pts + [c]


def first_solid_hit(scene, dg, origin, target, hidden):
    d = target - origin
    dist = d.length
    d.normalize()
    o = origin.copy()
    travelled = 0.0
    for _ in range(12):
        ok, loc, _n, _i, hit, _m = scene.ray_cast(dg, o, d, distance=dist - travelled + 1e-3)
        if not ok:
            return None
        name = hit.original.name if hasattr(hit, "original") else hit.name
        if not (hidden and hidden.match(name)):
            return hit.original if hasattr(hit, "original") else hit
        step = (loc - o).length + 1e-4
        travelled += step
        o = loc + d * 1e-4
    return None


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = argv[argv.index("--labels-out") + 1] if "--labels-out" in argv else "renders/set/apartment/labels"
    os.makedirs(out, exist_ok=True)
    scene = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get()
    objs = [o for o in scene.objects if o.type == "MESH" and o.visible_get() and rule_for(o)]
    for view, cam_name in VIEWS.items():
        cam = bpy.data.objects.get(cam_name)
        if cam is None:
            continue
        scene.camera = cam
        scene.render.resolution_x, scene.render.resolution_y = (
            (1920, 864) if view == "wide" else (1280, 960) if view.startswith("mat_") else (1920, 1080))
        scene.frame_set(60 if view == "s08" else 1)
        dg = bpy.context.evaluated_depsgraph_get()
        cpos = cam.matrix_world.translation.copy()
        hidden = HIDDEN_FOR.get(view)
        found = {}
        for ob in objs:
            if hidden and hidden.match(ob.name):
                continue
            label, area, key = rule_for(ob)
            for p in samples(ob):
                v = world_to_camera_view(scene, cam, p)
                if v.z <= 0 or not (0.02 < v.x < 0.98 and 0.02 < v.y < 0.98):
                    continue
                # the first thing the camera sees along this ray must belong to the same label
                hit = first_solid_hit(scene, dg, cpos, p + (p - cpos).normalized() * 0.002, hidden)
                hr = rule_for(hit) if hit is not None else None
                if hr is None or hr[0] != label or hr[1] != area:
                    continue
                found.setdefault((label, area), []).append((v.x, 1.0 - v.y))
        items = []
        for (label, area), pts in found.items():
            if len(pts) < 2:
                continue
            mx = sorted(p[0] for p in pts)[len(pts) // 2]
            my = sorted(p[1] for p in pts)[len(pts) // 2]
            ax, ay = min(pts, key=lambda q: (q[0] - mx) ** 2 + (q[1] - my) ** 2)
            items.append({"label": label, "area": area, "x": ax, "y": ay, "n": len(pts)})
        for mk, text in MARKS.items():
            ob = bpy.data.objects.get(mk)
            if ob is None:
                continue
            v = world_to_camera_view(scene, cam, ob.matrix_world.translation)
            if v.z > 0 and 0.02 < v.x < 0.98 and 0.02 < v.y < 0.98:
                items.append({"label": text, "area": "Character marks", "x": v.x, "y": 1.0 - v.y, "n": 1})
        with open(os.path.join(out, f"{view}_labels.json"), "w", encoding="utf-8") as f:
            json.dump({"view": view, "camera": cam_name, "items": items}, f, indent=1)
        print(f"labels {view}: {len(items)}", flush=True)


main()
