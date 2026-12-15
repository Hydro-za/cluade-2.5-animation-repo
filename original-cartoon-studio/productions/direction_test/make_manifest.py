"""Exercise every direction feature in three short shots: reach + pick-up, talking gestures, accents
on narration words, foreground layer, dust and haze, background extras, crane / arc / dolly zoom /
punch-in, and whip / dissolve transitions. Uses the ponzi_001 narration timing for word cues."""
import json
from pathlib import Path

OUT = Path(__file__).with_name("manifest.json")


def P(c, f=None, **k):
    return {"character": c, **({"frame": f} if f is not None else {}), **k}


shots = [
    {"id": "t1_pickup", "start_frame": 0, "end_frame": 90, "location": "ponzi_office", "lighting": "interior_warm",
     "characters": ["ponzi"], "props": [{"id": "coupon", "position": [1.25, 3.15, 0.786]}],
     "action": "idle", "emotion": "happy",
     "camera": {"size": "medium", "angle": "slightly_low", "movement": "arc_left", "subject": "ponzi",
                "azimuth": 20, "foreground": "auto"},
     "blocking": {"ponzi": {"position": [1.3, 3.62], "facing": 0}},
     "holds": [{"character": "ponzi", "prop": "coupon", "hand": "R", "from": 30, "to": 90}],
     "performance": [P("ponzi", 0, action="idle", expression="happy", look_at="coupon"),
                     P("ponzi", 12, action="reach", look_at="coupon"),
                     P("ponzi", 31, action="point", point_at="camera", look_at="camera"),
                     P("ponzi", word="promised", accent=True, expression="happy"),
                     P("ponzi", word="profit", accent=True)],
     "speech": [{"character": "ponzi", "start": 4, "end": 84}]},
    {"id": "t2_street", "start_frame": 90, "end_frame": 180, "location": "street_corner",
     "lighting": "golden_hour_exterior", "characters": ["reporter"], "action": "idle", "emotion": "curious",
     "transition_in": "whip",
     "camera": {"size": "medium_wide", "angle": "eye_level", "movement": "crane_up", "subject": "reporter",
                "azimuth": -25, "foreground": "auto", "foreground_side": -1},
     "blocking": {"reporter": {"position": [-8.0, 1.2], "facing": -20}},
     "extras": [{"variant": "inv_lady", "from": [-12.5, 2.6], "to": [-5.0, 2.6], "speed": 1.0},
                {"variant": "inv_worker", "from": [-4.5, 2.9], "to": [-12.0, 2.9], "frame": 10, "speed": 1.2}],
     "dressing": {"shop_sign": "SECURITIES EXCHANGE CO."},
     "performance": [P("reporter", 0, action="idle", expression="curious", look_at="extra0"),
                     P("reporter", 20, action="notice", look_at="camera"),
                     P("reporter", word="months,", accent=True, expression="skeptical"),
                     P("reporter", word="actually", action="shrug")],
     "speech": [{"character": "reporter", "start": 30, "end": 86}]},
    {"id": "t3_drama", "start_frame": 180, "end_frame": 250, "location": "ponzi_office",
     "lighting": "interior_warm", "characters": ["ponzi"], "action": "idle", "emotion": "neutral",
     "transition_in": "dissolve",
     "camera": {"size": "close_up", "angle": "eye_level", "movement": "dolly_zoom", "subject": "ponzi",
                "azimuth": 10, "punch_in": 40, "handheld": 0.4},
     "blocking": {"ponzi": {"position": [1.3, 3.62], "facing": 0}},
     "performance": [P("ponzi", 0, action="idle", expression="happy", look_at="camera"),
                     P("ponzi", 38, action="react_surprise", expression="shocked", accent=True)],
     "speech": []},
]
for s in shots:
    s.setdefault("narration_phrase", ""), s.setdefault("subtitle", "")
m = {"project": "direction_test", "format": "shorts", "width": 1080, "height": 1920, "fps": 30,
     "title": "Direction features test", "audio": {"timing_source": "../ponzi_001/timing.json"},
     "cast": {"ponzi": "ponzi", "reporter": "reporter"}, "shots": shots}
OUT.write_text(json.dumps(m, indent=1) + "\n")
print(len(shots), "shots")
