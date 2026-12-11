"""Voiceover + word timings for a production: audio/voice.wav (48 kHz) and audio/words.json.

    python voice.py --production P --script script.txt     ElevenLabs TTS with timestamps (needs ELEVENLABS_API_KEY
                                                             and audio.elevenlabs_voice_id in production.yaml)
    python voice.py --production P --estimate --script s.txt  owner's own audio/voice.wav: word times estimated from the
                                                             text spread over the audio (marked "estimated": true; check
                                                             captions by eye, or replace with real alignment)
The narration text is used exactly as given: never rewritten. Mark keywords for yellow captions with *stars*.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
import cfcommon as cf  # noqa: E402


def parse(text):
    """Words with keyword flags: '*gold*' -> {"word": "gold", "hl": true}. Punctuation stays on the word."""
    out = []
    for tok in text.split():
        hl = tok.startswith("*") or tok.rstrip(".,!?;:").endswith("*")
        out.append({"word": tok.replace("*", ""), "hl": hl})
    return out


def from_alignment(words, al):
    """Map ElevenLabs character timings onto the words (spaces split words)."""
    chars, st, en = al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]
    spans, cur = [], None
    for c, s, e in zip(chars, st, en):
        if c.isspace():
            if cur:
                spans.append(cur); cur = None
        else:
            cur = [cur[0], e] if cur else [s, e]
    if cur:
        spans.append(cur)
    if len(spans) != len(words):
        raise SystemExit(f"alignment gave {len(spans)} words, script has {len(words)}")
    return [dict(w, start=round(a, 3), end=round(b, 3)) for w, (a, b) in zip(words, spans)]


def estimate(words, dur, lead=0.15, tail=0.25):
    """Spread words over the audio by letter count (+ pauses after punctuation). Rough: flagged as estimated."""
    wt = [len(re.sub(r"\W", "", w["word"])) + 2 + (4 if w["word"][-1:] in ".!?" else 2 if w["word"][-1:] in ",;:" else 0)
          for w in words]
    span, t, out = max(0.1, dur - lead - tail), lead, []
    for w, k in zip(words, wt):
        d = span * k / sum(wt)
        out.append(dict(w, start=round(t, 3), end=round(t + d * 0.85, 3)))
        t += d
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--production", required=True)
    ap.add_argument("--script", required=True, help="narration text file")
    ap.add_argument("--estimate", action="store_true", help="use the existing audio/voice.wav, estimate word times")
    a = ap.parse_args()
    prod = Path(a.production).resolve()
    cfg = cf.load_config(prod)
    words = parse(Path(a.script).read_text(encoding="utf-8"))
    audio = prod / "audio"
    audio.mkdir(parents=True, exist_ok=True)
    wav = audio / "voice.wav"
    if a.estimate:
        if not wav.exists():
            sys.exit(f"{wav} missing: add the owner's voiceover first")
        timed, est = estimate(words, float(cf.ffprobe_json(wav)["format"]["duration"])), True
    else:
        key, vid = os.environ.get("ELEVENLABS_API_KEY"), cfg["audio"].get("elevenlabs_voice_id")
        if not key or not vid:
            sys.exit("set ELEVENLABS_API_KEY (environment, never a file in git) and audio.elevenlabs_voice_id, or use --estimate")
        body = json.dumps({"text": " ".join(w["word"] for w in words), "model_id": cfg["audio"]["elevenlabs_model"]}).encode()
        req = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{vid}/with-timestamps", body,
                                     {"xi-api-key": key, "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=300) as r:
            res = json.loads(r.read())
        mp3 = audio / "voice_tts.mp3"
        mp3.write_bytes(base64.b64decode(res["audio_base64"]))
        cf.run(["ffmpeg", "-y", "-i", mp3, "-ar", "48000", "-ac", "1", wav])
        timed, est = from_alignment(words, res["alignment"]), False
    cf.save_json(audio / "words.json", {"words": timed, "estimated": est})
    print(json.dumps({"ok": True, "words": len(timed), "estimated": est, "voice": str(wav)}))


if __name__ == "__main__":
    main()
