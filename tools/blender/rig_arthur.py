"""Procedural animation rig for Arthur (stop-motion style), Blender 5.3.

Called from build_arthur.py with --rig (and --pose NAME for the test poses). Creates:
  * Armature "Arthur_rig": root > hips > spine_01..03 > neck > head (+ jaw), clavicles,
    arms, hands, 3-bone fingers and a 2-bone thumb on each hand, thighs, shins, feet.
    Finger bones are built from the sculpt's own joint positions (landmarks.json "hands"),
    so they sit inside the clay fingers whatever the proportions.
  * IK on arms (hand_ik.L/R + elbow_pole) and legs (foot_ik.L/R + knee_pole). IK is off
    by default (ik_arm / ik_leg properties on "root", 0..1) so the puppet can be posed
    FK like a real armature; the pole angles are solved automatically so switching IK on
    at rest moves nothing (checked by test_rig()).
  * Fingers: one "curl_<finger>" property (0..1) per finger on each hand bone drives all
    its joints by drivers, plus normal FK rotation of each joint.
  * Eyes: bead eyes are bone-parented to the head and aim at "eye_target" (Damped Track).
  * Face: replacement-style, like swapping sculpted faces on a real puppet. The integer
    property "face" on the head bone (index into FACES) shows one expression head + hair
    and hides the others (drivers on visibility). Lids are part of each face.
  * Skinning: deterministic capsule-distance weights in numpy (no bone-heat solve, which
    is slow and fails on 500k-vertex clay). Each clay part only takes weights from the
    bones that hold it, so fingers do not steal each other's vertices.
  * set_stepped(action): keys snapped to twos with constant interpolation (the film is
    animated on twos). Works with Blender 5 layered actions.

Bone positions come from assets/meshes/arthur/landmarks.json, so the rig follows the
sculpt when proportions change.
"""
import math

import bpy
import numpy as np
from mathutils import Vector

FINGERS = ("index", "middle", "ring", "pinky")
FACES = ["neutral", "determined", "exertion", "disappointed", "confused", "frustrated",
         "realization", "satisfied", "smile"]
SIDES = {"L": 1, "R": -1}

# capsule radius of each bone (Blender units): weights fall off with distance to the
# capsule surface, not to the bone axis
RADIUS = {"hips": 0.16, "spine_01": 0.17, "spine_02": 0.18, "spine_03": 0.17, "neck": 0.08,
          "head": 0.11, "clavicle": 0.06, "upper_arm": 0.07, "forearm": 0.052, "hand": 0.055,
          "finger": 0.025, "thumb": 0.03, "thigh": 0.1, "shin": 0.045, "foot": 0.055}

# which bones may hold each clay part, and how soft the blend between them is
PART_BONES = {
    "head": (["head", "neck", "spine_03"], 0.02),
    "hair": (["head"], 0.02),
    "body_skin": (["upper_arm.*", "forearm.*", "hand.*", "finger.*", "thumb.*", "thigh.*", "shin.*"], 0.006),
    "sweater": (["spine_01", "spine_02", "spine_03", "neck", "head", "clavicle.*", "upper_arm.*", "forearm.*"], 0.05),
    "shorts": (["hips", "spine_01", "thigh.*"], 0.03),
    "socks": (["shin.*"], 0.012),     # same bone as the leg skin inside them: no skin through the sock
    "boots": (["foot.*", "shin.*"], 0.01),
    "suspender": (["hips", "spine_01", "spine_02", "spine_03"], 0.03),
}


def _bone(eb, name, head, tail, parent=None, deform=True, connect=False):
    b = eb.new(name)
    b.head, b.tail = Vector(head), Vector(tail)
    b.use_deform = deform
    if parent is not None:
        b.parent = eb[parent]
        b.use_connect = connect
    return b


def _finger_bones(s):
    return [f"{fn}_{j}.{s}" for fn in FINGERS for j in (1, 2, 3)]


def _expand(patterns):
    out = []
    for p in patterns:
        if p.endswith(".*"):
            stem = p[:-2]
            for s in SIDES:
                if stem == "finger":
                    out += _finger_bones(s)
                elif stem == "thumb":
                    out += [f"thumb_1.{s}", f"thumb_2.{s}"]
                else:
                    out.append(f"{stem}.{s}")
        else:
            out.append(p)
    return out


def _radius(name):
    stem = name.split(".")[0]
    if stem.startswith(FINGERS):
        return RADIUS["finger"]
    if stem.startswith("thumb"):
        return RADIUS["thumb"]
    return RADIUS.get(stem, 0.05)


# ------------------------------------------------------------------ armature
def build_armature(L, root_obj, coll):
    arm = bpy.data.armatures.new("Arthur_rig")
    arm.display_type = "OCTAHEDRAL"
    rig = bpy.data.objects.new("Arthur_rig", arm)
    coll.objects.link(rig)
    rig.parent = root_obj
    rig.show_in_front = True
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.edit_bones
    hz = 0.47      # hip joint height (inside the shorts)
    _bone(eb, "root", (0, 0, 0), (0, 0.25, 0), deform=False)
    _bone(eb, "hips", (0, 0.0, hz), (0, 0.0, 0.53), "root")
    _bone(eb, "spine_01", (0, 0.0, 0.53), (0, 0.004, 0.6), "hips", connect=True)
    _bone(eb, "spine_02", (0, 0.004, 0.6), (0, 0.012, 0.67), "spine_01", connect=True)
    _bone(eb, "spine_03", (0, 0.012, 0.67), (0, 0.0, 0.73), "spine_02", connect=True)
    _bone(eb, "neck", (0, 0.0, 0.73), (0, -0.03, 0.79), "spine_03", connect=True)
    _bone(eb, "head", (0, -0.03, 0.79), (0, -0.05, 0.96), "neck", connect=True)
    _bone(eb, "jaw", (0, -0.05, 0.8), (0, -0.13, 0.75), "head", deform=False)

    H = L["hands"]
    for s, sg in SIDES.items():
        sh, el, wr = Vector(L["shoulder"][s]), Vector(L["elbow"][s]), Vector(L["wrist"][s])
        _bone(eb, f"clavicle.{s}", (0.03 * sg, 0.0, 0.715), sh, "spine_03")
        _bone(eb, f"upper_arm.{s}", sh, el, f"clavicle.{s}", connect=True)
        _bone(eb, f"forearm.{s}", el, wr, f"upper_arm.{s}", connect=True)
        palm_end = Vector(H[s]["palm_end"])
        _bone(eb, f"hand.{s}", wr, palm_end, f"forearm.{s}", connect=True)
        fingers = H[s]["fingers"]
        for fn, (b, m, t) in zip(FINGERS, fingers):
            b, m, t = Vector(b), Vector(m), Vector(t)
            mid = m.lerp(t, 0.55)
            _bone(eb, f"{fn}_1.{s}", b, m, f"hand.{s}")
            _bone(eb, f"{fn}_2.{s}", m, mid, f"{fn}_1.{s}", connect=True)
            _bone(eb, f"{fn}_3.{s}", mid, t, f"{fn}_2.{s}", connect=True)
        t0, t1, t2 = (Vector(q) for q in H[s]["thumb"])
        _bone(eb, f"thumb_1.{s}", t0, t1, f"hand.{s}")
        _bone(eb, f"thumb_2.{s}", t1, t2, f"thumb_1.{s}", connect=True)
        # roll every hand bone so local Z points out of the back of the hand: then
        # rotation about local X curls toward the palm (sign checked in test_rig)
        across = (Vector(fingers[0][0]) - Vector(fingers[3][0])).normalized()
        along = (Vector(fingers[1][2]) - Vector(fingers[1][0])).normalized()
        back = across.cross(along).normalized() * sg
        for n in [f"hand.{s}"] + _finger_bones(s) + [f"thumb_1.{s}", f"thumb_2.{s}"]:
            eb[n].align_roll(back)
        hx = L["hip_x"] * sg
        fx = L["foot_x"][s]
        knee = Vector((fx * 0.99, -0.004, 0.255))
        ankle = Vector((fx, 0.0, 0.075))
        toe = Vector((fx + 0.012 * sg, -0.15, 0.04))
        _bone(eb, f"thigh.{s}", (hx, 0.0, hz - 0.02), knee, "hips")
        _bone(eb, f"shin.{s}", knee, ankle, f"thigh.{s}", connect=True)
        _bone(eb, f"foot.{s}", ankle, toe, f"shin.{s}", connect=True)
        # controls
        _bone(eb, f"hand_ik.{s}", wr, wr + Vector((0, 0, -0.06)), "root", deform=False)
        _bone(eb, f"elbow_pole.{s}", el + Vector((0.05 * sg, 0.3, 0)), el + Vector((0.05 * sg, 0.34, 0)),
              "root", deform=False)
        _bone(eb, f"foot_ik.{s}", ankle, ankle + Vector((0, -0.08, 0)), "root", deform=False)
        _bone(eb, f"knee_pole.{s}", knee + Vector((0, -0.35, 0)), knee + Vector((0, -0.39, 0)),
              "root", deform=False)
    gaze = Vector(L["eyes"]["L"]).lerp(Vector(L["eyes"]["R"]), 0.5)
    gx, _, gz = L["gaze"]
    d = Vector((gx * 0.3, -1.0, gz - 0.9)).normalized()
    tgt = gaze + d * 0.5
    _bone(eb, "eye_target", tgt, tgt + Vector((0, -0.04, 0)), "head", deform=False)
    bpy.ops.object.mode_set(mode="POSE")
    pb = rig.pose.bones
    for b in pb:
        b.rotation_mode = "XYZ"
    rig.pose.bones["root"]["ik_arm"] = 0.0
    rig.pose.bones["root"]["ik_leg"] = 0.0
    pb["head"]["face"] = 0
    for s in SIDES:
        for chain, ctl, pole, prop in (("forearm", "hand_ik", "elbow_pole", "ik_arm"),
                                       ("shin", "foot_ik", "knee_pole", "ik_leg")):
            ik = pb[f"{chain}.{s}"].constraints.new("IK")
            ik.name = "IK"
            ik.target, ik.subtarget = rig, f"{ctl}.{s}"
            ik.pole_target, ik.pole_subtarget = rig, f"{pole}.{s}"
            ik.chain_count = 2
            _drive(ik, "influence", rig, 'pose.bones["root"]["%s"]' % prop, "v")
        cr = pb[f"hand.{s}"].constraints.new("COPY_ROTATION")
        cr.name = "IK_rot"
        cr.target, cr.subtarget = rig, f"hand_ik.{s}"
        cr.mix_mode = "BEFORE"
        cr.target_space = cr.owner_space = "LOCAL"
        cr.enabled = False   # hand orientation stays FK unless an animator switches it on
        for fn in FINGERS + ("thumb",):
            pb[f"hand.{s}"][f"curl_{fn}"] = 0.0
    bpy.ops.object.mode_set(mode="OBJECT")
    return rig


def _drive(owner, path, rig, data_path, expr, index=-1):
    fc = owner.driver_add(path, index) if index >= 0 else owner.driver_add(path)
    drv = fc.driver
    drv.type = "SCRIPTED"
    v = drv.variables.new()
    v.name = "v"
    v.type = "SINGLE_PROP"
    v.targets[0].id = rig
    v.targets[0].data_path = data_path
    drv.expression = expr
    return fc


def add_curl_drivers(rig, sign):
    """curl_<finger> (0..1) bends that finger's joints toward the palm."""
    pb = rig.pose.bones
    for s in SIDES:
        for fn in FINGERS:
            for j, ang in ((1, 70), (2, 85), (3, 60)):
                _drive(pb[f"{fn}_{j}.{s}"], "rotation_euler", rig,
                       'pose.bones["hand.%s"]["curl_%s"]' % (s, fn),
                       f"v * {math.radians(ang) * sign[s]:.5f}", 0)
        for j, ang in ((1, 35), (2, 55)):
            _drive(pb[f"thumb_{j}.{s}"], "rotation_euler", rig,
                   'pose.bones["hand.%s"]["curl_thumb"]' % s, f"v * {math.radians(ang) * sign[s]:.5f}", 0)


# ------------------------------------------------------------------ skinning
def _bone_segments(rig, names):
    arm = rig.data
    A = np.array([tuple(arm.bones[n].head_local) for n in names])
    B = np.array([tuple(arm.bones[n].tail_local) for n in names])
    R = np.array([_radius(n) for n in names])
    return A, B, R


def capsule_weights(P, A, B, R, tau, top=3, chunk=200000):
    """Soft-min over signed distances to bone capsules -> (n_verts, n_bones) weights."""
    W = np.zeros((len(P), len(A)), dtype=np.float32)
    AB = B - A
    L2 = np.maximum((AB * AB).sum(1), 1e-12)
    for i in range(0, len(P), chunk):
        p = P[i:i + chunk, None, :]
        t = np.clip(((p - A) * AB).sum(-1) / L2, 0, 1)
        d = np.linalg.norm(p - (A + t[..., None] * AB), axis=-1) - R
        d = d - d.min(1, keepdims=True)
        w = np.exp(-d / tau)
        if len(A) > top:
            cut = np.partition(w, -top, axis=1)[:, -top][:, None]
            w = np.where(w >= cut, w, 0.0)
        W[i:i + chunk] = w / w.sum(1, keepdims=True)
    return W


# Laplacian smoothing passes over the mesh graph: the hard top-3 cut in capsule_weights leaves
# jumps between neighbouring vertices that tear into jagged cracks once the spine/shoulders move
SMOOTH = {"sweater": 25, "shorts": 15, "body_skin": 4, "socks": 6, "boots": 6, "suspender": 10}


def smooth_weights(W, me, iters):
    ed = np.empty(len(me.edges) * 2, dtype=np.int64)
    me.edges.foreach_get("vertices", ed)
    ed = ed.reshape(-1, 2)
    a = np.concatenate([ed[:, 0], ed[:, 1]])
    b = np.concatenate([ed[:, 1], ed[:, 0]])
    deg = np.bincount(a, minlength=len(W)).astype(np.float32)[:, None]
    for _ in range(iters):
        acc = np.zeros_like(W)
        np.add.at(acc, a, W[b])
        has = deg[:, 0] > 0
        W = W.copy()
        W[has] = 0.5 * W[has] + 0.5 * acc[has] / deg[has]
    return W / W.sum(1, keepdims=True)


def collar_weights(W, P, names, share=0.5, span=0.09):
    """Collar follows the head: the top `span` of the sweater (neck ring, front weighted most)
    gives `share` of its weight to neck+head (head 60/neck 40) and keeps the rest on the chest."""
    ztop = P[:, 2].max()
    f = np.clip((P[:, 2] - (ztop - span)) / span, 0, 1) ** 1.5
    cy = np.median(P[P[:, 2] > ztop - span][:, 1])
    front = np.clip((cy - P[:, 1]) / 0.05, 0, 1)         # -y is the front
    f = f * (0.6 + 0.4 * front) * share                   # front top ring reaches the full share
    ih, inn = names.index("head"), names.index("neck")
    W = W * (1 - f[:, None])
    W[:, ih] += 0.6 * f
    W[:, inn] += 0.4 * f
    return W / W.sum(1, keepdims=True)


def head_weights(P, names):
    """head.ply carries the neck column down to z 0.70. Above the jaw it is the head bone; below
    it blends through the neck bone into the chest, so a forward-bent neck stays inside the
    sweater instead of pushing a skin patch through its front."""
    t = np.clip((P[:, 2] - 0.72) / 0.10, 0, 1)
    t = t * t * (3 - 2 * t)
    mid = 0.5 * np.sin(np.pi * t)
    W = np.zeros((len(P), len(names)), np.float32)
    W[:, names.index("head")] = t
    W[:, names.index("neck")] = (1 - t) * (0.25 + mid)
    W[:, names.index("spine_03")] = (1 - t) * (0.75 - mid)
    return W / W.sum(1, keepdims=True)


def skin(obj, rig, part):
    pats, tau = PART_BONES[part]
    names = [n for n in _expand(pats) if n in rig.data.bones]
    me = obj.data
    P = np.empty(len(me.vertices) * 3, dtype=np.float64)
    me.vertices.foreach_get("co", P)
    P = P.reshape(-1, 3)
    if part == "head":
        W = head_weights(P, names)
    else:
        W = capsule_weights(P, *_bone_segments(rig, names), tau)
    if SMOOTH.get(part):
        W = smooth_weights(W, me, SMOOTH[part])
    if part == "sweater":
        W = collar_weights(W, P, names)
    for j, n in enumerate(names):
        idx = np.nonzero(W[:, j] > 1e-3)[0]
        if not len(idx):
            continue
        vg = obj.vertex_groups.new(name=n)
        # one add() per distinct weight value keeps this fast on 500k-vertex meshes
        q = np.round(W[idx, j], 3)
        for val in np.unique(q):
            vg.add(idx[q == val].tolist(), float(val), "REPLACE")
    mod = obj.modifiers.new("rig", "ARMATURE")
    mod.object = rig
    mod.use_deform_preserve_volume = True
    while obj.modifiers.find("rig") > 0:          # armature before solidify / subdivision
        with bpy.context.temp_override(object=obj):
            bpy.ops.object.modifier_move_up(modifier="rig")


def bone_parent(obj, rig, bone):
    mw = obj.matrix_world.copy()
    obj.parent = rig
    obj.parent_type = "BONE"
    obj.parent_bone = bone
    bpy.context.view_layer.update()
    obj.matrix_world = mw


def nearest_bone(rig, co, names):
    A, B, R = _bone_segments(rig, names)
    W = capsule_weights(np.array([tuple(co)]), A, B, R, 0.01, top=1)
    return names[int(W[0].argmax())]


# ------------------------------------------------------------------ faces
def add_face_swap(rig, face_objs):
    """face_objs: {expression: [objs]}. head["face"] == index shows that expression."""
    for name, objs in face_objs.items():
        i = FACES.index(name)
        for o in objs:
            for path in ("hide_render", "hide_viewport"):
                _drive(o, path, rig, 'pose.bones["head"]["face"]', f"int(round(v)) != {i}")


# ------------------------------------------------------------------ build + tests
def build_rig(L, root_obj, parts, extras, eyes, coll):
    """parts: {part_name: obj or [objs]} clay meshes to skin; extras: rigid pieces
    (buckles, buttons) parented to their nearest torso bone; eyes: bead eye objects."""
    rig = build_armature(L, root_obj, coll)
    bpy.context.view_layer.update()
    for part, objs in parts.items():
        for o in (objs if isinstance(objs, (list, tuple)) else [objs]):
            skin(o, rig, part)
    torso = ["hips", "spine_01", "spine_02", "spine_03"]
    for o in extras:
        bone_parent(o, rig, nearest_bone(rig, o.matrix_world.translation, torso))
    for e in eyes:
        bone_parent(e, rig, "head")
        c = e.constraints.new("DAMPED_TRACK")
        c.target, c.subtarget = rig, "eye_target"
        c.track_axis = "TRACK_NEGATIVE_Y"
    sign = solve_curl_sign(rig)
    add_curl_drivers(rig, sign)
    solve_pole_angles(rig)
    return rig


def _pose_world(rig, bone, which="tail"):
    rig.update_tag()
    bpy.context.view_layer.update()
    ev = rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
    pb = ev.pose.bones[bone]
    return rig.matrix_world @ (pb.tail if which == "tail" else pb.head)


def solve_curl_sign(rig):
    """Pick the rotation sign that moves the middle fingertip toward the palm side."""
    sign = {}
    for s in SIDES:
        pb = rig.pose.bones
        hand = pb[f"hand.{s}"]
        bpy.context.view_layer.update()
        tip0 = _pose_world(rig, f"middle_3.{s}")
        palm_n = (rig.matrix_world.to_3x3() @ hand.bone.matrix_local.to_3x3()).col[2]  # out of back
        pb[f"middle_1.{s}"].rotation_euler.x = math.radians(40)
        bpy.context.view_layer.update()
        tip1 = _pose_world(rig, f"middle_3.{s}")
        pb[f"middle_1.{s}"].rotation_euler.x = 0.0
        sign[s] = 1.0 if (tip1 - tip0).dot(palm_n) < 0 else -1.0
    bpy.context.view_layer.update()
    return sign


def solve_pole_angles(rig):
    """IK pole angle that leaves each limb exactly where FK has it at rest."""
    pb = rig.pose.bones
    for s in SIDES:
        for chain, prop, upper in (("forearm", "ik_arm", "upper_arm"), ("shin", "ik_leg", "thigh")):
            ik = pb[f"{chain}.{s}"].constraints["IK"]
            bpy.context.view_layer.update()
            ref = _pose_world(rig, f"{upper}.{s}")          # elbow / knee at rest
            pb["root"][prop] = 1.0
            best = None
            for deg in range(-180, 180, 5):
                ik.pole_angle = math.radians(deg)
                bpy.context.view_layer.update()
                err = (_pose_world(rig, f"{upper}.{s}") - ref).length
                if best is None or err < best[0]:
                    best = (err, deg)
            for deg in np.arange(best[1] - 5, best[1] + 5, 0.25):
                ik.pole_angle = math.radians(deg)
                bpy.context.view_layer.update()
                err = (_pose_world(rig, f"{upper}.{s}") - ref).length
                if err < best[0]:
                    best = (err, deg)
            ik.pole_angle = math.radians(best[1])
            pb["root"][prop] = 0.0
            print(f"rig: {chain}.{s} pole angle {best[1]:.2f} deg, rest error {best[0] * 1000:.2f} mBU")
    bpy.context.view_layer.update()


def test_rig(rig, meshes):
    """Sanity checks printed to the log; returns a list of failures."""
    fails = []
    pb = rig.pose.bones
    dg = bpy.context.evaluated_depsgraph_get()

    def coords(o):
        e = o.evaluated_get(dg)
        m = e.to_mesh()
        a = np.empty(len(m.vertices) * 3)
        m.vertices.foreach_get("co", a)
        e.to_mesh_clear()
        return a.reshape(-1, 3)
    rest = {o.name: coords(o) for o in meshes}
    # 1. IK on at rest must not move anything
    pb["root"]["ik_arm"] = pb["root"]["ik_leg"] = 1.0
    rig.update_tag()
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    for o in meshes:
        dmax = np.abs(coords(o) - rest[o.name]).max()
        if dmax > 0.002:
            fails.append(f"IK at rest moves {o.name} by {dmax:.4f} BU")
    pb["root"]["ik_arm"] = pb["root"]["ik_leg"] = 0.0
    # 2. every deforming vertex is weighted (no vertex left behind at the origin)
    for o in meshes:
        if not o.vertex_groups:
            continue
        unweighted = sum(1 for v in o.data.vertices if not v.groups)
        if unweighted:
            fails.append(f"{o.name}: {unweighted} unweighted vertices")
    # 3. curling closes the fist (tips move toward the palm)
    for s in SIDES:
        tip0 = _pose_world(rig, f"index_3.{s}")
        pb[f"hand.{s}"]["curl_index"] = 0.3     # partial curl: the tip still moves along the palm normal
        bpy.context.view_layer.update()
        tip1 = _pose_world(rig, f"index_3.{s}")
        pb[f"hand.{s}"]["curl_index"] = 0.0
        back = (rig.matrix_world.to_3x3() @ pb[f"hand.{s}"].bone.matrix_local.to_3x3()).col[2]
        print(f"RIG curl_index.{s}: tip moves {(tip1 - tip0).length:.3f} BU, along back-of-hand normal {(tip1 - tip0).dot(back):.3f}")
        if (tip1 - tip0).dot(back) > -0.01:
            fails.append(f"curl_index.{s} does not close toward the palm")
        if (tip1 - tip0).length < 0.02:
            fails.append(f"curl_index.{s} barely moves the tip ({(tip1 - tip0).length:.3f})")
    bpy.context.view_layer.update()
    print("rig test:", "PASS" if not fails else "FAIL")
    for f in fails:
        print("RIG fail:", f)
    return fails


# ------------------------------------------------------------------ poses
def reset_pose(rig):
    for b in rig.pose.bones:
        b.location = (0, 0, 0)
        b.rotation_euler = (0, 0, 0)
        b.rotation_quaternion = (1, 0, 0, 0)
        b.scale = (1, 1, 1)
    for s in SIDES:
        for fn in FINGERS + ("thumb",):
            rig.pose.bones[f"hand.{s}"][f"curl_{fn}"] = 0.0
    rig.pose.bones["root"]["ik_arm"] = rig.pose.bones["root"]["ik_leg"] = 0.0


def set_stepped(action, step=2):
    """Animate on twos: snap keys to every `step` frames and hold them (constant)."""
    curves = []
    if hasattr(action, "layers") and len(action.layers):
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    curves += list(bag.fcurves)
    elif hasattr(action, "fcurves"):
        curves = list(action.fcurves)
    for fc in curves:
        for kp in fc.keyframe_points:
            kp.co.x = round(kp.co.x / step) * step
            kp.interpolation = "CONSTANT"
        fc.update()
    return len(curves)
