"""Blender-side entry point. Run by cartoon_studio/rendering/blender_runner.py:

  blender -b --factory-startup --python-exit-code 1 -P cartoon_studio/blender_entry.py -- \
      --manifest M --shot ID --profile preview|lookdev|final --out DIR [--stills 0,45] [--render] [--save]

--stills renders the listed shot-relative frames as still_NNNN.png (look-dev / review).
--render renders the whole shot to DIR/NNNN.png, skipping frames that already exist (resume).
--save writes DIR/<shot>.blend (source of the render).
Writes DIR/build.json (warnings, timings) and, after --render, DIR/render.json.
"""
import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import bpy  # noqa: E402

from cartoon_studio import manifests, scene_builder  # noqa: E402
from cartoon_studio.rendering import profiles  # noqa: E402


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--shot", required=True)
    ap.add_argument("--profile", default="preview")
    ap.add_argument("--out", required=True)
    ap.add_argument("--stills", default="")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--save", action="store_true")
    a = ap.parse_args(argv)

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    prof = profiles.get(a.profile)
    m = manifests.load(a.manifest)
    t0 = time.time()
    report = scene_builder.build(m, a.shot, prof)
    report["build_s"] = round(time.time() - t0, 1)
    report["profile"] = prof
    for w in report["warnings"]:
        print("FRAMING WARNING:", w, flush=True)
    if a.render and any(w.startswith("VIEW BLOCKED") for w in report["warnings"]):
        print("SHOT REJECTED: fix the camera before a full render", flush=True)
        sys.exit(3)
    sc = bpy.context.scene
    if a.save:
        bpy.ops.wm.save_as_mainfile(filepath=str(out / f"{a.shot}.blend"), compress=True)
    stills = [int(x) for x in a.stills.split(",") if x.strip()]
    times = []
    for f in stills:
        sc.frame_set(f + 1)
        sc.render.filepath = str(out / f"still_{f:04d}.png")
        t = time.time()
        bpy.ops.render.render(write_still=True)
        times.append(round(time.time() - t, 1))
        print(f"STILL {f} {times[-1]}s", flush=True)
    report["still_s"] = times
    (out / "build.json").write_text(json.dumps(report, indent=2))
    if a.render:
        sc.render.filepath = str(out / "####")
        sc.render.use_overwrite = False   # resume: frames already on disk are skipped
        sc.render.use_placeholder = True
        t = time.time()
        bpy.ops.render.render(animation=True)
        print(f"RENDER_DONE {round(time.time() - t, 1)}s", flush=True)
    print("ENTRY_OK", flush=True)


if __name__ == "__main__":
    main()
