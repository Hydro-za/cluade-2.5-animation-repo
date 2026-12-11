# Install and usage

## Requirements
- Python 3.10+ (tested on 3.13.14, Windows 11).
- ffmpeg + ffprobe on PATH (tested with 9.1; needs the `ebur128`, `alimiter`, `soxr` filters, which any full build has).
- `pip install -r requirements.txt`: skia-python, numpy, Pillow, soundfile, faster-whisper, kokoro-onnx.
- Linux: `apt install libegl1` (skia-python's wheel links it even for CPU rendering).
- Optional: no GPU is needed. Rendering is CPU, using all cores.

Note: the `kokoro` PyPI package pins numpy 1.26, which has no wheel for Python 3.13. Use `kokoro-onnx` (which this repo
uses). Models download on first TTS run (~340 MB) into `~/.cache/kokoro`. faster-whisper downloads its model
(`small`, ~480 MB) on first use.

## Check the install
```
python tests/run_tests.py
```
12 tests, ~10 s: motion, locks (tamper detection), storyboard anchors and captions, deterministic rendering, every example
scene renders with motion, the flicker rule, the mix level lock, fallback timing, QA static checks (pass and catch), and sheets.

## Reproduce the worked example
```
cd examples/victor-lustig
python ../../tools/tts.py script.txt work/voice.wav                 # or use your own recording
python ../../tools/timing.py work/voice.wav script.txt --out work
python ../../tools/sheets.py characters characters/*.json
python ../../tools/sheets.py locations locations.json
cd ../..
python -m docu.render examples/victor-lustig/storyboard.json stills
python -m docu.render examples/victor-lustig/storyboard.json video
cd examples/victor-lustig
python ../../tools/music_bed.py work/music.wav --seconds 79 --mood mystery
python ../../tools/mix.py work/voice.wav --music work/music.wav --out work/mix.wav --report work/mix.json
python ../../tools/finish.py out/picture.mp4 work/mix.wav out/lustig_opening.mp4 --storyboard storyboard.json
```
If you regenerate the voice, the words timing changes slightly, and all anchors follow it automatically.

## Linux / Claude Code cloud
`bash setup.sh` installs ffmpeg, libegl1 and libfontconfig1 (apt), the Python packages, and the Kokoro voice models.
It is safe to re-run.
**Verified on Linux** by `.github/workflows/animated-documentary.yml` (Ubuntu, system Python, the same steps as a cloud
container): setup.sh 27 s (re-run 1 s), 12/12 tests, then the whole example pipeline (Kokoro TTS, faster-whisper
timing, stills, render, music, mix, finish, QA PASS) in 2.6 min. It re-runs on every change to `animated-documentary/`. `.claude/settings.json` in this folder runs it automatically (SessionStart hook, cloud only) when
a session's project is this folder. When the session is on the whole repo, the skill runs it as its first step.
Network: the model downloads need github.com (Kokoro) and huggingface.co (faster-whisper). If huggingface is
blocked, `timing.py --no-asr` still works (silence-based, ~0.25 s accuracy). Cloud disks are temporary: push your project.

## Using it as a Claude Code skill
The skill is `.claude/skills/animated-documentary/SKILL.md` and the subagents are `.claude/agents/docu-*.md`, all
inside this folder. To use it in other projects, copy this whole folder somewhere and copy those two into
`~/.claude/skills/animated-documentary/` and `~/.claude/agents/`. Then ask: "Make me a 15-minute animated documentary
about the man who sold the Eiffel Tower".

## Render CLI
```
python -m docu.render SB.json stills   [--at mid | 120,450,900 (frame numbers)] [--scale 0.5]
python -m docu.render SB.json previews [--scenes ...] [--scale 0.5]
python -m docu.render SB.json video    [--frames A-B] [-j N] [--crf 10] [--out path]
```
