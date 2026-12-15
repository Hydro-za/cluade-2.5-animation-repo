"""Manifest validation tests (pure Python): python3 -m unittest discover -s tests"""
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cartoon_studio import manifests  # noqa: E402

GOOD = json.loads((ROOT / "productions" / "prototype_001" / "manifest.json").read_text())


def errs(mut):
    m = copy.deepcopy(GOOD)
    mut(m)
    return manifests.validate(m)


class TestManifest(unittest.TestCase):
    def test_prototype_is_valid(self):
        self.assertEqual(manifests.validate(GOOD), [])

    def test_gap_and_overlap(self):
        e = errs(lambda m: m["shots"][1].update(start_frame=125))
        self.assertTrue(any("gap or overlap" in x for x in e), e)

    def test_locked_format(self):
        self.assertTrue(any("1080" in x for x in errs(lambda m: m.update(width=1920))))

    def test_unknown_references_fail_clearly(self):
        e = errs(lambda m: m["shots"][0].update(location="moon_base", lighting="disco"))
        self.assertTrue(any("unknown location 'moon_base'" in x for x in e), e)
        self.assertTrue(any("unknown lighting 'disco'" in x for x in e), e)
        e = errs(lambda m: m["cast"].update(hero="nobody"))
        self.assertTrue(any("unknown character variant 'nobody'" in x for x in e), e)
        e = errs(lambda m: m["shots"][0]["performance"].append({"character": "hero", "frame": 5, "action": "moonwalk"}))
        self.assertTrue(any("unknown action 'moonwalk'" in x for x in e), e)

    def test_camera_and_beats(self):
        e = errs(lambda m: m["shots"][0]["camera"].update(size="ultra_wide"))
        self.assertTrue(any("camera.size" in x for x in e), e)
        e = errs(lambda m: m["shots"][0]["performance"].append({"character": "hero", "frame": 500}))
        self.assertTrue(any("shot-relative" in x for x in e), e)
        e = errs(lambda m: m["shots"][0]["speech"].append({"character": "friend", "start": 0, "end": 10}))
        self.assertTrue(any("not in shot" in x for x in e), e)


if __name__ == "__main__":
    unittest.main()


class TestDirection(unittest.TestCase):
    def test_word_cue_lands_on_spoken_word(self):
        m = json.loads((ROOT / "productions" / "ponzi_001" / "manifest.json").read_text())
        s = m["shots"][8]  # s09_millions: "about fifteen million dollars..."
        s["performance"].append({"character": "ponzi", "word": "million", "accent": True})
        self.assertEqual(manifests.resolve_word_cues(m, ROOT / "productions" / "ponzi_001"), [])
        self.assertTrue(0 < s["performance"][-1]["frame"] < s["end_frame"] - s["start_frame"])
        s["performance"].append({"character": "ponzi", "word": "banana"})
        e = manifests.resolve_word_cues(m, ROOT / "productions" / "ponzi_001")
        self.assertTrue(any("banana" in x for x in e), e)

    def test_bad_transition_and_repeat_warning(self):
        e = errs(lambda m: m["shots"][1].update(transition_in="star_wipe"))
        self.assertTrue(any("transition_in" in x for x in e), e)
        m = copy.deepcopy(GOOD)
        m["shots"][1].update(location=m["shots"][0]["location"], camera=dict(m["shots"][0]["camera"]))
        self.assertTrue(any("vary the setup" in x for x in manifests.warnings(m)))

    def test_transitions_keep_length(self):
        from cartoon_studio.editing import ffmpeg as F
        g = F.transition_graph(["a", "b", "c"], [30, 30, 30], ["cut", "dissolve", "fade_black"])
        self.assertIn("tpad=stop=8", g)
        self.assertIn("offset=1.0000", g)  # incoming shot starts exactly on its own frame (30)
        self.assertIn("color=black", g)
