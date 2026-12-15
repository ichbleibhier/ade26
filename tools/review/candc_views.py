"""Large head views of a head candidate next to the reference (round 10, gate A).

    python tools/review/candc_views.py OUT_DIR HEAD.ply HAIR.ply EYES.json [--tag NAME] [--no-body]

Renders (Workbench clay, studio light + cavity, one Blender job under the machine-wide render
lock) and lays out, per tag (default "cand"):
  <tag>_front_vs_ref.png   Neutral expression | turnaround front | render front (with hair)
  <tag>_side_vs_ref.png    turnaround side | render side (camera on his right, face to image right)
  <tag>_closeup_vs_ref.png close-up crop | render from below on his right (the close-up angle)
  <tag>_nohair.png         front / three-quarter / side without hair or brows
  <tag>_eyes.png           eye close-up (front, slightly below)
  <tag>_mouth.png          mouth / chin close-up (front and three-quarter)
The round-9 sweater, body skin and suspenders are added for context (collar fit) unless
--no-body. Eyes: white balls + near-flush pupils from EYES.json exactly as r10_sheets.py
builds them. Nothing is scored; the sheets are for eyes.
"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools"))
BLENDER = os.environ.get("BLENDER", os.path.join(os.path.expanduser("~"), "Blender", "blender-5.3.1-windows-x64", "blender.exe"))
R9 = os.path.join(ROOT, "assets", "meshes", "arthur")
REF = os.path.join(ROOT, "docs", "reference")
SKIN, HAIR, SWEATER = (0.62, 0.47, 0.37), (0.3, 0.2, 0.15), (0.55, 0.4, 0.18)

# camera specs: centre, yaw (deg, + = camera toward his left / +X), elevation (deg), distance, lens, res
VIEWS = {
    "front":   ((0.0, -0.08, 0.89), 0, -4, 1.6, 85, (900, 900), True, True),
    "side":    ((0.0, -0.08, 0.89), -90, -4, 1.6, 85, (900, 900), True, True),
    "closeup": ((0.0, -0.08, 0.88), -24, -16, 1.6, 85, (900, 900), True, True),
    "nh_front": ((0.0, -0.08, 0.88), 0, -4, 1.6, 85, (700, 700), False, True),
    "nh_threeq": ((0.0, -0.08, 0.88), -35, -4, 1.6, 85, (700, 700), False, True),
    "nh_side": ((0.0, -0.08, 0.88), -90, -4, 1.6, 85, (700, 700), False, True),
    "eyes":    ((0.0, -0.14, 0.918), 0, -6, 0.75, 85, (1000, 500), True, False),
    "eyes_q":  ((0.0, -0.14, 0.918), -30, -6, 0.75, 85, (1000, 500), True, False),
    "mouth":   ((0.0, -0.14, 0.79), 0, -4, 0.75, 85, (800, 600), False, False),
    "mouth_q": ((0.0, -0.14, 0.79), -35, -4, 0.75, 85, (800, 600), False, False),
}

BL = r'''
import bpy, bmesh, sys, json, math
from mathutils import Vector
job = json.load(open(sys.argv[sys.argv.index("--") + 1]))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "BLENDER_WORKBENCH"
sc.view_settings.view_transform = "Standard"
sh = sc.display.shading
sh.light, sh.color_type, sh.show_cavity, sh.cavity_type, sh.show_shadows = "STUDIO", "OBJECT", True, "BOTH", False
sc.world = bpy.data.worlds.new("w"); sc.world.color = (0.08, 0.08, 0.08)
objs = {}
for name, p, rgb in job["plys"]:
    bpy.ops.wm.ply_import(filepath=p)
    o = bpy.context.selected_objects[0]
    o.name = name
    o.color = tuple(rgb) + (1.0,)
    for f in o.data.polygons:
        f.use_smooth = True
    objs[name] = o
L = json.load(open(job["eyes"]))
r, S = L["eye_radius"], L["head_scale"]
g = Vector(L["gaze"]).normalized()
off = S * (r / S - 0.016 + 0.0018)
for side, c in L["eyes"].items():
    for kind, rad, d, rgb in (("eye", r, Vector((0, 0, 0)), (0.86, 0.83, 0.76)), ("pupil", 0.016 * S, g * off, (0.04, 0.03, 0.03))):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=rad)
        bmesh.ops.translate(bm, vec=d, verts=bm.verts)
        me = bpy.data.meshes.new(kind + side); bm.to_mesh(me); bm.free()
        e = bpy.data.objects.new(kind + side, me); sc.collection.objects.link(e)
        e.location = c; e.color = rgb + (1.0,)
        for f in me.polygons:
            f.use_smooth = True
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
for v in job["views"]:
    name, ctr, yaw, elev, dist, lens, res, hair, body = v
    for k, o in objs.items():
        o.hide_render = (k == "hair" and not hair) or (k.startswith("body_") and not body)
    cam.data.lens = lens
    y, e = math.radians(yaw), math.radians(elev)
    ctr = Vector(ctr)
    cam.location = ctr + Vector((math.sin(y) * math.cos(e), -math.cos(y) * math.cos(e), math.sin(e))) * dist
    cam.rotation_euler = (ctr - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = job["out"] + "/_r_" + name + ".png"
    bpy.ops.render.render(write_still=True)
print("candc views done")
'''


def main():
    from PIL import Image, ImageDraw
    from render_lock import render_lock
    args = sys.argv[1:]
    tag, body = "cand", True
    if "--tag" in args:
        i = args.index("--tag"); tag = args[i + 1]; del args[i:i + 2]
    if "--no-body" in args:
        args.remove("--no-body"); body = False
    out, head, hair, eyes = [os.path.abspath(a) for a in args[:4]]
    os.makedirs(out, exist_ok=True)
    plys = [["head", head, SKIN], ["hair", hair, HAIR]]
    if body:
        plys += [["body_sweater", os.path.join(R9, "sweater.ply"), SWEATER],
                 ["body_skin", os.path.join(R9, "body_skin.ply"), SKIN],
                 ["body_suspenders", os.path.join(R9, "suspenders.ply"), (0.16, 0.12, 0.09)]]
    job = dict(out=out.replace("\\", "/"), plys=plys, eyes=eyes,
               views=[[k] + [list(x) if isinstance(x, tuple) else x for x in v] for k, v in VIEWS.items()])
    jf, sf = os.path.join(out, "_job.json"), os.path.join(out, "_bl.py")
    json.dump(job, open(jf, "w"))
    open(sf, "w").write(BL)
    with render_lock("candc_views " + tag):
        r = subprocess.run([BLENDER, "-b", "--factory-startup", "-P", sf, "--", jf], capture_output=True, text=True, timeout=1800)
    os.remove(jf); os.remove(sf)
    if "candc views done" not in r.stdout:
        print(r.stdout[-3000:], r.stderr[-3000:]); raise SystemExit(1)
    R = lambda k: Image.open(os.path.join(out, f"_r_{k}.png")).convert("RGB")  # noqa: E731
    expr = Image.open(os.path.join(REF, "arthur_expressions_crop.png")).convert("RGB")
    turn = Image.open(os.path.join(REF, "arthur_turnaround_crop.png")).convert("RGB")
    close = Image.open(os.path.join(REF, "arthur_closeup_crop.png")).convert("RGB")
    neutral = expr.crop((270, 88, 480, 272))
    t_front, t_side = turn.crop((285, 25, 555, 215)), turn.crop((955, 25, 1205, 215))
    c_head = close.crop((0, 40, 495, 480))

    def row(items, h, path):
        ims = [im.resize((max(1, int(im.width * h / im.height)), h), Image.LANCZOS) for im, _ in items]
        W = sum(i.width for i in ims) + 8 * (len(ims) - 1)
        sheet = Image.new("RGB", (W, h + 24), (22, 20, 18))
        d = ImageDraw.Draw(sheet)
        x = 0
        for im, (_, lab) in zip(ims, items):
            sheet.paste(im, (x, 24)); d.text((x + 6, 6), lab, fill=(235, 225, 205)); x += im.width + 8
        sheet.save(os.path.join(out, f"{tag}_{path}.png"))

    def crop_c(im, f):     # centre crop to fraction f of the frame
        w, h = im.size
        return im.crop((int(w * (1 - f) / 2), int(h * (1 - f) / 2), int(w * (1 + f) / 2), int(h * (1 + f) / 2)))
    row([(neutral, "REFERENCE Neutral expression"), (t_front, "REFERENCE turnaround front"),
         (crop_c(R("front"), 0.62), f"{tag}: render front")], 640, "front_vs_ref")
    row([(t_side, "REFERENCE turnaround side"), (crop_c(R("side"), 0.62), f"{tag}: render side (his right)")], 640, "side_vs_ref")
    row([(c_head, "REFERENCE close-up"), (crop_c(R("closeup"), 0.62), f"{tag}: render from below, his right")], 640, "closeup_vs_ref")
    row([(crop_c(R("nh_front"), 0.62), f"{tag}: no hair front"), (crop_c(R("nh_threeq"), 0.62), "no hair threeq"),
         (crop_c(R("nh_side"), 0.62), "no hair side")], 560, "nohair")
    row([(expr.crop((300, 120, 460, 200)), "REFERENCE Neutral eyes"), (R("eyes"), f"{tag}: eyes front"),
         (R("eyes_q"), "eyes threeq")], 420, "eyes")
    row([(expr.crop((310, 175, 450, 265)), "REFERENCE Neutral mouth/chin"), (R("mouth"), f"{tag}: mouth front"),
         (R("mouth_q"), "mouth threeq")], 420, "mouth")
    for k in VIEWS:
        os.remove(os.path.join(out, f"_r_{k}.png"))
    print("views in", out)


if __name__ == "__main__":
    main()
