#!/usr/bin/env python3
"""Environment diagnostic for Original Cartoon Studio.

Read-only for the project: it only writes the optional JSON report (--out) and
throwaway test renders in a temp dir (--render-test).

  python3 preflight.py                      # tools, hardware, disk
  python3 preflight.py --render-test        # + tiny Blender renders per engine, timed
  python3 preflight.py --render-test --out preflight.json
"""
import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

# Renders a 108x192 frame of a lit subdivided sphere; prints RENDER_OK <engine> <seconds> <mean luma>.
TEST_SCRIPT = r'''
import bpy, sys, time
eng, out = sys.argv[sys.argv.index("--") + 1:][:2]
sc = bpy.context.scene
sc.render.engine = eng
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 108, 192, 100
if eng == "CYCLES":
    sc.cycles.device, sc.cycles.samples = "CPU", 8
bpy.ops.mesh.primitive_uv_sphere_add(location=(0, 0, 0))
bpy.ops.object.shade_smooth()
sc.camera.location, sc.camera.rotation_euler = (0, -6, 0), (1.5708, 0, 0)
sc.render.filepath = out
t = time.time()
bpy.ops.render.render(write_still=True)
img = bpy.data.images.load(out)
px = img.pixels[:]
luma = sum(px[i] for i in range(0, len(px), 4)) / (len(px) / 4)
print("RENDER_OK", eng, round(time.time() - t, 2), round(luma, 4))
'''


def probe(exe, args):
    if not exe:
        return {"available": False, "path": None, "version": None}
    try:
        p = subprocess.run([exe, *args], capture_output=True, text=True, timeout=30)
        lines = (p.stdout or p.stderr).strip().splitlines()
        return {"available": p.returncode == 0, "path": exe,
                "version": lines[0] if lines else f"exit={p.returncode}"}
    except Exception as exc:
        return {"available": False, "path": exe, "error": str(exc)}


def find_blender():
    env = os.environ.get("BLENDER_PATH")
    if env and Path(env).is_file():
        return env
    return shutil.which("blender")


def ram_bytes():
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemTotal:"):
                return int(line.split()[1]) * 1024
    except OSError:
        pass
    try:  # macOS
        return int(subprocess.run(["sysctl", "-n", "hw.memsize"], capture_output=True, text=True).stdout)
    except Exception:
        return None


def gpus():
    found = []
    smi = shutil.which("nvidia-smi")
    if smi:
        p = subprocess.run([smi, "--query-gpu=name,memory.total", "--format=csv,noheader"],
                           capture_output=True, text=True)
        found += [l.strip() for l in p.stdout.splitlines() if l.strip()]
    if Path("/dev/dri").exists():
        found += [f"/dev/dri/{n}" for n in sorted(os.listdir("/dev/dri"))]
    if platform.system() == "Darwin":
        found.append("Apple GPU (Metal) - check System Information")
    return found


def render_test(blender):
    results = {}
    with tempfile.TemporaryDirectory() as tmp:
        script = Path(tmp, "t.py")
        script.write_text(TEST_SCRIPT)
        for eng in ("BLENDER_WORKBENCH", "BLENDER_EEVEE", "CYCLES"):
            out = str(Path(tmp, f"{eng}.png"))
            t = time.time()
            try:
                p = subprocess.run([blender, "-b", "--factory-startup", "--python-exit-code", "1",
                                    "-P", str(script), "--", eng, out],
                                   capture_output=True, text=True, timeout=300)
                ok = [l for l in p.stdout.splitlines() if l.startswith("RENDER_OK")]
                if ok:
                    _, _, secs, luma = ok[0].split()
                    results[eng] = {"ok": float(luma) > 0.01, "render_s": float(secs),
                                    "wall_s": round(time.time() - t, 1), "mean_luma": float(luma)}
                else:
                    results[eng] = {"ok": False, "error": (p.stderr or p.stdout)[-400:]}
            except subprocess.TimeoutExpired:
                results[eng] = {"ok": False, "error": "timeout 300s"}
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--render-test", action="store_true", help="run tiny Blender renders per engine")
    ap.add_argument("--out", help="write the JSON report here")
    a = ap.parse_args()

    blender = find_blender()
    report = {
        "platform": platform.platform(),
        "python": platform.python_version(),
        "cpu": platform.processor() or platform.machine(),
        "cpu_count": os.cpu_count(),
        "ram_total_bytes": ram_bytes(),
        "gpus": gpus(),
        "disk_free_bytes": shutil.disk_usage(Path.cwd()).free,
        "blender": probe(blender, ["--version"]),
        "ffmpeg": probe(shutil.which("ffmpeg"), ["-version"]),
        "ffprobe": probe(shutil.which("ffprobe"), ["-version"]),
    }
    blockers, notes = [], []
    if not report["blender"]["available"]:
        blockers.append("Blender not found (set BLENDER_PATH or put blender on PATH).")
    if not report["ffmpeg"]["available"] or not report["ffprobe"]["available"]:
        blockers.append("FFmpeg/ffprobe not found: video assembly and QA need them.")
    if not report["gpus"]:
        notes.append("No GPU detected: Cycles runs on CPU; EEVEE (if it runs) uses software OpenGL.")
    if a.render_test and blender:
        report["render_test"] = render_test(blender)
        if not report["render_test"].get("CYCLES", {}).get("ok"):
            blockers.append("Cycles test render failed.")
        if not report["render_test"].get("BLENDER_EEVEE", {}).get("ok"):
            notes.append("EEVEE test render failed: use Cycles profiles.")
    report["blockers"], report["notes"] = blockers, notes

    text = json.dumps(report, indent=2)
    print(text)
    if a.out:
        Path(a.out).write_text(text + "\n")
    for b in blockers:
        print("BLOCKER:", b, file=sys.stderr)
    return 1 if blockers else 0


if __name__ == "__main__":
    raise SystemExit(main())
