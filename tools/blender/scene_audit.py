"""Technical audit of a .blend, printed as markdown.

    blender -b --factory-startup -P tools/blender/scene_audit.py -- FILE.blend [> report.md]

Lists objects, vertex/face counts per mesh, non-manifold edges, loose parts (connected
components), modifiers, armature bones, vertex groups without weights, materials, packed vs
external data and unapplied scale/rotation. Reads only; nothing is saved.
"""
import sys

import bmesh
import bpy


def components(bm):
    seen, n, sizes = set(), 0, []
    for v in bm.verts:
        if v.index in seen:
            continue
        n += 1
        stack, size = [v], 0
        seen.add(v.index)
        while stack:
            c = stack.pop()
            size += 1
            for e in c.link_edges:
                o = e.other_vert(c)
                if o.index not in seen:
                    seen.add(o.index)
                    stack.append(o)
        sizes.append(size)
    return n, sorted(sizes, reverse=True)[:3]


def main():
    path = sys.argv[sys.argv.index("--") + 1]
    bpy.ops.wm.open_mainfile(filepath=path)
    P = print
    P(f"# Scene audit: {path.replace(chr(92), '/').split('/')[-1]}\n")
    P(f"Blender {bpy.app.version_string}. Scenes: {', '.join(s.name for s in bpy.data.scenes)}. "
      f"Frame {bpy.context.scene.frame_current}. Engine {bpy.context.scene.render.engine}. "
      f"Active camera: {bpy.context.scene.camera.name if bpy.context.scene.camera else 'none'}.\n")
    obs = list(bpy.data.objects)
    P("## Objects\n")
    P("| type | count |\n|---|---|")
    for t in sorted({o.type for o in obs}):
        P(f"| {t} | {sum(1 for o in obs if o.type == t)} |")
    P("\n## Meshes\n")
    P("| object | verts | faces | non-manifold edges | loose parts (largest sizes) | modifiers | vertex groups | empty groups | unweighted verts | materials |")
    P("|---|---|---|---|---|---|---|---|---|---|")
    for o in sorted((o for o in obs if o.type == "MESH"), key=lambda o: o.name):
        me = o.data
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.verts.ensure_lookup_table()
        nm = sum(1 for e in bm.edges if not e.is_manifold)
        nc, big = components(bm)
        bm.free()
        used = set()
        unw = 0
        for v in me.vertices:
            w = [g for g in v.groups if g.weight > 0]
            if not w:
                unw += 1
            used.update(g.group for g in w)
        empty = [g.name for g in o.vertex_groups if g.index not in used]
        mods = ", ".join(f"{m.name}({m.type})" for m in o.modifiers) or "-"
        mats = ", ".join(m.name for m in me.materials if m) or "-"
        P(f"| {o.name} | {len(me.vertices)} | {len(me.polygons)} | {nm} | {nc} ({', '.join(map(str, big))}) | {mods} | "
          f"{len(o.vertex_groups)} | {len(empty)}{' ' + ','.join(empty[:6]) if empty else ''} | {unw} | {mats} |")
    P("\n## Armatures\n")
    for o in obs:
        if o.type == "ARMATURE":
            bones = o.data.bones
            deform = sum(1 for b in bones if b.use_deform)
            P(f"- {o.name}: {len(bones)} bones ({deform} deforming), {len(o.pose.bones)} pose bones, "
              f"constraints {sum(len(b.constraints) for b in o.pose.bones)}, action "
              f"{o.animation_data.action.name if o.animation_data and o.animation_data.action else 'none'}")
            P("  - bones: " + ", ".join(b.name for b in bones))
    P("\n## Transforms\n")
    bad = []
    for o in obs:
        if o.type in {"MESH", "ARMATURE"}:
            s = o.scale
            rot = o.rotation_euler if o.rotation_mode != "QUATERNION" else o.rotation_quaternion.to_euler()
            if max(abs(s.x - 1), abs(s.y - 1), abs(s.z - 1)) > 1e-5 or max(abs(a) for a in rot) > 1e-5:
                bad.append(f"{o.name}: scale ({s.x:.3f}, {s.y:.3f}, {s.z:.3f}), rotation ({', '.join(f'{a:.3f}' for a in rot)})")
    P("Unapplied scale/rotation: " + ("none" if not bad else ""))
    for b in bad:
        P(f"- {b}")
    P("\n## Materials\n")
    for m in bpy.data.materials:
        P(f"- {m.name}: users {m.users}, nodes {'yes' if m.use_nodes else 'no'}, viewport colour "
          f"({', '.join(f'{c:.2f}' for c in m.diffuse_color[:3])})")
    P("\n## Data packing\n")
    P(f"- Images: {len(bpy.data.images)} ({sum(1 for i in bpy.data.images if i.packed_file)} packed, "
      f"{sum(1 for i in bpy.data.images if not i.packed_file and i.filepath)} external)")
    P(f"- Linked libraries: {len(bpy.data.libraries)}")
    P(f"- Fonts: {len(bpy.data.fonts)}, sounds: {len(bpy.data.sounds)}, movie clips: {len(bpy.data.movieclips)}")
    P(f"- Actions: {', '.join(a.name for a in bpy.data.actions) or 'none'}; cameras: "
      f"{', '.join(o.name for o in obs if o.type == 'CAMERA') or 'none'}; collections: "
      f"{', '.join(c.name for c in bpy.data.collections)}")


main()
