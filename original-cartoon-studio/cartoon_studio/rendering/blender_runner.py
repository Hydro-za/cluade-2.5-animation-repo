"""Run Blender per shot: logs, resume, rerender-only-changed, render manifest."""
import hashlib
import json
import subprocess
import time
from pathlib import Path

from .. import config, manifests
from ..assets import registry
from . import profiles

ENTRY = config.ROOT / "cartoon_studio" / "blender_entry.py"


def shot_dir(m, shot_id, profile):
    return Path(m["_path"]).parent / "renders" / profile / shot_id


def spec_hash(m, shot_id, profile):
    """Changes when the shot, its cast's looks or the profile change (code changes: use --force)."""
    s = manifests.shot(m, shot_id)
    chars = registry.characters()
    looks = {c: chars[m["cast"][c]] for c in s["characters"]}
    blob = json.dumps([s, looks, profiles.get(profile)], sort_keys=True).encode()
    return hashlib.sha256(blob).hexdigest()[:16]


def frames_on_disk(d, n):
    return [d / f"{i:04d}.png" for i in range(1, n + 1) if (d / f"{i:04d}.png").is_file()
            and (d / f"{i:04d}.png").stat().st_size > 0]


def run_blender(args, log_path):
    cmd = [config.blender_path(), "-b", "--factory-startup", "--python-exit-code", "1", "-P", str(ENTRY), "--", *args]
    with open(log_path, "a") as log:
        log.write(f"\n=== {time.strftime('%Y-%m-%d %H:%M:%S')} {' '.join(cmd)}\n")
        log.flush()
        start = log.tell()
        p = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT)
    with open(log_path) as log:  # surface build warnings: a clean exit is not a good shot
        log.seek(start)
        for line in log:
            if "FRAMING WARNING" in line or "SHOT REJECTED" in line:
                print(" ", line.strip(), flush=True)
    return p.returncode


def stills(m, shot_id, profile, frames):
    d = shot_dir(m, shot_id, profile)
    d.mkdir(parents=True, exist_ok=True)
    rc = run_blender(["--manifest", m["_path"], "--shot", shot_id, "--profile", profile, "--out", str(d),
                      "--stills", ",".join(map(str, frames))], d / "build.log")
    if rc:
        raise SystemExit(f"{shot_id}: Blender failed (exit {rc}); see {d / 'build.log'}")
    return [d / f"still_{f:04d}.png" for f in frames]


def render(m, shot_id, profile, force=False):
    """Render one shot. Skips it when complete and unchanged; resumes partial renders."""
    s = manifests.shot(m, shot_id)
    n = s["end_frame"] - s["start_frame"]
    d = shot_dir(m, shot_id, profile)
    d.mkdir(parents=True, exist_ok=True)
    h = spec_hash(m, shot_id, profile)
    rj = d / "render.json"
    prev = json.loads(rj.read_text()) if rj.is_file() else {}
    if force or prev.get("hash") != h:
        for f in d.glob("[0-9][0-9][0-9][0-9].png"):
            f.unlink()  # spec changed: old frames are stale
    have = len(frames_on_disk(d, n))
    if have == n and prev.get("hash") == h and prev.get("complete"):
        print(f"{shot_id}: up to date ({n} frames)")
        return d
    print(f"{shot_id}: rendering {n - have} of {n} frames ({profile})", flush=True)
    rj.write_text(json.dumps({"shot": shot_id, "hash": h, "complete": False}))  # so a killed render resumes
    t = time.time()
    rc = run_blender(["--manifest", m["_path"], "--shot", shot_id, "--profile", profile, "--out", str(d),
                      "--render", "--save"], d / "render.log")
    got = len(frames_on_disk(d, n))
    info = {"shot": shot_id, "hash": h, "profile": profiles.get(profile), "frames": n, "rendered": got,
            "complete": rc == 0 and got == n, "seconds": round(time.time() - t, 1),
            "seconds_per_frame": round((time.time() - t) / max(1, n - have), 1)}
    rj.write_text(json.dumps(info, indent=2))
    if not info["complete"]:
        raise SystemExit(f"{shot_id}: incomplete ({got}/{n} frames, exit {rc}); rerun to resume. Log: {d / 'render.log'}")
    return d
