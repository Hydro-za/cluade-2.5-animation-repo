"""Up-in-the-sky locations (bpy), both above a sunset cloud sea:

  sky_exterior   - a generic twin-engine airliner (plain white, a thin navy cheatline, NO airline
                   livery) cruising above the clouds; the clouds drift past to sell the speed.
                   Plane at 1:5 scale (8 m long) so the shot sizes frame it; nose towards -X,
                   cabin windows on the -Y side face the default camera.
  window_layers  - the airliner window as an exploded diagram: inner (scratch) pane, middle
                   (fail-safe) pane with its breather hole, outer pane, floating in the sky.
                   Panes face -Y (camera side = cabin side), spaced along +Y (outwards).
                   Dressing: highlight ('inner'|'middle'|'outer'), push (bool: cabin-air arrows
                   pressing outwards), leak (bool: air arrows slipping through the hole).
"""
import math
import random

import bpy
from mathutils import Vector

from .. import geometry as G
from . import materials as M
from .cabin import _rounded_rect, _toon_glass


def _sky_dome(coll, dusk=False):
    """Inside-facing emissive dome: warm horizon band, deep blue overhead."""
    m = M.emissive("CS_SunsetSky", "#ffffff", 0.75)
    nt = m.node_tree
    p = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tc, sep, ramp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), \
        nt.nodes.new("ShaderNodeValToRGB")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    els = ramp.color_ramp.elements
    if dusk:  # deeper twilight behind diagrams: bright parts pop against it
        stops = ((0.44, "#ff7a3c"), (0.5, "#c8577a"), (0.58, "#4a3f8f"), (0.7, "#1d2a66"), (0.85, "#0f1638"))
    else:
        stops = ((0.44, "#ff8a4c"), (0.5, "#ffc27e"), (0.58, "#f3d9b8"), (0.66, "#8fb6e6"), (0.8, "#2f5fb8"))
    els[0].position, els[0].color = stops[0][0], M.rgba(stops[0][1])
    els[1].position, els[1].color = stops[-1][0], M.rgba(stops[-1][1])
    for pos, col in stops[1:-1]:
        e = els.new(pos)
        e.color = M.rgba(col)
    nt.links.new(ramp.outputs["Color"], p.inputs["Emission Color"])
    nt.links.new(ramp.outputs["Color"], p.inputs["Base Color"])
    dome = G.sphere("sky_dome", 260, mat=m, collection=coll, segs=48, rings=24)
    dome.visible_shadow = False
    return dome


def _cloud_sea(coll, drift=0.0, z=-3.0, spread=90, n=260, seed=3, ymin=None):
    """Puffy cloud deck: clustered flattened spheres, warm-lit tops. drift (m/s) slides the whole
    deck along +X so a static camera still reads forward flight."""
    rng = random.Random(seed)
    mat = M.paint("CS_SunsetCloud", "#fff4ea", rough=1.0, spec=0.0, var=0.04)
    M.flatten(mat, 0.12)
    root = bpy.data.objects.new("cloud_deck", None)
    coll.objects.link(root)
    out = [root]
    for _ in range(n // 5):
        cx, cy = rng.uniform(-spread, spread), rng.uniform(-spread * 0.2 if ymin is None else ymin, spread)
        far = 1 + max(0.0, cy) / 25
        for _ in range(5):
            r = rng.uniform(1.0, 2.6) * far
            ob = G.sphere("cloud", r, loc=(cx + rng.uniform(-2.5, 2.5) * far, cy + rng.uniform(-2, 2) * far,
                                           z + rng.uniform(-0.6, 0.4) * far),
                          scale=(1.5, 1.2, 0.5), mat=mat, collection=coll, segs=14, rings=7)
            ob.parent = root
            ob.visible_shadow = False
            out.append(ob)
    for _ in range(14):  # a few towering cumulus on the horizon
        x, y = rng.uniform(-spread, spread), rng.uniform(40, 90)
        for k in range(4):
            ob = G.sphere("cloud_tower", rng.uniform(5, 9), loc=(x + rng.uniform(-4, 4), y, z + 3 + k * 4.5),
                          scale=(1.3, 1.0, 0.8), mat=mat, collection=coll, segs=14, rings=7)
            ob.parent = root
            ob.visible_shadow = False
            out.append(ob)
    if drift:
        root.location = (0, 0, 0)
        root.keyframe_insert("location", index=0, frame=1)
        root.location.x = drift / 30.0
        root.keyframe_insert("location", index=0, frame=2)
        from bpy_extras import anim_utils
        ad = root.animation_data
        fc = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot).fcurves.find("location", index=0)
        fc.extrapolation = "LINEAR"
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
    return out


def _prism(mb, a, b, c, d, th, mi):
    """A thin slab from a quad outline a-b-c-d (top surface), thickness th downwards."""
    off = Vector((0, 0, th))
    v = [Vector(p) for p in (a, b, c, d)]
    verts = v + [p - off for p in v]
    faces = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    mb.add([tuple(p) for p in verts], faces, None, mi)


def airliner(coll, loc=(0, 0, 0)):
    """Generic twin-engine narrow-body at 1:5 (no livery). Returns objects; root empty first."""
    white = M.paint("CS_PlaneWhite", "#f6f4ef", rough=0.3, coat=0.6, var=0.01)
    grey = M.paint("CS_PlaneGrey", "#c9ccd2", rough=0.35, coat=0.4, var=0.02)
    dark = M.paint("CS_PlaneDark", "#1d2430", rough=0.2, coat=0.8)
    navy = M.paint("CS_PlaneLine", "#24386b", rough=0.3, coat=0.5)
    metal = M.metal("CS_PlaneMetal", "#9aa0a8", rough=0.3)
    for m in (white, grey, navy):
        M.flatten(m, 0.3)
    R, L = 0.42, 8.0
    xs = [(-L / 2, 0.02), (-L / 2 + 0.25, 0.22), (-L / 2 + 0.7, 0.38), (-L / 2 + 1.3, R), (L / 2 - 2.2, R),
          (L / 2 - 0.9, 0.3), (L / 2 - 0.15, 0.12), (L / 2, 0.05)]
    nodes = [{"p": (x, 0, (0.0 if i < 5 else 0.06 * (i - 4))), "r": (r, r * 1.02)} for i, (x, r) in enumerate(xs)]
    v, f, _, _ = G.loft(nodes, sides=40, per_seg=6, front=(0, 0, 1))
    mb = G.MeshBuilder()
    mb.add(v, f, None, 0)
    # wings (swept, slight dihedral), stabilisers, fin
    for s in (1, -1):
        _prism(mb, (-0.55, s * 0.3, -0.18), (0.75, s * 0.3, -0.18), (1.55, s * 3.7, 0.12), (1.05, s * 3.7, 0.12),
               0.07, 1)
        _prism(mb, (2.95, s * 0.15, 0.12), (3.6, s * 0.15, 0.12), (3.95, s * 1.4, 0.2), (3.7, s * 1.4, 0.2), 0.04, 1)
        mb.add(*G.box_geo(1.3, 1.55, s * 3.62 - 0.02, s * 3.62 + 0.02, 0.12, 0.42), None, 1)  # winglet
    mb.add(*G.box_geo(2.85, 3.85, -0.03, 0.03, 0.35, 0.36), None, 1)
    fin = [(2.7, 0.0, 0.35), (3.75, 0.0, 0.35), (3.95, 0.0, 1.75), (3.55, 0.0, 1.75)]
    fv = [(x, -0.035, z) for x, _, z in fin] + [(x, 0.035, z) for x, _, z in fin]
    mb.add(fv, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], None, 1)
    body = mb.object("plane_body", [white, grey], coll, smooth=True)
    body["cs_see_through"] = True  # the airliner is the subject of these shots, not a blocker
    G.bevel(body, 0.01, 2)
    parts = [body]
    for s in (1, -1):  # engines under the wings
        nac = G.cylinder("engine", 0.17, 0.75, loc=(0.05, s * 1.25, -0.34), mat=grey, sides=28,
                         rot=(0, math.radians(90), 0), collection=coll, r2=0.13, bevel_w=0.01)
        inlet = G.cylinder("engine_inlet", 0.15, 0.02, loc=(-0.33, s * 1.25, -0.34), mat=dark, sides=28,
                           rot=(0, math.radians(90), 0), collection=coll)
        spin = G.cylinder("engine_spinner", 0.04, 0.05, loc=(-0.335, s * 1.25, -0.34), mat=metal, sides=16,
                          rot=(0, math.radians(-90), 0), collection=coll, r2=0.0)
        pylon = G.box("pylon", (0.5, 0.03, 0.14), loc=(0.15, s * 1.25, -0.2), mat=grey, collection=coll)
        parts += [nac, inlet, spin, pylon]
    # windows + cheatline on both sides, cockpit glazing
    for s in (1, -1):
        y = s * (R * 1.0 - 0.005)
        parts.append(G.box("cheatline", (L - 3.6, 0.01, 0.025), loc=(-0.3, y, -0.05), mat=navy, collection=coll))
        for i in range(26):
            x = -L / 2 + 1.55 + i * 0.165
            if abs(x - 0.4) < 0.18:
                continue  # over-wing exit
            parts.append(G.box("plane_window", (0.05, 0.012, 0.07), loc=(x, y, 0.1), mat=dark, bevel_w=0.012,
                               collection=coll))
        parts.append(G.box("cockpit_window", (0.16, 0.02, 0.07), loc=(-L / 2 + 0.52, s * 0.27, 0.17),
                           rot=(0, 0, s * math.radians(28)), mat=dark, bevel_w=0.01, collection=coll))
    root = bpy.data.objects.new("airliner", None)
    coll.objects.link(root)
    for p in parts:
        p.parent = root
    root.location = loc
    G.sway(root, 0.6, 4.0, axis=0)          # gentle roll in the air
    G.sway(root, 0.03, 5.0, axis=2, path="location")  # and a little bob
    return [root] + parts


def sky_exterior(coll, lighting="golden_hour_exterior", dressing=None):
    dressing = dressing or {}
    built = [_sky_dome(coll)] + _cloud_sea(coll, drift=dressing.get("drift", 6.0))
    built += airliner(coll, loc=(0, 0, 1.0))
    marks = {"A": Vector((0, 0, 0)), "B": Vector((2, 0, 0)), "C": Vector((-2, 0, 0)), "far": Vector((0, 8, 0)),
             "plane": Vector((0.0, 0.0, 1.0)), "window_row": Vector((-1.0, -0.42, 1.1))}
    return {"objects": built, "marks": marks, "props": {}}


PANE_W, PANE_H, PANE_R = 0.9, 1.3, 0.32
PANE_Y = {"inner": 0.0, "middle": 0.5, "outer": 1.0}
PANE_Z = 1.3
RIM = {"inner": "#f2f2f2", "middle": "#36c2b4", "outer": "#5b8cff"}
GLASS = {"inner": ("#ffffff", 0.10), "middle": ("#bdf1ea", 0.16), "outer": ("#c9dcff", 0.16)}


def _arrow(coll, start, end, mat, r=0.018):
    d = Vector(end) - Vector(start)
    q = d.to_track_quat("Z", "Y").to_euler()
    shaft = G.cylinder("arrow_shaft", r, d.length * 0.75, loc=Vector(start) + d * 0.375, rot=q, mat=mat, sides=12,
                       collection=coll)
    head = G.cylinder("arrow_head", r * 2.6, d.length * 0.25, loc=Vector(start) + d * 0.875, rot=q, mat=mat,
                      sides=16, r2=0.0, collection=coll)
    return [shaft, head]


def window_layers(coll, lighting="golden_hour_exterior", dressing=None):
    dressing = dressing or {}
    hi = dressing.get("highlight")
    built = [_sky_dome(coll, dusk=True)] + _cloud_sea(coll, drift=dressing.get("drift", 1.5), z=-5.0, n=200, ymin=8.0)
    ink = M.emissive("CS_DiagramInk", "#241c26", 1.0)
    for name, y in PANE_Y.items():
        col, a = GLASS[name]
        glass = _toon_glass(f"CS_Layer_{name}", col, a + 0.12 + (0.12 if name == hi else 0.0))
        cu = bpy.data.curves.new(f"layer_{name}", "CURVE")
        cu.dimensions, cu.fill_mode, cu.extrude = "2D", "BOTH", 0.012 if name == "outer" else 0.008
        _rounded_rect(cu.splines.new("POLY"), PANE_W, PANE_H, PANE_R, n=10)
        pane = bpy.data.objects.new(f"layer_{name}", cu)
        pane.data.materials.append(glass)
        coll.objects.link(pane)
        pane.rotation_euler = (math.radians(90), 0, 0)
        pane.location = (0, y, PANE_Z)
        pane.visible_shadow = False
        pane["cs_see_through"] = True  # glass: the sight-line check looks through it
        # coloured rim (a ring: rounded rect with a hole), glowing when highlighted
        rim_col = "#ffd23f" if name == hi else RIM[name]
        rim_m = M.emissive(f"CS_LayerRim_{name}", rim_col, 1.6 if name == hi else 0.7)
        rc = bpy.data.curves.new(f"layer_rim_{name}", "CURVE")
        rc.dimensions, rc.fill_mode, rc.extrude = "2D", "BOTH", 0.02
        _rounded_rect(rc.splines.new("POLY"), PANE_W + 0.1, PANE_H + 0.1, PANE_R + 0.05, n=10)
        _rounded_rect(rc.splines.new("POLY"), PANE_W - 0.02, PANE_H - 0.02, PANE_R - 0.01, n=10)
        rim = bpy.data.objects.new(f"layer_rim_{name}", rc)
        rim.data.materials.append(rim_m)
        coll.objects.link(rim)
        rim.rotation_euler, rim.location = pane.rotation_euler, pane.location
        rim["cs_see_through"] = True  # part of the diagram being framed
        rim.visible_shadow = False
        built += [pane, rim]
        if name == "middle":  # the breather hole, diagram-sized
            hz = PANE_Z - PANE_H / 2 + 0.16
            built.append(G.cylinder("diagram_hole_rim", 0.045, 0.03, loc=(0, y, hz), mat=ink, sides=32,
                                    rot=(math.radians(90), 0, 0), collection=coll))
            built.append(G.cylinder("diagram_hole", 0.03, 0.032, loc=(0, y, hz),
                                    mat=_toon_glass("CS_DiagramHoleAir", "#ffffff", 0.0), sides=32,
                                    rot=(math.radians(90), 0, 0), collection=coll))
    air = M.emissive("CS_AirArrow", "#ff5a1f", 0.9)
    if dressing.get("push"):
        for x in (-0.3, 0.0, 0.3):
            for z in (PANE_Z - 0.35, PANE_Z, PANE_Z + 0.35):
                arr = _arrow(coll, (x, -0.55, z), (x, -0.08, z), air)
                for ob in arr:
                    G.sway(ob, 0.03, 0.8, axis=1, phase=x * 3 + z, path="location")
                built += arr
    if dressing.get("leak"):
        hz = PANE_Z - PANE_H / 2 + 0.16
        cool = M.emissive("CS_LeakArrow", "#3fd0ff", 1.0)
        for k in range(3):
            arr = _arrow(coll, (0, 0.1 + k * 0.12, hz), (0, 0.3 + k * 0.12, hz), cool, r=0.014)
            for ob in arr:
                G.sway(ob, 0.04, 0.7, axis=1, phase=k * 2.1, path="location")
            built += arr
    marks = {"A": Vector((-0.9, -1.0, 0)), "B": Vector((0.9, -1.0, 0)), "C": Vector((0, -1.4, 0)),
             "far": Vector((0, 3, 0))}
    for name, y in PANE_Y.items():
        marks[f"pane_{name}"] = Vector((0, y, PANE_Z))
    marks["hole"] = Vector((0, PANE_Y["middle"], PANE_Z - PANE_H / 2 + 0.16))
    ink_o = M.ink_outline("CS_InkOutline")
    for ob in built:  # diagram drawn in the cast's ink
        if ob.name.startswith(("layer_rim", "arrow")):
            G.outline(ob, 0.010, ink_o)
    return {"objects": built, "marks": marks, "props": {}}
