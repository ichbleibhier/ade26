"""Cinematic test poses for Arthur (phase 1 deliverable: character tests, NOT the sets).

  blender -b --factory-startup -P tools/blender/build_arthur.py -- \
      --light cinematic --pose bed_edge --render pose_bed_edge

Each pose is a list of bone moves given in armature space (degrees about an armature
axis, translations in BU), so it reads like moving a real armature: "thigh forward 85
degrees about X". The stand-in props here (a box bed, a floor and a wall, a pebble, a
dumbbell) are minimal blocking for the character tests only; the real apartment and
props belong to phase 2 and wait for character approval.
"""
import math

import bpy
from mathutils import Matrix, Quaternion, Vector

X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


def rot(rig, bone, axis, deg):
    """Rotate a bone about an armature-space axis through its head (rest frame)."""
    pb = rig.pose.bones[bone]
    pb.rotation_mode = "QUATERNION"
    local = (pb.bone.matrix_local.to_3x3().inverted() @ Vector(axis)).normalized()
    pb.rotation_quaternion = Quaternion(local, math.radians(deg)) @ pb.rotation_quaternion


def move(rig, bone, vec):
    pb = rig.pose.bones[bone]
    pb.location = pb.location + pb.bone.matrix_local.to_3x3().inverted() @ Vector(vec)


def curl(rig, side, **amounts):
    for k, v in amounts.items():
        rig.pose.bones[f"hand.{side}"][f"curl_{k}"] = v


def face(rig, name):
    import rig_arthur as RIG
    rig.pose.bones["head"]["face"] = RIG.FACES.index(name)


# ------------------------------------------------------------------ stand-in props
def _box(name, loc, size, mat, coll, bevel=0.01):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bv = o.modifiers.new("bevel", "BEVEL")
    bv.width, bv.segments = bevel, 3
    o.data.materials.append(mat)
    for c in o.users_collection:
        c.objects.unlink(o)
    coll.objects.link(o)
    return o


def _clay(CM, name, rgb, **kw):
    return CM.make_clay(name, CM.srgb(*rgb), **kw)


def room(CM, coll, floor=True, wall=True):
    """Floorboards + a plaster wall, both as plasticine, for scale and bounce only."""
    out = []
    wood = _clay(CM, "standin_floor", (58, 40, 28), mottle=0.25, dent=0.5, prints=0.3,
                 streaks=0.9, disp_mm=0.6, seed=12.0, dust_amt=0.3)
    plaster = _clay(CM, "standin_wall", (92, 78, 62), mottle=0.3, dent=0.8, prints=0.2,
                    stain_col=CM.srgb(52, 42, 32), stain_amt=0.7, disp_mm=0.8, seed=13.0)
    if floor:
        for i in range(-6, 7):
            out.append(_box(f"Standin_board_{i}", (i * 0.24, 0.6, -0.012), (0.232, 4.0, 0.024),
                            wood, coll, 0.004))
    if wall:
        out.append(_box("Standin_wall", (0, 1.4, 1.0), (4.0, 0.06, 2.4), plaster, coll, 0.02))
    return out


def bed(CM, coll, top=0.2, x=0.0, y=0.32):
    blanket = _clay(CM, "standin_blanket", (78, 62, 46), mottle=0.3, dent=1.2, dent_scale=6,
                    prints=0.4, stain_col=CM.srgb(50, 38, 28), disp_mm=1.5, seed=21.0)
    frame = _clay(CM, "standin_bedframe", (40, 30, 22), mottle=0.25, dent=0.6, disp_mm=0.5, seed=22.0)
    o = [_box("Standin_mattress", (x, y + 0.5, top - 0.05), (1.3, 1.05, 0.1), blanket, coll, 0.04),
         _box("Standin_bedbase", (x, y + 0.5, (top - 0.1) / 2), (1.34, 1.08, top - 0.1), frame, coll, 0.01)]
    return o


def pebble(CM, coll):
    iron = CM.make_metal("iron_pebble", CM.srgb(70, 66, 62), rough=0.45)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=0.016)
    p = bpy.context.active_object
    p.name = "Prop_pebble"
    p.scale = (1.25, 0.95, 0.75)
    d = p.modifiers.new("lumps", "DISPLACE")
    tex = bpy.data.textures.new("pebble_lumps", "CLOUDS")
    tex.noise_scale = 0.012
    d.texture, d.strength, d.mid_level = tex, 0.004, 0.5
    for f in p.data.polygons:
        f.use_smooth = True
    p.data.materials.append(iron)
    for c in p.users_collection:
        c.objects.unlink(p)
    coll.objects.link(p)
    return p


def dumbbell(CM, coll):
    iron = CM.make_metal("iron_dumbbell", CM.srgb(52, 48, 44), rough=0.55)
    parts = []
    bpy.ops.mesh.primitive_cylinder_add(radius=0.011, depth=0.2, vertices=32, rotation=(0, math.pi / 2, 0))
    parts.append(bpy.context.active_object)
    for sx in (-1, 1):
        for i, (r, w) in enumerate(((0.05, 0.022), (0.042, 0.018))):
            bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=w, vertices=48, rotation=(0, math.pi / 2, 0),
                                                location=(sx * (0.068 + i * 0.02), 0, 0))
            parts.append(bpy.context.active_object)
    for o in parts:
        bv = o.modifiers.new("bevel", "BEVEL")
        bv.width, bv.segments = 0.003, 3
        o.data.materials.append(iron)
        for f in o.data.polygons:
            f.use_smooth = True
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    db = bpy.context.active_object
    db.name = "Prop_dumbbell"
    for c in db.users_collection:
        c.objects.unlink(db)
    coll.objects.link(db)
    return db


def attach(obj, rig, bone, world_matrix):
    bpy.context.view_layer.update()
    obj.parent = rig
    obj.parent_type = "BONE"
    obj.parent_bone = bone
    bpy.context.view_layer.update()
    obj.matrix_world = world_matrix


def _grip_point(rig, side):
    """World point between the fingertips and the palm: where a held object sits."""
    pb = rig.pose.bones
    mw = rig.matrix_world
    palm = mw @ pb[f"hand.{side}"].tail
    mid = mw @ pb[f"middle_2.{side}"].head
    return palm.lerp(mid, 0.5)


# ------------------------------------------------------------------ poses
def pose_bed_edge(rig):
    """Sitting on the edge of the bed, slumped, hands on his knees, looking down."""
    move(rig, "hips", (0, 0.04, -0.205))
    for s, sg in (("L", 1), ("R", -1)):
        rot(rig, f"thigh.{s}", X, -84)
        rot(rig, f"thigh.{s}", Z, 7 * sg)
        rot(rig, f"shin.{s}", X, 88)
        rot(rig, f"foot.{s}", X, -6)
        rot(rig, f"upper_arm.{s}", X, -38)
        rot(rig, f"upper_arm.{s}", Y, -6 * sg)
        rot(rig, f"forearm.{s}", X, -28)
        rot(rig, f"hand.{s}", X, -20)
        curl(rig, s, index=0.25, middle=0.3, ring=0.35, pinky=0.4, thumb=0.15)
    rot(rig, "spine_01", X, 10)
    rot(rig, "spine_02", X, 10)
    rot(rig, "spine_03", X, 6)
    rot(rig, "neck", X, 8)
    rot(rig, "head", X, 10)
    rot(rig, "head", Z, -6)
    face(rig, "disappointed")


def pose_stand_room(rig):
    """Standing in the apartment: weight on one leg, head turned toward the window."""
    move(rig, "hips", (0.01, 0, -0.004))
    rot(rig, "hips", Y, 2)
    rot(rig, "spine_02", Y, -2)
    rot(rig, "spine_03", X, 4)
    rot(rig, "head", Z, 14)
    rot(rig, "head", X, -3)
    rot(rig, "thigh.R", X, -4)
    rot(rig, "shin.R", X, 6)
    rot(rig, "upper_arm.L", X, -4)
    for s in ("L", "R"):
        curl(rig, s, index=0.12, middle=0.15, ring=0.2, pinky=0.25)
    face(rig, "neutral")


def pose_pebble(rig):
    """Holding a tiny iron pebble in his right palm, looking down at it."""
    rot(rig, "upper_arm.R", X, -32)
    rot(rig, "upper_arm.R", Y, 12)
    rot(rig, "forearm.R", X, -92)
    rot(rig, "forearm.R", Z, 20)
    rot(rig, "hand.R", Y, -70)
    rot(rig, "hand.R", X, -10)
    curl(rig, "R", index=0.35, middle=0.35, ring=0.4, pinky=0.45, thumb=0.1)
    curl(rig, "L", index=0.15, middle=0.18, ring=0.22, pinky=0.25)
    rot(rig, "spine_03", X, 6)
    rot(rig, "neck", X, 10)
    rot(rig, "head", X, 16)
    rot(rig, "head", Z, -10)
    face(rig, "realization")


def pose_curl(rig):
    """Top of a dumbbell curl with the right arm, left arm hanging, straining."""
    rot(rig, "upper_arm.R", X, -8)
    rot(rig, "upper_arm.R", Y, 6)
    rot(rig, "forearm.R", X, -118)
    rot(rig, "hand.R", Y, -78)
    curl(rig, "R", index=0.95, middle=0.95, ring=0.95, pinky=0.95, thumb=0.8)
    curl(rig, "L", index=0.2, middle=0.25, ring=0.3, pinky=0.3)
    rot(rig, "spine_02", X, -4)
    rot(rig, "spine_03", Z, -4)
    rot(rig, "head", Z, 8)
    rot(rig, "head", X, -4)
    face(rig, "exertion")


POSES = {
    # name: (pose fn, props, camera(loc, target, lens, fstop, focus), res)
    "bed_edge": (pose_bed_edge, ("room", "bed"),
                 ((-0.75, -1.85, 0.62), (0.0, -0.02, 0.4), 60, 2.0, (0.0, -0.1, 0.55)), (1600, 1200)),
    "stand_room": (pose_stand_room, ("room",),
                   ((0.55, -2.3, 0.66), (0.0, 0.0, 0.5), 60, 2.4, (0.0, -0.08, 0.6)), (1200, 1600)),
    "pebble": (pose_pebble, ("room", "pebble"),
               ((-0.42, -1.05, 0.84), (-0.08, -0.15, 0.72), 85, 1.6, None), (1600, 1200)),
    "curl": (pose_curl, ("room", "dumbbell"),
             ((-0.6, -2.0, 0.7), (0.0, 0.0, 0.55), 60, 2.4, (-0.1, -0.12, 0.62)), (1200, 1600)),
}


def apply(name, rig, root, cam_coll, CM, B):
    """B: the running build_arthur module (camera helper and VIEWS table)."""
    fn, props, cam, res = POSES[name]
    from rig_arthur import reset_pose
    reset_pose(rig)
    fn(rig)
    bpy.context.view_layer.update()
    coll = bpy.data.collections.new("Standin_" + name)
    bpy.context.scene.collection.children.link(coll)
    for o in bpy.context.scene.objects:      # the grey/dark sweep is replaced by the room
        if o.name.startswith("Backdrop_sweep"):
            o.hide_render = True
    if "room" in props:
        room(CM, coll)
    if "bed" in props:
        bed(CM, coll)
    focus = cam[4]
    if "pebble" in props:
        p = pebble(CM, coll)
        g = _grip_point(rig, "R")
        attach(p, rig, "hand.R", Matrix.Translation(g))
        focus = focus or tuple(g)
    if "dumbbell" in props:
        d = dumbbell(CM, coll)
        g = _grip_point(rig, "R")
        across = (rig.matrix_world @ rig.pose.bones["index_1.R"].head -
                  rig.matrix_world @ rig.pose.bones["pinky_1.R"].head).normalized()
        M = Matrix.Translation(g) @ across.to_track_quat("X", "Z").to_matrix().to_4x4()
        attach(d, rig, "hand.R", M)
    bpy.context.view_layer.update()
    loc, target, lens, fstop, _ = cam
    c = B.camera(f"Cam_pose_{name}", loc, target, lens, cam_coll, fstop, focus or target)
    sc = bpy.context.scene
    sc.camera = c
    sc.render.resolution_x, sc.render.resolution_y = res
    B.VIEWS[f"pose_{name}"] = dict(rot=0, loc=loc, target=target, lens=lens, res=res, fstop=fstop,
                                   focus=focus or target)
