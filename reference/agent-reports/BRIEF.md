# Shared brief for every specialist analysis agent

This file is the contract every analysis agent works under. It is kept in the repository so future analyses of new
reference videos follow the same rules.

## Material
| What | Where |
|---|---|
| Source register | `sources/sources.yaml`, per-video facts in `sources/source-metadata/<id>.json` |
| Every frame (30 fps, 360x640 JPEG, 0-based) | `media/frames/<id>/<id>_f<frame:05d>.jpg` — frame n is at t = n/30 s |
| 2-second contact sheets (60 frames, frame number + time burned in) | `media/contact-sheets/<id>/<id>_sheet_<a>-<b>.jpg` |
| Per-shot sheets (12 evenly spaced frames) | `media/contact-sheets/<id>/shots/<id>_<shot>_<a>-<b>.jpg` |
| Per-frame measurements (luma mean/std/p2/p98, saturation, dominant hue, motion, histogram delta) | `metadata/frames/<id>.csv` |
| Automatic shot/cut/flash/dissolve detection | `metadata/shots/<id>.json` (automatic: verify against the sheets) |
| Earlier measurements of the same reference style (20 other Shorts, Oct 2026) | `/home/claude/mromidev/claude-animated-shorts/references/STYLE_BIBLE.md` and `references/reports/*.md` — treat as hypotheses to confirm or correct, never as fact |

Videos: v001 How Mine Salting Worked · v002 How a Mirror Rigged a Horse Race · v003 Why Perfect Railroads Don't
Work · v004 He Could Spot Winning Tickets Just by Looking · v005 The Instinct That Makes You Crash.
The burned-in word captions in the frames give the narration, so a transcript can be read off the sheets.

## Rules
1. **Evidence or nothing.** Every important claim cites at least one frame as `v003_f01234 (41.13 s)`; a claim
   about motion cites a frame range `v003_f01234-01262`. Look at the frames before writing about them.
2. **Label every claim** as **[OBS]** direct observation, **[INT]** reasonable interpretation, or **[REC]** suggested
   recreation technique. Never state which software made the originals: there is no evidence (write [INT] at most).
3. **Numbers over adjectives.** Proportions as ratios, timings in frames at 30 fps and seconds, colours as hex sampled
   from frames, camera moves as start/end framing + duration + easing.
4. **Study sequences, not single stills**, for anything that moves (walks, gestures, camera). Use the 2 s sheets.
5. **Original work only.** These Shorts belong to another creator. ClipFact copies the craft (proportion logic,
   lighting logic, pacing), never their characters, stories, shot-for-shot compositions, logos or text.
6. **No pixels in git.** Reference images are cited by ID; never copy frames into tracked folders.
7. Finish with **curated reference candidates**: the 15-30 best frames for your speciality, written as JSON lines to
   `agent-reports/<role>/curated.jsonl`, one object per line:
   `{"video":"v001","frame":276,"category":"<one of the categories below>","tags":["..."],
     "description":"what is in the frame","demonstrates":"the craft point it proves","techniques":["..."]}`
   Categories: characters, character-proportions, facial-expressions, character-poses, character-movement,
   walking-and-running, object-interaction, environments, architecture, props, materials-and-textures, lighting,
   cinematography, camera-composition, animation-sequences, physics-and-collisions, visual-effects,
   final-quality-benchmarks. For a motion reference give `"frame"` as the first frame and add `"end_frame"`.
8. Report file: `agent-reports/<role>/report.md`, Markdown, sections as asked in your task, ending with
   "Open questions / low-confidence findings".
