"""Calibrated reference cameras (docs/reference/ref_cameras.json) for every comparison tool.

    import ref_camera
    cam = ref_camera.make_camera("side")      # inside Blender; also sets the render frame

The cameras were fitted by tools/review/calibrate_refs.py so that the round-9 body, rendered
through them, lines up with the reference turnaround crops (renders/arthur/refcrops/ref_<view>.png,
cut from docs/reference/page01_img0.png). The render frame is the crop's aspect at 1.4x
(crop height 294 px -> 412 px). Yaw is signed: the figure in the reference turns toward the
image right as it goes front -> threeq -> side, which is a camera at negative yaw in the
orbit convention  loc = look_at + d*(sin y cos e, -cos y cos e, sin e).
"""
import json
import math
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
JSON = os.path.join(ROOT, "docs", "reference", "ref_cameras.json")
SENSOR = 36.0       # vertical sensor height (mm); sensor_fit is VERTICAL


def load():
    with open(JSON) as fh:
        return json.load(fh)


def params(view, mode="consensus", data=None):
    """Flat parameter dict for `view` from the json ('consensus' = one shared elevation/focal/
    distance, yaw per view; 'free' = the per-view free fits that bend the camera to round 9)."""
    data = data or load()
    free = data["free_fit"][view]
    if mode == "free":
        return dict(free)
    c = data["consensus"]
    v = c["views"][view]
    return dict(yaw_deg=v["yaw_deg"], elevation_deg=c["elevation_deg"], focal_mm=c["focal_mm"], distance=c["distance"],
                roll_deg=v["roll_deg"], look_at=c["look_at"], shift_x=v["shift_x"], shift_y=v["shift_y"],
                frame_px=free["frame_px"], crop_box_page01=free["crop_box_page01"])


def frame_size(view, data=None):
    return (data or load())["free_fit"][view]["frame_px"]


def make_camera(view, name=None, scene=None, set_active=True, resolution=True, mode="consensus"):
    """Create a Blender camera object for `view` ('front','threeq','side','back','backq')."""
    import bpy
    from mathutils import Matrix, Vector
    d = params(view, mode)
    sc = scene or bpy.context.scene
    cd = bpy.data.cameras.new(name or f"REF_{view}")
    cd.lens = d["focal_mm"]
    cd.sensor_fit = "VERTICAL"
    cd.sensor_height = SENSOR
    cd.shift_x, cd.shift_y = d["shift_x"], d["shift_y"]
    cam = bpy.data.objects.new(name or f"REF_{view}", cd)
    sc.collection.objects.link(cam)
    y, e = math.radians(d["yaw_deg"]), math.radians(d["elevation_deg"])
    ctr = Vector(d["look_at"])
    cam.location = ctr + Vector((math.sin(y) * math.cos(e), -math.cos(y) * math.cos(e), math.sin(e))) * d["distance"]
    q = (ctr - cam.location).to_track_quat("-Z", "Y")
    q = q @ Matrix.Rotation(math.radians(d["roll_deg"]), 3, "Z").to_quaternion()
    cam.rotation_euler = q.to_euler()
    if resolution:
        sc.render.resolution_x, sc.render.resolution_y = d["frame_px"]
        sc.render.resolution_percentage = 100
    if set_active:
        sc.camera = cam
    return cam
