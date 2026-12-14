"""Modular architecture kit (bpy): facades with real window recesses, shopfronts, ground.

Facades are built in facade-local coordinates: x along the frontage (0..width), y into the
building (the street face is y=0, normal -Y), z up. Each facade becomes a few objects (one
per material family) placed by a matrix, so brick and stucco patterns run continuously across
the whole frontage.
"""
import math
import random

import bpy
from mathutils import Matrix, Vector

from .. import geometry as G
from . import materials as M

WALL_D = 0.35      # wall thickness
REVEAL = 0.17      # window set back from the face


class Facade:
    def __init__(self, name, coll, origin, yaw_deg, width, floors, floor_h=3.1, ground_h=4.0, seed=1):
        self.name, self.coll, self.width = name, coll, width
        self.floors, self.floor_h, self.ground_h = floors, floor_h, ground_h
        self.height = ground_h + floors * floor_h
        self.mx = Matrix.Translation(origin) @ Matrix.Rotation(math.radians(yaw_deg), 4, "Z")
        self.rng = random.Random(seed)
        self.parts = {}  # family -> MeshBuilder

    def mb(self, family):
        return self.parts.setdefault(family, G.MeshBuilder())

    def box(self, family, x0, x1, y0, y1, z0, z1, mat=0):
        v, f = G.box_geo(x0, x1, y0, y1, z0, z1)
        self.mb(family).add(v, f, None, mat)

    def pane(self, family, x0, x1, y, z0, z1, mat=0):
        v, f = G.quad_geo(x0, x1, y, z0, z1)
        self.mb(family).add(v, f, None, mat)

    # ------------------------------------------------------------------ walls
    def wall_with_openings(self, z0, z1, openings, family="wall"):
        """Solid wall band z0..z1 with rectangular openings [(x0, x1, oz0, oz1), ...]."""
        xs = sorted({0.0, self.width} | {o[0] for o in openings} | {o[1] for o in openings})
        zs = sorted({z0, z1} | {o[2] for o in openings} | {o[3] for o in openings})
        for xa, xb in zip(xs, xs[1:]):
            for za, zb in zip(zs, zs[1:]):
                cx, cz = (xa + xb) / 2, (za + zb) / 2
                if any(o[0] < cx < o[1] and o[2] < cz < o[3] for o in openings):
                    continue
                self.box(family, xa, xb, 0, WALL_D, za, zb)

    def window(self, x0, x1, z0, z1, style):
        """Recessed window: frame, mullions, glass, stone sill and lintel, optional extras."""
        fw = 0.055
        y = REVEAL
        fam = "frame"
        self.box(fam, x0, x1, y, y + 0.07, z0, z0 + fw)
        self.box(fam, x0, x1, y, y + 0.07, z1 - fw, z1)
        self.box(fam, x0, x0 + fw, y, y + 0.07, z0, z1)
        self.box(fam, x1 - fw, x1, y, y + 0.07, z0, z1)
        mid_x, tz = (x0 + x1) / 2, z0 + (z1 - z0) * 0.68
        self.box(fam, mid_x - 0.022, mid_x + 0.022, y + 0.01, y + 0.06, z0, z1)
        self.box(fam, x0, x1, y + 0.01, y + 0.06, tz - 0.022, tz + 0.022)
        self.pane("glass", x0 + fw, x1 - fw, y + 0.035, z0 + fw, z1 - fw)
        # stone sill (projects, drips) and lintel
        self.box("stone", x0 - 0.07, x1 + 0.07, -0.06, REVEAL + 0.02, z0 - 0.07, z0)
        self.box("stone", x0 - 0.1, x1 + 0.1, -0.025, 0.02, z1, z1 + 0.2)
        if style.get("curtains") and self.rng.random() < 0.55:
            side = self.rng.choice((-1, 1))
            cw = (x1 - x0) * self.rng.uniform(0.25, 0.45)
            cx0, cx1 = (x0 + 0.06, x0 + 0.06 + cw) if side < 0 else (x1 - 0.06 - cw, x1 - 0.06)
            # just in front of the pane: the pane shader fakes the room, so this reads as inside
            self.box("curtain", cx0, cx1, y + 0.012, y + 0.028, z0 + 0.06, z1 - 0.06,
                     mat=self.rng.randrange(2))
        if style.get("shutters"):
            sw = (x1 - x0) / 2 + 0.03
            for sx0, sx1 in ((x0 - sw - 0.02, x0 - 0.02), (x1 + 0.02, x1 + sw + 0.02)):
                self.box("shutter", sx0, sx1, -0.05, -0.01, z0, z1)
                n = int((z1 - z0) / 0.07)
                for i in range(n):  # louvres
                    zz = z0 + 0.06 + i * (z1 - z0 - 0.12) / n
                    self.box("shutter", sx0 + 0.05, sx1 - 0.05, -0.07, -0.05, zz, zz + 0.03)
        if style.get("flower_boxes") and self.rng.random() < 0.4:
            self.box("planter", x0 - 0.02, x1 + 0.02, -0.26, -0.06, z0 - 0.3, z0 - 0.07)
            for i in range(int((x1 - x0) / 0.12)):
                cx = x0 + 0.06 + i * 0.12
                self.parts.setdefault("blooms", []).append((cx, -0.16, z0 - 0.05))

    def balcony(self, x0, x1, z):
        self.box("stone", x0, x1, -0.85, 0.0, z - 0.14, z)
        for i in range(int((x1 - x0) / 0.12) + 1):
            xx = x0 + 0.06 + i * (x1 - x0 - 0.12) / int((x1 - x0) / 0.12)
            self.box("iron", xx - 0.012, xx + 0.012, -0.8, -0.776, z, z + 0.95)
        self.box("iron", x0, x1, -0.82, -0.76, z + 0.93, z + 0.98)
        for yy in (-0.8,):
            for xx in (x0 + 0.02, x1 - 0.06):
                self.box("iron", xx, xx + 0.04, -0.8, 0.0, z + 0.93, z + 0.98)

    def cornice(self, z):
        self.box("stone", -0.05, self.width + 0.05, -0.12, WALL_D, z, z + 0.18)
        self.box("stone", -0.12, self.width + 0.12, -0.32, WALL_D, z + 0.18, z + 0.3)
        self.box("stone", -0.16, self.width + 0.16, -0.42, WALL_D, z + 0.3, z + 0.42)
        for i in range(int(self.width / 0.45)):  # dentils
            xx = 0.1 + i * 0.45
            self.box("stone", xx, xx + 0.16, -0.22, -0.12, z + 0.06, z + 0.18)
        # parapet + roof slab
        self.box("wall", 0, self.width, 0, WALL_D, z + 0.42, z + 1.0)
        self.box("roof", 0, self.width, WALL_D, 8.0, z + 0.3, z + 0.4)

    def string_course(self, z):
        self.box("stone", -0.04, self.width + 0.04, -0.08, WALL_D, z, z + 0.22)

    def downpipe(self, x):
        self.parts.setdefault("pipes", []).append(x)

    # ------------------------------------------------------------------ upper floors
    def upper_floors(self, bay_w, win_w, win_h, sill, style, balcony_floors=()):
        nb = int(self.width // bay_w)
        pad = (self.width - nb * bay_w) / 2
        for fl in range(self.floors):
            z = self.ground_h + fl * self.floor_h
            ops = []
            for b in range(nb):
                cx = pad + (b + 0.5) * bay_w
                ops.append((cx - win_w / 2, cx + win_w / 2, z + sill, z + sill + win_h))
            self.wall_with_openings(z, z + self.floor_h, ops)
            for o in ops:
                self.window(*o, style)
            if fl in balcony_floors:
                for o in ops[1::2]:
                    self.balcony(o[0] - 0.25, o[1] + 0.25, o[2] - 0.02)

    # ------------------------------------------------------------------ build
    def finish(self, mats):
        """mats: family -> [materials]. Returns the created objects."""
        out = []
        for fam, mb in self.parts.items():
            if not isinstance(mb, G.MeshBuilder):
                continue
            ob = mb.object(f"{self.name}_{fam}", mats[fam], self.coll, smooth=False)
            ob.matrix_world = self.mx
            if fam in ("wall", "stone", "frame", "shopfront", "shutter", "planter", "iron", "trim"):
                G.bevel(ob, 0.012 if fam in ("wall", "stone") else 0.006, 2, 40)
            if fam == "glass":
                G.uv_unit_quads(ob, 0)
            out.append(ob)
        for x in self.parts.get("pipes", []):
            p = G.cylinder(f"{self.name}_downpipe", 0.045, self.height, mat=mats["pipe"][0],
                           collection=self.coll, sides=16)
            p.matrix_world = self.mx @ Matrix.Translation((x, -0.07, self.height / 2))
            out.append(p)
        blooms = self.parts.get("blooms", [])
        if blooms:
            mb = G.MeshBuilder()
            for (x, y, z) in blooms:
                for k in range(3):
                    s = 0.035 + self.rng.random() * 0.02
                    dx, dy = self.rng.uniform(-0.04, 0.04), self.rng.uniform(-0.05, 0.05)
                    v, f = G.box_geo(x + dx - s, x + dx + s, y + dy - s, y + dy + s, z, z + 2 * s)
                    mb.add(v, f, None, self.rng.randrange(len(mats["blooms"])))
            ob = mb.object(f"{self.name}_blooms", mats["blooms"], self.coll)
            ob.matrix_world = self.mx
            G.subsurf(ob, 1, 2)
            out.append(ob)
        return out


def facade_materials(wall, trim="cream", frame="white", shutter=None, curtains=("cream", "plum")):
    return {
        "wall": [wall], "stone": [M.stucco("CS_Stone_" + trim, trim)],
        "frame": [M.paint("CS_Frame_" + frame, frame, rough=0.45, var=0.03)],
        "glass": [M.glass_window("CS_WindowGlass")],
        "curtain": [M.fabric("CS_Curtain_" + c, c, weave=700, fold_scale=14) for c in curtains],
        "shutter": [M.paint("CS_Shutter_" + (shutter or "teal"), shutter or "teal", rough=0.55, var=0.08)],
        "planter": [M.wood("CS_Planter", "#6d4a33")],
        "blooms": [M.foliage("CS_Bloom_r", "#c84a4f"), M.foliage("CS_Bloom_y", "#e8c24a"),
                   M.foliage("CS_Leaf", "leaf")],
        "iron": [M.metal("CS_Iron", "#24282b", rough=0.5)],
        "roof": [M.paint("CS_Roof", "#5a5856", rough=0.9)],
        "pipe": [M.metal("CS_Pipe", "#3a3f3c", rough=0.45)],
        "shopfront": [M.paint("CS_Shopfront", "teal", rough=0.38, var=0.04, coat=0.3)],
        "shopglass": [M.clear_glass("CS_ShopGlass")],
        "brass": [M.metal("CS_Brass", "#b8935a", rough=0.28)],
        "sign": [M.paint("CS_SignBoard", "#1f3b3d", rough=0.4, var=0.03)],
        "letters": [M.paint("CS_Gilt", "#d8b46a", rough=0.3, metallic=1.0, var=0.0)],
        "trim": [M.paint("CS_DoorPaint", "#7a2f2a", rough=0.42, var=0.05, coat=0.2)],
    }
