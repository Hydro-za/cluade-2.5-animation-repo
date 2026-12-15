"""Assemble shot image sequences (+ narration) into the delivery MP4 with FFmpeg."""
import json
import re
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


def _ts(t):
    t = max(0.0, t)
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def subtitle_chunks(words, max_words=5):
    """Word timings [{'w','s','e'}] -> [(start, end, text)]: 3-5 words, broken after punctuation,
    each chunk held until the next one starts (no flicker) or 0.4 s past its last word."""
    toks = []
    for w in words:
        if w["w"] in ("%",) and toks:  # whisper splits '50 %'
            toks[-1] = {**toks[-1], "w": toks[-1]["w"] + w["w"], "e": w["e"]}
        else:
            toks.append(dict(w))
    phrases, cur = [], []
    for i, w in enumerate(toks):  # phrases end at punctuation: a chunk never spans two sentences
        cur.append(w)
        if re.search(r"[.,:;!?]$", w["w"]) or i == len(toks) - 1:
            phrases.append(cur)
            cur = []
    chunks = []
    for ph in phrases:  # long phrases split into even pieces of at most max_words
        k = -(-len(ph) // max_words)
        size = -(-len(ph) // k)
        chunks += [ph[j:j + size] for j in range(0, len(ph), size)]
    out = []
    for i, c in enumerate(chunks):
        start = c[0]["s"]
        end = c[-1]["e"] + 0.4
        if i + 1 < len(chunks):
            end = min(end, chunks[i + 1][0]["s"]) if chunks[i + 1][0]["s"] - c[-1]["e"] < 0.4 else end
        out.append((start, end, " ".join(w["w"] for w in c)))
    return out


def write_ass(timing_json, out, font="Inter Display", size=84, band=0.80):
    """Simple burned-in subtitles: white bold, dark outline, centred at `band` of frame height
    (inside the 70-86% subtitle band, clear of faces framed in the upper two thirds)."""
    words = json.loads(Path(timing_json).read_text())["words"]
    margin = int(config.HEIGHT * (1 - band))
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {config.WIDTH}
PlayResY: {config.HEIGHT}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,{font},{size},&H00FFFFFF,&H00FFFFFF,&H00261C1B,&H64000000,-1,0,0,0,100,100,0,0,1,6,2,2,90,90,{margin},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [f"Dialogue: 0,{_ts(a)},{_ts(b)},Sub,,0,0,0,,{t}" for a, b, t in subtitle_chunks(words)]
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(head + "\n".join(lines) + "\n")
    return out


def loudnorm_filter(lufs=-14.0, tp=-1.5):
    """Narration mix chain: voice compression with makeup, then EBU R128 loudnorm. Raw TTS narration
    is very peaky (ponzi_001: -26 LUFS with -2.4 dBTP), and loudnorm alone undershoots the target by
    ~2 LU because it will not break its true-peak ceiling; the compressor closes that gap
    (measured -14.4 LUFS / -1.4 dBTP on ponzi_001)."""
    return (f"acompressor=threshold=0.05:ratio=4:attack=3:release=80:makeup=6,"
            f"loudnorm=I={lufs}:TP={tp}:LRA=11")


def assemble(shot_dirs, out, audio=None, crf=18, subs=None, lufs=-14.0):
    """Concatenate shots in order at 30 fps, scale to 1080x1920 (preview renders are upscaled,
    and the QA report says so), burn `subs` (ASS) if given, H.264 yuv420p, AAC narration
    loudness-normalised to `lufs` if given."""
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [ff(), "-y", "-loglevel", "error"]
    for d in shot_dirs:
        cmd += ["-framerate", str(config.FPS), "-start_number", "1", "-i", str(Path(d) / "%04d.png")]
    n = len(shot_dirs)
    scale = f"scale={config.WIDTH}:{config.HEIGHT}:flags=lanczos,setsar=1"
    chains = ";".join(f"[{i}:v]{scale}[v{i}]" for i in range(n))
    burn = f",subtitles={subs}" if subs else ""
    graph = chains + ";" + "".join(f"[v{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0{burn},format=yuv420p[v]"
    if audio:
        cmd += ["-i", str(audio)]
        graph += f";[{n}:a]{loudnorm_filter(lufs)},aresample=48000[a]"
    cmd += ["-filter_complex", graph, "-map", "[v]"]
    if audio:
        cmd += ["-map", "[a]", "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-r", str(config.FPS),
            "-movflags", "+faststart", str(out)]
    subprocess.run(cmd, check=True)
    return out
