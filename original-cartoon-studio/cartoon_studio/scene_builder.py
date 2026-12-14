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
from .environments import lighting as L, locations, set_dressing as D

EYE_LOCAL = Vector((0.0, -0.20, 1.485))  # eyes in character space (front of the head)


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

    bpy.context.view_layer.update()

    def world_of(name):
        if isinstance(name, (list, tuple)):
            return Vector(name)
        if name in cast:
            ch = cast[name]
            return ch["rig"].matrix_world @ EYE_LOCAL
        if name in props:
            return props[name].matrix_world.translation + Vector((0, 0, props[name].get("aim_z", 0.12)))
        if name == "camera":
            return sc.camera.matrix_world.translation
        raise KeyError(name)

    # performance (built before the camera so it can follow a walking subject; baked after)
    perfs = {}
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
                            seed=zlib.crc32(cid.encode()), holds=holds)
        perfs[cid] = perf
    # camera on the subject
    cam_spec = spec["camera"]
    subj = cam_spec.get("subject") or spec["characters"][0]
    if subj in cast:
        eye, facing = world_of(subj), cast[subj]["facing"]
    else:
        eye, facing = world_of(subj), 0.0
    follow = None
    if subj in perfs and perfs[subj].segs:
        follow = lambda fr, pf=perfs[subj]: pf.matrix(fr) @ EYE_LOCAL  # noqa: E731
    cam = CAM.build("CAM_" + shot_id, G.collection("CAMERA"), cam_spec, eye, facing, n,
                    centred=subj not in cast, follow=follow)

    # lights designed around the camera and subject
    sc.frame_set(1)
    L.setup(spec["lighting"], cam.matrix_world.translation, eye, G.collection("LIGHTS"))

    for perf in perfs.values():
        PF.bake(perf)
    _bake_holds(spec, cast, props, n)

    # framing check at start / middle / end: only the camera subject must hold the safe area
    pts = {f"{subj}.{'face' if subj in cast else 'centre'}": (lambda: world_of(subj))}
    for fr in (1, max(1, n // 2), n):
        sc.frame_set(fr)
        report["warnings"] += CAM.check_framing(cam, {k: f() for k, f in pts.items()}, fr)
    sc.frame_set(1)
    apply_profile(sc, profile)
    return report


# prop pose in the hand bone's space (bone Y runs wrist -> knuckles, Z is the palm normal-ish)
GRIP = {"default": ((0.0, 0.07, -0.03), (0, 0, 0)),
        "cash_stack": ((0.0, 0.06, -0.05), (0, 0, 90)), "coins": ((0.0, 0.06, -0.03), (0, 0, 0))}
# flat printed props are shown, not just carried: held at the fingertips, face turned to the lens
# (lift above the fingertips m, display scale: small cards are cheated up so they read on a phone)
CARDS = {"coupon": (0.07, 1.3), "stamp": (0.07, 1.7), "newspaper": (0.16, 0.7), "notebook": (0.08, 1.2)}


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


def apply_profile(sc, prof):
    sc.render.engine = prof["engine"]
    sc.render.resolution_percentage = prof["scale"]
    if prof["engine"] == "CYCLES":
        sc.cycles.device = "CPU"
        sc.cycles.samples = prof["samples"]
        sc.cycles.use_adaptive_sampling = True
        sc.cycles.use_denoising = prof["denoise"]
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
        sc.cycles.max_bounces, sc.cycles.diffuse_bounces, sc.cycles.glossy_bounces = 6, 3, 3
        sc.cycles.transmission_bounces = 6
        sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False
        sc.cycles.blur_glossy = 1.0
        sc.render.use_persistent_data = True
    else:
        sc.eevee.taa_render_samples = prof["samples"]
    sc.render.use_motion_blur = prof["motion_blur"]
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.film_transparent = False
