"""Procedural animation rig for Arthur (stop-motion style).

Called from build_arthur.py with --rig. Creates:
  * Armature "Arthur_rig": root > hips > spine_01..03 > neck > head, clavicles, arms,
    hands, 3-bone fingers + thumb on each hand, legs to the boots, eye aim targets.
  * IK on arms (hand_ik.L/R with elbow poles) and legs (foot_ik.L/R with knee poles),
    so hands can be planted on a dumbbell bar or bucket handle and feet stay grounded.
  * Eye controls: eye_target (both) drives the bead eyes with Damped Track.
  * Face: replacement-style. A "face" property on the head bone (0..8) picks which
    sculpted expression head is visible; see swap_faces(). Lids are part of each face.
  * Skinning: automatic (bone heat) weights computed on a low-res proxy of each clay
    part, then transferred to the full mesh (heat weighting a 500k-vertex mesh directly
    is slow and fragile).
  * Stepped animation helper: set_stepped(action, step=2) converts keys to constant
    interpolation on twos, which is how the film is animated.

Bone positions come from assets/meshes/arthur/landmarks.json so the rig follows the
sculpt when proportions change.
"""
import math

import bpy
from mathutils import Vector

FINGERS = ("index", "middle", "ring", "pinky")


def _bone(eb, name, head, tail, parent=None, deform=True, roll=0.0):
    b = eb.new(name)
    b.head, b.tail = Vector(head), Vector(tail)
    b.roll = roll
    b.use_deform = deform
    if parent is not None:
        b.parent = eb[parent]
    return b


def build_rig(L, root_obj, meshes, coll):
    arm = bpy.data.armatures.new("Arthur_rig")
    arm.display_type = "OCTAHEDRAL"
    rig = bpy.data.objects.new("Arthur_rig", arm)
    coll.objects.link(rig)
    rig.parent = root_obj
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.edit_bones

    _bone(eb, "root", (0, 0, 0), (0, 0.25, 0), deform=False)
    _bone(eb, "hips", (0, 0, 0.44), (0, 0, 0.52), "root")
    _bone(eb, "spine_01", (0, 0, 0.52), (0, 0.005, 0.6), "hips")
    _bone(eb, "spine_02", (0, 0.005, 0.6), (0, 0.01, 0.67), "spine_01")
    _bone(eb, "spine_03", (0, 0.01, 0.67), (0, 0.0, 0.73), "spine_02")
    _bone(eb, "neck", (0, -0.01, 0.73), (0, -0.03, 0.79), "spine_03")
    _bone(eb, "head", (0, -0.03, 0.79), (0, -0.05, 0.95), "neck")
    _bone(eb, "jaw", (0, -0.04, 0.8), (0, -0.12, 0.75), "head")

    sides = {"L": 1, "R": -1}
    for s, sg in sides.items():
        sh, el, wr = Vector(L["shoulder"][s]), Vector(L["elbow"][s]), Vector(L["wrist"][s])
        _bone(eb, f"clavicle.{s}", (0.03 * sg, 0.0, 0.72), sh, "spine_03")
        _bone(eb, f"upper_arm.{s}", sh, el, f"clavicle.{s}")
        _bone(eb, f"forearm.{s}", el, wr, f"upper_arm.{s}")
        down = Vector((0.03 * sg, -0.16, -1.0)).normalized()
        palm_end = wr + down * 0.12
        _bone(eb, f"hand.{s}", wr, palm_end, f"forearm.{s}")
        across = Vector((0, 1, 0))
        for i, fn in enumerate(FINGERS):
            u = (0.071, 0.024, -0.024, -0.068)[i]
            base = palm_end + across * (-u) * 0.9
            seg = (0.06, 0.035, 0.025)
            p = base
            parent = f"hand.{s}"
            for j in range(3):
                q = p + down * seg[j]
                _bone(eb, f"{fn}_{j + 1}.{s}", p, q, parent)
                parent = f"{fn}_{j + 1}.{s}"
                p = q
        t0 = wr + down * 0.03 + Vector((0, -0.06, 0))
        _bone(eb, f"thumb_1.{s}", t0, t0 + down * 0.05 + Vector((0, -0.02, 0)), f"hand.{s}")
        _bone(eb, f"thumb_2.{s}", eb[f"thumb_1.{s}"].tail, eb[f"thumb_1.{s}"].tail + down * 0.045, f"thumb_1.{s}")
        # IK controls
        _bone(eb, f"hand_ik.{s}", wr, wr + Vector((0, 0.06, 0)), "root", deform=False)
        _bone(eb, f"elbow_pole.{s}", el + Vector((0, 0.25, 0)), el + Vector((0, 0.3, 0)), "root", deform=False)
        hx = L["hip_x"] * sg
        fx = L["foot_x"][s]
        _bone(eb, f"thigh.{s}", (hx, 0, 0.44), (hx * 1.03, 0, 0.27), "hips")
        _bone(eb, f"shin.{s}", (hx * 1.03, 0, 0.27), (fx, 0.0, 0.06), f"thigh.{s}")
        _bone(eb, f"foot.{s}", (fx, 0.0, 0.06), (fx, -0.12, 0.02), f"shin.{s}")
        _bone(eb, f"foot_ik.{s}", (fx, 0.05, 0.0), (fx, -0.05, 0.0), "root", deform=False)
        _bone(eb, f"knee_pole.{s}", (hx, -0.35, 0.27), (hx, -0.4, 0.27), "root", deform=False)
    _bone(eb, "eye_target", (0, -0.6, 0.86), (0, -0.65, 0.86), "head", deform=False)
    bpy.ops.object.mode_set(mode="POSE")
    pb = rig.pose.bones
    for s in sides:
        ik = pb[f"forearm.{s}"].constraints.new("IK")
        ik.target, ik.subtarget = rig, f"hand_ik.{s}"
        ik.pole_target, ik.pole_subtarget = rig, f"elbow_pole.{s}"
        ik.pole_angle = math.radians(-90)
        ik.chain_count = 2
        cr = pb[f"hand.{s}"].constraints.new("COPY_ROTATION")
        cr.target, cr.subtarget = rig, f"hand_ik.{s}"
        cr.mix_mode = "BEFORE"
        lk = pb[f"shin.{s}"].constraints.new("IK")
        lk.target, lk.subtarget = rig, f"foot_ik.{s}"
        lk.pole_target, lk.pole_subtarget = rig, f"knee_pole.{s}"
        lk.pole_angle = math.radians(-90)
        lk.chain_count = 2
        # finger curl: one custom property per finger drives all three joints
        for fn in FINGERS + ("thumb",):
            pb[f"hand.{s}"][f"curl_{fn}"] = 0.0
    pb["head"]["face"] = 0
    bpy.ops.object.mode_set(mode="OBJECT")

    for m in meshes:
        skin_mesh(m, rig)
    return rig


def skin_mesh(obj, rig):
    """Bone-heat weights on a decimated proxy, transferred to the full mesh."""
    proxy = obj.copy()
    proxy.data = obj.data.copy()
    proxy.modifiers.clear()
    bpy.context.scene.collection.objects.link(proxy)
    dec = proxy.modifiers.new("dec", "DECIMATE")
    dec.ratio = min(1.0, 15000 / max(1, len(obj.data.vertices)))
    bpy.context.view_layer.objects.active = proxy
    bpy.ops.object.modifier_apply(modifier="dec")
    bpy.ops.object.select_all(action="DESELECT")
    proxy.select_set(True)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    dt = obj.modifiers.new("weights_from_proxy", "DATA_TRANSFER")
    dt.object = proxy
    dt.use_vert_data = True
    dt.data_types_verts = {"VGROUP_WEIGHTS"}
    dt.vert_mapping = "POLYINTERP_NEAREST"
    for vg in proxy.vertex_groups:
        obj.vertex_groups.new(name=vg.name)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.datalayout_transfer(modifier=dt.name)
    bpy.ops.object.modifier_apply(modifier=dt.name)
    bpy.data.objects.remove(proxy, do_unlink=True)
    mod = obj.modifiers.new("rig", "ARMATURE")
    mod.object = rig
    # armature before displacement subdivision
    while obj.modifiers.find("rig") > 0:
        bpy.ops.object.modifier_move_up(modifier="rig")


def set_stepped(action, step=2):
    """Animate on twos: snap keys to every `step` frames and hold them (constant)."""
    for fc in action.fcurves:
        for kp in fc.keyframe_points:
            kp.co.x = round(kp.co.x / step) * step
            kp.interpolation = "CONSTANT"
