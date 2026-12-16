"""Studio material library (bpy).

Stylized PBR: base colours come from the studio palette, roughness is set per material
type, bump is subtle and only at scales the camera can resolve, and large low-contrast
variation breaks up flat CG colour. No image textures: everything is procedural and
licence-free. Each builder returns a cached material, so calling it twice is free.
"""
import bpy

# Studio palette (see productions/*/WORLD_BIBLE.md). Warm, slightly desaturated.
PALETTE = {
    "cream": "#efe3c8", "sand": "#d9c39b", "terracotta": "#c0623f", "brick": "#9c4a35",
    "sage": "#8fa585", "teal": "#2f6f73", "mustard": "#d9a43a", "slate": "#4d5d73",
    "navy": "#26344f", "charcoal": "#2b2b2e", "ink": "#16161a", "white": "#f4f1ea",
    "plum": "#6b3a55", "leaf": "#4f7a3a", "leaf_dark": "#2f5228", "bark": "#5a4434",
    "asphalt": "#3a3b3d", "concrete": "#b8b2a7", "rust": "#8a4b2a",
}


def rgba(c):
    """'#rrggbb' or palette name -> linear RGBA."""
    c = PALETTE.get(c, c)
    if isinstance(c, (tuple, list)):
        return (*c[:3], 1.0)
    h = c.lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    srgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in srgb]
    return (*lin, 1.0)


def _new(name):
    m = bpy.data.materials.get(name)
    if m:
        return m, None
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    return m, nt


def _bsdf(nt):
    return next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")


def _node(nt, kind, **inputs):
    n = nt.nodes.new(kind)
    for k, v in inputs.items():
        n.inputs[k].default_value = v
    return n


def _link(nt, a, b):
    nt.links.new(a, b)


def _variation(nt, color, amount=0.08, scale=1.5, coord="Object"):
    """Large, low-contrast value variation so big surfaces are not one flat colour."""
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = _node(nt, "ShaderNodeTexNoise", Scale=scale, Detail=3.0, Roughness=0.5)
    _link(nt, tc.outputs[coord], noise.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = tuple(v * (1 - amount) for v in color[:3]) + (1,)
    ramp.color_ramp.elements[1].color = tuple(min(1, v * (1 + amount)) for v in color[:3]) + (1,)
    _link(nt, noise.outputs["Fac"], ramp.inputs["Fac"])
    return ramp.outputs["Color"], tc


def _bump(nt, height_socket, strength, distance=0.01):
    b = _node(nt, "ShaderNodeBump", Strength=strength, Distance=distance)
    _link(nt, height_socket, b.inputs["Height"])
    return b


def paint(name, color, rough=0.55, spec=0.5, var=0.06, bevel=0.0, metallic=0.0, coat=0.0):
    """Painted/coated hard surface. bevel>0 adds a shader-rounded edge highlight (Cycles)."""
    m, nt = _new(name)
    if not nt:
        return m
    p = _bsdf(nt)
    col, tc = _variation(nt, rgba(color), var)
    _link(nt, col, p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = rough
    p.inputs["Specular IOR Level"].default_value = spec
    p.inputs["Metallic"].default_value = metallic
    p.inputs["Coat Weight"].default_value = coat
    if bevel:
        bv = _node(nt, "ShaderNodeBevel")
        bv.inputs["Radius"].default_value = bevel
        _link(nt, bv.outputs["Normal"], p.inputs["Normal"])
    return m


def skin(name, color):
    """Soft skin: subtle subsurface, broad soft highlight, no texture noise."""
    m, nt = _new(name)
    if not nt:
        return m
    p = _bsdf(nt)
    c = rgba(color)
    p.inputs["Base Color"].default_value = c
    p.inputs["Roughness"].default_value = 0.48
    p.inputs["Subsurface Weight"].default_value = 0.12
    p.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.2)
    p.inputs["Subsurface Scale"].default_value = 0.02
    p.inputs["Specular IOR Level"].default_value = 0.35
    return m


def fabric(name, color, weave=420.0, rough=0.82, sheen=0.35, fold_scale=6.0):
    """Cloth: fine weave bump (visible in close-ups), soft sheen, gentle fold shading."""
    m, nt = _new(name)
    if not nt:
        return m
    p = _bsdf(nt)
    col, tc = _variation(nt, rgba(color), 0.07, scale=2.5)
    _link(nt, col, p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = rough
    p.inputs["Specular IOR Level"].default_value = 0.3
    p.inputs["Sheen Weight"].default_value = sheen
    p.inputs["Sheen Tint"].default_value = (1, 1, 1, 1)
    weave_t = _node(nt, "ShaderNodeTexWave", Scale=weave, Distortion=0.5)
    weave_t.wave_type = "BANDS"
    _link(nt, tc.outputs["Object"], weave_t.inputs["Vector"])
    folds = _node(nt, "ShaderNodeTexNoise", Scale=fold_scale, Detail=2.0)
    _link(nt, tc.outputs["Object"], folds.inputs["Vector"])
    mix = _node(nt, "ShaderNodeMath")
    mix.operation = "MULTIPLY_ADD"
    mix.inputs[1].default_value = 0.15
    _link(nt, weave_t.outputs["Fac"], mix.inputs[0])
    _link(nt, folds.outputs["Fac"], mix.inputs[2])
    b = _bump(nt, mix.outputs[0], 0.18, 0.004)
    _link(nt, b.outputs["Normal"], p.inputs["Normal"])
    return m


def rubber(name, color, rough=0.7):
    return paint(name, color, rough=rough, spec=0.3, var=0.03)


def metal(name, color, rough=0.32):
    return paint(name, color, rough=rough, spec=0.5, var=0.05, metallic=1.0)


def glass_window(name, tint="#3d5563", interior="#2a2420"):
    """Window glass: strong sky reflection at grazing angles, dim interior behind.

    Cheaper and more readable than true transmission: a Fresnel mix of a dark interior
    gradient and a mirror-like glossy layer."""
    m, nt = _new(name)
    if not nt:
        return m
    p = _bsdf(nt)
    uvn = nt.nodes.new("ShaderNodeUVMap")  # each pane has its own 0..1 UV square
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    _link(nt, uvn.outputs["UV"], sep.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")  # interior: darker at the bottom, lit ceiling at top
    ramp.color_ramp.elements[0].color = tuple(v * 0.35 for v in rgba(interior)[:3]) + (1,)
    ramp.color_ramp.elements[1].color = tuple(min(1, v * 1.6) for v in rgba(interior)[:3]) + (1,)
    _link(nt, sep.outputs["Y"], ramp.inputs["Fac"])
    mixc = _node(nt, "ShaderNodeMix", Factor=0.35)
    mixc.data_type = "RGBA"
    _link(nt, ramp.outputs["Color"], mixc.inputs[6])
    mixc.inputs[7].default_value = rgba(tint)
    _link(nt, mixc.outputs[2], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.04
    p.inputs["Specular IOR Level"].default_value = 1.0
    p.inputs["IOR"].default_value = 1.52
    p.inputs["Coat Weight"].default_value = 1.0
    p.inputs["Coat Roughness"].default_value = 0.02
    return m


def emissive(name, color, strength=4.0):
    m, nt = _new(name)
    if not nt:
        return m
    p = _bsdf(nt)
    p.inputs["Base Color"].default_value = rgba(color)
    p.inputs["Emission Color"].default_value = rgba(color)
    p.inputs["Emission Strength"].default_value = strength
    return m


def brick(name, color="brick", mortar="#cfc6b6", scale=1.0):
    """Running-bond brick: 0.215 x 0.065 m bricks with recessed mortar (bump)."""
    m, nt = _new(name)
    if not nt:
        return m
    p = _bsdf(nt)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1 / scale, 1 / scale, 1 / scale)
    _link(nt, tc.outputs["Object"], mp.inputs["Vector"])
    # Project facade coordinates: bricks run along x and y, rows along z.
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    _link(nt, mp.outputs["Vector"], sep.inputs["Vector"])
    add = _node(nt, "ShaderNodeMath")
    add.operation = "ADD"
    _link(nt, sep.outputs["X"], add.inputs[0])
    _link(nt, sep.outputs["Y"], add.inputs[1])
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    _link(nt, add.outputs[0], comb.inputs["X"])
    _link(nt, sep.outputs["Z"], comb.inputs["Y"])
    b = _node(nt, "ShaderNodeTexBrick", Scale=1.0, **{"Mortar Size": 0.012, "Brick Width": 0.225,
                                                       "Row Height": 0.075, "Bias": 0.0})
    b.offset = 0.5
    bc = rgba(color)
    b.inputs["Color1"].default_value = bc
    b.inputs["Color2"].default_value = tuple(v * 0.78 for v in bc[:3]) + (1,)
    b.inputs["Mortar"].default_value = rgba(mortar)
    _link(nt, comb.outputs["Vector"], b.inputs["Vector"])
    _link(nt, b.outputs["Color"], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.85
    p.inputs["Specular IOR Level"].default_value = 0.3
    inv = _node(nt, "ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    _link(nt, b.outputs["Fac"], inv.inputs[1])
    bump = _bump(nt, inv.outputs[0], 0.5, 0.006)
    _link(nt, bump.outputs["Normal"], p.inputs["Normal"])
    return m


def slabs(name, color="concrete", size=0.9, joint="#8f897f"):
    """Concrete sidewalk slabs with tooled joints and slight per-slab tone change."""
    m, nt = _new(name)
    if not nt:
        return m
    p = _bsdf(nt)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    b = _node(nt, "ShaderNodeTexBrick", Scale=1.0, **{"Mortar Size": 0.008, "Brick Width": size,
                                                       "Row Height": size, "Bias": 0.0,
                                                       "Mortar Smooth": 0.3})
    b.offset = 0.0
    c = rgba(color)
    b.inputs["Color1"].default_value = c
    b.inputs["Color2"].default_value = tuple(v * 0.9 for v in c[:3]) + (1,)
    b.inputs["Mortar"].default_value = rgba(joint)
    _link(nt, tc.outputs["Object"], b.inputs["Vector"])
    grime = _node(nt, "ShaderNodeTexNoise", Scale=0.8, Detail=4.0)
    _link(nt, tc.outputs["Object"], grime.inputs["Vector"])
    mix = _node(nt, "ShaderNodeMix", Factor=0.12)
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    _link(nt, grime.outputs["Fac"], mix.inputs[0])
    _link(nt, b.outputs["Color"], mix.inputs[6])
    mix.inputs[7].default_value = (0.55, 0.52, 0.48, 1)
    _link(nt, mix.outputs[2], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.9
    p.inputs["Specular IOR Level"].default_value = 0.3
    fine = _node(nt, "ShaderNodeTexNoise", Scale=180.0, Detail=2.0)
    _link(nt, tc.outputs["Object"], fine.inputs["Vector"])
    h = _node(nt, "ShaderNodeMath")
    h.operation = "MULTIPLY_ADD"
    h.inputs[1].default_value = 0.15
    _link(nt, fine.outputs["Fac"], h.inputs[0])
    _link(nt, b.outputs["Fac"], h.inputs[2])
    inv = _node(nt, "ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    _link(nt, h.outputs[0], inv.inputs[1])
    bump = _bump(nt, inv.outputs[0], 0.35, 0.004)
    _link(nt, bump.outputs["Normal"], p.inputs["Normal"])
    return m


def asphalt(name, color="asphalt"):
    """Road surface: fine aggregate bump, broad darker wheel tracks and patches."""
    m, nt = _new(name)
    if not nt:
        return m
    p = _bsdf(nt)
    col, tc = _variation(nt, rgba(color), 0.14, scale=0.35)
    _link(nt, col, p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.88
    p.inputs["Specular IOR Level"].default_value = 0.35
    fine = _node(nt, "ShaderNodeTexVoronoi", Scale=220.0)
    _link(nt, tc.outputs["Object"], fine.inputs["Vector"])
    bump = _bump(nt, fine.outputs["Distance"], 0.25, 0.003)
    _link(nt, bump.outputs["Normal"], p.inputs["Normal"])
    return m


def wood(name, color="#8a5a3b", rough=0.6):
    """Painted-over or varnished wood: stretched noise grain along local x."""
    m, nt = _new(name)
    if not nt:
        return m
    p = _bsdf(nt)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0, 18.0, 18.0)
    _link(nt, tc.outputs["Object"], mp.inputs["Vector"])
    grain = _node(nt, "ShaderNodeTexNoise", Scale=3.0, Detail=6.0, Distortion=0.4)
    _link(nt, mp.outputs["Vector"], grain.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    c = rgba(color)
    ramp.color_ramp.elements[0].color = tuple(v * 0.72 for v in c[:3]) + (1,)
    ramp.color_ramp.elements[1].color = tuple(min(1, v * 1.12) for v in c[:3]) + (1,)
    _link(nt, grain.outputs["Fac"], ramp.inputs["Fac"])
    _link(nt, ramp.outputs["Color"], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = rough
    bump = _bump(nt, grain.outputs["Fac"], 0.12, 0.003)
    _link(nt, bump.outputs["Normal"], p.inputs["Normal"])
    return m


def foliage(name, color="leaf"):
    """Leaves: translucent, two-tone, soft."""
    m, nt = _new(name)
    if not nt:
        return m
    p = _bsdf(nt)
    col, tc = _variation(nt, rgba(color), 0.22, scale=4.0)
    _link(nt, col, p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.6
    p.inputs["Subsurface Weight"].default_value = 0.25
    p.inputs["Subsurface Radius"].default_value = (0.4, 1.0, 0.2)
    p.inputs["Subsurface Scale"].default_value = 0.05
    p.inputs["Specular IOR Level"].default_value = 0.4
    return m


def stucco(name, color="cream"):
    """Rendered plaster wall: fine trowel bump and broad weathering."""
    m, nt = _new(name)
    if not nt:
        return m
    p = _bsdf(nt)
    col, tc = _variation(nt, rgba(color), 0.07, scale=0.6)
    _link(nt, col, p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.88
    p.inputs["Specular IOR Level"].default_value = 0.3
    fine = _node(nt, "ShaderNodeTexNoise", Scale=60.0, Detail=5.0, Roughness=0.6)
    _link(nt, tc.outputs["Object"], fine.inputs["Vector"])
    bump = _bump(nt, fine.outputs["Fac"], 0.2, 0.004)
    _link(nt, bump.outputs["Normal"], p.inputs["Normal"])
    return m


def hair(name, color):
    """Stylized hair mass: matte, soft clumped strand texture running front-to-back."""
    m, nt = _new(name)
    if not nt:
        return m
    p = _bsdf(nt)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (90.0, 4.0, 90.0)  # stretched along Y = strands front-back
    _link(nt, tc.outputs["Object"], mp.inputs["Vector"])
    strands = _node(nt, "ShaderNodeTexNoise", Scale=1.0, Detail=4.0, Roughness=0.55)
    _link(nt, mp.outputs["Vector"], strands.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    c = rgba(color)
    ramp.color_ramp.elements[0].color = tuple(v * 0.75 for v in c[:3]) + (1,)
    ramp.color_ramp.elements[1].color = tuple(min(1, v * 1.3 + 0.004) for v in c[:3]) + (1,)
    _link(nt, strands.outputs["Fac"], ramp.inputs["Fac"])
    _link(nt, ramp.outputs["Color"], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.58
    p.inputs["Specular IOR Level"].default_value = 0.35
    bump = _bump(nt, strands.outputs["Fac"], 0.12, 0.002)
    _link(nt, bump.outputs["Normal"], p.inputs["Normal"])
    return m


def clear_glass(name, tint="#e9f1ee"):
    """Real transmissive glass for shopfronts the camera looks through."""
    m, nt = _new(name)
    if not nt:
        return m
    p = _bsdf(nt)
    p.inputs["Base Color"].default_value = rgba(tint)
    p.inputs["Transmission Weight"].default_value = 1.0
    p.inputs["Roughness"].default_value = 0.02
    p.inputs["IOR"].default_value = 1.45
    return m


def stripes(name, a, b, width=0.25, axis="X", rough=0.75):
    """Awning canvas: woven stripes along an object axis."""
    m, nt = _new(name)
    if not nt:
        return m
    p = _bsdf(nt)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    _link(nt, tc.outputs["Object"], sep.inputs["Vector"])
    mul = _node(nt, "ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = 1.0 / (2 * width)
    _link(nt, sep.outputs[axis], mul.inputs[0])
    fr = _node(nt, "ShaderNodeMath")
    fr.operation = "FRACT"
    _link(nt, mul.outputs[0], fr.inputs[0])
    gt = _node(nt, "ShaderNodeMath")
    gt.operation = "GREATER_THAN"
    gt.inputs[1].default_value = 0.5
    _link(nt, fr.outputs[0], gt.inputs[0])
    mix = _node(nt, "ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value = rgba(a)
    mix.inputs[7].default_value = rgba(b)
    _link(nt, gt.outputs[0], mix.inputs[0])
    _link(nt, mix.outputs[2], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = rough
    p.inputs["Sheen Weight"].default_value = 0.3
    weave = _node(nt, "ShaderNodeTexWave", Scale=600.0)
    _link(nt, tc.outputs["Object"], weave.inputs["Vector"])
    bump = _bump(nt, weave.outputs["Fac"], 0.12, 0.002)
    _link(nt, bump.outputs["Normal"], p.inputs["Normal"])
    return m


def ink_outline(name="CS_InkOutline", color="#241c26"):
    """Inverted-hull outline: flat ink seen by the camera on the hull's inner side, invisible
    to everything else (no shadows, no reflections, never covers the object it outlines)."""
    m, nt = _new(name)
    if not nt:
        return m
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    lp = nt.nodes.new("ShaderNodeLightPath")
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    _link(nt, geo.outputs["Backfacing"], inv.inputs[1])
    fac = nt.nodes.new("ShaderNodeMath")
    fac.operation = "MULTIPLY"
    _link(nt, lp.outputs["Is Camera Ray"], fac.inputs[0])
    _link(nt, inv.outputs[0], fac.inputs[1])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = rgba(color)
    em.inputs["Strength"].default_value = 1.0
    mix = nt.nodes.new("ShaderNodeMixShader")
    _link(nt, fac.outputs[0], mix.inputs[0])
    _link(nt, tr.outputs[0], mix.inputs[1])
    _link(nt, em.outputs[0], mix.inputs[2])
    _link(nt, mix.outputs[0], out.inputs["Surface"])
    return m


def flatten(mat, k=0.7):
    """Cartoon flat shading: blend the lit BSDF with an unlit copy of its own base colour, so a
    surface reads as one clean colour with only a soft hint of form (the painted 2D-in-3D look).
    k = share of the unlit colour. Ink, emissive and non-Principled materials are left alone."""
    nt = mat.node_tree if mat and mat.use_nodes else None
    p = nt and next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    out = nt and next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if not p or not out or mat.get("cs_flat") is not None or p.inputs["Emission Strength"].default_value > 0:
        return mat
    em = nt.nodes.new("ShaderNodeEmission")
    base = p.inputs["Base Color"]
    if base.is_linked:
        nt.links.new(base.links[0].from_socket, em.inputs["Color"])
    else:
        em.inputs["Color"].default_value = base.default_value
    toon = nt.nodes.new("ShaderNodeBsdfToon")  # hard light/shadow edge = drawn cel shadow
    toon.component, toon.inputs["Size"].default_value, toon.inputs["Smooth"].default_value = "DIFFUSE", 0.6, 0.04
    if base.is_linked:
        nt.links.new(base.links[0].from_socket, toon.inputs["Color"])
    else:
        toon.inputs["Color"].default_value = base.default_value
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = k
    nt.links.new(toon.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    mat["cs_flat"] = k
    return mat
