"""Detect tools + hardware and write <project>/hardware.json with the render engine recommendation.

    python check_env.py [--production P]

GPU (nvidia-smi answers) -> EEVEE (fast, ~1 s/frame at preview) with Cycles on OPTIX/CUDA as the fallback device;
no GPU (cloud container) -> Cycles on CPU (slow: budget minutes per final frame, render in the background).
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
import cfcommon as cf  # noqa: E402


def gpu():
    if not shutil.which("nvidia-smi"):
        return None
    r = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
                       capture_output=True, text=True)
    if r.returncode or not r.stdout.strip():
        return None
    name, mem = [x.strip() for x in r.stdout.splitlines()[0].split(",")]
    return {"name": name, "vram_mb": int(float(mem))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--production")
    a = ap.parse_args()
    cfg = cf.load_config(Path(a.production) if a.production else None)
    g = gpu()
    rec = {"blender_engine": "BLENDER_EEVEE", "cycles_device": "OPTIX" if "RTX" in g["name"] else "CUDA"} if g else \
          {"blender_engine": "CYCLES", "cycles_device": "CPU"}
    rec["profile_final"] = "final_lowmem" if (g and g["vram_mb"] < 6000) else "final"
    info = {"os": platform.platform(), "cpus": os.cpu_count(), "gpu": g, "cloud": os.environ.get("CLAUDE_CODE_REMOTE") == "true",
            "blender": cf.find_blender(cfg), "ffmpeg": shutil.which("ffmpeg"), "ffprobe": shutil.which("ffprobe"),
            "recommendation": rec}
    out = cf.project_dir() / "hardware.json"
    cf.save_json(out, info)
    print(json.dumps(info, indent=2))
    if not info["blender"] or not info["ffmpeg"]:
        sys.exit("missing Blender or ffmpeg (cloud: run setup_linux.sh)")


if __name__ == "__main__":
    main()
