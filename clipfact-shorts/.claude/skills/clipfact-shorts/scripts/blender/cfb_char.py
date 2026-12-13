"""ClipFact 2D cut-out character rig in Blender: illustrated part cards parented to an armature, billboarded to the
camera, lit by the scene, with eye/mouth atlases driven by custom properties (facial controls) and procedural
performances (idle, walk, talk, point, shrug, surprise, lean) baked to keyframes.

Parts come from char_draw.py (assets/characters/<id>/parts/rig.json). The same parts are used in every shot, so a
character can never drift in design between shots.

Rig anatomy
  CHR_<id>            empty: world position; Locked Track (-Y to camera, Z locked) = billboard
   └ CHRFLIP_<id>     empty: scale.x = +1 faces screen-right, -1 faces screen-left
      └ RIG_<id>      armature: root > hips > spine > head ; spine > upper_arm_{near,far} > fore_arm_{..};
                      hips > thigh_{near,far} > shin_{near,far}. Bones lie in the card plane, local Z = card normal,
                      so every bend is a rotation about local Z (degrees, + = counter-clockwise on screen when facing right)
      custom props on RIG: eyes (int), mouth (int)  -> drivers on the atlas Mapping nodes
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

import cfb_core as C

DEPTH = {  # card-normal offsets in metres: + = further from camera
    "upper_arm_far": 0.018, "fore_arm_far": 0.020, "thigh_far": 0.012, "shin_far": 0.013,
    "thigh_near": 0.008, "shin_near": 0.009, "torso": 0.0,
    "upper_arm_near": -0.008, "fore_arm_near": -0.006, "head": -0.011, "eyes": -0.014, "mouth": -0.014,
}
EYES = ["open", "blink", "wide", "happy", "angry", "sad", "side", "squint"]
MOUTHS = ["A", "B", "C", "D", "E", "F", "G", "H", "X", "smile", "frown", "grin"]
PRESETS = {  # expression name -> (eyes, mouth); use {"f": 0, "preset": "shocked"} in a shot spec
    "neutral": ("open", "X"), "happy": ("open", "smile"), "laughing": ("happy", "D"), "whistling": ("happy", "F"),
    "shocked": ("wide", "D"), "angry": ("angry", "grin"), "determined": ("angry", "A"), "smug": ("squint", "smile"),
    "sad": ("sad", "frown"), "worried": ("sad", "B"), "content": ("happy", "smile"), "uneasy": ("squint", "frown"),
}


# ------------------------------------------------------------------------------------------- materials
def shaped_normal(n, l, uv_socket, shape, k=0.65):
    """World normal of a sphere ('sphere', heads) or upright cylinder ('cyl', torsos) inscribed in a flat card, so the
    scene's key light shades one side and highlights the other like a turned form. k: 0 flat .. 1 full roundness."""
    sep = n.new("ShaderNodeSeparateXYZ"); l.new(uv_socket, sep.inputs[0])
    def m(op, a, b=None, val=None):
        nd = n.new("ShaderNodeMath"); nd.operation = op
        for i, x in enumerate((a, b)):
            if x is None:
                continue
            if isinstance(x, (int, float)):
                nd.inputs[i].default_value = x
            else:
                l.new(x, nd.inputs[i])
        nd.use_clamp = False
        return nd.outputs[0]
    nx = m("MULTIPLY", m("SUBTRACT", sep.outputs["X"], 0.5), 2.0 * k)
    nz = m("MULTIPLY", m("SUBTRACT", sep.outputs["Y"], 0.5), 1.0 * k) if shape == "sphere" else 0.0   # half roundness top-bottom: side light models, chin stays clean
    r2 = m("ADD", m("MULTIPLY", nx, nx), m("MULTIPLY", nz, nz) if shape == "sphere" else 0.0)
    ny = m("SQRT", m("MAXIMUM", m("SUBTRACT", 1.0, r2), 0.0))
    geo = n.new("ShaderNodeNewGeometry")                       # card front is local -Y; seen from behind, the bulge is +Y
    side = m("SUBTRACT", m("MULTIPLY", geo.outputs["Backfacing"], 2.0), 1.0)
    comb = n.new("ShaderNodeCombineXYZ")
    l.new(nx, comb.inputs["X"]); l.new(m("MULTIPLY", ny, side), comb.inputs["Y"])
    if shape == "sphere":
        l.new(nz, comb.inputs["Z"])
    vt = n.new("ShaderNodeVectorTransform"); vt.vector_type = "NORMAL"; vt.convert_from = "OBJECT"; vt.convert_to = "WORLD"
    l.new(comb.outputs[0], vt.inputs[0])
    nrm = n.new("ShaderNodeVectorMath"); nrm.operation = "NORMALIZE"; l.new(vt.outputs[0], nrm.inputs[0])
    return nrm.outputs[0]


def card_material(name, img_path, atlas=None, shape=None):
    """Illustrated card, alpha cut-out, scene-lit: diffuse on a shaped normal (sphere head, cylinder torso) so the key
    light models the form, a translucent share so back-lit cards still read, and a low emission floor (CARD_EMIT)."""
    m, n, l = C.new_mat(name)
    if n is None:
        return m
    img = bpy.data.images.load(str(img_path), check_existing=True)
    img.alpha_mode = "STRAIGHT"
    tex = n.new("ShaderNodeTexImage"); tex.image = img; tex.interpolation = "Cubic"; tex.extension = "CLIP"
    uv = n.new("ShaderNodeTexCoord")
    if atlas:
        mp = n.new("ShaderNodeMapping"); mp.name = "atlas"
        mp.inputs["Scale"].default_value = (1 / atlas["cols"], 1 / atlas["rows"], 1)
        mp.inputs["Location"].default_value = (0, (atlas["rows"] - 1) / atlas["rows"], 0)
        l.new(uv.outputs["UV"], mp.inputs["Vector"]); l.new(mp.outputs[0], tex.inputs["Vector"])
    else:
        l.new(uv.outputs["UV"], tex.inputs["Vector"])
    dif = n.new("ShaderNodeBsdfDiffuse"); dif.inputs["Roughness"].default_value = 1.0
    if shape:
        l.new(shaped_normal(n, l, uv.outputs["UV"], shape), dif.inputs["Normal"])
    tr = n.new("ShaderNodeBsdfTranslucent")
    em = n.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = C.CARD_EMIT
    for nd in (dif, tr):
        l.new(tex.outputs["Color"], nd.inputs["Color"])
    tint = n.new("ShaderNodeMix"); tint.data_type = "RGBA"; tint.blend_type = "MULTIPLY"    # floor takes the scene light colour
    tint.inputs["Factor"].default_value = 1.0
    tint.inputs["B"].default_value = (*[1 - 0.4 * (1 - v) for v in C.CARD_TINT["rgb"]], 1)   # refs: heads stay near-white, 40 % scene tint
    l.new(tex.outputs["Color"], tint.inputs["A"]); l.new(tint.outputs["Result"], em.inputs["Color"])
    lit = n.new("ShaderNodeMixShader"); lit.inputs[0].default_value = 0.35       # back-lit cards still read
    l.new(dif.outputs[0], lit.inputs[1]); l.new(tr.outputs[0], lit.inputs[2])
    add = n.new("ShaderNodeAddShader")
    l.new(lit.outputs[0], add.inputs[0]); l.new(em.outputs[0], add.inputs[1])
    trn = n.new("ShaderNodeBsdfTransparent")
    cut = n.new("ShaderNodeMixShader")
    l.new(tex.outputs["Alpha"], cut.inputs[0]); l.new(trn.outputs[0], cut.inputs[1]); l.new(add.outputs[0], cut.inputs[2])
    try:
        m.surface_render_method = "DITHERED"
        m.use_transparent_shadow = True
    except Exception:
        pass
    # atmosphere goes on the lit result only, never on the transparent part
    grp = n.new("ShaderNodeGroup"); grp.node_tree = C.atmos_group()
    l.new(add.outputs[0], grp.inputs[0]); l.new(grp.outputs[0], cut.inputs[2])
    out = n.get("Material Output") or n.new("ShaderNodeOutputMaterial")
    l.new(cut.outputs[0], out.inputs["Surface"])
    return m


def card_mesh(name, w, h, px, py):
    v = [(-px, 0, -py), (w - px, 0, -py), (w - px, 0, h - py), (-px, 0, h - py)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name="UVMap")
    for loop, co in zip(me.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[loop.index].uv = co
    me.update()
    return me


# ------------------------------------------------------------------------------------------- build
class Character:
    def __init__(self, char_dir: Path, uid: str, loc=(0, 0, 0), face="right", camera=None, scale=1.0):
        self.dir = Path(char_dir)
        self.rig_info = json.loads((self.dir / "parts" / "rig.json").read_text())
        self.id = uid
        R = self.rig_info
        J = R["joints"]
        self.hh = R["head_h"]
        self.root = bpy.data.objects.new(f"CHR_{uid}", None)
        self.root.location = loc
        self.root.scale = (scale,) * 3
        C.link(self.root, "CHARACTERS")
        if camera:
            c = self.root.constraints.new("LOCKED_TRACK")
            c.target, c.track_axis, c.lock_axis = camera, "TRACK_NEGATIVE_Y", "LOCK_Z"
        self.flip = bpy.data.objects.new(f"CHRFLIP_{uid}", None)
        self.flip.parent = self.root
        self.flip.scale.x = 1 if face == "right" else -1
        C.link(self.flip, "CHARACTERS")
        arm_data = bpy.data.armatures.new(f"RIG_{uid}")
        self.arm = bpy.data.objects.new(f"RIG_{uid}", arm_data)
        self.arm.parent = self.flip
        C.link(self.arm, "CHARACTERS")
        bpy.context.view_layer.objects.active = self.arm
        bpy.ops.object.mode_set(mode="EDIT")
        eb = arm_data.edit_bones

        def bone(name, head, tail, parent=None):
            b = eb.new(name)
            b.head, b.tail = Vector((head[0], 0, head[1])), Vector((tail[0], 0, tail[1]))
            b.align_roll(Vector((0, -1, 0)))
            if parent:
                b.parent = eb[parent]
            return b

        hip = J["hips"][1]
        neck = J["neck"][1]
        bone("root", (0, 0), (0, hip * 0.5))
        bone("hips", (0, hip), (0, hip + 0.08), "root")
        bone("spine", (0, hip), (0, neck), "hips")
        bone("head", (0, neck), (0, neck + self.hh), "spine")
        for side in ("near", "far"):
            sx, sz = J[f"shoulder_{side}"]
            bone(f"upper_arm_{side}", (sx, sz), (sx, sz - J["upper_arm"]), "spine")
            bone(f"fore_arm_{side}", (sx, sz - J["upper_arm"]), (sx, sz - J["upper_arm"] - J["fore_arm"]), f"upper_arm_{side}")
            hx, hz = J[f"hip_{side}"]
            bone(f"thigh_{side}", (hx, hz), (hx, hz - J["thigh"]), "hips")
            bone(f"shin_{side}", (hx, hz - J["thigh"]), (hx, 0.0), f"thigh_{side}")
        bpy.ops.object.mode_set(mode="OBJECT")
        self.joint = {
            "torso": (0, hip), "head": (0, neck),
            **{f"upper_arm_{s}": tuple(J[f"shoulder_{s}"]) for s in ("near", "far")},
            **{f"fore_arm_{s}": (J[f"shoulder_{s}"][0], J[f"shoulder_{s}"][1] - J["upper_arm"]) for s in ("near", "far")},
            **{f"thigh_{s}": tuple(J[f"hip_{s}"]) for s in ("near", "far")},
            **{f"shin_{s}": (J[f"hip_{s}"][0], J[f"hip_{s}"][1] - J["thigh"]) for s in ("near", "far")},
        }
        bone_for = {"torso": "spine", "head": "head"}
        bpy.context.view_layer.update()
        self.parts = {}
        for part, info in R["parts"].items():
            me = card_mesh(f"{uid}_{part}", info["w"], info["h"], *info["pivot"])
            ob = bpy.data.objects.new(f"{uid}_{part}", me)
            ob.data.materials.append(card_material(f"CFC_{uid}_{part}", self.dir / "parts" / info["file"],
                                                    shape={"head": "sphere", "torso": "cyl"}.get(part)))
            C.link(ob, "CHARACTERS")
            self._parent(ob, bone_for.get(part, part), self.joint[part], DEPTH[part])
            self.parts[part] = ob
        # face atlases ride on the head bone
        self.arm["eyes"] = 0
        self.arm["mouth"] = MOUTHS.index("X")
        for key in ("eyes", "mouth"):
            info = R[key]
            cw, ch = info["w"] / info["cols"], info["h"] / info["rows"]
            me = card_mesh(f"{uid}_{key}", cw, ch, cw / 2, ch / 2)
            ob = bpy.data.objects.new(f"{uid}_{key}", me)
            mat = card_material(f"CFC_{uid}_{key}", self.dir / "parts" / info["file"], atlas=info)
            ob.data.materials.append(mat)
            C.link(ob, "CHARACTERS")
            self._parent(ob, "head", (info["center"][0], neck + info["center"][1]), DEPTH[key])
            self._drive_atlas(mat, key, info["cols"], info["rows"])
            self.parts[key] = ob
        self.shadow = self._contact_shadow()
        for ob in [self.root, self.flip, self.arm, *self.parts.values()]:
            ob["cf_kind"] = "character"
            ob["cf_char"] = uid

    def _parent(self, ob, bone_name, joint_xz, depth):
        ob.parent = self.arm
        ob.parent_type = "BONE"
        ob.parent_bone = bone_name
        bpy.context.view_layer.update()
        ob.matrix_world = self.arm.matrix_world @ Matrix.Translation((joint_xz[0], depth, joint_xz[1]))

    def _drive_atlas(self, mat, prop, cols, rows):
        mp = mat.node_tree.nodes["atlas"]
        sock = mp.inputs["Location"]
        for idx, expr in ((0, f"(v % {cols}) / {cols}"), (1, f"({rows - 1} - floor(v / {cols})) / {rows}")):
            fc = sock.driver_add("default_value", idx)
            d = fc.driver
            d.type = "SCRIPTED"
            var = d.variables.new(); var.name = "v"; var.type = "SINGLE_PROP"
            var.targets[0].id = self.arm
            var.targets[0].data_path = f'["{prop}"]'
            d.expression = expr                  # simple expression: evaluated without enabling Python auto-run

    def _contact_shadow(self):
        """Soft dark ellipse under the feet: the reference grounds every character with one, sun or not."""
        m, n, l = C.new_mat("CF_ContactShadow")
        if n is not None:
            w = self.rig_info["head_w"] * 1.1
            tc = n.new("ShaderNodeTexCoord"); grad = n.new("ShaderNodeTexGradient"); grad.gradient_type = "SPHERICAL"
            mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / w, 1 / (w * 0.45), 1)   # ellipse fills the quad
            l.new(tc.outputs["Object"], mp.inputs["Vector"]); l.new(mp.outputs[0], grad.inputs["Vector"])
            ramp = n.new("ShaderNodeValToRGB")
            ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
            ramp.color_ramp.elements[1].position = 0.55
            ramp.color_ramp.elements[1].color = (1, 1, 1, 1)
            l.new(grad.outputs["Fac"], ramp.inputs["Fac"])
            tr = n.new("ShaderNodeBsdfTransparent"); em = n.new("ShaderNodeEmission")
            em.inputs["Color"].default_value = (0.03, 0.026, 0.022, 1)     # neutral-warm, no violet
            mix = n.new("ShaderNodeMixShader")
            inv = n.new("ShaderNodeMath"); inv.operation = "MULTIPLY"; inv.inputs[1].default_value = 0.55
            l.new(ramp.outputs["Color"], inv.inputs[0])
            l.new(inv.outputs[0], mix.inputs[0])
            l.new(tr.outputs[0], mix.inputs[1]); l.new(em.outputs[0], mix.inputs[2])      # centre dark, edges clear
            out = n.get("Material Output") or n.new("ShaderNodeOutputMaterial")
            l.new(mix.outputs[0], out.inputs["Surface"])
            try:
                m.surface_render_method = "BLENDED"
            except Exception:
                pass
        w = self.rig_info["head_w"] * 1.1
        me = bpy.data.meshes.new(f"{self.id}_shadow")
        me.from_pydata([(-w, -w * 0.45, 0), (w, -w * 0.45, 0), (w, w * 0.45, 0), (-w, w * 0.45, 0)], [], [(0, 1, 2, 3)])
        ob = bpy.data.objects.new(f"{self.id}_shadow", me)
        ob.data.materials.append(m)
        ob.visible_shadow = False
        C.link(ob, "CHARACTERS")
        return ob


# ------------------------------------------------------------------------------------------- performance
class Timeline:
    """Per-frame pose accumulator. Performances write into it; bake() keys everything once (deterministic)."""

    BONES = ["root", "hips", "spine", "head", "upper_arm_near", "fore_arm_near", "upper_arm_far", "fore_arm_far",
             "thigh_near", "shin_near", "thigh_far", "shin_far"]

    def __init__(self, ch: Character, f0: int, f1: int, fps: int):
        self.ch, self.f0, self.f1, self.fps = ch, f0, f1, fps
        n = f1 - f0 + 1
        self.rot = {b: [0.0] * n for b in self.BONES}
        self.loc = [tuple(ch.root.location)] * n
        self.lift = [0.0] * n                    # vertical offset of the rig (bob, jump)
        self.squash = [1.0] * n                  # vertical scale of the rig (squash & stretch)
        self.face = [None] * n                   # facing override per frame
        self.eyes = [0] * n
        self.mouth = [MOUTHS.index("X")] * n
        self.expr_lock = [False] * n             # blinks never override a held expression change

    def idx(self, f):
        return max(0, min(self.f1 - self.f0, f - self.f0))

    def rng(self, a, b):
        return range(self.idx(a), self.idx(b) + 1)

    # ---- layers ------------------------------------------------------------------------------------
    def idle(self, a, b, energy=1.0):
        """Breathing + weight shift on a relaxed asymmetric stance (contrapposto: weight on one leg, the other knee
        soft, shoulders and head tilted, arms hanging differently), varied per character so no two stand alike."""
        import zlib
        r = C.seeded(zlib.crc32(self.ch.id.encode()))
        lean = r.choice([-1, 1])
        pose = {"spine": 2.5 * lean, "head": 4 * -lean + r.uniform(-2, 2), "thigh_near": 5, "shin_near": -10,
                "thigh_far": -2, "upper_arm_near": r.uniform(-8, -3), "upper_arm_far": r.uniform(4, 10),
                "fore_arm_near": r.uniform(4, 14), "fore_arm_far": r.uniform(-2, 8)}
        for i in self.rng(a, b):
            for k, v in pose.items():
                self.rot[k][i] += v
            t = i / self.fps
            self.rot["spine"][i] += 1.2 * energy * math.sin(t * 2 * math.pi / 3.1)
            self.rot["head"][i] += 1.8 * energy * math.sin(t * 2 * math.pi / 3.1 + 0.9)
            self.rot["upper_arm_near"][i] += -3 + 1.5 * energy * math.sin(t * 2 * math.pi / 3.1 + 1.6)
            self.rot["upper_arm_far"][i] += 3 + 1.5 * energy * math.sin(t * 2 * math.pi / 3.1 + 2.2)
            self.rot["fore_arm_near"][i] += 6
            self.rot["fore_arm_far"][i] += 4
            self.squash[i] *= 1 + 0.006 * energy * math.sin(t * 2 * math.pi / 3.1)

    def walk(self, a, b, start, end, stride=0.62, ease=6, run=False, build=1.0):
        """Planted-feet walk: leg phase from distance travelled, counter-swinging arms, bob, forward lean.
        build > 1: every step bounces higher than the last (x build by the end), e.g. a march that keeps building."""
        start, end = Vector(start), Vector(end)
        dist = (end - start).length
        face = "right" if (end - start).x >= 0 else "left"
        n = max(1, b - a)
        stride = stride * (1.6 if run else 1.0)
        for f in range(a, b + 1):
            i = self.idx(f)
            u = (f - a) / n
            k = ease / n if n > 2 * ease else 0.25            # ease in/out (accelerate, decelerate)
            s = (u * u / (2 * k * (1 - k))) if u < k else (1 - (1 - u) ** 2 / (2 * k * (1 - k))) if u > 1 - k else (u - k / 2) / (1 - k)
            s = max(0.0, min(1.0, s))
            self.loc[i] = tuple(start.lerp(end, s))
            ph = (dist * s) / stride * math.pi                 # one step per stride length
            amp = 24 if run else 17
            sw = math.sin(ph)
            self.rot["thigh_near"][i] += amp * sw
            self.rot["thigh_far"][i] += -amp * sw
            self.rot["shin_near"][i] += -max(0.0, -math.sin(ph - 0.6)) * (38 if run else 26)
            self.rot["shin_far"][i] += -max(0.0, math.sin(ph - 0.6)) * (38 if run else 26)
            self.rot["upper_arm_near"][i] += -amp * 0.85 * sw
            self.rot["upper_arm_far"][i] += amp * 0.85 * sw
            self.rot["fore_arm_near"][i] += 12 + 6 * max(0, sw)
            self.rot["fore_arm_far"][i] += 12 + 6 * max(0, -sw)
            self.rot["spine"][i] += -(6 if run else 3)         # lean into the walk
            self.rot["head"][i] += (3 if run else 1.5) + 1.2 * math.sin(2 * ph)
            self.lift[i] += self.ch.hh * (0.08 if run else 0.06) * abs(math.cos(ph)) * (1 + (build - 1) * s)
            self.face[i] = face
        for g in range(max(self.f0, a - 4), a):           # anticipation: rock back before the first step
            i = self.idx(g); v = math.sin(math.pi * (g - (a - 4)) / 4)
            self.rot["spine"][i] += 4 * v; self.rot["head"][i] += 2 * v; self.face[i] = face
        for g in range(b + 1, min(self.f1, b + 9) + 1):   # stop: body carries forward, then settles to a dead hold
            i = self.idx(g); t = (g - b) / 8
            v = math.sin(math.pi * t) * (1 - t)
            self.rot["spine"][i] += -7 * v; self.rot["head"][i] += -4 * v
            self.rot["upper_arm_near"][i] += 10 * v; self.rot["upper_arm_far"][i] += -10 * v
            self.face[i] = face
        for g in range(b + 1, self.f1 + 1):               # stay where the walk ended (was: snapped back to the start)
            self.loc[self.idx(g)] = tuple(end)

    def gesture(self, a, b, kind="talk"):
        """talk: beat gestures with the near arm; point: anticipation dip, overshoot, settle; shrug; surprise."""
        n = max(1, b - a)
        for f in range(a, b + 1):
            i = self.idx(f)
            u = (f - a) / n
            if kind == "talk":
                t = (f - a) / self.fps
                beat = math.sin(t * 2 * math.pi / 1.4)
                self.rot["upper_arm_near"][i] += 28 + 10 * beat
                self.rot["fore_arm_near"][i] += 55 + 15 * math.sin(t * 2 * math.pi / 1.4 + 0.8)
                self.rot["head"][i] += 2.5 * math.sin(t * 2 * math.pi / 0.9)
            elif kind == "point":
                # 0-15 %: anticipation (arm dips back), 15-35 %: fast rise with 8 % overshoot, rest: hold + settle
                if u < 0.15:
                    v = -0.15 * C.smoother(u / 0.15)
                elif u < 0.35:
                    v = -0.15 + 1.23 * C.ease_out((u - 0.15) / 0.2, 3)
                else:
                    v = 1.08 - 0.08 * C.smoother(min(1, (u - 0.35) / 0.15))
                self.rot["upper_arm_near"][i] += 95 * v
                self.rot["fore_arm_near"][i] += 8 * v
                self.rot["spine"][i] += -4 * v
                self.rot["head"][i] += 4 * v
            elif kind == "shrug":
                v = math.sin(min(1, u * 1.6) * math.pi) if u < 0.62 else 0
                self.rot["upper_arm_near"][i] += 25 * v; self.rot["upper_arm_far"][i] += -25 * v
                self.rot["fore_arm_near"][i] += 70 * v; self.rot["fore_arm_far"][i] += -70 * v
                self.rot["head"][i] += 6 * v
                self.lift[i] += self.ch.hh * 0.02 * v
            elif kind == "surprise":
                # anticipation squash (4 f), stretch jump, land squash, settle
                ff = f - a
                if ff < 4:
                    self.squash[i] *= 1 - 0.06 * (ff / 4)
                elif ff < 14:
                    p = (ff - 4) / 10
                    self.lift[i] += self.ch.hh * 0.35 * math.sin(p * math.pi)
                    self.squash[i] *= 1 + 0.07 * math.sin(p * math.pi)
                    self.rot["upper_arm_near"][i] += 60 * math.sin(p * math.pi); self.rot["upper_arm_far"][i] += -60 * math.sin(p * math.pi)
                elif ff < 20:
                    self.squash[i] *= 1 - 0.05 * math.sin((ff - 14) / 6 * math.pi)
            elif kind == "lean_in":
                v = C.smoother(min(1, u * 3))
                self.rot["spine"][i] += -7 * v; self.rot["head"][i] += -5 * v

    def expression(self, f, eyes=None, mouth=None, hold=None, preset=None):
        """Set an expression from frame f (until the next call, or for `hold` frames). preset: a PRESETS name."""
        if preset:
            pe, pm = PRESETS[preset]
            eyes, mouth = eyes or pe, mouth or pm
        end = self.f1 if hold is None else f + hold
        if f > self.f0:
            for g in range(f, min(f + 6, self.f1) + 1):
                i = self.idx(g)
                self.lift[i] += self.ch.hh * 0.05 * math.sin(math.pi * (g - f) / 6)
                self.squash[i] *= 1 + 0.04 * math.sin(math.pi * (g - f) / 6)
        if preset == "laughing":                         # shoulders shake with the laugh: 4 f up / 4 f down
            for g in range(f, min(end, self.f1) + 1):
                i = self.idx(g)
                self.lift[i] += self.ch.hh * 0.025 * ((g - f) // 4 % 2)
                self.rot["head"][i] += 4 * ((g - f) // 4 % 2)
        for g in range(f, end + 1):
            i = self.idx(g)
            if eyes is not None:
                self.eyes[i] = EYES.index(eyes); self.expr_lock[i] = eyes != "open"
            if mouth is not None:
                self.mouth[i] = MOUTHS.index(mouth)

    def blinks(self, seed=0):
        r = C.seeded(seed)
        f = self.f0 + r.randint(10, 40)
        while f < self.f1 - 4:
            for g in range(f, f + r.randint(2, 3)):            # reference blinks last 2-3 frames
                i = self.idx(g)
                if not self.expr_lock[i]:
                    self.eyes[i] = EYES.index("blink")
            f += r.randint(int(0.6 * self.fps), int(2.4 * self.fps))

    def lipsync(self, words, fps, mouth_cues=None, offset_frames=0):
        """Rhubarb mouthCues if given (best), else a letter-based viseme heuristic from word timings."""
        if mouth_cues:
            for c in mouth_cues:
                for g in range(int(round(c["start"] * fps)) + offset_frames, int(round(c["end"] * fps)) + offset_frames + 1):
                    if self.f0 <= g <= self.f1:
                        self.mouth[self.idx(g)] = MOUTHS.index(c["value"])
            return
        vis = {**{ch: "A" for ch in "mbp"}, **{ch: "G" for ch in "fv"}, **{ch: "F" for ch in "ouw"},
               **{ch: "C" for ch in "ei"}, "a": "D", "l": "H", "y": "C"}
        for w in words:
            a, b = int(round(w["start"] * fps)) + offset_frames, int(round(w["end"] * fps)) + offset_frames
            letters = [ch for ch in w["word"].lower() if ch.isalpha()] or ["a"]
            span = max(1, b - a)
            for g in range(a, b + 1):
                if not (self.f0 <= g <= self.f1):
                    continue
                k = min(len(letters) - 1, int((g - a) / span * len(letters)))
                self.mouth[self.idx(g)] = MOUTHS.index(vis.get(letters[k], "B"))

    LAG = {"head": 2, "fore_arm_near": 2, "fore_arm_far": 2, "shin_near": 1, "shin_far": 1}   # follow-through (frames)

    @staticmethod
    def move_curve(t, os=0.08, settle=4, mv=5):
        """Pose move over mv frames: fast ease-out past the target by os, then settle back over `settle` frames."""
        if t <= 0:
            return 0.0
        if t < mv:
            return (1 + os) * C.ease_out(t / mv, 3)
        return 1 + os * (1 - C.smoother(min(1.0, (t - mv) / settle)))

    def holds(self, seed=0):
        """Reference timing: 3-7 f move, then hold 8-30 f. Applied to every non-walking span; walks stay on ones.
        Each move overshoots ~8 % and settles in 4 f; head and forearms trail their parent by 1-2 f (follow-through)."""
        r = C.seeded(seed)
        n = len(self.lift)
        moving = [self.face[i] is not None for i in range(n)]
        i = 0
        while i < n:
            if moving[i]:
                i += 1
                continue
            j = i
            while j < n and not moving[j]:
                j += 1
            k, prev = i, {b: self.rot[b][i] for b in self.BONES}
            while k < j:                                   # span i..j-1 is gestures/idle: resample as move+hold
                mv, hold = r.randint(3, 7), r.randint(8, 30)
                end = min(j, k + mv + hold)
                tgt = {b: self.rot[b][min(j - 1, k + mv + hold // 2)] for b in self.BONES}
                for g in range(k, end):
                    for b in self.BONES:
                        u = self.move_curve(g - k + 1 - self.LAG.get(b, 0), mv=mv)
                        self.rot[b][g] = prev[b] + (tgt[b] - prev[b]) * u
                prev, k = tgt, end
            i = j

    # ---- bake ---------------------------------------------------------------------------------------
    def bake(self):
        ch = self.ch
        pb = ch.arm.pose.bones
        for b in self.BONES:
            pb[b].rotation_mode = "XYZ"
        base_z = ch.root.location.z
        for i, f in enumerate(range(self.f0, self.f1 + 1)):
            x, y, z = self.loc[i]
            ch.root.location = (x, y, z)
            ch.root.keyframe_insert("location", frame=f)
            ch.shadow.location = (x, y, z + 0.012)
            ch.shadow.scale = (1 - min(0.5, self.lift[i] / ch.hh), 1 - min(0.5, self.lift[i] / ch.hh), 1)
            ch.shadow.keyframe_insert("location", frame=f)
            ch.shadow.keyframe_insert("scale", frame=f)
            if self.face[i]:
                ch.flip.scale.x = 1 if self.face[i] == "right" else -1
                ch.flip.keyframe_insert("scale", frame=f)
            ch.arm.location = (0, 0, self.lift[i])
            ch.arm.keyframe_insert("location", frame=f)
            ch.arm.keyframe_insert("scale", frame=f)
            for b in self.BONES:
                pb[b].rotation_euler = (0, 0, math.radians(self.rot[b][i]))
                pb[b].keyframe_insert("rotation_euler", frame=f)
            ch.arm["eyes"] = self.eyes[i]
            ch.arm["mouth"] = self.mouth[i]
            ch.arm.keyframe_insert('["eyes"]', frame=f)
            ch.arm.keyframe_insert('["mouth"]', frame=f)
        _constant(ch.arm, ('["eyes"]', '["mouth"]'))
        _constant(ch.flip, ("scale",))


def _constant(ob, paths):
    """Hold expression/facing keys (no in-betweens between mouth shapes)."""
    ad = ob.animation_data
    if not ad or not ad.action:
        return
    try:
        curves = list(ad.action.fcurves)
    except Exception:                                              # Blender 5.x layered actions
        curves = []
        try:
            for layer in ad.action.layers:
                for strip in layer.strips:
                    for cb in strip.channelbags:
                        curves += list(cb.fcurves)
        except Exception:
            return
    for fc in curves:
        if fc.data_path in paths:
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT"
