"""Automated delivery QA: metadata, frame count, black frames, frozen stretches, audio."""
import json
import re
import shutil
import subprocess
from pathlib import Path

from .. import config


def probe(path):
    p = subprocess.run([shutil.which("ffprobe"), "-v", "error", "-count_frames", "-show_streams", "-show_format",
                        "-of", "json", str(path)], capture_output=True, text=True, check=True)
    return json.loads(p.stdout)


def _filter_log(path, vf):
    p = subprocess.run([shutil.which("ffmpeg"), "-hide_banner", "-nostats", "-i", str(path), "-vf", vf, "-an",
                        "-f", "null", "-"], capture_output=True, text=True)
    return p.stderr


def check(path, expected_frames=None, expect_audio=False, preview=False):
    """Returns {'checks': [...], 'critical_failures': n}. Each check: name, ok, detail, critical."""
    path = Path(path)
    res = []

    def add(name, ok, detail, critical=True):
        res.append({"name": name, "ok": bool(ok), "detail": detail, "critical": critical})

    add("file exists and non-empty", path.is_file() and path.stat().st_size > 0,
        f"{path.stat().st_size if path.is_file() else 0} bytes")
    if not res[-1]["ok"]:
        return {"file": str(path), "checks": res, "critical_failures": 1}
    info = probe(path)
    v = [s for s in info["streams"] if s["codec_type"] == "video"]
    a = [s for s in info["streams"] if s["codec_type"] == "audio"]
    add("video stream present", v, f"{len(v)} video stream(s)")
    if v:
        v = v[0]
        add("codec h264 / yuv420p", v["codec_name"] == "h264" and v.get("pix_fmt") == "yuv420p",
            f"{v['codec_name']} {v.get('pix_fmt')}")
        add("1080x1920", (v["width"], v["height"]) == (config.WIDTH, config.HEIGHT), f"{v['width']}x{v['height']}")
        num, den = map(int, v["r_frame_rate"].split("/"))
        add("30 fps", abs(num / den - config.FPS) < 1e-3, v["r_frame_rate"])
        nf = int(v.get("nb_read_frames", 0))
        if expected_frames is not None:
            add("frame count", nf == expected_frames, f"{nf} frames, expected {expected_frames}")
        dur = float(info["format"]["duration"])
        add("duration", expected_frames is None or abs(dur - expected_frames / config.FPS) < 1.5 / config.FPS,
            f"{dur:.3f} s")
    add("audio stream", bool(a) == expect_audio,
        f"{len(a)} audio stream(s), expected {'narration' if expect_audio else 'none (visual prototype)'}")
    if a:
        r = subprocess.run([shutil.which("ffmpeg"), "-hide_banner", "-nostats", "-i", str(path), "-vn", "-af",
                            "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True)
        lufs = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)[-1])
        peak = float(re.findall(r"Peak:\s+(-?[\d.inf]+) dBFS", r.stderr)[-1])
        add("narration loudness -14 LUFS (+/-1)", abs(lufs + 14) <= 1.0, f"{lufs:.1f} LUFS integrated")
        add("true peak <= -1 dBTP", peak <= -1.0, f"{peak:.1f} dBTP")
        adur = float(a[0].get("duration", 0) or 0)
        add("audio length matches picture", abs(adur - float(info["format"]["duration"])) < 0.25,
            f"audio {adur:.2f} s", critical=False)
    log = _filter_log(path, "blackdetect=d=0.1:pix_th=0.06")
    blacks = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", log)
    add("no black frames", not blacks, f"black ranges: {blacks}" if blacks else "none")
    log = _filter_log(path, "freezedetect=n=0.0008:d=1.5")
    frozen = re.findall(r"freeze_start: ([\d.]+)", log)
    add("no frozen stretches > 1.5 s (dead air)", not frozen, f"starts at {frozen}" if frozen else "none",
        critical=False)
    if preview:
        add("render profile", False, "PREVIEW render upscaled to 1080x1920: not a final-quality delivery",
            critical=False)
    crit = sum(1 for r in res if r["critical"] and not r["ok"])
    return {"file": str(path), "checks": res, "critical_failures": crit}


def report_md(rep):
    lines = [f"# QA report: {Path(rep['file']).name}", ""]
    for r in rep["checks"]:
        mark = "PASS" if r["ok"] else ("FAIL" if r["critical"] else "NOTE")
        lines.append(f"- **{mark}** {r['name']}: {r['detail']}")
    lines += ["", f"Critical failures: {rep['critical_failures']}"]
    return "\n".join(lines) + "\n"
