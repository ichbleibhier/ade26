"""Set materials for Arthur's apartment (Cycles). Reuses the clay layers of clay_materials.py
and adds wood grain, plaster stains/cracks, glass, rain glass, lamp shade, window backdrop.

All patterns are object-space and deterministic; rain is driven by the frame number.
Scale: 1 BU ~ 25 cm of real miniature.
"""
import math
import os

import bpy

import clay_materials as CM
from clay_materials import G, MM, make_clay, make_metal, set_input, srgb

TEX_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "assets", "textures", "apartment"))


# ------------------------------------------------------------------ helpers
def _principled(mat):
    return next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def tint(mat, fn):
    """Insert extra colour logic between a clay material's colour and its BSDF.
    fn(g, co, colour_socket) -> new colour socket."""
    b = _principled(mat)
    src = b.inputs["Base Color"].links[0].from_socket
    g = G.__new__(G)
    g.nt, g.x = mat.node_tree, 3000
    co = g.coords()
    mat.node_tree.links.new(fn(g, co, src), b.inputs["Base Color"])
    return mat


def grain_pattern(scale):
    """Stretched-noise wood grain height. scale = mapping scale (fine across the grain)."""
    def pat(g, co):
        a = g.noise(g.mapping(co, scale=scale), 1.0, 5.0, 0.55, distortion=0.7)
        lines = g.math("SINE", g.mul(a, 36.0))
        return g.mul(lines, 0.3)
    return pat


def grain_tint(scale, dark=0.5):
    def fn(g, co, src):
        a = g.noise(g.mapping(co, scale=scale), 1.0, 5.0, 0.55, distortion=0.7)
        lines = g.smooth(0.35, 0.8, g.math("ABSOLUTE", g.math("SINE", g.mul(a, 36.0))))
        return g.mix(g.mul(lines, dark), src, g.hsv(src, 0.5, 1.0, 0.55))
    return fn


def wood(name, base, grain=(60.0, 3.0, 60.0), seed=0.0, disp=1.2, plank_var=None, **kw):
    mat = make_clay(name, base, mottle=kw.pop("mottle", 0.2), grime_col=kw.pop("grime_col", srgb(24, 17, 12)),
                    grime_amt=kw.pop("grime_amt", 0.55), dust_amt=kw.pop("dust_amt", 0.2), rough=(0.6, 0.85),
                    prints=0.15, dent=0.6, dent_scale=kw.pop("dent_scale", 9), streaks=0.5, disp_mm=disp,
                    pattern=grain_pattern(grain), pattern_amt=0.7, seed=seed, sss=0.02,
                    stain_col=kw.pop("stain_col", srgb(30, 21, 15)), stain_amt=kw.pop("stain_amt", 0.6), **kw)

    def fn(g, co, src):
        c = grain_tint(grain)(g, co, src)
        if plank_var:
            axis, width = plank_var   # per-plank brightness variation across axis (0=x, 1=y)
            sep = g.node("ShaderNodeSeparateXYZ")
            g.link(co, sep.inputs[0])
            idx = g.math("FLOOR", g.math("DIVIDE", sep.outputs[axis], width))
            wn = g.node("ShaderNodeTexWhiteNoise", noise_dimensions="1D")
            g.link(idx, wn.inputs["W"])
            c = g.mix(g.mul(g.math("SUBTRACT", wn.outputs["Value"], 0.15), 0.8), c, g.hsv(c, 0.5, 1.0, 0.5))
        return c
    tint(mat, fn)
    return mat


def crack_pattern(g, co):
    warp = g.noise(co, 6.0, 3.0, out="Color")
    wco = g.vmath("ADD", co, g.vmath("SCALE", warp, scale=0.12).outputs[0]).outputs[0]
    e = g.voronoi(wco, 1.6, feature="DISTANCE_TO_EDGE")
    line = g.math("SUBTRACT", 1.0, g.smooth(0.0, 0.012, e))
    return g.mul(line, g.smooth(0.55, 0.72, g.noise(co, 2.5, 2.0)))


def plaster(name, base, seed=0.0, darken=0.5):
    """Stained, cracked plaster: tide marks, corner darkening, cracks, mould blotches."""
    mat = make_clay(name, base, mottle=0.26, grime_col=srgb(26, 20, 16), grime_amt=0.5, dust_amt=0.15,
                    rough=(0.78, 0.95), prints=0.05, dent=1.2, dent_scale=3.2, streaks=0.6, grain=0.6,
                    disp_mm=2.5, bump_strength=0.9, bump_mm=1.2, sss=0.0, sheen=0.0, seed=seed,
                    pattern=lambda g, co: g.mul(crack_pattern(g, co), -0.9), pattern_amt=1.0,
                    stain_col=srgb(36, 28, 22), stain_amt=0.9)

    def fn(g, co, src):
        sep = g.node("ShaderNodeSeparateXYZ")
        g.link(co, sep.inputs[0])
        z = sep.outputs["Z"]
        wob = g.mul(g.math("SUBTRACT", g.noise(co, 3.5, 4.0, 0.55), 0.5), 0.34)
        tide = g.smooth(0.0, 0.07, g.math("SUBTRACT", g.add(z, wob), 0.82))   # above the damp line
        c = g.mix(g.mul(g.math("SUBTRACT", 1.0, tide), 0.55), src, g.hsv(src, 0.5, 1.2, 0.58))
        edge = g.mul(g.smooth(0.7, 1.6, g.math("ABSOLUTE", sep.outputs["X"])), 0.55)
        top = g.mul(g.smooth(1.0, 1.7, z), 0.5)
        low = g.mul(g.smooth(0.25, 0.0, z), 0.5)
        shade = g.math("MAXIMUM", g.math("MAXIMUM", edge, top), low)
        c = g.mix(g.mul(shade, darken), c, g.hsv(src, 0.5, 0.9, 0.35))
        # long vertical damp streaks
        st = g.noise(g.mapping(co, scale=(9.0, 9.0, 0.7)), 1.0, 3.0, 0.5)
        c = g.mix(g.mul(g.smooth(0.55, 0.75, st), 0.5), c, g.hsv(src, 0.5, 0.9, 0.4))
        crack = g.mul(crack_pattern(g, co), 0.85)
        return g.mix(crack, c, srgb(14, 11, 9))
    tint(mat, fn)
    return mat


def pebble_iron(name):
    """Small dark iron pebble: near-black, patchy metallic, worn bright high points."""
    mat = bpy.data.materials.new(name)
    g = G(mat)
    co = g.coords()
    tarn = g.noise(co, 140.0, 4.0)
    geo = g.node("ShaderNodeNewGeometry")
    wear = g.smooth(0.57, 0.66, geo.outputs["Pointiness"])
    c = g.mix(g.smooth(0.4, 0.7, tarn), srgb(34, 30, 28), srgb(22, 19, 17))
    c = g.mix(g.mul(wear, 0.7), c, srgb(120, 112, 104))
    b = g.node("ShaderNodeBsdfPrincipled")
    g.link(c, b.inputs["Base Color"])
    g.link(g.remap(tarn, 0.3, 0.7, 0.85, 0.5), b.inputs["Metallic"])
    g.link(g.remap(tarn, 0.3, 0.7, 0.32, 0.6), b.inputs["Roughness"])
    bump = g.node("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.3
    bump.inputs["Distance"].default_value = 0.1 * MM
    g.link(g.noise(co, 400.0, 4.0), bump.inputs["Height"])
    g.link(bump.outputs["Normal"], b.inputs["Normal"])
    out = g.node("ShaderNodeOutputMaterial")
    g.link(b.outputs[0], out.inputs["Surface"])
    return mat


def cloth(name, base, **kw):
    return make_clay(name, base, mottle=0.22, rough=(0.82, 0.97), sss=0.05, prints=0.1, sheen=0.25,
                     dent=0.9, dent_scale=10, disp_mm=2.0, grime_col=srgb(30, 24, 18), grime_amt=0.5,
                     dust_amt=0.2, **kw)


def chunky_knit(g, co):
    """Heavy hand-knit: wavy ribs along Y, cable twists, bobbles."""
    w = g.node("ShaderNodeTexWave", wave_type="BANDS", bands_direction="X")
    g.link(co, w.inputs["Vector"])
    w.inputs["Scale"].default_value = 22.0
    w.inputs["Distortion"].default_value = 6.0
    w.inputs["Detail"].default_value = 3.0
    w.inputs["Detail Scale"].default_value = 1.5
    rows = g.noise(g.mapping(co, scale=(1.0, 30.0, 1.0)), 1.0, 2.0)
    bob = g.math("SUBTRACT", 1.0, g.smooth(0.0, 0.6, g.voronoi(co, 55.0, feature="SMOOTH_F1")))
    return g.add(g.mul(w.outputs["Fac"], 0.8), g.mul(rows, 0.35), g.mul(bob, 0.35))


def coil_pattern(g, co):
    """Braided rope: diagonal strands across the coil."""
    w = g.node("ShaderNodeTexWave", wave_type="BANDS", bands_direction="DIAGONAL")
    g.link(co, w.inputs["Vector"])
    w.inputs["Scale"].default_value = 75.0
    w.inputs["Distortion"].default_value = 2.0
    return g.mul(w.outputs["Fac"], 0.8)


def glass(name, rough=0.05, dirt=0.15, ior=1.45, tintc=(0.86, 0.92, 0.88, 1.0)):
    mat = bpy.data.materials.new(name)
    g = G(mat)
    co = g.coords()
    smear = g.noise(co, 12.0, 4.0)
    rn = g.remap(smear, 0.3, 0.7, rough, rough + dirt)
    b = g.node("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = tintc
    g.link(rn, b.inputs["Roughness"])
    b.inputs["IOR"].default_value = ior
    set_input(b, "Transmission Weight", 1.0)
    bump = g.node("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.15
    bump.inputs["Distance"].default_value = 0.2 * MM
    g.link(g.noise(co, 80.0, 4.0), bump.inputs["Height"])
    g.link(bump.outputs["Normal"], b.inputs["Normal"])
    out = g.node("ShaderNodeOutputMaterial")
    g.link(b.outputs[0], out.inputs["Surface"])
    mat.use_backface_culling = False
    return mat


def rain_glass(name="window_glass_rain"):
    """Window glass: static drops, plus streaks and runnels whose coordinates are driven
    by the frame number (they slide down; deterministic, no random flicker)."""
    mat = bpy.data.materials.new(name)
    g = G(mat)
    co = g.coords()
    mp = g.node("ShaderNodeMapping", name="RainMap")
    g.link(co, mp.inputs["Vector"])
    mp.inputs["Scale"].default_value = (1.0, 1.0, 1.0)
    # the pane's local Z is up; the flow offset is driven by the frame
    d = mat.node_tree.driver_add('nodes["RainMap"].inputs["Location"].default_value', 2)
    d.driver.type = "SCRIPTED"
    d.driver.expression = "frame * 0.011"
    flow = mp.outputs[0]
    # streaks: elongated cells, thin in X, long in Z (they scroll with the frame)
    sc = g.mapping(flow, scale=(95.0, 1.0, 5.0))
    cells = g.voronoi(sc, 1.0, feature="F1", out="Distance", rand=1.0)
    streak = g.math("SUBTRACT", 1.0, g.smooth(0.05, 0.32, cells))
    rn = g.noise(g.mapping(flow, scale=(170.0, 1.0, 3.0)), 1.0, 2.0)
    thin = g.smooth(0.5, 0.58, rn)
    tail = g.smooth(0.3, 0.9, g.noise(g.mapping(flow, scale=(60.0, 1.0, 9.0)), 1.0, 2.0))
    streaks = g.mul(g.add(g.mul(streak, 0.9), g.mul(thin, 0.5)), tail)
    # still droplets: round beads
    drops = g.math("SUBTRACT", 1.0, g.smooth(0.07, 0.16, g.voronoi(co, 85.0)))
    drops = g.mul(drops, g.smooth(0.42, 0.62, g.noise(co, 8.0, 2.0)))
    wet = g.math("MAXIMUM", streaks, drops, clamp=True)
    bump = g.node("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 1.0
    bump.inputs["Distance"].default_value = 4.0 * MM
    g.link(wet, bump.inputs["Height"])
    b = g.node("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = (0.82, 0.9, 0.95, 1.0)
    # dry glass is a bit dusty, wet bits are clear
    g.link(g.remap(wet, 0.0, 1.0, 0.38, 0.02), b.inputs["Roughness"])
    b.inputs["IOR"].default_value = 1.45
    set_input(b, "Transmission Weight", 1.0)
    g.link(bump.outputs["Normal"], b.inputs["Normal"])
    out = g.node("ShaderNodeOutputMaterial")
    g.link(b.outputs[0], out.inputs["Surface"])
    return mat


def shade_fabric(name, base, on_obj, strength=3.0):
    """Glowing, stained, pleated fabric lamp shade; emission driven by on_obj['on']."""
    mat = bpy.data.materials.new(name)
    g = G(mat)
    co = g.coords()
    stain = g.noise(co, 14.0, 4.0, 0.6, distortion=0.5)
    col = g.mix(g.smooth(0.4, 0.75, stain), base, srgb(96, 66, 34))
    b = g.node("ShaderNodeBsdfPrincipled")
    g.link(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.9
    set_input(b, "Emission Color", srgb(255, 168, 84))
    set_input(b, "Emission Strength", strength)
    out = g.node("ShaderNodeOutputMaterial")
    g.link(b.outputs[0], out.inputs["Surface"])
    drive_prop(mat.node_tree, f'nodes["{b.name}"].inputs["Emission Strength"].default_value', on_obj, "on",
               f"var * {strength} * (0.75 + 0.25 * 1)")
    return mat


def drive_prop(idblock, path, on_obj, prop, expr, index=-1):
    d = idblock.driver_add(path) if index < 0 else idblock.driver_add(path, index)
    v = d.driver.variables.new()
    v.name = "var"
    v.type = "SINGLE_PROP"
    v.targets[0].id_type = "OBJECT"
    v.targets[0].id = on_obj
    v.targets[0].data_path = f'["{prop}"]'
    d.driver.type = "SCRIPTED"
    d.driver.expression = expr
    return d


def emissive(name, color, strength, on_obj=None, solid=None):
    """Filament / lamp-bulb emission (driven by on_obj['on'] when given)."""
    mat = bpy.data.materials.new(name)
    g = G(mat)
    b = g.node("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = solid or (0.05, 0.03, 0.02, 1.0)
    set_input(b, "Emission Color", color)
    set_input(b, "Emission Strength", strength)
    out = g.node("ShaderNodeOutputMaterial")
    g.link(b.outputs[0], out.inputs["Surface"])
    if on_obj is not None:
        drive_prop(mat.node_tree, f'nodes["{b.name}"].inputs["Emission Strength"].default_value', on_obj, "on",
                   f"var * {strength}")
    return mat


def night_sky(name, strength=0.45):
    """Emissive blue-grey gradient outside the window, brighter near the rooftops."""
    mat = bpy.data.materials.new(name)
    g = G(mat)
    co = g.coords()
    sep = g.node("ShaderNodeSeparateXYZ")
    g.link(co, sep.inputs[0])
    t = g.smooth(0.2, 1.7, sep.outputs["Z"])
    cloud = g.noise(g.mapping(co, scale=(0.8, 1.0, 2.0)), 2.5, 4.0, 0.6)
    t = g.add(t, g.mul(g.math("SUBTRACT", cloud, 0.5), 0.35))
    col = g.mix(g.math("MINIMUM", g.math("MAXIMUM", t, 0.0), 1.0), srgb(88, 112, 150), srgb(22, 34, 62))
    e = g.node("ShaderNodeEmission")
    g.link(col, e.inputs["Color"])
    e.inputs["Strength"].default_value = strength
    out = g.node("ShaderNodeOutputMaterial")
    g.link(e.outputs[0], out.inputs["Surface"])
    return mat


def silhouette(name):
    mat = bpy.data.materials.new(name)
    g = G(mat)
    b = g.node("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = srgb(10, 12, 18)
    b.inputs["Roughness"].default_value = 0.9
    out = g.node("ShaderNodeOutputMaterial")
    g.link(b.outputs[0], out.inputs["Surface"])
    return mat


def textured_paper(name, filename, base_tint=(1.0, 0.95, 0.82), rough=0.85, bump_amt=0.5):
    mat = bpy.data.materials.new(name)
    g = G(mat)
    co = g.coords()
    tc = g.node("ShaderNodeTexCoord").outputs["UV"]
    img = bpy.data.images.load(os.path.join(TEX_DIR, filename), check_existing=True)
    tx = g.node("ShaderNodeTexImage", image=img, interpolation="Linear", extension="CLIP")
    g.link(tc, tx.inputs["Vector"])
    col = g.mix(0.35, tx.outputs["Color"], (base_tint[0] * 0.6, base_tint[1] * 0.5, base_tint[2] * 0.35, 1.0), blend="MULTIPLY")
    b = g.node("ShaderNodeBsdfPrincipled")
    g.link(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    set_input(b, "Subsurface Weight", 0.05)
    set_input(b, "Specular IOR Level", 0.15)
    bump = g.node("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_amt
    bump.inputs["Distance"].default_value = 0.5 * MM
    g.link(g.add(g.noise(co, 60.0, 5.0), g.mul(g.noise(co, 6.0, 2.0), 1.5)), bump.inputs["Height"])
    g.link(bump.outputs["Normal"], b.inputs["Normal"])
    out = g.node("ShaderNodeOutputMaterial")
    g.link(b.outputs[0], out.inputs["Surface"])
    return mat


# ------------------------------------------------------------------ the set's material library
def build_all_v1():
    P = {
        "plaster": srgb(84, 70, 58), "wood_floor": srgb(70, 50, 36), "wood": srgb(90, 63, 43),
        "wood_dark": srgb(50, 36, 27), "wood_pale": srgb(118, 90, 62),
        "iron": srgb(34, 30, 28), "sand": srgb(185, 166, 133), "mustard": srgb(192, 138, 46),
        "cream": srgb(216, 205, 182), "grey": srgb(168, 162, 148), "blackbrown": srgb(43, 34, 29),
    }
    m = {}
    m["plaster"] = plaster("set_plaster", P["plaster"], seed=1.3)
    m["plaster_side"] = plaster("set_plaster_side", srgb(92, 78, 64), seed=4.1, darken=0.62)
    m["ceiling"] = plaster("set_ceiling", srgb(80, 68, 56), seed=6.6, darken=0.4)
    m["floor"] = wood("set_floor", P["wood_floor"], grain=(14.0, 1.2, 14.0), seed=2.2, plank_var=(0, 0.11), disp=1.0)
    m["wood"] = wood("set_wood", P["wood"], grain=(60.0, 6.0, 8.0), seed=3.3)
    m["wood_x"] = wood("set_wood_x", P["wood"], grain=(6.0, 60.0, 8.0), seed=3.7)
    m["wood_dark"] = wood("set_wood_dark", P["wood_dark"], grain=(8.0, 8.0, 60.0), seed=5.1)
    m["wood_pale"] = wood("set_wood_pale", P["wood_pale"], grain=(60.0, 8.0, 8.0), seed=7.2)
    m["wood_post"] = wood("set_wood_post", srgb(58, 42, 30), grain=(8.0, 8.0, 50.0), seed=8.1)
    m["iron_frame"] = make_metal("set_iron_frame", srgb(28, 24, 22), rough=0.55)
    m["iron_worn"] = make_metal("set_iron_worn", srgb(46, 40, 36), rough=0.5)
    m["pebble"] = pebble_iron("set_pebble_iron")
    m["lamp_metal"] = make_metal("set_lamp_metal", srgb(26, 24, 22), rough=0.4)
    m["bucket"] = make_metal("set_bucket", srgb(72, 68, 62), rough=0.6)
    m["brass"] = make_metal("set_brass", srgb(120, 96, 60), rough=0.45)
    m["blanket"] = cloth("set_blanket", srgb(104, 84, 62), pattern=chunky_knit, pattern_amt=1.0, pattern_disp=True,
                         seed=2.9, stain_col=srgb(56, 42, 30), stain_amt=0.7)
    m["blanket"].displacement_method = "BOTH"
    m["linen"] = cloth("set_linen", P["grey"], seed=5.5, stain_col=srgb(120, 108, 90), stain_amt=0.7)
    m["mattress"] = cloth("set_mattress", srgb(120, 106, 84), seed=6.1, stain_col=srgb(84, 70, 52), stain_amt=0.8)
    m["rug"] = make_clay("set_rug", srgb(84, 64, 48), mottle=0.28, rough=(0.85, 0.97), sss=0.03, prints=0.05, dent=0.5,
                         dent_scale=20, disp_mm=3.0, pattern=coil_pattern, pattern_amt=1.0, pattern_disp=True,
                         grime_col=srgb(30, 22, 16), grime_amt=0.7, dust_amt=0.45, sheen=0.2, seed=9.9)
    m["rug"].displacement_method = "BOTH"
    for k, c in (("book_a", srgb(74, 50, 34)), ("book_b", srgb(62, 56, 44)), ("book_c", srgb(150, 118, 70)),
                 ("book_d", srgb(36, 30, 28))):
        m[k] = make_clay("set_" + k, c, mottle=0.25, rough=(0.65, 0.9), prints=0.1, dent=0.4, dent_scale=14,
                         disp_mm=0.5, grime_col=srgb(20, 15, 12), grime_amt=0.6, dust_amt=0.3, seed=len(k) + ord(k[-1]))
    m["pages"] = make_clay("set_pages", P["cream"], mottle=0.2, rough=(0.8, 0.95), prints=0.0, dent=0.2, disp_mm=0.2,
                           grime_col=srgb(60, 48, 34), grime_amt=0.7, dust_amt=0.2, seed=3.1)
    m["paper"] = make_clay("set_paper", P["cream"], mottle=0.2, rough=(0.8, 0.95), prints=0.0, dent=0.15, disp_mm=0.15,
                           grime_col=srgb(80, 64, 44), grime_amt=0.4, dust_amt=0.1, seed=3.8)
    m["mustard"] = make_clay("set_mustard", srgb(150, 106, 38), mottle=0.22, rough=(0.55, 0.8), prints=0.2, dent=0.4,
                             disp_mm=0.5, grime_col=srgb(50, 34, 16), grime_amt=0.6, dust_amt=0.2, seed=1.7)
    m["ceramic"] = make_clay("set_ceramic", srgb(168, 160, 140), mottle=0.18, rough=(0.3, 0.5), prints=0.0, dent=0.2,
                             disp_mm=0.2, grime_col=srgb(60, 50, 38), grime_amt=0.7, dust_amt=0.1, seed=2.4, spec=0.5)
    m["leather"] = make_clay("set_leather", srgb(30, 20, 14), mottle=0.22, rough=(0.55, 0.8), prints=0.2, dent=0.6,
                             disp_mm=1.0, grime_col=srgb(14, 10, 8), grime_amt=0.7, dust_amt=0.1, seed=5.5,
                             pattern=CM.leather_height, pattern_amt=0.4, edge_wear=(srgb(70, 52, 38), 0.2))
    m["lid_clay"] = make_clay("set_lid_clay", srgb(66, 48, 36), mottle=0.2, rough=(0.7, 0.9), prints=0.3, dent=0.8,
                              disp_mm=0.8, grime_col=srgb(26, 18, 12), grime_amt=0.6, dust_amt=0.2, seed=4.8)
    m["glass_jar"] = glass("set_glass_jar", rough=0.04, dirt=0.18)
    m["glass_bulb"] = glass("set_glass_bulb", rough=0.02, dirt=0.03, tintc=(1.0, 0.97, 0.92, 1.0))
    m["glass_rain"] = rain_glass()
    m["sky"] = night_sky("set_night_sky")
    m["silhouette"] = silhouette("set_silhouette")
    m["poster"] = textured_paper("set_poster", "poster_strongman.png")
    m["calendar"] = textured_paper("set_calendar", "calendar_x.png", base_tint=(1.0, 1.0, 0.95), bump_amt=0.3)
    m["dark"] = silhouette("set_underfloor")
    return m


# =====================================================================================
# v2: physically built miniature set. Each material has its own scale and wear; no
# universal clay/noise layer. 1 mm real = 0.004 BU. Clay only for the mug and plant pot.
# =====================================================================================
def _out(g, bsdf, disp=None):
    out = g.node("ShaderNodeOutputMaterial")
    g.link(bsdf.outputs[0], out.inputs["Surface"])
    return out


def _bsdf(g, color, rough, metallic=0.0, bump_h=None, bump_str=0.3, bump_mm=0.3, spec=0.4, sheen=0.0, coat=0.0):
    b = g.node("ShaderNodeBsdfPrincipled")
    g._sock(b.inputs["Base Color"], color)
    g._sock(b.inputs["Roughness"], rough)
    g._sock(b.inputs["Metallic"], metallic)
    set_input(b, "Specular IOR Level", spec)
    if sheen:
        set_input(b, "Sheen Weight", sheen)
        set_input(b, "Sheen Roughness", 0.6)
    if coat:
        set_input(b, "Coat Weight", coat)
    if bump_h is not None:
        bp = g.node("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump_str
        bp.inputs["Distance"].default_value = bump_mm * MM
        g.link(bump_h, bp.inputs["Height"])
        g.link(bp.outputs["Normal"], b.inputs["Normal"])
    return b


def _pointy(g, lo=0.52, hi=0.6):
    geo = g.node("ShaderNodeNewGeometry")
    return g.smooth(lo, hi, geo.outputs["Pointiness"])


def seg_dist(g, co, a, b):
    """Distance in XY from the point to the segment a-b."""
    sep = g.node("ShaderNodeSeparateXYZ")
    g.link(co, sep.inputs[0])
    px, py = sep.outputs["X"], sep.outputs["Y"]
    abx, aby = b[0] - a[0], b[1] - a[1]
    l2 = abx * abx + aby * aby
    t = g.math("MULTIPLY", g.add(g.mul(g.math("SUBTRACT", px, a[0]), abx / l2), g.mul(g.math("SUBTRACT", py, a[1]), aby / l2)),
               1.0, clamp=True)
    qx = g.math("SUBTRACT", g.math("SUBTRACT", px, a[0]), g.mul(t, abx))
    qy = g.math("SUBTRACT", g.math("SUBTRACT", py, a[1]), g.mul(t, aby))
    return g.math("SQRT", g.add(g.mul(qx, qx), g.mul(qy, qy)))


def wood_fine(name, base, along="Y", seed=0.0, paint=None, chip=0.6, plank=None, path=None, rough=0.6, stain=0.35):
    """Hand-cut basswood: fine grain (~0.4 mm lines), wiped stain, optional worn paint."""
    mat = bpy.data.materials.new(name)
    g = G(mat)
    co = g.coords()
    if seed:
        co = g.vmath("ADD", co, (seed, seed * 1.7, seed * 0.6)).outputs[0]
    ax = {"X": 0, "Y": 1, "Z": 2}[along]

    def sc(a, b):
        v = [a] * 3
        v[ax] = b
        return tuple(v)
    fine = g.noise(g.mapping(co, scale=sc(650.0, 30.0)), 1.0, 3.0, 0.6, distortion=0.5)
    rings = g.noise(g.mapping(co, scale=sc(90.0, 7.0)), 1.0, 2.0, 0.5, distortion=1.2)
    grain = g.add(g.mul(fine, 0.55), g.mul(rings, 0.6))
    val = g.remap(grain, 0.25, 1.1, 0.7, 1.12)
    wipe = g.remap(g.noise(g.mapping(co, scale=sc(7.0, 1.3)), 1.0, 2.0), 0.3, 0.7, 1.0 - stain, 1.05)
    v = g.mul(val, wipe)
    if plank:
        axp, width = plank
        sep = g.node("ShaderNodeSeparateXYZ")
        g.link(co, sep.inputs[0])
        idx = g.math("FLOOR", g.math("DIVIDE", sep.outputs[axp], width))
        wn = g.node("ShaderNodeTexWhiteNoise", noise_dimensions="1D")
        g.link(idx, wn.inputs["W"])
        v = g.mul(v, g.remap(wn.outputs["Value"], 0.0, 1.0, 0.75, 1.1))
    wood_col = g.hsv(base, 0.5, 1.0, v)
    rr = g.remap(fine, 0.3, 0.7, rough - 0.08, rough + 0.12)
    if path:
        d = None
        for (a, b) in path:
            dd = seg_dist(g, co, a, b)
            d = dd if d is None else g.math("MINIMUM", d, dd)
        wob = g.mul(g.math("SUBTRACT", g.noise(co, 9.0, 3.0), 0.5), 0.12)
        wear = g.math("SUBTRACT", 1.0, g.smooth(0.04, 0.2, g.add(d, wob)))
        wear = g.mul(wear, g.remap(g.noise(g.mapping(co, scale=sc(40.0, 4.0)), 1.0, 3.0), 0.3, 0.7, 0.55, 1.0))
        wood_col = g.mix(g.mul(wear, 0.8), wood_col, g.hsv(base, 0.5, 0.8, 1.9))
        rr = g.add(rr, g.mul(wear, -0.18))
    color = wood_col
    if paint is not None:
        pt = g.math("MULTIPLY", _pointy(g, 0.5, 0.57), g.smooth(0.35, 0.6, g.noise(co, 60.0, 3.0)), clamp=True)
        blot = g.math("MULTIPLY", g.smooth(0.66, 0.72, g.noise(co, 22.0, 3.0)), chip)
        chipm = g.math("MAXIMUM", g.mul(pt, 0.55), blot, clamp=True)
        pcol = g.hsv(paint, 0.5, 1.0, g.remap(g.noise(co, 14.0, 3.0), 0.3, 0.7, 0.85, 1.05))
        color = g.mix(chipm, pcol, wood_col)
        rr = g.remap(g.add(fine, g.mul(chipm, 0.6)), 0.0, 1.4, 0.42, 0.78)
    b = _bsdf(g, color, rr, bump_h=g.add(g.mul(fine, 0.6), g.mul(rings, 0.3)), bump_str=0.25, bump_mm=0.25)
    _out(g, b)
    mat.displacement_method = "BUMP"
    return mat


def wall_material(name, axis=0, plaster=(122, 114, 96), paper=(84, 86, 68), split=0.98):
    """Printed olive wallpaper on the lower wall (small repeat print, seams, scuffs), brushed
    painted plaster above (brush marks, hairline cracks, darker pooled corners)."""
    mat = bpy.data.materials.new(name)
    g = G(mat)
    co = g.coords()
    sep = g.node("ShaderNodeSeparateXYZ")
    g.link(co, sep.inputs[0])
    z = sep.outputs["Z"]
    u = sep.outputs["XYZ"[axis]] if False else sep.outputs["X" if axis == 0 else "Y"]
    # --- wallpaper
    cell = g.voronoi(g.mapping(co, scale=(110.0, 110.0, 110.0)), 1.0, rand=0.0)
    dots = g.math("SUBTRACT", 1.0, g.smooth(0.1, 0.17, cell))
    fine_s = g.math("ABSOLUTE", g.math("SINE", g.mul(g.add(u, g.mul(z, 0.0)), 260.0)))
    stripe = g.smooth(0.9, 0.97, fine_s)
    fade = g.remap(g.noise(co, 2.4, 3.0), 0.3, 0.7, 0.8, 1.15)
    pap = g.hsv(paper_c := srgb(*paper), 0.5, 1.0, fade)
    pap = g.mix(g.mul(dots, 0.2), pap, srgb(130, 124, 96))
    pap = g.mix(g.mul(stripe, 0.12), pap, srgb(60, 62, 44))
    fr = g.math("FRACT", g.add(g.math("DIVIDE", u, 0.4), 0.13))
    seam = g.math("SUBTRACT", 1.0, g.smooth(0.0, 0.006, g.math("MINIMUM", fr, g.math("SUBTRACT", 1.0, fr))))
    pap = g.mix(g.mul(seam, 0.6), pap, srgb(40, 38, 28))
    scuff = g.mul(g.smooth(0.75, 0.2, z), g.smooth(0.45, 0.7, g.noise(g.mapping(co, scale=(3.0, 3.0, 9.0)), 1.0, 3.0)))
    pap = g.mix(g.mul(scuff, 0.7), pap, srgb(52, 44, 34))
    damp = g.smooth(0.62, 0.78, g.noise(g.mapping(co, scale=(6.0, 6.0, 1.6)), 1.0, 4.0, 0.6))
    pap = g.mix(g.mul(damp, 0.5), pap, srgb(48, 42, 30))
    wp_h = g.add(g.mul(dots, 0.5), g.mul(seam, -0.6), g.mul(g.noise(co, 700.0, 2.0), 0.25))
    # --- painted plaster
    brush = g.noise(g.mapping(co, scale=(10.0, 10.0, 160.0)), 1.0, 3.0, 0.6, distortion=0.4)
    pl = g.hsv(srgb(*plaster), 0.5, 1.0, g.remap(g.noise(co, 3.0, 3.0), 0.3, 0.7, 0.78, 1.08))
    pl = g.mix(g.mul(g.smooth(0.55, 0.8, brush), 0.18), pl, srgb(150, 142, 122))
    warp = g.noise(co, 5.0, 3.0, out="Color")
    wco = g.vmath("ADD", co, g.vmath("SCALE", warp, scale=0.1).outputs[0]).outputs[0]
    ce = g.voronoi(wco, 1.3, feature="DISTANCE_TO_EDGE")
    crack = g.mul(g.math("SUBTRACT", 1.0, g.smooth(0.0, 0.0045, ce)), g.smooth(0.55, 0.7, g.noise(co, 2.5, 2.0)))
    pl = g.mix(g.mul(crack, 0.8), pl, srgb(28, 24, 20))
    corner = g.smooth(0.55, 1.55, g.math("ABSOLUTE", sep.outputs["X"]))
    topd = g.smooth(1.0, 1.55, z)
    pl = g.mix(g.mul(g.math("MAXIMUM", corner, topd), 0.45), pl, srgb(40, 34, 28))
    pl_h = g.add(g.mul(brush, 0.4), g.mul(crack, -0.6))
    m = g.smooth(split - 0.006, split + 0.006, g.add(z, g.mul(g.math("SUBTRACT", g.noise(co, 8.0, 2.0), 0.5), 0.01)))
    color = g.mix(m, pap, pl)
    h = g.add(g.mul(wp_h, g.math("SUBTRACT", 1.0, m)), g.mul(pl_h, m))
    b = _bsdf(g, color, g.remap(g.noise(co, 20.0, 2.0), 0.3, 0.7, 0.78, 0.95), bump_h=h, bump_str=0.4, bump_mm=0.5, spec=0.2)
    _out(g, b)
    mat.displacement_method = "BUMP"
    return mat


def ceiling_material(name):
    mat = bpy.data.materials.new(name)
    g = G(mat)
    co = g.coords()
    brush = g.noise(g.mapping(co, scale=(120.0, 12.0, 120.0)), 1.0, 3.0, 0.6, distortion=0.4)
    c = g.hsv(srgb(112, 104, 88), 0.5, 1.0, g.remap(g.noise(co, 3.0, 3.0), 0.3, 0.7, 0.75, 1.05))
    stain = g.mul(g.smooth(0.5, 0.75, g.noise(g.mapping(co, scale=(1.4, 1.4, 1.4)), 1.0, 4.0, 0.55, distortion=0.8)), 0.55)
    sep = g.node("ShaderNodeSeparateXYZ")
    g.link(co, sep.inputs[0])
    blob = g.math("SUBTRACT", 1.0, g.smooth(0.0, 0.55, g.math("SQRT", g.add(g.mul(g.math("SUBTRACT", sep.outputs["X"], 0.9), g.math("SUBTRACT", sep.outputs["X"], 0.9)),
                                                                       g.mul(g.math("SUBTRACT", sep.outputs["Y"], 0.5), g.math("SUBTRACT", sep.outputs["Y"], 0.5))))))
    c = g.mix(g.mul(g.math("MAXIMUM", g.mul(stain, 0.4), g.mul(blob, 0.7), clamp=True), 1.0), c, srgb(80, 60, 36))
    c = g.mix(g.mul(g.smooth(0.55, 1.6, g.math("ABSOLUTE", sep.outputs["X"])), 0.5), c, srgb(34, 30, 25))
    b = _bsdf(g, c, 0.9, bump_h=brush, bump_str=0.25, bump_mm=0.5, spec=0.15)
    _out(g, b)
    mat.displacement_method = "BUMP"
    return mat


def weave(g, co, period_mm=0.9):
    f = 2 * math.pi / (period_mm * MM)
    sep = g.node("ShaderNodeSeparateXYZ")
    g.link(co, sep.inputs[0])
    sx, sy, sz = (g.math("SINE", g.mul(sep.outputs[a], f)) for a in ("X", "Y", "Z"))
    cx, cy, cz = (g.math("COSINE", g.mul(sep.outputs[a], f)) for a in ("X", "Y", "Z"))
    h = g.add(g.mul(sx, cz), g.mul(sy, cx), g.mul(sz, cy))
    return g.add(g.mul(h, 0.35), g.mul(g.noise(co, 1500.0, 2.0), 0.4))


def fabric(name, base, period_mm=0.9, mottle=0.12, sheen=0.35, stain=None, translucent=0.0, rough=0.88):
    mat = bpy.data.materials.new(name)
    g = G(mat)
    co = g.coords()
    h = weave(g, co, period_mm)
    v = g.add(1.0, g.mul(g.math("SUBTRACT", g.noise(co, 5.0, 3.0), 0.5), mottle * 2), g.mul(h, 0.06))
    c = g.hsv(base, 0.5, 1.0, v)
    if stain is not None:
        c = g.mix(g.mul(g.smooth(0.6, 0.78, g.noise(co, 8.0, 4.0, 0.6)), 0.55), c, stain)
    b = _bsdf(g, c, rough, bump_h=h, bump_str=0.5, bump_mm=0.3, sheen=sheen, spec=0.2)
    if translucent > 0:
        tr = g.node("ShaderNodeBsdfTranslucent")
        g._sock(tr.inputs["Color"], g.hsv(base, 0.5, 1.0, 1.4))
        mx = g.node("ShaderNodeMixShader")
        mx.inputs[0].default_value = translucent
        g.link(b.outputs[0], mx.inputs[1])
        g.link(tr.outputs[0], mx.inputs[2])
        out = g.node("ShaderNodeOutputMaterial")
        g.link(mx.outputs[0], out.inputs["Surface"])
    else:
        _out(g, b)
    mat.displacement_method = "BUMP"
    return mat


def knit_wool(name, base, w=0.02, base2=None):
    """Coarse hand-knit: V stitch columns of width w (BU), rows ~0.8 w, wool fuzz."""
    mat = bpy.data.materials.new(name)
    g = G(mat)
    co = g.coords()
    sep = g.node("ShaderNodeSeparateXYZ")
    g.link(co, sep.inputs[0])
    x, y = sep.outputs["X"], sep.outputs["Y"]
    fx = g.math("FRACT", g.math("DIVIDE", x, w))
    colm = g.math("ABSOLUTE", g.math("SUBTRACT", fx, 0.5))                # 0 centre .. 0.5 edge
    yy = g.add(g.math("DIVIDE", y, w * 0.8), g.mul(colm, 0.9))
    ry = g.math("ABSOLUTE", g.math("SUBTRACT", g.math("FRACT", yy), 0.5))
    stitch = g.mul(g.math("SUBTRACT", 1.0, g.math("POWER", g.mul(ry, 2.0), 1.4)),
                   g.math("SUBTRACT", 1.0, g.math("POWER", g.mul(colm, 2.0), 2.2)))
    fuzz = g.noise(co, 900.0, 3.0)
    h = g.add(g.mul(stitch, 1.0), g.mul(fuzz, 0.25))
    v = g.add(g.remap(stitch, 0.0, 1.0, 0.65, 1.1), g.mul(g.math("SUBTRACT", g.noise(co, 6.0, 3.0), 0.5), 0.35))
    c = g.hsv(base, 0.5, 1.0, v)
    if base2 is not None:
        c = g.mix(g.smooth(0.5, 0.62, g.noise(g.mapping(co, scale=(2.0, 12.0, 2.0)), 1.0, 2.0)), c, g.hsv(base2, 0.5, 1.0, v))
    b = _bsdf(g, c, 0.95, bump_h=h, bump_str=0.9, bump_mm=1.0, sheen=0.5, spec=0.1)
    _out(g, b)
    mat.displacement_method = "BUMP"
    return mat


def paint_iron(name, paint=(26, 25, 24)):
    """Black painted wire/cast iron: worn through to bright steel on knobs and edges."""
    mat = bpy.data.materials.new(name)
    g = G(mat)
    co = g.coords()
    wear = g.math("MULTIPLY", _pointy(g, 0.505, 0.55), g.smooth(0.3, 0.55, g.noise(co, 50.0, 3.0)), clamp=True)
    wear = g.math("MAXIMUM", g.mul(wear, 1.4), g.mul(g.smooth(0.7, 0.76, g.noise(co, 25.0, 3.0)), 0.7), clamp=True)
    c = g.mix(wear, srgb(*paint), srgb(122, 120, 116))
    r = g.remap(wear, 0.0, 1.0, 0.42, 0.3)
    b = _bsdf(g, c, r, metallic=g.mul(wear, 0.95), bump_h=g.noise(co, 300.0, 3.0), bump_str=0.15, bump_mm=0.2, spec=0.5)
    _out(g, b)
    return mat


def cast_iron(name, base=(48, 46, 44), rust=True):
    mat = bpy.data.materials.new(name)
    g = G(mat)
    co = g.coords()
    ao = g.node("ShaderNodeAmbientOcclusion")
    ao.inputs["Distance"].default_value = 0.01
    ao.samples = 8
    crev = g.smooth(0.0, 0.6, g.math("SUBTRACT", 1.0, ao.outputs["AO"]))
    c = g.hsv(srgb(*base), 0.5, 1.0, g.remap(g.noise(co, 40.0, 4.0), 0.3, 0.7, 0.8, 1.15))
    if rust:
        c = g.mix(g.mul(crev, 0.55), c, srgb(86, 52, 32))
    c = g.mix(g.mul(_pointy(g, 0.5, 0.56), 0.5), c, srgb(124, 120, 114))
    b = _bsdf(g, c, g.remap(g.noise(co, 120.0, 4.0), 0.3, 0.7, 0.38, 0.62), metallic=0.85, bump_h=g.noise(co, 500.0, 4.0),
              bump_str=0.4, bump_mm=0.3)
    _out(g, b)
    return mat


def tin(name, paint, wear=0.7):
    """Painted tin: chips down to steel on edges."""
    mat = bpy.data.materials.new(name)
    g = G(mat)
    co = g.coords()
    chip = g.math("MAXIMUM", g.mul(_pointy(g, 0.5, 0.56), g.smooth(0.35, 0.55, g.noise(co, 70.0, 3.0))),
                  g.mul(g.smooth(0.74, 0.8, g.noise(co, 30.0, 3.0)), wear * 0.6), clamp=True)
    pc = g.hsv(srgb(*paint), 0.5, 1.0, g.remap(g.noise(co, 12.0, 3.0), 0.3, 0.7, 0.8, 1.05))
    c = g.mix(chip, pc, srgb(116, 112, 106))
    b = _bsdf(g, c, g.remap(chip, 0.0, 1.0, 0.45, 0.35), metallic=g.mul(chip, 0.9), bump_h=g.noise(co, 200.0, 3.0), bump_str=0.2,
              bump_mm=0.2, spec=0.5)
    _out(g, b)
    return mat


def leather(name, base=(52, 34, 22)):
    mat = bpy.data.materials.new(name)
    g = G(mat)
    co = g.coords()
    cr = g.voronoi(co, 140.0, feature="DISTANCE_TO_EDGE")
    h = g.math("SUBTRACT", 1.0, g.smooth(0.0, 0.08, cr))
    worn = g.smooth(0.45, 0.7, g.noise(co, 8.0, 3.0))
    c = g.mix(g.mul(worn, 0.6), g.hsv(srgb(*base), 0.5, 1.0, g.remap(h, 0, 1, 1.0, 0.7)), srgb(108, 84, 60))
    b = _bsdf(g, c, g.remap(worn, 0, 1, 0.65, 0.4), bump_h=h, bump_str=0.5, bump_mm=0.4, spec=0.4)
    _out(g, b)
    return mat


def card_cover(name, base):
    """Book cover: card with cloth, worn corners and edges."""
    mat = bpy.data.materials.new(name)
    g = G(mat)
    co = g.coords()
    cl = weave(g, co, 1.2)
    c = g.hsv(srgb(*base), 0.5, 1.0, g.remap(g.noise(co, 9.0, 3.0), 0.3, 0.7, 0.8, 1.1))
    c = g.mix(g.mul(_pointy(g, 0.5, 0.56), 0.7), c, g.hsv(srgb(*base), 0.5, 0.6, 1.7))
    b = _bsdf(g, c, 0.8, bump_h=cl, bump_str=0.3, bump_mm=0.2, spec=0.2)
    _out(g, b)
    return mat


def pages(name):
    mat = bpy.data.materials.new(name)
    g = G(mat)
    co = g.coords()
    lines = g.noise(g.mapping(co, scale=(30.0, 30.0, 900.0)), 1.0, 2.0)
    c = g.hsv(srgb(196, 184, 150), 0.5, 1.0, g.remap(lines, 0.3, 0.7, 0.8, 1.05))
    c = g.mix(g.smooth(0.55, 0.75, g.noise(co, 6.0, 3.0)), c, srgb(120, 96, 60))
    b = _bsdf(g, c, 0.85, bump_h=lines, bump_str=0.3, bump_mm=0.1, spec=0.1)
    _out(g, b)
    return mat


def clay_matte(name, base, **kw):
    """The only clay in the room: hand-sculpted ceramics (mug, plant pot, lamp base)."""
    return make_clay(name, base, mottle=0.14, rough=(0.6, 0.8), prints=0.5, print_density=0.35, dent=0.5, dent_scale=18,
                     disp_mm=0.6, streaks=0.4, grime_col=srgb(40, 32, 24), grime_amt=0.4, dust_amt=0.1, sss=0.03, **kw)


def printed_paper(name, filename, yellow=0.5, edge=0.6, bump=0.35):
    """Miniature printed paper: halftone image, yellowed, darker foxed edges, paper fibre."""
    mat = bpy.data.materials.new(name)
    g = G(mat)
    co = g.coords()
    uv = g.node("ShaderNodeTexCoord").outputs["UV"]
    img = bpy.data.images.load(os.path.join(TEX_DIR, filename), check_existing=True)
    tx = g.node("ShaderNodeTexImage", image=img, interpolation="Linear", extension="EXTEND")
    g.link(uv, tx.inputs["Vector"])
    sep = g.node("ShaderNodeSeparateXYZ")
    g.link(uv, sep.inputs[0])
    ex = g.math("MINIMUM", g.math("MINIMUM", sep.outputs["X"], g.math("SUBTRACT", 1.0, sep.outputs["X"])),
                g.math("MINIMUM", sep.outputs["Y"], g.math("SUBTRACT", 1.0, sep.outputs["Y"])))
    edgem = g.mul(g.math("SUBTRACT", 1.0, g.smooth(0.0, 0.12, ex)), edge)
    c = g.mix(yellow * 0.5, tx.outputs["Color"], srgb(176, 150, 96), blend="MULTIPLY")
    c = g.mix(g.mul(edgem, 0.7), c, srgb(96, 70, 40))
    fib = g.add(g.noise(g.mapping(co, scale=(500.0, 500.0, 90.0)), 1.0, 3.0), g.mul(g.noise(co, 40.0, 3.0), 0.5))
    b = _bsdf(g, c, 0.72, bump_h=fib, bump_str=bump, bump_mm=0.15, spec=0.2)
    _out(g, b)
    return mat


def glass2(name, rough=0.015, tintc=(0.95, 0.975, 0.965, 1.0)):
    """Clear lab-grade glass: IOR 1.5, faint fingerprint/dust roughness, a hint of green edge."""
    mat = bpy.data.materials.new(name)
    g = G(mat)
    co = g.coords()
    prints = g.smooth(0.6, 0.8, g.noise(g.mapping(co, scale=(40.0, 40.0, 40.0)), 1.0, 3.0, 0.6, distortion=1.5))
    dust = g.mul(g.smooth(0.7, 0.78, g.noise(co, 200.0, 2.0)), 0.5)
    r = g.add(rough, g.mul(prints, 0.07), g.mul(dust, 0.15))
    b = g.node("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = tintc
    g._sock(b.inputs["Roughness"], r)
    b.inputs["IOR"].default_value = 1.5
    set_input(b, "Transmission Weight", 1.0)
    set_input(b, "Specular IOR Level", 0.6)
    _out(g, b)
    mat.use_backface_culling = False
    return mat


def rubber(name, base=(54, 58, 50)):
    mat = bpy.data.materials.new(name)
    g = G(mat)
    co = g.coords()
    wear = g.smooth(0.5, 0.7, g.noise(co, 7.0, 3.0))
    c = g.mix(g.mul(wear, 0.6), g.hsv(srgb(*base), 0.5, 1.0, g.remap(g.noise(co, 30.0, 3.0), 0.3, 0.7, 0.85, 1.1)), srgb(98, 96, 84))
    b = _bsdf(g, c, 0.82, bump_h=g.noise(co, 400.0, 3.0), bump_str=0.4, bump_mm=0.3)
    _out(g, b)
    return mat


def leaf(name, brown):
    mat = bpy.data.materials.new(name)
    g = G(mat)
    co = g.coords()
    t = g.smooth(0.35, 0.7, g.noise(co, 25.0, 3.0))
    c = g.mix(t, srgb(84, 92, 54), srgb(98, 70, 38))
    b = _bsdf(g, c, 0.7, bump_h=g.noise(g.mapping(co, scale=(200.0, 20.0, 200.0)), 1.0, 2.0), bump_str=0.3, bump_mm=0.1)
    _out(g, b)
    return mat


def build_all():
    P = {"floor": srgb(66, 48, 36), "wood": srgb(88, 64, 44), "dark": srgb(70, 54, 42), "pale": srgb(124, 98, 70)}
    FLOOR_PATH = [((-0.72, 0.0), (0.15, 0.1)), ((0.15, 0.1), (0.62, 0.55)), ((0.62, 0.55), (1.0, -0.1))]
    m = {}
    m["wall_back"] = wall_material("set_wall_back", axis=0)
    m["wall_side"] = wall_material("set_wall_side", axis=1, plaster=(112, 106, 90))
    m["ceiling"] = ceiling_material("set_ceiling")
    m["floor"] = wood_fine("set_floor", P["floor"], "Y", 2.2, plank=(0, 0.11), path=FLOOR_PATH, rough=0.62, stain=0.45)
    m["wood"] = wood_fine("set_wood", P["wood"], "Y", 3.3)
    m["wood_x"] = wood_fine("set_wood_x", P["wood"], "X", 3.7)
    m["wood_z"] = wood_fine("set_wood_z", P["wood"], "Z", 3.9)
    m["wood_dark"] = wood_fine("set_wood_dark", P["dark"], "Y", 5.1, stain=0.3)
    m["wood_pale"] = wood_fine("set_wood_pale", P["pale"], "Y", 7.2)
    m["painted_dark"] = wood_fine("set_painted_dark", P["wood"], "X", 8.8, paint=srgb(44, 50, 40), chip=0.5)
    m["painted_cream"] = wood_fine("set_painted_cream", P["wood"], "Z", 9.3, paint=srgb(112, 106, 88), chip=0.7)
    m["paint_iron"] = paint_iron("set_paint_iron")
    m["cast_iron"] = cast_iron("set_cast_iron")
    m["steel"] = make_metal("set_steel", srgb(110, 108, 104), rough=0.35)
    m["brass"] = make_metal("set_brass", srgb(120, 96, 60), rough=0.45)
    m["pebble"] = pebble_iron("set_pebble_iron")
    m["tin_mustard"] = tin("set_tin_mustard", (150, 112, 44))
    m["tin_dark"] = tin("set_tin_dark", (44, 46, 42), 0.5)
    m["bucket"] = tin("set_bucket", (96, 100, 96), 0.9)
    m["lamp_metal"] = tin("set_lamp_metal", (34, 36, 34), 0.6)
    m["blanket"] = knit_wool("set_blanket", srgb(98, 84, 58), 0.02, srgb(74, 78, 56))
    m["linen"] = fabric("set_linen", srgb(176, 168, 144), 0.9, stain=srgb(120, 104, 70))
    m["mattress"] = fabric("set_mattress", srgb(150, 142, 118), 1.0, stain=srgb(110, 94, 62))
    m["curtain"] = fabric("set_curtain", srgb(74, 72, 56), 0.9, mottle=0.2, translucent=0.12, stain=srgb(56, 50, 36))
    m["rug"] = knit_wool("set_rug", srgb(62, 50, 40), 0.014, srgb(50, 44, 36))
    m["rug"].name = "set_rug"
    for k, c in (("book_a", (74, 52, 36)), ("book_b", (62, 66, 50)), ("book_c", (146, 118, 72)), ("book_d", (40, 38, 36))):
        m[k] = card_cover("set_" + k, c)
    m["pages"] = pages("set_pages")
    m["paper"] = printed_paper("set_paper", "poster_strongman.png", 0.2, 0.2)
    m["paper"] = fabric("set_paper_plain", srgb(150, 138, 110), 1.5, sheen=0.0, rough=0.8, stain=srgb(116, 98, 66))
    m["leather"] = leather("set_leather")
    m["rubber"] = rubber("set_mat_rubber")
    m["mug"] = clay_matte("set_mug_clay", srgb(150, 112, 52), seed=1.7)
    m["pot"] = clay_matte("set_pot_clay", srgb(122, 74, 52), seed=2.9)
    m["ceramic"] = clay_matte("set_lamp_ceramic", srgb(150, 144, 124), seed=3.1)
    m["leaf"] = leaf("set_leaf", None)
    m["glass_jar"] = glass2("set_glass_jar")
    m["glass_bulb"] = glass2("set_glass_bulb", 0.01, (1.0, 0.98, 0.94, 1.0))
    m["glass_rain"] = rain_glass()
    m["sky"] = night_sky("set_night_sky", 0.5)
    m["silhouette"] = silhouette("set_silhouette")
    m["poster"] = printed_paper("set_poster", "poster_strongman.png", 0.6, 0.7)
    m["calendar"] = printed_paper("set_calendar", "calendar_x.png", 0.5, 0.5)
    m["photo_a"] = printed_paper("set_photo_a", "photo_a.png", 0.7, 0.3)
    m["photo_b"] = printed_paper("set_photo_b", "photo_b.png", 0.7, 0.3)
    m["dark"] = silhouette("set_underfloor")
    return lookdev_v3(m)


# =====================================================================================
# v3 look-dev (lead): scanned CC0 detail layered under each material's own identity.
# Scans (Poly Haven, assets/external/polyhaven, see LICENSES.md) give real structure:
# grain, weave, cracks, grime streaks. They are applied as *relative* value detail
# (luminance / its mean), normal detail and roughness variation, tiled at miniature
# scale, so the palette stays art-directed and nothing reads as a photo pasted on.
# Missing files are skipped: the procedural material stays as it is.
# =====================================================================================
EXT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "assets", "external", "polyhaven"))
_MEAN = {}


def _scan_image(tid, kind, noncolor):
    p = os.path.join(EXT_DIR, tid, f"{tid}_{kind}.jpg")
    if not os.path.exists(p):
        return None
    img = bpy.data.images.load(p, check_existing=True)
    if noncolor:
        img.colorspace_settings.name = "Non-Color"
    return img


def _mean_lum(img):
    if img.name not in _MEAN:
        import numpy as np
        px = np.empty(len(img.pixels), dtype=np.float32)
        img.pixels.foreach_get(px)
        px = px.reshape(-1, 4)[::7]
        _MEAN[img.name] = float(max(1e-3, (px[:, :3] @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)).mean()))
    return _MEAN[img.name]


def _g_on(mat):
    g = G.__new__(G)
    g.nt, g.x = mat.node_tree, 6000
    return g


def _tex(g, img, vec):
    t = g.node("ShaderNodeTexImage", image=img, interpolation="Linear", projection="BOX", extension="REPEAT")
    t.projection_blend = 0.25
    g.link(vec, t.inputs["Vector"])
    return t


def scan(mat, tid, tile_bu, col=0.6, contrast=1.0, nrm=0.4, rough=0.5, rot_z=0.0, seed=0.0, desat=1.0):
    """Layer scan `tid` into `mat`. tile_bu: world size of one texture tile at miniature scale.
    col: how much of the relative value detail multiplies the base colour (0..1).
    contrast: exaggerate/flatten that detail. nrm: normal-map strength. rough: blend toward
    the scan roughness. desat: keep 1.0 (value only) so scan hue never leaks in."""
    if mat is None or not mat.use_nodes:
        return mat
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return mat
    g = _g_on(mat)
    co = g.node("ShaderNodeTexCoord").outputs["Object"]
    vec = g.mapping(co, scale=(1.0 / tile_bu,) * 3, rot=(0.0, 0.0, rot_z), loc=(seed, seed * 1.3, seed * 0.7))
    dimg = _scan_image(tid, "diffuse", False)
    if dimg is not None and col > 0:
        d = _tex(g, dimg, vec)
        bw = g.node("ShaderNodeRGBToBW")
        g.link(d.outputs["Color"], bw.inputs[0])
        rel = g.math("DIVIDE", bw.outputs[0], _mean_lum(dimg))
        rel = g.add(1.0, g.mul(g.math("SUBTRACT", rel, 1.0), contrast))
        rel = g.math("MAXIMUM", g.add(1.0, g.mul(g.math("SUBTRACT", rel, 1.0), col)), 0.05)
        bc = bsdf.inputs["Base Color"]
        if bc.links:
            src = bc.links[0].from_socket
        else:
            rgb = g.node("ShaderNodeRGB")
            rgb.outputs[0].default_value = tuple(bc.default_value)
            src = rgb.outputs[0]
        mx = g.node("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY")
        mx.inputs["Factor"].default_value = 1.0
        g.link(src, mx.inputs[6])
        cm = g.node("ShaderNodeCombineColor")
        for i in range(3):
            g.link(rel, cm.inputs[i])
        g.link(cm.outputs[0], mx.inputs[7])
        g.link(mx.outputs[2], bc)
    nimg = _scan_image(tid, "nor_gl", True)
    if nimg is not None and nrm > 0:
        n = _tex(g, nimg, vec)
        nm = g.node("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = nrm
        g.link(n.outputs["Color"], nm.inputs["Color"])
        ni = bsdf.inputs["Normal"]
        if ni.links and ni.links[0].from_node.type == "BUMP":
            g.link(nm.outputs[0], ni.links[0].from_node.inputs["Normal"])
        else:
            g.link(nm.outputs[0], ni)
    rimg = _scan_image(tid, "rough", True)
    if rimg is not None and rough > 0:
        r = _tex(g, rimg, vec)
        ri = bsdf.inputs["Roughness"]
        base_r = ri.links[0].from_socket if ri.links else ri.default_value
        g.link(g.math("MULTIPLY", g.add(g.mul(base_r, 1.0 - rough), g.mul(r.outputs["Color"], rough)), 1.0, clamp=True), ri)
    return mat


def set_base(mat, rgb):
    """Replace a material's flat base colour value where it is a plain default (no links)."""
    b = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if b is not None and not b.inputs["Base Color"].links:
        b.inputs["Base Color"].default_value = srgb(*rgb)


def lookdev_v3(m):
    """Lead look-dev pass over the v2 library. Tile sizes are in BU (1 BU ~ 25 cm miniature)."""
    W = "fine_grained_wood"
    # floor: fine hand-cut grain + worn-floor roughness/wear, across the planks' own variation
    scan(m["floor"], W, 0.22, col=0.85, contrast=2.6, nrm=0.45, rough=0.4, rot_z=0.0, seed=0.3)
    scan(m["floor"], "wood_floor_worn", 0.9, col=0.25, contrast=1.0, nrm=0.0, rough=0.35, rot_z=math.pi / 2, seed=1.1)
    for k, s in (("wood", 0.2), ("wood_x", 0.6), ("wood_z", 0.9), ("wood_dark", 1.4), ("wood_pale", 1.9)):
        rz = math.pi / 2 if k == "wood_x" else 0.0
        scan(m[k], W, 0.16, col=0.85, contrast=2.4, nrm=0.4, rough=0.3, rot_z=rz, seed=s)
    for k in ("painted_dark", "painted_cream"):
        scan(m[k], "rusty_painted_metal", 0.35, col=0.35, contrast=0.8, nrm=0.15, rough=0.25, seed=0.4)
    # walls: grimy streaked wallpaper/plaster (gravity streaks, stains) + fine crackle in the plaster
    for k, s in (("wall_back", 0.0), ("wall_side", 2.3)):
        scan(m[k], "decrepit_wallpaper", 0.75, col=0.85, contrast=1.6, nrm=0.25, rough=0.3, seed=s)
        scan(m[k], "worn_cracked_plaster", 0.45, col=0.18, contrast=1.0, nrm=0.12, rough=0.0, seed=s + 0.7)
    scan(m["ceiling"], "decrepit_wallpaper", 1.0, col=0.9, contrast=1.8, nrm=0.2, rough=0.2, seed=4.0)
    # fabrics: real weave/fibre scale
    for k, t in (("linen", 0.05), ("mattress", 0.06), ("curtain", 0.05)):
        scan(m[k], "rough_linen", t, col=0.0, nrm=0.6, rough=0.3)
    scan(m["blanket"], "knitted_fleece", 0.08, col=0.7, contrast=2.0, nrm=0.7, rough=0.2)
    scan(m["blanket"], "decrepit_wallpaper", 0.5, col=0.5, contrast=1.2, nrm=0.0, rough=0.0, seed=3.3)  # handled, uneven wool
    scan(m["rug"], "dirty_carpet", 0.14, col=0.9, contrast=1.6, nrm=0.6, rough=0.3)
    for k in ("rug", "blanket"):
        b = next(n for n in m[k].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        set_input(b, "Sheen Weight", 0.12 if k == "rug" else 0.25)   # wool, not satin: no blue sheen
    # metals / leather
    scan(m["paint_iron"], "rusty_painted_metal", 0.3, col=0.3, contrast=0.8, nrm=0.2, rough=0.3)
    for k in ("cast_iron", "bucket", "tin_dark", "lamp_metal"):
        scan(m[k], "rusty_metal_02", 0.25, col=0.25, contrast=0.7, nrm=0.25, rough=0.4)
    for k in ("leather", "rubber"):
        scan(m[k], "brown_leather", 0.12, col=0.3, nrm=0.4, rough=0.3)
    return m
