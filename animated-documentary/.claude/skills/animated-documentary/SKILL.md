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

## Step 0: get the toolkit (always do this first, automatically; never ask the user)
This file is all the user installs. Everything else (engine, tools, references, style guide, example, agents) lives in
the public repo https://github.com/Hydro-za/cluade-2.5-animation-repo, folder `animated-documentary/`. That
folder is the **toolkit**, `$DOCU` below. It is separate from the repo's other video skills (`clipfact-shorts/`):
never use or change their files.

```bash
# 1. find the toolkit, or fetch only its folder from the repo (~45 MB, ~1 min; skips the example's finished MP4)
DOCU=$(find "$PWD" "$HOME" /tmp -maxdepth 4 -type f -name setup.sh -path "*animated-documentary/setup.sh" 2>/dev/null | head -1 | xargs -r dirname)
if [ -z "$DOCU" ]; then
  git clone -q --depth 1 --filter=blob:none --sparse https://github.com/Hydro-za/cluade-2.5-animation-repo "$HOME/docu-toolkit"
  git -C "$HOME/docu-toolkit" sparse-checkout set --no-cone '/animated-documentary/' '!/animated-documentary/examples/*/out/*.mp4'
  DOCU="$HOME/docu-toolkit/animated-documentary"
fi
cd "$DOCU" && echo "toolkit: $DOCU"
# 2. install (ffmpeg, libegl1, Python packages, Kokoro voice; ~30 s, a no-op when already done)
bash setup.sh
# 3. self-test: must print 12/12 passed
python3 tests/run_tests.py
```
On Windows/macOS, step 2 is `pip install -r requirements.txt` plus ffmpeg on PATH (`docs/INSTALL.md`). Shell state does
not persist between commands: start every command with `cd "$DOCU"` (use the full path it printed). On Windows
use `python` where this file says `python3`.

**Where things are** (all relative to `$DOCU`): the engine is `docu/`, the tools `tools/`, the docs `docs/` (read
`docs/STYLE_GUIDE.md` and `docs/ANIMATION.md` before designing), the style reference analysis `reference/`, the worked
example `examples/victor-lustig/`, and the role prompts `.claude/agents/docu-*.md`. If the `docu-*` subagents are not
installed, give a general-purpose subagent the text of that file as its instructions.

**Projects.** Each video lives in `projects/<slug>/` inside the toolkit, with the layout of `examples/victor-lustig/`
(copy it, then replace the content). Run tools from `$DOCU` with project paths: `P=projects/<slug>`, then e.g.
`python3 tools/timing.py $P/work/voice.wav $P/script.txt --out $P/work`. Below, `$P` is always the project folder.

**Keeping work.** Cloud containers are temporary. At each gate, copy the project's sources (research.md, script.txt,
characters/, locations.json + locks, storyboard.json, work/words.json, work/voice.wav) into the session's own repo,
if it has one, and push. Otherwise send them to the user. A 15-min final MP4 is ~1 GB: too big for git (100 MB/file)
and for chat attachments. Say so before rendering, and offer to render the final on the user's own machine from the saved
project (same commands), or a shorter cut.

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
  `python3 tools/tts.py $P/script.txt $P/work/voice.wav --voice bm_george --speed 0.95`.
- `python3 tools/timing.py $P/work/voice.wav $P/script.txt --out $P/work`: faster-whisper word timestamps aligned to the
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
`python3 tools/sheets.py characters $P/characters/*.json` → `<id>_sheet.png` (turnaround, 10 expressions, 8 visemes,
poses, walk) and `<id>.lock`. Inspect every sheet. **Gate 2**: the cast is approved and locked. After that, a spec
change makes rendering fail until you deliberately run `--relock`.

## Stage 7: Environment design (agent: `docu-environment-designer`)
Write `locations.json`: name → kit + seed + params + times of day (kits: `docs/ENVIRONMENTS.md`). The same place
always uses the same entry, so it is identical in every shot. If no kit fits, write a new kit function in `docu/env.py`
in the same style (flat fills, plum ink, parallax layers, seeded randomness). Then
`python3 tools/sheets.py locations $P/locations.json` → `sheets/<loc>_sheet.png` + `locations.lock`. **Gate 3**: locations approved.

## Stage 8: Stills + previews (agents: `docu-animator`, `docu-qa-reviewer`)
- `python3 -m docu.render $P/storyboard.json stills` → `$P/out/stills/contact_sheet.jpg` (3 stills per scene). Fix staging:
  faces hidden, text off-frame, characters clipped, empty frames, labels overlapping heads, captions over key art.
- `python3 -m docu.render $P/storyboard.json previews --scenes s05,s06` → half-res MP4 per scene to check motion.
- `python3 tools/qa.py x --storyboard $P/storyboard.json --static-only` (catches missing assets and bad anchors).
**Gate 4**: the storyboard stills are approved.

## Stage 9: Render, mix, finish, QA (agent: `docu-renderer`, then `docu-qa-reviewer`)
```
python3 -m docu.render $P/storyboard.json video                       # $P/out/picture.mp4 + $P/out/manifest.json
python3 tools/music_bed.py $P/work/music.wav --seconds <dur> --mood mystery   # optional
python3 tools/mix.py $P/work/voice.wav --music $P/work/music.wav --music-db -20 --out $P/work/mix.wav --report $P/work/mix.json
python3 tools/finish.py $P/out/picture.mp4 $P/work/mix.wav $P/out/final.mp4 --title "..." --storyboard $P/storyboard.json
python3 tools/qa.py $P/out/final.mp4 --storyboard $P/storyboard.json --fix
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
