"""Layered plasticine materials for Element 26 (Cycles), v2.

Scale: 1 Blender unit ~ 25 cm of real puppet, so 1 mm of real clay ~ 0.004 BU (MM).

Each clay material is built from layers (all procedural, object-space, so they stay
locked to the puppet and never flicker frame to frame):

  LARGE  (true displacement, shows in silhouette)
         thumb-pressed dents, uneven pushed-around surface, modelling-tool streaks
  MEDIUM (displacement + bump)
         sparse fingerprint patches with random orientation, smudges, small creases
  MICRO  (bump only)
         clay grain, tiny pits and particles
  COLOUR hand-mixed mottling, paint masks from the mesh ("mask" colour attribute),
         specks of foreign clay, grime packed into crevices (AO), dust on up-facing parts
  SHADING matte dielectric, broad low specular, localised roughness, a little SSS

Values were tuned by test renders; see docs/LOOKDEV.md.
"""
import math

import bpy

MM = 0.004


def srgb(r, g, b):
    def lin(c):
        c /= 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (lin(r), lin(g), lin(b), 1.0)


class G:
    """Small node-graph helper."""

    def __init__(self, mat):
        mat.use_nodes = True
        self.nt = mat.node_tree
        self.nt.nodes.clear()
        self.x = 0

    def node(self, kind, **props):
        n = self.nt.nodes.new(kind)
        n.location = (self.x, 0)
        self.x += 40
        for k, v in props.items():
            setattr(n, k, v)
        return n

    def link(self, out, inp):
        self.nt.links.new(out, inp)

    def _sock(self, s, v):
        if isinstance(v, (int, float, tuple)):
            s.default_value = v
        else:
            self.link(v, s)

    def math(self, op, a, b=0.0, c=0.0, clamp=False):
        n = self.node("ShaderNodeMath", operation=op, use_clamp=clamp)
        self._sock(n.inputs[0], a)
        self._sock(n.inputs[1], b)
        self._sock(n.inputs[2], c)
        return n.outputs[0]

    def add(self, *vals):
        acc = vals[0]
        for v in vals[1:]:
            acc = self.math("ADD", acc, v)
        return acc

    def mul(self, a, b):
        return self.math("MULTIPLY", a, b)

    def vmath(self, op, a, b=None, scale=None):
        n = self.node("ShaderNodeVectorMath", operation=op)
        self._sock(n.inputs[0], a)
        if b is not None:
            self._sock(n.inputs[1], b)
        if scale is not None:
            n.inputs[3].default_value = scale
        return n

    def coords(self):
        return self.node("ShaderNodeTexCoord").outputs["Object"]

    def mapping(self, vec, scale=(1, 1, 1), rot=(0, 0, 0), loc=(0, 0, 0)):
        n = self.node("ShaderNodeMapping")
        self.link(vec, n.inputs["Vector"])
        n.inputs["Scale"].default_value = scale
        n.inputs["Rotation"].default_value = rot
        n.inputs["Location"].default_value = loc
        return n.outputs[0]

    def noise(self, vec, scale, detail=4.0, rough=0.5, distortion=0.0, out="Fac"):
        n = self.node("ShaderNodeTexNoise")
        self.link(vec, n.inputs["Vector"])
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        n.inputs["Distortion"].default_value = distortion
        return n.outputs[out]

    def voronoi(self, vec, scale, feature="F1", out="Distance", rand=1.0):
        n = self.node("ShaderNodeTexVoronoi", feature=feature)
        self.link(vec, n.inputs["Vector"])
        n.inputs["Scale"].default_value = scale
        n.inputs["Randomness"].default_value = rand
        return n.outputs[out]

    def mix(self, fac, a, b, blend="MIX"):
        n = self.node("ShaderNodeMix", data_type="RGBA", blend_type=blend)
        self._sock(n.inputs[0], fac)
        self._sock(n.inputs[6], a)
        self._sock(n.inputs[7], b)
        return n.outputs[2]

    def smooth(self, lo, hi, x):
        n = self.node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        self._sock(n.inputs["Value"], x)
        self._sock(n.inputs["From Min"], lo)
        self._sock(n.inputs["From Max"], hi)
        return n.outputs["Result"]

    def remap(self, x, a, b, c, d):
        n = self.node("ShaderNodeMapRange")
        self._sock(n.inputs["Value"], x)
        n.inputs["From Min"].default_value = a
        n.inputs["From Max"].default_value = b
        n.inputs["To Min"].default_value = c
        n.inputs["To Max"].default_value = d
        return n.outputs["Result"]

    def hsv(self, color, h=0.5, s=1.0, v=1.0):
        n = self.node("ShaderNodeHueSaturation")
        self._sock(n.inputs["Color"], color)
        self._sock(n.inputs["Hue"], h)
        self._sock(n.inputs["Saturation"], s)
        self._sock(n.inputs["Value"], v)
        return n.outputs["Color"]


def set_input(node, names, value):
    for n in names if isinstance(names, (list, tuple)) else [names]:
        if n in node.inputs:
            node.inputs[n].default_value = value
            return


# ------------------------------------------------------------------ surface layers
def tool_streaks(g, co, scale=55.0):
    """Modelling-tool drags: anisotropic noise in two orientations, mixed by patches."""
    a = g.noise(g.mapping(co, scale=(scale, scale, scale * 0.12), rot=(0.4, 0.2, 0.0)), 1.0, 3.0, 0.5)
    b = g.noise(g.mapping(co, scale=(scale * 0.12, scale, scale), rot=(0.0, 0.7, 1.1)), 1.0, 3.0, 0.5)
    sel = g.smooth(0.45, 0.55, g.noise(co, 3.0, 1.0))
    s = g.add(g.mul(a, g.math("SUBTRACT", 1.0, sel)), g.mul(b, sel))
    patch = g.smooth(0.5, 0.62, g.noise(co, 4.5, 2.0))
    return g.mul(g.math("SUBTRACT", s, 0.5), patch)


def fingerprints(g, co, density=0.5, ridge_mm=0.45):
    """Sparse fingerprint patches: each Voronoi cell has its own whorl centre, and a
    patch only exists where a low-frequency 'handled here' mask allows."""
    warp = g.noise(co, 70.0, 2.0, out="Color")
    wco = g.vmath("ADD", co, g.vmath("SCALE", warp, scale=0.003).outputs[0]).outputs[0]
    cell_scale = 9.0
    d = g.voronoi(wco, cell_scale)
    rings_per_unit = (1.0 / cell_scale) / (ridge_mm * MM)
    rings = g.math("SINE", g.mul(d, 2 * math.pi * rings_per_unit))
    pad = g.math("SUBTRACT", 1.0, g.smooth(0.12, 0.26, d))
    handled = g.smooth(1.0 - density * 0.42, 1.0 - density * 0.42 + 0.06, g.noise(co, 2.2, 1.0))
    return g.mul(g.mul(rings, pad), handled)


def smudges(g, co):
    n = g.noise(g.mapping(co, scale=(1.0, 1.0, 0.35)), 14.0, 2.0, 0.4, distortion=1.5)
    return g.smooth(0.55, 0.75, n)


def knit_height(g, co, stitch_w, row_h, radius=0.17):
    """Chunky hand-knit interpreted in clay: irregular V stitches wrapped round Z,
    pushed around and broken up so it never reads as manufactured rows."""
    warp = g.noise(co, 11.0, 2.0, out="Color")
    off = g.vmath("SCALE", g.vmath("SUBTRACT", warp, (0.5, 0.5, 0.5)).outputs[0], scale=0.012).outputs[0]
    wco = g.vmath("ADD", co, off).outputs[0]
    sep = g.node("ShaderNodeSeparateXYZ")
    g.link(wco, sep.inputs[0])
    ang = g.math("ARCTAN2", sep.outputs["X"], g.mul(sep.outputs["Y"], -1.0))
    u = g.math("DIVIDE", g.mul(ang, radius), stitch_w)
    fu = g.math("FRACT", u)
    col = g.math("ABSOLUTE", g.math("SUBTRACT", fu, 0.5))
    v = g.add(g.math("DIVIDE", sep.outputs["Z"], row_h), g.mul(col, 1.5))
    fv = g.math("ABSOLUTE", g.math("SUBTRACT", g.math("FRACT", v), 0.5))
    row = g.math("SUBTRACT", 1.0, g.math("POWER", g.mul(fv, 2.0), 1.6))
    groove = g.math("SUBTRACT", 1.0, g.mul(g.math("POWER", g.mul(col, 2.0), 2.5), 0.9))
    stitch = g.mul(row, groove)
    strength = g.remap(g.noise(co, 7.0, 2.0), 0.3, 0.7, 0.35, 1.0)
    lumps = g.noise(co, 60.0, 3.0)
    bobbles = g.math("SUBTRACT", 1.0, g.smooth(0.0, 0.55, g.voronoi(co, 95.0, feature="SMOOTH_F1")))
    # uneven yarn: each loop pressed in by hand to its own height, plus fuzzy coarse grain
    loop_h = g.voronoi(co, 70.0, out="Color")
    sepc = g.node("ShaderNodeSeparateColor")
    g.link(loop_h, sepc.inputs["Color"])
    loops = g.mul(g.math("SUBTRACT", 1.0, g.smooth(0.0, 0.6, g.voronoi(co, 70.0, feature="SMOOTH_F1"))),
                  g.remap(sepc.outputs[0], 0.0, 1.0, 0.3, 1.0))
    coarse = g.noise(co, 180.0, 4.0, 0.7)
    # iter2: the stitch rows must read first (iter1 read as popcorn/terry towel), then
    # uneven hand-pressed yarn, then a little grain
    return g.add(g.mul(stitch, g.mul(strength, 1.1)), g.mul(bobbles, 0.2), g.mul(lumps, 0.55),
                 g.mul(loops, 0.3), g.mul(coarse, 0.18), g.mul(g.noise(co, 25.0, 3.0), 0.35))


def twill_height(g, co, scale):
    w = g.node("ShaderNodeTexWave", wave_type="BANDS", bands_direction="DIAGONAL")
    g.link(co, w.inputs["Vector"])
    w.inputs["Scale"].default_value = scale
    w.inputs["Distortion"].default_value = 4.0
    w.inputs["Detail"].default_value = 2.0
    return g.mul(w.outputs["Fac"], g.remap(g.noise(co, 6.0), 0.3, 0.7, 0.2, 1.0))


def scratches(g, co, scale=18.0):
    """Thin scratch lines: stretched Voronoi edges, only in some areas."""
    e = g.voronoi(g.mapping(co, scale=(scale, scale * 0.15, scale), rot=(0.3, 0.9, 0.2)), 1.0,
                  feature="DISTANCE_TO_EDGE")
    line = g.math("SUBTRACT", 1.0, g.smooth(0.0, 0.012, e))
    return g.mul(line, g.smooth(0.5, 0.6, g.noise(co, 5.0, 1.0)))


def leather_height(g, co):
    edge = g.voronoi(co, 28.0, feature="DISTANCE_TO_EDGE")
    creases = g.math("SUBTRACT", 1.0, g.smooth(0.0, 0.05, edge))
    big = g.voronoi(co, 8.0, feature="DISTANCE_TO_EDGE")
    folds = g.math("SUBTRACT", 1.0, g.smooth(0.0, 0.025, big))
    return g.mul(g.add(creases, g.mul(folds, 1.4)), -1.0)


# ------------------------------------------------------------------ clay builder
def make_clay(name, base, *,
              mottle=0.16, hue_var=0.012,
              speck_col=None, speck_amt=0.5, speck_scale=160.0, speck_cover=0.5, speck_size=(0.1, 0.19),
              grime_col=None, grime_amt=0.55, dust_amt=0.25,
              rough=(0.7, 0.88), spec=0.28, sss=0.08, sss_radius=(1.0, 0.5, 0.3), sss_scale=0.8 * MM,
              dent=1.0, dent_scale=11.0, streaks=0.5, prints=0.55, print_density=0.45,
              smudge=0.3, grain=0.35, pits=0.4,
              pattern=None, pattern_amt=1.0, pattern_disp=False,
              disp_mm=0.55, bump_strength=0.6, bump_mm=0.25,
              masks=None, sheen=0.1, seed=0.0, edge_wear=None, stain_col=None, stain_amt=0.6,
              grime_blotch=None):
    """masks: list of (channel 'R'/'G'/'B', rgba, roughness add)."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.displacement_method = "BOTH"
    g = G(mat)
    raw = g.coords()
    co = g.vmath("ADD", raw, (seed, seed * 1.7, seed * 0.6)).outputs[0] if seed else raw

    # ---------------- LARGE + MEDIUM height (true displacement)
    dents = g.voronoi(co, dent_scale, feature="SMOOTH_F1")
    big = g.mul(g.smooth(0.0, 0.85, dents), dent)
    push = g.mul(g.math("SUBTRACT", g.noise(co, 5.0, 3.0, 0.55), 0.5), 0.8)
    st = g.mul(tool_streaks(g, co), streaks)
    fp = g.mul(fingerprints(g, co, print_density), prints * 0.35)
    sm = g.mul(smudges(g, co), smudge * -0.4)
    disp_h = g.add(big, push, st, fp, sm)
    pat = None
    if pattern is not None:
        pat = g.mul(pattern(g, raw), pattern_amt)
        if pattern_disp:
            disp_h = g.add(disp_h, pat)
    dnode = g.node("ShaderNodeDisplacement")
    g.link(disp_h, dnode.inputs["Height"])
    dnode.inputs["Midlevel"].default_value = 0.5
    dnode.inputs["Scale"].default_value = disp_mm * MM

    # ---------------- MICRO (bump only)
    micro = g.mul(g.noise(co, 420.0, 4.0, 0.6), grain)
    pit = g.math("SUBTRACT", 1.0, g.smooth(0.0, 0.09, g.voronoi(co, 330.0)))
    pit = g.mul(g.mul(pit, g.smooth(0.4, 0.6, g.noise(co, 9.0))), -pits)
    bump_h = g.add(micro, pit)
    if pat is not None and not pattern_disp:
        bump_h = g.add(bump_h, pat)
    bump = g.node("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = bump_mm * MM
    g.link(bump_h, bump.inputs["Height"])

    # ---------------- COLOUR
    m1 = g.noise(co, 3.5, 3.0)
    m2 = g.noise(co, 19.0, 2.0)
    val = g.add(g.mul(g.math("SUBTRACT", m1, 0.5), 2 * mottle), g.mul(g.math("SUBTRACT", m2, 0.5), mottle))
    hue = g.remap(g.noise(co, 2.0, 1.0), 0.3, 0.7, 0.5 - hue_var, 0.5 + hue_var)
    color = g.hsv(base, hue, g.add(1.0, g.mul(val, 0.5)), g.add(1.0, val))
    extra_rough = None
    if masks:
        attr = g.node("ShaderNodeVertexColor", layer_name="mask")
        sep = g.node("ShaderNodeSeparateColor")
        g.link(attr.outputs["Color"], sep.inputs["Color"])
        chan = {"R": sep.outputs[0], "G": sep.outputs[1], "B": sep.outputs[2]}
        for ch, col, r_add in masks:
            brk = g.remap(g.noise(co, 26.0, 3.0), 0.3, 0.7, 0.7, 1.2)
            fac = g.math("MULTIPLY", chan[ch], brk, clamp=True)
            color = g.mix(fac, color, g.hsv(col, hue, 1.0, g.add(1.0, val)))
            if r_add:
                er = g.mul(fac, r_add)
                extra_rough = er if extra_rough is None else g.add(extra_rough, er)
    color = g.mix(g.mul(smudges(g, co), smudge * 0.5), color, g.hsv(color, 0.5, 1.05, 0.86))
    if speck_col is not None:
        sp = g.voronoi(co, speck_scale)
        size = g.remap(g.noise(co, 40.0, 2.0), 0.3, 0.7, 0.35, 1.25)
        dots = g.math("SUBTRACT", 1.0, g.smooth(g.mul(size, speck_size[0]), g.mul(size, speck_size[1]), sp))
        cover = g.smooth(1.0 - speck_cover, 1.1 - speck_cover, g.noise(co, 5.0, 2.0))
        color = g.mix(g.mul(g.mul(dots, cover), speck_amt), color, speck_col)
    if stain_col is not None:
        # irregular dirty blotches (handled, rubbed, dusty clay)
        stn = g.noise(co, 7.0, 4.0, 0.6, distortion=0.8)
        sfac = g.mul(g.smooth(0.58, 0.7, stn), stain_amt)
        color = g.mix(sfac, color, stain_col)
    if grime_blotch is not None:
        # dark grime blotches of many sizes, ragged edges, soaked into the low points
        bl = g.voronoi(g.vmath("ADD", co, g.vmath("SCALE", g.noise(co, 30.0, 2.0, out="Color"),
                                                    scale=0.02).outputs[0]).outputs[0], 38.0)
        rag = g.remap(g.noise(co, 90.0, 3.0), 0.3, 0.7, 0.05, 0.2)
        blot = g.math("SUBTRACT", 1.0, g.smooth(g.mul(rag, 0.6), rag, bl))
        where = g.smooth(0.36, 0.56, g.noise(co, 6.0, 2.0))
        color = g.mix(g.math("MULTIPLY", g.mul(blot, where), 0.9, clamp=True), color, grime_blotch)
    if grime_col is not None:
        ao = g.node("ShaderNodeAmbientOcclusion")
        ao.inputs["Distance"].default_value = 3.0 * MM
        ao.samples = 8
        crev = g.math("SUBTRACT", 1.0, ao.outputs["AO"])
        color = g.mix(g.math("MULTIPLY", g.smooth(0.05, 0.6, crev), grime_amt, clamp=True), color, grime_col)
    if dust_amt > 0:
        geo = g.node("ShaderNodeNewGeometry")
        nz = g.node("ShaderNodeSeparateXYZ")
        g.link(geo.outputs["Normal"], nz.inputs[0])
        up = g.smooth(0.55, 0.95, nz.outputs["Z"])
        dusty = g.mul(g.mul(up, g.smooth(0.35, 0.75, g.noise(co, 30.0, 3.0))), dust_amt)
        color = g.mix(dusty, color, srgb(150, 138, 122))
    if edge_wear is not None:
        geo = g.node("ShaderNodeNewGeometry")
        pt = g.smooth(0.52, 0.6, geo.outputs["Pointiness"])
        color = g.mix(g.mul(pt, edge_wear[1]), color, edge_wear[0])

    # ---------------- BSDF
    bsdf = g.node("ShaderNodeBsdfPrincipled")
    g.link(color, bsdf.inputs["Base Color"])
    r = g.remap(g.noise(co, 7.0, 2.0), 0.3, 0.7, rough[0], rough[1])
    r = g.add(r, g.mul(smudges(g, co), -0.12))       # handled spots are a touch smoother
    if extra_rough is not None:
        r = g.add(r, extra_rough)
    g.link(g.math("ADD", r, 0.0, clamp=True), bsdf.inputs["Roughness"])
    set_input(bsdf, "Subsurface Weight", sss)
    set_input(bsdf, "Subsurface Radius", sss_radius)
    set_input(bsdf, "Subsurface Scale", sss_scale)
    set_input(bsdf, "Specular IOR Level", spec)
    set_input(bsdf, "Sheen Weight", sheen)
    set_input(bsdf, "Sheen Roughness", 0.7)
    g.link(bump.outputs["Normal"], bsdf.inputs["Normal"])
    out = g.node("ShaderNodeOutputMaterial")
    g.link(bsdf.outputs[0], out.inputs["Surface"])
    g.link(dnode.outputs[0], out.inputs["Displacement"])
    return mat


def make_eye(name="eye_bead"):
    """Painted bead eye: off-white, small dark pupil, soft miniature reflections.
    Object local -Y = gaze direction."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    g = G(mat)
    co = g.node("ShaderNodeTexCoord").outputs["Object"]
    nrm = g.vmath("NORMALIZE", co).outputs[0]
    d = g.vmath("DOT_PRODUCT", nrm, (0.0, -1.0, 0.0)).outputs["Value"]
    d = g.add(d, g.mul(g.math("SUBTRACT", g.noise(co, 300.0, 2.0), 0.5), 0.006))  # painted edge
    pupil = g.smooth(math.cos(math.radians(11.5)), math.cos(math.radians(10.0)), d)
    iris = g.smooth(math.cos(math.radians(16.5)), math.cos(math.radians(15.0)), d)
    white = g.mix(g.remap(g.noise(co, 50.0, 3.0), 0.3, 0.7, 0.0, 0.35), srgb(226, 218, 200), srgb(200, 182, 160))
    c = g.mix(iris, white, srgb(64, 44, 32))
    c = g.mix(pupil, c, srgb(16, 12, 10))
    bsdf = g.node("ShaderNodeBsdfPrincipled")
    g.link(c, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.32
    set_input(bsdf, "Coat Weight", 0.45)
    set_input(bsdf, "Coat Roughness", 0.12)
    set_input(bsdf, "Specular IOR Level", 0.4)
    bump = g.node("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.12
    bump.inputs["Distance"].default_value = 0.2 * MM
    g.link(g.noise(co, 140.0, 4.0), bump.inputs["Height"])
    g.link(bump.outputs["Normal"], bsdf.inputs["Normal"])
    out = g.node("ShaderNodeOutputMaterial")
    g.link(bsdf.outputs[0], out.inputs["Surface"])
    return mat


def make_metal(name, base, rough=0.5):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    g = G(mat)
    co = g.coords()
    tarn = g.noise(co, 45.0, 5.0)
    c = g.mix(g.smooth(0.4, 0.68, tarn), base, srgb(54, 42, 30))
    geo = g.node("ShaderNodeNewGeometry")
    c = g.mix(g.mul(g.smooth(0.5, 0.58, geo.outputs["Pointiness"]), 0.6), c, srgb(190, 160, 110))
    bsdf = g.node("ShaderNodeBsdfPrincipled")
    g.link(c, bsdf.inputs["Base Color"])
    g.link(g.remap(tarn, 0.3, 0.7, 0.75, 0.45), bsdf.inputs["Metallic"])
    g.link(g.remap(tarn, 0.3, 0.7, rough - 0.12, rough + 0.25), bsdf.inputs["Roughness"])
    bump = g.node("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.35
    bump.inputs["Distance"].default_value = 0.3 * MM
    g.link(g.noise(co, 110.0, 6.0), bump.inputs["Height"])
    g.link(bump.outputs["Normal"], bsdf.inputs["Normal"])
    out = g.node("ShaderNodeOutputMaterial")
    g.link(bsdf.outputs[0], out.inputs["Surface"])
    return mat


def make_backdrop(name, dark):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    g = G(mat)
    co = g.coords()
    n = g.noise(co, 1.4, 5.0, 0.6)
    if dark:
        c = g.mix(g.remap(n, 0.35, 0.65, 0.0, 1.0), srgb(26, 21, 18), srgb(46, 37, 30))
    else:  # neutral mid-grey card for technical evaluation
        c = g.mix(g.remap(n, 0.35, 0.65, 0.0, 1.0), srgb(112, 110, 106), srgb(126, 124, 120))
    bsdf = g.node("ShaderNodeBsdfPrincipled")
    g.link(c, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.9
    set_input(bsdf, "Specular IOR Level", 0.2)
    out = g.node("ShaderNodeOutputMaterial")
    g.link(bsdf.outputs[0], out.inputs["Surface"])
    return mat


# ------------------------------------------------------------------ palette (sampled from reference)
PALETTE = {
    "skin": srgb(148, 113, 86),          # iter2: greyer tan (iter1 read pink/peach)
    "skin_red": srgb(126, 76, 58),       # muted earthy terracotta (nose; ears/lips at partial mask)
    "skin_flush": srgb(138, 96, 74),
    "scalp": srgb(96, 70, 52),
    "speck": srgb(74, 52, 40),
    "skin_grime": srgb(96, 70, 52),
    "mustard": srgb(136, 96, 34),        # iter2: duller, browner mustard
    "sweater_grime": srgb(84, 60, 30),
    "shorts": srgb(50, 34, 24),
    "shorts_light": srgb(118, 102, 88),
    "suspender": srgb(40, 34, 30),
    "boot": srgb(30, 20, 14),            # near-black brown, darker than the shorts
    "boot_wear": srgb(70, 52, 38),
    "mud": srgb(62, 48, 36),
    "sock": srgb(132, 118, 96),
    "hair": srgb(62, 38, 24),
    "hair_tip": srgb(104, 80, 62),
    "brass": srgb(132, 108, 70),
}


def build_all():
    P = PALETTE
    m = {}
    m["skin"] = make_clay(
        "clay_skin", P["skin"], mottle=0.16, speck_col=P["speck"], speck_amt=0.85, speck_scale=120,
        speck_cover=0.8, grime_col=P["skin_grime"], grime_amt=0.55, dust_amt=0.06, stain_col=srgb(118, 82, 58), stain_amt=0.4,
        rough=(0.66, 0.86), sss=0.1, sheen=0.0, prints=0.7, print_density=0.5, dent=0.9, dent_scale=13,
        streaks=0.7, disp_mm=1.4, pits=0.7, smudge=0.45,
        masks=[("R", P["skin_red"], 0.0), ("G", P["scalp"], 0.05), ("B", P["skin_flush"], 0.0)])
    m["hair"] = make_clay(
        "clay_hair", P["hair"], mottle=0.2, speck_col=srgb(40, 28, 22), speck_amt=0.4,
        grime_col=srgb(36, 24, 18), grime_amt=0.4, dust_amt=0.25, rough=(0.62, 0.82), sss=0.04,
        prints=0.2, dent=0.5, dent_scale=45, streaks=0.8, disp_mm=0.35,
        masks=[("R", P["hair_tip"], 0.05)], seed=2.2)
    m["sweater"] = make_clay(
        "clay_sweater_mustard", P["mustard"], mottle=0.2, speck_col=P["sweater_grime"], speck_amt=0.35,
        speck_scale=140, speck_cover=0.6, speck_size=(0.08, 0.2), grime_col=P["sweater_grime"], grime_amt=0.85, dust_amt=0.2,
        rough=(0.8, 0.96), sss=0.05, prints=0.35, dent=0.9, dent_scale=9, streaks=0.25, smudge=0.5,
        pattern=lambda g, co: knit_height(g, co, 2 * math.pi * 0.17 / 56, 0.014),
        pattern_amt=0.6, pattern_disp=True, disp_mm=1.7, bump_strength=0.8, sheen=0.1, seed=3.1,
        stain_col=srgb(58, 38, 16), stain_amt=0.85, grime_blotch=srgb(46, 32, 18))
    m["shorts"] = make_clay(
        "clay_shorts_wool", P["shorts"], mottle=0.22, speck_col=P["shorts_light"], speck_amt=0.28,
        speck_scale=200, speck_cover=0.65, grime_col=srgb(30, 24, 20), grime_amt=0.5, dust_amt=0.08, stain_col=srgb(30, 22, 17),
        rough=(0.76, 0.92), sss=0.03, prints=0.45, dent=0.8, dent_scale=10, streaks=0.5,
        pattern=lambda g, co: g.add(g.mul(twill_height(g, co, 70.0), 0.3), g.mul(scratches(g, co), 1.2)),
        pattern_amt=1.0, disp_mm=0.7, bump_strength=0.55, sheen=0.08, seed=7.7,
        masks=[("R", srgb(84, 70, 60), 0.05)])
    m["suspender"] = make_clay(
        "clay_suspender_leather", P["suspender"], mottle=0.18, speck_col=srgb(90, 80, 70), speck_amt=0.3,
        grime_col=srgb(20, 17, 15), grime_amt=0.4, dust_amt=0.05, rough=(0.6, 0.8), spec=0.25,
        sss=0.02, prints=0.4, dent=0.6, dent_scale=22, streaks=0.4,
        pattern=lambda g, co: g.mul(scratches(g, co, 30.0), 0.8), disp_mm=0.35, seed=1.3,
        edge_wear=(srgb(92, 78, 66), 0.7))
    m["boots"] = make_clay(
        "clay_boot_leather", P["boot"], mottle=0.22, speck_col=P["mud"], speck_amt=0.25, speck_scale=110,
        speck_cover=0.35, grime_col=srgb(18, 13, 10), grime_amt=0.6, dust_amt=0.0, rough=(0.6, 0.84), stain_col=srgb(16, 11, 8),
        spec=0.25, sss=0.02, prints=0.35, dent=0.8, dent_scale=14, streaks=0.4,
        pattern=leather_height, pattern_amt=0.55, disp_mm=1.0, bump_strength=0.6,
        masks=[("R", srgb(24, 18, 14), 0.15), ("G", P["boot_wear"], 0.1)], seed=5.5,
        edge_wear=(P["boot_wear"], 0.25))
    m["socks"] = make_clay(
        "clay_sock_wool", P["sock"], mottle=0.14, speck_col=P["speck"], speck_amt=0.35,
        grime_col=srgb(96, 82, 66), grime_amt=0.6, dust_amt=0.05, rough=(0.8, 0.95), sss=0.06, stain_col=srgb(100, 86, 68),
        prints=0.3, dent=0.6,
        pattern=lambda g, co: knit_height(g, co, 0.0055, 0.006, radius=0.045), pattern_amt=0.6,
        pattern_disp=True, disp_mm=0.6, sheen=0.4, seed=9.2)
    m["eye"] = make_eye()
    m["brass"] = make_metal("metal_brass_worn", P["brass"])
    m["button"] = make_clay("clay_button", srgb(38, 30, 25), rough=(0.4, 0.6), sss=0.02,
                            dent=0.3, prints=0.2, disp_mm=0.2, seed=4.4, dust_amt=0.1)
    m["backdrop_grey"] = make_backdrop("backdrop_grey", dark=False)
    m["backdrop_dark"] = make_backdrop("backdrop_dark", dark=True)
    return m
