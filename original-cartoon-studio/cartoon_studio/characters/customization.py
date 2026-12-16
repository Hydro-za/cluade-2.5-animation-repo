"""Data-driven cast (bpy): one skeleton + rig, varied by body type, height, head and limb
colour, hair, clothing, shoes and accessories from assets/characters/<id>.json.

3D stick-figure design: the torso is the shirt (a closed capsule), limbs are thick tubes,
the head a perfect sphere. Garments are lofted from the same chains as the limbs with ease,
so they fit every body type; stick regions under a garment are masked out. Every visible
part gets an ink outline (inverted hull) so the cast reads as drawn.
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

TOP_STYLES = ("tee", "longsleeve", "hoodie", "shirt", "suit", "uniform")
BOTTOM_STYLES = ("trousers", "jeans", "shorts", "skirt", "none")
HAIR_STYLES = ("crop", "curly", "bun", "long", "tuft", "slick", "bald")
ACCESSORIES = ("glasses", "watch", "cap", "boater", "fedora", "flat_cap", "cloche", "police_cap", "moustache")
K = B.HEAD_R / 0.165  # hair/accessory sizes were designed on a 0.165 m head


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
    sol.thickness, sol.offset, sol.use_even_offset = thickness, 1.0, False  # even offset spikes on deformed cap tips
    sol.material_offset_rim = 0
    R.skin_to(ob, rig)
    ob.modifiers.move(len(ob.modifiers) - 1, 0)  # armature before solidify
    G.subsurf(ob, 1, 2)
    return ob


# ----------------------------------------------------------------- garments
def _top_mat(name, spec, style):
    color = spec.get("color", "teal")
    if spec.get("pattern") == "stripes":
        return M.stripes(f"CS_Top_{name}", color, spec.get("stripe", "cream"), width=spec.get("stripe_width", 0.045),
                         axis="Z", rough=0.8)
    return M.fabric(f"CS_Top_{name}", color, weave=520 if style != "hoodie" else 300,
                    sheen=0.4 if style == "hoodie" else 0.3)


def build_top(name, spec, rig, coll, body="average"):
    """The torso IS the top: a closed rounded capsule, plus sleeves over the stick arms."""
    style = spec.get("style", "tee")
    mat = _top_mat(name, spec, style)
    trim = M.fabric(f"CS_TopTrim_{name}", spec.get("trim", spec.get("color", "teal")), weave=900)
    mb = G.MeshBuilder()
    _shell(mb, B.torso(body), 0, cap_start=True, cap_end=True, wobble=_folds(0.012, 5, 9, seed=1), sides=28)
    covered = {"torso"}
    cuffs = []
    ls = B.limb_scale(body)
    for side in (1, -1):
        a = B.arm(side, body)
        if style in ("tee", "shirt"):
            sl = _ease(_cut(a, 2, 0.6), 0.02 * ls, 0.02 * ls, grow=0.006)
            covered.add("upper_arm_a")
            wob = _folds(0.04, 3, 25, seed=2 + side)
        else:
            sl = _ease(_cut(a, 4, 0.9), 0.017 * ls, 0.017 * ls)
            covered |= {"upper_arm_a", "upper_arm_b", "forearm"}
            wob = _folds(0.04, 3, 20, bunch_at=_arc_to(a, 3), bunch=0.08, seed=3 + side)
        _shell(mb, sl, 0, cap_start=True, wobble=wob)
        cuffs.append(_end_band(f"{name}_cuff", sl, 0.035 if style in ("tee", "shirt") else 0.03,
                               trim if style not in ("tee", "shirt") else mat, rig, coll))
    ob = _cloth_object(mb, f"{name}_top", [mat, trim], rig, coll, thickness=0.004)
    extras = cuffs
    if style == "hoodie":
        extras += _hoodie_extras(name, mat, trim, rig, coll, body)
    if style == "shirt":
        extras += _collar_extras(name, mat, rig, coll, body)
    if style == "suit":
        extras += _suit_extras(name, spec, rig, coll, body)
    if style == "uniform":
        extras += _uniform_extras(name, spec, rig, coll, body)
    return ob, covered, extras


def _front_y(body, z):
    """Front surface y of the torso capsule at height z (for things stuck on the chest)."""
    nodes = B.torso(body)["nodes"]
    for a, b in zip(nodes, nodes[1:]):
        if a["p"][2] <= z <= b["p"][2]:
            t = (z - a["p"][2]) / (b["p"][2] - a["p"][2])
            return -(a["r"][1] + (b["r"][1] - a["r"][1]) * t)
    return -nodes[-1]["r"][1]


def _end_band(name, chain, length, mat, rig, coll, extra=0.005):
    """Hem / cuff: a short proud band at the open end of a sleeve or trouser leg, built as its own
    piece so it gets its own ink line (reads as a sewn edge, like a drawn garment)."""
    n = chain["nodes"]
    a, b = Vector(n[-2]["p"]), Vector(n[-1]["p"])
    r = (n[-1]["r"][0] + extra, n[-1]["r"][1] + extra)
    band = {"nodes": [dict(n[-1], p=tuple(b + (a - b).normalized() * length), r=r), dict(n[-1], r=r)],
            "bones": [chain["bones"][-1]], "front": chain["front"]}
    mb = G.MeshBuilder()
    _shell(mb, band, 0, per_seg=2)
    return _cloth_object(mb, name, [mat], rig, coll, thickness=0.003)


def _torso_band(name, body, z0, z1, mat, rig, coll, ease=0.009):
    """A full ring around the torso (hem, waistband, belt) with its own ink line."""
    return _front_panel(name, body, z0, z1, lambda x, z: True, mat, rig, coll, ease=ease, front_only=False)


def _front_panel(name, body, zmin, zmax, keep, mat, rig, coll, ease=0.006, bones=("pelvis", "spine", "chest"),
                 front_only=True):
    """A garment panel lying on the torso front: faces of an eased torso copy where keep(x, z)."""
    t = B.torso(body, ease=ease)
    pn = [n for n in t["nodes"] if zmin - 0.13 <= n["p"][2] <= zmax + 0.13]
    v, f, w, _ = G.loft(pn, sides=240, per_seg=28, front=(0, -1, 0), bones=list(bones)[:len(pn) - 1] or ["spine"],  # dense: filtered edges stay smooth
                        blend=0.05, cap_start=False, cap_end=False)
    f = [q for q in f if all((not front_only or v[i][1] < -0.03) and zmin <= v[i][2] <= zmax and keep(v[i][0], v[i][2])
                             for i in q)]
    mb = G.MeshBuilder()
    mb.add(v, f, w, 0)
    return _cloth_object(mb, name, [mat], rig, coll, thickness=0.003)


def _suit_extras(name, spec, rig, coll, body):
    """Jacket look on the capsule: white shirt V, lapel edges, tie, two buttons."""
    top = B.TORSO_TOP + 0.04
    v_bot = 0.84
    shirt = M.fabric(f"CS_SuitShirt_{name}", spec.get("shirt", "#f1ede4"), weave=900)
    tie = M.fabric(f"CS_Tie_{name}", spec.get("tie", "#8c2f2a"), weave=900, sheen=0.5)
    half = lambda z: 0.085 * (z - v_bot) / (top - v_bot)  # V half-width at height z
    out = [_front_panel(f"{name}_shirtv", body, v_bot, top, lambda x, z: abs(x) < half(z) + 0.004, shirt, rig, coll,
                        ease=0.005)]
    out.append(_front_panel(f"{name}_tie", body, v_bot + 0.01, top - 0.01,
                            lambda x, z: abs(x) < (0.014 if z > top - 0.06 else 0.024 - 0.012 * (z - v_bot) / (top - v_bot)),
                            tie, rig, coll, ease=0.009))
    lap = M.fabric(f"CS_Top_{name}", spec.get("color", "charcoal"))  # same cached cloth as the jacket
    out.append(_front_panel(f"{name}_lapels", body, v_bot - 0.02, top + 0.02,
                            lambda x, z: half(z) - 0.002 < abs(x) < half(z) + 0.045, lap, rig, coll, ease=0.011))
    btn = M.paint("CS_SuitButton", "#1b161e", rough=0.3, var=0.0)
    for z in (0.80, 0.72):
        b = G.cylinder(f"{name}_button", 0.010, 0.006, loc=(0, _front_y(body, z) - 0.011, z), mat=btn, sides=12,
                       rot=(math.radians(90), 0, 0), collection=coll)
        G.parent_keep(b, rig, "spine")
        out.append(b)
    return out


def _uniform_extras(name, spec, rig, coll, body):
    """Police tunic: brass button placket, dark belt, collar."""
    out = _collar_extras(name, M.fabric(f"CS_Top_{name}", spec.get("color", "navy")), rig, coll, body)
    brass = M.metal("CS_Brass", "#c9a54a", rough=0.3)
    for o in out:
        if "button" in o.name:
            o.data.materials.clear()
            o.data.materials.append(brass)
    belt = M.paint("CS_Belt", "#1d1a1a", rough=0.45, var=0.03)
    out.append(_front_panel(f"{name}_belt", body, 0.70, 0.75, lambda x, z: True, belt, rig, coll, ease=0.008))
    return out


def _hoodie_extras(name, mat, trim, rig, coll, body):
    """Hood lying on the back of the neck, kangaroo pocket, drawstrings."""
    out = []
    top = B.TORSO_TOP
    rs = B.BODY_TYPES[body][0][-1]
    pts = [(-rs * 0.62, 0.02, top + 0.02), (-rs * 0.66, 0.10, top + 0.05), (0.0, 0.15, top + 0.08),
           (rs * 0.66, 0.10, top + 0.05), (rs * 0.62, 0.02, top + 0.02)]
    mb = G.MeshBuilder()
    hood = {"nodes": [{"p": p, "r": (0.045, 0.03)} for p in pts], "bones": ["chest"] * 4, "front": (0, 0, 1)}
    _shell(mb, hood, 0, cap_start=True, cap_end=True, sides=14)
    hood_ob = mb.object(f"{name}_hood", [mat], coll)
    G.subsurf(hood_ob, 1, 2)
    G.parent_keep(hood_ob, rig, "chest")
    out.append(hood_ob)
    # pocket: a slightly proud panel on the belly, cut from an eased copy of the torso
    t = B.torso(body, ease=0.007)
    pn = [n for n in t["nodes"] if 0.70 <= n["p"][2] <= 0.90] or t["nodes"][1:3]
    v, f, w, _ = G.loft(pn, sides=40, per_seg=4, front=(0, -1, 0), bones=["pelvis", "spine"][:len(pn) - 1],
                        blend=0.05, cap_start=False, cap_end=False)
    lim = 0.55 * B.BODY_TYPES[body][0][1]
    f = [q for q in f if all(v[i][1] < -0.04 and abs(v[i][0]) < lim for i in q)]
    mbp = G.MeshBuilder()
    mbp.add(v, f, w, 0)
    out.append(_cloth_object(mbp, f"{name}_pocket", [mat], rig, coll, thickness=0.004))
    for sx in (-0.035, 0.035):
        z = top - 0.05
        s = G.cylinder(f"{name}_string", 0.005, 0.14, loc=(sx, _front_y(body, z) - 0.008, z - 0.07), mat=trim,
                       sides=8, collection=coll)
        G.parent_keep(s, rig, "chest")
        out.append(s)
    return out


def _collar_extras(name, mat, rig, coll, body):
    """Shirt collar points and a button placket down the capsule front."""
    out = []
    top = B.TORSO_TOP + 0.05
    for side in (1, -1):
        c = G.box(f"{name}_collar", (0.075, 0.01, 0.045), loc=(side * 0.045, -0.045, top), mat=mat,
                  bevel_w=0.008, collection=coll, rot=(math.radians(55), 0, side * math.radians(-32)))
        G.parent_keep(c, rig, "chest")
        out.append(c)
    btn = M.paint("CS_Button", "#ece6d8", rough=0.3, var=0.0)
    for z in (1.04, 0.94, 0.84, 0.74):
        b = G.cylinder(f"{name}_button", 0.009, 0.005, loc=(0, _front_y(body, z) - 0.009, z), mat=btn, sides=12,
                       rot=(math.radians(90), 0, 0), collection=coll)
        G.parent_keep(b, rig, "chest" if z > 0.94 else "spine")
        out.append(b)
    return out


def build_bottom(name, spec, rig, coll, body="average"):
    """Legwear over the stick legs: trousers, shorts or a skirt; 'none' leaves bare stick legs."""
    style = spec.get("style", "trousers")
    if style == "none":
        return None, set(), []
    color = spec.get("color", "navy" if style != "jeans" else "#3c5a80")
    mat = M.fabric(f"CS_Bottom_{name}", color, weave=380 if style == "jeans" else 600, sheen=0.2)
    mb = G.MeshBuilder()
    ls = B.limb_scale(body)
    covered = set()
    hems = []
    if style == "skirt":
        rs, rf, _ = B.BODY_TYPES[body]
        nodes = [{"p": (0, 0, 0.76), "r": (rs[0] + 0.004, rf[0] + 0.004)},
                 {"p": (0, -0.01, 0.56), "r": (rs[0] + 0.05, rf[0] + 0.045)},
                 {"p": (0, -0.02, 0.44), "r": (rs[0] + 0.085, rf[0] + 0.07)}]
        sk = {"nodes": nodes, "bones": ["pelvis", "pelvis"], "front": (0, -1, 0)}
        _shell(mb, sk, 0, cap_start=False, cap_end=False, wobble=_folds(0.05, 7, 0, seed=9), sides=32)
        covered.add("thigh_a")
    else:
        for side in (1, -1):
            leg = B.leg(side, body)
            if style == "shorts":
                l2 = _ease(_cut(leg, 2, 0.6), 0.018 * ls, 0.018 * ls, grow=0.006)
                # keep the stick thigh under the shorts: the leg stays one piece through the knee
                # when it bends (masking thigh_b left the shin floating off the cuff when seated)
                covered |= {"thigh_a"}
                wob = _folds(0.03, 3, 18, seed=5 + side)
            else:
                l2 = _ease(leg, 0.020 * ls, 0.020 * ls, grow=0.008)
                l2["nodes"][-1]["p"] = tuple(Vector(l2["nodes"][-1]["p"]) + Vector((0, 0.0, 0.025)))
                covered |= {"thigh_a", "thigh_b", "shin"}
                wob = _folds(0.03, 3, 14, bunch_at=_arc_to(leg, 4), bunch=0.05, seed=7 + side)
            _shell(mb, l2, 0, cap_start=True, wobble=wob)
            hems.append(_end_band(f"{name}_hem", l2, 0.04 if style == "shorts" else 0.035, mat, rig, coll))
    ob = _cloth_object(mb, f"{name}_bottom", [mat], rig, coll, thickness=0.004)
    return ob, covered, hems


def build_shoes(name, spec, rig, coll):
    """Chunky rounded cartoon shoes with a contrasting sole."""
    upper = M.paint(f"CS_ShoeUpper_{name}", spec.get("color", "charcoal"), rough=0.55, var=0.04)
    sole = M.rubber(f"CS_ShoeSole_{name}", spec.get("sole", "#f1eee6"))
    out = []

    def flat_bottom(th, sec):
        s_ = math.sin(th)
        return 1.0 if s_ >= 0 else 1.0 - 0.45 * s_ * s_

    for side in (1, -1):
        s = "L" if side > 0 else "R"
        x = B.ANKLE.x * side
        pts = [((0.065, 0.060), (0.028, 0.034)), ((0.045, 0.058), (0.044, 0.050)),
               ((-0.010, 0.052), (0.048, 0.046)), ((-0.075, 0.045), (0.052, 0.040)),
               ((-0.125, 0.040), (0.046, 0.032)), ((-0.155, 0.040), (0.026, 0.022))]
        nodes = [{"p": (x, y, z), "r": r} for (y, z), r in pts]
        v, f, _, _ = G.loft(nodes, sides=20, per_seg=4, front=(0, 0, 1), profile=flat_bottom)
        mb = G.MeshBuilder()
        mb.add(v, f, None, 0)
        sole_nodes = [{"p": (x, y - (0.006 if i == len(pts) - 1 else 0), 0.015), "r": (r[0] + 0.006, 0.015)}
                      for i, ((y, z), r) in enumerate(pts)]
        sole_nodes[0]["p"] = (x, 0.072, 0.015)
        v2, f2, _, _ = G.loft(sole_nodes, sides=16, per_seg=3, front=(0, 0, 1),
                              profile=lambda th, sec: 1.0 if abs(math.sin(th)) < 0.5 else 0.75)
        mb.add(v2, f2, None, 1)
        ob = mb.object(f"{name}_shoe.{s}", [upper, sole], coll)
        G.subsurf(ob, 1, 2)
        G.parent_keep(ob, rig, f"foot.{s}")
        out.append(ob)
    return out


# ----------------------------------------------------------------- hair
def _hairline(az):
    """Elevation (rad) of the hairline at azimuth az (0 = forehead)."""
    front = (1 + math.cos(az)) / 2
    return -0.40 + 0.84 * front ** 1.6 - 0.10 * math.sin(abs(az)) ** 8


def build_hair(name, spec, rig, coll, under_cap=False):
    style = spec.get("style", "crop")
    if style == "bald":
        return []
    color = spec.get("color", "#2a1d16")
    mat = M.hair(f"CS_Hair_{name}", color)
    rng = random.Random(zlib.crc32(name.encode()))
    out = []
    lift = {"crop": 1.05, "curly": 1.05, "bun": 1.03, "long": 1.04, "tuft": 1.02, "slick": 1.025}[style]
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
        edge = _hairline(az) + {"bun": 0.04, "crop": 0.07, "slick": 0.12}.get(style, 0.0)
        if el < edge:
            kill.append(vtx)
        else:  # volume: fuller at the crown, tighter at the hairline
            crown = max(0.0, el - edge)
            vtx.co *= lift + (0.012 if style == "slick" else 0.03) * min(1.0, crown * 1.4) + rng.uniform(-0.004, 0.004) * (style != "slick")
    bmesh.ops.delete(bm, geom=kill, context="VERTS")
    for vtx in bm.verts:  # snap the stair-stepped cut onto the curve: a clean drawn hairline
        if vtx.is_boundary:
            d = vtx.co.normalized()
            az = math.atan2(d.x, -d.y)
            e = _hairline(az) + {"bun": 0.04, "crop": 0.07, "slick": 0.12}.get(style, 0.0)
            vtx.co = Vector((math.sin(az) * math.cos(e), -math.cos(az) * math.cos(e), math.sin(e))) * vtx.co.length
    bm.to_mesh(me)
    bm.free()
    sol = cap.modifiers.new("Thickness", "SOLIDIFY")
    sol.thickness, sol.offset = 0.018 * K, -1.0
    G.subsurf(cap, 2, 2)
    G.parent_keep(cap, rig, "head")
    out.append(cap)
    if style == "crop" and not under_cap:  # swept fringe over the forehead
        for i, az in enumerate((-0.35, -0.12, 0.1, 0.3)):
            el = _hairline(az) + 0.13
            base = B.HEAD_C + E._dir(az, el + 0.12) * B.HEAD_R * 1.06
            tip = B.HEAD_C + E._dir(az + 0.22, el - 0.04) * B.HEAD_R * 1.075
            mid = base.lerp(tip, 0.5) + E._dir(az + 0.1, el) * 0.012 * K
            v, f, _, _ = G.loft([{"p": tuple(base), "r": (0.022 * K, 0.012 * K)},
                                 {"p": tuple(mid), "r": (0.018 * K, 0.010 * K)},
                                 {"p": tuple(tip), "r": (0.004 * K, 0.003 * K)}], sides=10, per_seg=3,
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
            s = rng.uniform(0.026, 0.038) * K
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
        bun = G.sphere(f"{name}_bun", 0.068 * K, loc=B.HEAD_C + d * B.HEAD_R * 1.12, scale=(1, 0.9, 0.85), mat=mat,
                       collection=coll)
        G.subsurf(bun, 1, 1)
        G.parent_keep(bun, rig, "head")
        tie = M.paint("CS_HairTie", spec.get("tie", "mustard"), rough=0.5)
        band = G.cylinder(f"{name}_tie", 0.04 * K, 0.018 * K, loc=B.HEAD_C + d * B.HEAD_R * 1.0, mat=tie,
                          collection=coll, sides=20)
        band.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
        G.parent_keep(band, rig, "head")
        out += [bun, band]
    if style == "long":  # back curtain to the shoulder blades
        c = B.HEAD_C
        pts = [(0, 0.10 * K, c.z + 0.105 * K), (0, 0.17 * K, c.z + 0.005 * K), (0, 0.17 * K, c.z - 0.115 * K),
               (0, 0.14 * K, c.z - 0.22 * K), (0, 0.12 * K, c.z - 0.28 * K)]
        rr = [(0.15 * K, 0.05 * K), (0.165 * K, 0.045 * K), (0.16 * K, 0.04 * K), (0.15 * K, 0.03 * K),
              (0.13 * K, 0.02 * K)]
        v, f, w, _ = G.loft([{"p": p, "r": r} for p, r in zip(pts, rr)], sides=20, per_seg=4,
                            front=(0, 1, 0), bones=["head", "head", "neck", "chest"], blend=0.08)
        mb = G.MeshBuilder()
        mb.add(v, f, w)
        back = mb.object(f"{name}_hair_back", [mat], coll)
        R.skin_to(back, rig)
        G.subsurf(back, 1, 2)
        out.append(back)
    if style == "tuft":  # a few springy spikes at the crown
        for i, (az, el, ln) in enumerate(((0.0, 1.15, 0.13), (0.55, 1.05, 0.11), (-0.55, 1.05, 0.11),
                                          (2.6, 1.0, 0.10), (-2.6, 1.0, 0.10))):
            d = E._dir(az, el)
            base = B.HEAD_C + d * B.HEAD_R * 0.97
            tip = base + (d + Vector((0, 0.35, 0.6))).normalized() * ln
            mid = base.lerp(tip, 0.5) + Vector((0, -0.015, 0.01))
            v, f, _, _ = G.loft([{"p": tuple(base), "r": (0.034, 0.026)}, {"p": tuple(mid), "r": (0.02, 0.016)},
                                 {"p": tuple(tip), "r": (0.004, 0.004)}], sides=10, per_seg=3, front=(0, -1, 0))
            mb = G.MeshBuilder()
            mb.add(v, f)
            sp = mb.object(f"{name}_tuft", [mat], coll)
            G.subsurf(sp, 1, 2)
            G.parent_keep(sp, rig, "head")
            out.append(sp)
    return out


# ----------------------------------------------------------------- accessories
def build_accessories(name, items_in, rig, coll):
    out = []
    items = list(items_in) + [it["name"] for it in items_in if isinstance(it, dict)]
    if "glasses" in items:
        frame = M.paint("CS_GlassesFrame", "#1d1d22", rough=0.3, var=0.0, coat=0.6)
        for side in (1, -1):
            m = E._frame_at(side * E.EYE_AZ, E.EYE_EL) @ Matrix.Translation((0, 0.024, 0))
            ring = bpy.data.objects.new(f"{name}_lens_rim", _ring_mesh(0.040, 0.036, 0.0055))
            coll.objects.link(ring)
            ring.data.materials.append(frame)
            ring.matrix_world = m
            G.parent_keep(ring, rig, "head")
            out.append(ring)
            arm_p = B.HEAD_C + E._dir(side * 1.25, E.EYE_EL + 0.02) * (B.HEAD_R + 0.006)
            front_p = (m @ Vector((-side * 0.042, 0, 0)))
            v, f, _, _ = G.loft([{"p": tuple(front_p), "r": (0.005, 0.003)},
                                 {"p": tuple(arm_p), "r": (0.005, 0.003)}], sides=6, per_seg=4,
                                front=(0, 0, 1))
            mb = G.MeshBuilder()
            mb.add(v, f)
            tmp = mb.object(f"{name}_temple", [frame], coll)
            G.parent_keep(tmp, rig, "head")
            out.append(tmp)
        a = E._frame_at(0.085, E.EYE_EL + 0.04) @ Vector((0, 0.026, 0))
        b = E._frame_at(-0.085, E.EYE_EL + 0.04) @ Vector((0, 0.026, 0))
        mid = (a + b) / 2 + Vector((0, -0.006, 0.004))
        v, f, _, _ = G.loft([{"p": tuple(a), "r": (0.0045, 0.003)}, {"p": tuple(mid), "r": (0.0045, 0.003)},
                             {"p": tuple(b), "r": (0.0045, 0.003)}], sides=6, per_seg=3, front=(0, 0, 1))
        mb = G.MeshBuilder()
        mb.add(v, f)
        br = mb.object(f"{name}_bridge", [frame], coll)
        G.parent_keep(br, rig, "head")
        out.append(br)
    if "watch" in items:
        strap = M.paint("CS_WatchStrap", "#2a2522", rough=0.5)
        face = M.metal("CS_WatchCase", "#cfcfd2", rough=0.2)
        p = B.mirror(B.WRIST - 0.03 * B.D_ARM, 1)
        st = G.cylinder(f"{name}_watch_strap", 0.034, 0.02, loc=p, mat=strap, collection=coll, sides=20)
        st.rotation_euler = B.D_ARM.to_track_quat("Z", "Y").to_euler()
        G.parent_keep(st, rig, "forearm.L")
        cs = G.cylinder(f"{name}_watch_face", 0.017, 0.009, mat=face, collection=coll, sides=20,
                        loc=p - B.PALM_N * 0.034)
        cs.rotation_euler = (-B.PALM_N).to_track_quat("Z", "Y").to_euler()
        G.parent_keep(cs, rig, "forearm.L")
        out += [st, cs]
    for kind in ("boater", "fedora", "flat_cap", "cloche", "police_cap"):
        if kind in items:
            out += _hat(name, kind, items_color(items, kind, HAT_COLORS[kind]), rig, coll)
    if "moustache" in items:
        out.append(_moustache(name, items_color(items, "moustache", "#1b161e"), rig, coll))
    if "cap" in items:  # baseball cap: crown over the hair, brim forward
        cap_mat = M.fabric(f"CS_Cap_{name}", items_color(items, "cap", "#c2452d"), weave=700)
        import bmesh
        crown = G.sphere(f"{name}_cap", B.HEAD_R * 1.085, loc=B.HEAD_C, mat=cap_mat, collection=coll,
                         segs=40, rings=20)
        bm = bmesh.new()
        bm.from_mesh(crown.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.normalized().z < 0.30], context="VERTS")
        bm.to_mesh(crown.data)
        bm.free()
        sol = crown.modifiers.new("Thickness", "SOLIDIFY")
        sol.thickness = 0.012
        G.subsurf(crown, 1, 2)
        G.parent_keep(crown, rig, "head")
        d = E._dir(0.0, 0.30)
        brim = G.cylinder(f"{name}_brim", 0.15, 0.012, mat=cap_mat, collection=coll, sides=32,
                          loc=B.HEAD_C + d * B.HEAD_R * 1.06 + Vector((0, -0.075, -0.012)))
        brim.scale = (1.0, 0.62, 1.0)
        brim.rotation_euler = (math.radians(-10), 0, 0)
        G.bevel(brim, 0.004)
        G.parent_keep(brim, rig, "head")
        out += [crown, brim]
    return out


HAT_COLORS = {"boater": "#e3cf96", "fedora": "#5b4a3c", "flat_cap": "#7a6a55", "cloche": "#8c3f55",
              "police_cap": "#1f2a44"}


def _ink(ob):
    ob["cs_outline"] = "hair"  # build_character outlines tagged accessories
    return ob


def _hat(name, kind, color, rig, coll):
    """Period hats sized to the sphere head. Crowns sit on the skull; brims are flat discs."""
    import bmesh
    felt = M.fabric(f"CS_Hat_{name}_{kind}", color, weave=650, sheen=0.25)
    band = M.fabric(f"CS_HatBand_{name}", "#2a2024" if kind != "boater" else "#2b2f4a", weave=900)
    R, C = B.HEAD_R, B.HEAD_C
    out = []

    def put(ob, bone="head"):
        G.parent_keep(ob, rig, bone)
        out.append(_ink(ob))
        return ob

    if kind in ("boater", "fedora", "police_cap"):
        z0 = C.z + R * {"boater": 0.80, "fedora": 0.74, "police_cap": 0.76}[kind]
        r = {"boater": 0.165, "fedora": 0.168, "police_cap": 0.175}[kind]
        h = {"boater": 0.085, "fedora": 0.13, "police_cap": 0.10}[kind]
        r2 = {"boater": 0.163, "fedora": 0.135, "police_cap": 0.205}[kind]
        crown = put(G.cylinder(f"{name}_{kind}_crown", r, h, loc=(0, 0, z0 + h / 2), mat=felt, sides=40, r2=r2,
                               collection=coll, bevel_w=0.012))
        put(G.cylinder(f"{name}_{kind}_band", r + 0.003, 0.028 if kind != "police_cap" else 0.035,
                       loc=(0, 0, z0 + 0.018), mat=band, sides=40, collection=coll))
        if kind == "police_cap":
            visor = G.cylinder(f"{name}_visor", 0.14, 0.01, mat=M.paint("CS_Visor", "#141216", rough=0.2, coat=0.6),
                               sides=32, collection=coll, loc=(0, -0.13, z0 + 0.005))
            visor.scale = (1.0, 0.55, 1.0)
            visor.rotation_euler = (math.radians(-12), 0, 0)
            put(visor)
            badge = G.cylinder(f"{name}_badge", 0.022, 0.006, mat=M.metal("CS_Brass", "#c9a54a", rough=0.3), sides=6,
                               collection=coll, loc=(0, -(r + 0.01), z0 + 0.06), rot=(math.radians(90), 0, 0))
            G.parent_keep(badge, rig, "head")
            out.append(badge)
        else:
            brim_r = {"boater": 0.27, "fedora": 0.25}[kind]
            brim = put(G.cylinder(f"{name}_{kind}_brim", brim_r, 0.012, loc=(0, 0, z0), mat=felt, sides=48,
                                  collection=coll, bevel_w=0.004))
            if kind == "fedora":
                brim.rotation_euler = (math.radians(-6), 0, 0)
    elif kind in ("flat_cap", "cloche"):
        scale_z = 0.62 if kind == "flat_cap" else 1.0
        cut = 0.30 if kind == "flat_cap" else 0.40
        crown = G.sphere(f"{name}_{kind}_crown", R * 1.09, loc=C, mat=felt, collection=coll, segs=40, rings=20,
                         scale=(1.0, 1.0, scale_z))
        if kind == "flat_cap":
            crown.location.z += R * 0.30
        bm = bmesh.new()
        bm.from_mesh(crown.data)
        lim = -0.55 if kind == "flat_cap" else cut
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.normalized().z < lim], context="VERTS")
        bm.to_mesh(crown.data)
        bm.free()
        sol = crown.modifiers.new("Thickness", "SOLIDIFY")
        sol.thickness = 0.012
        G.subsurf(crown, 1, 2)
        put(crown)
        if kind == "flat_cap":
            d = E._dir(0.0, 0.32)
            peak = G.cylinder(f"{name}_peak", 0.12, 0.012, mat=felt, collection=coll, sides=32,
                              loc=C + d * R * 1.05 + Vector((0, -0.06, -0.01)))
            peak.scale = (1.0, 0.5, 1.0)
            peak.rotation_euler = (math.radians(-14), 0, 0)
            put(peak)
        else:
            zc = C.z + R * cut
            rr = R * 1.09 * math.sqrt(1 - cut * cut)
            put(G.cylinder(f"{name}_cloche_brim", rr + 0.035, 0.018, loc=(0, 0, zc - 0.004), mat=felt, sides=48,
                           collection=coll, r2=rr + 0.004))
            put(G.cylinder(f"{name}_cloche_band", rr + 0.006, 0.026, loc=(0, 0, zc + 0.02), mat=band, sides=48,
                           collection=coll))
    return out


def _moustache(name, color, rig, coll):
    """A drawn-on moustache: a soft ink bar that curls down at the ends, on the face surface."""
    m = E._frame_at(0.0, E.MOUTH_EL + 0.11)
    pts = [(-0.062, 0.004, -0.018), (-0.035, 0.006, -0.002), (0.0, 0.008, 0.002), (0.035, 0.006, -0.002),
           (0.062, 0.004, -0.018)]
    rr = [(0.007, 0.004), (0.014, 0.006), (0.011, 0.006), (0.014, 0.006), (0.007, 0.004)]
    nodes = [{"p": tuple(m @ Vector(p)), "r": r} for p, r in zip(pts, rr)]
    v, f, _, _ = G.loft(nodes, sides=10, per_seg=3, front=tuple(m.to_3x3() @ Vector((0, 1, 0))))
    mb = G.MeshBuilder()
    mb.add(v, f)
    ob = mb.object(f"{name}_moustache", [M.paint(f"CS_Moustache_{name}", color, rough=0.6, var=0.0)], coll)
    G.subsurf(ob, 1, 2)
    G.parent_keep(ob, rig, "head")
    return ob


def items_color(items, key, default):
    """Accessories may be plain names or {'name': ..., 'color': ...} dicts."""
    for it in items:
        if isinstance(it, dict) and it.get("name") == key:
            return it.get("color", default)
    return default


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
FLAT = 0.72  # cartoon flat shading share (owner: the painted 2D-in-3D look); 0 = fully lit
OUTLINE = {"head": 0.016, "body": 0.011, "top": 0.012, "bottom": 0.011, "shoe": 0.009, "hair": 0.012}  # bold even ink


def build_character(char_id, data, coll_parent=None):
    """Build one cast member from its JSON data. Returns {'rig', 'body', 'head', 'mouth', ...}."""
    coll = G.collection(f"CH_{char_id}", coll_parent)
    body_type = data.get("body", "average")
    head_mat = M.paint(f"CS_Head_{char_id}", data.get("head", "#f4f1ea"), rough=0.6, spec=0.35, var=0.02)
    limb_mat = M.paint(f"CS_Limbs_{char_id}", data.get("limbs", "#1b161e"), rough=0.7, spec=0.15, var=0.0)
    ink = M.ink_outline("CS_InkOutline", data.get("ink", "#241c26"))
    rig = R.build_armature(char_id, coll)
    rig["cs_character"] = char_id
    body = R.build_body(char_id, rig, limb_mat, coll, body_type)
    hair = data.get("hair", {})
    head, mouth = E.build_head(char_id, rig, head_mat, data.get("brow_color", "#1b161e"), coll)
    top, cov_t, top_x = build_top(char_id, data.get("top", {}), rig, coll, body_type)
    bottom, cov_b, bot_x = build_bottom(char_id, data.get("bottom", {}), rig, coll, body_type)
    shoes = build_shoes(char_id, data.get("shoes", {}), rig, coll)
    hats = ("cap", "boater", "fedora", "flat_cap", "cloche", "police_cap")
    hair_obs = build_hair(char_id, hair, rig, coll,
                          under_cap=any(h in str(data.get("accessories", [])) for h in hats))
    acc = build_accessories(char_id, data.get("accessories", []), rig, coll)
    top_x += _waist(char_id, data, rig, coll, body_type)
    _hips(top, bottom, data)
    _mask(body, cov_t | cov_b)
    _glove(body, M.paint(f"CS_Glove_{char_id}", data.get("gloves", data.get("head", "#f4f1ea")), rough=0.6))
    for ob, k in [(head, "head"), (body, "body"), (top, "top"), (bottom, "bottom")] + \
            [(o, "shoe") for o in shoes] + [(o, "hair") for o in hair_obs] + \
            [(o, "top") for o in top_x if "button" not in o.name and "string" not in o.name] + \
            [(o, "bottom") for o in bot_x] + \
            [(o, "hair") for o in acc if o.name.split("_")[-1] in ("cap", "brim") or o.get("cs_outline")]:
        if ob is not None:
            G.outline(ob, OUTLINE[k], ink)
    E.apply(rig, "neutral")
    rig.scale = (data.get("height", 1.0),) * 3  # height varies by uniform scale; one skeleton for all
    flat = data.get("flat", FLAT)
    if flat:
        for ob in coll.all_objects:
            for slot in getattr(ob, "material_slots", ()):
                M.flatten(slot.material, flat)
    return {"rig": rig, "body": body, "head": head, "mouth": mouth, "collection": coll,
            "parts": [p for p in [top, bottom, *top_x, *bot_x, *shoes, *hair_obs, *acc] if p is not None]}


def _hips(top, bottom, data):
    """The torso capsule is the top: below the waist line, paint it in the legwear's cloth so
    trousers and shorts read as one garment from waist to hem (not a shirt tail between the legs)."""
    style = data.get("top", {}).get("style", "tee")
    if top is None or bottom is None or style in ("suit", "uniform"):
        return
    waist = 0.675 if style in ("tee", "hoodie") else 0.715  # just under the hem band / belt
    top.data.materials.append(bottom.data.materials[0])
    k = len(top.data.materials) - 1
    vs = top.data.vertices
    for poly in top.data.polygons:
        if sum(vs[i].co.z for i in poly.vertices) / len(poly.vertices) < waist:
            poly.material_index = k


def _waist(char_id, data, rig, coll, body):
    """Where top meets bottom: a belt with a buckle over tucked tops, a rib hem on tees and hoodies.
    Suits and uniforms bring their own."""
    top, bottom = data.get("top", {}), data.get("bottom", {})
    style = top.get("style", "tee")
    if style in ("suit", "uniform") or not top:
        return []
    if style in ("tee", "hoodie"):
        mat = M.fabric(f"CS_TopTrim_{char_id}", top.get("trim", top.get("color", "teal")), weave=900)
        return [_torso_band(f"{char_id}_hemband", body, 0.665, 0.705, mat, rig, coll)]
    if bottom.get("style", "trousers") in ("skirt", "none"):
        return []
    belt = M.paint(f"CS_Belt_{char_id}", data.get("belt", "#3a2a20"), rough=0.45, var=0.02)
    out = [_torso_band(f"{char_id}_belt", body, 0.700, 0.738, belt, rig, coll, ease=0.010)]
    z = 0.719
    b = G.box(f"{char_id}_buckle", (0.034, 0.008, 0.030), loc=(0, _front_y(body, z) - 0.014, z),
              mat=M.metal("CS_Brass", "#c9a54a", rough=0.3), bevel_w=0.004, collection=coll)
    b["cs_outline"] = "hair"
    G.parent_keep(b, rig, "pelvis")
    return out + [b]


def _glove(body, mat):
    """White cartoon hands on the ink stick limbs (reads clearly at any angle)."""
    g = body.vertex_groups.get("region:hand")
    if not g:
        return
    vs = {v.index for v in body.data.vertices if any(e.group == g.index for e in v.groups)}
    body.data.materials.append(mat)
    for poly in body.data.polygons:
        if all(v in vs for v in poly.vertices):
            poly.material_index = len(body.data.materials) - 1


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
