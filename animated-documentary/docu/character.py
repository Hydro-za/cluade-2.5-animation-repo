"""Parametric cut-out characters.

A character is a JSON spec (fixed parameters) -> canonical hash -> lock file. The rig is a forward-kinematics
skeleton of rigid parts (hip, 2 legs, torso, neck, head, 2 arms) drawn in "units" (a character is ~92 u tall,
1 u = 4.4 px at scale 1). Poses change joint angles only; faces swap discrete eye/mouth shapes (cut-out style).
"""
import copy, hashlib, json, math
from pathlib import Path
import skia
from . import draw as D
from .motion import lerp

UNIT = 4.4
SKIN = {"light": "#fbe0c6", "fair": "#f6d2b0", "tan": "#e3b088", "brown": "#b97e56", "dark": "#7d5034"}
BLUSH = "#f3a3a6"
MOUTH_DARK, TONGUE = "#7a2433", "#f08a95"

DEFAULT_SPEC = {
    "id": "unnamed", "name": "", "version": 1,
    "skin": "fair", "height": 1.0, "build": 1.0,
    "head": {"w": 1.0, "h": 1.0, "squareness": 2.6},
    "eyes": {"style": "dot", "size": 1.0, "spacing": 1.0},
    "brows": {"color": None, "weight": 1.0},
    "nose": False, "blush": True,
    "hair": {"style": "short", "color": "#4a3122"},
    "mustache": None, "beard": None,
    "hat": None,
    "glasses": None,
    "outfit": {"type": "suit", "top": "#6b7a8f", "pants": "#4f5868", "shoes": "#3d2a22", "shirt": "#f7f3ea",
               "tie": "#9c2f3a", "vest": None, "pattern": None, "pattern_color": "#2c3440", "belt": None,
               "pocket_square": None, "buttons": "#d9b45a"},
    "ink": 1.35,
}

# ---------- identity / locks ----------

def deep_merge(base, over):
    out = copy.deepcopy(base)
    for k, v in (over or {}).items():
        out[k] = deep_merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def canonical(spec):
    return json.dumps(spec, sort_keys=True, separators=(",", ":"))


def spec_hash(spec):
    return hashlib.sha256(canonical(spec).encode()).hexdigest()[:12]


def rig_hash():
    """Hash of the rig/drawing code. Stored in locks: if the engine changes after approval, loading warns."""
    import inspect
    return hashlib.sha256(inspect.getsource(Character).encode()).hexdigest()[:10]


def load_character(path, require_lock=True):
    path = Path(path)
    spec = deep_merge(DEFAULT_SPEC, json.loads(path.read_text(encoding="utf-8")))
    h = spec_hash(spec)
    lock = path.with_suffix(".lock")
    if require_lock:
        if not lock.exists():
            raise RuntimeError(f"{path.name}: no lock. Render and approve its sheet first: python tools/sheets.py characters {path}")
        lk = json.loads(lock.read_text())
        locked = lk["hash"]
        if lk.get("rig") and lk["rig"] != rig_hash():
            import warnings
            warnings.warn(f"{path.name}: rig code changed since this character was approved; re-render its sheet and check it.")
        if locked != h:
            raise RuntimeError(f"{path.name}: spec hash {h} != locked {locked}. The design changed after approval; "
                               f"re-run sheets.py --relock only if the change is intended.")
    return Character(spec, h)


def write_lock(path, spec_full, sheet_png):
    lock = Path(path).with_suffix(".lock")
    lock.write_text(json.dumps({"hash": spec_hash(spec_full), "rig": rig_hash(), "sheet": str(Path(sheet_png).name)}, indent=1))
    return lock


# ---------- poses ----------
# arm: (upper angle from hanging down, + = outward/forward; elbow bend, + continues outward/up)
# leg: (angle from down, + = outward/forward; knee bend)
POSES = {
    "stand":   {"armL": (9, 8), "armR": (9, 8), "legL": (3, 0), "legR": (3, 0), "torso": 0, "head": 0},
    "hips":    {"armL": (42, -118), "armR": (42, -118)},
    "point":   {"armR": (92, 6), "head": 4},
    "point_up": {"armR": (150, 10), "head": -6},
    "present": {"armR": (52, 40), "head": 3},
    "present2": {"armL": (50, 40), "armR": (50, 40)},
    "shrug":   {"armL": (38, 85), "armR": (38, 85), "head": 6},
    "arms_up": {"armL": (160, 8), "armR": (160, 8), "head": -4},
    "wave":    {"armR": (145, 25)},
    "think":   {"armR": (22, -150), "armL": (30, -105), "head": 8},
    "hold":    {"armR": (28, -68), "armL": (28, -68)},
    "hold_r":  {"armR": (30, -66)},
    "read":    {"armR": (35, -75), "armL": (35, -75), "head": 10},
    "cross":   {"armL": (28, -128), "armR": (28, -128)},
    "lean_in": {"torso": 7, "head": 8, "armR": (40, -30)},
    "bow":     {"torso": 18, "head": 14, "armR": (35, -95), "armL": (10, 4)},
    "shocked": {"armL": (60, 70), "armR": (60, 70), "head": -6},
    "count":   {"armR": (30, -88), "armL": (26, -80), "head": 12},
    "handshake": {"armR": (68, 12)},
    "shh":     {"armR": (18, -160), "head": -3},
    "sneak":   {"torso": 6, "armL": (20, 50), "armR": (20, 50), "legL": (10, 12), "legR": (-6, 8)},
}


def pose(name, base="stand"):
    p = dict(POSES[base]); p.update(POSES.get(name, {})); return p


def blend_pose(a, b, t):
    return {k: lerp(a[k], b[k], t) for k in a}


# ---------- expressions & visemes ----------
EXPRESSIONS = {
    #            eyes        brow tilt (deg, + = angry V)  brow lift  mouth      blush
    "neutral":  ("dot",      0,  0,   "smile_s", 0.7),
    "happy":    ("happy",    0, -1.5, "grin",    1.0),
    "angry":    ("dot",     22,  1.5, "frown_o", 0.5),
    "sad":      ("sad",    -20, -1,   "frown",   0.4),
    "surprised": ("wide",    0, -3.5, "o",       0.6),
    "smug":     ("half",     8,  0,   "smirk",   0.8),
    "worried":  ("dot",    -16, -1.5, "wobble",  0.5),
    "talk":     ("dot",      0,  0,   "smile_s", 0.7),
    "sleep":    ("closed",   0,  0,   "flat",    0.6),
    "scheming": ("half",    14,  1,   "grin_side", 0.6),
}
VISEMES = ["REST", "MBP", "AI", "E", "O", "U", "FV", "L"]
VISEME_MOUTH = {"REST": "flat_s", "MBP": "pressed", "AI": "open", "E": "wide", "O": "o", "U": "o_s", "FV": "teeth", "L": "open_s"}


def letters_to_visemes(word):
    """Crude grapheme -> viseme sequence for lip-flap (cut-out shows ~1 shape per syllable)."""
    out = []
    w = word.lower()
    i = 0
    while i < len(w):
        c = w[i]
        if c in "mbp": out.append("MBP")
        elif c in "fv": out.append("FV")
        elif c in "ou": out.append("O" if c == "o" else "U")
        elif c in "ae": out.append("AI" if c == "a" else "E")
        elif c in "iy": out.append("E")
        elif c in "lnt d": out.append("L")
        i += 1
    dedup = [v for j, v in enumerate(out) if j == 0 or v != out[j - 1]]
    return dedup or ["L"]


# ---------- the rig ----------

def _dir(angle_deg, sgn):
    a = math.radians(angle_deg)
    return sgn * math.sin(a), math.cos(a)


def _rot(px, py, ox, oy, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    dx, dy = px - ox, py - oy
    return ox + dx * c - dy * s, oy + dx * s + dy * c


class Character:
    def __init__(self, spec, h=None):
        self.spec = spec
        self.id = spec["id"]
        self.hash = h or spec_hash(spec)
        self.skin = SKIN.get(spec["skin"], spec["skin"])

    # state keys: view(front|3q|side|back), facing(+1/-1), pose(dict), expr, mouth(viseme or None),
    # blink(0..1), look(dx,dy units), bob(units), breath, prop, prop2, alpha, squash
    def draw(self, cv, x, y, scale, st):
        s = self.spec
        view = st.get("view", "front")
        turn = {"front": 0.0, "3q": 0.5, "side": 1.0, "back": 0.0}[view]
        back = view == "back"
        facing = st.get("facing", 1)
        p = st.get("pose") or pose("stand")
        k = UNIT * scale * s["height"]
        ink = max(s["ink"], 2.6 / k)  # never thinner than ~2.6 px
        cv.save()
        cv.translate(x, y)
        sq = st.get("squash", 1.0)
        cv.scale(k * facing * (2 - sq), k * sq)
        bw = s["build"] * (1 - 0.30 * turn)
        o = s["outfit"]
        bob = st.get("bob", 0.0)
        hip = (0.0, -26 + bob)
        tor = p["torso"]
        # skeleton
        neck = _rot(hip[0], hip[1] - 30 * st.get("breath", 1.0), hip[0], hip[1], tor)
        side_arm_sgn = turn >= 0.5  # in profile both limbs rotate about the same axis
        hipx = 6 * bw * (1 - 0.8 * turn)
        shx = 10.5 * bw * (1 - 0.85 * turn)

        def leg_pts(side):
            a, kn = p["legL" if side < 0 else "legR"]
            sgn = 1 if side_arm_sgn else side
            hx, hy = hip[0] + side * hipx, hip[1] - 1
            if turn < 0.5:  # front: knee bend lifts the foot
                L = 22 * math.cos(math.radians(kn) * 0.6)
                dx, dy = _dir(a * 0.5, sgn)
                ank = (hx + dx * L, hy + dy * L)
                knee = ((hx + ank[0]) / 2 + side * kn * 0.04, (hy + ank[1]) / 2)
            else:
                dx, dy = _dir(a, sgn); knee = (hx + dx * 11, hy + dy * 11)
                dx2, dy2 = _dir(a - kn, sgn); ank = (knee[0] + dx2 * 11, knee[1] + dy2 * 11)
            return [(hx, hy), knee, ank]

        def arm_pts(side):
            a, b = p["armL" if side < 0 else "armR"]
            a += st.get("arm_idle", 0) * (1 if side > 0 else -1)
            sgn = 1 if side_arm_sgn else side
            sx, sy = _rot(neck[0] + side * shx, neck[1] + 4, neck[0], neck[1], tor)
            dx, dy = _dir(a - tor * (1 if side_arm_sgn else 0), sgn); el = (sx + dx * 12, sy + dy * 12)
            dx2, dy2 = _dir(a + b, sgn); wr = (el[0] + dx2 * 11, el[1] + dy2 * 11)
            return [(sx, sy), el, wr], a + b

        far_side, near_side = -1, 1
        legs = {sd: leg_pts(sd) for sd in (-1, 1)}
        arms = {sd: arm_pts(sd) for sd in (-1, 1)}
        far_arm_behind = turn > 0.2 or back

        def draw_leg(sd):
            pts = legs[sd]
            shade = D.shade(o["pants"], -0.12) if (turn > 0.2 and sd == far_side) else o["pants"]
            D.tube(cv, pts, 3.7, shade, ink)
            ax, ay = pts[-1]
            fwd = 2.5 * turn + (0 if turn > 0.2 else sd * 1.2)
            D.shape(cv, D.ellipse(ax + fwd, ay + 1.6, 5.6 if turn < 0.2 else 6.4, 3.4), o["shoes"], ink)

        def draw_arm(sd):
            pts, ang = arms[sd]
            col = o["top"]
            if turn > 0.2 and sd == far_side:
                col = D.shade(col, -0.15)
            D.tube(cv, pts, 3.3, col, ink)
            wx, wy = pts[-1]
            ex, ey = pts[-2]
            L = math.hypot(wx - ex, wy - ey) or 1
            hx, hy = wx + (wx - ex) / L * 1.8, wy + (wy - ey) / L * 1.8
            prop = st.get("prop") if sd == 1 else st.get("prop2")
            if prop:
                from .props import draw_prop
                cv.save(); cv.translate(hx, hy)
                cv.rotate(math.degrees(math.atan2(wy - ey, wx - ex)) - 90)
                draw_prop(cv, prop, ink)
                cv.restore()
            D.shape(cv, D.ellipse(hx, hy, 3.9, 3.9), self.skin, ink)

        # z-order: far arm (behind), far leg, near leg, torso, near arm (+ far arm if front), head
        if far_arm_behind:
            draw_arm(far_side)
        draw_leg(far_side); draw_leg(near_side)
        self._torso(cv, hip, neck, tor, bw, turn, back, ink)
        head_ang = tor + p["head"] + st.get("head_idle", 0)
        raised = {sd: arms[sd][0][-1][1] < neck[1] - 8 for sd in (-1, 1)}
        for sd in (-1, 1):
            if sd == far_side and far_arm_behind:
                continue
            if not raised[sd]:
                draw_arm(sd)
        self._head(cv, neck, head_ang, turn, back, st, ink)
        for sd in (-1, 1):
            if sd == far_side and far_arm_behind:
                continue
            if raised[sd]:
                draw_arm(sd)
        cv.restore()

    # ----- torso + outfit -----
    def _torso(self, cv, hip, neck, tor, bw, turn, back, ink):
        o = self.spec["outfit"]
        cv.save()
        cv.translate(hip[0], hip[1]); cv.rotate(tor); cv.translate(-hip[0], -hip[1])
        hx, hy = hip; ny = hy - math.hypot(neck[0] - hx, neck[1] - hy)  # torso drawn unrotated, canvas rotates it
        bot, top = 14 * bw, 11.5 * bw
        path = D.smooth_poly([(hx - top, ny + 1), (hx + top, ny + 1), (hx + bot, hy + 3), (hx - bot, hy + 3)], k=0.25)
        cv.drawPath(path, D.fill(o["top"]))
        t = o["type"]
        cv.save(); cv.clipPath(path, doAntiAlias=True)
        if o.get("pattern") == "plaid":
            for i in range(-30, 30, 5):
                D.line(cv, [(hx + i, ny - 2), (hx + i, hy + 5)], 0.9, o["pattern_color"], 120)
                D.line(cv, [(hx - 20, ny + i + 30), (hx + 20, ny + i + 30)], 0.9, o["pattern_color"], 120)
        elif o.get("pattern") == "stripe":
            for i in range(-30, 30, 3):
                D.line(cv, [(hx + i, ny - 2), (hx + i, hy + 5)], 0.5, o["pattern_color"], 90)
        if not back and t in ("suit", "coat"):
            cx = hx + 4.5 * turn
            if o.get("vest"):
                cv.drawPath(D.poly([(cx - 6, ny), (cx + 6, ny), (cx + 4, ny + 20), (cx - 4, ny + 20)]), D.fill(o["vest"]))
            cv.drawPath(D.poly([(cx - 5.5, ny), (cx + 5.5, ny), (cx, ny + 12)]), D.fill(o["shirt"]))
            if o.get("tie"):
                D.shape(cv, D.poly([(cx - 1.3, ny + 1), (cx + 1.3, ny + 1), (cx + 2.1, ny + 10), (cx, ny + 13), (cx - 2.1, ny + 10)]),
                        o["tie"], ink * 0.55)
            D.line(cv, [(cx - 5.5, ny), (cx - 1, ny + 12), (cx - 1.5, hy + 3)], ink * 0.55)
            D.line(cv, [(cx + 5.5, ny), (cx + 1, ny + 12)], ink * 0.55)
            for by in (ny + 17, ny + 23):
                cv.drawPath(D.ellipse(cx + 1.2, by, 0.9, 0.9), D.fill(o["buttons"]))
            if o.get("pocket_square"):
                cv.drawPath(D.poly([(cx - 9, ny + 9), (cx - 5, ny + 9), (cx - 6, ny + 6.5)]), D.fill(o["pocket_square"]))
        elif not back and t == "uniform":
            cx = hx + 4.5 * turn
            for by in (ny + 6, ny + 12, ny + 18):
                cv.drawPath(D.ellipse(cx, by, 1.1, 1.1), D.fill(o["buttons"]))
        elif back:
            D.line(cv, [(hx, ny + 3), (hx, hy + 3)], ink * 0.5, D.shade(o["top"], -0.3))
        if o.get("belt"):
            cv.drawPath(D.rrect(hx - 20, hy - 3, 40, 4.2, 0.5), D.fill(o["belt"]))
            if not back:
                D.shape(cv, D.rrect(hx + 4 * turn - 2.4, hy - 3.3, 4.8, 4.8, 0.8), "#e0b440", ink * 0.45)
        cv.restore()
        cv.drawPath(path, D.stroke(ink))
        cv.restore()

    # ----- head -----
    def _head(self, cv, neck, ang, turn, back, st, ink):
        s = self.spec
        hd = s["head"]
        rx, ry = 20.5 * hd["w"], 18.5 * hd["h"]
        cx, cy = neck[0], neck[1] - 15.5 * hd["h"]
        cv.save()
        cv.translate(neck[0], neck[1]); cv.rotate(ang); cv.translate(-neck[0], -neck[1])
        head = D.superellipse(cx, cy, rx, ry, hd.get("squareness", 2.6), squash_top=0.06)
        hair = s["hair"]
        if hair["style"] == "long":
            D.shape(cv, D.smooth_poly([(cx - rx * 1.05, cy - 2), (cx - rx * 0.9, cy + ry * 1.1), (cx + rx * 0.9, cy + ry * 1.1),
                                       (cx + rx * 1.05, cy - 2), (cx, cy - ry * 1.1)]), hair["color"], ink)
        D.shape(cv, head, self.skin, 0)
        fo = rx * (0.5 * turn if turn < 0.75 else 0.36)  # face offset toward facing direction
        cv.save(); cv.clipPath(head, doAntiAlias=True)
        self._hair(cv, cx, cy, rx, ry, fo, turn, back, ink)
        cv.restore()
        if hair["style"] == "side_tufts" or (hair["style"] in ("bald",) and False):
            for sd in (-1, 1):
                if turn > 0.6 and sd == 1:
                    continue
                D.shape(cv, D.smooth_poly([(cx + sd * rx * 0.98, cy - 4), (cx + sd * (rx + 3.2), cy + 1),
                                           (cx + sd * rx * 0.95, cy + 7)]), hair["color"], ink * 0.8)
        cv.drawPath(head, D.stroke(ink))
        if not back:
            self._face(cv, cx + fo, cy, rx, ry, turn, st, ink)
        self._hat(cv, cx, cy, rx, ry, turn, back, ink)
        cv.restore()

    def _hair(self, cv, cx, cy, rx, ry, fo, turn, back, ink):
        hair = self.spec["hair"]; c = hair["color"]; st = hair["style"]
        if back:
            if st in ("slick", "short", "long"):
                cv.drawPath(D.ellipse(cx, cy - ry * 0.35, rx * 1.2, ry * 0.95), D.fill(c))
            return
        if st == "slick":
            p = D.smooth_poly([(cx - rx * 1.2, cy - ry * 0.15), (cx - rx * 0.6, cy - ry * 0.62), (cx + fo * 0.4 + rx * 0.1, cy - ry * 0.55),
                               (cx + rx * 1.2, cy - ry * 0.35), (cx + rx * 1.2, cy - ry * 1.4), (cx - rx * 1.2, cy - ry * 1.4)], k=0.4)
            cv.drawPath(p, D.fill(c))
            D.line(cv, [(cx - rx * 0.2 + fo * 0.3, cy - ry * 0.95), (cx - rx * 0.05 + fo * 0.3, cy - ry * 0.6)], 0.8, D.shade(c, 0.25))
            cv.drawPath(p, D.stroke(ink * 0.8))
        elif st == "short":
            pts = [(cx - rx * 1.2, cy - ry * 0.2)]
            for i in range(7):
                u = i / 6
                pts.append((cx - rx + 2 * rx * u, cy - ry * (0.52 + 0.08 * math.sin(u * 19))))
            pts += [(cx + rx * 1.2, cy - ry * 0.2), (cx + rx * 1.2, cy - ry * 1.4), (cx - rx * 1.2, cy - ry * 1.4)]
            p = D.smooth_poly(pts, k=0.3); cv.drawPath(p, D.fill(c)); cv.drawPath(p, D.stroke(ink * 0.8))
        elif st == "long":
            p = D.smooth_poly([(cx - rx * 1.2, cy + ry * 0.2), (cx - rx * 0.7, cy - ry * 0.55), (cx + fo, cy - ry * 0.45),
                               (cx + rx * 1.2, cy + ry * 0.2), (cx + rx * 1.2, cy - ry * 1.4), (cx - rx * 1.2, cy - ry * 1.4)], k=0.4)
            cv.drawPath(p, D.fill(c)); cv.drawPath(p, D.stroke(ink * 0.8))
        elif st == "bald":
            cv.drawPath(D.ellipse(cx - rx * 0.35 + fo * 0.3, cy - ry * 0.62, rx * 0.22, ry * 0.09), D.fill("#ffffff", 110))

    def _face(self, cv, fx, cy, rx, ry, turn, st, ink):
        s = self.spec
        ex_, brow_tilt, brow_lift, mouth, blush = EXPRESSIONS.get(st.get("expr", "neutral"), EXPRESSIONS["neutral"])
        if st.get("mouth"):
            mouth = VISEME_MOUTH.get(st["mouth"], st["mouth"])
        b = st.get("blink", 0.0)
        lx, ly = st.get("look", (0, 0))
        es = s["eyes"]["size"]
        dx = 7.6 * s["eyes"]["spacing"] * (1 - 0.45 * turn)
        ey = cy - 0.5
        eyes = [(fx - dx * (1 - 0.35 * turn), -1), (fx + dx, 1)]
        if turn > 0.75:
            eyes = [eyes[1]]
        if s["blush"]:
            for (x, sd) in eyes:
                cv.drawPath(D.ellipse(x + sd * 3.5, cy + 6.5, 3.6, 2.2), D.fill(BLUSH, int(255 * blush)))
        for (x, sd) in eyes:
            self._eye(cv, x + lx, ey + ly, ex_, b, es, sd, ink)
        # brows
        bc = s["brows"]["color"] or (s["hair"]["color"] if s["hair"]["style"] != "bald" else D.INK_HEX)
        if brow_tilt or brow_lift or s["brows"]["color"]:
            for (x, sd) in eyes:
                yb = ey - 6.2 * es + brow_lift * -1 - (2 if ex_ == "wide" else 0)
                a = math.radians(brow_tilt) * -sd
                L = 3.4 * s["brows"]["weight"]
                p0 = (x - L * math.cos(a), yb - L * math.sin(a)); p1 = (x + L * math.cos(a), yb + L * math.sin(a))
                D.line(cv, [p0, p1], 1.5 * s["brows"]["weight"], bc)
        if s["nose"]:
            D.line(cv, [(fx + 1 + 3 * turn, cy + 2), (fx + 2.4 + 3 * turn, cy + 4.5), (fx + 0.4 + 3 * turn, cy + 5)], ink * 0.5)
        my = cy + ry * 0.52
        mx = fx + 1.5 * turn
        self._mouth(cv, mx, my, mouth, ink, turn)
        if s["mustache"]:
            self._mustache(cv, mx, my - 3.2, s["mustache"], turn, ink)
        if s["beard"] == "goatee":
            D.shape(cv, D.smooth_poly([(mx - 2.5, my + 3.5), (mx + 2.5, my + 3.5), (mx, my + 8)]), s["hair"]["color"], ink * 0.6)
        g = s["glasses"]
        if g:
            for (x, sd) in eyes:
                if g == "monocle" and sd != 1:
                    continue
                cv.drawPath(D.ellipse(x + lx * 0.3, ey, 4.6, 4.6), D.fill("#ffffff", 50))
                cv.drawPath(D.ellipse(x + lx * 0.3, ey, 4.6, 4.6), D.stroke(ink * 0.6, "#c9a54a" if g == "monocle" else D.INK_HEX))
            if g == "round" and len(eyes) == 2:
                D.line(cv, [(eyes[0][0] + 4.6, ey), (eyes[1][0] - 4.6, ey)], ink * 0.5)
            if g == "monocle":
                x = eyes[-1][0]
                p = skia.Path(); p.moveTo(x + 2, ey + 4.6); p.quadTo(x + 7, ey + 14, x + 1, ey + 22)
                cv.drawPath(p, D.stroke(0.5, "#c9a54a"))

    def _eye(self, cv, x, y, kind, b, es, sd, ink):
        if b >= 0.99 or kind == "closed":
            p = skia.Path(); p.moveTo(x - 2.6 * es, y); p.quadTo(x, y + 1.6 * es, x + 2.6 * es, y)
            cv.drawPath(p, D.stroke(ink * 0.75)); return
        if kind == "happy":
            p = skia.Path(); p.moveTo(x - 2.8 * es, y + 1); p.quadTo(x, y - 3 * es, x + 2.8 * es, y + 1)
            cv.drawPath(p, D.stroke(ink * 0.8)); return
        open_ = 1 - (0.6 if b >= 0.5 else 0)
        if kind == "wide":
            D.shape(cv, D.ellipse(x, y, 4.3 * es, 4.6 * es * open_), "#ffffff", ink * 0.55)
            cv.drawPath(D.ellipse(x, y + 0.3, 1.9 * es, 2.1 * es * open_), D.fill("#1d1218"))
            return
        ry = 2.75 * es * open_
        yy = y + (1.0 if kind == "sad" else 0)
        cv.drawPath(D.ellipse(x, yy, 2.15 * es, ry), D.fill("#1d1218"))
        cv.drawPath(D.ellipse(x - 0.6 * es, yy - 0.9 * es, 0.7 * es, 0.7 * es), D.fill("#ffffff", 220))
        if kind == "half":  # heavy upper lid: smug/scheming
            cv.drawPath(D.rrect(x - 3.2 * es, yy - 4.2 * es, 6.4 * es, 3.6 * es, 0.6), D.fill(self.skin))
            D.line(cv, [(x - 3 * es, yy - 0.7 * es), (x + 3 * es, yy - 0.5 * es)], ink * 0.7)

    def _mouth(self, cv, x, y, m, ink, turn):
        w = 1 - 0.3 * turn
        def arc(y0, depth, half=4.2):
            p = skia.Path(); p.moveTo(x - half * w, y0); p.quadTo(x, y0 + depth, x + half * w, y0); return p
        if m in ("smile_s",): cv.drawPath(arc(y, 2.4, 3.2), D.stroke(ink * 0.7))
        elif m == "smile": cv.drawPath(arc(y, 3.5), D.stroke(ink * 0.75))
        elif m == "frown": cv.drawPath(arc(y + 2, -2.8, 3.4), D.stroke(ink * 0.7))
        elif m in ("flat", "flat_s"): D.line(cv, [(x - 2.6 * w, y + 0.6), (x + 2.6 * w, y + 0.6)], ink * 0.65)
        elif m == "pressed": D.line(cv, [(x - 3.2 * w, y + 0.6), (x + 3.2 * w, y + 0.6)], ink * 0.85)
        elif m == "wobble":
            p = skia.Path(); p.moveTo(x - 3.4 * w, y + 1); p.cubicTo(x - 1.5 * w, y - 1, x + 1.5 * w, y + 3, x + 3.4 * w, y + 1)
            cv.drawPath(p, D.stroke(ink * 0.65))
        elif m == "smirk":
            p = skia.Path(); p.moveTo(x - 3 * w, y + 1); p.quadTo(x + 1 * w, y + 2.2, x + 3.8 * w, y - 1.2)
            cv.drawPath(p, D.stroke(ink * 0.75))
        elif m in ("grin", "open", "open_s", "o", "o_s", "wide", "teeth", "frown_o", "grin_side"):
            shapes = {
                "grin": D.smooth_poly([(x - 5 * w, y - 0.5), (x + 5 * w, y - 0.5), (x + 2.5 * w, y + 4.6), (x - 2.5 * w, y + 4.6)], k=0.5),
                "grin_side": D.smooth_poly([(x - 3 * w, y + 0.5), (x + 5.5 * w, y - 1.5), (x + 3 * w, y + 3.6), (x - 1.5 * w, y + 3.4)], k=0.5),
                "open": D.ellipse(x, y + 1.8, 3.6 * w, 4.2),
                "open_s": D.ellipse(x, y + 1.2, 2.8 * w, 2.4),
                "o": D.ellipse(x, y + 1.8, 2.6 * w, 3.4),
                "o_s": D.ellipse(x, y + 1.2, 1.7 * w, 2.0),
                "wide": D.rrect(x - 4.4 * w, y - 0.6, 8.8 * w, 3.6, 1.8),
                "teeth": D.rrect(x - 3.6 * w, y - 0.4, 7.2 * w, 3.2, 1.4),
                "frown_o": D.smooth_poly([(x - 4 * w, y + 3.8), (x + 4 * w, y + 3.8), (x + 2 * w, y - 0.6), (x - 2 * w, y - 0.6)], k=0.5),
            }
            p = shapes[m]
            cv.drawPath(p, D.fill(MOUTH_DARK))
            cv.save(); cv.clipPath(p, doAntiAlias=True)
            if m in ("grin", "open", "o", "frown_o", "grin_side"):
                cv.drawPath(D.ellipse(x, y + 5.5, 3.2 * w, 2.4), D.fill(TONGUE))
            if m in ("wide", "teeth", "grin"):
                cv.drawPath(D.rrect(x - 5 * w, y - 1.5, 10 * w, 2.2 if m != "teeth" else 2.0, 0.3), D.fill("#ffffff"))
            cv.restore()
            cv.drawPath(p, D.stroke(ink * 0.7))

    def _mustache(self, cv, x, y, kind, turn, ink):
        c = self.spec["hair"]["color"] if kind != "ginger" else "#e0782e"
        w = 1 - 0.3 * turn
        if kind == "thin":
            for sd in (-1, 1):
                D.shape(cv, D.smooth_poly([(x, y + 0.6), (x + sd * 4.6 * w, y + 0.2), (x + sd * 5.6 * w, y - 0.9), (x + sd * 2 * w, y - 0.4)], k=0.4),
                        c, ink * 0.35)
        elif kind in ("handlebar", "ginger"):
            for sd in (-1, 1):
                D.shape(cv, D.smooth_poly([(x, y - 1), (x + sd * 5.5 * w, y - 1.2), (x + sd * 9.5 * w, y + 1.8), (x + sd * 6 * w, y + 2.8),
                                           (x + sd * 1 * w, y + 2.2)], k=0.5), c, ink * 0.6)
        elif kind == "walrus":
            D.shape(cv, D.smooth_poly([(x - 6.5 * w, y + 2.8), (x - 5 * w, y - 1.8), (x + 5 * w, y - 1.8), (x + 6.5 * w, y + 2.8), (x, y + 1.8)], k=0.5),
                    c, ink * 0.6)
        elif kind == "brush":
            D.shape(cv, D.rrect(x - 3.6 * w, y - 1.2, 7.2 * w, 2.8, 1.2), c, ink * 0.5)

    def _hat(self, cv, cx, cy, rx, ry, turn, back, ink):
        h = self.spec["hat"]
        if not h:
            return
        kind, col = h["type"], h.get("color", "#3a3640")
        band = h.get("band", D.shade(col, -0.35))
        top = cy - ry * 0.80
        sh = 2.2 * turn  # crowns shift slightly toward facing in profile
        if kind == "fedora":
            D.shape(cv, D.ellipse(cx + sh * 0.5, top + 0.5, rx * 1.32, 4.0), D.shade(col, -0.08), ink)
            crown = D.smooth_poly([(cx - rx * 0.78 + sh, top), (cx - rx * 0.70 + sh, top - 11), (cx - rx * 0.15 + sh, top - 13.5),
                                   (cx + sh, top - 11.5), (cx + rx * 0.15 + sh, top - 13.5), (cx + rx * 0.70 + sh, top - 11),
                                   (cx + rx * 0.78 + sh, top)], k=0.35)
            D.shape(cv, crown, col, ink)
            cv.save(); cv.clipPath(crown, doAntiAlias=True)
            cv.drawPath(D.rrect(cx - rx, top - 4.2, rx * 2, 3.6, 0), D.fill(band)); cv.restore()
            cv.drawPath(crown, D.stroke(ink))
        elif kind == "bowler":
            D.shape(cv, D.ellipse(cx + sh * 0.5, top + 0.5, rx * 1.12, 3.2), D.shade(col, -0.08), ink)
            dome = skia.Path(); dome.moveTo(cx - rx * 0.78 + sh, top + 0.5)
            dome.cubicTo(cx - rx * 0.8 + sh, top - 17, cx + rx * 0.8 + sh, top - 17, cx + rx * 0.78 + sh, top + 0.5); dome.close()
            D.shape(cv, dome, col, ink)
            cv.save(); cv.clipPath(dome, doAntiAlias=True)
            cv.drawPath(D.rrect(cx - rx, top - 3.2, rx * 2, 2.8, 0), D.fill(band)); cv.restore(); cv.drawPath(dome, D.stroke(ink))
            cv.drawPath(D.ellipse(cx - rx * 0.3 + sh, top - 9, 2.2, 1.2), D.fill("#ffffff", 90))
        elif kind == "top":
            D.shape(cv, D.ellipse(cx + sh * 0.5, top + 0.5, rx * 1.2, 3.4), D.shade(col, -0.08), ink)
            D.shape(cv, D.poly([(cx - rx * 0.62 + sh, top), (cx - rx * 0.68 + sh, top - 26), (cx + rx * 0.68 + sh, top - 26), (cx + rx * 0.62 + sh, top)]), col, ink)
            cv.drawPath(D.poly([(cx - rx * 0.62 + sh, top - 1), (cx - rx * 0.63 + sh, top - 5), (cx + rx * 0.63 + sh, top - 5), (cx + rx * 0.62 + sh, top - 1)]), D.fill(band))
        elif kind == "kepi":
            D.shape(cv, D.poly([(cx - rx * 0.78, top + 1), (cx - rx * 0.66, top - 12), (cx + rx * 0.66, top - 12), (cx + rx * 0.78, top + 1)]), col, ink)
            cv.drawPath(D.rrect(cx - rx * 0.76, top - 3.5, rx * 1.52, 3.6, 0), D.fill(h.get("band", "#b8323c")))
            if not back:
                D.shape(cv, D.smooth_poly([(cx - rx * 0.6 + 6 * turn, top + 0.5), (cx + rx * 0.6 + 6 * turn, top + 0.5), (cx + rx * 0.5 + 9 * turn, top + 4), (cx - rx * 0.5 + 9 * turn, top + 4)], k=0.3), "#22202a", ink * 0.8)
        elif kind == "beret":
            D.shape(cv, D.smooth_poly([(cx - rx * 0.95, top + 2), (cx - rx * 0.7, top - 7), (cx + rx * 0.3, top - 9), (cx + rx * 1.05, top - 2), (cx + rx * 0.8, top + 2)], k=0.5), col, ink)
        elif kind == "cap":
            D.shape(cv, D.smooth_poly([(cx - rx * 0.92, top + 2), (cx - rx * 0.75, top - 8), (cx + rx * 0.75, top - 8), (cx + rx * 0.92, top + 2)], k=0.4), col, ink)
            if not back:
                D.shape(cv, D.smooth_poly([(cx - rx * 0.5 + 8 * turn, top + 1), (cx + rx * 1.1 + 8 * turn, top + 0.5), (cx + rx * 0.9 + 8 * turn, top + 3.5), (cx - rx * 0.4 + 8 * turn, top + 3.5)], k=0.3), D.shade(col, -0.2), ink * 0.8)
