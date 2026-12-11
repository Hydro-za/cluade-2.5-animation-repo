"""render_frame(f): the pure frame -> image function. Scene state is computed from the storyboard at time t only."""
import math, zlib
import skia
from . import draw as D
from .character import load_character, pose as named_pose, blend_pose, letters_to_visemes, UNIT
import numpy as np
from .env import Scenery, load_locations, grade_of, GY
from .motion import ease, keys, idle, blink, walk, noise1, clamp01, lerp, action_curve
from .props import draw_prop
from .storyboard import Storyboard

POSE_DUR = 0.45


def seed_of(s):
    return zlib.crc32(s.encode()) % 1000


class Renderer:
    def __init__(self, storyboard_path, scale=1.0, captions=None):
        self.sb = Storyboard(storyboard_path)
        self.scale = scale
        root = self.sb.root
        chdir = root / self.sb.sb.get("characters", "characters")
        self.chars = {}
        for s in self.sb.scenes:
            for a in s.get("actors", []):
                if a["char"] not in self.chars:
                    p = chdir / f"{a['char']}.json"
                    if not p.exists():
                        raise FileNotFoundError(f"scene {s['id']}: character {a['char']!r} has no spec at {p}")
                    self.chars[a["char"]] = load_character(p)
        self.locs = load_locations(root / self.sb.sb.get("locations", "locations.json"))
        for s in self.sb.scenes:
            if s["location"] not in self.locs:
                raise KeyError(f"scene {s['id']}: unknown location {s['location']!r}")
        self._scenery = {}
        self.show_captions = self.sb.captions.get("enabled", False) if captions is None else captions
        self.W, self.H = int(D.W * scale), int(D.H * scale)

    def scenery(self, loc, tod):
        k = (loc, tod)
        if k not in self._scenery:
            self._scenery[k] = Scenery(self.locs[loc], tod)
        return self._scenery[k]

    # ---------------- camera ----------------
    def camera(self, s, t):
        ks = [(self.sb.rel(k[0], s), tuple(k[1]), *(k[2:] or [])) for k in s.get("camera", [[0, [960, 540, 1.0]]])]
        cx, cy, z = keys(t, ks)
        dr = s.get("drift", 1.0)  # gentle handheld-free "breathing" so holds are never frozen
        sd = seed_of(s["id"])
        t_abs = s["_t0"] + t
        cx += 7 * dr * noise1(t_abs * 0.23, sd); cy += 4 * dr * noise1(t_abs * 0.19, sd + 1)
        z *= 1 + 0.006 * dr * noise1(t_abs * 0.17, sd + 2)
        return cx, cy, z

    # ---------------- actors ----------------
    def actor_state(self, a, s, t):
        sb = self.sb
        t_abs = s["_t0"] + t
        ch = self.chars[a["char"]]
        sd = seed_of(a["char"])
        x, y = a.get("x", 960), a.get("y", GY)
        view, facing, expr = a.get("view", "front"), a.get("facing", 1), a.get("expr", "neutral")
        cur_pose = named_pose(a.get("pose", "stand"))
        prop, prop2, look = a.get("prop"), a.get("prop2"), tuple(a.get("look", (0, 0)))
        squash, bob_extra, walking = 1.0, 0.0, None
        events = sorted(a.get("track", []), key=lambda e: sb.rel(e["at"], s))
        for e in events:
            te = sb.rel(e["at"], s)
            if te > t:
                break
            if "pose" in e:
                dur = e.get("dur", POSE_DUR)
                target = named_pose(e["pose"])
                u = (t - te) / dur
                cur_pose = blend_pose(cur_pose, target, ease(e.get("ease", "action"), u) if u < 1 else 1.0)
            if "expr" in e:
                expr = e["expr"]
            if "view" in e and "walk_to" not in e:
                view = e["view"]
                if t - te < 2 / sb.fps:
                    squash = 0.95  # 2-frame squash hides the cut-out turn
            if "facing" in e:
                facing = e["facing"]
                if t - te < 2 / sb.fps:
                    squash = 0.95
            if "look" in e:
                u = clamp01((t - te) / 0.15)
                look = lerp(look, tuple(e["look"]), ease("smooth", u))
            if "prop" in e:
                prop = e["prop"]
            if "prop2" in e:
                prop2 = e["prop2"]
            if "walk_to" in e:
                speed = e.get("speed", 150)
                dist = e["walk_to"] - x
                dur = abs(dist) / speed
                if t < te + dur:
                    w = walk(t, speed, e.get("stride", 70) * a.get("scale", 1.0), te)
                    x = x + math.copysign(w["dist"], dist)
                    walking = w
                    facing = 1 if dist > 0 else -1
                    view = e.get("view", "side")
                else:
                    x = e["walk_to"]
                    facing = 1 if dist > 0 else -1
                    view = e.get("end_view", view)
            if "hop" in e:
                u = (t - te) / e.get("dur", 0.5)
                if u < 0.15:
                    squash = 1 - 0.08 * math.sin(math.pi * u / 0.15)
                elif u < 0.85:
                    bob_extra = -e["hop"] / UNIT * math.sin(math.pi * (u - 0.15) / 0.7)
                elif u < 1:
                    squash = 1 - 0.06 * math.sin(math.pi * (u - 0.85) / 0.15)
        p = dict(cur_pose)
        idl = idle(t_abs, sd, a.get("idle", 1.0))
        bob = bob_extra
        if walking:
            for k in ("legL", "legR", "armL", "armR"):
                p[k] = walking[k]
            bob += walking["bob"] / UNIT
        # lip flap while this actor speaks
        mouth = None
        for rng in a.get("speak", []):
            w0, w1 = int(rng[0][1:]), int(rng[1][1:])
            for wi in range(w0, w1 + 1):
                w = sb.words[wi]
                if w["start"] <= t_abs < w["end"]:
                    vs = letters_to_visemes(w["w"])
                    mouth = vs[min(len(vs) - 1, int((t_abs - w["start"]) / (w["end"] - w["start"]) * len(vs)))]
                    break
            if mouth is None and sb.words[w0]["start"] <= t_abs <= sb.words[w1]["end"]:
                mouth = "REST"
        return ch, x, y, {
            "view": view, "facing": facing, "pose": p, "expr": expr, "mouth": mouth,
            "blink": blink(t_abs, sd) if expr not in ("happy", "sleep") else 0,
            "look": look, "bob": bob, "breath": idl["breath"], "head_idle": idl["head"],
            "arm_idle": idl["arm"] if not walking else 0, "prop": prop, "prop2": prop2, "squash": squash,
        }

    def draw_actors(self, cv, s, t, cam):
        items = []
        for a in s.get("actors", []):
            te = self.sb.rel(a["at"], s) if "at" in a else -1
            tx = self.sb.rel(a["exit"], s) if "exit" in a else 1e9
            if not (te <= t < tx):
                continue
            ch, x, y, st = self.actor_state(a, s, t)
            items.append((a.get("p", 1.0), y, "actor", (ch, x, y, a.get("scale", 1.0), st)))
        for pr in s.get("props", []):
            te = self.sb.rel(pr.get("at", 0), s)
            if t < te:
                continue
            items.append((pr.get("p", 1.0), pr.get("y", GY), "prop", (pr, t - te)))
        items.sort(key=lambda it: (it[0], it[1]))
        for p, y, kind, data in items:
            cv.save(); Scenery.apply_cam(cv, cam, p)
            if kind == "actor":
                ch, x, y, sc, st = data
                cv.drawPath(D.ellipse(x, y + 4, 62 * sc, 12 * sc), D.fill("#2a1a26", 55))
                ch.draw(cv, x, y, sc, st)
            else:
                pr, dt = data
                k = pr.get("scale", 1.0) * UNIT
                pop = ease("back", dt / 0.3) if pr.get("pop", True) else 1.0
                cv.translate(pr["x"], pr["y"]); cv.rotate(pr.get("rot", 0)); cv.scale(k * pop, k * pop)
                draw_prop(cv, pr["prop"], 1.35)
            cv.restore()

    # ---------------- overlays (screen space) ----------------
    def draw_overlays(self, cv, s, t):
        for o in s.get("overlays", []):
            t0 = self.sb.rel(o.get("at", 0), s)
            t1 = self.sb.rel(o["until"], s) if "until" in o else s["_len"] + 1
            if not (t0 <= t < t1 + 0.25):
                continue
            u_in = clamp01((t - t0) / 0.35)
            u_out = clamp01((t - t1) / 0.25) if t >= t1 else 0
            alpha = int(255 * (1 - u_out))
            x, y = o.get("x", 960), o.get("y", 200)
            ty = o["type"]
            cv.save(); cv.translate(x, y)
            if ty == "label":
                sc = ease("back", u_in)
                cv.scale(sc, sc)
                size = o.get("size", 64)
                w = D.text_width(o["text"], size) + 90
                hh = size * 1.35
                rib = D.poly([(-w / 2 - 40, -hh / 2 + 10), (-w / 2, -hh / 2 + 10), (-w / 2, hh / 2 + 10), (-w / 2 - 40, hh / 2 + 10), (-w / 2 - 22, 10)])
                D.shape(cv, rib, D.shade(o.get("color", "#b3263a"), -0.25), 5, alpha=alpha)
                rib2 = D.poly([(w / 2 + 40, -hh / 2 + 10), (w / 2, -hh / 2 + 10), (w / 2, hh / 2 + 10), (w / 2 + 40, hh / 2 + 10), (w / 2 + 22, 10)])
                D.shape(cv, rib2, D.shade(o.get("color", "#b3263a"), -0.25), 5, alpha=alpha)
                D.shape(cv, D.rrect(-w / 2, -hh / 2, w, hh, 10), o.get("color", "#b3263a"), 5, alpha=alpha)
                cv.saveLayerAlpha(None, alpha)
                D.text(cv, o["text"], 0, size * 0.36, size, "#fbf6e8")
                if o.get("sub"):
                    D.text(cv, o["sub"], 0, hh / 2 + 52, 40, "#fbf6e8", ink=7)
                cv.restore()
            elif ty == "stamp":
                u = clamp01((t - t0) / 0.28)
                sc = 2.4 - 1.4 * ease("out", u) if u < 1 else 1 - 0.04 * math.exp(-(t - t0 - 0.28) * 12) * math.cos((t - t0) * 40)
                cv.rotate(o.get("rot", -10)); cv.scale(sc, sc)
                size = o.get("size", 90)
                w = D.text_width(o["text"], size) + 60
                col = o.get("color", "#b3263a")
                a2 = int(alpha * min(1, u * 3))
                cv.drawPath(D.rrect(-w / 2, -size * 0.75, w, size * 1.3, 14), D.stroke(9, col, a2))
                cv.saveLayerAlpha(None, a2)
                D.text(cv, o["text"], 0, size * 0.33, size, col)
                cv.restore()
            elif ty == "text":
                cv.saveLayerAlpha(None, int(alpha * ease("smooth", u_in)))
                D.text(cv, o["text"], 0, 0, o.get("size", 72), o.get("color", "#fbf6e8"), ink=o.get("ink", 9), shadow=6)
                cv.restore()
            elif ty == "counter":
                u = clamp01((t - t0) / o.get("dur", 1.2))
                v = o["from"] + (o["to"] - o["from"]) * ease("out", u)
                s_ = f"{o.get('prefix', '')}{int(round(v)):,}{o.get('suffix', '')}".replace(",", o.get("sep", ","))
                sc = ease("back", u_in)
                cv.scale(sc, sc)
                cv.saveLayerAlpha(None, alpha)
                D.text(cv, s_, 0, 0, o.get("size", 110), o.get("color", "#fbf6e8"), ink=10, shadow=7)
                cv.restore()
            elif ty == "arrow":
                (x0, y0), (x1, y1) = o["from"], o["to"]
                cv.translate(-x, -y)
                u = ease("out", clamp01((t - t0) / 0.5))
                xe, ye = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
                D.line(cv, [(x0, y0), (xe, ye)], 22, D.INK_HEX, alpha); D.line(cv, [(x0, y0), (xe, ye)], 12, o.get("color", "#f6c445"), alpha)
                ang = math.atan2(ye - y0, xe - x0)
                hd = [(xe + 34 * math.cos(ang), ye + 34 * math.sin(ang)), (xe + 30 * math.cos(ang + 2.3), ye + 30 * math.sin(ang + 2.3)),
                      (xe + 30 * math.cos(ang - 2.3), ye + 30 * math.sin(ang - 2.3))]
                if u > 0.05:
                    D.shape(cv, D.poly(hd), o.get("color", "#f6c445"), 6, alpha=alpha)
            elif ty == "cross":
                u = ease("out", clamp01((t - t0) / 0.3)); r = o.get("r", 160)
                for sd in (-1, 1):
                    pts = [(-r, -r * sd), (-r + 2 * r * u, (-r + 2 * r * u) * sd)]
                    D.line(cv, pts, 40, D.INK_HEX, alpha); D.line(cv, pts, 28, "#d0313d", alpha)
            cv.restore()

    # ---------------- scene + frame ----------------
    def draw_scene(self, cv, i, t):
        s = self.sb.scenes[i]
        cam = self.camera(s, t)
        sc = self.scenery(s["location"], s.get("tod", "day"))
        t_abs = s["_t0"] + t
        sc.draw_sky(cv, cam, t_abs)
        sc.draw(cv, cam, t_abs, False)
        with D.graded(grade_of(s.get("tod", "day"))):
            self.draw_actors(cv, s, t, cam)
        sc.draw(cv, cam, t_abs, True)
        sc.draw_over(cv, cam, t_abs)
        self.draw_overlays(cv, s, t)

    def scene_image(self, i, t):
        surf = skia.Surface(self.W, self.H); cv = surf.getCanvas(); cv.scale(self.scale, self.scale)
        self.draw_scene(cv, i, t)
        return surf.makeImageSnapshot()

    def _readback(self, surf):
        arr = np.empty((self.H, self.W, 4), np.uint8)
        surf.readPixels(skia.ImageInfo.Make(self.W, self.H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType), arr, self.W * 4)
        return arr

    def render(self, f):
        """Frame f -> numpy uint8 RGBA (H, W, 4)."""
        sb = self.sb
        t = f / sb.fps
        i = sb.scene_at(t)
        s = sb.scenes[i]
        tr = s.get("transition", {"type": "cut"}) if i > 0 else {"type": "cut"}
        typ, dur = tr.get("type", "cut"), tr.get("dur", 0.4)
        tl = t - s["_t0"]
        surf = skia.Surface(self.W, self.H); cv = surf.getCanvas()
        cv.save(); cv.scale(self.scale, self.scale)
        u = tl / dur if dur > 0 else 1
        if typ in ("xfade", "dip", "wipe", "iris") and u < 1:
            prev = sb.scenes[i - 1]
            old = self.scene_image(i - 1, t - prev["_t0"])
            new = self.scene_image(i, tl)
            cv.restore(); cv.save()
            if typ == "xfade":
                cv.drawImage(old, 0, 0)
                cv.drawImage(new, 0, 0, skia.SamplingOptions(), skia.Paint(Alpha=int(255 * ease("smooth", u))))
            elif typ == "dip":
                col = tr.get("color", "#000000")
                img, a = (old, ease("smooth", u * 2)) if u < 0.5 else (new, ease("smooth", (1 - u) * 2))
                cv.drawImage(img, 0, 0)
                cv.drawRect(skia.Rect.MakeWH(self.W, self.H), D.fill(col, int(255 * a)))
            elif typ == "wipe":
                e = ease("inout", u)
                edge = self.W * e if tr.get("dir", "right") == "right" else self.W * (1 - e)
                cv.drawImage(old, 0, 0)
                cv.save()
                r = skia.Rect.MakeLTRB(0, 0, edge, self.H) if tr.get("dir", "right") == "right" else skia.Rect.MakeLTRB(edge, 0, self.W, self.H)
                cv.clipRect(r, doAntiAlias=True); cv.drawImage(new, 0, 0); cv.restore()
                x = edge
                cv.drawRect(skia.Rect.MakeXYWH(x - 9 * self.scale, 0, 18 * self.scale, self.H), D.fill(D.INK_HEX))
            elif typ == "iris":
                R = math.hypot(self.W, self.H) / 2
                if u < 0.5:
                    img, r = old, R * (1 - ease("in", u * 2))
                else:
                    img, r = new, R * ease("out", (u - 0.5) * 2)
                cv.clear(D.C("#120c10"))
                cv.save(); p = skia.Path(); p.addCircle(self.W / 2, self.H / 2, max(r, 0.1)); cv.clipPath(p, doAntiAlias=True)
                cv.drawImage(img, 0, 0); cv.restore()
                cv.drawCircle(self.W / 2, self.H / 2, max(r, 0.1), D.stroke(12 * self.scale))
            cv.scale(self.scale, self.scale)
        else:
            self.draw_scene(cv, i, tl)
            if typ == "flash" and u < 1:  # reference-style: hard cut to white that fades into the new shot
                cv.drawRect(skia.Rect.MakeWH(D.W, D.H), D.fill(tr.get("color", "#fffaf0"), int(255 * (1 - ease("out", u)) * 0.92)))
        D.apply_grain(cv)
        if self.show_captions:
            self.draw_caption(cv, t)
        cv.restore()
        arr = self._readback(surf)
        fade = min(clamp01(t / 0.5), clamp01((sb.duration - t) / 0.8))  # global fade in/out
        if fade < 1:
            arr[..., :3] = (arr[..., :3].astype(np.float32) * fade).astype(np.uint8)
        return arr

    def draw_caption(self, cv, t):
        for g in self.sb.caption_groups:
            if g["start"] <= t < g["end"]:
                size = self.sb.captions.get("size", 58)
                words = g["text"].split()
                lines, cur = [], ""
                for w in words:
                    trial = (cur + " " + w).strip()
                    if D.text_width(trial, size) > 1400 and cur:
                        lines.append(cur); cur = w
                    else:
                        cur = trial
                lines.append(cur)
                y0 = D.H - 70 - (len(lines) - 1) * size * 1.1
                pop = ease("back", clamp01((t - g["start"]) / 0.18))
                for k, ln in enumerate(lines):
                    cv.save(); cv.translate(960, y0 + k * size * 1.1); cv.scale(0.9 + 0.1 * pop, 0.9 + 0.1 * pop)
                    D.text(cv, ln, 0, 0, size, "#ffffff", ink=9, ink_color="#1d1218", shadow=6)
                    cv.restore()
                return

    def manifest(self):
        return {
            "characters": {k: c.hash for k, c in self.chars.items()},
            "locations": {k: v["hash"] for k, v in self.locs.items()},
            "scenes": [{"id": s["id"], "frames": self.sb.scene_frames(i), "location": s["location"], "tod": s.get("tod", "day"),
                        "actors": sorted({a["char"] for a in s.get("actors", [])})} for i, s in enumerate(self.sb.scenes)],
            "fps": self.sb.fps, "frames": self.sb.frames, "duration": self.sb.duration,
        }
