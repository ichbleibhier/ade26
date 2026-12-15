"""Milestone 1d: clean, animation-friendly topology for every raw part (Blender side + driver).

    E:/tools3d/venv/Scripts/python.exe tools/genmodel/remesh.py [--tag full_mv] [--only head,hands]

Per part (TARGETS): voxel remesh (closes slivers, even density) -> QuadriFlow to the target quad
count -> a light Laplacian relax that keeps volume; if QuadriFlow fails or leaves non-manifold
edges the part is decimated instead (Planar/collapse) and that is logged. Hair is never
quad-remeshed (thin strands): voxel remesh + collapse decimation only.
Reads OUT/<tag>/raw/<part>.ply, writes OUT/<tag>/<part>.ply and remesh_log.json.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
try:
    import bpy
except ImportError:
    bpy = None

# part: (voxel size m, quadriflow target faces or None, decimate ratio fallback/target faces)
TARGETS = {
    "head": (0.0009, 40000, 60000),
    "hands": (0.0012, 24000, 40000),
    "body": (0.002, 16000, 30000),
    "boots": (0.0014, 16000, 30000),
    "sweater": (0.0016, 40000, 60000),
    "shorts": (0.0014, 30000, 50000),
    "socks": (0.0012, 6000, 10000),
    "hair": (0.0007, None, 70000),
    "suspenders": (0.0008, None, 20000),
}


def nonmanifold(me):
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    n = sum(1 for e in bm.edges if not e.is_manifold)
    bm.free()
    return n


def blender_main():
    job = json.load(open(sys.argv[sys.argv.index("--") + 1]))
    log = {}
    for item in job["items"]:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.wm.ply_import(filepath=item["in"])
        o = bpy.context.selected_objects[0]
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        n_in = len(o.data.polygons)
        vox, qf, dec = item["voxel"], item["quads"], item["decimate"]
        o.data.remesh_voxel_size = vox
        o.data.remesh_voxel_adaptivity = 0.0
        bpy.ops.object.voxel_remesh()
        n_vox = len(o.data.polygons)
        method = "voxel"
        ok = False
        if qf:
            try:
                r = bpy.ops.object.quadriflow_remesh(target_faces=qf, use_mesh_symmetry=False, use_preserve_sharp=False,
                                                     use_preserve_boundary=False, smooth_normals=False, seed=0)
                ok = "FINISHED" in r and len(o.data.polygons) > qf * 0.3 and nonmanifold(o.data) == 0
            except Exception as ex:  # noqa: BLE001
                print("quadriflow failed", item["name"], ex)
            method = "quadriflow" if ok else "quadriflow failed -> decimate"
            if not ok:
                # undo by re-importing and voxel remeshing again
                bpy.ops.object.delete()
                bpy.ops.wm.ply_import(filepath=item["in"])
                o = bpy.context.selected_objects[0]
                bpy.context.view_layer.objects.active = o
                o.data.remesh_voxel_size = vox
                bpy.ops.object.voxel_remesh()
        if not ok:
            m = o.modifiers.new("dec", "DECIMATE")
            m.ratio = min(1.0, dec / max(len(o.data.polygons), 1))
            bpy.ops.object.modifier_apply(modifier=m.name)
            if not qf:
                method = "voxel + decimate"
        if item.get("relax", 0):
            m = o.modifiers.new("relax", "LAPLACIANSMOOTH")
            m.iterations = item["relax"]
            m.lambda_factor = 0.4
            m.use_volume_preserve = True
            m.use_normalized = True
            bpy.ops.object.modifier_apply(modifier=m.name)
        quads = sum(1 for p in o.data.polygons if len(p.vertices) == 4)
        log[item["name"]] = dict(faces_in=n_in, faces_voxel=n_vox, faces_out=len(o.data.polygons), verts_out=len(o.data.vertices),
                                 quads=quads, method=method, nonmanifold_edges=nonmanifold(o.data))
        print(item["name"], log[item["name"]], flush=True)
        bpy.ops.wm.ply_export(filepath=item["out"], export_selected_objects=True, apply_modifiers=True,
                              export_normals=False, export_uv=False, export_colors="NONE", export_triangulated_mesh=False,
                              ascii_format=False)
    json.dump(log, open(job["log"], "w"), indent=1)
    print("remesh done")


def main():
    import argparse
    sys.path.insert(0, HERE)
    import common as C
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="full_mv")
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    out = os.path.join(C.OUT, a.tag)
    items = []
    for name, (vox, qf, dec) in TARGETS.items():
        if a.only and name not in a.only.split(","):
            continue
        src = os.path.join(out, "raw", f"{name}.ply")
        if not os.path.exists(src):
            continue
        items.append(dict(name=name, **{"in": src}, out=os.path.join(out, f"{name}.ply"), voxel=vox, quads=qf, decimate=dec,
                          relax=0 if name in ("hair", "head") else 2))
    logp = os.path.join(out, "remesh_log.json" if not a.only else f"remesh_log_{a.only.replace(',', '_')}.json")
    jf = os.path.join(C.SCRATCH, "_remesh_job.json")
    json.dump(dict(items=items, log=logp), open(jf, "w"))
    r = C.blender_run(os.path.abspath(__file__), [jf], owner="genmodel remesh", timeout=7200, check_token="remesh done")
    print("\n".join(l for l in r.stdout.splitlines() if l.split(" ")[0] in TARGETS or "failed" in l))


if bpy is not None:
    blender_main()
elif __name__ == "__main__":
    main()
