"""Fallback narration with Kokoro (kokoro-onnx). The user's own voiceover always wins; use this only when there is none.

  python tools/tts.py script.txt voice.wav [--voice bm_george] [--speed 0.95]

Models: ~/.cache/kokoro/kokoro-v1.0.onnx + voices-v1.0.bin (downloaded on first use from the kokoro-onnx GitHub release).
Paragraphs are synthesised separately and joined with 0.55 s of silence; sentences inside a paragraph get Kokoro's own
pauses. Output is 24 kHz mono WAV, untouched (no EQ, no compression; only finish.py applies one linear gain).
"""
import argparse, re, sys, urllib.request
from pathlib import Path
import numpy as np
import soundfile as sf

CACHE = Path.home() / ".cache" / "kokoro"
URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"


def ensure_models():
    CACHE.mkdir(parents=True, exist_ok=True)
    for f in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):
        p = CACHE / f
        if not p.exists() or p.stat().st_size < 1_000_000:
            print("downloading", f, file=sys.stderr)
            urllib.request.urlretrieve(URL + f, p)
    return CACHE / "kokoro-v1.0.onnx", CACHE / "voices-v1.0.bin"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script"); ap.add_argument("out")
    ap.add_argument("--voice", default="bm_george"); ap.add_argument("--speed", type=float, default=0.95)
    ap.add_argument("--para_gap", type=float, default=0.55)
    a = ap.parse_args()
    from kokoro_onnx import Kokoro
    model, voices = ensure_models()
    k = Kokoro(str(model), str(voices))
    text = Path(a.script).read_text(encoding="utf-8")
    paras = [re.sub(r"\s+", " ", p).strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    chunks, sr = [], 24000
    for i, p in enumerate(paras):
        audio, sr = k.create(p, voice=a.voice, speed=a.speed, lang="en-gb" if a.voice.startswith("b") else "en-us")
        chunks.append(np.asarray(audio, np.float32))
        if i < len(paras) - 1:
            chunks.append(np.zeros(int(a.para_gap * sr), np.float32))
    y = np.concatenate([np.zeros(int(0.35 * sr), np.float32)] + chunks + [np.zeros(int(0.6 * sr), np.float32)])
    sf.write(a.out, y, sr, subtype="PCM_16")
    print(f"{a.out}: {len(y) / sr:.2f} s, {len(paras)} paragraphs, voice {a.voice}")


if __name__ == "__main__":
    main()
