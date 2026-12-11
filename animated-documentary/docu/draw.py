"""Ink-and-flat-fill drawing primitives on Skia. All coordinates are in design pixels (1920x1080 frame)."""
import functools, math
from pathlib import Path
import numpy as np
import skia

ROOT = Path(__file__).resolve().parent.parent
W, H = 1920, 1080
INK_HEX = "#3b2230"  # plum-brown ink from the reference (outlines are never pure black)
FONT_FILE = ROOT / "assets" / "fonts" / "LilitaOne-Regular.ttf"


# Colour grade baked into colours (not a ColorFilter: this Skia build runs filters/gradients/blend modes on a slow
# path, ~100 ns/px, while solid fills and plain image blits are fast). set_grade((r,g,b,ar,ag,ab)) or None.
_GRADE = [None]


def set_grade(g):
    _GRADE[0] = tuple(g) if g else None


class graded:
    def __init__(self, g): self.g = g
    def __enter__(self): self.old = _GRADE[0]; set_grade(self.g)
    def __exit__(self, *a): _GRADE[0] = self.old


@functools.lru_cache(maxsize=16384)
def _C(hexstr, a, g):
    h = hexstr.lstrip("#")
    r, gg, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    if g:
        r = min(255, round(r * g[0] + 255 * g[3])); gg = min(255, round(gg * g[1] + 255 * g[4])); b = min(255, round(b * g[2] + 255 * g[5]))
    return skia.Color(r, gg, b, a)


def C(hexstr, a=255):
    return _C(hexstr, a, _GRADE[0])


def mix_hex(a, b, t):
    """Blend two hex colours (used for time-of-day grading of palettes)."""
    pa = [int(a.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4)]
    pb = [int(b.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4)]
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * t) for x, y in zip(pa, pb))


def shade(hexstr, k):
    """k<0 darkens toward ink-ish, k>0 lightens toward white."""
    return mix_hex(hexstr, "#2a1a26" if k < 0 else "#ffffff", abs(k))


def fill(color, alpha=255):
    return skia.Paint(AntiAlias=True, Color=C(color, alpha) if isinstance(color, str) else color, Style=skia.Paint.kFill_Style)


def stroke(width, color=INK_HEX, alpha=255, cap=skia.Paint.kRound_Cap):
    return skia.Paint(AntiAlias=True, Color=C(color, alpha), Style=skia.Paint.kStroke_Style, StrokeWidth=width,
                      StrokeJoin=skia.Paint.kRound_Join, StrokeCap=cap)


def shape(cv, path, color, ink=4.0, ink_color=INK_HEX, alpha=255):
    """Flat fill + ink outline: the one way every solid thing is drawn."""
    if color:
        cv.drawPath(path, fill(color, alpha))
    if ink:
        cv.drawPath(path, stroke(ink, ink_color, alpha))


def ellipse(cx, cy, rx, ry):
    p = skia.Path(); p.addOval(skia.Rect.MakeLTRB(cx - rx, cy - ry, cx + rx, cy + ry)); return p


def rrect(x, y, w, h, r):
    p = skia.Path(); p.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), r, r)); return p


def poly(pts, close=True):
    p = skia.Path(); p.moveTo(*pts[0])
    for q in pts[1:]:
        p.lineTo(*q)
    if close:
        p.close()
    return p


def smooth_poly(pts, close=True, k=0.5):
    """Closed Catmull-Rom-ish curve through points (soft organic shapes: trees, hair, clouds)."""
    n = len(pts); p = skia.Path(); p.moveTo(*pts[0])
    rng = range(n) if close else range(n - 1)
    for i in rng:
        p0, p1, p2, p3 = pts[(i - 1) % n], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        if not close:
            p0 = pts[max(i - 1, 0)]; p3 = pts[min(i + 2, n - 1)]
        c1 = (p1[0] + (p2[0] - p0[0]) * k / 3, p1[1] + (p2[1] - p0[1]) * k / 3)
        c2 = (p2[0] - (p3[0] - p1[0]) * k / 3, p2[1] - (p3[1] - p1[1]) * k / 3)
        p.cubicTo(*c1, *c2, *p2)
    if close:
        p.close()
    return p


def superellipse(cx, cy, rx, ry, n=2.6, steps=64, squash_top=0.0):
    """Bean/rounded-square head outline. squash_top flattens the crown a little."""
    pts = []
    for i in range(steps):
        a = 2 * math.pi * i / steps
        c, s = math.cos(a), math.sin(a)
        x = rx * math.copysign(abs(c) ** (2 / n), c)
        y = ry * math.copysign(abs(s) ** (2 / n), s)
        if y < 0:
            y *= 1 - squash_top
        pts.append((cx + x, cy + y))
    return poly(pts)


def tube(cv, pts, radius, color, ink=4.0):
    """Outlined bendy limb: ink stroke under a fill stroke along a polyline, so joints are seamless."""
    p = poly(pts, close=False)
    cv.drawPath(p, stroke(2 * radius + 2 * ink, INK_HEX))
    cv.drawPath(p, stroke(2 * radius, color))


def line(cv, pts, width, color=INK_HEX, alpha=255):
    cv.drawPath(poly(pts, close=False), stroke(width, color, alpha))


def np_image(rgba_premul):
    """uint8 (H,W,4) premultiplied RGBA -> skia Image in the native BGRA premul format.
    Any other format is converted on every draw (~400 ms for a full frame); native blits take ~2 ms."""
    bgra = np.ascontiguousarray(rgba_premul[..., [2, 1, 0, 3]])
    return skia.Image.fromarray(bgra, colorType=skia.kBGRA_8888_ColorType, alphaType=skia.kPremul_AlphaType)


def _rgb(hexstr):
    h = hexstr.lstrip("#"); return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32)


@functools.lru_cache(maxsize=64)
def _vgrad_img(top, bot, w, h):
    t = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    rgb = np.broadcast_to(_rgb(top) * (1 - t) + _rgb(bot) * t, (h, w, 3))
    a = np.concatenate([rgb, np.full((h, w, 1), 255, np.float32)], axis=2)
    return np_image(a.astype(np.uint8))


def vgradient(cv, rect, top, bot):
    """Vertical gradient fill of a rect via a cached image at the rect's size (stretching a tiny strip is slow)."""
    img = _vgrad_img(top, bot, max(1, int(rect.width())), max(1, int(rect.height())))
    cv.drawImageRect(img, rect, skia.SamplingOptions(skia.FilterMode.kLinear))


@functools.lru_cache(maxsize=64)
def _glow_img(color, a0):
    n = 128
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    r = np.sqrt((xx - n / 2 + .5) ** 2 + (yy - n / 2 + .5) ** 2) / (n / 2)
    a = np.clip(1 - r, 0, 1) ** 1.6 * a0
    rgb = _rgb(color)
    pm = np.dstack([rgb[0] * a / 255, rgb[1] * a / 255, rgb[2] * a / 255, a])  # premultiplied
    return np_image(pm.astype(np.uint8))


def glow(cv, cx, cy, r, color, a0=160):
    """Soft radial light (premultiplied sprite drawn scaled: fast path)."""
    cv.drawImageRect(_glow_img(color, int(a0) // 8 * 8), skia.Rect.MakeLTRB(cx - r, cy - r, cx + r, cy + r),
                     skia.SamplingOptions(skia.FilterMode.kLinear))


@functools.lru_cache(maxsize=1)
def typeface():
    return skia.Typeface.MakeFromFile(str(FONT_FILE))


def text(cv, s, x, y, size, color="#ffffff", align="center", ink=0.0, ink_color=INK_HEX, shadow=0):
    font = skia.Font(typeface(), size)
    w = font.measureText(s)
    x0 = x - w / 2 if align == "center" else (x - w if align == "right" else x)
    blob = skia.TextBlob.MakeFromString(s, font)
    if shadow:
        cv.drawTextBlob(blob, x0 + shadow * 0.35, y + shadow, fill("#1a0f16", 150))
    if ink:
        cv.drawTextBlob(blob, x0, y, stroke(ink, ink_color))
    cv.drawTextBlob(blob, x0, y, fill(color))
    return w


def text_width(s, size):
    return skia.Font(typeface(), size).measureText(s)


@functools.lru_cache(maxsize=4)
def grain_image(w, h, seed=7):
    """Paper grain + soft blotches + vignette as a black overlay whose alpha = 1 - multiplier.
    Drawing black at alpha a is exactly dst * (1 - a): a multiply darken, but on Skia's fast blit path."""
    from PIL import Image, ImageFilter
    rng = np.random.default_rng(seed)
    small = rng.normal(0, 1, (135, 240)).astype(np.float32)
    lo = Image.fromarray(((small - small.min()) / np.ptp(small) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    lo = np.asarray(lo.filter(ImageFilter.GaussianBlur(max(1, 18 * w / W))), np.float32) / 255
    fine = rng.normal(0, 1, (h, w)).astype(np.float32)
    v = 0.975 - 0.07 * (lo - 0.5) - 0.022 * fine
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    v *= 1 - 0.20 * np.clip(r - 0.55, 0, 1) ** 1.6
    a = np.clip((1 - v) * 255, 0, 255).astype(np.uint8)
    z = np.zeros_like(a)
    return np_image(np.dstack([z, z, z, a]))


def apply_grain(cv, seed=7):
    """Overlay grain in device pixels (call with the canvas at any transform)."""
    info = cv.imageInfo()
    cv.save(); cv.resetMatrix()
    cv.drawImage(grain_image(info.width(), info.height(), seed), 0, 0)
    cv.restore()
