"""Hand props, drawn in character units with the hand at the origin and the forearm pointing along +y.
Also usable as world props via draw_prop at any transform (insert shots scale them up)."""
import skia
from . import draw as D


def draw_prop(cv, name, ink, t=0.0):
    fn = PROPS.get(name)
    if fn is None:
        raise KeyError(f"unknown prop {name!r}; known: {sorted(PROPS)}")
    fn(cv, ink)


def _cane(cv, ink):
    D.tube(cv, [(0, -4), (0, 30)], 1.1, "#2b1d1a", ink * 0.6)
    p = skia.Path(); p.moveTo(0, -4); p.quadTo(0, -10, 5, -9.5); p.quadTo(8, -9, 7.5, -6)
    cv.drawPath(p, D.stroke(2.2 + ink * 1.2)); cv.drawPath(p, D.stroke(2.2, "#2b1d1a"))
    D.shape(cv, D.rrect(-1.6, 28, 3.2, 3, 0.8), "#d9b45a", ink * 0.4)


def _newspaper(cv, ink):
    D.shape(cv, D.rrect(-9, -2, 18, 24, 0.8), "#efe6cf", ink * 0.7)
    D.line(cv, [(-7, 2), (7, 2)], 1.6, "#3b2230")
    for y in (6, 9, 12, 15, 18):
        D.line(cv, [(-7, y), (-0.8, y)], 0.6, "#8c7f6a"); D.line(cv, [(0.8, y), (7, y)], 0.6, "#8c7f6a")


def _letter(cv, ink):
    D.shape(cv, D.rrect(-6, -2, 12, 16, 0.6), "#fbf6e8", ink * 0.6)
    for y in (2, 4.5, 7, 9.5):
        D.line(cv, [(-4, y), (4, y)], 0.5, "#9b8f7a")
    D.shape(cv, D.ellipse(2.5, 11.5, 1.8, 1.8), "#b3263a", ink * 0.4)


def _money(cv, ink):
    for i in range(3):
        D.shape(cv, D.rrect(-8 + i * 0.6, -2 - i * 1.6, 16, 8, 0.6), "#a9c79a", ink * 0.5)
    D.shape(cv, D.rrect(-1.5, -5.5, 3, 9, 0.4), "#f0e4c0", ink * 0.4)


def _briefcase(cv, ink):
    D.shape(cv, D.rrect(-3, -4, 6, 4, 1.5), None, ink * 0.9)
    D.shape(cv, D.rrect(-11, -1, 22, 15, 2), "#6e4128", ink)
    D.line(cv, [(-11, 4), (11, 4)], ink * 0.5)
    D.shape(cv, D.rrect(-1.5, 2.6, 3, 2.6, 0.5), "#d9b45a", ink * 0.4)


def _telegram(cv, ink):
    D.shape(cv, D.rrect(-7, -2, 14, 10, 0.5), "#f3e2b0", ink * 0.6)
    D.line(cv, [(-5, 1.5), (5, 1.5)], 0.9, "#3b2230")
    D.line(cv, [(-5, 4.5), (3, 4.5)], 0.5, "#9b8f7a")


def _pen(cv, ink):
    D.tube(cv, [(0, -3), (0, 9)], 0.9, "#2d2a35", ink * 0.4)
    D.shape(cv, D.poly([(-0.8, 9), (0.8, 9), (0, 11.5)]), "#d9b45a", ink * 0.3)


def _glass(cv, ink):
    D.shape(cv, D.poly([(-3.5, -9), (3.5, -9), (0.6, -3), (-0.6, -3)]), "#f6d77a", ink * 0.5)
    D.line(cv, [(0, -3), (0, 2)], ink * 0.6)
    D.line(cv, [(-2.5, 2), (2.5, 2)], ink * 0.6)


def _contract(cv, ink):
    D.shape(cv, D.rrect(-7, -3, 14, 19, 0.6), "#fbf6e8", ink * 0.6)
    D.line(cv, [(-5, 0), (5, 0)], 1.2, "#3b2230")
    for y in (3, 5.5, 8, 10.5):
        D.line(cv, [(-5, y), (5, y)], 0.45, "#9b8f7a")
    D.shape(cv, D.ellipse(3.5, 13.5, 2.2, 2.2), "#b3263a", ink * 0.4)
    D.line(cv, [(-5, 13.5), (0, 13.5)], 0.5, "#3b2230")


def _bag(cv, ink):
    D.shape(cv, D.smooth_poly([(-2, -2), (2, -2), (9, 8), (6, 16), (-6, 16), (-9, 8)], k=0.5), "#c9a46a", ink)
    D.line(cv, [(-2.5, 0), (2.5, 0)], ink * 0.9)
    D.text(cv, "F", 0, 12, 9, "#3b2230")


def _key(cv, ink):
    D.shape(cv, D.ellipse(0, -2, 2.6, 2.6), "#d9b45a", ink * 0.5)
    D.tube(cv, [(0, 0.5), (0, 9)], 0.7, "#d9b45a", ink * 0.4)


PROPS = {"cane": _cane, "newspaper": _newspaper, "letter": _letter, "money": _money, "briefcase": _briefcase,
         "telegram": _telegram, "pen": _pen, "glass": _glass, "contract": _contract, "bag": _bag, "key": _key}
