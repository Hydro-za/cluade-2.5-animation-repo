"""Master character: one skeleton and rig shared by the whole cast (bpy).

Design (studio identity, see productions/*/WORLD_BIBLE.md and README "Character style"):
a 3D stick-figure. A perfect sphere head (diameter 0.48 m, ~29% of the 1.69 m height) on a
short visible neck, a rounded capsule torso that is the shirt itself, and thick tube limbs
with chunky four-finger hands. Every part carries an ink outline (inverted hull), so the
characters read as drawn even though they are lit 3D. Body types vary only the torso
capsule and limb thickness; height varies by uniform rig scale. The skeleton is common.

The body faces -Y, stands on z=0, rest pose is an A-pose with arms 55 deg below
horizontal. Left side (+X) is mirrored to the right.
"""
import math

from mathutils import Vector

ARM_DOWN = math.radians(55)
D_ARM = Vector((math.cos(ARM_DOWN), 0, -math.sin(ARM_DOWN)))   # left arm direction
PALM_N = Vector((-math.sin(ARM_DOWN), 0, -math.cos(ARM_DOWN)))  # left palm faces the body

SHOULDER = Vector((0.15, 0.0, 1.02))
ELBOW = SHOULDER + 0.25 * D_ARM + Vector((0, 0.02, 0))  # elbow slightly back: IK bends forward
WRIST = ELBOW + 0.23 * D_ARM
KNUCKLE = WRIST + 0.07 * D_ARM
HIP = Vector((0.075, 0.0, 0.70))
KNEE = Vector((0.078, -0.012, 0.385))                     # knee slightly forward: IK bends correctly
ANKLE = Vector((0.080, 0.015, 0.075))
BALL = Vector((0.082, -0.065, 0.028))
TOE_TIP = Vector((0.083, -0.125, 0.028))

HEAD_C = Vector((0.0, 0.0, 1.41))  # short neck: ~1 cm shows between collar and head (owner note)
HEAD_R = 0.24
HEAD_SQUASH = (1.0, 1.0, 1.0)  # a perfect sphere: the one rule of the design
NECK_R = 0.045
ARM_R = 0.032
LEG_R = 0.038
TORSO_TOP, TORSO_BOTTOM = 1.10, 0.64

# body type -> torso cross-section radii (side, front) at heights from bottom to top, limb scale
BODY_TYPES = {
    "average": ([0.150, 0.165, 0.160, 0.158, 0.150], [0.115, 0.125, 0.120, 0.115, 0.105], 1.0),
    "slim":    ([0.122, 0.130, 0.125, 0.128, 0.124], [0.095, 0.100, 0.096, 0.094, 0.088], 0.9),
    "round":   ([0.175, 0.215, 0.215, 0.180, 0.150], [0.150, 0.200, 0.195, 0.150, 0.110], 1.1),
    "broad":   ([0.160, 0.168, 0.182, 0.205, 0.200], [0.118, 0.122, 0.128, 0.132, 0.120], 1.2),
    "pear":    ([0.185, 0.180, 0.150, 0.135, 0.128], [0.130, 0.128, 0.112, 0.102, 0.094], 1.0),
}


def mirror(v, side):
    return Vector((v.x * side, v.y, v.z))


def torso(body="average", ease=0.0):
    """Rounded capsule from hip to shoulder line (closed by domed caps in the garment)."""
    rs, rf, _ = BODY_TYPES[body]
    zs = [TORSO_BOTTOM + (TORSO_TOP - TORSO_BOTTOM) * i / (len(rs) - 1) for i in range(len(rs))]
    nodes = [{"p": (0, 0.0, z), "r": (a + ease, b + ease)} for z, a, b in zip(zs, rs, rf)]
    return {"nodes": nodes, "bones": ["pelvis", "spine", "spine", "chest"], "tags": ["torso"] * 4,
            "front": (0, -1, 0)}


def limb_scale(body="average"):
    return BODY_TYPES[body][2]


def neck(body="average"):
    r = NECK_R * (0.85 + 0.15 * limb_scale(body))
    nodes = [{"p": (0, 0.0, TORSO_TOP - 0.06), "r": (r, r)}, {"p": (0, 0.0, 1.19), "r": (r, r)},
             {"p": (0, 0.0, HEAD_C.z - 0.15), "r": (r * 0.97, r * 0.97)}]
    return {"nodes": nodes, "bones": ["chest", "neck"], "tags": ["neck", "neck"], "front": (0, -1, 0)}


def arm(side, body="average"):
    s = "L" if side > 0 else "R"
    r = ARM_R * limb_scale(body)
    mid_up = SHOULDER.lerp(ELBOW, 0.5)
    mid_fore = ELBOW.lerp(WRIST, 0.5)
    pts = [(Vector((0.06, 0.0, SHOULDER.z + 0.01)), (r, r)), (SHOULDER, (r, r)),
           (mid_up, (r, r)), (ELBOW, (r * 0.97, r * 0.97)), (mid_fore, (r * 0.95, r * 0.95)),
           (WRIST, (r * 0.85, r * 0.9))]
    nodes = [{"p": tuple(mirror(p, side)), "r": rr} for p, rr in pts]
    return {"nodes": nodes,
            "bones": [f"shoulder.{s}", f"upper_arm.{s}", f"upper_arm.{s}", f"forearm.{s}", f"forearm.{s}"],
            "tags": ["torso", "upper_arm_a", "upper_arm_b", "forearm", "forearm"], "front": (0, -1, 0)}


def leg(side, body="average"):
    s = "L" if side > 0 else "R"
    r = LEG_R * limb_scale(body)
    pts = [(Vector((0.075, 0.0, 0.80)), (r, r)), (HIP, (r, r)),
           (HIP.lerp(KNEE, 0.5), (r, r)), (KNEE.lerp(HIP, 0.2), (r * 0.98, r * 0.98)),
           (KNEE, (r * 0.97, r * 0.97)), (KNEE.lerp(ANKLE, 0.5), (r * 0.95, r * 0.95)),
           (ANKLE.lerp(KNEE, 0.15), (r * 0.9, r * 0.9)), (ANKLE, (r * 0.88, r * 0.88))]
    nodes = [{"p": tuple(mirror(p, side)), "r": rr} for p, rr in pts]
    return {"nodes": nodes, "bones": [f"thigh.{s}"] * 4 + [f"shin.{s}"] * 3,
            "tags": ["thigh_a", "thigh_a", "thigh_b", "thigh_b", "shin", "shin", "shin"],
            "front": (0, -1, 0)}


FINGERS = {  # name: (offset along front axis, lengths of 2 segments, radius, spread): chunky cartoon fingers
    "index": (0.021, (0.030, 0.026), 0.0118, 0.10),
    "middle": (0.006, (0.033, 0.028), 0.0122, 0.02),
    "ring": (-0.009, (0.030, 0.025), 0.0116, -0.06),
    "pinky": (-0.022, (0.024, 0.020), 0.0104, -0.14),
}


def hand(side, body="average"):
    """Palm + four 2-segment fingers + thumb, as chains (palm faces the body)."""
    s = "L" if side > 0 else "R"
    m = lambda v: tuple(mirror(v, side))
    f = Vector((0, -1, 0))
    k = 0.92 + 0.08 * limb_scale(body)
    chains = [{"nodes": [{"p": m(WRIST - 0.006 * D_ARM), "r": (0.020 * k, 0.026 * k)},
                         {"p": m(WRIST + 0.035 * D_ARM), "r": (0.019 * k, 0.034 * k)},
                         {"p": m(KNUCKLE), "r": (0.0165 * k, 0.034 * k)}],
               "bones": [f"hand.{s}"] * 2, "tags": ["hand"] * 2, "front": (0, -1, 0)}]
    for name, (off, (l1, l2), r, spread) in FINGERS.items():
        base = KNUCKLE - 0.008 * D_ARM + off * f
        d1 = (D_ARM + 0.22 * PALM_N + spread * f).normalized()
        mid = base + l1 * d1
        d2 = (D_ARM + 0.55 * PALM_N + spread * f).normalized()
        tip = mid + l2 * d2
        r *= k
        chains.append({"nodes": [{"p": m(base), "r": (r, r * 1.05)}, {"p": m(mid), "r": (r * 0.97, r)},
                                 {"p": m(tip), "r": (r * 0.9, r * 0.92)}],
                       "bones": [f"f_{name}_1.{s}", f"f_{name}_2.{s}"], "tags": ["hand"] * 2,
                       "front": (0, -1, 0), "blend": 0.008})
    t0 = WRIST + 0.018 * D_ARM + 0.020 * f + 0.010 * PALM_N
    dt = (0.45 * D_ARM + 0.8 * f + 0.35 * PALM_N).normalized()
    t1 = t0 + 0.030 * dt
    t2 = t1 + 0.024 * (dt + 0.35 * PALM_N).normalized()
    chains.append({"nodes": [{"p": m(t0), "r": (0.0135 * k, 0.0145 * k)}, {"p": m(t1), "r": (0.0125 * k, 0.013 * k)},
                             {"p": m(t2), "r": (0.0112 * k, 0.0115 * k)}],
                   "bones": [f"thumb_1.{s}", f"thumb_2.{s}"], "tags": ["hand"] * 2,
                   "front": tuple(PALM_N * Vector((side, 1, 1))), "blend": 0.008})
    return chains


def body_chains(body="average"):
    """Limbs, neck and hands: the 'stick' parts (the torso is the shirt, built by the wardrobe)."""
    chains = [neck(body)]
    for side in (1, -1):
        chains += [arm(side, body), leg(side, body)] + hand(side, body)
    return chains


# ---------------------------------------------------------------- armature definition
def bone_defs():
    """name -> (head, tail, parent, deform, roll_axis or None)."""
    b = {
        "root": ((0, 0, 0), (0, 0.35, 0), None, False, None),
        "pelvis": ((0, 0, 0.70), (0, 0, 0.82), "root", True, None),
        "spine": ((0, 0, 0.82), (0, 0, 0.94), "pelvis", True, None),
        "chest": ((0, 0, 0.94), (0, 0, 1.08), "spine", True, None),
        "neck": ((0, 0, 1.08), (0, 0, 1.18), "chest", True, None),
        "head": ((0, 0, 1.18), (0, 0, HEAD_C.z + HEAD_R), "neck", True, None),
    }
    for side in (1, -1):
        s = "L" if side > 0 else "R"
        m = lambda v: tuple(mirror(Vector(v), side))
        palm = tuple(mirror(PALM_N, side))
        b[f"shoulder.{s}"] = (m((0.03, 0, SHOULDER.z)), m(SHOULDER), "chest", True, None)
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
        b[f"knee_pole.{s}"] = (m((0.08, -0.55, 0.40)), m((0.08, -0.65, 0.40)), "root", False, None)
        b[f"hand_ik.{s}"] = (m(WRIST), m(KNUCKLE), "chest", False, palm)
        b[f"elbow_pole.{s}"] = (m((0.35, 0.40, 0.80)), m((0.35, 0.50, 0.80)), "chest", False, None)
    return b
