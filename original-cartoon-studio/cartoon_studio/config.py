"""Locked format and project paths."""
import os
import shutil
from pathlib import Path

WIDTH, HEIGHT, FPS = 1080, 1920, 30          # YouTube Shorts, 9:16
ROOT = Path(__file__).resolve().parents[1]   # original-cartoon-studio/
ASSETS = ROOT / "assets"
PRODUCTIONS = ROOT / "productions"
NARRATION_SPEED = 1.3                        # owner rule: every voiceover is sped up 1.3x (pitch kept)


def blender_path():
    p = os.environ.get("BLENDER_PATH") or shutil.which("blender")
    if not p or not Path(p).is_file():
        raise SystemExit("Blender not found: set BLENDER_PATH or put blender on PATH (run preflight).")
    return p


def seconds_to_frame(t):
    """Frame index of time t (s); one rounding rule everywhere avoids gaps/overlaps."""
    return int(round(t * FPS))
