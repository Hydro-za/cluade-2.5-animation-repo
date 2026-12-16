"""window_hole_001: 'The tiny hole in airplane windows' (39.76 s VO, sped 1.3x).
Shot boundaries come from the corrected word timing (timing.json); characters only move their
mouths on their own quoted lines."""
import json
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE / "manifest.json"
T = json.loads((HERE / "timing.json").read_text())
FPS = 30
END = round(T["duration_s"] * FPS)


def fr(t):
    return round(t * FPS)


cast = {"maya": "maya", "dad": "dad", "attendant": "attendant", "pax_a": "pax_a", "pax_b": "pax_b",
        "pax_c": "pax_c", "pax_d": "pax_d", "pax_e": "pax_e", "pax_f": "pax_f"}
P_ = 0.84
SEATS = {"maya": [1.38, -0.07], "dad": [0.9, 0.0], "pax_a": [0.42, P_], "pax_b": [1.38, P_],
         "pax_c": [0.9, 2 * P_], "pax_d": [-0.42, P_], "pax_e": [-0.9, 2 * P_], "pax_f": [0.42, 3 * P_]}
PAX = ["pax_a", "pax_b", "pax_c", "pax_d", "pax_e", "pax_f"]
HOLE = [1.73, -0.14, 0.95]           # the breather hole in the story window (cabin marks['hole'])
INNER = [1.69, -0.14, 1.05]          # the scratch pane, where a fingertip lands
KNEEL = [0.12, -0.42]                # attendant kneeling in the aisle beside the row
C, D, X = "airliner_cabin", "window_layers", "sky_exterior"
CL, GL = "cabin_day", "golden_hour_exterior"
LAYER = {"inner": [0, 0.0, 1.3], "middle": [0, 0.5, 1.3], "outer": [0, 1.0, 1.3], "hole": [0, 0.5, 0.81]}
shots = []


def P(c, f=None, **k):
    return {"character": c, **({"frame": f} if f is not None else {}), **k}


def seated(chars, **over):
    b = {c: {"position": SEATS[c], "facing": 0, "seat": 0.45} for c in chars if c in SEATS}
    for c, v in over.items():
        b[c] = {**b.get(c, {}), **v}
    return b


def pax_life(skip=()):
    """Background passengers: idle, glancing around; they give the cabin its crowd."""
    looks = {"pax_a": "maya", "pax_b": "camera", "pax_c": [0.0, -2.0, 1.2], "pax_d": [-0.9, 1.68, 1.15],
             "pax_e": [-0.42, 0.84, 1.15], "pax_f": [1.7, 2.4, 1.0]}
    ex = {"pax_a": "curious", "pax_b": "happy", "pax_c": "neutral", "pax_d": "happy", "pax_e": "happy",
          "pax_f": "neutral"}
    return [P(c, 0, action="idle", expression=ex[c], look_at=looks[c]) for c in PAX if c not in skip]


def shot(id, a, b, loc, light, chars, phrase, beat, camera, blocking=None, perf=(), speech=(), dressing=None,
         transition=None, emotion="neutral"):
    s = {"id": id, "start_frame": fr(a) if isinstance(a, float) else a, "end_frame": fr(b) if isinstance(b, float) else b,
         "location": loc, "lighting": light, "characters": chars, "props": [], "narration_phrase": phrase,
         "story_beat": beat, "action": "idle", "emotion": emotion, "mouth_activity": "speech" if speech else "none",
         "blocking": blocking or {}, "performance": list(perf), "speech": list(speech), "camera": camera,
         "subtitle": phrase}
    if dressing:
        s["dressing"] = dressing
    if transition:
        s["transition_in"] = transition
    shots.append(s)


ALL = ["maya", "dad"] + PAX
cuts = [0.0, 2.62, 4.25, 5.38, 6.70, 8.98, 10.62, 12.82, 14.40, 16.60, 18.32, 19.50, 22.60, 25.55, 28.55, 32.05,
        33.62, 37.15]
B = [fr(t) for t in cuts] + [END]

shot("s01_firstflight", B[0], B[1], C, CL, ALL, "On her first flight, seven-year-old Maya saw it.",
     "Hook: Maya and her dad at the window; her eyes lock on something in the glass.",
     {"size": "medium_wide", "angle": "eye_level", "movement": "slow_push_in", "subject": "maya",
      "azimuth": -48, "lateral": -0.25, "fstop": 2.8},
     blocking=seated(ALL, dad={"facing": 10}),
     perf=[P("maya", 0, action="idle", expression="happy", look_at="camera"),
           P("maya", word="saw", action="notice", expression="surprised", look_at=HOLE, accent=True),
           P("dad", 0, action="idle", expression="happy", look_at="camera"),
           P("dad", word="Maya", look_at="maya")] + pax_life())
shot("s02_hole", B[1], B[2], C, CL, ["maya"], "A hole. In the window.",
     "Close on the window: a tiny hole in the middle pane.",
     {"size": "close_up", "angle": "eye_level", "movement": "push_in_fast", "target": HOLE, "facing": -90,
      "azimuth": 30, "fstop": 2.8},
     blocking=seated(["maya"]),
     perf=[P("maya", 0, action="idle", expression="surprised", look_at=HOLE)])
shot("s03_grab", B[2], B[3], C, CL, ["maya", "dad", "pax_a", "pax_d"], "She grabbed her dad.",
     "Maya grabs her dad's arm without taking her eyes off the hole.",
     {"size": "medium", "angle": "eye_level", "movement": "push_in", "subject": "maya", "azimuth": -38,
      "lateral": -0.2, "fstop": 3.5},
     blocking=seated(["maya", "dad", "pax_a", "pax_d"], dad={"facing": 10}),
     perf=[P("maya", 0, action="reach", expression="worried", look_at=HOLE, point_at=[1.08, -0.02, 0.8]),
           P("dad", 0, action="idle", expression="happy", look_at=[0.5, -1.5, 1.2]),
           P("dad", 12, action="react_surprise", expression="surprised", look_at="maya", accent=True)]
          + pax_life(skip=("pax_b", "pax_c", "pax_e", "pax_f")))
shot("s04_broken", B[3], B[4], C, CL, ["maya", "dad"], "\"The plane is broken!\"",
     "Close-up: Maya, wide-eyed, tells her dad the plane is broken.",
     {"size": "medium_close", "angle": "eye_level", "movement": "locked", "subject": "maya", "azimuth": -55,
      "punch_in": 6, "fstop": 2.8},
     blocking=seated(["maya", "dad"], dad={"facing": 10}),
     perf=[P("maya", 0, action="react_surprise", expression="shocked", look_at="dad", accent=True),
           P("maya", 24, action="point", point_at=HOLE, look_at="dad"),
           P("dad", 0, action="idle", expression="surprised", look_at="maya")],
     speech=[{"character": "maya", "start": 2, "end": 37}], emotion="shocked")
shot("s05_attendant", B[4], B[5], C, CL, ALL + ["attendant"], "A flight attendant knelt beside her and smiled.",
     "The flight attendant comes down the aisle towards them, smiling.",
     {"size": "medium_wide", "angle": "slightly_high", "movement": "follow", "subject": "attendant", "azimuth": 0,
      "fstop": 5.6},
     blocking={**seated(ALL, dad={"facing": 10}), "attendant": {"position": [0.0, 2.15], "facing": 0}},
     perf=[P("attendant", 0, action="idle", expression="happy", look_at="maya", walk_to=[KNEEL[0], KNEEL[1] + 0.5],
             speed=1.15),
           P("attendant", word="smiled.", action="wave", expression="happy", look_at="maya", accent=True),
           P("maya", 0, action="idle", expression="worried", look_at="attendant"),
           P("dad", 0, action="idle", expression="happy", look_at="attendant")] + pax_life(skip=("pax_a",))
     + [P("pax_a", 0, action="idle", expression="happy", look_at="attendant")], transition="dissolve")
shot("s06_safe", B[5], B[6], C, CL, ["attendant", "maya", "dad"], "\"That hole keeps us safe.\"",
     "Down on one knee, the attendant points to the hole and reassures Maya.",
     {"size": "medium_wide", "angle": "eye_level", "movement": "slow_push_in", "subject": "attendant", "azimuth": -75,
      "lateral": 0.45, "fstop": 4.0},
     blocking={**seated(["maya", "dad"], dad={"facing": 10}),
               "attendant": {"position": KNEEL, "facing": 75, "kneel": True}},
     perf=[P("attendant", 0, action="idle", expression="happy", look_at="maya"),
           P("attendant", 16, action="point", point_at=HOLE, look_at="maya"),
           P("attendant", word="safe.", expression="happy", accent=True),
           P("maya", 0, action="idle", expression="worried", look_at="attendant"),
           P("maya", word="safe.", expression="curious"),
           P("dad", 0, action="idle", expression="happy", look_at="attendant")],
     speech=[{"character": "attendant", "start": 2, "end": 48}], emotion="happy")
shot("s07_three", B[6], B[7], D, GL, [], "Every airliner window is three windows.",
     "The window comes apart in the sky: three panes, one behind the other.",
     {"size": "wide", "angle": "eye_level", "movement": "arc_left", "target": LAYER["middle"], "azimuth": 45,
      "fstop": 11}, transition="dissolve")
shot("s08_inner", B[7], B[8], D, GL, [], "The inside one is just a shield,",
     "The inner pane lights up.",
     {"size": "medium_wide", "angle": "slightly_low", "movement": "push_in", "target": LAYER["inner"],
      "azimuth": 28, "fstop": 11}, dressing={"highlight": "inner"})
shot("s08b_scratch", B[8], B[9], C, CL, ["maya", "dad", "pax_a"],
     "so passengers can't scratch the important ones.",
     "Maya taps the inner pane with a fingertip; it's the one passengers can touch.",
     {"size": "medium_close", "angle": "eye_level", "movement": "slow_push_in", "subject": "maya",
      "azimuth": 4, "lateral": 0.22, "fstop": 2.8},
     blocking=seated(["maya", "dad", "pax_a"], dad={"facing": 10}),
     perf=[P("maya", 0, action="idle", expression="curious", look_at=INNER),
           P("maya", 8, action="reach", point_at=INNER, look_at=INNER),
           P("maya", word="scratch", expression="happy", look_at="camera", accent=True),
           P("dad", 0, action="idle", expression="happy", look_at="maya"),
           P("pax_a", 0, action="idle", expression="curious", look_at="maya")], transition="whip")
shot("s09_outer", B[9], B[10], D, GL, [], "The outer pane does the real work.",
     "The outer pane glows: the one that really holds.",
     {"size": "medium_wide", "angle": "slightly_low", "movement": "slow_push_in", "target": LAYER["outer"],
      "azimuth": -35, "fstop": 11}, dressing={"highlight": "outer"}, transition="whip")
shot("s10_up", B[10], B[11], X, GL, [], "Up here,",
     "Outside: the airliner cruising high above a sunset cloud sea.",
     {"size": "establishing", "frame_h": 7.0, "angle": "slightly_low", "movement": "truck_left",
      "target": [-0.6, 0.0, 1.0], "azimuth": -50, "fstop": 16}, transition="dissolve")
half = fr(next(w["s"] for w in T["words"] if w["w"].startswith("half"))) - B[11]
shot("s10b_force", B[11], B[12], D, GL, [], "the cabin air pushes out on every window with about half a tonne of force.",
     "Arrows of cabin air shove at the panes; a punch-in on 'half a tonne'.",
     {"size": "wide", "angle": "eye_level", "movement": "orbit_right", "target": LAYER["middle"], "azimuth": 55,
      "punch_in": half, "fstop": 11},
     dressing={"highlight": "outer", "push": True}, transition="dissolve")
shot("s11_backup", B[12], B[13], D, GL, [], "The middle pane is the backup, and it has the hole.",
     "Push in on the middle pane until the little hole fills the frame.",
     {"size": "medium", "angle": "eye_level", "movement": "push_in", "target": LAYER["hole"], "azimuth": 25,
      "fstop": 11}, dressing={"highlight": "middle"})
shot("s12_through", B[13], B[14], D, GL, [], "Air slips through, so the outer pane carries all that pressure,",
     "Air slips through the hole: the outer pane takes the whole push.",
     {"size": "medium_wide", "angle": "slightly_high", "movement": "arc_right", "target": [0, 0.5, 1.0],
      "azimuth": -40, "fstop": 11}, dressing={"highlight": "outer", "push": True, "leak": True})
shot("s13_spare", B[14], B[15], C, CL, ["attendant", "maya", "dad", "pax_a", "pax_d"],
     "while the spare waits, untouched, in case the outer one ever cracks.",
     "The attendant explains; Maya listens, then nods, reassured. Dad smiles.",
     {"size": "medium_wide", "angle": "eye_level", "movement": "slow_push_in", "subject": "maya", "azimuth": -55,
      "lateral": -0.35, "fstop": 4.0},
     blocking={**seated(["maya", "dad", "pax_a", "pax_d"], dad={"facing": 10}),
               "attendant": {"position": KNEEL, "facing": 75, "kneel": True}},
     perf=[P("attendant", 0, action="idle", expression="happy", look_at="maya"),
           P("attendant", 20, action="shrug", look_at="maya"),
           P("attendant", word="cracks.", action="point", point_at=HOLE, look_at="maya", accent=True),
           P("maya", 0, action="idle", expression="curious", look_at="attendant"),
           P("maya", word="untouched,", action="think", expression="curious"),
           P("maya", word="cracks.", action="idle", expression="happy", accent=True),
           P("dad", 0, action="idle", expression="happy", look_at="attendant"),
           P("pax_a", 0, action="idle", expression="curious", look_at="attendant"),
           P("pax_d", 0, action="idle", expression="happy", look_at="attendant")],
     speech=[{"character": "attendant", "start": 4, "end": 100}], transition="dissolve", emotion="happy")
shot("s14_onemore", B[15], B[16], C, CL, ["attendant", "maya"], "The hole has one more job.",
     "Close on the attendant, one finger up: there's more.",
     {"size": "medium_close", "angle": "slightly_low", "movement": "push_in_fast", "subject": "attendant",
      "azimuth": -30, "fstop": 2.8},
     blocking={**seated(["maya"]), "attendant": {"position": KNEEL, "facing": 75, "kneel": True}},
     perf=[P("attendant", 0, action="point", point_at=[0.4, -0.55, 1.45], expression="happy", look_at="maya",
             accent=True),
           P("maya", 0, action="idle", expression="curious", look_at="attendant")],
     speech=[{"character": "attendant", "start": 2, "end": 40}], emotion="happy")
shot("s15_fog", B[16], B[17], C, CL, ["maya"], "It lets moisture escape, so your window doesn't fog up or frost over.",
     "The window again, crystal clear: sunset clouds sliding by outside.",
     {"size": "close_up", "angle": "slightly_high", "movement": "slow_push_in", "target": [1.73, -0.14, 1.05],
      "facing": -90, "azimuth": 50, "fstop": 2.8},
     blocking=seated(["maya"]),
     perf=[P("maya", 0, action="idle", expression="happy", look_at=[3.0, -0.6, 0.9])], transition="dissolve")
shot("s16_wave", B[17], B[18], C, CL, ["maya", "dad", "pax_a", "pax_b"],
     "Maya pressed her nose to the glass, and waved at the clouds.",
     "Maya turns to the window, nose to the glass, and waves at the clouds. Dad smiles.",
     {"size": "medium", "angle": "eye_level", "movement": "pull_out", "subject": "maya", "azimuth": 4,
      "lateral": 0.18, "facing": 0, "fstop": 3.5},
     blocking=seated(["maya", "dad", "pax_a", "pax_b"], maya={"facing": 30}, dad={"facing": 25}),
     perf=[P("maya", 0, action="idle", expression="happy", look_at=[3.0, -0.3, 1.0]),
           P("maya", word="waved", action="wave", expression="happy", look_at=[3.0, -0.3, 1.0], accent=True),
           P("dad", 0, action="idle", expression="happy", look_at="maya"),
           P("pax_a", 0, action="idle", expression="happy", look_at="maya"),
           P("pax_b", 0, action="idle", expression="happy", look_at=[3.0, 0.6, 1.0])])

m = {"project": "window_hole_001", "format": "shorts", "width": 1080, "height": 1920, "fps": FPS,
     "title": "The tiny hole in airplane windows",
     "audio": {"source": "audio/narration.wav", "timing_source": "timing.json"},
     "caption_keywords": ["hole", "hole.", "three", "shield", "outer", "backup", "middle", "half", "tonne", "ton",
                          "safe", "moisture", "fog"],
     "cast": cast, "shots": shots}
OUT.write_text(json.dumps(m, indent=1) + "\n")
print(len(shots), "shots", shots[-1]["end_frame"], "frames")
