"""Armature, IK and skinned body for the master character (bpy)."""
import math

import bpy
from mathutils import Vector

from .. import geometry as G
from . import base_model as B

# Face controls live as custom properties on the armature object, so one action keys
# the body and the face together. name -> (default, min, max)
FACE_PROPS = {
    "mouth_open": (0.0, 0, 1), "mouth_wide": (0.0, 0, 1), "mouth_narrow": (0.0, 0, 1),
    "smile": (0.0, -0.2, 1), "frown": (0.0, 0, 1), "mouth_o": (0.0, 0, 1),
    "blink_L": (0.0, 0, 1), "blink_R": (0.0, 0, 1),
    "brow_raise_L": (0.0, -1, 1.5), "brow_raise_R": (0.0, -1, 1.5),
    "brow_angry": (0.0, -1, 1), "look_x": (0.0, -1, 1), "look_y": (0.0, -1, 1),
}


def build_armature(name, coll):
    arm = bpy.data.armatures.new(name + "_rig")
    arm.display_type = "STICK"
    rig = bpy.data.objects.new(name + "_rig", arm)
    coll.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    defs = B.bone_defs()
    for n, (h, t, _, deform, roll_axis) in defs.items():
        eb = arm.edit_bones.new(n)
        eb.head, eb.tail = Vector(h), Vector(t)
        eb.use_deform = deform
        if roll_axis:
            eb.align_roll(Vector(roll_axis))
    for n, (_, _, parent, _, _) in defs.items():
        if parent:
            eb = arm.edit_bones[n]
            eb.parent = arm.edit_bones[parent]
            eb.use_connect = (eb.head - eb.parent.tail).length < 1e-4 and not n.endswith(("_ik.L", "_ik.R"))
    bpy.ops.object.mode_set(mode="OBJECT")

    for pb in rig.pose.bones:
        pb.rotation_mode = "XYZ"
    for s in ("L", "R"):
        _ik(rig, f"shin.{s}", f"foot_ik.{s}", f"knee_pole.{s}")
        _ik(rig, f"forearm.{s}", f"hand_ik.{s}", f"elbow_pole.{s}")
        for b, src in ((f"foot.{s}", f"foot_ik.{s}"), (f"hand.{s}", f"hand_ik.{s}")):
            c = rig.pose.bones[b].constraints.new("COPY_ROTATION")
            c.target, c.subtarget = rig, src
    for k, (v, lo, hi) in FACE_PROPS.items():
        rig[k] = v
        rig.id_properties_ui(k).update(min=lo, max=hi, soft_min=lo, soft_max=hi)
    _fit_pole_angles(rig)
    return rig


def _ik(rig, bone, target, pole):
    c = rig.pose.bones[bone].constraints.new("IK")
    c.target, c.subtarget = rig, target
    c.pole_target, c.pole_subtarget = rig, pole
    c.chain_count = 2
    c.use_tail = True


def _fit_pole_angles(rig):
    """Pick each IK pole angle that leaves the rest pose unchanged (it depends on bone roll)."""
    for pb in rig.pose.bones:
        for c in pb.constraints:
            if c.type != "IK":
                continue
            rest = (rig.matrix_world @ pb.bone.head_local).copy()
            best = None
            for deg in range(-180, 180, 5):
                c.pole_angle = math.radians(deg)
                bpy.context.view_layer.update()
                err = (rig.matrix_world @ pb.head - rest).length
                if best is None or err < best[0]:
                    best = (err, deg)
            c.pole_angle = math.radians(best[1])
            if best[0] > 0.01:
                print(f"WARN pole angle for {pb.name} leaves {best[0]:.3f} m error")
    bpy.context.view_layer.update()


def build_body(name, rig, limb_mat, coll, body="average"):
    """Skinned 'stick' mesh (neck, limbs, hands) from the master chains; region groups allow
    masking under clothes."""
    mb = G.MeshBuilder()
    for ch in B.body_chains(body):
        v, f, w, t = G.loft(ch["nodes"], sides=16 if "f_" not in ch["bones"][0] and "thumb" not in ch["bones"][0] else 10,
                            per_seg=4, front=ch["front"], bones=ch["bones"], blend=ch.get("blend", 0.05),
                            tags=ch["tags"])
        mb.add(v, f, w, 0, t)
    body = mb.object(name + "_body", [limb_mat], coll)
    skin_to(body, rig)
    G.subsurf(body, 1, 2)
    return body


def skin_to(ob, rig):
    ob.parent = rig
    m = ob.modifiers.new("Armature", "ARMATURE")
    m.object = rig
    return m


def parent_to_bone(ob, rig, bone):
    """Rigid attachment (head, face parts, shoes) that keeps the current world transform."""
    G.parent_keep(ob, rig, bone)
