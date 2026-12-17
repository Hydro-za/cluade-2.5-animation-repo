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


def _caption(text, keywords):
    """Upper-case caption; keywords (lower-case, punctuation ignored) turn yellow."""
    out = []
    for w in text.split():
        bare = re.sub(r"[^\w'-]", "", w).lower()
        out.append(r"{\c&H2BD3FF&}" + w.upper() + r"{\c&HFFFFFF&}" if bare in keywords else w.upper())
    return " ".join(out)


def write_ass(timing_json, out, font="Inter Display", size=92, band=0.80, keywords=()):
    """Burned-in captions: bold upper-case white with a thick dark outline, keywords in yellow,
    each chunk popping in (105% -> 100% over 120 ms). Centred at `band` of frame height (inside the
    70-86% subtitle band, clear of faces framed in the upper two thirds)."""
    words = json.loads(Path(timing_json).read_text())["words"]
    keywords = {k.lower() for k in keywords}
    margin = int(config.HEIGHT * (1 - band))
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {config.WIDTH}
PlayResY: {config.HEIGHT}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,{font},{size},&H00FFFFFF,&H00FFFFFF,&H00140E10,&H96000000,-1,0,0,0,100,100,1,0,1,8,4,2,80,80,{margin},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    pop = r"{\fscx105\fscy105\t(0,120,\fscx100\fscy100)}"
    lines = [f"Dialogue: 0,{_ts(a)},{_ts(b)},Sub,,0,0,0,,{pop}{_caption(t, keywords)}"
             for a, b, t in subtitle_chunks(words)]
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


TRANSITIONS = {  # name -> frames; every one keeps the total length, so picture stays on the narration
    "cut": 0, "dissolve": 8, "whip": 6, "fade_black": 6, "flash": 4}


def transition_graph(labels, lengths, transitions):
    """Filter chain joining scaled shot streams [labels] into [vcat]. transitions[i] is the
    transition INTO shot i (cut / dissolve / whip / fade_black / flash). dissolve and whip overlap
    the incoming shot on a held last frame of the outgoing one, so shot i still starts on its
    exact frame; fades dip each side to black/white over their own frames."""
    fps, parts = config.FPS, []
    lab = list(labels)
    for i in range(1, len(lab)):  # dips first: they touch only each shot's own frames
        t = transitions[i] or "cut"
        if t in ("fade_black", "flash"):
            k, col = TRANSITIONS[t], "black" if t == "fade_black" else "white"
            d = k / fps
            parts.append(f"[{lab[i - 1]}]fade=t=out:st={(lengths[i - 1] - k) / fps:.4f}:d={d:.4f}:color={col}[o{i}]")
            parts.append(f"[{lab[i]}]fade=t=in:st=0:d={d:.4f}:color={col}[n{i}]")
            lab[i - 1], lab[i] = f"o{i}", f"n{i}"
    cur, cur_len = lab[0], lengths[0]
    for i in range(1, len(lab)):
        t = transitions[i] or "cut"
        if t in ("dissolve", "whip"):
            k = TRANSITIONS[t]
            parts.append(f"[{cur}]tpad=stop={k}:stop_mode=clone,settb=1/{fps}[p{i}]")  # concat can reset tb; xfade needs both inputs equal
            parts.append(f"[p{i}][{lab[i]}]xfade=transition={'fade' if t == 'dissolve' else 'hblur'}:"
                         f"duration={k / fps:.4f}:offset={cur_len / fps:.4f}[x{i}]")
        else:
            parts.append(f"[{cur}][{lab[i]}]concat=n=2:v=1:a=0[x{i}]")
        cur, cur_len = f"x{i}", cur_len + lengths[i]
    parts.append(f"[{cur}]null[vcat]")
    return ";".join(parts)


def assemble(shot_dirs, out, audio=None, crf=18, subs=None, lufs=-14.0, transitions=None, lengths=None):
    """Join shots in order at 30 fps with their transitions, scale to 1080x1920 (preview renders are
    upscaled, and the QA report says so), burn `subs` (ASS) if given, H.264 yuv420p, AAC narration
    loudness-normalised to `lufs` if given."""
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [ff(), "-y", "-loglevel", "error"]
    for d in shot_dirs:
        cmd += ["-framerate", str(config.FPS), "-start_number", "1", "-i", str(Path(d) / "%04d.png")]
    n = len(shot_dirs)
    lengths = lengths or [len(list(Path(d).glob("[0-9][0-9][0-9][0-9].png"))) for d in shot_dirs]
    transitions = transitions or ["cut"] * n
    scale = f"scale={config.WIDTH}:{config.HEIGHT}:flags=lanczos,setsar=1,fps={config.FPS},settb=1/{config.FPS}"
    chains = ";".join(f"[{i}:v]{scale}[v{i}]" for i in range(n))
    burn = f",subtitles={subs}" if subs else ""
    graph = (chains + ";" + transition_graph([f"v{i}" for i in range(n)], lengths, transitions)
             + f";[vcat]null{burn},format=yuv420p[v]")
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
