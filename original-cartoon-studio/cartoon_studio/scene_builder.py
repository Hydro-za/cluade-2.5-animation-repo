"""Build one shot from the manifest into the open Blender scene (bpy).

Order: reset -> set (location) -> cast placed on marks -> story props -> camera -> lights
-> performance bake -> framing check -> render settings. Returns a build report.
"""
import math
import zlib

import bpy
from mathutils import Euler, Matrix, Vector

from . import config, geometry as G, manifests
from .assets import registry
from .animation import performance as PF
from .camera import vertical as CAM
from .characters import base_model as B, customization as C
from .environments import lighting as L, locations, materials as M, set_dressing as D

EYE_LOCAL = Vector((0.0, -0.20, B.HEAD_C.z + 0.04))  # eyes in character space (front of the head)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = config.FPS
    sc.render.resolution_x, sc.render.resolution_y = config.WIDTH, config.HEIGHT
    return sc


def _placement(spec, marks, chars):
    """char -> (position Vector, facing deg). Facing 0 = towards -Y (the street/camera side)."""
    out = {}
    blk = spec.get("blocking", {})
    free = [m for m in ("A", "B", "C", "far")]
    for i, c in enumerate(chars):
        if c in blk:
            x, y = blk[c]["position"]
            out[c] = (Vector((x, y, 0.0)), float(blk[c].get("facing", 0)))
        else:
            out[c] = (marks[free[i % len(free)]].copy(), 0.0)
    return out


def build(m, shot_id, profile):
    spec = manifests.shot(m, shot_id)
    n = spec["end_frame"] - spec["start_frame"]
    sc = reset()
    sc.frame_start, sc.frame_end = 1, n
    report = {"shot": shot_id, "frames": n, "warnings": []}

    set_coll = G.collection("SET")
    loc = locations.BUILDERS[spec["location"]](set_coll, spec["lighting"], spec.get("dressing", {}))

    # cast
    cast_coll = G.collection("CAST")
    variants = registry.characters()
    place = _placement(spec, loc["marks"], spec["characters"])
    cast = {}
    for cid in spec["characters"]:
        vid = m["cast"][cid]
        ch = C.build_character(cid, variants[vid], cast_coll)
        pos, facing = place[cid]
        ch["rig"].location = pos
        ch["rig"].rotation_euler.z = math.radians(facing)
        ch["pos"], ch["facing"] = pos, facing
        cast[cid] = ch

    # story props
    prop_coll = G.collection("PROPS")
    props = {}
    for p in manifests.prop_entries(spec):
        pos = Vector(p["position"]) if "position" in p else loc["props"][p["id"]]
        props[p["id"]] = D.story_prop(p["id"], prop_coll, pos, p.get("yaw", 0))
        if "slide" in p:  # the object moves on its own track; a hand reaching for it rides along
            sl = p["slide"]
            ob = props[p["id"]]
            for fr in range(sl["from"], sl["to"] + 1):  # keyed every frame: the hand tracks it exactly
                ob.location = pos + Vector(sl["by"]) * G.smoothstep((fr - sl["from"]) / max(1, sl["to"] - sl["from"]))
                ob.keyframe_insert("location", frame=fr + 1)
            ob.location = pos

    slides = {p["id"]: p["slide"] for p in manifests.prop_entries(spec) if "slide" in p}
    for ob in props.values():
        ob["cs_base"] = list(ob.location)  # props are unparented groups: location is world
    bpy.context.view_layer.update()

    perfs, cam_track = {}, []

    def world_of(name, f=0):
        """World point of a look / point / camera target at shot frame f (walkers are tracked)."""
        if isinstance(name, (list, tuple)):
            return Vector(name)
        if name in perfs and perfs[name].segs:
            return perfs[name].matrix(f) @ EYE_LOCAL
        if name in cast:
            ch = cast[name]
            pf = perfs.get(name)
            seat = pf.seat if pf else None
            drop = Vector((0, 0, seat - B.HIP.z)) if seat else Vector()
            if pf and pf.kneel:
                drop = Vector((0, 0, B.KNEE.z - B.ANKLE.z + 0.06 - B.HIP.z))
            return ch["rig"].matrix_world @ (EYE_LOCAL + drop)
        if name in props:
            ob, sl = props[name], slides.get(name)
            off = Vector(sl["by"]) * G.smoothstep((f - sl["from"]) / max(1, sl["to"] - sl["from"])) if sl else Vector()
            return Vector(ob["cs_base"]) + off + Vector((0, 0, ob.get("aim_z", 0.12)))
        if name == "camera":
            return cam_track[min(f, len(cam_track) - 1)] if cam_track else sc.camera.matrix_world.translation
        raise KeyError(name)

    # performance (built before the camera so it can follow a walking subject; baked after)
    for cid, ch in cast.items():
        rig = ch["rig"]
        inv = rig.matrix_world.inverted()
        beats = [b for b in spec.get("performance", []) if b.get("character") == cid]
        if not any(b["frame"] == 0 and "action" in b for b in beats):
            beats.insert(0, {"frame": 0, "action": spec["action"], "expression": spec["emotion"]
                             if spec["emotion"] in registry.EXPRESSIONS else "neutral"})
        speech = [s for s in spec.get("speech", []) if s.get("character") == cid]
        holds = [h for h in spec.get("holds", []) if h["character"] == cid]
        perf = PF.Performer(rig, cid, beats, speech, n, lambda w, inv=inv: inv @ Vector(w), world_of,
                            seed=zlib.crc32(cid.encode()), holds=holds,
                            seat=spec.get("blocking", {}).get(cid, {}).get("seat"),
                            kneel=spec.get("blocking", {}).get(cid, {}).get("kneel", False))
        perfs[cid] = perf
    # camera on the subject
    cam_spec = spec["camera"]
    subj = cam_spec.get("subject") or (spec["characters"] or [None])[0]
    if "target" in cam_spec:  # a fixed world point (set details, exteriors with no cast)
        subj, eye = None, Vector(cam_spec["target"])
        facing = 0.0
    elif subj in cast:
        eye, facing = world_of(subj), cast[subj]["facing"]
    else:
        eye, facing = world_of(subj), 0.0
    facing = float(cam_spec.get("facing", facing))  # camera placed around this direction instead
    follow = None
    if subj in perfs and perfs[subj].segs:
        follow = lambda fr, pf=perfs[subj]: pf.matrix(fr) @ EYE_LOCAL  # noqa: E731
    cam = CAM.build("CAM_" + shot_id, G.collection("CAMERA"), cam_spec, eye, facing, n,
                    centred=subj not in cast, follow=follow)
    from bpy_extras import anim_utils
    fcs = anim_utils.action_get_channelbag_for_slot(cam.animation_data.action, cam.animation_data.action_slot).fcurves
    loc_fc = [fcs.find("location", index=i) for i in range(3)]
    cam_track += [Vector([c.evaluate(f + 1) for c in loc_fc]) for f in range(n)]  # eyes follow a moving lens

    # lights designed around the camera and subject
    sc.frame_set(1)
    L.setup(spec["lighting"], cam.matrix_world.translation, eye, G.collection("LIGHTS"),
            interior=spec["location"] in INTERIORS)

    # depth layers and life around the action
    interior = spec["location"] in INTERIORS
    _foreground(cam_spec, cam, eye, interior)
    for i, ex in enumerate(spec.get("extras", [])):
        perfs[f"extra{i}"] = _extra(i, ex, variants, cast_coll, world_of, n)
    if interior:
        if spec["location"] != "airliner_cabin":  # clean pressurised air: motes read as specks
            _dust(eye, cam.matrix_world.translation)
    _haze(sc, spec, cam.matrix_world.translation, eye, interior)

    for perf in perfs.values():
        PF.bake(perf)
    _bake_holds(spec, cast, props, n)

    # framing check at start / middle / end: only the camera subject must hold the safe area
    pts = {f"{subj}.{'face' if subj in cast else 'centre'}": (lambda: world_of(subj))} if subj else \
        {"target.centre": (lambda: eye)}
    for fr in (1, max(1, n // 2), n):
        sc.frame_set(fr)
        report["warnings"] += CAM.check_framing(cam, {k: f() for k, f in pts.items()}, fr)
        report["warnings"] += _sight_line(sc, cam, next(iter(pts.values()))(), cast, fr)
    sc.frame_set(1)
    apply_profile(sc, profile)
    return report


# prop pose in the hand bone's space (bone Y runs wrist -> knuckles, Z is the palm normal-ish)
GRIP = {"default": ((0.0, 0.07, -0.03), (0, 0, 0)),
        "cash_stack": ((0.0, 0.06, -0.05), (0, 0, 90)), "coins": ((0.0, 0.06, -0.03), (0, 0, 0))}
# flat printed props are shown, not just carried: held at the fingertips, face turned to the lens
# (lift above the fingertips m, display scale: small cards are cheated up so they read on a phone)
CARDS = {"coupon": (0.07, 1.3), "stamp": (0.07, 1.7), "newspaper": (0.16, 0.7), "notebook": (0.08, 1.2)}


def _sight_line(sc, cam, point, cast, fr):
    """Camera sanity: a lens inside a wall or a set piece between lens and subject renders black or
    blocked frames that a clean script run never reports. Ray-cast from the lens to the subject."""
    dg = bpy.context.evaluated_depsgraph_get()
    o = cam.matrix_world.translation
    d = point - o
    own = {o for ch in cast.values() for o in ch["collection"].all_objects}  # actors may cross; sets may not
    start, left = o.copy(), d.length
    while left > 0.02:
        hit, loc, _, _, ob, _ = sc.ray_cast(dg, start, d.normalized(), distance=left)
        if not hit:
            return []
        if ob in own or not ob.visible_camera or ob.get("cs_see_through"):
            step = (loc - start).length + 0.01
            start, left = start + d.normalized() * step, left - step
            continue
        if (loc - o).length < d.length - 0.2:
            return [f"VIEW BLOCKED frame {fr}: {ob.name} sits between the lens and the subject "
                    f"({(loc - o).length:.2f} m from the lens, subject at {d.length:.2f} m)"]
        return []
    return []


def _bake_holds(spec, cast, props, n):
    """Key each held prop's world transform onto its hand every frame of the hold (unscaled by
    the character's height); outside the hold it stays where the set put it."""
    sc = bpy.context.scene
    for h in spec.get("holds", []):
        prop, rig = props[h["prop"]], cast[h["character"]]["rig"]
        pb = rig.pose.bones[f"hand.{h.get('hand', 'R')}"]
        off, rot = GRIP.get(h["prop"], GRIP["default"])
        local = Matrix.Translation(off) @ Euler([math.radians(r) for r in rot]).to_matrix().to_4x4()
        rest = prop.matrix_world.copy()
        a, b = h.get("from", 0), h.get("to", n)
        for f in range(n):
            sc.frame_set(f + 1)
            if a <= f < b and h["prop"] in CARDS:
                lift, scale = CARDS[h["prop"]]
                tip = rig.matrix_world @ pb.tail + Vector((0, 0, lift))
                face = (sc.camera.matrix_world.translation - tip).to_track_quat("Z", "Y")
                prop.matrix_world = Matrix.LocRotScale(tip, face, Vector((scale,) * 3))
            elif a <= f < b:
                m = rig.matrix_world @ pb.matrix
                loc, q, _ = m.decompose()
                prop.matrix_world = Matrix.LocRotScale(loc, q, None) @ local
            else:
                prop.matrix_world = rest
            prop.keyframe_insert("location", frame=f + 1)
            prop.keyframe_insert("rotation_euler", frame=f + 1)
            prop.keyframe_insert("scale", frame=f + 1)
    sc.frame_set(1)


INTERIORS = ("ponzi_office", "newsroom", "airliner_cabin")
FOREGROUND = {"tall_plant": D.tall_plant, "street_lamp": D.street_lamp, "tree": D.tree, "hydrant": D.hydrant,
              "bench": D.bench}
FG_HALF_W = {"tall_plant": 0.32, "street_lamp": 0.12, "tree": 1.0, "hydrant": 0.15, "bench": 0.8}  # m
HAZE = {"interior_warm": ((1.0, 0.86, 0.68), 0.10), "golden_hour_exterior": ((1.0, 0.84, 0.62), 0.22),
        "overcast_day_exterior": ((0.82, 0.86, 0.92), 0.25), "night_street": ((0.10, 0.12, 0.2), 0.3),
        "cabin_day": ((1.0, 0.95, 0.88), 0.05)}


def _foreground(cam_spec, cam, eye, interior):
    """camera.foreground: a prop near the lens at one frame edge (defocused by the shot's DOF): the
    foreground layer of foreground / midground / background, and parallax when the camera moves."""
    kind = cam_spec.get("foreground")
    if not kind:
        return
    kind = {"auto": "tall_plant" if interior else "street_lamp"}.get(kind, kind)
    sc = bpy.context.scene
    sc.frame_set((sc.frame_start + sc.frame_end) // 2)  # mid-move: parallax swings both ways
    c = cam.matrix_world.translation.copy()
    sc.frame_set(1)
    fwd = Vector((eye.x - c.x, eye.y - c.y, 0))
    dist = fwd.length
    fwd.normalize()
    right = Vector((fwd.y, -fwd.x, 0))
    depth = max(0.6, 0.45 * dist)
    half_w = depth * (CAM.SENSOR_H * config.WIDTH / config.HEIGHT) / 2 / cam.data.lens
    side = cam_spec.get("foreground_side", 1)
    # centre just outside the frame edge: only a quarter of the object's width cuts into frame
    pos = c + fwd * depth + right * side * (half_w + 0.75 * FG_HALF_W[kind])
    FOREGROUND[kind](G.collection("FOREGROUND"), (pos.x, pos.y, 0.0), 0)


def _extra(i, ex, variants, coll, world_of, n):
    """Background extra crossing the set: {'variant', 'from': [x, y], 'to': [x, y], 'frame'?, 'speed'?}."""
    ch = C.build_character(f"extra{i}", variants[ex["variant"]], coll)
    rig = ch["rig"]
    a, b = Vector((*ex["from"], 0.0)), Vector((*ex["to"], 0.0))
    rig.location = a
    rig.rotation_euler.z = math.atan2(b.x - a.x, -(b.y - a.y))
    bpy.context.view_layer.update()
    inv = rig.matrix_world.inverted()
    beats = [{"frame": 0, "action": "idle", "expression": ex.get("expression", "neutral")},
             {"frame": ex.get("frame", 0), "walk_to": list(ex["to"]), "speed": ex.get("speed", 1.1)}]
    return PF.Performer(rig, f"extra{i}", beats, [], n, lambda w, inv=inv: inv @ Vector(w), world_of,
                        seed=97 + i)


def _dust(eye, cam_pos):
    """Dust motes drifting in the light between lens and subject (interiors)."""
    coll = G.collection("DUST")
    mat = M.emissive("CS_Dust", "#fff1d6", 0.6)
    rng = __import__("random").Random(7)
    for k in range(36):
        u = rng.uniform(0.15, 0.9)
        p = cam_pos.lerp(eye, u) + Vector((rng.uniform(-1, 1), rng.uniform(-0.5, 0.5), rng.uniform(-0.6, 0.9))) * (0.4 + u)
        mote = G.sphere("dust", rng.uniform(0.003, 0.006), loc=p, mat=mat, collection=coll, segs=6, rings=4)
        G.sway(mote, rng.uniform(0.03, 0.08), rng.uniform(5, 9), axis=2, phase=k, path="location")
        G.sway(mote, rng.uniform(0.03, 0.06), rng.uniform(6, 11), axis=0, phase=k * 1.7, path="location")


LOC_HAZE = {"sky_exterior": 0.0, "window_layers": 0.0}  # the sky dome and cloud deck carry their own depth


def _haze(sc, spec, cam_pos, eye, interior):
    """Atmospheric depth: the mist pass blends distance into the lighting's haze colour (shot 'haze'
    overrides strength; 0 turns it off). Starts just behind the subject so faces stay clean.
    Then the shot grade (_grade) finishes the picture."""
    col, k = HAZE.get(spec["lighting"], ((0.8, 0.8, 0.8), 0.15))
    k = spec.get("haze", LOC_HAZE.get(spec["location"], k))
    ng = bpy.data.node_groups.new("CS_Post", "CompositorNodeTree")
    sc.compositing_node_group = ng
    N, Ln = ng.nodes, ng.links
    rl, out = N.new("CompositorNodeRLayers"), N.new("NodeGroupOutput")
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    img = rl.outputs["Image"]
    if k > 0:
        if sc.world is None:
            sc.world = bpy.data.worlds.new("World")
        sc.view_layers[0].use_pass_mist = True
        ms = sc.world.mist_settings
        ms.start, ms.depth, ms.falloff = (cam_pos - eye).length + 0.5, 6.0 if interior else 30.0, "LINEAR"
        mul = N.new("ShaderNodeMath")
        mul.operation, mul.inputs[1].default_value = "MULTIPLY", k
        mix = N.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        Ln.new(rl.outputs["Mist"], mul.inputs[0])
        Ln.new(mul.outputs[0], mix.inputs["Factor"])
        Ln.new(img, mix.inputs[6])
        mix.inputs[7].default_value = (*col, 1.0)
        img = mix.outputs[2]
    Ln.new(_grade(ng, img, spec.get("grade", {})), out.inputs[0])


GRADE = {"bloom": 0.35, "saturation": 1.22, "contrast": 10.0, "vignette": 0.22}


def _grade(ng, img, over):
    """Finishing grade, the 'cartoon feature' polish: soft bloom on highlights, richer colour, a
    touch of contrast and a gentle vignette that pulls the eye to the middle of the frame.
    Shot 'grade' dict overrides any of GRADE's keys (0 turns that step off)."""
    g = {**GRADE, **over}
    N, Ln = ng.nodes, ng.links
    if g["bloom"] > 0:
        gl = N.new("CompositorNodeGlare")
        gl.inputs["Type"].default_value = "Bloom"
        gl.inputs["Threshold"].default_value = 1.6
        gl.inputs["Strength"].default_value = g["bloom"]
        gl.inputs["Size"].default_value = 0.6
        Ln.new(img, gl.inputs["Image"])
        img = gl.outputs["Image"]
    if g["saturation"] != 1:
        hs = N.new("CompositorNodeHueSat")
        hs.inputs["Saturation"].default_value = g["saturation"]
        Ln.new(img, hs.inputs["Image"])
        img = hs.outputs["Image"]
    if g["contrast"]:
        bc = N.new("CompositorNodeBrightContrast")
        bc.inputs["Contrast"].default_value = g["contrast"]
        Ln.new(img, bc.inputs["Image"])
        img = bc.outputs["Image"]
    if g["vignette"] > 0:
        el = N.new("CompositorNodeEllipseMask")
        el.inputs["Size"].default_value = (1.25, 1.05)
        bl = N.new("CompositorNodeBlur")
        Ln.new(el.outputs["Mask"], bl.inputs[0])
        _set_blur(bl, 0.18)
        ramp = N.new("ShaderNodeMapRange")  # mask 1 in the middle -> no darkening there
        ramp.inputs["To Min"].default_value, ramp.inputs["To Max"].default_value = g["vignette"], 0.0
        Ln.new(bl.outputs[0], ramp.inputs["Value"])
        mix = N.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        Ln.new(ramp.outputs[0], mix.inputs["Factor"])
        Ln.new(img, mix.inputs[6])
        mix.inputs[7].default_value = (0.02, 0.01, 0.03, 1.0)
        img = mix.outputs[2]
    return img


def _set_blur(bl, frac):
    """Relative-size blur across Blender versions (socket inputs in 5.x)."""
    names = [s.name for s in bl.inputs]
    if "Size" in names and bl.inputs["Size"].type == "VECTOR":
        bl.inputs["Size"].default_value = (frac * 1080, frac * 1920)
    elif "Size" in names:
        bl.inputs["Size"].default_value = frac * 1500
    else:
        bl.use_relative = True
        bl.factor_x = bl.factor_y = frac * 100


def apply_profile(sc, prof):
    sc.render.engine = prof["engine"]
    sc.render.resolution_percentage = prof["scale"]
    if prof["engine"] == "CYCLES":
        sc.cycles.device = "CPU"
        sc.cycles.samples = prof["samples"]
        sc.cycles.use_adaptive_sampling = True
        sc.cycles.use_denoising = prof["denoise"]
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
        (sc.cycles.max_bounces, sc.cycles.diffuse_bounces, sc.cycles.glossy_bounces,
         sc.cycles.transmission_bounces) = prof.get("bounces", (6, 3, 3, 6))
        sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False
        sc.cycles.blur_glossy = 1.0
        sc.render.use_persistent_data = True
    else:
        sc.eevee.taa_render_samples = prof["samples"]
    sc.render.use_motion_blur = prof["motion_blur"]
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.film_transparent = False
