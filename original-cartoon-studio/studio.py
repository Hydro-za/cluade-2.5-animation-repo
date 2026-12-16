#!/usr/bin/env python3
"""Original Cartoon Studio command line.

  python3 studio.py preflight [--render-test]
  python3 studio.py validate  productions/<p>/manifest.json
  python3 studio.py stills    productions/<p>/manifest.json --shot shot_001 --frames 0,45 [--profile lookdev]
  python3 studio.py render    productions/<p>/manifest.json [--shot ID ...] [--profile preview] [--force]
  python3 studio.py assemble  productions/<p>/manifest.json [--profile preview] [--audio narration.mp3]
  python3 studio.py qa        productions/<p>/manifest.json [--profile preview]
  python3 studio.py narration VOICEOVER.mp3 productions/<p>/audio/narration.wav   (1.3x, the owner rule)
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

from cartoon_studio import config, manifests
from cartoon_studio.editing import ffmpeg
from cartoon_studio.qa import checks
from cartoon_studio.rendering import blender_runner as R

SKILL = config.ROOT / ".claude" / "skills" / "original-cartoon-studio"


def out_mp4(m, profile):
    return Path(m["_path"]).parent / "out" / f"{m['project']}_{profile}.mp4"


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("preflight")
    p.add_argument("--render-test", action="store_true")
    p = sub.add_parser("narration")
    p.add_argument("src")
    p.add_argument("out")
    for name in ("validate", "stills", "render", "assemble", "qa"):
        p = sub.add_parser(name)
        p.add_argument("manifest")
        p.add_argument("--profile", default="preview")
        p.add_argument("--shot", action="append")
        p.add_argument("--frames", default="0")
        p.add_argument("--force", action="store_true")
        p.add_argument("--audio")
    a = ap.parse_args()

    if a.cmd == "preflight":
        args = [sys.executable, str(SKILL / "scripts" / "preflight.py"), "--out", str(config.ROOT / "preflight.json")]
        return subprocess.call(args + (["--render-test"] if a.render_test else []))
    if a.cmd == "narration":
        out = ffmpeg.speed_narration(a.src, a.out)
        print(f"{out}: {config.NARRATION_SPEED}x, {checks.probe(out)['format']['duration']} s")
        return 0
    try:
        m = manifests.load(a.manifest)
    except manifests.ManifestError as e:
        print(e)
        return 2
    shots = a.shot or [s["id"] for s in m["shots"]]
    if a.cmd == "validate":
        print(f"OK: {m['project']}: {len(m['shots'])} shots, {manifests.duration_frames(m)} frames "
              f"({manifests.duration_frames(m) / config.FPS:.2f} s)")
        for w in manifests.warnings(m):
            print("WARN", w)
    elif a.cmd == "stills":
        for s in shots:
            for f in R.stills(m, s, a.profile, [int(x) for x in a.frames.split(",")]):
                print(f)
    elif a.cmd == "render":
        for s in shots:
            R.render(m, s, a.profile, force=a.force)
    elif a.cmd == "assemble":
        dirs = [R.shot_dir(m, s["id"], a.profile) for s in m["shots"]]
        audio = a.audio or ((Path(m["_path"]).parent / m["audio"]["source"]) if m["audio"].get("source") else None)
        timing = m["audio"].get("timing_source")
        tpath = Path(m["_path"]).parent / timing if timing and timing.endswith(".json") else None
        subs = ffmpeg.write_ass(tpath, out_mp4(m, a.profile).with_suffix(".ass"),
                                         keywords=m.get("caption_keywords", ())) if tpath and tpath.exists() else None
        print(ffmpeg.assemble(dirs, out_mp4(m, a.profile), audio, subs=subs,
                              transitions=[s.get("transition_in", "cut") for s in m["shots"]],
                              lengths=[s["end_frame"] - s["start_frame"] for s in m["shots"]]))
    elif a.cmd == "qa":
        mp4 = out_mp4(m, a.profile)
        rep = checks.check(mp4, manifests.duration_frames(m), bool(m["audio"].get("source")),
                           preview=not a.profile.startswith("final"))
        md = checks.report_md(rep)
        mp4.with_suffix(".qa.md").write_text(md)
        mp4.with_suffix(".qa.json").write_text(json.dumps(rep, indent=2))
        print(md)
        return 1 if rep["critical_failures"] else 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
