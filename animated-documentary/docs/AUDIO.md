# Audio

Narration first. Music is optional. **No sound effects, ever.**

## Narration
- **User voiceover (default).** Use their file as is. It is only resampled (soxr) to 48 kHz. Never EQ, compress,
  denoise, pitch or time-stretch it. If it has problems (clipping, noise), tell the user instead of "fixing" it.
- **Kokoro fallback.** `python tools/tts.py script.txt work/voice.wav --voice bm_george --speed 0.95`
  (kokoro-onnx; downloads `kokoro-v1.0.onnx` + `voices-v1.0.bin` to `~/.cache/kokoro` on first use). Paragraphs are
  joined by 0.55 s of silence, with 0.35 s lead-in and 0.6 s tail. Good documentary voices: `bm_george`, `bm_lewis`,
  `am_michael`, `bf_emma`.

## Word timing
`python tools/timing.py work/voice.wav script.txt --out work [--model small] [--no-asr]`
- faster-whisper word timestamps are aligned to the script text with difflib. Unmatched words are interpolated by syllables.
  It prints the match %: below 90% means the audio doesn't match the script.
- `--no-asr` (or a failed ASR) uses silence-based alignment: paragraph gaps, then syllable-weighted spreading. On the
  example its mean error vs ASR was 0.26 s, which is fine for scene cuts but not for lip flap.
- Output: `words.json` `{duration, method, words: [{i, w, start, end, para, sent}], paras}`.

## Music bed (optional)
`python tools/music_bed.py work/music.wav --seconds <dur> --mood mystery|light|tense [--seed N]`. This is a
synthesized, seeded pad + sparse plucks with fades. Or use a licensed track the user provides.

## Mix
`python tools/mix.py work/voice.wav --music work/music.wav --music-db -20 --out work/mix.wav --report work/mix.json`
- Voice gain is 0 dB. The music gain is chosen so its gated RMS is exactly `--music-db` (default −20 dB) below the voice's
  gated RMS (400 ms blocks, −60 dB absolute and −20 dB relative gates). The tool asserts the lock and writes the report.
- No ducking, compression or SFX tracks. The report records `"sfx": null`.

## Finish
`python tools/finish.py out/picture.mp4 work/mix.wav out/final.mp4 --title "..." --storyboard storyboard.json`
1. Measure integrated loudness (ffmpeg `ebur128`).
2. Apply **one linear gain** to reach −14 LUFS, then a true-peak-safe `alimiter` at −1 dBFS (it only engages on
   rare peaks: on the example the mix peak was −6.9 dBFS before the +7.6 dB gain).
3. Pad the audio with silence to the picture length. Encode H.264 CRF 17 (preset slow, yuv420p) + AAC 192k 48 kHz.
4. Run `qa.py` if `--storyboard` is given.
