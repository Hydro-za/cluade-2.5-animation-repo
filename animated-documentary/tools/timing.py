"""Word timings for the narration -> words.json (drives storyboard anchors, captions and lip-flap).

  python tools/timing.py voice.wav script.txt --out work [--model small]

1. faster-whisper word timestamps (if installed), then the recognised words are aligned to the script's words with
   difflib so the script's spelling/punctuation is kept and every script word gets a time (unmatched words are
   interpolated between matched neighbours).
2. Fallback without ASR: energy-based speech segments; script words are spread over speech time by syllable weight,
   paragraph breaks snapped to the longest pauses.

Output: work/words.json = {"duration": s, "words": [{"i", "w", "start", "end", "para", "sent"}], "paras": [[start,end]...]}
Never edits or re-times the audio itself.
"""
import argparse, difflib, json, re, subprocess
from pathlib import Path
import numpy as np


def script_words(text):
    out = []
    for pi, para in enumerate(p for p in re.split(r"\n\s*\n", text) if p.strip()):
        sent = 0
        for tok in para.split():
            out.append({"w": tok, "para": pi, "sent": sent})
            if re.search(r"[.!?][\"')\]]*$", tok):
                sent += 1
    return out


def norm(w):
    return re.sub(r"[^a-z0-9]", "", w.lower().replace("é", "e").replace("ô", "o"))


def load_audio(path, sr=16000):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32), sr


def syllables(w):
    return max(1, len(re.findall(r"[aeiouy]+", w.lower())))


def asr_words(y16k, model):
    from faster_whisper import WhisperModel
    m = WhisperModel(model, device="cpu", compute_type="int8")
    # pass samples (decoded by ffmpeg) instead of a path: avoids PyAV version clashes
    segs, _ = m.transcribe(y16k, word_timestamps=True, language="en", vad_filter=False, beam_size=5)
    return [{"w": w.word.strip(), "start": w.start, "end": w.end} for s in segs for w in s.words]


def align(sw, aw):
    a = [norm(x["w"]) for x in sw]; b = [norm(x["w"]) for x in aw]
    sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    times = [None] * len(sw)
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            times[blk.a + k] = (aw[blk.b + k]["start"], aw[blk.b + k]["end"])
    # numbers written as words may be recognised as digits: fill gaps by interpolation weighted by syllables
    i = 0
    n = len(sw)
    while i < n:
        if times[i] is not None:
            i += 1; continue
        j = i
        while j < n and times[j] is None:
            j += 1
        t0 = times[i - 1][1] if i > 0 else 0.0
        t1 = times[j][0] if j < n else (aw[-1]["end"] if aw else t0 + 0.3 * (j - i))
        wts = [syllables(sw[k]["w"]) for k in range(i, j)]
        tot = sum(wts); acc = 0
        for k, wt in zip(range(i, j), wts):
            s = t0 + (t1 - t0) * acc / tot; acc += wt
            times[k] = (s, t0 + (t1 - t0) * acc / tot)
        i = j
    matched = sum(1 for blk in sm.get_matching_blocks() for _ in range(blk.size))
    return times, matched / max(1, n)


def fallback(sw, y, sr):
    hop = int(0.01 * sr)
    e = np.sqrt(np.convolve(y ** 2, np.ones(hop) / hop, "same")[::hop])
    thr = max(1e-4, np.percentile(e, 95) * 0.06)
    speech = e > thr
    # pauses = runs of silence >= 0.25 s
    pauses = []
    i = 0
    while i < len(speech):
        if not speech[i]:
            j = i
            while j < len(speech) and not speech[j]:
                j += 1
            if (j - i) >= 25 and i > 0 and j < len(speech):
                pauses.append((i / 100, j / 100))
            i = j
        else:
            i += 1
    first = np.argmax(speech) / 100; last = (len(speech) - np.argmax(speech[::-1])) / 100
    npara = sw[-1]["para"] + 1
    breaks = sorted(sorted(pauses, key=lambda p: p[0] - p[1])[:npara - 1])
    bounds = [first] + [x for p in breaks for x in p] + [last]
    times = []
    for pi in range(npara):
        ws = [w for w in sw if w["para"] == pi]
        t0, t1 = bounds[2 * pi], bounds[2 * pi + 1]
        wts = [syllables(w["w"]) + (1.2 if w["w"][-1] in ".,;:!?" else 0) for w in ws]
        tot = sum(wts); acc = 0
        for wt in wts:
            s = t0 + (t1 - t0) * acc / tot; acc += wt
            times.append((s, t0 + (t1 - t0) * acc / tot - 0.02))
    return times


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("voice"); ap.add_argument("script"); ap.add_argument("--out", default="work")
    ap.add_argument("--model", default="small"); ap.add_argument("--no-asr", action="store_true")
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    sw = script_words(Path(a.script).read_text(encoding="utf-8"))
    y, sr = load_audio(a.voice)
    dur = len(y) / sr
    method = "fallback"
    if not a.no_asr:
        try:
            aw = asr_words(y, a.model)
            times, cov = align(sw, aw)
            method = f"faster-whisper {a.model} (script match {cov:.0%})"
            if cov < 0.6:
                print(f"WARNING: only {cov:.0%} of script words matched the audio. Is this the right script?")
        except ImportError:
            times = fallback(sw, y, sr)
    else:
        times = fallback(sw, y, sr)
    words = [{"i": i, "w": w["w"], "start": round(t[0], 3), "end": round(t[1], 3), "para": w["para"], "sent": w["sent"]}
             for i, (w, t) in enumerate(zip(sw, times))]
    paras = []
    for pi in range(words[-1]["para"] + 1):
        ws = [w for w in words if w["para"] == pi]
        paras.append([ws[0]["start"], ws[-1]["end"]])
    json.dump({"duration": round(dur, 3), "method": method, "words": words, "paras": paras}, open(out / "words.json", "w"), indent=0)
    # monotonic sanity check
    bad = sum(1 for i in range(1, len(words)) if words[i]["start"] < words[i - 1]["start"] - 1e-6)
    assert bad == 0, f"{bad} non-monotonic word times"
    print(f"{out / 'words.json'}: {len(words)} words, {dur:.2f} s audio, method {method}")
    for pi, (s, e) in enumerate(paras):
        print(f"  para {pi}: {s:6.2f}-{e:6.2f}  {' '.join(w['w'] for w in words if w['para'] == pi)[:70]}")


if __name__ == "__main__":
    main()
