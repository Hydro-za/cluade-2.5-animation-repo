"""Asset registry: the ids a shot manifest may reference.

Data-only (no bpy), so manifests validate outside Blender. Blender-side builders
look their ids up here too, so the two can never drift apart.
"""
import json

from ..config import ASSETS

# Built by cartoon_studio/environments/locations.py
LOCATIONS = ("street_corner", "ponzi_office", "newsroom", "airliner_cabin", "sky_exterior", "window_layers")
# Built by cartoon_studio/environments/lighting.py
LIGHTING = ("golden_hour_exterior", "overcast_day_exterior", "night_street", "interior_warm", "cabin_day")
# Built by cartoon_studio/environments/set_dressing.py (story props a shot can place)
PROPS = ("mystery_box", "smartphone", "coffee_cup", "envelope", "coupon", "stamp", "cash_stack", "coins",
         "newspaper", "notebook", "window_shade")
# cartoon_studio/camera/vertical.py
SHOT_SIZES = {  # name -> (default lens mm, vertical frame height in metres around the subject)
    "establishing": (18, 9.0), "wide": (24, 4.2), "medium_wide": (32, 2.4),
    "medium": (40, 1.35), "medium_close": (50, 0.85), "close_up": (65, 0.5),
    "extreme_close_up": (85, 0.28), "insert": (70, 1.0),
}
ANGLES = {"eye_level": 0.0, "slightly_low": -8.0, "low": -18.0, "slightly_high": 8.0, "high": 20.0, "top_down": 60.0}
MOVEMENTS = ("locked", "slow_push_in", "push_in", "pull_out", "pan_left", "pan_right",
             "truck_left", "truck_right", "follow", "reveal_up", "orbit_left", "orbit_right",
             "push_in_fast", "arc_left", "arc_right", "crane_up", "crane_down", "dolly_zoom")
# cartoon_studio/characters/expressions.py
EXPRESSIONS = ("neutral", "happy", "curious", "surprised", "worried", "angry", "sad",
               "determined", "skeptical", "shocked")
# cartoon_studio/animation/performance.py
ACTIONS = ("idle", "notice", "react_surprise", "point", "shrug", "wave", "think", "hands_on_hips", "reach")


def characters():
    """Character variant id -> data, from assets/characters/*.json."""
    return {p.stem: json.loads(p.read_text()) for p in sorted((ASSETS / "characters").glob("*.json"))}
