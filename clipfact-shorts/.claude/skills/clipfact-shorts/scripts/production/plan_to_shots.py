"""Story plan -> character YAMLs (drawn) + timed shot specs. The plan is written per story (SKILL.md step 2).

    python plan_to_shots.py --production productions/<slug> [--no-draw]
    python plan_to_shots.py --selftest

Reads  productions/<slug>/plan.yaml  and  audio/words.json (word timings; run voice.py first).
Writes assets/characters/<id>/character.yaml (+ parts/ via char_draw.py) for every cast member, and
       productions/<slug>/shots/NN_<beat>.json, one shot per beat, timed so each beat starts on its first word.
An existing character.yaml is only replaced if it carries `generated_by: story_plan` (never the owner's own file).
Old shots/*.json written by this script are replaced; hand-made shot files (no "generated_by") are refused.

plan.yaml (see templates/story-plan.yaml for a full example):
  title: str
  cast:      {<id>: {name, build, outfit{...}, hair{...}}}            # costumes from the story: era, job, status
  locations: {<id>: {kit, light, seed, params{}}}                      # kit from blender/cfb_env.py KITS
  beats:                                                                # in narration order, cover the whole script
    - say: "exact narration words of this beat"
      at: <location id>
      cast: [{id, mark, face, expression, talk, do, walk_to, then}]    # then: [preset, fraction 0-1] mid-beat swap
      camera: {shot, subject, move, side, height, third, follow}        # build_shot camera keys
      transition: dissolve|whip|cut
      props: [{kind, mark, offset}]
    - say: "..."
      insert: {prop, light, surface, clutter, move}                     # prop close-up beat (refs: 30-40 % of shots)
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "lib"))
import cfcommon as cf  # noqa: E402

# kept in step with blender/cfb_env.py KITS, cfb_core.LIGHTS, cfb_char.PRESETS (checked by --selftest)
KITS = {"town_street", "interior", "railroad", "mine_tunnel", "shop", "road_field", "tabletop", "dry_lake", "workshop", "intersection"}
LIGHTS = {"day", "golden", "night", "interior", "lantern", "storm"}
PRESETS = {"neutral", "happy", "laughing", "whistling", "shocked", "angry", "determined", "smug", "sad", "worried",
           "content", "uneasy"}
GESTURES = {"talk", "point", "shrug", "surprise"}
SHOTS = {"ECU", "CU", "MCU", "MS", "MLS", "WS", "EWS"}
DISSOLVE = {"dissolve": 7, "whip": 6, "cut": 0}
# refs: each location gets its own grade: amber interiors, saturated exteriors, deep vignette + bloom at night
GRADE = {"interior": {"saturation": 1.2, "gain": [1.05, 1.0, 0.93], "vignette": 0.34, "bloom_strength": 0.3},
         "lantern": {"saturation": 1.25, "gain": [1.08, 0.98, 0.88], "vignette": 0.5, "bloom_strength": 0.45, "bloom_threshold": 0.8},
         "night": {"saturation": 1.15, "vignette": 0.68, "bloom_strength": 0.5, "bloom_threshold": 0.75},
         "golden": {"saturation": 1.3, "gain": [1.06, 1.0, 0.92], "vignette": 0.3},
         "day": {"saturation": 1.3, "contrast": 1.08, "vignette": 0.22},
         "storm": {"saturation": 1.05, "vignette": 0.4}}
REACT = {"shocked", "angry", "laughing", "happy"}                   # swaps that also get a jump (surprise gesture)
INSERT_FRAME = {"coin": 0.25, "ticket": 0.3, "pocket_watch": 0.3, "bread": 0.5, "bottle": 0.6, "bread_stack": 0.85,
                "gold_pan": 0.8, "paper": 0.7, "letter": 0.6, "newspaper": 0.8, "lantern": 0.7, "bag": 0.8}                       # must match make_short.timeline defaults


def norm(w):
    return re.sub(r"[^a-z0-9']", "", w.lower())


def beat_spans(beats, words, voice_s):
    """Assign words to beats in order by word count; returns [(t_start, t_end)] with t_start = first word start."""
    i, starts = 0, []
    for b in beats:
        n = len(b["say"].split())
        if i >= len(words):
            raise SystemExit(f"plan has more words than the voiceover (beat {b['say'][:40]!r}...)")
        if norm(words[i]["word"]) != norm(b["say"].split()[0]):
            print(f"warning: beat starts with {b['say'].split()[0]!r} but the voice word there is {words[i]['word']!r}")
        starts.append(0.0 if not starts else words[i]["start"])
        i += n
    if i != len(words):
        print(f"warning: plan covers {i} words, voiceover has {len(words)}: last beat runs to the end")
    ends = starts[1:] + [voice_s]
    return list(zip(starts, ends))


def build_shots(plan, words, voice_s, fps):
    locs, cast = plan.get("locations", {}), plan.get("cast", {})
    for lid, L in locs.items():
        if L.get("kit") not in KITS:
            raise SystemExit(f"location {lid}: kit {L.get('kit')!r} not in {sorted(KITS)}")
        if L.get("light", "day") not in LIGHTS:
            raise SystemExit(f"location {lid}: light {L.get('light')!r} not in {sorted(LIGHTS)}")
    shots = []
    for k, (b, (t0, t1)) in enumerate(zip(plan["beats"], beat_spans(plan["beats"], words, voice_s))):
        tr = b.get("transition", "cut" if k == 0 else "dissolve")
        dis = 0 if k == 0 else DISSOLVE[tr]
        n = max(12, int(round((t1 - t0) * fps)) + dis)                  # dissolve overlap: the beat still starts on its word
        sid = f"{k + 1:02d}_{(b.get('at') or 'insert')}"
        spec = {"id": sid, "generated_by": "story_plan", "frames": [0, n - 1], "transition": tr, "say": b["say"]}
        if "insert" in b:
            ins = b["insert"]
            src = locs.get(b.get("at"), {})
            spec["environment"] = {"kit": "tabletop", "seed": k + 1, "light": ins.get("light", src.get("light", "interior")),
                                   "params": {"hero": ins["prop"], "surface": ins.get("surface", "#8a5a3a"),
                                              "clutter": ins.get("clutter", ["paper", "coin"])}}
            spec["camera"] = {"shot": "ECU", "mark": "hero", "subject_h": 0.1, "frame_h": ins.get("frame_h", INSERT_FRAME.get(ins["prop"], 0.6)),
                              "height": ins.get("height", 2.6), "side": ins.get("side", 20), "move": ins.get("move", "push_in"),
                              "amount": 0.5, "reframe": False}
            spec["dof"] = {"fstop": 1.4}
            spec["grade"] = {**GRADE.get(spec["environment"]["light"], {}), **src.get("grade", {})}
        else:
            if b.get("at") not in locs:
                raise SystemExit(f"beat {k + 1}: location {b.get('at')!r} not in plan locations {sorted(locs)}")
            L = locs[b["at"]]
            spec["environment"] = {"kit": L["kit"], "seed": L.get("seed", 1), "light": L.get("light", "day"),
                                   "params": L.get("params", {})}
            spec["grade"] = {**GRADE.get(L.get("light", "day"), {}), **L.get("grade", {})}
            chars = []
            for c in b.get("cast", []):
                if c["id"] not in cast:
                    raise SystemExit(f"beat {k + 1}: cast {c['id']!r} not in plan cast {sorted(cast)}")
                cs = {"id": c["id"], "face": c.get("face", "right")}
                if "mark" in c:
                    cs["mark"] = c["mark"]
                if "at_xyz" in c:
                    cs["at"] = c["at_xyz"]
                ex = [{"f": 0, "preset": c.get("expression", "neutral")}]
                if c.get("then"):
                    ex.append({"f": int(n * c["then"][1]), "preset": c["then"][0]})
                for e in ex:
                    if e["preset"] not in PRESETS:
                        raise SystemExit(f"beat {k + 1}: expression {e['preset']!r} not in {sorted(PRESETS)}")
                cs["expressions"] = ex
                perf = []
                if c.get("walk_to"):
                    perf.append({"do": "walk", "from": 0, "to": int(n * 0.8), "end_mark": c["walk_to"]})
                do = c.get("do") or ("talk" if c.get("talk") and not c.get("walk_to") else None)   # speakers gesture
                if do:
                    if do not in GESTURES:
                        raise SystemExit(f"beat {k + 1}: do {do!r} not in {sorted(GESTURES)}")
                    perf.append({"do": do, "from": int(n * 0.15), "to": n - 1})
                if c.get("then") and c["then"][0] in REACT:
                    f = int(n * c["then"][1])
                    perf.append({"do": "surprise", "from": max(0, f - 4), "to": min(n - 1, f + 20)})
                if perf:
                    cs["performance"] = perf
                if c.get("talk"):
                    cs["lipsync"] = True
                chars.append(cs)
            spec["characters"] = chars
            cam = dict(b.get("camera", {"shot": "MS"}))
            if cam.get("shot", "MS") not in SHOTS:
                raise SystemExit(f"beat {k + 1}: shot {cam.get('shot')!r} not in {sorted(SHOTS)}")
            if "subject" not in cam and "mark" not in cam and chars:
                cam["subject"] = chars[0]["id"]
                if len(chars) > 1:                                   # group shot: frame everyone in the beat
                    cam["fit"] = [c["id"] for c in chars]
            spec["camera"] = cam
            if b.get("props"):
                spec["props"] = b["props"]
        shots.append(spec)
    return shots


def write_cast(plan, assets: Path, draw: bool):
    script = HERE.parent / "blender" / "char_draw.py"
    for cid, c in plan.get("cast", {}).items():
        d = assets / cid
        f = d / "character.yaml"
        if f.exists() and "generated_by: story_plan" not in f.read_text(encoding="utf-8"):
            print(f"keeping owner's character {f} (not written by a story plan)")
        else:
            d.mkdir(parents=True, exist_ok=True)
            body = {"id": cid, "generated_by": "story_plan", **c}
            f.write_text(cf._yaml().safe_dump(body, sort_keys=False), encoding="utf-8")
        if draw:
            r = subprocess.run([sys.executable, str(script), str(f)], capture_output=True, text=True)
            if r.returncode:
                raise SystemExit(f"char_draw failed for {cid}:\n{r.stderr[-1500:]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--production")
    ap.add_argument("--no-draw", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not a.production:
        ap.error("--production is required")
    prod = Path(a.production).resolve()
    cfg = cf.load_config(prod)
    plan = cf._yaml().safe_load((prod / "plan.yaml").read_text(encoding="utf-8"))
    wf = prod / "audio" / "words.json"
    if not wf.exists():
        raise SystemExit("audio/words.json missing: run scripts/production/voice.py first")
    words = json.loads(wf.read_text(encoding="utf-8"))["words"]
    voice = prod / "audio" / "voice.wav"
    voice_s = float(cf.ffprobe_json(voice)["format"]["duration"]) if voice.exists() else words[-1]["end"] + 0.4
    shots = build_shots(plan, words, voice_s, cfg["output"]["fps"])
    sd = prod / "shots"
    sd.mkdir(exist_ok=True)
    for old in sd.glob("*.json"):
        if json.loads(old.read_text(encoding="utf-8")).get("generated_by") != "story_plan":
            raise SystemExit(f"{old} is a hand-made shot; move it out of shots/ before generating from the plan")
        old.unlink()
    for s in shots:
        (sd / f"{s['id']}.json").write_text(json.dumps(s, indent=1), encoding="utf-8")
    write_cast(plan, cf.project_dir() / cfg["paths"]["assets"] / "characters", not a.no_draw)
    print("CF_RESULT " + json.dumps({"shots": len(shots), "cast": sorted(plan.get("cast", {})),
                                     "seconds": round(sum(s["frames"][1] + 1 for s in shots) / cfg["output"]["fps"], 2)}))


def selftest():
    words = [{"word": w, "start": i * 0.4, "end": i * 0.4 + 0.3} for i, w in enumerate("one two three four five six".split())]
    plan = {"cast": {"a": {}}, "locations": {"m": {"kit": "mine_tunnel", "light": "lantern"}},
            "beats": [{"say": "one two three", "at": "m", "cast": [{"id": "a", "mark": "track", "expression": "smug",
                                                                    "then": ["shocked", 0.5], "talk": True}]},
                      {"say": "four five six", "at": "m", "insert": {"prop": "coin"}, "transition": "whip"}]}
    s = build_shots(plan, words, 2.6, 30)
    assert s[0]["frames"] == [0, 35] and s[1]["frames"] == [0, 6 + 42 - 1], [x["frames"] for x in s]
    assert s[0]["characters"][0]["expressions"][1] == {"f": 18, "preset": "shocked"} and s[0]["camera"]["subject"] == "a"
    perf = [p["do"] for p in s[0]["characters"][0]["performance"]]
    assert perf == ["talk", "surprise"] and s[0]["grade"]["vignette"] == GRADE["lantern"]["vignette"], (perf, s[0]["grade"])
    assert s[1]["environment"]["kit"] == "tabletop" and s[1]["environment"]["params"]["hero"] == "coin"
    # make_short.timeline starts shot 2 at 36 - 6: the whip finishes exactly on word "four"; total = voice length
    import importlib.util
    spec = importlib.util.spec_from_file_location("ms", HERE / "make_short.py"); ms = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ms)
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        fs = []
        for x in s:
            fs.append(Path(d) / f"{x['id']}.json"); fs[-1].write_text(json.dumps(x))
        tl, total = ms.timeline(fs, 30)
    assert tl[1]["start"] + tl[1]["dissolve"] == round(words[3]["start"] * 30) and total == round(2.6 * 30), (tl, total)
    try:
        build_shots({**plan, "locations": {"m": {"kit": "nope"}}}, words, 2.6, 30)
        raise AssertionError("bad kit accepted")
    except SystemExit:
        pass
    src = (HERE.parent / "blender" / "cfb_env.py").read_text(encoding="utf-8")
    kits = set(re.findall(r'"(\w+)": \w+', src[src.index("KITS = {"):]))
    assert kits == KITS, kits ^ KITS
    core = (HERE.parent / "blender" / "cfb_core.py").read_text(encoding="utf-8")
    lights = set(re.findall(r'^    "(\w+)":\s*dict\(', core, re.M))
    assert lights == LIGHTS, lights ^ LIGHTS
    ch = (HERE.parent / "blender" / "cfb_char.py").read_text(encoding="utf-8")
    pre = set(re.findall(r'"(\w+)": \("', ch[ch.index("PRESETS = {"):ch.index("\n}", ch.index("PRESETS = {"))]))
    assert pre == PRESETS, pre ^ PRESETS
    print("selftest ok")


if __name__ == "__main__":
    main()
