"""Street furniture, vegetation and story props (bpy). Each builder makes one grouped prop
(an empty with the parts parented) at a location and yaw, at real-world scale."""
import math
import random

import bpy
from mathutils import Vector

from .. import geometry as G
from . import materials as M


def _group(name, coll, loc, yaw, parts):
    root = bpy.data.objects.new(name, None)
    coll.objects.link(root)
    for p in parts:
        p.parent = root
    root.location = loc
    root.rotation_euler.z = math.radians(yaw)
    root["cs_prop"] = name
    return root


def street_lamp(coll, loc, yaw=0, lit=0.0):
    iron = M.metal("CS_LampIron", "#1f3a33", rough=0.42)
    glow = M.emissive("CS_LampGlow", "#ffd9a0", 1.0 + 30.0 * lit)
    parts = [
        G.cylinder("lamp_base", 0.17, 0.55, loc=(0, 0, 0.275), mat=iron, sides=8, bevel_w=0.015, collection=coll),
        G.cylinder("lamp_collar", 0.12, 0.08, loc=(0, 0, 0.6), mat=iron, sides=16, bevel_w=0.01, collection=coll),
        G.cylinder("lamp_pole", 0.065, 3.4, loc=(0, 0, 2.3), mat=iron, sides=16, r2=0.045, collection=coll),
        G.cylinder("lamp_ring", 0.07, 0.05, loc=(0, 0, 1.6), mat=iron, sides=16, bevel_w=0.008, collection=coll),
        G.cylinder("lamp_ring2", 0.06, 0.05, loc=(0, 0, 3.6), mat=iron, sides=16, bevel_w=0.008, collection=coll),
    ]
    v, f, _, _ = G.loft([{"p": (0, 0, 3.9), "r": (0.03, 0.03)}, {"p": (0, -0.35, 4.15), "r": (0.026, 0.026)},
                         {"p": (0, -0.72, 4.05), "r": (0.024, 0.024)}], sides=10, per_seg=6, front=(1, 0, 0))
    mb = G.MeshBuilder()
    mb.add(v, f)
    arm = mb.object("lamp_arm", [iron], coll)
    G.subsurf(arm, 1, 2)
    parts.append(arm)
    parts.append(G.box("lamp_cap", (0.32, 0.32, 0.07), loc=(0, -0.72, 3.98), mat=iron, bevel_w=0.015, collection=coll))
    parts.append(G.cylinder("lamp_finial", 0.03, 0.12, loc=(0, -0.72, 4.06), mat=iron, sides=12, r2=0.0,
                            collection=coll))
    parts.append(G.box("lamp_glass", (0.22, 0.22, 0.3), loc=(0, -0.72, 3.78), mat=glow, collection=coll))
    for dx in (-0.115, 0.115):
        for dy in (-0.115, 0.115):
            parts.append(G.box("lamp_post", (0.02, 0.02, 0.32), loc=(dx, -0.72 + dy, 3.78), mat=iron,
                               collection=coll))
    parts.append(G.box("lamp_bottom", (0.26, 0.26, 0.04), loc=(0, -0.72, 3.62), mat=iron, bevel_w=0.01,
                       collection=coll))
    root = _group("street_lamp", coll, loc, yaw, parts)
    if lit > 0:
        ld = bpy.data.lights.new("lamp_light", "POINT")
        ld.energy, ld.color, ld.shadow_soft_size = 180 * lit, (1, 0.78, 0.5), 0.12
        lo = bpy.data.objects.new("lamp_light", ld)
        coll.objects.link(lo)
        lo.location = (0, -0.72, 3.75)
        lo.parent = root
    return root


def bench(coll, loc, yaw=0):
    wood = M.wood("CS_BenchWood", "#8a5a36", rough=0.55)
    iron = M.metal("CS_BenchIron", "#23272a", rough=0.5)
    parts = []
    for i, y in enumerate((-0.18, -0.06, 0.06)):
        parts.append(G.box("bench_seat", (1.7, 0.1, 0.035), loc=(0, y, 0.45), mat=wood, bevel_w=0.008,
                           collection=coll))
    for z in (0.62, 0.76):
        parts.append(G.box("bench_back", (1.7, 0.03, 0.1), loc=(0, 0.16, z), mat=wood, bevel_w=0.008,
                           collection=coll, rot=(math.radians(-12), 0, 0)))
    for x in (-0.72, 0.72):
        parts.append(G.box("bench_leg", (0.05, 0.42, 0.05), loc=(x, -0.05, 0.41), mat=iron, bevel_w=0.01,
                           collection=coll))
        parts.append(G.box("bench_legf", (0.05, 0.05, 0.42), loc=(x, -0.22, 0.21), mat=iron, bevel_w=0.01,
                           collection=coll))
        parts.append(G.box("bench_legb", (0.05, 0.05, 0.85), loc=(x, 0.16, 0.42), mat=iron, bevel_w=0.01,
                           collection=coll, rot=(math.radians(-12), 0, 0)))
    return _group("bench", coll, loc, yaw, parts)


def bin_(coll, loc, yaw=0):
    green = M.metal("CS_BinGreen", "#1f3a33", rough=0.45)
    dark = M.paint("CS_BinLiner", "#1a1a1a", rough=0.7)
    parts = [G.cylinder("bin_body", 0.27, 0.88, loc=(0, 0, 0.47), mat=green, sides=24, collection=coll),
             G.cylinder("bin_band", 0.285, 0.05, loc=(0, 0, 0.25), mat=green, sides=24, bevel_w=0.01, collection=coll),
             G.cylinder("bin_band2", 0.285, 0.05, loc=(0, 0, 0.75), mat=green, sides=24, bevel_w=0.01, collection=coll),
             G.cylinder("bin_lid", 0.30, 0.06, loc=(0, 0, 0.93), mat=green, sides=24, bevel_w=0.015, collection=coll),
             G.box("bin_slot", (0.24, 0.02, 0.1), loc=(0, -0.29, 0.86), mat=dark, collection=coll),
             G.cylinder("bin_foot", 0.2, 0.06, loc=(0, 0, 0.03), mat=green, sides=24, collection=coll)]
    return _group("bin", coll, loc, yaw, parts)


def hydrant(coll, loc, yaw=0):
    body = M.paint("CS_Hydrant", "mustard", rough=0.4, coat=0.4)
    cap = M.paint("CS_HydrantCap", "#b8382c", rough=0.4, coat=0.4)
    parts = [G.cylinder("hyd_base", 0.15, 0.08, loc=(0, 0, 0.04), mat=body, sides=16, bevel_w=0.01, collection=coll),
             G.cylinder("hyd_body", 0.11, 0.5, loc=(0, 0, 0.33), mat=body, sides=20, collection=coll),
             G.cylinder("hyd_ring", 0.13, 0.05, loc=(0, 0, 0.6), mat=body, sides=20, bevel_w=0.01, collection=coll),
             G.sphere("hyd_dome", 0.115, loc=(0, 0, 0.64), scale=(1, 1, 0.75), mat=cap, collection=coll),
             G.cylinder("hyd_nut", 0.03, 0.06, loc=(0, 0, 0.74), mat=cap, sides=5, collection=coll)]
    for a in (0, 180):
        r = math.radians(a)
        parts.append(G.cylinder("hyd_nozzle", 0.045, 0.12, loc=(math.cos(r) * 0.13, math.sin(r) * 0.13, 0.42),
                                mat=cap, sides=12, rot=(0, math.radians(90), r), collection=coll))
    parts.append(G.cylinder("hyd_front", 0.06, 0.1, loc=(0, -0.14, 0.4), mat=cap, sides=12,
                            rot=(math.radians(90), 0, 0), collection=coll))
    return _group("hydrant", coll, loc, yaw, parts)


def text_obj(name, body, coll, size, mat, extrude=0.01, loc=(0, 0, 0), rot=(math.radians(90), 0, 0), align="CENTER"):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body, cu.size, cu.extrude = body, size, extrude
    cu.align_x, cu.align_y = align, "CENTER"
    ob = bpy.data.objects.new(name, cu)
    coll.objects.link(ob)
    ob.data.materials.append(mat)
    ob.location, ob.rotation_euler = loc, rot
    return ob


def street_sign(coll, loc, names=("MAPLE AVE", "HARBOR ST"), yaw=0):
    metal = M.metal("CS_SignPole", "#8d9294", rough=0.35)
    blade = M.paint("CS_SignBlade", "#1f5a3c", rough=0.4)
    white = M.paint("CS_SignText", "#f4f1ea", rough=0.4)
    parts = [G.cylinder("sign_pole", 0.035, 3.1, loc=(0, 0, 1.55), mat=metal, sides=12, collection=coll),
             G.cylinder("sign_cap", 0.045, 0.05, loc=(0, 0, 3.12), mat=metal, sides=12, collection=coll)]
    for i, (nm, a) in enumerate(zip(names, (0, 90))):
        z = 2.85 - i * 0.24
        r = math.radians(a)
        b = G.box("sign_blade", (0.9, 0.025, 0.2), loc=(math.cos(r) * 0.42, math.sin(r) * 0.42, z), mat=blade,
                  bevel_w=0.008, collection=coll, rot=(0, 0, r))
        parts.append(b)
        for sgn in (-1, 1):
            t = text_obj("sign_text", nm, coll, 0.115, white, 0.002,
                         loc=(math.cos(r) * 0.42 + math.sin(r) * 0.014 * sgn, math.sin(r) * 0.42 - math.cos(r) * 0.014 * sgn, z),
                         rot=(math.radians(90), 0, r + (0 if sgn < 0 else math.pi)))
            parts.append(t)
    return _group("street_sign", coll, loc, yaw, parts)


def tree(coll, loc, height=6.0, seed=3, yaw=0):
    rng = random.Random(seed)
    bark = M.wood("CS_Bark", "bark", rough=0.85)
    leaves = [M.foliage("CS_Foliage", "leaf"), M.foliage("CS_FoliageDark", "leaf_dark")]
    iron = M.metal("CS_TreeGrate", "#2a2c2d", rough=0.6)
    parts = []
    mb = G.MeshBuilder()
    trunk = [{"p": (0, 0, 0), "r": (0.16, 0.16)}, {"p": (0.03, 0, height * 0.35), "r": (0.11, 0.11)},
             {"p": (-0.04, 0.02, height * 0.55), "r": (0.09, 0.09)}]
    v, f, _, _ = G.loft(trunk, sides=12, per_seg=4, front=(1, 0, 0))
    mb.add(v, f)
    for k in range(4):
        a = k * 1.7 + rng.uniform(-0.3, 0.3)
        b0 = Vector((-0.02, 0.01, height * (0.42 + 0.04 * k)))
        b1 = b0 + Vector((math.cos(a) * 0.9, math.sin(a) * 0.9, 1.1))
        v, f, _, _ = G.loft([{"p": tuple(b0), "r": (0.06, 0.06)}, {"p": tuple(b1), "r": (0.025, 0.025)}],
                            sides=8, per_seg=3, front=(0, 0, 1))
        mb.add(v, f)
    t = mb.object("tree_trunk", [bark], coll)
    G.subsurf(t, 1, 2)
    parts.append(t)
    tex = bpy.data.textures.get("CS_CanopyClouds") or bpy.data.textures.new("CS_CanopyClouds", "CLOUDS")
    tex.noise_scale = 0.35
    centre = Vector((0, 0, height * 0.72))
    for k in range(11):
        d = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.6, 0.8)))
        d.normalize()
        r = rng.uniform(0.75, 1.15)
        p = centre + Vector((d.x * 1.25, d.y * 1.25, d.z * 0.9))
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=r, location=p)
        puff = bpy.context.object
        for c in puff.users_collection:
            c.objects.unlink(puff)
        coll.objects.link(puff)
        puff.name = "tree_puff"
        puff.scale = (1, 1, 0.8)
        puff.data.materials.append(leaves[k % 2])
        dm = puff.modifiers.new("Leafy", "DISPLACE")
        dm.texture, dm.strength, dm.texture_coords = tex, 0.35, "GLOBAL"
        G.subsurf(puff, 0, 1)
        for p_ in puff.data.polygons:
            p_.use_smooth = True
        parts.append(puff)
    parts.append(G.box("tree_grate", (1.2, 1.2, 0.02), loc=(0, 0, 0.005), mat=iron, collection=coll))
    root = _group("tree", coll, loc, yaw, parts)
    G.sway(root, 0.8, 4.5 + seed % 3, axis=0, phase=seed)
    G.sway(root, 0.6, 5.7, axis=1, phase=seed * 0.7)
    return root


def planter(coll, loc, yaw=0, w=1.0):
    wood = M.wood("CS_PlanterWood", "#6f4b34")
    soil = M.paint("CS_Soil", "#3b2c22", rough=0.95)
    leaf = M.foliage("CS_Shrub", "#5a8a44")
    parts = [G.box("planter_box", (w, 0.45, 0.5), loc=(0, 0, 0.25), mat=wood, bevel_w=0.015, collection=coll),
             G.box("planter_soil", (w - 0.06, 0.39, 0.02), loc=(0, 0, 0.49), mat=soil, collection=coll)]
    rng = random.Random(int(loc[0] * 10))
    for i in range(int(w / 0.22)):
        s = G.sphere("shrub", rng.uniform(0.15, 0.2), loc=(-w / 2 + 0.15 + i * 0.22, rng.uniform(-0.05, 0.05), 0.62),
                     scale=(1, 1, 0.85), mat=leaf, collection=coll, segs=16, rings=8)
        parts.append(s)
    return _group("planter", coll, loc, yaw, parts)


def tall_plant(coll, loc, yaw=0):
    """Potted palm, ~1.9 m: tall enough to frame the edge of an eye-level shot as foreground."""
    pot = M.paint("CS_PlantPot", "#8c4a30", rough=0.6)
    stem = M.wood("CS_PlantStem", "#5b4630")
    leaf = M.foliage("CS_Palm", "#4f7f3c")
    parts = [G.cylinder("plant_pot", 0.2, 0.42, loc=(0, 0, 0.21), mat=pot, sides=20, r2=0.15, collection=coll),
             G.cylinder("plant_stem", 0.025, 1.3, loc=(0, 0, 1.05), mat=stem, sides=8, collection=coll)]
    for i, (z, r) in enumerate(((1.2, 0.3), (1.55, 0.34), (1.85, 0.26))):
        parts.append(G.sphere("plant_leaf", r, loc=(0.06 * (-1) ** i, 0, z), scale=(1, 1, 0.6), mat=leaf,
                              collection=coll, segs=16, rings=8))
    root = _group("tall_plant", coll, loc, yaw, parts)
    G.sway(root, 0.5, 5.0, axis=0, phase=loc[0])
    return root


def cafe_set(coll, loc, yaw=0):
    metal = M.metal("CS_CafeMetal", "#2b2e30", rough=0.4)
    top = M.paint("CS_CafeTop", "#e9e3d6", rough=0.35, coat=0.3)
    parts = [G.cylinder("cafe_top", 0.32, 0.03, loc=(0, 0, 0.74), mat=top, sides=32, bevel_w=0.008, collection=coll),
             G.cylinder("cafe_stem", 0.025, 0.72, loc=(0, 0, 0.37), mat=metal, sides=12, collection=coll),
             G.cylinder("cafe_foot", 0.2, 0.02, loc=(0, 0, 0.01), mat=metal, sides=24, collection=coll)]
    for a in (-60, 120):
        r = math.radians(a)
        cx, cy = math.cos(r) * 0.55, math.sin(r) * 0.55
        parts.append(G.box("chair_seat", (0.42, 0.4, 0.03), loc=(cx, cy, 0.46), mat=metal, bevel_w=0.01,
                           collection=coll, rot=(0, 0, r)))
        back = Vector((math.cos(r) * 0.2, math.sin(r) * 0.2, 0))
        parts.append(G.box("chair_back", (0.03, 0.4, 0.4), loc=(cx + back.x, cy + back.y, 0.68), mat=metal,
                           bevel_w=0.01, collection=coll, rot=(0, math.radians(-8), r)))
        for dx in (-0.17, 0.17):
            for dy in (-0.16, 0.16):
                lx = cx + dx * math.cos(r) - dy * math.sin(r)
                ly = cy + dx * math.sin(r) + dy * math.cos(r)
                parts.append(G.cylinder("chair_leg", 0.012, 0.45, loc=(lx, ly, 0.225), mat=metal, sides=8,
                                        collection=coll))
    cup = G.cylinder("cafe_cup", 0.04, 0.08, loc=(0.1, 0.05, 0.8), mat=M.paint("CS_Cup", "white", rough=0.3),
                     sides=20, r2=0.05, collection=coll)
    parts.append(cup)
    return _group("cafe_set", coll, loc, yaw, parts)


def drain(coll, loc, yaw=0):
    iron = M.metal("CS_DrainIron", "#2c2d2e", rough=0.55)
    dark = M.paint("CS_DrainHole", "#050505", rough=1.0)
    parts = [G.box("drain_hole", (0.8, 0.4, 0.02), loc=(0, 0, -0.005), mat=dark, collection=coll)]
    for i in range(9):
        parts.append(G.box("drain_bar", (0.035, 0.38, 0.02), loc=(-0.36 + i * 0.09, 0, 0.004), mat=iron,
                           collection=coll))
    parts.append(G.box("drain_frame", (0.86, 0.46, 0.012), loc=(0, 0, -0.002), mat=iron, collection=coll))
    return _group("drain", coll, loc, yaw, parts)


def manhole(coll, loc):
    iron = M.metal("CS_Manhole", "#3a3b3c", rough=0.5)
    return _group("manhole", coll, loc, 0, [G.cylinder("manhole", 0.36, 0.012, loc=(0, 0, 0.004), mat=iron,
                                                       sides=40, bevel_w=0.004, collection=coll)])


# ------------------------------------------------------------------ story props
def story_prop(kind, coll, loc, yaw=0):
    if kind == "mystery_box":
        card = M.paint("CS_Cardboard", "#b88a58", rough=0.85, var=0.1)
        tape = M.paint("CS_Tape", "#d8c49a", rough=0.3, coat=0.5)
        parts = [G.box("box_body", (0.42, 0.32, 0.3), loc=(0, 0, 0.15), mat=card, bevel_w=0.008, collection=coll),
                 G.box("box_tape", (0.43, 0.06, 0.305), loc=(0, 0, 0.152), mat=tape, collection=coll),
                 G.box("box_label", (0.12, 0.002, 0.08), loc=(0.08, -0.161, 0.15),
                       mat=M.paint("CS_Label", "white", rough=0.5), collection=coll)]
        # no address, just a hand-stamped question mark: the box's whole story in one glyph
        q = text_obj("box_stamp", "?", coll, 0.2, M.paint("CS_StampInk", "#7a1f1f", rough=0.7),
                     extrude=0.0006, loc=(-0.09, -0.1608, 0.15))
        parts.append(q)
    elif kind == "smartphone":
        body = M.paint("CS_PhoneBody", "#1b1c1f", rough=0.25, coat=0.8)
        scr = M.emissive("CS_PhoneScreen", "#9fd0ff", 2.0)
        parts = [G.box("phone_body", (0.072, 0.008, 0.15), loc=(0, 0, 0), mat=body, bevel_w=0.004, collection=coll),
                 G.box("phone_screen", (0.064, 0.001, 0.138), loc=(0, -0.0045, 0), mat=scr, collection=coll)]
    elif kind == "coffee_cup":
        white = M.paint("CS_CupPaper", "#f2eee6", rough=0.5)
        sleeve = M.paint("CS_CupSleeve", "#9b6a43", rough=0.8)
        lid = M.paint("CS_CupLid", "#2a2a2c", rough=0.35)
        parts = [G.cylinder("cup_body", 0.033, 0.12, loc=(0, 0, 0.06), mat=white, sides=24, r2=0.042, collection=coll),
                 G.cylinder("cup_sleeve", 0.0385, 0.05, loc=(0, 0, 0.065), mat=sleeve, sides=24, r2=0.0415,
                            collection=coll),
                 G.cylinder("cup_lid", 0.045, 0.015, loc=(0, 0, 0.127), mat=lid, sides=24, bevel_w=0.003, collection=coll)]
    elif kind == "envelope":
        paper = M.paint("CS_Envelope", "#efe6d2", rough=0.6)
        parts = [G.box("envelope", (0.22, 0.004, 0.11), loc=(0, 0, 0), mat=paper, collection=coll)]
    elif kind == "coupon":
        # an invented reply-coupon design (not a reproduction): cream slip, blue border, lettering
        paper = M.paint("CS_CouponPaper", "#ece3c6", rough=0.7)
        blue = M.paint("CS_CouponInk", "#1b2f5a", rough=0.6)
        parts = [G.box("coupon_paper", (0.11, 0.075, 0.0015), mat=paper, collection=coll),
                 G.box("coupon_border", (0.1, 0.065, 0.0016), mat=blue, collection=coll),
                 G.box("coupon_inner", (0.094, 0.059, 0.0018), mat=paper, collection=coll)]
        for body, y, size in (("REPLY COUPON", 0.013, 0.011), ("INTERNATIONAL", -0.003, 0.0072),
                              ("POSTAGE", -0.016, 0.0095)):
            t = text_obj("coupon_text", body, coll, size, blue, 0.0002, loc=(0, y, 0.0012), rot=(0, 0, 0))
            t.data.offset = 0.00025  # a touch of weight so the small lettering reads after denoising
            parts.append(t)
    elif kind == "stamp":
        red = M.paint("CS_StampRed", "#a3302a", rough=0.6)
        white = M.paint("CS_StampEdge", "#f3eee2", rough=0.7)
        parts = [G.box("stamp_edge", (0.05, 0.058, 0.0015), mat=white, collection=coll),
                 G.box("stamp_face", (0.04, 0.048, 0.0017), mat=red, collection=coll),
                 text_obj("stamp_value", "5c", coll, 0.016, white, 0.0, loc=(0, -0.004, 0.0011), rot=(0, 0, 0))]
    elif kind == "cash_stack":
        note = M.paint("CS_Bills", "#7f9a6a", rough=0.75, var=0.08)
        band = M.paint("CS_BillBand", "#efe7d2", rough=0.7)
        parts = [G.box("cash_bills", (0.16, 0.07, 0.05), loc=(0, 0, 0.025), mat=note, bevel_w=0.003, collection=coll),
                 G.box("cash_band", (0.03, 0.072, 0.052), loc=(0, 0, 0.025), mat=band, collection=coll)]
    elif kind == "coins":
        silver = M.metal("CS_Coin", "#b8b3a8", rough=0.3)
        parts = [G.cylinder("coin", 0.019, 0.004, loc=(dx, dy, 0.002 + 0.004 * i), mat=silver, sides=20,
                            bevel_w=0.001, collection=coll)
                 for i, (dx, dy) in enumerate(((0, 0), (0.004, 0.002), (-0.003, 0.003), (0.035, 0.012)))]
    elif kind == "newspaper":
        paper = M.paint("CS_Newsprint", "#e6dfcc", rough=0.85, var=0.05)
        ink = M.paint("CS_NewsInk", "#1d1a1c", rough=0.7)
        grey = M.paint("CS_NewsColumns", "#9a9384", rough=0.85)
        parts = [G.box("news_sheet", (0.42, 0.58, 0.004), loc=(0, 0, 0.002), mat=paper, collection=coll)]
        for body, y, size in (("THE BOSTON POST", 0.24, 0.042), ("PONZI A FORGER", 0.15, 0.05),
                              ("SERVED TIME IN CANADA", 0.095, 0.026)):
            parts.append(text_obj("news_text", body, coll, size, ink, 0.0, loc=(0, y, 0.0042), rot=(0, 0, 0)))
        parts.append(G.box("news_rule", (0.38, 0.004, 0.0005), loc=(0, 0.21, 0.0042), mat=ink, collection=coll))
        for cx in (-0.135, 0.0, 0.135):  # body-copy columns as grey blocks (no fake readable copy)
            for k in range(9):
                parts.append(G.box("news_col", (0.11, 0.008, 0.0004), loc=(cx, 0.05 - k * 0.026, 0.0042), mat=grey,
                                   collection=coll))
    elif kind == "notebook":
        cover = M.paint("CS_NotebookCover", "#2d2a2e", rough=0.6)
        page = M.paint("CS_NotebookPage", "#f1ead8", rough=0.8)
        parts = [G.box("nb_cover", (0.09, 0.14, 0.008), loc=(0, 0, 0.004), mat=cover, collection=coll),
                 G.box("nb_page", (0.084, 0.134, 0.002), loc=(0, 0, 0.009), mat=page, collection=coll)]
    elif kind == "window_shade":
        # airliner window shade on a +X wall: origin at the pull tab; the panel rides up inside the
        # wall recess, so pulling the tab down (a 'slide' in the manifest) closes the window
        shade = M.paint("CS_WindowShade", "#e9e2d2", rough=0.6, var=0.02)
        tab = M.paint("CS_ShadeTab", "#8d8a84", rough=0.4)
        parts = [G.box("shade_panel", (0.008, 0.26, 0.40), loc=(0.035, 0, 0.20), mat=shade, collection=coll),
                 G.box("shade_lip", (0.03, 0.26, 0.012), loc=(0.02, 0, 0.0), mat=shade, collection=coll),
                 G.box("shade_tab", (0.035, 0.07, 0.02), loc=(0.0, 0, -0.004), mat=tab, bevel_w=0.004,
                       collection=coll)]
    else:
        raise KeyError(f"unknown prop {kind}")
    root = _group(kind, coll, loc, yaw, parts)
    # where cameras aim: flat paper props are framed on themselves, standing props a little above
    root["aim_z"] = 0.0 if kind in ("coupon", "stamp", "newspaper", "notebook", "coins", "window_shade") else 0.12
    return root
