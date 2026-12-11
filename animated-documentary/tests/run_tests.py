"""Self-tests for the engine and tools. Plain Python (no pytest needed):  python tests/run_tests.py

Uses the Victor Lustig worked example as the fixture (its words.json, characters, locations and voice).
"""
import json, shutil, subprocess, sys, tempfile, time
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
EX = ROOT / "examples" / "victor-lustig"
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tools"))
PY = sys.executable
results = []


def test(fn):
    t = time.time()
    try:
        fn(); results.append((fn.__name__, "ok", time.time() - t))
    except Exception as e:  # report every failure, keep going
        results.append((fn.__name__, f"FAIL: {type(e).__name__}: {e}", time.time() - t))
    return fn


@test
def motion_selftest():
    subprocess.run([PY, "-m", "docu.motion"], cwd=ROOT, check=True, capture_output=True)


@test
def character_lock_detects_tampering():
    from docu.character import load_character
    with tempfile.TemporaryDirectory() as d:
        for f in ("lustig.json", "lustig.lock"):
            shutil.copy(EX / "characters" / f, d)
        c = load_character(Path(d) / "lustig.json")
        assert c.hash == json.loads((Path(d) / "lustig.lock").read_text())["hash"]
        spec = json.loads((Path(d) / "lustig.json").read_text(encoding="utf-8"))
        spec["eyes"]["size"] = 1.3
        (Path(d) / "lustig.json").write_text(json.dumps(spec), encoding="utf-8")
        try:
            load_character(Path(d) / "lustig.json"); raise AssertionError("tampered spec loaded")
        except RuntimeError:
            pass


@test
def location_lock_detects_tampering():
    from docu.env import load_locations
    with tempfile.TemporaryDirectory() as d:
        shutil.copy(EX / "locations.json", d); shutil.copy(EX / "locations.lock", d)
        load_locations(Path(d) / "locations.json")
        L = json.loads((Path(d) / "locations.json").read_text(encoding="utf-8"))
        L["rue"]["seed"] = 12
        (Path(d) / "locations.json").write_text(json.dumps(L), encoding="utf-8")
        try:
            load_locations(Path(d) / "locations.json"); raise AssertionError("tampered location loaded")
        except RuntimeError:
            pass


@test
def storyboard_anchors_and_captions():
    from docu.storyboard import Storyboard
    sb = Storyboard(EX / "storyboard.json")
    starts = [s["_t0"] for s in sb.scenes]
    assert starts == sorted(starts) and starts[0] == 0
    s3 = sb.scenes[2]
    assert abs(s3["_t0"] - (sb.words[14]["start"] - 0.12)) < 1e-6, "scene start = word start - lead"
    assert abs(sb.rel("p0.5", s3) - s3["_len"] / 2) < 1e-9
    assert all(g["end"] > g["start"] for g in sb.caption_groups)
    assert all(len(g["text"].split()) <= 7 for g in sb.caption_groups)
    assert " ".join(g["text"] for g in sb.caption_groups).split() == [w["w"] for w in sb.words]


@test
def render_is_deterministic_and_nonblank():
    from docu.frame import Renderer
    a, b = Renderer(EX / "storyboard.json", 0.25), Renderer(EX / "storyboard.json", 0.25)
    for f in (90, 700, 1900):
        x, y = a.render(f), b.render(f)
        assert x.shape == (270, 480, 4)
        assert np.array_equal(x, y), f"frame {f} not deterministic"
        assert x[..., :3].std() > 10, f"frame {f} looks blank"
    assert not np.array_equal(a.render(700), a.render(701)), "consecutive frames identical (frozen)"


@test
def every_scene_renders_with_motion():
    from docu.frame import Renderer
    R = Renderer(EX / "storyboard.json", 0.25)
    for i in range(len(R.sb.scenes)):
        f0, f1 = R.sb.scene_frames(i)
        m = (f0 + f1) // 2
        d = np.abs(R.render(m).astype(int) - R.render(m + 3).astype(int)).mean()
        assert d > 0.05, f"scene {R.sb.scenes[i]['id']} static over 3 frames"


@test
def flicker_rule():
    import qa  # noqa: F401  (import check)
    def detect(frames):
        d = [99] + [np.abs(frames[i] - frames[i - 1]).mean() for i in range(1, len(frames))]
        d2 = [99, 99] + [np.abs(frames[i] - frames[i - 2]).mean() for i in range(2, len(frames))]
        return [i for i in range(1, len(frames) - 1) if d[i] > 6 and d[i + 1] > 6 and d2[i + 1] < 0.35 * min(d[i], d[i + 1])]
    x = np.linspace(0, 40, 320); base = (np.sin(x)[None, :] * 100 + 120).repeat(180, 0)
    assert detect([np.roll(base, 8 * k, axis=1) for k in range(20)]) == []
    fl = [base.copy() for _ in range(10)]; fl[5] = fl[5] + 60
    assert detect(fl) == [5]


@test
def mix_level_lock():
    import soundfile as sf
    sr = 48000
    with tempfile.TemporaryDirectory() as d:
        t = np.arange(sr * 6) / sr
        voice = (np.sin(2 * np.pi * 180 * t) * (np.sin(2 * np.pi * 0.7 * t) > 0) * 0.3).astype(np.float32)
        music = (np.sin(2 * np.pi * 220 * t) * 0.5).astype(np.float32)
        sf.write(f"{d}/v.wav", voice, sr); sf.write(f"{d}/m.wav", music, sr)
        subprocess.run([PY, str(ROOT / "tools/mix.py"), f"{d}/v.wav", "--music", f"{d}/m.wav", "--music-db", "-20",
                        "--out", f"{d}/mix.wav", "--report", f"{d}/r.json"], check=True, capture_output=True)
        r = json.load(open(f"{d}/r.json"))
        assert abs(r["music_vs_voice_db"] + 20) < 0.25 and r["voice_gain_db"] == 0 and r["sfx"] is None
        y, _ = sf.read(f"{d}/mix.wav")
        assert np.allclose(y[:, 0] - y[:, 1], 0, atol=1e-6)  # voice passes through unchanged in both channels


@test
def timing_fallback_is_monotonic():
    with tempfile.TemporaryDirectory() as d:
        subprocess.run([PY, str(ROOT / "tools/timing.py"), str(EX / "work/voice.wav"), str(EX / "script.txt"), "--out", d, "--no-asr"],
                       check=True, capture_output=True)
        w = json.load(open(f"{d}/words.json"))["words"]
        asr = json.load(open(EX / "work/words.json"))["words"]
        assert all(w[i]["start"] >= w[i - 1]["start"] for i in range(1, len(w)))
        err = np.mean([abs(a["start"] - b["start"]) for a, b in zip(w, asr)])
        assert err < 0.6, f"fallback drifts {err:.2f}s from ASR timing"


@test
def qa_static_passes_on_example():
    subprocess.run([PY, str(ROOT / "tools/qa.py"), "none.mp4", "--storyboard", str(EX / "storyboard.json"), "--static-only"],
                   check=True, capture_output=True)


@test
def qa_static_catches_bad_storyboard():
    with tempfile.TemporaryDirectory() as d:
        for f in ("locations.json", "locations.lock"):
            shutil.copy(EX / f, d)
        shutil.copytree(EX / "characters", Path(d) / "characters"); shutil.copytree(EX / "work", Path(d) / "work", ignore=shutil.ignore_patterns("*.wav", "qa_fix_test"))
        sb = json.loads((EX / "storyboard.json").read_text(encoding="utf-8"))
        sb["scenes"][3]["props"] = [{"prop": "unicorn", "x": 1, "y": 1}]
        (Path(d) / "storyboard.json").write_text(json.dumps(sb), encoding="utf-8")
        r = subprocess.run([PY, str(ROOT / "tools/qa.py"), "none.mp4", "--storyboard", f"{d}/storyboard.json", "--static-only"], capture_output=True, text=True)
        assert r.returncode == 1 and "unknown prop unicorn" in r.stdout
        sb["scenes"][3]["actors"][0]["char"] = "nobody"
        (Path(d) / "storyboard.json").write_text(json.dumps(sb), encoding="utf-8")
        r = subprocess.run([PY, str(ROOT / "tools/qa.py"), "none.mp4", "--storyboard", f"{d}/storyboard.json", "--static-only"], capture_output=True, text=True)
        assert r.returncode == 1 and "nobody" in r.stdout


@test
def sheets_render():
    with tempfile.TemporaryDirectory() as d:
        shutil.copy(EX / "characters" / "newsboy.json", d)
        subprocess.run([PY, str(ROOT / "tools/sheets.py"), "characters", f"{d}/newsboy.json"], check=True, capture_output=True)
        assert (Path(d) / "newsboy_sheet.png").stat().st_size > 100_000 and (Path(d) / "newsboy.lock").exists()


if __name__ == "__main__":
    w = max(len(n) for n, _, _ in results)
    for n, r, dt in results:
        print(f"{n:<{w}}  {r}  ({dt:.1f}s)")
    bad = [n for n, r, _ in results if r != "ok"]
    print(f"\n{len(results) - len(bad)}/{len(results)} passed")
    sys.exit(1 if bad else 0)
