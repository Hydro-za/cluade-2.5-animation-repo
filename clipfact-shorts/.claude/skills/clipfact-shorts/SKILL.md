---
name: clipfact-shorts
description: Make ClipFact vertical Shorts (1080x1920, 30 fps) in the "near-white ink-stroke 2D characters in lit, textured 3D sets" style - any story in (the owner's or one Claude picks), finished MP4 out: a story plan decides the sets, lighting, props and costumes, draw cut-out characters (or animate the owner's own drawings), build and render shots in Blender (EEVEE on GPU, Cycles CPU headless in the cloud), grade, word-by-word captions, mix to -14 LUFS, encode and QC. Use when the user asks for a ClipFact Short, a ClipFact character, a ClipFact shot render, or to continue the ClipFact pipeline.
---

# ClipFact Shorts

Turns a narration script + voiceover into a finished MP4 (1080x1920, 30 fps, H.264 + AAC, length = voiceover).
Scripts are in this skill folder (`$SKILL`); project data lives in the `clipfact-shorts/` folder around it.

```
story -> script.txt --voice.py--> audio/voice.wav + audio/words.json
plan.yaml (cast costumes, locations, beats) --plan_to_shots.py--> assets/characters/*/ + shots/*.json
assets/characters/<id>/character.yaml --char_draw.py--> parts/ (PNG cards, rig.json, turnaround.png)
shots/*.json --make_short.py--> render (Blender) -> grade -> cut with dissolves + captions -> mix -> out/<slug>_<profile>.mp4
out/*.mp4 --qc.py--> review/qc_*.json (pass/fail)
```

## Setup
- Cloud container: the SessionStart hook in the repo-root `.claude/settings.json` runs `scripts/environment-check/setup_linux.sh`
  once (apt libs, pip deps, Blender 5.3.1 into /opt/blender) and exports `BLENDER_PATH`. Log: `/tmp/clipfact-setup.log`.
  If `BLENDER_PATH` is empty, run `bash $SKILL/scripts/environment-check/setup_linux.sh /opt` yourself. It needs network
  access to download.blender.org and the apt/PyPI mirrors.
- Local Windows: `python -m pip install -r $SKILL/requirements.txt`, and PyYAML inside Blender's Python
  (`<blender>/<ver>/python/bin/python -m pip install --user pyyaml`). `cfcommon.find_blender` locates Blender.
- **Run every command from the `clipfact-shorts/` project folder** (the one holding `assets/`, `productions/`,
  `reference/`), with `CLAUDE_PROJECT_DIR` pointing at it, because Claude sets it to the repo root and asset paths
  resolve from it: `cd <repo>/clipfact-shorts && export CLAUDE_PROJECT_DIR="$PWD" SKILL="$PWD/.claude/skills/clipfact-shorts"`.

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
   Then `python $SKILL/scripts/production/plan_to_shots.py --production productions/<slug>`: writes and draws the cast
   (never replaces an owner's own character.yaml) and one timed shot JSON per beat. LOOK at each `turnaround.png`
   against the rejection list, then go to step 5. Edit `plan.yaml` and rerun to change anything.
   **Hand route** (owner's own characters / exact shots): write `assets/characters/<id>/character.yaml` (keys in the `char_draw.py` docstring; examples `clerk`,
   `miner`), run `python $SKILL/scripts/blender/char_draw.py assets/characters/<id>/character.yaml`, then LOOK at
   `parts/turnaround.png` against the rejection list. **Owner's own design**: put their PNGs next to the YAML and add
   `art: {head: head.png, torso: body.png}` (any part names from rig.json; `face: false` if the drawing has its own face).
4. **Hand shots** (only without a plan; storyboard = one JSON per shot, cut in filename order; format in the
   `build_shot.py` docstring; examples in `productions/demo-short/shots/`). Per shot: kit and light as in step 3, characters with `performance` (`walk`/`run` with `build` > 1 for a bounce that grows every step,
   `talk`, `point`, `shrug`, `surprise`, `lean_in`) and `expressions` (`{"f": 0, "preset": "shocked"}`; presets:
   neutral happy laughing whistling shocked angry determined smug sad worried content uneasy), camera (`shot` ECU..EWS,
   `move` creep push_in pull_out track orbit crane_up crane_down reveal tilt_up), `dissolve_in` (10-15 f like the
   references), `caption_y` (move captions off the characters), `environment.ink` (`freestyle` default, `none`).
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

## Style rules (from reference/agent-reports; numbers / head width W)
- Head near-white (luma 240-250), the brightest shape in frame; ink #33222a-ish, never black; ink 0.04 W -> 0.075 W on the shadow side.
- Eyes solid ink ovals 0.29 W apart; white ring eyes only for shock. No ears, nose or blush.
- Limbs single ink strokes 0.05-0.055 W, ink-dot hands, small ink-oval feet; bean torso with gradient + lit rim.
- Characters tinted by scene light (card emission x `LIGHTS[..]["tint"]`), soft contact shadow under the feet.
- Motion: 3-7 f moves then 8-30 f holds, no squash/stretch, walk bob ~6 % head height, blinks 2-3 f.
- Grade: lifted violet blacks, vignette 0.28, tight bloom. Captions: white bold, dark stroke, <= 3-word cards revealed word by word,
  keywords yellow, centre y 0.703 (or the shot's `caption_y`), hard swaps.
- World ink: Freestyle lines in the same plum ink (both engines). Characters carry their own drawn ink.
- View transform is Khronos PBR Neutral (AgX greys the white heads).

## Rejection list (characters)
Limb wider than 0.08 W or with seams; skin-coloured or fingered hands; pure-black ink; white-sclera default eyes;
ears/nose/blush; flat-bottomed torso; untinted card or no ground shadow; recurring character changing hat/colour/prop.

## Rules
No API keys in git (the voice key comes from `ELEVENLABS_API_KEY`). No third-party pixels in git (`reference/media/` is
ignored; rebuild frames with `reference/tools/ingest.py` after placing the MP4s there). Open work: see `HANDOFF.md`.
