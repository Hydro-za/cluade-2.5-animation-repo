"""Seeded environment kits with parallax layers and time-of-day lighting.

A location = {"kit": name, "seed": int, "params": {...}} in a locations.json; its hash (kit + seed + params +
KIT_VERSION) is locked by tools/sheets.py so a recurring place is pixel-identical in every shot.

World space: 1920x1080 at camera (960, 540, zoom 1). The action plane is depth p=1, ground line y=GY.
Layer depth p: 0 = sky (fixed), 0.1-0.6 = distant, 1 = action plane, >1 = foreground (moves faster).
"""
import functools, hashlib, json, math
from pathlib import Path
import numpy as np
import skia
from . import draw as D
from .motion import noise1

KIT_VERSION = 1
GY = 930
WORLD_X0, WORLD_X1 = -1600, 3600

# ---- time of day: sky colours (pre-grade) + colour grade applied to everything but sky/emissive ----
TOD = {
    "day":    {"sky": ("#7fc4e8", "#d9f0f2"), "grade": (1.00, 1.00, 1.00, 0, 0, 0), "lights": False, "moon": False},
    "golden": {"sky": ("#f0a35e", "#f8dca0"), "grade": (1.05, 0.90, 0.74, 0.02, 0.01, 0.0), "lights": False, "moon": False},
    "dusk":   {"sky": ("#6c4f8c", "#e39a8c"), "grade": (0.80, 0.68, 0.86, 0.02, 0.0, 0.03), "lights": True, "moon": False},
    "night":  {"sky": ("#0d1238", "#26346e"), "grade": (0.42, 0.48, 0.80, 0.0, 0.0, 0.03), "lights": True, "moon": True},
    "interior": {"sky": ("#2a1e24", "#2a1e24"), "grade": (1.03, 0.96, 0.86, 0.01, 0.0, 0.0), "lights": True, "moon": False},
}


def grade_of(tod):
    """Per-channel (gain r,g,b, lift r,g,b). Applied by baking into colours via draw.graded()."""
    g = TOD[tod]["grade"]
    return None if g == (1.0, 1.0, 1.0, 0, 0, 0) else g


# ---------------- loading / hashing ----------------

@functools.lru_cache(maxsize=None)
def kit_source_hash(kit):
    """Editing a kit's drawing code changes every location built from it, so the code is part of the identity."""
    import inspect
    return hashlib.sha256(inspect.getsource(KITS[kit]).encode()).hexdigest()[:10]


def loc_hash(loc):
    key = json.dumps({"kit": loc["kit"], "seed": loc["seed"], "params": loc.get("params", {}), "v": KIT_VERSION,
                      "code": kit_source_hash(loc["kit"])}, sort_keys=True)
    return hashlib.sha256(key.encode()).hexdigest()[:12]


def load_locations(path, require_lock=True):
    path = Path(path)
    locs = json.loads(path.read_text(encoding="utf-8"))
    lock = path.with_suffix(".lock")
    locked = json.loads(lock.read_text()) if lock.exists() else {}
    for name, loc in locs.items():
        if loc["kit"] not in KITS:
            raise KeyError(f"location {name}: unknown kit {loc['kit']!r}; kits: {sorted(KITS)}")
        loc["name"] = name
        loc["hash"] = loc_hash(loc)
        if require_lock and locked.get(name) != loc["hash"]:
            raise RuntimeError(f"location {name}: hash {loc['hash']} not locked (lock has {locked.get(name)}). "
                               f"Render its sheet: python tools/sheets.py locations {path}")
    return locs


# ---------------- layer container ----------------

class Scenery:
    """layers: list of (depth, static_fn(cv) | None, dynamic_fn(cv, t) | None, front: bool, emissive: bool)"""

    def __init__(self, loc, tod):
        self.loc, self.tod = loc, tod
        self.sky_fn = None
        self.layers = []
        KITS[loc["kit"]](self, np.random.default_rng(loc["seed"]), loc.get("params", {}), tod)
        self._pics = {}

    def sky(self, fn):
        self.sky_fn = fn

    def add(self, depth, static=None, dynamic=None, front=False, emissive=False):
        """emissive: False (graded), "inline" (ungraded, keeps z-order) or True/"over" (drawn over everything)."""
        emissive = "over" if emissive is True else emissive
        self.layers.append((depth, static, dynamic, front, emissive))

    def _pic(self, i, fn, grade):
        if i not in self._pics:  # recorded once per (location, time of day), with the grade baked into colours
            rec = skia.PictureRecorder()
            c = rec.beginRecording(skia.Rect.MakeLTRB(WORLD_X0 - 2000, -3000, WORLD_X1 + 2000, 3000))
            with D.graded(grade):
                fn(c)
            self._pics[i] = rec.finishRecordingAsPicture()
        return self._pics[i]

    @staticmethod
    def apply_cam(cv, cam, p):
        cx, cy, z = cam
        zp = 1 + (z - 1) * p
        cv.translate(D.W / 2, D.H / 2); cv.scale(zp, zp)
        cv.translate(-(D.W / 2 + (cx - D.W / 2) * p), -(D.H / 2 + (cy - D.H / 2) * p))

    def draw_sky(self, cv, cam, t):
        top, bot = TOD[self.tod]["sky"]
        D.vgradient(cv, skia.Rect.MakeWH(D.W, D.H), top, bot)
        if self.sky_fn:
            cv.save(); self.apply_cam(cv, cam, 0.04); self.sky_fn(cv, t); cv.restore()

    def draw(self, cv, cam, t, front, debug_tint=False):
        """Draw back (front=False) or foreground (front=True) layers in order. Normal layers are colour-graded
        for the time of day; emissive="inline" layers (lit windows) keep their z-slot but skip the grade."""
        grade = grade_of(self.tod)
        for i, (p, st, dyn, fr, em) in enumerate(self.layers):
            if fr != front or em == "over" or (em and debug_tint):
                continue
            g = None if em else grade
            cv.save()
            if debug_tint:  # sheets only (slow path is fine there)
                hue = [D.C("#3d7bd9"), D.C("#46b37a"), D.C("#e0b440"), D.C("#d9573d"), D.C("#a64dc9")][min(4, int(p * 2.5))]
                cv.saveLayer(None, skia.Paint(ColorFilter=skia.ColorFilters.Blend(hue, skia.BlendMode.kModulate)))
            self.apply_cam(cv, cam, p)
            if st:
                cv.drawPicture(self._pic(i, st, g))
            if dyn:
                with D.graded(g):
                    dyn(cv, t)
            if debug_tint:
                cv.restore()
            cv.restore()

    def draw_over(self, cv, cam, t):
        """Light that sits over everything (lamp glows, bokeh, flames): ungraded, after actors and foreground."""
        for i, (p, st, dyn, fr, em) in enumerate(self.layers):
            if em != "over":
                continue
            cv.save(); self.apply_cam(cv, cam, p)
            if st:
                cv.drawPicture(self._pic(i, st, None))
            if dyn:
                dyn(cv, t)
            cv.restore()


def render_location_still(loc, tod, scale=0.5, cam=(960, 540, 1.0), t=1.0, layer_debug=False):
    s = skia.Surface(int(D.W * scale), int(D.H * scale)); cv = s.getCanvas(); cv.scale(scale, scale)
    sc = Scenery(loc, tod)
    sc.draw_sky(cv, cam, t)
    sc.draw(cv, cam, t, False, debug_tint=layer_debug)
    sc.draw(cv, cam, t, True, debug_tint=layer_debug)
    if not layer_debug:
        sc.draw_over(cv, cam, t)
    D.apply_grain(cv)
    return s.makeImageSnapshot()


# ---------------- shared painters ----------------

def cloud(cv, x, y, s, alpha=235, color="#fff8ee"):
    p = skia.Path()
    for dx, dy, r in ((0, 0, 38), (42, -14, 46), (90, 0, 36), (45, 12, 40)):
        p.addCircle(x + dx * s, y + dy * s, r * s)
    cv.drawPath(p, D.fill(color, alpha))


def moon(cv, x, y, r=46):
    D.glow(cv, x, y, r * 3.2, "#cfd8ff", 90)
    D.shape(cv, D.ellipse(x, y, r, r), "#dfe6ff", 4, "#9aa6d6")
    for dx, dy, rr in ((-14, -10, 9), (12, 8, 7), (-4, 18, 5), (16, -16, 4)):
        cv.drawPath(D.ellipse(x + dx, y + dy, rr, rr), D.fill("#b8c3ea"))


def stars(cv, rng_seed, n=90, t=0.0):
    rng = np.random.default_rng(rng_seed)
    for i in range(n):
        x, y = rng.uniform(-200, D.W + 200), rng.uniform(0, D.H * 0.55)
        a = int(140 + 100 * (0.5 + 0.5 * math.sin(t * (1 + i % 5) + i)))
        cv.drawPath(D.ellipse(x, y, 2.2, 2.2), D.fill("#fff6d8", a))


def eiffel(cv, x, base_y, h, color="#8a5a3c", ink=5.0, rust=0.0, seed=1):
    """Stylised Eiffel Tower: flared legs with arch, 3 platforms, lattice, antenna."""
    w = h * 0.62
    def half(t):  # half-width at height fraction t (0 base, 1 top) with the characteristic curve
        return w / 2 * (1 - t) ** 2.25 + h * 0.012
    pts_l, pts_r = [], []
    for i in range(41):
        t = i / 40 * 0.93
        pts_l.append((x - half(t), base_y - t * h)); pts_r.append((x + half(t), base_y - t * h))
    outline = D.poly(pts_l + pts_r[::-1])
    # arch cut between the legs
    arch = skia.Path(); ah = h * 0.16
    arch.moveTo(x - w * 0.30, base_y + 2); arch.cubicTo(x - w * 0.26, base_y - ah, x + w * 0.26, base_y - ah, x + w * 0.30, base_y + 2); arch.close()
    body = skia.Op(outline, arch, skia.PathOp.kDifference_PathOp) or outline
    cv.drawPath(body, D.fill(color))
    cv.save(); cv.clipPath(body, doAntiAlias=True)
    dark = D.shade(color, -0.35)
    n = 26
    for i in range(n):
        t0, t1 = i / n * 0.93, (i + 1) / n * 0.93
        y0, y1 = base_y - t0 * h, base_y - t1 * h
        for sd in (-1, 1):
            D.line(cv, [(x + sd * half(t0), y0), (x - sd * half(t1) * 0.15, y1)], max(1.0, ink * 0.28), dark, 150)
            D.line(cv, [(x + sd * half(t0) * 0.55, y0), (x + sd * half(t1), y1)], max(1.0, ink * 0.28), dark, 150)
    if rust > 0:
        rng = np.random.default_rng(seed)
        for _ in range(int(60 * rust)):
            t = rng.uniform(0, 0.9); xx = x + rng.uniform(-1, 1) * half(t) * 0.9
            cv.drawPath(D.ellipse(xx, base_y - t * h, rng.uniform(4, 12) * h / 900, rng.uniform(3, 8) * h / 900), D.fill("#c0562a", 170))
    cv.restore()
    cv.drawPath(body, D.stroke(ink))
    for t, wf in ((0.24, 1.25), (0.50, 1.3), (0.88, 1.6)):
        yy = base_y - t * h; hw = half(t) * wf + h * 0.01
        D.shape(cv, D.rrect(x - hw, yy - h * 0.018, 2 * hw, h * 0.03, 2), D.shade(color, 0.1), ink * 0.8)
    D.shape(cv, D.rrect(x - h * 0.012, base_y - h * 1.0, h * 0.024, h * 0.08, 2), color, ink * 0.7)


def haussmann(cv, x, w, floors, ground_y, rng, stone="#efe2c4", roof="#6f7d93", shop=True, lit=None, lit_out=None):
    fh = 86
    top = ground_y - floors * fh
    D.shape(cv, D.rrect(x, top, w, floors * fh + 4, 3), stone, 4.5)
    # mansard roof + dormers + chimneys
    roof_p = D.poly([(x - 6, top), (x + 26, top - 70), (x + w - 26, top - 70), (x + w + 6, top)])
    D.shape(cv, roof_p, roof, 4.5)
    for i in range(int((w - 60) // 90)):
        dx = x + 50 + i * 90
        D.shape(cv, D.rrect(dx, top - 58, 34, 46, 14), D.shade(stone, -0.05), 3.5)
        D.shape(cv, D.rrect(dx + 8, top - 48, 18, 30, 8), "#3b4a63", 2.5)
    for cx in (x + 30 + rng.uniform(0, 30), x + w - 60 - rng.uniform(0, 30)):
        D.shape(cv, D.rrect(cx, top - 100, 30, 34, 3), "#c46a4a", 3.5)
        for k in range(3):
            D.shape(cv, D.rrect(cx + 3 + k * 9, top - 112, 7, 13, 2), "#b85a3a", 2.5)
    # cornices
    for f in range(1, floors):
        yy = ground_y - f * fh
        D.line(cv, [(x, yy), (x + w, yy)], 3, D.shade(stone, -0.35))
    ncol = max(2, int(w // 82))
    gap = w / ncol
    for f in range(floors):
        yy = ground_y - (f + 1) * fh
        if f == 0 and shop:
            continue
        for c in range(ncol):
            wx = x + c * gap + gap * 0.24; ww = gap * 0.52
            is_lit = lit is not None and rng.uniform() < lit
            D.shape(cv, D.rrect(wx, yy + 16, ww, fh - 30, 4), "#ffd77a" if is_lit else "#4e6283", 3)
            if is_lit and lit_out is not None:
                lit_out.append((wx, yy + 16, ww, fh - 30))
            D.line(cv, [(wx + ww / 2, yy + 16), (wx + ww / 2, yy + fh - 14)], 2, D.INK_HEX)
            cv.drawPath(D.rrect(wx + 4, yy + 20, ww * 0.18, fh - 42, 2), D.fill("#ffffff", 50))
            if f in (1, floors - 1):  # wrought-iron balcony
                by = yy + fh - 22
                D.line(cv, [(wx - 8, by), (wx + ww + 8, by)], 3.5)
                for k in range(6):
                    bx = wx - 6 + k * (ww + 12) / 5
                    D.line(cv, [(bx, by), (bx, by + 16)], 2.2)
                D.line(cv, [(wx - 8, by + 16), (wx + ww + 8, by + 16)], 3.5)
    if shop:
        cols = [("#b8323c", "#f3e6cc"), ("#2f6d5a", "#f3e6cc"), ("#2f4f8a", "#f3e6cc"), ("#c9862a", "#f3e6cc")]
        a, b = cols[int(rng.integers(len(cols)))]
        sy = ground_y - fh
        D.shape(cv, D.rrect(x + 14, sy + 30, w - 28, fh - 30, 2), "#3b2f35", 3)
        D.shape(cv, D.rrect(x + 24, sy + 38, w - 48, fh - 50, 2), "#ffd77a" if lit else "#6d86a8", 3)
        # striped awning
        aw = D.poly([(x + 6, sy + 4), (x + w - 6, sy + 4), (x + w + 4, sy + 34), (x - 4, sy + 34)])
        cv.save(); cv.clipPath(aw, doAntiAlias=True)
        cv.drawPath(aw, D.fill(b))
        k = 0
        while x - 10 + k * 36 < x + w:
            cv.drawRect(skia.Rect.MakeXYWH(x - 10 + k * 36, sy, 18, 40), D.fill(a)); k += 1
        cv.restore(); cv.drawPath(aw, D.stroke(3.5))


def lamppost(cv, x, ground_y, h=360):
    D.tube(cv, [(x, ground_y), (x, ground_y - h)], 7, "#2c3038", 4)
    D.shape(cv, D.rrect(x - 16, ground_y - 22, 32, 22, 4), "#2c3038", 4)
    lp = D.poly([(x - 20, ground_y - h - 4), (x + 20, ground_y - h - 4), (x + 14, ground_y - h - 52), (x - 14, ground_y - h - 52)])
    D.shape(cv, lp, "#f6e3a0", 4)
    D.shape(cv, D.poly([(x - 24, ground_y - h - 50), (x + 24, ground_y - h - 50), (x, ground_y - h - 74)]), "#2c3038", 4)


def lamp_glow(cv, x, ground_y, h=360, t=0.0):
    a = int(120 + 18 * noise1(t * 3, x))
    D.glow(cv, x, ground_y - h - 28, 150, "#ffd77a", a)


def tree(cv, x, ground_y, s, rng, col="#4f8a4a"):
    D.tube(cv, [(x, ground_y), (x, ground_y - 120 * s)], 9 * s, "#6b4a34", 4)
    pts = []
    for i in range(10):
        a = i / 10 * 2 * math.pi
        r = 80 * s * (1 + 0.18 * math.sin(a * 3 + rng.uniform(0, 6)))
        pts.append((x + math.cos(a) * r * 1.05, ground_y - 190 * s + math.sin(a) * r))
    D.shape(cv, D.smooth_poly(pts), col, 4)


def bokeh(cv, t, seed, n=26, color="#ffe9a8", depth_alpha=70):
    rng = np.random.default_rng(seed)
    for i in range(n):
        x0, y0, r = rng.uniform(-100, D.W + 100), rng.uniform(0, D.H), rng.uniform(4, 13)
        sp = rng.uniform(6, 18)
        x = x0 + 30 * math.sin(t * 0.3 + i); y = (y0 - t * sp) % (D.H + 60) - 30
        cv.drawPath(D.ellipse(x, y, r, r), D.fill(color, int(depth_alpha * (0.5 + 0.5 * math.sin(t + i)))))


# ---------------- kits ----------------

def kit_paris_street(sc, rng, prm, tod):
    lights = TOD[tod]["lights"]
    seed = int(rng.integers(1 << 30))

    def sky(cv, t):
        if TOD[tod]["moon"]:
            stars(cv, seed, 90, t); moon(cv, 1500, 180)
        else:
            for i, (x, y, s) in enumerate(((200, 150, 1.0), (900, 100, 1.3), (1500, 190, 0.9), (2300, 130, 1.1))):
                cloud(cv, (x + t * 9 * (1 + i % 2) + 400) % 2900 - 500, y, s)
    sc.sky(sky)
    tower_x = prm.get("tower_x", 1450)

    def far(cv):
        eiffel(cv, tower_x, GY - 120, 820, "#9a7a6a", 3.0)
        r = np.random.default_rng(seed + 1)
        x = WORLD_X0
        while x < WORLD_X1:
            w = r.uniform(120, 260); h = r.uniform(140, 260)
            cv.drawPath(D.rrect(x, GY - 120 - h, w, h + 200, 4), D.fill("#a9a3b8"))
            cv.drawPath(D.poly([(x, GY - 120 - h), (x + w / 2, GY - 160 - h), (x + w, GY - 120 - h)]), D.fill("#9690a8"))
            x += w - 10
    sc.add(0.25, far)

    lit_rects = []

    def mid(cv):
        r = np.random.default_rng(seed + 2)
        x = WORLD_X0
        stones = ["#efe2c4", "#f2dcc0", "#e9dcc6", "#f0e6cf"]
        lit_rects.clear()
        while x < WORLD_X1:
            w = r.uniform(300, 420)
            haussmann(cv, x, w, int(r.integers(4, 6)), GY - 60, r, stones[int(r.integers(4))],
                      lit=0.45 if lights else None, lit_out=lit_rects)
            x += w + r.uniform(0, 14)
    sc.add(0.7, mid)
    if lights:
        def windows_glow(cv, t):  # lit windows are emissive: drawn after the grade so they stay warm
            for (x, y, w, h) in lit_rects:
                cv.drawPath(D.rrect(x + 3, y + 3, w - 6, h - 6, 3), D.fill("#ffcf6a", 150 if tod == "night" else 90))
        sc.add(0.7, None, windows_glow, emissive="inline")

    def ground(cv):
        cv.drawRect(skia.Rect.MakeLTRB(WORLD_X0 - 800, GY - 60, WORLD_X1 + 800, GY - 40), D.fill("#c9bfae"))
        D.line(cv, [(WORLD_X0 - 800, GY - 60), (WORLD_X1 + 800, GY - 60)], 4)
        cv.drawRect(skia.Rect.MakeLTRB(WORLD_X0 - 800, GY - 40, WORLD_X1 + 800, 2400), D.fill("#d8cdb8"))
        for yy in range(int(GY - 40), 1400, 34):
            D.line(cv, [(WORLD_X0 - 800, yy), (WORLD_X1 + 800, yy)], 1.6, "#b3a68f")
        for yy in range(int(GY - 40), 1400, 34):
            off = 0 if (yy // 34) % 2 else 34
            for xx in range(WORLD_X0 - 800 + off, WORLD_X1 + 800, 68):
                D.line(cv, [(xx, yy), (xx, yy + 34)], 1.6, "#b3a68f")
        D.line(cv, [(WORLD_X0 - 800, GY - 40), (WORLD_X1 + 800, GY - 40)], 3)
    sc.add(1.0, ground)

    lamp_xs = [WORLD_X0 + 300 + i * 900 for i in range(6)]

    def fg(cv):
        for x in lamp_xs:
            lamppost(cv, x, GY + 120, 520)
    sc.add(1.25, fg, front=True)
    if lights:
        sc.add(1.25, None, lambda cv, t: [lamp_glow(cv, x, GY + 120, 520, t) for x in lamp_xs], emissive=True)
    if tod == "night":
        sc.add(0.0, None, lambda cv, t: bokeh(cv, t, seed), emissive=True)


def kit_eiffel_plaza(sc, rng, prm, tod):
    seed = int(rng.integers(1 << 30))
    rust = prm.get("rust", 0.0)

    def sky(cv, t):
        if TOD[tod]["moon"]:
            stars(cv, seed, 110, t); moon(cv, 420, 190)
        else:
            for i, (x, y, s) in enumerate(((150, 170, 1.1), (1300, 120, 1.4), (2000, 220, 0.9))):
                cloud(cv, (x + t * 8 * (1 + i % 2) + 400) % 2900 - 500, y, s)
    sc.sky(sky)

    def far(cv):
        r = np.random.default_rng(seed + 3)
        for i in range(40):
            tree(cv, WORLD_X0 + i * 140 + r.uniform(-30, 30), GY - 110, r.uniform(0.6, 0.85), r, "#6f9a5e")
    sc.add(0.35, far)

    def tower(cv):
        eiffel(cv, prm.get("tower_x", 960), GY - 40, prm.get("tower_h", 1500), "#8a5a3c", 6.5, rust, seed)
    sc.add(0.6, tower)

    def ground(cv):
        cv.drawRect(skia.Rect.MakeLTRB(WORLD_X0 - 800, GY - 50, WORLD_X1 + 800, 2400), D.fill("#8cbf6a"))
        D.line(cv, [(WORLD_X0 - 800, GY - 50), (WORLD_X1 + 800, GY - 50)], 4)
        path = D.poly([(700, GY - 50), (1220, GY - 50), (1700, 1400), (220, 1400)])
        D.shape(cv, path, "#e8d6a8", 4)
        r = np.random.default_rng(seed + 4)
        for _ in range(120):
            x, y = r.uniform(WORLD_X0, WORLD_X1), r.uniform(GY - 30, 1300)
            D.line(cv, [(x, y), (x + 4, y - 10), (x + 8, y)], 2, "#5f9a48")
    sc.add(1.0, ground)

    def fg(cv):
        r = np.random.default_rng(seed + 5)
        for x in (-300, 2250):
            pts = [(x + math.cos(a) * 220 * (1 + 0.15 * math.sin(a * 5)), 1150 + math.sin(a) * 140) for a in np.linspace(0, 2 * math.pi, 14, endpoint=False)]
            D.shape(cv, D.smooth_poly(pts), "#3f7a3e", 5)
    sc.add(1.35, fg, front=True)
    if tod == "night":
        sc.add(0.0, None, lambda cv, t: bokeh(cv, t, seed, 30), emissive=True)


def kit_hotel_salon(sc, rng, prm, tod):
    seed = int(rng.integers(1 << 30))
    wall, stripe = prm.get("wall", "#7a2a3a"), prm.get("stripe", "#8c3446")

    def back(cv):
        cv.drawRect(skia.Rect.MakeLTRB(WORLD_X0, -600, WORLD_X1, GY), D.fill(wall))
        for x in range(WORLD_X0, WORLD_X1, 90):
            cv.drawRect(skia.Rect.MakeXYWH(x, -600, 36, GY + 600), D.fill(stripe))
            for y in range(-560, GY - 200, 120):
                cv.drawPath(D.ellipse(x + 63, y + 60, 9, 15), D.fill("#a8485a"))
        # wainscot
        cv.drawRect(skia.Rect.MakeLTRB(WORLD_X0, GY - 230, WORLD_X1, GY), D.fill("#5a3a2a"))
        D.line(cv, [(WORLD_X0, GY - 230), (WORLD_X1, GY - 230)], 6, "#d9b45a")
        for x in range(WORLD_X0, WORLD_X1, 220):
            D.shape(cv, D.rrect(x + 20, GY - 200, 180, 170, 6), "#6a4532", 3)
        # tall windows with curtains and Paris outside
        for wx in prm.get("windows", [260, 1460]):
            D.shape(cv, D.rrect(wx - 150, 40, 300, 620, 140), "#d9b45a", 6)
            win = D.rrect(wx - 130, 60, 260, 590, 125)
            cv.save(); cv.clipPath(win, doAntiAlias=True)
            top, bot = ("#f0a35e", "#f8dca0") if tod == "interior" else TOD[tod]["sky"]
            D.vgradient(cv, skia.Rect.MakeXYWH(wx - 140, 50, 280, 610), top, bot)
            eiffel(cv, wx + 40, 640, 420, "#9a7a6a", 2.5)
            for k in range(5):
                cv.drawRect(skia.Rect.MakeXYWH(wx - 140 + k * 60, 540 - k % 2 * 40, 56, 200), D.fill("#a9a3b8"))
            cv.restore()
            cv.drawPath(win, D.stroke(5))
            D.line(cv, [(wx, 60), (wx, 650)], 6); D.line(cv, [(wx - 130, 330), (wx + 130, 330)], 6)
            for sd in (-1, 1):
                cur = D.smooth_poly([(wx + sd * 120, 20), (wx + sd * 190, 20), (wx + sd * 205, 700), (wx + sd * 150, 700), (wx + sd * 165, 360)], k=0.4)
                D.shape(cv, cur, "#c9a54a", 5)
                for k in range(3):
                    D.line(cv, [(wx + sd * (140 + k * 18), 40), (wx + sd * (150 + k * 18), 680)], 2.5, "#a8862f")
        # painting
        px = prm.get("painting_x", 860)
        D.shape(cv, D.rrect(px - 140, 140, 280, 220, 8), "#d9b45a", 6)
        D.shape(cv, D.rrect(px - 115, 165, 230, 170, 4), "#6f9a8a", 4)
        D.shape(cv, D.smooth_poly([(px - 115, 300), (px - 40, 230), (px + 30, 280), (px + 115, 220), (px + 115, 335), (px - 115, 335)]), "#4f7a5a", 3)
    sc.add(0.85, back)

    def floor(cv):
        cv.drawRect(skia.Rect.MakeLTRB(WORLD_X0 - 800, GY, WORLD_X1 + 800, 2400), D.fill("#6e4a34"))
        for x in range(WORLD_X0 - 800, WORLD_X1 + 800, 70):
            D.line(cv, [(x, GY), (x - (x - 960) * 0.35, 1400)], 2, "#5a3a28")
        D.shape(cv, D.rrect(200, GY + 30, 1520, 300, 20), "#8c2a3a", 5)
        D.shape(cv, D.rrect(240, GY + 55, 1440, 250, 14), None, 3, "#d9b45a")
        D.line(cv, [(WORLD_X0 - 800, GY), (WORLD_X1 + 800, GY)], 5)
    sc.add(1.0, floor)

    def chandelier(cv, t):
        sw = 2.5 * math.sin(t * 0.8)
        cx, top = prm.get("chandelier_x", 960), -40
        cv.save()
        bx = cx + sw
        D.line(cv, [(cx, top), (bx, 110)], 4)
        D.shape(cv, D.ellipse(bx, 130, 110, 26), "#d9b45a", 4)
        for k in range(7):
            x = bx - 96 + k * 32
            D.line(cv, [(x, 130), (x, 160)], 3)
            cv.drawPath(D.ellipse(x, 168, 6, 10), D.fill("#e8f4ff", 220)); cv.drawPath(D.ellipse(x, 168, 6, 10), D.stroke(2))
            D.shape(cv, D.rrect(x - 4, 92, 8, 24, 2), "#fbf6e8", 2.5)
        cv.restore()
    sc.add(0.95, None, chandelier)

    def glow(cv, t):
        cx = prm.get("chandelier_x", 960) + 2.5 * math.sin(t * 0.8)
        D.glow(cv, cx, 110, 260, "#ffe2a0", 110 + int(10 * noise1(t * 2, 3)))
    sc.add(0.95, None, glow, emissive=True)

    if prm.get("table", True):
        def table(cv):
            tx, ty = prm.get("table_x", 960), prm.get("table_y", GY + 50)
            D.shape(cv, D.rrect(tx - 620, ty, 1240, 60, 14), "#5a3424", 6)
            D.shape(cv, D.rrect(tx - 660, ty - 30, 1320, 46, 16), "#7a4a30", 6)
            D.shape(cv, D.rrect(tx - 600, ty - 36, 1200, 18, 6), "#f3ead6", 4)
            for k, dx in enumerate((-380, -120, 180, 420)):
                D.shape(cv, D.rrect(tx + dx - 40, ty - 52, 80, 22, 2), "#fbf6e8", 3)
            D.shape(cv, D.ellipse(tx + 30, ty - 52, 34, 14), "#d9b45a", 3.5)
        sc.add(1.18, table, front=True)


def kit_title_wall(sc, rng, prm, tod):
    """Stone wall + plaque with torches (homage to the reference's '390 BC' card)."""
    text = prm.get("text", "PARIS, 1925")
    stone = prm.get("stone", "#b8a07a")

    def wall(cv):
        cv.drawRect(skia.Rect.MakeLTRB(WORLD_X0, -1500, WORLD_X1, 2500), D.fill(stone))
        r = np.random.default_rng(int(rng.integers(1 << 30)))
        bh, bw = 78, 170
        for row, y in enumerate(range(-1500, 2500, bh)):
            off = 0 if row % 2 else bw // 2
            for x in range(WORLD_X0 - bw + off, WORLD_X1, bw):
                c = D.mix_hex(stone, "#8f7652", r.uniform(0, 0.35))
                D.shape(cv, D.rrect(x + 5, y + 5, bw - 10, bh - 10, 6), c, 4)
        w = max(560, D.text_width(text, 150) + 140)
        D.shape(cv, D.rrect(960 - w / 2 - 14, 380, w + 28, 280, 22), "#6e5a44", 6)
        D.shape(cv, D.rrect(960 - w / 2, 394, w, 252, 16), "#f0e2c0", 6)
        D.text(cv, text, 960, 575, 150, "#5a3f2a")
        for sd in (-1, 1):
            x = 960 + sd * (w / 2 + 120)
            D.shape(cv, D.rrect(x - 16, 520, 32, 160, 6), "#5a3a28", 5)
            D.shape(cv, D.poly([(x - 34, 520), (x + 34, 520), (x + 20, 560), (x - 20, 560)]), "#3a2a20", 5)
    sc.add(1.0, wall)
    w = max(560, D.text_width(text, 150) + 140)

    def flames(cv, t):
        for sd in (-1, 1):
            x = 960 + sd * (w / 2 + 120)
            for k, (col, s) in enumerate((("#e8562a", 1.0), ("#f6a33a", 0.7), ("#ffe27a", 0.42))):
                fl = 1 + 0.12 * noise1(t * 6 + k, sd * 7)
                lean = 10 * noise1(t * 3, sd * 3 + k)
                p = D.smooth_poly([(x - 30 * s, 515), (x + 30 * s, 515), (x + 12 * s + lean, 470 - 30 * s), (x + lean * 1.6, 515 - 110 * s * fl), (x - 14 * s + lean, 470 - 30 * s)], k=0.5)
                D.shape(cv, p, col, 4 if k == 0 else 0)
            D.glow(cv, x, 470, 200, "#ffb04a", 90)
    sc.add(1.0, None, flames, emissive="inline")


def kit_desk_insert(sc, rng, prm, tod):
    """Top-down desk insert: a newspaper / letterhead / document filling the frame (diegetic text reads correctly)."""
    kind = prm.get("doc", "newspaper")

    def desk(cv):
        cv.drawRect(skia.Rect.MakeLTRB(-1500, -1500, 3500, 2500), D.fill("#7a4a30"))
        r = np.random.default_rng(int(rng.integers(1 << 30)))
        for y in range(-1500, 2500, 26):
            D.line(cv, [(-1500, y + r.uniform(-4, 4)), (3500, y + r.uniform(-4, 4))], 2, "#6a3e28", 150)
        if kind == "newspaper":
            D.shape(cv, D.rrect(330, 40, 1260, 1100, 8), "#efe6cf", 7)
            D.text(cv, prm.get("masthead", "LE CRIEUR DE PARIS"), 960, 190, 120, "#2a1d22")
            D.line(cv, [(380, 225), (1540, 225)], 5, "#2a1d22"); D.line(cv, [(380, 240), (1540, 240)], 2, "#2a1d22")
            D.text(cv, prm.get("date", "MAI 1925"), 960, 280, 36, "#5a4a3a")
            lines = prm.get("headline", ["LA TOUR EIFFEL", "EN MAUVAIS ÉTAT"])
            for i, ln in enumerate(lines):
                D.text(cv, ln, 960, 400 + i * 120, 110, "#2a1d22")
            y0 = 400 + len(lines) * 120 - 40
            D.shape(cv, D.rrect(400, y0, 520, 420, 4), "#d8cdb8", 4)
            eiffel(cv, 660, y0 + 400, 360, "#6a5a4a", 3, rust=prm.get("rust", 0.6), seed=3)
            for col in (960, 1260):
                for k in range(14):
                    D.line(cv, [(col, y0 + 10 + k * 30), (col + 250 - (k % 4) * 20, y0 + 10 + k * 30)], 6, "#9b8f7a")
        else:  # letterhead
            D.shape(cv, D.rrect(460, 30, 1000, 1200, 6), "#fbf6e8", 7)
            D.shape(cv, D.ellipse(960, 170, 70, 70), "#2f4f8a", 5)
            D.text(cv, "RF", 960, 192, 64, "#fbf6e8")
            D.text(cv, prm.get("org1", "MINISTÈRE DES POSTES"), 960, 320, 58, "#2a1d22")
            D.text(cv, prm.get("org2", "ET DES TÉLÉGRAPHES"), 960, 385, 58, "#2a1d22")
            D.line(cv, [(560, 420), (1360, 420)], 4, "#2a1d22")
            D.text(cv, prm.get("tag", "CONFIDENTIEL"), 960, 500, 50, "#b3263a")
            for k in range(11):
                D.line(cv, [(560, 570 + k * 44), (1360 - (k % 3) * 90, 570 + k * 44)], 7, "#a49a86")
    sc.add(1.0, desk)


def kit_paper_map(sc, rng, prm, tod):
    """Parchment map card for 'where/when' beats: Europe-ish blob with a pin on a named city."""
    def m(cv):
        cv.drawRect(skia.Rect.MakeLTRB(-1500, -1500, 3500, 2500), D.fill("#e9d8b0"))
        r = np.random.default_rng(int(rng.integers(1 << 30)))
        pts = [(960 + math.cos(a) * 520 * (1 + 0.22 * math.sin(a * 3 + 1) + 0.08 * math.sin(a * 7)),
                560 + math.sin(a) * 330 * (1 + 0.18 * math.cos(a * 4))) for a in np.linspace(0, 2 * math.pi, 22, endpoint=False)]
        D.shape(cv, D.smooth_poly(pts), "#cdb98a", 6)
        for _ in range(9):
            x, y = r.uniform(600, 1300), r.uniform(380, 760)
            D.line(cv, [(x, y), (x + r.uniform(-120, 120), y + r.uniform(-80, 80))], 3, "#a8935f")
        px, py = prm.get("pin", (900, 520))
        D.shape(cv, D.smooth_poly([(px, py), (px - 26, py - 50), (px, py - 76), (px + 26, py - 50)], k=0.6), "#b3263a", 5)
        cv.drawPath(D.ellipse(px, py - 52, 10, 10), D.fill("#fbf6e8"))
        D.text(cv, prm.get("label", "PARIS"), px, py + 70, 64, "#3b2230")
    sc.add(1.0, m)


def kit_night_forest(sc, rng, prm, tod):
    """Reference-style navy forest: soft triangular trees in 3 depths, glowing moon, bats, bokeh."""
    seed = int(rng.integers(1 << 30))

    def sky(cv, t):
        stars(cv, seed, 120, t)
        moon(cv, prm.get("moon_x", 1480), 200, 58)
    sc.sky(sky)
    # painted as night already, so these layers skip the night grade (emissive="inline" = ungraded, z-order kept)
    cols = [("#34559a", 0.3, 0.55), ("#284684", 0.6, 0.8), ("#1d356b", 0.85, 1.05)]

    def make_row(col, k):
        def row(cv):
            r = np.random.default_rng(seed + 10 + k)
            x = WORLD_X0
            while x < WORLD_X1:
                h = r.uniform(260, 520) * (0.7 + 0.25 * k); w = h * r.uniform(0.42, 0.55)
                base = GY - 40 - 90 * (2 - k)
                tri = D.smooth_poly([(x - w / 2, base), (x, base - h), (x + w / 2, base)], k=0.18)
                D.shape(cv, tri, col, 4.5 if k == 2 else 3.5, "#0a0f24")
                D.line(cv, [(x, base - h * 0.6), (x - w * 0.18, base - h * 0.35)], 2.5, D.shade(col, 0.12))
                x += w * r.uniform(0.55, 0.9)
        return row
    for k, (col, p, _) in enumerate(cols):
        sc.add(p, make_row(col, k), emissive="inline")

    def ground(cv):
        cv.drawRect(skia.Rect.MakeLTRB(WORLD_X0 - 800, GY - 40, WORLD_X1 + 800, 2400), D.fill("#22396e"))
        D.line(cv, [(WORLD_X0 - 800, GY - 40), (WORLD_X1 + 800, GY - 40)], 4, "#0a0f24")
    sc.add(1.0, ground, emissive="inline")

    def bats(cv, t):
        r = np.random.default_rng(seed + 99)
        for i in range(prm.get("bats", 3)):
            x = (r.uniform(0, 2400) + t * r.uniform(60, 110)) % 2600 - 300; y = r.uniform(120, 420) + 20 * math.sin(t * 2 + i)
            fl = math.sin(t * 14 + i) * 0.6
            for sd in (-1, 1):
                D.shape(cv, D.poly([(x, y), (x + sd * 26, y - 14 * fl - 4), (x + sd * 40, y + 2), (x + sd * 22, y + 4)]), "#0b0f20", 2, "#0b0f20")
            cv.drawPath(D.ellipse(x, y + 2, 7, 6), D.fill("#0b0f20"))
    sc.add(0.4, None, bats, emissive="inline")
    sc.add(0.0, None, lambda cv, t: bokeh(cv, t, seed, 34, "#cfe0ff", 80), emissive=True)


def kit_stone_interior(sc, rng, prm, tod):
    """Torch-lit brick interior with banners and a weapon/tool rack (castles, prisons, cellars, vaults)."""
    seed = int(rng.integers(1 << 30))
    stone, banner = prm.get("stone", "#9a8466"), prm.get("banner", "#a8323c")
    torches = prm.get("torches", [380, 1540])

    def wall(cv):
        cv.drawRect(skia.Rect.MakeLTRB(WORLD_X0, -1500, WORLD_X1, GY), D.fill(stone))
        r = np.random.default_rng(seed)
        bh, bw = 70, 150
        for row, y in enumerate(range(-1500, GY, bh)):
            off = 0 if row % 2 else bw // 2
            for x in range(WORLD_X0 - bw + off, WORLD_X1, bw):
                D.shape(cv, D.rrect(x + 4, y + 4, bw - 8, bh - 8, 5), D.mix_hex(stone, "#6f5c44", r.uniform(0, 0.4)), 3.5)
        for bx in prm.get("banners", [960]):
            D.shape(cv, D.poly([(bx - 110, 60), (bx + 110, 60), (bx + 110, 520), (bx, 460), (bx - 110, 520)]), banner, 5)
            D.shape(cv, D.ellipse(bx, 250, 54, 54), "#e0b440", 4)
            D.line(cv, [(bx - 130, 60), (bx + 130, 60)], 9, "#5a3a28")
        if prm.get("rack", True):
            rx = prm.get("rack_x", 1300)
            D.shape(cv, D.rrect(rx - 150, 560, 300, 26, 6), "#6b4a34", 4)
            D.shape(cv, D.rrect(rx - 150, 760, 300, 26, 6), "#6b4a34", 4)
            for k in range(5):
                x = rx - 120 + k * 60
                D.line(cv, [(x, 470), (x, 900)], 12); D.line(cv, [(x, 470), (x, 900)], 6, "#8a6a4a")
                D.shape(cv, D.poly([(x - 12, 480), (x, 430), (x + 12, 480)]), "#c9ccd6", 3.5)
        for tx in torches:
            D.shape(cv, D.rrect(tx - 14, 420, 28, 120, 5), "#5a3a28", 4)
            D.shape(cv, D.poly([(tx - 30, 420), (tx + 30, 420), (tx + 18, 455), (tx - 18, 455)]), "#3a2a20", 4)
    sc.add(0.9, wall)

    def floor(cv):
        cv.drawRect(skia.Rect.MakeLTRB(WORLD_X0 - 800, GY, WORLD_X1 + 800, 2400), D.fill("#6e5a44"))
        for y in range(GY, 1400, 60):
            D.line(cv, [(WORLD_X0 - 800, y), (WORLD_X1 + 800, y)], 2.5, "#5a4836")
        D.line(cv, [(WORLD_X0 - 800, GY), (WORLD_X1 + 800, GY)], 5)
    sc.add(1.0, floor)

    def flames(cv, t):
        for j, tx in enumerate(torches):
            for k, (col, s_) in enumerate((("#e8562a", 1.0), ("#f6a33a", 0.7), ("#ffe27a", 0.42))):
                fl = 1 + 0.12 * noise1(t * 6 + k, j * 7)
                lean = 8 * noise1(t * 3, j * 3 + k)
                p = D.smooth_poly([(tx - 26 * s_, 416), (tx + 26 * s_, 416), (tx + 10 * s_ + lean, 380 - 26 * s_),
                                   (tx + lean * 1.6, 416 - 95 * s_ * fl), (tx - 12 * s_ + lean, 380 - 26 * s_)], k=0.5)
                D.shape(cv, p, col, 3.5 if k == 0 else 0)
    sc.add(0.9, None, flames, emissive="inline")
    sc.add(0.9, None, lambda cv, t: [D.glow(cv, tx, 370, 260, "#ffb04a", 100 + int(12 * noise1(t * 3, tx))) for tx in torches], emissive=True)


def kit_office(sc, rng, prm, tod):
    """1920s-1980s office / police station: blinds, filing cabinets, desk lamp, wall clock, pinboard."""
    seed = int(rng.integers(1 << 30))
    wall = prm.get("wall", "#c9b48a")

    def back(cv):
        cv.drawRect(skia.Rect.MakeLTRB(WORLD_X0, -1500, WORLD_X1, GY), D.fill(wall))
        cv.drawRect(skia.Rect.MakeLTRB(WORLD_X0, GY - 260, WORLD_X1, GY), D.fill(D.shade(wall, -0.18)))
        D.line(cv, [(WORLD_X0, GY - 260), (WORLD_X1, GY - 260)], 5)
        wx = prm.get("window_x", 1350)
        D.shape(cv, D.rrect(wx - 260, 120, 520, 460, 6), "#f0d79a" if tod in ("day", "golden", "interior") else "#26346e", 6)
        for k in range(14):
            D.line(cv, [(wx - 250, 140 + k * 31), (wx + 250, 140 + k * 31)], 7, "#e8e0cc")
            D.line(cv, [(wx - 250, 146 + k * 31), (wx + 250, 146 + k * 31)], 1.5, "#9a8f78")
        for k in range(3):
            cx = prm.get("cabinets_x", 260) + k * 170
            D.shape(cv, D.rrect(cx - 75, GY - 420, 150, 420, 6), "#6f7d6a", 5)
            for d in range(4):
                D.shape(cv, D.rrect(cx - 60, GY - 405 + d * 102, 120, 88, 4), "#7f8f78", 3.5)
                D.shape(cv, D.rrect(cx - 18, GY - 370 + d * 102, 36, 9, 3), "#d9b45a", 2.5)
        pbx = prm.get("pinboard_x", 860)
        D.shape(cv, D.rrect(pbx - 200, 160, 400, 300, 8), "#b58a5a", 6)
        r = np.random.default_rng(seed)
        pins = []
        for k in range(6):
            x, y = pbx - 150 + r.uniform(0, 300), 200 + r.uniform(0, 220)
            D.shape(cv, D.rrect(x - 34, y - 24, 68, 48, 2), "#fbf6e8", 3)
            pins.append((x, y - 18))
        for a, b in zip(pins, pins[1:]):
            D.line(cv, [a, b], 3, "#b3263a")
        for x, y in pins:
            cv.drawPath(D.ellipse(x, y, 6, 6), D.fill("#b3263a"))
        D.shape(cv, D.ellipse(prm.get("clock_x", 560), 110, 56, 56), "#fbf6e8", 6)
    sc.add(0.85, back)

    def clock_hands(cv, t):
        cx = prm.get("clock_x", 560)
        a = t * 0.6
        D.line(cv, [(cx, 110), (cx + 34 * math.sin(a), 110 - 34 * math.cos(a))], 4)
        D.line(cv, [(cx, 110), (cx + 22 * math.sin(a / 12 + 2), 110 - 22 * math.cos(a / 12 + 2))], 6)
    sc.add(0.85, None, clock_hands)

    def floor(cv):
        cv.drawRect(skia.Rect.MakeLTRB(WORLD_X0 - 800, GY, WORLD_X1 + 800, 2400), D.fill("#8a6a4a"))
        for x in range(WORLD_X0 - 800, WORLD_X1 + 800, 90):
            D.line(cv, [(x, GY), (x - (x - 960) * 0.3, 1400)], 2, "#6f5238")
        D.line(cv, [(WORLD_X0 - 800, GY), (WORLD_X1 + 800, GY)], 5)
    sc.add(1.0, floor)
    if prm.get("desk", True):
        def desk(cv):
            dx, dy = prm.get("desk_x", 960), prm.get("desk_y", GY - 40)
            D.shape(cv, D.rrect(dx - 520, dy, 1040, 300, 10), "#6b4a34", 6)
            D.shape(cv, D.rrect(dx - 560, dy - 30, 1120, 44, 10), "#7f5a3e", 6)
            D.shape(cv, D.rrect(dx + 220, dy - 64, 150, 36, 4), "#fbf6e8", 3.5)
            D.tube(cv, [(dx - 380, dy - 30), (dx - 380, dy - 150), (dx - 300, dy - 200)], 5, "#2f6d5a", 4)
            D.shape(cv, D.poly([(dx - 330, dy - 220), (dx - 230, dy - 180), (dx - 270, dy - 150), (dx - 350, dy - 190)]), "#2f6d5a", 4)
        sc.add(1.18, desk, front=True)
        sc.add(1.18, None, lambda cv, t: D.glow(cv, prm.get("desk_x", 960) - 280, prm.get("desk_y", GY - 40) - 120, 220, "#ffe2a0", 110), emissive=True)


def kit_sea(sc, rng, prm, tod):
    """Open sea with animated layered waves and an optional ship silhouette (voyages, wrecks, survival)."""
    seed = int(rng.integers(1 << 30))

    def sky(cv, t):
        if TOD[tod]["moon"]:
            stars(cv, seed, 100, t); moon(cv, 1450, 190)
        else:
            for i, (x, y, s_) in enumerate(((300, 160, 1.2), (1200, 110, 1.0), (1900, 210, 1.3))):
                cloud(cv, (x + t * 10 * (1 + i % 2) + 400) % 2900 - 500, y, s_)
    sc.sky(sky)
    if prm.get("ship", True):
        def ship(cv):
            x, y = prm.get("ship_x", 1250), GY - 260
            D.shape(cv, D.poly([(x - 260, y), (x + 300, y), (x + 230, y + 90), (x - 210, y + 90)]), "#3a2a30", 5)
            D.shape(cv, D.rrect(x - 140, y - 70, 260, 70, 6), "#efe6cf", 5)
            for k, fx in enumerate((x - 80, x + 40)):
                D.shape(cv, D.rrect(fx - 22, y - 170, 44, 100, 4), "#c9862a", 5)
                D.shape(cv, D.rrect(fx - 22, y - 170, 44, 20, 4), "#2a1d22", 4)
            for k in range(6):
                cv.drawPath(D.ellipse(x - 110 + k * 40, y - 36, 7, 7), D.fill("#4e6283"))
        sc.add(0.35, ship)
    cols = ["#4f86b8", "#3d72a6", "#2f5f92", "#244e7e"]
    for k, col in enumerate(cols):
        p = 0.45 + 0.2 * k
        def waves(cv, t, k=k, col=col):
            base = GY - 220 + k * 90
            pts = [(WORLD_X0 - 800, 2400)]
            for i in range(0, 120):
                x = WORLD_X0 - 800 + i * 60
                pts.append((x, base + 16 * math.sin(x * 0.012 + t * (1.1 + 0.25 * k) + k) + 8 * math.sin(x * 0.031 - t * 0.7)))
            pts.append((WORLD_X1 + 800, 2400))
            path = D.poly(pts)
            D.shape(cv, path, col, 4, "#1c3550")
        sc.add(p, None, waves)


KITS = {"paris_street": kit_paris_street, "eiffel_plaza": kit_eiffel_plaza, "hotel_salon": kit_hotel_salon,
        "title_wall": kit_title_wall, "desk_insert": kit_desk_insert, "paper_map": kit_paper_map,
        "night_forest": kit_night_forest, "stone_interior": kit_stone_interior, "office": kit_office, "sea": kit_sea}


# ---------------- kits added for "10 real-life mysteries" (generic, reusable) ----------------

def water_layers(sc, base_y, cols=("#4f86b8", "#3d72a6", "#2f5f92", "#244e7e"), p0=0.45, dp=0.2, gap=90, amp=16):
    """Animated layered water (shared by lake / island / sailing kits)."""
    for k, col in enumerate(cols):
        def waves(cv, t, k=k, col=col):
            base = base_y + k * gap
            pts = [(WORLD_X0 - 800, 2400)]
            for i in range(120):
                x = WORLD_X0 - 800 + i * 60
                pts.append((x, base + amp * math.sin(x * 0.012 + t * (1.1 + 0.25 * k) + k) + amp / 2 * math.sin(x * 0.031 - t * 0.7)))
            pts.append((WORLD_X1 + 800, 2400))
            D.shape(cv, D.poly(pts), col, 4, "#1c3550")
        sc.add(p0 + dp * k, None, waves)


def day_sky(sc, seed, tod, clouds=((300, 160, 1.2), (1200, 110, 1.0), (1900, 210, 1.3)), moon_x=1450):
    def sky(cv, t):
        if TOD[tod]["moon"]:
            stars(cv, seed, 100, t); moon(cv, moon_x, 190)
        else:
            for i, (x, y, s_) in enumerate(clouds):
                cloud(cv, (x + t * 10 * (1 + i % 2) + 400) % 2900 - 500, y, s_)
    sc.sky(sky)


def ridge(cv, y, amp, col, rng, step=180, snow=None, x0=WORLD_X0 - 800, x1=WORLD_X1 + 800, ink=4):
    pts = [(x0, 2400)]
    x = x0
    while x < x1:
        pts.append((x, y - rng.uniform(0.3, 1.0) * amp)); x += step * rng.uniform(0.7, 1.3)
    pts.append((x1, 2400))
    D.shape(cv, D.poly(pts), col, ink)
    if snow:
        for (px, py), (qx, qy) in zip(pts[1:-1], pts[2:-1]):
            if py < y - amp * 0.7:
                D.shape(cv, D.poly([(px - 50, py + 60), (px, py), (px + 50, py + 60)]), snow, 3)


def bell_tower(cv, x, base_y, h=620, w=130):
    """Romanesque stone campanile with a pointed roof and arched bell openings."""
    D.shape(cv, D.rrect(x - w / 2, base_y - h, w, h + 300, 4), "#d9cbb0", 5)
    r = np.random.default_rng(int(x))
    for k in range(int(h // 46)):
        y = base_y - h + 30 + k * 46
        D.line(cv, [(x - w / 2, y), (x + w / 2, y)], 2, "#b3a387")
        xo = x - w / 2 + (20 if k % 2 else 50)
        D.line(cv, [(xo, y), (xo, y + 46)], 2, "#b3a387")
    for k in range(2):
        y = base_y - h + 70 + k * 120
        for dx in (-30, 30):
            D.shape(cv, D.rrect(x + dx - 16, y, 32, 70, 15), "#3b2f35", 3.5)
    D.shape(cv, D.poly([(x - w / 2 - 12, base_y - h), (x + w / 2 + 12, base_y - h), (x, base_y - h - 260)]), "#6f7d93", 5)
    D.shape(cv, D.rrect(x - 4, base_y - h - 310, 8, 56, 2), "#3b2230", 0)
    D.line(cv, [(x - 18, base_y - h - 290), (x + 18, base_y - h - 290)], 6)


def cottage(cv, x, base_y, w, h, wall, roof, rng, lit=False):
    D.shape(cv, D.rrect(x, base_y - h, w, h + 40, 3), wall, 4)
    D.shape(cv, D.poly([(x - 20, base_y - h), (x + w / 2, base_y - h - w * 0.45), (x + w + 20, base_y - h)]), roof, 4)
    D.shape(cv, D.rrect(x + w * 0.4, base_y - 80, w * 0.2, 80, 4), "#6b4a34", 3)
    for wx in (x + w * 0.12, x + w * 0.7):
        D.shape(cv, D.rrect(wx, base_y - h + 30, w * 0.18, h * 0.3, 3), "#ffd77a" if lit else "#4e6283", 3)


def kit_lake(sc, rng, prm, tod):
    """Mountain lake. mode: lake | ice | village (before the flood). alpine/tropical hills, optional bell tower,
    optional rolling gas cloud (gas: true) for a limnic eruption."""
    seed = int(rng.integers(1 << 30))
    alpine = prm.get("hills", "alpine") == "alpine"
    mode = prm.get("mode", "lake")
    tx = prm.get("tower_x", 1180)
    day_sky(sc, seed, tod)

    def far(cv):
        r = np.random.default_rng(seed + 1)
        if alpine:
            ridge(cv, GY - 380, 420, "#8b94ad", r, 260, snow="#f4f6fb")
        else:
            ridge(cv, GY - 300, 240, "#6f9a5e", r, 320)
    sc.add(0.2, far)

    def mid(cv):
        r = np.random.default_rng(seed + 2)
        ridge(cv, GY - 230, 160, "#5f8a5a" if alpine else "#4f8a4a", r, 220)
        for _ in range(26):
            tree(cv, r.uniform(WORLD_X0, WORLD_X1), GY - 200 + r.uniform(0, 40), r.uniform(0.45, 0.7), r, "#3f7a3e")
    sc.add(0.45, mid)

    if mode == "village":
        def village(cv):
            r = np.random.default_rng(seed + 3)
            cv.drawRect(skia.Rect.MakeLTRB(WORLD_X0 - 800, GY - 140, WORLD_X1 + 800, 2400), D.fill("#8cbf6a"))
            D.line(cv, [(WORLD_X0 - 800, GY - 140), (WORLD_X1 + 800, GY - 140)], 4)
            x = -500
            while x < 2500:
                if abs(x + 110 - tx) > 200:
                    cottage(cv, x, GY - 60, r.uniform(170, 230), r.uniform(120, 170), ["#f0e2c4", "#efe6cf", "#e9d6b4"][int(r.integers(3))],
                            ["#b8563a", "#8a4a3a", "#6f7d93"][int(r.integers(3))], r, lit=TOD[tod]["lights"])
                x += r.uniform(260, 340)
            if prm.get("tower", True):
                D.shape(cv, D.rrect(tx - 220, GY - 220, 300, 200, 3), "#f0e2c4", 4)
                D.shape(cv, D.poly([(tx - 240, GY - 220), (tx - 70, GY - 330), (tx + 100, GY - 220)]), "#6f7d93", 4)
                bell_tower(cv, tx + 120, GY - 40, 520, 110)
        sc.add(0.8, village)
    else:
        if prm.get("tower", False):
            sc.add(0.62, lambda cv: bell_tower(cv, tx, GY - 150, 560, 120))
        if mode == "ice":
            def ice(cv):
                cv.drawRect(skia.Rect.MakeLTRB(WORLD_X0 - 800, GY - 140, WORLD_X1 + 800, 2400), D.fill("#e4eef6"))
                D.line(cv, [(WORLD_X0 - 800, GY - 140), (WORLD_X1 + 800, GY - 140)], 4)
                r = np.random.default_rng(seed + 4)
                for _ in range(40):
                    x, y = r.uniform(WORLD_X0, WORLD_X1), r.uniform(GY - 120, 1300)
                    D.line(cv, [(x, y), (x + r.uniform(40, 160), y + r.uniform(-10, 10))], 2.5, "#b9cfe0")
            sc.add(1.0, ice)
        else:
            cols = ("#5d9bc4", "#4d8ab6", "#3f79a6", "#336896") if alpine else ("#4f8a8a", "#427a7c", "#386c6e", "#2d5e60")
            water_layers(sc, GY - 150, cols, 0.62, 0.14, 70, 10)
    if prm.get("gas", False):
        def gas(cv, t):  # pale CO2 cloud spilling out and rolling right, hugging the ground
            for k in range(14):
                x = (k * 210 + 90 * t) % 2940 - 500  # frames get absolute time, so wrap to stay on screen
                y = GY - 120 + 30 * math.sin(k * 1.7 + t)
                r_ = 150 + 40 * math.sin(k * 2.3)
                cv.drawPath(D.ellipse(x, y, r_ * 1.4, r_ * 0.6), D.fill("#e8eef0", 150))
        sc.add(0.9, None, gas)


def kit_island(sc, rng, prm, tod):
    """mode far: a green island with a lighthouse in the sea. mode jungle: forest floor crawling with golden snakes."""
    seed = int(rng.integers(1 << 30))
    day_sky(sc, seed, tod)
    if prm.get("mode", "far") == "far":
        def island(cv):
            r = np.random.default_rng(seed + 1)
            cx = prm.get("island_x", 960)
            D.shape(cv, D.smooth_poly([(cx - 620, GY - 150), (cx - 420, GY - 330), (cx - 120, GY - 470), (cx + 200, GY - 420),
                                       (cx + 480, GY - 300), (cx + 640, GY - 150)], k=0.45), "#4f8a4a", 5)
            for _ in range(30):
                x = cx + r.uniform(-480, 480); y = GY - 160 - (1 - abs(x - cx) / 560) * r.uniform(150, 300)
                D.shape(cv, D.ellipse(x, y, r.uniform(40, 70), r.uniform(30, 50)), D.mix_hex("#3f7a3e", "#5f9a48", r.uniform()), 3)
            D.shape(cv, D.poly([(cx - 650, GY - 150), (cx - 560, GY - 210), (cx - 460, GY - 150)]), "#8a7a6a", 4)
            lx, ly = cx + 260, GY - 400
            D.shape(cv, D.poly([(lx - 22, ly), (lx + 22, ly), (lx + 14, ly - 130), (lx - 14, ly - 130)]), "#fbf6e8", 4)
            for k in range(2):
                D.shape(cv, D.rrect(lx - 20 + k * 3, ly - 40 - k * 50, 40 - k * 6, 18, 2), "#b3263a", 3)
            D.shape(cv, D.rrect(lx - 16, ly - 160, 32, 30, 4), "#ffe27a", 3.5)
        sc.add(0.4, island)
        water_layers(sc, GY - 160)
    else:
        def floor(cv):
            r = np.random.default_rng(seed + 2)
            cv.drawRect(skia.Rect.MakeLTRB(WORLD_X0 - 800, -1500, WORLD_X1 + 800, 2400), D.fill("#2f5a34"))
            for _ in range(70):
                x, y = r.uniform(WORLD_X0, WORLD_X1), r.uniform(-200, GY - 200)
                D.shape(cv, D.ellipse(x, y, r.uniform(60, 130), r.uniform(40, 90)), D.mix_hex("#3f7a3e", "#4f8a4a", r.uniform()), 3)
            cv.drawRect(skia.Rect.MakeLTRB(WORLD_X0 - 800, GY - 120, WORLD_X1 + 800, 2400), D.fill("#7a6a4a"))
            D.line(cv, [(WORLD_X0 - 800, GY - 120), (WORLD_X1 + 800, GY - 120)], 4)
            for _ in range(80):
                x, y = r.uniform(WORLD_X0, WORLD_X1), r.uniform(GY - 100, 1350)
                D.shape(cv, D.ellipse(x, y, r.uniform(10, 26), r.uniform(5, 10)), "#9a7a4a", 2)
        sc.add(1.0, floor)
        n = prm.get("snakes", 9)

        def snakes(cv, t):
            r = np.random.default_rng(seed + 3)
            for i in range(n):
                x0, y = r.uniform(-300, 2200), r.uniform(GY - 80, 1280)
                sp, ph = r.uniform(20, 45) * (1 if i % 2 else -1), r.uniform(0, 6)
                x = (x0 + sp * t + 400) % 2900 - 500
                pts = [(x - sp / abs(sp) * k * 16, y + 12 * math.sin(k * 0.6 + t * 4 + ph)) for k in range(14)]
                D.tube(cv, pts, 9, "#d9a83a", 3.5)
                hx, hy = pts[0]
                D.shape(cv, D.ellipse(hx, hy, 15, 10), "#c9962a", 3.5)
                cv.drawPath(D.ellipse(hx + 6 * (1 if sp > 0 else -1), hy - 3, 2.5, 2.5), D.fill("#1a1014"))
        sc.add(1.0, None, snakes)

        def leaves(cv):
            for x in (-250, 2150):
                for k in range(5):
                    a = -1.2 + k * 0.6
                    D.shape(cv, D.smooth_poly([(x, 1200), (x + math.cos(a) * 420, 1200 + math.sin(a) * 420 - 120),
                                               (x + math.cos(a) * 520, 1200 + math.sin(a) * 520)], k=0.5), "#2a5a2e", 4)
        sc.add(1.3, leaves, front=True)


def kit_countryside(sc, rng, prm, tod):
    """Open country with a building. building: farm | castle (coral-stone walls) | school | none;
    trees: oak | palm | acacia; meat: true rains red chunks."""
    seed = int(rng.integers(1 << 30))
    trees = prm.get("trees", "oak")
    grass = {"oak": "#8cbf6a", "palm": "#9cc46a", "acacia": "#c9b45a"}[trees]
    day_sky(sc, seed, tod)

    def far(cv):
        r = np.random.default_rng(seed + 1)
        ridge(cv, GY - 230, 120, D.shade(grass, -0.12), r, 360)
    sc.add(0.25, far)

    def trees_fn(cv):
        r = np.random.default_rng(seed + 2)
        for i in range(18):
            x = WORLD_X0 + i * 300 + r.uniform(-60, 60)
            if trees == "palm":
                D.tube(cv, [(x, GY - 110), (x + 20, GY - 300), (x + 40, GY - 420)], 9, "#8a6a4a", 4)
                for k in range(6):
                    a = -math.pi + k * math.pi / 5
                    D.shape(cv, D.smooth_poly([(x + 40, GY - 420), (x + 40 + math.cos(a) * 110, GY - 450 + math.sin(a) * 40),
                                               (x + 40 + math.cos(a) * 160, GY - 400 + abs(math.cos(a)) * 30)], k=0.5), "#3f8a4a", 3.5)
            elif trees == "acacia":
                D.tube(cv, [(x, GY - 110), (x + 10, GY - 260)], 8, "#6b4a34", 4)
                D.shape(cv, D.smooth_poly([(x - 150, GY - 270), (x - 60, GY - 330), (x + 80, GY - 335), (x + 170, GY - 275), (x, GY - 255)], k=0.4), "#6f9a3e", 4)
            else:
                tree(cv, x, GY - 110, r.uniform(0.6, 0.9), r, "#4f8a4a")
    sc.add(0.5, trees_fn)

    def ground(cv):
        cv.drawRect(skia.Rect.MakeLTRB(WORLD_X0 - 800, GY - 110, WORLD_X1 + 800, 2400), D.fill(grass))
        D.line(cv, [(WORLD_X0 - 800, GY - 110), (WORLD_X1 + 800, GY - 110)], 4)
        r = np.random.default_rng(seed + 3)
        for _ in range(140):
            x, y = r.uniform(WORLD_X0, WORLD_X1), r.uniform(GY - 90, 1300)
            D.line(cv, [(x, y), (x + 4, y - 10), (x + 8, y)], 2, D.shade(grass, -0.25))
        b = prm.get("building", "farm"); bx = prm.get("building_x", 1250)
        if b == "farm":
            cottage(cv, bx - 200, GY - 100, 400, 230, "#f0e2c4", "#8a3a2a", r)
            D.shape(cv, D.rrect(bx + 210, GY - 300, 60, 200, 4), "#b85a3a", 4)
            for k in range(9):  # fence
                fx = bx - 1000 + k * 90
                D.shape(cv, D.rrect(fx, GY - 160, 14, 80, 3), "#c9a46a", 3)
            D.line(cv, [(bx - 1000, GY - 140), (bx - 280, GY - 140)], 6, "#c9a46a"); D.line(cv, [(bx - 1000, GY - 110), (bx - 280, GY - 110)], 6, "#c9a46a")
        elif b == "castle":
            for k in range(7):
                wx = bx - 700 + k * 200
                D.shape(cv, D.rrect(wx, GY - 330, 200, 240, 6), "#d8cba8", 4)
                for j in range(5):
                    cv.drawPath(D.ellipse(wx + 30 + j * 35, GY - 290 + (j * 53) % 180, 7, 5), D.fill("#b8a888"))
            D.shape(cv, D.rrect(bx - 120, GY - 520, 240, 430, 8), "#cfc19c", 5)
            for k in range(4):
                D.shape(cv, D.rrect(bx - 120 + k * 64, GY - 560, 48, 44, 4), "#cfc19c", 4)
            D.shape(cv, D.rrect(bx - 30, GY - 430, 60, 90, 28), "#3b2f35", 3.5)
            mx, my = bx - 520, GY - 520
            D.shape(cv, D.ellipse(mx, my, 90, 90), "#d8cba8", 5)
            cv.drawPath(D.ellipse(mx + 40, my - 10, 70, 80), D.fill("#7fc4e8"))
        elif b == "school":
            D.shape(cv, D.rrect(bx - 380, GY - 300, 760, 200, 4), "#efe2c4", 4)
            D.shape(cv, D.poly([(bx - 410, GY - 300), (bx + 410, GY - 300), (bx + 340, GY - 380), (bx - 340, GY - 380)]), "#b8863a", 4)
            for k in range(5):
                D.shape(cv, D.rrect(bx - 330 + k * 140, GY - 260, 80, 80, 4), "#4e6283", 3)
            D.shape(cv, D.rrect(bx - 30, GY - 400, 8, 120, 2), "#5a4a3a", 0)
    sc.add(1.0, ground)

    if prm.get("tripod", False):
        def tripod(cv):
            tx = prm.get("tripod_x", 500)
            for dx in (-120, 0, 120):
                D.line(cv, [(tx, GY - 520), (tx + dx, GY - 90)], 9, "#6b4a34")
            D.line(cv, [(tx, GY - 520), (tx, GY - 300)], 3)
            D.shape(cv, D.rrect(tx - 90, GY - 300, 180, 120, 8), "#d8cba8", 4)
        sc.add(1.0, tripod)

    if prm.get("meat", False):
        def meat(cv, t):
            r = np.random.default_rng(seed + 9)
            for i in range(40):
                x, sp, ph = r.uniform(-200, 2200), r.uniform(300, 520), r.uniform(0, 1400)
                y = (ph + sp * t) % 1400 - 300
                rot = (t * 3 + i) % 6.28
                w_, h_ = r.uniform(14, 26), r.uniform(9, 16)
                cv.save(); cv.translate(x, y); cv.rotate(math.degrees(rot))
                D.shape(cv, D.smooth_poly([(-w_, 0), (0, -h_), (w_, -h_ * 0.3), (w_ * 0.6, h_), (-w_ * 0.5, h_)], k=0.6), "#c0474a", 3)
                cv.drawPath(D.ellipse(-w_ * 0.2, -h_ * 0.2, w_ * 0.3, h_ * 0.25), D.fill("#f3d2c6"))
                cv.restore()
        sc.add(1.05, None, meat)
    if prm.get("vultures", False):
        def vultures(cv, t):
            for i in range(5):
                x = (300 + i * 380 + t * 70) % 2600 - 300; y = 140 + 50 * math.sin(t * 0.8 + i * 1.3)
                fl = math.sin(t * 5 + i) * 0.5
                for sd in (-1, 1):
                    D.shape(cv, D.poly([(x, y), (x + sd * 50, y - 22 * fl - 6), (x + sd * 80, y + 4), (x + sd * 40, y + 8)]), "#2a2028", 2)
                cv.drawPath(D.ellipse(x, y + 2, 12, 9), D.fill("#2a2028")); cv.drawPath(D.ellipse(x + 13, y - 2, 5, 5), D.fill("#c95f5a"))
        sc.add(0.3, None, vultures)


def kit_sailing(sc, rng, prm, tod):
    """19th-century brigantine. mode far: drifting under ragged sail on open sea; mode deck: its empty deck."""
    seed = int(rng.integers(1 << 30))
    day_sky(sc, seed, tod)

    def brig(cv, t, x, y, s):
        sway = 2.5 * math.sin(t * 0.9)
        cv.save(); cv.translate(x, y); cv.rotate(sway); cv.scale(s, s)
        D.shape(cv, D.poly([(-300, 0), (320, 0), (260, 90), (-240, 90)]), "#4a3228", 5)
        D.line(cv, [(-290, 22), (310, 22)], 4, "#c9a46a")
        for mx, mh in ((-90, 430), (130, 470)):
            D.line(cv, [(mx, 0), (mx, -mh)], 9, "#5a3a28")
        D.shape(cv, D.poly([(-200, -380), (20, -380), (40, -230), (-210, -240)]), "#efe6cf", 4)
        D.shape(cv, D.poly([(30, -420), (230, -420), (240, -330), (40, -300)]), "#e8dcc0", 4)
        D.shape(cv, D.poly([(140, -250), (300, -60), (140, -60)]), "#efe6cf", 4)
        D.line(cv, [(130, -470), (360, -10)], 3)
        cv.restore()
    if prm.get("mode", "far") == "far":
        sc.add(0.42, None, lambda cv, t: brig(cv, t, prm.get("ship_x", 1100), GY - 190, prm.get("ship_s", 0.9)))
        water_layers(sc, GY - 160)
    else:
        def sea_far(cv, t):
            pts = [(WORLD_X0 - 800, 2400)] + [(WORLD_X0 - 800 + i * 60, 560 + 6 * math.sin(i * 0.7 + t)) for i in range(120)] + [(WORLD_X1 + 800, 2400)]
            D.shape(cv, D.poly(pts), "#3d72a6", 3, "#1c3550")
        sc.add(0.3, None, sea_far)

        def deck(cv):
            D.shape(cv, D.rrect(WORLD_X0 - 800, GY - 260, WORLD_X1 - WORLD_X0 + 1600, 70, 6), "#6b4a34", 5)
            for x in range(WORLD_X0 - 800, WORLD_X1 + 800, 120):
                D.shape(cv, D.rrect(x, GY - 320, 18, 70, 3), "#6b4a34", 3)
            D.line(cv, [(WORLD_X0 - 800, GY - 320), (WORLD_X1 + 800, GY - 320)], 8, "#5a3a28")
            cv.drawRect(skia.Rect.MakeLTRB(WORLD_X0 - 800, GY - 190, WORLD_X1 + 800, 2400), D.fill("#b8865a"))
            for y in range(GY - 190, 1400, 46):
                D.line(cv, [(WORLD_X0 - 800, y), (WORLD_X1 + 800, y)], 2.5, "#9a6e48")
            D.line(cv, [(WORLD_X0 - 800, GY - 190), (WORLD_X1 + 800, GY - 190)], 4)
            mx = prm.get("mast_x", 1400)
            D.shape(cv, D.rrect(mx - 26, -1500, 52, GY + 1400, 6), "#6b4a34", 5)
            for k in range(3):
                D.line(cv, [(mx, -400 + k * 200), (mx + 600 - k * 150, GY - 300)], 3, "#8a6a4a")
            for k, bx in enumerate((300, 380, 340)):
                by = GY - 60 - (k // 2) * 110
                D.shape(cv, D.rrect(bx - 50 + k * 30, by - 110, 100, 110, 20), "#9a6a3a", 4)
                D.line(cv, [(bx - 50 + k * 30, by - 75), (bx + 50 + k * 30, by - 75)], 3)
            D.shape(cv, D.rrect(780, GY - 120, 320, 90, 6), "#5a3a28", 4)
            D.shape(cv, D.rrect(800, GY - 105, 280, 60, 4), "#2a1d22", 3)
        sc.add(1.0, deck)


def kit_airport(sc, rng, prm, tod):
    """1980s airport terminal: tall windows onto parked planes, a departures board, rows of seats (one red bench)."""
    seed = int(rng.integers(1 << 30))

    def back(cv):
        cv.drawRect(skia.Rect.MakeLTRB(WORLD_X0, -1500, WORLD_X1, GY), D.fill("#d8d2c4"))
        for wx in range(WORLD_X0, WORLD_X1, 420):
            D.shape(cv, D.rrect(wx + 20, 60, 380, 560, 4), "#9fd0ea", 5)
            cv.drawRect(skia.Rect.MakeXYWH(wx + 22, 470, 376, 148), D.fill("#9a9a8a"))
            px = wx + 210
            D.shape(cv, D.rrect(px - 150, 430, 300, 46, 23), "#f7f3ea", 3.5)
            D.shape(cv, D.poly([(px - 40, 455), (px + 40, 455), (px - 10, 520), (px - 60, 520)]), "#e8e2d4", 3)
            D.shape(cv, D.poly([(px + 110, 435), (px + 150, 360), (px + 170, 360), (px + 150, 440)]), "#b3263a", 3)
            D.line(cv, [(wx + 210, 60), (wx + 210, 620)], 5)
        bx = prm.get("board_x", 960)
        D.shape(cv, D.rrect(bx - 260, 120, 520, 260, 8), "#2a2730", 5)
        D.text(cv, "DEPARTURES", bx, 175, 40, "#ffd23a")
        for k, row in enumerate(("LONDON   10:40", "TEHRAN   11:15", "NEW YORK 12:05", "ROME     13:30")):
            D.text(cv, row, bx, 230 + k * 40, 30, "#f7f3ea")
        cv.drawRect(skia.Rect.MakeLTRB(WORLD_X0, GY - 120, WORLD_X1, GY), D.fill("#b8b0a0"))
        D.line(cv, [(WORLD_X0, GY - 120), (WORLD_X1, GY - 120)], 4)
    sc.add(0.85, back)

    def floor(cv):
        cv.drawRect(skia.Rect.MakeLTRB(WORLD_X0 - 800, GY, WORLD_X1 + 800, 2400), D.fill("#e8e2d4"))
        for x in range(WORLD_X0 - 800, WORLD_X1 + 800, 110):
            D.line(cv, [(x, GY), (x - (x - 960) * 0.35, 1400)], 2, "#c9c1b0")
        for y in (GY + 60, GY + 150, GY + 270):
            D.line(cv, [(WORLD_X0 - 800, y), (WORLD_X1 + 800, y)], 2, "#c9c1b0")
        D.line(cv, [(WORLD_X0 - 800, GY), (WORLD_X1 + 800, GY)], 4)
    sc.add(1.0, floor)

    def seats(cv):
        rx = prm.get("red_x", 960)
        for k, sx in enumerate(range(WORLD_X0 + 100, WORLD_X1, 700)):
            col = "#c0392b" if abs(sx + 250 - rx) < 360 else "#6f7d93"
            for j in range(4):
                x = sx + j * 125
                D.shape(cv, D.rrect(x, GY - 150, 110, 110, 14), col, 4)
                D.shape(cv, D.rrect(x - 4, GY - 60, 118, 34, 10), D.shade(col, -0.1), 4)
            D.line(cv, [(sx - 10, GY - 20), (sx + 500, GY - 20)], 8, "#5a5a62")
    sc.add(0.95, seats)


def kit_sky(sc, rng, prm, tod):
    """High altitude: clouds streaming past, optional airliner (plane: whole | broken | none), farmland far below
    (tilt the camera down past y ~1500 to see it)."""
    seed = int(rng.integers(1 << 30))

    def clouds(cv, t, k):
        r = np.random.default_rng(seed + k)
        sp = 60 + 90 * k
        for i in range(10):
            x = (r.uniform(0, 2900) - sp * t) % 2900 - 500; y = r.uniform(-400, 1500)
            cloud(cv, x, y, r.uniform(1.4, 2.6) * (0.7 + 0.3 * k), 230)
    for k in range(3):
        sc.add(0.3 + 0.3 * k, None, lambda cv, t, k=k: clouds(cv, t, k))

    def ground(cv):
        r = np.random.default_rng(seed + 9)
        cv.drawRect(skia.Rect.MakeLTRB(WORLD_X0 - 800, 1250, WORLD_X1 + 800, 4000), D.fill("#8cbf6a"))
        for i in range(60):
            x, y = r.uniform(WORLD_X0 - 800, WORLD_X1 + 800), r.uniform(1270, 3600)
            cv.drawRect(skia.Rect.MakeXYWH(x, y, r.uniform(120, 300), r.uniform(60, 160)),
                        D.fill(["#a8c97a", "#d8c47a", "#7fae5a", "#c9a46a"][int(r.integers(4))]))
        D.line(cv, [(WORLD_X0 - 800, 1250), (WORLD_X1 + 800, 1250)], 4)
    sc.add(0.5, ground)
    plane = prm.get("plane", "whole")
    if plane != "none":
        def jet(cv, t):
            x, y = prm.get("plane_x", 960), 520 + 8 * math.sin(t * 1.3)
            if plane == "broken":
                cv.save(); cv.translate(x - 160, y + 30); cv.rotate(-10 + 3 * math.sin(t * 1.7))  # absolute t: wobble, not drift
            else:
                cv.save(); cv.translate(x, y)
            D.shape(cv, D.rrect(-320, -40, 520 if plane == "broken" else 640, 80, 40), "#f7f3ea", 5)
            D.shape(cv, D.poly([(-60, 0), (60, 0), (-60, 190), (-130, 190)]), "#e8e2d4", 4)
            for k in range(8):
                cv.drawPath(D.ellipse(-250 + k * 52, -8, 9, 11), D.fill("#4e6283"))
            D.line(cv, [(-320, 20), (200 if plane == "broken" else 320, 20)], 5, "#2f4f8a")
            cv.restore()
            if plane == "whole":
                D.shape(cv, D.poly([(x + 260, y - 30), (x + 320, y - 170), (x + 360, y - 170), (x + 330, y - 30)]), "#2f4f8a", 4)
            else:  # the tail section tumbling away on its own
                cv.save(); cv.translate(x + 420, y + 140); cv.rotate(28 + 6 * math.sin(t * 2.3))
                D.shape(cv, D.rrect(-60, -40, 160, 80, 30), "#f7f3ea", 5)
                D.shape(cv, D.poly([(40, -30), (90, -160), (130, -160), (110, -30)]), "#2f4f8a", 4)
                cv.restore()
        sc.add(0.75, None, jet)


def kit_classroom(sc, rng, prm, tod):
    """1960s classroom: blackboard (board text param), windows, wooden desks in front."""
    wall = prm.get("wall", "#e9d9a8")

    def back(cv):
        cv.drawRect(skia.Rect.MakeLTRB(WORLD_X0, -1500, WORLD_X1, GY), D.fill(wall))
        cv.drawRect(skia.Rect.MakeLTRB(WORLD_X0, GY - 220, WORLD_X1, GY), D.fill(D.shade(wall, -0.2)))
        D.line(cv, [(WORLD_X0, GY - 220), (WORLD_X1, GY - 220)], 5)
        D.shape(cv, D.rrect(560, 160, 800, 400, 8), "#6b4a34", 6)
        D.shape(cv, D.rrect(580, 180, 760, 360, 4), "#2f5a44", 4)
        D.text(cv, prm.get("board", "LESSON 1"), 960, 330, 64, "#f2f0e6")
        D.line(cv, [(640, 400), (1280, 400)], 4, "#cfd8cf")
        for wx in (-300, 160, 1700, 2160):
            D.shape(cv, D.rrect(wx, 140, 280, 380, 6), "#9fd0ea", 5)
            D.line(cv, [(wx + 140, 140), (wx + 140, 520)], 5); D.line(cv, [(wx, 330), (wx + 280, 330)], 5)
    sc.add(0.85, back)

    def floor(cv):
        cv.drawRect(skia.Rect.MakeLTRB(WORLD_X0 - 800, GY, WORLD_X1 + 800, 2400), D.fill("#a07a52"))
        for x in range(WORLD_X0 - 800, WORLD_X1 + 800, 90):
            D.line(cv, [(x, GY), (x - (x - 960) * 0.3, 1400)], 2, "#86643f")
        D.line(cv, [(WORLD_X0 - 800, GY), (WORLD_X1 + 800, GY)], 5)
    sc.add(1.0, floor)
    if prm.get("desks", True):
        def desks(cv):
            for x in (-200, 420, 1040, 1660):
                D.shape(cv, D.rrect(x, GY + 10, 420, 46, 8), "#8a5a34", 5)
                D.shape(cv, D.rrect(x + 30, GY + 56, 26, 180, 4), "#6b4a34", 4)
                D.shape(cv, D.rrect(x + 364, GY + 56, 26, 180, 4), "#6b4a34", 4)
        sc.add(1.2, desks, front=True)


def kit_japan_town(sc, rng, prm, tod):
    """1940s Japanese town: low wooden houses with tiled roofs, green hills, a factory chimney; blast: a distant
    bright glow on the horizon (kept symbolic: no damage, no people)."""
    seed = int(rng.integers(1 << 30))
    day_sky(sc, seed, tod)

    def hills(cv):
        r = np.random.default_rng(seed + 1)
        ridge(cv, GY - 330, 200, "#7aa070", r, 300)
    sc.add(0.2, hills)
    if prm.get("blast", False):
        def blast(cv, t):
            bx = prm.get("blast_x", 1300)
            D.glow(cv, bx, GY - 420, 620, "#fff3c0", 230)
            D.glow(cv, bx, GY - 420, 300, "#ffffff", 255)
        sc.add(0.25, None, blast, emissive=True)

    def town(cv):
        r = np.random.default_rng(seed + 2)
        x = WORLD_X0
        while x < WORLD_X1:
            w = r.uniform(220, 320); h = r.uniform(110, 170)
            y = GY - 70
            D.shape(cv, D.rrect(x, y - h, w, h + 40, 2), ["#efe2c4", "#e6d4b0", "#d9c49a"][int(r.integers(3))], 4)
            for k in range(int(w // 60)):
                D.line(cv, [(x + 30 + k * 60, y - h), (x + 30 + k * 60, y)], 2.5, "#8a6a4a")
            roof = D.smooth_poly([(x - 40, y - h + 10), (x + 30, y - h - 70), (x + w - 30, y - h - 70), (x + w + 40, y - h + 10)], k=0.25)
            D.shape(cv, roof, ["#4f5868", "#5a4a5a", "#3f4a5a"][int(r.integers(3))], 4)
            x += w + r.uniform(30, 90)
        cx = prm.get("chimney_x", 500)
        D.shape(cv, D.rrect(cx - 30, GY - 560, 60, 500, 4), "#a8624a", 4)
    sc.add(0.6, town)

    def street(cv):
        cv.drawRect(skia.Rect.MakeLTRB(WORLD_X0 - 800, GY - 60, WORLD_X1 + 800, 2400), D.fill("#d8c8a8"))
        D.line(cv, [(WORLD_X0 - 800, GY - 60), (WORLD_X1 + 800, GY - 60)], 4)
    sc.add(1.0, street)


def kit_paper(sc, rng, prm, tod):
    """Generic newspaper insert on a desk: masthead, date, 1-2 line headline, a simple picture
    (picture: tower | lake | ship | plane | snake | castle | none), then text columns."""
    pic = prm.get("picture", "none")

    def desk(cv):
        cv.drawRect(skia.Rect.MakeLTRB(-1500, -1500, 3500, 2500), D.fill("#7a4a30"))
        r = np.random.default_rng(int(rng.integers(1 << 30)))
        for y in range(-1500, 2500, 26):
            D.line(cv, [(-1500, y + r.uniform(-4, 4)), (3500, y + r.uniform(-4, 4))], 2, "#6a3e28", 150)
        D.shape(cv, D.rrect(330, 40, 1260, 1100, 8), "#efe6cf", 7)
        D.text(cv, prm.get("masthead", "THE DAILY HERALD"), 960, 190, 110, "#2a1d22")
        D.line(cv, [(380, 225), (1540, 225)], 5, "#2a1d22"); D.line(cv, [(380, 240), (1540, 240)], 2, "#2a1d22")
        D.text(cv, prm.get("date", ""), 960, 280, 36, "#5a4a3a")
        lines = prm.get("headline", ["HEADLINE"])
        for i, ln in enumerate(lines):
            D.text(cv, ln, 960, 400 + i * 115, 100, "#2a1d22")
        y0 = 400 + len(lines) * 115 - 40
        D.shape(cv, D.rrect(400, y0, 520, 400, 4), "#d8cdb8", 4)
        cx, cy = 660, y0 + 200
        cv.save(); cv.clipRect(skia.Rect.MakeXYWH(402, y0 + 2, 516, 396))
        if pic == "tower":
            D.shape(cv, D.rrect(400, cy + 60, 520, 140, 0), "#9fb8c8", 0); bell_tower(cv, cx, cy + 120, 200, 50)
        elif pic == "lake":
            D.shape(cv, D.poly([(400, cy + 80), (520, cy - 80), (640, cy + 20), (780, cy - 120), (920, cy + 80)]), "#8a9a7a", 3)
            D.shape(cv, D.rrect(400, cy + 80, 520, 120, 0), "#7f9fb0", 3)
        elif pic == "ship":
            D.shape(cv, D.poly([(520, cy + 60), (800, cy + 60), (770, cy + 110), (550, cy + 110)]), "#4a3a3a", 3)
            for mx in (600, 720):
                D.line(cv, [(mx, cy + 60), (mx, cy - 140)], 5)
            D.shape(cv, D.poly([(560, cy - 110), (650, cy - 110), (660, cy - 20), (555, cy - 20)]), "#fbf6e8", 3)
        elif pic == "plane":
            D.shape(cv, D.rrect(470, cy - 25, 380, 50, 25), "#fbf6e8", 3); D.shape(cv, D.poly([(620, cy), (690, cy), (600, cy + 110), (560, cy + 110)]), "#e8e2d4", 3)
        elif pic == "snake":
            D.tube(cv, [(460 + k * 30, cy + 40 * math.sin(k * 0.8)) for k in range(14)], 14, "#d9a83a", 3)
        elif pic == "castle":
            D.shape(cv, D.rrect(560, cy - 100, 200, 260, 4), "#cfc19c", 3)
            for k in range(4):
                D.shape(cv, D.rrect(560 + k * 54, cy - 130, 40, 34, 3), "#cfc19c", 3)
        cv.restore()
        for col in (960, 1260):
            for k in range(13):
                D.line(cv, [(col, y0 + 10 + k * 30), (col + 250 - (k % 4) * 20, y0 + 10 + k * 30)], 6, "#9b8f7a")
    sc.add(1.0, desk)


KITS.update({"lake": kit_lake, "island": kit_island, "countryside": kit_countryside, "sailing": kit_sailing,
             "airport": kit_airport, "sky": kit_sky, "classroom": kit_classroom, "japan_town": kit_japan_town,
             "paper": kit_paper})
