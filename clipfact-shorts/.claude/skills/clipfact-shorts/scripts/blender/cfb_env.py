"""ClipFact environment kits: modular, seeded, art-directed sets built for the camera.

Kits:  town_street  - cobbled street, two rows of varied painted houses, props, trees, hills
       interior     - lived-in room: plank floor, papered walls, window light, furniture, set dressing
Props: lamp, tree, barrel, crate, bench, sign, flowerpot, fence, cart, table, chair, bookshelf, rug, frame

Conventions: metres, Z up. Street runs along X; the road is centred on y=0; the "far" house row faces -Y (toward a
camera that looks +Y). Characters stand on the pavement (y ~ +3.2) or the road. Every kit returns a dict of named
anchor points ("marks") so the storyboard can place characters and cameras by name instead of raw numbers.
"""
from __future__ import annotations

import math

import bpy
from mathutils import Euler, Matrix, Vector

import cfb_core as C

PALETTES = {
    # wall, trim, roof, door, accent: muted, warm, readable at phone size (see visual-style-guide.md)
    "storybook": [("#c97d5d", "#f1e3c8", "#8f3b2e", "#3f6b5c", "#e9b44c"),
                  ("#e8d3a9", "#fff4de", "#5b4a6e", "#a8443a", "#6aa0b8"),
                  ("#d8a15a", "#f6ead2", "#7a3c33", "#33506e", "#e07a5f"),
                  ("#9fb7a2", "#f3efe2", "#6b4a3a", "#b5523b", "#f2c14e"),
                  ("#c9a3b5", "#f7ecef", "#4e4466", "#3d6b6b", "#f0b65f"),
                  ("#b9644b", "#efe0c4", "#3e3a4d", "#2f5d50", "#e8c26a")],
}


def M(name, color, **kw):
    return C.mat_paint(name, color, **kw)


# ------------------------------------------------------------------------------------------------ building blocks
def gable_roof(name, x, y, z, w, d, h, mat, overhang=0.35):
    """Prism roof along X sitting on top of a w x d footprint centred at (x, y)."""
    W, D = w / 2 + overhang, d / 2 + overhang
    v = [(-W, -D, 0), (W, -D, 0), (W, D, 0), (-W, D, 0), (-W, 0, h), (W, 0, h)]
    f = [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)]
    ob = C.mesh_object(name, v, f)
    ob.location = (x, y, z)
    ob.data.materials.append(mat)
    sol = ob.modifiers.new("thick", "SOLIDIFY"); sol.thickness = 0.12
    C.add_ink(ob)
    return ob


def window(name, x, y, z, w, h, facing, trim, glass, lit=False, shutters=None, rng=None):
    """Recessed window: frame, glass pane (warm emissive when lit), sill, optional shutters."""
    fy = -facing                                       # outward normal y
    parts = [C.box(f"{name}_frame", (w + 0.16, 0.12, h + 0.16), (x, y + fy * 0.04, z - 0.08), trim, bevel=0.015)]
    gl = C.mat_emit("CF_WinLit", "#ffcf7a", 2.2) if lit else glass
    parts.append(C.box(f"{name}_glass", (w, 0.06, h), (x, y + fy * 0.09, z), gl, ink=False))
    parts.append(C.box(f"{name}_mull", (0.05, 0.05, h), (x, y + fy * 0.12, z), trim, ink=False))
    parts.append(C.box(f"{name}_mullh", (w, 0.05, 0.05), (x, y + fy * 0.12, z + h * 0.55), trim, ink=False))
    parts.append(C.box(f"{name}_sill", (w + 0.3, 0.22, 0.07), (x, y + fy * 0.1, z - 0.16), trim, bevel=0.01))
    parts.append(C.box(f"{name}_lintel", (w + 0.34, 0.16, 0.16), (x, y + fy * 0.06, z + h + 0.06), trim, bevel=0.015))
    r = rng or C.seeded(int(abs(x * 31 + z * 7)))
    if r.random() < 0.55:                              # curtains / blinds behind the glass: rooms look lived in
        cc = r.choice(["#efe6d2", "#d9b48a", "#b85a4a", "#7a9a8a", "#e8d9a8"])
        cw = w * r.uniform(0.25, 0.45)
        for sx in ((-1,) if r.random() < 0.5 else (-1, 1)):
            parts.append(C.box(f"{name}_curtain", (cw, 0.03, h * 0.95), (x + sx * (w / 2 - cw / 2), y + fy * 0.05, z), M("CF_Curtain" + cc, cc, var=0.15, pattern="stripe:6", color2=cc), ink=False))
    if shutters:
        for sx in (-1, 1):
            parts.append(C.box(f"{name}_sh{sx}", (w * 0.5, 0.05, h + 0.05), (x + sx * (w * 0.75 + 0.1), y + fy * 0.08, z - 0.02),
                               shutters, bevel=0.01))
    return parts


def house(name, x, y_front, facing, w, d, h, pal, rng, night=False):
    """A painted townhouse. facing=+1: front faces -Y (far row). Returns the objects."""
    wall_c, trim_c, roof_c, door_c, acc_c = pal
    style = rng.choice(["plaster", "brick", "plaster", "timber"])
    wall = M(f"CF_Wall_{name}", wall_c, var=0.08, scale=1.2, grime=0.35,
             pattern="brick:1" if style == "brick" else None, color2="#5a3a34", base_grime=1.4,
             tex="red_brick_03" if style == "brick" else "white_stucco_02", tint=0.35 if style == "brick" else 1.0)
    trim = M(f"CF_Trim_{name}", trim_c, var=0.05, grime=0.2, tex="white_stucco_02", tex_size=0.9)
    roof = M(f"CF_Roof_{name}", roof_c, var=0.12, pattern="shingle:1", color2="#2a1e22", grime=0.3, tex="clay_roof_tiles_02", tint=0.55, tex_size=1.6)
    door = M(f"CF_Door_{name}", door_c, var=0.1, pattern="plank:1", color2="#22181c", tex="wood_planks_grey", tex_size=1.2)
    glass = C.mat_glass("CF_Glass", "#5c7f9e")
    yc = y_front + facing * d / 2
    objs = [C.box(f"{name}_body", (w, d, h), (x, yc, 0), wall, bevel=0.04)]
    objs.append(C.box(f"{name}_plinth", (w + 0.08, d + 0.08, 0.55), (x, yc, 0), M("CF_Stone", "#8d8378", var=0.12, pattern="cobble:2", color2="#4c4640", tex="stone_wall_04", tint=0.2), bevel=0.02))
    objs.append(C.box(f"{name}_cornice", (w + 0.3, d + 0.3, 0.28), (x, yc, h - 0.1), trim, bevel=0.03))
    roof_h = rng.uniform(1.3, 2.2)
    objs.append(gable_roof(f"{name}_roof", x, yc, h + 0.15, w, d, roof_h, roof))
    if rng.random() < 0.8:
        cx = x + rng.uniform(-w * 0.3, w * 0.3)
        objs.append(C.box(f"{name}_chim", (0.55, 0.55, roof_h + 0.9), (cx, yc + facing * d * 0.15, h), M("CF_ChimBrick", "#9a5444", pattern="brick:2", color2="#4a2c28", tex="red_brick_03", tint=0.0), bevel=0.02))
        objs.append(C.box(f"{name}_chimcap", (0.7, 0.7, 0.12), (cx, yc + facing * d * 0.15, h + roof_h + 0.9), trim))
    if style == "timber":
        beam = M("CF_Beam", "#4a3328", var=0.1, tex="weathered_planks", tint=0.5)
        for bx in (-w / 2 + 0.15, w / 2 - 0.15, 0):
            objs.append(C.box(f"{name}_beam{bx:.1f}", (0.16, 0.1, h - 0.7), (x + bx, y_front - facing * 0.03, 0.6), beam, ink=False))
        objs.append(C.box(f"{name}_beamh", (w, 0.1, 0.16), (x, y_front - facing * 0.03, h * 0.48), beam, ink=False))
    floors = max(1, int((h - 0.6) / 2.7))
    cols = max(1, int(w / 1.7))
    shut = M(f"CF_Shut_{name}", acc_c, var=0.1, pattern="plank:2", color2="#2a2024", tex="wood_planks_grey", tex_size=0.8) if rng.random() < 0.5 else None
    door_col = rng.randrange(cols)
    door_x = x - w / 2 + (door_col + 0.5) * w / cols
    o = -facing                                         # outward y sign
    space_r, space_l = (x + w / 2 - 0.25) - (door_x + 0.75), (door_x - 0.75) - (x - w / 2 + 0.25)
    shop_w = min(3.6, max(space_r, space_l))
    shop = shop_w >= 1.6 and rng.random() < 0.85
    sx0 = (door_x + 0.75 + shop_w / 2) if space_r >= space_l else (door_x - 0.75 - shop_w / 2)
    flowers = rng.random() < 0.55
    for fl in range(floors):
        for c in range(cols):
            wx = x - w / 2 + (c + 0.5) * w / cols
            wz = 0.95 + fl * 2.7 + (0.35 if fl else 0)
            if fl == 0 and shop and c != door_col and abs(wx - sx0) < shop_w / 2 + 0.5:
                continue                                # the shop bay replaces this ground-floor window
            if fl and flowers and rng.random() < 0.7:   # window box under the sill: trailing leaves + blooms
                bz = wz + 0.2 - 0.09
                objs.append(C.box(f"{name}_wbox", (0.95, 0.26, 0.2), (wx, y_front + o * 0.2, bz), M("CF_WinBox", "#7a4a32", var=0.1, pattern="plank:3", color2="#3a2418", tex="weathered_planks", tint=0.6, tex_size=0.8), bevel=0.01))
                objs.append(C.prim("ico", f"{name}_wleaf", (wx, y_front + o * 0.22, bz + 0.24), (0.5, 0.16, 0.14), M("CF_WinLeaf", "#4f8f3e", var=0.3, scale=12, grime=0.3), subdivisions=2, ink=False))
                bc = rng.choice(["#e05a6a", "#f2c14e", "#f28ab2", "#ffffff", "#b06ad0"])
                for k in range(4):
                    objs.append(C.prim("ico", f"{name}_wbloom", (wx - 0.33 + k * 0.22 + rng.uniform(-0.04, 0.04), y_front + o * rng.uniform(0.14, 0.32), bz + rng.uniform(0.28, 0.36)),
                                       (0.075,) * 3, M("CF_Bloom" + bc, bc, var=0.15, scale=8, grime=0.1), subdivisions=1, ink=False))
            if fl == 0 and c == door_col:
                objs.append(C.box(f"{name}_doorframe", (1.25, 0.14, 2.35), (wx, y_front - facing * 0.05, 0.2), trim, bevel=0.02))
                objs.append(C.box(f"{name}_door", (1.0, 0.12, 2.15), (wx, y_front - facing * 0.09, 0.2), door, bevel=0.01))
                for pz in (0.45, 1.35):                  # two raised panels
                    objs.append(C.box(f"{name}_panel", (0.62, 0.04, 0.6), (wx, y_front - facing * 0.16, pz), door, bevel=0.02))
                objs.append(C.box(f"{name}_transom", (0.9, 0.05, 0.3), (wx, y_front - facing * 0.1, 2.45), glass, ink=False))
                objs.append(C.box(f"{name}_number", (0.18, 0.03, 0.14), (wx + 0.42, y_front - facing * 0.17, 2.0), M("CF_Brass", "#d8a640", rough=0.35), ink=False))
                objs.append(C.box(f"{name}_step", (1.5, 0.6, 0.2), (wx, y_front - facing * 0.3, 0), M("CF_Stone", "#8d8378"), bevel=0.02))
                objs.append(C.prim("sphere", f"{name}_knob", (wx + 0.35, y_front - facing * 0.18, 1.2), (0.05, 0.05, 0.05), M("CF_Brass", "#d8a640", rough=0.35), ink=False))
                lx = wx + (0.85 if wx < sx0 or not shop else -0.85)   # wall lamp beside the door
                objs.append(C.box(f"{name}_sconce", (0.08, 0.16, 0.08), (lx, y_front + o * 0.08, 2.1), M("CF_Iron", "#2f3140")))
                objs.append(C.box(f"{name}_sconce_glass", (0.18, 0.18, 0.26), (lx, y_front + o * 0.2, 1.98), C.mat_emit("CF_SconceGlow", "#ffd9a0", 4.0 if night else 0.9), ink=False))
                objs.append(C.box(f"{name}_sconce_cap", (0.24, 0.24, 0.05), (lx, y_front + o * 0.2, 2.24), M("CF_Iron", "#2f3140")))
                continue
            lit = night and rng.random() < 0.6
            objs += window(f"{name}_w{fl}{c}", wx, y_front - facing * 0.02, wz + 0.2, 0.85, 1.25, facing, trim, glass, lit, shut, rng)
    for fl in range(1, floors):                         # stone string course at every floor line
        objs.append(C.box(f"{name}_ledge{fl}", (w + 0.12, 0.2, 0.14), (x, y_front - facing * 0.08, fl * 2.7 + 0.45), trim, bevel=0.02))
    pipe = M("CF_Pipe", "#5d5f66", var=0.08, rough=0.4)
    objs.append(C.prim("cyl", f"{name}_pipe", (x + w / 2 - 0.18, y_front - facing * 0.12, h / 2), (0.06, 0.06, h / 2), pipe, vertices=10))
    if floors > 1 and rng.random() < 0.45:              # iron balcony on the first floor
        bx = x - w / 2 + (rng.randrange(cols) + 0.5) * w / cols
        rail = M("CF_Rail", "#2f3a38", var=0.05, rough=0.4)
        objs.append(C.box(f"{name}_balc", (1.5, 0.7, 0.12), (bx, y_front - facing * 0.35, 3.0), trim, bevel=0.02))
        for k in range(9):
            objs.append(C.box(f"{name}_bal_post", (0.03, 0.03, 0.9), (bx - 0.7 + k * 0.175, y_front - facing * 0.68, 3.12), rail, ink=False))
        objs.append(C.box(f"{name}_bal_top", (1.5, 0.05, 0.05), (bx, y_front - facing * 0.68, 4.0), rail))
    if shop:                                            # shop bay: see-through glass, lit shelves of goods, fascia sign, awning
        D = 0.6                                         # bay depth out from the wall
        inside = rng.choice(["#f3e2bf", "#eed6c8", "#dfe8d0", "#f4ead8"])
        objs.append(C.box(f"{name}_shopback", (shop_w, 0.04, 2.1), (sx0, y_front + o * 0.03, 0.45), M("CF_ShopIn" + inside, inside, var=0.08, grime=0.3, emit=0.35, pattern="stripe:2", color2=inside), ink=False))
        objs.append(C.box(f"{name}_shopsill", (shop_w + 0.24, D, 0.48), (sx0, y_front + o * D / 2, 0), door, bevel=0.02))
        objs.append(C.box(f"{name}_shoptop", (shop_w + 0.24, D + 0.04, 0.16), (sx0, y_front + o * D / 2, 2.4), door, bevel=0.02))
        for sx in (-1, 1):
            objs.append(C.box(f"{name}_shoppost", (0.12, D, 1.95), (sx0 + sx * (shop_w / 2 + 0.06), y_front + o * D / 2, 0.46), door, bevel=0.01))
        shelf = M("CF_ShopShelf", "#8a5e3c", var=0.1, pattern="plank:2", color2="#3a2618", tex="weathered_planks", tint=0.5, tex_size=0.8)
        gcols = ["#d8463a", "#e9b44c", "#4f8a6e", "#3d71c4", "#e07a8a", "#f1e7cf", "#8a5a9a", "#f28a3a"]
        for row, (sz, dep) in enumerate(((0.48, 0.42), (1.12, 0.24), (1.66, 0.2))):
            if row:
                objs.append(C.box(f"{name}_shelf", (shop_w - 0.04, dep + 0.05, 0.04), (sx0, y_front + o * (0.05 + dep / 2), sz - 0.04), shelf, ink=False))
            gx = sx0 - shop_w / 2 + 0.08
            while gx < sx0 + shop_w / 2 - 0.2:          # goods: jars, boxes, bottles, loaves of all heights
                gw, gh = rng.uniform(0.1, 0.22), rng.uniform(0.12, 0.34) if row else rng.uniform(0.15, 0.42)
                gm = M("CF_Goods" + str(rng.randrange(len(gcols))), gcols[rng.randrange(len(gcols))], var=0.1, grime=0.15)
                gy = y_front + o * (0.1 + rng.uniform(0, dep - 0.12))
                if rng.random() < 0.45:
                    objs.append(C.prim("cyl", f"{name}_jar", (gx + gw / 2, gy, sz + gh / 2), (gw / 2.3, gw / 2.3, gh / 2), gm, vertices=12, ink=False))
                else:
                    objs.append(C.box(f"{name}_good", (gw, gw * 0.8, gh), (gx + gw / 2, gy, sz), gm, ink=False, rot=(0, 0, rng.uniform(-0.15, 0.15))))
                gx += gw + rng.uniform(0.02, 0.08)
        pane = C.box(f"{name}_shopglass", (shop_w, 0.03, 1.92), (sx0, y_front + o * (D - 0.03), 0.48), C.mat_glass("CF_ShopGlass", "#eef6fa", clear=True), ink=False)
        pane.visible_shadow = False
        objs.append(pane)
        for k in (1, 2):
            objs.append(C.box(f"{name}_shopmull", (0.05, 0.05, 1.92), (sx0 - shop_w / 2 + k * shop_w / 3, y_front + o * (D - 0.01), 0.48), door, ink=False))
        objs.append(C.box(f"{name}_fascia", (shop_w + 0.4, 0.14, 0.5), (sx0, y_front + o * (D + 0.05), 2.56),
                          M(f"CF_Fascia_{name}", acc_c, var=0.06, grime=0.2, tex="wood_planks_grey", tex_size=1.0), bevel=0.02))
        objs.append(C.box(f"{name}_letters", (shop_w * 0.7, 0.04, 0.2), (sx0, y_front + o * (D + 0.13), 2.71), M("CF_Letters", "#f6efe0"), ink=False))
        aw = M(f"CF_Awn_{name}", acc_c, var=0.06, pattern="stripe:3", color2="#f4efe4")
        objs.append(C.box(f"{name}_awning", (shop_w + 0.3, 1.1, 0.05), (sx0, y_front + o * (D + 0.62), 2.88), aw, rot=(math.radians(-16 * facing), 0, 0)))
    for k in range(rng.randrange(0, 3)):                # rooftop vents / AC boxes
        objs.append(C.box(f"{name}_vent", (0.5, 0.5, 0.4), (x + rng.uniform(-w / 3, w / 3), yc + facing * d * 0.25, h + 0.1),
                          M("CF_Vent", "#9a9ca4", var=0.08, rough=0.4), bevel=0.02))
    for o in objs:
        o["cf_kind"] = "building"
    return objs


# ------------------------------------------------------------------------------------------------ props
def tube(name, p0, p1, r, mat, ink=True):
    """Cylinder from p0 to p1 (local coords when parented to a root)."""
    a, b = Vector(p0), Vector(p1)
    d = b - a
    return C.prim("cyl", name, tuple((a + b) / 2), (r, r, d.length / 2), mat, rot=d.to_track_quat("Z", "Y").to_euler(), vertices=10, ink=ink)


STREET_KINDS = ("cafe", "aframe", "bike", "newsbox", "planter", "fruit_stall", "bollard")


def street_prop(kind, rng):
    """Pavement dressing built around the origin (x = along the wall, -y = toward the street); caller parents to a root."""
    out = []
    P = lambda *a, **k: out.append(C.prim(*a, **k)) or out[-1]
    B = lambda *a, **k: out.append(C.box(*a, **k)) or out[-1]
    iron = M("CF_Iron", "#2f3140", var=0.06, rough=0.5)
    wood = M("CF_Wood", "#9a6a43", var=0.12, pattern="plank:1", color2="#3c2a20", tex="weathered_planks", tint=0.45, tex_size=1.0)
    if kind == "cafe":                                 # bistro table, two chairs, striped parasol
        top = M("CF_CafeTop", "#f1ece0", var=0.05, rough=0.4)
        P("cyl", "cafe_top", (0, 0, 0.73), (0.38, 0.38, 0.02), top, vertices=24)
        out.append(tube("cafe_stem", (0, 0, 0.02), (0, 0, 0.72), 0.03, iron))
        P("cyl", "cafe_base", (0, 0, 0.02), (0.22, 0.22, 0.02), iron, vertices=16)
        P("cyl", "cafe_cup", (0.12, -0.06, 0.79), (0.04, 0.04, 0.04), top, vertices=10, ink=False)
        seat = M("CF_CafeSeat", rng.choice(["#3f6b5c", "#a8443a", "#33506e"]), var=0.06, rough=0.45)
        for sx in (-1, 1):
            cx = sx * 0.62
            P("cyl", "chair_seat", (cx, 0, 0.45), (0.19, 0.19, 0.025), seat, vertices=16)
            for lx, ly in ((-0.13, -0.13), (0.13, -0.13), (-0.13, 0.13), (0.13, 0.13)):
                out.append(tube("chair_leg", (cx + lx * 1.15, ly * 1.15, 0), (cx + lx, ly, 0.44), 0.012, iron, ink=False))
            out.append(tube("chair_back_l", (cx + sx * 0.16, -0.12, 0.46), (cx + sx * 0.2, -0.12, 0.9), 0.012, iron, ink=False))
            out.append(tube("chair_back_r", (cx + sx * 0.16, 0.12, 0.46), (cx + sx * 0.2, 0.12, 0.9), 0.012, iron, ink=False))
            B("chair_back", (0.06, 0.28, 0.16), (cx + sx * 0.2, 0, 0.72), seat)
        cnv = M("CF_Parasol" + str(rng.randrange(3)), rng.choice(["#d8463a", "#2f7a6a", "#e9b44c"]), var=0.05, pattern="stripe:2", color2="#f4efe4")
        out.append(tube("parasol_pole", (0, 0, 0.75), (0, 0, 2.45), 0.025, M("CF_PoleWhite", "#ece6da")))
        P("cone", "parasol", (0, 0, 2.3), (1.25, 1.25, 0.25), cnv, vertices=16, radius1=1.0, radius2=0.0)
    elif kind == "aframe":                             # chalkboard sign
        board = M("CF_Chalk", "#2f3a35", var=0.15, scale=6, grime=0.2)
        for sy in (-1, 1):
            B("aframe_board", (0.62, 0.04, 0.95), (0, sy * 0.2, 0), wood, rot=(math.radians(sy * -12), 0, 0), bevel=0.01)
            B("aframe_slate", (0.5, 0.02, 0.75), (0, sy * 0.225, 0.1), board, rot=(math.radians(sy * -12), 0, 0), ink=False)
        chalk = M("CF_ChalkLine", "#f2efe6", var=0.2, scale=12)
        for k, (wd, hc) in enumerate(((0.36, "#f2efe6"), (0.28, "#f2c14e"), (0.32, "#f2efe6"), (0.2, "#e07a8a"))):
            B("chalk_line", (wd, 0.01, 0.045), (0, -0.25 + k * 0.0, 0.68 - k * 0.14), M("CF_ChalkLine" + hc, hc, var=0.2, scale=12),
              rot=(math.radians(12), 0, 0), ink=False)
    elif kind == "bike":                               # leaning bicycle, x = along the wall
        fr = M("CF_BikeFrame" + str(rng.randrange(3)), rng.choice(["#d8463a", "#3d71c4", "#2f7a6a"]), var=0.05, rough=0.35)
        tyre = M("CF_Tyre", "#2c2a33", var=0.05, rough=0.8)
        for wx in (-0.52, 0.52):
            P("torus", "bike_wheel", (wx, 0, 0.34), (1, 1, 1), tyre, rot=(math.pi / 2, 0, 0), major_radius=0.32, minor_radius=0.022, major_segments=32, minor_segments=8)
            P("cyl", "bike_hub", (wx, 0, 0.34), (0.03, 0.03, 0.04), iron, rot=(math.pi / 2, 0, 0), vertices=8, ink=False)
        pts = {"bb": (-0.02, 0, 0.3), "seat": (-0.15, 0, 0.82), "head": (0.38, 0, 0.82), "rw": (-0.52, 0, 0.34), "fw": (0.52, 0, 0.34)}
        for a, b in (("bb", "seat"), ("bb", "head"), ("seat", "head"), ("bb", "rw"), ("seat", "rw"), ("head", "fw")):
            out.append(tube("bike_tube", pts[a], pts[b], 0.018, fr, ink=False))
        B("bike_saddle", (0.22, 0.09, 0.05), (-0.18, 0, 0.86), M("CF_Saddle", "#3a2c26", var=0.08))
        out.append(tube("bike_bar", (0.4, -0.24, 0.94), (0.4, 0.24, 0.94), 0.016, iron, ink=False))
        out.append(tube("bike_stem", (0.38, 0, 0.82), (0.4, 0, 0.94), 0.016, iron, ink=False))
        B("bike_basket", (0.26, 0.3, 0.18), (0.58, 0, 0.78), M("CF_Wicker", "#c89a5a", var=0.2, pattern="plank:6", color2="#7a5a32"), bevel=0.01)
    elif kind == "newsbox":
        col = rng.choice(["#3d71c4", "#d8463a", "#f2c14e"])
        B("news_body", (0.52, 0.42, 0.62), (0, 0, 0.38), M("CF_News" + col, col, var=0.06, rough=0.4, grime=0.3), bevel=0.02)
        B("news_window", (0.38, 0.02, 0.3), (0, -0.21, 0.62), M("CF_Newspaper", "#ebe4d2", var=0.25, scale=14, pattern="stripe:8", color2="#9a958a"), ink=False)
        B("news_top", (0.56, 0.46, 0.04), (0, 0, 1.0), M("CF_News" + col, col))
        for lx, ly in ((-0.2, -0.15), (0.2, -0.15), (-0.2, 0.15), (0.2, 0.15)):
            B("news_leg", (0.04, 0.04, 0.38), (lx, ly, 0), iron)
    elif kind == "planter":
        B("planter_box", (1.3, 0.55, 0.5), (0, 0, 0), M("CF_Planter", "#b9b0a2", var=0.08, grime=0.4, pattern="slab:0.65", color2="#7d7468", tex="concrete_floor_02", tint=0.5), bevel=0.03)
        B("planter_soil", (1.2, 0.45, 0.04), (0, 0, 0.47), M("CF_Soil", "#4a3528", var=0.3, scale=10), ink=False)
        lf = M("CF_Shrub" + str(rng.randrange(2)), rng.choice(["#4f8f3e", "#5d9c46"]), var=0.35, scale=9, grime=0.5)
        for k in range(4):
            P("ico", "shrub", (-0.45 + k * 0.3 + rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05), 0.68 + rng.uniform(0, 0.12)), (0.28, 0.24, rng.uniform(0.25, 0.36)), lf, subdivisions=2)
        if rng.random() < 0.6:
            bc = rng.choice(["#e05a6a", "#f2c14e", "#f28ab2", "#ffffff"])
            for k in range(6):
                P("ico", "bloom", (rng.uniform(-0.55, 0.55), rng.uniform(-0.2, 0.2), rng.uniform(0.85, 1.0)), (0.07,) * 3, M("CF_Bloom" + bc, bc, var=0.15, scale=8, grime=0.1), subdivisions=1, ink=False)
    elif kind == "fruit_stall":                        # tilted crates of fruit on a trestle
        B("stall_table", (1.5, 0.75, 0.06), (0, 0, 0.72), wood, bevel=0.01)
        for lx in (-0.65, 0.65):
            for ly in (-0.3, 0.3):
                B("stall_leg", (0.06, 0.06, 0.72), (lx, ly, 0), wood)
        crate = M("CF_FruitCrate", "#c8a070", var=0.15, pattern="plank:3", color2="#6a4a2a")
        for k, fc in enumerate(rng.sample(["#d8352e", "#f28a2a", "#f2d23a", "#7cbf4a", "#8a3a6a"], 3)):
            cx = -0.48 + k * 0.48
            B("fruit_crate", (0.44, 0.6, 0.16), (cx, 0.02, 0.78), crate, rot=(math.radians(14), 0, 0), bevel=0.01)
            fm = M("CF_Fruit" + fc, fc, var=0.12, rough=0.35, grime=0.1)
            for i in range(9):
                fx, fy = (i % 3 - 1) * 0.12, (i // 3 - 1) * 0.16
                P("sphere", "fruit", (cx + fx + rng.uniform(-0.02, 0.02), fy + 0.02, 0.95 + fy * 0.25 + rng.uniform(0, 0.03)), (0.065,) * 3, fm, segments=12, ring_count=8, ink=False)
    elif kind == "bollard":
        P("cyl", "bollard", (0, 0, 0.45), (0.09, 0.09, 0.45), iron, vertices=12)
        P("sphere", "bollard_cap", (0, 0, 0.9), (0.1, 0.1, 0.07), iron, segments=12, ring_count=6)
        P("cyl", "bollard_band", (0, 0, 0.75), (0.095, 0.095, 0.03), M("CF_Brass", "#d8a640", rough=0.35), vertices=12, ink=False)
    return out


CAR_COLOURS = ["#9e2b27", "#2f5378", "#d8d3c7", "#3d5f4a", "#b8922e", "#585d64", "#7c2c42", "#ece9e2", "#20262e"]
# x, z_bottom, z_belt, z_roof, half width: a compact hatchback, nose at +x
CAR_SECTIONS = [(-2.02, 0.40, 0.80, 0.84, 0.74), (-1.96, 0.30, 0.90, 1.00, 0.83), (-1.80, 0.26, 0.94, 1.24, 0.87),
                (-1.45, 0.26, 0.95, 1.43, 0.88), (-1.00, 0.26, 0.95, 1.48, 0.88), (-0.45, 0.26, 0.94, 1.50, 0.88),
                (0.05, 0.26, 0.93, 1.49, 0.88), (0.50, 0.26, 0.92, 1.42, 0.88), (0.85, 0.26, 0.90, 1.16, 0.88),
                (1.15, 0.26, 0.86, 0.92, 0.88), (1.50, 0.26, 0.82, 0.86, 0.87), (1.80, 0.28, 0.77, 0.80, 0.85),
                (1.95, 0.33, 0.71, 0.73, 0.80), (2.02, 0.42, 0.62, 0.63, 0.70)]


def mat_carpaint(name, color, metallic=0.25):
    """Clear-coated car paint: sharp sky reflections on top of a satin base. This is what stops cars reading as plastic toys."""
    m, n, l = C.new_mat(name)
    if n is None:
        return m
    b = n.new("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = C.hexrgb(color)
    b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = metallic, 0.38
    b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = 1.0, 0.04
    return C._finish(m, b.outputs[0], n, l)


def mat_lens(name, color, glow):
    """Lamp lens: glossy coated plastic that glows, so it catches reflections instead of reading as a flat sticker."""
    m, n, l = C.new_mat(name)
    if n is None:
        return m
    b = n.new("ShaderNodeBsdfPrincipled")
    c = C.hexrgb(color)
    b.inputs["Base Color"].default_value = (c[0] * 0.5, c[1] * 0.5, c[2] * 0.5, 1)
    b.inputs["Roughness"].default_value, b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = 0.2, 1.0, 0.02
    b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = c, glow
    return C._finish(m, b.outputs[0], n, l)


def car_parts(r):
    """Car body as one loft of rounded cross-sections (subdivided), glass as faces of the same surface, wheel arches
    cut with booleans and lined dark; tyres with sidewalls, alloy rims, lights, bumpers, mirrors. Local coords."""
    import bmesh
    out = []
    P = lambda *a, **k: out.append(C.prim(*a, **k)) or out[-1]
    B = lambda *a, **k: out.append(C.box(*a, **k)) or out[-1]
    col = r.choice(CAR_COLOURS)
    paint = mat_carpaint("CF_CarPaint" + col, col, metallic=r.choice([0.0, 0.3, 0.5]))
    roof_c = r.choice(["#ece9e2", "#20262e"]) if r.random() < 0.3 else col
    roofp = mat_carpaint("CF_CarPaint" + roof_c, roof_c) if roof_c != col else paint
    glass = C.mat_glass("CF_CarGlass", "#3c4c5a")
    trim = M("CF_CarTrim", "#1e2024", var=0.04, rough=0.55)
    chrome = mat_carpaint("CF_Chrome", "#cfd3da", metallic=1.0)
    # --- body loft: 18-point loop per section (bottom centre, +y side up over the roof, -y side back down)
    bm = bmesh.new()
    loops = []
    for sx, zb, zbelt, zroof, w in CAR_SECTIONS:
        gh = max(0.0, zroof - zbelt)
        cab = min(1.0, max(0.0, (gh - 0.06) / 0.3))
        wr = w * 0.9 * (1 - cab) + 0.69 * cab                  # glasshouse tucks in (tumblehome) where there is a cabin
        half = [(0.0, zb), (0.8 * w, zb), (w, zb + 0.14), (w, (zb + zbelt) / 2 + 0.05), (0.98 * w, zbelt - 0.07), (0.93 * w, zbelt),
                (wr + 0.03 * (1 - cab), zbelt + 0.12 * gh + 0.01), (wr * 0.93, zbelt + 0.86 * gh), (wr * 0.55, zroof), (0.0, zroof + 0.015)]
        ring = half + [(-py, pz) for py, pz in half[-2:0:-1]]
        loops.append([bm.verts.new((sx, py, pz)) for py, pz in ring])
    N = len(loops[0])
    def kind(xm, j):                                      # material per face: 0 paint, 1 glass, 2 roof
        seg = min(j, N - 1 - j)                           # mirrored segment index 0..8
        if seg == 6 and -1.42 < xm < 0.5 and not (-0.5 < xm < -0.32):
            return 1                                      # side windows, B-pillar left as paint
        if seg >= 7 and (0.5 < xm < 1.12 or -1.88 < xm < -1.47):
            return 1                                      # windscreen, rear window
        if seg >= 7 and -1.47 <= xm <= 0.5:
            return 2
        return 0
    for i in range(len(loops) - 1):
        xm = (CAR_SECTIONS[i][0] + CAR_SECTIONS[i + 1][0]) / 2
        for j in range(N):
            f = bm.faces.new((loops[i][j], loops[i][(j + 1) % N], loops[i + 1][(j + 1) % N], loops[i + 1][j]))
            f.material_index, f.smooth = kind(xm, j), True
    for lp in (loops[0], loops[-1]):
        f = bm.faces.new(lp); f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    try:                                                   # keep the shoulder and sill lines crisp under subdivision
        cr = bm.edges.layers.float.new("crease_edge")
        for i in range(len(loops) - 1):
            for j in (5, N - 5, 2, N - 2):
                e = bm.edges.get((loops[i][j], loops[i + 1][j]))
                if e:
                    e[cr] = 0.55
    except Exception:
        pass
    me = bpy.data.meshes.new("car_body"); bm.to_mesh(me); bm.free()
    for mt in (paint, glass, roofp):
        me.materials.append(mt)
    body = C.link(bpy.data.objects.new("car_body", me), "PROPS")
    sub = body.modifiers.new("smooth", "SUBSURF"); sub.levels, sub.render_levels = 1, 2
    out.append(body)
    WZ, WR = 0.34, 0.33
    liner = M("CF_ArchLiner", "#121315", var=0.05, rough=0.9)
    for wx in (-1.28, 1.3):
        cut = C.prim("cyl", "car_arch_cut", (wx, 0, WZ), (WR + 0.08, WR + 0.08, 1.2), None, rot=(math.pi / 2, 0, 0), vertices=32, ink=False)
        cut.hide_render, cut.display_type = True, "WIRE"
        bo = body.modifiers.new("arch", "BOOLEAN"); bo.operation, bo.object = "DIFFERENCE", cut
        out.append(cut)
        P("cyl", "car_arch_liner", (wx, 0, WZ), (WR + 0.07, WR + 0.07, 0.83), liner, rot=(math.pi / 2, 0, 0), vertices=32, ink=False)
        for sy in (-1, 1):
            wy = sy * 0.74
            P("torus", "car_tyre", (wx, wy, WZ), (1, 1, 1.45), M("CF_Tyre", "#232428", var=0.05, rough=0.85), rot=(math.pi / 2, 0, 0),
              major_radius=WR - 0.085, minor_radius=0.085, major_segments=36, minor_segments=12)
            P("cyl", "car_rim", (wx, wy + sy * 0.035, WZ), (WR - 0.115, WR - 0.115, 0.05), chrome, rot=(math.pi / 2, 0, 0), vertices=28, ink=False)
            P("cyl", "car_rim_dish", (wx, wy + sy * 0.05, WZ), (WR - 0.15, WR - 0.15, 0.04), M("CF_RimDark", "#3a3d44", rough=0.4), rot=(math.pi / 2, 0, 0), vertices=24, ink=False)
            for k in range(5):
                B("car_spoke", (0.045, 0.03, WR - 0.13), (wx, wy + sy * 0.075, WZ), chrome, rot=(0, k * 2 * math.pi / 5 + 0.3, 0), ink=False)
            P("cyl", "car_hub", (wx, wy + sy * 0.09, WZ), (0.045, 0.045, 0.02), chrome, rot=(math.pi / 2, 0, 0), vertices=12, ink=False)
    for sy in (-1, 1):
        P("sphere", "car_headlight", (1.93, sy * 0.57, 0.63), (0.06, 0.14, 0.055), mat_lens("CF_Headlight", "#f4f6ff", 0.8), segments=16, ring_count=8, ink=False)
        P("sphere", "car_taillight", (-1.995, sy * 0.6, 0.74), (0.03, 0.12, 0.05), mat_lens("CF_Taillight", "#c42420", 0.7), segments=16, ring_count=8, ink=False)
        P("sphere", "car_mirror", (0.62, sy * 0.95, 1.0), (0.09, 0.08, 0.06), paint, segments=16, ring_count=8, ink=False)
        P("sphere", "car_mirror_arm", (0.66, sy * 0.88, 0.97), (0.05, 0.05, 0.025), trim, segments=10, ring_count=6, ink=False)
        for hx in (0.2, -0.78):                           # door handles
            P("sphere", "car_handle", (hx, sy * 0.885, 0.86), (0.08, 0.02, 0.018), chrome, segments=12, ring_count=6, ink=False)
        B("car_sideskirt", (2.2, 0.04, 0.07), (-0.0, sy * 0.86, 0.24), trim, bevel=0.015, ink=False)
    for bx, bz in ((2.0, 0.3), (-2.0, 0.34)):
        B("car_bumper", (0.18, 1.62, 0.16), (bx, 0, bz), trim, bevel=0.06, ink=False)
        B("car_plate", (0.02, 0.44, 0.11), (bx + (0.095 if bx > 0 else -0.095), 0, bz + 0.03), M("CF_Plate", "#f1ede2", rough=0.4), ink=False)
    B("car_grille", (0.06, 0.82, 0.12), (2.0, 0, 0.48), trim, bevel=0.03, ink=False)
    return out


def prop(kind, loc, rot_z=0.0, rng=None, scale=1.0, night=False):
    x, y, z = loc
    out = []
    P = lambda *a, **k: out.append(C.prim(*a, **k)) or out[-1]
    B = lambda *a, **k: out.append(C.box(*a, **k)) or out[-1]
    iron = M("CF_Iron", "#2f3140", var=0.06, rough=0.5)
    wood = M("CF_Wood", "#9a6a43", var=0.12, pattern="plank:1", color2="#3c2a20", tex="weathered_planks", tint=0.45, tex_size=1.0)
    if kind in STREET_KINDS:
        root = C.link(bpy.data.objects.new(kind, None), "PROPS")
        root.location, root.rotation_euler, root.scale = (x, y, z), (0, 0, rot_z), (scale,) * 3
        for o in street_prop(kind, rng or C.seeded(int(abs(x * 31 + y * 17)) + 3)):
            o.parent = root
            out.append(o)
        out.append(root)
    elif kind == "lamp":
        P("cyl", "lamp_pole", (x, y, 1.6 * scale), (0.07, 0.07, 1.6 * scale), iron, vertices=12)
        B("lamp_base", (0.3, 0.3, 0.35), (x, y, 0), iron)
        lantern = C.mat_emit("CF_LampGlow", "#ffd08a", 6.0 if night else 1.2)
        B("lamp_glass", (0.32, 0.32, 0.45), (x, y, 3.2 * scale), lantern, ink=False)
        B("lamp_cap", (0.46, 0.46, 0.12), (x, y, 3.65 * scale), iron)
        if night:
            C.point_light("lamp_light", (x, y, 3.3 * scale), "#ffc77a", 220)
    elif kind == "tree":
        r = rng or C.seeded(int(x * 100))
        s = scale
        bark = M("CF_Bark", "#6b4a35", var=0.2, scale=8, grime=0.4, pattern="plank:6", color2="#3e2a1e", tex="bark_brown_02", tint=0.3, coords="world")
        P("cone", "tree_trunk", (x, y, 1.4 * s), (0.2 * s, 0.2 * s, 1.4 * s), bark, vertices=12, radius1=1.0, radius2=0.55)
        for i in range(4):                                # branches fan out into the crown
            a = i * 1.57 + r.uniform(-0.4, 0.4)
            P("cone", "tree_branch", (x + math.cos(a) * 0.35 * s, y + math.sin(a) * 0.35 * s, 2.6 * s), (0.07 * s, 0.07 * s, 0.6 * s), bark,
              vertices=8, radius1=1.0, radius2=0.4, rot=(math.cos(a + 1.57) * 0.7, math.sin(a + 1.57) * 0.7, 0))
        key = int(abs(x * 10)) % 3
        leaf = M(f"CF_Leaf{key}", ["#4f8f3e", "#5d9c46", "#457f3a"][key], var=0.35, scale=9, grime=0.5)
        leaf_hi = M(f"CF_LeafHi{key}", ["#7cb556", "#86bd5c", "#6faa4c"][key], var=0.3, scale=11, grime=0.3)
        tex = bpy.data.textures.get("CF_LeafNoise") or bpy.data.textures.new("CF_LeafNoise", "CLOUDS")
        tex.noise_scale = 0.35
        leaf_dk = M(f"CF_LeafDk{key}", ["#2f5f2a", "#3a6a30", "#2c5a2c"][key], var=0.3, scale=9, grime=0.6)
        import bmesh
        bm = bmesh.new()
        for i in range(12):
            a, rr = r.uniform(0, 6.28), r.uniform(0.2, 1.1)
            z_ = 3.1 + r.uniform(-0.4, 1.0)
            c = Vector((x + math.cos(a) * rr * s, y + math.sin(a) * rr * s, z_ * s))
            rad = Vector((r.uniform(0.6, 0.95) * s,) * 2 + (r.uniform(0.5, 0.8) * s,))
            o = P("ico", "tree_leaves", tuple(c), tuple(rad * 0.85), leaf_dk, subdivisions=2)   # dark core: depth between clumps
            d = o.modifiers.new("lumpy", "DISPLACE"); d.texture = tex; d.strength = 0.4; d.mid_level = 0.5; d.texture_coords = "GLOBAL"
            for _k in range(70):                          # leaf clusters: small flat tilted discs on the blob's skin
                v = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1) + 0.25)).normalized()
                p_ = c + Vector((v.x * rad.x, v.y * rad.y, v.z * rad.z)) * r.uniform(0.85, 1.08)
                res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r.uniform(0.09, 0.17) * s)
                m = Matrix.Translation(p_) @ Euler((r.uniform(0, 3), r.uniform(0, 3), r.uniform(0, 3))).to_matrix().to_4x4() @ Matrix.Diagonal((1.3, 0.9, 0.3, 1))
                bmesh.ops.transform(bm, matrix=m, verts=res["verts"])
                slot = 1 if p_.z > (3.35 * s) or r.random() < 0.3 else (2 if r.random() < 0.2 else 0)
                for f in {f for vv in res["verts"] for f in vv.link_faces}:
                    f.material_index, f.smooth = slot, True
        me = bpy.data.meshes.new("tree_foliage"); bm.to_mesh(me); bm.free()
        me.materials.append(leaf); me.materials.append(leaf_hi); me.materials.append(leaf_dk)
        out.append(C.link(bpy.data.objects.new("tree_foliage", me), "WORLD"))
    elif kind == "barrel":
        P("cyl", "barrel", (x, y, 0.45 * scale), (0.32 * scale, 0.32 * scale, 0.45 * scale), M("CF_BarrelWood", "#8a5a36", pattern="plank:4", color2="#3a2618"), vertices=16)
        for hz in (0.18, 0.72):
            P("cyl", "barrel_band", (x, y, hz * scale), (0.335 * scale, 0.335 * scale, 0.03 * scale), iron, vertices=16, ink=False)
    elif kind == "crate":
        B("crate", (0.7 * scale, 0.7 * scale, 0.6 * scale), (x, y, z), wood, rot=(0, 0, rot_z), bevel=0.02)
    elif kind == "bench":
        B("bench_seat", (1.8, 0.45, 0.08), (x, y, 0.45), wood, rot=(0, 0, rot_z), bevel=0.01)
        B("bench_back", (1.8, 0.06, 0.4), (x + math.sin(rot_z) * 0.2, y + math.cos(rot_z) * 0.2, 0.6), wood, rot=(0, 0, rot_z), bevel=0.01)
        for sx in (-0.75, 0.75):
            B("bench_leg", (0.08, 0.4, 0.45), (x + sx * math.cos(rot_z), y - sx * math.sin(rot_z), 0), iron, rot=(0, 0, rot_z))
    elif kind == "sign":
        B("sign_post", (0.1, 0.1, 2.4), (x, y, 0), wood)
        B("sign_board", (1.2, 0.08, 0.6), (x, y - 0.06, 1.7), M("CF_SignBoard", "#e9d7ae", var=0.06), bevel=0.02)
    elif kind == "flowerpot":
        P("cyl", "pot", (x, y, 0.22), (0.24, 0.24, 0.22), M("CF_Terracotta", "#b8613f"), vertices=14)
        bloom = M("CF_Bloom" + str(int(abs(x * 7)) % 3), ["#e05a6a", "#f2c14e", "#b06ad0"][int(abs(x * 7)) % 3], var=0.2, scale=8)
        P("ico", "pot_flowers", (x, y, 0.55), (0.3, 0.3, 0.22), bloom, subdivisions=2)
    elif kind == "fence":
        for i in range(6):
            B("fence_post", (0.1, 0.1, 1.0), (x + i * 0.45, y, 0), M("CF_Fence", "#efe6d2", var=0.05))
        B("fence_rail", (2.6, 0.06, 0.1), (x + 1.12, y, 0.75), M("CF_Fence", "#efe6d2"))
    elif kind == "cart":
        B("cart_bed", (1.8, 1.0, 0.25), (x, y, 0.55), wood, bevel=0.02)
        for sx in (-1, 1):
            w = P("torus", "cart_wheel", (x + 0.4, y + sx * 0.55, 0.42), (1, 1, 1), iron, rot=(math.pi / 2, 0, 0), major_radius=0.4, minor_radius=0.05)
        B("cart_handle", (1.4, 0.08, 0.08), (x - 1.4, y, 0.7), wood)
    elif kind == "table":
        B("table_top", (1.6, 0.9, 0.07), (x, y, 0.74), wood, bevel=0.015)
        for sx, sy in ((-0.7, -0.35), (0.7, -0.35), (-0.7, 0.35), (0.7, 0.35)):
            B("table_leg", (0.07, 0.07, 0.74), (x + sx, y + sy, 0), wood)
    elif kind == "chair":
        B("chair_seat", (0.45, 0.45, 0.06), (x, y, 0.45), wood, bevel=0.01)
        B("chair_back", (0.45, 0.05, 0.5), (x, y + 0.2, 0.5), wood, bevel=0.01)
        for sx, sy in ((-0.2, -0.2), (0.2, -0.2), (-0.2, 0.2), (0.2, 0.2)):
            B("chair_leg", (0.05, 0.05, 0.45), (x + sx, y + sy, 0), wood)
    elif kind == "bookshelf":
        B("shelf_body", (1.4, 0.35, 2.0), (x, y, 0), wood, bevel=0.01)
        r = rng or C.seeded(7)
        cols = ["#a8443a", "#33506e", "#e9b44c", "#4f8a6e", "#6b4a6e", "#e8d3a9"]
        for row in range(4):
            bx = x - 0.62
            while bx < x + 0.6:
                bw = r.uniform(0.05, 0.11)
                bh = r.uniform(0.28, 0.4)
                B("book", (bw, 0.25, bh), (bx + bw / 2, y - 0.08, 0.08 + row * 0.48), M("CF_Book" + str(len(out) % 6), cols[len(out) % 6], var=0.05), ink=False)
                bx += bw + 0.01
    elif kind == "rug":
        B("rug", (2.6, 1.8, 0.015), (x, y, 0.0), M("CF_Rug", "#a8443a", var=0.1, pattern="tile:3", color2="#e9b44c"), ink=False)
    elif kind == "frame":
        B("frame", (0.8, 0.05, 0.6), (x, y, z), M("CF_FrameGold", "#c99a3e", rough=0.4), rot=(0, 0, rot_z))
        B("frame_art", (0.66, 0.03, 0.46), (x, y - 0.02, z + 0.07), M("CF_FrameArt", "#6aa0b8", var=0.3, scale=6), rot=(0, 0, rot_z), ink=False)
    # ---- story props (hero objects for close-ups; small, readable shapes, ink outlines)
    elif kind == "coin":
        gold = M("CF_Gold", "#e8b33a", var=0.12, rough=0.3, grime=0.1)
        P("cyl", "coin", (x, y, z + 0.004 * scale), (0.04 * scale, 0.04 * scale, 0.004 * scale), gold, vertices=32)
        P("cyl", "coin_rim", (x, y, z + 0.0085 * scale), (0.033 * scale, 0.033 * scale, 0.0006 * scale), M("CF_GoldDk", "#b5822a"), vertices=32, ink=False)
    elif kind == "gold_pan":
        pan = M("CF_PanTin", "#8f8a86", var=0.1, rough=0.4)
        P("cyl", "pan", (x, y, z + 0.03 * scale), (0.22 * scale, 0.22 * scale, 0.03 * scale), pan, vertices=32)
        P("cyl", "pan_in", (x, y, z + 0.05 * scale), (0.19 * scale, 0.19 * scale, 0.012 * scale), M("CF_PanSilt", "#7a6a55", var=0.2, scale=12), vertices=32, ink=False)
        r = rng or C.seeded(5)
        for i in range(9):
            P("ico", "nugget", (x + r.uniform(-0.12, 0.12) * scale, y + r.uniform(-0.12, 0.12) * scale, z + 0.065 * scale),
              (r.uniform(0.012, 0.025) * scale,) * 3, M("CF_Gold", "#e8b33a", rough=0.3), subdivisions=1, ink=False)
    elif kind in ("paper", "letter", "newspaper", "ticket"):
        w_, h_ = {"ticket": (0.12, 0.06), "letter": (0.21, 0.29)}.get(kind, (0.30, 0.40))
        B(kind, (w_ * scale, h_ * scale, 0.003), (x, y, z), M("CF_Paper", "#f1e7cf", var=0.08, scale=6, grime=0.3), rot=(0, 0, rot_z))
        lines = M("CF_PrintInk", "#3a2e30")
        n = 3 if kind == "ticket" else 9
        for i in range(n):
            lw_ = w_ * (0.8 if i else 0.5) * scale
            B(f"{kind}_line", (lw_, 0.006 * scale, 0.001), (x, y + (h_ * 0.38 - i * h_ * 0.8 / n) * scale, z + 0.003), lines,
              rot=(0, 0, rot_z), ink=False)
        if kind == "newspaper":
            B("np_photo", (w_ * 0.4 * scale, h_ * 0.25 * scale, 0.001), (x + w_ * 0.2 * scale, y - h_ * 0.15 * scale, z + 0.0035),
              M("CF_NpPhoto", "#8d8478", var=0.2, scale=20), rot=(0, 0, rot_z), ink=False)
    elif kind in ("bread", "bread_stack"):
        crust = M("CF_Crust", "#c9853f", var=0.15, scale=8, grime=0.2)
        r = rng or C.seeded(3)
        spots = [(0, 0, 0)] if kind == "bread" else [(-0.16, 0, 0), (0.16, 0, 0), (0, 0.14, 0), (0, -0.02, 0.10)]
        for dx, dy, dz in spots:
            P("ico", "loaf", (x + dx * scale, y + dy * scale, z + (0.06 + dz) * scale), (0.14 * scale, 0.08 * scale, 0.06 * scale),
              crust, subdivisions=3)
            for k in (-1, 0, 1):
                B("score", (0.012 * scale, 0.07 * scale, 0.004 * scale), (x + (dx + k * 0.04) * scale, y + dy * scale, z + (0.112 + dz) * scale),
                  M("CF_CrustLt", "#f0c27a"), rot=(0, 0, 0.5), ink=False)
    elif kind == "lantern":
        P("cyl", "lantern_base", (x, y, z + 0.03 * scale), (0.09 * scale, 0.09 * scale, 0.03 * scale), iron, vertices=12)
        P("cyl", "lantern_glass", (x, y, z + 0.16 * scale), (0.07 * scale, 0.07 * scale, 0.1 * scale),
          C.mat_emit("CF_LanternGlow", "#ffc46b", 8.0), vertices=12, ink=False)
        P("cyl", "lantern_cap", (x, y, z + 0.28 * scale), (0.08 * scale, 0.08 * scale, 0.02 * scale), iron, vertices=12)
        C.point_light("lantern_light", (x, y, z + 0.18 * scale), "#ffb35c", 220 * scale, 0.05)
    elif kind == "pickaxe":
        B("pick_handle", (0.04 * scale, 0.04 * scale, 0.9 * scale), (x, y, z), wood, rot=(0, math.radians(15), rot_z))
        B("pick_head", (0.55 * scale, 0.05 * scale, 0.06 * scale), (x + 0.12 * scale, y, z + 0.84 * scale), iron, rot=(0, math.radians(15), rot_z))
    elif kind == "pocket_watch":
        P("cyl", "watch", (x, y, z + 0.008 * scale), (0.05 * scale, 0.05 * scale, 0.008 * scale), M("CF_Gold", "#e8b33a", rough=0.3), vertices=32)
        P("cyl", "watch_face", (x, y, z + 0.017 * scale), (0.042 * scale, 0.042 * scale, 0.001), M("CF_WatchFace", "#f6f0e0"), vertices=32, ink=False)
        for a_, L_ in ((0.3, 0.03), (1.9, 0.022)):
            B("watch_hand", (0.003 * scale, L_ * scale, 0.001), (x + math.sin(a_) * L_ * 0.5 * scale, y + math.cos(a_) * L_ * 0.5 * scale, z + 0.018 * scale),
              M("CF_PrintInk", "#3a2e30"), rot=(0, 0, -a_), ink=False)
    elif kind == "bag":
        P("ico", "bag", (x, y, z + 0.2 * scale), (0.2 * scale, 0.2 * scale, 0.22 * scale), M("CF_Burlap", "#b89a6a", var=0.15, pattern="plank:6", color2="#8a6f48"), subdivisions=2)
        P("cyl", "bag_tie", (x, y, z + 0.42 * scale), (0.05 * scale, 0.05 * scale, 0.04 * scale), M("CF_Rope", "#7a5a3a"), vertices=10)
    elif kind == "bottle":
        P("cyl", "bottle", (x, y, z + 0.11 * scale), (0.04 * scale, 0.04 * scale, 0.11 * scale), C.mat_glass("CF_BottleGlass", "#4f8a4a"), vertices=16)
        P("cyl", "bottle_neck", (x, y, z + 0.26 * scale), (0.015 * scale, 0.015 * scale, 0.04 * scale), C.mat_glass("CF_BottleGlass", "#4f8a4a"), vertices=12)
    elif kind == "sack_pile":
        r = rng or C.seeded(9)
        for i in range(4):
            P("ico", "sack", (x + r.uniform(-0.4, 0.4), y + r.uniform(-0.3, 0.3), z + 0.25), (0.35, 0.28, 0.25),
              M("CF_Burlap", "#b89a6a", var=0.15), subdivisions=2)
    elif kind == "shelf_goods":
        B("goods_shelf", (1.6, 0.4, 2.0), (x, y, 0), wood, bevel=0.01)
        r = rng or C.seeded(11)
        cols = ["#d8463a", "#e9b44c", "#4f8a6e", "#3d71c4", "#e07a8a", "#f1e7cf"]
        for row in range(4):
            bx = x - 0.7
            while bx < x + 0.68:
                bw = r.uniform(0.08, 0.16)
                if r.random() < 0.5:
                    P("cyl", "jar", (bx + bw / 2, y - 0.08, 0.10 + row * 0.48 + 0.1), (bw / 2.2, bw / 2.2, 0.1), M("CF_Goods" + str(len(out) % 6), cols[len(out) % 6], var=0.08), vertices=12, ink=False)
                else:
                    B("box_good", (bw, 0.22, r.uniform(0.15, 0.3)), (bx + bw / 2, y - 0.08, 0.10 + row * 0.48), M("CF_Goods" + str(len(out) % 6), cols[len(out) % 6], var=0.08), ink=False)
                bx += bw + 0.02
    elif kind == "counter":
        B("counter", (2.4, 0.7, 0.85), (x, y, 0), wood, bevel=0.02, rot=(0, 0, rot_z))
        B("counter_top", (2.5, 0.8, 0.06), (x, y, 0.85), M("CF_CounterTop", "#6e4a33", var=0.1, pattern="plank:2", color2="#3d2a1e"), bevel=0.01, rot=(0, 0, rot_z))
    elif kind == "timber_frame":                       # mine support: two posts + header
        tw = M("CF_MineTimber", "#7a5636", var=0.18, pattern="plank:3", color2="#3a2618", grime=0.4)
        for sx in (-1, 1):
            B("post", (0.22, 0.22, 2.6), (x + sx * 1.35, y, 0), tw, rot=(0, math.radians(sx * -3), 0))
        B("header", (3.1, 0.26, 0.26), (x, y, 2.55), tw)
    elif kind == "car":                                # town car: lofted, subdivided body, cut wheel arches, clear-coat paint; x = forward
        r = rng or C.seeded(int(abs(x * 13 + y * 7)) + 1)
        root = C.link(bpy.data.objects.new("car", None), "PROPS")
        root.location, root.rotation_euler = (x, y, z), (0, 0, rot_z)
        for o in car_parts(r):
            o.parent = root
            out.append(o)
        out.append(root)
    elif kind == "propcar":                            # wind-powered downwind cart: 3 wheels, big rotor on a pylon; x = forward
        s = scale
        root = C.link(bpy.data.objects.new("propcar", None), "PROPS")
        root.location, root.rotation_euler = (x, y, z), (0, 0, rot_z)
        red, white = M("CF_CarRed", "#d8463a", var=0.05, rough=0.35), M("CF_CarWhite", "#f1ece0", var=0.04, rough=0.4)
        black = M("CF_CarBlack", "#34303d", var=0.05, rough=0.45)       # pylon + rotor dark: reads against bright sky
        tyre = M("CF_Tyre", "#2c2a33", var=0.05, rough=0.8)
        B("car_body", (3.4 * s, 0.6 * s, 0.45 * s), (0.2 * s, 0, 0.42 * s), red, bevel=0.06)
        P("ico", "car_nose", (1.9 * s, 0, 0.64 * s), (0.45 * s, 0.3 * s, 0.22 * s), red, subdivisions=2)
        P("ico", "car_canopy", (0.9 * s, 0, 0.9 * s), (0.55 * s, 0.26 * s, 0.2 * s), C.mat_glass("CF_Canopy", "#9cc7e0"), subdivisions=2)
        B("car_axle", (0.12 * s, 2.0 * s, 0.1 * s), (-1.0 * s, 0, 0.32 * s), iron)
        for wx, wy in ((-1.0, -1.0), (-1.0, 1.0), (1.6, 0.0)):
            P("torus", "car_wheel", (wx * s, wy * s, 0.32 * s), (1, 1, 1), tyre, rot=(math.pi / 2, 0, 0),
              major_radius=0.25 * s, minor_radius=0.08 * s)
            P("cyl", "car_wheel_hub", (wx * s, wy * s, 0.32 * s), (0.2 * s, 0.2 * s, 0.05 * s), white, rot=(math.pi / 2, 0, 0), vertices=16)
        B("car_pylon", (0.34 * s, 0.18 * s, 2.95 * s), (-0.6 * s, 0, 0.8 * s), black, bevel=0.03)
        hub = C.link(bpy.data.objects.new("rotor", None), "PROPS")
        hub.parent, hub.location = root, (-0.85 * s, 0, 3.7 * s)
        hub.driver_add("rotation_euler", 0).driver.expression = "frame*0.35"     # ~1.7 rev/s: reads as spinning, no strobe
        spin = [P("cyl", "rotor_hub", (0, 0, 0), (0.2 * s, 0.2 * s, 0.25 * s), red, rot=(0, math.pi / 2, 0), vertices=16)]
        for k in (0.0, math.pi):
            spin.append(B("rotor_blade", (0.06 * s, 0.6 * s, 2.6 * s), (0, 0, 0.12 * s), black, rot=(k, 0, 0.3), bevel=0.02))
        for o in out:
            o.parent = hub if o in spin else root
        out += [root, hub]
    tops = [o for o in out if o.parent is None]
    if len(tops) > 1:                                  # loose world-space parts: one root at loc, so a shot can remove the prop whole
        root = C.link(bpy.data.objects.new(kind, None), "PROPS")
        root.location = (x, y, z)
        inv = Matrix.Translation((x, y, z)).inverted()
        for o in tops:
            o.parent, o.matrix_parent_inverse = root, inv
        out.append(root)
    for o in out:
        o["cf_kind"] = "prop"
        if o.users_collection and o.users_collection[0].name == "WORLD":
            o.users_collection[0].objects.unlink(o)
            C.link(o, "PROPS")
    return out


# ------------------------------------------------------------------------------------------------ kits
def town_street(seed=1, light="day", length=60.0, palette="storybook", props=True, far_only=False):
    rng = C.seeded(seed)
    night = light == "night"
    pal = PALETTES[palette]
    ground = M("CF_Grass", "#7fae5a", var=0.15, scale=0.6, grime=0.0)
    g = C.box("ground", (400, 400, 0.1), (0, 0, -0.14), ground, ink=False)     # top below the road: no z-fight in EEVEE
    road = M("CF_Cobble", "#b07a55", var=0.18, pattern="cobble:1.4", color2="#4a2f2a", grime=0.0, tex="cobblestone_floor_04", tint=0.45)   # warm, saturated like the refs
    C.box("road", (length + 40, 6.0, 0.02), (0, 0, -0.02), road, ink=False)
    pave = M("CF_Pave", "#d39a6e", var=0.14, pattern="tile:1", color2="#7a4a3a", grime=0.0)
    curb = M("CF_Curb", "#b8ad9a", var=0.06)
    for side in (1, -1):
        C.box(f"pave{side}", (length + 40, 3.0, 0.14), (0, side * 4.5, 0), pave, ink=False)
        C.box(f"curb{side}", (length + 40, 0.25, 0.16), (0, side * 3.05, 0), curb, bevel=0.03)
    rows = [(1, 6.0)] if far_only else [(1, 6.0), (-1, -6.0)]
    for facing, yf in rows:
        x = -length / 2
        i = 0
        while x < length / 2:
            w = rng.uniform(4.5, 7.0)
            h = rng.choice([6.6, 7.8, 9.0, 10.2])
            house(f"h{facing}_{i}", x + w / 2, yf, facing, w - 0.05, rng.uniform(6, 8), h, rng.choice(pal), rng, night)
            x += w
            i += 1
    for k in range(5):                                      # distant hills + a far roofline so the sky is never empty
        C.prim("sphere", "hill", (rng.uniform(-90, 90), rng.uniform(120, 200), -25), (rng.uniform(60, 110), 40, rng.uniform(32, 48)),
               M(f"CF_Hill{k%2}", ["#6f9a64", "#5e8a6a"][k % 2], var=0.12, scale=0.08, grime=0.0), ink=False, segments=24, ring_count=12)
    marks = {"pavement_far": (0.0, 3.6, 0.14), "pavement_near": (0.0, -3.6, 0.14), "road_center": (0.0, 0.0, 0.0),
             "door_far": (0.0, 5.6, 0.14), "street_far_end": (length / 2, 0, 0), "street_near_end": (-length / 2, 0, 0)}
    if props:
        for x in range(-int(length / 2) + 4, int(length / 2), 12):
            prop("lamp", (x, 3.35, 0.14), night=night)
            prop("tree", (x + 6, 3.6, 0.14), rng=rng, scale=rng.uniform(0.9, 1.15))
        for _ in range(10):
            kind = rng.choice(["barrel", "crate", "flowerpot", "flowerpot", "bench"])
            prop(kind, (rng.uniform(-length / 2 + 3, length / 2 - 3), rng.uniform(4.4, 5.4), 0.14), rot_z=rng.uniform(-0.3, 0.3), rng=rng)
    return {"marks": marks, "ground_z": 0.14, "kit": "town_street"}


def interior(seed=1, light="interior", w=7.0, d=6.0, h=3.2, wall="#e3c9a0", wall2="#cfae80", furnish=True, **_):
    """Room open to the front (camera side). wall/wall2: wallpaper stripe colours, picked per story location."""
    rng = C.seeded(seed)
    floor = M("CF_Floor", "#a8744a", var=0.1, pattern="plank:1.2", color2="#3d2a1e", grime=0.0)
    wallp = M("CF_Wallpaper", wall, var=0.06, pattern="stripe:1", color2=wall2, grime=0.5)
    trim = M("CF_Trim_int", "#f3ead6", var=0.04)
    C.box("floor", (w, d * 3, 0.1), (0, -d, -0.1), floor, ink=False)        # runs out past the open front: wide shots never see the void
    C.box("wall_back", (w, 0.2, h), (0, d / 2, 0), wallp)
    C.box("wall_left", (0.2, d, h), (-w / 2, 0, 0), wallp)
    C.box("wall_right", (0.2, d, h), (w / 2, 0, 0), wallp)
    C.box("ceiling", (w, d, 0.1), (0, 0, h), trim, ink=False)
    C.box("skirting", (w, 0.24, 0.14), (0, d / 2 - 0.12, 0), trim)
    win_glow = C.mat_emit("CF_WinDay", "#fff2d2", 3.0)
    C.box("window_back", (1.6, 0.1, 1.5), (1.6, d / 2 - 0.08, 1.0), win_glow, ink=False)
    C.box("window_frame", (1.8, 0.14, 1.7), (1.6, d / 2 - 0.12, 0.9), trim, bevel=0.02)
    area = bpy.data.lights.new("CF_WindowLight", "AREA")
    area.energy, area.size, area.color = 600, 1.6, C.hexrgb("#ffe3b8")[:3]
    ao = bpy.data.objects.new("CF_WindowLight", area)
    ao.location = (1.6, d / 2 - 0.4, 1.8)
    ao.rotation_euler = (math.radians(-70), 0, 0)
    C.link(ao, "LIGHTS")
    if furnish:
        prop("bookshelf", (-2.4, d / 2 - 0.3, 0), rng=rng)
        prop("table", (0.3, 0.4, 0), rng=rng)
        prop("chair", (-0.6, 0.9, 0), rng=rng)
        prop("rug", (0.3, 0.2, 0), rng=rng)
        prop("frame", (-0.6, d / 2 - 0.13, 1.6), rng=rng)
    # wainscot + rail on the three walls (refs: rooms have a dark lower band, lines painted in)
    wain = M("CF_Wainscot", "#6e4a33", var=0.12, pattern="plank:2", color2="#3d2a1e", grime=0.3)
    C.box("wain_back", (w, 0.06, 1.0), (0, d / 2 - 0.12, 0), wain)
    for sx in (-1, 1):
        C.box("wain_side", (0.06, d, 1.0), (sx * (w / 2 - 0.12), 0, 0), wain)
    C.box("rail_back", (w, 0.1, 0.06), (0, d / 2 - 0.14, 1.0), trim)
    beam = M("CF_Beam", "#5a3c28", var=0.15, pattern="plank:3", color2="#2e1e14", grime=0.3)
    for i in range(int(w / 1.3)):
        C.box("ceiling_beam", (0.16, d, 0.18), (-w / 2 + 0.65 + i * 1.3, 0, h - 0.18), beam, ink=False)
    C.point_light("CF_Bounce", (0, -1.5, 2.6), "#ffd9a8", 120, 1.5)
    marks = {"center": (0.0, 0.0, 0.0), "by_table": (1.4, -0.2, 0.0), "by_shelf": (-2.0, 1.4, 0.0), "window": (1.6, 2.2, 0.0)}
    return {"marks": marks, "ground_z": 0.0, "kit": "interior", "cam_x": (-w / 2 + 0.35, w / 2 - 0.35)}


# ------------------------------------------------------------------------------------------------ railroad canyon
def mat_rock_bands(name, colors=("#7a2a22", "#b5482c", "#d9733a", "#e8a25c", "#c4573a"), scale=0.035):
    """Stratified canyon rock: wavy horizontal bands (Wave texture on Z, distorted) x brush noise, violet crevices."""
    m, n, l = C.new_mat(name)
    if n is None:
        return m
    tc = n.new("ShaderNodeNewGeometry")                                # world position: bands stay horizontal on any object
    wave = n.new("ShaderNodeTexWave"); wave.wave_type = "BANDS"; wave.bands_direction = "Z"
    wave.inputs["Scale"].default_value = scale; wave.inputs["Distortion"].default_value = 4.0; wave.inputs["Detail Scale"].default_value = 1.5
    wave.inputs["Detail"].default_value = 3.0
    l.new(tc.outputs["Position"], wave.inputs["Vector"])
    ramp = n.new("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements                                     # setting .position re-sorts: add stops first
    els[0].position, els[-1].position = 0.0, 1.0
    for i in range(1, len(colors) - 1):
        els.new(i / (len(colors) - 1))
    for e, c in zip(sorted(els, key=lambda e: e.position), colors):
        e.color = C.hexrgb(c)
    ramp.color_ramp.interpolation = "CONSTANT"                      # hard painted strata, not a smooth gradient
    l.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    noise = n.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = 0.6
    l.new(tc.outputs["Position"], noise.inputs["Vector"])
    mr = n.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.8, 1.15
    l.new(noise.outputs["Fac"], mr.inputs["Value"])
    mul = n.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs["Factor"].default_value = 1
    cc = n.new("ShaderNodeCombineColor")
    for i in range(3):
        l.new(mr.outputs[0], cc.inputs[i])
    l.new(ramp.outputs["Color"], mul.inputs["A"]); l.new(cc.outputs[0], mul.inputs["B"])
    ao = n.new("ShaderNodeAmbientOcclusion"); ao.inputs["Distance"].default_value = 0.6
    crev = n.new("ShaderNodeMix"); crev.data_type = "RGBA"
    inv = n.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 0.6   # only deep crevices go violet
    l.new(ao.outputs["AO"], inv.inputs[1])
    l.new(inv.outputs[0], crev.inputs["Factor"]); l.new(mul.outputs["Result"], crev.inputs["A"])
    crev.inputs["B"].default_value = C.hexrgb("#3a1c3a")             # crevices go violet (reference shadow colour)
    b = n.new("ShaderNodeBsdfPrincipled"); b.inputs["Roughness"].default_value = 0.95
    b.inputs["Specular IOR Level"].default_value = 0.1
    l.new(crev.outputs["Result"], b.inputs["Base Color"])
    return C._finish(m, b.outputs[0], n, l)


def rock_wall(name, x, y, w, h, facing, mat, rng, depth=3.0):
    """Vertical displaced grid: a jagged cliff face (real silhouette + ledges), facing +-Y."""
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=90, y_subdivisions=45, size=1, location=(x, y, h / 2),
                                    rotation=(math.pi / 2, 0, 0))
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = (w, h, 1)
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    C.link(ob, "DETAIL")                                                # no Freestyle: it outlined every facet ("shattered")
    tex = bpy.data.textures.new(f"{name}_tx", "CLOUDS"); tex.noise_scale = 12.0; tex.noise_depth = 1
    d = ob.modifiers.new("rock", "DISPLACE"); d.texture = tex; d.strength = 1.2 * facing; d.texture_coords = "GLOBAL"
    tex2 = bpy.data.textures.new(f"{name}_tx2", "CLOUDS"); tex2.noise_scale = 1.4; tex2.noise_depth = 1
    d2 = ob.modifiers.new("ledges", "DISPLACE"); d2.texture = tex2; d2.strength = 0.15 * facing; d2.texture_coords = "GLOBAL"
    ob.data.materials.append(mat)
    for poly in ob.data.polygons:
        poly.use_smooth = True
    ob["cf_kind"] = "terrain"
    return ob


def scatter_stones(name, x0, x1, y0, y1, z, count, rng, size=(0.05, 0.11)):
    """Gravel: many small low-poly stones merged into ONE mesh (fast in both engines), 3 colour slots.
    Kept out of the INK collection so Freestyle does not outline every pebble."""
    import bmesh
    bm = bmesh.new()
    mats = [M("CF_Stone1", "#9a8476", var=0.15, scale=9), M("CF_Stone2", "#b0704c", var=0.15, scale=9),
            M("CF_Stone3", "#7a5a4e", var=0.15, scale=9)]                 # warm: blue-grey stones read as plastic
    for i in range(count):
        r = rng.uniform(*size)
        res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r)
        m = (Matrix.Translation((rng.uniform(x0, x1), rng.uniform(y0, y1), z + r * 0.25))
             @ Euler((rng.uniform(0, 3), rng.uniform(0, 3), rng.uniform(0, 3))).to_matrix().to_4x4()
             @ Matrix.Diagonal((1, rng.uniform(0.6, 1.1), rng.uniform(0.45, 0.8), 1)))
        bmesh.ops.transform(bm, matrix=m, verts=res["verts"])
        slot = rng.randrange(3)
        for f in {f for v in res["verts"] for f in v.link_faces}:
            f.material_index = slot
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    for mt in mats:
        me.materials.append(mt)
    C.link(ob, "DETAIL")
    ob["cf_kind"] = "terrain"
    return ob


def telegraph_pole(x, y, h=6.5):
    wood = M("CF_PoleWood", "#6b4a35", var=0.15, pattern="plank:4", color2="#2e1f18")
    C.prim("cyl", "tpole", (x, y, h / 2), (0.11, 0.11, h / 2), wood, vertices=10)
    C.box("tpole_arm", (0.12, 1.6, 0.12), (x, y, h - 0.6), wood)
    for sy in (-0.6, -0.2, 0.2, 0.6):
        C.prim("cyl", "tpole_ins", (x, y + sy, h - 0.42), (0.05, 0.05, 0.08), M("CF_Insulator", "#7fb3a8", rough=0.3), vertices=8, ink=False)


def railroad(seed=1, light="day", length=90.0, **_):
    """Railroad through a red stratified canyon (reference v003 look): ballast + gravel, sleepers, rails, canyon walls
    both sides, far mesas, telegraph line, trackside clutter. Track runs along X at y=0."""
    rng = C.seeded(seed)
    sand = M("CF_Desert", "#c8734a", var=0.2, scale=0.35, grime=0.0)
    C.box("ground", (500, 500, 0.1), (0, 0, -0.14), sand, ink=False)
    dirt = M("CF_Dirt", "#b5643f", var=0.25, scale=1.5, pattern="cobble:0.5", color2="#8a4630", grime=0.0)
    C.box("trackside", (length + 60, 16, 0.04), (0, 0, -0.04), dirt, ink=False)
    ballast = M("CF_Ballast", "#8a7a70", var=0.2, scale=14, grime=0.0)
    v = [(-length / 2 - 30, -1.9, 0), (length / 2 + 30, -1.9, 0), (length / 2 + 30, 1.9, 0), (-length / 2 - 30, 1.9, 0),
         (-length / 2 - 30, -1.35, 0.32), (length / 2 + 30, -1.35, 0.32), (length / 2 + 30, 1.35, 0.32), (-length / 2 - 30, 1.35, 0.32)]
    f = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)]
    bed = C.mesh_object("ballast", v, f); bed.data.materials.append(ballast)
    wood = M("CF_Sleeper", "#6e4a33", var=0.18, pattern="plank:3", color2="#2d1d16")
    steel = M("CF_Rail", "#a08070", var=0.12, rough=0.4, grime=0.0)   # rusty, as in the refs
    top = 0.32
    x = -length / 2
    while x < length / 2:
        C.box("sleeper", (0.24, 2.6, 0.11), (x + rng.uniform(-0.02, 0.02), 0, top), wood,
              rot=(0, 0, rng.uniform(-0.03, 0.03)), ink=False)
        x += 0.62
    for sy in (-0.72, 0.72):
        C.box("rail", (length + 60, 0.06, 0.10), (0, sy, top + 0.12), steel, bevel=0.01, ink=False)
        C.box("rail_foot", (length + 60, 0.16, 0.03), (0, sy, top + 0.11), steel, ink=False)
    # gravel only where the camera looks closely (around x in +-14); the bed material carries the rest
    scatter_stones("gravel_bed", -9, 9, -1.4, 1.4, top + 0.09, 9000, rng, (0.025, 0.05))   # fills up to the sleeper tops
    scatter_stones("gravel_side", -9, 9, -5, -1.8, 0.0, 1800, rng, (0.03, 0.09))
    scatter_stones("gravel_side2", -9, 9, 1.8, 5, 0.0, 1800, rng, (0.03, 0.09))
    rock = mat_rock_bands("CF_CanyonRock")
    for side in (1, -1):
        for k in range(4):
            rock_wall(f"canyon{side}_{k}", -length / 2 + k * length / 3, side * rng.uniform(11, 14), length / 2.6,
                      rng.uniform(26, 38), side, rock, rng)
    for k in range(6):                                              # far mesas close the view down the canyon
        mx = rng.choice([-1, 1]) * rng.uniform(90, 160)
        C.box("mesa", (rng.uniform(20, 45), rng.uniform(20, 45), rng.uniform(25, 50)), (mx, rng.uniform(-30, 30), 0), rock, ink=False)
    for x in range(-int(length / 2), int(length / 2), 14):
        telegraph_pole(x, -3.4)
    for x in range(-int(length / 2), int(length / 2) - 14, 14):      # sagging wires between poles
        for sy in (-0.6, 0.6):
            C.prim("cyl", "wire", (x + 7, -3.4 + sy, 6.0), (0.012, 0.012, 7.0), M("CF_Wire", "#2a2228"),
                   rot=(0, math.pi / 2, 0), vertices=6, ink=False)
    for _ in range(14):
        kind = rng.choice(["crate", "barrel", "crate", "barrel", "sign"])
        side = rng.choice([-1, 1])
        prop(kind, (rng.uniform(-length / 2 + 4, length / 2 - 4), side * rng.uniform(2.6, 5.5), 0.0), rot_z=rng.uniform(-0.6, 0.6), rng=rng)
    marks = {"track": (0.0, 0.0, top + 0.08), "trackside_near": (0.0, -2.4, 0.0), "trackside_far": (0.0, 2.4, 0.0),
             "rail_near": (0.0, -0.72, top + 0.08), "by_pole": (0.0, -3.0, 0.0)}
    return {"marks": marks, "ground_z": 0.0, "kit": "railroad"}


# ------------------------------------------------------------------------------------------------ more location kits
def scatter_tufts(name, x0, x1, y0, y1, count, rng, colors=("#6fa852", "#5f9a4a", "#86b85a"), h=(0.05, 0.14), z=0.05):
    """Grass/weed tufts as one merged mesh of thin cones (fast). No ink."""
    import bmesh
    bm = bmesh.new()
    mats = [M(f"CF_Tuft{i}", c, var=0.2, scale=6, grime=0.0) for i, c in enumerate(colors)]
    for i in range(count):
        res = bmesh.ops.create_cone(bm, cap_ends=False, segments=4, radius1=rng.uniform(0.012, 0.025), radius2=0.0, depth=rng.uniform(*h))
        m = (Matrix.Translation((rng.uniform(x0, x1), rng.uniform(y0, y1), z))
             @ Euler((rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), rng.uniform(0, 3))).to_matrix().to_4x4())
        bmesh.ops.transform(bm, matrix=m, verts=res["verts"])
        slot = rng.randrange(len(mats))
        for f in {f for v in res["verts"] for f in v.link_faces}:
            f.material_index = slot
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    for mt in mats:
        me.materials.append(mt)
    C.link(ob, "DETAIL")
    return ob


def mine_tunnel(seed=1, light="lantern", length=24.0, **_):
    """Lantern-lit timber mine tunnel (refs v001): rough rock walls, timber frames every 2.4 m, ore-cart rails,
    rock scatter, crates/barrels/sacks, hanging lanterns = warm practical lights. Tunnel runs along +Y."""
    rng = C.seeded(seed)
    rock = M("CF_MineRock", "#8a5a3a", var=0.3, scale=1.2, grime=0.6, pattern="cobble:0.6", color2="#4a2c1c")
    floor = M("CF_MineFloor", "#6e4a30", var=0.3, scale=2, grime=0.3)
    C.box("ground", (8, length + 10, 0.1), (0, length / 2 - 4, -0.1), floor, ink=False)
    for side in (-1, 1):
        wall = rock_wall(f"mine_wall{side}", 0, 0, length + 10, 4.0, 1, rock, rng)
        wall.rotation_euler = (math.pi / 2, 0, math.pi / 2 * side)
        wall.location = (side * 1.9, length / 2 - 4, 2.0)
        wall.modifiers["rock"].strength = 0.35 * -side
        wall.modifiers["ledges"].strength = 0.08 * -side
    C.box("mine_roof", (4.4, length + 10, 0.4), (0, length / 2 - 4, 2.75), rock, ink=False)
    steel = M("CF_Rail", "#a08070", var=0.12, rough=0.4, grime=0.0)
    tw = M("CF_MineTimber", "#7a5636", var=0.18, pattern="plank:3", color2="#3a2618", grime=0.4)
    for sx in (-0.4, 0.4):
        C.box("mine_rail", (0.05, length + 10, 0.07), (sx, length / 2 - 4, 0.06), steel, ink=False)
    yy = -4.0
    while yy < length + 6:
        C.box("mine_sleeper", (1.2, 0.16, 0.06), (0, yy, 0.0), tw, ink=False)
        yy += 0.6
    k = 0
    for yy in [i * 2.4 - 2.4 for i in range(int(length / 2.4) + 3)]:
        prop("timber_frame", (0, yy, 0), rng=rng)
        if k % 2 == 0:                                         # lantern hung on every other frame
            prop("lantern", (1.15 * (1 if k % 4 == 0 else -1), yy - 0.15, 1.7), rng=rng, scale=1.0)
        k += 1
    scatter_stones("mine_rocks", -1.8, 1.8, -4, length, 0.0, 2500, rng, (0.03, 0.12))
    for _ in range(10):
        side = rng.choice([-1, 1])
        prop(rng.choice(["crate", "barrel", "sack_pile", "crate", "pickaxe"]),
             (side * rng.uniform(1.1, 1.5), rng.uniform(-3, length), 0.0), rot_z=rng.uniform(-0.5, 0.5), rng=rng)
    marks = {"track": (0.0, 1.0, 0.0), "near_wall": (-1.0, 1.4, 0.0), "far_wall": (1.0, 1.0, 0.0), "deep": (0.0, 8.0, 0.0)}
    return {"marks": marks, "ground_z": 0.0, "kit": "mine_tunnel"}


def bunting(name, p0, p1, sag, rng, n=14, colors=("#e0463a", "#f2c14e", "#3d8fd1", "#5fb35a", "#f28ab2")):
    """Flag string between two points (refs: bunting/garlands over shops and streets)."""
    for i in range(n):
        u = (i + 0.5) / n
        x = p0[0] + (p1[0] - p0[0]) * u; y = p0[1] + (p1[1] - p0[1]) * u
        z = p0[2] + (p1[2] - p0[2]) * u - sag * 4 * u * (1 - u)
        C.prim("cone", name, (x, y, z - 0.09), (0.09, 0.012, 0.11), M("CF_Flag" + str(i % len(colors)), colors[i % len(colors)], var=0.05),
               vertices=3, rot=(math.pi, 0, math.atan2(p1[1] - p0[1], p1[0] - p0[0])), ink=False)


def pendant(x, y, h, color="#2f5d50"):
    """Hanging lamp: cord, coloured shade, glowing bulb, warm point light (refs: practical light pools + bloom)."""
    C.box("lamp_cord", (0.012, 0.012, 0.6), (x, y, h - 0.6), M("CF_Cord", "#2a2024"), ink=False)
    C.prim("cone", "lamp_shade", (x, y, h - 0.72), (0.26, 0.26, 0.16), M("CF_Shade" + color, color, var=0.08), vertices=16)
    C.prim("sphere", "lamp_bulb", (x, y, h - 0.86), (0.07, 0.07, 0.07), C.mat_emit("CF_Bulb", "#ffe2a8", 12.0), ink=False)
    C.point_light("pendant_light", (x, y, h - 0.95), "#ffc07a", 90, 0.1)


def shop(seed=1, light="interior", wall="#3f8f86", wall2="#4fa197", accent="#c8302e", **_):
    """Shop / bakery / office: counter, stocked shelves, hanging lamps, bunting, signs, frames, plants, crates and
    floor litter. wall/wall2/accent set the colours per story (default teal against warm wood, like the refs)."""
    out = interior(seed=seed, light=light, w=8.0, d=6.5, wall=wall, wall2=wall2, furnish=False)
    rng = C.seeded(seed + 7)
    for x in (-2.6, 0.6, 2.6):
        pendant(x, 0.4, 3.2, accent if x == 0.6 else "#2f5d50")
    bunting("bunting", (-3.9, 3.1, 2.9), (3.9, 3.1, 2.9), 0.25, rng)
    bunting("bunting", (-3.9, -0.5, 3.0), (3.9, 1.5, 3.0), 0.35, rng)
    for sx in (-1, 1):
        for yy in (-1.6, 0.6):
            prop("frame", (sx * 3.86, yy, 1.5 + rng.uniform(0, 0.3)), rot_z=math.pi / 2, rng=rng)
        prop("flowerpot", (sx * 3.4, 2.7, 0), rng=rng)
    C.box("hang_sign", (1.4, 0.05, 0.45), (0.8, 0.9, 2.35), M("CF_HangSign", accent, var=0.08), bevel=0.02)
    C.box("hang_sign_txt", (1.0, 0.06, 0.08), (0.8, 0.88, 2.48), M("CF_SignTxt", "#f3ead6"), ink=False)
    for sx in (-0.5, 0.5):
        C.box("sign_chain", (0.01, 0.01, 0.45), (0.8 + sx * 1.1, 0.9, 2.58), M("CF_Cord", "#2a2024"), ink=False)
    for x in (-2.8, -1.1, 3.2):
        prop("shelf_goods", (x, 3.0, 0), rng=rng)
    prop("counter", (0.8, 0.6, 0), rng=rng)
    for kind in ("bottle", "paper", "coin", "ticket"):
        prop(kind, (0.2 + rng.uniform(-0.8, 0.9), 0.6 + rng.uniform(-0.2, 0.2), 0.91), rot_z=rng.uniform(-1, 1), rng=rng, scale=1.3)
    sign = M("CF_ShopSign", "#2f5d50", var=0.08)
    C.box("shop_sign", (2.2, 0.06, 0.55), (-1.1, 3.1, 2.35), sign, bevel=0.02)
    for _ in range(40):                                    # floor litter (refs: tickets/paper everywhere)
        prop("ticket", (rng.uniform(-3.5, 3.5), rng.uniform(-2.5, 2.5), 0.002), rot_z=rng.uniform(0, 6.3), rng=rng)
    for _ in range(4):
        prop(rng.choice(["crate", "barrel", "sack_pile"]), (rng.choice([-3.3, 3.3]), rng.uniform(-2, 2), 0.0), rng=rng)
    # counter top z 0.91 at (0.8, 0.6). behind_counter hides the body below the waist: use camera height 0.9+ there
    out["marks"].update({"behind_counter": (0.8, 1.3, 0.0), "at_counter": (0.6, -0.3, 0.0), "door": (-1.8, -1.0, 0.0)})
    out["kit"] = "shop"
    return out


def road_field(seed=1, light="day", length=120.0, **_):
    """Country road through grass fields (refs v005): asphalt with centre dashes, dense tufts, trees, fence,
    telegraph line, far hills. Road runs along X at y=0."""
    rng = C.seeded(seed)
    grass = M("CF_Grass", "#6aa84f", var=0.25, scale=0.6, grime=0.0, tex="grass_path_2", tint=0.6, tex_size=3.0)
    C.box("ground", (600, 600, 0.1), (0, 0, -0.14), grass, ink=False)
    asphalt = M("CF_Asphalt", "#55545c", var=0.12, scale=3, grime=0.3)
    C.box("road", (length + 80, 7.0, 0.06), (0, 0, -0.05), asphalt, ink=False)
    paint = M("CF_RoadPaint", "#f0c23a", var=0.05)
    x = -length / 2
    while x < length / 2:
        C.box("dash", (2.0, 0.14, 0.012), (x, 0, 0.012), paint, ink=False)
        x += 4.5
    for sy in (-3.4, 3.4):
        C.box("edge_line", (length + 80, 0.12, 0.012), (0, sy, 0.012), M("CF_RoadWhite", "#eeeae0"), ink=False)
    scatter_tufts("tufts_near", -25, 25, -12, -3.8, 9000, rng)
    scatter_tufts("tufts_far", -25, 25, 3.8, 14, 3000, rng)
    for _ in range(7):
        side = rng.choice([-1, 1])
        prop("tree", (rng.uniform(-40, 40), side * rng.uniform(8, 22), 0), rng=rng, scale=rng.uniform(1.2, 1.8))
    prop("fence", (-6, -5.2, 0), rng=rng); prop("fence", (-3.3, -5.2, 0), rng=rng)
    for x in range(-int(length / 2), int(length / 2), 16):
        telegraph_pole(x, 5.0)
    hill = M("CF_Hill", "#7fae62", var=0.2, scale=0.05, grime=0.0)
    for _ in range(6):
        C.prim("ico", "hill", (rng.uniform(-150, 150), rng.uniform(80, 160), -8), (rng.uniform(25, 50), rng.uniform(15, 30), rng.uniform(12, 22)),
               hill, subdivisions=3, ink=False)
    marks = {"roadside": (0.0, -4.4, 0.0), "road": (0.0, -1.6, 0.0), "field": (2.0, -7.0, 0.0), "far_side": (0.0, 4.4, 0.0)}
    return {"marks": marks, "ground_z": 0.0, "kit": "road_field"}


def tabletop(seed=1, light="interior", hero="coin", surface="#8a5a3a", clutter=("paper", "coin", "bottle"), **_):
    """Prop close-up set (refs: 30-40 % of shots are hero-prop inserts): a textured surface, the hero prop at
    mark 'hero', soft clutter around it for the out-of-focus foreground/background."""
    rng = C.seeded(seed)
    top = M("CF_TableTop", surface, var=0.15, pattern="plank:2", color2="#3d2a1e", grime=0.4)
    C.box("table", (3.0, 2.0, 0.08), (0, 0, -0.08), top, ink=False)
    C.box("ground", (40, 40, 0.1), (0, 0, -1.0), M("CF_Floor", "#5a3c28", var=0.1), ink=False)
    C.box("backwall", (12, 0.2, 6), (0, 3.5, -1.0), M("CF_Wallpaper", "#c9a77a", var=0.08, pattern="tile:4", color2="#a98a60"), ink=False)
    prop(hero, (0, 0, 0.0), rng=rng, scale=1.0)
    for i, k in enumerate(clutter):
        a = rng.uniform(0, 6.28)
        prop(k, (math.cos(a) * rng.uniform(0.35, 0.8), math.sin(a) * rng.uniform(0.3, 0.7) + 0.2, 0.0), rot_z=rng.uniform(0, 6.3), rng=rng)
    return {"marks": {"hero": (0.0, 0.0, 0.0)}, "ground_z": 0.0, "kit": "tabletop"}


def ridge(name, cx, cy, length, along, height, depth, colors, rng, count=14):
    """Mountain range: overlapping peaks on a line (no ink, collection FAR so Freestyle skips it)."""
    ca, sa = math.cos(along), math.sin(along)
    for i in range(count):
        u = (i / (count - 1) - 0.5) * length + rng.uniform(-8, 8)
        h = height * rng.uniform(0.55, 1.0)
        C.prim("ico", name, (cx + ca * u, cy + sa * u, 0), (rng.uniform(1.2, 2.0) * h, depth, h),     # faceted rock, half buried
               M(f"CF_{name}{i % len(colors)}", colors[i % len(colors)], var=0.12, scale=0.04, grime=0.0),
               subdivisions=1, rot=(0, 0, along + rng.uniform(-0.3, 0.3)), ink=False, coll="FAR")


def canopy(x, y, color, rng, size=3.0):
    """Pop-up event tent: 4 legs, peaked roof, valance strip, table and cooler under it."""
    leg = M("CF_TentLeg", "#d8d6d0", var=0.03, rough=0.4)
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        C.box("tent_leg", (0.05, 0.05, 2.3), (x + sx * size / 2, y + sy * size / 2, 0), leg)
    top = M("CF_Tent" + color, color, var=0.06, scale=1.5, grime=0.1)
    C.prim("cone", "tent_roof", (x, y, 2.3 + 0.35), (size * 0.72, size * 0.72, 0.35), top, vertices=4, rot=(0, 0, math.pi / 4))
    C.box("tent_valance", (size + 0.04, size + 0.04, 0.22), (x, y, 2.1), top, ink=False)
    prop("table", (x, y + 0.4, 0), rng=rng)
    C.box("cooler", (0.6, 0.4, 0.4), (x - 0.9, y - 0.6, 0), M("CF_Cooler", rng.choice(["#3d8fd1", "#e0463a"]), var=0.05, rough=0.4), bevel=0.03)
    C.box("cooler_lid", (0.62, 0.42, 0.06), (x - 0.9, y - 0.6, 0.4), M("CF_CoolerLid", "#f1ece0", var=0.03), bevel=0.02)
    prop("chair", (x + 0.9, y - 0.3, 0), rng=rng)


def windsock(x, y, h=4.0, phase=0.0):
    """Pole + striped sock pointing downwind (+X), with a gentle flutter driver."""
    C.box("sock_pole", (0.08, 0.08, h), (x, y, 0), M("CF_Pole", "#e9e6df", var=0.03))
    piv = C.link(bpy.data.objects.new("sock_pivot", None), "PROPS")
    piv.location = (x, y, h - 0.2)
    piv.driver_add("rotation_euler", 2).driver.expression = f"0.12*sin(frame*0.21+{phase:.2f})"
    for i, col in enumerate(("#e9572e", "#f4efe6", "#e9572e", "#f4efe6")):
        r0, L = 0.28 - i * 0.05, 0.42
        c = C.prim("cone", "sock", (0.25 + i * L + L / 2, 0, -0.06 * i), (r0, r0, L / 2), M("CF_Sock" + col, col, var=0.05),
                   vertices=14, rot=(0, math.pi / 2, 0), radius1=1.0, radius2=(r0 - 0.05) / r0, depth=2.0)
        c.parent = piv


def pickup(x, y, color, rot=0.0):
    """Support truck: cab, bed, wheels (simple boxes; reads at WS/EWS)."""
    root = C.link(bpy.data.objects.new("pickup", None), "PROPS")
    root.location, root.rotation_euler = (x, y, 0), (0, 0, rot)
    paint = M("CF_Truck" + color, color, var=0.05, rough=0.35)
    tyre, glass = M("CF_Tyre", "#2c2a33", var=0.05, rough=0.8), C.mat_glass("CF_TruckGlass", "#7fa7c4")
    parts = [C.box("truck_body", (5.2, 1.9, 0.75), (0, 0, 0.45), paint, bevel=0.06),
             C.box("truck_cab", (2.0, 1.8, 0.85), (0.6, 0, 1.2), paint, bevel=0.08),
             C.box("truck_window", (1.6, 1.84, 0.5), (0.6, 0, 1.38), glass, ink=False),
             C.box("truck_bed_inner", (2.2, 1.6, 0.1), (-1.4, 0, 1.12), M("CF_TruckBed", "#3a3640", var=0.08), ink=False),
             C.box("truck_bumper", (0.15, 2.0, 0.25), (2.65, 0, 0.45), M("CF_Chrome", "#c9ccd4", rough=0.25))]
    for wx in (-1.6, 1.7):
        for wy in (-0.95, 0.95):
            parts.append(C.prim("cyl", "truck_wheel", (wx, wy, 0.42), (0.42, 0.42, 0.14), tyre, rot=(math.pi / 2, 0, 0), vertices=20))
    for o in parts:
        o.parent = root


def dry_lake(seed=1, light="day", **_):
    """Dry lake bed (playa) on a land-sailing record day: cracked clay with tyre tracks, a cone-lined
    course along +X (downwind), windsocks, a pit camp of canopies, trucks and flags, scrub at the shore, layered
    mountain ranges and clouds. Wind runs along +X."""
    rng = C.seeded(seed)
    clay = M("CF_Playa", "#e2cfa6", var=0.22, scale=0.25, grime=0.15, pattern="tile:1.3", color2="#a88a62", tex="mud_cracked_dry_03", tint=0.5, tex_size=3.0)
    C.box("ground", (900, 900, 0.1), (0, 0, -0.1), clay, ink=False)
    track = M("CF_TyreTrack", "#c7b088", var=0.1, scale=4, grime=0.0)
    for ty in (-0.95, 0.95, -5.6, -6.6):    # old runs: pairs of darker ruts down the course
        C.box("tyre_track", (220, 0.24, 0.006), (0, ty, 0.0), track, ink=False)
    scatter_stones("stones", -40, 40, -18, 20, 0.0, 900, rng)
    cone_m, band = M("CF_Cone", "#f26a2e", var=0.05, rough=0.5), M("CF_ConeBand", "#f7f3ea", var=0.02)
    for cx in range(-60, 80, 7):                        # course markers both sides of the run
        for cy in (-4.2, 4.2):
            C.box("cone_base", (0.36, 0.36, 0.04), (cx, cy, 0), cone_m, ink=False)
            C.prim("cone", "cone", (cx, cy, 0.3), (0.16, 0.16, 0.28), cone_m, vertices=12)
            C.prim("cyl", "cone_band", (cx, cy, 0.36), (0.105, 0.105, 0.04), band, vertices=12, ink=False)
    for i, wx in enumerate((-14, 12, 38)):
        windsock(wx, 6.0, phase=i * 1.7)
    for i, (cx, col) in enumerate(((-12, "#3d8fd1"), (-7.5, "#f2c14e"), (-3, "#e0463a"), (6, "#5fb35a"))):
        canopy(cx, 11.5 + rng.uniform(-0.5, 0.8), col, rng)
    bunting("camp_flags", (-14, 9.8, 2.4), (8, 9.8, 2.4), 0.35, rng, n=36)
    pickup(-19, 12.5, "#e9e6df", rot=0.3)
    pickup(14, 13.5, "#3d71c4", rot=-0.2)
    C.box("trailer", (4.2, 2.1, 2.3), (21, 12, 0.35), M("CF_Trailer", "#f1ece0", var=0.05, rough=0.4), bevel=0.08)
    C.box("trailer_stripe", (4.22, 2.12, 0.25), (21, 12, 1.4), M("CF_TrailerStripe", "#d8463a"), ink=False)
    for k in range(6):
        prop(rng.choice(["barrel", "crate", "crate"]), (rng.uniform(-16, 18), rng.uniform(8.5, 10), 0), rot_z=rng.uniform(0, 1), rng=rng,
             scale=rng.uniform(0.8, 1.0))
    for fx in (-16, 9):                                  # tall feather flags
        C.box("flag_pole", (0.05, 0.05, 4.2), (fx, 9.2, 0), M("CF_Pole", "#e9e6df"))
        C.box("flag", (0.7, 0.03, 2.6), (fx + 0.37, 9.2, 1.5), M("CF_Feather", "#3d8fd1", var=0.05), ink=False)
    for x in range(-150, 160, 18):                      # the access road's telegraph line far behind the camp
        telegraph_pole(x, 70.0, h=7.5)
    dry = ("#a59a6a", "#8d8a5a", "#b8a878")
    scatter_tufts("shore_scrub", -120, 120, 45, 90, 6000, rng, colors=dry, h=(0.15, 0.45))
    scatter_tufts("shore_scrub_near", -120, 120, -90, -45, 6000, rng, colors=dry, h=(0.15, 0.45))
    for _ in range(80):
        side = rng.choice([-1, 1])
        C.prim("ico", "sagebrush", (rng.uniform(-140, 140), side * rng.uniform(42, 95), 0.3), (rng.uniform(0.5, 1.4),) * 2 + (rng.uniform(0.4, 0.8),),
               M("CF_Sage" + str(_ % 3), dry[_ % 3], var=0.25, scale=4, grime=0.2), subdivisions=1, ink=False, coll="FAR")
    ridge("foothill", 0, 150, 520, 0.0, 16, 30, ("#b48a6a", "#a27a62", "#c09a78"), rng, count=22)
    ridge("range_mid", 40, 260, 800, 0.05, 40, 45, ("#9a7f9a", "#8a7194", "#a88aa0"), rng, count=20)
    ridge("range_far", -60, 420, 1100, -0.03, 70, 60, ("#9fa6c8", "#a9b0cf", "#949cc0"), rng, count=16)
    ridge("range_back", 0, -260, 900, 0.0, 40, 45, ("#a4889c", "#9a8fae"), rng, count=18)
    ridge("range_left", -330, 0, 700, math.pi / 2, 50, 45, ("#9a7f9a", "#a4889c"), rng, count=16)
    ridge("range_right", 360, 0, 700, math.pi / 2, 45, 45, ("#a88aa0", "#9fa6c8"), rng, count=16)
    cloud = M("CF_Cloud", "#ffffff", var=0.05, scale=0.5, grime=0.0, emit=0.6)
    for _ in range(12):
        cx, cy, cz = rng.uniform(-300, 300), rng.uniform(150, 450), rng.uniform(70, 140)
        for _k in range(5):
            C.prim("ico", "cloud", (cx + rng.uniform(-14, 14), cy, cz + rng.uniform(-3, 3)), (rng.uniform(8, 16), 6, rng.uniform(3, 6)), cloud,
                   subdivisions=2, ink=False, coll="FAR")
    marks = {"start": (0.0, 0.0, 0.0), "car": (0.0, 0.0, 0.0), "beside": (1.0, -2.4, 0.0), "far": (25.0, 3.0, 0.0)}
    return {"marks": marks, "ground_z": 0.0, "kit": "dry_lake"}


def workshop(seed=1, light="interior", **_):
    """Engineer's workshop: interior shell (concrete floor, painted block walls) + workbench with vise and tools,
    pegboard, blueprints, red tool chest, stacked tyres, shelves of cans, a spare rotor blade, pendant lamps.
    Keeps interior marks: center, by_table (workbench), by_shelf, window."""
    out = interior(seed=seed, light=light, wall="#8fa3a8", wall2="#82979c", furnish=False)
    rng = C.seeded(seed + 1)
    C.box("concrete", (7.0, 18, 0.02), (0, -6, -0.019), M("CF_Concrete", "#a3a1a6", var=0.18, scale=0.6, grime=0.3), ink=False)
    for k in range(-3, 4):                              # slab saw-cuts
        C.box("slab_joint", (0.02, 18, 0.002), (k * 1.75, -6, 0.001), M("CF_Joint", "#77757c"), ink=False)
    wood = M("CF_Bench", "#b07a48", var=0.12, pattern="plank:2", color2="#5a3c26", grime=0.3)
    steel = M("CF_Steel", "#5c6474", var=0.06, rough=0.35)
    bx, by = 1.4, 2.35                                   # workbench along the back wall, behind mark by_table
    C.box("bench_top", (2.8, 0.8, 0.08), (bx, by, 0.9), wood, bevel=0.01)          # under the window
    C.box("bench_shelf", (2.6, 0.7, 0.05), (bx, by, 0.25), wood)
    for sx in (-1.3, 1.3):
        for sy in (-0.32, 0.32):
            C.box("bench_leg", (0.08, 0.08, 0.9), (bx + sx, by + sy, 0), steel)
    C.box("vise", (0.25, 0.2, 0.18), (bx + 1.1, by - 0.3, 0.98), steel, bevel=0.02)
    C.box("pegboard", (1.6, 0.04, 1.2), (-0.3, 2.88, 1.15), M("CF_Pegboard", "#c9a77a", var=0.06, pattern="tile:12", color2="#8a6f48"))
    tool = M("CF_ToolSteel", "#3a3f4a", var=0.05, rough=0.3)
    grip = M("CF_ToolGrip", "#d8463a", var=0.05)
    for i in range(9):                                   # wrenches, screwdrivers, hammers hung on the board
        tx = -1.0 + i * 0.17
        L = rng.uniform(0.25, 0.5)
        C.box("tool", (0.035, 0.03, L), (tx, 2.84, 1.35 + rng.uniform(0, 0.25)), tool, ink=False)
        C.box("tool_grip", (0.05, 0.035, 0.12), (tx, 2.835, 1.3 + rng.uniform(0, 0.2)), grip if i % 3 else M("CF_ToolGripY", "#f2c14e"), ink=False)
    for i, (x0, z0) in enumerate(((-2.3, 1.5),)):                     # blueprints on the back wall
        C.box("blueprint", (1.1, 0.02, 0.8), (x0, 2.88, z0), M("CF_Blueprint", "#2f5fa8", var=0.05, pattern="tile:5", color2="#cfe0f5"), ink=False)
    C.box("drawing", (0.6, 0.02, 0.8), (-3.4 + 0.02, 0.5, 1.2), M("CF_Drawing", "#f1ece0", var=0.05, pattern="tile:3", color2="#7a6f6a"),
          rot=(0, 0, math.pi / 2), ink=False)
    red = M("CF_ToolChest", "#c8302e", var=0.05, rough=0.35)
    C.box("tool_chest", (0.9, 0.55, 1.1), (-1.0, 2.5, 0), red, bevel=0.02)
    for k in range(5):
        C.box("drawer_line", (0.8, 0.57, 0.015), (-1.0, 2.5, 0.2 + k * 0.18), M("CF_Handle", "#d8d6d0", rough=0.3), ink=False)
    tyre = M("CF_Tyre", "#2c2a33", var=0.05, rough=0.8)
    for k in range(4):
        C.prim("torus", "tyre_stack", (-2.9, 2.1, 0.12 + k * 0.22), (1, 1, 1), tyre, major_radius=0.32, minor_radius=0.1)
    prop("shelf_goods", (-2.6, 0.2, 0), rng=rng)
    C.box("rotor_blade", (0.06, 0.55, 2.4), (3.15, 1.6, 0), M("CF_CarBlack", "#34303d", var=0.05, rough=0.45), rot=(0, -0.18, 0.3))
    for k in range(3):
        prop("crate", (2.7 - k * 0.1, -0.9 + k * 0.05, k * 0.6 if k < 2 else 0), rot_z=rng.uniform(0, 0.3), rng=rng, scale=0.9)
    prop("barrel", (2.9, 0.4, 0), rng=rng)
    for px in (-1.6, 1.4):
        pendant(px, 0.6, 3.2, color="#2f5d50")
    return out


def clouds(rng, count=10, dist=(160, 420), height=(70, 140)):
    """Soft cumulus puffs on the far sky (FAR collection: no ink, no Freestyle)."""
    cloud = M("CF_Cloud", "#ffffff", var=0.05, scale=0.5, grime=0.0, emit=0.6)
    for _ in range(count):
        a = rng.uniform(0, 6.28); r = rng.uniform(*dist)
        cx, cy, cz = math.cos(a) * r, math.sin(a) * r, rng.uniform(*height)
        for _k in range(6):
            C.prim("ico", "cloud", (cx + rng.uniform(-16, 16), cy + rng.uniform(-6, 6), cz + rng.uniform(-3, 4)),
                   (rng.uniform(8, 16), rng.uniform(5, 9), rng.uniform(3, 6)), cloud, subdivisions=2, ink=False, coll="FAR")


def scatter_litter(name, areas, count, rng, z=0.152):
    """Paper scraps, fallen leaves and bottle caps as one merged mesh of tiny quads (fast): floors are never clean."""
    import bmesh
    bm = bmesh.new()
    cols = ("#e9e3d4", "#cdbd98", "#b0703e", "#98a062", "#7a5232", "#a89a80")    # muted: paper, dry leaves, dust
    mats = [M(f"CF_Litter{i}", c, var=0.2, scale=8, grime=0.0) for i, c in enumerate(cols)]
    for i in range(count):
        x0, x1, y0, y1 = areas[i % len(areas)]
        sx, sy = rng.uniform(0.02, 0.07), rng.uniform(0.015, 0.05)
        res = bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=1.0)
        m = (Matrix.Translation((rng.uniform(x0, x1), rng.uniform(y0, y1), z)) @ Euler((rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2), rng.uniform(0, 6.3))).to_matrix().to_4x4()
             @ Matrix.Diagonal((sx, sy, 1, 1)))
        bmesh.ops.transform(bm, matrix=m, verts=res["verts"])
        slot = rng.randrange(len(mats))
        for f in {f for v in res["verts"] for f in v.link_faces}:
            f.material_index = slot
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    for mt in mats:
        me.materials.append(mt)
    C.link(ob, "DETAIL")
    return ob


def as_prop(kind, loc, build, *a, **k):
    """Run build(*a, **k) and group every new top-level object under one prop root, so keep_clear can remove it whole."""
    before = set(bpy.data.objects)
    build(*a, **k)
    root = C.link(bpy.data.objects.new(kind, None), "PROPS")
    root.location, root["cf_kind"] = loc, "prop"
    inv = Matrix.Translation(loc).inverted()
    for o in set(bpy.data.objects) - before - {root}:
        if o.parent is None:
            o.parent, o.matrix_parent_inverse = root, inv
    return root


def bin_(x, y):
    """Street litter bin: slatted green body, rim and domed lid."""
    green = M("CF_Bin", "#3f6b5c", var=0.08, pattern="stripe:4", color2="#2f5045", rough=0.45)
    C.prim("cyl", "bin", (x, y, 0.6), (0.25, 0.25, 0.45), green, vertices=16)
    C.prim("torus", "bin_rim", (x, y, 1.05), (1, 1, 1), M("CF_Iron", "#2f3140"), major_radius=0.25, minor_radius=0.025, major_segments=24, minor_segments=6)
    C.prim("sphere", "bin_lid", (x, y, 1.06), (0.26, 0.26, 0.1), green, segments=16, ring_count=8)
    C.prim("cyl", "bin_foot", (x, y, 0.17), (0.2, 0.2, 0.03), M("CF_Iron", "#2f3140"), vertices=16, ink=False)


def hydrant(x, y):
    red = M("CF_Hydrant", "#d8352e", var=0.06, rough=0.4)
    C.prim("cyl", "hydrant", (x, y, 0.5), (0.13, 0.13, 0.35), red, vertices=12)
    C.prim("sphere", "hydrant_cap", (x, y, 0.86), (0.13, 0.13, 0.1), red)
    for k in (-1, 1):
        C.prim("cyl", "hydrant_nozzle", (x + k * 0.15, y, 0.62), (0.05, 0.05, 0.05), red, rot=(0, math.pi / 2, 0), vertices=10)


def traffic_light(x, y, face_rot, lit="green"):
    """Pole with a 3-lamp head turned to face_rot (radians); the lit lamp glows."""
    pole = M("CF_SignalPole", "#2f4a3e", var=0.06, rough=0.4)
    C.prim("cyl", "signal_pole", (x, y, 1.9), (0.08, 0.08, 1.9), pole, vertices=12)
    root = C.link(bpy.data.objects.new("signal", None), "PROPS")
    root.location, root.rotation_euler = (x, y, 3.3), (0, 0, face_rot)
    head = C.box("signal_head", (0.36, 0.3, 1.0), (0, 0, 0), M("CF_SignalHead", "#22302a", var=0.05), bevel=0.04)
    parts = [head]
    for i, (c, on) in enumerate((("#e8322e", "red"), ("#f2b33a", "amber"), ("#4fd36a", "green"))):
        mat = C.mat_emit("CF_Sig" + on, c, 6.0) if on == lit else M("CF_SigOff" + on, "#3a3a40")
        parts.append(C.prim("cyl", "signal_lamp", (0, -0.16, 0.82 - i * 0.3), (0.11, 0.11, 0.03), mat, rot=(math.pi / 2, 0, 0), vertices=16, ink=False))
        parts.append(C.box("signal_visor", (0.26, 0.14, 0.04), (0, -0.2, 0.92 - i * 0.3), M("CF_SignalHead", "#22302a"), ink=False))
    for o in parts:
        o.parent = root


def street_sign(x, y, names, rot):
    pole = M("CF_SignalPole", "#2f4a3e")
    C.prim("cyl", "sign_pole", (x, y, 1.4), (0.04, 0.04, 1.4), pole, vertices=10)
    for i, nm in enumerate(names):
        C.box("street_name", (1.0, 0.04, 0.22), (x, y, 2.55 + i * 0.26), M("CF_StreetSign", "#2f7a4a", var=0.04), rot=(0, 0, rot + i * math.pi / 2), bevel=0.01)


def intersection(seed=1, light="day", reach=60.0, **_):
    """City crossroads: two 2-lane roads (X and Y) with zebra crossings, stop lines, manholes and dashes; raised
    sidewalks with curbs; 4 blocks of tall painted townhouses with shopfronts; traffic lights, lamps, trees,
    benches, bins, hydrants, street signs, planters, bunting. Ground (sidewalk) z = 0.15, road z = 0."""
    rng = C.seeded(seed)
    night = light == "night"
    R, SW = 4.2, 4.0                                     # road half-width, sidewalk width
    asphalt = M("CF_Asphalt", "#76747a", var=0.22, scale=0.15, grime=0.1, pattern="tile:0.35", color2="#5f5d63", tex="asphalt_02", tint=0.25)
    C.box("ground_far", (900, 900, 0.1), (0, 0, -0.2), M("CF_Grass", "#6aa84f", var=0.25, scale=0.6, grime=0.0, tex="grass_path_2", tint=0.6, tex_size=3.0), ink=False)
    C.box("road_x", (2 * reach + 40, 2 * R, 0.06), (0, 0, -0.06), asphalt, ink=False)
    C.box("road_y", (2 * R, 2 * reach + 40, 0.06), (0, 0, -0.062), asphalt, ink=False)   # 2 mm under road_x: no z-fight in the junction
    patch = M("CF_AsphaltPatch", "#5f5c64", var=0.1, scale=3, tex="asphalt_02", tint=0.8, tex_size=2.2)
    for _ in range(14):                                  # repair patches, oil, manholes
        ax = rng.choice([0, 1])
        px, py = (rng.uniform(-reach, reach), rng.uniform(-R + 0.6, R - 0.6)) if ax else (rng.uniform(-R + 0.6, R - 0.6), rng.uniform(-reach, reach))
        C.box("road_patch", (rng.uniform(0.8, 2.6), rng.uniform(0.6, 1.6), 0.004), (px, py, 0.0), patch, rot=(0, 0, rng.uniform(-0.2, 0.2)), ink=False)
    gutter = M("CF_Gutter", "#5d5a5f", var=0.18, scale=4, grime=0.2, tex="concrete_floor_02", tint=0.9)
    for sgn in (-1, 1):                                  # darker, dirtier gutter strip along every kerb
        C.box("gutter_x", (2 * reach + 40, 0.4, 0.003), (0, sgn * (R - 0.2), 0.0), gutter, ink=False)
        C.box("gutter_y", (0.4, 2 * reach + 40, 0.003), (sgn * (R - 0.2), 0, -0.001), gutter, ink=False)
    iron = M("CF_Iron", "#2f3140", var=0.06, rough=0.5)
    for mx, my in ((1.8, -1.6), (-9, 1.8), (12, -1.9), (-1.7, 10), (1.9, -14)):
        C.prim("cyl", "manhole", (mx, my, 0.004), (0.36, 0.36, 0.006), iron, vertices=20, ink=False)
    paint, white = M("CF_RoadPaint", "#f0c23a", var=0.05), M("CF_RoadWhite", "#eeeae0", var=0.06)
    for sgn in (-1, 1):
        d = R + SW + 1.5
        while d < reach:                                 # centre dashes, outside the junction box
            C.box("dash", (2.0, 0.14, 0.012), (sgn * d, 0, 0.012), paint, ink=False)
            C.box("dash", (0.14, 2.0, 0.012), (0, sgn * d, 0.012), paint, ink=False)
            d += 4.5
        for k in range(9):                               # zebra crossings on all four arms
            off = -R + 0.45 + k * 0.92
            C.box("zebra", (0.55, 2.6, 0.012), (off, sgn * (R + 1.5), 0.012), white, ink=False)
            C.box("zebra", (2.6, 0.55, 0.012), (sgn * (R + 1.5), off, 0.012), white, ink=False)
        C.box("stop_line", (0.3, R, 0.012), (sgn * (R + 3.1), -sgn * R / 2, 0.012), white, ink=False)
        C.box("stop_line", (R, 0.3, 0.012), (sgn * R / 2, sgn * (R + 3.1), 0.012), white, ink=False)
    walk = M("CF_Pavers", "#cdc3b3", var=0.14, scale=0.25, grime=0.3, pattern="slab:0.6", color2="#6f6458", tex="concrete_pavers_02", tint=0.55)
    curb = M("CF_Curb", "#d8d2c6", var=0.06, grime=0.3, tex="concrete_floor_02", tint=0.6, tex_size=1.2)
    L = reach + 20
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = sx * (R + L / 2), sy * (R + L / 2)
            C.box("sidewalk", (L, L, 0.15), (cx, cy, 0), walk, ink=False)
            C.box("curb_x", (L, 0.25, 0.16), (cx, sy * (R + 0.12), 0), curb, bevel=0.02)
            C.box("curb_y", (0.25, L, 0.16), (sx * (R + 0.12), cy, 0), curb, bevel=0.02)
    # buildings: every house is built at the origin facing -Y, then turned onto its block front
    pal = PALETTES["storybook"]
    B0 = R + SW                                          # building line
    def place(px, py, rot, w):
        before = set(bpy.data.objects)
        h = rng.choice([9.0, 10.2, 11.4, 12.6])
        house(f"ix{len(before)}", 0, 0, 1, w - 0.05, rng.uniform(6, 8), h, rng.choice(pal), rng, night)
        root = C.link(bpy.data.objects.new("block", None), "WORLD")
        for o in set(bpy.data.objects) - before - {root}:
            if o.parent is None:
                o.parent = root
        root.location, root.rotation_euler = (px, py, 0.15), (0, 0, rot)
    for sx in (-1, 1):
        for sy in (-1, 1):
            t = B0                                       # row facing the X road
            while t < reach:
                w = rng.uniform(4.5, 7.0); place(sx * (t + w / 2), sy * B0, 0 if sy > 0 else math.pi, w); t += w
            t = B0 + 8.5                                 # row facing the Y road (starts past the corner house's depth)
            while t < reach:
                w = rng.uniform(4.5, 7.0); place(sx * B0, sy * (t + w / 2), -math.pi / 2 if sx > 0 else math.pi / 2, w); t += w
    # street furniture on each corner
    S = R + 0.9                                          # kerbside line
    for sx in (-1, 1):
        for sy in (-1, 1):
            as_prop("signal", (sx * S, sy * S, 0.15), traffic_light, sx * S, sy * S, math.atan2(-sy, -sx) - math.pi / 2, lit=rng.choice(["green", "red"]))
            as_prop("street_sign", (sx * (S + 0.4), sy * (S + 1.4), 0.15), street_sign, sx * (S + 0.4), sy * (S + 1.4), ["Main St", "Oak Ave"], 0)
            as_prop("hydrant", (sx * S, sy * (S + 3.2), 0.15), hydrant, sx * S, sy * (S + 3.2))
            as_prop("bin", (sx * (S + 3.0), sy * S, 0.15), bin_, sx * (S + 3.0), sy * S)
            for k in range(3):
                d = S + 8 + k * 12
                prop("lamp", (sx * d, sy * S, 0.15), night=night)
                prop("lamp", (sx * S, sy * d, 0.15), night=night)
                prop("tree", (sx * (d + 5), sy * (S + 0.3), 0.15), rng=rng, scale=rng.uniform(0.8, 1.0))
                prop("tree", (sx * (S + 0.3), sy * (d + 5), 0.15), rng=rng, scale=rng.uniform(0.8, 1.0))
            prop("bench", (sx * (S + 6.5), sy * (B0 - 0.9), 0.15), rot_z=0 if sy < 0 else math.pi, rng=rng)
            # pavement dressing against the house fronts (shop bays stick out 0.6 m): cafe tables, stalls, bikes, signs
            kinds = ["cafe", "cafe", "planter", "planter", "bike", "bike", "aframe", "aframe", "newsbox", "fruit_stall",
                     "flowerpot", "flowerpot", "barrel", "crate"]
            for along_x in (True, False):
                t = B0 + (2.0 if along_x else 10.0)
                while t < reach - 4:
                    kd = rng.choice(kinds)
                    off = B0 - (1.55 if kd in ("cafe", "fruit_stall") else 0.95)
                    if along_x:
                        loc, rz = (sx * t, sy * off, 0.15), (math.pi if sy < 0 else 0.0)
                    else:
                        loc, rz = (sx * off, sy * t, 0.15), (math.pi / 2 if sx < 0 else -math.pi / 2)
                    if (along_x and abs(sx * t - sx * (S + 6.5)) > 1.6) or not along_x:     # keep the bench free
                        prop(kd, loc, rot_z=rz + rng.uniform(-0.08, 0.08), rng=rng)
                    t += rng.uniform(2.4, 4.2)
            for k in range(3):                           # bollards by the crossings
                prop("bollard", (sx * (R + 0.45 + 0.0), sy * (R + 3.0 + k * 1.3), 0.15), rng=rng)
                prop("bollard", (sx * (R + 3.0 + k * 1.3), sy * (R + 0.45), 0.15), rng=rng)
            for along_x in (True, False):               # parked cars along the kerb, nose with the traffic
                t = R + SW + 5.0
                while t < reach - 4:
                    if rng.random() < 0.6:
                        if along_x:
                            prop("car", (sx * t, sy * (R - 1.15), 0.0), rot_z=0.0 if sy < 0 else math.pi, rng=rng)
                        else:
                            prop("car", (sx * (R - 1.15), sy * t, 0.0), rot_z=math.pi / 2 if sx > 0 else -math.pi / 2, rng=rng)
                    t += rng.uniform(5.2, 7.5)
            # weeds in the joints along house fronts and kerbs
            for (ax0, ax1, ay0, ay1) in ((sx * B0, sx * reach, sy * (B0 - 0.12), sy * (B0 - 0.02)), (sx * (R + 0.3), sx * reach, sy * (R + 0.26), sy * (R + 0.36)),
                                         (sx * (B0 - 0.12), sx * (B0 - 0.02), sy * B0, sy * reach), (sx * (R + 0.26), sx * (R + 0.36), sy * (R + 0.3), sy * reach)):
                scatter_tufts("weeds", min(ax0, ax1), max(ax0, ax1), min(ay0, ay1), max(ay0, ay1), 700, rng, h=(0.04, 0.12), z=0.15)
    bunting("flags_x", (-14, -B0 + 0.3, 6.5), (-14, B0 - 0.3, 6.5), 0.8, rng, n=20)
    bunting("flags_y", (B0 - 0.3, 14, 6.5), (-B0 + 0.3, 14, 6.5), 0.8, rng, n=20)
    for k in range(5):
        C.prim("sphere", "hill", (rng.uniform(-200, 200), rng.choice([-1, 1]) * rng.uniform(150, 230), -25), (rng.uniform(60, 110), 40, rng.uniform(30, 45)),
               M(f"CF_Hill{k % 2}", ["#6f9a64", "#5e8a6a"][k % 2], var=0.12, scale=0.08, grime=0.0), ink=False, coll="FAR", segments=24, ring_count=12)
    clouds(rng, 12)
    side = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            side += [(sx * R + sx * 0.3, sx * reach, sy * (R + 0.3), sy * B0), (sx * (R + 0.3), sx * B0, sy * R, sy * reach)]
    scatter_litter("litter", [(min(a_, b_), max(a_, b_), min(c_, d_), max(c_, d_)) for a_, b_, c_, d_ in side], 2500, rng)
    scatter_litter("road_litter", [(-reach, reach, -R, R), (-R, R, -reach, reach)], 500, rng, z=0.003)
    marks = {"center": (0, 0, 0)}
    for sx, nx in ((-1, "w"), (1, "e")):
        for sy, ny in ((-1, "s"), (1, "n")):
            marks[f"corner_{ny}{nx}"] = (sx * (R + 2.0), sy * (R + 2.0), 0.15)
            marks[f"walk_{ny}{nx}_x"] = (sx * (R + 12.0), sy * (R + 2.0), 0.15)     # along the X road's sidewalk
            marks[f"walk_{ny}{nx}_y"] = (sx * (R + 2.0), sy * (R + 12.0), 0.15)     # along the Y road's sidewalk
    marks.update({"lane_east": (-reach, -R / 2, 0), "lane_west": (reach, R / 2, 0), "lane_north": (R / 2, -reach, 0), "lane_south": (-R / 2, reach, 0)})
    return {"marks": marks, "ground_z": 0.15, "kit": "intersection"}


KITS = {"town_street": town_street, "interior": interior, "railroad": railroad, "mine_tunnel": mine_tunnel, "shop": shop,
        "road_field": road_field, "tabletop": tabletop,
        "dry_lake": dry_lake, "workshop": workshop, "intersection": intersection}
