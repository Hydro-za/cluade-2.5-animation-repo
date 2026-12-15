import json
from pathlib import Path

OUT = Path(__file__).with_name("manifest.json")
DESK_BEHIND, COUNTER_BEHIND = [1.3, 3.62], [-0.85, 2.55]
STREET = {"shop_sign": "SECURITIES EXCHANGE CO.", "window_text": "50% IN 45 DAYS",
          "street_names": ["SCHOOL ST", "WASHINGTON ST"]}
cast = {"ponzi": "ponzi", "officer_a": "officer_a", "officer_b": "officer_b", "reporter": "reporter",
        "expert": "expert", "auditor": "auditor", "inv1": "inv_cloche", "inv2": "inv_flatcap",
        "inv3": "inv_fedora", "inv4": "inv_boater", "inv5": "inv_lady", "inv6": "inv_worker"}
shots = []


def shot(id, a, b, loc, light, chars, phrase, beat, action, emotion, camera, blocking=None, perf=(), speech=(),
         props=(), holds=(), dressing=None, mouth="speech"):
    s = {"id": id, "start_frame": a, "end_frame": b, "location": loc, "lighting": light, "characters": chars,
         "props": list(props), "narration_phrase": phrase, "story_beat": beat, "action": action, "emotion": emotion,
         "mouth_activity": mouth, "blocking": blocking or {}, "performance": list(perf), "speech": list(speech),
         "camera": camera, "subtitle": phrase}
    if holds:
        s["holds"] = list(holds)
    if dressing:
        s["dressing"] = dressing
    shots.append(s)


def P(c, f, **k):
    return {"character": c, "frame": f, **k}


O, W = "ponzi_office", "interior_warm"
shot("s01_promise", 0, 123, O, W, ["ponzi"], "In 1920, one man promised fifty percent profit in forty-five days.",
     "Hook: Ponzi beside his easel, selling the impossible promise.", "idle", "happy",
     {"size": "medium_wide", "angle": "slightly_low", "movement": "slow_push_in", "subject": "ponzi", "azimuth": 20,
      "lateral": 0.32},
     blocking={"ponzi": {"position": [2.0, 2.3], "facing": -10}}, dressing={"placard_at": [2.65, 2.4]},
     perf=[P("ponzi", 0, action="idle", expression="happy", look_at="camera"),
           P("ponzi", 45, action="point", point_at=[2.65, 2.35, 1.45], look_at="camera"),
           P("ponzi", 66, look_at="camera"),
           P("ponzi", 92, action="hands_on_hips", expression="happy", look_at="camera")],
     speech=[{"character": "ponzi", "start": 8, "end": 40}, {"character": "ponzi", "start": 60, "end": 105}])
shot("s02_paid", 123, 189, O, W, ["ponzi", "inv1"], "And for months, he actually paid it.",
     "Ponzi hands a stack of cash across the counter; the investor lights up.", "idle", "happy",
     {"size": "medium_wide", "angle": "eye_level", "movement": "slow_push_in", "subject": "ponzi", "azimuth": -40,
      "lateral": 0.36},
     blocking={"ponzi": {"position": COUNTER_BEHIND, "facing": 40}, "inv1": {"position": [-0.12, 2.1], "facing": -100}},
     props=[{"id": "cash_stack", "position": [-0.85, 2.0, 0.91]}],
     holds=[{"character": "ponzi", "prop": "cash_stack", "hand": "R", "from": 0, "to": 66}],
     perf=[P("ponzi", 0, action="point", expression="happy", look_at="inv1"),
           P("inv1", 0, action="idle", expression="curious", look_at="cash_stack"),
           P("inv1", 18, action="react_surprise", expression="happy", look_at="ponzi")],
     speech=[{"character": "ponzi", "start": 4, "end": 30}])
shot("s03_secret", 189, 291, O, W, ["ponzi"], "Charles Ponzi's secret, he said, was a postal reply coupon.",
     "Ponzi leans in and shows the coupon like a magic trick.", "idle", "happy",
     {"size": "medium_close", "angle": "eye_level", "movement": "slow_push_in", "subject": "ponzi", "azimuth": 15},
     blocking={"ponzi": {"position": DESK_BEHIND, "facing": 0}},
     props=["coupon"], holds=[{"character": "ponzi", "prop": "coupon", "hand": "R", "from": 0, "to": 102}],
     perf=[P("ponzi", 0, action="think", expression="skeptical", look_at="camera"),
           P("ponzi", 50, action="point", expression="happy", look_at="camera")],
     speech=[{"character": "ponzi", "start": 38, "end": 98}])
shot("s04_buy", 291, 360, O, W, [], "Buy one cheap in a country with a weak currency,",
     "Insert: the coupon and the stamp side by side on the blotter.", "idle", "neutral",
     {"size": "close_up", "angle": "top_down", "movement": "slow_push_in", "subject": "coupon", "azimuth": 0,
      "lateral": 0.05},
     props=["coupon", "stamp"], mouth="none")
shot("s05_swap", 360, 429, O, W, ["ponzi"], "swap it in America for a stamp worth more.",
     "Ponzi holds up the stamp, delighted with the arithmetic.", "idle", "happy",
     {"size": "medium", "angle": "eye_level", "movement": "locked", "subject": "ponzi", "azimuth": -20},
     blocking={"ponzi": {"position": DESK_BEHIND, "facing": 0}},
     props=["stamp"], holds=[{"character": "ponzi", "prop": "stamp", "hand": "R", "from": 0, "to": 69}],
     perf=[P("ponzi", 0, action="point", expression="happy", look_at="camera", point_at=[1.2, 2.3, 1.15]),
           P("ponzi", 40, action="shrug", expression="happy", look_at="camera")],
     speech=[{"character": "ponzi", "start": 2, "end": 48}])
shot("s06_barely", 429, 483, O, W, ["ponzi"], "But Ponzi barely bought any.",
     "High angle: the drawer is almost empty. Ponzi glances at it, then at us.", "idle", "worried",
     {"size": "medium_wide", "angle": "high", "movement": "push_in", "subject": "ponzi", "azimuth": 10},
     blocking={"ponzi": {"position": DESK_BEHIND, "facing": 0}}, dressing={"drawer_open": True, "drawer_coupons": 3},
     perf=[P("ponzi", 0, action="idle", expression="worried", look_at=[1.3, 2.4, 0.65]),
           P("ponzi", 28, action="shrug", expression="worried", look_at="camera")], mouth="none")
shot("s07_robbing", 483, 563, O, W, ["ponzi", "inv2", "inv1"],
     "He paid his early investors with money from the new ones.",
     "Ponzi takes cash from the new investor's side and passes it to the early one.", "idle", "happy",
     {"size": "wide", "angle": "slightly_high", "movement": "slow_push_in", "subject": "ponzi", "azimuth": 0},
     blocking={"ponzi": {"position": [0.3, 2.0], "facing": 0}, "inv2": {"position": [-0.55, 1.4], "facing": 60},
               "inv1": {"position": [1.2, 1.85], "facing": -75}},
     props=[{"id": "cash_stack", "position": [0.3, 1.8, 0.0]}],
     holds=[{"character": "ponzi", "prop": "cash_stack", "hand": "R", "from": 0, "to": 80}],
     perf=[P("ponzi", 0, action="idle", expression="happy", look_at="inv2"),
           P("ponzi", 30, action="point", expression="happy", look_at="inv1"),
           P("inv2", 0, action="idle", expression="happy", look_at="ponzi"),
           P("inv2", 34, action="idle", expression="curious", look_at="inv1"),
           P("inv1", 0, action="idle", expression="neutral", look_at="ponzi"),
           P("inv1", 36, action="react_surprise", expression="happy", look_at="ponzi")],
     speech=[{"character": "ponzi", "start": 4, "end": 26}])
queue = {"inv1": [-8.6, 1.9], "inv3": [-7.8, 1.85], "inv5": [-7.0, 1.8], "inv4": [-6.2, 1.8], "inv2": [-5.4, 1.75]}
shot("s08_crowds", 563, 703, "street_corner", "golden_hour_exterior", list(queue) + ["inv6"],
     "Word spread. By summer, crowds lined Boston's School Street to hand him their savings:",
     "A queue of hopefuls along School Street; one more hurries to join the end.", "idle", "happy",
     {"size": "wide", "angle": "eye_level", "movement": "truck_right", "subject": "inv5", "azimuth": 35},
     blocking={**{c: {"position": p, "facing": -80} for c, p in queue.items()},
               "inv6": {"position": [-2.2, 1.0], "facing": -80}},
     dressing=STREET,
     perf=[P("inv6", 0, action="idle", expression="happy", look_at="inv2", walk_to=[-4.6, 1.7], facing=-80),
           P("inv1", 0, action="idle", expression="happy", look_at=[-9.4, 3.4, 1.6]),
           P("inv3", 0, action="idle", expression="curious", look_at="inv1"),
           P("inv5", 0, action="idle", expression="happy", look_at="camera"),
           P("inv5", 60, action="wave", look_at="camera"),
           P("inv4", 0, action="think", expression="curious", look_at=[-9.4, 3.4, 1.6]),
           P("inv2", 0, action="idle", expression="happy", look_at="inv4")],
     speech=[{"character": "inv3", "start": 20, "end": 60}, {"character": "inv1", "start": 70, "end": 110},
             {"character": "inv5", "start": 10, "end": 40}])
shot("s09_millions", 703, 784, O, W, ["ponzi"], "about fifteen million dollars in eight months.",
     "Cash piles rise across Ponzi's desk; he can't stop grinning.", "idle", "happy",
     {"size": "medium_wide", "angle": "high", "movement": "slow_push_in", "subject": "ponzi", "azimuth": -15},
     blocking={"ponzi": {"position": DESK_BEHIND, "facing": 0}}, dressing={"cash": "grow"},
     perf=[P("ponzi", 0, action="idle", expression="surprised", look_at=[1.3, 3.0, 0.9]),
           P("ponzi", 16, look_at="camera"),
           P("ponzi", 40, action="hands_on_hips", expression="happy", look_at="camera")], mouth="none")
shot("s10_digging", 784, 850, "street_corner", "golden_hour_exterior", ["reporter"],
     "Then the Boston Post started digging.",
     "A reporter across from the Securities Exchange Co., notebook out, squinting.", "think", "skeptical",
     {"size": "medium_close", "angle": "eye_level", "movement": "slow_push_in", "subject": "reporter", "azimuth": 30},
     blocking={"reporter": {"position": [-5.0, 0.8], "facing": -114}}, dressing=STREET,
     props=[{"id": "notebook", "position": [-5.0, 1.0, 0.0]}],
     holds=[{"character": "reporter", "prop": "notebook", "hand": "L", "from": 0, "to": 66}],
     perf=[P("reporter", 0, action="idle", expression="skeptical", look_at=[-11.3, 3.4, 3.3]),
           P("reporter", 34, look_at="camera")], mouth="none")
shot("s11_experts", 850, 948, "newsroom", W, ["expert"],
     "Experts said not enough coupons existed to make his numbers work.",
     "At the chalkboard the expert points: coupons needed towers over coupons that exist.", "point", "determined",
     {"size": "wide", "angle": "eye_level", "movement": "slow_push_in", "subject": "expert", "azimuth": 15,
      "lateral": 0.75},
     blocking={"expert": {"position": [-0.1, 4.5], "facing": -15}},
     perf=[P("expert", 0, action="point", expression="determined", point_at=[0.5, 4.9, 1.7], look_at="camera"),
           P("expert", 20, look_at="camera"),
           P("expert", 48, action="point", expression="skeptical", point_at=[1.4, 4.9, 1.2], look_at="camera"),
           P("expert", 64, look_at="camera"),
           P("expert", 80, action="shrug", expression="skeptical", look_at="camera")],
     speech=[{"character": "expert", "start": 4, "end": 44}, {"character": "expert", "start": 54, "end": 92}])
shot("s12_past", 948, 1004, "newsroom", W, ["reporter"], "And the paper found his past:",
     "The reporter holds up the evening edition, stunned.", "idle", "shocked",
     {"size": "medium", "angle": "eye_level", "movement": "push_in", "subject": "reporter", "azimuth": 20},
     blocking={"reporter": {"position": [0.3, 3.0], "facing": 0}},
     props=[{"id": "newspaper", "position": [0.3, 2.8, 0.0]}],
     holds=[{"character": "reporter", "prop": "newspaper", "hand": "R", "from": 0, "to": 56}],
     perf=[P("reporter", 0, action="point", expression="surprised", point_at=[-1.2, 2.4, 1.3], look_at="camera")], mouth="none")
shot("s13_forgery", 1004, 1075, O, W, [], "prison in Canada, for forgery.",
     "Insert: the headline (dramatized) on Ponzi's own desk.", "idle", "neutral",
     {"size": "insert", "angle": "top_down", "movement": "slow_push_in", "subject": "newspaper", "azimuth": 0},
     props=["newspaper"], mouth="none")
esc = {"ponzi": [-9.4, 2.9], "officer_a": [-10.0, 2.75], "officer_b": [-8.8, 2.75]}
shot("s14_surrender", 1075, 1138, "street_corner", "overcast_day_exterior", list(esc),
     "On August twelfth, Ponzi surrendered.",
     "Ponzi strolls out between two officers, still waving like a celebrity.", "idle", "happy",
     {"size": "wide", "angle": "eye_level", "movement": "follow", "subject": "ponzi", "azimuth": 10},
     blocking={c: {"position": p, "facing": 0} for c, p in esc.items()}, dressing=STREET,
     perf=[P("ponzi", 0, action="idle", expression="happy", look_at="camera", walk_to=[-9.4, 0.9], speed=0.9),
           P("ponzi", 20, action="wave", look_at="camera"),
           P("officer_a", 0, action="idle", expression="determined", look_at="ponzi", walk_to=[-10.0, 0.75],
             speed=0.9),
           P("officer_b", 0, action="idle", expression="angry", look_at="ponzi", walk_to=[-8.8, 0.75], speed=0.9)],
     mouth="none")
shot("s15_auditors", 1138, 1225, O, W, ["auditor"], "Auditors found sixty-one dollars' worth of coupons.",
     "The auditor holds up the few coupons left in the drawer.", "idle", "skeptical",
     {"size": "medium_close", "angle": "eye_level", "movement": "slow_push_in", "subject": "auditor", "azimuth": 15},
     blocking={"auditor": {"position": DESK_BEHIND, "facing": 0}}, dressing={"drawer_open": True, "drawer_coupons": 2},
     props=["coupon"], holds=[{"character": "auditor", "prop": "coupon", "hand": "R", "from": 0, "to": 87}],
     perf=[P("auditor", 0, action="idle", expression="skeptical", look_at=[1.3, 2.4, 0.65]),
           P("auditor", 22, action="point", expression="skeptical", look_at="camera")],
     speech=[{"character": "auditor", "start": 40, "end": 80}])
shot("s16_cents", 1225, 1298, O, W, ["inv5", "auditor"], "Investors got back less than thirty cents on the dollar.",
     "An investor stares at the few coins in her palm.", "idle", "sad",
     {"size": "medium", "angle": "eye_level", "movement": "slow_push_in", "subject": "inv5", "azimuth": 20},
     blocking={"inv5": {"position": [-0.75, 1.25], "facing": 0}, "auditor": {"position": [-1.55, 2.55], "facing": 20}},
     props=[{"id": "coins", "position": [-0.85, 1.95, 0.91]}],
     holds=[{"character": "inv5", "prop": "coins", "hand": "R", "from": 0, "to": 73}],
     perf=[P("inv5", 0, action="shrug", expression="sad", look_at=[-0.85, 0.6, 1.3]),
           P("inv5", 44, action="idle", expression="sad", look_at="camera"),
           P("auditor", 0, action="idle", expression="worried", look_at="inv5")], mouth="none")
shot("s17_name", 1298, 1383, O, W, ["ponzi"], "His trick still carries his name. The Ponzi scheme.",
     "Back at the easel, Ponzi tips his hat to us as we pull away.", "idle", "happy",
     {"size": "medium_wide", "angle": "eye_level", "movement": "pull_out", "subject": "ponzi", "azimuth": 20,
      "lateral": 0.32},
     blocking={"ponzi": {"position": [2.0, 2.3], "facing": -10}}, dressing={"placard_at": [2.65, 2.4]},
     perf=[P("ponzi", 0, action="hands_on_hips", expression="happy", look_at="camera"),
           P("ponzi", 50, action="wave", expression="happy", look_at="camera")],
     speech=[{"character": "ponzi", "start": 52, "end": 80}])

m = {"project": "ponzi_001", "format": "shorts", "width": 1080, "height": 1920, "fps": 30,
     "title": "The Ponzi scheme, explained",
     "audio": {"source": "audio/narration.wav", "timing_source": "timing.json"}, "cast": cast, "shots": shots}
OUT.write_text(json.dumps(m, indent=1) + "\n")
print(len(shots), "shots", shots[-1]["end_frame"], "frames")
