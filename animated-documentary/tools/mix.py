"""Level-locked mix: narration untouched, optional music bed set to a fixed gated-RMS offset below it.

  python tools/mix.py voice.wav --out work/mix.wav [--music music.wav --music-db -20] [--report work/mix.json]

- The voice samples are only resampled to 48 kHz stereo (no EQ, compression, ducking or gain).
- Music gets ONE static gain so its gated RMS sits `--music-db` below the voice's gated RMS (default -20 dB:
  clearly under the narration). There are no SFX in this pipeline.
- Output is float WAV (no clipping); finish.py applies the single loudness gain + peak limiter.
"""
import argparse, json, subprocess
import numpy as np
import soundfile as sf

SR = 48000


def load(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "2", "-ar", str(SR), "-af", "aresample=resampler=soxr",
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def gated_rms_db(y, block=0.4, rel_gate=-20.0, abs_gate=-60.0):
    """RMS over 400 ms blocks, ignoring silence (absolute -60 dBFS gate, then relative -20 dB gate)."""
    m = y.mean(1) if y.ndim == 2 else y
    n = int(block * SR)
    blocks = m[: len(m) // n * n].reshape(-1, n)
    p = (blocks ** 2).mean(1) + 1e-12
    db = 10 * np.log10(p)
    keep = db > abs_gate
    if not keep.any():
        return -120.0
    g = 10 * np.log10(p[keep].mean())
    keep2 = keep & (db > g + rel_gate)
    return float(10 * np.log10(p[keep2].mean()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("voice"); ap.add_argument("--out", required=True)
    ap.add_argument("--music"); ap.add_argument("--music-db", type=float, default=-20.0)
    ap.add_argument("--report")
    a = ap.parse_args()
    v = load(a.voice)
    vdb = gated_rms_db(v)
    rep = {"voice_gated_rms_db": round(vdb, 2), "voice_gain_db": 0.0, "sfx": None}
    y = v.copy()
    if a.music:
        m = load(a.music)
        if len(m) < len(v):
            m = np.concatenate([m, np.zeros((len(v) - len(m), 2), np.float32)])
        m = m[: len(v)]
        mdb = gated_rms_db(m)
        g = vdb + a.music_db - mdb
        m *= 10 ** (g / 20)
        y = y + m
        rep.update({"music_gain_db": round(float(g), 2), "music_gated_rms_db": round(gated_rms_db(m), 2),
                    "music_vs_voice_db": round(gated_rms_db(m) - vdb, 2)})
    sf.write(a.out, y, SR, subtype="FLOAT")
    rep.update({"out": a.out, "seconds": round(len(y) / SR, 3), "peak_dbfs": round(float(20 * np.log10(np.abs(y).max() + 1e-12)), 2)})
    if a.report:
        json.dump(rep, open(a.report, "w"), indent=1)
    print(json.dumps(rep, indent=1))
    if a.music:
        assert abs(rep["music_vs_voice_db"] - a.music_db) < 0.25, "music level lock failed"


if __name__ == "__main__":
    main()
