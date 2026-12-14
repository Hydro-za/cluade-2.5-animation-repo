"""Head and face (bpy): eyes, brows and a shape-keyed mouth, all driven by rig face props.

Face design (studio identity, 3D stick figure): tall ink-oval eyes with a small catch-light
that slide around the sphere to look, short ink-dash brows, and a mouth that is always
visible: an ink line at rest that opens into a dark interior with teeth and tongue.

Mouth shapes (shape keys, additive): open, wide, narrow, smile, frown, o.
"""
import math

import bpy
from mathutils import Matrix, Vector

from .. import geometry as G
from ..environments import materials as M
from . import base_model as B

# expression -> face prop values (missing props = 0)
EXPRESSIONS = {
    "neutral": {"smile": 0.08},
    "happy": {"smile": 0.85, "brow_raise_L": 0.3, "brow_raise_R": 0.3, "mouth_open": 0.12},
    "curious": {"brow_raise_L": 0.75, "brow_raise_R": 0.15, "mouth_narrow": 0.25, "smile": 0.1},
    "surprised": {"mouth_o": 0.7, "mouth_open": 0.25, "brow_raise_L": 1.1, "brow_raise_R": 1.1},
    "shocked": {"mouth_o": 0.5, "mouth_open": 0.7, "brow_raise_L": 1.4, "brow_raise_R": 1.4},
    "worried": {"frown": 0.45, "brow_angry": -0.8, "brow_raise_L": 0.35, "brow_raise_R": 0.35},
    "angry": {"frown": 0.6, "brow_angry": 1.0, "brow_raise_L": -0.4, "brow_raise_R": -0.4},
    "sad": {"frown": 0.8, "brow_angry": -0.9, "look_y": -0.35},
    "determined": {"brow_angry": 0.45, "smile": 0.15, "mouth_wide": 0.1},
    "skeptical": {"brow_raise_L": 0.9, "brow_raise_R": -0.3, "frown": 0.15, "mouth_narrow": 0.2},
}

MOUTH_N = 28
# shape: (width, height, corner curve, centre drop)
_MS = 1.4  # mouth scale relative to the 0.165 m head these shapes were designed on
MOUTH_SHAPES = {k: tuple(_MS * x for x in v) for k, v in {
    "Basis": (0.050, 0.0060, 0.003, 0.0),
    "open": (0.048, 0.050, 0.0, -0.014),
    "wide": (0.072, 0.022, 0.002, -0.004),
    "narrow": (0.026, 0.030, 0.0, -0.004),
    "smile": (0.066, 0.010, 0.019, 0.002),
    "frown": (0.054, 0.008, -0.015, -0.002),
    "o": (0.034, 0.056, 0.0, -0.014),
}.items()}
EYE_AZ, EYE_EL, EYE_SIZE = 0.25, 0.10, (0.031, 0.012, 0.047)
BROW_AZ, BROW_EL = 0.27, 0.31
MOUTH_EL = -0.24
MOUTH_DRIVERS = {"open": "mouth_open", "wide": "mouth_wide", "narrow": "mouth_narrow",
                 "smile": "smile", "frown": "frown", "o": "mouth_o"}


def _dir(az, el):
    """Unit direction from the head centre: az from front (-Y) towards +X, el up."""
    return Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))


def _frame_at(az, el):
    """World matrix on the head surface: +Y out of the face, +Z up along the surface."""
    n = _dir(az, el)
    up = (Vector((0, 0, 1)) - n * n.z).normalized()
    x = n.cross(up)  # right-handed frame: x, y=n (out), z=up
    m = Matrix((x, n, up)).transposed().to_4x4()
    m.translation = B.HEAD_C + Vector((n.x * B.HEAD_R, n.y * B.HEAD_R * B.HEAD_SQUASH[1], n.z * B.HEAD_R))
    return m


def _drive(owner, path, index, rig, expression, props):
    fc = owner.driver_add(path, index) if index is not None else owner.driver_add(path)
    d = fc.driver
    d.type = "SCRIPTED"
    for var_name, prop in props.items():
        v = d.variables.new()
        v.name = var_name
        v.type = "SINGLE_PROP"
        v.targets[0].id = rig
        v.targets[0].data_path = f'["{prop}"]'
    d.expression = expression
    return fc


def build_head(name, rig, skin_mat, brow_color, coll):
    head = G.sphere(name + "_head", B.HEAD_R, loc=B.HEAD_C, scale=B.HEAD_SQUASH, mat=skin_mat,
                    collection=coll, segs=48, rings=24)
    G.subsurf(head, 1, 1)
    G.parent_keep(head, rig, "head")
    eye_mat = M.paint("CS_Eye", "#16121a", rough=0.45, spec=0.3, var=0.0, coat=0.15)
    glint_mat = M.emissive("CS_EyeGlint", "#ffffff", 1.5)
    brow_mat = M.paint(f"CS_Brow_{name}", brow_color, rough=0.6, var=0.0)
    for side, s in ((1, "L"), (-1, "R")):
        # Eye: pivot at the head centre (rotating it slides the eye over the sphere = gaze).
        piv = bpy.data.objects.new(f"{name}_eye_pivot.{s}", None)
        coll.objects.link(piv)
        piv.location = B.HEAD_C
        G.parent_keep(piv, rig, "head")
        _drive(piv, "rotation_euler", 2, rig, "x*0.42", {"x": "look_x"})  # +x = character's left
        _drive(piv, "rotation_euler", 0, rig, "-y*0.30", {"y": "look_y"})  # +y = up
        eye = G.sphere(f"{name}_eye.{s}", 1.0, mat=eye_mat, collection=coll, segs=24, rings=12)
        eye.matrix_world = _frame_at(side * EYE_AZ, EYE_EL) @ Matrix.Diagonal((*EYE_SIZE, 1))
        G.parent_keep(eye, piv)
        _drive(eye, "scale", 2, rig, "1-0.9*b", {"b": f"blink_{s}"})
        glint = G.sphere(f"{name}_glint.{s}", 1.0, mat=glint_mat, collection=coll, segs=12, rings=6)
        glint.matrix_world = (_frame_at(side * EYE_AZ + 0.035, EYE_EL + 0.09)
                              @ Matrix.Translation((0, 0.011, 0)) @ Matrix.Diagonal((0.0075, 0.002, 0.0075, 1)))
        G.parent_keep(glint, eye)
        # Brow: pivot at head centre (raise = slide up), brow rotates about its own normal (angle).
        bpiv = bpy.data.objects.new(f"{name}_brow_pivot.{s}", None)
        coll.objects.link(bpiv)
        bpiv.location = B.HEAD_C
        G.parent_keep(bpiv, rig, "head")
        _drive(bpiv, "rotation_euler", 0, rig, "-r*0.10", {"r": f"brow_raise_{s}"})
        brow = _brow(f"{name}_brow.{s}", brow_mat, coll)
        brow.matrix_world = _frame_at(side * BROW_AZ, BROW_EL)
        G.parent_keep(brow, bpiv)
        _drive(brow, "rotation_euler", 1, rig, f"{side}*a*0.42", {"a": "brow_angry"})
    mouth = _mouth(name, rig, head, coll)
    return head, mouth


def _brow(name, mat, coll):
    pts = [(-0.036, -0.005, -0.004), (0.0, 0.0, 0.004), (0.036, -0.005, -0.002)]
    nodes = [{"p": p, "r": (0.0105, 0.0065)} for p in pts]
    v, f, _, _ = G.loft(nodes, sides=10, per_seg=3, front=(0, 1, 0))
    mb = G.MeshBuilder()
    mb.add(v, f)
    ob = mb.object(name, [mat], coll)
    G.subsurf(ob, 1, 1)
    return ob


def _ring(shape):
    w, h, k, drop = shape
    pts = []
    for i in range(MOUTH_N):
        t = 2 * math.pi * i / MOUTH_N
        x = 0.5 * w * math.cos(t)
        z = 0.5 * h * math.sin(t) + k * (2 * x / w) ** 2 + drop * (0.5 - 0.5 * math.sin(t))
        pts.append((x, 0.0, z))
    return pts


def _mouth_material(name, rig):
    """Dark interior; tongue low, teeth high; teeth fade in only as the mouth opens."""
    mat = bpy.data.materials.new(f"CS_Mouth_{name}")
    mat.use_nodes = True
    nt = mat.node_tree
    p = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    uv = nt.nodes.new("ShaderNodeUVMap")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv.outputs["UV"], sep.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position, cr.elements[0].color = 0.0, M.rgba("#a8434f")    # tongue
    cr.elements[1].position, cr.elements[1].color = 0.32, M.rgba("#3a1015")   # throat
    e = cr.elements.new(0.80)
    e.color = M.rgba("#2a0b0f")
    e = cr.elements.new(0.86)
    e.color = M.rgba("#efe9de")                                                # upper teeth
    nt.links.new(sep.outputs["Y"], ramp.inputs["Fac"])
    teeth_amt = nt.nodes.new("ShaderNodeValue")
    teeth_amt.name = "TeethAmount"
    _drive(teeth_amt.outputs[0], "default_value", None, rig, "min(1.0,(a+w+o)*3.0)",
           {"a": "mouth_open", "w": "mouth_wide", "o": "mouth_o"})
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value = M.rgba("#2a0b0f")
    nt.links.new(teeth_amt.outputs[0], mix.inputs[0])
    nt.links.new(ramp.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.4
    p.inputs["Specular IOR Level"].default_value = 0.4
    return mat


def _mouth(name, rig, head, coll):
    rest = _ring(MOUTH_SHAPES["Basis"])
    verts = rest + [(0.0, 0.0, MOUTH_SHAPES["Basis"][3])]
    faces = [(i, (i + 1) % MOUTH_N, MOUTH_N) for i in range(MOUTH_N)]
    me = bpy.data.meshes.new(name + "_mouth")
    me.from_pydata(verts, [], faces)
    uvl = me.uv_layers.new(name="UVMap")
    openring = _ring(MOUTH_SHAPES["open"])
    w, h = MOUTH_SHAPES["open"][:2]
    for poly in me.polygons:
        for li in poly.loop_indices:
            vi = me.loops[li].vertex_index
            if vi == MOUTH_N:
                uvl.data[li].uv = (0.5, 0.5)
            else:
                t = 2 * math.pi * vi / MOUTH_N
                uvl.data[li].uv = (0.5 + 0.5 * math.cos(t), 0.5 + 0.5 * math.sin(t))
    me.materials.append(_mouth_material(name, rig))
    ob = bpy.data.objects.new(name + "_mouth", me)
    coll.objects.link(ob)
    ob.matrix_world = _frame_at(0.0, MOUTH_EL)
    ob.shape_key_add(name="Basis")
    for key, shape in MOUTH_SHAPES.items():
        if key == "Basis":
            continue
        sk = ob.shape_key_add(name=key)
        for i, p in enumerate(_ring(shape) + [(0.0, 0.0, shape[3])]):
            sk.data[i].co = p
        _drive(sk, "value", None, rig, "v", {"v": MOUTH_DRIVERS[key]})
    sw = ob.modifiers.new("OnHead", "SHRINKWRAP")
    sw.target, sw.wrap_method, sw.offset = head, "NEAREST_SURFACEPOINT", 0.0016
    G.parent_keep(ob, rig, "head")
    return ob


def apply(rig, expr, weight=1.0):
    """Set face props for an expression (unkeyed; animation code keys them)."""
    vals = EXPRESSIONS[expr]
    for k in ("smile", "frown", "mouth_o", "mouth_open", "mouth_wide", "mouth_narrow",
              "brow_raise_L", "brow_raise_R", "brow_angry", "look_y"):
        rig[k] = vals.get(k, 0.0) * weight
