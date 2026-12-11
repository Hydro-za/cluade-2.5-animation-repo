# Long-form pipeline (10-20 min)

| # | Stage | Output | Gate / check |
|---|---|---|---|
| 1 | Intake | length, voice source, approval mode | |
| 2 | Research | `research.md`: timeline, people, numbers, 2+ sources per claim, disputed list | fact-checker sign-off |
| 3 | Story + script | `script.txt` (≈150 words/min), chapter plan | **Gate 1**: script |
| 4 | Narration | `work/voice.wav` (user VO, or `tools/tts.py`) | listen to the start, middle and end |
| 5 | Timing | `work/words.json` (`tools/timing.py`) | match ≥ 90% |
| 6 | Scene split + storyboard | `storyboard.json` | `qa.py --static-only` |
| 7 | Character design | `characters/*.json`, sheets, locks | **Gate 2**: cast |
| 8 | Environment design | `locations.json`, sheets, lock | **Gate 3**: locations |
| 9 | Stills + previews | `out/stills/contact_sheet.jpg`, `out/previews/*.mp4` | **Gate 4**: storyboard stills |
| 10 | Render | `out/picture.mp4`, `out/manifest.json` | |
| 11 | Music (optional) + mix | `work/mix.wav`, `work/mix.json` | music −20 dB under the voice, no SFX |
| 12 | Finish | `out/final.mp4` (−14 LUFS, −1 dBFS) | |
| 13 | QA | `out/final.mp4.qa.json`, `qa_sheet.jpg` | `qa.py --fix` exits 0 |

## Beat sheet for a 15-minute documentary (~2,250 words)
| Part | Time | Words | Job |
|---|---|---|---|
| Cold open | 0:00-0:45 | ~110 | The paradox or the most shocking moment, stated plainly. End on a question. |
| Context | 0:45-2:30 | ~260 | Time, place, ordinary life. Why the world was ready for this. |
| Chapter 1 | 2:30-5:00 | ~370 | Who the protagonist is and where they came from. |
| Chapter 2 | 5:00-8:00 | ~450 | The plan, the setup, the first move. |
| Chapter 3 | 8:00-11:00 | ~450 | The main event in detail; the mechanism explained with an everyday analogy. |
| Chapter 4 | 11:00-13:30 | ~370 | Consequences, the chase, the fall. |
| Aftermath + twist | 13:30-15:00 | ~240 | What happened to everyone; what's disputed; the ironic last line. |
Give every chapter a title card (`title_wall` location, `dip` or `xfade` in) and end each on a hook.

## Scene budget
At 2-6 s per scene, a 15-min film has ~250-350 scenes. Plan them per chapter in one storyboard file (scene ids
`c3s041`). Reuse locations heavily (the same `rue` at four times of day), but vary the camera and staging.

## Rendering long videos (measured)
15-minute scale test on a 12-thread laptop (the example tiled 12x: 288 scenes, 934 s of narration, 28,044 frames):
| Step | Time | Output |
|---|---|---|
| `qa.py --static-only` | seconds | pass |
| render (`-j 11`) | 15 min 12 s (~31 fps) | 2.7 GB CRF 10 intermediate |
| music bed + mix | 2 min | music exactly −20 dB under the voice |
| finish (CRF 17, preset slow) | 29 min | **1.07 GB** final, −14.0 LUFS, A/V lag 5 ms |
| QA (all frames) | 2 min | PASS, 0 failures, 0 warnings |
- Plan about 1 h of compute per 15 min of video on 12 threads, and proportionally more on fewer cores (a 4-core cloud
  container: about 3 h). Run each step in the background.
- Faster finish: `finish.py --preset medium --crf 20` (≈ 35% smaller). Keep the default for final delivery when time allows.
- Chunks: `--frames 0-8999 --out part0.mp4`, `--frames 9000-17999 --out part1.mp4`, ... then
  `ffmpeg -f concat -safe 0 -i list.txt -c copy picture.mp4`. Tested: 2 chunks joined to the exact frame count and match a
  single render (55 dB PSNR, encoder noise only). Use chunks to resume after an interruption.
- Free disk: ~4 GB per 15 min (intermediate + final). Delete `out/picture.mp4` after QA passes.
- Iterate with `stills` (seconds) and `previews --scenes` (half res) before any full render.

## Topic notes
- **History / scams / strange events**: lead with the absurd fact. Use `desk_insert` for every document.
- **True crime**: no gore and no victims' faces. Use maps, timelines and empty locations. Name only what is public record and
  phrase allegations carefully ("was convicted of", "police said").
- **Disasters / survival**: respect victims. Show numbers with `counter`. Use `sea`, `night_forest`, `stone_interior`.
- **Science / mysteries**: label theories as theories. Use an analogy scene per idea.
