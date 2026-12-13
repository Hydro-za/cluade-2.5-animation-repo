"""Artist-made 3D characters: a production rig (.blend) appended per character and driven by the cfb_char Timeline.

A character.yaml with a `rig:` block uses this module instead of the procedural cfb_char body:

    rig:
      blend: ellie.blend          # in assets/rigs/ (fetched by scripts/production/fetch_rigs.py, never in git)
      collection: CH-ellie        # the character collection inside the .blend
      height: 1.62                # metres in our sets (the rig is scaled to it)
    faces:                        # preset -> one or more pose actions from the rig's own library
      neutral: [face_default]
      happy: [face_excited]
    mouth: {open: Mouth_Aa, wide: mouth_Ee, round: mouth_Oo}   # viseme actions (lip-sync and talk chatter)
    blink: eyemask_closed
    hands: hand_relax             # constant finger pose

Body acting (idle, walk, gestures, holds, gaze, grounding) is the cfb_char Timeline, unchanged: its abstract bones
(degrees; x = pitch forward, y = twist toward the character's left, z = lateral outward, same for both sides) are
mapped onto the rig's FK controls by AXES below. Faces are the rig's own pose library, blended per frame.
Rigs are CloudRig (Blender Studio); arms, legs and spine are switched to FK so poses are exact.
"""
from __future__ import annotations

import math
import re
import zlib
from pathlib import Path

import bpy
from mathutils import Matrix, Quaternion, Vector

import cfb_core as C
import cfb_char as K
import cfcommon as cf

RIGS = Path(__file__).resolve().parents[5] / "assets" / "rigs"      # clipfact-shorts/assets/rigs

CTRL = {"hips": "MSTR-Spine_Hips", "spine": "FK-Spine", "chest": "FK-Chest", "neck": "FK-Neck", "head": "FK-Head",
        "clav.L": "FK-Shoulder.L", "clav.R": "FK-Shoulder.R", "upper_arm.L": "FK-UpperArm.L",
        "upper_arm.R": "FK-UpperArm.R", "fore_arm.L": "FK-Forearm.L", "fore_arm.R": "FK-Forearm.R",
        "hand.L": "FK-Wrist.L", "hand.R": "FK-Wrist.R", "thigh.L": "FK-Thigh.L", "thigh.R": "FK-Thigh.R",
        "shin.L": "FK-Knee.L", "shin.R": "FK-Knee.R", "foot.L": "FK-Foot.L", "foot.R": "FK-Foot.R"}
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
# (pitch, twist, lateral) axes in the rig's rest (T-pose) armature space; front is -Y, the character's left is +X
_SP = (X, Z, Y)
AXES = {"hips": _SP, "spine": _SP, "chest": _SP, "neck": _SP, "head": _SP,
        "clav.L": (-Z, X, -Y), "clav.R": (Z, -X, Y),
        "upper_arm.L": (-X, -Z, -Y), "upper_arm.R": (-X, Z, Y),          # applied after the arm is dropped (BASE)
        "fore_arm.L": (-Z, X, -Y), "fore_arm.R": (Z, -X, Y),             # in the T-pose frame of the upper arm
        "hand.L": (-Z, X, -Y), "hand.R": (Z, -X, Y),
        "thigh.L": (-X, -Z, -Y), "thigh.R": (-X, Z, Y), "shin.L": (-X, -Z, -Y), "shin.R": (-X, Z, Y),
        "foot.L": (-X, -Z, -Y), "foot.R": (-X, Z, Y)}
ARM_DROP = 78                                                            # T-pose -> arms hanging
SKIP = re.compile(r"^(IK-|PRP-|MSTR-Spine|root$|Properties)")


def _q(axis, deg):
    return Quaternion(axis, math.radians(deg))


def _channels(act):
    """{(data_path, index): value} of a one-frame pose action (layered actions, Blender 4.4+)."""
    f = act.frame_range[0]
    out = {}
    for layer in act.layers:
        for st in layer.strips:
            for cb in st.channelbags:
                for fc in cb.fcurves:
                    out[(fc.data_path, fc.array_index)] = fc.evaluate(f)
    return out


def _curves(idb, data, f0):
    """Key every channel of `data` {(path, index): [value per frame]} at once (fast: foreach_set, linear)."""
    ad = idb.animation_data or idb.animation_data_create()
    if ad.action is None:
        ad.action = bpy.data.actions.new(f"{idb.name}_perf")
    for (path, idx), vals in data.items():
        fc = ad.action.fcurve_ensure_for_datablock(idb, path, index=idx)
        fc.keyframe_points.clear()
        fc.keyframe_points.add(len(vals))
        co = []
        for i, v in enumerate(vals):
            co += [f0 + i, v]
        fc.keyframe_points.foreach_set("co", co)
        fc.keyframe_points.foreach_set("interpolation", [1] * len(vals))   # LINEAR: keys are already per frame
        fc.update()


class Character:
    def __init__(self, char_dir: Path, uid: str, loc=(0, 0, 0), face="right", camera=None, scale=1.0):
        self.dir, self.id, self.face = Path(char_dir), uid, face
        d = cf._yaml().safe_load((self.dir / "character.yaml").read_text(encoding="utf-8"))
        self.d = d
        rg = d["rig"]
        blend = RIGS / rg["blend"]
        if not blend.exists():
            raise SystemExit(f"{uid}: rig {blend} missing - run scripts/production/fetch_rigs.py")
        want = {a for v in (d.get("faces") or {}).values() for a in (v if isinstance(v, list) else [v])}
        want |= set((d.get("mouth") or {}).values()) | {d.get("blink"), d.get("hands")} - {None}
        with bpy.data.libraries.load(str(blend), link=False) as (src, dst):
            dst.collections = [rg["collection"]]
            dst.actions = [a for a in src.actions if a in want]
        col = dst.collections[0]
        self.acts = {a.name.rsplit(".", 1)[0] if re.search(r"\.\d{3}$", a.name) and a.name.rsplit(".", 1)[0] in want
                     else a.name: a for a in dst.actions}
        missing = want - set(self.acts)
        if missing:
            C.warn(f"{uid}: rig has no actions {sorted(missing)}")
        bpy.context.scene.collection.children.link(col)
        self.arm = next(o for o in col.all_objects if o.type == "ARMATURE" and o.name.startswith("RIG"))
        native_h = max((o.matrix_world @ Vector(c)).z for o in col.all_objects if o.type == "MESH"
                       and o.name.startswith("GEO-") and not o.hide_render for c in o.bound_box)   # GEO-: skip helpers
        self.k = rg.get("height", 1.65) / native_h * scale                # world metres per rig unit
        self.root = bpy.data.objects.new(f"CHR_{uid}", None)
        self.root.location = loc
        self.root.scale = (self.k,) * 3
        C.link(self.root, "CHARACTERS")
        for o in col.all_objects:
            if o.parent is None:
                o.parent = self.root
        pb = self.arm.pose.bones
        for b in pb:                                                    # IK -> FK for arms, legs, spine
            for key in list(b.keys()):
                if re.match(r"ik_(left|right)_(arm|leg)$|ik_spine$", key):
                    b[key] = 0.0
        B = self.arm.data.bones
        self.leg = (B["FK-Thigh.L"].length * self.k, B["FK-Knee.L"].length * self.k)
        self.head_c = Vector((0, 0, B["FK-Head"].head_local.z * self.k))
        self.height = rg.get("height", 1.65) * scale
        self.rig_info = {"height_m": self.height, "head_h": (native_h - B["FK-Head"].head_local.z) * self.k}


class Timeline(K.Timeline):
    def __init__(self, ch, f0, f1, fps):
        super().__init__(ch, f0, f1, fps)
        self.presets = [("neutral", f0)]

    def expression(self, f, eyes=None, mouth=None, hold=None, preset=None):
        super().expression(f, eyes, mouth, hold, preset)
        if preset:
            self.presets.append((preset, f))
            if hold is not None:
                self.presets.append(("neutral", f + hold + 1))

    # ---- bake ------------------------------------------------------------------------------------
    def _face_weights(self):
        """Per-frame {action: weight}: expression cross-fades (5 f), visemes / talk chatter, blinks."""
        ch, n, fps = self.ch, self.n, self.fps
        faces = ch.d.get("faces") or {}
        ev = sorted(self.presets, key=lambda e: e[1])
        cur = [None] * n
        for name, f in ev:
            for i in range(self.idx(f), n):
                cur[i] = name
        def acts(p):
            v = faces.get(p) or faces.get("neutral") or []
            return v if isinstance(v, list) else [v]
        W = [dict() for _ in range(n)]
        prev, t_sw = cur[0], -99
        for i in range(n):
            if i and cur[i] != cur[i - 1]:
                prev, t_sw = cur[i - 1], i
            u = C.smoother(min(1.0, (i - t_sw) / 5)) if t_sw >= 0 else 1.0
            for a in acts(cur[i]):
                W[i][a] = W[i].get(a, 0) + u
            if u < 1:
                for a in acts(prev):
                    W[i][a] = W[i].get(a, 0) + 1 - u
        r = C.seeded(zlib.crc32(ch.id.encode()) + 7)
        syl, mo = 0.0, []
        for i in range(n):
            o = w = rd = 0.0
            if self.vis[i] is not None:
                o, w, rd = self.vis[i]
            elif self.chatter[i]:                                   # no audio: procedural speech (~4.5 syllables/s)
                syl += 2 * math.pi * 4.5 / fps * r.uniform(0.7, 1.3)
                pause = math.sin(i * 2 * math.pi / (fps * 2.3)) > 0.82
                o = 0 if pause else 0.15 + 0.7 * abs(math.sin(syl)) ** 1.5
                w = 0.35 * abs(math.sin(syl * 0.37))
                rd = 0.5 * max(0.0, math.sin(syl * 0.23))
            mo.append((o, w, rd))
        for i in range(1, n):
            mo[i] = tuple(a * 0.6 + b * 0.4 for a, b in zip(mo[i], mo[i - 1]))
        m = ch.d.get("mouth") or {}
        Wm, Wb = [dict() for _ in range(n)], [dict() for _ in range(n)]
        for i in range(n):
            o, w, rd = mo[i]
            for key, v in (("open", o * (1 - 0.5 * rd)), ("wide", w), ("round", rd)):
                if m.get(key) and v > 0.01:
                    Wm[i][m[key]] = Wm[i].get(m[key], 0) + min(1.0, v)
            if ch.d.get("blink") and self.blink[i] > 0:
                Wb[i][ch.d["blink"]] = self.blink[i]
            if ch.d.get("hands"):
                W[i][ch.d["hands"]] = 1.0
        return W, Wm, Wb

    def bake(self, cam_pos=(0, -10, 1.5), others=None, look=None):
        ch, n = self.ch, self.n
        others = others or {}
        rig = ch.arm
        pb = rig.pose.bones
        B = rig.data.bones
        # facing: smoothed turn, as cfb_char
        yaw, cur = [], self._yaw_target(0, cam_pos, others)
        for i in range(n):
            tgt = self._yaw_target(i, cam_pos, others)
            cur += ((tgt - cur + math.pi) % (2 * math.pi) - math.pi) * (0.22 if self.walking[i] < 0.3 else 0.35)
            yaw.append(cur)
        data = {}
        for j in range(3):
            data[("location", j)] = [self.loc[i][j] + (max(0.0, self.lift[i]) if j == 2 else 0) for i in range(n)]   # hops lift the whole body
        data[("rotation_euler", 2)] = yaw
        _curves(ch.root, data, self.f0)
        # body: abstract rotations -> FK control quaternions
        ctrl = {b: c for b, c in CTRL.items() if c in B}                # some rigs have no neck etc.
        rest = {b: B[c].matrix_local.to_3x3() for b, c in ctrl.items()}
        base = {"upper_arm.L": _q(Y, ARM_DROP), "upper_arm.R": _q(-Y, ARM_DROP)}
        l1, l2 = ch.leg
        hc = ch.head_c
        body = {}
        torso_z = []
        eyes = []                                                     # eye target (MSTR-TGT-Eyes) in armature space
        hd = B["FK-Head"].head_local
        r = C.seeded(zlib.crc32(ch.id.encode()) + 3)
        sacc, f_ = [Vector()] * n, 0
        while f_ < n:                                                 # saccades: small darts held 0.6-2.4 s
            dur = r.randint(int(0.6 * self.fps), int(2.4 * self.fps))
            v = Vector((r.uniform(-0.05, 0.05), 0, r.uniform(-0.03, 0.03)))
            for g in range(f_, min(n, f_ + dur)):
                sacc[g] = v
            f_ += dur
        for i in range(n):
            x, y, z = self.loc[i]
            wk = min(1.0, self.walking[i])
            rot = {}
            for b in K.POSE_BONES:
                p, mo = self.pose[b][i], self.motion[b][i]
                k = (1 - 0.85 * wk) if b not in ("head", "neck") else 1.0
                rot[b] = [p[j] * k + mo[j] for j in range(3)]
            lk = look or self.look
            tgt = Vector(cam_pos) if lk == "camera" else (Vector(others[lk][min(i, len(others[lk]) - 1)]) + Vector((0, 0, hc.z * 0.95))
                                                           if lk in others else None)
            if tgt is not None:                                        # gaze: head + neck take the turn
                d = tgt - Vector((x, y, z + hc.z))
                lx = Matrix.Rotation(-yaw[i], 3, "Z") @ d
                ang = math.degrees(math.atan2(lx.x, -lx.y))
                elev = math.degrees(math.atan2(d.z, max(0.05, Vector((d.x, d.y)).length)))
                ht = max(-70.0, min(70.0, 0.85 * ang)) * (1 - 0.6 * wk)
                rot["neck"][1] += 0.4 * ht
                rot["head"][1] += 0.6 * ht
                rot["head"][0] -= 0.6 * elev
            if tgt is not None:                                        # eyes on the target itself
                Mr = Matrix.LocRotScale(Vector((x, y, z)), Matrix.Rotation(yaw[i], 3, "Z").to_quaternion(), Vector((ch.k,) * 3))
                e = Mr.inverted() @ tgt
            else:                                                      # straight ahead of the posed head
                tw = math.radians(rot["head"][1] + rot["neck"][1])
                pt = math.radians(rot["head"][0] + rot["neck"][0])
                e = hd + Vector((math.sin(tw) * math.cos(pt), -math.cos(tw) * math.cos(pt), -math.sin(pt))) * 1.5
            eyes.append(e + sacc[i] * max(0.4, (e - hd).length))
            hts = []                                                   # auto-ground: lowest ankle on the floor
            for s in "LR":
                a_ = math.radians(rot[f"thigh.{s}"][0])
                b_ = math.radians(rot[f"shin.{s}"][0])
                hts.append(l1 * math.cos(a_) + l2 * math.cos(a_ + b_))
                rot[f"foot.{s}"][0] -= rot[f"thigh.{s}"][0] + rot[f"shin.{s}"][0]      # sole stays level
            torso_z.append(max(hts) - (l1 + l2) + min(0.0, self.lift[i]))
            if "neck" not in ctrl:
                rot["head"] = [h + k for h, k in zip(rot["head"], rot["neck"])]
            for b, c in ctrl.items():
                px, ty, lz = AXES[b]
                v = rot[b]
                q = _q(lz, v[2]) @ _q(px, v[0]) @ _q(ty, v[1])
                if b in base:
                    q = q @ base[b]
                R = rest[b]
                ql = (R.inverted() @ q.to_matrix() @ R).to_quaternion()
                body.setdefault(c, []).append(ql)
        data = {}
        for c, qs in body.items():
            pb[c].rotation_mode = "QUATERNION"
            for j in range(4):
                data[(f'pose.bones["{c}"].rotation_quaternion', j)] = [q[j] for q in qs]
        Rt = B["MSTR-Spine_Torso"].matrix_local.to_3x3().inverted()
        for j in range(3):
            data[('pose.bones["MSTR-Spine_Torso"].location', j)] = [(Rt @ Vector((0, 0, tz / ch.k)))[j] for tz in torso_z]
        if "MSTR-TGT-Eyes" in B:                                       # parent switch 0 = root (static): rest space
            et = B["MSTR-TGT-Eyes"]
            Re = et.matrix_local.to_3x3().inverted()
            for j in range(3):
                data[('pose.bones["MSTR-TGT-Eyes"].location', j)] = [(Re @ (e - et.head_local))[j] for e in eyes]
        # face: the rig's pose library, weighted per frame, as deltas from rest
        layers = self._face_weights()                             # expression (additive), mouth, blink (override)
        used = {a for L in layers for w in L for a in w}
        deltas = {}
        rest_v = {}
        for a in used:
            if a not in ch.acts:
                continue
            for key, v in _channels(ch.acts[a]).items():
                path, idx = key
                mt = re.match(r'pose\.bones\["([^"]+)"\]', path)
                if mt and (mt.group(1) in body or SKIP.match(mt.group(1))):
                    continue
                if key not in rest_v:
                    try:
                        r0 = rig.path_resolve(path)
                    except ValueError:
                        continue
                    rest_v[key] = r0[idx] if hasattr(r0, "__len__") else r0
                dv = v - rest_v[key]
                if abs(dv) > 1e-5:
                    deltas.setdefault(a, {})[key] = dv
        W, Wm, Wb = layers
        keys = {k for dl in deltas.values() for k in dl}
        for key in keys:
            r0 = rest_v[key]
            col = []
            for i in range(n):
                v = r0 + sum(w * deltas.get(a, {}).get(key, 0.0) for a, w in W[i].items())
                for L in (Wm[i], Wb[i]):                          # mouth / blink replace what they touch: no double lids
                    t = [(a, w) for a, w in L.items() if key in deltas.get(a, {})]
                    if t:
                        tw = sum(w for _, w in t)
                        tgt = r0 + sum(w * deltas[a][key] for a, w in t) / max(tw, 1.0)
                        v += (tgt - v) * min(1.0, tw)
                col.append(v)
            data[key] = col
        _curves(rig, data, self.f0)
