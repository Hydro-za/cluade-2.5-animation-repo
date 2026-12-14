---
name: clipfact-shorts
description: Make ClipFact vertical Shorts (1080x1920, 30 fps) in the full-3D stylized animated-film style (rigged 3D characters with expressive faces in detailed, lit 3D sets) - any story in (the owner's or one Claude picks), finished MP4 out: a story plan decides the sets, lighting, props and costumes, builds the 3D cast from the character library, build and render shots in Blender (EEVEE on GPU, Cycles CPU headless in the cloud), grade, word-by-word captions, mix to -14 LUFS, encode and QC. Use when the user asks for a ClipFact Short, a ClipFact character, a ClipFact shot render, or to continue the ClipFact pipeline.
---

# ClipFact Shorts

Turns any story (the owner's, or one Claude picks) into a finished MP4 (1080x1920, 30 fps, H.264 + AAC, length =
voiceover): a story plan decides the sets, light, props and costumes, Blender renders, then grade, captions, mix, QC.

```
story -> script.txt --voice.py--> audio/voice.wav + audio/words.json
plan.yaml (cast costumes, locations, beats) --plan_to_shots.py--> assets/characters/*/ + shots/*.json
assets/characters/<id>/character.yaml --cfb_char.py (inside build_shot)--> 3D "bean" character: one shared body, the
  yaml only picks hair, clothes, hat and accessories (a yaml with `rig:` drives an artist rig via cfb_rig.py instead)
shots/*.json --make_short.py--> render (Blender) -> grade -> cut with dissolves + captions -> mix -> out/<slug>_<profile>.mp4
out/*.mp4 --qc.py--> review/qc_*.json (pass/fail)
```

## Step 0: get the toolkit (always first, automatically; never ask the user)
This file is all the user installs. Everything else (scripts, templates, characters, reference spec, examples) lives
in the repo https://github.com/Hydro-za/cluade-2.5-animation-repo, folder `clipfact-shorts/`: the **toolkit**, `$CF`
below. It is separate from the repo's other video skill (`animated-documentary/`): never use or change its files.

```bash
# 1. find the toolkit, or fetch only its folder from the repo (a few MB)
CF=$(find "$PWD" "$HOME" /tmp -maxdepth 9 -type f -path "*clipfact-shorts/.claude/skills/clipfact-shorts/scripts/production/make_short.py" 2>/dev/null | head -1 | sed 's#/.claude/skills/.*##')
if [ -z "$CF" ]; then
  git clone -q --depth 1 --filter=blob:none --sparse https://github.com/Hydro-za/cluade-2.5-animation-repo "$HOME/cf-toolkit"
  git -C "$HOME/cf-toolkit" sparse-checkout set clipfact-shorts   # cone mode: no leading / (Git Bash would rewrite it)
  CF="$HOME/cf-toolkit/clipfact-shorts"
fi
export CLAUDE_PROJECT_DIR="$CF" SKILL="$CF/.claude/skills/clipfact-shorts"; cd "$CF" && echo "toolkit: $CF"
# 2. install. Linux/cloud: apt libs, pip deps, Blender 5.3.1 into /opt/blender (several minutes the first time)
[ -x /opt/blender/blender ] || bash "$SKILL/scripts/environment-check/setup_linux.sh" /opt
# photo-scanned CC0 textures for the sets (~35 MB, git-ignored; without them sets fall back to painted shaders)
python3 "$SKILL/scripts/production/fetch_textures.py"
# 3. self-tests: both must print "selftest ok"
python3 "$SKILL/scripts/production/plan_to_shots.py" --selftest && python3 "$SKILL/scripts/rendering/post_grade.py" --selftest
```
- **Windows/macOS**: step 2 is `python -m pip install -r $SKILL/requirements.txt`, Blender 5.3 installed normally,
  and PyYAML in Blender's Python (`<blender>/<ver>/python/bin/python -m pip install --user pyyaml`);
  `cfcommon.find_blender` locates Blender. On Windows use `python` where this file says `python3`.
- Shell state does not persist between commands: start every command with
  `cd "$CF" && export CLAUDE_PROJECT_DIR="$PWD" SKILL="$PWD/.claude/skills/clipfact-shorts"` (the full path it printed).
  All paths below (`assets/`, `productions/`, `reference/`) are relative to `$CF`.
- **Keeping work.** Cloud containers are temporary. Copy each production's sources (script.txt, plan.yaml,
  audio/voice.wav, audio/words.json, shots/) and new character YAMLs into the session's own repo and push, or send
  them to the user. Finished MP4s go to the user as files, never into git.

## Steps (owner's stage order; resume from the last finished stage, see productions/<slug>/state.json)
0. `python $SKILL/scripts/environment-check/check_env.py` once: writes `hardware.json` (GPU -> EEVEE, none -> Cycles CPU).
1. **Script** (hook, escalation, pivot, payoff, ~4 words/s, ~45 s) -> `productions/<slug>/script.txt`. Never change the
   owner's narration text. Mark keywords for yellow captions with `*stars*`.
2. **Voice**: `python $SKILL/scripts/production/voice.py --production productions/<slug> --script productions/<slug>/script.txt`
   (ElevenLabs with timestamps; key from `ELEVENLABS_API_KEY`), or with the owner's own `audio/voice.wav` add `--estimate`
   (estimated word times: check the captions by eye).
3. **Story plan** (the normal route): read the story and design its world, then write `productions/<slug>/plan.yaml`
   (full example + comments: `templates/story-plan.yaml`, schema in the `plan_to_shots.py` docstring).
   - **Cast**: one costume per person from the story's era, job and status (hats `hat_round` bowler, `hat_top`,
     `hat_cap`, `hat_newsboy`, `hat_cowboy`, `hat_hard`, `hat_straw`; `top_style` shirt vest coat coat_open suit hoodie
     overalls apron uniform; `pattern` plaid stripes pinstripe polka; neckwear tie bowtie neckerchief scarf; `extras`
     suspenders flower moustache glasses badge belt pens). Give each person different colours so they read apart.
   - **Locations**: kit per place (`town_street`, `interior`, `shop`, `railroad`, `mine_tunnel`, `road_field`) and light
     per mood/time (`day`, `golden`, `night`, `interior`, `lantern` dark warm practicals, `storm`). Marks per kit are in
     `cfb_env.py` (`marks = {...}` of each kit).
   - **Beats**: one per narration sentence/clause, `say` = its exact words in order (the script checks them against the
     voice). Cast with mark/face/expression/`then` swap/`talk`/`do` gesture/`walk_to`; camera shot size varied
     (refs: ~35 % ECU/CU, ~35 % MS, ~30 % WS); 30-40 % `insert` beats = prop close-ups at f/1.2 (story props: coin,
     gold_pan, paper, letter, newspaper, ticket, lantern, pickaxe, pocket_watch, bag, bottle, bread, bread_stack,
     sack_pile, plus set props crate barrel lamp sign ...). Hook beat first, payoff beat last.
   Then `python $SKILL/scripts/production/plan_to_shots.py --production productions/<slug>`: writes the cast library
   entries (never replaces an owner's own character.yaml) and one timed shot JSON per beat. Render a still of each new
   character (step 5) and LOOK at it against the rejection list, then go on. Edit `plan.yaml` and rerun to change anything.
   **Hand route** (owner's own characters / exact shots): write `assets/characters/<id>/character.yaml` (keys in the
   `cfb_char.py` docstring: outfit, hair, hat, extras; no name, no build; examples `red_cap`, `brown_suit`).
4. **Hand shots** (only without a plan; storyboard = one JSON per shot, cut in filename order; format in the
   `build_shot.py` docstring; examples in `productions/demo-short/shots/`). Per shot: kit and light as in step 3, characters with `performance` (`walk`/`run` with `build` > 1 for a bounce that grows every step,
   `talk` (body beats + mouth even without audio), `point`, `shrug`, `surprise`, `lean_in`, `nod`, `shake`, `wave`, `think`,
   `cross`), `face` (`right`/`left` = 3/4 toward that screen side, `camera`, `away`, a cast id, or a world yaw in degrees:
   use degrees to keep facing continuous across cuts), `look` (cast id or `camera`: head + eyes track it) and `expressions` (`{"f": 0, "preset": "shocked"}`; presets:
   neutral happy laughing whistling shocked angry determined smug sad worried content uneasy), camera (`shot` ECU..EWS,
   `move` creep push_in pull_out track orbit crane_up crane_down reveal tilt_up), `dissolve_in` (10-15 f like the
   references), `caption_y` (move captions off the characters), `environment.ink` (`none` default for 3D; `freestyle` draws world lines).
   Median shot ~48 f (1.6 s); the camera never stops (moves + creep).
5. **Preview**: test single stills first:
   `"$BLENDER_PATH" -b --factory-startup --python-exit-code 1 -P $SKILL/scripts/blender/build_shot.py -- --spec productions/<slug>/shots/s01.json --production productions/<slug> --stills 0,30 --no-save`
   then the whole cut at 360x640: `python $SKILL/scripts/production/make_short.py --production productions/<slug> --profile preview`.
   Look at sample frames from `edit/preview/frames/` before going on.
6. **Final**: `make_short.py --profile final` (or the `profile_final` from hardware.json). On a CPU-only cloud container this
   takes hours: run it in the background and report progress; it resumes if interrupted. `--stage render|grade|edit|mix`
   reruns one stage; delete a shot's render folder to re-render it.
7. **QC**: `python $SKILL/scripts/production/qc.py --production productions/<slug>`: container/codec/size/fps, frame count,
   duration vs voice, full decode, black and frozen frames, loudness -14 LUFS, true peak <= -2 dBTP, caption onsets.
   Then watch sample frames yourself. Never say it passed unless qc.py printed `"pass": true`.

Optional audio: `audio/music.wav` is looped and ducked under the voice automatically.

## Style rules (full 3D, original look)
- Characters (`style: bean`, the default): white round head, black dot eyes (blinks squash them), ink brows, small
  mouth decal, small barrel body in the outfit colour, thin ink stick limbs, white hands, ink outline. EVERY character
  has the SAME body: same height, proportions, head, eyes and skin. They differ ONLY in hair, clothes, hat and
  accessories (glasses, moustache, tie...). Characters are unnamed: the id names the look (`red_cap`, `brown_suit`),
  never a person, and no `name:`/`build:` keys. One character.yaml = one fixed design: never vary it between shots.
- Rig/animation: pose-to-pose holds (3-7 f moves, 8-30 f holds, 8 % overshoot, head/forearm/hand follow-through) over
  continuous breathing; auto-grounded legs (no floating or sinking feet); walks with knee lift, pelvis twist, counter-
  rotating chest, heel strike, anticipation and settle; eyes and head track the `look` target with saccades; blinks.
- Set surfaces use photo-scanned PBR textures (Poly Haven CC0, fetch_textures.py), box-projected and re-tinted to the
  palette: `M(name, colour, tex="white_stucco_02", tint=1)` (tint 1 = painted in the colour, 0 = the photo's own).
  Walls stucco/brick, stone base, clay roofs, painted wood, concrete pavers, asphalt, cobbles, cracked dry mud, bark.
  Check textures in a `--profile review` (540x960) or `final` still: preview is too small to judge them.
- Sets are dressed, never bare: slab paving with weeds in the joints, see-through shop bays with lit shelves of goods,
  window flower boxes, door lamps, cafe tables, fruit stalls, bikes, chalkboards, planters, parked cars.
  build_shot removes dressing that stands where a character stands or walks, at the camera or on its sight line to a
  character (keep_clear), so place actors freely. Wide shots look DOWN the street (depth), not flat at one facade.
- Staging: cheat bodies 3/4 to camera (world yaw), heads turn to the partner. Over-the-shoulder close-ups keep the
  foreground shoulder at the frame edge. Establishing shots street-level, never overhead.
- Light: one warm sun + cool sky fill, real shadows and AO, no colour cast, no ink lines (`ink: none`).
- View transform Khronos PBR Neutral. Captions: white bold, dark stroke, <= 3-word cards revealed word by word,
  keywords yellow, centre y 0.703 (or the shot's `caption_y`), hard swaps.

## Rejection list (characters)
Feet floating or sinking; limbs intersecting the body at rest; face hidden by the body turning away; mouth not moving
while the character talks; dead-still hold (no breathing); recurring character changing hat/colour/prop; claw hands.

## Rules
No API keys in git (the voice key comes from `ELEVENLABS_API_KEY`). No third-party pixels in git (`reference/media/` is
ignored; rebuild frames with `reference/tools/ingest.py` after placing the MP4s there). Open work: see `HANDOFF.md`.
