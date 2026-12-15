"""Mesh-building helpers shared by characters and environments (bpy).

loft() sweeps elliptical (or custom-profile) sections along a polyline. It also returns,
for every vertex, which bones it belongs to and how much, so lofted limbs are skinned
exactly along their chain instead of by heat weighting.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector


def smoothstep(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def resample(nodes, per_seg):
    """Insert per_seg sections per segment; values (radii etc.) interpolate smoothly."""
    out = []
    for i in range(len(nodes) - 1):
        a, b = nodes[i], nodes[i + 1]
        for k in range(per_seg):
            t = k / per_seg
            out.append({key: (_lerp(a[key], b[key], smoothstep(t) if key != "p" else t)
                              if key in b else a[key]) for key in a} | {"seg": i, "t": t})
    out.append(dict(nodes[-1], seg=len(nodes) - 2, t=1.0))
    return out


def _lerp(a, b, t):
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a + (b - a) * t
    if isinstance(a, (tuple, list, Vector)) and not isinstance(a, str):
        return tuple(x + (y - x) * t for x, y in zip(a, b))
    return a if t < 0.5 else b


def loft(nodes, sides=16, per_seg=4, cap_start=True, cap_end=True, front=(0, -1, 0),
         profile=None, bones=None, blend=0.05, wobble=None, tags=None):
    """Sweep sections along nodes.

    nodes: [{'p': (x,y,z), 'r': (side_radius, front_radius)}, ...]
    profile(theta, section) -> radius multiplier, for non-elliptical shapes.
    bones: one bone name per segment (len(nodes)-1); vertex weights blend across joints
           over `blend` metres.
    wobble(theta, s, section) -> multiplier: cloth folds and the like.
    tags: one region tag per segment (body masking under clothes).
    Returns (verts, faces, weights, vtags) where weights[i] = {bone: w}.
    """
    secs = resample(nodes, per_seg)
    pts = [Vector(s["p"]) for s in secs]
    # cumulative arc length per section and per node
    arc = [0.0]
    for i in range(1, len(pts)):
        arc.append(arc[-1] + (pts[i] - pts[i - 1]).length)
    node_arc = [0.0]
    for i in range(1, len(nodes)):
        node_arc.append(node_arc[-1] + (Vector(nodes[i]["p"]) - Vector(nodes[i - 1]["p"])).length)

    f0 = Vector(front)
    verts, weights, rings, vtags = [], [], [], []
    for i, s in enumerate(secs):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        fr = (f0 - f0.dot(d) * d)
        if fr.length < 1e-6:
            fr = Vector((0, 0, 1)) - Vector((0, 0, 1)).dot(d) * d
        fr.normalize()
        side = d.cross(fr).normalized()
        rs, rf = s["r"]
        w = _weights(arc[i], node_arc, bones, blend) if bones else {}
        ring = []
        for k in range(sides):
            th = 2 * math.pi * k / sides
            m = profile(th, s) if profile else 1.0
            if wobble:
                m *= wobble(th, arc[i], s)
            v = pts[i] + side * (math.cos(th) * rs * m) + fr * (math.sin(th) * rf * m)
            ring.append(len(verts))
            verts.append(tuple(v))
            weights.append(w)
            vtags.append(tags[s["seg"]] if tags else None)
        rings.append(ring)
    faces = []
    for a, b in zip(rings, rings[1:]):
        for k in range(sides):
            faces.append((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))
    for cap, ring, end in ((cap_start, rings[0], 0), (cap_end, rings[-1], -1)):
        if cap:  # domed cap: one inset ring plus a centre fan, so subdivision stays round
            c = pts[end]
            d = (pts[1] - pts[0]) if end == 0 else (pts[-1] - pts[-2])
            d = d.normalized() * (-1 if end == 0 else 1)
            rs, rf = secs[end]["r"]
            dome = min(rs, rf) * 0.55
            inner = []
            for k in ring:
                v = c + (Vector(verts[k]) - c) * 0.6 + d * dome * 0.75
                inner.append(len(verts))
                verts.append(tuple(v))
                weights.append(weights[k])
                vtags.append(vtags[k])
            tip = len(verts)
            verts.append(tuple(c + d * dome))
            weights.append(weights[ring[0]])
            vtags.append(vtags[ring[0]])
            for k in range(sides):
                q = (ring[k], ring[(k + 1) % sides], inner[(k + 1) % sides], inner[k])
                faces.append(q if end == -1 else q[::-1])
                t = (inner[k], inner[(k + 1) % sides], tip)
                faces.append(t if end == -1 else t[::-1])
    return verts, faces, weights, vtags


def _weights(s, node_arc, bones, blend):
    n = len(bones)
    k = max(0, min(n - 1, next((i for i in range(n) if s <= node_arc[i + 1] + 1e-9), n - 1)))
    d0, d1 = s - node_arc[k], node_arc[k + 1] - s
    if k > 0 and d0 < blend:
        w = 0.5 + 0.5 * smoothstep(d0 / blend)
        return {bones[k]: w, bones[k - 1]: 1 - w} if bones[k] != bones[k - 1] else {bones[k]: 1.0}
    if k < n - 1 and d1 < blend:
        w = 0.5 + 0.5 * smoothstep(d1 / blend)
        return {bones[k]: w, bones[k + 1]: 1 - w} if bones[k] != bones[k + 1] else {bones[k]: 1.0}
    return {bones[k]: 1.0}


class MeshBuilder:
    """Accumulates loft()/other parts into one mesh with per-part materials and weights."""

    def __init__(self):
        self.verts, self.faces, self.mats, self.weights, self.tags = [], [], [], [], []

    def add(self, verts, faces, weights=None, mat=0, tags=None):
        base = len(self.verts)
        self.verts += verts
        self.weights += weights or [{} for _ in verts]
        self.tags += tags if isinstance(tags, list) else [tags] * len(verts)
        for f in faces:
            self.faces.append(tuple(i + base for i in f))
            self.mats.append(mat)
        return base

    def object(self, name, materials, collection=None, smooth=True):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.verts, [], self.faces)
        me.validate()
        for m in materials:
            me.materials.append(m)
        for poly, mi in zip(me.polygons, self.mats):
            poly.material_index = mi
            poly.use_smooth = smooth
        ob = bpy.data.objects.new(name, me)
        (collection or bpy.context.scene.collection).objects.link(ob)
        groups = {}
        for i, w in enumerate(self.weights):
            for bone, val in w.items():
                g = groups.get(bone) or ob.vertex_groups.new(name=bone)
                groups[bone] = g
                g.add([i], val, "REPLACE")
        tags = {}
        for i, t in enumerate(self.tags):
            if t:
                tags.setdefault(t, []).append(i)
        for t, idx in tags.items():
            ob.vertex_groups.new(name="region:" + t).add(idx, 1.0, "REPLACE")
        return ob


def subsurf(ob, view=1, render=2):
    m = ob.modifiers.new("Subdivision", "SUBSURF")
    m.levels, m.render_levels = view, render
    return m


def bevel(ob, width=0.01, segments=2, angle=35):
    m = ob.modifiers.new("Bevel", "BEVEL")
    m.width, m.segments = width, segments
    m.limit_method = "ANGLE"
    m.angle_limit = math.radians(angle)
    m.harden_normals = False
    return m


def box(name, size, loc=(0, 0, 0), mat=None, bevel_w=0.0, collection=None, rot=(0, 0, 0)):
    """Axis-aligned box (size = full extents) with an optional bevel modifier."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.location, ob.rotation_euler = loc, rot
    if mat:
        me.materials.append(mat)
    (collection or bpy.context.scene.collection).objects.link(ob)
    if bevel_w:
        bevel(ob, bevel_w, 2, 30)
    return ob


def cylinder(name, r, depth, loc=(0, 0, 0), mat=None, sides=24, rot=(0, 0, 0), collection=None,
             bevel_w=0.0, r2=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=sides, radius1=r, radius2=r if r2 is None else r2,
                          depth=depth)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = len(p.vertices) == 4
    ob = bpy.data.objects.new(name, me)
    ob.location, ob.rotation_euler = loc, rot
    if mat:
        me.materials.append(mat)
    (collection or bpy.context.scene.collection).objects.link(ob)
    if bevel_w:
        bevel(ob, bevel_w, 2, 40)
    return ob


def sphere(name, r, loc=(0, 0, 0), scale=(1, 1, 1), mat=None, collection=None, segs=32, rings=16):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=r)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    ob.location, ob.scale = loc, scale
    if mat:
        me.materials.append(mat)
    (collection or bpy.context.scene.collection).objects.link(ob)
    return ob


def collection(name, parent=None):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in (parent or bpy.context.scene.collection).children:
        (parent or bpy.context.scene.collection).children.link(c)
    return c


def parent_keep(child, parent, bone=None):
    """Parent without moving the child (optionally to a bone).

    The child's world matrix moves into matrix_parent_inverse and its own transform
    becomes identity, so drivers/keys on location/rotation/scale act in the child's
    own rest axes instead of overwriting its placement."""
    bpy.context.view_layer.update()  # location/scale set just before must reach matrix_world
    w = child.matrix_world.copy()
    child.parent = parent
    if bone:
        child.parent_type = "BONE"
        child.parent_bone = bone
    child.matrix_parent_inverse = Matrix.Identity(4)
    child.matrix_basis = Matrix.Identity(4)
    bpy.context.view_layer.update()
    p = child.matrix_world.copy()  # = parent (bone) world matrix now
    child.matrix_parent_inverse = p.inverted() @ w


def look_rot(direction, up=(0, 0, 1)):
    """Rotation matrix whose -Z looks along direction (camera convention)."""
    d = Vector(direction).normalized()
    return d.to_track_quat("-Z", "Y").to_matrix().to_4x4()



def box_geo(x0, x1, y0, y1, z0, z1):
    """Verts/faces of an axis-aligned box from extents (for MeshBuilder.add)."""
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
         (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return v, f


def quad_geo(x0, x1, y, z0, z1):
    """A vertical quad facing -Y (glass panes), with UVs left to the caller."""
    return [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], [(0, 1, 2, 3)]


def uv_unit_quads(ob, mat_index):
    """Give every quad with this material a 0..1 UV square (per-window shading)."""
    me = ob.data
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        if poly.material_index != mat_index or len(poly.loop_indices) != 4:
            continue
        for li, c in zip(poly.loop_indices, ((0, 0), (1, 0), (1, 1), (0, 1))):
            uv.data[li].uv = c


def join(objs, name=None):
    """Join objects into the first one (keeps materials)."""
    objs = [o for o in objs if o]
    if len(objs) > 1:
        with bpy.context.temp_override(active_object=objs[0], selected_editable_objects=objs):
            bpy.ops.object.join()
    if name:
        objs[0].name = name
    return objs[0]


def outline(ob, thickness, mat):
    """Ink outline as an inverted hull (solidify outwards, normals flipped, own material).
    Added last, so it follows armature deformation and subdivision."""
    n = max(1, len(ob.material_slots))
    if not ob.material_slots:
        ob.data.materials.append(None)
    for _ in range(n):
        ob.data.materials.append(mat)
    m = ob.modifiers.new("InkOutline", "SOLIDIFY")
    m.thickness, m.offset = thickness, 1.0
    m.use_flip_normals, m.use_even_offset = True, False
    m.material_offset = m.material_offset_rim = n
    return m


def sway(ob, deg=2.0, period=3.0, axis=0, phase=0.0, path="rotation_euler"):
    """Endless gentle oscillation on one channel (a SIN generator modifier, so it needs no keys
    and covers any frame range): hanging lamps, foliage, signs."""
    from bpy_extras import anim_utils
    ob.keyframe_insert(path, index=axis, frame=1)
    ad = ob.animation_data
    fc = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot).fcurves.find(path, index=axis)
    m = fc.modifiers.new("FNGENERATOR")
    m.function_type = "SIN"
    m.amplitude = math.radians(deg) if path == "rotation_euler" else deg
    m.phase_multiplier = 2 * math.pi / (period * 30.0)
    m.phase_offset = phase
    m.use_additive = True
    return ob
