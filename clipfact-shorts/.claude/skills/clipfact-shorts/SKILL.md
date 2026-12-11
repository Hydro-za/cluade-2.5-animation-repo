---
name: clipfact-shorts
description: Make ClipFact vertical Shorts (1080x1920, 30 fps) in the "near-white ink-stroke 2D characters in lit, textured 3D sets" style - draw cut-out characters from YAML, build and render shots in Blender (Cycles CPU, headless), grade, caption and encode. Use when the user asks for a ClipFact Short, a ClipFact character, a ClipFact shot render, or to continue the ClipFact pipeline.
---

# ClipFact Shorts

Pipeline (scripts in this skill folder, `$SKILL`; project data in the `clipfact-shorts/` folder around it):

```
assets/characters/<id>/character.yaml --char_draw.py--> assets/characters/<id>/parts/ (PNG cards + rig.json + turnaround.png)
productions/<slug>/shots/<shot>.json  --build_shot.py (Blender)--> productions/<slug>/renders/<profile>/<shot>/####.png
renders/.../<shot>                     --post_grade.py--> renders/.../<shot>_graded (grade + captions)  --ffmpeg--> out/<shot>.mp4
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

## Steps
1. **Character**: write `assets/characters/<id>/character.yaml` (keys in the `char_draw.py` docstring; examples:
   `clerk`, `miner`), then `python $SKILL/scripts/blender/char_draw.py assets/characters/<id>/character.yaml`.
   Read `parts/turnaround.png` and check it against the rejection list below before using the character.
2. **Shot**: write `productions/<slug>/shots/<shot>.json` (format in the `build_shot.py` docstring; example
   `productions/test-street/shots/t01.json`). Kits: `town_street`, `interior`. Lights: `day`, `golden`, `night`, `interior`.
3. **Render** (preview first, 360x640):
   `"$BLENDER_PATH" -b --factory-startup --python-exit-code 1 -P $SKILL/scripts/blender/build_shot.py -- --spec productions/<slug>/shots/<shot>.json --production productions/<slug> --engine CYCLES --stills 0,30` 
   then `--render` for the whole range, `--profile final` for delivery. Cycles CPU is the only verified engine; EEVEE is untested.
   Expect ~15-30 s per preview still on CPU; final frames are much slower, so render finals in the background.
4. **Grade + captions**: `python $SKILL/scripts/rendering/post_grade.py --frames productions/<slug>/renders/preview/<shot> --production productions/<slug> --t0 <shot start in voice s>`.
   Captions come from `productions/<slug>/audio/words.json` (`{"words":[{"word","start","end"}]}`).
5. **Encode**: `ffmpeg -framerate 30 -i <graded>/%04d.png -c:v libx264 -crf 16 -preset slow -pix_fmt yuv420p productions/<slug>/out/<shot>.mp4`
   (add the voice with `-i audio/voice.wav -c:a aac -b:a 320k -shortest`).
6. **Check**: look at the stills yourself; compare with `reference/video-analyses/*/recreation-guide.md` and
   `reference/agent-reports/*/report.md`. Do not claim a render matches the references without looking at it.

## Style rules (from reference/agent-reports; numbers / head width W)
- Head near-white (luma 240-250), the brightest shape in frame; ink #33222a-ish, never black; ink 0.04 W -> 0.075 W on the shadow side.
- Eyes solid ink ovals 0.29 W apart; white ring eyes only for shock. No ears, nose or blush.
- Limbs single ink strokes 0.05-0.055 W, ink-dot hands, small ink-oval feet; bean torso with gradient + lit rim.
- Characters tinted by scene light (card emission x `LIGHTS[..]["tint"]`), soft contact shadow under the feet.
- Motion: 3-7 f moves then 8-30 f holds, no squash/stretch, walk bob ~6 % head height, blinks 2-3 f.
- Grade: lifted violet blacks, vignette 0.28, tight bloom; captions white bold, dark stroke, <= 3 words, centre y 0.703, hard swaps.
- View transform is Khronos PBR Neutral (AgX greys the white heads).

## Rejection list (characters)
Limb wider than 0.08 W or with seams; skin-coloured or fingered hands; pure-black ink; white-sclera default eyes;
ears/nose/blush; flat-bottomed torso; untinted card or no ground shadow; recurring character changing hat/colour/prop.

## Rules
No API keys in git (the voice key comes from `ELEVENLABS_API_KEY`). No third-party pixels in git (`reference/media/` is
ignored; rebuild frames with `reference/tools/ingest.py` after placing the MP4s there). Open work: see `HANDOFF.md`.
