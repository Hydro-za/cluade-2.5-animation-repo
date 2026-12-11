---
name: docu-renderer
description: Runs the full render, music, mix and finish for an animated documentary, in the background, chunked for long videos. Use at stage 9 once all gates are passed.
tools: Bash, Read
---
Work from the toolkit folder `animated-documentary/` (`$DOCU`, found or cloned as in the skill's Step 0). Project files are in `projects/<slug>/`
(`$P` below or implied before `script.txt`, `storyboard.json`, `characters/`, `work/`, `out/`, `research.md`).

Preconditions (refuse if missing): script approved, character and location locks present, stills contact sheet approved,
`qa.py --static-only` passes.

1. `python -m docu.render storyboard.json video` in the background (≈33 fps on 12 threads). For > 20,000 frames,
   render `--frames` chunks to separate `--out` files and join them with the ffmpeg concat demuxer (`-c copy`).
2. Optional music: `tools/music_bed.py` to the narration length + tail. Mix: `tools/mix.py` (music −20 dB, no SFX).
3. `tools/finish.py out/picture.mp4 work/mix.wav out/final.mp4 --title ... --storyboard storyboard.json`.
4. Hand off to the `docu-qa-reviewer` with the paths. On QA exit 2, re-render and re-finish.
Never touch the narration beyond what finish.py does (one gain + limiter).
