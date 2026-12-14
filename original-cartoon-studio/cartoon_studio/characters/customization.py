"""Data-driven cast (bpy): one master body + rig, varied by skin, hair, clothing, shoes and
accessories from assets/characters/<id>.json.

Clothes are lofted from the same chains as the body with ease added, open hems and a
cloth thickness (solidify), so they fit every cast member identically. Body regions under
a garment are masked out, so skin can never poke through cloth.
"""
import math
import random
import zlib

import bpy
from mathutils import Matrix, Vector

from .. import geometry as G
from ..environments import materials as M
from . import base_model as B
from . import expressions as E
from . import rigging as R

TOP_STYLES = ("tshirt", "longsleeve", "hoodie", "collared")
BOTTOM_STYLES = ("trousers", "jeans", "shorts")
HAIR_STYLES = ("crop", "curly", "bun", "long", "bald")
ACCESSORIES = ("glasses", "watch")


# ----------------------------------------------------------------- chain helpers
def _cut(chain, idx, t):
    """Chain truncated at node idx + t (towards idx+1)."""
    n, b, tg = chain["nodes"], chain["bones"], chain["tags"]
    a, c = n[idx], n[idx + 1]
    end = {"p": tuple(G._lerp(a["p"], c["p"], t)), "r": tuple(G._lerp(a["r"], c["r"], t))}
    return dict(chain, nodes=n[:idx + 1] + [end], bones=b[:idx + 1], tags=tg[:idx + 1])


def _ease(chain, side, front, grow=0.0):
    """Add ease to radii (grow increases ease towards the chain end: looser trouser legs)."""
    k = len(chain["nodes"]) - 1
    nodes = [dict(n, r=(n["r"][0] + side + grow * i / k, n["r"][1] + front + grow * i / k))
             for i, n in enumerate(chain["nodes"])]
    return dict(chain, nodes=nodes)


def _folds(amount, freq, twist, bunch_at=None, bunch=0.0, seed=0):
    """Cloth fold wobble: soft lengthwise ripples + optional bunching rings at a joint."""
    ph = random.Random(seed).uniform(0, 6.28)

    def w(th, s, sec):
        m = 1 + amount * math.sin(freq * th + twist * s + ph) * (0.6 + 0.4 * math.sin(2.7 * s + ph))
        if bunch_at is not None:
            d = abs(s - bunch_at)
            if d < 0.08:
                m += bunch * (1 - d / 0.08) * (0.5 + 0.5 * math.cos(70 * s + 2 * th))
        return m
    return w


def _shell(mb, chain, mat, cap_start=False, cap_end=False, wobble=None, sides=18, per_seg=4):
    v, f, w, _ = G.loft(chain["nodes"], sides=sides, per_seg=per_seg, front=chain["front"],
                        bones=chain["bones"], blend=0.06, cap_start=cap_start, cap_end=cap_end,
                        wobble=wobble)
    mb.add(v, f, w, mat)


def _arc_to(chain, idx):
    n = chain["nodes"]
    return sum((Vector(n[i + 1]["p"]) - Vector(n[i]["p"])).length for i in range(idx))


def _cloth_object(mb, name, mats, rig, coll, thickness=0.0045):
    ob = mb.object(name, mats, coll)
    sol = ob.modifiers.new("Thickness", "SOLIDIFY")
    sol.thickness, sol.offset, sol.use_even_offset = thickness, 1.0, True
    sol.material_offset_rim = 0
    R.skin_to(ob, rig)
    ob.modifiers.move(len(ob.modifiers) - 1, 0)  # armature before solidify
    G.subsurf(ob, 1, 2)
    return ob


# ----------------------------------------------------------------- garments
def build_top(name, spec, rig, coll):
    style = spec.get("style", "tshirt")
    mat = M.fabric(f"CS_Top_{name}", spec.get("color", "teal"), weave=520 if style != "hoodie" else 300,
                   sheen=0.4 if style == "hoodie" else 0.3)
    trim = M.fabric(f"CS_TopTrim_{name}", spec.get("trim", spec.get("color", "teal")), weave=900)
    mb = G.MeshBuilder()
    t = B.torso()
    shell = _cut(dict(t, nodes=t["nodes"][::-1], bones=t["bones"][::-1], tags=t["tags"][::-1]), 5, 0.22)
    shell = dict(shell, nodes=shell["nodes"][::-1], bones=shell["bones"][::-1], tags=shell["tags"][::-1])
    neck_open = {"p": (0, 0.008, 1.505), "r": (0.066, 0.062)}
    shell["nodes"] = shell["nodes"] + [neck_open]
    shell["bones"] = shell["bones"] + ["chest"]
    shell["tags"] = shell["tags"] + ["torso"]
    loose = 0.022 if style == "hoodie" else 0.014
    shell = _ease(shell, loose, loose + 0.004)
    shell["nodes"][-1]["r"] = (0.066, 0.062) if style != "hoodie" else (0.075, 0.07)
    for nd in shell["nodes"][:2]:  # hem clears the trousers' waist
        nd["r"] = (nd["r"][0] + 0.012, nd["r"][1] + 0.012)
    _shell(mb, shell, 0, wobble=_folds(0.007, 5, 9, seed=1), sides=24)
    covered = {"torso"}
    for side in (1, -1):
        a = B.arm(side)
        if style == "tshirt":
            sl = _ease(_cut(a, 2, 0.35), 0.016, 0.016)
            covered.add("upper_arm_a")
            wob = _folds(0.03, 3, 25, seed=2 + side)
        else:
            sl = _ease(_cut(a, 4, 1.0), loose - 0.002, loose - 0.002)
            sl["nodes"][-1]["r"] = (0.027, 0.033)  # cuff hugs the wrist
            covered |= {"upper_arm_a", "upper_arm_b", "forearm"}
            wob = _folds(0.03, 3, 20, bunch_at=_arc_to(a, 3), bunch=0.07, seed=3 + side)
        _shell(mb, sl, 0, cap_start=True, wobble=wob)
        if style != "tshirt":  # rib cuff
            n = sl["nodes"]
            cuff = {"nodes": [dict(n[-1], p=tuple(Vector(n[-1]["p"]).lerp(Vector(n[-2]["p"]), 0.22)),
                                   r=(n[-1]["r"][0] + 0.004, n[-1]["r"][1] + 0.004)),
                              dict(n[-1], r=(n[-1]["r"][0] + 0.003, n[-1]["r"][1] + 0.003))],
                    "bones": [sl["bones"][-1]], "front": (0, -1, 0)}
            _shell(mb, cuff, 1, per_seg=2)
    # collar / neckband
    neck_r = shell["nodes"][-1]["r"]
    band = {"nodes": [{"p": (0, 0.008, 1.49), "r": (neck_r[0] + 0.006, neck_r[1] + 0.006)},
                      {"p": (0, 0.010, 1.515), "r": (neck_r[0] + 0.002, neck_r[1] + 0.002)}],
            "bones": ["chest"], "front": (0, -1, 0)}
    _shell(mb, band, 1, per_seg=2, sides=24)
    ob = _cloth_object(mb, f"{name}_top", [mat, trim], rig, coll)
    extras = []
    if style == "hoodie":
        extras += _hoodie_extras(name, mat, trim, rig, coll)
    if style == "collared":
        extras += _collar_extras(name, mat, rig, coll)
    return ob, covered, extras


def _hoodie_extras(name, mat, trim, rig, coll):
    """Hood lying on the back of the neck, kangaroo pocket, drawstrings."""
    mb = G.MeshBuilder()
    pts = [(-0.10, 0.03, 1.47), (-0.11, 0.10, 1.52), (0.0, 0.14, 1.56), (0.11, 0.10, 1.52), (0.10, 0.03, 1.47)]
    hood = {"nodes": [{"p": p, "r": (0.035, 0.022)} for p in pts], "bones": ["chest"] * 4, "front": (0, 0, 1)}
    _shell(mb, hood, 0, cap_start=True, cap_end=True, sides=14)
    hood_ob = mb.object(f"{name}_hood", [mat], coll)
    G.subsurf(hood_ob, 1, 2)
    G.parent_keep(hood_ob, rig, "chest")
    t = B.torso()["nodes"]
    pn = [{"p": (0, t[1]["p"][1], 0.965), "r": (0.205, 0.148)}, {"p": (0, t[2]["p"][1], 1.06), "r": (0.188, 0.138)},
          {"p": (0, t[3]["p"][1], 1.15), "r": (0.192, 0.141)}]
    v, f, w, _ = G.loft(pn, sides=40, per_seg=4, front=(0, -1, 0), bones=["pelvis", "spine"], blend=0.05,
                        cap_start=False, cap_end=False)
    f = [q for q in f if all(v[i][1] < -0.085 and abs(v[i][0]) < 0.13 for i in q)]  # front panel only
    mbp = G.MeshBuilder()
    mbp.add(v, f, w, 0)
    pocket = _cloth_object(mbp, f"{name}_pocket", [mat], rig, coll, thickness=0.004)
    out = [hood_ob, pocket]
    for sx in (-0.03, 0.03):
        s = G.cylinder(f"{name}_string", 0.0035, 0.16, loc=(sx, -0.122, 1.405), mat=trim, sides=8,
                       collection=coll)
        G.parent_keep(s, rig, "chest")
        out.append(s)
    return out


def _collar_extras(name, mat, rig, coll):
    """Shirt collar points and a button placket."""
    out = []
    for side in (1, -1):
        c = G.box(f"{name}_collar", (0.06, 0.008, 0.035), loc=(side * 0.04, -0.055, 1.50), mat=mat,
                  bevel_w=0.006, collection=coll, rot=(math.radians(60), 0, side * math.radians(-35)))
        G.parent_keep(c, rig, "chest")
        out.append(c)
    btn = M.paint("CS_Button", "#ece6d8", rough=0.3, var=0.0)
    for i, z in enumerate((1.40, 1.31, 1.22, 1.13, 1.04)):
        y = -0.118 - 0.006 * math.sin((z - 0.95) * 6)
        b = G.cylinder(f"{name}_button", 0.0065, 0.004, loc=(0, y, z), mat=btn, sides=12,
                       rot=(math.radians(90), 0, 0), collection=coll)
        G.parent_keep(b, rig, "chest" if z > 1.2 else "spine")
        out.append(b)
    return out


def build_bottom(name, spec, rig, coll, tucked=False):
    style = spec.get("style", "trousers")
    color = spec.get("color", "navy" if style != "jeans" else "#3c5a80")
    mat = M.fabric(f"CS_Bottom_{name}", color, weave=380 if style == "jeans" else 600, sheen=0.2)
    belt_mat = M.paint("CS_Belt", spec.get("belt", "#3b2a20"), rough=0.45, var=0.04)
    buckle = M.metal("CS_Buckle", "#c9b27a", rough=0.25)
    mb = G.MeshBuilder()
    t = B.torso()
    pelvis = {"nodes": [dict(t["nodes"][0]), dict(t["nodes"][1]),
                        {"p": (0, 0.0, 1.02), "r": (0.157, 0.105)}],
              "bones": ["pelvis", "pelvis"], "tags": ["torso"] * 2, "front": (0, -1, 0)}
    pelvis = _ease(pelvis, 0.016, 0.016)
    _shell(mb, pelvis, 0, cap_start=True, sides=24)
    covered = {"thigh_a"}
    for side in (1, -1):
        leg = B.leg(side)
        if style == "shorts":
            l2 = _ease(_cut(leg, 2, 0.55), 0.022, 0.022, grow=0.006)
            wob = _folds(0.025, 3, 18, seed=5 + side)
        else:
            l2 = _ease(leg, 0.018, 0.018, grow=0.012 if style == "jeans" else 0.016)
            l2["nodes"][-1]["p"] = tuple(Vector(l2["nodes"][-1]["p"]) + Vector((0, 0.0, 0.02)))
            covered |= {"thigh_b", "shin"}
            arc = _arc_to(leg, 4)
            wob = _folds(0.022, 3, 14, bunch_at=arc, bunch=0.05, seed=7 + side)
        _shell(mb, l2, 0, cap_start=True, wobble=wob)
    ob = _cloth_object(mb, f"{name}_bottom", [mat], rig, coll, thickness=0.005)
    if not tucked:  # an untucked top hides the waistband; a belt would only poke through
        return ob, covered, []
    # waistband + belt + buckle
    mb2 = G.MeshBuilder()
    band = {"nodes": [{"p": (0, 0.0, 0.985), "r": (0.176, 0.124)}, {"p": (0, 0.0, 1.018), "r": (0.175, 0.123)}],
            "bones": ["pelvis"], "front": (0, -1, 0)}
    _shell(mb2, band, 0, cap_start=False, cap_end=False, sides=28, per_seg=2)
    belt = mb2.object(f"{name}_belt", [belt_mat], coll)
    sol = belt.modifiers.new("Thickness", "SOLIDIFY")
    sol.thickness = 0.005
    G.subsurf(belt, 1, 2)
    G.parent_keep(belt, rig, "pelvis")
    bk = G.box(f"{name}_buckle", (0.045, 0.008, 0.036), loc=(0, -0.13, 1.001), mat=buckle, bevel_w=0.004,
               collection=coll)
    G.parent_keep(bk, rig, "pelvis")
    return ob, covered, [belt, bk]


def build_shoes(name, spec, rig, coll):
    upper = M.paint(f"CS_ShoeUpper_{name}", spec.get("color", "charcoal"), rough=0.55, var=0.05)
    sole = M.rubber(f"CS_ShoeSole_{name}", spec.get("sole", "#f1eee6"))
    toe = M.paint(f"CS_ShoeToe_{name}", spec.get("toe", spec.get("sole", "#f1eee6")), rough=0.5, var=0.03)
    lace = M.fabric("CS_Lace", spec.get("lace", "#f4f1ea"), weave=1500)
    out = []

    def flat_bottom(th, sec):
        s = math.sin(th)
        return 1.0 if s >= 0 else 1.0 - 0.42 * s * s

    for side in (1, -1):
        s = "L" if side > 0 else "R"
        x = lambda v: v * side
        pts = [((0.102, 0.078, 0.070), (0.026, 0.040)), ((0.102, 0.050, 0.068), (0.043, 0.058)),
               ((0.104, -0.020, 0.058), (0.046, 0.050)), ((0.106, -0.085, 0.048), (0.049, 0.040)),
               ((0.108, -0.145, 0.040), (0.043, 0.030)), ((0.108, -0.182, 0.038), (0.024, 0.020))]
        nodes = [{"p": (x(p[0]), p[1], p[2]), "r": r} for p, r in pts]
        v, f, _, _ = G.loft(nodes, sides=20, per_seg=4, front=(0, 0, 1), profile=flat_bottom)
        mb = G.MeshBuilder()
        mb.add(v, f, None, 0)
        sole_nodes = [{"p": (x(p[0]), p[1] - (0.006 if i == len(pts) - 1 else 0), 0.016),
                       "r": (r[0] + 0.006, 0.016)} for i, (p, r) in enumerate(pts)]
        sole_nodes[0]["p"] = (x(0.102), 0.086, 0.016)
        v2, f2, _, _ = G.loft(sole_nodes, sides=16, per_seg=3, front=(0, 0, 1),
                              profile=lambda th, sec: 1.0 if abs(math.sin(th)) < 0.5 else 0.75)
        mb.add(v2, f2, None, 1)
        ob = mb.object(f"{name}_shoe.{s}", [upper, sole, toe], coll)
        for poly in ob.data.polygons:  # toe cap
            if poly.material_index == 0 and poly.center.y < -0.125:
                poly.material_index = 2
        G.subsurf(ob, 1, 2)
        G.parent_keep(ob, rig, f"foot.{s}")
        out.append(ob)
        for i, yy in enumerate((-0.015, -0.04, -0.065)):
            zz = 0.112 - i * 0.011
            l = G.cylinder(f"{name}_lace.{s}", 0.0032, 0.052, loc=(x(0.104), yy, zz), mat=lace, sides=8,
                           rot=(math.radians(-14), math.radians(90), 0), collection=coll)
            G.parent_keep(l, rig, f"foot.{s}")
            out.append(l)
    return out


# ----------------------------------------------------------------- hair
def _hairline(az):
    """Elevation (rad) of the hairline at azimuth az (0 = forehead)."""
    front = (1 + math.cos(az)) / 2
    return -0.40 + 0.84 * front ** 1.6 - 0.10 * math.sin(abs(az)) ** 8


def build_hair(name, spec, rig, coll):
    style = spec.get("style", "crop")
    if style == "bald":
        return []
    color = spec.get("color", "#2a1d16")
    mat = M.hair(f"CS_Hair_{name}", color)
    rng = random.Random(zlib.crc32(name.encode()))
    out = []
    lift = {"crop": 1.055, "curly": 1.06, "bun": 1.03, "long": 1.04}[style]
    cap = G.sphere(f"{name}_hair", B.HEAD_R, loc=B.HEAD_C, scale=B.HEAD_SQUASH, mat=mat, collection=coll,
                   segs=48, rings=24)
    me = cap.data
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    kill = []
    for vtx in bm.verts:
        d = vtx.co.normalized()
        az = math.atan2(d.x, -d.y)
        el = math.asin(max(-1, min(1, d.z)))
        edge = _hairline(az) + {"bun": 0.04, "crop": 0.07}.get(style, 0.0)
        if el < edge:
            kill.append(vtx)
        else:  # volume: fuller at the crown, tighter at the hairline
            crown = max(0.0, el - edge)
            vtx.co *= lift + 0.03 * min(1.0, crown * 1.4) + rng.uniform(-0.004, 0.004)
    bmesh.ops.delete(bm, geom=kill, context="VERTS")
    bm.to_mesh(me)
    bm.free()
    sol = cap.modifiers.new("Thickness", "SOLIDIFY")
    sol.thickness, sol.offset = 0.018, -1.0
    G.subsurf(cap, 2, 2)
    G.parent_keep(cap, rig, "head")
    out.append(cap)
    if style == "crop":  # swept fringe over the forehead
        for i, az in enumerate((-0.35, -0.12, 0.1, 0.3)):
            el = _hairline(az) + 0.13
            base = B.HEAD_C + E._dir(az, el + 0.12) * B.HEAD_R * 1.06
            tip = B.HEAD_C + E._dir(az + 0.22, el - 0.04) * B.HEAD_R * 1.075
            mid = base.lerp(tip, 0.5) + E._dir(az + 0.1, el) * 0.012
            v, f, _, _ = G.loft([{"p": tuple(base), "r": (0.022, 0.012)}, {"p": tuple(mid), "r": (0.018, 0.010)},
                                 {"p": tuple(tip), "r": (0.004, 0.003)}], sides=10, per_seg=3,
                                front=tuple(E._dir(az, el)))
            mb = G.MeshBuilder()
            mb.add(v, f)
            lock = mb.object(f"{name}_lock", [mat], coll)
            G.subsurf(lock, 1, 2)
            G.parent_keep(lock, rig, "head")
            out.append(lock)
    if style == "curly":  # clustered curls over the cap
        n = 140
        for i in range(n):  # fibonacci sphere sample
            z = 1 - 2 * (i + 0.5) / n
            r = math.sqrt(1 - z * z)
            phi = i * 2.39996
            d = Vector((r * math.cos(phi), r * math.sin(phi), z))
            az, el = math.atan2(d.x, -d.y), math.asin(z)
            if el < _hairline(az) + 0.05:
                continue
            c = G.sphere(f"{name}_curl", 1.0, mat=mat, collection=coll, segs=10, rings=6)
            s = rng.uniform(0.026, 0.038)
            c.location = B.HEAD_C + d * B.HEAD_R * (lift + 0.035)
            c.scale = (s, s, s * 0.85)
            c.rotation_euler = (rng.uniform(0, 3), rng.uniform(0, 3), rng.uniform(0, 3))
            out.append(c)
        curls = [o for o in out if o.name.startswith(f"{name}_curl")]
        with bpy.context.temp_override(active_object=curls[0], selected_editable_objects=curls):
            bpy.ops.object.join()
        cl = curls[0]
        out = [o for o in out if o not in curls[1:]]
        G.subsurf(cl, 1, 1)
        G.parent_keep(cl, rig, "head")
    if style == "bun":
        d = E._dir(math.pi, 0.75)
        bun = G.sphere(f"{name}_bun", 0.068, loc=B.HEAD_C + d * B.HEAD_R * 1.12, scale=(1, 0.9, 0.85), mat=mat,
                       collection=coll)
        G.subsurf(bun, 1, 1)
        G.parent_keep(bun, rig, "head")
        tie = M.paint("CS_HairTie", spec.get("tie", "mustard"), rough=0.5)
        band = G.cylinder(f"{name}_tie", 0.04, 0.018, loc=B.HEAD_C + d * B.HEAD_R * 1.0, mat=tie,
                          collection=coll, sides=20)
        band.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
        G.parent_keep(band, rig, "head")
        out += [bun, band]
    if style == "long":  # back curtain to the shoulder blades
        pts = [(0, 0.10, 1.80), (0, 0.17, 1.70), (0, 0.17, 1.58), (0, 0.15, 1.44), (0, 0.14, 1.36)]
        rr = [(0.15, 0.05), (0.165, 0.045), (0.16, 0.04), (0.15, 0.03), (0.14, 0.02)]
        v, f, w, _ = G.loft([{"p": p, "r": r} for p, r in zip(pts, rr)], sides=20, per_seg=4,
                            front=(0, 1, 0), bones=["head", "head", "neck", "chest"], blend=0.08)
        mb = G.MeshBuilder()
        mb.add(v, f, w)
        back = mb.object(f"{name}_hair_back", [mat], coll)
        R.skin_to(back, rig)
        G.subsurf(back, 1, 2)
        out.append(back)
    return out


# ----------------------------------------------------------------- accessories
def build_accessories(name, items, rig, coll):
    out = []
    if "glasses" in items:
        frame = M.paint("CS_GlassesFrame", "#1d1d22", rough=0.3, var=0.0, coat=0.6)
        for side in (1, -1):
            m = E._frame_at(side * 0.36, 0.08) @ Matrix.Translation((0, 0.022, 0))
            ring = bpy.data.objects.new(f"{name}_lens_rim", _ring_mesh(0.030, 0.026, 0.004))
            coll.objects.link(ring)
            ring.data.materials.append(frame)
            ring.matrix_world = m
            G.parent_keep(ring, rig, "head")
            out.append(ring)
            arm_p = B.HEAD_C + E._dir(side * 1.25, 0.10) * (B.HEAD_R + 0.006)
            front_p = (m @ Vector((-side * 0.032, 0, 0)))
            v, f, _, _ = G.loft([{"p": tuple(front_p), "r": (0.0035, 0.002)},
                                 {"p": tuple(arm_p), "r": (0.0035, 0.002)}], sides=6, per_seg=4,
                                front=(0, 0, 1))
            mb = G.MeshBuilder()
            mb.add(v, f)
            tmp = mb.object(f"{name}_temple", [frame], coll)
            G.parent_keep(tmp, rig, "head")
            out.append(tmp)
        a = E._frame_at(0.12, 0.13) @ Vector((0, 0.024, 0))
        b = E._frame_at(-0.12, 0.13) @ Vector((0, 0.024, 0))
        mid = (a + b) / 2 + Vector((0, -0.006, 0.004))
        v, f, _, _ = G.loft([{"p": tuple(a), "r": (0.003, 0.002)}, {"p": tuple(mid), "r": (0.003, 0.002)},
                             {"p": tuple(b), "r": (0.003, 0.002)}], sides=6, per_seg=3, front=(0, 0, 1))
        mb = G.MeshBuilder()
        mb.add(v, f)
        br = mb.object(f"{name}_bridge", [frame], coll)
        G.parent_keep(br, rig, "head")
        out.append(br)
    if "watch" in items:
        strap = M.paint("CS_WatchStrap", "#2a2522", rough=0.5)
        face = M.metal("CS_WatchCase", "#cfcfd2", rough=0.2)
        p = B.mirror(B.WRIST - 0.03 * B.D_ARM, 1)
        st = G.cylinder(f"{name}_watch_strap", 0.031, 0.018, loc=p, mat=strap, collection=coll, sides=20)
        st.rotation_euler = B.D_ARM.to_track_quat("Z", "Y").to_euler()
        G.parent_keep(st, rig, "forearm.L")
        cs = G.cylinder(f"{name}_watch_face", 0.015, 0.008, mat=face, collection=coll, sides=20,
                        loc=p + Vector((0.0, 0.0, 0.0)) - B.PALM_N * 0.026)
        cs.rotation_euler = (-B.PALM_N).to_track_quat("Z", "Y").to_euler()
        G.parent_keep(cs, rig, "forearm.L")
        out += [st, cs]
    return out


def _ring_mesh(rx, rz, r, n=24, m=6):
    import bmesh
    bm = bmesh.new()
    rings = []
    for i in range(n):
        t = 2 * math.pi * i / n
        c = Vector((rx * math.cos(t), 0, rz * math.sin(t)))
        rad = Vector((math.cos(t), 0, math.sin(t)))
        ring = []
        for j in range(m):
            u = 2 * math.pi * j / m
            ring.append(bm.verts.new(c + rad * (r * math.cos(u)) + Vector((0, r * math.sin(u), 0))))
        rings.append(ring)
    for i in range(n):
        a, b = rings[i], rings[(i + 1) % n]
        for j in range(m):
            bm.faces.new((a[j], a[(j + 1) % m], b[(j + 1) % m], b[j]))
    me = bpy.data.meshes.new("rim")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return me


# ----------------------------------------------------------------- assembly
def build_character(char_id, data, coll_parent=None):
    """Build one cast member from its JSON data. Returns {'rig', 'body', 'head', 'mouth', ...}."""
    coll = G.collection(f"CH_{char_id}", coll_parent)
    skin = M.skin(f"CS_Skin_{char_id}", data.get("skin", "#c98d6a"))
    rig = R.build_armature(char_id, coll)
    rig["cs_character"] = char_id
    body = R.build_body(char_id, rig, skin, coll)
    hair = data.get("hair", {})
    brow = data.get("brow_color") or _darken(hair.get("color", "#2a1d16"), 0.7)
    head, mouth = E.build_head(char_id, rig, skin, brow, coll)
    top, cov_t, top_x = build_top(char_id, data.get("top", {}), rig, coll)
    bottom, cov_b, bot_x = build_bottom(char_id, data.get("bottom", {}), rig, coll,
                                        tucked=data.get("top", {}).get("style") == "collared")
    shoes = build_shoes(char_id, data.get("shoes", {}), rig, coll)
    hair_obs = build_hair(char_id, hair, rig, coll)
    acc = build_accessories(char_id, data.get("accessories", []), rig, coll)
    _mask(body, cov_t | cov_b)
    E.apply(rig, "neutral")
    return {"rig": rig, "body": body, "head": head, "mouth": mouth, "collection": coll,
            "parts": [top, bottom, *top_x, *bot_x, *shoes, *hair_obs, *acc]}


def _mask(body, regions):
    hidden = body.vertex_groups.new(name="hidden_under_clothes")
    idx = set()
    for g in body.vertex_groups:
        if g.name.startswith("region:") and g.name[7:] in regions:
            gi = g.index
            idx |= {v.index for v in body.data.vertices if any(e.group == gi for e in v.groups)}
    hidden.add(sorted(idx), 1.0, "REPLACE")
    m = body.modifiers.new("HideUnderClothes", "MASK")
    m.vertex_group, m.invert_vertex_group = hidden.name, True
    body.modifiers.move(len(body.modifiers) - 1, 0)


def _darken(c, k):
    r = M.rgba(c)
    lin = [v * k for v in r[:3]]
    srgb = [12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055 for v in lin]
    return "#" + "".join(f"{int(max(0, min(1, v)) * 255):02x}" for v in srgb)
