"""Turn a production folder into the finished Short: render every shot, grade, cut (dissolves), caption, mix, encode.

    python make_short.py --production productions/<slug> [--profile preview|final|final_lowmem] [--engine auto]
                         [--stage all|render|grade|edit|mix] [--shots s01,s02]

Inputs (productions/<slug>/):
  shots/*.json        shot specs, cut in filename order. Extra keys read here: "transition" (how this shot comes in:
                      "dissolve" default, "whip", "cut"), "dissolve_in" (overlap frames; refs: dissolve 6-8, whip 6),
                      "caption_y" (caption height fraction for this shot, to keep words off the characters)
  audio/voice.wav     voiceover (required for mix)          audio/words.json  word timings (captions, lip-sync)
  audio/music.wav     optional music bed, ducked under the voice
Outputs: renders/<profile>/<shot>/ (raw) -> <shot>_graded/ -> edit/<profile>/frames/ -> out/<slug>_<profile>.mp4
Every stage resumes: finished frames are skipped, so a crash or a new session continues where it stopped.
The video is padded (last frame held) or trimmed to the voiceover length: duration always matches the voice.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "lib"))
sys.path.insert(0, str(HERE.parent / "rendering"))
import cfcommon as cf  # noqa: E402
import post_grade as pg  # noqa: E402


def timeline(shot_files, fps):
    """Shot start frames on the final timeline; a dissolve overlaps the previous shot's tail."""
    out, cursor = [], 0
    for f in shot_files:
        s = json.loads(f.read_text(encoding="utf-8"))
        f0, f1 = s.get("frames", [0, 95])
        n = f1 - f0 + 1
        tr = s.get("transition", "dissolve")
        dis = 0 if tr == "cut" else int(s.get("dissolve_in", 6 if tr == "whip" else 7))   # refs: mostly 6-8 f dissolves
        dis = min(dis, n // 2) if out else 0
        start = cursor - dis
        out.append({"id": s["id"], "file": f, "n": n, "start": start, "dissolve": dis, "t0": start / fps,
                    "caption_y": s.get("caption_y"), "transition": tr})
        cursor = start + n
    return out, cursor


def whip(im: Image.Image, s: float, direction: int) -> Image.Image:
    """Whip-pan smear: horizontal box blur up to 14 % of the width plus a shift, s in 0..1."""
    if s <= 0:
        return im
    a = np.asarray(im, dtype=np.float32)
    w = a.shape[1]
    r = max(1, int(w * 0.14 * s))
    c = np.cumsum(np.pad(a, ((0, 0), (r + 1, r), (0, 0)), mode="edge"), axis=1)
    a = (c[:, 2 * r + 1:] - c[:, :-2 * r - 1]) / (2 * r + 1)
    a = np.roll(a, int(direction * w * 0.25 * s * s), axis=1)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def render(prod, shots, profile, engine, cfg, log):
    script = HERE.parent / "blender" / "build_shot.py"
    for sh in shots:
        raw = prod / "renders" / ("preview" if profile == "preview" else "final") / sh["id"]
        if raw.is_dir() and len(list(raw.glob("[0-9][0-9][0-9][0-9].png"))) >= sh["n"]:
            continue
        cmd = cf.blender_cmd(script, ["--spec", sh["file"], "--production", prod, "--profile", profile, "--engine", engine,
                                      "--render", "--t0", f"{sh['t0']:.4f}"], cfg)
        r = cf.run(cmd, log)
        res = [ln for ln in r.stdout.splitlines() if ln.startswith("CF_RESULT ")]
        log.info("rendered %s %s", sh["id"], res[-1][10:] if res else "")


def grade(prod, shots, profile, cfg):
    for sh in shots:
        g = {**cfg["look"]["grade"], **json.loads(sh["file"].read_text(encoding="utf-8")).get("grade", {})}
        raw = prod / "renders" / ("preview" if profile == "preview" else "final") / sh["id"]
        out = raw.with_name(raw.name + "_graded")
        out.mkdir(parents=True, exist_ok=True)
        for p in sorted(raw.glob("[0-9][0-9][0-9][0-9].png")):
            if not (out / p.name).exists():
                pg.grade(Image.open(p), g).save(out / p.name)


def edit(prod, shots, total, profile, cfg, voice_s):
    """Final frames: dissolves blended, captions drawn on the global timeline, padded/trimmed to the voice."""
    fps, cap = cfg["output"]["fps"], cfg["captions"]
    n_out = int(round(voice_s * fps)) if voice_s else total
    out = prod / "edit" / profile / "frames"
    out.mkdir(parents=True, exist_ok=True)
    cards, font = [], None
    wf = prod / "audio" / "words.json"
    if cap.get("enabled") and wf.exists():
        cards = pg.chunks(json.loads(wf.read_text(encoding="utf-8")).get("words", []), int(cap.get("max_words_on_screen", 3)))
        font = pg.find_font(cap.get("font_file"), prod)
    gdir = {sh["id"]: prod / "renders" / ("preview" if profile == "preview" else "final") / f"{sh['id']}_graded" for sh in shots}

    def frame_of(sh, k):
        k = max(0, min(sh["n"] - 1, k))
        return Image.open(gdir[sh["id"]] / f"{k:04d}.png").convert("RGB")

    for F in range(n_out):
        dst = out / f"{F:05d}.png"
        if dst.exists():
            continue
        Fc = min(F, total - 1)                                        # past the last shot: hold its last frame
        live = [sh for sh in shots if sh["start"] <= Fc < sh["start"] + sh["n"]]
        cur = live[-1]
        im = frame_of(cur, Fc - cur["start"])
        if len(live) > 1 and cur["dissolve"]:
            prev = live[-2]
            u = min(1.0, (Fc - cur["start"] + 1) / (cur["dissolve"] + 1))
            if cur["transition"] == "whip":                            # smear out, cut at peak blur, smear in
                im = whip(frame_of(prev, Fc - prev["start"]), u / 0.5, -1) if u < 0.5 else whip(im, (1 - u) / 0.5, 1)
            else:
                im = Image.blend(frame_of(prev, Fc - prev["start"]), im, u)
        t = F / fps
        card = next((c for c in cards if c["start"] <= t < c["end"]), None)
        if card:
            im = pg.draw_caption(im, card, cap, font, t, cur["caption_y"])
        im.save(dst)
    return out, n_out


def audio_graph(cfg, v: int, m: int | None) -> str:
    """Filter graph from voice input v (+ music input m, ducked under the voice) to a mono-safe mix labelled [pre]."""
    a = cfg["audio"]
    # voice compressor first: tames peaks so -14 LUFS fits under the -2 dBTP ceiling (raw TTS is peaky)
    comp = "acompressor=threshold=-20dB:ratio=3:attack=5:release=120:makeup=2"
    if m is None:
        return f"[{v}:a]aresample=48000,{comp}[pre]"
    return (f"[{v}:a]aresample=48000,{comp},asplit=2[v1][v2];[{m}:a]aresample=48000,volume={a['music_db_under_voice']}dB[mu];"
            f"[mu][v2]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=300[md];"
            f"[v1][md]amix=inputs=2:duration=first:normalize=0[pre]")


def loudnorm(cfg, src_args, music: bool) -> str:
    """Two-pass EBU R128 loudnorm to the configured LUFS / true peak, measured at 48 kHz. Returns the 2nd-pass filter."""
    a = cfg["audio"]
    base = f"loudnorm=I={a['target_lufs']}:TP={a['true_peak_db']}:LRA=11"
    g = audio_graph(cfg, 0, 1 if music else None) + f";[pre]{base}:print_format=json[o]"
    r = cf.run(["ffmpeg", "-hide_banner", "-nostats", *src_args, "-filter_complex", g, "-map", "[o]", "-f", "null", "-"])
    mm = json.loads(re.findall(r"\{[^{}]*\}", r.stderr, re.S)[-1])
    return (f"{base}:measured_I={mm['input_i']}:measured_TP={mm['input_tp']}:measured_LRA={mm['input_lra']}"
            f":measured_thresh={mm['input_thresh']}:offset={mm['target_offset']}:linear=true")


def mix_and_encode(prod, frames, n_out, profile, cfg, log):
    o, fps = cfg["output"], cfg["output"]["fps"]
    voice, music = prod / "audio" / "voice.wav", prod / "audio" / "music.wav"
    out = prod / "out" / f"{prod.name}_{profile}.mp4"
    out.parent.mkdir(parents=True, exist_ok=True)
    has_m = music.exists()
    asrc = ["-i", str(voice)] + (["-stream_loop", "-1", "-i", str(music)] if has_m else [])
    ln = loudnorm(cfg, asrc, has_m)
    scale = f"scale={o['width']}:{o['height']}:flags=lanczos"      # previews are upscaled: the file is always 1080x1920
    graph = f"[0:v]{scale}[v];" + audio_graph(cfg, 1, 2 if has_m else None) + f";[pre]{ln},aresample=48000[a]"
    cmd = ["ffmpeg", "-y", "-hide_banner", "-framerate", str(fps), "-i", str(frames / "%05d.png"), *asrc,
           "-filter_complex", graph, "-map", "[v]", "-map", "[a]", "-frames:v", str(n_out),
           "-c:v", o["video_codec"], "-crf", str(o["crf"]), "-preset", o["preset"] if profile != "preview" else "medium",
           "-pix_fmt", o["pix_fmt"], "-r", str(fps), "-c:a", o["audio_codec"], "-b:a", o["audio_bitrate"],
           "-ar", str(o["audio_rate"]), "-t", f"{n_out / fps:.3f}", "-movflags", "+faststart", str(out)]
    cf.run(cmd, log)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--production", required=True)
    ap.add_argument("--profile", default="preview")
    ap.add_argument("--engine", default="auto")
    ap.add_argument("--stage", default="all", choices=["all", "render", "grade", "edit", "mix"])
    ap.add_argument("--shots", help="comma list: only these shots (render/grade)")
    a = ap.parse_args()
    prod = Path(a.production).resolve()
    cfg = cf.load_config(prod)
    log = cf.logger(prod, "make_short")
    fps = cfg["output"]["fps"]
    files = sorted((prod / "shots").glob("*.json"))
    if not files:
        sys.exit(f"no shots in {prod / 'shots'}")
    shots, total = timeline(files, fps)
    sel = [s for s in shots if not a.shots or s["id"] in a.shots.split(",")]
    voice = prod / "audio" / "voice.wav"
    voice_s = float(cf.ffprobe_json(voice)["format"]["duration"]) if voice.exists() else None
    st = a.stage
    if st in ("all", "render"):
        render(prod, sel, a.profile, a.engine, cfg, log); cf.stage_state(prod, "render", "done", profile=a.profile)
    if st in ("all", "grade"):
        grade(prod, sel, a.profile, cfg); cf.stage_state(prod, "grade", "done", profile=a.profile)
    frames, n_out = prod / "edit" / a.profile / "frames", int(round(voice_s * fps)) if voice_s else total
    if st in ("all", "edit"):
        frames, n_out = edit(prod, shots, total, a.profile, cfg, voice_s); cf.stage_state(prod, "edit", "done", frames=n_out)
    result = {"shots": len(shots), "timeline_frames": total, "output_frames": n_out, "voice_s": voice_s}
    if st in ("all", "mix"):
        if not voice.exists():
            sys.exit("audio/voice.wav missing: run scripts/production/voice.py or add the owner's voiceover")
        out = mix_and_encode(prod, frames, n_out, a.profile, cfg, log)
        cf.stage_state(prod, "encode", "done", file=str(out))
        result["mp4"] = str(out)
    print("CF_RESULT " + json.dumps(result))


if __name__ == "__main__":
    main()
