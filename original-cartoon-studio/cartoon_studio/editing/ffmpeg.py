"""Assemble shot image sequences (+ narration) into the delivery MP4 with FFmpeg."""
import shutil
import subprocess
from pathlib import Path

from .. import config


def ff():
    exe = shutil.which("ffmpeg")
    if not exe:
        raise SystemExit("ffmpeg not found (run preflight)")
    return exe


def speed_narration(src, out, factor=config.NARRATION_SPEED):
    """Owner's narration (ElevenLabs MP3) -> sped-up 48 kHz mono WAV, pitch preserved (atempo)."""
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([ff(), "-y", "-loglevel", "error", "-i", str(src), "-af", f"atempo={factor}",
                    "-ar", "48000", "-ac", "1", str(out)], check=True)
    return out


def assemble(shot_dirs, out, audio=None, crf=18):
    """Concatenate shots in order at 30 fps, scale to 1080x1920 (preview renders are upscaled,
    and the QA report says so), H.264 yuv420p, AAC narration if given."""
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [ff(), "-y", "-loglevel", "error"]
    for d in shot_dirs:
        cmd += ["-framerate", str(config.FPS), "-start_number", "1", "-i", str(Path(d) / "%04d.png")]
    n = len(shot_dirs)
    scale = f"scale={config.WIDTH}:{config.HEIGHT}:flags=lanczos,setsar=1"
    chains = ";".join(f"[{i}:v]{scale}[v{i}]" for i in range(n))
    graph = chains + ";" + "".join(f"[v{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0,format=yuv420p[v]"
    cmd += ["-filter_complex", graph, "-map", "[v]"]
    if audio:
        cmd += ["-i", str(audio)]
        cmd += ["-map", f"{n}:a", "-c:a", "aac", "-b:a", "192k"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-r", str(config.FPS),
            "-movflags", "+faststart", str(out)]
    subprocess.run(cmd, check=True)
    return out
