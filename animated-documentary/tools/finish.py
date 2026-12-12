"""Finish: one linear gain to the loudness target, a peak limiter (-1.5 dBFS sample peak, so true peak stays under -1), the single delivery encode, then QA.

  python tools/finish.py out/picture.mp4 work/mix.wav out/final.mp4 [--lufs -14] [--title "..."] [--storyboard SB.json]

Loudness is measured on the mix (ffmpeg ebur128), the gain is computed once, and applied as volume=<dB> followed by
alimiter (limit -1.5 dBFS sample peak; it only acts on peaks above that). Video: H.264 CRF 17, yuv420p, AAC 192k 48 kHz.
"""
import argparse, json, re, subprocess, sys
from pathlib import Path


def loudness(path, af=None):
    cmd = ["ffmpeg", "-hide_banner", "-nostats", "-i", str(path)]
    if af:
        cmd += ["-af", af + ",ebur128=peak=true"]
    else:
        cmd += ["-af", "ebur128=peak=true"]
    cmd += ["-vn", "-f", "null", "-"]
    err = subprocess.run(cmd, capture_output=True, text=True).stderr
    summ = err[err.rfind("Summary:"):]
    I = float(re.search(r"I:\s+(-?[\d.]+) LUFS", summ).group(1))
    tp = re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", summ)
    return I, float(tp.group(1)) if tp and tp.group(1) != "-inf" else -120.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("picture"); ap.add_argument("mix"); ap.add_argument("out")
    ap.add_argument("--lufs", type=float, default=-14.0); ap.add_argument("--title", default="")
    ap.add_argument("--storyboard"); ap.add_argument("--no-qa", action="store_true")
    ap.add_argument("--crf", type=int, default=17); ap.add_argument("--preset", default="slow")  # medium/fast for long videos on few cores
    a = ap.parse_args()
    I0, tp0 = loudness(a.mix)
    gain = a.lufs - I0
    # apad: the audio track runs exactly as long as the picture (silence after the narration ends)
    # limit -1.5 dBFS sample peak: AAC + true-peak metering adds up to ~0.5 dB on sharp voices, QA wants <= -1 true peak
    af = f"volume={gain:.2f}dB,alimiter=limit=0.841:level=false:attack=5:release=60,apad"
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", a.picture]))
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", a.picture, "-i", a.mix, "-map", "0:v:0", "-map", "1:a:0",
           "-af", af, "-c:v", "libx264", "-crf", str(a.crf), "-preset", a.preset, "-pix_fmt", "yuv420p", "-movflags", "+faststart",
           "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", f"{dur:.3f}"]
    if a.title:
        cmd += ["-metadata", f"title={a.title}"]
    cmd += [a.out]
    subprocess.run(cmd, check=True)
    I1, tp1 = loudness(a.out)
    rep = {"mix_lufs": I0, "mix_peak_dbfs": tp0, "gain_db": round(gain, 2), "final_lufs": I1, "final_peak_dbfs": tp1,
           "target_lufs": a.lufs, "out": a.out}
    Path(a.out).with_suffix(".finish.json").write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep, indent=1))
    if not a.no_qa and a.storyboard:
        sys.exit(subprocess.call([sys.executable, str(Path(__file__).with_name("qa.py")), a.out, "--storyboard", a.storyboard]))


if __name__ == "__main__":
    main()
