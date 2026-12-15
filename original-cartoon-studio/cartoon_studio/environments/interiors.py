"""Interior locations (bpy): a 1920 office room shell dressed two ways.

  ponzi_office  - Securities Exchange Co.: teller counter with brass grille, desk with a drawer
                  that can be shown open, banker's lamp, candlestick phone, the '50% IN 45 DAYS'
                  easel, gold company sign, filing cabinets, window light.
  newsroom      - the Post: desks with typewriters, a chalkboard with the coupon comparison.

Room: x -3.2..3.2, y -0.6..5.0 (back wall at y=5), floor z=0, ceiling 3.4. The front (-y) is
open for the camera. Everything is sized to the 1.69 m stick cast.
Dressing flags (shot 'dressing' dict): drawer_open (bool), drawer_coupons (int),
cash ('none' | 'some' | 'grow'), placard (bool, default True), placard_at ([x, y]).
"""
import math
import random

import bpy
from mathutils import Matrix, Vector

from .. import geometry as G
from . import materials as M
from . import set_dressing as D

X0, X1, Y0, Y1, H = -3.2, 3.2, -0.6, 5.0, 3.4
DESK = Vector((1.3, 3.0, 0.0))
DESK_W, DESK_D, DESK_H = 1.5, 0.75, 0.78


def _shell(coll, wall, wains, n):
    """Floor, walls with wainscot panels, chair rail, crown, ceiling, back window opening."""
    floor = M.wood("CS_OfficeFloor", "#7a5236", 0.5)
    ceil = M.paint("CS_OfficeCeil", "#eee4d0", rough=0.9)
    trim = M.wood("CS_OfficeTrim", "#4a2f20", 0.45)
    mb = G.MeshBuilder()
    box = lambda *a, mi: mb.add(*G.box_geo(*a), None, mi)
    box(X0 - 3, X1 + 3, Y0 - 6, Y1, -0.05, 0.0, mi=0)           # floor (runs out under the camera)
    box(X0, X1, Y0, Y1, H, H + 0.1, mi=1)                       # ceiling
    wx0, wx1, wz0, wz1 = -2.7, -1.0, 1.05, 2.75                 # back window opening
    for a in ((X0, wx0, Y1, Y1 + 0.2, 0, H), (wx1, X1, Y1, Y1 + 0.2, 0, H),
              (wx0, wx1, Y1, Y1 + 0.2, 0, wz0), (wx0, wx1, Y1, Y1 + 0.2, wz1, H)):
        box(*a, mi=2)
    box(X0 - 0.2, X0, Y0, Y1, 0, H, mi=2)                       # left wall
    box(X1, X1 + 0.2, Y0, Y1, 0, H, mi=2)                       # right wall
    # wainscot: panelled dado on back + side walls, chair rail, baseboard, crown
    box(X0, X1, Y1 - 0.03, Y1, 0, 1.05, mi=3)
    box(X0, X0 + 0.03, Y0, Y1, 0, 1.05, mi=3)
    box(X1 - 0.03, X1, Y0, Y1, 0, 1.05, mi=3)
    for x in [X0 + 0.25 + 0.8 * i for i in range(8)]:
        if not (wx0 - 0.6 < x < wx1):
            box(x, x + 0.6, Y1 - 0.05, Y1 - 0.03, 0.2, 0.9, mi=4)
    for y in [Y0 + 0.4 + 0.8 * i for i in range(7)]:
        box(X0 + 0.03, X0 + 0.05, y, y + 0.6, 0.2, 0.9, mi=4)
        box(X1 - 0.05, X1 - 0.03, y, y + 0.6, 0.2, 0.9, mi=4)
    for z0, z1, dd in ((1.03, 1.09, 0.06), (0.0, 0.14, 0.05), (H - 0.12, H, 0.08)):
        box(X0, X1, Y1 - dd, Y1, z0, z1, mi=4)
        box(X0, X0 + dd, Y0, Y1, z0, z1, mi=4)
        box(X1 - dd, X1, Y0, Y1, z0, z1, mi=4)
    # window frame + mullions + sill
    box(wx0 - 0.08, wx1 + 0.08, Y1 - 0.08, Y1, wz0 - 0.08, wz0, mi=4)
    box(wx0 - 0.08, wx1 + 0.08, Y1 - 0.06, Y1, wz1, wz1 + 0.08, mi=4)
    for x in (wx0 - 0.08, (wx0 + wx1) / 2 - 0.03, wx1):
        box(x, x + 0.08 if x != (wx0 + wx1) / 2 - 0.03 else x + 0.06, Y1 - 0.06, Y1 + 0.05, wz0, wz1, mi=4)
    box(wx0, wx1, Y1 - 0.06, Y1 + 0.05, 1.95, 2.0, mi=4)
    ob = mb.object(f"{n}_shell", [floor, ceil, wall, wains, trim], coll, smooth=False)
    glass = M.emissive("CS_WindowDaylight", "#f6ecd6", 2.6)
    pane = G.box(f"{n}_window_glow", (wx1 - wx0, 0.02, wz1 - wz0), loc=((wx0 + wx1) / 2, Y1 + 0.1, (wz0 + wz1) / 2),
                 mat=glass, collection=coll)
    return [ob, pane]


def _pendants(coll, xs, lit=1.0):
    glow = M.emissive("CS_OfficeLamp", "#ffd8a6", 3.0 + 5.0 * lit)
    brass = M.metal("CS_Brass", "#c9a54a", rough=0.3)
    out = []
    for x, y in xs:
        shade = G.cylinder("pendant_shade", 0.09, 0.14, loc=(x, y, H - 0.75), mat=brass, sides=20, r2=0.22,
                           collection=coll)
        bulb = G.sphere("pendant_bulb", 0.06, loc=(x, y, H - 0.84), mat=glow, collection=coll, segs=12, rings=6)
        cord = G.cylinder("pendant_cord", 0.006, 0.7, loc=(x, y, H - 0.33), mat=M.paint("CS_Cord", "#222"),
                          collection=coll, sides=6)
        pivot = bpy.data.objects.new("pendant_pivot", None)
        coll.objects.link(pivot)
        pivot.location = (x, y, H)
        for ob in (shade, bulb, cord):  # children keep their place: pivot has no rotation yet
            ob.parent = pivot
            ob.location -= pivot.location
        G.sway(pivot, 1.6, 3.4 + 0.5 * x, axis=0, phase=x)
        G.sway(pivot, 1.0, 4.1 + 0.3 * y, axis=1, phase=y)
        out += [shade, bulb, cord, pivot]
    ld = bpy.data.lights.new("office_ceiling_bounce", "AREA")
    ld.shape, ld.size, ld.size_y = "RECTANGLE", 5.0, 4.0
    ld.energy, ld.color = 260 * lit, (1.0, 0.86, 0.68)
    lo = bpy.data.objects.new("office_ceiling_bounce", ld)
    coll.objects.link(lo)
    lo.location = (0, 2.4, H - 0.05)
    lo.visible_camera = False
    out.append(lo)
    return out


def _desk(coll, dressing):
    wood = M.wood("CS_DeskWood", "#5a3522", 0.4)
    top_m = M.paint("CS_DeskBlotter", "#2f4a3a", rough=0.7)
    brass = M.metal("CS_Brass", "#c9a54a", rough=0.3)
    c = DESK
    out = []
    mb = G.MeshBuilder()
    b = lambda *a, mi=0: mb.add(*G.box_geo(*a), None, mi)
    b(c.x - DESK_W / 2, c.x + DESK_W / 2, c.y - DESK_D / 2, c.y + DESK_D / 2, DESK_H - 0.05, DESK_H)      # top
    b(c.x - DESK_W / 2 + 0.02, c.x - DESK_W / 2 + 0.5, c.y - DESK_D / 2 + 0.03, c.y + DESK_D / 2 - 0.03, 0,
      DESK_H - 0.05)                                                                                    # pedestal L
    b(c.x + DESK_W / 2 - 0.5, c.x + DESK_W / 2 - 0.02, c.y - DESK_D / 2 + 0.03, c.y + DESK_D / 2 - 0.03, 0,
      DESK_H - 0.05)                                                                                    # pedestal R
    b(c.x - DESK_W / 2 + 0.5, c.x + DESK_W / 2 - 0.5, c.y - DESK_D / 2 + 0.03, c.y - DESK_D / 2 + 0.06, 0.3,
      DESK_H - 0.05)                                                                                    # modesty panel
    b(c.x - 0.45, c.x + 0.45, c.y - 0.25, c.y + 0.25, DESK_H, DESK_H + 0.004, mi=1)                   # blotter
    for k in range(3):                                                                                  # drawer fronts (front side)
        z = 0.08 + k * 0.22
        b(c.x + DESK_W / 2 - 0.47, c.x + DESK_W / 2 - 0.05, c.y - DESK_D / 2 + 0.01, c.y - DESK_D / 2 + 0.03, z,
          z + 0.19)
    ob = mb.object("desk", [wood, top_m], coll, smooth=False)
    G.bevel(ob, 0.006)
    out.append(ob)
    # the open-able drawer: centre drawer on the front, right above the knee space
    pull = 0.32 if dressing.get("drawer_open") else 0.0
    dz = DESK_H - 0.16
    mb = G.MeshBuilder()
    x0, x1, y0, y1 = c.x - 0.30, c.x + 0.30, c.y - DESK_D / 2 - pull, c.y + 0.25 - pull
    for a in ((x0, x1, y0, y0 + 0.02, dz, dz + 0.1), (x0, x1, y0, y1, dz, dz + 0.012),
              (x0, x0 + 0.015, y0, y1, dz, dz + 0.09), (x1 - 0.015, x1, y0, y1, dz, dz + 0.09),
              (x0, x1, y1 - 0.015, y1, dz, dz + 0.09)):
        mb.add(*G.box_geo(*a), None, 0)
    dr = mb.object("desk_drawer", [wood], coll, smooth=False)
    out.append(dr)
    out.append(G.box("drawer_pull", (0.09, 0.015, 0.018), loc=(c.x, y0 - 0.01, dz + 0.05), mat=brass,
                     collection=coll, bevel_w=0.004))
    paper = M.paint("CS_CouponPaper", "#e9e0c4", rough=0.7)
    rng = random.Random(61)
    for i in range(int(dressing.get("drawer_coupons", 0))):
        cp = G.box("drawer_coupon", (0.075, 0.1, 0.002), mat=paper, collection=coll,
                   loc=(c.x + rng.uniform(-0.18, 0.18), (y0 + y1) / 2 + rng.uniform(-0.1, 0.1), dz + 0.014 + 0.002 * i))
        cp.rotation_euler.z = rng.uniform(-0.6, 0.6)
        out.append(cp)
    # desk dressing: banker's lamp, candlestick phone, inkwell, papers
    green = M.paint("CS_LampGreen", "#2f7a4a", rough=0.15, coat=0.8)
    lx, ly = c.x - 0.55, c.y + 0.12
    out.append(G.cylinder("lamp_base", 0.07, 0.03, loc=(lx, ly, DESK_H + 0.015), mat=brass, collection=coll))
    out.append(G.cylinder("lamp_stem", 0.008, 0.3, loc=(lx, ly, DESK_H + 0.16), mat=brass, collection=coll, sides=8))
    sh = G.cylinder("lamp_shade", 0.06, 0.24, loc=(lx, ly - 0.05, DESK_H + 0.31), mat=green, collection=coll,
                    rot=(0, math.radians(90), 0), sides=20)
    sh.scale = (1, 1, 0.6)
    out.append(sh)
    ph = M.paint("CS_PhoneBlack", "#141214", rough=0.25, coat=0.5)
    px, py = c.x + 0.5, c.y + 0.1
    out.append(G.cylinder("phone_base", 0.06, 0.03, loc=(px, py, DESK_H + 0.015), mat=ph, collection=coll))
    out.append(G.cylinder("phone_stem", 0.016, 0.3, loc=(px, py, DESK_H + 0.17), mat=ph, collection=coll, sides=10))
    out.append(G.cylinder("phone_mouth", 0.035, 0.05, loc=(px, py - 0.03, DESK_H + 0.31), mat=ph, collection=coll,
                          rot=(math.radians(70), 0, 0)))
    out.append(G.cylinder("phone_ear", 0.018, 0.09, loc=(px + 0.06, py, DESK_H + 0.2), mat=ph, collection=coll,
                          sides=10))
    out.append(G.cylinder("inkwell", 0.025, 0.04, loc=(c.x + 0.25, c.y + 0.2, DESK_H + 0.02),
                          mat=M.glass_window("CS_Ink", tint="#1c2340"), collection=coll, sides=12))
    pap = M.paint("CS_Papers", "#f1ead8", rough=0.8)
    for i, (dx, dy, rz) in enumerate(((0.33, 0.12, 0.1), (-0.3, 0.1, -0.2))):
        p = G.box("papers", (0.21, 0.29, 0.004), loc=(c.x + dx, c.y + dy, DESK_H + 0.006 + 0.004 * i), mat=pap,
                  collection=coll)
        p.rotation_euler.z = rz
        out.append(p)
    chair = M.wood("CS_ChairWood", "#4a2c1c", 0.45)
    out.append(G.box("chair_seat", (0.45, 0.45, 0.06), loc=(c.x, c.y + 0.75, 0.47), mat=chair, collection=coll,
                     bevel_w=0.01))
    out.append(G.box("chair_back", (0.45, 0.05, 0.5), loc=(c.x, c.y + 0.98, 0.78), mat=chair, collection=coll,
                     bevel_w=0.01))
    for dx in (-0.2, 0.2):
        for dy in (-0.2, 0.2):
            out.append(G.box("chair_leg", (0.04, 0.04, 0.47), loc=(c.x + dx, c.y + 0.75 + dy, 0.235), mat=chair,
                             collection=coll))
    return out


def _cash_piles(coll, mode):
    """Stacks of banded bills on the desk; 'grow' keys them rising over the shot (scale z)."""
    if mode in (None, "none"):
        return []
    out = []
    note = M.paint("CS_Bills", "#7f9a6a", rough=0.75, var=0.08)
    band = M.paint("CS_BillBand", "#efe7d2", rough=0.7)
    rng = random.Random(15)
    spots = [(DESK.x + dx, DESK.y + dy) for dx in (-0.45, -0.2, 0.05, 0.3, 0.55) for dy in (-0.22, 0.05)]
    for i, (x, y) in enumerate(spots):
        h = rng.uniform(0.08, 0.2)
        stack = G.box("cash_pile", (0.16, 0.08, h), mat=note, collection=coll, bevel_w=0.004,
                      loc=(x, y, DESK_H + h / 2))
        stack.rotation_euler.z = rng.uniform(-0.25, 0.25)
        b = G.box("cash_band", (0.165, 0.085, 0.03), mat=band, collection=coll, loc=(0, 0, 0))
        b.parent = stack
        out += [stack, b]
        if mode == "grow":
            # each pile rises in turn from the blotter: the desk fills with money as the line plays
            f0 = 4 + i * 6
            for fr, k in ((1, 0.02), (f0, 0.02), (f0 + 8, 1.0)):
                stack.scale.z, stack.location.z = k, DESK_H + h * k / 2
                stack.keyframe_insert("scale", index=2, frame=fr)
                stack.keyframe_insert("location", index=2, frame=fr)
    return out


def _placard(coll, at=(2.7, 3.55)):
    """Easel with the promise, hand-lettered."""
    wood = M.wood("CS_Easel", "#6a4630", 0.5)
    board = M.paint("CS_Placard", "#f1e6c8", rough=0.8)
    ink = M.paint("CS_PlacardInk", "#8c2f2a", rough=0.6)
    navy = M.paint("CS_PlacardNavy", "#22304f", rough=0.6)
    x, y = at
    out = [G.box("easel_leg", (0.04, 0.04, 1.75), loc=(x + dx, y + 0.08, 0.87), mat=wood, collection=coll,
                 rot=(math.radians(-6), 0, math.radians(dx * 20))) for dx in (-0.32, 0.32)]
    out.append(G.box("easel_back", (0.04, 0.04, 1.6), loc=(x, y + 0.35, 0.8), mat=wood, collection=coll,
                     rot=(math.radians(14), 0, 0)))
    out.append(G.box("placard", (0.85, 0.03, 1.05), loc=(x, y, 1.33), mat=board, collection=coll, bevel_w=0.01,
                     rot=(math.radians(-6), 0, 0)))
    m = Matrix.Translation((x, y - 0.03, 1.33)) @ Matrix.Rotation(math.radians(-6), 4, "X")
    for body, size, z, mat in (("50%", 0.36, 0.2, ink), ("PROFIT IN", 0.11, -0.08, navy), ("45 DAYS", 0.17, -0.27, ink)):
        t = D.text_obj("placard_text", body, coll, size, mat, 0.004)
        t.matrix_world = m @ Matrix.Translation((0, -0.002, z)) @ Matrix.Rotation(math.radians(90), 4, "X")
        out.append(t)
    return out


def _counter(coll):
    wood = M.wood("CS_CounterWood", "#5a3522", 0.4)
    top = M.paint("CS_CounterTop", "#2b1d16", rough=0.3, coat=0.5)
    brass = M.metal("CS_Brass", "#c9a54a", rough=0.3)
    out = []
    x0, x1, y = -3.15, -0.3, 2.0
    out.append(G.box("counter", (x1 - x0, 0.6, 0.86), loc=((x0 + x1) / 2, y, 0.43), mat=wood, collection=coll,
                     bevel_w=0.01))
    out.append(G.box("counter_top", (x1 - x0 + 0.06, 0.7, 0.05), loc=((x0 + x1) / 2, y, 0.885), mat=top,
                     collection=coll, bevel_w=0.008))
    for xp in [x0 + 0.2 + 0.6 * i for i in range(5)]:
        out.append(G.box("counter_panel", (0.45, 0.02, 0.5), loc=(xp + 0.2, y - 0.31, 0.43), mat=wood, collection=coll,
                         bevel_w=0.008))
    # brass teller grille with an opening at the window
    gx0, gx1 = -1.25, -0.45
    out.append(G.box("grille_rail", (x1 - x0, 0.03, 0.03), loc=((x0 + x1) / 2, y + 0.1, 1.45), mat=brass,
                     collection=coll))
    xg = x0 + 0.05
    while xg < x1:
        if not (gx0 < xg < gx1):
            out.append(G.cylinder("grille_bar", 0.008, 0.56, loc=(xg, y + 0.1, 1.17), mat=brass, collection=coll,
                                  sides=8))
        xg += 0.09
    return out


def _filing(coll):
    steel = M.paint("CS_FilingGreen", "#55624f", rough=0.45, coat=0.2)
    brass = M.metal("CS_Brass", "#c9a54a", rough=0.3)
    out = []
    for i, y in enumerate((3.4, 3.95)):
        out.append(G.box("filing", (0.5, 0.52, 1.32), loc=(X0 + 0.28, y, 0.66), mat=steel, collection=coll,
                         bevel_w=0.01))
        for k in range(4):
            out.append(G.box("filing_pull", (0.02, 0.1, 0.02), loc=(X0 + 0.54, y, 0.22 + k * 0.32), mat=brass,
                             collection=coll))
    return out


def _wall_dressing(coll, sign, sign_mat):
    out = []
    board = M.paint("CS_SignBoard", "#1f2b26", rough=0.4, coat=0.4)
    out.append(G.box("wall_sign", (3.1, 0.04, 0.42), loc=(1.25, Y1 - 0.03, 2.62), mat=board, collection=coll,
                     bevel_w=0.01))
    t = D.text_obj("wall_sign_text", sign, coll, 0.2, sign_mat, 0.01)
    t.matrix_world = Matrix.Translation((1.25, Y1 - 0.06, 2.62)) @ Matrix.Rotation(math.radians(90), 4, "X")
    bpy.context.view_layer.update()
    if t.dimensions.x > 2.9:
        s = 2.9 / t.dimensions.x
        t.scale = (s, s, 1)
    out.append(t)
    frame = M.wood("CS_FrameWood", "#3a2418", 0.4)
    cert = M.paint("CS_Certificate", "#efe4c6", rough=0.8)
    out.append(G.box("cert_frame", (0.62, 0.03, 0.46), loc=(1.3, Y1 - 0.03, 1.72), mat=frame, collection=coll))
    out.append(G.box("cert", (0.52, 0.03, 0.36), loc=(1.3, Y1 - 0.045, 1.72), mat=cert, collection=coll))
    # wall clock on the right wall
    out.append(G.cylinder("clock", 0.2, 0.05, loc=(X1 - 0.03, 2.2, 2.3), mat=frame, collection=coll,
                          rot=(0, math.radians(90), 0)))
    out.append(G.cylinder("clock_face", 0.17, 0.05, loc=(X1 - 0.04, 2.2, 2.3), mat=cert, collection=coll,
                          rot=(0, math.radians(90), 0)))
    # plant and rug
    out.append(D.planter(coll, (-2.85, 4.6, 0), 0, w=0.55))
    rug = G.box("rug", (2.2, 1.6, 0.01), loc=(DESK.x, DESK.y + 0.1, 0.005),
                mat=M.fabric("CS_Rug", "#7a2f2a", weave=200, sheen=0.1), collection=coll)
    out.append(rug)
    return out


def _chalkboard(coll):
    frame = M.wood("CS_BoardFrame", "#5a3a24", 0.5)
    slate = M.paint("CS_Slate", "#26302b", rough=0.85, var=0.08)
    chalk = M.paint("CS_Chalk", "#e8e6df", rough=0.95)
    cx, cz = 0.95, 1.7
    out = [G.box("board_frame", (2.3, 0.05, 1.5), loc=(cx, Y1 - 0.04, cz), mat=frame, collection=coll, bevel_w=0.01),
           G.box("board", (2.16, 0.05, 1.36), loc=(cx, Y1 - 0.055, cz), mat=slate, collection=coll)]
    # bar chart: coupons needed (tall) vs coupons that exist (a sliver)
    base = cz - 0.45
    out.append(G.box("chalk_axis", (1.7, 0.01, 0.02), loc=(cx, Y1 - 0.085, base), mat=chalk, collection=coll))
    out.append(G.box("chalk_bar_needed", (0.42, 0.01, 0.85), loc=(cx - 0.45, Y1 - 0.085, base + 0.43), mat=chalk,
                     collection=coll))
    out.append(G.box("chalk_bar_exist", (0.42, 0.01, 0.025), loc=(cx + 0.45, Y1 - 0.085, base + 0.015), mat=chalk,
                     collection=coll))
    for body, x, z, size in (("NEEDED", cx - 0.45, base - 0.12, 0.1), ("THAT EXIST", cx + 0.45,
                                                                                base - 0.12, 0.1)):
        t = D.text_obj("chalk_text", body, coll, size, chalk, 0.0)
        t.matrix_world = Matrix.Translation((x, Y1 - 0.09, z)) @ Matrix.Rotation(math.radians(90), 4, "X")
        out.append(t)
    t = D.text_obj("chalk_title", "COUPONS", coll, 0.13, chalk, 0.0)
    t.matrix_world = Matrix.Translation((cx, Y1 - 0.09, cz + 0.55)) @ Matrix.Rotation(math.radians(90), 4, "X")
    out.append(t)
    tray = G.box("chalk_tray", (2.2, 0.08, 0.03), loc=(cx, Y1 - 0.08, cz - 0.66), mat=frame, collection=coll)
    out.append(tray)
    return out


def _newsroom_desks(coll):
    wood = M.wood("CS_DeskWood", "#5a3522", 0.4)
    metal = M.paint("CS_TypeBlack", "#18161a", rough=0.35, coat=0.4)
    keys = M.paint("CS_TypeKeys", "#e8e2d2", rough=0.5)
    pap = M.paint("CS_Papers", "#f1ead8", rough=0.8)
    out = []
    for x, y in ((-2.4, 4.1), (2.0, 2.4), (2.2, 4.1)):
        out.append(G.box("news_desk", (1.2, 0.7, 0.05), loc=(x, y, 0.76), mat=wood, collection=coll, bevel_w=0.006))
        out.append(G.box("news_desk_base", (1.1, 0.6, 0.72), loc=(x, y, 0.37), mat=wood, collection=coll))
        out.append(G.box("typewriter", (0.36, 0.3, 0.12), loc=(x, y, 0.85), mat=metal, collection=coll, bevel_w=0.02))
        out.append(G.box("typewriter_keys", (0.3, 0.12, 0.02), loc=(x, y - 0.1, 0.91), mat=keys, collection=coll))
        out.append(G.box("typewriter_sheet", (0.2, 0.01, 0.24), loc=(x, y + 0.08, 1.0), mat=pap, collection=coll,
                         rot=(math.radians(-12), 0, 0)))
    return out


def office(coll, lighting="interior_warm", dressing=None, kind="ponzi_office"):
    dressing = dressing or {}
    gold = M.metal("CS_GoldLeaf", "#d4ae52", rough=0.25)
    if kind == "newsroom":
        built = _shell(coll, M.stucco("CS_NewsWall", "#b9c2b0"), M.wood("CS_Wainscot", "#4a3324", 0.45), "news")
        built += _pendants(coll, [(-1.9, 2.2), (2.4, 2.2)])
        built += _chalkboard(coll)
        built += _newsroom_desks(coll)
        sign = D.text_obj("news_sign", "THE BOSTON POST", coll, 0.22, gold, 0.01)
        sign.matrix_world = Matrix.Translation((0.95, Y1 - 0.05, 2.85)) @ Matrix.Rotation(math.radians(90), 4, "X")
        built.append(sign)
        built += _filing(coll)
        marks = {"board": Vector((-0.55, 4.2, 0)), "A": Vector((-0.6, 3.2, 0)), "B": Vector((1.0, 2.0, 0)),
                 "C": Vector((-1.5, 1.6, 0)), "far": Vector((2.0, 3.4, 0))}
        props = {"notebook": Vector((2.0, 2.2, 0.79)), "newspaper": Vector((-2.4, 3.9, 0.79))}
        return {"objects": built, "marks": marks, "props": props}
    built = _shell(coll, M.stucco("CS_OfficeWall", "#d9c6a0"), M.wood("CS_Wainscot", "#4a2f20", 0.45), "office")
    built += _pendants(coll, [(-1.6, 2.4), (1.3, 3.0)])
    built += _counter(coll)
    built += _desk(coll, dressing)
    built += _cash_piles(coll, dressing.get("cash"))
    if dressing.get("placard", True):
        built += _placard(coll, dressing.get("placard_at", (2.7, 3.55)))
    built += _filing(coll)
    built += _wall_dressing(coll, "SECURITIES EXCHANGE CO.", gold)
    marks = {
        "desk_behind": Vector((DESK.x, DESK.y + 0.62, 0)),     # Ponzi's spot behind the desk
        "desk_front": Vector((DESK.x - 0.1, DESK.y - 0.85, 0)),
        "counter_behind": Vector((-0.85, 2.55, 0)),
        "counter_front": Vector((-0.85, 1.3, 0)),
        "A": Vector((0.2, 1.6, 0)), "B": Vector((-0.6, 1.4, 0)), "C": Vector((1.0, 1.2, 0)), "far": Vector((2.2, 1.0, 0)),
    }
    props = {
        "coupon": Vector((DESK.x - 0.05, DESK.y - 0.15, DESK_H + 0.006)),
        "stamp": Vector((DESK.x + 0.07, DESK.y - 0.16, DESK_H + 0.006)),
        "newspaper": Vector((DESK.x, DESK.y - 0.05, DESK_H + 0.006)),
        "cash_stack": Vector((-0.85, 2.0, 0.91)),
        "coins": Vector((-0.85, 1.95, 0.91)),
        "notebook": Vector((DESK.x + 0.3, DESK.y, DESK_H + 0.006)),
    }
    if dressing.get("drawer_open"):
        props["coupon"] = Vector((DESK.x, DESK.y - DESK_D / 2 - 0.2, DESK_H - 0.14))
    return {"objects": built, "marks": marks, "props": props}
