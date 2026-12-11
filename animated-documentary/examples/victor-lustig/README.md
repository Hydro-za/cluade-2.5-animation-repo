# Worked example: "The Man Who Sold the Eiffel Tower" (opening, 78 s)

The first 78 seconds of the 15-minute documentary from the definition of done, built through every stage of the skill.

| Stage | Files |
|---|---|
| Research + fact-check | `research.md` |
| Script (198 words, 7 paragraphs) | `script.txt` |
| Narration | `work/voice.wav`: Kokoro `bm_george`, speed 0.95 (no user voiceover was supplied) |
| Word timing | `work/words.json`: faster-whisper `small`, 96% script match |
| Cast (7, locked) | `characters/*.json`, `*_sheet.png`, `*.lock` |
| Locations (8, locked) | `locations.json`, `locations.lock`, `sheets/` |
| Storyboard (24 scenes) | `storyboard.json` |
| Stills contact sheet | `out/stills/contact_sheet.jpg` |
| Mix | `work/mix.json`: synthesized mystery bed locked 20 dB under the voice, no SFX |
| Final | `out/lustig_opening.mp4`: 1920x1080, 30 fps, 78.47 s, −14.0 LUFS, peak −1.0 dBFS |
| QA | `out/lustig_opening.qa.json` (PASS, 0 failures, 0 warnings, A/V lag 5 ms), `out/qa_sheet.jpg` |

Render time: 2,354 frames in 71 s (11 workers, 12-thread laptop CPU). Reproduce it with the commands in `docs/INSTALL.md`.
To extend it to 15 minutes: continue `script.txt` with the chapters in `docs/PIPELINE.md` (the second sale, the
counterfeiting "money box" scam, Al Capone, the Secret Service chase, Alcatraz), add scenes to the storyboard, re-run timing.
