"""demo_001: studio upgrade milestone (no narration, ~12 s).
Dad walks up the aisle, turns to a window, notices the tiny hole, does a take to camera, then
reaches up and pulls the window shade down (the shade slides on its own track; his hand rides it).
Covers: walk, turn and look, expressive reaction, object interaction, four camera set-ups."""
import json
from pathlib import Path

HERE = Path(__file__).parent
WALL, PITCH, WIN_DY, WIN_Z = 1.70, 0.84, -0.14, 1.08
ROW = -1                                    # hero window row (forward of the seats)
WY = ROW * PITCH + WIN_DY                   # window centre y
HOLE = [WALL + 0.03, WY, WIN_Z - 0.13]
STAND = [1.22, WY]                          # where Dad stands at the window
SHADE = [WALL - 0.012, WY, 1.27]            # pull tab, shade raised
SEATS = {"pax_a": [0.42, PITCH], "pax_b": [1.38, PITCH], "pax_c": [0.9, 2 * PITCH], "pax_d": [-0.42, PITCH],
         "pax_e": [-0.9, 2 * PITCH], "pax_f": [0.42, 3 * PITCH]}
PAX = list(SEATS)
DRESS = {"hero_row": ROW, "shades": [0.22, 0.6, 0.0, 0.0, 0.3, 0.5, 0.25]}
shots = []


def P(c, f=0, **k):
    return {"character": c, "frame": f, **k}


def pax(look="dad"):
    ex = {"pax_a": "curious", "pax_b": "happy", "pax_c": "neutral", "pax_d": "happy", "pax_e": "curious",
          "pax_f": "neutral"}
    return [P(c, 0, action="idle", expression=ex[c], look_at=look) for c in PAX]


def shot(id, n, camera, dad, perf, props=(), beat=""):
    blocking = {"dad": dad, **{c: {"position": p, "facing": 0, "seat": 0.45} for c, p in SEATS.items()}}
    s = {"id": id, "start_frame": 0, "end_frame": n, "location": "airliner_cabin", "lighting": "cabin_day",
         "characters": ["dad"] + PAX, "props": list(props), "narration_phrase": "", "story_beat": beat,
         "action": "idle", "emotion": "curious", "mouth_activity": "none", "blocking": blocking,
         "performance": perf + pax(), "speech": [], "camera": camera, "subtitle": "", "dressing": DRESS}
    shots.append(s)


# 1. tracking: he walks up the aisle towards us, glancing at the passengers
shot("d01_aisle", 120,
     {"size": "wide", "angle": "eye_level", "movement": "slow_push_in", "target": [0.0, 0.9, 0.95], "azimuth": 0,
      "fstop": 5.6},
     {"position": [0.0, 3.4], "facing": 0},
     [P("dad", 0, action="idle", expression="happy", look_at="camera", walk_to=[0.0, -0.9]),
      P("dad", 40, look_at="pax_b"), P("dad", 72, look_at="pax_d"), P("dad", 100, look_at="camera")],
     beat="Dad strolls up the aisle; passengers glance up.")
# 2. profile: he turns to the window, looks out, then notices something in the glass
shot("d02_window", 90,
     {"size": "medium", "angle": "eye_level", "movement": "slow_push_in", "subject": "dad", "facing": 90,
      "azimuth": -85, "fstop": 2.8},
     {"position": [0.0, -0.9], "facing": 0},
     [P("dad", 0, action="idle", expression="happy", look_at=[WALL, WY, 1.2], walk_to=STAND, facing=90),
      P("dad", 52, look_at=[WALL + 2, WY + 0.5, 1.0]),
      P("dad", 70, action="notice", expression="surprised", look_at=HOLE, accent=True)],
     beat="He turns to the window, enjoys the view, then spots the tiny hole.")
# 3. close on him from the aisle side: he peers at the hole, then snaps round to us, shocked (a take)
shot("d03_take", 54,
     {"size": "medium", "angle": "slightly_low", "movement": "slow_push_in", "subject": "dad", "facing": 90,
      "azimuth": -78, "lateral": -0.12, "fstop": 2.8},
     {"position": STAND, "facing": 90},
     [P("dad", 0, action="idle", expression="curious", look_at=HOLE),
      P("dad", 12, action="react_surprise", expression="shocked", look_at="camera", accent=True)],
     beat="He peers at the hole, then does a take to camera.")
# 4. over the shoulder: he reaches up and pulls the shade down, then gives us a relieved look
shot("d04_shade", 105,
     {"size": "medium", "angle": "slightly_low", "movement": "slow_push_in", "subject": "dad", "facing": 90,
      "azimuth": -140, "fstop": 2.8},
     {"position": STAND, "facing": 90},
     [P("dad", 0, action="idle", expression="worried", look_at="window_shade"),
      P("dad", 10, action="reach", point_at="window_shade", look_at="window_shade"),
      P("dad", 76, action="hands_on_hips", expression="happy", look_at="camera", accent=True)],
     props=[{"id": "window_shade", "position": SHADE, "slide": {"from": 28, "to": 60, "by": [0, 0, -0.30]}}],
     beat="He grabs the shade tab and pulls it down; problem solved.")

m = {"project": "demo_001", "format": "shorts", "width": 1080, "height": 1920, "fps": 30,
     "title": "Studio demo: the window", "audio": {}, "cast": {"dad": "dad", **{c: c for c in PAX}}, "shots": []}
f = 0
for s in shots:  # shots run back to back
    n = s["end_frame"]
    s["start_frame"], s["end_frame"] = f, f + n
    f += n
m["shots"] = shots
(HERE / "manifest.json").write_text(json.dumps(m, indent=1) + "\n")
print(len(shots), "shots", f, "frames")
