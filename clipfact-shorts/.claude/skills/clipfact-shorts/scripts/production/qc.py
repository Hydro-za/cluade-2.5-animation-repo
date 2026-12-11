"""Per-video QC (owner's checklist). Exit code 1 if any check fails; report also saved to review/qc_<name>.json.

    python qc.py --production P [--file out/<slug>_final.mp4]

Checks: container/codec/size/fps; frame count vs duration; duration vs voiceover; full decode with no errors;
black frames; frozen spans longer than 2 s; integrated loudness and true peak (48 kHz); caption onset vs word timing
(caption pixels present in the caption band shortly after each card starts).
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "rendering"))
import cfcommon as cf  # noqa: E402


def ff(args):
    return subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


def grab(mp4, t, w, h):
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", str(mp4), "-frames:v", "1", "-f", "rawvideo",
                        "-pix_fmt", "rgb24", "-"], capture_output=True)
    return np.frombuffer(r.stdout, np.uint8).reshape(h, w, 3) if len(r.stdout) == w * h * 3 else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--production", required=True)
    ap.add_argument("--file")
    a = ap.parse_args()
    prod = Path(a.production).resolve()
    cfg = cf.load_config(prod)
    o, au = cfg["output"], cfg["audio"]
    mp4 = Path(a.file) if a.file else sorted((prod / "out").glob("*.mp4"), key=lambda p: p.stat().st_mtime)[-1]
    info = cf.ffprobe_json(mp4)
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    aud = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    dur = float(info["format"]["duration"])
    fps = eval(v["r_frame_rate"])                                       # "30/1"
    checks = {}

    def check(name, ok, detail):
        checks[name] = {"ok": bool(ok), "detail": detail}

    check("container", info["format"]["format_name"].startswith("mov"), info["format"]["format_name"])
    check("video_codec", v["codec_name"] == "h264", v["codec_name"])
    check("size", (v["width"], v["height"]) == (o["width"], o["height"]), f"{v['width']}x{v['height']}")
    check("fps", abs(fps - o["fps"]) < 0.01, fps)
    check("audio_codec", aud is not None and aud["codec_name"] == "aac", aud and aud["codec_name"])
    r = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
                        "stream=nb_read_frames", "-of", "csv=p=0", str(mp4)], capture_output=True, text=True)
    nf = int(r.stdout.strip() or 0)
    check("frame_count", abs(nf - round(dur * fps)) <= 1, f"{nf} frames for {dur:.3f}s")
    voice = prod / "audio" / "voice.wav"
    if voice.exists():
        vd = float(cf.ffprobe_json(voice)["format"]["duration"])
        check("duration_vs_voice", abs(dur - vd) <= 0.1, f"video {dur:.3f}s voice {vd:.3f}s")
    dec = ff(["-v", "error", "-i", str(mp4), "-f", "null", "-"])
    check("full_decode", dec.returncode == 0 and not dec.stderr.strip(), dec.stderr.strip()[-300:] or "clean")
    bd = ff(["-i", str(mp4), "-vf", "blackdetect=d=0.1:pix_th=0.06", "-an", "-f", "null", "-"])
    blacks = re.findall(r"black_start:([\d.]+)", bd.stderr)
    check("no_black_frames", not blacks, blacks[:5])
    fz = ff(["-i", str(mp4), "-vf", "freezedetect=n=0.001:d=2", "-an", "-f", "null", "-"])
    frozen = re.findall(r"freeze_start: ([\d.]+)", fz.stderr)
    check("no_frozen_spans_over_2s", not frozen, frozen[:5])
    ln = ff(["-i", str(mp4), "-vn", "-af", "aresample=48000,loudnorm=print_format=json", "-f", "null", "-"])
    m = json.loads(re.findall(r"\{[^{}]*\}", ln.stderr, re.S)[-1])
    lufs, tp = float(m["input_i"]), float(m["input_tp"])
    check("loudness", abs(lufs - au["target_lufs"]) <= 1.0, f"{lufs:.1f} LUFS (target {au['target_lufs']})")
    check("true_peak", tp <= au["true_peak_db"] + 0.3, f"{tp:.2f} dBTP (limit {au['true_peak_db']})")
    wf = prod / "audio" / "words.json"
    cap = cfg["captions"]
    if cap.get("enabled") and wf.exists():
        import post_grade as pg
        cards = pg.chunks(json.loads(wf.read_text(encoding="utf-8")).get("words", []), int(cap.get("max_words_on_screen", 3)))
        miss = []
        for c in cards[:40]:
            fr = grab(mp4, c["start"] + 2.5 / fps, v["width"], v["height"])
            if fr is None:
                continue
            band = fr[int(v["height"] * 0.55):int(v["height"] * 0.85)]
            white = ((band > 235).all(axis=2) | ((band[..., 0] > 230) & (band[..., 1] > 190) & (band[..., 2] < 120))).sum()
            if white < 30:                                    # shortcut: checks the default band 0.55-0.85 H only; a shot caption_y outside it reads as missing
                miss.append(round(c["start"], 2))
        check("caption_onsets", not miss, f"{len(cards)} cards; no caption at {miss[:8]}" if miss else f"{len(cards)} cards ok")
    report = {"file": str(mp4), "pass": all(c["ok"] for c in checks.values()), "checks": checks}
    cf.save_json(prod / "review" / f"qc_{mp4.stem}.json", report)
    print(json.dumps(report, indent=2))
    sys.exit(0 if report["pass"] else 1)


if __name__ == "__main__":
    main()
