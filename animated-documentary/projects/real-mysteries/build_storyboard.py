"""Writes storyboard.json. Scene starts are word anchors from work/words.json (see the index list in research)."""
import json
from pathlib import Path

OUT = Path(__file__).with_name("storyboard.json")
scenes = []


def W(i, e=""):
    return f"w{i}{e}"


def S(start, loc, tod, cam, actors=(), ov=(), tr=None, drift=1.0, rep=False, props=()):
    s = {"id": f"s{len(scenes) + 1:03d}", "start": W(start) if isinstance(start, int) else start, "location": loc, "tod": tod,
         "camera": cam, "drift": drift}
    if actors: s["actors"] = list(actors)
    if ov: s["overlays"] = list(ov)
    if props: s["props"] = list(props)
    if tr: s["transition"] = {"type": tr, "dur": 0.3 if tr == "flash" else 0.5}
    if rep: s["repeat_ok"] = True
    scenes.append(s)


def cam(a, b, ease="smoother"):
    return [[0, list(a)], ["p1", list(b), ease]]


def A(char, x, y=930, scale=1.0, view="3q", facing=1, expr="neutral", pose="stand", track=(), **kw):
    return {"char": char, "x": x, "y": y, "scale": scale, "view": view, "facing": facing, "expr": expr, "pose": pose,
            "track": list(track), **kw}


def lab(text, at, sub=None, x=960, y=150, size=62, **kw):
    o = {"type": "label", "text": text, "at": W(at) if isinstance(at, int) else at, "x": x, "y": y, "size": size, **kw}
    if sub: o["sub"] = sub
    return o


def stamp(text, at, x=1350, y=330, rot=-10, size=90):
    return {"type": "stamp", "text": text, "at": W(at), "x": x, "y": y, "rot": rot, "size": size}


def txt(text, at, x=960, y=260, size=80, **kw):
    return {"type": "text", "text": text, "at": W(at), "x": x, "y": y, "size": size, **kw}


def counter(frm, to, at, suffix="", x=960, y=300, dur=1.4, size=120, prefix=""):
    return {"type": "counter", "from": frm, "to": to, "at": W(at), "suffix": suffix, "prefix": prefix, "x": x, "y": y,
            "dur": dur, "size": size}


def arrow(frm, to, at):
    return {"type": "arrow", "from": list(frm), "to": list(to), "at": W(at)}


def ev(at, **kw):
    return {"at": W(at) if isinstance(at, int) else at, **kw}


def card(start, n, title):
    S(start, f"card_{n}", "interior", cam((960, 560, 1.0), (960, 530, 1.16)), ov=[lab(title, start + 2, y=860, size=58)],
      tr="dip")


WIDE = (960, 540, 1.0)

# ---------------- intro ----------------
S(0, "map_world", "day", cam((960, 540, 1.0), (960, 520, 1.25)),
  ov=[txt("?", 3, x=560, y=380, size=160), txt("?", 6, x=1380, y=420, size=140), txt("?", 9, x=1000, y=760, size=120)])
S(11, "curon_lake", "golden", cam((700, 520, 1.05), (1100, 520, 1.1)), ov=[stamp("TRUE STORIES", 18)])
S(20, "title_main", "interior", cam((960, 560, 1.0), (960, 520, 1.2)), tr="flash")

# ---------------- 1 Curon ----------------
card(30, 1, "THE TOWN THAT DISAPPEARED UNDERWATER")
S(37, "map_italy", "day", cam((960, 540, 1.0), (1000, 470, 1.6)), ov=[lab("1950", 38)])
S(40, "curon_village", "day", cam((700, 560, 1.05), (1150, 540, 1.1)),
  actors=[A("villager_it", 300, view="side", expr="happy", track=[ev(40, walk_to=820, speed=150)])])
S(46, "paper_curon", "day", cam((960, 500, 1.0), (960, 420, 1.25)), drift=0.3)
S(55, "curon_village", "day", cam((1150, 620, 1.35), (1250, 560, 1.25)), rep=True,
  actors=[A("villager_it", 840, view="3q", expr="neutral")], ov=[lab("CURON", 59, sub="South Tyrol, Italy", x=600)])
S(60, "curon_village", "day", cam((800, 640, 1.4), (760, 640, 1.5)), rep=True,
  actors=[A("scientist", 640, view="3q", track=[ev(61, pose="present"), ev(65, pose="point")])],
  ov=[arrow((1240, 260), (1460, 360), 62), arrow((1760, 260), (1560, 360), 63), lab("2 LAKES = 1 RESERVOIR", 66, x=1440)])
S(69, "curon_village", "day", cam((900, 620, 1.3), (1000, 600, 1.2)), rep=True,
  actors=[A("villager_it", 1000, view="side", facing=-1, expr="sad", pose="hold_r", prop="bag",
            track=[ev(71, walk_to=500, speed=110)])], ov=[stamp("DEMOLISHED", 73, x=1400, y=300)])
S(76, "curon_lake", "day", cam((960, 700, 1.3), (960, 540, 1.0)), tr="xfade")
S(79, "curon_lake", "day", cam((960, 540, 1.0), (1180, 420, 1.7)), rep=True, ov=[lab("14TH CENTURY", 93, x=700)])
S(95, "curon_lake", "golden", cam((1180, 480, 1.4), (1000, 540, 1.05)), rep=True, drift=2)
S(108, "curon_ice", "day", cam((960, 540, 1.0), (1060, 540, 1.08)), tr="xfade")
S(114, "curon_ice", "day", cam((800, 640, 1.3), (1000, 600, 1.3)), rep=True,
  actors=[A("villager_it", 420, view="side", expr="happy", track=[ev(114, walk_to=960, speed=120)])])

# ---------------- 2 Yamaguchi ----------------
card(121, 2, "THE MAN WHO SURVIVED TWO ATOMIC BOMBS")
S(130, "japan_town", "day", cam((800, 560, 1.05), (1100, 560, 1.1)), ov=[lab("AUGUST 1945", 131)],
  actors=[A("yamaguchi", 400, view="side", prop="briefcase", pose="hold_r", track=[ev(130, walk_to=1000, speed=140)])])
S(135, "japan_town", "day", cam((960, 600, 1.8), (960, 620, 1.9)), rep=True,
  actors=[A("yamaguchi", 900, view="3q", prop="briefcase", pose="hold_r")],
  ov=[lab("TSUTOMU YAMAGUCHI", 137, sub="engineer, 1916-2010", x=1380, y=200, size=56)])
S(140, "map_hiroshima", "day", cam((960, 540, 1.0), (820, 520, 1.6)))
S(146, "japan_blast", "day", cam((960, 540, 1.0), (1100, 500, 1.1)), tr="flash",
  actors=[A("yamaguchi", 600, view="back", expr="surprised", track=[ev(150, pose="shocked")])])
S(152, "japan_blast", "day", cam((760, 640, 1.5), (760, 660, 1.6)), rep=True,
  actors=[A("yamaguchi", 700, view="3q", expr="worried", pose="shocked", look=[3, -1])],
  ov=[counter(0, 3, 155, suffix=" KM AWAY", x=1340, y=260)])
S(158, "japan_town", "dusk", cam((960, 620, 1.5), (960, 600, 1.4)), rep=True,
  actors=[A("yamaguchi", 960, view="front", expr="sad", track=[ev(163, expr="neutral")])], ov=[stamp("SURVIVED", 164, x=1420)])
S(165, "map_nagasaki", "day", cam((960, 540, 1.0), (1100, 600, 1.4)), ov=[lab("2 DAYS LATER", 165), arrow((760, 560), (1110, 620), 168)])
S(177, "japan_town", "day", cam((600, 560, 1.1), (900, 560, 1.1)), rep=True, ov=[lab("NAGASAKI", 180)],
  actors=[A("yamaguchi", 500, view="side", track=[ev(177, walk_to=900, speed=120)])])
S(181, "office_jp", "day", cam((960, 600, 1.2), (900, 620, 1.35)), ov=[lab("9 AUGUST 1945", 183)],
  actors=[A("yamaguchi", 700, view="3q", expr="talk", pose="present"), A("scientist", 1180, view="3q", facing=-1, expr="worried")])
S(189, "japan_blast", "day", cam((960, 540, 1.0), (1300, 480, 1.25)), tr="flash", rep=True)
S(193, "japan_town", "dusk", cam((960, 600, 1.9), (960, 620, 2.0)), rep=True,
  actors=[A("yamaguchi", 960, view="front", expr="surprised", track=[ev(196, expr="neutral")])],
  ov=[stamp("SURVIVED TWICE", 195, x=1450, y=300)])
S(199, "japan_town", "day", cam((960, 540, 1.0), (960, 560, 1.12)), rep=True, ov=[counter(0, 93, 204, suffix=" YEARS OLD")])
S(206, "paper_yamaguchi", "day", cam((960, 500, 1.0), (960, 440, 1.2)), drift=0.3, ov=[stamp("OFFICIAL", 208, x=1300, y=760)])

# ---------------- 3 Lake Nyos ----------------
card(216, 3, "THE LAKE THAT EXPLODED")
S(222, "map_cameroon", "day", cam((960, 540, 1.0), (960, 600, 1.5)), ov=[lab("21 AUGUST 1986", 226)])
S(231, "nyos_lake", "dusk", cam((700, 540, 1.05), (1100, 540, 1.05)), ov=[lab("LAKE NYOS", 231)])
S(235, "nyos_gas", "dusk", cam((960, 600, 1.3), (960, 540, 1.0)), ov=[txt("CO2", 241, y=320, size=110)])
S(243, "nyos_lake", "dusk", cam((960, 600, 1.0), (960, 880, 1.7)), rep=True, ov=[lab("TRAPPED DEEP BELOW", 249)])
S(253, "nyos_gas", "night", cam((960, 600, 1.4), (960, 540, 1.0), "out"), tr="flash")
S(260, "office_research", "day", cam((960, 600, 1.25), (900, 620, 1.4)),
  actors=[A("scientist", 760, view="3q", expr="talk", track=[ev(262, pose="present")])], ov=[lab("HEAVIER THAN AIR", 263, x=1300)])
S(266, "nyos_gas", "night", cam((600, 560, 1.1), (1300, 600, 1.1)), rep=True)
S(274, "nyos_village", "night", cam((960, 540, 1.0), (1150, 600, 1.2)))
S(279, "nyos_village", "night", cam((1300, 640, 1.5), (1200, 620, 1.4)), tr="dip", rep=True, drift=2)
S(292, "nyos_lake", "night", cam((960, 540, 1.0), (960, 560, 1.1)), rep=True, ov=[counter(0, 1700, 293, prefix="AROUND ", y=320)])
S(299, "nyos_lake", "day", cam((700, 620, 1.3), (900, 620, 1.3)), rep=True, tr="xfade",
  actors=[A("scientist", 600, view="3q", expr="talk", pose="point"), A("herder", 1000, view="3q", facing=-1, expr="neutral")],
  ov=[lab("PIPES INSTALLED, 2001", 302)])
S(306, "nyos_lake", "day", cam((640, 620, 1.9), (640, 640, 2.0)), rep=True,
  actors=[A("scientist", 600, view="front", expr="happy", track=[ev(307, pose="point_up")])])

# ---------------- 4 Snake Island ----------------
card(318, 4, "THE ISLAND FULL OF SNAKES")
S(325, "map_brazil", "day", cam((960, 540, 1.0), (1060, 600, 1.5)))
S(333, "snake_island", "day", cam((960, 540, 1.0), (960, 500, 1.2)), ov=[lab("ILHA DA QUEIMADA GRANDE", 338, size=54)])
S(342, "snake_island", "golden", cam((1100, 480, 1.4), (1100, 480, 1.5)), rep=True, ov=[stamp("SNAKE ISLAND", 347, x=960, y=760, rot=-6)])
S(349, "snake_jungle", "day", cam((600, 760, 1.2), (1300, 760, 1.2)), ov=[lab("GOLDEN LANCEHEAD", 354)])
S(357, "snake_jungle", "day", cam((960, 900, 1.9), (1060, 900, 2.0)), rep=True, ov=[stamp("DANGER", 360, x=960, y=300)])
S(366, "snake_island", "golden", cam((960, 500, 1.5), (960, 540, 1.0)), rep=True, ov=[lab("ONLY HERE", 368)])
S(372, "snake_island", "day", cam((960, 540, 1.0), (940, 560, 1.08)), rep=True,
  actors=[A("navy", 520, y=1200, scale=1.5, view="front", expr="angry", pose="hips", track=[ev(380, pose="cross")])],
  ov=[stamp("NO LANDING", 380, x=1300, y=300)])
S(385, "snake_jungle", "day", cam((800, 700, 1.15), (1000, 680, 1.2)), rep=True,
  actors=[A("navy", 500, view="side", track=[ev(386, walk_to=900, speed=120)]),
          A("scientist", 250, view="side", expr="worried", track=[ev(387, walk_to=650, speed=120)])])

# ---------------- 5 Coral Castle ----------------
card(396, 5, "THE MAN WHO BUILT A CASTLE FOR A LOST LOVE")
S(408, "coral_castle", "day", cam((700, 600, 1.2), (800, 620, 1.35)), ov=[lab("FLORIDA, 1923", 409),
  lab("EDWARD LEEDSKALNIN", 415, sub="1887-1951", x=1350, y=320, size=52)],
  actors=[A("leedskalnin", 640, view="3q", expr="neutral", track=[ev(417, pose="present")])])
S(417, "coral_castle", "day", cam((960, 540, 1.0), (1150, 520, 1.15)), rep=True)
S(425, "latvia", "golden", cam((960, 620, 1.35), (960, 640, 1.45)), tr="flash", ov=[lab("BACK HOME IN LATVIA", 426)],
  actors=[A("leedskalnin", 760, view="3q", expr="happy", track=[ev(433, expr="sad")]),
          A("agnes", 1160, view="3q", facing=-1, expr="neutral", track=[ev(433, facing=1, view="side", expr="sad"), ev(436, walk_to=1600, speed=140)])])
S(442, "latvia", "golden", cam((1100, 620, 1.9), (1100, 640, 2.0)), rep=True,
  actors=[A("agnes", 1100, view="front", expr="happy")], ov=[txt("SWEET SIXTEEN", 446, y=220, size=90)])
S(448, "latvia", "golden", cam((960, 560, 1.0), (760, 620, 1.3)), rep=True, drift=2,
  actors=[A("leedskalnin", 760, view="front", expr="sad")])
S(451, "coral_castle", "day", cam((600, 640, 1.35), (700, 620, 1.3)), rep=True,
  actors=[A("leedskalnin", 700, view="3q", expr="neutral", pose="hold", track=[ev(457, pose="lean_in")])],
  ov=[lab("1923 - 1951", 454), stamp("SEVERAL TONS", 464, x=1400, y=320)])
S(467, "coral_castle", "night", cam((960, 540, 1.0), (900, 560, 1.12)), rep=True,
  actors=[A("leedskalnin", 900, view="side", track=[ev(468, walk_to=1150, speed=90)])])
S(474, "coral_castle", "golden", cam((800, 600, 1.2), (1100, 600, 1.2)), rep=True,
  actors=[A("leedskalnin", 600, view="side", pose="hold", track=[ev(476, walk_to=1150, speed=110)])],
  ov=[lab("10 MILES", 484)])
S(486, "paper_castle", "day", cam((960, 500, 1.0), (660, 760, 1.5)), drift=0.3, ov=[lab("PULLEYS + TRIPODS", 492, x=1300, y=160)])
S(496, "coral_castle", "day", cam((480, 600, 1.4), (560, 620, 1.5)), rep=True,
  actors=[A("leedskalnin", 650, view="3q", expr="worried", pose="think")], ov=[counter(0, 1000, 502, suffix="+ TONS", x=1300)])
S(509, "coral_castle", "day", cam((650, 620, 2.0), (650, 640, 2.1)), rep=True,
  actors=[A("leedskalnin", 650, view="front", expr="smug", pose="think")])

# ---------------- 6 Meat shower ----------------
card(513, 6, "THE DAY IT RAINED MEAT")
S(520, "kentucky_farm", "day", cam((960, 540, 1.0), (1100, 560, 1.1)), ov=[lab("KENTUCKY, MARCH 1876", 525)])
S(528, "kentucky_farm", "day", cam((760, 640, 1.45), (800, 640, 1.5)), rep=True,
  actors=[A("farm_woman", 760, view="3q", expr="happy", pose="hold")], ov=[lab("OLYMPIA SPRINGS", 537, x=1300)])
S(540, "kentucky_meat", "day", cam((800, 600, 1.4), (800, 560, 1.25)), tr="flash",
  actors=[A("farm_woman", 760, view="front", expr="surprised", pose="shocked", look=[0, -3])])
S(549, "kentucky_meat", "day", cam((960, 560, 1.3), (960, 540, 0.9)), rep=True, ov=[lab("ABOUT 100 YARDS", 553)])
S(559, "kentucky_meat", "day", cam((960, 640, 1.4), (960, 640, 1.5)), rep=True,
  actors=[A("farmer", 760, view="3q", expr="worried", pose="hold"), A("farmer2", 1160, view="3q", facing=-1, expr="worried",
          track=[ev(565, expr="surprised")])])
S(567, "kentucky_meat", "day", cam((1160, 620, 1.9), (1160, 640, 2.0)), rep=True,
  actors=[A("farmer2", 1160, view="front", expr="neutral", pose="think")],
  ov=[txt("MUTTON?", 571, x=700, y=300), txt("VENISON?", 573, x=1600, y=300)])
S(574, "office_doctor", "interior", cam((960, 600, 1.25), (900, 620, 1.35)),
  actors=[A("doctor", 760, view="3q", expr="neutral", pose="read", prop="newspaper", track=[ev(583, pose="point_up"), ev(583, prop=None)])])
S(584, "kentucky_vultures", "day", cam((960, 700, 1.2), (960, 380, 1.3)))
S(594, "paper_meat", "day", cam((960, 500, 1.0), (960, 420, 1.25)), drift=0.3)

# ---------------- 7 Mary Celeste ----------------
card(602, 7, "THE SHIP FOUND WITH NOBODY ON BOARD")
S(611, "gratia_deck", "day", cam((960, 620, 1.3), (1000, 600, 1.25)), ov=[lab("DECEMBER 1872", 612)],
  actors=[A("captain", 800, view="3q", expr="neutral"), A("sailor", 1150, view="3q", expr="surprised", track=[ev(623, pose="point")])])
S(623, "celeste_sea", "day", cam((960, 540, 1.0), (1100, 480, 1.3)), ov=[lab("ATLANTIC OCEAN", 629)])
S(631, "celeste_sea", "day", cam((1100, 440, 1.6), (1100, 420, 1.75)), rep=True, ov=[lab("MARY CELESTE", 634, y=900)])
S(636, "map_atlantic", "day", cam((960, 540, 1.0), (760, 500, 1.3)), ov=[arrow((720, 470), (1500, 560), 640)])
S(644, "celeste_sea", "dusk", cam((960, 540, 1.0), (1000, 520, 1.1)), rep=True, ov=[counter(0, 10, 645, suffix=" ON BOARD", y=200)])
S(657, "celeste_deck", "day", cam((400, 700, 1.5), (900, 680, 1.4)), ov=[lab("CARGO: UNTOUCHED", 658, x=1100)],
  actors=[A("captain", 1100, view="3q", facing=-1, expr="worried", track=[ev(662, look=[-3, 0])])])
S(669, "celeste_deck", "day", cam((960, 540, 1.0), (960, 600, 1.2)), rep=True, drift=2, ov=[stamp("VANISHED", 673, x=960, y=330)])
S(675, "celeste_deck", "day", cam((1200, 620, 1.4), (1200, 620, 1.5)), rep=True,
  actors=[A("sailor", 1100, view="3q", expr="worried", pose="point")], ov=[lab("LIFEBOAT: MISSING", 681)])
S(684, "paper_celeste", "day", cam((960, 500, 1.0), (960, 440, 1.2)), drift=0.3, ov=[stamp("UNSOLVED", 690, x=1300, y=760)])

# ---------------- 8 Airport ----------------
card(695, 8, "THE MAN WHO LIVED IN AN AIRPORT")
S(704, "map_paris", "day", cam((960, 540, 1.0), (960, 480, 1.5)), ov=[lab("1988", 705)])
S(707, "airport", "interior", cam((800, 600, 1.2), (1000, 600, 1.2)),
  ov=[lab("MEHRAN KARIMI NASSERI", 711, sub="refugee, c.1945-2022", size=54, y=140)],
  actors=[A("nasseri", 400, view="side", pose="hold_r", prop="briefcase", track=[ev(707, walk_to=1000, speed=130)])])
S(716, "airport", "interior", cam((960, 540, 1.0), (1300, 540, 1.0)), rep=True, ov=[lab("CHARLES DE GAULLE AIRPORT", 716, y=820, size=54)])
S(722, "airport", "interior", cam((960, 600, 1.9), (960, 620, 2.0)), rep=True,
  actors=[A("nasseri", 960, view="front", expr="worried", pose="read", prop="letter")], ov=[stamp("NO PAPERS", 726, x=1450)])
S(733, "airport", "interior", cam((960, 620, 1.4), (960, 620, 1.5)), rep=True,
  actors=[A("nasseri", 960, view="front", expr="neutral", track=[ev(734, pose="shrug")])])
S(736, "airport", "interior", cam((960, 700, 1.5), (960, 700, 1.6)), rep=True,
  actors=[A("nasseri", 900, view="front", expr="sleep")], ov=[lab("TERMINAL 1", 743)])
S(745, "airport", "interior", cam((1100, 640, 1.5), (1000, 640, 1.6)), rep=True,
  actors=[A("nasseri", 1050, view="3q", expr="neutral", pose="read", prop="newspaper",
            track=[ev(756, pose="hold", prop="pen")])])
S(760, "airport", "interior", cam((960, 540, 1.0), (700, 540, 1.05)), rep=True, ov=[counter(0, 18, 764, suffix=" YEARS")],
  actors=[A("nasseri", 900, view="front", expr="neutral", scale=0.8)])
S(766, "paper_terminal", "day", cam((960, 500, 1.0), (960, 420, 1.25)), drift=0.3)

# ---------------- 9 Laughter ----------------
card(775, 9, "THE SCHOOLS WHERE NOBODY COULD STOP LAUGHING")
S(784, "map_tanganyika", "day", cam((960, 540, 1.0), (1000, 600, 1.5)), ov=[lab("JANUARY 1962", 785)])
S(788, "school_out", "day", cam((960, 540, 1.0), (1250, 560, 1.15)), ov=[lab("GIRLS' BOARDING SCHOOL", 790, size=56)])
S(799, "classroom", "day", cam((960, 620, 1.3), (960, 620, 1.4)),
  actors=[A("girl1", 640, view="3q", expr="neutral", track=[ev(801, expr="happy"), ev(802, pose="arms_up")]),
          A("girl2", 960, view="front", expr="neutral", track=[ev(802, expr="happy"), ev(803, pose="shrug")]),
          A("girl3", 1280, view="3q", facing=-1, expr="surprised", track=[ev(803, expr="happy"), ev(804, pose="arms_up")])],
  ov=[txt("HA HA HA!", 802, x=1640, y=430, size=70)])
S(806, "school_out", "golden", cam((900, 620, 1.3), (1100, 620, 1.3)), rep=True, ov=[lab("MORE THAN HALF", 809)],
  actors=[A("girl1", 500, view="side", expr="happy", track=[ev(806, walk_to=1000, speed=160)]),
          A("girl3", 700, view="side", expr="happy", track=[ev(807, walk_to=1250, speed=170)])])
S(815, "classroom", "day", cam((960, 620, 1.5), (960, 620, 1.6)), rep=True,
  actors=[A("girl2", 760, view="3q", expr="happy", pose="arms_up", track=[ev(823, expr="sad", pose="stand")]),
          A("girl3", 1160, view="3q", facing=-1, expr="happy", track=[ev(825, expr="sleep", pose="shocked")])])
S(826, "school_out", "day", cam((1250, 560, 1.3), (1250, 560, 1.4)), rep=True, ov=[stamp("CLOSED", 829, x=1250, y=360)])
S(831, "map_tanganyika", "day", cam((1000, 600, 1.5), (960, 540, 1.0)), rep=True,
  ov=[arrow((1000, 560), (760, 420), 834), arrow((1000, 560), (1250, 420), 836), arrow((1000, 560), (1260, 720), 838),
      lab("HUNDREDS AFFECTED", 840)])
S(847, "office_research", "day", cam((960, 600, 1.2), (960, 620, 1.35)), rep=True,
  actors=[A("scientist", 960, view="front", expr="neutral", pose="read", prop="letter")],
  ov=[lab("MASS PSYCHOGENIC ILLNESS", 852, size=54)])
S(855, "classroom", "day", cam((960, 600, 1.2), (960, 620, 1.3)), rep=True,
  actors=[A("girl1", 640, view="3q", expr="worried"), A("girl2", 960, view="front", expr="worried"),
          A("girl3", 1280, view="3q", facing=-1, expr="worried")],
  ov=[arrow((700, 400), (900, 400), 857), arrow((1020, 400), (1220, 400), 859), lab("STRESS", 856, y=180)])

# ---------------- 10 Vesna ----------------
card(868, 10, "THE WOMAN WHO FELL FROM THE SKY")
S(879, "airport", "interior", cam((960, 620, 1.4), (960, 620, 1.5)), rep=True, ov=[lab("JANUARY 1972", 880),
  lab("VESNA VULOVIC", 888, sub="flight attendant, 1950-2016", x=1400, y=330, size=54)],
  actors=[A("vesna", 800, view="3q", expr="happy", track=[ev(886, pose="wave")])])
S(890, "sky_plane", "day", cam((960, 540, 1.0), (960, 540, 1.15)))
S(895, "map_czech", "day", cam((960, 540, 1.0), (1000, 470, 1.4)))
S(897, "sky_plane", "day", cam((960, 540, 1.2), (960, 540, 1.3)), rep=True)
S(901, "sky_broken", "day", cam((960, 540, 1.1), (960, 600, 1.0)), tr="flash")
S(907, "sky_fall", "day", cam((960, 540, 1.0), (960, 600, 1.05)), tr="dip", drift=2)
S(913, "sky_fall", "day", cam((960, 540, 1.0), (960, 1900, 1.0), "inout"), rep=True)
S(923, "snow_forest", "night", cam((960, 540, 1.0), (960, 600, 1.15)), drift=2)
S(933, "airport", "interior", cam((800, 600, 1.9), (800, 620, 2.0)), rep=True,
  actors=[A("vesna", 800, view="front", expr="happy", track=[ev(934, pose="wave")])], ov=[stamp("SURVIVED", 934, x=1400)])
S(936, "sky_fall", "day", cam((960, 900, 1.0), (960, 1300, 1.0)), rep=True,
  ov=[counter(0, 10000, 941, suffix="+ METRES", y=300)])
S(946, "paper_vesna", "day", cam((960, 500, 1.0), (960, 420, 1.25)), drift=0.3, ov=[stamp("RECORD", 948, x=1300, y=760)])
S(953, "office_research", "day", cam((960, 620, 1.5), (960, 620, 1.6)), rep=True,
  actors=[A("scientist", 960, view="front", expr="worried", pose="think")], ov=[txt("10,000 M?", 955, x=1400, y=260)])
S(958, "airport", "interior", cam((960, 560, 1.2), (900, 600, 1.35)), rep=True,
  actors=[A("vesna", 900, view="front", expr="happy", pose="hips")])

# ---------------- outro ----------------
S(969, "nyos_gas", "dusk", cam((700, 560, 1.1), (1100, 560, 1.1)), tr="xfade", rep=True)
S(975, "curon_lake", "golden", cam((1180, 460, 1.5), (1100, 520, 1.2)), rep=True)
S(980, "map_world", "day", cam((960, 520, 1.25), (960, 540, 1.0)), rep=True,
  ov=[txt("?", 982, x=560, y=380, size=160), txt("?", 984, x=1380, y=420, size=140), txt("?", 986, x=1000, y=760, size=120)])
S(990, "title_end", "interior", cam((960, 560, 1.0), (960, 520, 1.22)), tr="dip")

sb = {"title": "10 Real-Life Mysteries That Sound Completely Made Up", "fps": 30, "size": [1920, 1080], "tail": 1.2,
      "words": "work/words.json", "characters": "characters", "locations": "locations.json",
      "captions": {"enabled": True, "max_words": 7, "size": 58}, "scenes": scenes}
starts = [int(s["start"][1:]) for s in scenes if isinstance(s["start"], str)]
assert starts == sorted(starts) and len(set(starts)) == len(starts), "scene starts must increase"
if OUT.with_name("work").joinpath("voice_el.wav").exists():  # the user's voiceover (kept out of git) wins over the TTS
    sb["voice"] = "work/voice_el.wav"
OUT.write_text(json.dumps(sb, indent=1))
print(len(scenes), "scenes ->", OUT)
