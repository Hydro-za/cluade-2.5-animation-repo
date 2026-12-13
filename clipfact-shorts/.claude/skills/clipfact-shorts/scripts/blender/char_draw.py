"""Draw a ClipFact 2D character as separate cut-out part images (PNG with alpha) from a character YAML.

Pure Python + cairo (pip install pycairo pyyaml pillow; cairocffi also works where a cairo DLL is installed).
No Blender needed, so the same parts feed the Blender cut-out rig (cfb_char.py) and the three.js engine. Every
drawing decision is deterministic (seeded from the character id): the same YAML always gives the same pixels.

Design (reference-repo/agent-reports/character-artist/report.md, all sizes / head width W):
  near-white round head (H/W ~0.97), variable ink ring 0.04 W lit side -> 0.075 W shadow side, no ears/nose,
  solid ink-oval eyes 0.29 W apart at mid-head, tapered ink brows, bean torso 0.62 W with gradient + lit rim,
  limbs = single wobbly ink strokes (arms 0.05 W, legs 0.055 W), ink-dot hands r 0.045 W, small ink-oval feet.

Output folder (default <yaml dir>/parts/):
    head.png torso.png upper_arm_{near,far}.png fore_arm_{near,far}.png thigh_{near,far}.png shin_{near,far}.png
    eyes_atlas.png (4x2)  mouth_atlas.png (4x3)  rig.json (pivots, part sizes in metres, atlas layout)
    turnaround.png (model sheet for continuity checks)

YAML keys: id, name, height_m, head_ratio, head_hw, build (normal|stocky), leg_hh, ink, skin, seed,
    outfit{top (garment colour), top_style shirt|vest|coat|coat_open|suit|hoodie|dress|overalls|apron|uniform,
      pattern none|plaid|stripes|pinstripe|polka, shirt (colour under vest/suit/overalls), bottom, accent,
      accessory none|tie|bowtie|neckerchief|scarf|glasses,
      hat none|hat_top|hat_round|hat_cap|hat_cowboy|hat_newsboy|hat_hard|hat_straw, hat_color, hat_pattern none|stripes,
      extras [suspenders, flower, moustache, glasses, badge, belt, pens]},
    hair{style short|tuft|bun|long|bald, color},
    art{<part>: png} (owner's own drawings replace drawn parts), face (false: hide drawn eyes/mouth)

Usage: python char_draw.py <character.yaml> [--out DIR] [--ppm 1100]
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import zlib
from pathlib import Path

try:
    import cairocffi as cairo
except (ImportError, OSError):          # no libcairo DLL (Windows): pycairo ships its own
    import cairo
import yaml

EYES = ["open", "blink", "wide", "happy", "angry", "sad", "side", "squint"]                      # 4x2 atlas
MOUTHS = ["A", "B", "C", "D", "E", "F", "G", "H", "X", "smile", "frown", "grin"]                  # 4x3 atlas (Rhubarb A-H,X)
TAU = 2 * math.pi


def hexrgb(h: str):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def shade(c, k):
    """k<1 darker, k>1 lighter (towards white)."""
    if k <= 1:
        return tuple(x * k for x in c)
    return tuple(x + (1 - x) * (k - 1) for x in c)


class Part:
    """A transparent canvas measured in metres, origin at the part's pivot (y up)."""

    def __init__(self, name, w_m, h_m, pivot_x_m, pivot_y_m, ppm):
        self.name, self.ppm = name, ppm
        self.w, self.h = w_m, h_m
        self.px, self.py = pivot_x_m, pivot_y_m             # pivot measured from the bottom-left corner
        self.W, self.H = max(4, int(round(w_m * ppm))), max(4, int(round(h_m * ppm)))
        self.surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, self.W, self.H)
        ctx = cairo.Context(self.surf)
        ctx.translate(pivot_x_m * ppm, self.H - pivot_y_m * ppm)
        ctx.scale(ppm, -ppm)                                # now 1 unit = 1 m, y up, origin at pivot
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        self.ctx = ctx

    def save(self, folder: Path):
        self.surf.write_to_png(str(folder / f"{self.name}.png"))
        return {"file": f"{self.name}.png", "w": self.w, "h": self.h, "pivot": [self.px, self.py]}


def arc_pts(x0, x1, y_end, y_mid, n=9):
    """Parabola through (x0, y_end), (mid, y_mid), (x1, y_end): smooth curves for smiles and happy eyes."""
    return [(x0 + (x1 - x0) * i / (n - 1), y_end + (y_mid - y_end) * (1 - (2 * i / (n - 1) - 1) ** 2)) for i in range(n)]


def fill_stroke(ctx, fill, ink, lw):
    ctx.set_source_rgb(*fill)
    ctx.fill_preserve()
    ctx.set_source_rgb(*ink)
    ctx.set_line_width(lw)
    ctx.stroke()


def ellipse(c, cx, cy, rx, ry):
    c.save(); c.translate(cx, cy); c.scale(max(rx, 1e-5), max(ry, 1e-5)); c.arc(0, 0, 1, 0, TAU); c.restore()


class Designer:
    def __init__(self, spec: dict, ppm: int):
        self.s, self.ppm = spec, ppm
        g = lambda k, d: spec.get(k, d)
        stocky = g("build", "normal") == "stocky"
        self.H = float(g("height_m", 1.45 if stocky else 1.65))
        self.ratio = float(g("head_ratio", 3.0 if stocky else 3.5))       # 3.5 heads: head no longer dwarfs the body
        self.hh = self.H / self.ratio                                   # head height
        self.hw = self.hh / float(g("head_hw", 0.90))                   # refs: head ~1.1x wider than tall
        W, hh = self.hw, self.hh
        self.ink = hexrgb(g("ink", "#33222a"))                          # warm plum-brown, never black
        self.skin = hexrgb(g("skin", "#fcfbf9"))                        # refs: pure white face, brightest shape on screen
        o = g("outfit", {})
        self.top = hexrgb(o.get("top", "#5fcdb8"))
        self.top_style = o.get("top_style", "shirt")
        self.bottom = hexrgb(o.get("bottom", "#3d4a7a"))
        self.accent = hexrgb(o.get("accent", "#e8b04a"))
        self.accessory = o.get("accessory", "none")
        self.hat = o.get("hat", self.accessory if self.accessory.startswith("hat_") else "none")   # hat + neckwear together (refs)
        self.shirt = hexrgb(o.get("shirt", "#f3eee6"))                      # shirt under a vest / coat
        self.extras = set(o.get("extras", []))                             # suspenders, flower, moustache, glasses, badge, belt, pens
        self.pattern = o.get("pattern", "none")
        self.hat_color = hexrgb(o["hat_color"]) if o.get("hat_color") else None
        self.hat_pattern = o.get("hat_pattern", "none")
        hair = g("hair", {})
        self.hair_style = hair.get("style", "short")
        self.hair = hexrgb(hair.get("color", "#ae5e3d"))
        self.seed = int(g("seed", zlib.crc32(str(g("id", "char")).encode())))
        self.lw = W * 0.028                                             # base ink: reads at phone size without dominating
        self.arm_w = W * float(g("arm_w", 0.05))
        self.leg_w = W * float(g("leg_w", 0.045))
        self.wobble = W * 0.007                                         # hand-drawn stroke wobble
        neck = self.H - hh * 0.90                                       # chin overlaps the bean top
        hip = hh * float(g("leg_hh", 1.0 if stocky else 1.45))    # refs: legs 1.2-1.5 head heights
        self.bean_top = neck - hip + hh * 0.06                          # bean measured from the hip pivot
        self.bean_bot = -hh * (0.30 if self.top_style in ("coat", "dress") else 0.16)
        self.bean_w = W * float(g("torso_w", 0.74 if stocky else 0.60))   # refs: torso ~0.6 head width, head overhangs a lot
        arm = hh * (0.42 if stocky else 0.52)
        self.j = {"hip_z": hip, "knee_z": hip * 0.5, "neck_z": neck, "shoulder_z": neck - hh * 0.25,
                  "shoulder_x": self.bean_w * 0.47, "hip_x": self.bean_w * 0.22, "upper_arm": arm, "fore_arm": arm}

    # ---------------------------------------------------------------- helpers
    def _rng_phase(self, key):
        return (zlib.crc32(f"{self.seed}:{key}".encode()) % 6283) / 1000.0

    def stroke_line(self, c, a, b, width, key, color=None):
        """Single ink stroke a->b with seeded hand wobble that is zero at both ends (joints stay aligned)."""
        ph = self._rng_phase(key)
        (ax, ay), (bx, by) = a, b
        L = math.hypot(bx - ax, by - ay) or 1e-6
        nx, ny = -(by - ay) / L, (bx - ax) / L
        c.new_path()
        for i in range(17):
            t = i / 16
            off = self.wobble * math.sin(math.pi * t) * math.sin(ph + t * 4.0)
            c.line_to(ax + (bx - ax) * t + nx * off, ay + (by - ay) * t + ny * off)
        c.set_source_rgb(*(color or self.ink)); c.set_line_width(width); c.stroke()

    def taper(self, c, pts, w0, w1, color=None):
        """Filled tapered stroke through pts (brows, part lines): w0 at the start -> w1 at the end."""
        n = len(pts)
        left, right = [], []
        for i, (x, y) in enumerate(pts):
            x0, y0 = pts[max(0, i - 1)]; x1, y1 = pts[min(n - 1, i + 1)]
            L = math.hypot(x1 - x0, y1 - y0) or 1e-6
            nx, ny = -(y1 - y0) / L, (x1 - x0) / L
            w = (w0 + (w1 - w0) * i / (n - 1)) / 2
            left.append((x + nx * w, y + ny * w)); right.append((x - nx * w, y - ny * w))
        c.new_path(); c.move_to(*left[0])
        for p in left[1:] + right[::-1]:
            c.line_to(*p)
        c.close_path(); c.set_source_rgb(*(color or self.ink)); c.fill()
        for (x, y), w in ((pts[0], w0), (pts[-1], w1)):                 # round caps
            c.new_path(); c.arc(x, y, w / 2, 0, TAU); c.fill()

    def head_path(self, c, grow=0.0, dx=0.0, dy=0.0):
        hh, W = self.hh, self.hw
        ellipse(c, dx, hh * 0.5 + dy, W / 2 + grow, hh / 2 + grow)

    def bean_path(self, c, grow=0.0):
        """Capsule torso: narrower shoulders, widest at ~60 % down, round bottom."""
        t, b, w = self.bean_top + grow, self.bean_bot - grow, self.bean_w / 2 + grow
        wt = w * 0.84                                                     # refs: sack, narrower under the chin
        L = t - b
        c.new_path()
        c.move_to(0, t)
        c.curve_to(wt * 0.7, t, wt, t - L * 0.05, wt, t - L * 0.20)
        c.curve_to(wt * 1.04, t - L * 0.50, w * 1.02, b + L * 0.30, w, b + L * 0.20)
        c.curve_to(w * 0.98, b + L * 0.02, w * 0.60, b, 0, b)
        c.curve_to(-w * 0.60, b, -w * 0.98, b + L * 0.02, -w, b + L * 0.20)
        c.curve_to(-w * 1.02, b + L * 0.30, -wt * 1.04, t - L * 0.50, -wt, t - L * 0.20)
        c.curve_to(-wt, t - L * 0.05, -wt * 0.7, t, 0, t)
        c.close_path()

    # ---------------------------------------------------------------- head with hair, no face
    def head(self):
        hh, W = self.hh, self.hw
        p = Part("head", W * 1.9, hh * 1.75, W * 0.95, hh * 0.15, self.ppm)    # pivot = neck (chin)
        c = p.ctx
        if self.hair_style == "long":                                     # back hair sits behind the face
            c.new_path()
            c.move_to(-W * 0.54, hh * 0.05)
            c.curve_to(-W * 0.62, hh * 1.10, W * 0.62, hh * 1.10, W * 0.54, hh * 0.05)
            c.curve_to(W * 0.30, -hh * 0.04, -W * 0.30, -hh * 0.04, -W * 0.54, hh * 0.05)
            c.close_path(); fill_stroke(c, shade(self.hair, 0.85), self.ink, self.lw)
        # variable-width ink: bigger ink disc pushed to the shadow side (down-right) under the skin disc
        if self.hair_style == "long":
            self._hair_back(c)
        thin, thick = W * 0.024, W * 0.052                                # brush ring, ~2.5 % lit side -> ~5 % shadow side
        d = (thick - thin) / 2 / math.sqrt(2)
        self.head_path(c, grow=(thin + thick) / 2, dx=d, dy=-d)
        c.set_source_rgb(*self.ink); c.fill()
        self.head_path(c)
        g = cairo.RadialGradient(-W * 0.16, hh * 0.64, 0, -W * 0.16, hh * 0.64, W * 0.66)
        cool = (0.84, 0.84, 0.93)                                         # refs: cool violet crescent #d5d6ee away from the key
        g.add_color_stop_rgb(0.0, *self.skin)
        g.add_color_stop_rgb(0.70, *self.skin)
        g.add_color_stop_rgb(1.0, *[a * 0.35 + b * 0.65 for a, b in zip(self.skin, cool)])
        c.set_source(g); c.fill()
        self._side_hair(c)
        self._hair(c)
        self._accessory_head(c)
        return p

    def _side_hair(self, c):
        """Refs: hair shows as a patch inside the head ring on each upper side, below the hat brim / fringe."""
        hh, W, st = self.hh, self.hw, self.hair_style
        if st == "bald":
            return
        c.save()
        self.head_path(c); c.clip()
        for sx in (-1, 1):
            c.new_path()
            c.move_to(sx * W * 0.62, hh * 0.92)
            c.line_to(sx * W * 0.30, hh * 0.92)
            c.curve_to(sx * W * 0.32, hh * 0.78, sx * W * 0.38, hh * 0.66, sx * W * 0.47, hh * 0.56)
            c.curve_to(sx * W * 0.52, hh * 0.54, sx * W * 0.58, hh * 0.56, sx * W * 0.62, hh * 0.60)
            c.close_path()
            c.set_source_rgb(*self.hair); c.fill_preserve()
            c.set_source_rgb(*self.ink); c.set_line_width(self.lw * 0.45); c.stroke()
        c.restore()

    def _hair_back(self, c):
        hh, W, st = self.hh, self.hw, self.hair_style
        if st == "long":
            c.new_path()
            c.move_to(-W * 0.54, hh * 0.05)
            c.curve_to(-W * 0.62, hh * 1.10, W * 0.62, hh * 1.10, W * 0.54, hh * 0.05)
            c.curve_to(W * 0.30, -hh * 0.04, -W * 0.30, -hh * 0.04, -W * 0.54, hh * 0.05)
            c.close_path(); fill_stroke(c, shade(self.hair, 0.85), self.ink, self.lw)

    def _hair(self, c):
        hh, W, st = self.hh, self.hw, self.hair_style
        if st == "bald" or self.hat != "none":
            return                                                        # hat covers the top; side tufts already drawn
        if st == "bun":
            c.new_path(); c.arc(W * 0.02, hh * 1.06, hh * 0.15, 0, TAU)
            fill_stroke(c, self.hair, self.ink, self.lw * 0.8)
        c.save()
        self.head_path(c); c.clip()                                       # thin fringe over the top ~18 %, inside the ring
        c.new_path()
        c.move_to(-W * 0.7, hh * 0.80)
        c.curve_to(-W * 0.30, hh * 0.90, -W * 0.10, hh * 0.84, W * 0.05, hh * 0.88)
        c.curve_to(W * 0.25, hh * 0.80, W * 0.45, hh * 0.86, W * 0.7, hh * 0.78)
        c.line_to(W * 0.7, hh * 1.3); c.line_to(-W * 0.7, hh * 1.3); c.close_path()
        c.set_source_rgb(*self.hair); c.fill_preserve()
        c.set_source_rgb(*self.ink); c.set_line_width(self.lw * 0.6); c.stroke()
        c.restore()
        if st == "tuft":
            c.new_path(); c.move_to(W * 0.02, hh * 1.0)
            c.curve_to(W * 0.0, hh * 1.14, W * 0.16, hh * 1.18, W * 0.20, hh * 1.08)
            c.curve_to(W * 0.16, hh * 1.06, W * 0.12, hh * 1.03, W * 0.14, hh * 0.98)
            c.close_path(); fill_stroke(c, self.hair, self.ink, self.lw * 0.7)

    def _accessory_head(self, c):
        hh, W, a = self.hh, self.hw, self.accessory
        if "moustache" in self.extras:                                    # filled shape above the mouth (refs)
            y = hh * 0.37
            c.new_path(); c.move_to(W * 0.03, y + hh * 0.03)
            c.curve_to(W * 0.10, y + hh * 0.06, W * 0.20, y + hh * 0.02, W * 0.22, y - hh * 0.05)
            c.curve_to(W * 0.14, y - hh * 0.02, W * 0.08, y - hh * 0.03, W * 0.03, y)
            c.curve_to(-W * 0.02, y - hh * 0.03, -W * 0.08, y - hh * 0.02, -W * 0.16, y - hh * 0.05)
            c.curve_to(-W * 0.14, y + hh * 0.02, -W * 0.04, y + hh * 0.06, W * 0.03, y + hh * 0.03)
            c.close_path(); c.set_source_rgb(*shade(self.hair, 0.7) if self.hair_style != "bald" else self.ink); c.fill()
        if a == "glasses" or "glasses" in self.extras:
            for sx in (-1, 1):
                c.new_path(); c.arc(sx * W * 0.128, hh * 0.52, W * 0.085, 0, TAU)
                c.set_source_rgba(1, 1, 1, 0.25); c.fill_preserve()
                c.set_source_rgb(*self.ink); c.set_line_width(W * 0.02); c.stroke()
            c.new_path(); c.move_to(-W * 0.043, hh * 0.53); c.line_to(W * 0.043, hh * 0.53); c.stroke()
        a = self.hat
        if not a.startswith("hat_"):
            return
        col = self.hat_color or (self.accent if a in ("hat_cap", "hat_newsboy") else
                                 (0.98, 0.72, 0.13) if a == "hat_hard" else (0.93, 0.83, 0.55) if a == "hat_straw" else shade(self.bottom, 0.8))
        seat = hh * {"hat_cap": 0.72, "hat_newsboy": 0.74, "hat_hard": 0.76}.get(a, 0.82)   # refs: hats perch, cover the top 15-30 %
        c.new_path()
        if a == "hat_newsboy":                                            # puffy flat cap, optional stripes, short bill
            c.move_to(-W * 0.50, seat)
            c.curve_to(-W * 0.60, seat + hh * 0.30, W * 0.55, seat + hh * 0.42, W * 0.52, seat)
            c.close_path(); c.set_source_rgb(*col); c.fill_preserve()
            if self.hat_pattern == "stripes":
                c.save(); c.clip_preserve()
                c.set_source_rgb(*shade(col, 0.55)); c.set_line_width(W * 0.035)
                for i in range(-6, 7):
                    c.new_path(); c.move_to(i * W * 0.085, seat - hh * 0.1); c.line_to(i * W * 0.085 + W * 0.05, seat + hh * 0.5); c.stroke()
                c.restore()
            c.set_source_rgb(*self.ink); c.set_line_width(self.lw * 0.8); c.stroke()
            c.new_path(); c.move_to(-W * 0.10, seat + hh * 0.30); c.line_to(W * 0.05, seat + hh * 0.33); c.set_line_width(self.lw * 0.5); c.stroke()
            c.new_path(); c.move_to(-W * 0.46, seat + hh * 0.01); c.curve_to(-W * 0.2, seat - hh * 0.07, W * 0.25, seat - hh * 0.07, W * 0.50, seat + hh * 0.01)
            c.curve_to(W * 0.25, seat - hh * 0.02, -W * 0.2, seat - hh * 0.02, -W * 0.46, seat + hh * 0.01); c.close_path()
            fill_stroke(c, shade(col, 0.75), self.ink, self.lw * 0.6)
        elif a == "hat_hard":                                             # hard hat: dome, ridge, full brim
            c.move_to(-W * 0.42, seat); c.curve_to(-W * 0.44, seat + hh * 0.46, W * 0.44, seat + hh * 0.46, W * 0.42, seat)
            c.close_path(); fill_stroke(c, col, self.ink, self.lw * 0.8)
            c.new_path(); c.move_to(0, seat + hh * 0.34); c.line_to(0, seat + hh * 0.02); c.set_line_width(W * 0.05)
            c.set_source_rgb(*shade(col, 0.8)); c.stroke()
            c.new_path(); c.rectangle(-W * 0.56, seat - hh * 0.03, W * 1.12, hh * 0.06); fill_stroke(c, col, self.ink, self.lw * 0.6)
        elif a == "hat_straw":                                            # boater: flat crown, band, wide flat brim
            c.rectangle(-W * 0.30, seat, W * 0.60, hh * 0.20); fill_stroke(c, col, self.ink, self.lw * 0.8)
            c.new_path(); c.rectangle(-W * 0.30, seat + hh * 0.02, W * 0.60, hh * 0.06)
            fill_stroke(c, self.accent, self.ink, self.lw * 0.4)
            c.new_path(); ellipse(c, 0, seat, W * 0.58, hh * 0.045); fill_stroke(c, col, self.ink, self.lw * 0.7)
        elif a == "hat_top":
            c.rectangle(-W * 0.32, seat, W * 0.64, hh * 0.62); fill_stroke(c, col, self.ink, self.lw)
            c.new_path(); c.rectangle(-W * 0.32, seat + hh * 0.04, W * 0.64, hh * 0.10)
            fill_stroke(c, self.accent, self.ink, self.lw * 0.6)
            c.new_path(); ellipse(c, 0, seat, W * 0.56, hh * 0.05); fill_stroke(c, col, self.ink, self.lw)
        elif a == "hat_round":                                            # bowler
            c.move_to(-W * 0.32, seat); c.curve_to(-W * 0.34, seat + hh * 0.44, W * 0.34, seat + hh * 0.44, W * 0.32, seat)
            c.close_path(); fill_stroke(c, col, self.ink, self.lw * 0.8)
            c.new_path(); c.rectangle(-W * 0.32, seat + hh * 0.03, W * 0.64, hh * 0.06); fill_stroke(c, shade(col, 0.7), self.ink, self.lw * 0.5)
            c.new_path(); c.move_to(-W * 0.52, seat + hh * 0.06)
            c.curve_to(-W * 0.30, seat - hh * 0.03, W * 0.30, seat - hh * 0.03, W * 0.52, seat + hh * 0.06)
            c.curve_to(W * 0.30, seat + hh * 0.01, -W * 0.30, seat + hh * 0.01, -W * 0.52, seat + hh * 0.06)
            c.close_path(); fill_stroke(c, col, self.ink, self.lw * 0.8)
        elif a == "hat_cowboy":
            c.move_to(-W * 0.34, seat); c.curve_to(-W * 0.40, seat + hh * 0.50, -W * 0.05, seat + hh * 0.36, 0, seat + hh * 0.42)
            c.curve_to(W * 0.05, seat + hh * 0.36, W * 0.40, seat + hh * 0.50, W * 0.34, seat); c.close_path()
            fill_stroke(c, col, self.ink, self.lw)
            c.new_path(); c.move_to(-W * 0.76, seat + hh * 0.10)
            c.curve_to(-W * 0.40, seat - hh * 0.10, W * 0.40, seat - hh * 0.10, W * 0.76, seat + hh * 0.10)
            c.curve_to(W * 0.40, seat - hh * 0.02, -W * 0.40, seat - hh * 0.02, -W * 0.76, seat + hh * 0.10)
            c.close_path(); fill_stroke(c, col, self.ink, self.lw * 0.8)
        else:                                                             # cap with a side bill
            c.move_to(-W * 0.50, seat); c.curve_to(-W * 0.50, seat + hh * 0.48, W * 0.50, seat + hh * 0.48, W * 0.50, seat)
            c.close_path(); fill_stroke(c, col, self.ink, self.lw)
            c.new_path(); c.move_to(-W * 0.40, seat + hh * 0.02); c.curve_to(-W * 0.2, seat - hh * 0.10, W * 0.2, seat - hh * 0.10, W * 0.40, seat + hh * 0.02)
            c.curve_to(W * 0.2, seat - hh * 0.03, -W * 0.2, seat - hh * 0.03, -W * 0.40, seat + hh * 0.02); c.close_path()   # front bill
            fill_stroke(c, shade(col, 0.8), self.ink, self.lw * 0.8)

    # ---------------------------------------------------------------- torso (pivot = hips centre)
    def torso(self):
        hh, W = self.hh, self.hw
        t, b, w = self.bean_top, self.bean_bot, self.bean_w
        p = Part("torso", w * 1.4, (t - b) + hh * 0.3, w * 0.7, -b + hh * 0.15, self.ppm)
        c = p.ctx
        self.bean_path(c, grow=W * 0.032)                                  # refs: body outline nearly as heavy as the head ring
        c.set_source_rgb(*self.ink); c.fill()
        self.bean_path(c)
        c.save(); c.clip()
        L = t - b
        dot = lambda x, y, r: (c.new_path(), c.arc(x, y, r, 0, TAU), c.fill())
        line = lambda pts, lw: (c.new_path(), [c.line_to(*q) for q in pts], c.set_line_width(lw), c.stroke())
        c.set_source_rgb(*(self.shirt if self.top_style == "overalls" else self.top)); c.paint()
        self._pattern(c, w, t, b)
        if self.top_style == "overalls":                                 # denim bib + body over the shirt, straps
            c.new_path(); c.rectangle(-w, b - hh, w * 2, hh + L * 0.58); c.set_source_rgb(*self.bottom); c.fill()
            c.new_path(); c.rectangle(-w * 0.26, b + L * 0.55, w * 0.52, L * 0.22); c.fill()
            c.set_source_rgb(*shade(self.bottom, 0.85))
            for sx in (-1, 1):
                c.new_path(); c.move_to(sx * w * 0.20, b + L * 0.75); c.line_to(sx * w * 0.34, t); c.set_line_width(W * 0.05); c.stroke()
            c.set_source_rgb(*self.accent); dot(-w * 0.20, b + L * 0.72, W * 0.02); dot(w * 0.20, b + L * 0.72, W * 0.02)
        elif self.top_style == "apron":                                  # white apron over the garment
            c.new_path(); c.move_to(-w * 0.30, t - L * 0.15); c.line_to(w * 0.30, t - L * 0.15); c.line_to(w * 0.40, b); c.line_to(-w * 0.40, b)
            c.close_path(); c.set_source_rgb(0.96, 0.95, 0.92); c.fill_preserve(); c.set_source_rgb(*self.ink); c.set_line_width(self.lw * 0.4); c.stroke()
        if self.top_style in ("vest", "coat_open", "suit"):              # open front: shirt panel down the middle
            c.new_path(); c.move_to(-w * 0.20, t); c.line_to(w * 0.20, t); c.line_to(w * 0.12, b); c.line_to(-w * 0.12, b)
            c.close_path(); c.set_source_rgb(*self.shirt); c.fill()
        elif self.top_style == "shirt":
            c.new_path(); c.move_to(-w * 0.16, t); c.line_to(0, t - L * 0.18); c.line_to(w * 0.16, t); c.close_path()
            c.set_source_rgb(*self.shirt); c.fill()
        if self.s.get("outfit", {}).get("trousers_band"):               # refs: legs run straight out of the body, no band
            c.new_path(); c.rectangle(-w, b - hh, w * 2, hh + L * 0.10)
            c.set_source_rgb(*self.bottom); c.fill()
        c.set_source_rgb(*self.ink)
        ink = self.lw * 0.45
        if self.top_style in ("vest", "coat_open", "suit"):
            for sx in (-1, 1):
                line([(sx * w * 0.20, t), (sx * w * 0.12, b + L * 0.10)], ink)
                line([(sx * w * 0.20, t), (sx * w * 0.36, t - L * 0.10), (sx * w * 0.22, t - L * 0.32)], ink)   # lapel
            for k in range(3):
                dot(-w * 0.22, t - L * (0.42 + k * 0.15), W * 0.016)
            for sx in (-1, 1):                                            # welt pockets
                line([(sx * w * 0.30, t - L * 0.62), (sx * w * 0.62, t - L * 0.60)], ink)
        elif self.top_style == "coat":                                     # double-breasted: two button rows
            line([(0, t), (0, b + L * 0.10)], ink)
            for sx in (-1, 1):
                line([(0, t), (sx * w * 0.30, t - L * 0.10), (sx * w * 0.08, t - L * 0.34)], ink)
                for k in range(3):
                    dot(sx * w * 0.24, t - L * (0.40 + k * 0.16), W * 0.022)
        elif self.top_style == "uniform":                                   # button row, collar, belt
            line([(0, t), (0, b)], ink)
            for k in range(4):
                dot(w * 0.06, t - L * (0.22 + k * 0.16), W * 0.018)
            for sx in (-1, 1):
                line([(0, t), (sx * w * 0.30, t - L * 0.08), (sx * w * 0.10, t - L * 0.16)], ink)
            self.extras.add("belt")
        elif self.top_style == "hoodie":
            line([(-w * 0.25, b + L * 0.30), (w * 0.25, b + L * 0.30)], ink)
        elif self.top_style == "shirt":
            line([(-w * 0.16, t), (0, t - L * 0.18), (w * 0.16, t)], ink)
            for k in range(3):
                dot(0, t - L * (0.32 + k * 0.17), W * 0.014)
            line([(w * 0.22, t - L * 0.36), (w * 0.50, t - L * 0.36)], ink)   # chest pocket
        if "suspenders" in self.extras:
            c.set_source_rgb(*shade(self.bottom, 0.8))
            for sx in (-1, 1):
                line([(sx * w * 0.42, t), (sx * w * 0.36, b + L * 0.10)], W * 0.035)
                c.set_source_rgb(*self.accent); dot(sx * w * 0.36, b + L * 0.16, W * 0.018); c.set_source_rgb(*shade(self.bottom, 0.8))
            c.set_source_rgb(*self.ink)
        if "belt" in self.extras:
            c.new_path(); c.rectangle(-w, b + L * 0.18, w * 2, L * 0.08); c.set_source_rgb(*shade(self.bottom, 0.6)); c.fill()
            c.new_path(); c.rectangle(-W * 0.05, b + L * 0.17, W * 0.10, L * 0.10); fill_stroke(c, (0.85, 0.70, 0.30), self.ink, self.lw * 0.3)
        if "badge" in self.extras:                                          # star badge on the chest
            cx, cy, r = -w * 0.26, t - L * 0.30, W * 0.06
            c.new_path()
            for i in range(10):
                a_ = -math.pi / 2 + i * math.pi / 5
                rr = r if i % 2 == 0 else r * 0.45
                c.line_to(cx + rr * math.cos(a_), cy - rr * math.sin(a_))
            c.close_path(); fill_stroke(c, (0.95, 0.78, 0.25), self.ink, self.lw * 0.3)
        if "pens" in self.extras:
            for i, col in enumerate(((0.2, 0.4, 0.8), (0.85, 0.2, 0.2))):
                c.new_path(); c.rectangle(w * 0.28 + i * W * 0.035, t - L * 0.36, W * 0.02, L * 0.14); fill_stroke(c, col, self.ink, self.lw * 0.2)
        c.set_source_rgb(*self.ink)
        # flat cel shadow on the shadow side (refs: one darker tone, hard-ish edge, no gloss)
        c.new_path(); c.rectangle(w * 0.26, b - hh, w, L + hh * 2)   # w is full width: shadow the right quarter
        c.set_source_rgba(0.12, 0.05, 0.18, 0.12); c.fill()
        if self.accessory == "tie":
            c.new_path(); c.move_to(-W * 0.035, t); c.line_to(W * 0.035, t); c.line_to(W * 0.05, t - L * 0.55)
            c.line_to(0, t - L * 0.62); c.line_to(-W * 0.05, t - L * 0.55); c.close_path()
            fill_stroke(c, self.accent, self.ink, self.lw * 0.4)
        if self.accessory == "bowtie":
            by = t - L * 0.27                                              # just under the chin (head overlaps the top ~21 %)
            for sx in (-1, 1):
                c.new_path(); c.move_to(0, by); c.line_to(sx * W * 0.13, by + L * 0.08); c.line_to(sx * W * 0.13, by - L * 0.08)
                c.close_path(); fill_stroke(c, self.accent, self.ink, self.lw * 0.4)
                c.set_source_rgb(1, 1, 1)
                for dx, dy in ((0.05, 0.03), (0.09, -0.03), (0.10, 0.04)):
                    dot(sx * W * dx, by + L * dy, W * 0.01)
            c.set_source_rgb(*self.accent); dot(0, by, W * 0.028)
            c.set_source_rgb(*self.ink); c.set_line_width(self.lw * 0.4); c.new_path(); c.arc(0, by, W * 0.028, 0, TAU); c.stroke()
        if self.accessory in ("scarf", "neckerchief"):                      # knotted triangle at the throat
            c.new_path(); c.move_to(-w * 0.40, t - L * 0.16); c.line_to(w * 0.40, t - L * 0.16); c.line_to(0, t - L * 0.44); c.close_path()
            fill_stroke(c, self.accent, self.ink, self.lw * 0.4)
            c.set_source_rgb(*shade(self.accent, 1.6))
            for (dx, dy) in ((-0.15, 0.20), (0.1, 0.22), (0.0, 0.30), (-0.05, 0.19), (0.2, 0.18)):
                dot(w * dx, t - L * dy, W * 0.008)
        if "flower" in self.extras:
            c.set_source_rgb(0.85, 0.12, 0.15); dot(-w * 0.32, t - L * 0.22, W * 0.05)
            c.set_source_rgb(*self.ink); c.set_line_width(ink); c.new_path(); c.arc(-w * 0.32, t - L * 0.22, W * 0.05, 0, TAU); c.stroke()
        c.restore()
        return p

    def _pattern(self, c, w, t, b):
        """Garment pattern over the top colour (refs: plaid vests, pinstripes, polka bow ties...)."""
        pt, L = self.pattern, t - b
        if pt == "none":
            return
        dk, lt = shade(self.top, 0.62), shade(self.top, 1.25)
        if pt in ("plaid", "stripes", "pinstripe"):
            step = w * (0.16 if pt == "plaid" else 0.12 if pt == "stripes" else 0.09)
            lw = w * (0.035 if pt == "plaid" else 0.05 if pt == "stripes" else 0.012)
            x = -w
            while x <= w:
                c.new_path(); c.move_to(x, b - L); c.line_to(x, t + L); c.set_source_rgb(*dk); c.set_line_width(lw); c.stroke()
                x += step
            if pt == "plaid":
                y = b
                while y <= t:
                    c.new_path(); c.move_to(-w, y); c.line_to(w, y); c.set_source_rgb(*dk); c.set_line_width(lw); c.stroke()
                    c.new_path(); c.move_to(-w, y + step / 2); c.line_to(w, y + step / 2); c.set_source_rgb(*lt); c.set_line_width(lw * 0.4); c.stroke()
                    y += step
        elif pt == "polka":
            r, step = w * 0.035, w * 0.16
            for i, y in enumerate(range(int(b / step) - 1, int(t / step) + 2)):
                for x in range(-8, 9):
                    c.new_path(); c.arc(x * step + (step / 2 if i % 2 else 0), y * step, r, 0, TAU); c.set_source_rgb(*lt); c.fill()

    # ---------------------------------------------------------------- limbs: single ink strokes (pivot at the joint)
    def arm(self, which, depth):
        L = self.j["upper_arm"] if which == "upper" else self.j["fore_arm"]
        w, r = self.arm_w, self.hw * 0.045
        m = max(w, r * 2) + self.wobble * 2
        p = Part(f"{which}_arm_{depth}", m * 2, L + m * 2, m, L + m, self.ppm)
        c = p.ctx
        self.stroke_line(c, (0, 0), (0, -L), w, f"{which}arm{depth}")
        if which == "fore":                                              # ink-dot hand
            c.new_path(); ellipse(c, 0, -L, r * 1.05, r); c.set_source_rgb(*self.ink); c.fill()
        return p

    def leg(self, which, depth):
        j = self.j
        L = (j["hip_z"] - j["knee_z"]) if which == "thigh" else j["knee_z"]
        w, W = self.leg_w, self.hw
        m = w + self.wobble * 2
        p = Part(f"{which}_{depth}", m * 2 + W * 0.18, L + m * 2, m, L + m, self.ppm)
        c = p.ctx
        self.stroke_line(c, (0, 0), (0, -L + (w * 0.3 if which == "shin" else 0)), w, f"{which}{depth}")
        if which == "shin":                                              # small ink-oval foot, toe forward (+x)
            c.new_path(); ellipse(c, W * 0.045, -L + W * 0.03, W * 0.075, W * 0.032); c.set_source_rgb(*self.ink); c.fill()
        return p

    # ---------------------------------------------------------------- face atlases (cells are face-sized)
    def _atlas(self, name, cols, rows, cell_w, cell_h, keys, draw):
        p = Part(name, cell_w * cols, cell_h * rows, 0, 0, self.ppm)
        for i, k in enumerate(keys):
            cx, cy = (i % cols) * cell_w + cell_w / 2, (rows - 1 - i // cols) * cell_h + cell_h / 2
            p.ctx.save(); p.ctx.translate(cx, cy); draw(p.ctx, k); p.ctx.restore()
        return p

    def eyes_atlas(self):
        W, hh, ink = self.hw, self.hh, self.ink
        cw, ch = W * 0.9, hh * 0.46
        ex, rx, ry = W * 0.125, W * 0.036, W * 0.046                    # refs: small dots/ovals, set close

        def brow(c, x, sx, y_in, y_out):
            pts = [(x - sx * W * 0.05, y_in), (x + sx * W * 0.015, (y_in + y_out) / 2 + W * 0.01), (x + sx * W * 0.08, y_out)]
            self.taper(c, pts, W * 0.026, W * 0.014)                       # refs: thin curved brow dashes

        def draw(c, k):
            for sx in (-1, 1):
                x = sx * ex
                c.new_path()
                if k in ("open", "side", "sad"):
                    ellipse(c, x + (W * 0.035 if k == "side" else 0), 0, rx, ry); c.set_source_rgb(*ink); c.fill()
                elif k == "angry":                                         # lidded: top of the oval cut flat
                    c.save(); c.rectangle(x - rx * 2, -ry * 2, rx * 4, ry * 2.4); c.clip()
                    ellipse(c, x, 0, rx, ry); c.set_source_rgb(*ink); c.fill(); c.restore()
                elif k == "wide":                                          # shock: white ring + small pupil
                    ellipse(c, x * 1.05, 0, W * 0.085, W * 0.085)
                    fill_stroke(c, (1, 1, 1), ink, W * 0.022)
                    c.new_path(); c.arc(x * 1.05, 0, W * 0.026, 0, TAU); c.set_source_rgb(*ink); c.fill()
                elif k == "blink":
                    self.taper(c, [(x - rx * 1.3, 0), (x, -ry * 0.25), (x + rx * 1.3, 0)], self.lw * 0.8, self.lw * 0.8)
                elif k == "happy":                                         # closed arc ∩
                    self.taper(c, arc_pts(x - rx * 1.4, x + rx * 1.4, -ry * 0.3, ry * 0.55), W * 0.026, W * 0.026)
                elif k == "squint":                                        # refs' signature smug half-lid: flat lid over a half oval
                    c.save(); c.rectangle(x - rx * 3, -ry * 2, rx * 6, ry * 2.0); c.clip()
                    ellipse(c, x, ry * 0.05, rx * 1.35, ry * 0.95); c.set_source_rgb(*ink); c.fill(); c.restore()
                    self.taper(c, [(x - rx * 1.75, ry * 0.05), (x + rx * 1.75, ry * 0.05)], W * 0.022, W * 0.022)
                by = ry * 2.3
                if k == "angry":
                    brow(c, x, sx, by - W * 0.04, by + W * 0.035)                # V brows
                elif k == "sad":
                    brow(c, x, sx, by + W * 0.03, by - W * 0.02)
                elif k == "wide":
                    brow(c, x, sx, W * 0.15, W * 0.15)
                elif k in ("open", "side", "squint"):
                    self.taper(c, [(x - W * 0.045, by), (x, by + W * 0.014), (x + W * 0.045, by)], W * 0.02, W * 0.02)   # refs: thin arc brows

        return self._atlas("eyes_atlas", 4, 2, cw, ch, EYES, draw)

    def mouth_atlas(self):
        W, hh = self.hw, self.hh
        cw, ch = W * 0.6, hh * 0.3
        m = W * 0.11
        lip, inside = self.ink, (0.55, 0.16, 0.22)                         # refs: open mouths are dark red inside

        def draw(c, k):
            if k in ("A", "X"):                                            # closed dash (M B P / rest)
                self.taper(c, [(-m * 0.45, 0), (0, -m * 0.04), (m * 0.45, 0)], self.lw * 0.7, self.lw * 0.7); return
            if k in ("smile", "frown"):
                d = -1 if k == "frown" else 1
                self.taper(c, arc_pts(-m * 0.55, m * 0.55, d * m * 0.12, -d * m * 0.16), W * 0.024, W * 0.024)
                return
            if k == "grin":                                                # teeth-grid box 0.28 W
                bw, bh = W * 0.28, W * 0.12
                c.new_path(); c.rectangle(-bw / 2, -bh / 2, bw, bh); fill_stroke(c, (1, 1, 1), lip, self.lw * 0.6)
                c.set_line_width(self.lw * 0.35)
                for i in range(1, 5):
                    c.new_path(); c.move_to(-bw / 2 + bw * i / 5, -bh / 2); c.line_to(-bw / 2 + bw * i / 5, bh / 2); c.stroke()
                c.new_path(); c.move_to(-bw / 2, 0); c.line_to(bw / 2, 0); c.stroke(); return
            dims = {"B": (0.45, 0.14), "C": (0.45, 0.28), "D": (0.52, 0.45), "E": (0.36, 0.34),
                    "F": (0.22, 0.24), "G": (0.42, 0.16), "H": (0.42, 0.32)}[k]
            ellipse(c, 0, 0, m * dims[0], m * dims[1]); fill_stroke(c, inside, lip, self.lw * 0.5)

        return self._atlas("mouth_atlas", 4, 3, cw, ch, MOUTHS, draw)

    # ---------------------------------------------------------------- export
    def build(self, out: Path):
        out.mkdir(parents=True, exist_ok=True)
        j, W, hh = self.j, self.hw, self.hh
        parts = {"head": self.head(), "torso": self.torso()}
        for d in ("near", "far"):
            parts[f"upper_arm_{d}"] = self.arm("upper", d)
            parts[f"fore_arm_{d}"] = self.arm("fore", d)
            parts[f"thigh_{d}"] = self.leg("thigh", d)
            parts[f"shin_{d}"] = self.leg("shin", d)
        eyes, mouth = self.eyes_atlas(), self.mouth_atlas()
        rig = {
            "id": self.s.get("id"), "name": self.s.get("name"), "height_m": self.H, "head_h": hh, "head_w": W,
            "joints": {
                "hips": [0, j["hip_z"]], "neck": [0, j["neck_z"]],
                "shoulder_near": [-j["shoulder_x"], j["shoulder_z"]], "shoulder_far": [j["shoulder_x"], j["shoulder_z"]],
                "hip_near": [-j["hip_x"], j["hip_z"]], "hip_far": [j["hip_x"], j["hip_z"]],
                "upper_arm": j["upper_arm"], "fore_arm": j["fore_arm"],
                "thigh": j["hip_z"] - j["knee_z"], "shin": j["knee_z"]},
            "parts": {k: v.save(out) for k, v in parts.items()},
            "eyes": {**eyes.save(out), "cols": 4, "rows": 2, "keys": EYES, "center": [0, hh * 0.52]},
            "mouth": {**mouth.save(out), "cols": 4, "rows": 3, "keys": MOUTHS, "center": [W * 0.03, hh * 0.30]},   # refs: mouth a touch off-centre
        }
        self.apply_art(out, rig)
        (out / "rig.json").write_text(json.dumps(rig, indent=2))
        self.turnaround(out, rig)
        return rig

    def apply_art(self, out: Path, rig):
        """Owner's own drawings: `art: {head: my_head.png, torso: my_body.png, ...}` (paths relative to the YAML).
        Each PNG (transparent background) is fitted, aspect kept, into the box the drawn part occupies, so the rig,
        pivots and animation stay the same. Eye/mouth atlases still draw on top unless `face: false` is given."""
        from PIL import Image
        base = Path(self.s.get("_dir", "."))
        for part, rel in (self.s.get("art") or {}).items():
            if part not in rig["parts"]:
                raise SystemExit(f"art: unknown part {part!r}; parts are {sorted(rig['parts'])}")
            f = out / rig["parts"][part]["file"]
            drawn = Image.open(f).convert("RGBA")
            box = drawn.getchannel("A").getbbox() or (0, 0, drawn.width, drawn.height)
            art = Image.open(base / rel).convert("RGBA")
            art = art.crop(art.getchannel("A").getbbox() or (0, 0, art.width, art.height))
            bw, bh = box[2] - box[0], box[3] - box[1]
            k = min(bw / art.width, bh / art.height)
            art = art.resize((max(1, int(art.width * k)), max(1, int(art.height * k))), Image.LANCZOS)
            canvas = Image.new("RGBA", drawn.size, (0, 0, 0, 0))
            canvas.alpha_composite(art, (box[0] + (bw - art.width) // 2, box[3] - art.height))   # bottom-aligned on the pivot side
            canvas.save(f)
        if self.s.get("face") is False:                    # the owner's head art already has a face
            for k in ("eyes", "mouth"):
                f = out / rig[k]["file"]
                Image.new("RGBA", Image.open(f).size, (0, 0, 0, 0)).save(f)

    def turnaround(self, out: Path, rig):
        """Model sheet: neutral pose + every eye and mouth key, used by the continuity check."""
        from PIL import Image
        ppm = self.ppm
        hd = rig["parts"]["head"]                         # sheet must fit the head canvas (hat headroom) or parts clamp
        W = int(self.H * ppm * 0.9) + 40
        Hh = int((rig["joints"]["neck"][1] + hd["h"] - hd["pivot"][1]) * ppm) + 40
        sheet = Image.new("RGBA", (W * 2, Hh), (236, 232, 222, 255))
        P = {k: Image.open(out / v["file"]) for k, v in rig["parts"].items()}

        def put(img, part, wx, wz):           # place a part so its pivot lands at character-space (wx, wz)
            info = rig["parts"][part]
            px = int(W / 2 + wx * ppm - info["pivot"][0] * ppm)
            py = int(Hh - 20 - wz * ppm - (info["h"] - info["pivot"][1]) * ppm)
            img.alpha_composite(P[part], (max(0, px), max(0, py)))

        J = rig["joints"]
        body = Image.new("RGBA", (W, Hh), (0, 0, 0, 0))
        sx = J["hip_far"][0]
        put(body, "thigh_far", sx, J["hips"][1]); put(body, "shin_far", sx, J["hips"][1] - J["thigh"])
        ax, az = J["shoulder_far"]
        put(body, "upper_arm_far", ax, az); put(body, "fore_arm_far", ax, az - J["upper_arm"])
        sx = J["hip_near"][0]                             # legs sit behind the bean, as in the Blender rig (DEPTH)
        put(body, "thigh_near", sx, J["hips"][1]); put(body, "shin_near", sx, J["hips"][1] - J["thigh"])
        put(body, "torso", 0, J["hips"][1])
        ax, az = J["shoulder_near"]
        put(body, "upper_arm_near", ax, az); put(body, "fore_arm_near", ax, az - J["upper_arm"])
        put(body, "head", 0, J["neck"][1])
        eyes, mouth = Image.open(out / "eyes_atlas.png"), Image.open(out / "mouth_atlas.png")
        for atlas, info in ((eyes, rig["eyes"]), (mouth, rig["mouth"])):       # cell 0 = neutral face
            cw, ch = atlas.width // info["cols"], atlas.height // info["rows"]
            cell = atlas.crop((0, 0, cw, ch))
            cx = int(W / 2 + info["center"][0] * ppm - cw / 2)
            cy = int(Hh - 20 - (J["neck"][1] + info["center"][1]) * ppm - ch / 2)
            body.alpha_composite(cell, (cx, cy))
        sheet.alpha_composite(body, (0, 0))
        k = min((W - 40) / eyes.width, 1.0)
        e2 = eyes.resize((int(eyes.width * k), int(eyes.height * k)))
        m2 = mouth.resize((int(mouth.width * k), int(mouth.height * k)))
        sheet.alpha_composite(e2, (W + 20, 20)); sheet.alpha_composite(m2, (W + 20, 40 + e2.height))
        sheet.convert("RGB").save(out / "turnaround.png")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("--out")
    ap.add_argument("--ppm", type=int, default=1100, help="pixels per metre (1100 keeps a close-up head sharp at 1080x1920)")
    a = ap.parse_args()
    spec = yaml.safe_load(Path(a.spec).read_text(encoding="utf-8"))
    spec["_dir"] = str(Path(a.spec).resolve().parent)
    out = Path(a.out) if a.out else Path(a.spec).parent / "parts"
    rig = Designer(spec, a.ppm).build(out)
    print(json.dumps({"ok": True, "out": str(out), "parts": len(rig["parts"])}))


if __name__ == "__main__":
    sys.exit(main())
