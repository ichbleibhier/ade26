"""Untextured clay previews of sculpted PLY parts (Workbench, light on the GPU).

  python tools/review/clay_preview.py OUT_PREFIX CX,CY,CZ DIST LENS RES PART.ply [PART.ply ...]
         [--views front,threeq,side,back] [--color 0.62,0.45,0.33] [--elev DEG] [--flat]
       A PLY given as path@r,g,b gets its own flat colour (eyes, pupils, hair).

Writes OUT_PREFIX_<view>.png per view: camera orbits the centre at the given distance,
85 mm-style framing, studio light + cavity so form reads without any material. Uses the
shared render lock, and Blender from $BLENDER or the portable install.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from render_lock import render_lock  # noqa: E402

BLENDER = os.environ.get("BLENDER", os.path.join(os.path.expanduser("~"), "Blender",
                                                 "blender-5.3.1-windows-x64", "blender.exe"))
SCRIPT = r'''
import bpy, sys, math
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]
out, center, dist, lens, res, views, color = a[0], Vector(map(float, a[1].split(","))), float(a[2]), \
    float(a[3]), int(a[4]), a[5].split(","), tuple(map(float, a[6].split(",")))
elev = math.radians(float(a[7]))
flat = a[8] == "1"
plys = a[9:]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "BLENDER_WORKBENCH"
sh = sc.display.shading
sh.light = "STUDIO"; sh.color_type = "SINGLE"; sh.single_color = color
sh.show_cavity = True; sh.cavity_type = "BOTH"; sh.show_shadows = False   # cast shadows read as seams (review r1)
sc.render.resolution_x = sc.render.resolution_y = res
sc.world = bpy.data.worlds.new("w"); sc.world.color = (0.08, 0.08, 0.08)
if flat:                               # ID render: exact flat colours, no shading, no tone map
    sh.light = "FLAT"; sh.show_cavity = False; sh.show_shadows = False
    sc.view_settings.view_transform = "Standard"
    sc.world.color = (0.0, 0.0, 0.0)
for p in plys:
    col = None
    if "@" in p:                       # path@r,g,b gives the object its own flat colour
        p, c = p.rsplit("@", 1)
        col = tuple(map(float, c.split(","))) + (1.0,)
        sh.color_type = "OBJECT"
    bpy.ops.wm.ply_import(filepath=p)
    o = bpy.context.selected_objects[0]
    o.color = col if col else color + (1.0,)
    for f in o.data.polygons:
        f.use_smooth = True
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam)
cam.data.lens = lens; sc.camera = cam
ANG = {"front": 0, "threeq": 35, "side": 90, "backq": 215, "back": 180, "left": -90}
for name in views:
    r = math.radians(ANG[name])
    loc = center + Vector((math.sin(r) * math.cos(elev) * dist, -math.cos(r) * math.cos(elev) * dist,
                           math.sin(elev) * dist))
    cam.location = loc
    cam.rotation_euler = (center - loc).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = f"{out}_{name}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", sc.render.filepath, flush=True)
'''


def main():
    args = sys.argv[1:]
    views, color, elev, flat = "front,threeq,side,back", "0.62,0.45,0.33", "0", "0"
    if "--flat" in args:              # flat ID colours for silhouette / region masks
        args.remove("--flat"); flat = "1"
    if "--views" in args:
        i = args.index("--views"); views = args[i + 1]; del args[i:i + 2]
    if "--elev" in args:              # camera elevation in degrees (negative: below, looking up)
        i = args.index("--elev"); elev = args[i + 1]; del args[i:i + 2]
    if "--color" in args:
        i = args.index("--color"); color = args[i + 1]; del args[i:i + 2]
    out, center, dist, lens, res, *plys = args
    script = os.path.join(os.path.dirname(os.path.abspath(out)) or ".", "_clay_preview_tmp.py")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(script, "w") as fh:
        fh.write(SCRIPT)
    try:
        with render_lock("clay_preview " + out):
            r = subprocess.run([BLENDER, "-b", "--factory-startup", "-P", script, "--", out, center, dist,
                                lens, res, views, color, elev, flat] +
                               [os.path.abspath(p.split("@")[0]) + ("@" + p.split("@")[1] if "@" in p else "")
                                for p in plys],
                               capture_output=True, text=True, timeout=600)
        for line in r.stdout.splitlines():
            if "rendered" in line or "Error" in line or "Traceback" in line:
                print(line)
        sys.exit(r.returncode)
    finally:
        os.remove(script)


if __name__ == "__main__":
    main()
