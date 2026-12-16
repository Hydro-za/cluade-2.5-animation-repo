"""Airliner cabin (bpy): a generic narrow-body economy cabin, no airline livery.

Axis: the fuselage runs along +Y (rows go away from the camera); seats face -Y, so a seated
character with facing 0 looks at a camera standing in the open front (-Y). Window wall at
x=+WALL (windows on the right of frame), a second window wall at x=-WALL. Floor z=0.
Rows at y = 0, PITCH, 2*PITCH, ... ; seat centres x = +-0.36 (aisle), +-0.84, +-1.32 (window).
Outside: bright sky and a cloud deck below the window line; a low warm sun from +X throws
window patches across the seats.
Marks: window/middle/aisle seats of row 0 on the right (R0W, R0M, R0A), aisle spot 'aisle'.
"""
import math
import random

import bpy
from mathutils import Vector

from .. import geometry as G
from . import materials as M

PITCH, ROWS, WALL, CEIL = 0.84, 7, 1.70, 2.2
SEAT_X = (0.42, 0.9, 1.38)
SEAT_H = 0.45
WIN_Z, WIN_W, WIN_H = 1.08, 0.36, 0.50   # wall opening; the bezel rounds it to an airliner window
WIN_DY = -0.14  # windows sit a little ahead of each row: window light reaches the faces


def _seat(mb, x, y):
    """One seat (occupant faces -Y): cushion, reclined back with headrest, armrest, legs."""
    w = 0.21
    mb.add(*G.box_geo(x - w, x + w, y - 0.20, y + 0.2, SEAT_H - 0.11, SEAT_H), None, 0)        # cushion
    mb.add(*G.box_geo(x - w, x + w, y + 0.16, y + 0.30, SEAT_H - 0.05, 1.12), None, 0)         # back
    mb.add(*G.box_geo(x - w + 0.02, x + w - 0.02, y + 0.13, y + 0.17, 0.92, 1.1), None, 2)     # headrest cover
    mb.add(*G.box_geo(x - w - 0.025, x - w, y - 0.12, y + 0.24, SEAT_H, SEAT_H + 0.13), None, 1)  # armrest (low: arms rest in laps)
    mb.add(*G.box_geo(x - w + 0.03, x + w - 0.03, y + 0.30, y + 0.33, 0.62, 1.0), None, 1)     # seatback shell
    mb.add(*G.box_geo(x - 0.085, x + 0.085, y + 0.33, y + 0.338, 0.84, 0.97), None, 3)        # seatback screen
    mb.add(*G.box_geo(x - w + 0.05, x + w - 0.05, y + 0.33, y + 0.36, 0.64, 0.75), None, 1)    # seat pocket
    for lx in (x - w + 0.05, x + w - 0.05):
        mb.add(*G.box_geo(lx - 0.015, lx + 0.015, y - 0.1, y + 0.1, 0, SEAT_H - 0.11), None, 1)


def _wall(mb, side, ys):
    """Side wall with a window opening per row; panels lean in above the windows (cove)."""
    s = 1 if side > 0 else -1
    x0, x1 = sorted((s * WALL, s * (WALL + 0.08)))
    y0, y1 = -3.0, ys[-1] + PITCH
    z0w, z1w = WIN_Z - WIN_H / 2 + 0.04, WIN_Z + WIN_H / 2 - 0.04  # hidden behind the bezel hole
    mb.add(*G.box_geo(x0, x1, y0, y1, 0, z0w), None, 3)
    mb.add(*G.box_geo(x0, x1, y0, y1, z1w, 1.6), None, 3)
    edges = [y0] + [v for y in ys for v in (y + WIN_DY - WIN_W / 2 + 0.03, y + WIN_DY + WIN_W / 2 - 0.03)] + [y1]
    for a, b in zip(edges[0::2], edges[1::2]):
        mb.add(*G.box_geo(x0, x1, a, b, z0w, z1w), None, 3)
    # cove panel leaning inwards up to the bins
    mb.add(*G.box_geo(min(s * 1.62, s * WALL), max(s * 1.62, s * WALL), y0, y1, 1.6, 1.66), None, 3)


def _rounded_rect(sp, w, h, r, n=6):
    """Points of a rounded rectangle (centred, in the curve's XY plane) into a poly spline."""
    pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180),
                       (w / 2 - r, -h / 2 + r, 270)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    sp.points.add(len(pts) - 1)
    for p, (x, y) in zip(sp.points, pts):
        p.co = (x, y, 0, 1)
    sp.use_cyclic_u = True


def _reveal_mat():
    """The window tunnel: daylight bounces round it, so it glows softly instead of going black."""
    m = M.paint("CS_WindowReveal", "#fbf3e4", rough=0.4, var=0.01)
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Emission Color"].default_value = M.rgba("#ffe6c4")
    p.inputs["Emission Strength"].default_value = 0.8
    return m


def _bezel(name, coll, loc, side, mat, shade_mat, shade=0.22):
    """Moulded window surround: a plate with a rounded-window hole (curve fill with a hole), a
    deep inner reveal, and a pulled-up shade. Faces into the cabin."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.fill_mode = "2D", "BOTH"
    cu.extrude = 0.012
    outer = cu.splines.new("POLY")
    _rounded_rect(outer, WIN_W + 0.08, WIN_H + 0.1, 0.07)
    inner = cu.splines.new("POLY")
    _rounded_rect(inner, WIN_W - 0.08, WIN_H - 0.1, 0.1)
    ob = bpy.data.objects.new(name, cu)
    ob.data.materials.append(mat)
    coll.objects.link(ob)
    # curve plane XY -> wall plane YZ, facing the aisle
    ob.rotation_euler = (math.radians(90), 0, math.radians(90 if side > 0 else -90))
    ob.location = loc
    # reveal tunnel: same rounded hole, extruded deep into the wall
    rv = bpy.data.curves.new(name + "_reveal", "CURVE")
    rv.dimensions, rv.fill_mode, rv.extrude = "2D", "NONE", 0.06
    _rounded_rect(rv.splines.new("POLY"), WIN_W - 0.08, WIN_H - 0.1, 0.1)
    ro = bpy.data.objects.new(name + "_reveal", rv)
    ro.data.materials.append(_reveal_mat())
    coll.objects.link(ro)
    ro.rotation_euler = ob.rotation_euler
    ro.location = Vector(loc) + Vector((side * 0.05, 0, 0))
    out = [ob, ro]
    if shade > 0:  # the shade slides down from the top of the opening
        hh = (WIN_H - 0.1) * shade
        sh = G.box(name + "_shade", (0.008, WIN_W - 0.1, hh),
                   loc=Vector(loc) + Vector((side * 0.03, 0, (WIN_H - 0.1) / 2 - hh / 2 - 0.02)), mat=shade_mat,
                   collection=coll)
        out.append(sh)
    return out


def _toon_glass(name, tint="#cfe9ff", alpha=0.12):
    """Readable cartoon glass: mostly see-through with a tinted sheen and a glossy coat, no
    refraction (real glass at grazing angles turns black with caustics off)."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    gl = nt.nodes.new("ShaderNodeBsdfGlossy")
    gl.inputs["Roughness"].default_value = 0.08
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = M.rgba(tint)
    em.inputs["Strength"].default_value = 0.6
    add = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(gl.outputs[0], add.inputs[0])
    nt.links.new(em.outputs[0], add.inputs[1])
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = alpha
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(add.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return m


def _rounded_pane(name, coll, loc, w, h, r, thick, mat, side=1):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.fill_mode, cu.extrude = "2D", "BOTH", thick / 2
    _rounded_rect(cu.splines.new("POLY"), w, h, r)
    ob = bpy.data.objects.new(name, cu)
    ob.data.materials.append(mat)
    coll.objects.link(ob)
    ob.rotation_euler = (math.radians(90), 0, math.radians(90 if side > 0 else -90))
    ob.location = loc
    ob.visible_shadow = False
    return ob


HOLE_DZ = -0.13  # the breather hole sits near the bottom of the middle pane


def hero_window(coll, x, y, z):
    """The story window: scratch pane flush in the bezel, the middle (fail-safe) pane with its tiny
    breather hole, the outer pane at the skin. Cartoon-scaled hole (real: ~2-3 mm)."""
    w, h = WIN_W - 0.08, WIN_H - 0.1
    out = [_rounded_pane("pane_inner", coll, (x - 0.006, y, z), w, h, 0.1, 0.004,
                         _toon_glass("CS_PaneInner", "#eaf4ff", 0.10)),
           _rounded_pane("pane_middle", coll, (x + 0.03, y, z), w, h, 0.1, 0.006,
                         _toon_glass("CS_PaneMiddle", "#bfe3ff", 0.16)),
           _rounded_pane("pane_outer", coll, (x + 0.07, y, z), w, h, 0.1, 0.01,
                         _toon_glass("CS_PaneOuter", "#a8d8ff", 0.14))]
    rim = M.paint("CS_HoleRim", "#1d232c", rough=0.4)
    out.append(G.cylinder("breather_hole", 0.0075, 0.008, loc=(x + 0.03, y, z + HOLE_DZ), mat=rim, sides=24,
                          rot=(0, math.radians(90), 0), collection=coll))
    out.append(G.cylinder("breather_hole_in", 0.0045, 0.009, loc=(x + 0.03, y, z + HOLE_DZ),
                          mat=_toon_glass("CS_HoleAir", "#ffffff", 0.0), sides=24,
                          rot=(0, math.radians(90), 0), collection=coll))
    return out


def _bins(mb, side, y0, y1):
    s = 1 if side > 0 else -1
    xa, xb = sorted((s * 0.86, s * 1.66))
    mb.add(*G.box_geo(xa, xb, y0, y1, 1.66, 2.02), None, 5)              # bin body
    xl = s * 0.86
    mb.add(*G.box_geo(min(xl, xl - 0.02 * s), max(xl, xl - 0.02 * s), y0, y1, 1.70, 1.98), None, 6)  # door
    for k in range(int((y1 - y0) / 1.26) + 1):                           # door seams + latch
        yy = y0 + k * 1.26
        mb.add(*G.box_geo(min(xl, xl - 0.03 * s), max(xl, xl - 0.03 * s), yy, yy + 0.012, 1.70, 1.98), None, 4)
        mb.add(*G.box_geo(min(xl, xl - 0.035 * s), max(xl, xl - 0.035 * s), yy + 0.55, yy + 0.71, 1.92, 1.95), None, 4)
    # passenger service unit strip under the bins: reading lights + vents
    mb.add(*G.box_geo(xa, xb, y0, y1, 1.62, 1.66), None, 4)


def _front_galley(coll, y0, wall, trim, metal):
    """Forward bulkhead with a curtained doorway into a lit galley: closes the cabin's open end,
    so shots looking forward see a place, not a void."""
    mb = G.MeshBuilder()
    dw, dh = 0.42, 1.95
    mb.add(*G.box_geo(-WALL, -dw, y0 - 0.08, y0, 0, CEIL), None, 0)          # bulkhead either side of the door
    mb.add(*G.box_geo(dw, WALL, y0 - 0.08, y0, 0, CEIL), None, 0)
    mb.add(*G.box_geo(-dw, dw, y0 - 0.08, y0, dh, CEIL), None, 0)            # door header
    mb.add(*G.box_geo(-dw - 0.03, dw + 0.03, y0 - 0.005, y0 + 0.01, dh, dh + 0.04), None, 1)  # header trim
    gy = y0 - 1.3                                                              # galley box
    mb.add(*G.box_geo(-1.1, 1.1, gy - 0.05, gy, 0, CEIL), None, 0)
    mb.add(*G.box_geo(-1.15, -1.1, gy, y0 - 0.08, 0, CEIL), None, 0)
    mb.add(*G.box_geo(1.1, 1.15, gy, y0 - 0.08, 0, CEIL), None, 0)
    mb.add(*G.box_geo(-1.15, 1.15, gy, y0 - 0.08, CEIL, CEIL + 0.05), None, 0)
    for k in range(4):                                                         # galley carts and lockers
        mb.add(*G.box_geo(-1.05 + k * 0.52, -0.57 + k * 0.52, gy, gy + 0.42, 0.05, 1.0), None, 2)
        mb.add(*G.box_geo(-1.05 + k * 0.52, -0.57 + k * 0.52, gy, gy + 0.32, 1.35, 1.95), None, 2)
        mb.add(*G.box_geo(-0.83 + k * 0.52, -0.79 + k * 0.52, gy + 0.42, gy + 0.44, 0.45, 0.85), None, 1)  # handles
    ob = mb.object("cabin_galley", [wall, trim, metal], coll, smooth=False)
    G.bevel(ob, 0.01, 2)
    G.outline(ob, 0.006, M.ink_outline("CS_InkOutline"))
    navy = M.fabric("CS_GalleyCurtain", "#27407a", weave=420, sheen=0.3)
    out = [ob]
    for k in range(7):  # pleated curtain, drawn to one side of the doorway
        x = -dw + 0.02 + k * 0.055
        out.append(G.box("galley_curtain", (0.05, 0.03, dh - 0.06), loc=(x, y0 + 0.02 + 0.012 * (k % 2), dh / 2 + 0.01),
                         mat=navy, collection=coll))
    glow = M.emissive("CS_GalleyLight", "#ffe2b8", 4.0)
    out.append(G.box("galley_light", (1.6, 0.25, 0.02), loc=(0, gy + 0.6, CEIL - 0.02), mat=glow, collection=coll))
    sign = M.emissive("CS_ExitSign", "#39d16b", 2.5)  # wordless green exit light over the door
    out.append(G.box("exit_sign", (0.26, 0.03, 0.09), loc=(0, y0 + 0.02, dh + 0.12), mat=sign, collection=coll))
    return out


def _sky(coll, sun_dir):
    """Backdrop beyond each window wall: emissive gradient sky + a lumpy cloud deck below."""
    out = []
    sky = M.emissive("CS_CabinSky", "#9fd0ff", 2.2)
    nt = sky.node_tree
    p = nt.nodes["Principled BSDF"]
    tex, ramp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeValToRGB")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tex.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    ramp.color_ramp.elements[0].color = M.rgba("#ffc07a")  # late-afternoon horizon
    ramp.color_ramp.elements[1].color = M.rgba("#4f86d6")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.40, 0.56
    nt.links.new(ramp.outputs["Color"], p.inputs["Emission Color"])
    cloud = M.paint("CS_Cloud", "#ffffff", rough=1.0, spec=0.0, var=0.0)
    cp = cloud.node_tree.nodes["Principled BSDF"]
    cp.inputs["Subsurface Weight"].default_value = 0.0
    cp.inputs["Emission Color"].default_value = M.rgba("#ffd2a8")
    cp.inputs["Emission Strength"].default_value = 0.35
    rng = random.Random(7)
    for s in (1, -1):
        out.append(G.box(f"cabin_sky_{s}", (0.2, 120, 60), loc=(s * 40, 6, 6), mat=sky, collection=coll))
        out[-1].visible_shadow = False
        for i in range(60):
            x = s * rng.uniform(6, 36)
            y = rng.uniform(-30, 40)
            r = rng.uniform(1.2, 3.4) * (abs(x) / 18)
            out.append(G.sphere("cloud", r, loc=(x, y, -0.8 - rng.uniform(0, 1.2) * abs(x) / 15),
                                scale=(1.4, 1.6, 0.55), mat=cloud, collection=coll, segs=16, rings=8))
            out[-1].visible_shadow = False
    # the low sun outside: window-shaped patches of warm light across seats and faces
    sun = bpy.data.lights.new("CS_CabinSun", "SUN")
    sun.energy, sun.color, sun.angle = 16.0, (1.0, 0.62, 0.32), math.radians(0.8)
    so = bpy.data.objects.new("CS_CabinSun", sun)
    coll.objects.link(so)
    so.rotation_euler = Vector(sun_dir).to_track_quat("Z", "Y").to_euler()
    out.append(so)
    return out


def cabin(coll, lighting="cabin_day", dressing=None):
    dressing = dressing or {}
    ys = [r * PITCH for r in range(ROWS)]
    wys = [r * PITCH for r in range(-3, ROWS)]  # windows run forward past the open front
    seat_mat = M.fabric("CS_SeatFabric", dressing.get("seat_color", "#1f6f7a"), weave=520, sheen=0.4)
    plastic = M.paint("CS_CabinPlastic", "#4a4d55", rough=0.5, var=0.03)
    cover = M.fabric("CS_HeadrestCover", "#eef0f2", weave=300)
    wall = M.paint("CS_CabinWall", "#efdcc0", rough=0.45, var=0.03, bevel=0.01)
    bezel_m = M.paint("CS_WindowBezel", "#fbf7ee", rough=0.3, var=0.01, coat=0.4)
    shade_m = M.paint("CS_WindowShade", "#e9e2d2", rough=0.6, var=0.02)
    trim = M.paint("CS_CabinTrim", "#8c7b68", rough=0.4, var=0.02)
    bin_m = M.paint("CS_Bins", "#f6f5f1", rough=0.35, var=0.02, bevel=0.01)
    door = M.paint("CS_BinDoor", "#ecebe6", rough=0.3, var=0.01, coat=0.3)
    carpet = M.stripes("CS_AisleCarpet", "#3f6fa8", "#38639a", width=0.06, axis="Y", rough=0.9)
    floor = M.paint("CS_CabinFloor", "#b8a593", rough=0.22, coat=0.7)
    ceil = M.paint("CS_CabinCeil", "#fbf5ea", rough=0.5, var=0.01)
    cp = ceil.node_tree.nodes["Principled BSDF"]  # indirect up-lighting: real cabin ceilings glow softly
    cp.inputs["Emission Color"].default_value, cp.inputs["Emission Strength"].default_value = M.rgba("#fff1dc"), 0.35

    mb = G.MeshBuilder()
    for y in ys:
        for sx in SEAT_X:
            for s in (1, -1):
                _seat(mb, s * sx, y)
    screen = M.emissive("CS_SeatScreen", "#2f6fb0", 0.9)  # glowing moving-map blue: a cool note in the warm cabin
    seats = mb.object("cabin_seats", [seat_mat, plastic, cover, screen], coll, smooth=False)
    G.bevel(seats, 0.025, 3)

    sh = G.MeshBuilder()
    for s in (1, -1):
        _wall(sh, s, wys)
        _bins(sh, s, -3.0, ys[-1] + PITCH)
    y0, y1 = -3.0, ys[-1] + PITCH
    sh.add(*G.box_geo(-WALL, WALL, y0 - 4, y1, -0.05, 0.0), None, 7)          # floor (runs under the camera)
    sh.add(*G.box_geo(-0.26, 0.26, y0 - 4, y1, 0.0, 0.006), None, 8)          # aisle runner
    sh.add(*G.box_geo(-0.86, 0.86, y0, y1, CEIL, CEIL + 0.05), None, 9)       # ceiling
    sh.add(*G.box_geo(-0.86, -0.80, y0, y1, 2.02, CEIL), None, 3)             # ceiling side drops
    sh.add(*G.box_geo(0.80, 0.86, y0, y1, 2.02, CEIL), None, 3)
    sh.add(*G.box_geo(-WALL, WALL, y1, y1 + 0.1, 0, CEIL + 0.05), None, 3)    # bulkhead at the back
    shell = sh.object("cabin_shell", [None, None, None, wall, trim, bin_m, door, floor, carpet, ceil], coll,
                      smooth=False)
    G.bevel(shell, 0.012, 2)
    ink = M.ink_outline("CS_InkOutline")
    G.outline(seats, 0.008, ink)  # props drawn with the same ink as the cast
    G.outline(shell, 0.006, ink)

    # warm cove light strips along the ceiling edges + a cool centre strip
    cove = M.emissive("CS_CoveLight", "#ffb36e", 5.0)  # amber sunset mood lighting
    strips = [G.box(f"cove_{s}", (0.03, y1 - y0, 0.02), loc=(s * 0.78, (y0 + y1) / 2, 2.05), mat=cove,
                    collection=coll) for s in (1, -1)]
    # ceiling wash: soft panels down the aisle so walkers stay lit anywhere in the cabin
    for k in range(6):
        wl = bpy.data.lights.new("CS_CabinWash", "AREA")
        wl.shape, wl.size, wl.size_y = "RECTANGLE", 0.5, 1.2
        wl.energy, wl.color = 30.0, (1.0, 0.9, 0.78)
        wl.cycles.is_caustics_light = False
        wo = bpy.data.objects.new("CS_CabinWash", wl)
        coll.objects.link(wo)
        wo.location = (0, y0 + 0.9 + k * 1.3, CEIL - 0.06)
        wo.visible_camera = False
        strips.append(wo)
    # reading-light dots + little seat-belt signs on the PSU strip
    dot = M.emissive("CS_PSUDot", "#fff6e0", 1.5)
    for y in ys:
        for s in (1, -1):
            for sx in SEAT_X:
                strips.append(G.cylinder("psu_light", 0.018, 0.01, loc=(s * sx, y - 0.1, 1.615), mat=dot,
                                         sides=10, collection=coll))
    # glass: outer pane flush with the skin (sky shows through it)
    glass = M.clear_glass("CS_CabinGlass", "#eef6ff")
    panes = []
    for y in wys:
        for s in (1, -1):
            panes.append(G.box("cabin_pane", (0.01, WIN_W, WIN_H), loc=(s * (WALL + 0.06), y + WIN_DY, WIN_Z),
                               mat=glass, collection=coll))
            panes[-1].visible_shadow = False  # caustics are off: glass would block the sun
            panes[-1].visible_camera = False  # grazing views of the thin pane read as black bars
            panes += _bezel("cabin_bezel", coll, (s * (WALL - 0.002), y + WIN_DY, WIN_Z), s, bezel_m, shade_m,
                            shade=dressing.get("shades", [0.22, 0.6, 0.15, 0.0, 0.3, 0.5, 0.25])[(wys.index(y) +
                                                                                                    (s < 0) * 3) % 7])
    sky = _sky(coll, sun_dir=(0.93, -0.25, 0.27))

    hx, hy = WALL, dressing.get("hero_row", 0) * PITCH + WIN_DY  # the window with the breather hole
    panes = [p for p in panes if not (p.name.startswith("cabin_pane") and abs(p.location.y - hy) < 1e-4
                                       and p.location.x > 0)] + hero_window(coll, hx, hy, WIN_Z)
    built = [seats, shell] + strips + panes + sky + _front_galley(coll, y0, wall, trim, plastic)
    marks = {
        "R0W": Vector((SEAT_X[2], 0.0, 0)), "R0M": Vector((SEAT_X[1], 0.0, 0)), "R0A": Vector((SEAT_X[0], 0.0, 0)),
        "aisle": Vector((0.0, -0.45, 0)), "A": Vector((SEAT_X[2], 0.0, 0)), "B": Vector((SEAT_X[1], 0.0, 0)),
        "C": Vector((0.0, -0.45, 0)), "far": Vector((0.0, 4.0, 0)),
        "window": Vector((WALL, hy, WIN_Z)),
    }
    marks["hole"] = Vector((hx + 0.03, hy, WIN_Z + HOLE_DZ))
    return {"objects": built, "marks": marks, "props": {}}
