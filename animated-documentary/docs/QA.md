# QA

`python tools/qa.py out/final.mp4 --storyboard storyboard.json [--fix] [--static-only]`
Writes `<video>.qa.json` and `out/qa_sheet.jpg` (one frame per scene, labelled with problems). Exit codes: **0** pass,
**1** failures remain, **2** the storyboard was patched, so re-render and re-finish.

## Checks
| Area | Check | Auto-fix with `--fix` |
|---|---|---|
| Static | every character, location, prop, overlay type and anchor resolves; scenes in order; scenes ≥ 0.5 s | no (exact error message) |
| Format | 1920x1080, 30 fps, frame count = storyboard frames (±1) | no: prints the re-render command |
| Duration | picture length = audio length (± 1 frame) | picture shorter: holds the last frame; longer: trims the picture to the audio |
| Black | luma < 12 for ≥ 3 frames, outside the opening/closing fades and `dip`/`iris` transitions | no |
| Freeze | identical frames (mean diff < 0.02 at 320x180) for ≥ 0.5 s, i.e. a stuck render | patches the scene (drift +1, actor idle +0.5) → exit 2 |
| Stillness | near-still (diff < 0.12) for ≥ 2 s | warning only: consider more motion |
| Flicker | a one-frame spike: two big diffs around a frame whose neighbours match (second-difference test), skipping transitions | no |
| Repeats | dHash of each scene's middle frame vs earlier scenes (Hamming ≤ 4) unless `repeat_ok` | no |
| Consistency | `manifest.json` character/location hashes = current locks | no (re-render) |
| Loudness | −14 ±1 LUFS, peak ≤ −0.8 dBFS | one linear gain + limiter |
| Mix | report says no SFX, music ≤ −12 dB vs voice | no |
| Sync | envelope cross-correlation of the final audio vs the narration file; lag < 1 frame | shifts the audio (atrim/adelay) and re-pads |
| Storyboard length | storyboard duration vs final audio | warn |

## Review by eye (always)
QA can't judge art. After it passes, look at `qa_sheet.jpg` and the stills contact sheet for: faces off-screen, text
cut off, labels over faces, a character in the wrong costume, wrong time of day, captions over key information.

## What was verified (in this repo)
- The example passes: 0 failures, 0 warnings, −14.0 LUFS, peak −1.0 dBFS, A/V lag 5 ms.
- `--fix` on a deliberately broken copy (−5 dB, audio delayed 150 ms) restored −13.9 LUFS and 5 ms lag; re-check PASS.
- A truncated picture is reported as not auto-fixable, with the re-render command.
- A frozen 2 s section is detected and its scene patched (exit 2).
- Freeze thresholds are measured: encoded duplicate frames read 0.000-0.0025, gentle holds with drift and breathing read
  0.035-0.12. The first rule (< 0.12 for 0.5 s) wrongly failed 10 gentle holds in the 15-minute test, so it is now the warning tier.
- 15-minute scale test (the example tiled 12x: 288 scenes, 28,044 frames, 934 s): see `docs/PIPELINE.md`.
- The flicker rule has a synthetic self-test (`tests/run_tests.py::flicker_rule`) and gives no false positives on fast pans.
