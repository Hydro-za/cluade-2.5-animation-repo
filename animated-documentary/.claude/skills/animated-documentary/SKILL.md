---
name: animated-documentary
description: Make long-form (10-20 min) 16:9 1920x1080 2D animated documentaries in a flat, bean-head cartoon style (thick plum ink, blush cheeks, textured flat backgrounds), with locked character and location identities, word-timed storyboards, narration (the user's voiceover, or Kokoro TTS as a fallback), an optional music bed, no SFX, and automated QA. Use for "make me an animated documentary about...", history, true crime, scams, strange events, mysteries, disasters, survival or science explainers in a cartoon style, or "like the Geese That Saved Rome video".
---

# Animated documentary: research → script → locked designs → storyboard → render → QA

The output is a 1920x1080, 30 fps H.264 MP4 exactly as long as the narration (+ an optional short tail), at −14 LUFS
with peaks ≤ −1 dBFS. Everything is drawn in code by a 2D cut-out rig engine (`docu/`, Skia), so every frame
is reproducible. Proven on the Victor Lustig opening (78 s, 24 scenes): `examples/victor-lustig/`.

## Rules (never break)
- **Accuracy first.** Every factual claim in the script is verified with 2+ independent sources (`research.md`
  with links). Disputed points are narrated as disputed ("some accounts say..."). Never present legend as fact.
- **No real living people as characters.** Historical figures who have died are fine. They are drawn as original
  cartoon designs, never as caricatures of photos. No brand logos or mascots.
- **Original work.** Never recreate another creator's video, characters or shots. The reference sets the *style
  family* (see `docs/STYLE_GUIDE.md`), not the content.
- **No sound effects at all.** Narration plus an optional music bed only.
- **Never distort the voice.** The narration is only resampled. One linear gain + a −1 dBFS peak limiter on the
  final mix are the only processing (`finish.py`). Music is level-locked well under the voice (`mix.py`).
- **Never re-time the voice.** Picture is timed to the words (`timing.py` → `words.json` → storyboard anchors).
- **Gates before cost.** Never render the full video before the script, the character sheets, the location sheets
  and the storyboard stills are locked (approved by the user, or self-reviewed if the user said "just make it").
- **QA inspects and fixes.** Run `qa.py --fix`. Do not deliver while it reports failures. Look at
  `qa_sheet.jpg` and the stills yourself.
- Keep the user informed with a task list. Send the contact sheets at each gate.

## Setup and where things are
**Skill root** = the `animated-documentary/` folder, three levels above this file (in the repo:
`animated-documentary/`). Its engine is `docu/`, its tools `tools/`, its docs `docs/`, its subagents `.claude/agents/`
(`docu-*`). It is separate from any other video skill in the repo (e.g. `clipfact-shorts/`): never mix their files.

1. `cd` into the skill root and stay there. Every command below is relative to it.
2. Linux / Claude Code cloud: `bash setup.sh` (apt ffmpeg + libegl1 + libfontconfig1, pip packages, Kokoro voice;
   idempotent, ~2-4 min the first time). Windows/macOS: `pip install -r requirements.txt` + ffmpeg on PATH (`docs/INSTALL.md`).
3. `python tests/run_tests.py` must say 12/12 before you start.
4. Each video lives in `projects/<slug>/` with the layout of `examples/victor-lustig/` (copy it, then replace the content).
   Tools that take project files are run from the skill root with project paths, e.g.
   `P=projects/<slug>`, then e.g. `python tools/timing.py $P/work/voice.wav $P/script.txt --out $P/work`. Below, `$P` is
   always the project folder.
5. Cloud containers are temporary. Commit and push the project's sources (research, script, specs, locks, storyboard,
   words.json, voice) as you pass each gate. A 15-min final is ~1 GB: too big for git (100 MB/file) and for chat
   attachments. Tell the user before rendering. Options: render the final on their own machine from the pushed project
   (same commands), or upload it as a GitHub release asset if `gh` works in the container.

## Stage 1: Intake
If the user gave a topic, run with it. Ask once (AskUserQuestion) only what changes the work:
- **Length**: 10, 15 or 20 min (default 15). Narration pace is ~150 wpm, so 15 min ≈ 2,250 words.
- **Voice**: "I'll upload my voiceover" (default) or "use the built-in voice" (Kokoro `bm_george` / `am_michael`).
- **Approval mode**: "show me the script and designs first" (default) or "just make it" (self-review at every gate).
If they attach audio, it is the narration. Ask for its script text as well, since that makes the timing exact.

## Stage 2: Research + fact verification (agent: `docu-researcher`, reviewed by `docu-fact-checker`)
Write `research.md`: a timeline, the people (with life dates; flag anyone living), places and numbers, and for
every claim at least 2 sources with URLs plus a confidence rating (documented / disputed / legend). List what is
contested and how the script will word it. The fact-checker re-verifies every number, date and quote in the
final script against the sources and signs off at the bottom of `research.md`.

## Stage 3: Story + script (agent: `docu-writer`)
Long-form structure (`docs/PIPELINE.md` has the full beat sheet):
1. **Cold open** (30-60 s): the paradox stated as fact ("In 1925, a man sold the Eiffel Tower. He didn't own it.").
2. **Context** (setting, the everyman detail, why it was possible).
3. **Chapters** (4-7 for 15 min), each with its own escalation and a turn at the end that pulls into the next.
4. **The mechanism** explained with an everyday analogy (the "how did that actually work" payoff).
5. **Consequences + aftermath**, and **the twist / final line**: short and ironic, the last words of the video.
Write plain spoken English: contractions, 8-18-word sentences, numbers as words, one paragraph per beat, and a
blank line between paragraphs (the TTS pauses there). Never describe what the viewer can already see.
Deliver `script.txt`, the word count and length estimate, and a one-paragraph visual plan per chapter. **Gate 1**: the
script is approved.

## Stage 4: Narration + timing
- User voiceover: save it as `work/voice.wav` (any format ffmpeg reads). Kokoro fallback:
  `python tools/tts.py $P/script.txt $P/work/voice.wav --voice bm_george --speed 0.95`.
- `python tools/timing.py $P/work/voice.wav $P/script.txt --out $P/work`: faster-whisper word timestamps aligned to the
  script (prints the match %; below 90% means the script and audio differ, so ask for the final text). It falls back to
  silence-based alignment without ASR.

## Stage 5: Scene split + storyboard (agent: `docu-storyboarder`)
Write `storyboard.json` (format: `docs/ANIMATION.md`). Use one scene per phrase or sentence, 2-6 s each (the reference's
median shot is 2.4 s; documentary pacing can stretch to 6 s on explanation). Scene starts are word anchors (`"w42"`).
For each scene choose:
- the location + time of day,
- the camera keys (every shot moves: push, pull, pan or tilt; holds still "breathe" via drift),
- the actors with positions, views, poses, expressions and timed track events,
- the overlays (labels, stamps, counters, arrows), and
- the transition: mostly `cut`, `flash` for time/place jumps (the reference uses it), `xfade`/`dip` for chapter
  changes, and `wipe`/`iris` sparingly.
Illustrate every sentence literally, vary shot sizes (wide → medium → close-up → insert), and put an insert shot
(`desk_insert`: newspaper, letterhead, map) on every document or number.

## Stage 6: Character design (agent: `docu-character-designer`)
One JSON spec per character in `characters/` (schema: `docs/CHARACTERS.md`). Distinguish characters by
silhouette first (hat, build, height), then palette, then face (glasses, moustache, eyes). Render the sheets:
`python tools/sheets.py characters $P/characters/*.json` → `<id>_sheet.png` (turnaround, 10 expressions, 8 visemes,
poses, walk) and `<id>.lock`. Inspect every sheet. **Gate 2**: the cast is approved and locked. After that, a spec
change makes rendering fail until you deliberately run `--relock`.

## Stage 7: Environment design (agent: `docu-environment-designer`)
Write `locations.json`: name → kit + seed + params + times of day (kits: `docs/ENVIRONMENTS.md`). The same place
always uses the same entry, so it is identical in every shot. If no kit fits, write a new kit function in `docu/env.py`
in the same style (flat fills, plum ink, parallax layers, seeded randomness). Then
`python tools/sheets.py locations $P/locations.json` → `sheets/<loc>_sheet.png` + `locations.lock`. **Gate 3**: locations approved.

## Stage 8: Stills + previews (agents: `docu-animator`, `docu-qa-reviewer`)
- `python -m docu.render $P/storyboard.json stills` → `$P/out/stills/contact_sheet.jpg` (3 stills per scene). Fix staging:
  faces hidden, text off-frame, characters clipped, empty frames, labels overlapping heads, captions over key art.
- `python -m docu.render $P/storyboard.json previews --scenes s05,s06` → half-res MP4 per scene to check motion.
- `python tools/qa.py x --storyboard $P/storyboard.json --static-only` (catches missing assets and bad anchors).
**Gate 4**: the storyboard stills are approved.

## Stage 9: Render, mix, finish, QA (agent: `docu-renderer`, then `docu-qa-reviewer`)
```
python -m docu.render $P/storyboard.json video                       # $P/out/picture.mp4 + $P/out/manifest.json
python tools/music_bed.py $P/work/music.wav --seconds <dur> --mood mystery   # optional
python tools/mix.py $P/work/voice.wav --music $P/work/music.wav --music-db -20 --out $P/work/mix.wav --report $P/work/mix.json
python tools/finish.py $P/out/picture.mp4 $P/work/mix.wav $P/out/final.mp4 --title "..." --storyboard $P/storyboard.json
python tools/qa.py $P/out/final.mp4 --storyboard $P/storyboard.json --fix
```
- Measured for 15 min on 12 threads: render 15 min, finish 29 min (1.07 GB), QA 2 min (`docs/PIPELINE.md`). On fewer
  cores scale it up (4 cores ≈ 3 h total). Run every step in the background. `finish.py --preset medium --crf 20` is faster
  and smaller. Long renders can be split with `--frames A-B --out partN.mp4` and joined with the ffmpeg concat demuxer.
- `qa.py` exit codes: 0 = pass, 1 = failures remain (read them and fix the storyboard or assets), 2 = it patched the
  storyboard (frozen scenes), so re-render the picture and re-run `finish.py`. Loop until it passes.
- Look at `out/qa_sheet.jpg` and a few full-res frames. Deliver the MP4 with SendUserFile, plus a chapter list with
  timestamps and the sources list from `research.md`.

## The look (summary of `docs/STYLE_GUIDE.md`)
- **Characters**: round bean heads (superellipse), small black dot eyes with a highlight, pink blush, simple mouths,
  thick plum ink (#3b2230, never pure black), tube limbs, mitten hands, oval shoes, soft contact shadow.
- **Backgrounds**: flat vector shapes with the same ink, a paper grain + vignette overlay, saturated time-of-day
  skies, and a gentle parallax.
- **Captions**: white bold (Lilita One) with a dark edge and shadow, bottom centre, phrase-sized.
- **Motion**: something always moves (camera drift, breathing, blinks, idle sway). Actions use anticipation →
  overshoot → settle. Walks keep the feet planted (no sliding). Cut-out turns hide behind a 2-frame squash.

## Engine gotchas (keep them if you extend it)
- skia-python's CPU backend is fast only for solid fills and native-format blits. Gradients, colour filters, blend
  modes and non-native (RGBA / unpremul) images run ~100x slower. So the engine bakes the grade into colours
  (`draw.graded`), pre-renders gradients and glows to cached BGRA-premul images (`draw.np_image`), applies grain as a
  black-alpha overlay, and reads frames back with `readPixels` into numpy.
- Locks include the kit source code (locations) and the rig source hash (characters). Changing drawing code
  invalidates locations (rendering fails), and character loads warn. Re-render the sheets, look at them, then relock.
- Frames are pure functions of the frame number. Never keep state between frames.
