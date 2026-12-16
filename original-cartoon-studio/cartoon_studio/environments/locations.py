"""Locations (bpy). Each builder makes a complete, dressed set and returns its marks.

street_corner
-------------
A corner of a mid-size town: Maple Ave runs along X (road y < 0), Harbor St runs along +Y
(road x 0..7.5). The hero sidewalk is the north side of Maple Ave: y 0..3.4, top at z=0
(characters stand on z=0, road surface z=-0.15). The corner building has a bakery
shopfront with a lit interior seen through clear glass; the side street gives depth.

Marks (for blocking) and named prop spots are returned in world coordinates.
"""
import math
import zlib

import bpy
from mathutils import Matrix, Vector

from .. import geometry as G
from . import materials as M
from . import modular_kit as K
from . import set_dressing as D

SIDEWALK_W = 3.4
CURB_H = 0.15
SIDE_STREET = (0.0, 7.5)


def _slab_polygon(name, pts, z0, z1, mat, coll):
    """Extruded 2D polygon (sidewalk areas)."""
    import bmesh
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, z1)) for x, y in pts]
    face = bm.faces.new(vs)
    if face.normal.z < 0:
        face.normal_flip()
    ext = bmesh.ops.extrude_face_region(bm, geom=[face])
    down = [e for e in ext["geom"] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=(0, 0, z0 - z1), verts=down)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    me.materials.append(mat)
    coll.objects.link(ob)
    G.bevel(ob, 0.02, 2, 50)
    return ob


def _corner_path(cx, cy, r, quadrant, n=10):
    """Points of a quarter arc (for rounded kerb corners)."""
    a0 = {"ne": (math.pi * 1.5, math.pi * 2.0), "nw": (math.pi, math.pi * 1.5)}[quadrant]
    return [(cx + r * math.cos(a0[0] + (a0[1] - a0[0]) * i / n), cy + r * math.sin(a0[0] + (a0[1] - a0[0]) * i / n))
            for i in range(n + 1)]


def _kerb(name, path, coll, mat):
    """Granite kerb along a path (inner side = sidewalk on the left of travel)."""
    mb = G.MeshBuilder()
    w = 0.22
    for (x0, y0), (x1, y1) in zip(path, path[1:]):
        d = Vector((x1 - x0, y1 - y0, 0)).normalized()
        n = Vector((-d.y, d.x, 0)) * w  # left of travel = sidewalk side
        a, b = Vector((x0, y0, 0)), Vector((x1, y1, 0))
        v = [a, b, b + n, a + n]
        top = [tuple(p + Vector((0, 0, 0.004))) for p in v]
        bot = [tuple(p + Vector((0, 0, -CURB_H - 0.02))) for p in v]
        verts = top + bot
        faces = [(0, 1, 2, 3), (4, 0, 3, 7)[::-1], (0, 4, 5, 1), (1, 5, 6, 2), (3, 2, 6, 7)]
        mb.add(verts, faces)
    ob = mb.object(name, [mat], coll, smooth=False)
    G.bevel(ob, 0.025, 3, 50)
    return ob


def _markings(coll):
    paint = M.paint("CS_RoadPaint", "#ece8dc", rough=0.6, var=0.12)
    yellow = M.paint("CS_RoadPaintY", "#e0b13a", rough=0.6, var=0.12)
    mb = G.MeshBuilder()
    z = -CURB_H + 0.002
    for x in range(-70, 60, 6):  # centre dashes on Maple Ave
        if SIDE_STREET[0] - 1 < x < SIDE_STREET[1] + 1:
            continue
        v, f = G.box_geo(x, x + 3, -4.1, -3.98, z - 0.002, z + 0.002)
        mb.add(v, f, None, 1)
    for i in range(7):  # zebra across Harbor St
        x = 0.4 + i * 1.0
        v, f = G.box_geo(x, x + 0.5, -0.6 - 3.0, -0.6, z - 0.002, z + 0.002)
        mb.add(v, f, None, 0)
    for i in range(6):  # zebra across Maple Ave, west of the corner
        y = -0.6 - i * 1.3
        v, f = G.box_geo(-3.2, -0.6, y - 0.6, y, z - 0.002, z + 0.002)
        mb.add(v, f, None, 0)
    v, f = G.box_geo(0.3, 3.7, -4.1, -3.7, z - 0.002, z + 0.002)  # stop line
    mb.add(v, f, None, 0)
    return mb.object("road_markings", [paint, yellow], coll, smooth=False)


def _shopfront(fa, x0, x1, door_x, sign, mats_lit=0.6):
    """Bakery shopfront on facade fa between x0..x1 (ground floor)."""
    gh = fa.ground_h
    # wall above the fascia and the pilasters
    fa.box("wall", x0, x1, 0, K.WALL_D, 3.75, gh)
    for px in (x0, x1 - 0.34):
        fa.box("shopfront", px, px + 0.34, -0.08, K.WALL_D, 0, 3.75)
        fa.box("shopfront", px - 0.04, px + 0.38, -0.13, K.WALL_D, 3.55, 3.75)  # capital
        fa.box("shopfront", px - 0.03, px + 0.37, -0.11, K.WALL_D, 0, 0.18)    # base
    # fascia sign board
    fa.box("sign", x0 + 0.34, x1 - 0.34, -0.12, 0.0, 3.08, 3.62)
    fa.box("shopfront", x0 + 0.3, x1 - 0.3, -0.16, 0.0, 3.62, 3.7)
    fa.box("shopfront", x0 + 0.3, x1 - 0.3, -0.15, 0.0, 3.02, 3.08)
    # stallriser + display windows either side of the recessed door
    dw = 1.1
    spans = [(x0 + 0.34, door_x - dw / 2 - 0.05), (door_x + dw / 2 + 0.05, x1 - 0.34)]
    for a, b in spans:
        fa.box("shopfront", a, b, -0.02, 0.12, 0, 0.55)
        fa.box("shopfront", a + 0.08, b - 0.08, -0.04, -0.02, 0.1, 0.45)  # raised panel
        fa.box("shopfront", a, b, -0.03, 0.10, 0.55, 0.62)               # sill
        fa.box("shopfront", a, b, -0.02, 0.10, 2.92, 3.02)               # head
        fa.box("shopfront", a, b, -0.01, 0.08, 2.48, 2.53)               # transom bar
        n = max(1, round((b - a) / 1.3))
        for k in range(n + 1):
            mx = a + (b - a) * k / n
            fa.box("shopfront", mx - 0.035, mx + 0.035, -0.02, 0.1, 0.62, 2.92)
        fa.pane("shopglass", a, b, 0.05, 0.62, 2.92)
    # door recess, door, handle, step
    rx0, rx1 = door_x - dw / 2 - 0.05, door_x + dw / 2 + 0.05
    fa.box("shopfront", rx0, rx0 + 0.05, 0, 0.9, 0, 3.02)
    fa.box("shopfront", rx1 - 0.05, rx1, 0, 0.9, 0, 3.02)
    fa.box("shopfront", rx0, rx1, 0, 0.9, 2.6, 3.02)
    fa.box("trim", door_x - 0.48, door_x + 0.48, 0.85, 0.9, 0.0, 2.55)          # door leaf
    fa.box("shopglass", door_x - 0.36, door_x + 0.36, 0.84, 0.845, 0.9, 2.4)    # door glass
    fa.box("brass", door_x + 0.3, door_x + 0.33, 0.78, 0.8, 0.9, 1.6)           # pull bar
    fa.box("brass", door_x - 0.46, door_x + 0.46, 0.83, 0.85, 0.02, 0.25)       # kick plate
    fa.box("stone", rx0, rx1, -0.25, 0.9, -0.02, 0.06)                           # step
    # awning: canvas slope + valance + arms
    fa.awning = (x0 + 0.3, x1 - 0.3)
    return spans


def _awning(fa, coll, a, b, mats):
    canvas = M.stripes("CS_Awning", "#efe3c8", "terracotta", width=0.22, axis="X")
    iron = mats["iron"][0]
    depth, z_top, drop = 1.45, 3.0, 0.62
    me = bpy.data.meshes.new("awning")
    verts = [(a, 0.0, z_top), (b, 0.0, z_top), (b, -depth, z_top - drop), (a, -depth, z_top - drop),
             (a, -depth, z_top - drop - 0.25), (b, -depth, z_top - drop - 0.25)]
    faces = [(0, 1, 2, 3), (3, 2, 5, 4)]
    me.from_pydata(verts, [], faces)
    me.materials.append(canvas)
    ob = bpy.data.objects.new("awning", me)
    coll.objects.link(ob)
    sol = ob.modifiers.new("Thickness", "SOLIDIFY")
    sol.thickness = 0.008
    sub = ob.modifiers.new("Sag", "SUBSURF")
    sub.levels = sub.render_levels = 2
    sub.subdivision_type = "SIMPLE"
    wv = ob.modifiers.new("Billow", "WAVE")  # gentle canvas billow between ribs
    wv.use_x, wv.use_y, wv.height, wv.width, wv.speed = True, False, 0.012, 0.6, 0.0
    ob.matrix_world = fa.mx
    out = [ob]
    for x in (a + 0.05, b - 0.05):
        v, f, _, _ = G.loft([{"p": (x, 0.0, z_top - 0.9), "r": (0.015, 0.015)},
                             {"p": (x, -depth, z_top - drop), "r": (0.015, 0.015)}], sides=8, per_seg=2,
                            front=(0, 0, 1))
        mb = G.MeshBuilder()
        mb.add(v, f)
        arm = mb.object("awning_arm", [iron], coll)
        arm.matrix_world = fa.mx
        out.append(arm)
    return out


def _interior(fa, coll, x0, x1, lit, loaves=True):
    """Bakery interior visible through the glass: floor, walls, counter, shelves with bread."""
    out = []
    room = G.MeshBuilder()
    d = 4.2
    for args, mi in (((x0, x1, 0.12, d, -0.02, 0.0), 0),            # floor
                     ((x0, x1, d, d + 0.1, 0.0, 3.4), 1),            # back wall
                     ((x0, x1, 0.12, d, 3.4, 3.5), 2),               # ceiling
                     ((x0, x0 + 0.1, 0.12, d, 0, 3.4), 1), ((x1 - 0.1, x1, 0.12, d, 0, 3.4), 1)):
        v, f = G.box_geo(*args)
        room.add(v, f, None, mi)
    # counter
    for args, mi in (((x0 + 0.8, x0 + 3.4, 2.1, 2.7, 0, 0.98), 3), ((x0 + 0.75, x0 + 3.45, 2.05, 2.75, 0.98, 1.03), 4)):
        v, f = G.box_geo(*args)
        room.add(v, f, None, mi)
    # shelves on the back wall
    for z in (1.1, 1.55, 2.0):
        v, f = G.box_geo(x0 + 0.4, x1 - 0.4, d - 0.4, d, z, z + 0.04)
        room.add(v, f, None, 3)
    ob = room.object("bakery_room", [M.wood("CS_ShopFloor", "#9c6b44", 0.5), M.stucco("CS_ShopWall", "#d8b98e"),
                                      M.paint("CS_ShopCeil", "#efe6d6", rough=0.9),
                                      M.wood("CS_ShopWood", "#6e4a30", 0.45),
                                      M.paint("CS_ShopCounterTop", "#e8e2d6", rough=0.3, coat=0.4)], coll, smooth=False)
    ob.matrix_world = fa.mx
    out.append(ob)
    bread = [M.paint("CS_Bread", "#b9773f", rough=0.6, var=0.15), M.paint("CS_BreadDark", "#8f5428", rough=0.6, var=0.15)]
    loaves_mb = G.MeshBuilder()
    import random
    rng = random.Random(4)
    for z in (1.14, 1.59, 2.04):
        x = x0 + 0.5
        while x < x1 - 0.6:
            w = rng.uniform(0.18, 0.3)
            v, f = G.box_geo(x, x + w, d - 0.35, d - 0.12, z, z + rng.uniform(0.08, 0.13))
            loaves_mb.add(v, f, None, rng.randrange(2))
            x += w + rng.uniform(0.03, 0.08)
    if loaves:  # the office re-dress keeps bare shelves (they read as ledger ledges)
        lv = loaves_mb.object("bakery_loaves", bread, coll)
        G.subsurf(lv, 2, 3)
        lv.matrix_world = fa.mx
        out.append(lv)
    glow = M.emissive("CS_Pendant", "#ffd7a0", 2.0 + 4.0 * lit)
    for k in range(3):
        px = x0 + (x1 - x0) * (k + 0.5) / 3
        p = G.sphere("pendant", 0.11, mat=glow, collection=coll, segs=16, rings=8)
        p.matrix_world = fa.mx @ Matrix.Translation((px, 1.6, 2.75))
        c = G.cylinder("pendant_cord", 0.005, 0.6, mat=M.paint("CS_Cord", "#222"), collection=coll, sides=6)
        c.matrix_world = fa.mx @ Matrix.Translation((px, 1.6, 3.1))
        out += [p, c]
    ld = bpy.data.lights.new("bakery_light", "AREA")
    ld.shape, ld.size, ld.size_y = "RECTANGLE", x1 - x0 - 0.5, 3.0
    ld.energy, ld.color = 110 + 180 * lit, (1.0, 0.82, 0.6)
    lo = bpy.data.objects.new("bakery_light", ld)
    coll.objects.link(lo)
    lo.matrix_world = fa.mx @ Matrix.Translation(((x0 + x1) / 2, 2.0, 3.3))
    out.append(lo)
    return out


def _sign_text(fa, coll, text, x0, x1, mat, window_text="FRESH BREAD DAILY"):
    t = D.text_obj("shop_sign", text, coll, 0.34, mat, 0.025, loc=(0, 0, 0))
    t.data.space_character = 1.05
    bpy.context.view_layer.update()
    width = t.dimensions.x or 1
    s = min(1.0, (x1 - x0 - 1.0) / width)
    t.matrix_world = fa.mx @ Matrix.Translation(((x0 + x1) / 2, -0.125, 3.35)) @ Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Diagonal((s, s, 1, 1))
    window = D.text_obj("shop_window_text", window_text, coll, 0.13, mat, 0.0, loc=(0, 0, 0))
    window.matrix_world = fa.mx @ Matrix.Translation((x0 + (x1 - x0) * 0.25, 0.045, 1.9)) @ Matrix.Rotation(math.radians(90), 4, "X")
    return [t, window]


def street_corner(coll, lighting="golden_hour_exterior", dressing=None):
    dressing = dressing or {}
    shop = dressing.get("shop_sign", "BRIGHTWELL BAKERY")
    practical = {"golden_hour_exterior": 0.6, "overcast_day_exterior": 0.25, "night_street": 1.0}[lighting]
    built = []
    slabs = M.slabs("CS_Sidewalk", "concrete", size=0.9)
    kerb = M.paint("CS_Kerb", "#a49f96", rough=0.8, var=0.12)
    road = M.asphalt("CS_Asphalt")
    gutter = M.slabs("CS_Gutter", "#9b968d", size=0.6)

    # ground: road, sidewalks (rounded kerb corners), gutters
    bpy.ops.mesh.primitive_plane_add(size=1)
    r = bpy.context.object
    for c in r.users_collection:
        c.objects.unlink(r)
    coll.objects.link(r)
    r.name, r.scale, r.location = "road", (160, 140, 1), (-10, 20, -CURB_H)
    r.data.materials.append(road)
    built.append(r)
    R = 1.2
    w_pts = [(-90, 0)] + _corner_path(-R, R, R, "ne") + [(0, 60), (-SIDEWALK_W, 60), (-SIDEWALK_W, SIDEWALK_W), (-90, SIDEWALK_W)]
    e0 = SIDE_STREET[1]
    e_pts = [(90, 0), (90, SIDEWALK_W), (e0 + SIDEWALK_W, SIDEWALK_W), (e0 + SIDEWALK_W, 60), (e0, 60)] + \
        _corner_path(e0 + R, R, R, "nw") + [(90, 0)]
    built.append(_slab_polygon("sidewalk_w", w_pts, -CURB_H, 0.0, slabs, coll))
    built.append(_slab_polygon("sidewalk_e", e_pts[:-1], -CURB_H, 0.0, slabs, coll))
    built.append(_slab_polygon("sidewalk_s", [(-90, -8 - SIDEWALK_W), (90, -8 - SIDEWALK_W), (90, -8), (-90, -8)],
                               -CURB_H, 0.0, slabs, coll))
    built.append(_kerb("kerb_w", [(-90, 0)] + _corner_path(-R, R, R, "ne") + [(0, 60)], coll, kerb))
    built.append(_kerb("kerb_e", [(e0, 60)] + _corner_path(e0 + R, R, R, "nw") + [(90, 0)],
                       coll, kerb))
    built.append(_kerb("kerb_s", [(90, -8), (-90, -8)], coll, kerb))
    built.append(_markings(coll))
    for x in (-12.0, -3.5, 13.0):
        built.append(D.drain(coll, (x, -0.35, -CURB_H + 0.001)))
    built.append(D.manhole(coll, (-6.5, -2.6, -CURB_H)))
    built.append(D.manhole(coll, (3.6, 9.0, -CURB_H)))

    # buildings
    brick = M.brick("CS_Brick", "brick")
    mats_a = K.facade_materials(brick, trim="cream", frame="white")
    A = K.Facade("bldgA_main", coll, (-16.0, SIDEWALK_W, 0), 0, 12.6, 3, floor_h=3.1, ground_h=4.2, seed=1)
    spans = _shopfront(A, 0.2, 9.2, 6.6, shop, practical)
    A.wall_with_openings(0, 4.2, [(0.2, 9.2, 0, 4.2), (9.9, 11.2, 0.9, 2.9), (11.3, 12.4, 0, 2.7)])
    A.window(9.9, 11.2, 0.9, 2.9, {"curtains": True})
    A.box("trim", 11.4, 12.3, 0.1, 0.15, 0.0, 2.6)                          # residential door
    A.box("brass", 12.15, 12.2, 0.05, 0.1, 1.1, 1.25)
    A.box("stone", 11.3, 12.4, -0.12, 0.25, 2.7, 2.85)
    A.string_course(4.2)
    A.upper_floors(3.15, 1.25, 1.9, 0.85, {"curtains": True, "flower_boxes": True})
    A.cornice(A.height)
    A.downpipe(12.45)
    built += A.finish(mats_a)
    built += _awning(A, coll, 0.5, 8.9, mats_a)
    built += _interior(A, coll, 0.25, 9.15, practical, loaves="shop_sign" not in dressing)
    built += _sign_text(A, coll, shop, 0.5, 8.9, mats_a["letters"][0], dressing.get("window_text", "FRESH BREAD DAILY"))
    lamp_m = M.emissive("CS_Sconce", "#ffd9a0", 2 + 25 * practical)
    for sx in (5.85, 7.35):
        sco = G.cylinder("sconce", 0.06, 0.18, mat=lamp_m, collection=coll, sides=12)
        sco.matrix_world = A.mx @ Matrix.Translation((sx, -0.12, 2.75))
        built.append(sco)

    A2 = K.Facade("bldgA_side", coll, (-SIDEWALK_W, SIDEWALK_W, 0), 90, 12.6, 3, floor_h=3.1, ground_h=4.2, seed=2)
    ops = [(0.8 + i * 3.1, 0.8 + i * 3.1 + 1.25, 0.9, 2.9) for i in range(4)]
    A2.wall_with_openings(0, 4.2, ops)
    for o in ops:
        A2.window(*o, {"curtains": True})
    A2.string_course(4.2)
    A2.upper_floors(3.15, 1.25, 1.9, 0.85, {"curtains": True})
    A2.cornice(A2.height)
    built += A2.finish(mats_a)

    stucco_cream = M.stucco("CS_StuccoCream", "cream")
    mats_b = K.facade_materials(stucco_cream, trim="white", frame="white", shutter="sage")
    for nm, org, yaw in (("bldgB_main", (e0 + SIDEWALK_W, SIDEWALK_W, 0), 0),
                         ("bldgB_side", (e0 + SIDEWALK_W, SIDEWALK_W + 12.6, 0), -90)):
        B = K.Facade(nm, coll, org, yaw, 12.6, 4, floor_h=3.0, ground_h=3.6, seed=3)
        ops = [(0.7 + i * 3.0, 0.7 + i * 3.0 + 1.2, 0.8, 2.8) for i in range(4)]
        B.wall_with_openings(0, 3.6, ops)
        for o in ops:
            B.window(*o, {"shutters": True})
        B.string_course(3.6)
        B.upper_floors(3.0, 1.15, 1.85, 0.8, {"shutters": True, "curtains": True}, balcony_floors=(0, 2))
        B.cornice(B.height)
        built += B.finish(mats_b)

    # supporting street: varied heights, colours and rooflines for depth
    rows = [("bldgC", (-30.0, SIDEWALK_W, 0), 0, 14.0, 2, "terracotta", "brick_alt"),
            ("bldgD", (-44.0, SIDEWALK_W, 0), 0, 14.0, 4, "slate", None),
            ("bldgE", (-SIDEWALK_W, SIDEWALK_W + 12.6, 0), 90, 14.0, 2, "sage", None),
            ("bldgF", (e0 + SIDEWALK_W, SIDEWALK_W + 26.6, 0), -90, 14.0, 4, None, None),
            ("bldgG", (-SIDEWALK_W, 34.0, 0), 0, 14.4, 3, "terracotta", None),
            ("bldgH", (8.0, -8 - SIDEWALK_W, 0), 180, 24.0, 3, "cream", None),
            ("bldgI", (32.0, -8 - SIDEWALK_W, 0), 180, 24.0, 2, "sage", None),
            ("bldgJ", (-16.0, -8 - SIDEWALK_W, 0), 180, 24.0, 4, None, None),
            ("bldgK", (e0 + SIDEWALK_W + 12.6, SIDEWALK_W, 0), 0, 16.0, 3, "mustard", None)]
    for nm, org, yaw, width, floors, col, _ in rows:
        wall = M.stucco("CS_Stucco_" + col, col) if col else brick
        mats = K.facade_materials(wall, trim="cream" if col != "cream" else "white", frame="white",
                                  shutter="teal" if col in ("cream", "mustard") else None)
        F = K.Facade(nm, coll, org, yaw, width, floors, floor_h=3.0, ground_h=3.8, seed=zlib.crc32(nm.encode()) % 97)
        ops = [(0.9 + i * 3.2, 0.9 + i * 3.2 + 1.3, 0.8, 2.9) for i in range(int((width - 1) // 3.2))]
        F.wall_with_openings(0, 3.8, ops)
        for o in ops:
            F.window(*o, {"curtains": True})
        F.string_course(3.8)
        F.upper_floors(3.2, 1.2, 1.8, 0.85, {"curtains": True, "shutters": col in ("cream", "mustard")})
        F.cornice(F.height)
        built += F.finish(mats)

    # dressing (every item supports the location; nothing random-cluttered)
    built.append(D.street_lamp(coll, (-12.4, 0.55, 0), 0, lit=practical if lighting == "night_street" else 0.0))
    built.append(D.street_lamp(coll, (e0 + 0.55, 10.0, 0), 90, lit=practical if lighting == "night_street" else 0.0))
    built.append(D.street_lamp(coll, (-26.0, 0.55, 0), 0, lit=practical if lighting == "night_street" else 0.0))
    built.append(D.street_sign(coll, (-0.75, 0.75, 0), names=tuple(dressing.get("street_names", ("MAPLE AVE", "HARBOR ST")))))
    built.append(D.hydrant(coll, (-2.1, 0.5, 0)))
    built.append(D.bin_(coll, (-5.0, 0.55, 0)))
    built.append(D.bench(coll, (-12.6, 2.75, 0), 0))
    built.append(D.tree(coll, (-14.8, 0.95, 0), 6.2, seed=3))
    built.append(D.tree(coll, (-1.0, 12.0, 0), 5.6, seed=5))
    built.append(D.tree(coll, (e0 + 1.0, 20.0, 0), 6.0, seed=8))
    built.append(D.planter(coll, (-16.6, 3.05, 0), 0, w=1.1))
    built.append(D.planter(coll, (-5.0, 3.05, 0), 0, w=0.9))
    built.append(D.cafe_set(coll, (-14.2, 2.4, 0), 10))
    marks = {
        "A": Vector((-9.1, 1.75, 0.0)),        # right of the bakery door, display window behind
        "B": Vector((-7.9, 1.55, 0.0)),        # in front of the east display window
        "C": Vector((-10.6, 1.9, 0.0)),        # west of the door
        "corner": Vector((-1.2, 1.0, 0.0)),
        "far": Vector((-13.0, 1.6, 0.0)),
    }
    prop_spots = {"mystery_box": Vector((-6.6, 1.0, 0.0)), "coffee_cup": Vector((-14.1, 2.45, 0.76)),
                  "envelope": Vector((-4.0, 2.6, 0.0)), "smartphone": Vector((-4.3, 1.4, 1.1))}
    return {"objects": built, "marks": marks, "props": prop_spots}


from . import interiors  # noqa: E402
from .cabin import cabin  # noqa: E402
from .sky import sky_exterior, window_layers  # noqa: E402

BUILDERS = {
    "street_corner": street_corner,
    "ponzi_office": lambda coll, lighting, dressing=None: interiors.office(coll, lighting, dressing, "ponzi_office"),
    "airliner_cabin": cabin,
    "sky_exterior": sky_exterior,
    "window_layers": window_layers,
    "newsroom": lambda coll, lighting, dressing=None: interiors.office(coll, lighting, dressing, "newsroom"),
}
