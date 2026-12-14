"""Clean-up pass for meshes straight out of marching cubes (runs on every sculpted part).

Marching cubes leaves two kinds of mess that read as "pixelated" in close renders:
  * stair-stepping: the surface follows the voxel grid, so curved clay shows small
    terraces and thin features (mouth groove, lid edges, strand tips) look ragged;
  * crumbs: tiny disconnected bits where a thin feature fell between grid samples.

clean(verts, faces) removes the crumbs (connected pieces far smaller than the part) and
then applies Taubin smoothing (Taubin 1995: alternating shrink/inflate Laplacian steps),
which removes grid-scale terracing while keeping volume, so thin strands and grooves do
not shrink the way plain Laplacian smoothing makes them. The step is about one voxel in
scale, so sculpted shapes and deliberate hand-made unevenness stay.

Standalone, on existing PLYs (vertex colours are kept):
    python tools/sculpt/mesh_clean.py assets/meshes/arthur/head.ply [...]
"""
import sys

import numpy as np
from scipy import sparse
from scipy.sparse.csgraph import connected_components


def _adjacency(n, faces):
    e = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    e = np.concatenate([e, e[:, ::-1]])
    A = sparse.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)).tocsr()
    A.data[:] = 1.0
    return A


def remove_crumbs(verts, faces, colors=None, min_frac=0.002, min_faces=120):
    """Drop connected pieces with fewer faces than max(min_faces, min_frac * largest)."""
    n = len(verts)
    _, lab = connected_components(_adjacency(n, faces), directed=False)
    flab = lab[faces[:, 0]]
    counts = np.bincount(flab, minlength=lab.max() + 1)
    keep_lab = counts >= max(min_faces, min_frac * counts.max())
    fk = faces[keep_lab[flab]]
    used = np.zeros(n, bool)
    used[fk.ravel()] = True
    remap = -np.ones(n, np.int64)
    remap[used] = np.arange(used.sum())
    dropped = int((~keep_lab[flab]).sum())
    return verts[used], remap[fk], (colors[used] if colors is not None else None), dropped


def taubin(verts, faces, iterations=8, lam=0.5, mu=-0.53):
    A = _adjacency(len(verts), faces)
    deg = np.asarray(A.sum(1)).ravel()
    deg[deg == 0] = 1
    W = sparse.diags(1.0 / deg) @ A
    v = verts.astype(np.float64)
    for _ in range(iterations):
        v = v + lam * (W @ v - v)
        v = v + mu * (W @ v - v)
    return v


def clean(verts, faces, colors=None, iterations=12):
    verts, faces, colors, dropped = remove_crumbs(verts, faces, colors)
    verts = taubin(verts, faces, iterations)
    return verts, faces, colors, dropped


def _read_ply(p):
    b = open(p, "rb").read()
    i = b.index(b"end_header\n") + 11
    h = b[:i].decode()
    nv = int(h.split("element vertex ")[1].split()[0])
    nf = int(h.split("element face ")[1].split()[0])
    col = "property uchar red" in h
    dt = [("x", "<f4"), ("y", "<f4"), ("z", "<f4")] + ([("r", "u1"), ("g", "u1"), ("b", "u1")] if col else [])
    a = np.frombuffer(b, dtype=dt, count=nv, offset=i)
    off = i + a.nbytes
    fdt = np.dtype([("n", "u1"), ("i", "<i4", 3)])
    f = np.frombuffer(b, dtype=fdt, count=nf, offset=off)
    assert (f["n"] == 3).all(), "triangles only"
    v = np.stack([a["x"], a["y"], a["z"]], 1)
    c = np.stack([a["r"], a["g"], a["b"]], 1) / 255.0 if col else None   # write_ply takes 0-1
    return v, f["i"].astype(np.int64), c


if __name__ == "__main__":
    import os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from arthur_sculpt import write_ply
    for p in sys.argv[1:]:
        v, f, c = _read_ply(p)
        v2, f2, c2, d = clean(v, f, c)
        write_ply(p + ".tmp", v2.astype(np.float32), f2.astype(np.int32), c2)
        os.replace(p + ".tmp", p)
        print(f"{p}: {len(v)} -> {len(v2)} verts, {d} crumb faces removed")
