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
