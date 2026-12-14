"""Master character: one body, one rig, shared by the whole cast (bpy).

Design (see WORLD_BIBLE): a round, stickman-inspired head on a human-proportioned body
(1.86 m to the top of the head; head diameter 0.33 m, i.e. ~5.6 heads tall). The body
faces -Y, stands on z=0, rest pose is an A-pose with arms 55 deg below horizontal.
Left side (+X) is mirrored to the right.

The chains below are the single source of truth: the body, the clothing (cartoon_studio/
characters/customization.py) and the armature are all generated from them, so clothes
always fit the body and every vertex is skinned to the bones it was lofted along.
"""
import math

from mathutils import Vector

ARM_DOWN = math.radians(55)
D_ARM = Vector((math.cos(ARM_DOWN), 0, -math.sin(ARM_DOWN)))   # left arm direction
PALM_N = Vector((-math.sin(ARM_DOWN), 0, -math.cos(ARM_DOWN)))  # left palm faces the body

SHOULDER = Vector((0.175, 0.0, 1.405))
ELBOW = SHOULDER + 0.29 * D_ARM + Vector((0, 0.02, 0))  # elbow slightly back: IK bends forward
WRIST = ELBOW + 0.255 * D_ARM
KNUCKLE = WRIST + 0.095 * D_ARM
HIP = Vector((0.092, 0.0, 0.93))
KNEE = Vector((0.098, -0.014, 0.505))                     # knee slightly forward: IK bends correctly
ANKLE = Vector((0.102, 0.02, 0.09))
BALL = Vector((0.106, -0.095, 0.03))
TOE_TIP = Vector((0.108, -0.175, 0.03))

HEAD_C = Vector((0.0, 0.005, 1.695))
HEAD_R = 0.165
HEAD_SQUASH = (1.0, 0.97, 1.0)


def mirror(v, side):
    return Vector((v.x * side, v.y, v.z))


def torso():
    z = [(0.86, 0.120, 0.090, 0.006), (0.95, 0.168, 0.112, 0.0), (1.07, 0.148, 0.100, 0.0),
         (1.20, 0.165, 0.108, -0.004), (1.31, 0.178, 0.116, -0.006), (1.40, 0.172, 0.104, 0.0),
         (1.47, 0.110, 0.080, 0.004)]
    nodes = [{"p": (0, y, zz), "r": (rs, rf)} for zz, rs, rf, y in z]
    return {"nodes": nodes, "bones": ["pelvis", "pelvis", "spine", "chest", "chest", "chest"],
            "tags": ["torso"] * 6, "front": (0, -1, 0)}


def neck():
    nodes = [{"p": (0, 0.0, 1.38), "r": (0.052, 0.052)}, {"p": (0, 0.006, 1.47), "r": (0.050, 0.050)},
             {"p": (0, 0.008, 1.57), "r": (0.047, 0.047)}]
    return {"nodes": nodes, "bones": ["chest", "neck"], "tags": ["neck", "neck"], "front": (0, -1, 0)}


def arm(side):
    s = "L" if side > 0 else "R"
    mid_up = SHOULDER.lerp(ELBOW, 0.5)
    mid_fore = ELBOW.lerp(WRIST, 0.5)
    pts = [(Vector((0.05, 0.0, 1.41)), (0.045, 0.045)), (SHOULDER, (0.060, 0.057)),
           (mid_up, (0.051, 0.050)), (ELBOW, (0.041, 0.040)), (mid_fore, (0.040, 0.036)),
           (WRIST, (0.020, 0.028))]
    nodes = [{"p": tuple(mirror(p, side)), "r": r} for p, r in pts]
    return {"nodes": nodes,
            "bones": [f"shoulder.{s}", f"upper_arm.{s}", f"upper_arm.{s}", f"forearm.{s}", f"forearm.{s}"],
            "tags": ["torso", "upper_arm_a", "upper_arm_b", "forearm", "forearm"], "front": (0, -1, 0)}


def leg(side):
    s = "L" if side > 0 else "R"
    pts = [(Vector((0.085, 0.0, 1.0)), (0.085, 0.080)), (HIP, (0.088, 0.086)),
           (Vector((0.095, -0.006, 0.73)), (0.073, 0.073)), (Vector((0.097, -0.012, 0.57)), (0.056, 0.056)),
           (KNEE, (0.052, 0.054)), (Vector((0.100, 0.002, 0.36)), (0.055, 0.058)),
           (Vector((0.101, 0.014, 0.20)), (0.040, 0.040)), (ANKLE, (0.034, 0.034))]
    nodes = [{"p": tuple(mirror(p, side)), "r": r} for p, r in pts]
    return {"nodes": nodes, "bones": [f"thigh.{s}"] * 4 + [f"shin.{s}"] * 3,
            "tags": ["thigh_a", "thigh_a", "thigh_b", "thigh_b", "shin", "shin", "shin"],
            "front": (0, -1, 0)}


FINGERS = {  # name: (offset along front axis, lengths of 2 segments, radius, spread)
    "index": (0.031, (0.042, 0.036), 0.0105, 0.10),
    "middle": (0.010, (0.046, 0.040), 0.0108, 0.02),
    "ring": (-0.011, (0.043, 0.036), 0.0102, -0.06),
    "pinky": (-0.030, (0.034, 0.028), 0.0090, -0.14),
}


def hand(side):
    """Palm + four 2-segment fingers + thumb, as chains (palm faces the body)."""
    s = "L" if side > 0 else "R"
    m = lambda v: tuple(mirror(v, side))
    f = Vector((0, -1, 0))
    chains = [{"nodes": [{"p": m(WRIST - 0.006 * D_ARM), "r": (0.019, 0.029)},
                         {"p": m(WRIST + 0.045 * D_ARM), "r": (0.018, 0.041)},
                         {"p": m(KNUCKLE), "r": (0.0155, 0.044)}],
               "bones": [f"hand.{s}"] * 2, "tags": ["hand"] * 2, "front": (0, -1, 0)}]
    for name, (off, (l1, l2), r, spread) in FINGERS.items():
        base = KNUCKLE - 0.008 * D_ARM + off * f
        d1 = (D_ARM + 0.22 * PALM_N + spread * f).normalized()
        mid = base + l1 * d1
        d2 = (D_ARM + 0.55 * PALM_N + spread * f).normalized()
        tip = mid + l2 * d2
        chains.append({"nodes": [{"p": m(base), "r": (r, r * 1.05)}, {"p": m(mid), "r": (r * 0.93, r)},
                                 {"p": m(tip), "r": (r * 0.82, r * 0.86)}],
                       "bones": [f"f_{name}_1.{s}", f"f_{name}_2.{s}"], "tags": ["hand"] * 2,
                       "front": (0, -1, 0), "blend": 0.008})
    t0 = WRIST + 0.022 * D_ARM + 0.024 * f + 0.010 * PALM_N
    dt = (0.45 * D_ARM + 0.8 * f + 0.35 * PALM_N).normalized()
    t1 = t0 + 0.042 * dt
    t2 = t1 + 0.032 * (dt + 0.35 * PALM_N).normalized()
    chains.append({"nodes": [{"p": m(t0), "r": (0.0135, 0.0145)}, {"p": m(t1), "r": (0.0118, 0.0122)},
                             {"p": m(t2), "r": (0.0095, 0.0098)}],
                   "bones": [f"thumb_1.{s}", f"thumb_2.{s}"], "tags": ["hand"] * 2,
                   "front": tuple(PALM_N * Vector((side, 1, 1))), "blend": 0.008})
    return chains


def body_chains():
    chains = [torso(), neck()]
    for side in (1, -1):
        chains += [arm(side), leg(side)] + hand(side)
    return chains


# ---------------------------------------------------------------- armature definition
def bone_defs():
    """name -> (head, tail, parent, deform, roll_axis or None)."""
    b = {
        "root": ((0, 0, 0), (0, 0.35, 0), None, False, None),
        "pelvis": ((0, 0, 0.95), (0, 0, 1.07), "root", True, None),
        "spine": ((0, 0, 1.07), (0, 0, 1.22), "pelvis", True, None),
        "chest": ((0, 0, 1.22), (0, 0, 1.40), "spine", True, None),
        "neck": ((0, 0, 1.40), (0, 0.006, 1.53), "chest", True, None),
        "head": ((0, 0.006, 1.53), (0, 0.006, 1.88), "neck", True, None),
    }
    for side in (1, -1):
        s = "L" if side > 0 else "R"
        m = lambda v: tuple(mirror(Vector(v), side))
        palm = tuple(mirror(PALM_N, side))
        b[f"shoulder.{s}"] = (m((0.03, 0, 1.40)), m(SHOULDER), "chest", True, None)
        b[f"upper_arm.{s}"] = (m(SHOULDER), m(ELBOW), f"shoulder.{s}", True, (0, 1, 0))
        b[f"forearm.{s}"] = (m(ELBOW), m(WRIST), f"upper_arm.{s}", True, (0, 1, 0))
        b[f"hand.{s}"] = (m(WRIST), m(KNUCKLE), f"forearm.{s}", True, palm)
        for ch in hand(side)[1:]:
            n = ch["nodes"]
            b1, b2 = ch["bones"]
            b[b1] = (n[0]["p"], n[1]["p"], f"hand.{s}", True, palm)
            b[b2] = (n[1]["p"], n[2]["p"], b1, True, palm)
        b[f"thigh.{s}"] = (m(HIP), m(KNEE), "pelvis", True, (0, -1, 0))
        b[f"shin.{s}"] = (m(KNEE), m(ANKLE), f"thigh.{s}", True, (0, -1, 0))
        b[f"foot.{s}"] = (m(ANKLE), m(BALL), f"shin.{s}", True, (0, 0, 1))
        b[f"toe.{s}"] = (m(BALL), m(TOE_TIP), f"foot.{s}", True, (0, 0, 1))
        # controls
        b[f"foot_ik.{s}"] = (m(ANKLE), m(BALL), "root", False, (0, 0, 1))
        b[f"knee_pole.{s}"] = (m((0.10, -0.55, 0.50)), m((0.10, -0.65, 0.50)), "root", False, None)
        b[f"hand_ik.{s}"] = (m(WRIST), m(KNUCKLE), "chest", False, palm)
        b[f"elbow_pole.{s}"] = (m((0.40, 0.45, 1.15)), m((0.40, 0.55, 1.15)), "chest", False, None)
    return b
