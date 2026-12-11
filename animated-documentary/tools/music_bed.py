"""Optional synthesized music bed: soft pads + a gentle plucked arpeggio. No percussion hits, no sound effects.

  python tools/music_bed.py out.wav --seconds 80 [--mood mystery|light|tense] [--seed 1]

Deterministic (seeded). mix.py sets its level relative to the narration, so absolute level here does not matter.
"""
import argparse
import numpy as np
import soundfile as sf

SR = 48000
MOODS = {  # chord roots (semitones from A2) and chord types, 4 beats each
    "mystery": ([5, 1, 8, 3], ["m", "M", "M", "M"], 76),   # Dm Bb F C
    "light":   ([3, 10, 0, 8], ["M", "M", "m", "M"], 92),  # C G Am F
    "tense":   ([0, 0, 3, 2], ["m", "m", "M", "m"], 70),   # Am Am C Bm-ish
}


def note(f, dur, kind, sr=SR):
    t = np.arange(int(dur * sr)) / sr
    if kind == "pad":
        w = sum(np.sin(2 * np.pi * f * k * t + k) / k ** 1.6 for k in (1, 2, 3))
        w += 0.5 * np.sin(2 * np.pi * f * 1.003 * t)  # slow chorus beat
        env = np.minimum(1, t / 0.9) * np.minimum(1, (dur - t) / 0.9)
    else:  # soft pluck (Karplus-Strong-ish via decaying harmonics)
        w = sum(np.sin(2 * np.pi * f * k * t) * np.exp(-t * (3 + 2.5 * k)) / k for k in (1, 2, 3, 4))
        env = np.minimum(1, t / 0.004)
    return (w * env).astype(np.float32)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out"); ap.add_argument("--seconds", type=float, required=True)
    ap.add_argument("--mood", default="mystery", choices=list(MOODS)); ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    roots, kinds, bpm = MOODS[a.mood]
    rng = np.random.default_rng(a.seed)
    beat = 60 / bpm
    n = int((a.seconds + 2) * SR)
    y = np.zeros((n, 2), np.float32)
    t0, ci = 0.0, 0
    while t0 < a.seconds + 1:
        r = roots[ci % 4]; third = 3 if kinds[ci % 4] == "m" else 4
        base = 110 * 2 ** (r / 12)
        chord = [base, base * 2 ** (third / 12), base * 2 ** (7 / 12), base * 2]
        bar = 4 * beat
        for k, f in enumerate(chord):
            s = note(f / 2 if k == 0 else f, bar + 1.0, "pad") * (0.16 if k else 0.22)
            i = int(t0 * SR); j = min(n, i + len(s))
            pan = 0.5 + 0.3 * (k - 1.5) / 1.5
            y[i:j, 0] += s[:j - i] * (1 - pan); y[i:j, 1] += s[:j - i] * pan
        for b in range(8):  # eighth-note arpeggio, sparse and soft
            if rng.uniform() < 0.25:
                continue
            f = chord[[0, 1, 2, 3, 2, 1, 2, 3][b]] * 2
            s = note(f, 1.2, "pluck") * 0.10
            i = int((t0 + b * beat / 2) * SR); j = min(n, i + len(s))
            if i < n:
                pan = rng.uniform(0.3, 0.7)
                y[i:j, 0] += s[:j - i] * (1 - pan); y[i:j, 1] += s[:j - i] * pan
        t0 += bar; ci += 1
    y = y[:int(a.seconds * SR)]
    fade = np.ones(len(y), np.float32)
    fi, fo = int(1.5 * SR), int(3.0 * SR)
    fade[:fi] = np.linspace(0, 1, fi); fade[-fo:] = np.linspace(1, 0, fo)
    y *= fade[:, None]
    y /= max(1e-6, np.abs(y).max()) / 0.5
    sf.write(a.out, y, SR, subtype="FLOAT")
    print(f"{a.out}: {len(y) / SR:.2f} s, mood {a.mood}, {bpm} bpm")


if __name__ == "__main__":
    main()
