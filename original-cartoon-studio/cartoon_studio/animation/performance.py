"""Character performance (bpy): evaluate a pose per frame from layered, procedural acting
and bake it to keyframes.

Layers, bottom to top:
  1. stance + idle life (breathing, slow weight shift, hand drift) - always on, never frozen
  2. actions from the manifest's performance beats, each with anticipation -> action ->
     settle, crossfaded over BLEND frames
  3. look-at: eyes lead, head follows ~4 frames later, then neck/chest share the turn
  4. face: expression crossfades, seeded blinks (plus a blink on big head turns), speech
     visemes layered over the expression
Root motion: a beat {'frame', 'walk_to': [x, y], 'speed'?, 'facing'?} walks the rig there
(world metres, ~1.1 m/s). The foot cycle is driven by distance travelled, so planted feet
never slide; pelvis bob, counter arm swing and a slight lean ride on top.
Holds ({'hand', 'from', 'to'}) curl that hand round a prop; scene_builder moves the prop.

Poses are authored in CHARACTER SPACE (the character faces -Y; +X is its left):
  rotations are (pitch, roll, yaw) in degrees: pitch + = lean/nod forward, roll + = tilt
  to its left, yaw + = turn to its left; hand/foot targets are positions in metres.
They are converted to each bone's local frame at bake time, so authoring never depends on
bone roll.
"""
import math
import random

from mathutils import Euler, Matrix, Vector

from ..characters import base_model as BM
from ..characters import expressions as E

FPS = 30
BLEND = 5  # frames of crossfade between actions (snappy, the pose filter smooths the rest)

# hanging-arm stance (wrist targets in character space)
# pose targets are in character space, built from the master skeleton landmarks
SH = BM.SHOULDER
HAND_REST = {"L": Vector((0.215, -0.02, SH.z - 0.42)), "R": Vector((-0.215, -0.02, SH.z - 0.42))}
HAND_REST_ROT = {"L": (0.0, 35.0, 0.0), "R": (0.0, -35.0, 0.0)}  # roll A-pose hand to hang
SPINE = ("pelvis", "spine", "chest", "neck", "head")
FINGER_NAMES = ("index", "middle", "ring", "pinky", "thumb")
STEP = 0.42        # one step, character space (m)
ARM_REACH = (HAND_REST["L"] - Vector((SH.x, 0.0, SH.z))).length  # shoulder -> wrist, arm straight
SMOOTH = 0.8       # per-frame follow factor of the upper-body pose filter (1 = raw)
WALK_SPEED = 1.1   # m/s, world


def _ss(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def _env(t, a, b):
    """0 before a, eased up to 1 at b."""
    return _ss((t - a) / max(1e-6, b - a))


def _overshoot(t, a, b, amt=None):
    """0 -> 1 between a and b as an underdamped spring step: ~12% overshoot, then settles
    (follow-through). Starts at 0 with zero velocity."""
    if t <= a:
        return 0.0
    u = 2.2 * (t - a) / max(1e-6, b - a)
    if u >= 4.0:
        return 1.0
    z, w = 0.55, 2.6
    wd = w * math.sqrt(1 - z * z)
    return 1 - math.exp(-z * w * u) * (math.cos(wd * u) + z * w / wd * math.sin(wd * u))


def _lerp_angle(a, b, w):
    d = (b - a + math.pi) % (2 * math.pi) - math.pi
    return a + d * w


def _copy(p):
    return {k: (v.copy() if isinstance(v, Vector) else v) for k, v in p.items()}


def base_pose():
    return {
        "pelvis_off": Vector((0, 0, 0)), "pelvis_rot": Vector((0, 0, 0)),
        "spine_rot": Vector((0, 0, 0)), "chest_rot": Vector((0, 0, 0)),
        "neck_rot": Vector((0, 0, 0)), "head_rot": Vector((0, 0, 0)),
        "shrug": 0.0,
        "hand_L": HAND_REST["L"].copy(), "hand_R": HAND_REST["R"].copy(),
        "hand_rot_L": Vector(HAND_REST_ROT["L"]), "hand_rot_R": Vector(HAND_REST_ROT["R"]),
        "pole_L": Vector((0.35, 0.40, SH.z - 0.22)), "pole_R": Vector((-0.35, 0.40, SH.z - 0.22)),
        "curl_L": 0.25, "curl_R": 0.25, "point_L": 0.0, "point_R": 0.0,
        "foot_L": Vector((0, 0, 0)), "foot_R": Vector((0, 0, 0)),
    }


def blend_pose(a, b, w):
    if w <= 0:
        return a
    out = {}
    for k, v in a.items():
        bv = b.get(k, v)
        out[k] = v.lerp(bv, w) if isinstance(v, Vector) else v + (bv - v) * w
    return out


# ------------------------------------------------------------------ actions
def _target_dir(ctx, target):
    """Unit vector (character space) from the chest towards a target, flattened mostly."""
    if target is None:
        return Vector((0, -1, 0))
    d = ctx["to_local"](target) - Vector((0, 0, SH.z))
    return d.normalized() if d.length > 1e-4 else Vector((0, -1, 0))


def act_idle(t, dur, p, ctx):
    return p


def act_notice(t, dur, p, ctx):
    """Something catches their eye: tiny freeze, brows up, head snaps (look-at does the turn)."""
    a = _env(t, 0.0, 0.12) - _env(t, 0.12, 0.3)  # anticipation dip
    p["head_rot"] += Vector((4 * a, 0, 0))
    p["pelvis_off"] += Vector((0, 0.01 * _env(t, 0.1, 0.4), -0.008 * a))
    p["chest_rot"] += Vector((-3 * _env(t, 0.15, 0.45), 0, 0))
    return p


def act_react_surprise(t, dur, p, ctx):
    """Anticipation dip, recoil back with hands coming up, then settle to a held pose."""
    dip = _env(t, 0.0, 0.1) * (1 - _env(t, 0.1, 0.22))
    hit = _overshoot(t, 0.1, 0.4, 0.18)
    settle = 1 - 0.15 * _env(t, 0.6, 1.2)
    k = hit * settle
    p["pelvis_off"] += Vector((0, 0.05 * k, -0.025 * dip + 0.01 * k))
    p["spine_rot"] += Vector((-5 * k + 3 * dip, 0, 0))
    p["chest_rot"] += Vector((-9 * k + 4 * dip, 0, 0))
    p["head_rot"] += Vector((-6 * k + 6 * dip, 0, 0))
    p["shrug"] += 0.6 * k
    for s, sx in (("L", 1), ("R", -1)):
        up = Vector((0.23 * sx, -0.20, SH.z - 0.12))
        p[f"hand_{s}"] = p[f"hand_{s}"].lerp(up, k)
        p[f"hand_rot_{s}"] = p[f"hand_rot_{s}"].lerp(Vector((-60, 20 * sx, -30 * sx)), k)
        p[f"curl_{s}"] = p[f"curl_{s}"] * (1 - k) + 0.05 * k
    return p


def act_point(t, dur, p, ctx, side=None):
    """Raise the arm and point at the target; chest turns a little towards it. Uses the arm on
    the target's side unless a hand is holding a prop (then that hand presents it)."""
    d = _target_dir(ctx, ctx.get("target"))
    side = side or ctx.get("held") or ("L" if d.x > 0.05 else "R")
    sx = 1 if side == "L" else -1
    k = _overshoot(t, 0.08, 0.45, 0.1)
    shoulder = Vector((SH.x * sx, 0.0, SH.z))
    aim = shoulder + Vector((d.x, d.y, max(-0.2, min(0.35, d.z)))).normalized() * 0.44
    p[f"hand_{side}"] = p[f"hand_{side}"].lerp(aim, k)
    yaw = math.degrees(math.atan2(d.x, -d.y))
    p[f"hand_rot_{side}"] = p[f"hand_rot_{side}"].lerp(Vector((-75, 0, yaw + 90 * sx)), k)
    p[f"point_{side}"] = k
    p["chest_rot"] += Vector((0, 0, 0.25 * yaw * k))
    p["spine_rot"] += Vector((-2 * k, 0, 0.1 * yaw * k))
    return p


def act_shrug(t, dur, p, ctx):
    k = _overshoot(t, 0.05, 0.35, 0.15) * (1 - _env(t, max(0.6, dur - 0.4), dur))
    p["shrug"] += 1.0 * k
    p["head_rot"] += Vector((0, 8 * k, 0))
    for s, sx in (("L", 1), ("R", -1)):
        p[f"hand_{s}"] = p[f"hand_{s}"].lerp(Vector((0.31 * sx, -0.16, SH.z - 0.36)), k)
        p[f"hand_rot_{s}"] = p[f"hand_rot_{s}"].lerp(Vector((-80, 0, 70 * sx)), k)
        p[f"curl_{s}"] = p[f"curl_{s}"] * (1 - k) + 0.1 * k
    return p


def act_wave(t, dur, p, ctx, side="R"):
    sx = 1 if side == "L" else -1
    k = _overshoot(t, 0.05, 0.35, 0.1) * (1 - _env(t, max(0.5, dur - 0.35), dur))
    osc = math.sin(2 * math.pi * 2.4 * t) * _env(t, 0.3, 0.45)
    pos = Vector((0.32 * sx + 0.06 * osc, -0.06, SH.z + 0.24))
    p[f"hand_{side}"] = p[f"hand_{side}"].lerp(pos, k)
    p[f"hand_rot_{side}"] = p[f"hand_rot_{side}"].lerp(Vector((0, -150 * sx + 18 * osc, 0)), k)
    p[f"curl_{side}"] = p[f"curl_{side}"] * (1 - k)
    p[f"pole_{side}"] = p[f"pole_{side}"].lerp(Vector((0.55 * sx, 0.3, SH.z - 0.1)), k)
    p["chest_rot"] += Vector((0, -3 * sx * k, 0))
    return p


def act_think(t, dur, p, ctx, side="R"):
    sx = 1 if side == "L" else -1
    k = _overshoot(t, 0.1, 0.5, 0.08)
    p[f"hand_{side}"] = p[f"hand_{side}"].lerp(Vector((0.04 * sx, -(BM.HEAD_R + 0.02), BM.HEAD_C.z - BM.HEAD_R - 0.02)), k)
    p[f"pole_{side}"] = p[f"pole_{side}"].lerp(Vector((0.30 * sx, -0.2, SH.z - 0.42)), k)  # elbow down/forward
    p[f"hand_rot_{side}"] = p[f"hand_rot_{side}"].lerp(Vector((-100, 0, 60 * sx)), k)
    p[f"curl_{side}"] = p[f"curl_{side}"] * (1 - k) + 0.75 * k
    other = "L" if side == "R" else "R"
    p[f"hand_{other}"] = p[f"hand_{other}"].lerp(Vector((-0.08 * sx, -0.19, SH.z - 0.26)), k)
    p[f"hand_rot_{other}"] = p[f"hand_rot_{other}"].lerp(Vector((-80, 0, -80 * sx)), k)
    p["head_rot"] += Vector((-4 * k, 7 * k * sx, 0))
    p["pelvis_off"] += Vector((0.02 * sx * k, 0, 0))
    return p


def act_hands_on_hips(t, dur, p, ctx):
    k = _overshoot(t, 0.05, 0.4, 0.1)
    for s, sx in (("L", 1), ("R", -1)):
        p[f"hand_{s}"] = p[f"hand_{s}"].lerp(Vector((0.20 * sx, 0.0, BM.HIP.z + 0.08)), k)
        p[f"hand_rot_{s}"] = p[f"hand_rot_{s}"].lerp(Vector((0, 100 * sx, -20 * sx)), k)
        p[f"pole_{s}"] = p[f"pole_{s}"].lerp(Vector((0.7 * sx, 0.1, SH.z - 0.05)), k)
        p[f"curl_{s}"] = p[f"curl_{s}"] * (1 - k) + 0.5 * k
    p["chest_rot"] += Vector((-3 * k, 0, 0))
    return p


def act_reach(t, dur, p, ctx, side=None):
    """Reach out and touch / take the target (a prop or point): lean in, hand opens on the way,
    closes on contact, and stays there (a hold that starts at contact carries the prop away)."""
    tgt = ctx.get("target")
    d = _target_dir(ctx, tgt)
    side = side or ctx.get("held") or ("L" if d.x > 0.05 else "R")
    sx = 1 if side == "L" else -1
    k = _overshoot(t, 0.05, 0.5, 0.06)
    shoulder = Vector((SH.x * sx, 0.0, SH.z))
    goal = ctx["to_local"](tgt) if tgt is not None else shoulder + Vector((0, -0.4, -0.1))
    p[f"hand_{side}"] = p[f"hand_{side}"].lerp(goal, k)
    p[f"hand_rot_{side}"] = p[f"hand_rot_{side}"].lerp(Vector((-60, 0, 40 * sx)), k)
    p[f"curl_{side}"] = 0.05 + 0.7 * _env(t, 0.45, 0.6)  # open on the way, close on contact
    lean = max(0.0, min(1.0, ((goal - shoulder).length - 0.8 * ARM_REACH) / (0.5 * ARM_REACH)))
    p["spine_rot"] += Vector((10 * lean * k, 0, 0))
    p["chest_rot"] += Vector((8 * lean * k, 0, 0.2 * math.degrees(math.atan2(d.x, -d.y)) * k))
    return p


# talking gestures (right hand values; the left mirrors): offsets from the current stance
GESTURES = {
    "rest": {},
    "present": {("R", "hand"): (0.04, -0.13, 0.15), ("R", "hand_rot"): (-40, 0, -30), ("R", "curl"): -0.2,
                "head": (2, 0, -2)},
    "palms": {("R", "hand"): (0.03, -0.12, 0.10), ("R", "hand_rot"): (-65, 0, -45), ("R", "curl"): -0.2,
              ("L", "hand"): (0.03, -0.12, 0.10), ("L", "hand_rot"): (-65, 0, -45), ("L", "curl"): -0.2,
              "head": (-3, 0, 0)},
    "beat": {("R", "hand"): (0.06, -0.10, 0.20), ("R", "hand_rot"): (-25, 0, -10), ("R", "curl"): 0.3,
             "head": (4, 0, 2)},
    "chest": {("R", "hand"): (0.12, -0.13, 0.21), ("R", "hand_rot"): (-80, 0, -70), ("R", "curl"): 0.1,
              "head": (-2, 0, -3)},
}
GESTURE_CYCLE = ("present", "palms", "beat", "chest", "present", "beat")


ACTIONS = {"idle": act_idle, "reach": act_reach, "notice": act_notice, "react_surprise": act_react_surprise,
           "point": act_point, "shrug": act_shrug, "wave": act_wave, "think": act_think,
           "hands_on_hips": act_hands_on_hips}


# ------------------------------------------------------------------ performer
class Performer:
    def __init__(self, rig, char_id, beats, speech, n_frames, to_local, resolve_target, seed=0, holds=(), seat=None, kneel=False):
        """beats: [{'frame', 'action'?, 'expression'?, 'look_at'?, 'walk_to'?}] (shot-relative)
        to_local(world Vector) -> character-space Vector (unused once the rig walks: the root
        transform is then known per frame); resolve_target(name) -> world Vector"""
        self.rig, self.id, self.n = rig, char_id, n_frames
        self.resolve = resolve_target
        self.holds = [(h.get("hand", "R"), h.get("from", 0), h.get("to", n_frames)) for h in holds]
        self.base_pos, self.base_yaw = rig.location.copy(), rig.rotation_euler.z
        self.scale = rig.scale.copy()
        self.seat = seat / self.scale.z if seat else None  # seat height in character space
        self.kneel = kneel
        self.segs = self._segments(beats)
        self._f = 0
        self.to_local = lambda w: self.matrix(self._f).inverted() @ Vector(w)
        self.rng = random.Random(seed)
        self.actions = self._track(beats, "action", "idle")
        self.exprs = self._track(beats, "expression", "neutral")
        self.looks = self._track(beats, "look_at", None)
        self.points = self._track(beats, "point_at", None)  # optional: aim gestures apart from the gaze
        self.speech = sorted((s["start"], s["end"]) for s in speech)
        self.accents = sorted(b["frame"] for b in beats if b.get("accent"))
        self.blinks = self._blinks()
        self.fidgets = self._fidgets(beats)
        self.saccades = self._saccades()
        self.syll = self._syllables()
        self.phase = self.rng.uniform(0, 6.28)

    def _segments(self, beats):
        segs, pos, yaw = [], self.base_pos.copy(), self.base_yaw
        for b in sorted(beats, key=lambda b: b["frame"]):
            if "walk_to" not in b:
                continue
            p1 = Vector((b["walk_to"][0], b["walk_to"][1], pos.z))
            d = p1 - pos
            if d.length < 1e-3:
                continue
            f1 = b["frame"] + max(2.0, d.length / b.get("speed", WALK_SPEED) * FPS)
            head = math.atan2(d.x, -d.y)  # facing 0 looks down -Y
            end = math.radians(b["facing"]) if "facing" in b else head
            segs.append({"f0": b["frame"], "f1": f1, "p0": pos.copy(), "p1": p1, "yaw0": yaw, "head": head,
                         "end": end, "len": d.length})
            pos, yaw = p1, end
        return segs

    def root(self, f):
        """(world position, yaw rad, distance walked m, walk weight 0..1) at shot frame f."""
        pos, yaw, dist, w = self.base_pos.copy(), self.base_yaw, 0.0, 0.0
        for s in self.segs:
            if f < s["f0"]:
                break
            if f >= s["f1"]:
                pos, dist = s["p1"].copy(), dist + s["len"]
                yaw = _lerp_angle(s["head"], s["end"], _ss((f - s["f1"]) / 10.0))
                continue
            u = (f - s["f0"]) / (s["f1"] - s["f0"])
            e = 0.7 * u + 0.3 * _ss(u)
            pos, dist = s["p0"].lerp(s["p1"], e), dist + s["len"] * e
            yaw = _lerp_angle(s["yaw0"], s["head"], _ss((f - s["f0"]) / 8.0))
            w = min(_ss((f - s["f0"]) / 6.0), _ss((s["f1"] - f) / 6.0))
            break
        return pos, yaw, dist, w

    def matrix(self, f):
        pos, yaw, _, _ = self.root(f)
        return Matrix.LocRotScale(pos, Euler((0, 0, yaw)), self.scale)

    def _walk(self, f, p):
        _, _, dist, w = self.root(f)
        if w <= 0:
            return p
        u = (dist / self.scale.x / (2 * STEP)) % 1.0
        for s, ph in (("L", 0.0), ("R", 0.5)):
            v = (u + ph) % 1.0
            if v < 0.5:   # stance: the foot stays put in the world while the body passes over it
                y, z = -STEP / 2 + STEP * v / 0.5, 0.0
            else:         # swing: lift and reach forward
                q = (v - 0.5) / 0.5
                y, z = STEP / 2 - STEP * _ss(q), 0.07 * math.sin(math.pi * q)
            p[f"foot_{s}"] = p[f"foot_{s}"] + Vector((0, y * w, z * w))
        c = math.cos(2 * math.pi * u)
        p["pelvis_off"] += Vector((0, 0, -0.022 * w * (0.5 + 0.5 * math.cos(4 * math.pi * u))))
        p["pelvis_rot"] += Vector((0, 0, 6 * w * c))
        p["chest_rot"] += Vector((4 * w, 0, -5 * w * c))
        p["head_rot"] += Vector((-2 * w, 0, 2 * w * c))
        for s, sx in (("L", 1), ("R", -1)):
            p[f"hand_{s}"] += Vector((0, 0.11 * w * c * sx, 0.02 * w * max(0.0, -c * sx)))
        return p

    @staticmethod
    def _track(beats, key, default):
        tr = [(0, default)]
        for b in sorted(beats, key=lambda b: b["frame"]):
            if key in b:
                if b["frame"] == 0:
                    tr[0] = (0, b[key])
                else:
                    tr.append((b["frame"], b[key]))
        return tr

    def _blinks(self):
        out, f = [], self.rng.randint(8, 30)
        while f < self.n:
            out.append(f)
            f += self.rng.randint(55, 130)
        for i, (fr, tgt) in enumerate(self.looks[1:]):  # blink on gaze shifts
            out.append(fr + 1)
        return sorted(out)

    def _fidgets(self, beats):
        """Small unscripted moves (weight shift, head tilt, shoulder roll) wherever no beat lands
        for a while, so nobody freezes between story beats: (frame, kind, sign)."""
        busy = sorted(b["frame"] for b in beats)
        out, f = [], self.rng.randint(20, 40)
        while f < self.n - 10:
            if all(abs(f - b) > 18 for b in busy):
                out.append((f, self.rng.choice(("shift", "tilt", "roll", "nod")), self.rng.choice((-1, 1))))
            f += self.rng.randint(38, 70)
        return out

    def _saccades(self):
        """Tiny eye darts every 0.4-1.2 s (eyes are never perfectly still): (frame, dx, dy)."""
        out, f = [], self.rng.randint(5, 20)
        while f < self.n:
            out.append((f, self.rng.uniform(-0.14, 0.14), self.rng.uniform(-0.08, 0.08)))
            f += self.rng.randint(12, 36)
        return out

    def _life(self, f, p):
        """Continuous secondary acting on top of the actions: fidgets, talking beat gestures that
        follow the syllables, and accent hits on narration-cued beats."""
        for f0, kind, sg in self.fidgets:
            k = _env(f, f0, f0 + 10) * (1 - _env(f, f0 + 26, f0 + 40))
            if k <= 0:
                continue
            if kind == "shift":
                p["pelvis_off"] += Vector((0.025 * sg * k, 0, -0.006 * k))
                p["pelvis_rot"] += Vector((0, -3 * sg * k, 0))
                p["spine_rot"] += Vector((0, 2 * sg * k, 0))
            elif kind == "tilt":
                p["head_rot"] += Vector((0, 7 * sg * k, 2 * sg * k))
            elif kind == "roll":
                p["shrug"] += 0.35 * k
                p["chest_rot"] += Vector((-2 * k, 0, 3 * sg * k))
            else:
                p["head_rot"] += Vector((5 * k, 0, 0))
        if any(a - 8 <= f < b + 10 for a, b in self.speech):
            busy = {s for s in ("L", "R") if p[f"point_{s}"] > 0.05} | {h[0] for h in self.holds if h[1] <= f < h[2]}
            prev_g, cur_g, k = self._gesture_at(f)
            for side, sx in (("R", -1), ("L", 1)):
                if side in busy:
                    continue
                for key in ("hand", "hand_rot", "head", "curl"):
                    a, b = GESTURES[prev_g].get((side, key)), GESTURES[cur_g].get((side, key))
                    if a is None and b is None:
                        continue
                    z = 0.0 if key == "curl" else Vector((0, 0, 0))
                    a = z if a is None else (Vector(a) * Vector((sx * -1, 1, 1)) if key == "hand" else a)
                    b = z if b is None else (Vector(b) * Vector((sx * -1, 1, 1)) if key == "hand" else b)
                    v = a + (b - a) * k if key == "curl" else Vector(a).lerp(Vector(b), k)
                    if key == "hand":
                        p[f"hand_{side}"] += v
                    elif key == "hand_rot":
                        p[f"hand_rot_{side}"] += Vector((v.x, v.y * -sx, v.z * -sx))
                    elif key == "curl":
                        p[f"curl_{side}"] += v
            hp = Vector(GESTURES[prev_g].get("head", (0, 0, 0))).lerp(Vector(GESTURES[cur_g].get("head", (0, 0, 0))), k)
            p["head_rot"] += hp
        for a in self.accents:
            hit = _overshoot(f / FPS, a / FPS, a / FPS + 0.25) * (1 - _env(f, a + 10, a + 22))
            if hit <= 0:
                continue
            p["head_rot"] += Vector((7 * hit, 0, 0))
            p["chest_rot"] += Vector((4 * hit, 0, 0))
            p["pelvis_off"] += Vector((0, 0, -0.012 * hit))
            p["accent"] = max(p.get("accent", 0.0), hit)
        return p

    def _gesture_at(self, f):
        """Talking as pose-to-pose: a held gesture per phrase chunk (15-24 frames), changed with a
        fast eased snap (overshoot, ~5 frames). Returns (previous, current, blend)."""
        if not hasattr(self, "_gkeys"):
            rng = random.Random(self.phase)
            self._gkeys = []
            for a, b in self.speech:
                g, fr = "rest", a - 4
                while fr < b - 6:
                    g = rng.choice([x for x in GESTURE_CYCLE if x != g])
                    self._gkeys.append((fr, g))
                    fr += rng.randint(15, 24)
                self._gkeys.append((b + 2, "rest"))
            self._gkeys.sort()
        prev, cur, start = "rest", "rest", -999
        for fr, g in self._gkeys:
            if fr <= f:
                prev, cur, start = cur, g, fr
        return prev, cur, _overshoot((f - start) / FPS, 0.0, 0.2)

    def _syllables(self):
        """Per speech range: (frame, viseme dict) keys every 3-5 frames, mouth shut at 'word gaps'."""
        keys = []
        shapes = [{"mouth_open": 0.75}, {"mouth_wide": 0.7, "mouth_open": 0.2}, {"mouth_narrow": 0.7, "mouth_open": 0.15},
                  {"mouth_open": 0.45, "mouth_wide": 0.2}, {"mouth_o": 0.6, "mouth_open": 0.1}, {}]
        for a, b in self.speech:
            f = a
            since_gap = 0
            while f < b:
                if since_gap > self.rng.randint(7, 12):
                    keys.append((f, {}))
                    since_gap = 0
                    f += 3
                    continue
                sh = dict(self.rng.choice(shapes[:-1]))
                amp = self.rng.uniform(0.6, 1.0)
                keys.append((f, {k: v * amp for k, v in sh.items()}))
                step = self.rng.randint(4, 6)
                f += step
                since_gap += step
            keys.append((b, {}))
        return keys

    def _active(self, track, f):
        cur = track[0]
        prev = None
        for item in track:
            if item[0] <= f:
                prev, cur = cur, item
        return cur, prev

    def pose(self, f):
        t = f / FPS
        self._f = f
        p = base_pose()
        # 1. idle life
        br = math.sin(2 * math.pi * 0.23 * t + self.phase)
        sway = math.sin(2 * math.pi * 0.11 * t + self.phase * 0.7)
        p["chest_rot"] += Vector((0.8 * br, 0, 0))  # breath only: holds must read as holds
        p["shrug"] += 0.04 * (br + 1)
        p["pelvis_off"] += Vector((0.003 * sway, 0, -0.004))
        p["head_rot"] += Vector((0, 0.3 * sway, 0))
        # 2. actions (crossfade from the previous one)
        (fa, act), prev = self._active(self.actions, f)
        tgt_name = self._active(self.points, f)[0][1] or self._active(self.looks, f)[0][1]
        held = [sd for sd, a, b in self.holds if a <= f < b]
        ctx = {"to_local": self.to_local, "target": self.resolve(tgt_name, f) if tgt_name else None,
               "held": held[0] if held else None}
        cur = ACTIONS[act](t - fa / FPS, self._dur(self.actions, fa), _copy(p), ctx)
        w = _ss((f - fa) / BLEND) if prev else 1.0
        if prev and w < 1:
            fp, pact = prev
            old = ACTIONS[pact](t - fp / FPS, self._dur(self.actions, fp), _copy(p), ctx)
            p = blend_pose(old, cur, w)
        else:
            p = cur
        p = self._walk(f, p)
        p = self._life(f, p)
        if self.seat:
            p = _seated(p, self.seat)
        elif self.kneel:
            p = _kneeling(p)
        for side, a, b in self.holds:
            if a <= f < b:
                p[f"curl_{side}"] = 0.8
                p[f"point_{side}"] = 0.0
        # 3. look-at (eyes lead by 4 frames)
        p["look"] = self._look(f)
        head_look = self._look(f - 4)
        yaw, pitch = head_look
        p["head_rot"] += Vector((-pitch * 0.6, 0, yaw * 0.6))
        p["neck_rot"] += Vector((-pitch * 0.25, 0, yaw * 0.25))
        p["chest_rot"] += Vector((0, 0, yaw * 0.15))
        p["pelvis_rot"] += Vector((0, 0, yaw * 0.08))
        # 4. face
        # eyes cover what the (delayed) head/neck/chest turn has not yet covered
        p["face"] = self._face(f, p["look"][0] - 0.93 * yaw, p["look"][1] - 0.7 * pitch)
        return p

    def _dur(self, track, start):
        later = [fr for fr, _ in track if fr > start]
        return ((later[0] if later else self.n) - start) / FPS

    def _look_angles(self, f):
        (fl, tgt), _ = self._active(self.looks, max(0, f))
        if tgt is None:
            return (0.0, 0.0)
        d = self.matrix(max(0, f)).inverted() @ self.resolve(tgt, max(0, f)) - Vector((0, 0.0, BM.HEAD_C.z))
        yaw = math.degrees(math.atan2(d.x, -d.y))
        pitch = math.degrees(math.atan2(d.z, max(1e-4, math.hypot(d.x, d.y))))
        return (max(-75, min(75, yaw)), max(-35, min(35, pitch)))

    def _look(self, f):
        """Smoothed (yaw, pitch) towards the active look target: quick saccade-like ease."""
        (fl, _), prev = self._active(self.looks, max(0, f))
        cur = self._look_angles(f)
        if prev is None:
            return cur
        old = self._look_angles(fl - 1)
        w = _ss((f - fl) / 6.0)
        return (old[0] + (cur[0] - old[0]) * w, old[1] + (cur[1] - old[1]) * w)

    def _accent_face(self, f):
        return max([_env(f, a - 2, a + 2) * (1 - _env(f, a + 12, a + 24)) for a in self.accents] or [0.0])

    def _face(self, f, eye_yaw, pitch):
        (fe, ex), prev = self._active(self.exprs, f)
        vals = {k: 0.0 for k in ("smile", "frown", "mouth_o", "mouth_open", "mouth_wide", "mouth_narrow",
                                 "brow_raise_L", "brow_raise_R", "brow_angry", "look_y")}
        cur = E.EXPRESSIONS[ex]
        w = _ss((f - fe) / 6.0) if prev else 1.0
        old = E.EXPRESSIONS[prev[1]] if prev else {}
        for k in vals:
            vals[k] = old.get(k, 0.0) * (1 - w) + cur.get(k, 0.0) * w
        # speech visemes ride on top of the expression (expression mouth eases back while talking)
        talking = any(a <= f < b for a, b in self.speech)
        if self.syll:
            prev_k = None
            for fr, sh in self.syll:
                if fr <= f:
                    prev_k = (fr, sh)
                else:
                    nxt = (fr, sh)
                    break
            else:
                nxt = None
            if prev_k:
                u = 1.0 if not nxt else _ss((f - prev_k[0]) / max(1, nxt[0] - prev_k[0]))
                for k in ("mouth_open", "mouth_wide", "mouth_narrow", "mouth_o"):
                    a = prev_k[1].get(k, 0.0)
                    b = nxt[1].get(k, 0.0) if nxt else 0.0
                    v = a + (b - a) * u
                    if talking or v > 0.01:
                        vals[k] = vals[k] * 0.35 + v
        # blinks: 2 frames closing, 1 closed, 3 opening
        bl = 0.0
        for b in self.blinks:
            d = f - b
            if -2 <= d <= 4:
                bl = max(bl, {-2: 0.4, -1: 0.85, 0: 1.0, 1: 0.8, 2: 0.45, 3: 0.2, 4: 0.05}[d])
        vals["blink_L"] = vals["blink_R"] = bl
        dx = dy = 0.0
        for fs, sx_, sy_ in self.saccades:  # 2-frame dart, then hold
            if fs <= f:
                u = _ss((f - fs) / 2.0)
                dx, dy = dx + (0.3 * sx_ - dx) * u, dy + (0.3 * sy_ - dy) * u
        acc = self._accent_face(f)
        for k in ("brow_raise_L", "brow_raise_R"):
            vals[k] += 0.6 * acc
        vals["look_x"] = max(-1, min(1, eye_yaw / 22.0 + dx))
        vals["look_y"] = max(-1, min(1, vals["look_y"] + pitch / 25.0 + dy))
        return vals


# ------------------------------------------------------------------ bake
def _rest3(pb):
    return pb.bone.matrix_local.to_3x3()


def _local_rot(pb, pitch, roll, yaw):
    """Character-space rotation (degrees) -> pose-bone local Euler."""
    R = Euler((math.radians(pitch), math.radians(roll), math.radians(yaw)), "XYZ").to_matrix()  # Rz@Ry@Rx
    B = _rest3(pb)
    return (B.inverted() @ R @ B).to_euler("XYZ")


def _local_loc(pb, offset):
    return _rest3(pb).inverted() @ Vector(offset)


def _seated(p, seat):
    """Sitting posture: pelvis down onto the seat, thighs forward, shins hanging. Short legs
    (kids on adult seats) leave the feet dangling instead of reaching the floor."""
    HIP_Z, ANKLE_Z = BM.HIP.z, BM.ANKLE.z
    thigh, shin = HIP_Z - BM.KNEE.z, BM.KNEE.z - ANKLE_Z
    p["pelvis_off"] += Vector((0, 0, seat - HIP_Z))
    for s in ("L", "R"):
        ankle_z = max(ANKLE_Z, seat - shin)
        p[f"foot_{s}"] = p[f"foot_{s}"] + Vector((0, -0.92 * thigh, ankle_z - ANKLE_Z))
    p["spine_rot"] += Vector((-4, 0, 0))  # settle back into the seat
    # resting hands go to the lap and elbows tuck in, clear of the armrests; a hand that is
    # gesturing (far from rest) keeps its pose
    for s, sx in (("L", 1), ("R", -1)):
        lap = Vector((0.11 * sx, -0.19, HIP_Z + 0.09))
        w = max(0.0, 1.0 - (p[f"hand_{s}"] - HAND_REST[s]).length / 0.2)
        p[f"hand_{s}"] = p[f"hand_{s}"] + (lap - HAND_REST[s]) * w
        p[f"pole_{s}"] = p[f"pole_{s}"].lerp(Vector((0.22 * sx, 0.25, SH.z - 0.3)), w)
        p[f"hand_rot_{s}"] = p[f"hand_rot_{s}"].lerp(Vector((-85, -90 * sx, 10 * sx)), w)  # fingers along the thigh
        p[f"curl_{s}"] += (0.8 - p[f"curl_{s}"]) * w
    return p


def _kneeling(p):
    """Down on one knee (the right): left foot planted forward with the thigh level, right knee on
    the floor under the hip and its shin lying back along the floor."""
    shin = BM.KNEE.z - BM.ANKLE.z
    p["pelvis_off"] += Vector((0, 0.02, shin + 0.06 - BM.HIP.z))
    p["foot_L"] = p["foot_L"] + Vector((0, -0.30, 0))
    p["foot_R"] = p["foot_R"] + Vector((0, 0.30, -0.02))
    p["spine_rot"] += Vector((6, 0, 0))  # lean in towards whoever they kneel for
    return p


def _soft_reach(p):
    """Soft IK: wrist targets near full extension ease in asymptotically instead of locking the
    elbow straight (that lock is what reads as a snap / pop)."""
    for s, sx in (("L", 1), ("R", -1)):
        sh = Vector((SH.x * sx, 0.0, SH.z))
        v = p[f"hand_{s}"] - sh
        d, soft = v.length, 0.88 * ARM_REACH
        if d > soft:
            span = ARM_REACH * 0.995 - soft
            p[f"hand_{s}"] = sh + v.normalized() * (soft + span * (1 - math.exp(-(d - soft) / span)))
    return p


SMOOTHED = ("hand_L", "hand_R", "hand_rot_L", "hand_rot_R", "pole_L", "pole_R", "head_rot", "neck_rot",
            "chest_rot", "spine_rot", "curl_L", "curl_R", "point_L", "point_R", "shrug")


def _smooth(prev, p):
    """One-pole filter on the upper body: removes crossfade kinks and gives hands a touch of drag
    (follow-through). Feet and pelvis stay raw so planted feet never slide."""
    if prev is None:
        return p
    for k in SMOOTHED:
        a, b = prev[k], p[k]
        p[k] = a.lerp(b, SMOOTH) if isinstance(b, Vector) else a + (b - a) * SMOOTH
    return p


def bake(perf, frame_offset=1):
    rig = perf.rig
    P = rig.pose.bones
    rest_wrist = {s: P[f"hand_ik.{s}"].bone.head_local.copy() for s in ("L", "R")}
    rest_pole = {s: P[f"elbow_pole.{s}"].bone.head_local.copy() for s in ("L", "R")}
    prev = None
    for f in range(perf.n):
        p = _soft_reach(perf.pose(f))
        prev = p = _smooth(prev, p)
        fr = f + frame_offset
        if perf.segs:
            pos, yaw, _, _ = perf.root(f)
            rig.location, rig.rotation_euler.z = pos, yaw
            rig.keyframe_insert("location", frame=fr)
            rig.keyframe_insert("rotation_euler", index=2, frame=fr)
        if perf.segs or perf.seat or perf.kneel:
            for s in ("L", "R"):
                ft = P[f"foot_ik.{s}"]
                ft.location = _local_loc(ft, p[f"foot_{s}"])
                ft.keyframe_insert("location", frame=fr)
        P["pelvis"].location = _local_loc(P["pelvis"], p["pelvis_off"])
        P["pelvis"].keyframe_insert("location", frame=fr)
        for b in ("pelvis", "spine", "chest", "neck", "head"):
            P[b].rotation_euler = _local_rot(P[b], *p[f"{b}_rot"])
            P[b].keyframe_insert("rotation_euler", frame=fr)
        for s, sx in (("L", 1), ("R", -1)):
            sh = P[f"shoulder.{s}"]
            sh.rotation_euler = _local_rot(sh, 0, -10 * p["shrug"] * sx, 0)
            sh.keyframe_insert("rotation_euler", frame=fr)
            ik = P[f"hand_ik.{s}"]
            ik.location = _local_loc(ik, p[f"hand_{s}"] - rest_wrist[s])
            ik.rotation_euler = _local_rot(ik, *p[f"hand_rot_{s}"])
            ik.keyframe_insert("location", frame=fr)
            ik.keyframe_insert("rotation_euler", frame=fr)
            pole = P[f"elbow_pole.{s}"]
            pole.location = _local_loc(pole, p[f"pole_{s}"] - rest_pole[s])
            pole.keyframe_insert("location", frame=fr)
            # fingers: curl about each finger's local X (roll aligned to the palm normal)
            for fn in FINGER_NAMES:
                c = p[f"curl_{s}"]
                if fn == "index":
                    c = c * (1 - p[f"point_{s}"])
                elif fn != "thumb":
                    c = c + (0.95 - c) * p[f"point_{s}"]
                segs = ("1", "2")
                for seg, k in zip(segs, (55, 70) if fn != "thumb" else (20, 30)):
                    pb = P[f"{'thumb' if fn == 'thumb' else 'f_' + fn}_{seg}.{s}"]
                    pb.rotation_euler = Euler((math.radians(k * (c - 0.25)), 0, 0), "XYZ")
                    pb.keyframe_insert("rotation_euler", frame=fr)
        for k, v in p["face"].items():
            rig[k] = v
            rig.keyframe_insert(f'["{k}"]', frame=fr)
