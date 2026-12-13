"""ClipFact full-3D character: a sculpted, rigged, clothed character built procedurally in Blender from
assets/characters/<id>/character.yaml (the character library: same file -> same character in every shot).

Look: stylized animated-film proportions (~4.4 heads), soft subdivided forms, big glossy 3D eyes with real lids,
brows and a shape-keyed mouth, cloth / skin (subsurface) / hair materials, lit by the scene like everything else.

Rig (one armature, everything skinned to it with computed weights; front = -Y, character's left = +X):
  root > hips > spine > chest > neck > head > eye.L/R, lid_up.L/R, lid_lo.L/R, brow.L/R
  chest > clav.L/R > upper_arm > fore_arm > hand ;  hips > thigh.L/R > shin > foot
  Bones are rolled so local X = pitch (+ = forward / down for the spine and limbs, + = up for eyes, lids, feet),
  local Y = twist, local Z = lateral. Values for .R bones are written mirrored (same number = same motion).
Face controls: eye/lid/brow bones + mouth shape keys open, wide, round, smile, frown (on the mouth object).

character.yaml keys used: name, build normal|stocky|slim, skin, eyes (iris colour), face{nose round|long|button,
  eye_scale}, outfit{top, top_style shirt|uniform|suit|coat|coat_open|vest|hoodie|overalls|apron|dress, pattern
  stripes|pinstripe|plaid, shirt, bottom, accent, shoes, accessory tie|bowtie|neckerchief|scarf|glasses|hat_*,
  hat hat_cap|hat_round|hat_straw|hat_newsboy, hat_color, extras[glasses, moustache, belt, badge, pens, suspenders,
  flower]}, hair{style short|tuft|bald|long|bun|curly, color}.
"""
from __future__ import annotations

import math
import random
import sys
import zlib
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import cfb_core as C

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))
import cfcommon as cf  # noqa: E402

EYES = ["open", "blink", "wide", "happy", "angry", "sad", "side", "squint"]          # legacy names, still accepted
MOUTHS = ["A", "B", "C", "D", "E", "F", "G", "H", "X", "smile", "frown", "grin"]
FACE0 = {"brow_l": 0.0, "brow_r": 0.0, "brow_tilt": 0.0, "lid_up": 0.3, "lid_lo": 0.0, "lid_tilt": 0.0,
         "open": 0.0, "wide": 0.0, "round": 0.0, "smile": 0.15, "frown": 0.0, "look_x": 0.0, "look_z": 0.0}
PRESETS = {  # expression name -> face controls (missing keys = FACE0); {"f": 0, "preset": "shocked"} in a shot spec
    "neutral": ("neutral", {}),
    "happy": ("happy", {"brow_l": 0.35, "brow_r": 0.35, "smile": 0.85, "lid_lo": 0.3, "open": 0.12}),
    "laughing": ("laughing", {"brow_l": 0.5, "brow_r": 0.5, "smile": 1.0, "open": 0.65, "lid_up": 0.62, "lid_lo": 0.6}),
    "whistling": ("whistling", {"brow_l": 0.3, "brow_r": 0.3, "round": 1.0, "open": 0.12, "smile": 0.0, "lid_up": 0.3}),
    "shocked": ("shocked", {"brow_l": 1.0, "brow_r": 1.0, "lid_up": 0.0, "open": 0.85, "round": 0.35, "smile": 0.0}),
    "angry": ("angry", {"brow_l": -0.7, "brow_r": -0.7, "brow_tilt": -0.9, "lid_up": 0.38, "lid_tilt": 0.8,
                        "frown": 0.6, "wide": 0.45, "open": 0.18, "smile": 0.0}),
    "determined": ("determined", {"brow_l": -0.35, "brow_r": -0.35, "brow_tilt": -0.45, "lid_up": 0.32, "lid_tilt": 0.4,
                                  "frown": 0.15, "smile": 0.05}),
    "smug": ("smug", {"brow_l": 0.65, "brow_r": -0.15, "lid_up": 0.45, "smile": 0.6, "look_z": 6}),
    "sad": ("sad", {"brow_l": 0.25, "brow_r": 0.25, "brow_tilt": 0.9, "lid_up": 0.38, "frown": 0.75, "smile": 0.0, "look_x": -6}),
    "worried": ("worried", {"brow_l": 0.5, "brow_r": 0.5, "brow_tilt": 0.7, "frown": 0.4, "open": 0.1, "smile": 0.0}),
    "content": ("content", {"brow_l": 0.2, "brow_r": 0.2, "smile": 0.65, "lid_up": 0.45, "lid_lo": 0.3}),
    "uneasy": ("uneasy", {"brow_tilt": 0.35, "frown": 0.3, "wide": 0.3, "lid_up": 0.3, "smile": 0.0, "look_z": -10}),
}
PRESETS = {k: v[1] for k, v in PRESETS.items()}
EYE_LEGACY = {"open": {}, "blink": {"lid_up": 1.0}, "wide": {"lid_up": 0.0, "brow_l": 0.8, "brow_r": 0.8},
              "happy": {"lid_up": 0.62, "lid_lo": 0.6}, "angry": PRESETS["angry"], "sad": PRESETS["sad"],
              "side": {"look_z": 18}, "squint": {"lid_up": 0.5, "lid_lo": 0.35}}
VISEME = {"A": (0.0, 0.0, 0.0), "B": (0.22, 0.3, 0.0), "C": (0.45, 0.35, 0.0), "D": (0.85, 0.3, 0.0),
          "E": (0.5, 0.0, 0.5), "F": (0.2, 0.0, 0.95), "G": (0.18, 0.2, 0.0), "H": (0.45, 0.15, 0.0), "X": (0.0, 0.0, 0.0)}
MOUTH_LEGACY = {"smile": {"smile": 0.8}, "frown": {"frown": 0.7, "smile": 0.0}, "grin": {"smile": 1.0, "open": 0.35, "wide": 0.5},
                **{k: dict(zip(("open", "wide", "round"), v)) for k, v in VISEME.items()}}

BUILDS = {  # proportions (m): hip joint, shoulder, neck base, head radii, width, belly, arm (upper, fore)
    "normal": dict(hip=0.70, sh=1.10, neck=1.145, head=(0.19, 0.18, 0.225), w=1.0, belly=0.0, arm=(0.25, 0.22), leg_w=1.05),
    "stocky": dict(hip=0.58, sh=0.98, neck=1.025, head=(0.198, 0.19, 0.225), w=1.22, belly=1.0, arm=(0.23, 0.2), leg_w=1.18),
    "slim": dict(hip=0.76, sh=1.16, neck=1.205, head=(0.18, 0.172, 0.22), w=0.88, belly=0.0, arm=(0.27, 0.24), leg_w=0.92),
    # style: bean -- ink-outlined bean-head characters (white sphere head, dot eyes, barrel body, stick limbs)
    "bean": dict(hip=0.66, sh=0.99, neck=1.02, head=(0.205, 0.198, 0.205), w=0.86, belly=0.0, arm=(0.27, 0.25), leg_w=0.82),
    "bean_stocky": dict(hip=0.56, sh=0.91, neck=0.94, head=(0.212, 0.204, 0.205), w=1.12, belly=1.0, arm=(0.25, 0.23), leg_w=0.95),
    "bean_slim": dict(hip=0.72, sh=1.04, neck=1.07, head=(0.198, 0.19, 0.2), w=0.76, belly=0.0, arm=(0.28, 0.26), leg_w=0.76),
}
INK = "#1d1719"
SKINS = ["#f1c7a5", "#e6b08a", "#cf9670", "#ad7650", "#86573a", "#f4d4bb"]
IRIS = ["#4f7896", "#6b4a2e", "#4d7a50", "#3d2a1f", "#6f8490"]
MIRROR = {"clav", "upper_arm", "fore_arm", "hand", "thigh", "shin", "foot", "lid_up", "lid_lo", "brow"}
LONG_SLEEVE = {"uniform", "suit", "coat", "coat_open", "hoodie"}
OPEN_FRONT = {"suit", "coat_open", "vest"}


def rgb(h):
    return C.hexrgb(h)


def smooth01(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------------------------------------ geometry
def usphere(nr=12, ns=24):
    """Unit UV sphere: verts (unit vectors) and faces."""
    v = [(0.0, 0.0, 1.0)]
    for i in range(1, nr):
        th = math.pi * i / nr
        v += [(math.sin(th) * math.cos(2 * math.pi * j / ns), math.sin(th) * math.sin(2 * math.pi * j / ns), math.cos(th))
              for j in range(ns)]
    v.append((0.0, 0.0, -1.0))
    f = [(0, 1 + (j + 1) % ns, 1 + j) for j in range(ns)]
    for i in range(nr - 2):
        a, b = 1 + i * ns, 1 + (i + 1) * ns
        f += [(a + j, a + (j + 1) % ns, b + (j + 1) % ns, b + j) for j in range(ns)]
    last, base = len(v) - 1, 1 + (nr - 2) * ns
    f += [(base + j, base + (j + 1) % ns, last) for j in range(ns)]
    return v, f


def ellipsoid(c, r, nr=12, ns=24, rot=None, warp=None):
    """Ellipsoid at c with radii r; warp(unit)->radius factor (or (fx,fy,fz)) shapes it; rot: Matrix (3x3)."""
    uv, f = usphere(nr, ns)
    out = []
    for u in uv:
        k = warp(u) if warp else 1.0
        k = (k, k, k) if isinstance(k, (int, float)) else k
        p = Vector((u[0] * r[0] * k[0], u[1] * r[1] * k[1], u[2] * r[2] * k[2]))
        out.append(Vector(c) + (rot @ p if rot else p))
    return out, f, uv


def tube(path, radii, segs=16, closed=False, cap=True, ref=Vector((0, -1, 0)), flat=1.0):
    """Rings along a path. radii: float or (r_side, r_ref) per point. Returns verts, faces, ring of each vert,
    ring of each face. flat < 1 squashes the ring along `ref` (straps, belts)."""
    P = [Vector(p) for p in path]
    n = len(P)
    v, vr, f, fr = [], [], [], []
    for i, p in enumerate(P):
        a, b = P[(i - 1) % n] if (closed or i) else P[i], P[(i + 1) % n] if (closed or i < n - 1) else P[i]
        t = (b - a).normalized()
        rf = ref if abs(t.dot(ref)) < 0.95 else Vector((0, 0, 1))
        nn = (rf - t * t.dot(rf)).normalized()
        bb = t.cross(nn)
        rr = radii[i]
        rs, rn = (rr, rr * flat) if isinstance(rr, (int, float)) else rr
        for j in range(segs):
            ang = 2 * math.pi * j / segs
            v.append(p + bb * (rs * math.cos(ang)) + nn * (rn * math.sin(ang)))
            vr.append(i)
    for i in range(n if closed else n - 1):
        a, b = i * segs, ((i + 1) % n) * segs
        for j in range(segs):
            f.append((a + j, a + (j + 1) % segs, b + (j + 1) % segs, b + j))
            fr.append(i)
    if cap and not closed:
        for end, k in ((0, -1), (n - 1, 1)):
            t = (P[min(n - 1, end + 1)] - P[max(0, end - 1)]).normalized()
            rr = radii[end]
            rs = rr if isinstance(rr, (int, float)) else rr[0]
            v.append(P[end] + t * (k * rs * 0.45))
            vr.append(end)
            ci = len(v) - 1
            base = end * segs
            for j in range(segs):
                f.append((base + j, base + (j + 1) % segs, ci) if k < 0 else (base + (j + 1) % segs, base + j, ci))
                fr.append(end)
    return v, f, vr, fr


def shell(c, r_out, r_in, sign=1, m=6, ns=24):
    """Closed half-shell (eyelid): outer + inner hemisphere bridged at the rim; sign -1 = lower half."""
    v, f = [], []
    for rad in (r_out, r_in):
        o = len(v)
        v.append(Vector(c) + Vector((0, 0, sign * rad)))
        for i in range(1, m + 1):
            th = (math.pi / 2) * i / m
            v += [Vector(c) + Vector((math.sin(th) * math.cos(2 * math.pi * j / ns) * rad,
                                       math.sin(th) * math.sin(2 * math.pi * j / ns) * rad, sign * math.cos(th) * rad)) for j in range(ns)]
        f += [(o, o + 1 + (j + 1) % ns, o + 1 + j) for j in range(ns)]
        for i in range(m - 1):
            a, b = o + 1 + i * ns, o + 1 + (i + 1) * ns
            f += [(a + j, a + (j + 1) % ns, b + (j + 1) % ns, b + j) for j in range(ns)]
    half = len(v) // 2
    ro, ri = 1 + (m - 1) * ns, half + 1 + (m - 1) * ns
    f += [(ro + j, ro + (j + 1) % ns, ri + (j + 1) % ns, ri + j) for j in range(ns)]
    return v, f


class Geo:
    """Accumulates skinned geometry (verts, faces, material per face, bone weights per vert, uv per vert)."""

    def __init__(self):
        self.v, self.f, self.fm, self.w, self.uv = [], [], [], [], []

    def add(self, verts, faces, mat, w, uv=None):
        o = len(self.v)
        verts = [Vector(p) for p in verts]
        self.v += verts
        for k, fc in enumerate(faces):
            self.f.append(tuple(i + o for i in fc))
            if callable(mat):
                self.fm.append(mat(sum((verts[i] for i in fc), Vector()) / len(fc)))
            else:
                self.fm.append(mat[k] if isinstance(mat, list) else mat)
        self.w += [w(i) if callable(w) else w for i in range(len(verts))]
        self.uv += uv or [(0.0, 0.0)] * len(verts)

    def build(self, name, mats, arm, subsurf=1):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(p) for p in self.v], [], self.f)
        for m in mats:
            me.materials.append(m)
        me.polygons.foreach_set("material_index", self.fm)
        me.polygons.foreach_set("use_smooth", [True] * len(self.f))
        uvl = me.uv_layers.new(name="UVMap")
        for lp in me.loops:
            uvl.data[lp.index].uv = self.uv[lp.vertex_index]
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        me.update()
        ob = bpy.data.objects.new(name, me)
        C.link(ob, "CHARACTERS")
        ob.parent = arm
        groups = {}
        for i, wd in enumerate(self.w):
            for bone, val in wd.items():
                if val > 1e-4:
                    groups.setdefault((bone, round(val, 3)), []).append(i)
        for (bone, val), idx in groups.items():
            vg = ob.vertex_groups.get(bone) or ob.vertex_groups.new(name=bone)
            vg.add(idx, val, "REPLACE")
        m = ob.modifiers.new("rig", "ARMATURE")                # deform the cage, then smooth: cheaper, same look
        m.object, m.use_deform_preserve_volume = arm, True
        if subsurf:
            s = ob.modifiers.new("subsurf", "SUBSURF")
            s.levels, s.render_levels = subsurf, subsurf + 1
        return ob


def blend(a, b, t):
    """Weights a -> b by t (0..1)."""
    t = smooth01(t)
    out = {}
    for k, v in a.items():
        out[k] = out.get(k, 0) + v * (1 - t)
    for k, v in b.items():
        out[k] = out.get(k, 0) + v * t
    return out


# ------------------------------------------------------------------------------------------------ materials
def _principled(name, col, rough=0.6, **inp):
    m, n, l = C.new_mat(name)
    if n is None:
        return m, None, None, None
    bs = n.new("ShaderNodeBsdfPrincipled")
    bs.inputs["Base Color"].default_value = rgb(col) if isinstance(col, str) else col
    bs.inputs["Roughness"].default_value = rough
    for k, v in inp.items():
        if k in bs.inputs:
            bs.inputs[k].default_value = v
    out = n.get("Material Output") or n.new("ShaderNodeOutputMaterial")
    l.new(bs.outputs[0], out.inputs["Surface"])
    return m, n, l, bs


def _bump(n, l, bs, scale, strength, kind="noise", direction="Z"):
    if kind == "wave":
        t = n.new("ShaderNodeTexWave")
        t.bands_direction = direction
        t.inputs["Distortion"].default_value = 3.0
    else:
        t = n.new("ShaderNodeTexNoise")
    t.inputs["Scale"].default_value = scale
    bp = n.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = strength
    bp.inputs["Distance"].default_value = 0.002
    l.new(t.outputs["Fac"], bp.inputs["Height"])
    l.new(bp.outputs["Normal"], bs.inputs["Normal"])
    return t


def mat_skin(name, col):
    m, n, l, bs = _principled(name, col, 0.48, **{"Subsurface Weight": 0.18, "Subsurface Scale": 0.025,
                                                   "Subsurface Radius": (1.0, 0.42, 0.25), "Specular IOR Level": 0.35})
    if n:
        _bump(n, l, bs, 900, 0.05)
    return m


def mat_cloth(name, col, pattern=None, col2=None):
    m, n, l, bs = _principled(name, col, 0.82, **{"Sheen Weight": 0.45, "Sheen Roughness": 0.35, "Specular IOR Level": 0.25})
    if n is None:
        return m
    _bump(n, l, bs, 420, 0.12)
    if pattern in ("stripes", "pinstripe", "plaid"):
        tc = n.new("ShaderNodeTexCoord")
        c1, c2 = rgb(col), rgb(col2) if col2 else tuple(x * (0.55 if pattern != "pinstripe" else 1.9) for x in rgb(col)[:3]) + (1,)
        mix = n.new("ShaderNodeMix"); mix.data_type = "RGBA"
        mix.inputs[6].default_value, mix.inputs[7].default_value = c1, c2
        def band(direction, scale, width):
            w = n.new("ShaderNodeTexWave"); w.bands_direction = direction
            w.inputs["Scale"].default_value = scale
            l.new(tc.outputs["Generated"], w.inputs["Vector"])
            r = n.new("ShaderNodeMath"); r.operation = "GREATER_THAN"; r.inputs[1].default_value = 1 - width
            l.new(w.outputs["Fac"], r.inputs[0])
            return r
        if pattern == "stripes":
            l.new(band("Z", 9, 0.45).outputs[0], mix.inputs[0])
        elif pattern == "pinstripe":
            l.new(band("X", 16, 0.08).outputs[0], mix.inputs[0])
        else:
            mx = n.new("ShaderNodeMath"); mx.operation = "MAXIMUM"
            l.new(band("X", 7, 0.3).outputs[0], mx.inputs[0]); l.new(band("Z", 7, 0.3).outputs[0], mx.inputs[1])
            l.new(mx.outputs[0], mix.inputs[0])
        l.new(mix.outputs[2], bs.inputs["Base Color"])
    return m


def mat_hair(name, col):
    m, n, l, bs = _principled(name, col, 0.42, **{"Specular IOR Level": 0.45, "Sheen Weight": 0.3})
    if n:
        _bump(n, l, bs, 60, 0.35, "wave", "Z")
    return m


def mat_plain(name, col, rough=0.5, **kw):
    return _principled(name, col, rough, **kw)[0]


def mat_eye(name, iris):
    """Sclera / iris / pupil from the eyeball's UV (front of the ball = UV centre), glossy coat for the catchlight."""
    m, n, l, bs = _principled(name, "#f3efe8", 0.25, **{"Coat Weight": 1.0, "Coat Roughness": 0.03, "Coat IOR": 1.4,
                                                        "Subsurface Weight": 0.05})
    if n is None:
        return m
    uv = n.new("ShaderNodeUVMap")
    sub = n.new("ShaderNodeVectorMath"); sub.operation = "DISTANCE"; sub.inputs[1].default_value = (0.5, 0.5, 0)
    l.new(uv.outputs["UV"], sub.inputs[0])
    ramp = n.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.interpolation = "LINEAR"
    ic = rgb(iris)
    dark = tuple(x * 0.35 for x in ic[:3]) + (1,)
    light = tuple(min(1, x * 1.6) for x in ic[:3]) + (1,)
    stops = [(0.0, (0.01, 0.01, 0.012, 1)), (0.085, (0.01, 0.01, 0.012, 1)), (0.095, light), (0.17, ic), (0.205, dark),
             (0.215, (0.93, 0.9, 0.86, 1)), (0.6, (0.93, 0.9, 0.86, 1)), (1.0, (0.85, 0.75, 0.72, 1))]
    cr.elements[0].position, cr.elements[0].color = stops[0]
    cr.elements[1].position, cr.elements[1].color = stops[-1]
    for p, c in stops[1:-1]:
        e = cr.elements.new(p); e.color = c
    l.new(sub.outputs["Value"], ramp.inputs["Fac"])
    l.new(ramp.outputs["Color"], bs.inputs["Base Color"])
    return m


def mat_outline(name):
    """Inverted-hull ink: the hull's near side (front-facing after the flip) is transparent, the far side (seen past the
    silhouette, backfacing) is ink."""
    m, n, l = C.new_mat(name)
    if n is None:
        return m
    for x in list(n):
        if x.type != "OUTPUT_MATERIAL":
            n.remove(x)
    out = next(x for x in n if x.type == "OUTPUT_MATERIAL")
    geo = n.new("ShaderNodeNewGeometry")
    tr = n.new("ShaderNodeBsdfTransparent")
    em = n.new("ShaderNodeEmission"); em.inputs["Color"].default_value = rgb(INK); em.inputs["Strength"].default_value = 0.6
    mx = n.new("ShaderNodeMixShader")
    l.new(geo.outputs["Backfacing"], mx.inputs[0])
    l.new(tr.outputs[0], mx.inputs[1]); l.new(em.outputs[0], mx.inputs[2])
    l.new(mx.outputs[0], out.inputs["Surface"])
    m.use_backface_culling = True
    return m


def mat_mouth(name):
    """Mouth interior by UV.v: teeth at the top, dark throat, tongue at the bottom."""
    m, n, l, bs = _principled(name, "#3a1418", 0.55)
    if n is None:
        return m
    uv = n.new("ShaderNodeUVMap")
    sep = n.new("ShaderNodeSeparateXYZ")
    l.new(uv.outputs["UV"], sep.inputs[0])
    ramp = n.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.interpolation = "CONSTANT"
    cr.elements[0].position, cr.elements[0].color = 0.0, rgb("#b44c55")
    cr.elements[1].position, cr.elements[1].color = 0.3, rgb("#2e0f13")
    e = cr.elements.new(0.74); e.color = rgb("#f2ede2")
    l.new(sep.outputs["Y"], ramp.inputs["Fac"])
    l.new(ramp.outputs["Color"], bs.inputs["Base Color"])
    return m


# ------------------------------------------------------------------------------------------------ character
class Character:
    def __init__(self, char_dir: Path, uid: str, loc=(0, 0, 0), face="right", camera=None, scale=1.0):
        self.dir, self.id, self.face = Path(char_dir), uid, face
        yml = self.dir / "character.yaml"
        d = cf._yaml().safe_load(yml.read_text(encoding="utf-8")) if yml.exists() else {}
        seed = zlib.crc32((d.get("id") or uid).encode())
        r = random.Random(seed)                               # fixed per character: never drifts between shots
        self.d, self.r = d, r
        o, hr = d.get("outfit", {}) or {}, d.get("hair", {}) or {}
        self.bean = d.get("style", "bean") == "bean"          # house style; style: film = the older sculpted look
        bk = d.get("build", "normal")
        if self.bean:
            bk = "bean" if bk == "normal" else f"bean_{bk}"
        B = dict(BUILDS.get(bk, BUILDS["bean" if self.bean else "normal"]))
        self.B = B
        self.style = o.get("top_style", "shirt")
        self.extras = set(o.get("extras", []) or [])
        acc = o.get("accessory", "none") or "none"
        if acc == "glasses":
            self.extras.add("glasses")
        self.accessory = acc
        self.hat = o.get("hat") or (acc if acc.startswith("hat_") else None)
        fc = d.get("face", {}) or {}
        self.col = {
            "skin": d.get("skin") or ("#f5f2ea" if self.bean else SKINS[seed % len(SKINS)]),
            "iris": d.get("eyes") or IRIS[(seed >> 4) % len(IRIS)],
            "top": o.get("top", "#4f86c6"), "shirt": o.get("shirt", "#f1ece0"), "bottom": o.get("bottom", "#4a4d5c"),
            "accent": o.get("accent", "#e9b44c"), "shoes": o.get("shoes", "#5a3a2a"),
            "hair": hr.get("color", "#4a3226"), "hat": o.get("hat_color") or o.get("accent", "#d8463a"),
        }
        self.hair_style = hr.get("style", "short")
        self.nose = fc.get("nose") or r.choice(["round", "long", "button", "round"])
        self.eye_k = fc.get("eye_scale", 1.0 + r.uniform(-0.05, 0.06))
        hx, hy, hz = B["head"]
        self.head_c = Vector((0, -0.006, B["neck"] + 0.03 + hz))
        self.hh = hz * 2
        self.kh = hz / 0.19                                  # facial features scale with the head
        self.height = self.head_c.z + hz + (0.03 if self.hair_style not in ("bald", "tuft") else 0)
        self.rig_info = {"height_m": self.height, "head_h": self.hh, "head_w": hx * 2}

        self.root = bpy.data.objects.new(f"CHR_{uid}", None)
        self.root.location = loc
        self.root.scale = (scale,) * 3
        C.link(self.root, "CHARACTERS")
        self._materials()
        self._rig()
        body, face = Geo(), Geo()
        self._head(body, face)
        if self.bean:
            self._bean_body(body)
            self.dot_eyes = True                                 # blinks / squints squash the dot (no lid geometry)
        else:
            self._body(body)
            self._outfit(body)
        self.body = body.build(f"{uid}_body", self.mats, self.arm, subsurf=1)
        if self.bean:                                            # ink outline: inflated twin, only its far side shows
            ol = bpy.data.objects.new(f"{uid}_ink", self.body.data)
            C.link(ol, "CHARACTERS")
            ol.parent = self.arm
            # vertex groups live on the shared mesh: the twin already has them
            m = ol.modifiers.new("rig", "ARMATURE"); m.object, m.use_deform_preserve_volume = self.arm, True
            sm = ol.modifiers.new("subsurf", "SUBSURF"); sm.levels = sm.render_levels = 1
            dm = ol.modifiers.new("inflate", "DISPLACE"); dm.direction, dm.mid_level, dm.strength = "NORMAL", 0.0, 0.012 * self.kh
            for sl in ol.material_slots:
                sl.link = "OBJECT"
                sl.material = self.mats[self.mi["outline"]]
            ol.visible_shadow = False
        self.face_ob = face.build(f"{uid}_face", self.mats, self.arm, subsurf=0)
        self._mouth()
        for ob in (self.root, self.arm, self.body, self.face_ob, self.mouth):
            ob["cf_kind"] = "character"
            ob["cf_char"] = uid
        self.loc0 = Vector(loc)

    # ---- materials ------------------------------------------------------------------------------
    def _materials(self):
        u, c, o = self.id, self.col, (self.d.get("outfit", {}) or {})
        pat = o.get("pattern")
        self.mats, self.mi = [], {}

        def add(key, m):
            self.mi[key] = len(self.mats)
            self.mats.append(m)
        add("skin", mat_skin(f"CF3_{u}_skin", c["skin"]) if not self.bean else
            mat_plain(f"CF3_{u}_skin", c["skin"], 0.75, **{"Emission Color": rgb(c["skin"]), "Emission Strength": 0.32}))
        add("top", mat_cloth(f"CF3_{u}_top", c["top"], pat))
        add("shirt", mat_cloth(f"CF3_{u}_shirt", c["shirt"]))
        add("bottom", mat_cloth(f"CF3_{u}_bottom", c["bottom"]))
        add("hair", mat_hair(f"CF3_{u}_hair", c["hair"] if self.hair_style != "bald" else c["skin"]))
        add("brow", mat_hair(f"CF3_{u}_brow", c["hair"] if self.hair_style != "bald" else "#4a3a30"))
        add("eye", mat_eye(f"CF3_{u}_eye", c["iris"]))
        add("lash", mat_plain(f"CF3_{u}_lash", "#1d1416", 0.6))
        add("shoe", mat_plain(f"CF3_{u}_shoe", c["shoes"], 0.38, **{"Coat Weight": 0.3, "Coat Roughness": 0.25}))
        add("sole", mat_plain(f"CF3_{u}_sole", "#2b2624", 0.8))
        add("leather", mat_plain(f"CF3_{u}_leather", "#3a2a22", 0.45))
        add("gold", mat_plain(f"CF3_{u}_gold", "#d9b45a", 0.3, Metallic=1.0))
        add("frame", mat_plain(f"CF3_{u}_frame", "#2a2226", 0.3))
        add("accent", mat_cloth(f"CF3_{u}_accent", c["accent"]))
        add("hat", mat_cloth(f"CF3_{u}_hat", c["hat"]))
        add("apron", mat_cloth(f"CF3_{u}_apron", "#f2eee4", "stripes" if pat == "stripes" else None, "#c9d7e3"))
        add("straw", mat_hair(f"CF3_{u}_straw", "#e0c27a"))
        add("button", mat_plain(f"CF3_{u}_button", "#efe8d8", 0.35))
        add("mouth", mat_mouth(f"CF3_{u}_mouth") if not self.bean else mat_plain(f"CF3_{u}_mouthink", "#2a1215", 0.5))
        add("ink", mat_plain(f"CF3_{u}_ink", INK, 0.55))
        add("outline", mat_outline(f"CF3_{u}_outline"))

    # ---- rig ------------------------------------------------------------------------------------
    def _rig(self):
        B, hc = self.B, self.head_c
        w = B["w"]
        ad = bpy.data.armatures.new(f"RIG_{self.id}")
        self.arm = bpy.data.objects.new(f"RIG_{self.id}", ad)
        self.arm.parent = self.root
        C.link(self.arm, "CHARACTERS")
        bpy.context.view_layer.objects.active = self.arm
        bpy.ops.object.mode_set(mode="EDIT")
        eb = ad.edit_bones
        J = {}

        def bone(name, head, tail, parent=None, up=False):
            b = eb.new(name)
            b.head, b.tail = Vector(head), Vector(tail)
            b.align_roll(Vector((0, 0, 1)) if up else Vector((0, -1, 0)))
            if parent:
                b.parent = eb[parent]
            J[name] = (Vector(head), Vector(tail))
            return b
        hip, sh, nk = B["hip"], B["sh"], B["neck"]
        bone("root", (0, 0, 0), (0, 0, 0.15))
        bone("hips", (0, 0, hip), (0, 0, hip + 0.12), "root")
        bone("spine", (0, 0, hip + 0.12), (0, 0, sh - 0.14), "hips")
        bone("chest", (0, 0, sh - 0.14), (0, 0, nk - 0.03), "spine")
        bone("neck", (0, 0, nk - 0.03), (0, 0, nk + 0.06), "chest")
        bone("head", (0, 0, nk + 0.06), (0, 0, hc.z + B["head"][2]), "neck")
        ua, fa = B["arm"]
        for s, side in ((1, "L"), (-1, "R")):
            S = Vector((s * (0.172 * w + 0.012), 0.0, sh - 0.03))
            E = S + Vector((s * 0.035, 0.012, -ua))
            Wr = E + Vector((s * 0.035, -0.01, -fa))
            bone(f"clav.{side}", (s * 0.03, 0, sh - 0.02), tuple(S), "chest")
            bone(f"upper_arm.{side}", tuple(S), tuple(E), f"clav.{side}")
            bone(f"fore_arm.{side}", tuple(E), tuple(Wr), f"upper_arm.{side}")
            bone(f"hand.{side}", tuple(Wr), tuple(Wr + (Wr - E).normalized() * 0.13), f"fore_arm.{side}")
            Hj = Vector((s * 0.088 * B["leg_w"], 0, hip - 0.03))
            K = Vector((s * 0.092 * B["leg_w"], -0.008, hip * 0.5))
            A = Vector((s * 0.094 * B["leg_w"], 0.01, 0.085))
            bone(f"thigh.{side}", tuple(Hj), tuple(K), "hips")
            bone(f"shin.{side}", tuple(K), tuple(A), f"thigh.{side}")
            bone(f"foot.{side}", tuple(A), tuple(A + Vector((0, -0.13, -0.05))), f"shin.{side}", up=True)
        bpy.ops.object.mode_set(mode="OBJECT")
        self.J = J
        self.leg = ((J["thigh.L"][1] - J["thigh.L"][0]).length, (J["shin.L"][1] - J["shin.L"][0]).length)

    def _face_bones(self, eyes, brows):
        ad = self.arm.data
        bpy.context.view_layer.objects.active = self.arm
        bpy.ops.object.mode_set(mode="EDIT")
        eb = ad.edit_bones
        for name, c in [(f"{k}.{s}", eyes[s]) for s in ("L", "R") for k in ("eye", "lid_up", "lid_lo")] + \
                       [(f"brow.{s}", brows[s]) for s in ("L", "R")]:
            b = eb.new(name)
            b.head, b.tail = c, c + Vector((0, -0.04, 0))
            b.align_roll(Vector((0, 0, 1)))
            b.parent = eb["head"]
        bpy.ops.object.mode_set(mode="OBJECT")

    # ---- head -----------------------------------------------------------------------------------
    def _head_warp(self, u):
        if self.bean:
            return (1.0, 1.0, 1.0)
        x, y, z = u
        cheek = 0.05 * math.exp(-((z + 0.3) / 0.32) ** 2) * (1 if y < 0.3 else 0.5)
        jaw = -0.09 * max(0.0, -z - 0.45)
        crown = 0.03 * max(0.0, z)
        return (1 + cheek + jaw, 1 + cheek * 0.6 - 0.04 * max(0.0, -z - 0.6), 1 + crown)

    def _head(self, g, face):
        B, hc, mi = self.B, self.head_c, self.mi
        hx, hy, hz = B["head"]
        Hw = {"head": 1.0}
        hv, hf, _ = ellipsoid(hc, (hx, hy, hz), 20, 36, warp=self._head_warp)
        g.add(hv, hf, mi["skin"], Hw)
        self.bvh_head = BVHTree.FromPolygons([tuple(p) for p in hv], hf)

        def surf(x, z):
            hit = self.bvh_head.ray_cast(Vector((x, -2.0, z)), Vector((0, 1, 0)))
            return hit[0].y if hit[0] else hc.y - hy
        self.surf = surf
        # neck
        nk = B["neck"]
        nv, nf, nr, _ = tube([(0, 0.012, nk - 0.08), (0, 0.010, nk + 0.02), (0, 0.004, hc.z - hz * 0.6)],
                             [(0.052, 0.05), (0.048, 0.046), (0.05, 0.05)], 14)
        g.add(nv, nf, mi["skin"], lambda i: blend({"neck": 1}, {"head": 1}, nr[i] / 2) if i < len(nr) else {"neck": 1})
        k = self.kh
        if self.bean:
            self._bean_face(g)
            return self._head_extras(g, face)
        # eyes: big glossy balls set into the head, lids (shells) + lash line, brows on the surface
        re = 0.036 * k * self.eye_k
        ex, ez = 0.063 * k, hc.z - 0.012 * k
        eyes, brows = {}, {}
        for s, side in ((1, "L"), (-1, "R")):
            c = Vector((s * ex, surf(s * ex, ez) + re * 0.52, ez))
            eyes[side] = c
            ev, ef, eu = ellipsoid(c, (re, re, re), 14, 24)
            g.add(ev, ef, mi["eye"], {f"eye.{side}": 1.0}, uv=[(0.5 + p[0] * 0.5, 0.5 + p[2] * 0.5) if p[1] < 0 else (0.5, 0.98)
                                                               for p in eu])
            for part, sign in (("lid_up", 1), ("lid_lo", -1)):
                lv, lf = shell(c, re * 1.1, re * 1.02, sign)
                g.add(lv, lf, mi["skin"], {f"{part}.{side}": 1.0})
            # lash line along the front rim of the upper lid
            arc = [c + Vector((math.sin(a) * re * 1.12, -math.cos(a) * re * 1.12, 0.002))
                   for a in [math.radians(t) for t in range(-80, 81, 16)]]
            av, af, ar, _ = tube(arc, [0.0035 + 0.0035 * math.sin(math.pi * k / (len(arc) - 1)) for k in range(len(arc))], 8)
            face.add(av, af, mi["lash"], {f"lid_up.{side}": 1.0})
            # brow: thick at the inner end, tapering out, sits on the forehead
            bz = ez + re + 0.03 * k
            pts = []
            for j in range(7):
                t = j / 6
                x = s * (ex - 0.028 * k + 0.06 * k * t)
                z = bz + 0.008 * k * math.sin(math.pi * t) - 0.006 * k * t
                pts.append(Vector((x, surf(x, z) - 0.005, z)))
            bv, bf, br, _ = tube(pts, [(0.009 * self.kh - 0.0045 * self.kh * j / 6, 0.0055 * self.kh) for j in range(7)], 10, ref=Vector((0, -1, 0)))
            g.add(bv, bf, mi["brow"], {f"brow.{side}": 1.0})
            brows[side] = pts[3].copy()
        self._face_bones(eyes, brows)
        self.eyes, self.re = eyes, re
        # nose, ears
        nz = hc.z - 0.05 * k
        nr_ = tuple(x * k for x in {"round": (0.027, 0.026, 0.024), "long": (0.024, 0.032, 0.033), "button": (0.019, 0.018, 0.017)}[self.nose])
        g.add(*ellipsoid((0, surf(0, nz) - nr_[1] * 0.35, nz - (0.006 if self.nose == "long" else 0)), nr_, 10, 18)[:2],
              mi["skin"], Hw)
        for s in (1, -1):
            ev, ef, _ = ellipsoid((s * hx * 0.97, hc.y + 0.018, hc.z - 0.02 * k), (0.017 * k, 0.03 * k, 0.045 * k), 10, 16)
            g.add(ev, ef, mi["skin"], Hw)
        self._head_extras(g)

    def _head_extras(self, g, face=None):
        B, hc, mi, k, surf = self.B, self.head_c, self.mi, self.kh, self.surf
        hx, hy, hz = B["head"]
        eyes, re = self.eyes, self.re
        Hw = {"head": 1.0}
        nz = hc.z - 0.05 * k
        # moustache
        if "moustache" in self.extras:
            mz = nz - 0.034 * k
            for s in (1, -1):
                pts = [Vector((s * x, surf(s * x, mz - 0.25 * x) - 0.012, mz - 0.25 * x)) for x in (0.004 * k, 0.02 * k, 0.038 * k, 0.052 * k)]
                pts[-1].z -= 0.012 * k
                mv, mf, _, _ = tube(pts, [0.012 * k, 0.014 * k, 0.011 * k, 0.005 * k], 12)
                g.add(mv, mf, mi["hair"] if self.hair_style != "bald" else mi["brow"], Hw)
        self._hair(g)
        self._hat(g)
        if "glasses" in self.extras:
            if self.bean:
                re, g = 0.03 * k, face                         # round frames, drawn thin (no ink hull)
            for s, side in ((1, "L"), (-1, "R")):
                c = eyes[side] + Vector((0, -re * (0.9 if self.bean else 1.25), 0.004))
                ring = [c + Vector((math.cos(a) * re * 1.45, 0, math.sin(a) * re * 1.3)) for a in
                        [2 * math.pi * k / 20 for k in range(20)]]
                gv, gf, _, _ = tube(ring, [0.004] * 20, 8, closed=True)
                g.add(gv, gf, mi["frame"], Hw)
                tp = [c + Vector((s * re * 1.45, 0, 0.0)), Vector((s * hx * 0.98, hc.y - 0.02, c.z + 0.004)),
                      Vector((s * hx * 1.0, hc.y + 0.05, c.z - 0.01))]
                tv, tf, _, _ = tube(tp, [0.0035] * 3, 6)
                g.add(tv, tf, mi["frame"], Hw)
            br = [eyes["L"] + Vector((-re * 1.45, -re * 1.25, 0.008)), Vector((0, surf(0, eyes["L"].z) - 0.01, eyes["L"].z + 0.012)),
                  eyes["R"] + Vector((re * 1.45, -re * 1.25, 0.008))]
            bv, bf, _, _ = tube(br, [0.0035] * 3, 6)
            g.add(bv, bf, mi["frame"], Hw)

    def _bean_face(self, g):
        """Dot eyes (black, egg-shaped; blinks squash them, see bake) and short ink brows."""
        hc, mi, k, surf = self.head_c, self.mi, self.kh, self.surf
        re = 0.021 * k * self.eye_k
        ex, ez = 0.058 * k, hc.z + 0.008 * k
        eyes, brows = {}, {}
        for s, side in ((1, "L"), (-1, "R")):
            c = Vector((s * ex, surf(s * ex, ez) + re * 0.3, ez))
            eyes[side] = c
            g.add(*ellipsoid(c, (re * 0.82, re * 0.62, re * 1.22), 10, 16)[:2], mi["ink"], {f"eye.{side}": 1.0})
            bz = ez + re * 1.3 + 0.03 * k
            pts = []
            for j in range(5):
                t = j / 4
                x = s * (ex - 0.022 * k + 0.044 * k * t)
                z = bz + 0.006 * k * math.sin(math.pi * t)
                pts.append(Vector((x, surf(x, z) - 0.002, z)))
            bv, bf, _, _ = tube(pts, [0.0055 * k] * 5, 8)
            g.add(bv, bf, mi["ink"], {f"brow.{side}": 1.0})
            brows[side] = pts[2].copy()
        self._face_bones(eyes, brows)
        self.eyes, self.re = eyes, re

    def _bean_body(self, g):
        """Barrel torso in the outfit colour, ink stick limbs, round white hands, ink boots, simple outfit extras."""
        B, J, mi = self.B, self.J, self.mi
        w, b, hip, sh, nk = B["w"], B["belly"], B["hip"], B["sh"], B["neck"]
        o = self.d.get("outfit", {}) or {}
        self.belt_z = bz = hip + 0.035
        rings = [(hip - 0.07, 0.115, 0.1), (hip - 0.02, 0.15, 0.125), (hip + 0.1, 0.162 + 0.04 * b, 0.135 + 0.05 * b),
                 (sh - 0.1, 0.165 + 0.02 * b, 0.135 + 0.03 * b), (sh - 0.02, 0.15, 0.122), (sh + 0.02, 0.11, 0.095),
                 (nk + 0.01, 0.05, 0.048)]
        weights = [{"hips": 1}, {"hips": 1}, {"hips": 0.5, "spine": 0.5}, {"spine": 0.4, "chest": 0.6}, {"chest": 1},
                   {"chest": 1}, {"chest": 0.5, "neck": 0.5}]
        tv, tf, tr, _ = tube([(0, 0.005, z) for z, _, _ in rings], [(rx * w, ry * w) for _, rx, ry in rings], 28)
        st = self.style
        def tm(c):
            if c.z < bz and st != "dress":
                return mi["bottom"]
            if st in OPEN_FRONT and c.y < 0 and c.z > bz + 0.05 and abs(c.x) < 0.06 * (c.z - bz) / (sh - bz):
                return mi["shirt"]
            return mi["top"]
        g.add(tv, tf, tm, lambda i: weights[tr[i]])
        self.bvh_torso = BVHTree.FromPolygons([tuple(p) for p in tv], tf)
        lw = 0.0155
        for side in ("L", "R"):
            ua, fa, hd = J[f"upper_arm.{side}"], J[f"fore_arm.{side}"], J[f"hand.{side}"]
            pts = [ua[0].lerp(ua[1], t) for t in (0.15, 0.6)] + [ua[1]] + [fa[0].lerp(fa[1], t) for t in (0.4, 1.0)]
            av, af, ar, _ = tube(pts, [lw] * len(pts), 8)
            wts = [{f"upper_arm.{side}": 1}, {f"upper_arm.{side}": 1}, blend({f"upper_arm.{side}": 1}, {f"fore_arm.{side}": 1}, 0.5),
                   {f"fore_arm.{side}": 1}, {f"fore_arm.{side}": 1}]
            g.add(av, af, mi["ink"], lambda i, wts=wts, ar=ar: wts[ar[i]])
            hc_ = hd[0] + (hd[1] - hd[0]) * 0.35
            g.add(*ellipsoid(hc_, (0.034, 0.03, 0.04), 8, 14)[:2], mi["skin"], {f"hand.{side}": 1.0})
            th, sn, ft = J[f"thigh.{side}"], J[f"shin.{side}"], J[f"foot.{side}"]
            pts = [th[0].lerp(th[1], t) for t in (0.0, 0.6)] + [th[1]] + [sn[0].lerp(sn[1], t) for t in (0.4, 1.0)]
            lv, lf, lr, _ = tube(pts, [lw * 1.15] * len(pts), 8)
            wts = [{"hips": 0.3, f"thigh.{side}": 0.7}, {f"thigh.{side}": 1}, blend({f"thigh.{side}": 1}, {f"shin.{side}": 1}, 0.5),
                   {f"shin.{side}": 1}, {f"shin.{side}": 0.4, f"foot.{side}": 0.6}]
            g.add(lv, lf, mi["ink"], lambda i, wts=wts, lr=lr: wts[lr[i]])
            a = ft[0]
            g.add(*ellipsoid(a + Vector((0, -0.04, -0.045)), (0.042, 0.075, 0.034), 8, 14)[:2], mi["shoe"], {f"foot.{side}": 1.0})
        def on(x, z, off=0.004):
            hit = self.bvh_torso.ray_cast(Vector((x, -2.0, z)), Vector((0, 1, 0)))
            return Vector((x, hit[0].y - off if hit[0] else -0.15, z))
        ex = self.extras
        acc = self.accessory
        cw = {"chest": 1.0}
        if "belt" in ex or st in ("uniform", "suit"):
            ring = [(math.cos(a) * 0.152 * w * 1.04, 0.005 + math.sin(a) * 0.127 * w * 1.04, bz) for a in [2 * math.pi * k / 28 for k in range(28)]]
            bv, bf, _, _ = tube(ring, [(0.012, 0.022)] * 28, 6, closed=True, ref=Vector((0, 0, 1)))
            g.add(bv, bf, mi["leather"], {"hips": 1.0})
        if "suspenders" in ex or st == "overalls":
            for s in (1, -1):
                pts = [on(s * 0.06 * w, z, 0.003) for z in (bz, bz + 0.12, sh - 0.12, sh - 0.03)]
                sv, sf, _, _ = tube(pts, [(0.016, 0.003)] * 4, 6, ref=Vector((0, -1, 0)))
                g.add(sv, sf, mi["accent"], cw)
        if st in ("suit", "uniform", "coat", "vest") or "buttons" in ex:
            for z in (bz + 0.07, bz + 0.15, bz + 0.23):
                g.add(*ellipsoid(on(0.0 if st not in OPEN_FRONT else 0.07, z), (0.011, 0.005, 0.011), 6, 10)[:2], mi["button"], cw)
        nz_ = sh + 0.0
        if acc == "bowtie":
            p = on(0, nz_ - 0.005, 0.006)
            for s in (1, -1):
                g.add(*ellipsoid(p + Vector((s * 0.03, 0, 0)), (0.03, 0.012, 0.02), 8, 12)[:2], mi["accent"], cw)
            g.add(*ellipsoid(p, (0.01, 0.013, 0.012), 6, 10)[:2], mi["accent"], cw)
        elif acc in ("tie", "neckerchief", "scarf"):
            pts = [on(0, z, 0.005) for z in (nz_ - 0.005, nz_ - 0.07, nz_ - 0.16, nz_ - 0.2)]
            tv_, tf_, _, _ = tube(pts, [(0.016, 0.004), (0.022, 0.004), (0.03, 0.004), (0.004, 0.004)], 6)
            g.add(tv_, tf_, mi["accent"], cw)
        if "badge" in ex:
            g.add(*ellipsoid(on(0.07 * w, sh - 0.1), (0.018, 0.005, 0.02), 6, 10)[:2], mi["gold"], cw)

    def _hair(self, g):
        hs, hc, mi, r = self.hair_style, self.head_c, self.mi, self.r
        hx, hy, hz = self.B["head"]
        Hw = {"head": 1.0}
        if hs == "bald":
            return
        hat = bool(self.hat)

        def cap(thr_front, thr_back, grow=1.06):
            def warp(u):
                x, y, z = u
                thr = thr_back + (thr_front - thr_back) * max(0.0, -y) ** 1.4
                k = smooth01((z - thr) / 0.12)
                base = self._head_warp(u)
                return tuple(b * (0.9 + (grow - 0.9) * k) for b in base)
            return ellipsoid(hc, (hx, hy, hz), 18, 32, warp=warp)[:2]
        clumps = []
        if hs in ("short", "long", "bun", "curly"):
            g.add(*cap(0.42, -0.5), mi["hair"], Hw)
            if not hat:                                       # chunky stylized clumps: fringe sweep + crown volume
                for k in range(5):
                    t = -0.6 + 1.2 * k / 4
                    clumps.append(((t * hx * 0.75, hc.y - hy * 0.72, hc.z + hz * 0.55 - 0.02 * abs(t)),
                                   (0.05 * self.kh, 0.035 * self.kh, 0.03 * self.kh), (0.3 * t, 0, -0.5 * t)))
                for k in range(6):
                    a = 2 * math.pi * k / 6 + r.uniform(-0.2, 0.2)
                    clumps.append(((math.cos(a) * hx * 0.5, math.sin(a) * hy * 0.5 + 0.01, hc.z + hz * 0.86),
                                   (0.07 * self.kh, 0.06 * self.kh, 0.04 * self.kh), (r.uniform(-0.3, 0.3), r.uniform(-0.3, 0.3), a)))
            else:
                for s in (1, -1):                              # hair showing under the hat at the temples and back
                    clumps.append(((s * hx * 0.88, hc.y + 0.02, hc.z + 0.03), (0.03, 0.06, 0.05), (0, 0, 0)))
        if hs == "long":
            g.add(*ellipsoid((0, hc.y + hy * 0.55, hc.z - hz * 0.45), (hx * 0.95, hy * 0.55, hz * 0.95), 12, 20)[:2], mi["hair"],
                  lambda i: {"head": 0.7, "neck": 0.3})
        if hs == "bun":
            g.add(*ellipsoid((0, hc.y + hy * 0.75, hc.z + hz * 0.6), (0.06, 0.055, 0.055), 10, 18)[:2], mi["hair"], Hw)
        if hs == "curly":
            for k in range(22):
                a, e = r.uniform(0, 2 * math.pi), r.uniform(0.15, 1.0)
                u = Vector((math.cos(a) * math.sqrt(1 - e * e), math.sin(a) * math.sqrt(1 - e * e), e))
                if u.y < -0.5 and u.z < 0.5:
                    continue
                clumps.append((tuple(hc + Vector((u.x * hx, u.y * hy, u.z * hz)) * 1.02), (0.035,) * 3, (0, 0, 0)))
        if hs == "tuft":                                      # bald crown, fluffy side tufts, one curl on top
            for s in (1, -1):
                for k in range(3):
                    clumps.append(((s * hx * (0.9 - 0.08 * k), hc.y + 0.03 + 0.04 * k, hc.z + 0.02 + 0.035 * k),
                                   (0.035 * self.kh, 0.045 * self.kh, 0.04 * self.kh), (0, s * 0.4, 0)))
            curl = [hc + Vector((0.01 * math.cos(a * 1.2), -0.02 + 0.01 * math.sin(a * 1.2), hz * 1.0 + 0.012 * a))
                    for a in [k * 0.6 for k in range(8)]]
            cv, cf_, _, _ = tube(curl, [0.012 - 0.0012 * k for k in range(8)], 10)
            g.add(cv, cf_, mi["hair"], Hw)
        for c, rr, rot in clumps:
            g.add(*ellipsoid(c, rr, 8, 14, rot=Matrix.Rotation(rot[0], 3, "X") @ Matrix.Rotation(rot[1], 3, "Y")
                              @ Matrix.Rotation(rot[2], 3, "Z"))[:2], mi["hair"], Hw)

    def _hat(self, g):
        h, hc, mi = self.hat, self.head_c, self.mi
        h = {"hat_top": "hat_round", "hat_hard": "hat_round", "hat_cowboy": "hat_straw"}.get(h, h)   # nearest built shape
        if not h:
            return
        hx, hy, hz = self.B["head"]
        Hw = {"head": 1.0}
        top = hc.z + hz
        if h == "hat_cap":
            g.add(*ellipsoid((0, hc.y + 0.004, hc.z + hz * 0.36), (hx * 1.06, hy * 1.08, hz * 0.72), 14, 28)[:2], mi["hat"], Hw)
            brim = []
            for k in range(11):
                a = math.radians(-70 + 14 * k)
                brim.append(Vector((math.sin(a) * hx * 0.82, hc.y - hy * 0.95 - math.cos(a) * 0.09, hc.z + hz * 0.36 - 0.012 * abs(math.sin(a)))))
            bv, bf, _, _ = tube(brim, [(0.045, 0.008)] * 11, 10, ref=Vector((0, 0, 1)))
            g.add(bv, bf, mi["hat"], Hw)
            g.add(*ellipsoid((0, hc.y, top + 0.01), (0.014, 0.014, 0.01), 6, 10)[:2], mi["hat"], Hw)
        elif h in ("hat_round", "hat_straw", "hat_newsboy"):
            brim_r = {"hat_round": 1.45, "hat_straw": 2.1, "hat_newsboy": 0}[h]
            m = mi["straw"] if h == "hat_straw" else mi["hat"]
            if h == "hat_newsboy":
                g.add(*ellipsoid((0, hc.y - 0.015, hc.z + hz * 0.5), (hx * 1.18, hy * 1.25, hz * 0.6), 12, 24)[:2], m, Hw)
                brim = [Vector((math.sin(math.radians(a)) * hx * 0.7, hc.y - hy * 1.1, hc.z + hz * 0.38)) for a in range(-60, 61, 20)]
                bv, bf, _, _ = tube(brim, [(0.035, 0.007)] * len(brim), 8, ref=Vector((0, 0, 1)))
                g.add(bv, bf, m, Hw)
                return
            g.add(*ellipsoid((0, hc.y, top - 0.01), (hx * 0.98, hy * 1.0, 0.1 if h == "hat_round" else 0.075), 12, 24)[:2], m, Hw)
            mid, half = hx * (0.6 + brim_r) / 2, hx * (brim_r - 0.6) / 2
            ring = [Vector((math.cos(a) * mid, hc.y + math.sin(a) * mid * hy / hx, top - 0.055))
                    for a in [2 * math.pi * k / 28 for k in range(28)]]
            rv, rf, _, _ = tube(ring, [(half, 0.007)] * 28, 10, closed=True, ref=Vector((0, 0, 1)))
            g.add(rv, rf, m, Hw)
            band = [Vector((math.cos(a) * hx * 1.0, hc.y + math.sin(a) * hy * 1.02, top - 0.035)) for a in
                    [2 * math.pi * k / 28 for k in range(28)]]
            bv, bf, _, _ = tube(band, [(0.006, 0.018)] * 28, 8, closed=True, ref=Vector((0, 0, 1)))
            g.add(bv, bf, mi["accent"], Hw)

    # ---- body -----------------------------------------------------------------------------------
    def _body(self, g):
        B, J, mi = self.B, self.J, self.mi
        w, b, hip, sh, nk = B["w"], B["belly"], B["hip"], B["sh"], B["neck"]
        st = self.style
        self.belt_z = hip + 0.075
        rings = [(hip - 0.1, 0.12, 0.1), (hip - 0.03, 0.152, 0.118), (hip + 0.05, 0.158, 0.12),
                 (hip + 0.16, 0.148 + 0.04 * b, 0.113 + 0.07 * b), (hip + 0.27, 0.156 + 0.035 * b, 0.12 + 0.06 * b),
                 (sh - 0.11, 0.172, 0.12 + 0.02 * b), (sh - 0.04, 0.182, 0.112), (sh + 0.006, 0.15, 0.094), (nk - 0.004, 0.064, 0.058)]
        pts = [(0, 0.006, z) for z, _, _ in rings]
        rad = [(rx * w, ry * w) for _, rx, ry in rings]
        weights = [{"hips": 1}, {"hips": 1}, {"hips": 1}, {"hips": 0.5, "spine": 0.5}, {"spine": 1}, {"spine": 0.4, "chest": 0.6},
                   {"chest": 1}, {"chest": 1}, {"chest": 0.5, "neck": 0.5}]
        tv, tf, tr, _ = tube(pts, rad, 24, ref=Vector((0, -1, 0)))
        bz, sh_open = self.belt_z, st in OPEN_FRONT

        def torso_mat(c):
            if st == "dress":
                return mi["top"]
            if c.z < bz and st not in ("coat",):
                return mi["bottom"]
            if st == "overalls":
                return mi["bottom"] if (c.y < 0 and abs(c.x) < 0.1 and c.z < sh - 0.12) else mi["shirt"]
            if sh_open and c.y < 0 and c.z > hip + 0.1 and abs(c.x) < 0.075 * (c.z - (hip + 0.1)) / (sh - hip - 0.1):
                return mi["shirt"]
            return mi["top"] if st != "apron" else mi["top"]
        g.add(tv, tf, torso_mat, lambda i: weights[tr[i]])
        self.bvh_torso = BVHTree.FromPolygons([tuple(p) for p in tv], tf)
        # arms: shoulder ball inside the torso -> elbow -> wrist, sleeves by style
        ua, fa = B["arm"]
        sleeve = {"short": 0.55, "rolled": 1.0, "long": 1.93}["long" if st in LONG_SLEEVE else "rolled" if st in ("shirt", "vest", "apron") else "short"]
        for s, side in ((1, "L"), (-1, "R")):
            S, E = J[f"upper_arm.{side}"]
            Wr = J[f"fore_arm.{side}"][1]
            d1, d2 = (E - S).normalized(), (Wr - E).normalized()
            path = [S + Vector((-s * 0.035, 0, -0.025)), S + d1 * 0.03, S + d1 * ua * 0.5, E, E + d2 * fa * 0.5, Wr]
            rr = [0.05 * w, 0.052 * w, 0.048 * w, 0.041, 0.04, 0.032]
            pos = [-0.15, 0, 0.5, 1.0, 1.5, 1.95]                         # arm position in upper-arm lengths
            ws = [{f"clav.{side}": 0.5, f"upper_arm.{side}": 0.5}, {f"upper_arm.{side}": 1}, {f"upper_arm.{side}": 1},
                  {f"upper_arm.{side}": 0.5, f"fore_arm.{side}": 0.5}, {f"fore_arm.{side}": 1},
                  {f"fore_arm.{side}": 0.7, f"hand.{side}": 0.3}]
            k = next(i for i, p in enumerate(pos) if p > sleeve) if sleeve < pos[-1] else len(pos)
            if k < len(pos):                                               # sleeve hem: a lip, then skin
                t = (sleeve - pos[k - 1]) / (pos[k] - pos[k - 1])
                hp = path[k - 1].lerp(path[k], t)
                hr_ = rr[k - 1] + (rr[k] - rr[k - 1]) * t
                hw = blend(ws[k - 1], ws[k], t)
                path = path[:k] + [hp, hp + (path[k] - hp).normalized() * 0.004] + path[k:]
                rr = [x * 1.05 for x in rr[:k]] + [hr_ * 1.1, hr_ * 0.96] + rr[k:]
                ws = ws[:k] + [hw, hw] + ws[k:]
                fm_ring = [mi["top" if st not in ("vest", "overalls") else "shirt"]] * (k + 1) + [mi["skin"]] * (len(path) - k - 1)
            else:
                rr = [x * 1.05 for x in rr]
                fm_ring = [mi["top"]] * len(path)
            av, af, ar, afr = tube(path, rr, 14)
            g.add(av, af, [fm_ring[i] for i in afr], lambda i: ws[ar[i]])
            if st in ("suit",) or (st in LONG_SLEEVE and st != "hoodie"):   # shirt cuff peeking out
                cv, cf_, _, _ = tube([Wr - d2 * 0.03, Wr - d2 * 0.005], [0.034, 0.034], 12)
                g.add(cv, cf_, mi["shirt"], {f"fore_arm.{side}": 0.6, f"hand.{side}": 0.4})
            # hand: palm + four fingers (slightly curled toward the body) + thumb
            hb = {f"hand.{side}": 1.0}
            pc = Wr + d2 * 0.06
            g.add(*ellipsoid(pc, (0.026, 0.05, 0.06), 8, 14)[:2], mi["skin"], hb)
            for kf, fy in enumerate((-0.034, -0.0115, 0.0115, 0.033)):
                ln = 0.05 - 0.006 * abs(kf - 1.5)
                p0 = pc + d2 * 0.045 + Vector((0, fy * 0.92, 0))
                p1 = p0 + d2 * ln * 0.5 + Vector((-s * 0.008, fy * 0.05, 0))
                p2 = p1 + (d2 + Vector((-s * 1.1, 0, 0))).normalized() * ln * 0.5
                fv, ff, _, _ = tube([p0, p1, p2], [0.013, 0.0122, 0.011], 8)
                g.add(fv, ff, mi["skin"], hb)
            t0 = pc + Vector((0, -0.036, 0.014))
            tv_, tf_, _, _ = tube([t0, t0 + Vector((-s * 0.014, -0.027, -0.024)), t0 + Vector((-s * 0.026, -0.036, -0.05))],
                                  [0.0145, 0.0135, 0.0115], 8)
            g.add(tv_, tf_, mi["skin"], hb)
        # legs: pants tube hip -> knee -> ankle, cuff lip at the hem; shoes on the foot bone
        lw = B["leg_w"]
        for s, side in ((1, "L"), (-1, "R")):
            Hj, K = J[f"thigh.{side}"]
            A = J[f"shin.{side}"][1]
            path = [Hj + Vector((0, 0, 0.07)), Hj, Hj.lerp(K, 0.5), K, K.lerp(A, 0.5), A + Vector((0, 0, 0.02)), A + Vector((0, 0, -0.01))]
            rr = [0.09 * lw, 0.088 * lw, 0.078 * lw, 0.062 * lw, 0.064 * lw, 0.052 * lw, 0.05]
            ws = [{"hips": 1}, {"hips": 0.3, f"thigh.{side}": 0.7}, {f"thigh.{side}": 1}, {f"thigh.{side}": 0.5, f"shin.{side}": 0.5},
                  {f"shin.{side}": 1}, {f"shin.{side}": 1}, {f"shin.{side}": 1}]
            leg_m = mi["skin"] if st == "dress" else mi["bottom"]
            lv, lf, lr_, _ = tube(path, rr, 16)
            g.add(lv, lf, leg_m, lambda i: ws[lr_[i]])
            fb = {f"foot.{side}": 1.0}
            sc = A + Vector((0, -0.045, -0.035))
            sv, sf, _ = ellipsoid(sc, (0.06 * lw, 0.12, 0.058), 10, 18, warp=lambda u: (1, 1, 0.55 if u[2] < -0.2 else 1))
            g.add(sv, sf, mi["shoe"], fb)
            g.add(*ellipsoid(sc + Vector((0, 0, -0.035)), (0.064 * lw, 0.126, 0.018), 6, 18)[:2], mi["sole"], fb)

    def _on_torso(self, x, z, back=False, off=0.006):
        y0 = 2.0 if back else -2.0
        hit = self.bvh_torso.ray_cast(Vector((x, y0, z)), Vector((0, -1 if back else 1, 0)))
        p = hit[0] if hit[0] else Vector((x, 0, z))
        return p + Vector((0, off if back else -off, 0))

    def _outfit(self, g):
        B, mi, st, ex = self.B, self.mi, self.style, self.extras
        hip, sh, nk = B["hip"], B["sh"], B["neck"]
        wt = lambda z: {"hips": 1} if z < hip + 0.12 else {"spine": 1} if z < sh - 0.14 else {"chest": 1}
        # collar around the neck base
        ring = []
        for k in range(24):
            a = 2 * math.pi * k / 24
            front = max(0.0, -math.sin(a))
            ring.append(Vector((math.cos(a) * 0.07 * B["w"], 0.006 + math.sin(a) * 0.062, nk - 0.012 - 0.02 * front ** 3)))
        collar_m = mi["shirt"] if st in OPEN_FRONT | {"overalls", "apron", "dress"} else mi["top"]
        if st != "hoodie":
            cv, cf_, _, _ = tube(ring, [(0.006, 0.016)] * 24, 8, closed=True, ref=Vector((0, 0, 1)))
            g.add(cv, cf_, collar_m, {"chest": 0.7, "neck": 0.3})
        else:
            hood = [Vector((math.cos(a) * 0.1, 0.03 + math.sin(a) * 0.08, nk - 0.01)) for a in [2 * math.pi * k / 24 for k in range(24)]]
            hv, hf, _, _ = tube(hood, [0.03] * 24, 10, closed=True, ref=Vector((0, 0, 1)))
            g.add(hv, hf, mi["top"], {"chest": 0.6, "neck": 0.4})
        # lapels for open jackets
        if st in ("suit", "coat_open"):
            for s in (1, -1):
                pts = [self._on_torso(s * (0.075 * (z - hip - 0.1) / (sh - hip - 0.1) + 0.01), z, off=0.004)
                       for z in [hip + 0.12 + (sh - hip - 0.1) * t for t in (0.0, 0.35, 0.7, 0.95)]]
                lv, lf, lr_, _ = tube(pts, [(0.018 + 0.012 * k, 0.004) for k in range(4)], 8)
                g.add(lv, lf, mi["top"], lambda i: wt(lv[i].z))
        # buttons
        if st in ("shirt", "uniform", "coat", "suit", "vest", "coat_open"):
            xs = [0.0] if st not in ("coat",) else [-0.05, 0.05]
            zs = [z for z in [hip + 0.13 + 0.075 * k for k in range(6)] if z < sh - 0.03]
            if st in OPEN_FRONT:
                xs, zs = [0.022 if st != "vest" else 0.0], [hip + 0.13, hip + 0.2] if st != "vest" else [hip + 0.12 + 0.06 * k for k in range(4)]
            for x in xs:
                for z in zs:
                    p = self._on_torso(x, z, off=0.004)
                    g.add(*ellipsoid(p, (0.009, 0.004, 0.009), 6, 10)[:2], mi["button"], wt(z))
        # coat / jacket hem flares below the waist
        if st in ("suit", "coat", "coat_open", "uniform") or st == "dress":
            length = {"suit": 0.14, "coat_open": 0.3, "coat": 0.34, "uniform": 0.06, "dress": hip * 0.55}[st]
            flare = 0.12 if st == "dress" else 0.035
            zs = [hip + 0.1 - length * t for t in (0, 0.33, 0.66, 1.0)]
            path = [(0, 0.006, z) for z in zs]
            rad = [((0.162 + flare * t) * B["w"] * 1.04, (0.126 + flare * t) * B["w"] * 1.06) for t in (0, 0.33, 0.66, 1.0)]
            hv, hf, hr_, _ = tube(path, rad, 24, cap=False)
            g.add(hv, hf, mi["top"], {"hips": 1})
        # belt
        if "belt" in ex or st in ("uniform", "shirt", "overalls") and st != "overalls":
            belt = [Vector((math.cos(a) * 0.159 * B["w"] * 1.02, 0.006 + math.sin(a) * 0.122 * B["w"] * 1.02, self.belt_z))
                    for a in [2 * math.pi * k / 28 for k in range(28)]]
            bv, bf, _, _ = tube(belt, [(0.006, 0.02)] * 28, 6, closed=True, ref=Vector((0, 0, 1)))
            g.add(bv, bf, mi["leather"], {"hips": 1})
            p = self._on_torso(0, self.belt_z, off=0.012)
            g.add(*ellipsoid(p, (0.022, 0.006, 0.017), 6, 10)[:2], mi["gold"], {"hips": 1})
        # pockets, badge, pens, epaulettes
        if st == "uniform":
            for s in (1, -1):
                p = self._on_torso(s * 0.075, sh - 0.12, off=0.003)
                g.add(*ellipsoid(p, (0.04, 0.006, 0.042), 6, 10)[:2], mi["top"], {"chest": 1})
                q = Vector((s * 0.15 * B["w"], 0.005, sh + 0.008))
                ev, ef, _, _ = tube([q - Vector((s * 0.05, 0, 0)), q], [(0.025, 0.006)] * 2, 8, ref=Vector((0, 0, 1)))
                g.add(ev, ef, mi["top"], {"chest": 1})
        if "badge" in ex:
            p = self._on_torso(0.075, sh - 0.075, off=0.006)
            g.add(*ellipsoid(p, (0.02, 0.004, 0.02), 6, 6)[:2], mi["gold"], {"chest": 1})
        if "pens" in ex:
            for k, pc in enumerate(("#c8302e", "#2f5d9a")):
                p = self._on_torso(-0.06 - 0.012 * k, sh - 0.1, off=0.008)
                pv, pf, _, _ = tube([p, p + Vector((0, 0, 0.045))], [0.004, 0.004], 6)
                g.add(pv, pf, mi["gold"] if k else mi["accent"], {"chest": 1})
        if "flower" in ex:
            p = self._on_torso(0.08, sh - 0.07, off=0.01)
            g.add(*ellipsoid(p, (0.018, 0.01, 0.018), 6, 10)[:2], mi["accent"], {"chest": 1})
        # straps: suspenders / overall straps / apron
        if "suspenders" in ex or st == "overalls":
            m = mi["bottom"] if st == "overalls" else mi["accent"]
            wdt = 0.022 if st == "overalls" else 0.012
            for s in (1, -1):
                front = [self._on_torso(s * 0.07, z, off=0.004) for z in (self.belt_z, hip + 0.25, sh - 0.08)]
                top = Vector((s * 0.1 * B["w"], 0.0, sh + 0.025))
                back = [self._on_torso(s * 0.06, z, back=True, off=0.004) for z in (sh - 0.08, self.belt_z)]
                sv, sf, sr, _ = tube(front + [top] + back, [(wdt, 0.003)] * 6, 6)
                g.add(sv, sf, m, lambda i: wt(sv[i].z))
        if st == "apron":
            rows = []
            for z in [sh - 0.1 - k * (sh - 0.1 - (hip - 0.32)) / 8 for k in range(9)]:
                row = []
                for x in [-0.13 + 0.26 * k / 6 for k in range(7)]:
                    p = self._on_torso(x * B["w"], max(z, hip - 0.02), off=0.012)
                    if z < hip - 0.02:
                        p = Vector((x * B["w"] * (1 + (hip - z) * 0.3), p.y - (hip - z) * 0.1, z))
                    row.append(p)
                rows.append(row)
            av, af = [], []
            for row in rows:
                av += row
            for i in range(8):
                for j in range(6):
                    a = i * 7 + j
                    af.append((a, a + 1, a + 8, a + 7))
            back = [p + Vector((0, 0.006, 0)) for p in av]
            n0 = len(av)
            af2 = af + [tuple(i + n0 for i in reversed(f)) for f in af]
            for i in range(8):
                for j in (0, 6):
                    a, b2 = i * 7 + j, (i + 1) * 7 + j
                    af2.append((a, b2, b2 + n0, a + n0))
            g.add(av + back, af2, mi["apron"], lambda i: {"hips": 1} if (av + back)[i].z < hip + 0.1 else {"spine": 1})
        # neckwear
        acc = self.accessory
        if acc == "tie":
            pts = [self._on_torso(0, z, off=0.008) for z in (nk - 0.03, sh - 0.08, hip + 0.25, hip + 0.12)]
            pts[0] = Vector((0, -0.07, nk - 0.03))
            tv, tf, tr, _ = tube(pts, [(0.012, 0.004), (0.022, 0.004), (0.03, 0.004), (0.005, 0.004)], 8)
            g.add(tv, tf, mi["accent"], lambda i: wt(tv[i].z))
        elif acc == "bowtie":
            c = Vector((0, -0.068 * B["w"], nk - 0.032))
            for s in (1, -1):
                bv, bf, _, _ = tube([c, c + Vector((s * 0.025, -0.004, 0.004)), c + Vector((s * 0.045, 0, 0))], [0.008, 0.018, 0.02], 10)
                g.add(bv, bf, mi["accent"], {"chest": 1})
            g.add(*ellipsoid(c + Vector((0, -0.006, 0)), (0.011, 0.009, 0.012), 6, 10)[:2], mi["accent"], {"chest": 1})
        elif acc in ("neckerchief", "scarf"):
            loop = [Vector((math.cos(a) * 0.075, 0.006 + math.sin(a) * 0.066, nk - 0.01)) for a in [2 * math.pi * k / 20 for k in range(20)]]
            lv, lf, _, _ = tube(loop, [0.02 if acc == "scarf" else 0.013] * 20, 10, closed=True, ref=Vector((0, 0, 1)))
            g.add(lv, lf, mi["accent"], {"chest": 0.5, "neck": 0.5})
            tail = [Vector((0.02, -0.075, nk - 0.03)), self._on_torso(0.03, sh - 0.1, off=0.02), self._on_torso(0.035, sh - 0.2, off=0.02)]
            tv, tf, _, _ = tube(tail, [(0.03, 0.008), (0.025, 0.006), (0.006, 0.004)], 8)
            g.add(tv, tf, mi["accent"], {"chest": 1})

    # ---- mouth ----------------------------------------------------------------------------------
    def _mouth(self):
        hc, mi = self.head_c, self.mi
        k = self.kh
        mz, W = hc.z - 0.098 * k, 0.034 * k
        nu, nv = 17, 7

        def shape(open_=0.0, wide=0.0, round_=0.0, smile=0.0, frown=0.0):
            vs = []
            for j in range(nv):
                v = -1 + 2 * j / (nv - 1)
                for i in range(nu):
                    u = -1 + 2 * i / (nu - 1)
                    xw = W * (1 + 0.35 * wide - 0.45 * round_ + 0.12 * smile)
                    h = (0.0022 + 0.034 * open_ + 0.012 * round_ + 0.003 * smile) * k
                    lens = math.sqrt(max(0.0, 1 - u * u)) ** (0.8 if round_ < 0.5 else 0.6)
                    z = mz + v * h * lens + k * ((0.016 * smile - 0.014 * frown) * u * u - 0.012 * open_ * (v < 0) * lens * 0.4)
                    z += 0.004 * k * smile * (v < 0) * lens                  # smile: lower lip curves up under the teeth
                    x = u * xw
                    y = self.surf(x, z) - 0.0012
                    vs.append(Vector((x, y, z)))
            return vs
        base = shape()
        faces = [(j * nu + i, j * nu + i + 1, (j + 1) * nu + i + 1, (j + 1) * nu + i) for j in range(nv - 1) for i in range(nu - 1)]
        uv = [(i / (nu - 1), j / (nv - 1)) for j in range(nv) for i in range(nu)]
        g = Geo()
        g.add(base, faces, mi["mouth"], {"head": 1.0}, uv=uv)
        self.mouth = g.build(f"{self.id}_mouth", self.mats, self.arm, subsurf=0)
        ob = self.mouth
        ob.shape_key_add(name="Basis", from_mix=False)
        for key, kw in (("open", {"open_": 1}), ("wide", {"wide": 1}), ("round", {"round_": 1}), ("smile", {"smile": 1}),
                        ("frown", {"frown": 1})):
            kb = ob.shape_key_add(name=key, from_mix=False)
            for i, p in enumerate(shape(**kw)):
                kb.data[i].co = p
            kb.slider_min, kb.slider_max = 0.0, 1.0
        # lips: thin skin-dark rim hugging the opening (follows shape keys via a surface-deform-free trick: same grid edge rows)


# ------------------------------------------------------------------------------------------- performance
POSE_BONES = ["hips", "spine", "chest", "neck", "head", "clav.L", "clav.R", "upper_arm.L", "upper_arm.R", "fore_arm.L",
              "fore_arm.R", "hand.L", "hand.R", "thigh.L", "thigh.R", "shin.L", "shin.R", "foot.L", "foot.R"]


def _z3():
    return [0.0, 0.0, 0.0]


class Timeline:
    """Per-frame layers, baked once. pose: held poses + gestures (resampled pose-to-pose by holds());
    motion: continuous layers (breathing, walk cycle). Face: expression targets + blinks + visemes."""

    LAG = {"head": 2, "neck": 1, "fore_arm.L": 2, "fore_arm.R": 2, "hand.L": 3, "hand.R": 3, "shin.L": 1, "shin.R": 1}

    def __init__(self, ch: Character, f0: int, f1: int, fps: int):
        self.ch, self.f0, self.f1, self.fps = ch, f0, f1, fps
        n = f1 - f0 + 1
        self.n = n
        self.pose = {b: [_z3() for _ in range(n)] for b in POSE_BONES}
        self.motion = {b: [_z3() for _ in range(n)] for b in POSE_BONES}
        self.loc = [tuple(ch.root.location)] * n
        self.lift = [0.0] * n
        self.walking = [0.0] * n
        self.wdir = [None] * n
        self.faceset = [dict(FACE0) for _ in range(n)]
        self.keyed = [False] * n
        self.blink = [0.0] * n
        self.vis = [None] * n
        self.chatter = [False] * n
        self.look = None
        self.legacy = None

    def idx(self, f):
        return max(0, min(self.n - 1, f - self.f0))

    def rng(self, a, b):
        return range(self.idx(a), self.idx(b) + 1)

    def P(self, b, i, x=0.0, y=0.0, z=0.0, layer=None):
        r = (layer or self.pose)[b][i]
        r[0] += x; r[1] += y; r[2] += z

    # ---- layers ----------------------------------------------------------------------------------
    def idle(self, a, b, energy=1.0):
        """Relaxed asymmetric stance (weight on one leg, soft knee, hip tilt, arms hanging differently, varied per
        character) + continuous breathing and sway."""
        r = C.seeded(zlib.crc32(self.ch.id.encode()))
        lean = r.choice([-1, 1])
        sup, free = ("L", "R") if lean > 0 else ("R", "L")
        ua = [r.uniform(4, 10), r.uniform(-2, 2), r.uniform(4, 10), r.uniform(-2, 2)]
        fa = [r.uniform(20, 32), r.uniform(20, 32)]
        for i in self.rng(a, b):
            self.P("hips", i, 0, 3 * lean, 2.5 * lean)
            self.P("spine", i, 2, -1.5 * lean, -2 * lean)
            self.P("chest", i, 1, 0, -1.2 * lean)
            self.P("head", i, r.uniform(-2, 3), 0, 2.5 * lean)
            self.P(f"thigh.{free}", i, 6, 0, 3)
            self.P(f"shin.{free}", i, -12)
            self.P(f"thigh.{sup}", i, 0, 0, -1.5)
            self.P("upper_arm.L", i, ua[0], 0, -4 + ua[1])
            self.P("upper_arm.R", i, ua[2], 0, -4 + ua[3])
            self.P("fore_arm.L", i, fa[0], 15)
            self.P("fore_arm.R", i, fa[1], 15)
            self.P("hand.L", i, 8, 0, -10)
            self.P("hand.R", i, 8, 0, -10)
            t = i / self.fps
            br = math.sin(t * 2 * math.pi / 3.4)
            sw = math.sin(t * 2 * math.pi / 6.1 + 0.7)
            M = self.motion
            self.P("chest", i, -1.0 * energy * br, 0, 0, M)
            self.P("clav.L", i, 0, 0, 1.2 * energy * br, M)
            self.P("clav.R", i, 0, 0, 1.2 * energy * br, M)
            self.P("head", i, 0.8 * energy * br, 1.5 * energy * math.sin(t * 2 * math.pi / 7.3), 0.8 * energy * sw, M)
            self.P("hips", i, 0, 0, 0.8 * energy * sw, M)
            self.P("spine", i, 0, 0, -0.8 * energy * sw, M)

    def walk(self, a, b, start, end, stride=0.62, ease=6, run=False, build=1.0):
        """Body-mechanics walk: phase from distance, swing-leg knee lift, auto-grounded hips (contact low, passing high),
        pelvis twist with counter-rotating chest, opposed arm swing, heel-toe roll, lean; anticipation and settle."""
        start, end = Vector(start), Vector(end)
        dist = (end - start).length
        n = max(1, b - a)
        amp = 34 if run else 21
        l1, l2 = self.ch.leg
        step = 2 * (l1 + l2) * math.sin(math.radians(amp)) * 0.92
        M = self.motion
        for f in range(a, b + 1):
            i = self.idx(f)
            u = (f - a) / n
            k = ease / n if n > 2 * ease else 0.25
            s = (u * u / (2 * k * (1 - k))) if u < k else (1 - (1 - u) ** 2 / (2 * k * (1 - k))) if u > 1 - k else (u - k / 2) / (1 - k)
            s = max(0.0, min(1.0, s))
            self.loc[i] = tuple(start.lerp(end, s))
            ramp = min(1.0, (f - a) / 5, (b - f) / 5 + 0.0) if n > 10 else 1.0
            ramp = max(0.0, ramp)
            self.walking[i] = max(self.walking[i], max(0.25, ramp))
            self.wdir[i] = (end - start).normalized() if dist > 1e-4 else None
            ph = (dist * s) / step * math.pi
            sw, cw = math.sin(ph), math.cos(ph)
            A = amp * ramp
            self.P("thigh.L", i, A * sw + 3, 0, 0, M)
            self.P("thigh.R", i, -A * sw + 3, 0, 0, M)
            knee = 75 if run else 48
            self.P("shin.L", i, -(7 + knee * max(0.0, cw) ** 1.6) * max(ramp, 0.3), 0, 0, M)
            self.P("shin.R", i, -(7 + knee * max(0.0, -cw) ** 1.6) * max(ramp, 0.3), 0, 0, M)
            self.P("foot.L", i, 9 * max(0.0, sw) * ramp, 0, 0, M)           # heel strike: toe up as the leg reaches
            self.P("foot.R", i, 9 * max(0.0, -sw) * ramp, 0, 0, M)
            arm = A * (0.9 if run else 0.75)
            self.P("upper_arm.L", i, -arm * sw, 0, 4, M)
            self.P("upper_arm.R", i, arm * sw, 0, 4, M)
            self.P("fore_arm.L", i, (70 if run else 14) + 10 * max(0.0, -sw), 0, 0, M)
            self.P("fore_arm.R", i, (70 if run else 14) + 10 * max(0.0, sw), 0, 0, M)
            self.P("hips", i, 0, 7 * sw * ramp, 3 * cw * ramp, M)
            self.P("chest", i, 0, -6 * sw * ramp, -2 * cw * ramp, M)
            self.P("spine", i, (10 if run else 4) * ramp, 0, 0, M)
            self.P("head", i, -(4 if run else 2) * ramp + 1.2 * math.sin(2 * ph), -1 * sw, 0, M)
            self.lift[i] += (0.03 if run else 0.0) * abs(math.sin(ph)) * (1 + (build - 1) * s)
        for g in range(max(self.f0, a - 5), a):              # anticipation: weight back, then into the first step
            i = self.idx(g)
            v = math.sin(math.pi * (g - (a - 5)) / 5)
            self.P("spine", i, -5 * v, 0, 0, M); self.P("head", i, 3 * v, 0, 0, M)
            self.wdir[i] = (end - start).normalized() if dist > 1e-4 else None
        for g in range(b + 1, min(self.f1, b + 10) + 1):     # stop: momentum carries the body forward, then settles
            i = self.idx(g)
            t = (g - b) / 9
            v = math.sin(math.pi * t) * (1 - t)
            self.P("spine", i, 8 * v, 0, 0, M); self.P("head", i, 5 * v, 0, 0, M)
            self.P("upper_arm.L", i, 12 * v, 0, 0, M); self.P("upper_arm.R", i, 12 * v, 0, 0, M)
        for g in range(b + 1, self.f1 + 1):
            self.loc[self.idx(g)] = tuple(end)

    def gesture(self, a, b, kind="talk"):
        """talk, point, shrug, surprise, lean_in, nod, shake, wave, think, cross: anticipation, overshoot, settle."""
        n = max(1, b - a)
        r = C.seeded(zlib.crc32((self.ch.id + kind).encode()) + a)
        for f in range(a, b + 1):
            i = self.idx(f)
            u = (f - a) / n
            t = (f - a) / self.fps
            env = smooth01(min(u * n / 6, (1 - u) * n / 6, 1.0))        # 6-frame ease in/out of every gesture
            if kind == "talk":
                self.chatter[i] = True
                beat = math.sin(t * 2 * math.pi / 1.3)
                beat2 = math.sin(t * 2 * math.pi / 2.1 + 1.1)
                self.P("upper_arm.R", i, (22 + 10 * beat) * env, -8 * env, (12 + 4 * beat2) * env)
                self.P("fore_arm.R", i, (58 + 16 * math.sin(t * 2 * math.pi / 1.3 + 0.7)) * env, -30 * env)
                self.P("hand.R", i, -10 * env, 0, 8 * beat * env)
                self.P("upper_arm.L", i, (10 + 8 * max(0.0, beat2)) * env, 0, 6 * env)
                self.P("fore_arm.L", i, (25 + 30 * max(0.0, beat2)) * env, -15 * env)
                self.P("head", i, 3 * math.sin(t * 2 * math.pi / 0.85) * env, 4 * beat2 * env, 2.5 * beat * env)
                self.P("chest", i, 0, 4 * beat2 * env, 0)
            elif kind == "point":
                if u < 0.15:
                    v = -0.15 * C.smoother(u / 0.15)
                elif u < 0.35:
                    v = -0.15 + 1.23 * C.ease_out((u - 0.15) / 0.2, 3)
                else:
                    v = 1.08 - 0.08 * C.smoother(min(1, (u - 0.35) / 0.15))
                v *= smooth01((1 - u) * n / 6)
                self.P("upper_arm.R", i, 82 * v, 0, 8 * v)
                self.P("fore_arm.R", i, 6 * v)
                self.P("hand.R", i, -5 * v)
                self.P("chest", i, 2 * v, -10 * v, 0)
                self.P("head", i, -3 * v, -6 * v, 0)
                self.P("spine", i, 3 * v)
            elif kind == "shrug":
                v = math.sin(min(1, u * 1.6) * math.pi) if u < 0.62 else 0
                for s in "LR":
                    self.P(f"clav.{s}", i, 0, 0, 14 * v)
                    self.P(f"upper_arm.{s}", i, 18 * v, 0, 22 * v)
                    self.P(f"fore_arm.{s}", i, 75 * v, -55 * v)
                    self.P(f"hand.{s}", i, -20 * v)
                self.P("head", i, -4 * v, 0, 9 * v)
                self.P("neck", i, 3 * v)
            elif kind == "surprise":
                ff = f - a
                if ff < 4:
                    v = ff / 4
                    self.P("spine", i, 6 * v); self.lift[i] -= 0.02 * v
                elif ff < 14:
                    p = (ff - 4) / 10
                    k = math.sin(p * math.pi)
                    self.lift[i] += 0.12 * k
                    self.P("spine", i, -10 * k); self.P("head", i, -6 * k)
                    for s in "LR":
                        self.P(f"upper_arm.{s}", i, 35 * k, 0, 35 * k); self.P(f"fore_arm.{s}", i, 70 * k)
                        self.P(f"thigh.{s}", i, 8 * k); self.P(f"shin.{s}", i, -16 * k)
                elif ff < 22:
                    k = math.sin((ff - 14) / 8 * math.pi)
                    for s in "LR":
                        self.P(f"thigh.{s}", i, 14 * k); self.P(f"shin.{s}", i, -28 * k)
                    self.P("spine", i, 4 * k)
                else:
                    self.P("spine", i, -4 * env); self.P("head", i, -4 * env)
                    for s in "LR":
                        self.P(f"upper_arm.{s}", i, 18 * env, 0, 10 * env); self.P(f"fore_arm.{s}", i, 50 * env)
            elif kind == "lean_in":
                v = C.smoother(min(1, u * 3)) * smooth01((1 - u) * n / 6)
                self.P("spine", i, 9 * v); self.P("chest", i, 5 * v); self.P("head", i, -8 * v)
            elif kind == "nod":
                self.P("head", i, 9 * abs(math.sin(t * 2 * math.pi / 0.7)) * env)
            elif kind == "shake":
                self.P("head", i, 2 * env, 14 * math.sin(t * 2 * math.pi / 0.6) * env)
            elif kind == "wave":
                self.P("upper_arm.R", i, 15 * env, 0, 115 * env)
                self.P("fore_arm.R", i, 70 * env, 0, 25 * math.sin(t * 2 * math.pi / 0.55) * env)
                self.P("chest", i, 0, 0, -4 * env); self.P("head", i, 0, 0, 5 * env)
            elif kind == "think":
                self.P("upper_arm.R", i, 45 * env, 0, -18 * env)
                self.P("fore_arm.R", i, 125 * env, -20 * env)
                self.P("hand.R", i, -20 * env)
                self.P("upper_arm.L", i, 25 * env, 0, -20 * env); self.P("fore_arm.L", i, 85 * env)
                self.P("head", i, 4 * env, 0, 7 * env)
                self.faceset[i]["look_x"] += 10 * env; self.faceset[i]["look_z"] -= 8 * env
            elif kind == "cross":
                for s in "LR":
                    self.P(f"upper_arm.{s}", i, 30 * env, 0, -12 * env); self.P(f"fore_arm.{s}", i, 105 * env, 0, -20 * env)
                self.P("chest", i, -3 * env)

    def expression(self, f, eyes=None, mouth=None, hold=None, preset=None):
        """Face controls from frame f (until the next call or `hold` frames): a PRESETS name and/or legacy eyes/mouth."""
        vals = dict(PRESETS.get(preset, {})) if preset else {}
        if eyes:
            vals.update(EYE_LEGACY.get(eyes, {}))
        if mouth:
            vals.update(MOUTH_LEGACY.get(mouth, {}))
        end = self.f1 if hold is None else f + hold
        for g in range(f, end + 1):
            i = self.idx(g)
            self.faceset[i] = dict(FACE0, **vals)
            self.keyed[i] = True
        if f > self.f0:                                        # the body reacts to the thought: small rise + head accent
            for g in range(f, min(f + 8, self.f1) + 1):
                i = self.idx(g)
                k = math.sin(math.pi * (g - f) / 8)
                self.lift[i] += 0.012 * k
                self.P("head", i, -5 * k if preset in ("shocked", "happy", "laughing") else 4 * k, 0, 0, self.motion)
        if preset == "laughing":                               # shoulders bounce with the laugh
            for g in range(f, min(end, self.f1) + 1):
                i = self.idx(g)
                k = abs(math.sin((g - f) * math.pi / 5))
                self.P("chest", i, 3 * k, 0, 0, self.motion); self.P("head", i, -4 * k, 0, 0, self.motion)
                for s in "LR":
                    self.P(f"clav.{s}", i, 0, 0, 4 * k, self.motion)

    def blinks(self, seed=0):
        r = C.seeded(seed)
        f = self.f0 + r.randint(8, 30)
        while f < self.f1 - 4:
            for k, v in enumerate((0.55, 1.0, 1.0, 0.6, 0.2)):          # fast close, slower open
                g = f + k
                if g <= self.f1:
                    self.blink[self.idx(g)] = max(self.blink[self.idx(g)], v)
            f += r.randint(int(0.9 * self.fps), int(3.2 * self.fps))

    def lipsync(self, words, fps, mouth_cues=None, offset_frames=0):
        """Rhubarb mouthCues if given (best), else a letter-based viseme heuristic from word timings."""
        if mouth_cues:
            for c in mouth_cues:
                for g in range(int(round(c["start"] * fps)) + offset_frames, int(round(c["end"] * fps)) + offset_frames + 1):
                    if self.f0 <= g <= self.f1:
                        self.vis[self.idx(g)] = VISEME.get(c["value"], VISEME["X"])
            return
        vis = {**{ch: "A" for ch in "mbp"}, **{ch: "G" for ch in "fv"}, **{ch: "F" for ch in "ouw"},
               **{ch: "C" for ch in "ei"}, "a": "D", "l": "H", "y": "C"}
        for w in words:
            a, b = int(round(w["start"] * fps)) + offset_frames, int(round(w["end"] * fps)) + offset_frames
            letters = [ch for ch in w["word"].lower() if ch.isalpha()] or ["a"]
            span = max(1, b - a)
            for g in range(a, b + 1):
                if self.f0 <= g <= self.f1:
                    k = min(len(letters) - 1, int((g - a) / span * len(letters)))
                    self.vis[self.idx(g)] = VISEME[vis.get(letters[k], "B")]

    @staticmethod
    def move_curve(t, os=0.08, settle=4, mv=5):
        if t <= 0:
            return 0.0
        if t < mv:
            return (1 + os) * C.ease_out(t / mv, 3)
        return 1 + os * (1 - C.smoother(min(1.0, (t - mv) / settle)))

    def holds(self, seed=0):
        """Pose-to-pose acting on the pose layer: 3-7 f moves into 8-30 f holds, 8 % overshoot, head/forearms/hands
        trail their parents by 1-3 f. Walk spans stay continuous; breathing (motion layer) keeps holds alive."""
        r = C.seeded(seed)
        n = self.n
        moving = [self.walking[i] > 0.3 for i in range(n)]
        i = 0
        while i < n:
            if moving[i]:
                i += 1
                continue
            j = i
            while j < n and not moving[j]:
                j += 1
            k, prev = i, {b: list(self.pose[b][i]) for b in POSE_BONES}
            src = {b: [list(v) for v in self.pose[b]] for b in POSE_BONES}
            while k < j:
                mv, hold = r.randint(3, 7), r.randint(8, 30)
                end = min(j, k + mv + hold)
                tgt = {b: src[b][min(j - 1, k + mv + hold // 2)] for b in POSE_BONES}
                for g in range(k, end):
                    for b in POSE_BONES:
                        uu = self.move_curve(g - k + 1 - self.LAG.get(b, 0), mv=mv)
                        self.pose[b][g] = [p + (q - p) * uu for p, q in zip(prev[b], tgt[b])]
                prev, k = tgt, end
            i = j

    # ---- bake ------------------------------------------------------------------------------------
    def _yaw_target(self, i, cam_pos, others):
        """Facing for frame i: walking -> travel direction; else the spec's face (right/left/camera/away/char id/deg)."""
        if self.wdir[i] is not None:
            d = self.wdir[i]
            return math.atan2(d.x, -d.y)
        face = self.ch.face
        p = Vector(self.loc[i])
        if isinstance(face, (int, float)):
            return math.radians(face)
        if face in others:
            q = Vector(others[face][min(i, len(others[face]) - 1)])
            d = q - p
            return math.atan2(d.x, -d.y)
        to_cam = (Vector(cam_pos) - p)
        to_cam.z = 0
        to_cam.normalize()
        right = Vector((to_cam.y, -to_cam.x, 0))                 # camera's screen-right, seen from the character
        d = {"camera": to_cam, "away": -to_cam, "right": -right * 0.78 + to_cam * 0.62,
             "left": right * 0.78 + to_cam * 0.62}.get(face, to_cam)
        return math.atan2(d.x, -d.y)

    def bake(self, cam_pos=(0, -10, 1.5), others=None, look=None):
        ch, n, fps = self.ch, self.n, self.fps
        others = others or {}
        arm = ch.arm
        pb = arm.pose.bones
        for b in pb:
            b.rotation_mode = "XYZ"
        # facing: smoothed turn (no snaps), anticipation comes from the walk layer
        yaw = []
        cur = self._yaw_target(0, cam_pos, others)
        for i in range(n):
            tgt = self._yaw_target(i, cam_pos, others)
            dy = (tgt - cur + math.pi) % (2 * math.pi) - math.pi
            cur += dy * (0.22 if self.walking[i] < 0.3 else 0.35)
            yaw.append(cur)
        # face channels: expression targets eased over 4 f, visemes / chatter, blinks
        fs = [dict(x) for x in self.faceset]
        for i in range(1, n):
            for k in FACE0:
                fs[i][k] = fs[i - 1][k] + (self.faceset[i][k] - fs[i - 1][k]) * 0.4
        r = C.seeded(zlib.crc32(ch.id.encode()) + 7)
        syl = 0.0
        mouth = []
        for i in range(n):
            o, w, rd = 0.0, 0.0, 0.0
            if self.vis[i] is not None:
                o, w, rd = self.vis[i]
            elif self.chatter[i]:                               # no audio: procedural speech (~4.5 syllables / s)
                syl += 2 * math.pi * 4.5 / fps * r.uniform(0.7, 1.3)
                pause = math.sin(i * 2 * math.pi / (fps * 2.3)) > 0.82
                o = 0 if pause else 0.12 + 0.55 * abs(math.sin(syl)) ** 1.5
                w = 0.25 * abs(math.sin(syl * 0.37))
                rd = 0.4 * max(0.0, math.sin(syl * 0.23))
            mouth.append([o, w, rd])
        for i in range(1, n):                                  # visemes blend over ~2 frames
            mouth[i] = [a * 0.55 + b * 0.45 for a, b in zip(mouth[i], mouth[i - 1])]
        # saccades: small eye darts held 0.6-2.4 s
        sacc, f_ = [(0.0, 0.0)] * n, 0
        while f_ < n:
            dur = r.randint(int(0.6 * fps), int(2.4 * fps))
            val = (r.uniform(-3, 3), r.uniform(-5, 5))
            for g in range(f_, min(n, f_ + dur)):
                sacc[g] = val
            f_ += dur
        l1, l2 = ch.leg
        hc = ch.head_c
        sk = ch.mouth.data.shape_keys.key_blocks
        for i, f in enumerate(range(self.f0, self.f1 + 1)):
            x, y, z = self.loc[i]
            ch.root.location = (x, y, z)
            ch.root.rotation_euler = (0, 0, yaw[i])
            ch.root.keyframe_insert("location", frame=f)
            ch.root.keyframe_insert("rotation_euler", frame=f)
            wk = min(1.0, self.walking[i])
            rot = {}
            for b in POSE_BONES:
                p, m = self.pose[b][i], self.motion[b][i]
                k = (1 - 0.85 * wk) if b not in ("head", "neck") else 1.0
                rot[b] = [p[j] * k + m[j] for j in range(3)]
            # gaze: head takes ~60 % of the turn toward the look target, eyes the rest
            tgt = None
            lk = look or self.look
            if lk == "camera":
                tgt = Vector(cam_pos)
            elif lk in others:
                q = others[lk][min(i, len(others[lk]) - 1)]
                tgt = Vector(q) + Vector((0, 0, hc.z * 0.95))
            ey, ep = sacc[i][1], sacc[i][0]
            if tgt is not None:
                hp = Vector((x, y, z + hc.z))
                d = tgt - hp
                lx = Matrix.Rotation(-yaw[i], 3, "Z") @ d
                ang = math.degrees(math.atan2(lx.x, -lx.y))
                elev = math.degrees(math.atan2(d.z, max(0.05, Vector((d.x, d.y)).length)))
                ht = max(-55.0, min(55.0, 0.6 * ang)) * (1 - 0.6 * wk)
                rot["neck"][1] += 0.35 * ht
                rot["head"][1] += 0.65 * ht
                rot["head"][0] -= 0.45 * elev
                ey += max(-28.0, min(28.0, ang - ht))
                ep += max(-20.0, min(20.0, 0.55 * elev))
            # auto-ground: lowest ankle on the floor, both feet levelled to the ground
            hx_ = rot["hips"][0]
            hts = []
            for s in "LR":
                a_ = math.radians(hx_ + rot["spine"][0] * 0 + rot[f"thigh.{s}"][0])
                b_ = math.radians(rot[f"shin.{s}"][0])
                hts.append(l1 * math.cos(a_) + l2 * math.cos(a_ + b_))
                rot[f"foot.{s}"][0] += -(hx_ + rot[f"thigh.{s}"][0] + rot[f"shin.{s}"][0])
            drop = (l1 + l2) - max(hts)
            pb["hips"].location = (0, -drop + self.lift[i], 0)
            pb["hips"].keyframe_insert("location", frame=f)
            for b in POSE_BONES:
                v = rot[b]
                mir = b.endswith(".R") and b.split(".")[0] in MIRROR
                pb[b].rotation_euler = (math.radians(v[0]), math.radians(-v[1] if mir else v[1]), math.radians(-v[2] if mir else v[2]))
                pb[b].keyframe_insert("rotation_euler", frame=f)
            F = fs[i]
            look_x, look_z = F["look_x"] + ep, F["look_z"] + ey
            for s in "LR":
                pb[f"eye.{s}"].rotation_euler = (math.radians(look_x), 0, math.radians(look_z))
                up = min(1.0, max(F["lid_up"], self.blink[i]) + max(0.0, look_x) * -0.004 + max(0.0, -look_x) * 0.012)
                lo = F["lid_lo"] + 0.25 * F["smile"] * (1 - F["open"])
                tilt = F["lid_tilt"] * 16
                (ua_, ub_), (la_, lb_) = getattr(ch, "lid_k", ((55, 105), (-48, 40)))
                pb[f"lid_up.{s}"].rotation_euler = (math.radians(ua_ - ub_ * up + 0.5 * look_x), math.radians(-tilt if s == "R" else tilt), 0)
                pb[f"lid_lo.{s}"].rotation_euler = (math.radians(la_ + lb_ * min(1.0, lo) + 0.3 * look_x), 0, 0)
                raise_ = F["brow_l" if s == "L" else "brow_r"] + 0.25 * F["open"]
                pb[f"brow.{s}"].location = (0, 0, 0.012 * raise_ - 0.004 * self.blink[i])
                bt = -F["brow_tilt"] * 14
                pb[f"brow.{s}"].rotation_euler = (0, math.radians(-bt if s == "R" else bt), 0)
                if getattr(ch, "dot_eyes", False):              # dot eyes: blink / squint = vertical squash
                    cl = max(0.0, min(1.0, (up - 0.3) / 0.6))
                    pb[f"eye.{s}"].scale = (1.0, 1.0, max(0.12, 1 - 0.88 * cl - 0.3 * min(1.0, lo)))
                    pb[f"eye.{s}"].keyframe_insert("scale", frame=f)
                for bn in (f"eye.{s}", f"lid_up.{s}", f"lid_lo.{s}"):
                    pb[bn].keyframe_insert("rotation_euler", frame=f)
                pb[f"brow.{s}"].keyframe_insert("location", frame=f)
                pb[f"brow.{s}"].keyframe_insert("rotation_euler", frame=f)
            o, w, rd = mouth[i]
            vals = {"open": max(F["open"], o), "wide": max(F["wide"], w), "round": max(F["round"], rd),
                    "smile": F["smile"] * (1 - 0.5 * rd), "frown": F["frown"]}
            for k, v in vals.items():
                sk[k].value = max(0.0, min(1.0, v))
                sk[k].keyframe_insert("value", frame=f)
